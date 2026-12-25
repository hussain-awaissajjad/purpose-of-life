"""Train the question -> ayah models and compare them.

Training data: every file in TRAIN (Al-Fatihah: translation, tafsir and off-topic questions),
plus any --extra files.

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

What the tafsir questions add (train without them, then with them, same test):
    python scripts/train_eval.py --test data/questions/tafsir-test.csv --test-name "Tafsir test"
        --skip data/questions/tafsir-synthetic.csv
    python scripts/train_eval.py --test data/questions/tafsir-test.csv --test-name "Tafsir test"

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

from pol.answering import load_texts
from pol.metrics import confusion_markdown, evaluate, plot_confusion
from pol.models import (
    BGE_M3,
    MINILM,
    EmbeddingModel,
    EnsembleModel,
    MatchModel,
    TfidfModel,
    choose_min_confidence,
    save_model,
)
from pol.questions import LANGUAGES, PACK, TRAIN_FILES, apply_study_rule, load_questions
from pol.textnorm import normalize

TRAIN = TRAIN_FILES
HUMAN = Path("data/questions/al-fatihah-human.csv")
TRANSLATIONS = Path("data/raw/translations.json")
LIBRARY = Path("data/library/quran.json")


def ayah_descriptions() -> dict[str, str]:
    """English + Urdu translation (+ the Arabic, if Brick 1's library exists) for each ayah,
    and for each surah label its name (Model 0 has nothing else to match a surah question to)."""
    if LIBRARY.exists():
        desc = {k: f"{a.english} {a.urdu} {a.arabic}" for k, a in load_texts().items()}
    else:
        tr = json.loads(TRANSLATIONS.read_text(encoding="utf-8"))["ayat"]
        desc = {k: f"{v['en']} {v['ur']}" for k, v in tr.items()}
    surahs = json.loads(TRANSLATIONS.read_text(encoding="utf-8"))["surahs"]
    for n in PACK:
        s = surahs[str(n)]
        desc[f"S{n}"] = f"Surah {s['name']} {s['meaning_en']} {s['arabic_name']} surah sura"
        desc[f"Course:S{n}"] = f"study learn teach course lessons Surah {s['name']}"
    desc["Course:quran"] = "study learn teach the Quran course start"
    desc["Course:tafsir"] = "study read tafsir tafseer commentary scholars"
    desc["Course:hadith"] = "study read hadith hadees Bukhari Muslim"
    return desc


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
    ap.add_argument("--skip", action="append", default=[],
                    help="leave this training CSV out (to measure what it adds), e.g. "
                         "--skip data/questions/tafsir-synthetic.csv")
    ap.add_argument("--test", help="test CSV to use instead of the default")
    ap.add_argument("--test-name", help="how the report describes the test set")
    ap.add_argument("--out", default="ml/results")
    args = ap.parse_args()

    skip = {Path(p).as_posix() for p in args.skip}
    for p in skip - {Path(t).as_posix() for t in TRAIN}:
        raise SystemExit(f"--skip {p}: not one of the training files {[str(t) for t in TRAIN]}")
    files = [p for p in TRAIN if Path(p).as_posix() not in skip]
    train = [q for path in files for q in load_questions(path, checked_only=args.checked_only)]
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
        texts, labels = [q.text for q in train], [q.answer for q in train]
        model.fit(texts, labels)
        if code != "0":  # Model 0 learns its own threshold in fit()
            # The "not sure" line, chosen by cross-validation on the TRAINING questions only.
            model.min_confidence = choose_min_confidence(lambda c=code: build(c), texts, labels)
        # The same study rule as the app: no study word, no course.
        raw = model.rank([q.text for q in test])
        ranks = [apply_study_rule(q.text, r) for q, r in zip(test, raw, strict=True)]
        r = evaluate([q.answer for q in test], ranks, [q.language for q in test],
                     getattr(model, "min_confidence", None))
        results[model.name] = r
        print(f"  accuracy {pct(r['accuracy'])} | top-2 {pct(r['top2'])} "
              f"| macro-F1 {pct(r['macro_f1'])} | in the app {pct(r['in_app'])}"
              + (f" (says 'not sure' below {r['min_confidence']:.2f})"
                 if r["min_confidence"] is not None else ""))
        # The model the app will use is the one that shows the most right answers.
        if best_name is None or r["in_app"] > results[best_name]["in_app"]:
            best_name, best_model = model.name, model

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    Path("ml/models").mkdir(parents=True, exist_ok=True)
    save_model(best_model, "ml/models/best.joblib")
    title = f"{best_name} | {test_name}"
    plot_confusion(results[best_name], str(out / "confusion_best.png"), title)

    langs = [lang for lang in LANGUAGES if any(lang in r["per_language"] for r in results.values())]
    lines = [
        "# Question -> ayah: results",
        "",
        f"- **Train:** {len(train)} synthetic questions (written by Claude"
        + (", reviewed" if args.checked_only else "") + ")"
        + (f", including extras: {', '.join(args.extra)}" if args.extra else "")
        + (f", WITHOUT {', '.join(args.skip)}" if args.skip else ""),
        f"- **Test:** {test_name}",
        f"- **Best model:** {best_name}",
        "",
        "In the app = what a person sees: below the model's 'not sure' line (chosen by"
        " cross-validation on the training questions) the app answers Not in library.",
        "",
        "| Model | Accuracy | Top-2 | Macro-F1 | In the app | " + " | ".join(langs) + " |",
        "| --- | --- | --- | --- | --- |" + " --- |" * len(langs),
    ]
    for name, r in results.items():
        per = [pct(r["per_language"][lang]["accuracy"]) + f" (n={r['per_language'][lang]['n']})"
               if lang in r["per_language"] else "-" for lang in langs]
        line_ = (f" (below {r['min_confidence']:.2f})" if r["min_confidence"] is not None else "")
        lines.append(f"| {name} | {pct(r['accuracy'])} | {pct(r['top2'])} | {pct(r['macro_f1'])} | "
                     f"{pct(r['in_app'])}{line_} | " + " | ".join(per) + " |")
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
    settings = {"models": args.models, "extra": args.extra, "skip": args.skip,
                "checked_only": args.checked_only,
                "test_file": args.test, "train_size": train_size, "test": test_name}
    (run_dir / "settings.json").write_text(json.dumps(settings, indent=1), encoding="utf-8")

    log = out / "runs.csv"
    header = ["run", "test", "train_size", "extras", "checked_only", "best_model",
              "best_accuracy", "best_top2", "all_accuracies", "best_in_app", "skipped"]
    if log.exists():  # an older log has fewer columns: give it the new header, keep its rows
        with open(log, newline="", encoding="utf-8") as f:
            old_rows = list(csv.reader(f))
        if old_rows and old_rows[0] != header:
            with open(log, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerows([header] + old_rows[1:])
    new = not log.exists()
    with open(log, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(header)
        scores = "; ".join(
            f"{n.split(':')[0]}={100 * r['accuracy']:.1f}%" for n, r in results.items()
        )
        w.writerow([stamp, test_name, train_size, " ".join(args.extra) or "-", args.checked_only,
                    best, f"{100 * results[best]['accuracy']:.1f}%",
                    f"{100 * results[best]['top2']:.1f}%", scores,
                    f"{100 * results[best]['in_app']:.1f}%", " ".join(args.skip) or "-"])
    print(f"Archived this run in {run_dir} and logged it in {log}")


if __name__ == "__main__":
    main()
