"""Related ayat: each link needs proof, and the agent picks the ones closest to the question."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from test_agents import small_library

from pol.agents import AgentLibrary, question_language
from pol.questions import LABELS
from pol.related import (
    LINKS_CSV,
    TEXTS_JSON,
    build_related,
    find_quotes,
    hadith_quotes,
    letters,
    load_links,
    load_texts,
    make_texts,
    parse_ref,
    points_at,
    quran_letters,
)

ROOT = Path(__file__).parents[1]
JS = ROOT / "app" / "js"
# Al-Hijr 15:87 as quranenc prints it, and as Bayan ul Quran and Ibn Kathir quote it
HIJR_87 = "وَلَقَدۡ ءَاتَيۡنَٰكَ سَبۡعٗا مِّنَ ٱلۡمَثَانِي وَٱلۡقُرۡءَانَ ٱلۡعَظِيمَ"
BAYAN = "وَلَقَدْ اٰتَیْنٰکَ سَبْعًا مِّنَ الْمَثَانِیْ وَالْقُرْاٰنَ الْعَظِیْمَ"
IBN_KATHIR = "وَلَقَدْ ءاتَيْنَـكَ سَبْعًا مِّنَ الْمَثَانِي"
NISA_69 = "وَمَن يُطِعِ ٱللَّهَ وَٱلرَّسُولَ فَأُوْلَٰٓئِكَ مَعَ ٱلَّذِينَ أَنۡعَمَ ٱللَّهُ عَلَيۡهِم"


def test_references():
    assert parse_ref("15:87") == (15, 87, 87) and parse_ref("4:69-70") == (4, 69, 70)
    for bad in ("15", "115:1", "4:70-69", "Q15:87"):
        with pytest.raises(ValueError):
            parse_ref(bad)


def test_the_same_ayah_printed_three_ways_has_the_same_letters():
    assert letters(BAYAN) == letters(HIJR_87)
    assert letters(IBN_KATHIR) in letters(HIJR_87)


def test_a_quote_must_point_at_the_ayah_it_is_linked_to():
    assert points_at(BAYAN, 15, 87, 87, [HIJR_87])
    assert not points_at(BAYAN, 4, 69, 69, [NISA_69])  # the right words, the wrong ayah
    assert points_at("“If you count Allah's blessings” (14:34 and 16:18)", 14, 34, 34, [])
    assert points_at("(Those blessed) (4:69-70)", 4, 70, 70, [])
    assert not points_at("(Those blessed) (4:69)", 4, 70, 70, [])
    assert not points_at("مِّنَ", 15, 87, 87, [HIJR_87])  # too short to say which ayah
    # a pause sign some printings add inside a quote (ط) is not part of the ayah's words
    assert points_at("یَسْءَلُوْنَکَ عَنِ الرُّوْحِ ط قُلِ الرُّوْحُ", 17, 85, 85,
                     ["وَيَسۡـَٔلُونَكَ عَنِ ٱلرُّوحِۖ قُلِ ٱلرُّوحُ مِنۡ أَمۡرِ رَبِّي"])


PASSAGES = {
    "bayan|Q1:1": {"text": f"سورة الحجر میں ایک آیت آئی ہے : {BAYAN} یعنی فاتحہ۔", "name": "Bayan",
                   "scholar": "Dr. Israr Ahmad", "language": "ur", "covers": ["Q1:1"]},
    "ik|Q1:7": {"text": f"Allah said, {NISA_69} (4:69). The path of those blessed.",
                "name": "Ibn Kathir", "scholar": "Ibn Kathir", "language": "en",
                "covers": ["Q1:7"]},
}
TEXTS = {"source": {}, "surahs": {"15": {"name": "Al-Hijr"}, "4": {"name": "An-Nisa"}},
         "ayat": {"15:87": {"ar": HIJR_87, "ur": "سات آیتیں", "en": "seven oft-repeated"},
                  "4:69": {"ar": NISA_69, "ur": "انعام", "en": "those Allah has blessed"}}}


def row(target, ayah, proof, quote, why="why"):
    return {"Target": target, "Ayah": ayah, "Relation": why, "Proof": proof, "Quote": quote}


def test_only_links_with_proof_are_kept():
    rows = [row("S1", "15:87", "bayan@Q1:1", BAYAN, "names Al-Fatihah"),
            row("Q1:7", "4:69", "ik@Q1:7", NISA_69[:40]),
            row("Q1:7", "4:69", "ik@Q1:7", "words that are not in the passage"),
            row("S1", "4:69", "bayan@Q1:1", BAYAN),  # quoted, but it is 15:87
            row("S1", "15:87", "missing@Q1:1", BAYAN),
            row("S1", "2:255", "bayan@Q1:1", BAYAN)]  # no text for this ayah
    out, problems = build_related(rows, PASSAGES, TEXTS, {"Q15:87": "TANZIL TEXT"})
    assert [(x["target"], x["ref"]) for x in out["links"]] == [("S1", "15:87"), ("Q1:7", "4:69")]
    assert len(problems) == 4
    hijr = out["links"][0]["proofs"][0]
    text = PASSAGES["bayan|Q1:1"]["text"]
    assert text[hijr["start"]:hijr["end"]] == BAYAN
    assert len(text[:hijr["start"]].encode("utf-16-le")) // 2 == hijr["start16"]
    assert out["ayat"]["15:87"]["ar"] == "TANZIL TEXT" and out["ayat"]["15:87"]["ar_source"] == \
        "Tanzil"  # Tanzil's Arabic, as for every ayah in the app, when the library has it
    assert out["ayat"]["4:69"]["ar_source"] == "quranenc"
    assert out["counts"] == {"S1": 1, "Q1:7": 1}


def test_the_links_file_names_real_ayat_with_texts():
    rows = load_links(LINKS_CSV)
    texts = load_texts(TEXTS_JSON)
    assert len({(r["Target"], r["Ayah"]) for r in rows}) >= 50
    assert {r["Target"] for r in rows} == {lab for lab in LABELS if lab[0] in "QS"}
    for r in rows:
        s, a1, a2 = parse_ref(r["Ayah"])
        assert s != 1, r  # other surahs: Al-Fatihah's own ayat are not "related"
        for a in range(a1, a2 + 1):
            t = texts["ayat"][f"{s}:{a}"]
            assert t["ar"] and t["ur"] and t["en"]
        assert r["Relation"].strip() and r["Quote"].strip()
        # each quote points at its ayah; that it is in the tafsir passage is checked on build
        assert points_at(r["Quote"], s, a1, a2, [texts["ayat"][f"{s}:{a}"]["ar"]
                                                 for a in range(a1, a2 + 1)]), r


LIBRARY = ROOT / "data" / "library" / "tafsir.json"


@pytest.mark.skipif(not LIBRARY.exists(), reason="needs the tafsir library (import_tafsir.py)")
def test_every_proof_is_in_the_real_tafsir_passage():
    lib = json.loads(LIBRARY.read_text(encoding="utf-8"))
    passages = {f"{e['slug']}|{en['covers'][0]}": {"text": en["text"], "name": e["slug"],
                                                     "scholar": "", "language": "",
                                                     "covers": en["covers"]}
                for e in lib["editions"] for en in e["entries"]}
    _, problems = build_related(load_links(), passages, load_texts())
    assert problems == []


def related_library(tmp_path):
    details, agents, spec, model = small_library(tmp_path)
    passages = {"x-book|Q1:7": {"text": f"The blessed are {NISA_69} (4:69) and more.",
                                "name": "X Book", "scholar": "Mufti X", "language": "en",
                                "covers": ["Q1:7"]},
                "bayan|Q1:1": PASSAGES["bayan|Q1:1"]}
    texts = {**TEXTS, "ayat": {**TEXTS["ayat"],
                               "5:77": {"ar": "قُلۡ يَٰٓأَهۡلَ ٱلۡكِتَٰبِ لَا تَغۡلُواْ فِي دِينِكُمۡ",
                                        "ur": "غلو نہ کرو",
                                        "en": "do not exaggerate in your religion"}},
             "surahs": {**TEXTS["surahs"], "5": {"name": "Al-Ma'idah"}}}
    passages["x-book|Q1:7"]["text"] += " Do not exaggerate: قُلۡ يَٰٓأَهۡلَ ٱلۡكِتَٰبِ لَا تَغۡلُواْ"
    rows = [row("Q1:7", "4:69", "x-book@Q1:7", NISA_69, "those Allah has blessed"),
            row("Q1:7", "5:77", "x-book@Q1:7", "قُلۡ يَٰٓأَهۡلَ ٱلۡكِتَٰبِ لَا تَغۡلُواْ",
                "those astray exaggerate"),
            row("S1", "15:87", "bayan@Q1:1", BAYAN, "the seven oft-repeated")]
    related, problems = build_related(rows, passages, texts)
    assert problems == []
    return details, agents, spec, model, related


def test_the_agent_brings_the_related_ayat_of_the_answer_closest_first(tmp_path):
    details, agents, spec, model, related = related_library(tmp_path)
    lib = AgentLibrary(details, agents, spec, related)
    a = lib.answer("Who are those Allah has blessed?", [("Q1:7", 0.9)], 0.1, "en")
    assert [x.ref for x in a.related] == ["4:69", "5:77"]
    a = lib.answer("Why do they exaggerate in religion?", [("Q1:7", 0.9)], 0.1, "en")
    assert a.related[0].ref == "5:77"
    assert [x.ref for x in lib.answer("x", [("S1", 0.9)], 0.1, "en").related] == ["15:87"]
    assert lib.answer("joke", [("Q1:7", 0.01)], 0.1, "en").related == []  # Not in library
    assert AgentLibrary(details, agents, spec).answer("x", [("Q1:7", 0.9)], 0.1).related == []


NODE = r"""
const fs = require('fs');
const core = require(process.argv[2]); const ag = require(process.argv[3]);
const d = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'));
const lib = new ag.Library(d.details, d.agents, new core.ModelA(d.spec), d.related);
console.log(JSON.stringify(d.cases.map(c =>
  lib.answer(c.q, c.top.map(([label, score]) => ({label, score})), c.min, c.lang)
    .related.map(x => [x.ref, x.score]))));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
def test_the_phone_picks_the_same_related_ayat(tmp_path):
    details, agents, spec, model, related = related_library(tmp_path)
    lib = AgentLibrary(details, agents, spec, related)
    asks = [("Who are those Allah has blessed?", "Q1:7"), ("ghuluw kya hai", "Q1:7"),
            ("سبع مثانی", "S1"), ("ayah 7", "Q1:7")]
    cases = [{"q": q, "top": [[lab, 0.9]], "min": 0.1, "lang": question_language(q)}
             for q, lab in asks]
    (tmp_path / "d.json").write_text(json.dumps({"spec": spec, "details": details,
                                                 "agents": agents, "related": related,
                                                 "cases": cases}, ensure_ascii=False),
                                     encoding="utf-8")
    (tmp_path / "run.js").write_text(NODE, encoding="utf-8")
    out = subprocess.run(["node", str(tmp_path / "run.js"), str(JS / "pol-core.js"),
                          str(JS / "pol-agents.js"), str(tmp_path / "d.json")],
                         capture_output=True, text=True, check=True)
    for c, j in zip(cases, json.loads(out.stdout), strict=True):
        a = lib.answer(c["q"], [tuple(t) for t in c["top"]], c["min"], c["lang"])
        assert [[x.ref, x.score] for x in a.related] == j


def test_find_quotes_finds_the_ayah_a_passage_quotes():
    texts = json.loads(Path("data/raw/related-ayat.json").read_text(encoding="utf-8"))["ayat"]
    quran = [{"id": 15, "verses": [{"id": 86, "text": texts["15:87"]["ar"][::-1]},
                                   {"id": 87, "text": texts["15:87"]["ar"]}]},
             {"id": 4, "verses": [{"id": 69, "text": texts["4:69"]["ar"]}]}]
    passage = ("اسی لیے اسے سبع مثانی کہا گیا، جیسا کہ فرمایا: "
               + texts["15:87"]["ar"] + " (الحجر)۔ یہ سورت نماز کی ہر رکعت میں پڑھی جاتی ہے۔")
    found = find_quotes(passage, quran)
    assert [r for r, _, _ in found] == ["15:87"]
    ref, quote, at = found[0]
    assert passage[at:at + len(quote)] == quote
    assert points_at(quote, 15, 87, 87, [texts["15:87"]["ar"]])
    assert find_quotes("یہ سورت نماز کی ہر رکعت میں پڑھی جاتی ہے۔", quran) == []


def test_make_texts_keeps_only_the_linked_ayat():
    ch = {"name": "الحجر", "transliteration": "Al-Hijr", "translation": "The Rocky Tract",
          "total_verses": 99, "verses": [{"id": n, "text": f"ar{n}", "translation": f"en{n}"}
                                         for n in range(1, 100)]}
    ur = {**ch, "verses": [{**v, "translation": f"ur{v['id']}"} for v in ch["verses"]]}
    pad = [{"verses": []}] * 14
    out = make_texts([{"Ayah": "15:87-88"}], {"en": pad + [ch], "ur": pad + [ur]})
    assert out["surahs"] == {"15": {"name": "Al-Hijr", "arabic_name": "الحجر",
                                    "meaning": "The Rocky Tract", "ayat": 99}}
    assert out["ayat"] == {"15:87": {"ar": "ar87", "en": "en87", "ur": "ur87"},
                           "15:88": {"ar": "ar88", "en": "en88", "ur": "ur88"}}


def test_hadith_quotes_finds_where_a_tafsir_quotes_a_hadith():
    hadith = {"bukhari:756": {"texts": {"ar": "عَنْ عُبَادَةَ بْنِ الصَّامِتِ، أَنَّ رَسُولَ اللَّهِ صلى"
                                           " الله عليه وسلم قَالَ لاَ صَلاَةَ لِمَنْ لَمْ يَقْرَأْ"
                                           " بِفَاتِحَةِ الْكِتَابِ"}},
              "muslim:1": {"texts": {"ar": "قَالَ رَسُولُ اللَّهِ صلى الله عليه وسلم الْحَمْدُ"
                                         " لِلَّهِ رَبِّ الْعَالَمِينَ"}}}
    bayan = ("حضرت عبادہ بن صامت رض سے مروی ہے کہ رسول اللہ ﷺ نے فرمایا : لاَ صَلَاۃَ لِمَنْ لَّمْ"
             " یَقْرَأْ بِفَاتِحَۃِ الْکِتَابِ یعنی جو شخص نماز میں سورة الفاتحہ نہیں پڑھتا")
    passages = {
        "bayan|Q1:1": {"text": bayan, "name": "Bayan ul Quran", "scholar": "Dr Israr Ahmad",
                       "language": "ur", "covers": ["Q1:1"]},
        # only "the Messenger of Allah said" and an ayah: not enough to say which hadith
        "other|Q1:2": {"text": "قَالَ رَسُولُ اللَّهِ صلى الله عليه وسلم الْحَمْدُ لِلَّهِ رَبِّ"
                               " الْعَالَمِينَ", "name": "X", "scholar": "Y", "language": "ar",
                       "covers": ["Q1:2"]}}
    quran = quran_letters({"Q1:2": "الْحَمْدُ لِلَّهِ رَبِّ الْعَالَمِينَ"})
    out = hadith_quotes(passages, hadith, quran)
    assert list(out) == ["bukhari:756"]
    (q,) = out["bukhari:756"]
    assert q["passage"] == "bayan|Q1:1" and bayan[q["start"]:q["end"]] == q["quote"]
    assert q["quote"].startswith("لاَ صَلَاۃَ") and q["quote"].endswith("الْکِتَابِ")
