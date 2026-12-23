"""Import the Tanzil Qur'an text into the Purpose of Life library.

Brick 1 (solution, with explanations). Read the comments top to bottom: every block says
what it does and why.

Source file: tanzil.net -> Download -> Quran type "Uthmani", output format
"Text (with aya numbers)". Each line looks like:  sura|aya|text
Lines starting with "#" are Tanzil's licence notice and must be skipped,
never deleted from the raw file.
"""

from __future__ import annotations  # lets us write "Ayah | None" on older Pythons too

import hashlib  # makes the SHA-256 fingerprint
import json  # writes the library file
from collections import defaultdict  # a dict that creates empty lists for new keys
from dataclasses import asdict, dataclass  # dataclass = a small class that just holds data
from pathlib import Path  # safer file paths on Windows and Linux

# ---------------------------------------------------------------------------
# Constants: fixed facts written once, so the rest of the code never repeats them.
# ---------------------------------------------------------------------------
SOURCE_NAME = "Tanzil Quran Text (Uthmani)"
SOURCE_URL = "https://tanzil.net"
TOTAL_SURAHS = 114
TOTAL_AYAT = 6236


class LibraryError(Exception):
    """Raised when source data is broken. Never silently fix bad data: stop and report."""


@dataclass(frozen=True)  # frozen=True means an Ayah can't be changed after it is made
class Ayah:
    id: str  # "Q112:1"
    surah: int  # 1..114
    ayah: int  # 1..286
    text: str  # exactly as in the source, never edited


def parse_line(line: str) -> Ayah | None:
    """Turn one line of the Tanzil file into an Ayah, or None for blank/comment lines."""
    # 1. Remove spaces and the newline at both ends: "1|1|abc\n" -> "1|1|abc".
    s = line.strip()

    # 2. Blank lines and Tanzil's licence lines ("# ...") carry no ayah: skip them.
    if not s or s.startswith("#"):
        return None

    # 3. Split into at most 3 parts. The "2" matters: if the text itself ever held a "|",
    #    it would stay inside the text instead of creating a 4th part.
    parts = s.split("|", 2)
    if len(parts) != 3:
        raise LibraryError(f"expected 'sura|aya|text', got: {line!r}")

    # 4. Turn the two numbers from text into int. int("x") raises ValueError, which we turn
    #    into our own LibraryError so the caller sees one clear kind of error.
    try:
        surah = int(parts[0])
        ayah = int(parts[1])
    except ValueError as err:
        raise LibraryError(f"surah and ayah must be numbers: {line!r}") from err

    # 5. Sanity checks: numbering starts at 1, and an ayah can never be empty.
    text = parts[2].strip()
    if surah < 1 or ayah < 1:
        raise LibraryError(f"surah and ayah start at 1: {line!r}")
    if not text:
        raise LibraryError(f"empty ayah text: {line!r}")

    # 6. Build the record. The id format "Q1:2" is what the model and the app use everywhere.
    return Ayah(id=f"Q{surah}:{ayah}", surah=surah, ayah=ayah, text=text)


def load_tanzil(path: str | Path) -> list[Ayah]:
    """Read the whole file and return the ayat in file order."""
    ayat = []
    # encoding="utf-8" is essential: Windows would otherwise guess a wrong encoding and
    # break the Arabic letters.
    with open(path, encoding="utf-8") as f:
        for line in f:  # reads one line at a time, so even big files use little memory
            ayah = parse_line(line)
            if ayah is not None:  # skip blank and comment lines
                ayat.append(ayah)
    return ayat


def validate(
    ayat: list[Ayah],
    expected_surahs: int = TOTAL_SURAHS,
    expected_ayat: int = TOTAL_AYAT,
) -> None:
    """Raise LibraryError unless the library is complete and clean.

    Default numbers are for the full Qur'an; the tests pass smaller numbers for the sample file.
    """
    # Check 1: no ayah appears twice. A set keeps only unique values, so if the set is
    # smaller than the list, something was repeated.
    ids = [a.id for a in ayat]
    if len(ids) != len(set(ids)):
        raise LibraryError("duplicate ids found")

    # Check 2: the total number of ayat is exactly right.
    if len(ayat) != expected_ayat:
        raise LibraryError(f"expected {expected_ayat} ayat, got {len(ayat)}")

    # Group ayah numbers by surah: {1: [1, 2, ..., 7], 2: [1, 2, ..., 286], ...}
    by_surah: dict[int, list[int]] = defaultdict(list)
    for a in ayat:
        by_surah[a.surah].append(a.ayah)

    # Check 3: the number of different surahs is right.
    if len(by_surah) != expected_surahs:
        raise LibraryError(f"expected {expected_surahs} surahs, got {len(by_surah)}")

    # Check 4: inside each surah the ayat run 1, 2, 3 ... with nothing missing.
    # range(1, n + 1) is the perfect sequence; anything else means a gap.
    for surah, numbers in by_surah.items():
        if sorted(numbers) != list(range(1, len(numbers) + 1)):
            raise LibraryError(f"gap in the ayah numbers of surah {surah}")


def fingerprint(path: str | Path) -> str:
    """Return the SHA-256 hex digest of the file's raw bytes (64 characters).

    Change even one letter of the file and this code changes completely, so saving it proves
    later that the Qur'an text we used is exactly the file we downloaded.
    """
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_library(ayat: list[Ayah], out_path: str | Path, source_file: str | Path) -> None:
    """Write the library JSON, with the source and its fingerprint on top."""
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)  # create data/library/ if it is missing

    data = {
        "source": {
            "name": SOURCE_NAME,
            "url": SOURCE_URL,
            "file": Path(source_file).name,
            "sha256": fingerprint(source_file),
        },
        # asdict turns each Ayah into a plain dict that JSON understands
        "ayat": [asdict(a) for a in ayat],
    }

    # ensure_ascii=False keeps Arabic readable in the file instead of \u0628\u0633...
    # indent=1 puts one ayah per few lines, so the file is easy to read and to diff in Git.
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def main(raw: str = "data/raw/quran-uthmani.txt", out: str = "data/library/quran.json") -> None:
    """Load -> validate -> save, then print a one-line summary."""
    ayat = load_tanzil(raw)
    validate(ayat)
    save_library(ayat, out, source_file=raw)
    short_hash = fingerprint(raw)[:12]
    print(f"OK: {len(ayat)} ayat from {TOTAL_SURAHS} surahs -> {out} (sha256 {short_hash}...)")
