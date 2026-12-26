import json
from types import SimpleNamespace as NS

from fastapi.testclient import TestClient

from pol.answering import AyahText, SurahInfo, answer_question, load_texts
from pol.api import create_app
from pol.hadith import HadithStore
from pol.tafheem import TafheemStore
from pol.tafsir import TafsirStore

TEXTS = {
    f"Q1:{i}": AyahText(f"Q1:{i}", f"arabic {i}", f"urdu {i}", f"english {i}") for i in range(1, 8)
}
TEXTS["Q113:5"] = AyahText("Q113:5", "arabic envy", "urdu envy", "english envy")
SURAHS = {1: SurahInfo(1, "Al-Fatihah", "fatihah-ar", "The Opener", 7),
          113: SurahInfo(113, "Al-Falaq", "falaq-ar", "The Daybreak", 5)}


class FakeModel:
    """Answers Q1:6 for 'path' questions, is unsure about everything else."""

    name = "fake"

    def rank(self, texts):
        out = []
        for t in texts:
            if "path" in t:
                out.append([("Q1:6", 0.82), ("Q1:5", 0.11), ("Q1:7", 0.04)])
            elif "envy" in t:
                out.append([("Q113:5", 0.9), ("Q113:1", 0.05), ("Q1:1", 0.01)])
            else:
                out.append([("Q1:2", 0.25), ("Q1:3", 0.2), ("Not in library", 0.15)])
        return out


def client():
    return TestClient(create_app(FakeModel(), TEXTS, SURAHS, STORE_T, STORE_H, STORE_S))


STORE_T = TafsirStore({"editions": [
    {"slug": "en-x", "name": "Short", "scholar": "S", "language": "en", "kind": "short",
     "entries": [{"covers": ["Q113:5"], "text": "envy explained"}]}]})
STORE_S = TafheemStore({"source": {"title": "T", "author": "Maududi", "publisher": "P",
                                   "scan": "S"},
                        "parts": [{"part": "fn5", "target": "Q113:5", "label": "Footnote 5",
                                   "book_page": 44, "image": "fn5_1.png", "width": 10,
                                   "height": 5}]})
STORE_H = HadithStore({"hadith": {"bukhari:5740": {
    "id": "bukhari:5740", "collection": "bukhari", "collection_name": "Sahih al-Bukhari",
    "number": "5740", "display_number": "5740", "book": 76, "book_name": "Medicine",
    "in_book": 55, "grades": [], "texts": {"ar": "a", "en": "e", "ur": "u"}, "files": []}},
    "links": [{"target": "Q113:5", "hadith": "bukhari:5740", "basis": "quotes", "proof": "p"}]})


def test_health_names_the_model():
    with client() as c:
        h = c.get("/health").json()
        assert h["status"] == "ok" and h["model"] == "fake"
        assert set(h["writer"]) == {"ready", "provider", "model", "why"}


def test_ask_returns_the_exact_ayah_text_from_the_library():
    with client() as c:
        r = c.post("/ask", json={"question": "  the straight path?  "}).json()
    assert r["answer"] == "Q1:6" and r["confidence"] == 0.82
    expected = {"id": "Q1:6", "arabic": "arabic 6", "urdu": "urdu 6", "english": "english 6"}
    assert r["ayah"] == expected
    assert [t["label"] for t in r["top"]] == ["Q1:6", "Q1:5", "Q1:7"]
    assert r["question"] == "the straight path?"


def test_low_confidence_becomes_not_in_library():
    with client() as c:
        r = c.post("/ask", json={"question": "how do I do wudu"}).json()
    assert r["answer"] == "Not in library" and r["ayah"] is None


def test_empty_or_huge_question_is_refused():
    with client() as c:
        assert c.post("/ask", json={"question": ""}).status_code == 422
        assert c.post("/ask", json={"question": "x" * 501}).status_code == 422


def test_surah_lists_seven_ayat_in_order():
    with client() as c:
        ayat = c.get("/surah/1").json()["ayat"]
    assert [a["id"] for a in ayat] == [f"Q1:{i}" for i in range(1, 8)]


def test_surahs_list_and_unknown_surah():
    with client() as c:
        names = [s["name"] for s in c.get("/surahs").json()["surahs"]]
        assert names == ["Al-Fatihah", "Al-Falaq"]
        assert c.get("/surah/2").status_code == 404


def test_answer_names_its_surah():
    with client() as c:
        r = c.post("/ask", json={"question": "how to stop envy"}).json()
    assert r["answer"] == "Q113:5" and r["surah"]["name"] == "Al-Falaq"
    assert r["ayah"]["arabic"] == "arabic envy"


def test_bismillah_is_shown_separately_not_inside_ayah_one(tmp_path):
    lib = {"ayat": [
        {"id": "Q1:1", "surah": 1, "ayah": 1, "text": "بِسۡمِ ٱللَّهِ ٱلرَّحۡمَٰنِ ٱلرَّحِيمِ"},
        {"id": "Q112:1", "surah": 112, "ayah": 1, "text": "بِسْمِ ٱللَّهِ ٱلرَّحْمَـٰنِ ٱلرَّحِيمِ قُلْ"},
        {"id": "Q112:2", "surah": 112, "ayah": 2, "text": "SAMAD"},
    ]}
    tr = {"surahs": {}, "ayat": {"Q112:1": {"en": "Say", "ur": "kaho"}}}
    (tmp_path / "q.json").write_text(json.dumps(lib), encoding="utf-8")
    (tmp_path / "t.json").write_text(json.dumps(tr), encoding="utf-8")
    texts = load_texts((1, 112), tmp_path / "q.json", tmp_path / "t.json")
    assert texts["Q1:1"].arabic.startswith("بِسۡمِ")  # in Al-Fatihah the Bismillah IS ayah 1
    assert texts["Q112:1"].arabic == "قُلْ"  # elsewhere it is shown above the surah (marks differ)
    assert texts["Q112:2"].arabic == "SAMAD"


def test_answer_question_works_without_the_server():
    ans = answer_question(FakeModel(), "path", TEXTS)
    assert ans.label == "Q1:6" and ans.ayah.arabic == "arabic 6"


def test_details_give_tafsir_and_hadith_for_an_ayah():
    with client() as c:
        d = c.get("/ayah/Q113:5/details").json()
        assert [t["slug"] for t in d["tafsir"]] == ["en-x", "ur-tafheem-ul-quran-scan"]
        assert d["tafsir"][1]["images"][0]["src"] == "/tafheem/fn5_1.png"
        [h] = d["hadith"]
        assert h["display_number"] == "5740" and h["why"] == "It quotes this ayah"
        assert d["surah"]["name"] == "Al-Falaq" and d["available"] == {"tafsir": True,
                                                                         "hadith": True}
        empty = c.get("/ayah/Q1:6/details").json()
        assert empty["tafsir"] == [] and empty["hadith"] == []
        assert c.get("/ayah/Q2:1/details").status_code == 404


def test_rank_returns_only_labels_and_scores():
    with client() as c:
        r = c.post("/rank", json={"question": "envy"}).json()
    assert [t["label"] for t in r["top"]] == ["Q113:5", "Q113:1", "Q1:1"]
    assert set(r) == {"top", "model", "min_confidence"}  # still no texts
    assert r["min_confidence"] == 0.40  # this fake model has none of its own: the fallback


def test_lean_rank_server():
    from pol.rank_api import create_rank_app
    with TestClient(create_rank_app(FakeModel())) as c:
        assert c.get("/health").json()["status"] == "ok"
        assert c.post("/rank", json={"question": "envy"}).json()["top"][0]["label"] == "Q113:5"


class SurahModel(FakeModel):
    name = "surah"
    min_confidence = 0.10

    def rank(self, texts):
        return [[("S113", 0.31), ("Q113:4", 0.2), ("Not in library", 0.1)] if "revealed" in t
                else [("Q1:2", 0.08), ("Q1:3", 0.07), ("Not in library", 0.05)] for t in texts]


def surah_client():
    tafsir = TafsirStore({"editions": [
        {"slug": "en-x", "name": "Short", "scholar": "S", "language": "en", "kind": "short",
         "entries": [{"covers": ["Q113:1"], "text": "daybreak"}]},
        {"slug": "en-full", "name": "Full", "scholar": "F", "language": "en", "kind": "full",
         "entries": [{"covers": ["Q113:1"], "text": "first ayah only"}]},
        {"slug": "en-all", "name": "All", "scholar": "A", "language": "en", "kind": "full",
         "entries": [{"covers": [f"Q113:{i}" for i in range(1, 6)], "text": "why revealed"}]}]})
    hadith = HadithStore({"hadith": {"tirmidhi:2058": {
        "id": "tirmidhi:2058", "collection": "tirmidhi", "collection_name": "Jami at-Tirmidhi",
        "number": "2058", "display_number": "2058", "book": 28, "book_name": "Medicine",
        "in_book": 30, "grades": [], "texts": {"ar": "a", "en": "e", "ur": "u"}, "files": []}},
        "links": [{"target": "S113", "hadith": "tirmidhi:2058", "basis": "surah", "proof": "p"}]})
    return TestClient(create_app(SurahModel(), TEXTS, SURAHS, tafsir, hadith, STORE_S))


def test_a_question_about_a_whole_surah():
    with surah_client() as c:
        r = c.post("/ask", json={"question": "why was it revealed"}).json()
        assert r["answer"] == "S113" and r["kind"] == "surah" and r["ayah"] is None
        assert r["surah"]["name"] == "Al-Falaq"
        d = c.get("/surah/113/details").json()
        # full tafsirs only, the passage on the whole surah first; no short tafsir
        assert [t["slug"] for t in d["tafsir"]] == ["en-all", "en-full"]
        [h] = d["hadith"]
        assert h["level"] == "surah" and h["why"] == "It is about Surah Al-Falaq"
        assert c.get("/surah/2/details").status_code == 404


def test_each_model_uses_its_own_not_sure_line():
    with surah_client() as c:
        r = c.post("/ask", json={"question": "something else"}).json()
        assert r["answer"] == "Not in library" and r["kind"] == "none"  # 0.08 < 0.10
        assert c.post("/rank", json={"question": "x"}).json()["min_confidence"] == 0.10
    assert answer_question(SurahModel(), "revealed", TEXTS).label == "S113"  # 0.31 >= 0.10


class CourseModel(FakeModel):
    name = "course"
    min_confidence = 0.10

    def rank(self, texts):
        return [[("Course:S1", 0.6), ("S1", 0.3), ("Q1:1", 0.05)] for _ in texts]


def test_a_request_to_study_opens_the_course_but_a_question_does_not():
    with TestClient(create_app(CourseModel(), TEXTS, SURAHS, STORE_T, STORE_H, STORE_S)) as c:
        r = c.post("/ask", json={"question": "I want to study Surah Al-Fatihah"}).json()
        assert r["answer"] == "Course:S1" and r["kind"] == "course" and r["ayah"] is None
        r = c.post("/ask", json={"question": "What is Surah Al-Fatihah about?"}).json()
        assert r["answer"] == "S1" and r["kind"] == "surah"  # no study word: a question


def test_summary_writes_from_the_passages_and_links_each_sentence(tmp_path, monkeypatch):
    from test_agents import small_library
    from test_writer import FakeClaude, block, cite

    from pol.agents import AgentLibrary

    details, agents, spec, _ = small_library(tmp_path)
    fake = FakeClaude([block("Mufti X says guidance is being shown the way.",
                             cite(0, "Guidance means being shown the way and walked along it."))])
    app = create_app(FakeModel(), TEXTS, SURAHS, STORE_T, STORE_H, STORE_S,
                     agents=AgentLibrary(details, agents, spec), writer_client=fake)
    refs = [{"agent": "tafsir", "source": "x-book|Q1:6", "section": 0}]
    for k in ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "POL_WRITER"):
        monkeypatch.delenv(k, raising=False)
    with TestClient(app) as c:
        off = c.post("/summary", json={"question": "path?", "sources": refs})
        assert off.status_code == 503 and "ANTHROPIC_API_KEY" in off.json()["detail"]
        monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
        if not c.get("/health").json()["writer"]["ready"]:
            return  # the anthropic package is not installed here
        r = c.post("/summary", json={"question": "What is the straight path?", "sources": refs})
        assert r.status_code == 200
        s = r.json()
        assert s["sentences"][0]["cites"] == [1] and s["sources"] == refs
        bad = c.post("/summary", json={"question": "x", "sources": [
            {"agent": "tafsir", "source": "nowhere|Q1:6", "section": 0}]})
        assert bad.status_code == 422
        fake.messages = NS(create=lambda **kw: (_ for _ in ()).throw(TimeoutError()))
        slow = c.post("/summary", json={"question": "What is the straight path?", "sources": refs})
        assert slow.status_code == 502 and "took too long" in slow.json()["detail"]
