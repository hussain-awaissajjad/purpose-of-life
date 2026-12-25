import json
import shutil
import subprocess
from pathlib import Path

import pytest

from pol.agents import (
    AgentLibrary,
    Excerpt,
    Vectorizer,
    build_agents,
    question_language,
    split_sections,
)
from pol.mobile import export_model_a
from pol.models import TfidfModel

JS = Path(__file__).parents[1] / "app" / "js"

LONG_URDU = " ".join(f"یہ جملہ نمبر {i} ہے اور اس میں کچھ باتیں ہیں۔" for i in range(80))
ENGLISH = ("The Key to the Straight Path\n" + "A book alone is not enough to train a person. " * 30
           + "\nThe conclusion\n" + "Two things are needed: the Book and the men of Allah. " * 20)


def test_sections_keep_every_letter_in_order():
    for text in (LONG_URDU, ENGLISH, "short"):
        spans = split_sections(text)
        assert spans[0][0] == 0
        assert all(a < b for a, b in spans)
        assert all(spans[i][1] <= spans[i + 1][0] for i in range(len(spans) - 1))
        joined = "".join(text[a:b] for a, b in spans)
        assert joined.replace(" ", "").replace("\n", "") == text.replace(" ", "").replace("\n", "")


def test_one_long_urdu_block_is_cut_at_sentence_ends():
    spans = split_sections(LONG_URDU)
    assert len(spans) > 2
    assert all(LONG_URDU[b - 1] == "۔" for a, b in spans[:-1])
    assert all(b - a <= 1400 for a, b in spans)


def test_a_heading_starts_a_new_section():
    starts = [ENGLISH[a:a + 14] for a, _ in split_sections(ENGLISH)]
    assert "The conclusion" in starts


def test_question_language():
    assert question_language("why rahim after rahman") == "en"
    assert question_language("رحمٰن کے بعد رحیم کیوں؟") == "ur"
    assert question_language("لماذا جاء الرحيم بعد الرحمن؟") == "ar"


# ---------------------------------------------------------------- a small library
QUESTIONS = [
    ("Why Rahim after Rahman?", "Q1:3", "tafheem@fn4", "two names of mercy"),
    ("رحمٰن کے بعد رحیم کیوں؟", "Q1:3", "tafheem@fn4", "two names of mercy"),
    ("لماذا جاء الرحيم بعد الرحمن؟", "Q1:3", "tafheem@fn4", "two names of mercy"),
    ("Why do we need ayah 7 after ayah 6?", "Q1:7", "x-book@Q1:7", "a book alone is not enough"),
    ("ساتویں آیت کی کیا ضرورت ہے؟", "Q1:7", "x-book@Q1:7", "a book alone is not enough"),
    ("Is a book alone enough to train a person?", "Q1:7", "x-book@Q1:7",
     "a book alone is not enough"),
    ("What does guidance mean?", "Q1:6", "x-book@Q1:6", "guidance"),
    ("Who is the Lord of the worlds?", "Q1:2", "y-short@Q1:2", "lord"),
    ("Tell me a joke", "Not in library", "", ""),
]


def small_library(tmp_path):
    texts = [q for q, *_ in QUESTIONS] + ["Sirat kya hai", "path straight guide"]
    labels = [a for _, a, *_ in QUESTIONS] + ["Q1:6", "Q1:6"]
    model = TfidfModel().fit(texts, labels)
    spec = export_model_a(model)
    csv_path = tmp_path / "q.csv"
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        f.write("Question,Language,Answer,Writer,Split,Checked,Notes,Source\n")
        for q, a, src, note in QUESTIONS:
            f.write(f'"{q}",English,{a},t,train,,"{note}",{src}\n')
    passages = {
        "x-book|Q1:7": {"text": ENGLISH, "name": "X Book", "scholar": "Mufti X", "language": "en",
                        "covers": ["Q1:7"], "kind": "full"},
        "x-book|Q1:6": {"text": "Guidance means being shown the way and walked along it.",
                        "name": "X Book", "scholar": "Mufti X", "language": "en",
                        "covers": ["Q1:6"], "kind": "full"},
        "y-short|Q1:2": {"text": "The Lord of all the worlds is Allah.", "name": "Y",
                         "scholar": "Y", "language": "en", "covers": ["Q1:2"], "kind": "short"},
    }
    notes = {"fn4": {"text": "رحمٰن کے بعد رحیم کا اضافہ\nمبالغہ", "target": "Q1:3",
                     "name": "Tafheem ul Quran · Note 4", "scholar": "Maududi"},
             "fn9": {"text": "یہ اس سیدھے راستے کی تعریف ہے", "target": "Q1:7",
                     "name": "Tafheem ul Quran · Note 9", "scholar": "Maududi"}}
    agents = build_agents(passages, notes, Vectorizer(spec), csv_path)
    hadith = {"muslim:878": {"id": "muslim:878", "collection_name": "Sahih Muslim",
                             "display_number": "395",
                             "texts": {"ar": "قسمت الصلاة بيني وبين عبدي", "en": "Rahim Rahman"}}}
    links = {"hadith": [{"id": "muslim:878", "level": "ayah", "basis": "quotes", "proof": "p",
                         "why": "It quotes this ayah"}]}
    details = {"passages": {k: p["text"] for k, p in passages.items()}, "hadith": hadith,
               "ayat": {f"Q1:{i}": links for i in range(1, 8)}, "surahs": {}}
    return details, agents, spec, model


def test_each_agent_brings_exact_passages(tmp_path):
    details, agents, spec, model = small_library(tmp_path)
    assert agents["unknown_sources"] == [] and len(agents["topics"]) == 4
    key_section = agents["topics"][1]
    a, b = agents["passages"]["x-book|Q1:7"]["sections_py"][key_section["s"]]
    assert "book alone" in ENGLISH[a:b]  # anchored to the section that says it
    lib = AgentLibrary(details, agents, spec)
    q = "rahman ke baad raheem kyun"
    a = lib.answer(q, model.rank([q])[0][:3], 0.0, "en")
    assert a.router.label == "Q1:3" and a.problems == []
    tafheem, tafsir, hadith = a.results
    assert tafheem.items[0].source == "tafheem|fn4"  # Maududi's note on this ayah comes first
    for e in tafheem.items + tafsir.items:
        assert lib.texts[e.source][e.start:e.end] == e.text
    assert [h.name for h in hadith.items] in ([], ["Sahih Muslim 395"])


def test_a_question_in_another_language_finds_the_section_through_the_bank(tmp_path):
    details, agents, spec, model = small_library(tmp_path)
    lib = AgentLibrary(details, agents, spec)
    q = "ayat 7 ki kya zaroorat, ayat 6 kafi nahi?"
    a = lib.answer(q, [("Q1:7", 0.8), ("Q1:6", 0.1), ("Q1:2", 0.05)], 0.1, "en")
    [best] = a.results[1].items[:1]
    assert best.source == "x-book|Q1:7"
    assert "book alone" in best.text  # the section the training questions were anchored to


def test_the_router_stops_the_agents_for_not_in_library(tmp_path):
    details, agents, spec, _ = small_library(tmp_path)
    lib = AgentLibrary(details, agents, spec)
    a = lib.answer("Tell me a joke", [("Not in library", 0.9), ("Q1:2", 0.05)], 0.1, "en")
    assert a.router.kind == "none" and a.results == []
    low = lib.answer("x", [("Q1:2", 0.05), ("Q1:3", 0.04)], 0.1, "en")
    assert low.router.label == "Not in library"


def test_the_checker_removes_anything_that_is_not_the_stored_text(tmp_path):
    details, agents, spec, model = small_library(tmp_path)
    lib = AgentLibrary(details, agents, spec)
    a = lib.answer("Why Rahim after Rahman?", model.rank(["Why Rahim after Rahman?"])[0][:3],
                   0.0, "en")
    good = a.results[0].items[0]
    bad = good.model_copy(update={"text": good.text + " (added by an AI)"})
    made_up = Excerpt(agent="tafsir", source="no-such|Q1:1", name="?", scholar="?",
                      language="en", covers=["Q1:1"], section=0, start=0, end=3, text="abc",
                      score=1.0)
    results, problems = lib.check([a.results[0].model_copy(update={"items": [good, bad,
                                                                              made_up]})])
    assert results[0].items == [good] and len(problems) == 2


NODE = r"""
const fs = require('fs');
const core = require(process.argv[2]); const ag = require(process.argv[3]);
const d = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'));
const model = new core.ModelA(d.spec);
const lib = new ag.Library(d.details, d.agents, model);
console.log(JSON.stringify(d.cases.map(c => {
  const a = lib.answer(c.q, c.top.map(([label, score]) => ({label, score})), c.min, c.lang);
  return [a.router.label].concat(
    a.results.flatMap(r => r.items.map(e => [e.agent, e.source, e.section, e.score, e.text])));
})));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
def test_phone_agents_give_the_same_passages_as_python(tmp_path):
    details, agents, spec, model = small_library(tmp_path)
    lib = AgentLibrary(details, agents, spec)
    asks = ["rahman ke baad raheem kyun", "ayah 7 after ayah 6?", "guidance meaning",
            "لماذا الرحيم", "Lord of the worlds", "qwerty"]
    cases = [{"q": q, "top": [[lab, float(s)] for lab, s in model.rank([q])[0][:3]],
              "min": 0.0, "lang": question_language(q)} for q in asks]
    course = [["Course:S1", 0.7], ["Q1:3", 0.2], ["Course:quran", 0.05]]
    cases += [{"q": q, "top": course, "min": 0.1, "lang": "en"}  # the study rule, both sides
              for q in ("Why Rahim after Rahman?", "I want to study Surah Fatiha")]
    (tmp_path / "d.json").write_text(json.dumps({"spec": spec, "details": details,
                                                 "agents": agents, "cases": cases},
                                                ensure_ascii=False), encoding="utf-8")
    (tmp_path / "run.js").write_text(NODE, encoding="utf-8")
    out = subprocess.run(["node", str(tmp_path / "run.js"), str(JS / "pol-core.js"),
                          str(JS / "pol-agents.js"), str(tmp_path / "d.json")],
                         capture_output=True, text=True, check=True)
    js = json.loads(out.stdout)
    for c, j in zip(cases, js, strict=True):
        a = lib.answer(c["q"], [tuple(t) for t in c["top"]], c["min"], c["lang"])
        py = [a.router.label] + [[e.agent, e.source, e.section, e.score, e.text]
                                 for r in a.results for e in r.items]
        assert py == j
