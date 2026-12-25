import json

import pytest

from pol.hadith import (
    HadithError,
    HadithStore,
    basis_label,
    build,
    display_number,
    load_links,
    quoted_words,
    skeleton,
)
from pol.tafsir import TafsirStore

# Uthmani spelling (as in the library) vs ordinary spelling (as in hadith books)
AYAH = "ٱلۡحَمۡدُ لِلَّهِ رَبِّ ٱلۡعَٰلَمِينَ"
HADITH = "فَإِذَا قَالَ الْعَبْدُ الْحَمْدُ لِلَّهِ رَبِّ الْعَالَمِينَ قَالَ اللَّهُ حَمِدَنِي عَبْدِي"


def test_skeleton_ignores_spelling_differences():
    assert skeleton("ٱلۡعَٰلَمِينَ") == skeleton("الْعَالَمِينَ")
    assert skeleton("ٱلصِّرَٰطَ") == skeleton("الصِّرَاطَ")


def test_quote_found_and_not_found():
    assert quoted_words(HADITH, AYAH) == AYAH
    assert quoted_words("حديث عن الصلاة فقط", AYAH) is None


def test_display_number_uses_standard_muslim_numbers():
    assert display_number("muslim", "395.01") == "395"
    assert display_number("bukhari", 4474) == "4474"


def test_basis_labels():
    assert basis_label("quotes", "Al-Fatihah") == "It quotes this ayah"
    assert basis_label("surah", "Al-Falaq") == "It is about Surah Al-Falaq"
    assert basis_label("tafsir:tafsir-bayan-ul-quran", "x") == (
        "Dr. Israr Ahmad cites it in Bayan ul Quran")


def write_links(tmp_path, rows):
    p = tmp_path / "links.csv"
    lines = ["Target,Collection,Number,Basis,Key,Checked,Notes"] + rows
    p.write_text("\n".join(lines), encoding="utf-8")
    return p


@pytest.mark.parametrize("row, message", [
    ("Q2:1,bukhari,1,quotes,,,", "not in the app"),
    ("Q1:9,bukhari,1,quotes,,,", "not in the app"),
    ("Q1:2,nasai,1,quotes,,,", "unknown collection"),
    ("Q1:2,bukhari,1,feeling,,,", "unknown basis"),
    ("S1,bukhari,1,quotes,,,", "needs one ayah"),
    ("S1,bukhari,1,surah,,,", "needs a Key"),
])
def test_bad_link_rows_are_rejected(tmp_path, row, message):
    with pytest.raises(HadithError, match=message):
        load_links(write_links(tmp_path, [row]))


def hadith_file(number, text, book="Prayer"):
    return json.dumps({"metadata": {"section": {"4": book}},
                       "hadiths": [{"hadithnumber": number, "arabicnumber": "395.01",
                                    "text": text, "grades": [],
                                    "reference": {"book": 4, "hadith": 41}}]}).encode()


def fetch(url):
    lang = url.split("/editions/")[1].split("-")[0]
    return hadith_file(878, HADITH if lang == "ara" else f"{lang} text")


BQ = "Q1:{},muslim,878,tafsir:tafsir-bayan-ul-quran,{},,"
TAFSIR = TafsirStore({"editions": [
    {"slug": "tafsir-bayan-ul-quran", "name": "Bayan ul Quran", "scholar": "Dr. Israr Ahmad",
     "language": "ur", "kind": "full", "entries": [
         {"covers": ["Q1:2"], "text": "رسول اللہ نے فرمایا اَلْحَمْدُ لِلّٰہِ"},
         {"covers": ["Q1:3", "Q1:4"], "text": "both ayat"}]}]})


def test_build_proves_links_and_store_orders_ayah_before_surah(tmp_path):
    links = load_links(write_links(tmp_path, [
        "S1,muslim,878,surah,حمدني عبدي,,",
        "Q1:2,muslim,878,quotes,,,",
    ]))
    lib = build(links, fetch, {"Q1:2": AYAH}, TAFSIR)
    h = lib["hadith"]["muslim:878"]
    assert h["display_number"] == "395" and h["texts"]["en"] == "eng text"
    assert h["book_name"] == "Prayer" and len(h["files"]) == 3
    assert lib["links"][1]["proof"].startswith("The hadith quotes this ayah")
    [only] = HadithStore(lib).for_ayah("Q1:2")  # linked at both levels -> shown once, as ayah
    assert only["level"] == "ayah" and only["basis"] == "quotes"
    [surah_only] = HadithStore(lib).for_ayah("Q1:5")
    assert surah_only["level"] == "surah" and "files" not in surah_only


def test_failed_proofs_stop_the_build(tmp_path):
    bad_quote = load_links(write_links(tmp_path, ["Q1:3,muslim,878,quotes,,,"]))
    with pytest.raises(HadithError, match="does not quote"):
        build(bad_quote, fetch, {"Q1:3": "مَٰلِكِ يَوۡمِ ٱلدِّينِ"}, TAFSIR)
    grouped = load_links(write_links(tmp_path, [BQ.format(3, "both")]))
    with pytest.raises(HadithError, match="together"):
        build(grouped, fetch, {}, TAFSIR)
    missing = load_links(write_links(tmp_path, [BQ.format(2, "xyz")]))
    with pytest.raises(HadithError, match="not found"):
        build(missing, fetch, {}, TAFSIR)


def test_tafsir_citation_proof(tmp_path):
    links = load_links(write_links(tmp_path, [BQ.format(2, "الحمد لله")]))
    lib = build(links, fetch, {}, TAFSIR)
    assert lib["links"][0]["proof"].startswith("Cited in tafsir-bayan-ul-quran at Q1:2")
