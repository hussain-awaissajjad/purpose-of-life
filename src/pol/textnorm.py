"""Normalise question text so the same word matches however people type it.

Used only for matching and search. The Qur'an text shown in the app is never normalised:
it always comes unchanged from the library.
"""

from __future__ import annotations

import re
import unicodedata

# Harakat, Qur'anic annotation marks and the tatweel (the stretching line in كـــتاب).
_MARKS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")

# Arabic and Urdu write some letters differently. Map them to one form so that
# "الله" (Arabic) and "اللہ" (Urdu) become the same string.
_LETTERS = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",  # alef with hamza or madda -> plain alef
    "ي": "ی", "ى": "ی",  # Arabic yeh / alef maqsura -> Urdu yeh
    "ك": "ک",  # Arabic kaf -> Urdu kaf
    "ه": "ہ", "ة": "ہ", "ۃ": "ہ",  # heh and ta marbuta forms -> Urdu heh
    "ؤ": "و",
})

# Punctuation in Latin and Arabic script becomes a space.
_PUNCT = re.compile(r"[\"'`“”‘’?!.,;:()\[\]{}\-–—_/\\|؟،؛۔]+")
_SPACES = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Return a lower-case, mark-free, letter-unified version of text."""
    t = unicodedata.normalize("NFKC", text)
    t = _MARKS.sub("", t)
    t = t.translate(_LETTERS)
    t = t.lower()  # affects Latin letters only
    t = _PUNCT.sub(" ", t)
    return _SPACES.sub(" ", t).strip()
