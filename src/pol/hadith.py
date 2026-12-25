"""Brick H: hadith linked to ayat, with proof for every link.

Two rules keep this honest:
1. Hadith text is never typed. It is downloaded from the Hadith API (fawazahmed0/hadith-api)
   in Arabic, English and Urdu and stored exactly, with source URLs and SHA-256 fingerprints.
2. Every link between a hadith and an ayah (or a surah) needs a reason a script can check:
   - quotes        the hadith's Arabic contains the ayah's own words (checked against quran.json)
   - surah         the hadith names the surah; Key is the words that name it
   - tafsir:<slug> a tafsir in the app cites this hadith in its commentary; Key is a phrase that
                   must appear in that commentary. For one ayah, the commentary passage must
                   cover only that ayah; a passage on the whole surah means a link to the surah.
   If the check fails, the importer stops. The proof found is saved and shown in the app.

The links themselves live in data/hadith/links.csv (references only, no hadith text), so they
can be reviewed by a person (Checked column) and tracked in git.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from pol.questions import PACK
from pol.tafsir import EDITIONS, TafsirStore
from pol.textnorm import normalize

REF = "1"
URL = "https://raw.githubusercontent.com/fawazahmed0/hadith-api/{ref}/editions/{lang}-{book}/{number}.min.json"
LINKS = Path("data/hadith/links.csv")
OUT = Path("data/library/hadith.json")

COLLECTIONS = {
    "bukhari": "Sahih al-Bukhari",
    "muslim": "Sahih Muslim",
    "tirmidhi": "Jami at-Tirmidhi",
    "abudawud": "Sunan Abi Dawud",
}
LANGUAGES = {"ara": "ar", "eng": "en", "urd": "ur"}
TARGET = re.compile(r"^(Q(\d+):(\d+)|S(\d+))$")


class HadithError(ValueError):
    """A link or a downloaded hadith failed a check."""


@dataclass(frozen=True)
class Link:
    row: int
    target: str  # "Q1:7" (one ayah) or "S1" (the whole surah)
    collection: str
    number: str  # the Hadith API's number; for Muslim this is its running number
    basis: str
    key: str
    checked: str
    notes: str

    @property
    def hadith_id(self) -> str:
        return f"{self.collection}:{self.number}"

    @property
    def surah(self) -> int:
        m = TARGET.match(self.target)
        return int(m.group(2) or m.group(4))


def load_links(path: Path = LINKS, pack: dict[int, int] = PACK) -> list[Link]:
    """Read links.csv and check every row's shape (not yet its proof)."""
    links = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for i, r in enumerate(csv.DictReader(f), start=2):
            target = (r.get("Target") or "").strip()
            if not target:
                continue
            m = TARGET.match(target)
            if not m:
                raise HadithError(f"row {i}: target {target!r} must look like Q1:7 or S1")
            surah = int(m.group(2) or m.group(4))
            if surah not in pack or (m.group(3) and not 1 <= int(m.group(3)) <= pack[surah]):
                raise HadithError(f"row {i}: {target} is not in the app's surahs")
            coll = r["Collection"].strip()
            if coll not in COLLECTIONS:
                raise HadithError(f"row {i}: unknown collection {coll!r}")
            basis = r["Basis"].strip()
            if basis not in ("quotes", "surah") and not basis.startswith("tafsir:"):
                raise HadithError(f"row {i}: unknown basis {basis!r}")
            if basis == "quotes" and target.startswith("S"):
                raise HadithError(f"row {i}: 'quotes' needs one ayah, not a whole surah")
            if basis != "quotes" and not r.get("Key", "").strip():
                raise HadithError(f"row {i}: basis {basis!r} needs a Key")
            links.append(Link(i, target, coll, r["Number"].strip(), basis,
                              r.get("Key", "").strip(), r.get("Checked", "").strip(),
                              r.get("Notes", "").strip()))
    return links


def skeleton(text: str) -> str:
    """Letters only: no harakat, no alif, no spaces.

    The Qur'an's Uthmani spelling and ordinary hadith spelling differ mainly in alifs
    (العٰلمين vs العالمين, الصرٰط vs الصراط), so alifs are ignored when comparing.
    """
    t = normalize(text)
    t = t.replace("ء", "").replace("ئ", "ی")
    return re.sub(r"[\sا]", "", t)


def quoted_words(hadith_ar: str, ayah_ar: str, min_words: int = 3) -> str | None:
    """The longest run of the ayah's words that the hadith quotes, or None.

    A short ayah must be quoted whole; a longer one needs at least `min_words` words in a row.
    """
    words = ayah_ar.split()
    need = min(min_words, len(words))
    h = skeleton(hadith_ar)
    for size in range(len(words), need - 1, -1):
        for start in range(len(words) - size + 1):
            run = words[start:start + size]
            if skeleton(" ".join(run)) in h:
                return " ".join(run)
    return None


def _snippet(text: str, key: str, width: int = 70) -> str | None:
    """Find `key` in `text` (Arabic-script text is compared normalised) and return context."""
    arabic = bool(re.search(r"[\u0600-\u06FF]", key))
    hay = normalize(text) if arabic else text.casefold()
    needle = normalize(key) if arabic else key.casefold()
    i = hay.find(needle)
    if i < 0:
        return None
    return "..." + hay[max(0, i - width):i + len(needle) + width].replace("\n", " ").strip() + "..."


def prove(link: Link, hadith: dict, ayah_texts: dict[str, str], tafsir: TafsirStore) -> str:
    """Return the proof for one link as a sentence, or raise HadithError."""
    if link.basis == "quotes":
        quote = quoted_words(hadith["texts"]["ar"], ayah_texts[link.target])
        if not quote:
            raise HadithError(f"row {link.row}: {link.hadith_id} does not quote {link.target}")
        return f"The hadith quotes this ayah: {quote}"
    if link.basis == "surah":
        if not (_snippet(hadith["texts"]["ar"], link.key) or
                _snippet(hadith["texts"]["en"], link.key)):
            raise HadithError(f"row {link.row}: {link.hadith_id} does not contain {link.key!r}")
        return f"The hadith names this surah ({link.key})"
    slug = link.basis.split(":", 1)[1]
    ayat = ([link.target] if link.target.startswith("Q")
            else [f"Q{link.surah}:{a}" for a in range(1, PACK[link.surah] + 1)])
    for ayah_id in ayat:
        found = tafsir.text(slug, ayah_id)
        if not found:
            continue
        text, covers = found
        if link.target.startswith("Q") and len(covers) > 1:
            raise HadithError(f"row {link.row}: {slug} explains {covers[0]}-{covers[-1]} together;"
                              f" link {link.hadith_id} to S{link.surah} instead")
        snip = _snippet(text, link.key)
        if snip:
            return f"Cited in {slug} at {ayah_id}: {snip}"
    raise HadithError(f"row {link.row}: {link.key!r} not found in {slug} for {link.target}")


def basis_label(basis: str, surah_name: str) -> str:
    """The 'why is this hadith here' line the app shows."""
    if basis == "quotes":
        return "It quotes this ayah"
    if basis == "surah":
        return f"It is about Surah {surah_name}"
    slug = basis.split(":", 1)[1]
    ed = next((e for e in EDITIONS if e.slug == slug), None)
    return f"{ed.scholar} cites it in {ed.name}" if ed else f"Cited in {slug}"


def display_number(collection: str, arabic_number) -> str:
    """'Sahih Muslim 395' rather than the Hadith API's running number 878."""
    n = str(arabic_number)
    return n.split(".")[0] if collection == "muslim" else n


def parse_hadith_file(raw: bytes, number: str) -> dict:
    data = json.loads(raw.decode("utf-8"))
    rows = [h for h in data["hadiths"] if str(h["hadithnumber"]) == number]
    if len(rows) != 1:
        raise HadithError(f"hadith {number}: not found in the downloaded file")
    section = data["metadata"].get("section", {})
    return {**rows[0], "book_name": next(iter(section.values()), "").strip()}


def build(
    links: list[Link], fetch: Callable[[str], bytes], ayah_texts: dict[str, str],
    tafsir: TafsirStore, ref: str = REF,
) -> dict:
    hadiths: dict[str, dict] = {}
    for link in links:
        if link.hadith_id in hadiths:
            continue
        texts, files, first = {}, [], None
        for lang, code in LANGUAGES.items():
            url = URL.format(ref=ref, lang=lang, book=link.collection, number=link.number)
            raw = fetch(url)
            files.append({"url": url, "sha256": hashlib.sha256(raw).hexdigest()})
            h = parse_hadith_file(raw, link.number)
            texts[code] = h["text"]
            first = first or h
        hadiths[link.hadith_id] = {
            "id": link.hadith_id, "collection": link.collection,
            "collection_name": COLLECTIONS[link.collection], "number": link.number,
            "display_number": display_number(link.collection, first["arabicnumber"]),
            "book": first["reference"]["book"], "book_name": first["book_name"],
            "in_book": first["reference"]["hadith"], "grades": first.get("grades", []),
            "texts": texts, "files": files,
        }
    out_links = [
        {"target": lk.target, "hadith": lk.hadith_id, "basis": lk.basis, "key": lk.key,
         "proof": prove(lk, hadiths[lk.hadith_id], ayah_texts, tafsir),
         "checked": lk.checked, "notes": lk.notes}
        for lk in links
    ]
    return {"source": {"name": "Hadith API (fawazahmed0/hadith-api)", "ref": ref,
                       "url": "https://github.com/fawazahmed0/hadith-api"},
            "hadith": hadiths, "links": out_links}


def save(library: dict, path: Path = OUT) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(library, ensure_ascii=False, indent=1), encoding="utf-8")


class HadithStore:
    def __init__(self, library: dict):
        self.library = library

    @classmethod
    def load(cls, path: Path = OUT) -> HadithStore:
        return cls(json.loads(Path(path).read_text(encoding="utf-8")))

    def for_surah(self, number: int) -> list[dict]:
        """Hadith about a whole surah (links with target "S<number>")."""
        out = []
        for link in self.library["links"]:
            if link["target"] == f"S{number}":
                h = self.library["hadith"][link["hadith"]]
                out.append({**{k: v for k, v in h.items() if k != "files"}, "level": "surah",
                            "basis": link["basis"], "proof": link["proof"]})
        return out

    def for_ayah(self, ayah_id: str) -> list[dict]:
        """Hadith for this ayah first, then hadith about its whole surah; each hadith once."""
        surah = "S" + ayah_id[1:].split(":")[0]
        out, seen = [], set()
        for level, target in (("ayah", ayah_id), ("surah", surah)):
            for link in self.library["links"]:
                if link["target"] != target or link["hadith"] in seen:
                    continue
                seen.add(link["hadith"])
                h = self.library["hadith"][link["hadith"]]
                out.append({**{k: v for k, v in h.items() if k != "files"}, "level": level,
                            "basis": link["basis"], "proof": link["proof"]})
        return out
