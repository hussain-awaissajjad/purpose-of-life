import json
import shutil
import subprocess

import pytest
from test_agents import JS, NODE, small_library

from pol.agents import AgentLibrary, question_language
from pol.namaz import build_namaz, is_namaz_question, strength


def test_namaz_words_are_counted_but_not_dua_scholars_or_salawat():
    assert strength("Reciting Al-Fatihah is required in every rak`ah of the Prayer", "en") >= 2
    assert strength("This is a prayer for guidance; Imam Ahmad recorded it.", "en") == 0
    assert strength("When the imam says it, say Amin in the prayer.", "en") == 2
    assert strength("امام احمد نے روایت کی کہ نماز میں مقتدی خاموش رہے", "ur") == 2
    assert strength("قَالَ رَسُولُ اللَّهِ صَلَّى اللَّهُ عَلَيْهِ وَسَلَّمَ عَلَيْهِ الصَّلَاةُ وَالسَّلَامُ",
                    "ar") == 0
    assert strength("هَلْ تَجِبُ قِرَاءَةُ الْفَاتِحَةِ عَلَى الْمَأْمُومِ فِي الصَّلَاةِ", "ar") == 2


@pytest.mark.parametrize("q", [
    "Should I recite Fatiha behind the imam?", "Is prayer valid without Al-Fatihah?",
    "kya imam ke peeche fatiha parhni chahiye?", "namaz mein har rakat mein fatiha kyun",
    "امام کے پیچھے سورہ فاتحہ پڑھنا کیسا ہے؟", "هل تجب قراءة الفاتحة على المأموم؟",
    "Why do we say Amin after the imam in salah?"])
def test_questions_about_namaz(q):
    assert is_namaz_question(q)


@pytest.mark.parametrize("q", [
    "Is Al-Fatihah a prayer?", "Why pray for guidance if I already know right from wrong?",
    "What does guidance mean?", "maalik aur malik qiraat", "Why Rahim after Rahman?"])
def test_questions_not_about_namaz(q):
    assert not is_namaz_question(q)


NAMAZ_TEXT = ("Al-Fatihah and the Prayer. Reciting it is required in every rak`ah of the Prayer, "
              "and the one behind the imam listens in the loud prayers.")


def namaz_library(tmp_path):
    details, agents, spec, model = small_library(tmp_path)
    key = "x-book|Q1:7"
    details["passages"][key] += "\n\n" + NAMAZ_TEXT
    m = agents["passages"][key]
    n = len(details["passages"][key])
    m["sections_py"].append([n - len(NAMAZ_TEXT), n])
    m["sections"].append([n - len(NAMAZ_TEXT), n])
    details["hadith"]["bukhari:756"] = {
        "id": "bukhari:756", "collection_name": "Sahih al-Bukhari", "display_number": "756",
        "texts": {"ar": "لا صلاة لمن لم يقرأ بفاتحة الكتاب",
                  "en": "Whoever does not recite Al-Fatiha in his prayer, his prayer is invalid."}}
    details["surahs"] = {"S1": {"hadith": [{"id": "bukhari:756", "level": "surah",
                                            "basis": "surah", "proof": "p", "why": "No prayer"}]}}
    related = {"links": [
        {"target": "S1", "ref": "7:204", "surah": 7, "first": 204, "last": 204, "topics": ["namaz"],
         "note": "Listen and be silent when the Quran is recited", "proofs": []},
        {"target": "Q1:6", "ref": "47:17", "surah": 47, "first": 17, "last": 17, "topics": [],
         "note": "Allah increases the guided in guidance", "proofs": []}],
        "ayat": {"7:204": {"ar": "a", "en": "So when the Quran is recited, listen", "ur": "u"},
                 "47:17": {"ar": "b", "en": "those who are guided", "ur": "v"}}}
    agents["namaz"] = build_namaz(agents, details["passages"], details["hadith"], related)
    return details, agents, spec, model, related


def test_the_build_marks_sections_hadith_and_related_ayat(tmp_path):
    details, agents, *_, related = namaz_library(tmp_path)
    nz = agents["namaz"]
    last = len(agents["passages"]["x-book|Q1:7"]["sections_py"]) - 1
    assert [k[:2] for k in nz["study"]] == [["x-book|Q1:7", last]]
    assert [h for h, _ in nz["hadith"]] == ["bukhari:756"]  # namaz words in two languages
    assert nz["related"] == [["S1", "7:204"]] and related["links"][1]["topics"] == []


def test_the_namaz_agent_answers_a_question_about_namaz_only(tmp_path):
    details, agents, spec, model, related = namaz_library(tmp_path)
    lib = AgentLibrary(details, agents, spec, related)
    q = "Must I recite Al-Fatihah in every rakah of the prayer behind the imam?"
    a = lib.answer(q, [("Q1:7", 0.6), ("Q1:6", 0.1)], 0.1, "en")
    assert a.namaz and [r.agent for r in a.results] == ["tafheem", "tafsir", "namaz", "hadith"]
    shown = [(e.source, e.section) for r in a.results for e in r.items if r.agent != "hadith"]
    assert ("x-book|Q1:7", len(agents["passages"]["x-book|Q1:7"]["sections_py"]) - 1) in shown
    assert "Sahih al-Bukhari 756" in [e.name for e in a.results[-1].items]
    assert a.related[0].ref == "7:204"
    for e in a.results[2].items:
        assert lib.texts[e.source][e.start:e.end] == e.text
    urdu = lib.answer("امام کے پیچھے فاتحہ", [("Q1:7", 0.6)], 0.1, "ur")  # words differ
    assert "Sahih al-Bukhari 756" in [e.name for e in urdu.results[-1].items]
    other = lib.answer("What does guidance mean?", [("Q1:6", 0.8)], 0.1, "en")
    assert not other.namaz and "namaz" not in [r.agent for r in other.results]


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
def test_phone_namaz_agent_gives_the_same_answers_as_python(tmp_path):
    details, agents, spec, model, related = namaz_library(tmp_path)
    lib = AgentLibrary(details, agents, spec, related)
    asks = ["Must I recite Al-Fatihah behind the imam?", "namaz mein fatiha har rakat mein?",
            "امام کے پیچھے فاتحہ", "What does guidance mean?", "Is Al-Fatihah a prayer?"]
    cases = [{"q": q, "top": [[lab, float(s)] for lab, s in model.rank([q])[0][:3]],
              "min": 0.0, "lang": question_language(q)} for q in asks]
    (tmp_path / "d.json").write_text(json.dumps({"spec": spec, "details": details,
                                                 "agents": agents, "cases": cases},
                                                ensure_ascii=False), encoding="utf-8")
    script = NODE.replace("new ag.Library(d.details, d.agents, model)",
                          "new ag.Library(d.details, d.agents, model, d.related)")
    script = script.replace("return [a.router.label].concat(",
                            "return [a.router.label, a.namaz, a.related.map(x => x.ref)].concat(")
    data = json.loads((tmp_path / "d.json").read_text(encoding="utf-8"))
    data["related"] = related
    (tmp_path / "d.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "run.js").write_text(script, encoding="utf-8")
    out = subprocess.run(["node", str(tmp_path / "run.js"), str(JS / "pol-core.js"),
                          str(JS / "pol-agents.js"), str(tmp_path / "d.json")],
                         capture_output=True, text=True, check=True)
    for c, j in zip(cases, json.loads(out.stdout), strict=True):
        a = lib.answer(c["q"], [tuple(t) for t in c["top"]], c["min"], c["lang"])
        py = [a.router.label, a.namaz, [x.ref for x in a.related]] + \
            [[e.agent, e.source, e.section, e.score, e.text] for r in a.results for e in r.items]
        assert py == j
    assert any(j[1] for j in json.loads(out.stdout))  # some were about namaz
