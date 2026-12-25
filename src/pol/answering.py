"""Turn a question into an answer: the shared logic behind scripts/ask.py and the web API.

The model only chooses a label such as "Q1:6". Everything shown to the user (Arabic, Urdu,
English) is looked up here from the library files, exactly as stored. No model writes it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from pol.models import MatchModel
from pol.questions import NOT_IN_LIBRARY, PACK, apply_study_rule
from pol.textnorm import normalize

# Below this, a trained model's best guess becomes "Not in library". Models trained by
# scripts/train_eval.py or for the phone carry their own value (min_confidence), chosen by
# cross-validation on the training questions; this is only the fallback for older models.
MIN_CONFIDENCE = 0.40


def min_confidence(model) -> float:
    return float(getattr(model, "min_confidence", MIN_CONFIDENCE))
LIBRARY = Path("data/library/quran.json")
TRANSLATIONS = Path("data/raw/translations.json")


@dataclass(frozen=True)
class AyahText:
    id: str
    arabic: str
    urdu: str
    english: str


@dataclass(frozen=True)
class SurahInfo:
    number: int
    name: str  # transliterated, e.g. "Al-Fatihah"
    arabic_name: str
    meaning: str  # English meaning of the name
    ayat: int


@dataclass(frozen=True)
class Answer:
    question: str
    label: str  # "Q1:6", "S1" (the whole surah) or "Not in library"
    confidence: float  # the model's score for its top guess
    top: list[tuple[str, float]]  # the three best guesses
    ayah: AyahText | None  # None when the answer is "Not in library"


def load_texts(
    surahs=tuple(PACK), library: Path = LIBRARY, translations: Path = TRANSLATIONS
) -> dict[str, AyahText]:
    """Read the ayat of the given surahs: Arabic from the Tanzil library, translations too.

    Tanzil's text files put the Bismillah at the start of the first ayah of most surahs.
    It is not part of that ayah's numbering, so for display it is taken off the front of the
    first ayah (the app shows it above the surah instead). Nothing else is ever changed.
    """
    lib = json.loads(Path(library).read_text(encoding="utf-8"))
    tr = json.loads(Path(translations).read_text(encoding="utf-8"))["ayat"]
    by_id = {a["id"]: a for a in lib["ayat"]}
    bismillah = by_id.get("Q1:1", {}).get("text", "")
    texts = {}
    for a in lib["ayat"]:
        if a["surah"] not in surahs:
            continue
        arabic = a["text"]
        if a["ayah"] == 1 and a["surah"] not in (1, 9) and bismillah:
            arabic = strip_bismillah(arabic, bismillah)
        t = tr.get(a["id"], {})
        texts[a["id"]] = AyahText(a["id"], arabic, t.get("ur", ""), t.get("en", ""))
    return texts


def strip_bismillah(text: str, bismillah: str) -> str:
    """Remove a leading Bismillah (the 4 words of Q1:1) from an ayah's text, if it is there.

    Words are compared after normalising (no harakat or tatweel), so small spelling marks do
    not stop the match. The remaining words are returned exactly as stored.
    """
    n = len(bismillah.split())
    words = text.split()
    if len(words) > n and normalize(" ".join(words[:n])) == normalize(bismillah):
        return " ".join(words[n:])
    return text


def load_surah_info(translations: Path = TRANSLATIONS) -> dict[int, SurahInfo]:
    data = json.loads(Path(translations).read_text(encoding="utf-8"))["surahs"]
    return {int(k): SurahInfo(int(k), v["name"], v["arabic_name"], v["meaning_en"], v["ayat"])
            for k, v in data.items()}


def answer_question(model, question: str, texts: dict[str, AyahText]) -> Answer:
    """Ask the model, apply the confidence check, and attach the exact ayah text."""
    ranking = apply_study_rule(question, model.rank([question])[0])
    label, score = ranking[0]
    # Trained models give probabilities; a low one means "not sure", so we say so instead of
    # guessing. Model 0 has its own built-in threshold, so it is left as it is.
    if not isinstance(model, MatchModel) and score < min_confidence(model):
        label = NOT_IN_LIBRARY
    ayah = None if label == NOT_IN_LIBRARY else texts.get(label)
    return Answer(question, label, float(score), ranking[:3], ayah)
