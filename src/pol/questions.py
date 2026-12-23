"""Load and check the question bank (CSV exported from the Google Sheet)."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

NOT_IN_LIBRARY = "Not in library"
LABELS = [f"Q1:{i}" for i in range(1, 8)] + [NOT_IN_LIBRARY]
LANGUAGES = ["Urdu", "Roman Urdu", "English", "Arabic"]
_YES = {"yes", "true", "1", "y", "checked"}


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
