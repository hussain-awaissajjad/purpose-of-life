from pathlib import Path

import pytest

from pol.questions import LABELS, QuestionError, load_questions

FIX = Path(__file__).parent / "fixtures" / "questions_sample.csv"
SYNTHETIC = Path(__file__).parents[1] / "data" / "questions" / "al-fatihah-synthetic.csv"


def test_loads_labelled_rows_and_skips_empty_and_unlabelled():
    qs = load_questions(FIX)
    assert [q.answer for q in qs] == ["Q1:6", "Q1:4", "Q1:1"]
    assert qs[0].checked and not qs[1].checked and qs[2].checked


def test_checked_only():
    assert [q.writer for q in load_questions(FIX, checked_only=True)] == ["Ali", "Omar"]


@pytest.mark.parametrize("bad, word", [("Q1:9", "answer"), ("Q2:1", "answer")])
def test_rejects_unknown_answer(tmp_path, bad, word):
    p = tmp_path / "q.csv"
    p.write_text(f"Question,Language,Answer\nHi?,English,{bad}\n", encoding="utf-8")
    with pytest.raises(QuestionError, match=f"row 2: unknown {word}"):
        load_questions(p)


def test_rejects_unknown_language(tmp_path):
    p = tmp_path / "q.csv"
    p.write_text("Question,Language,Answer\nHi?,Punjabi,Q1:1\n", encoding="utf-8")
    with pytest.raises(QuestionError, match="language"):
        load_questions(p)


def test_synthetic_bank_is_complete():
    qs = load_questions(SYNTHETIC)
    assert len(qs) == 315
    assert {q.answer for q in qs} == set(LABELS)
    assert all(q.writer == "Claude (synthetic)" for q in qs)
