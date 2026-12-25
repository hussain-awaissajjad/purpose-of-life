# data/tafheem

Maulana Maududi's **Tafheem ul Quran** for Al-Fatihah, from a scanned PDF (vol. 1, pp. 41-48,
scanned by QuranUrdu.com). A scan has no text, so the app shows the printed page itself:
`scripts/import_tafheem.py` cuts each footnote out of the page as an image. Nothing is retyped.

`segments.csv` records where each piece is (no book text, only positions):

| Column | Meaning |
| --- | --- |
| Part | `intro` or `fn1`...`fn10` (footnote number in the book) |
| Target | The ayah the footnote explains (`Q1:4`), or `S1` for the surah introduction |
| PdfPage / BookPage | Page in the PDF file / page number printed in the book |
| Top, Bottom | Where the piece starts and ends, as a fraction of the page height |

Footnote → ayah (from the superscript numbers in Maududi's translation): 1 → 1:1; 2, 3 → 1:2;
4 → 1:3; 5 → 1:4; 6, 7 → 1:5; 8 → 1:6; 9, 10 → 1:7. Each cut was snapped to the blank gap
between two lines and checked by eye. The positions only fit the PDF with SHA-256
`4bf20749...0b53`; the importer refuses any other file.

The PDF goes in `data/raw/tafheem/` and the images in `data/library/tafheem/`. Both are kept
out of git (copyright).

## Typed text (Tafheem as text, not only images)
`data/raw/tafheem/fatihah_text.txt` holds the text typed from the scan (80 printed lines: the
introduction and footnotes 1-10), one printed line per line, so it can be checked line by line.
`python scripts/make_tafheem_check.py` makes "Tafheem Al-Fatihah check.html": each printed line
as a picture with the typed line under it. Fix mistakes in the .txt file, then write your name and
the date after `checked:` for each piece. `python scripts/import_tafheem.py` and
`python scripts/build_mobile.py` put the text into the app; until a piece is checked, the app
labels it "not checked yet" and offers the printed page next to it.
