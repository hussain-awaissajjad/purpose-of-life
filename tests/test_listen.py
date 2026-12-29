"""Listening (pol/listen.py): Whisper is faked here, so these tests need no model or sound."""
from types import SimpleNamespace as NS

import pytest
from fastapi.testclient import TestClient

from pol.api import create_app
from pol.listen import TOO_LONG, Listener, pick_language


class FakeWhisper:
    """Says what a real Whisper would: segments (read lazily) and what it heard."""

    def __init__(self, language="ar", probs=None, duration=8.0, text=("first part", "second part")):
        self.language, self.duration, self.text = language, duration, text
        self.probs = probs if probs is not None else [(language, 0.9)]
        self.calls = []

    def transcribe(self, audio, **kw):
        self.calls.append(kw)
        assert audio.read()  # the recording itself, as a file in memory
        segs = (NS(text=" " + t + " ") for t in self.text)
        return segs, NS(language=self.language, language_probability=self.probs[0][1],
                        all_language_probs=self.probs, duration=self.duration)


@pytest.mark.parametrize("probs, want", [
    ([("ar", 0.9), ("ur", 0.05)], ("ar", 0.9)),
    ([("hi", 0.6), ("ur", 0.2), ("en", 0.1)], ("ur", 0.8)),  # spoken Hindi and Urdu are one
    ([("fa", 0.7), ("ar", 0.2), ("en", 0.05)], ("ar", 0.2)),  # the closest the checker reads
    ([("en", 0.97)], ("en", 0.97)),
    ([], ("ar", 0.0)),
])
def test_the_language_is_arabic_urdu_or_english(probs, want):
    lang, p = pick_language(probs)
    assert lang == want[0] and p == pytest.approx(want[1])


def test_whisper_writes_what_it_hears_with_no_prompt():
    w = FakeWhisper("ar")
    r = Listener(model=w).transcribe(b"sound")
    assert r["text"] == "first part second part"
    assert r["language"] == "ar" and r["language_name"] == "Arabic"
    assert len(w.calls) == 1
    kw = w.calls[0]  # nothing that steers it toward known words
    assert "initial_prompt" not in kw and kw["vad_filter"]
    assert kw["condition_on_previous_text"] is False


def test_urdu_heard_as_hindi_is_written_again_in_urdu():
    w = FakeWhisper("hi", probs=[("hi", 0.7), ("ur", 0.2)])
    r = Listener(model=w).transcribe(b"sound")
    assert r["language"] == "ur" and len(w.calls) == 2 and w.calls[1]["language"] == "ur"


def test_recordings_it_cannot_use():
    lis = Listener(model=FakeWhisper(duration=50.0))
    with pytest.raises(ValueError, match="too long"):
        lis.transcribe(b"sound")
    with pytest.raises(ValueError, match="No sound"):
        lis.transcribe(b"")
    with pytest.raises(RuntimeError):
        Listener().transcribe(b"sound")  # no model loaded


class FakeModel:
    name = "fake"

    def rank(self, texts):
        return [[("Q1:2", 0.5), ("Q1:3", 0.2), ("Not in library", 0.1)] for _ in texts]


def test_transcribe_endpoint():
    lis = Listener(model=FakeWhisper("ur", probs=[("ur", 0.8)]))
    app = create_app(FakeModel(), {}, {}, listener=lis)
    with TestClient(app) as c:
        assert c.get("/health").json()["listen"]["ready"] is True
        r = c.post("/transcribe", content=b"\x1aE\xdf\xa3 webm",
                   headers={"Content-Type": "audio/webm"})
        assert r.status_code == 200 and r.json()["language"] == "ur" and r.json()["text"]
        big = c.post("/transcribe", content=b"x" * 7_000_000)
        assert big.status_code == 413 and big.json()["detail"] == TOO_LONG


def test_listening_off_says_why():
    app = create_app(FakeModel(), {}, {}, listener=Listener())  # no Whisper model
    with TestClient(app) as c:
        h = c.get("/health").json()["listen"]
        assert h["ready"] is False and h["why"]
        r = c.post("/transcribe", content=b"sound")
        assert r.status_code == 503 and r.json()["detail"].startswith("Listening is off")


def test_a_pyav_that_cannot_open_sound_is_named(monkeypatch):
    import sys
    pytest.importorskip("faster_whisper")
    monkeypatch.setitem(sys.modules, "av", NS(__version__="19.1.0"))
    lis = Listener()
    lis.load_in_background()
    assert 'av<19' in lis.status()["why"] and lis.status()["ready"] is False


def test_sound_already_decoded_works_too():
    np = pytest.importorskip("numpy")
    w = FakeWhisper("en", probs=[("en", 0.95)])
    orig = w.transcribe

    def from_samples(audio, **kw):  # Whisper takes samples as they are
        assert isinstance(audio, np.ndarray)
        return orig(__import__("io").BytesIO(b"x"), **kw)
    w.transcribe = from_samples
    r = Listener(model=w).transcribe(np.zeros(16000, dtype=np.float32))
    assert r["language"] == "en" and r["text"]
