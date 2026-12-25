"""Brick T: tafsir (commentary) for the ayat in the app, stored exactly as published.

Nothing here writes, shortens or edits commentary. The importer downloads each edition's file
for each surah from the Tafsir API (static JSON files on GitHub, compiled from quran.com and the
Quranic Universal Library), checks it, and saves the text with its source URL and a SHA-256
fingerprint, the same way Brick 1 stores the Qur'an.

Some tafsirs explain several ayat in one passage (Bayan ul Quran explains 1:6 and 1:7 together).
The source repeats that passage under every ayah it covers; we store it once with the list of
ayat it covers, so the app can say "this commentary covers 1:6-7".
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path

from pol.questions import PACK

REF = "v1.2.3"  # a pinned release of the Tafsir API, so a rebuild gives exactly the same text
URL = "https://raw.githubusercontent.com/spa5k/tafsir_api/{ref}/tafsir/{slug}/{surah}.json"
OUT = Path("data/library/tafsir.json")


class TafsirError(ValueError):
    """The downloaded data is not what we expected. Stop rather than show wrong commentary."""


@dataclass(frozen=True)
class Edition:
    slug: str  # the Tafsir API's name for this edition
    name: str  # what the app shows
    scholar: str
    language: str  # "en", "ur" or "ar"
    kind: str  # "short" (a few lines per ayah) or "full"


# The order here is the order of the tabs in the app. Short ones first.
EDITIONS = [
    Edition("en-tafsir-al-mukhtasar", "Al-Mukhtasar", "Tafsir Center for Quranic Studies",
            "en", "short"),
    Edition("ar-tafsir-muyassar", "Al-Muyassar", "King Fahd Glorious Qur'an Printing Complex",
            "ar", "short"),
    Edition("tafsir-bayan-ul-quran", "Bayan ul Quran", "Dr. Israr Ahmad", "ur", "full"),
    Edition("en-tafisr-ibn-kathir", "Tafsir Ibn Kathir (abridged)", "Hafiz Ibn Kathir",
            "en", "full"),
    Edition("ur-tafseer-ibn-e-kaseer", "Tafsir Ibn Kathir", "Hafiz Ibn Kathir", "ur", "full"),
    Edition("en-tafsir-maarif-ul-quran", "Maarif-ul-Quran", "Mufti Muhammad Shafi", "en", "full"),
    Edition("tafsir-fe-zalul-quran-syed-qatab", "Fi Zilal al-Quran", "Sayyid Qutb", "ur", "full"),
    Edition("ar-tafsir-ibn-kathir", "Tafsir Ibn Kathir", "Hafiz Ibn Kathir", "ar", "full"),
]


def parse_surah_file(raw: bytes, surah: int) -> dict[int, str]:
    """Read one downloaded surah file into {ayah number: text}.

    The Tafsir API uses two shapes: a plain list of ayat, or {"ayahs": [...]}. Ayat with no
    commentary are simply missing from the file.
    """
    data = json.loads(raw.decode("utf-8"))
    rows = data["ayahs"] if isinstance(data, dict) else data
    if not isinstance(rows, list):
        raise TafsirError(f"surah {surah}: unexpected file shape")
    out: dict[int, str] = {}
    for row in rows:
        if int(row["surah"]) != surah:
            raise TafsirError(f"surah {surah}: file contains surah {row['surah']}")
        text = row.get("text") or ""
        if text.strip():
            out[int(row["ayah"])] = text
    return out


def group_identical(texts: dict[str, str]) -> list[dict]:
    """{ayah id: text} -> [{"covers": [ids...], "text": text}], one entry per distinct text.

    Order follows the first ayah of each passage, so the result reads like the book.
    """
    entries: dict[str, list[str]] = {}
    for ayah_id, text in texts.items():
        entries.setdefault(text, []).append(ayah_id)
    return [{"covers": ids, "text": text} for text, ids in entries.items()]


def fingerprint(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def build(
    fetch: Callable[[str], bytes], editions=EDITIONS, pack: dict[int, int] = PACK, ref: str = REF
) -> dict:
    """Download every edition for every surah in the pack and return the library dict."""
    out = {"source": {"name": "Tafsir API (spa5k/tafsir_api)", "ref": ref,
                      "url": "https://github.com/spa5k/tafsir_api"}, "editions": []}
    for ed in editions:
        files, texts, missing = [], {}, []
        for surah, n_ayat in pack.items():
            url = URL.format(ref=ref, slug=ed.slug, surah=surah)
            raw = fetch(url)
            files.append({"url": url, "sha256": fingerprint(raw)})
            by_ayah = parse_surah_file(raw, surah)
            extra = set(by_ayah) - set(range(1, n_ayat + 1))
            if extra:
                raise TafsirError(f"{ed.slug} surah {surah}: ayat {sorted(extra)} do not exist")
            for a in range(1, n_ayat + 1):
                if a in by_ayah:
                    texts[f"Q{surah}:{a}"] = by_ayah[a]
                else:
                    missing.append(f"Q{surah}:{a}")
        out["editions"].append({**asdict(ed), "files": files, "missing": missing,
                                "entries": group_identical(texts)})
    return out


def save(library: dict, path: Path = OUT) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(library, ensure_ascii=False, indent=1), encoding="utf-8")


class TafsirStore:
    """Look up the commentary that covers an ayah, in every edition that has one."""

    def __init__(self, library: dict):
        self.library = library
        self._index: dict[str, list[tuple[dict, dict]]] = {}
        for ed in library["editions"]:
            for entry in ed["entries"]:
                for ayah_id in entry["covers"]:
                    self._index.setdefault(ayah_id, []).append((ed, entry))

    @classmethod
    def load(cls, path: Path = OUT) -> TafsirStore:
        return cls(json.loads(Path(path).read_text(encoding="utf-8")))

    def for_ayah(self, ayah_id: str) -> list[dict]:
        return [
            {"slug": ed["slug"], "name": ed["name"], "scholar": ed["scholar"],
             "language": ed["language"], "kind": ed["kind"], "covers": entry["covers"],
             "text": entry["text"]}
            for ed, entry in self._index.get(ayah_id, [])
        ]

    def for_surah(self, number: int) -> list[dict]:
        """For a question about a whole surah: each full tafsir's passage on its first ayah.

        That is where these editions introduce a surah (its names, virtues, why it was revealed)
        or explain the whole surah in one passage. Short tafsirs have no introduction.
        """
        items = [t for t in self.for_ayah(f"Q{number}:1") if t["kind"] == "full"]
        return sorted(items, key=lambda t: -len(t["covers"]))  # whole-surah passages first

    def text(self, slug: str, ayah_id: str) -> tuple[str, list[str]] | None:
        """The passage of one edition covering this ayah, and the ayat it covers."""
        for ed, entry in self._index.get(ayah_id, []):
            if ed["slug"] == slug:
                return entry["text"], entry["covers"]
        return None
