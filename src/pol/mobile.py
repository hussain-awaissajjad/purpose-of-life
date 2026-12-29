"""Build the app's offline data bundle (app/data/): everything the phone needs, no server.

    pack.json      the surahs and ayat (Arabic from Tanzil, Urdu, English), Bismillah handled
    details.json   tafsir tabs and hadith for every ayah, and for questions about a whole surah
                   (its introduction), made by the same functions as the API
    agents.json    the agents' library: sections of every passage, questions anchored to them
    study.json     the study course of each surah: lessons, tafsirs, hadith, questions
    model_a.json   Model A (character TF-IDF + logistic regression), run by app/js/pol-core.js
    tafheem/       Maulana Maududi's footnotes as images
    build.json     when it was built and a SHA-256 for every file

Texts are copied exactly; long tafsir passages that cover several ayat are stored once.
The bundle holds copyrighted translations, so app/data/ is kept out of git.
"""

from __future__ import annotations

import base64
import hashlib
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from pol import authenticator as auth_lib
from pol import related as related_lib
from pol.agents import Vectorizer, build_agents
from pol.answering import load_surah_info, load_texts, min_confidence
from pol.api import _surah_json, ayah_details, surah_details
from pol.models import TfidfModel, choose_min_confidence
from pol.namaz import build_namaz
from pol.questions import (
    EXTRA_FILES,
    NOT_IN_LIBRARY,
    PACK,
    TRAIN_FILES,
    load_questions,
    study_cues,
)
from pol.study import build_study

BUNDLE = Path("app/data")


def _b64_f32(a: np.ndarray) -> str:
    return base64.b64encode(np.ascontiguousarray(a, dtype="<f4").tobytes()).decode("ascii")


def train_model_a(files=TRAIN_FILES + EXTRA_FILES) -> tuple[TfidfModel, int]:
    """Model A trained on all our training questions (no test split: this one ships).

    Its "not sure" line (min_confidence) is chosen by cross-validation on the same questions.
    """
    qs = [q for p in files for q in load_questions(p)]
    texts, labels = [q.text for q in qs], [q.answer for q in qs]
    model = TfidfModel()
    model.fit(texts, labels)
    model.min_confidence = choose_min_confidence(TfidfModel, texts, labels)
    return model, len(qs)


def export_model_a(model: TfidfModel) -> dict:
    """Everything the JavaScript version needs to give exactly the same probabilities."""
    vec = model.pipe.named_steps["tfidf"]
    clf = model.pipe.named_steps["clf"]
    if vec.analyzer != "char_wb" or not vec.sublinear_tf or vec.norm != "l2":
        raise ValueError("pol-core.js only implements char_wb + sublinear tf + l2 norm")
    vocab = [None] * len(vec.vocabulary_)
    for gram, i in vec.vocabulary_.items():
        vocab[i] = gram
    return {
        "name": model.name, "format": 1,
        "ngram_range": list(vec.ngram_range),
        "classes": [str(c) for c in clf.classes_],
        "vocab": vocab,
        "idf": _b64_f32(vec.idf_),
        "coef": _b64_f32(clf.coef_),  # row-major: one row per class
        "intercept": [float(x) for x in clf.intercept_],
        "min_confidence": min_confidence(model),
        "not_in_library": NOT_IN_LIBRARY,
        "study_cues": study_cues(),
    }


def _write(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8")


def build_bundle(out: Path = BUNDLE, *, model: TfidfModel | None = None, texts=None,
                 surahs=None, tafsir=None, hadith=None, tafheem=None,
                 tafheem_dir: Path | None = None, n_questions: int | None = None,
                 related: dict | None = None) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    texts = texts if texts is not None else load_texts()
    surahs = surahs if surahs is not None else load_surah_info()

    pack = {"surahs": []}
    for n in [n for n in PACK if n in surahs]:
        info = _surah_json(surahs[n])
        ayat = sorted((a for a in texts.values() if a.id.startswith(f"Q{n}:")),
                      key=lambda a: int(a.id.split(":")[1]))
        pack["surahs"].append({**info, "ayat": [
            {"id": a.id, "arabic": a.arabic, "urdu": a.urdu, "english": a.english}
            for a in ayat]})
    _write(out / "pack.json", pack)

    passages: dict[str, str] = {}
    hadith_by_id: dict[str, dict] = {}
    per_ayah: dict[str, dict] = {}
    available = {"tafsir": tafsir is not None, "hadith": hadith is not None}
    per_surah: dict[str, dict] = {}
    passage_meta: dict[str, dict] = {}

    def compact(d: dict) -> dict:
        # Each passage and hadith text is stored once; tabs and links point to it.
        tabs = []
        for t in d["tafsir"]:
            if t["kind"] == "scan":
                tabs.append(t)
                continue
            key = f"{t['slug']}|{t['covers'][0]}"
            passages[key] = t["text"]
            passage_meta[key] = {"text": t["text"], "name": t["name"], "scholar": t["scholar"],
                                 "language": t["language"], "covers": t["covers"],
                                 "kind": t["kind"]}
            tabs.append({**{k: v for k, v in t.items() if k != "text"}, "t": key})
        links = []
        for h in d["hadith"]:
            hadith_by_id[h["id"]] = {k: v for k, v in h.items()
                                     if k not in ("level", "basis", "proof", "why")}
            links.append({"id": h["id"], "level": h["level"], "basis": h["basis"],
                          "proof": h["proof"], "why": h["why"]})
        return {"tafsir": tabs, "hadith": links}

    for s in pack["surahs"]:
        info = {k: v for k, v in s.items() if k != "ayat"}
        for a in s["ayat"]:
            per_ayah[a["id"]] = compact(ayah_details(a["id"], info, tafsir, hadith, tafheem))
        per_surah[f"S{s['number']}"] = compact(
            surah_details(s["number"], info, tafsir, hadith, tafheem))
    # The hadith each tafsir passage quotes (found in the passage's Arabic, with proof).
    tanzil = related_lib.load_tanzil()
    raw_ayat = (related_lib.load_texts()["ayat"] if related_lib.TEXTS_JSON.exists() else {})
    quoted = related_lib.hadith_quotes(passage_meta, hadith_by_id, related_lib.quran_letters(
        tanzil, {k: v["ar"] for k, v in raw_ayat.items()}, related_lib.quran_json_texts()))
    for hid, quotes in quoted.items():
        hadith_by_id[hid]["quoted_by"] = quotes
    _write(out / "details.json", {"passages": passages, "hadith": hadith_by_id,
                                  "ayat": per_ayah, "surahs": per_surah,
                                  "available": available})

    if tafheem is not None and tafheem_dir is not None:
        dest = out / "tafheem"
        dest.mkdir(exist_ok=True)
        for p in tafheem.manifest["parts"]:
            shutil.copy2(Path(tafheem_dir) / p["image"], dest / p["image"])

    if model is None:
        model, n_questions = train_model_a()
    spec = export_model_a(model)
    _write(out / "model_a.json", {**spec, "trained_on": n_questions})

    # The agents' library: sections of every passage, and each tafsir question anchored to one.
    notes = {}
    if tafheem is not None:
        typed = tafheem.manifest.get("notes", {})
        for part, n in typed.items():
            if n.get("paragraphs"):
                label = "Introduction" if part == "intro" else "Note " + part[2:]
                notes[part] = {"text": "\n".join(n["paragraphs"]), "target": n["target"],
                               "name": f"Tafheem ul Quran · {label}",
                               "scholar": tafheem.manifest["source"]["author"]}
    agents = build_agents(passage_meta, notes, Vectorizer(spec))
    # Related ayat: other ayat of the Quran a tafsir uses to explain this surah (with proof).
    related_problems: list[str] = []
    if related is None and related_lib.LINKS_CSV.exists() and related_lib.TEXTS_JSON.exists():
        related, related_problems = related_lib.build_related(
            related_lib.load_links(), passage_meta, related_lib.load_texts(),
            tanzil)
    # The namaz agent's library: sections, hadith and related ayat about Al-Fatihah in namaz.
    agents["namaz"] = build_namaz(agents, {k: p["text"] for k, p in passage_meta.items()},
                                  hadith_by_id, related)
    _write(out / "agents.json", agents)
    # The 9 books for the hadith authenticator, if they were downloaded (fetch_hadith_books.py).
    books = None
    if any(auth_lib.RAW.glob("ara-*.min.json")):
        books = auth_lib.write_bundle(auth_lib.load_books(), out, auth_lib.sources())
    if related is not None:
        _write(out / "related.json", related)
    # The study courses ("I want to study Surah Al-Fatihah"): lessons that point at the above.
    _write(out / "study.json", build_study(pack, per_ayah, per_surah, notes, agents))

    files = {}
    for f in sorted(out.rglob("*")):
        if f.is_file() and f.name != "build.json":
            files[f.relative_to(out).as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()
    build = {"built": datetime.now(UTC).isoformat(timespec="seconds"), "files": files,
             "ayat": sum(len(s["ayat"]) for s in pack["surahs"]), "passages": len(passages),
             "hadith": len(hadith_by_id),
             "related": len(related["links"]) if related else 0,
             "related_problems": related_problems,
             "hadith_quoted": sum(len(v) for v in quoted.values()),
             "books": ({"count": books["count"], "books": len(books["books"])} if books else None),
             "namaz": {k: len(agents["namaz"][k]) for k in ("study", "hadith", "related")}}
    _write(out / "build.json", build)
    return build
