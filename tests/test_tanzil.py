"""Brick 1 tests: these define what "done" means for the Qur'an library importer.

Run them with:  pytest -v
They fail until you implement src/pol/library/tanzil.py. Make them pass one by one.
"""

import json
from pathlib import Path

import pytest

from pol.library.tanzil import (
    Ayah,
    LibraryError,
    fingerprint,
    load_tanzil,
    parse_line,
    save_library,
    validate,
)

FIXTURE = Path(__file__).parent / "fixtures" / "tanzil_sample.txt"
REAL_FILE = Path(__file__).parents[1] / "data" / "raw" / "quran-uthmani.txt"


# ---------- parse_line: one line in, one Ayah (or None) out ----------

def test_parse_line_builds_an_ayah():
    ayah = parse_line("112|1|some text here")
    assert ayah == Ayah(id="Q112:1", surah=112, ayah=1, text="some text here")


def test_parse_line_strips_the_newline():
    assert parse_line("1|1|abc\n").text == "abc"


SKIPPED_LINES = ["", "   ", "\n", "# licence notice", "#=====", "  # indented comment"]


@pytest.mark.parametrize("line", SKIPPED_LINES)
def test_parse_line_skips_blank_and_comment_lines(line):
    assert parse_line(line) is None


@pytest.mark.parametrize("line", ["1|x|text", "abc", "1|2", "0|1|text", "1|0|text", "1|1|   "])
def test_parse_line_rejects_broken_lines(line):
    with pytest.raises(LibraryError):
        parse_line(line)


# ---------- load_tanzil: a whole file ----------

def test_load_reads_every_ayah_in_order():
    ayat = load_tanzil(FIXTURE)
    assert [a.id for a in ayat] == ["Q1:1", "Q1:2", "Q2:1", "Q2:2", "Q2:3"]


def test_load_keeps_text_exactly():
    ayat = load_tanzil(FIXTURE)
    assert ayat[3].text == "zeta eta theta"


# ---------- validate: the safety checks ----------

def test_validate_accepts_the_expected_counts():
    validate(load_tanzil(FIXTURE), expected_surahs=2, expected_ayat=5)


def test_validate_rejects_wrong_ayah_count():
    with pytest.raises(LibraryError, match="ayat"):
        validate(load_tanzil(FIXTURE), expected_surahs=2, expected_ayat=6)


def test_validate_rejects_wrong_surah_count():
    with pytest.raises(LibraryError, match="surah"):
        validate(load_tanzil(FIXTURE), expected_surahs=3, expected_ayat=5)


def test_validate_rejects_duplicate_ids():
    ayat = load_tanzil(FIXTURE)
    with pytest.raises(LibraryError, match="duplicate"):
        validate(ayat + [ayat[0]], expected_surahs=2, expected_ayat=6)


def test_validate_rejects_a_gap_in_numbering():
    ayat = [a for a in load_tanzil(FIXTURE) if a.id != "Q2:2"]
    with pytest.raises(LibraryError, match="gap"):
        validate(ayat, expected_surahs=2, expected_ayat=4)


# ---------- fingerprint: prove the source never changed ----------

def test_fingerprint_is_a_sha256_hex_string():
    fp = fingerprint(FIXTURE)
    assert len(fp) == 64 and all(c in "0123456789abcdef" for c in fp)


def test_fingerprint_changes_when_one_letter_changes(tmp_path):
    copy = tmp_path / "changed.txt"
    copy.write_bytes(FIXTURE.read_bytes().replace(b"alpha", b"alphA"))
    assert fingerprint(copy) != fingerprint(FIXTURE)


# ---------- save_library: the output file ----------

def test_save_library_writes_source_and_ayat(tmp_path):
    out = tmp_path / "quran.json"
    save_library(load_tanzil(FIXTURE), out, source_file=FIXTURE)
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["source"]["name"] == "Tanzil Quran Text (Uthmani)"
    assert data["source"]["sha256"] == fingerprint(FIXTURE)
    assert data["ayat"][0] == {"id": "Q1:1", "surah": 1, "ayah": 1, "text": "alpha beta"}
    assert len(data["ayat"]) == 5


def test_save_library_keeps_arabic_readable(tmp_path):
    out = tmp_path / "quran.json"
    save_library([Ayah(id="Q1:1", surah=1, ayah=1, text="بِسْمِ")], out, source_file=FIXTURE)
    assert "بِسْمِ" in out.read_text(encoding="utf-8")  # not escaped as \u0628...


# ---------- the real file (runs once you download it) ----------

@pytest.mark.skipif(
    not REAL_FILE.exists(), reason="download quran-uthmani.txt from tanzil.net into data/raw/"
)
def test_real_tanzil_file_is_complete():
    ayat = load_tanzil(REAL_FILE)
    validate(ayat)  # defaults: 114 surahs, 6,236 ayat
    assert ayat[0].id == "Q1:1" and ayat[-1].id == "Q114:6"
