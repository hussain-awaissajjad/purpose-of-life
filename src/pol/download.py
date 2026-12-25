"""One small download helper, shared by the tafsir and hadith importers."""

from __future__ import annotations

import time
import urllib.request


def fetch(url: str, tries: int = 3, timeout: int = 60) -> bytes:
    """Download a URL and return its bytes; retry a couple of times on network errors."""
    for attempt in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "purpose-of-life/0.1"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except OSError:
            if attempt == tries:
                raise
            time.sleep(2 * attempt)
    raise RuntimeError("unreachable")
