"""Turn a question into an answer: the shared logic behind scripts/ask.py and the web API.

The model only chooses a label such as "Q1:6". Everything shown to the user (Arabic, Urdu,
English) is looked up here from the library files, exactly as stored. No model writes it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from pol.models import MatchModel
from pol.questions import NOT_IN_LIBRARY

MIN_CONFIDENCE = 0.40  # below this, a trained model's best guess becomes "Not in library"
LIBRARY = Path("data/library/quran.json")
TRANSLATIONS = Path("data/raw/al-fatihah-translations.json")


@dataclass(frozen=True)
class AyahText:
    id: str
    arabic: str
    urdu: str
    english: str


@dataclass(frozen=True)
class Answer:
    question: str
    label: str  # "Q1:6" or "Not in library"
    confidence: float  # the model's score for its top guess
    top: list[tuple[str, float]]  # the three best guesses
    ayah: AyahText | None  # None when the answer is "Not in library"


def load_surah_texts(
    surah: int = 1, library: Path = LIBRARY, translations: Path = TRANSLATIONS
) -> dict[str, AyahText]:
    """Read the ayat of one surah: Arabic from the Tanzil library, translations from Tanzil."""
    lib = json.loads(Path(library).read_text(encoding="utf-8"))
    tr = json.loads(Path(translations).read_text(encoding="utf-8"))["ayat"]
    texts = {}
    for a in lib["ayat"]:
        if a["surah"] == surah:
            t = tr.get(a["id"], {})
            texts[a["id"]] = AyahText(a["id"], a["text"], t.get("ur", ""), t.get("en", ""))
    return texts


def answer_question(model, question: str, texts: dict[str, AyahText]) -> Answer:
    """Ask the model, apply the confidence check, and attach the exact ayah text."""
    ranking = model.rank([question])[0]
    label, score = ranking[0]
    # Trained models give probabilities; a low one means "not sure", so we say so instead of
    # guessing. Model 0 has its own built-in threshold, so it is left as it is.
    if not isinstance(model, MatchModel) and score < MIN_CONFIDENCE:
        label = NOT_IN_LIBRARY
    ayah = None if label == NOT_IN_LIBRARY else texts.get(label)
    return Answer(question, label, float(score), ranking[:3], ayah)
