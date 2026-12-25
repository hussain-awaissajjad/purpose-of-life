import json

import pymupdf
import pytest

from pol.tafheem import Segment, TafheemError, TafheemStore, build, load_segments


def write(tmp_path, rows):
    p = tmp_path / "segments.csv"
    p.write_text("Part,Target,Label,PdfPage,BookPage,Top,Bottom\n" + "\n".join(rows),
                 encoding="utf-8")
    return p


def test_real_segments_file_covers_every_fatihah_ayah():
    segs = load_segments()
    assert {s.target for s in segs} == {f"Q1:{a}" for a in range(1, 8)} | {"S1"}
    assert all(0 <= s.top < s.bottom <= 1 for s in segs)
    notes = [int(s.part[2:]) for s in segs if s.part.startswith("fn")]
    assert sorted(set(notes)) == list(range(1, 11))  # footnotes 1-10, none missing


@pytest.mark.parametrize("row, message", [
    ("fn1,Q2:1,x,1,1,0.1,0.2", "not in the app"),
    ("fn1,Q1:1,x,1,1,0.5,0.2", "Top < Bottom"),
    ("fn1,1:1,x,1,1,0.1,0.2", "must look like"),
])
def test_bad_segments_are_rejected(tmp_path, row, message):
    with pytest.raises(TafheemError, match=message):
        load_segments(write(tmp_path, [row]))


def make_pdf(tmp_path):
    doc = pymupdf.open()
    for n in range(2):
        page = doc.new_page(width=300, height=400)
        page.insert_text((40, 100 + 50 * n), f"page {n + 1}")
    path = tmp_path / "scan.pdf"
    doc.save(str(path))
    return path


def test_build_cuts_images_and_store_orders_notes_then_intro(tmp_path):
    segs = [Segment("intro", "S1", "Introduction", 1, 42, 0.1, 0.5),
            Segment("fn5", "Q1:4", "Footnote 5", 2, 44, 0.2, 0.4),
            Segment("fn5", "Q1:4", "Footnote 5 (continued)", 2, 45, 0.5, 0.6)]
    out = tmp_path / "out"
    m = build(make_pdf(tmp_path), segs, out, expected_sha256=None, dpi=50)
    assert [p["image"] for p in m["parts"]] == ["intro_1.png", "fn5_1.png", "fn5_2.png"]
    assert all((out / p["image"]).stat().st_size > 0 for p in m["parts"])
    assert json.loads((out / "manifest.json").read_text(encoding="utf-8"))["parts"]
    [tab] = TafheemStore.load(out).for_ayah("Q1:4")
    assert tab["kind"] == "scan" and tab["language"] == "ur"
    assert [i["caption"] for i in tab["images"]] == ["Footnote 5 · page 44",
                                                     "Footnote 5 (continued) · page 45"]
    assert tab["intro"][0]["src"] == "/tafheem/intro_1.png"
    assert TafheemStore.load(out).for_ayah("Q112:1") == []


def test_a_different_pdf_is_refused(tmp_path):
    with pytest.raises(TafheemError, match="not the PDF"):
        build(make_pdf(tmp_path), [], tmp_path / "out", expected_sha256="0" * 64)


from pol.tafheem import TRANSCRIPT, load_transcript, notes_from_transcript  # noqa: E402

SAMPLE = """# a comment
[fn5 | Q1:4 | page 44 | on: روزِ جزا کا مالک | checked: ]
۵ – first printed line
second printed line

new paragraph line
[intro | S1 | page 42 | on: Introduction | checked: Hussain Awais Sajjad 2026-12-26 ]
[نام] intro text
"""


def test_transcript_keeps_printed_lines_and_paragraphs(tmp_path):
    p = tmp_path / "t.txt"
    p.write_text(SAMPLE, encoding="utf-8")
    fn5, intro = load_transcript(p)
    assert (fn5.part, fn5.target, fn5.pages, fn5.on) == ("fn5", "Q1:4", "44", "روزِ جزا کا مالک")
    assert fn5.printed_lines == ["۵ – first printed line", "second printed line",
                                 "new paragraph line"]
    assert fn5.paragraphs == ["۵ – first printed line second printed line", "new paragraph line"]
    assert fn5.checked == "" and intro.checked == "Hussain Awais Sajjad 2026-12-26"


def test_transcript_must_match_segments(tmp_path):
    p = tmp_path / "t.txt"
    p.write_text(SAMPLE.replace("Q1:4", "Q1:5"), encoding="utf-8")
    segs = [Segment("fn5", "Q1:4", "Footnote 5", 1, 44, 0.1, 0.2),
            Segment("intro", "S1", "Introduction", 1, 42, 0.3, 0.4)]
    with pytest.raises(TafheemError, match="segments say Q1:4"):
        notes_from_transcript(p, segs)
    p.write_text("[fn5 | Q1:4 | 44 | checked: ]\ntext", encoding="utf-8")
    with pytest.raises(TafheemError, match="text before"):
        load_transcript(p)


@pytest.mark.skipif(not TRANSCRIPT.exists(), reason="the typed text stays out of git")
def test_real_transcript_covers_every_piece():
    pieces = load_transcript()
    assert [p.part for p in pieces] == list(dict.fromkeys(s.part for s in load_segments()))
    assert sum(len(p.printed_lines) for p in pieces) == 80


def test_store_gives_typed_notes_with_their_page_images(tmp_path):
    segs = [Segment("fn5", "Q1:4", "Footnote 5", 2, 44, 0.2, 0.4),
            Segment("intro", "S1", "Introduction", 1, 42, 0.1, 0.5)]
    p = tmp_path / "t.txt"
    p.write_text(SAMPLE, encoding="utf-8")
    out = tmp_path / "out"
    build(make_pdf(tmp_path), segs, out, expected_sha256=None, dpi=40, transcript=p)
    [tab] = TafheemStore.load(out).for_ayah("Q1:4")
    [note] = tab["notes"]
    assert note["label"] == "Note 5" and note["on"] == "روزِ جزا کا مالک"
    assert len(note["paragraphs"]) == 2 and note["images"][0]["src"] == "/tafheem/fn5_1.png"
    assert tab["intro_note"]["checked"] == "Hussain Awais Sajjad 2026-12-26"
