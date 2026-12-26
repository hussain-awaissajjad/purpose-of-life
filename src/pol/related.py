"""Related ayat: other ayat of the Qur'an that explain a surah or one of its ayat.

Example: Al-Hijr 15:87, "We have given you seven of the oft-repeated and the great Qur'an",
is about Al-Fatihah as a whole; An-Nisa 4:69 explains "those You have blessed" in Al-Fatihah 7.

Look it up, never memorise: a link is kept only with proof. A tafsir in the library must quote
or name the ayah while it explains the surah, and
    1. the quote is found word for word in the stored tafsir passage, and
    2. the quote points at that ayah: its Arabic letters are found in the ayah (compared without
       vowel marks, as different printings write them differently), or it gives the ayah's number.
The links live in data/quran/related-ayat.csv (one row per proof); the ayat's texts in
data/raw/related-ayat.json (Arabic, Urdu by Maududi, English by Saheeh International). The
app shows Tanzil's Arabic, as for every ayah, when data/library/quran.json has the ayah.
"""

from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from pathlib import Path

from pydantic import BaseModel

from pol.questions import LABELS

LINKS_CSV = Path("data/quran/related-ayat.csv")
TEXTS_JSON = Path("data/raw/related-ayat.json")

# Vowel marks, Qur'anic signs and tatweel; then letters that printings write in different ways.
MARKS = re.compile("[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u08d3-\u08ff\u0640]")
SAME = str.maketrans({"ى": "ي", "ی": "ي", "ئ": "ي", "ۓ": "ي", "ے": "ي", "ک": "ك", "ۃ": "ه",
                      "ة": "ه", "ہ": "ه", "ھ": "ه", "ۂ": "ه", "ؤ": "و"})
SKIP = set("ءاأإآٱ")  # alif and hamza are written, left out or carried differently
MIN_LETTERS = 12  # a shorter Arabic quote is not enough to show which ayah it is
REF = re.compile(r"^(\d{1,3}):(\d{1,3})(?:-(\d{1,3}))?$")
NUMBER = re.compile(r"\((\d{1,3})\s*:\s*(\d{1,3})(?:\s*-\s*(\d{1,3}))?")


class RelatedProof(BaseModel):
    passage: str  # the tafsir passage key, "en-tafisr-ibn-kathir|Q1:1"
    name: str
    scholar: str
    language: str
    covers: list[str]
    quote: str  # exactly passage_text[start:end]
    start: int  # code points (Python)
    end: int
    start16: int  # UTF-16 (JavaScript), for marking the quote in the app
    end16: int


class RelatedAyah(BaseModel):
    target: str  # "S1" (the whole surah) or "Q1:7"
    ref: str  # "4:69-70"
    surah: int
    first: int
    last: int
    note: str  # why it is related, in a line
    proofs: list[RelatedProof]
    topics: list[str] = []  # "namaz": about Al-Fatihah in namaz (the Topic column, or the build)
    score: float = 0.0  # set by the related-ayat agent


def parse_ref(ref: str) -> tuple[int, int, int]:
    m = REF.match(ref.strip())
    if not m:
        raise ValueError(f"not an ayah reference: {ref!r} (write 15:87 or 4:69-70)")
    s, a1 = int(m.group(1)), int(m.group(2))
    a2 = int(m.group(3) or a1)
    if not (1 <= s <= 114 and 1 <= a1 <= a2):
        raise ValueError(f"not an ayah reference: {ref!r}")
    return s, a1, a2


def letters(text: str) -> str:
    """The Arabic letters only, written one way: for matching a quote with an ayah."""
    text = MARKS.sub("", text).translate(SAME)
    return "".join(c for c in text if "\u0621" <= c <= "\u064a" and c not in SKIP)


def points_at(quote: str, s: int, a1: int, a2: int, ayat_arabic: list[str]) -> bool:
    """Does the quote point at ayat s:a1..a2? Its number, or its Arabic found in the ayat."""
    for m in NUMBER.finditer(quote):
        ms, ma = int(m.group(1)), int(m.group(2))
        mb = int(m.group(3) or ma)
        if ms == s and ma <= a2 and mb >= a1:
            return True
    # A single letter standing alone is a pause sign some printings add (ط, ج, م), not text.
    q = letters(" ".join(w for w in quote.split() if len(w) > 1))
    return len(q) >= MIN_LETTERS and bool(ayat_arabic) and q in "".join(map(letters, ayat_arabic))


def load_links(path: Path = LINKS_CSV) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("Ayah") or "").strip()]
    for i, r in enumerate(rows, start=2):
        if r["Target"] not in LABELS or r["Target"].startswith("Course") or \
                r["Target"] == LABELS[-1]:
            raise ValueError(f"{path} row {i}: unknown target {r['Target']!r}")
        parse_ref(r["Ayah"])
        if "@" not in r["Proof"] or not r["Quote"].strip():
            raise ValueError(f"{path} row {i}: a link needs a Proof (edition@ayah) and a Quote")
    return rows


def _utf16(text: str, i: int) -> int:
    return len(text[:i].encode("utf-16-le")) // 2


def build_related(rows: list[dict], passages: dict[str, dict], texts: dict,
                  tanzil: dict[str, str] | None = None) -> tuple[dict, list[str]]:
    """The app's related.json and the problems found (links dropped, with why).

    passages: key -> {text, name, scholar, language, covers}; texts: data/raw/related-ayat.json;
    tanzil: "Q15:87" -> Arabic from data/library/quran.json, preferred for display.
    """
    problems: list[str] = []
    grouped: dict[tuple[str, str], dict] = {}
    for r in rows:
        s, a1, a2 = parse_ref(r["Ayah"])
        refs = [f"{s}:{a}" for a in range(a1, a2 + 1)]
        missing = [x for x in refs if x not in texts["ayat"]]
        if missing:
            problems.append(f"{r['Ayah']}: no text for {', '.join(missing)} "
                            "(run python scripts/fetch_related_ayat.py)")
            continue
        key = r["Proof"].replace("@", "|", 1)
        p = passages.get(key)
        if p is None:
            problems.append(f"{r['Ayah']}: proof passage {r['Proof']} is not in this build")
            continue
        quote = r["Quote"].strip()
        start = p["text"].find(quote)
        if start < 0:
            problems.append(f"{r['Ayah']}: the quote is not in {r['Proof']}")
            continue
        arabic = [texts["ayat"][x]["ar"] for x in refs]
        arabic += [tanzil[f"Q{x}"] for x in refs if tanzil and f"Q{x}" in tanzil]
        if not points_at(quote, s, a1, a2, arabic):
            problems.append(f"{r['Ayah']}: the quote in {r['Proof']} does not point at that ayah")
            continue
        end = start + len(quote)
        link = grouped.setdefault((r["Target"], r["Ayah"]), {
            "target": r["Target"], "ref": r["Ayah"], "surah": s, "first": a1, "last": a2,
            "note": r["Relation"].strip(), "proofs": [], "topics": []})
        for t in (r.get("Topic") or "").replace(";", " ").split():
            if t not in link["topics"]:
                link["topics"].append(t)
        link["proofs"].append(RelatedProof(
            passage=key, name=p["name"], scholar=p["scholar"], language=p["language"],
            covers=p["covers"], quote=quote, start=start, end=end,
            start16=_utf16(p["text"], start), end16=_utf16(p["text"], end)).model_dump())
    links = list(grouped.values())
    ayat = {}
    for link in links:
        for a in range(link["first"], link["last"] + 1):
            ref = f"{link['surah']}:{a}"
            t = texts["ayat"][ref]
            tz = (tanzil or {}).get(f"Q{ref}")
            ayat[ref] = {"ar": tz or t["ar"], "ar_source": "Tanzil" if tz else "quranenc",
                         "ur": t["ur"], "en": t["en"]}
    surahs = {str(n): texts["surahs"][str(n)] for n in sorted({x["surah"] for x in links})}
    by_target: dict[str, int] = defaultdict(int)
    for x in links:
        by_target[x["target"]] += 1
    return {"version": 1, "source": texts["source"], "surahs": surahs, "ayat": ayat,
            "links": links, "counts": dict(by_target)}, problems


def load_tanzil(path: Path = Path("data/library/quran.json")) -> dict[str, str]:
    """Tanzil's Arabic for every ayah ("Q15:87" -> text), without the Bismillah Tanzil puts at
    the start of each surah's first ayah."""
    if not path.exists():
        return {}
    from pol.answering import strip_bismillah

    lib = json.loads(path.read_text(encoding="utf-8"))
    by_id = {a["id"]: a for a in lib["ayat"]}
    bismillah = by_id.get("Q1:1", {}).get("text", "")
    out = {}
    for a in lib["ayat"]:
        text = a["text"]
        if a["ayah"] == 1 and a["surah"] not in (1, 9) and bismillah:
            text = strip_bismillah(text, bismillah)
        out[a["id"]] = text
    return out


def load_texts(path: Path = TEXTS_JSON) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


# ------------------------------------------------------------------ finding and fetching
QURAN_JSON = "https://cdn.jsdelivr.net/npm/quran-json@3.1.2/dist/{}"
RAW_DIR = Path("data/raw/quran-json")  # the whole Qur'an, downloaded once (not in git)
ARABIC_RUN = re.compile(r"[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff\ufb50-\ufdff\ufe70-\ufeff]+"
                        r"(?:[\s\u00a0]+[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff\ufb50-\ufdff"
                        r"\ufe70-\ufeff]+)*")
WORD = re.compile(r"\S+")


def fetch_quran_json(folder: Path = RAW_DIR) -> dict[str, list]:
    """quran-json's Arabic with English (Saheeh International) and Urdu (Maududi), all 114 surahs,
    downloaded once into data/raw/quran-json/ exactly as received."""
    import urllib.request

    folder.mkdir(parents=True, exist_ok=True)
    out = {}
    for lang in ("en", "ur"):
        path = folder / f"quran_{lang}.json"
        if not path.exists():
            with urllib.request.urlopen(QURAN_JSON.format(path.name), timeout=60) as r:
                path.write_bytes(r.read())
        out[lang] = json.loads(path.read_text(encoding="utf-8"))
    return out


def make_texts(rows: list[dict], quran: dict[str, list]) -> dict:
    """data/raw/related-ayat.json: the texts of exactly the ayat named in the links file."""
    en, ur = quran["en"], quran["ur"]
    surahs, ayat = {}, {}
    for r in rows:
        s, a1, a2 = parse_ref(r["Ayah"])
        ch = en[s - 1]
        surahs[str(s)] = {"name": ch["transliteration"], "arabic_name": ch["name"],
                          "meaning": ch["translation"], "ayat": ch["total_verses"]}
        for a in range(a1, a2 + 1):
            ayat[f"{s}:{a}"] = {"ar": en[s - 1]["verses"][a - 1]["text"],
                                "en": en[s - 1]["verses"][a - 1]["translation"],
                                "ur": ur[s - 1]["verses"][a - 1]["translation"]}
    source = {"arabic": "Uthmani text of The Noble Qur'an Encyclopedia (quranenc.com), via "
                        "quran-json; the app shows Tanzil's text instead when "
                        "data/library/quran.json has the ayah",
              "english": "Saheeh International, via Tanzil.net",
              "urdu": "Abul A'la Maududi, via Tanzil.net",
              "packaged_by": "quran-json 3.1.2 (npm, CC BY-SA 4.0), only the ayat named in "
                             "data/quran/related-ayat.csv",
              "note": "Check Tanzil's translation terms before any public or commercial use."}
    return {"source": source, "surahs": dict(sorted(surahs.items(), key=lambda kv: int(kv[0]))),
            "ayat": dict(sorted(ayat.items(), key=lambda kv: tuple(map(int, kv[0].split(":")))))}


def find_quotes(text: str, quran_ar: list) -> list[tuple[str, str, int]]:
    """Every ayah of the whole Qur'an a tafsir passage quotes: (ref, exact quote, position).

    The passage's vocalised Arabic runs are matched with the Qur'an on their letters; the longest
    stretch of whole words found inside one ayah (or a few in a row) is the quote."""
    index = []
    for s in quran_ar:
        joined, spans = "", []
        for v in s["verses"]:
            k = letters(v["text"])
            spans.append((len(joined), len(joined) + len(k), v["id"]))
            joined += k
        index.append((s["id"], joined, spans))
    out = []
    for m in ARABIC_RUN.finditer(text):
        if len(MARKS.findall(m.group(0))) < 6:  # the Qur'an is vocalised; Urdu prose is not
            continue
        words = [(m.start() + w.start(), m.start() + w.end(), letters(w.group(0)))
                 for w in WORD.finditer(m.group(0))]
        i = 0
        while i < len(words):
            k, j, last, hit = "", i, None, None
            while j < len(words):
                w = words[j][2]
                if len(text[words[j][0]:words[j][1]]) == 1 and j > i:  # a pause sign
                    j += 1
                    continue
                found = [(sid, joined.find(k + w), spans) for sid, joined, spans in index
                         if (k + w) in joined]
                if not found:
                    break
                k, last, hit, j = k + w, j, found, j + 1
            if last is not None and len(k) >= MIN_LETTERS and len(hit) == 1:  # one place only
                sid, at, spans = hit[0]
                ids = [n for x, y, n in spans if x < at + len(k) and y > at]
                ref = f"{sid}:{ids[0]}" + (f"-{ids[-1]}" if ids[-1] != ids[0] else "")
                out.append((ref, text[words[i][0]:words[last][1]], words[i][0]))
                i = last + 1
            else:
                i += 1
    return out


# ------------------------------------------------------------------ hadith the tafsirs quote
# Phrases in nearly every hadith: they show a hadith is quoted, not which one.
STOCK = tuple(sorted({letters(x) for x in (
    "صلى الله عليه وسلم", "رضي الله عنهما", "رضي الله عنها", "رضي الله عنه", "رسول الله",
    "النبي", "سمعت", "يقول", "قال", "حدثنا", "حدثني", "أخبرنا")}, key=len, reverse=True))
MIN_HADITH_LETTERS = 20  # without those phrases and without any ayah quoted inside the hadith


def quran_letters(*sources: dict[str, str]) -> tuple[list[str], list[str]]:
    """The Qur'an texts known to this build, as letters: (runs to look inside, single ayat).

    Each source maps "Q15:87" or "15:87" to its Arabic; ayat that follow each other in one
    source are joined, so a quote that runs over two ayat is still found."""
    runs, ayat = [], set()
    for src in sources:
        by_surah: dict[int, list[tuple[int, str]]] = defaultdict(list)
        for ref, text in src.items():
            s, a = ref.lstrip("Q").split(":")
            by_surah[int(s)].append((int(a), letters(text)))
        for items in by_surah.values():
            items.sort()
            run, prev = "", None
            for a, k in items:
                if prev is not None and a != prev + 1:
                    runs.append(run)
                    run = ""
                run, prev = run + k, a
                if len(k) >= 10:
                    ayat.add(k)
            runs.append(run)
    return runs, sorted(ayat, key=len, reverse=True)


def _weight(k: str, ayat: list[str]) -> int:
    for a in ayat:
        if a in k:
            k = k.replace(a, "")
    for s in STOCK:
        k = k.replace(s, "")
    return len(k)


def hadith_quotes(passages: dict[str, dict], hadith: dict[str, dict],
                  quran: tuple[list[str], list[str]]) -> dict[str, list[dict]]:
    """For each hadith, the tafsir passages that quote it: hadith id -> [RelatedProof dicts].

    Look it up, never memorise: the quote is cut from the passage itself, and its Arabic letters
    are found in the hadith's Arabic text (in one hadith only). Stock phrases (the salawat,
    "the Messenger of Allah said") and ayat quoted inside a hadith do not count towards the
    MIN_HADITH_LETTERS that are needed; a quote that is only Qur'an is not a hadith quote.
    For each passage the longest quote of each hadith is kept."""
    runs, ayat = quran
    texts = {hid: letters((h.get("texts") or {}).get("ar") or "") for hid, h in hadith.items()}
    texts = {hid: t for hid, t in texts.items() if t}
    best: dict[tuple[str, str], tuple[int, int, int]] = {}
    for key, p in passages.items():
        text = p["text"]
        for m in ARABIC_RUN.finditer(text):
            words = [(m.start() + w.start(), m.start() + w.end(), letters(w.group(0)))
                     for w in WORD.finditer(m.group(0))]
            i = 0
            while i < len(words):
                k, last, hits, j = "", None, [], i
                while j < len(words):
                    w = words[j][2]
                    if not w:
                        j += 1
                        continue
                    found = [hid for hid, t in texts.items() if (k + w) in t]
                    if not found:
                        break
                    k, last, hits, j = k + w, j, found, j + 1
                weight = _weight(k, ayat) if last is not None and len(hits) == 1 else 0
                if weight >= MIN_HADITH_LETTERS and not any(k in r for r in runs):
                    at = (key, hits[0])
                    if at not in best or weight > best[at][0]:
                        best[at] = (weight, words[i][0], words[last][1])
                    i = last + 1
                else:
                    i += 1
    out: dict[str, list[dict]] = defaultdict(list)
    for key, p in passages.items():  # in the library's order of tafsirs
        for hid in texts:
            if (key, hid) in best:
                _, start, end = best[(key, hid)]
                text = p["text"]
                out[hid].append(RelatedProof(
                    passage=key, name=p["name"], scholar=p["scholar"], language=p["language"],
                    covers=p["covers"], quote=text[start:end], start=start, end=end,
                    start16=_utf16(text, start), end16=_utf16(text, end)).model_dump())
    return dict(out)


def quran_json_texts(folder: Path = RAW_DIR) -> dict[str, str]:
    """The whole Qur'an's Arabic, if scripts/fetch_related_ayat.py has downloaded it."""
    path = folder / "quran_en.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {f"{s['id']}:{v['id']}": v["text"] for s in data for v in s["verses"]}
