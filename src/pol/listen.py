"""Listening (Brick L): a hadith said in a video -> text in the checker's search box.

The phone records up to 30 seconds with its microphone (the video plays on another device or a
speaker) and sends the sound to the laptop: POST /transcribe. Whisper, on the laptop (the
faster-whisper package: no key, and no internet once its model is downloaded), writes what it
hears and says which language it is. The text goes into the search box, where the person reads
it and can correct it, and the checker looks it up in the 9 books (pol/authenticator.py).

Whisper is a speech recogniser, not a chat model: it writes the sounds it hears. Still, it was
trained on a great deal of speech and can lean toward words it knows, so:
- no prompt is given (a prompt with hadith words would pull it toward a famous hadith);
- what it wrote earlier does not steer the next part (condition_on_previous_text=False);
- silence and music are cut first (vad_filter), where it would otherwise invent words.
The text is shown as "what the app heard", never as a hadith: the hadith shown is always the
one found in the books. The sound is kept in memory only while Whisper reads it; it is never
saved or logged.

Spoken Urdu and Hindi are one language to Whisper, which may then write Hindi letters: then it
is asked again for Urdu. A language other than Arabic, Urdu or English is read as the closest of
the three.

Model: POL_WHISPER_MODEL in .env (tiny, base, small, medium, large-v3); "small" by default, a
fair balance of Arabic and Urdu accuracy and speed on a laptop CPU.
"""

from __future__ import annotations

import io
import os
import threading
import time

LANGS = ("ar", "ur", "en")
ALIAS = {"hi": "ur"}  # spoken Hindi and Urdu are one language; the app needs Urdu letters
NAMES = {"ar": "Arabic", "ur": "Urdu", "en": "English"}
MAX_SECONDS = 35  # the phone stops at 30; a little room for its timer
MAX_BYTES = 6_000_000
DEFAULT_MODEL = "small"
INSTALL = ('not installed: pip install faster-whisper "av<19", then start the server again '
           "(the model downloads once, about 0.5 GB)")
# PyAV 19 dropped an argument faster-whisper 1.2 uses to open the sound (checked Dec 2026).
AV_TOO_NEW = 'PyAV 19 cannot open sound for faster-whisper 1.2: pip install "av<19"'


def _av_problem() -> str:
    try:
        import av
    except ImportError:
        return INSTALL
    major = int(str(av.__version__).split(".")[0] or 0)
    return AV_TOO_NEW if major >= 19 else ""
TOO_LONG = "The recording is too long: up to 30 seconds."
SETTINGS = {"beam_size": 5, "vad_filter": True, "condition_on_previous_text": False}


def pick_language(probs: list[tuple[str, float]]) -> tuple[str, float]:
    """The language to write in, from Whisper's guesses: Arabic, Urdu or English (Hindi counts
    as Urdu). Returns it with its probability."""
    best: dict[str, float] = {}
    for lang, p in probs:
        lang = ALIAS.get(lang, lang)
        if lang in LANGS:
            best[lang] = best.get(lang, 0.0) + p
    if not best:
        return "ar", 0.0
    lang = max(LANGS, key=lambda k: best.get(k, -1.0))
    return lang, best[lang]


class Listener:
    """Whisper on the laptop, loaded once in the background when the server starts."""

    def __init__(self, model_name: str | None = None, model=None):
        self.name = model_name or os.environ.get("POL_WHISPER_MODEL") or DEFAULT_MODEL
        self._model = model
        self._error = ""
        self._loading = False
        self._lock = threading.Lock()  # one recording at a time: the laptop's CPU is shared

    def status(self) -> dict:
        """For /health: can the server listen, and if not, why."""
        out = {"ready": False, "model": f"Whisper {self.name}", "why": ""}
        if self._model is not None:
            return {**out, "ready": True}
        if self._error:
            return {**out, "why": self._error}
        if self._loading:
            return {**out, "why": "Whisper is loading (the first time it downloads its model)"}
        try:
            import faster_whisper  # noqa: F401
        except ImportError:
            return {**out, "why": INSTALL}
        return {**out, "why": "Whisper loads when the server starts"}

    def load_in_background(self) -> None:
        try:
            import faster_whisper  # noqa: F401
        except ImportError:
            self._error = INSTALL
            return
        self._error = _av_problem()
        if self._error:
            return
        self._loading = True
        threading.Thread(target=self._load, daemon=True).start()

    def _load(self) -> None:
        try:
            from faster_whisper import WhisperModel

            self._model = WhisperModel(self.name, device="cpu", compute_type="int8")
            print(f"Listening: Whisper {self.name} is ready (the Check page's microphone works)",
                  flush=True)
        except Exception as e:  # no internet for the first download, a wrong model name, ...
            self._error = f"Whisper could not load: {e}"
        finally:
            self._loading = False

    def transcribe(self, audio) -> dict:
        """What was said, in which language: from a recording (bytes) or from sound already
        decoded (16 kHz samples, as scripts/listen.py gives). Raises ValueError for a recording
        it cannot use."""
        if self._model is None:
            raise RuntimeError(self.status()["why"])
        if audio is None or len(audio) == 0:
            raise ValueError("No sound was recorded.")
        is_bytes = isinstance(audio, (bytes, bytearray))
        if is_bytes and len(audio) > MAX_BYTES:
            raise ValueError(TOO_LONG)
        sound = (lambda: io.BytesIO(audio)) if is_bytes else (lambda: audio)
        t0 = time.time()
        with self._lock:
            segments, info = self._model.transcribe(sound(), **SETTINGS)
            if info.duration > MAX_SECONDS:
                raise ValueError(TOO_LONG)
            heard = info.language
            lang, p = pick_language(info.all_language_probs or [(heard, info.language_probability)])
            if heard != lang:  # Hindi letters, or a language the checker does not read
                segments, _ = self._model.transcribe(sound(), language=lang, **SETTINGS)
            text = " ".join(t for t in (s.text.strip() for s in segments) if t)
        return {"text": text, "language": lang, "language_name": NAMES[lang],
                "confidence": round(p, 3), "seconds": round(info.duration, 1),
                "took": round(time.time() - t0, 1), "model": f"Whisper {self.name}"}
