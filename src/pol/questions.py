"""Load and check the question bank (CSV exported from the Google Sheet)."""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path

NOT_IN_LIBRARY = "Not in library"
# The surahs the app covers so far, and how many ayat each has. The app grows surah by surah:
# Al-Fatihah is finished first. Add a surah here (and its questions and translations) and every
# part of the system picks it up.
PACK = {1: 7}
AYAH_LABELS = [f"Q{s}:{a}" for s, n in PACK.items() for a in range(1, n + 1)]
# A question about a whole surah (its names, virtues, why it was revealed) is answered by the
# tafsir's introduction and the hadith about that surah, not by one ayah: label "S<number>".
SURAH_LABELS = [f"S{s}" for s in PACK]
# "I want to study ..." is a request for a whole course, not a question: the app opens the study
# course (every lesson, tafsir and hadith it has), on the Qur'an, one surah, tafsir or hadith.
COURSE_LABELS = ["Course:quran"] + [f"Course:S{s}" for s in PACK] + ["Course:tafsir",
                                                                      "Course:hadith"]
LABELS = AYAH_LABELS + SURAH_LABELS + COURSE_LABELS + [NOT_IN_LIBRARY]

# Training data: always used by scripts/train_eval.py, and by the phone's Model A.
TRAIN_FILES = [
    Path("data/questions/al-fatihah-synthetic.csv"),
    Path("data/questions/tafsir-synthetic.csv"),  # questions taken from the tafsir passages
    Path("data/questions/bayan-synthetic.csv"),  # more from Bayan ul Quran (Dr Israr Ahmad)
    Path("data/questions/off-topic-synthetic.csv"),  # so "not sure" is learned, not guessed
    Path("data/questions/study-synthetic.csv"),  # "I want to study ..." -> a study course
]
EXTRA_FILES = [Path("data/questions/al-fatihah-synthetic-roman-extra.csv")]
LANGUAGES = ["Urdu", "Roman Urdu", "English", "Arabic"]
_YES = {"yes", "true", "1", "y", "checked"}


def surah_of(label: str) -> int | None:
    """The surah number of an ayah label ("Q1:5" -> 1) or a surah label ("S1" -> 1)."""
    if label.startswith("Q"):
        return int(label[1:].split(":")[0])
    if re.fullmatch(r"S\d+", label):
        return int(label[1:])
    return None


def is_course(label: str) -> bool:
    return label.startswith("Course:")


# A study course opens only when the request asks to study: one of these words must be in it
# (compared after normalising). Otherwise "What is Surah Al-Fatihah about?" is a question,
# answered from the tafsirs, even if the model's first guess was the course. The phone uses
# the same list (exported in model_a.json), so both decide the same way.
STUDY_CUES = [
    "study", "learn", "teach", "course", "lesson", "everything", "all the", "full", "complete",
    "show me", "take me through", "step by step", "ayah by ayah", "understand", "want to read",
    "compare", "samajhna",
    "mutala", "seekh", "sikh", "parhni", "parhna", "samjha", "dars", "sab kuch", "saari",
    "puri", "poori", "dikhao", "shuru",
    "مطالعہ", "سیکھ", "سکھا", "پڑھنا", "پڑھنی", "پڑھائیں", "سمجھا", "سمجھنا", "درس", "کورس",
    "دکھائیں", "سب کچھ", "جو کچھ", "تمام", "مکمل", "پوری تفسیر", "سمجھ",
    "أدرس", "دراسة", "تعلم", "أتعلم", "علمني", "اشرح", "كل ما", "كامل", "قراءة", "أبدأ", "فهم",
    "أعطني", "المقارنة",
]


def study_cues() -> list[str]:
    from pol.textnorm import normalize
    return sorted({normalize(c) for c in STUDY_CUES})


def apply_study_rule(question: str, ranking: list[tuple[str, float]]) -> list[tuple[str, float]]:
    """Without a study word the question is a question, not a request to study: the course
    answers leave the ranking. A course for one surah ("Course:S1") is the model's sign that
    the question is about that surah as a whole, so its score goes to the whole-surah answer
    ("S1"); else "Tell me about Surah Al-Fatihah" would fall below the line and get "Not in
    library". The phone does the same (studyRule in app/js/pol-core.js)."""
    from pol.textnorm import normalize
    if not ranking or not is_course(ranking[0][0]):
        return ranking
    q = normalize(question)
    if any(c in q for c in study_cues()):
        return ranking
    merged: dict[str, float] = {}
    for lab, s in ranking:
        if is_course(lab):
            m = re.fullmatch(r"Course:(S\d+)", lab)
            if not m:
                continue
            lab = m.group(1)
        merged[lab] = merged.get(lab, 0.0) + s
    return sorted(merged.items(), key=lambda x: -x[1])  # ties keep the model's order


class QuestionError(Exception):
    """Raised when a row of the question bank is broken."""


@dataclass(frozen=True)
class Question:
    text: str
    language: str
    answer: str
    writer: str = ""
    checked: bool = False


def load_questions(path: str | Path, checked_only: bool = False) -> list[Question]:
    """Read a question CSV with the columns Question, Language, Answer, Writer, Checked.

    Rows with no question are ignored. Rows with no answer are unlabelled and skipped
    (they cannot be used to train or test). Any other broken value stops with an error
    that names the row, so mistakes are fixed in the Sheet, not hidden.
    """
    questions = []
    # utf-8-sig also reads files saved by Excel, which start with an invisible BOM.
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row_no, row in enumerate(csv.DictReader(f), start=2):  # row 1 is the header
            text = (row.get("Question") or "").strip()
            answer = (row.get("Answer") or "").strip()
            if not text or not answer:
                continue
            language = (row.get("Language") or "").strip()
            if answer not in LABELS:
                raise QuestionError(f"row {row_no}: unknown answer {answer!r}")
            if language not in LANGUAGES:
                raise QuestionError(f"row {row_no}: unknown language {language!r}")
            checked = (row.get("Checked") or "").strip().lower() in _YES
            if checked_only and not checked:
                continue
            writer = (row.get("Writer") or "").strip()
            questions.append(Question(text, language, answer, writer, checked))
    return questions
