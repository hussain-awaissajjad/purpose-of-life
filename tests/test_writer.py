"""The writer agent, with a fake Claude that answers in the same shape as the real API."""

import json
import os
from types import SimpleNamespace as NS

import pytest
from test_agents import small_library

from pol.agents import AgentLibrary
from pol.writer import (
    SourceRef,
    build_documents,
    check,
    explain_error,
    find_words,
    load_env_file,
    write_summary,
    writer_status,
)


def block(text, *cites):
    return NS(type="text", text=text, citations=list(cites) or None)


def cite(doc, cited):
    return NS(type="char_location", document_index=doc, cited_text=cited, document_title="",
              start_char_index=0, end_char_index=len(cited))


class FakeClaude:
    """Records the request and returns the blocks it was given, like messages.create."""

    def __init__(self, blocks, refuse_effort=False):
        self.blocks, self.refuse_effort, self.calls = blocks, refuse_effort, []
        self.messages = self

    def create(self, **kw):
        self.calls.append(kw)
        if self.refuse_effort and "output_config" in kw:
            raise type("BadRequestError", (Exception,), {"status_code": 400})("no effort")
        return NS(model="claude-test", content=[NS(type="thinking", thinking="..."), *self.blocks])


@pytest.fixture
def lib(tmp_path):
    details, agents, spec, _ = small_library(tmp_path)
    return AgentLibrary(details, agents, spec)


REFS = [SourceRef(agent="tafsir", source="x-book|Q1:7", section=0),
        SourceRef(agent="tafsir", source="x-book|Q1:6", section=0),
        SourceRef(agent="hadith", source="muslim:878")]


def test_documents_are_read_from_the_library_not_from_the_app(lib):
    docs = build_documents(lib, REFS, "en")
    a, b = lib.meta["x-book|Q1:7"]["sections_py"][0]
    assert docs[0]["source"]["data"] == lib.texts["x-book|Q1:7"][a:b]
    assert docs[0]["citations"] == {"enabled": True} and docs[0]["title"].startswith("1. X Book")
    assert docs[2]["source"]["data"] == "Rahim Rahman"  # the hadith in the reader's language
    assert "Do not quote" in docs[2]["context"]
    with pytest.raises(ValueError):
        build_documents(lib, [SourceRef(agent="tafsir", source="made-up|Q1:7")], "en")
    with pytest.raises(ValueError):
        build_documents(lib, [SourceRef(agent="tafsir", source="x-book|Q1:7", section=99)], "en")


def test_every_sentence_keeps_its_sources_and_the_rest_is_removed(lib):
    fake = FakeClaude([
        block("Mufti X explains that "),
        block("a book alone is not enough to train a person", cite(0, "A book alone is not "
                                                                     "enough to train a person.")),
        block(", and that "),
        block("guidance means being shown the way.", cite(1, "Guidance means being shown the way "
                                                             "and walked along it.")),
        block(" This is my own idea with no source."),
        block(" A quote that is not in the book.", cite(0, "Words nobody wrote.")),
    ])
    s = write_summary("Why ayah 7 after ayah 6?", REFS, lib, client=fake, using="claude")
    assert [x.cites for x in s.sentences] == [[1, 2]]
    assert s.sentences[0].text.startswith("Mufti X explains")
    assert all(q.text in fake.calls[0]["messages"][0]["content"][q.n - 1]["source"]["data"]
               for q in s.sentences[0].quotes)
    assert "a sentence without a source" in s.removed
    assert "a quote that is not in its passage" in s.removed
    assert s.model == "claude-test" and s.sources == REFS
    sent = fake.calls[0]
    assert sent["output_config"] == {"effort": "low"} and "Never quote" in sent["system"]
    assert sent["messages"][0]["content"][-1] == {"type": "text",
                                                  "text": "Question: Why ayah 7 after ayah 6?"}


def test_a_sentence_quoting_the_vocalised_quran_is_removed(lib):
    ayah = "صِرَٰطَ ٱلَّذِينَ أَنْعَمْتَ عَلَيْهِمْ"
    docs = build_documents(lib, REFS, "en")
    s = check("q", [block(f"The ayah says {ayah}.", cite(0, "A book alone is not enough to "
                                                            "train a person."))], docs, REFS, "m")
    assert s.sentences == [] and s.removed == ["a sentence that quoted Arabic text"]
    assert s.note  # the app says the passages below do not give a short answer


def test_urdu_sentences_are_cut_at_the_urdu_full_stop(lib):
    docs = build_documents(lib, REFS, "ur")
    s = check("q", [block("مفتی ایکس کہتے ہیں کہ صرف کتاب کافی نہیں۔ ",
                          cite(0, "A book alone is not enough to train a person.")),
                    block("یہ میری اپنی بات ہے۔")], docs, REFS, "m")
    assert [x.text for x in s.sentences] == ["مفتی ایکس کہتے ہیں کہ صرف کتاب کافی نہیں۔"]


def test_a_model_without_the_effort_setting_is_asked_again(lib):
    fake = FakeClaude([block("Guidance is being shown the way.",
                             cite(1, "Guidance means being shown the way and walked along it."))],
                      refuse_effort=True)
    s = write_summary("What is guidance?", REFS, lib, client=fake, using="claude")
    assert len(fake.calls) == 2 and "output_config" not in fake.calls[1]
    assert s.sentences[0].cites == [2]


def test_writer_status_says_what_is_missing(monkeypatch):
    for k in ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "POL_WRITER"):
        monkeypatch.delenv(k, raising=False)
    assert writer_status()["ready"] is False
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setenv("POL_WRITER_MODEL", "claude-haiku-5-5")
    status = writer_status()
    assert status["provider"] == "claude" and status["model"] == "claude-haiku-5-5"
    pytest.importorskip("anthropic")
    assert status["ready"] is True


def test_a_gemini_key_chooses_gemini_unless_told_otherwise(monkeypatch):
    for k in ("ANTHROPIC_API_KEY", "POL_WRITER", "POL_WRITER_MODEL", "GOOGLE_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "free-key")
    s = writer_status()
    assert s["provider"] == "gemini" and s["model"] == "gemini-3.8-flash"
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setenv("POL_WRITER", "claude")
    assert writer_status()["provider"] == "claude"


# ---------------------------------------------------------------- Gemini
class GeminiError(Exception):
    def __init__(self, code):
        super().__init__(f"{code} ERROR")
        self.code = code


class FakeGemini:
    """Records the request and answers with the JSON it was given, like models.generate_content.

    fail: {model name: error code} for models that are busy; no_thinking: models that refuse
    the thinking setting with a 400, as an older model would."""

    def __init__(self, answer, fail=None, no_thinking=()):
        self.answer, self.fail, self.no_thinking, self.calls = answer, fail or {}, no_thinking, []
        self.models = self

    def generate_content(self, **kw):
        self.calls.append(kw)
        if kw["model"] in self.no_thinking and "thinking_config" in kw["config"]:
            raise GeminiError(400)
        if kw["model"] in self.fail:
            raise GeminiError(self.fail[kw["model"]])
        return NS(text=json.dumps(self.answer, ensure_ascii=False))


def test_gemini_sentences_keep_only_words_found_in_their_passage(lib):
    fake = FakeGemini({"sentences": [
        {"text": "Mufti X explains that a book alone is not enough.",
         # copied with two spaces and no capital: still the same words
         "quotes": [{"n": 1, "words": "a book  alone is not enough to train a person"}]},
        {"text": "Guidance means being shown the way.",
         "quotes": [{"n": 2, "words": "Guidance means being shown the way"},
                    {"n": 1, "words": "words nobody wrote in this book"}]},
        {"text": "This is my own idea.", "quotes": []},
        {"text": "A made-up passage number.",
         "quotes": [{"n": 9, "words": "Guidance means being"}]},
    ]})
    s = write_summary("Why ayah 7 after ayah 6?", REFS, lib, client=fake, using="gemini")
    assert [x.cites for x in s.sentences] == [[1], [2]]
    q = s.sentences[0].quotes[0].text
    assert q == "A book alone is not enough to train a person"  # the stored words, not Gemini's
    assert q in lib.texts["x-book|Q1:7"]
    assert s.removed.count("a quote that is not in its passage") == 2
    assert s.removed.count("a sentence without a source") == 2
    assert s.provider == "gemini" and s.model == "gemini-3.8-flash"
    call = fake.calls[0]
    assert call["model"] == "gemini-3.8-flash"
    assert call["config"]["response_mime_type"] == "application/json"
    assert "sentences" in json.dumps(call["config"]["response_json_schema"])
    assert "[1] X Book" in call["contents"] and call["contents"].endswith(
        "Question: Why ayah 7 after ayah 6?")


def test_gemini_urdu_quotes_match_across_letter_forms():
    passage = "یہ اس سیدھے راستے کی تعریف ہے جس کا علم ہم اللہ تعالیٰ سے مانگ رہے ہیں۔"
    # Arabic yeh and kaf, no Urdu heh-goal: what a model often types
    typed = "يه اس سيدهے راستے كي تعريف ہے"
    assert find_words(passage, typed) == "یہ اس سیدھے راستے کی تعریف ہے"
    assert find_words(passage, "اللہ") is None  # too short to show where it came from
    assert find_words(passage, "یہ کسی اور کتاب کی بات ہے") is None


def test_gemini_cannot_slip_in_the_quran(lib):
    fake = FakeGemini({"sentences": [
        {"text": "The ayah says صِرَٰطَ ٱلَّذِينَ أَنْعَمْتَ عَلَيْهِمْ.",
         "quotes": [{"n": 2, "words": "Guidance means being shown the way"}]}]})
    s = write_summary("q", REFS, lib, client=fake, using="gemini")
    assert s.sentences == [] and "a sentence that quoted Arabic text" in s.removed


def test_the_env_file_gives_the_key_without_touching_the_terminal(tmp_path, monkeypatch):
    for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "ANTHROPIC_API_KEY", "POL_WRITER"):
        monkeypatch.delenv(k, raising=False)
    assert writer_status()["why"].startswith("no key found: put GEMINI_API_KEY")
    env = tmp_path / ".env.txt"  # what Notepad saves when file endings are hidden
    env.write_text('\ufeff# my keys\nGEMINI_API_KEY = "free-key"\n\n'
                   "export POL_WRITER_MODEL=g-test\n", encoding="utf-8")
    monkeypatch.setenv("POL_WRITER_MODEL", "set-in-terminal")
    assert load_env_file((tmp_path / ".env", env)) == env
    assert os.environ["GEMINI_API_KEY"] == "free-key"
    assert os.environ["POL_WRITER_MODEL"] == "set-in-terminal"  # the terminal wins
    assert writer_status()["provider"] == "gemini"
    assert load_env_file((tmp_path / "missing",)) is None


GOOD = {"sentences": [{"text": "Guidance is being shown the way.",
                       "quotes": [{"n": 2, "words": "Guidance means being shown the way"}]}]}


def test_gemini_thinks_little_and_an_older_model_is_asked_again(lib):
    fake = FakeGemini(GOOD, no_thinking=("gemini-3.8-flash",))
    s = write_summary("What is guidance?", REFS, lib, client=fake, using="gemini")
    assert fake.calls[0]["config"]["thinking_config"] == {"thinking_level": "low"}
    assert "thinking_config" not in fake.calls[1]["config"]
    assert s.model == "gemini-3.8-flash" and s.sentences[0].cites == [2]


def test_a_busy_or_slow_gemini_hands_over_to_the_lighter_model(lib):
    fake = FakeGemini(GOOD, fail={"gemini-3.8-flash": 504})
    s = write_summary("What is guidance?", REFS, lib, client=fake, using="gemini")
    assert [c["model"] for c in fake.calls] == ["gemini-3.8-flash", "gemini-3.5-flash-lite"]
    assert s.model == "gemini-3.5-flash-lite" and s.sentences
    both = FakeGemini(GOOD, fail={"gemini-3.8-flash": 429, "gemini-3.5-flash-lite": 429})
    with pytest.raises(GeminiError):
        write_summary("What is guidance?", REFS, lib, client=both, using="gemini")
    wrong_key = FakeGemini(GOOD, fail={"gemini-3.8-flash": 403})
    with pytest.raises(GeminiError):  # a refused key is not "busy": no second model
        write_summary("What is guidance?", REFS, lib, client=wrong_key, using="gemini")
    assert len(wrong_key.calls) == 1


def test_errors_are_explained_in_plain_words():
    assert "took too long" in explain_error(GeminiError(504))
    assert "free limit" in explain_error(GeminiError(429))
    assert ".env" in explain_error(GeminiError(403))
    assert "took too long" in explain_error(type("ReadTimeout", (Exception,), {})("slow"))
