"""Train the question -> ayah models and compare them.

Usage (from the project folder, with .venv active):
    python scripts/train_eval.py                    # Model 0 and A: no download, ~10 seconds
    python scripts/train_eval.py --models 0,A,B,C   # all four; first run downloads B and C
    python scripts/train_eval.py --checked-only     # train only on reviewed questions
    python scripts/train_eval.py --models C,D --extra EXTRA.csv
        adds extra training files (train only), for example
        data/questions/al-fatihah-synthetic-roman-extra.csv

Test set (first match wins):
    --test FILE                                 -> that file, described by --test-name
    data/questions/al-fatihah-human.csv exists  -> questions written by people (the real test)
    otherwise                                   -> 20% of the synthetic questions (DEV only)

Example for the 5 January demo:
    python scripts/train_eval.py --models 0,A,B,C,D --test data/questions/al-fatihah-test-100.csv
        --test-name "Set-100, written separately from training"
        --extra data/questions/al-fatihah-synthetic-roman-extra.csv

Writes ml/results/report.md, results.json, confusion_best.png and ml/models/best.joblib.
Every run is also archived in ml/results/runs/<date_time>/ and logged as one row in
ml/results/runs.csv, so no result is ever overwritten: this is the lab notebook's raw data.
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

from sklearn.model_selection import train_test_split

from pol.metrics import confusion_markdown, evaluate, plot_confusion
from pol.models import (
    BGE_M3,
    MINILM,
    EmbeddingModel,
    EnsembleModel,
    MatchModel,
    TfidfModel,
    save_model,
)
from pol.questions import LANGUAGES, load_questions
from pol.textnorm import normalize

TRAIN = Path("data/questions/al-fatihah-synthetic.csv")
HUMAN = Path("data/questions/al-fatihah-human.csv")
TRANSLATIONS = Path("data/raw/al-fatihah-translations.json")
LIBRARY = Path("data/library/quran.json")


def ayah_descriptions() -> dict[str, str]:
    """English + Urdu translation (+ the Arabic, if Brick 1's library exists) for each ayah."""
    tr = json.loads(TRANSLATIONS.read_text(encoding="utf-8"))["ayat"]
    arabic = {}
    if LIBRARY.exists():
        lib = json.loads(LIBRARY.read_text(encoding="utf-8"))
        arabic = {a["id"]: a["text"] for a in lib["ayat"] if a["surah"] == 1}
    return {k: f"{v['en']} {v['ur']} {arabic.get(k, '')}" for k, v in tr.items()}


def build(code: str):
    if code == "0":
        return MatchModel(ayah_descriptions())
    if code == "A":
        return TfidfModel()
    if code == "B":
        return EmbeddingModel(MINILM, name="B: MiniLM embeddings")
    if code == "C":
        return EmbeddingModel(BGE_M3, name="C: BGE-M3 embeddings")
    if code == "D":
        bge = EmbeddingModel(BGE_M3, name="C: BGE-M3 embeddings")
        return EnsembleModel([bge, TfidfModel()], name="D: BGE-M3 + TF-IDF")
    raise SystemExit(f"Unknown model {code!r}: use 0, A, B, C or D")


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # so Windows terminals print Arabic and Urdu
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--models", default="0,A", help="comma-separated: 0, A, B, C, D")
    ap.add_argument("--checked-only", action="store_true", help="train on reviewed rows only")
    ap.add_argument("--extra", action="append", default=[],
                    help="extra training CSV; added to TRAIN only, never to the test set")
    ap.add_argument("--test", help="test CSV to use instead of the default")
    ap.add_argument("--test-name", help="how the report describes the test set")
    ap.add_argument("--out", default="ml/results")
    args = ap.parse_args()

    train = load_questions(TRAIN, checked_only=args.checked_only)
    if args.test:
        test = load_questions(args.test)
        test_name = f"{len(test)} questions: {args.test_name or args.test}"
    elif HUMAN.exists():
        test = load_questions(HUMAN)
        test_name = f"{len(test)} questions written by people (real test)"
    else:
        labels = [q.answer for q in train]
        train, test = train_test_split(train, test_size=0.2, random_state=42, stratify=labels)
        test_name = f"DEV ONLY: {len(test)} held-out synthetic questions (optimistic)"
    # Extra files join the training set only AFTER the split, so the test set stays identical
    # and runs with and without extras can be compared fairly.
    for path in args.extra:
        more = load_questions(path, checked_only=args.checked_only)
        train = list(train) + more
        print(f"+ {len(more)} extra training questions from {path}")
    # Leakage guard: a training question identical to a test question (after normalising)
    # would let the model see the exam in advance. Drop it from TRAINING; the test stays whole.
    test_keys = {normalize(q.text) for q in test}
    leaked = [q for q in train if normalize(q.text) in test_keys]
    if leaked:
        train = [q for q in train if normalize(q.text) not in test_keys]
        print(f"- removed {len(leaked)} training questions identical to a test question")
    print(f"Train: {len(train)} questions | Test: {test_name}\n")

    results, best_name, best_model = {}, None, None
    for code in [c.strip() for c in args.models.split(",") if c.strip()]:
        model = build(code)
        print(f"Training {model.name} ...", flush=True)
        model.fit([q.text for q in train], [q.answer for q in train])
        ranks = model.rank([q.text for q in test])
        r = evaluate([q.answer for q in test], ranks, [q.language for q in test])
        results[model.name] = r
        print(f"  accuracy {pct(r['accuracy'])} | top-2 {pct(r['top2'])} "
              f"| macro-F1 {pct(r['macro_f1'])}")
        if best_name is None or r["accuracy"] > results[best_name]["accuracy"]:
            best_name, best_model = model.name, model

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    Path("ml/models").mkdir(parents=True, exist_ok=True)
    save_model(best_model, "ml/models/best.joblib")
    title = f"{best_name} | {test_name}"
    plot_confusion(results[best_name], str(out / "confusion_best.png"), title)

    langs = [lang for lang in LANGUAGES if any(lang in r["per_language"] for r in results.values())]
    lines = [
        "# Al-Fatihah question -> ayah: results",
        "",
        f"- **Train:** {len(train)} synthetic questions (written by Claude"
        + (", reviewed" if args.checked_only else "") + ")"
        + (f", including extras: {', '.join(args.extra)}" if args.extra else ""),
        f"- **Test:** {test_name}",
        f"- **Best model:** {best_name}",
        "",
        "| Model | Accuracy | Top-2 | Macro-F1 | " + " | ".join(langs) + " |",
        "| --- | --- | --- | --- |" + " --- |" * len(langs),
    ]
    for name, r in results.items():
        per = [pct(r["per_language"][lang]["accuracy"]) + f" (n={r['per_language'][lang]['n']})"
               if lang in r["per_language"] else "-" for lang in langs]
        lines.append(f"| {name} | {pct(r['accuracy'])} | {pct(r['top2'])} | {pct(r['macro_f1'])} | "
                     + " | ".join(per) + " |")
    lines += ["", f"## Where the best model gets confused ({best_name})", "",
              confusion_markdown(results[best_name]), "", "![confusion](confusion_best.png)"]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    archive_run(out, args, len(train), test_name, results, best_name)
    print(f"\nBest: {best_name}. Saved ml/models/best.joblib and {out}/report.md")


def archive_run(out: Path, args, train_size: int, test_name: str, results: dict, best: str) -> None:
    """Copy this run's files into ml/results/runs/<date_time>/ and add a row to runs.csv."""
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    run_dir = out / "runs" / stamp
    run_dir.mkdir(parents=True, exist_ok=True)
    for name in ("report.md", "results.json", "confusion_best.png"):
        shutil.copy(out / name, run_dir / name)
    settings = {"models": args.models, "extra": args.extra, "checked_only": args.checked_only,
                "test_file": args.test, "train_size": train_size, "test": test_name}
    (run_dir / "settings.json").write_text(json.dumps(settings, indent=1), encoding="utf-8")

    log = out / "runs.csv"
    new = not log.exists()
    with open(log, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["run", "test", "train_size", "extras", "checked_only",
                        "best_model", "best_accuracy", "best_top2", "all_accuracies"])
        scores = "; ".join(
            f"{n.split(':')[0]}={100 * r['accuracy']:.1f}%" for n, r in results.items()
        )
        w.writerow([stamp, test_name, train_size, " ".join(args.extra) or "-", args.checked_only,
                    best, f"{100 * results[best]['accuracy']:.1f}%",
                    f"{100 * results[best]['top2']:.1f}%", scores])
    print(f"Archived this run in {run_dir} and logged it in {log}")


if __name__ == "__main__":
    main()
