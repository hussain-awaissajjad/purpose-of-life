"""Tafheem ul Quran (Maulana Maududi) from a scanned PDF, shown as images of the printed page.

The PDF is a scan: it has no text, only pictures of pages. Retyping it (by a person or by AI)
could change words, so the app shows the scan itself. This module cuts each footnote out of
the page and saves it as an image; what the user sees is exactly what is printed.

Where each footnote sits is recorded in data/tafheem/segments.csv as fractions of the page
height (0 = top, 1 = bottom), measured on one specific PDF file. The importer checks that file's
SHA-256 first, so a different scan cannot be cut in the wrong places by mistake.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from pol.questions import PACK

SEGMENTS = Path("data/tafheem/segments.csv")
PDF = Path("data/raw/tafheem/001_Surah_Al_Fatihah.pdf")
OUT = Path("data/library/tafheem")
# The file the positions in segments.csv were measured on (from QuranUrdu.com, 8 pages).
PDF_SHA256 = "4bf2074999065887f14a2a1185f8b644388e8e4c0a37192bd7360c2850590b53"
LEFT, RIGHT = 0.10, 0.91  # the text column, as fractions of the page width

SOURCE = {
    "title": "Tafheem ul Quran, volume 1",
    "author": "Maulana Syed Abul A'la Maududi",
    "publisher": "Idara Tarjuman ul Quran, Lahore",
    "scan": "QuranUrdu.com",
}
TARGET = re.compile(r"^(Q(\d+):(\d+)|S(\d+))$")


class TafheemError(ValueError):
    pass


@dataclass(frozen=True)
class Segment:
    part: str  # "fn5" or "intro"
    target: str  # "Q1:4" or "S1"
    label: str
    pdf_page: int  # 1-based page in the PDF
    book_page: int  # page number printed in the book
    top: float
    bottom: float


def load_segments(path: Path = SEGMENTS, pack: dict[int, int] = PACK) -> list[Segment]:
    out = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for i, r in enumerate(csv.DictReader(f), start=2):
            m = TARGET.match(r["Target"].strip())
            if not m:
                raise TafheemError(f"row {i}: target {r['Target']!r} must look like Q1:4 or S1")
            surah = int(m.group(2) or m.group(4))
            if surah not in pack or (m.group(3) and not 1 <= int(m.group(3)) <= pack[surah]):
                raise TafheemError(f"row {i}: {r['Target']} is not in the app's surahs")
            top, bottom = float(r["Top"]), float(r["Bottom"])
            if not 0 <= top < bottom <= 1:
                raise TafheemError(f"row {i}: need 0 <= Top < Bottom <= 1")
            out.append(Segment(r["Part"].strip(), r["Target"].strip(), r["Label"].strip(),
                               int(r["PdfPage"]), int(r["BookPage"]), top, bottom))
    return out


def notes_from_transcript(path: Path | None, segments: list[Segment]) -> dict:
    """The typed text for each piece, keyed by part ("fn5"), if a transcript file exists."""
    if path is None or not Path(path).exists():
        return {}
    known = {s.part: s.target for s in segments}
    notes = {}
    for p in load_transcript(path):
        if p.part not in known:
            raise TafheemError(f"{p.part} is in the transcript but not in segments.csv")
        if known[p.part] != p.target:
            raise TafheemError(
                f"{p.part}: transcript says {p.target}, segments say {known[p.part]}")
        notes[p.part] = {"target": p.target, "pages": p.pages, "on": p.on,
                         "checked": p.checked, "paragraphs": p.paragraphs}
    return notes


def build(pdf: Path = PDF, segments: list[Segment] | None = None, out: Path = OUT,
          expected_sha256: str | None = PDF_SHA256, dpi: int = 150,
          transcript: Path | None = None) -> dict:
    """Cut every segment out of the PDF as a grayscale PNG and write manifest.json."""
    import pymupdf  # only needed for this import step

    raw = Path(pdf).read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if expected_sha256 and sha != expected_sha256:
        raise TafheemError(f"{pdf} is not the PDF the positions were measured on "
                           f"(SHA-256 {sha[:12]}..., expected {expected_sha256[:12]}...)")
    segments = segments if segments is not None else load_segments()
    out.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(stream=raw, filetype="pdf")
    parts, count = [], {}
    for seg in segments:
        if not 1 <= seg.pdf_page <= doc.page_count:
            raise TafheemError(f"{seg.part}: the PDF has no page {seg.pdf_page}")
        page = doc[seg.pdf_page - 1]
        w, h = page.rect.width, page.rect.height
        clip = pymupdf.Rect(LEFT * w, seg.top * h, RIGHT * w, seg.bottom * h)
        pix = page.get_pixmap(dpi=dpi, clip=clip, colorspace=pymupdf.csGRAY)
        count[seg.part] = count.get(seg.part, 0) + 1
        name = f"{seg.part}_{count[seg.part]}.png"
        pix.save(str(out / name))
        parts.append({"part": seg.part, "target": seg.target, "label": seg.label,
                      "book_page": seg.book_page, "image": name,
                      "width": pix.width, "height": pix.height})
    manifest = {"source": {**SOURCE, "pdf_sha256": sha, "dpi": dpi}, "parts": parts,
                "notes": notes_from_transcript(transcript, segments)}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
    return manifest


TRANSCRIPT = Path("data/raw/tafheem/fatihah_text.txt")
_HEADER = re.compile(r"^\[(\w+)\s*\|\s*([^|]+?)\s*\|\s*page ([\d-]+)\s*\|\s*on:\s*([^|]*?)\s*\|"
                     r"\s*checked:\s*([^\]]*?)\s*\]$")


@dataclass
class Piece:
    """One footnote (or the introduction) as typed from the page: printed lines kept as lines."""

    part: str
    target: str
    pages: str
    on: str  # the words of the translation this footnote number is attached to
    checked: str  # who checked it against the page, and when ("" = not checked yet)
    lines: list[str]  # printed lines; "" marks a paragraph break

    @property
    def paragraphs(self) -> list[str]:
        out, cur = [], []
        for line in self.lines + [""]:
            if line:
                cur.append(line)
            elif cur:
                out.append(" ".join(cur))
                cur = []
        return out

    @property
    def printed_lines(self) -> list[str]:
        return [x for x in self.lines if x]


def load_transcript(path: Path = TRANSCRIPT) -> list[Piece]:
    """Read the typed text. '#' lines are comments; '[part | target | page | on | checked]'
    starts a piece; each following line is one printed line; empty line = new paragraph."""
    pieces: list[Piece] = []
    for n, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if line.startswith("#"):
            continue
        if line.startswith("[") and "| page" in line:
            m = _HEADER.match(line)
            if not m:
                raise TafheemError(f"line {n}: piece header not understood: {line}")
            pieces.append(Piece(m.group(1), m.group(2).strip(), m.group(3), m.group(4),
                                m.group(5), []))
        elif pieces:
            pieces[-1].lines.append(line)
        elif line:
            raise TafheemError(f"line {n}: text before the first [piece] header")
    for p in pieces:
        while p.lines and not p.lines[-1]:
            p.lines.pop()
        if not p.printed_lines:
            raise TafheemError(f"{p.part}: no text")
    return pieces


class TafheemStore:
    """Gives the app a Tafheem 'tab' for an ayah: its footnotes as images, then the intro."""

    SLUG = "ur-tafheem-ul-quran-scan"

    def __init__(self, manifest: dict, url_prefix: str = "/tafheem/"):
        self.manifest = manifest
        self.prefix = url_prefix

    @classmethod
    def load(cls, out: Path = OUT) -> TafheemStore:
        return cls(json.loads((Path(out) / "manifest.json").read_text(encoding="utf-8")))

    def _image(self, p: dict) -> dict:
        return {"src": self.prefix + p["image"], "caption": f"{p['label']} · page {p['book_page']}",
                "width": p["width"], "height": p["height"]}

    def for_ayah(self, ayah_id: str) -> list[dict]:
        surah = "S" + ayah_id[1:].split(":")[0]
        notes = [self._image(p) for p in self.manifest["parts"] if p["target"] == ayah_id]
        intro = [self._image(p) for p in self.manifest["parts"] if p["target"] == surah]
        if not notes and not intro:
            return []
        src = self.manifest["source"]
        typed = self.manifest.get("notes", {})

        def piece(part: str, label: str) -> dict:
            imgs = [self._image(p) for p in self.manifest["parts"] if p["part"] == part]
            return {"part": part, "label": label, "images": imgs, **typed.get(part, {})}

        order = list(dict.fromkeys(p["part"] for p in self.manifest["parts"]))
        pieces = [piece(part, "Note " + part[2:]) for part in order
                  if part.startswith("fn") and self._target(part) == ayah_id]
        intro_piece = [piece(part, "Introduction") for part in order
                       if self._target(part) == surah and not part.startswith("fn")]
        return [{"slug": self.SLUG, "name": "Tafheem ul Quran", "scholar": src["author"],
                 "language": "ur", "kind": "scan", "covers": [ayah_id], "text": "",
                 "images": notes, "intro": intro, "notes": pieces,
                 "intro_note": intro_piece[0] if intro_piece else None,
                 "source": f"{src['title']} ({src['publisher']}), scanned by {src['scan']}"}]

    def for_surah(self, number: int) -> list[dict]:
        """For a question about a whole surah: Maududi's introduction to it, if we have it."""
        target = f"S{number}"
        typed = self.manifest.get("notes", {})
        order = list(dict.fromkeys(p["part"] for p in self.manifest["parts"]))
        pieces = [{"part": part, "label": "Introduction",
                   "images": [self._image(p) for p in self.manifest["parts"] if p["part"] == part],
                   **typed.get(part, {})}
                  for part in order if self._target(part) == target and not part.startswith("fn")]
        if not pieces:
            return []
        src = self.manifest["source"]
        return [{"slug": self.SLUG, "name": "Tafheem ul Quran", "scholar": src["author"],
                 "language": "ur", "kind": "scan", "covers": [target], "text": "",
                 "images": [i for p in pieces for i in p["images"]], "intro": [], "notes": pieces,
                 "intro_note": None,
                 "source": f"{src['title']} ({src['publisher']}), scanned by {src['scan']}"}]

    def _target(self, part: str) -> str:
        return next(p["target"] for p in self.manifest["parts"] if p["part"] == part)
