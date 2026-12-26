"""The writer agent: a short answer, written by an AI model only from the agents' passages.

Two models can write it: Gemini (Google, has a free key) or Claude (Anthropic, paid). The server
uses the one whose key is set; POL_WRITER=gemini or POL_WRITER=claude chooses when both are.

How it stays honest:
    1. The app sends only references to the passages it shows (which tafsir section, which
       hadith). The server reads the texts from its own library, so nothing else can be summarised.
    2. Each sentence must say which passages it rests on and the words it rests on:
       - Gemini answers in a fixed JSON form (a Pydantic schema): sentences, each with the
         passage numbers and words copied from those passages;
       - Claude gets the passages as documents with citations on, and the API returns the exact
         sentences each piece of the answer used.
    3. The checker keeps a sentence only if its words are found in the passage it names (small
       differences in spaces, letter forms and vowel marks are allowed; the app then shows the
       stored words), and removes any sentence that quotes vocalised Arabic: the Qur'an and hadith
       are shown from the library, never written by AI.

Needs `pip install google-genai` and GEMINI_API_KEY (or `pip install anthropic` and
ANTHROPIC_API_KEY) on the server. The key can be set in the terminal or written in a `.env` file
in the project folder (one line: GEMINI_API_KEY=your-key); .env is never put in git.
Questions are not stored or logged here; the question and its passages are sent to Google or
Anthropic to write the answer.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

from pol.agents import AgentLibrary, question_language

ROOT = Path(__file__).resolve().parents[2]
# Notepad may save ".env" as ".env.txt" when Windows hides file endings: both are read.
ENV_FILES = (ROOT / ".env", ROOT / ".env.txt")
DEFAULT_MODEL = {"gemini": "gemini-3.8-flash", "claude": "claude-sonnet-5-6"}
# Tried once when the first Gemini model is busy or too slow (it has its own free limit).
GEMINI_FALLBACK = "gemini-3.5-flash-lite"
BUSY = {429, 500, 502, 503, 504}
TIMEOUT_S = 90
KEYS = {"gemini": ("GEMINI_API_KEY", "GOOGLE_API_KEY"), "claude": ("ANTHROPIC_API_KEY",)}
PACKAGE = {"gemini": ("google.genai", "pip install google-genai"),
           "claude": ("anthropic", "pip install anthropic")}
COMPANY = {"gemini": "Google", "claude": "Anthropic"}
MAX_SOURCES = 8
MAX_SENTENCES = 6
MAX_TOKENS = 2000
MIN_QUOTE = 12  # letters: a shorter quote ("Allah", "the path") does not show where it came from

RULES = """You write the short answer at the top of an answer in "Purpose of Life", an app for \
studying Surah Al-Fatihah with its tafsir and hadith.

The numbered passages are the only things you may use: notes and tafsir by named scholars, and \
hadith.

Rules:
1. Answer the question in 2 to 4 short sentences, in the same language and script as the \
question. A question in Roman Urdu (Urdu in Latin letters) gets an answer in Roman Urdu.
2. Every sentence must rest on the passages and cite them. Do not add anything from memory.
3. Say whose explanation it is: "Maududi explains ...", "Ibn Kathir reports ...".
4. Never quote, translate or retell the words of the Qur'an or of a hadith; the app shows them \
from its library. For a hadith you may only say which collection has it and what it is about.
5. If scholars differ, say so in one sentence. Give no ruling or fatwa and no opinion of your own.
6. Plain sentences only: no headings, lists, markdown or emojis.
7. If the passages do not answer the question, write one sentence saying that the passages \
below do not answer it directly."""

GEMINI_RULES = RULES + """
8. For every sentence, give the numbers of the passages it rests on and, for each, copy the words \
of that passage that support it exactly, letter for letter, in the passage's own language: one \
sentence or a phrase of at least five words. Never copy words of the Qur'an or of a hadith."""

LANG_NAME = {"en": "English", "ur": "Urdu", "ar": "Arabic"}
HADITH_NOTE = ("A hadith. Do not quote, translate or retell its words. You may only say which "
               "collection has it and what topic it is about.")
# Arabic vowel marks: the Qur'an text in the library is fully vocalised, ordinary prose is not.
VOWEL_MARKS = re.compile("[\u064b-\u065f\u0670\u06d6-\u06ed]")
SENTENCE_END = re.compile(r"[.!?\u06d4\u061f]+[\"'\u00bb)\]]*(?=\s|$)|\n+")


class SourceRef(BaseModel):
    """One passage the app shows under "Best passages", in the same order."""

    agent: Literal["tafheem", "tafsir", "hadith", "namaz"]
    source: str  # passage key ("en-tafsir-maarif-ul-quran|Q1:7", "tafheem|fn9") or hadith id
    section: int = 0


class Quote(BaseModel):
    n: int  # the passage's number in the app (1 = the first best passage)
    text: str  # the stored words of that passage the sentence rests on


class Sentence(BaseModel):
    text: str
    cites: list[int]  # passage numbers, 1-based
    quotes: list[Quote]


class Summary(BaseModel):
    question: str
    sentences: list[Sentence]
    sources: list[SourceRef]
    model: str
    provider: str = ""
    removed: list[str] = Field(default_factory=list)  # what the checker took out
    note: str = ""


# What Gemini must answer with (its JSON schema is sent with the request).
class GeminiQuote(BaseModel):
    n: int = Field(description="The number of the passage.")
    words: str = Field(description="Words copied letter for letter from that passage.")


class GeminiSentence(BaseModel):
    text: str = Field(description="One sentence of the short answer.")
    quotes: list[GeminiQuote] = Field(description="The passages it rests on, with their words.")


class GeminiAnswer(BaseModel):
    sentences: list[GeminiSentence]


# ------------------------------------------------------------------ which model, is it ready?
def load_env_file(paths=ENV_FILES) -> Path | None:
    """Read KEY=value lines from the project's .env file. A key already set in the terminal wins.

    A key set with `setx` only reaches terminals opened after it, and not the terminals inside an
    already-open VS Code; the .env file works whatever the terminal.
    """
    for path in paths:
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip().removeprefix("export ").strip()
            value = value.strip().strip('"').strip("'").strip()
            if key and value and not os.environ.get(key):
                os.environ[key] = value
        return path
    return None


ENV_FILE = load_env_file()  # once, when the server or a script starts


def provider() -> str:
    chosen = os.environ.get("POL_WRITER", "").strip().lower()
    if chosen in DEFAULT_MODEL:
        return chosen
    if any(os.environ.get(k) for k in KEYS["gemini"]):
        return "gemini"
    return "claude"


def writer_status() -> dict:
    """For /health: whether the server can write short answers, and if not, why."""
    p = provider()
    model = os.environ.get("POL_WRITER_MODEL") or DEFAULT_MODEL[p]
    out = {"ready": False, "provider": p, "model": model, "why": ""}
    module, install = PACKAGE[p]
    try:
        __import__(module)
    except ImportError:
        return {**out, "why": install}
    if not any(os.environ.get(k) for k in KEYS[p]):
        if p == "claude" and os.environ.get("POL_WRITER", "").strip().lower() != "claude":
            # Claude was picked only because there is no Gemini key: ask for the free one.
            return {**out, "provider": "gemini", "model": DEFAULT_MODEL["gemini"],
                    "why": "no key found: put GEMINI_API_KEY=your-key in the .env file "
                           "in the project folder (or set ANTHROPIC_API_KEY for Claude)"}
        return {**out, "why": f"no key found: put {KEYS[p][0]}=your-key in the .env file "
                              "in the project folder"}
    return {**out, "ready": True}


def make_client(p: str):
    if p == "gemini":
        from google import genai

        return genai.Client(http_options={"timeout": TIMEOUT_S * 1000})  # milliseconds
    import anthropic

    return anthropic.Anthropic(timeout=float(TIMEOUT_S), max_retries=1)


def error_code(e: Exception) -> int | None:
    code = getattr(e, "code", None) or getattr(e, "status_code", None)
    if code is None and "timeout" in type(e).__name__.lower():
        return 504
    return code if isinstance(code, int) else None


def explain_error(e: Exception) -> str:
    """A plain sentence for the terminal and the app when the model gives no answer."""
    code = error_code(e)
    if code == 504:
        return "it took too long to answer (504). Try again; it is often busy for a few minutes."
    if code == 429:
        return ("the free limit is used up for now (429). Wait a minute, or try again tomorrow "
                "(the daily count starts again at midnight Pacific time).")
    if code in (500, 502, 503):
        return f"its servers are busy ({code}). Try again in a minute."
    if code in (401, 403):
        return f"the key was refused ({code}). Check the key in the .env file."
    if code == 400 and "key" in str(e).lower():
        return "the key is not valid (400). Check the key in the .env file."
    if code == 404:
        return f"the model was not found (404). Check POL_WRITER_MODEL. {e}"
    return f"{type(e).__name__}: {str(e)[:200]}"


# ------------------------------------------------------------------ the passages
def source_text(lib: AgentLibrary, ref: SourceRef, lang: str) -> tuple[str, str, str]:
    """(text, title, context) of one passage, read from the library. Raises ValueError."""
    if ref.agent == "hadith":
        h = lib.hadith.get(ref.source)
        if h is None:
            raise ValueError(f"unknown hadith {ref.source}")
        texts = h["texts"]
        pick = lang if texts.get(lang) else ("en" if texts.get("en") else "ar")
        grades = ", ".join(f"{g.get('grade', '')} ({g.get('name', '')})"
                           for g in h.get("grades") or [] if isinstance(g, dict))
        context = HADITH_NOTE + (f" Grade: {grades}." if grades else "")
        return texts[pick], f"{h['collection_name']} {h['display_number']}", context
    m = lib.meta.get(ref.source)
    if m is None or not 0 <= ref.section < len(m["sections_py"]):
        raise ValueError(f"unknown passage {ref.source} #{ref.section}")
    a, b = m["sections_py"][ref.section]
    about = ", ".join("the whole surah" if c.startswith("S") else f"ayah {c.split(':')[1]}"
                      for c in m["covers"])
    context = (f"By {m['scholar']}. About {about} of Surah Al-Fatihah. "
               f"Written in {LANG_NAME.get(m['language'], m['language'])}.")
    return lib.texts[ref.source][a:b], m["name"], context


def passages(lib: AgentLibrary, refs: list[SourceRef], lang: str) -> list[tuple[str, str, str]]:
    if not refs:
        raise ValueError("no passages to write from")
    return [source_text(lib, r, lang) for r in refs[:MAX_SOURCES]]


def build_documents(lib: AgentLibrary, refs: list[SourceRef], lang: str) -> list[dict]:
    """Claude: one document per passage, with citations on."""
    return [{"type": "document",
             "source": {"type": "text", "media_type": "text/plain", "data": text},
             "title": f"{n}. {title}"[:250], "context": context, "citations": {"enabled": True}}
            for n, (text, title, context) in enumerate(passages(lib, refs, lang), start=1)]


def build_prompt(texts: list[tuple[str, str, str]], question: str) -> str:
    """Gemini: the numbered passages, then the question."""
    blocks = [f"[{n}] {title}\n({context})\n{text}"
              for n, (text, title, context) in enumerate(texts, start=1)]
    return "Passages:\n\n" + "\n\n".join(blocks) + f"\n\nQuestion: {question}"


# ------------------------------------------------------------------ the checker
# Small copying differences that do not change a word: letter forms, vowel marks, spaces, quotes.
FOLD = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ہ": "ه", "ۃ": "ه", "ة": "ه", "ھ": "ه",
                      "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ۓ": "ے", "“": '"', "”": '"',
                      "‘": "'", "’": "'", "«": '"', "»": '"', "–": "-", "—": "-"})
INVISIBLE = set("\u0640\u200b\u200c\u200d\u200e\u200f\ufeff")
TRIM = " .,،۔؛;:!?\"'()[]-"


def _fold(text: str) -> tuple[str, list[int]]:
    """The text folded for matching, and where each folded letter is in the original."""
    out: list[str] = []
    where: list[int] = []
    for i, ch in enumerate(text):
        if ch in INVISIBLE or VOWEL_MARKS.match(ch):
            continue
        if ch.isspace():
            if out and out[-1] != " ":
                out.append(" ")
                where.append(i)
            continue
        out.append(ch.translate(FOLD).lower()[:1] or ch)  # one letter in, one letter out
        where.append(i)
    return "".join(out), where


def find_words(passage: str, words: str) -> str | None:
    """The stored words of the passage that match `words`, or None if they are not there."""
    q = _fold(words)[0].strip(TRIM)
    if sum(ch.isalpha() for ch in q) < MIN_QUOTE:
        return None
    folded, where = _fold(passage)
    i = folded.find(q)
    if i < 0:
        return None
    return passage[where[i]:where[i + len(q) - 1] + 1]


def _clean(text: str) -> str:
    return re.sub(r"^\s*(?:[-*\u2022]|#+)\s*", "", text).replace("**", "").strip()


def _keep(text: str, quotes: list[Quote], removed: list[str]) -> Sentence | None:
    """The checks every sentence must pass, whichever model wrote it."""
    if sum(ch.isalpha() for ch in text) < 3:
        return None
    if not quotes:
        removed.append("a sentence without a source")
        return None
    if len(VOWEL_MARKS.findall(text)) >= 4:
        removed.append("a sentence that quoted Arabic text")
        return None
    return Sentence(text=text, cites=sorted({q.n for q in quotes}), quotes=quotes)


def _summary(question, sentences, refs, model, p, removed) -> Summary:
    if len(sentences) > MAX_SENTENCES:
        removed.append(f"{len(sentences) - MAX_SENTENCES} sentences over the limit")
        sentences = sentences[:MAX_SENTENCES]
    note = "" if sentences else "The passages below do not give a short answer to this question."
    return Summary(question=question, sentences=sentences, sources=refs[:MAX_SOURCES],
                   model=model, provider=p, removed=removed, note=note)


def check_gemini(question: str, answer: GeminiAnswer, texts: list[str], refs: list[SourceRef],
                 model: str) -> Summary:
    removed: list[str] = []
    sentences = []
    for s in answer.sentences:
        quotes: list[Quote] = []
        for q in s.quotes:
            found = find_words(texts[q.n - 1], q.words) if 1 <= q.n <= len(texts) else None
            if found is None:
                removed.append("a quote that is not in its passage")
            elif Quote(n=q.n, text=found) not in quotes:
                quotes.append(Quote(n=q.n, text=found))
        kept = _keep(_clean(s.text), quotes, removed)
        if kept:
            sentences.append(kept)
    return _summary(question, sentences, refs, model, "gemini", removed)


def _get(obj: Any, name: str, default=None):
    return obj.get(name, default) if isinstance(obj, dict) else getattr(obj, name, default)


def _sentence_spans(text: str) -> list[tuple[int, int]]:
    spans, start = [], 0
    for m in SENTENCE_END.finditer(text):
        spans.append((start, m.end()))
        start = m.end()
    if start < len(text):
        spans.append((start, len(text)))
    return spans


def check(question: str, content: list, docs: list[dict], refs: list[SourceRef],
          model: str) -> Summary:
    """Claude: turn the text blocks and their citations into checked sentences."""
    removed: list[str] = []
    parts: list[tuple[int, int, list[Quote]]] = []
    full = ""
    for block in content:
        if _get(block, "type") != "text":  # thinking blocks and the like
            continue
        text = _get(block, "text", "") or ""
        quotes = []
        for c in _get(block, "citations") or []:
            i = _get(c, "document_index")
            cited = (_get(c, "cited_text") or "").strip()
            ok = (_get(c, "type") == "char_location" and isinstance(i, int)
                  and 0 <= i < len(docs) and cited and cited in docs[i]["source"]["data"])
            if ok:
                quotes.append(Quote(n=i + 1, text=cited))
            else:
                removed.append("a quote that is not in its passage")
        parts.append((len(full), len(full) + len(text), quotes))
        full += text

    sentences: list[Sentence] = []
    for a, b in _sentence_spans(full):
        quotes: list[Quote] = []
        for pa, pb, qs in parts:
            if pa < b and pb > a and full[max(pa, a):min(pb, b)].strip():
                quotes += [q for q in qs if q not in quotes]
        kept = _keep(_clean(full[a:b]), quotes, removed)
        if kept:
            sentences.append(kept)
    return _summary(question, sentences, refs, model, "claude", removed)


# ------------------------------------------------------------------ writing
def _claude(client, model: str, docs: list[dict], question: str):
    content = [*docs, {"type": "text", "text": f"Question: {question}"}]
    kwargs = dict(model=model, max_tokens=MAX_TOKENS, system=RULES,
                  messages=[{"role": "user", "content": content}])
    effort = os.environ.get("POL_WRITER_EFFORT", "low")
    if effort:
        try:
            return client.messages.create(**kwargs, output_config={"effort": effort})
        except Exception as e:  # a model without the effort setting: ask again without it
            if getattr(e, "status_code", None) != 400:
                raise
    return client.messages.create(**kwargs)


def _gemini(client, model: str, prompt: str) -> GeminiAnswer:
    config = {"system_instruction": GEMINI_RULES, "response_mime_type": "application/json",
              "response_json_schema": GeminiAnswer.model_json_schema()}
    # Thinking makes Gemini slow (the default level is medium); a short answer needs little.
    level = os.environ.get("POL_WRITER_EFFORT", "low")
    tries = ([{**config, "thinking_config": {"thinking_level": level}}] if level else []) + [config]
    for i, cfg in enumerate(tries):
        try:
            r = client.models.generate_content(model=model, contents=prompt, config=cfg)
            break
        except Exception as e:  # a model without that thinking level: ask again without it
            if error_code(e) != 400 or i == len(tries) - 1:
                raise
    text = (_get(r, "text") or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    if not text:
        raise RuntimeError("Gemini gave an empty answer")
    return GeminiAnswer.model_validate(json.loads(text))


def write_summary(question: str, refs: list[SourceRef], lib: AgentLibrary, client=None,
                  model: str | None = None, using: str | None = None) -> Summary:
    p = using or provider()
    model = model or os.environ.get("POL_WRITER_MODEL") or DEFAULT_MODEL[p]
    lang = question_language(question)
    client = client or make_client(p)
    if p == "gemini":
        texts = passages(lib, refs, lang)
        prompt = build_prompt(texts, question)
        fallback = os.environ.get("POL_WRITER_FALLBACK", GEMINI_FALLBACK)
        try:
            answer = _gemini(client, model, prompt)
        except Exception as e:  # busy or too slow: once more with the lighter model
            if error_code(e) not in BUSY or not fallback or fallback == model:
                raise
            model = fallback
            answer = _gemini(client, model, prompt)
        return check_gemini(question, answer, [t for t, _, _ in texts], refs, model)
    docs = build_documents(lib, refs, lang)
    msg = _claude(client, model, docs, question)
    return check(question, _get(msg, "content") or [], docs, refs, _get(msg, "model") or model)


def refs_from_answer(answer) -> list[SourceRef]:
    """The best passages of an AgentAnswer, in the order the app shows them."""
    return [SourceRef(agent=e.agent, source=e.source, section=e.section)
            for r in answer.results for e in r.items]
