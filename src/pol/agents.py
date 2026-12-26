"""The agents: each one searches its own library and returns exact passages, never new text.

    Router         the question model (Model A on the phone, Model D online) picks the ayah,
                   the whole surah, or Not in library; it decides whether the agents run
    Tafheem agent  Maulana Maududi's notes in Tafheem ul Quran (the text typed from the book)
    Tafsir agent   the other tafsirs (Ibn Kathir, Maarif-ul-Quran, Bayan ul Quran, Fi Zilal,
                   Al-Muyassar, Al-Mukhtasar), split into sections
    Hadith agent   the hadith linked to the ayah or the surah (each link has a proof)
    Checker        code, not a model: every excerpt must be exactly the stored text

How an agent finds the section that answers a question
    1. Every long passage is cut into sections (paragraphs, or sentences for passages printed
       as one block). The cut positions are saved; the text itself is never changed.
    2. Each tafsir training question names its passage (`Source`). At build time each question
       is anchored to the section of that passage that best matches it and its note.
    3. A new question is compared (character TF-IDF, the same numbers as Model A) with
       (a) every section directly, which works when they share a script, and (b) the training
       questions, which works across languages: an Arabic question finds the Arabic version of
       a training question whose section is in English or Urdu.
    The same steps run in app/js/pol-agents.js on the phone; tests check both give the same
    sections. Results are typed with Pydantic, so a later writer agent (an LLM) can only point
    at sections that exist; the checker then rejects any quote that is not the stored text.
"""

from __future__ import annotations

import base64
import csv
import json
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import numpy as np
from pydantic import BaseModel
from sklearn.feature_extraction.text import TfidfVectorizer

from pol.namaz import is_namaz_question
from pol.questions import apply_study_rule
from pol.related import RelatedAyah
from pol.textnorm import normalize

TARGET, MAXIMUM = 700, 1400  # section size in characters: a few paragraphs, one idea
SENTENCE_END = re.compile(r"[.۔؟?!](?=\s)")
# The tafsir questions that say which passage answers them (Source column): the agents' bank.
TAFSIR_QUESTIONS = (Path("data/questions/tafsir-synthetic.csv"),
                    Path("data/questions/bayan-synthetic.csv"))
LANG_CODE = {"English": "en", "Urdu": "ur", "Roman Urdu": "ru", "Arabic": "ar"}
# How a section's score is made (see rank()): direct match, match through the training
# questions, and a small push for the ayah the router chose. Not tuned on any test set.
W_DIRECT, W_BANK, W_ROUTER, W_LANG = 0.45, 0.55, 0.10, 0.03
MIN_SCORE = 0.18  # below this an agent says it found nothing clear
RELATIVE = 0.6  # and a section must score at least this share of the best section found
MIN_HADITH = 0.20
ALSO_SEE = 0.15  # the router's second answer is also searched when it scores this much


# ------------------------------------------------------------------ sections
def _is_heading(line: str) -> bool:
    s = line.strip()
    return (0 < len(s) < 90 and not s.endswith((".", ":", ",", ";", ")", '"', "۔", "؟", "?"))
            and re.search(r"[A-Za-z]{3}", s) is not None)


def _pieces(text: str) -> list[tuple[int, int]]:
    """Paragraphs as (start, end) positions; a paragraph longer than MAXIMUM is cut at the end
    of a sentence (Bayan ul Quran and the Urdu Ibn Kathir are printed as one long block)."""
    out = []
    for m in re.finditer(r"[^\n]+", text):
        a, b = m.start(), m.end()
        if not text[a:b].strip():
            continue
        while b - a > MAXIMUM:
            ends = [e.end() for e in SENTENCE_END.finditer(text, a, a + MAXIMUM)]
            good = [e for e in ends if e - a >= TARGET] or ends
            cut = good[0] if good else (text.rfind(" ", a + TARGET, a + MAXIMUM) + 1 or a + MAXIMUM)
            if cut <= a:
                cut = a + MAXIMUM
            out.append((a, cut))
            a = cut
            while a < b and text[a] == " ":
                a += 1
        if a < b:
            out.append((a, b))
    return out


def split_sections(text: str) -> list[tuple[int, int]]:
    """Cut a passage into sections of about TARGET characters; a heading starts a new one."""
    sections: list[list[int]] = []
    for a, b in _pieces(text):
        heading = _is_heading(text[a:b])
        if (not sections or (heading and sections[-1][1] - sections[-1][0] >= 200)
                or sections[-1][1] - sections[-1][0] >= TARGET):
            sections.append([a, b])
        else:
            sections[-1][1] = b
    return [(a, b) for a, b in sections]


def _utf16(text: str, i: int) -> int:
    """A Python position as a JavaScript position (JavaScript counts UTF-16 units)."""
    return len(text[:i].encode("utf-16-le")) // 2


# ------------------------------------------------------------------ vectors (same as Model A)
class Vectorizer:
    """Model A's own TF-IDF (vocabulary and idf from model_a.json): sublinear tf, l2 norm."""

    def __init__(self, spec: dict) -> None:
        self.index = {g: i for i, g in enumerate(spec["vocab"])}
        self.idf = np.frombuffer(base64.b64decode(spec["idf"]), dtype="<f4").astype(float)
        lo, hi = spec["ngram_range"]
        self.analyze = TfidfVectorizer(analyzer="char_wb", ngram_range=(lo, hi),
                                       preprocessor=normalize).build_analyzer()

    def __call__(self, text: str) -> dict[int, float]:
        counts: dict[int, int] = defaultdict(int)
        for g in self.analyze(text):
            i = self.index.get(g)
            if i is not None:
                counts[i] += 1
        v = {i: (np.log(c) + 1.0) * self.idf[i] for i, c in counts.items()}
        norm = float(np.sqrt(sum(x * x for x in v.values())))
        return {i: x / norm for i, x in v.items()} if norm > 0 else {}


def question_language(q: str) -> str:
    """Same guess as the app: Latin letters -> en; Urdu-only letters -> ur; else ar."""
    if not re.search("[\u0600-\u06FF]", q):
        return "en"
    return "ur" if re.search("[ٹڈڑںےگپچژھہیک]", q) else "ar"


def cosine(a: dict[int, float], b: dict[int, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return float(sum(x * b.get(i, 0.0) for i, x in a.items()))


# ------------------------------------------------------------------ typed results
class Excerpt(BaseModel):
    agent: Literal["tafheem", "tafsir", "hadith", "namaz"]
    source: str  # a passage key ("en-tafsir-maarif-ul-quran|Q1:7"), "tafheem|fn9" or a hadith id
    name: str  # what the app shows: "Maarif-ul-Quran", "Tafheem ul Quran · Note 9"
    scholar: str
    language: str
    covers: list[str]  # the ayat (or "S1") this passage is about
    section: int  # which section of the passage (for hadith: 0)
    start: int  # Python positions of the excerpt inside the stored text
    end: int
    text: str  # exactly text[start:end]; the checker makes sure
    score: float
    matched: str = ""  # the training question that led here, shown as "answers questions like"


class AgentResult(BaseModel):
    agent: Literal["tafheem", "tafsir", "hadith", "namaz"]
    items: list[Excerpt]
    note: str = ""


class RouterDecision(BaseModel):
    label: str
    kind: Literal["ayah", "surah", "course", "none"]
    confidence: float
    top: list[tuple[str, float]]
    search: list[str]  # labels the agents give a push to


class AgentAnswer(BaseModel):
    question: str
    router: RouterDecision
    results: list[AgentResult]
    problems: list[str]  # what the checker removed, if anything
    related: list[RelatedAyah] = []  # other ayat of the Quran that explain this, best first
    namaz: bool = False  # a question about namaz: the namaz agent answered too


MAX_RELATED = 3  # related ayat shown with an answer; the details show all of them
W_PROOF = 0.015  # a related ayah more tafsirs quote comes a little first (up to 5)
MAX_PROOFS = 5
MAX_NAMAZ = 3  # sections the namaz agent brings, from three different tafsirs
W_NAMAZ = 0.01  # a section with more namaz words comes a little first (up to 6 words)
W_NAMAZ_HADITH = 0.05  # for a question about namaz: hadith and related ayat about namaz first


# ------------------------------------------------------------------ the library
@dataclass
class Section:
    key: str  # passage key
    index: int
    start: int
    end: int
    vec: dict[int, float]


class AgentLibrary:
    """Everything the agents search, read from the app's data bundle (the phone uses the same)."""

    def __init__(self, bundle: dict, agents: dict, model_spec: dict,
                 related: dict | None = None) -> None:
        self.vec = Vectorizer(model_spec)
        self.related = related or {"links": [], "ayat": {}}
        self._related_vecs: list[dict[int, float]] | None = None
        self.not_in_library = model_spec["not_in_library"]
        self.texts: dict[str, str] = dict(bundle["passages"])
        self.meta: dict[str, dict] = {}
        for key, p in agents["passages"].items():
            self.meta[key] = p
        for part, t in agents.get("tafheem", {}).items():
            key = f"tafheem|{part}"
            self.texts[key] = t["text"]
        self.sections: list[Section] = []
        self.by_key: dict[str, list[Section]] = defaultdict(list)
        for key, p in self.meta.items():
            text = self.texts[key]
            for i, (a, b) in enumerate(p["sections_py"]):
                s = Section(key, i, a, b, self.vec(text[a:b]))
                self.sections.append(s)
                self.by_key[key].append(s)
        self.bank = [(q, t, self.vec(q)) for q, t, *_ in agents["bank"]]
        self.topics = agents["topics"]
        self.hadith = bundle["hadith"]
        self.links = {**bundle["ayat"], **bundle.get("surahs", {})}
        nz = agents.get("namaz") or {}
        self.namaz_sections = {(k, i): s for k, i, s in nz.get("sections", [])}
        self.namaz_hadith = {h for h, _ in nz.get("hadith", [])}

    @classmethod
    def load(cls, folder: Path = Path("app/data")) -> AgentLibrary:
        read = lambda n: json.loads((folder / n).read_text(encoding="utf-8"))  # noqa: E731
        related = read("related.json") if (folder / "related.json").exists() else None
        return cls(read("details.json"), read("agents.json"), read("model_a.json"), related)

    # -------------------------------------------------------------- router
    def route(self, top: list[tuple[str, float]], min_confidence: float) -> RouterDecision:
        label, score = top[0]
        if score < min_confidence:
            label = self.not_in_library
        kind = ("none" if label == self.not_in_library
                else "course" if label.startswith("Course:")
                else "surah" if label.startswith("S") else "ayah")
        # A study course is a page of its own: the agents search only for questions.
        search = [label] if kind in ("ayah", "surah") else []
        if search and len(top) > 1 and top[1][1] >= ALSO_SEE \
                and top[1][0] != self.not_in_library and not top[1][0].startswith("Course:"):
            search.append(top[1][0])
        return RouterDecision(label=label, kind=kind, confidence=score,
                              top=[(a, float(b)) for a, b in top[:3]], search=search)

    # -------------------------------------------------------------- scoring
    def _scores(self, question: str, search: list[str], lang: str) -> dict[tuple[str, int], tuple]:
        q = self.vec(question)
        via: dict[tuple[str, int], tuple[float, str]] = {}
        for text, topic, v in self.bank:
            t = self.topics[topic]
            k = (t["p"], t["s"])
            s = cosine(q, v)
            if s > via.get(k, (0.0, ""))[0]:
                via[k] = (s, text)
        out = {}
        for sec in self.sections:
            k = (sec.key, sec.index)
            m = self.meta[sec.key]
            bank, matched = via.get(k, (0.0, ""))
            about = m["covers"] + m.get("also", [])
            push = W_ROUTER if any(lab in about for lab in search) else 0.0
            same = W_LANG if m["language"] == lang else 0.0
            out[k] = (W_DIRECT * cosine(q, sec.vec) + W_BANK * bank + push + same, matched)
        return out

    def _excerpt(self, agent, key: str, index: int, score: float, matched: str) -> Excerpt:
        m = self.meta[key]
        a, b = m["sections_py"][index]
        return Excerpt(agent=agent, source=key, name=m["name"], scholar=m["scholar"],
                       language=m["language"], covers=m["covers"], section=index, start=a,
                       end=b, text=self.texts[key][a:b], score=round(score, 4), matched=matched)

    @staticmethod
    def _cutoff(scores) -> float:
        best = max((v[0] for v in scores.values()), default=0.0)
        return max(MIN_SCORE, RELATIVE * best)

    def tafheem_agent(self, scores, search: list[str]) -> AgentResult:
        """Maududi's note on the chosen ayah always comes (the best one if it has two), and
        any other note of his that answers the question as well as the best sections do."""
        ranked = sorted(((v[0], k, v[1]) for k, v in scores.items()
                         if k[0].startswith("tafheem|")), reverse=True)
        cut = self._cutoff(scores)
        own = next((r for r in ranked
                    if any(lab in self.meta[r[1][0]]["covers"] for lab in search)), None)
        picked = [own] if own else []
        picked += [r for r in ranked if r is not own and r[0] >= cut][:2 - len(picked)]
        picked.sort(reverse=True)
        items = [self._excerpt("tafheem", k[0], k[1], s, m) for s, k, m in picked]
        return AgentResult(agent="tafheem", items=items,
                           note="" if items else "No note of Maududi clearly answers this.")

    def tafsir_agent(self, scores, n: int = 3) -> AgentResult:
        ranked = sorted(((v[0], k, v[1]) for k, v in scores.items()
                         if not k[0].startswith("tafheem|")), reverse=True)
        cut = self._cutoff(scores)
        items, seen = [], set()
        for s, k, m in ranked:
            slug = k[0].split("|")[0]
            if s < cut or len(items) == n:
                break
            if slug in seen:  # one section per tafsir: three different scholars
                continue
            seen.add(slug)
            items.append(self._excerpt("tafsir", k[0], k[1], s, m))
        return AgentResult(agent="tafsir", items=items,
                           note="" if items else "No tafsir section clearly answers this.")

    def hadith_agent(self, question: str, search: list[str], n: int = 2,
                     namaz: bool = False) -> AgentResult:
        q = self.vec(question)
        found = {}
        for lab in search:
            for link in self.links.get(lab, {}).get("hadith", []):
                h = self.hadith[link["id"]]
                s = max((cosine(q, self.vec(t)) for t in h["texts"].values() if t), default=0.0)
                if namaz and link["id"] in self.namaz_hadith:
                    s += W_NAMAZ_HADITH
                if "ar" not in h["texts"]:
                    continue
                if s > found.get(link["id"], (-1.0,))[0]:
                    found[link["id"]] = (s, h, link)
        # For a question about namaz, the hadith about namaz stay even when the words differ
        # (an Urdu or Arabic question and an English hadith): they are what was asked about.
        ranked = sorted((f for i, f in found.items()
                         if f[0] >= MIN_HADITH or (namaz and i in self.namaz_hadith)),
                        key=lambda x: (x[2]["level"] != "ayah", -x[0]))[:n]
        items = [Excerpt(agent="hadith", source=h["id"],
                         name=f"{h['collection_name']} {h['display_number']}", scholar="",
                         language="ar", covers=search[:1], section=0, start=0,
                         end=len(h["texts"]["ar"]), text=h["texts"]["ar"], score=round(s, 4),
                         matched=link["why"]) for s, h, link in ranked]
        return AgentResult(agent="hadith", items=items,
                           note="" if items else "No hadith is linked to this yet.")

    # -------------------------------------------------------------- namaz agent
    def namaz_agent(self, scores, skip: set[tuple[str, int]], n: int = MAX_NAMAZ) -> AgentResult:
        """For a question about namaz: the tafsir sections about Al-Fatihah in namaz (marked by
        the build from the words in them) that answer it best, one per tafsir, leaving out what
        the tafsir agent already brought."""
        ranked = sorted(((v[0] + W_NAMAZ * min(self.namaz_sections[k], 6), k, v[1])
                         for k, v in scores.items() if k in self.namaz_sections and k not in skip),
                        reverse=True)
        items, seen = [], set()
        for s, k, m in ranked:
            slug = k[0].split("|")[0]
            if len(items) == n:
                break
            if slug in seen:
                continue
            seen.add(slug)
            items.append(self._excerpt("namaz", k[0], k[1], s, m))
        return AgentResult(agent="namaz", items=items,
                           note="" if items else "No tafsir section about namaz is in this build.")

    # -------------------------------------------------------------- related-ayat agent
    def related_text(self, link: dict) -> str:
        """What a related ayah is compared with: why it is related, and its translations. (The
        tafsirs' words around each quote were tried too, and made the choice worse.)"""
        parts = [link["note"]]
        for a in range(link["first"], link["last"] + 1):
            t = self.related["ayat"][f"{link['surah']}:{a}"]
            parts += [t["en"], t["ur"]]
        return " ".join(parts)

    def related_agent(self, question: str, label: str, n: int = MAX_RELATED,
                      namaz: bool = False) -> list[RelatedAyah]:
        """The ayat elsewhere in the Quran, linked (with proof) to this ayah or surah, closest to
        the question first. For a question about namaz, the surah's related ayat about namaz
        come in too, a little first. Their texts are pasted from the library."""
        links = self.related["links"]
        if self._related_vecs is None:
            self._related_vecs = [self.vec(self.related_text(x)) for x in links]
        q = self.vec(question)
        surah = surah_of(label)
        found = []
        for i, (x, v) in enumerate(zip(links, self._related_vecs, strict=True)):
            about = namaz and "namaz" in x.get("topics", []) and surah_of(x["target"]) == surah
            if x["target"] == label or about:
                s = cosine(q, v) + W_PROOF * (min(len(x["proofs"]), MAX_PROOFS) - 1)
                found.append((round(s + (W_NAMAZ_HADITH if about else 0.0), 4), i))
        found.sort(key=lambda t: (-t[0], t[1]))
        return [RelatedAyah(**links[i], score=s) for s, i in found[:n]]

    # -------------------------------------------------------------- checker
    def check(self, results: list[AgentResult]) -> tuple[list[AgentResult], list[str]]:
        """Keep only excerpts that are exactly the stored text at the stored place."""
        problems, out = [], []
        for r in results:
            keep = []
            for e in r.items:
                if e.agent == "hadith":
                    ok = e.source in self.hadith and self.hadith[e.source]["texts"]["ar"] == e.text
                else:
                    t = self.texts.get(e.source)
                    ok = t is not None and t[e.start:e.end] == e.text and e.source in self.meta
                (keep if ok else problems).append(e if ok else f"{e.agent}: {e.source} removed")
            out.append(r.model_copy(update={"items": keep}))
        return out, problems

    def answer(self, question: str, top: list[tuple[str, float]], min_confidence: float,
               lang: str = "en") -> AgentAnswer:
        router = self.route(apply_study_rule(question, list(top)), min_confidence)
        results: list[AgentResult] = []
        asked = router.kind in ("ayah", "surah")
        namaz = asked and bool(self.namaz_sections) and is_namaz_question(question)
        if asked:
            scores = self._scores(question, router.search, lang)
            tafsir = self.tafsir_agent(scores)
            results = [self.tafheem_agent(scores, router.search), tafsir]
            if namaz:  # the namaz agent: sections about Al-Fatihah in namaz
                skip = {(e.source, e.section) for e in tafsir.items}
                results.append(self.namaz_agent(scores, skip))
            search = router.search
            if namaz and f"S{surah_of(router.label)}" not in search:
                search = search + [f"S{surah_of(router.label)}"]  # namaz hadith are the surah's
            results.append(self.hadith_agent(question, search, namaz=namaz))
        results, problems = self.check(results)
        related = self.related_agent(question, router.label, namaz=namaz) if asked else []
        return AgentAnswer(question=question, router=router, results=results, problems=problems,
                           related=related, namaz=namaz)


def surah_of(label: str) -> int:
    """"S1" and "Q1:7" -> 1."""
    return int(label.lstrip("SQ").split(":")[0])


# ------------------------------------------------------------------ building agents.json
def build_agents(passages: dict[str, dict], tafheem_notes: dict[str, dict], vec: Vectorizer,
                 questions_csv: Path | tuple[Path, ...] = TAFSIR_QUESTIONS) -> dict:
    """passages: key -> {text, name, scholar, language, covers}; tafheem_notes: part -> {...}.

    Cuts every passage into sections and anchors each tafsir training question to the
    section of its source passage that matches it best.
    """
    meta: dict[str, dict] = {}
    texts: dict[str, str] = {}
    for key, p in passages.items():
        texts[key] = p["text"]
        meta[key] = {k: p[k] for k in ("name", "scholar", "language", "covers")}
        # A full tafsir's passage on a surah's first ayah is where it introduces the surah
        # (the same rule as the app's whole-surah answer), so a question about the whole
        # surah pushes it too.
        first = p["covers"][0]
        if p.get("kind") == "full" and first.endswith(":1"):
            meta[key]["also"] = ["S" + first[1:].split(":")[0]]
    for part, n in tafheem_notes.items():
        key = f"tafheem|{part}"
        texts[key] = n["text"]
        meta[key] = {"name": n["name"], "scholar": n["scholar"], "language": "ur",
                     "covers": [n["target"]]}
    for key, m in meta.items():
        spans = [(0, len(texts[key]))] if key.startswith("tafheem|") else \
            split_sections(texts[key])
        m["sections_py"] = [list(s) for s in spans]
        m["sections"] = [[_utf16(texts[key], a), _utf16(texts[key], b)] for a, b in spans]

    # Group the tafsir questions by their source passage and note: one topic each.
    groups: dict[tuple[str, str], list[tuple[str, str]]] = defaultdict(list)
    label_of: dict[tuple[str, str], str] = {}
    for path in [questions_csv] if isinstance(questions_csv, Path) else questions_csv:
        if not Path(path).exists():
            continue
        with open(path, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                src, q = (row.get("Source") or "").strip(), row["Question"].strip()
                if src and q:
                    key = (src, (row.get("Notes") or "").strip())
                    groups[key].append((q, LANG_CODE.get(row.get("Language", ""), "en")))
                    label_of.setdefault(key, row["Answer"].strip())
    topics, bank, unknown = [], [], []
    for (src, note), pairs in groups.items():
        qs = [q for q, _ in pairs]
        where, _, at = src.partition("@")
        key = f"tafheem|{at}" if where == "tafheem" else f"{where}|{at}"
        if key not in meta:
            unknown.append(src)
            continue
        spans = meta[key]["sections_py"]
        topic_vec = vec(note + " " + " ".join(qs))
        best = max(range(len(spans)),
                   key=lambda i: cosine(topic_vec, vec(texts[key][spans[i][0]:spans[i][1]])))
        topics.append({"p": key, "s": best, "note": note, "label": label_of[(src, note)]})
        bank += [[q, len(topics) - 1, lang] for q, lang in pairs]
    return {"version": 1, "passages": meta,
            "tafheem": {p: {"text": n["text"]} for p, n in tafheem_notes.items()},
            "topics": topics, "bank": bank, "unknown_sources": sorted(set(unknown))}
