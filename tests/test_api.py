from fastapi.testclient import TestClient

from pol.answering import AyahText, answer_question
from pol.api import create_app

TEXTS = {
    f"Q1:{i}": AyahText(f"Q1:{i}", f"arabic {i}", f"urdu {i}", f"english {i}") for i in range(1, 8)
}


class FakeModel:
    """Answers Q1:6 for 'path' questions, is unsure about everything else."""

    name = "fake"

    def rank(self, texts):
        out = []
        for t in texts:
            if "path" in t:
                out.append([("Q1:6", 0.82), ("Q1:5", 0.11), ("Q1:7", 0.04)])
            else:
                out.append([("Q1:2", 0.25), ("Q1:3", 0.2), ("Not in library", 0.15)])
        return out


def client():
    return TestClient(create_app(FakeModel(), TEXTS))


def test_health_names_the_model():
    with client() as c:
        assert c.get("/health").json() == {"status": "ok", "model": "fake"}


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


def test_answer_question_works_without_the_server():
    ans = answer_question(FakeModel(), "path", TEXTS)
    assert ans.label == "Q1:6" and ans.ayah.arabic == "arabic 6"
