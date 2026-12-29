import csv
from pathlib import Path

import pytest

from pol.questions import (
    EXTRA_FILES,
    LABELS,
    SURAH_LABELS,
    TRAIN_FILES,
    QuestionError,
    load_questions,
    surah_of,
)
from pol.tafsir import EDITIONS
from pol.textnorm import normalize

FIX = Path(__file__).parent / "fixtures" / "questions_sample.csv"
QDIR = Path(__file__).parents[1] / "data" / "questions"
SYNTHETIC = QDIR / "al-fatihah-synthetic.csv"
TAFSIR_Q = QDIR / "tafsir-synthetic.csv"
BAYAN_Q = QDIR / "bayan-synthetic.csv"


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


def test_training_files_cover_every_label():
    fatihah = load_questions(SYNTHETIC)
    assert len(fatihah) == 315
    assert {q.answer for q in fatihah} == {lab for lab in LABELS if lab.startswith("Q1:")} | {
        "S1", "Not in library"}
    all_train = [q for p in TRAIN_FILES for q in load_questions(p)]
    assert {q.answer for q in all_train} == set(LABELS)
    assert all(q.writer == "Claude (synthetic)" for q in fatihah)


def test_pack_labels():
    # Al-Fatihah only (the app grows surah by surah): 7 ayat, the whole surah, Not in library
    assert LABELS == [f"Q1:{i}" for i in range(1, 8)] + ["S1"] + [
        "Course:quran", "Course:S1", "Course:tafsir", "Course:hadith", "Not in library"]
    assert SURAH_LABELS == ["S1"]
    assert surah_of("Q1:5") == 1 and surah_of("S1") == 1 and surah_of("Q113:5") == 113
    assert surah_of("Not in library") is None


def _sources(path=TAFSIR_Q):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [row for row in csv.DictReader(f) if row["Question"].strip()]


@pytest.mark.parametrize("path, at_least", [(TAFSIR_Q, 900), (BAYAN_Q, 500)])
def test_tafsir_questions_name_a_real_passage(path, at_least):
    """Every tafsir question says which passage answers it: an edition we import (and an ayah
    that edition's passages start at) or a Tafheem piece. A typo here would make it uncheckable."""
    rows = _sources(path)
    assert len(rows) >= at_least
    slugs = {e.slug for e in EDITIONS}
    pieces = {"intro"} | {f"fn{i}" for i in range(1, 11)}
    for row in rows:
        src = row["Source"]
        if row["Answer"] == "Not in library":
            assert src == ""
            continue
        where, _, at = src.partition("@")
        if where == "tafheem":
            assert at in pieces, src
        else:
            assert where in slugs and at in LABELS, src
    langs = {row["Language"] for row in rows}
    assert langs == {"English", "Urdu", "Roman Urdu", "Arabic"}


@pytest.mark.parametrize("name, at_least", [("tafsir-test.csv", 140), ("bayan-test.csv", 60)])
def test_tafsir_test_sets_are_separate_from_training(name, at_least):
    test = load_questions(QDIR / name)
    train = {normalize(q.text) for p in TRAIN_FILES + EXTRA_FILES for q in load_questions(p)}
    assert len(test) >= at_least
    assert not [q.text for q in test if normalize(q.text) in train]


def test_bayan_questions_all_come_from_bayan_ul_quran():
    rows = _sources(BAYAN_Q)
    assert {r["Source"].split("@")[0] for r in rows} == {"tafsir-bayan-ul-quran"}
    assert {r["Language"] for r in rows} == {"English", "Urdu", "Roman Urdu", "Arabic"}
    assert all(r["Notes"].startswith("Bayan:") and r["Split"] == "train" for r in rows)


def test_only_al_fatihah_is_in_the_question_files():
    for p in sorted(QDIR.glob("*.csv")):
        answers = {q.answer for q in load_questions(p)}
        assert answers <= set(LABELS), p.name  # load_questions would also refuse a Quls label


def test_every_study_request_has_a_study_word_and_questions_do_not_open_a_course():
    from pol.questions import apply_study_rule, is_course, study_cues
    cues = study_cues()
    for name in ("study-synthetic.csv", "study-test.csv"):
        qs = load_questions(QDIR / name)
        assert {q.answer for q in qs} == {"Course:quran", "Course:S1", "Course:tafsir",
                                          "Course:hadith"}
        for q in qs:  # else the app would never open the course the file asks for
            assert any(c in normalize(q.text) for c in cues), q.text
    ranking = [("Course:S1", 0.7), ("S1", 0.2), ("Course:quran", 0.05), ("Q1:1", 0.01)]
    # no study word: the surah's course gives its score to the whole surah
    assert apply_study_rule("What is Surah Fatiha about?", ranking) == [("S1", 0.7 + 0.2),
                                                                         ("Q1:1", 0.01)]
    assert apply_study_rule("I want to study Surah Fatiha", ranking) == ranking
    assert apply_study_rule("مجھے سورۃ الفاتحہ سیکھنی ہے", ranking)[0][0] == "Course:S1"
    assert not is_course("S1") and is_course("Course:hadith")
