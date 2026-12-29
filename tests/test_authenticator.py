"""The hadith checker. The texts here are made up (not hadith): hadith text is never typed."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from pol.authenticator import (
    RAW,
    Authenticator,
    agreement,
    chain,
    edits,
    grade_kind,
    parse_reference,
    roman_sound,
    sound,
    sound_ok,
    weight,
    words,
    write_bundle,
)

JS = Path(__file__).parents[1] / "app" / "js"


def rec(book, number, ar, en="", ur="", grades=(), display=None):
    return {"id": f"{book}:{number}", "book": book, "number": str(number),
            "display": str(display or number), "chapter": 1, "section": "A book",
            "in_book": int(number), "grades": [list(g) for g in grades], "ar": ar, "en": en,
            "ur": ur}


SHORT = "حَدَّثَنَا زَيْدٌ، عَنْ عَمْرٍو، عَنِ النَّبِيِّ قَالَ: الْكِتَابُ الْأَحْمَرُ فَوْقَ الطَّاوِلَةِ الْخَشَبِيَّةِ"
RECORDS = [
    rec("bukhari", 1, SHORT, "Narrated Amr: The red book is on the wooden table."),
    rec("abudawud", 7, "حدثنا بكر عن خالد عن النبي قال الكتاب الاحمر فوق الطاولة الخشبية",
        "The red book is on the wooden table.",
        grades=[("Al-Albani", "Sahih"), ("Zubair Ali Zai", "Isnaad Daif")]),
    rec("tirmidhi", 9, "حدثنا سعد عن النبي قال الكتاب الاحمر فوق الطاولة الخشبية وبجانبه قلم ازرق "
        "طويل ومصباح قديم ونافذة مفتوحة على حديقة واسعة",
        "The red book is on the wooden table, with a long blue pen.",
        grades=[("Al-Albani", "Daif")]),
    rec("muslim", 878, "حدثنا علي عن النبي قال الشمس تشرق من جهة الجبل البعيد كل صباح",
        "The sun rises behind the far mountain every morning.", display="395"),
    rec("nasai", 3, "حدثنا عمر عن النبي قال المطر ينزل على المدينة الكبيرة في الشتاء",
        "Rain falls on the big city in winter.", grades=[("Al-Albani", "Mawdu")]),
]


def test_words_are_written_one_way():
    assert words("الْكِتَابُ الأَحْمَرُ") == words("الكتاب الاحمر") == ["الكتاب", "الاحمر"]
    assert words("کتاب ہے ی") == ["كتاب", "هي"]  # Urdu letters folded, one-letter words left out
    assert words("Allah's Qur'an, (ﷺ) said!") == ["allahs", "quran", "said"]
    assert weight(0) == 17 and weight(300) == 9 and weight(30000) == 3


@pytest.mark.parametrize("q, ref", [
    ("Abu Dawud 604", ("abudawud", "604")), ("ابو داؤد ۶۰۴", ("abudawud", "604")),
    ("bukhari:756", ("bukhari", "756")), ("Sahih Muslim 395", ("muslim", "395")),
    ("صحیح بخاری 4474", ("bukhari", "4474")), ("nawawi 1", ("nawawi", "1")),
    ("sunan an-nasai 921", ("nasai", "921"))])
def test_references(q, ref):
    assert parse_reference(q) == ref


def test_no_reference_in_a_text():
    assert parse_reference("The imam is appointed only to be followed") is None
    assert parse_reference("Muslim 3 and 4") is None


def test_grades_are_counted_not_judged():
    assert [grade_kind(g) for g in ("Sahih", "Hasan Sahih", "Isnaad Daif", "Mawdu", "Munkar",
                                    "Mursal", "Sahih Lighairihi")] == \
        ["accepted", "accepted", "not", "not", "not", "other", "accepted"]
    a = agreement(RECORDS[1])
    assert (a["accepted"], a["counted"], a["score"], a["verdict"]) == (1, 2, 5.0, "differ")
    assert "chain" in a["notes"]
    b = agreement(RECORDS[0])  # Bukhari: the book's own grade
    assert b["rows"][0]["book"] and (b["score"], b["verdict"]) == (10.0, "accept")
    m = agreement(RECORDS[4])
    assert (m["score"], m["verdict"]) == (0.0, "weak")
    assert agreement(rec("nawawi", 1, "x"))["score"] is None


def test_the_chain_as_written():
    c = chain(SHORT, "Narrated Amr: The red book")
    assert c == {"narrators": ["زيد", "عمرو"], "companion": "Amr"}


def test_check_finds_grades_and_counts_only_the_same_hadith():
    a = Authenticator(RECORDS)
    r = a.check("الكتاب الأحمر فوق الطاولة الخشبية")
    assert r["kind"] == "text" and r["results"][0]["id"] == "bukhari:1"
    also = {x["id"]: x for x in r["also"]}
    assert also["abudawud:7"]["same"] and not also["tirmidhi:9"]["same"]  # longer: not the same
    f = r["final"]  # Bukhari's own grade + Abu Dawud's two; not the longer weak one
    assert (f["accepted"], f["counted"], f["score"]) == (2, 3, 6.7)
    assert f["refs"] == ["Sahih al-Bukhari 1", "Sunan Abi Dawud 7"]
    ref = a.check("Muslim 395")  # the number people quote, not the API's 878
    assert ref["kind"] == "reference" and ref["results"][0]["id"] == "muslim:878"
    assert a.check("Muslim 396")["kind"] == "none"
    assert a.check("the red")["kind"] == "short"
    assert a.check("قطار سريع يمر عبر النفق الطويل")["kind"] == "none"
    en = a.check("Rain falls on the big city in winter")
    assert en["results"][0]["id"] == "nasai:3" and en["final"]["verdict"] == "weak"


@pytest.mark.parametrize("script, lang, roman", [
    ("الكتاب الاحمر", "ar", "al-kitabul ahmar"),  # al- before a moon letter is said
    ("الشمس", "ar", "ash-shams"),  # before a sun letter it is not: one sh, said twice
    ("النور", "ar", "an-noor"),
    ("كتاب میز پر ہے", "ur", "kitab mez par hai"),
    ("دیکھا", "ur", "dekha"),  # کھ is one sound in Urdu
    ("ٹھنڈا", "ur", "thanda"),
])
def test_both_scripts_sound_the_same(script, lang, roman):
    assert sound(script, lang) == roman_sound(roman, lang) != ""


def test_close_enough_by_sound():
    assert edits("abc", "xxabcxx") == 0 and edits("abd", "xxabcxx") == 1
    assert not sound_ok(7, 0) and sound_ok(8, 0) and not sound_ok(8, 1)  # short: exact only
    assert sound_ok(10, 1) and sound_ok(23, 3) and not sound_ok(23, 4)


def test_check_finds_a_hadith_written_in_roman_letters():
    a = Authenticator(RECORDS)
    r = a.check("al-kitabul ahmaru fawqat tawilatil khashabiyyah")
    assert r["kind"] == "text" and r["by"] == "sound" and r["results"][0]["id"] == "bukhari:1"
    assert {x["id"]: x["same"] for x in r["also"]}["abudawud:7"]
    assert a.check("الكتاب الأحمر فوق الطاولة الخشبية")["by"] == "words"
    assert a.check("al kitab ahmar")["kind"] == "short"  # too few sounds to pick one
    assert a.check("qitarun sariun yamurru fin nafaqit tawil")["kind"] == "none"


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
def test_phone_gives_the_same_answers(tmp_path):
    a = Authenticator(RECORDS)
    write_bundle(RECORDS, tmp_path)
    qs = ["الكتاب الأحمر فوق الطاولة الخشبية", "Muslim 395", "Muslim 396", "the red",
          "Rain falls on the big city in winter", "the red book is on the wooden table",
          "الشمس تشرق من جهة الجبل", "abu dawud 7", "قطار سريع يمر عبر النفق الطويل",
          "al-kitabul ahmaru fawqat tawilatil khashabiyyah", "al kitab ahmar",
          "ash-shamsu tashruqu min jihatil jabal", "qitarun sariun yamurru fin nafaqit tawil"]
    (tmp_path / "q.json").write_text(json.dumps(qs, ensure_ascii=False), encoding="utf-8")
    script = """
const fs = require("fs"), path = require("path");
const A = require(process.argv[2]), dir = process.argv[3];
const qs = JSON.parse(fs.readFileSync(process.argv[4], "utf8"));
const a = new A.Authenticator(async n => JSON.parse(fs.readFileSync(path.join(dir, n), "utf8")));
(async () => { const out = []; for (const q of qs) out.push(await a.check(q));
  console.log(JSON.stringify(out)); })();
"""
    (tmp_path / "run.js").write_text(script, encoding="utf-8")
    out = subprocess.run(["node", str(tmp_path / "run.js"), str(JS / "pol-authenticator.js"),
                          str(tmp_path / "books"), str(tmp_path / "q.json")],
                         capture_output=True, text=True, check=True)
    for q, j in zip(qs, json.loads(out.stdout), strict=True):
        assert json.loads(json.dumps(a.check(q), ensure_ascii=False)) == j, q


@pytest.mark.skipif(not any(RAW.glob("ara-*.min.json")), reason="the 9 books are not downloaded")
def test_real_books():
    a = Authenticator.load()
    r = a.check("Abu Dawud 604")
    assert r["final"]["score"] == 10.0 and r["results"][0]["chain"]["narrators"]
    assert a.check("Tirmidhi 311")["final"]["verdict"] == "differ"
