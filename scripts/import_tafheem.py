"""Cut Maulana Maududi's Tafheem ul Quran footnotes out of the scanned PDF, for the app.

Usage:  python scripts/import_tafheem.py
        python scripts/import_tafheem.py --pdf "C:\\Users\\you\\Downloads\\001_Surah_Al_Fatihah.pdf"
Default PDF location: data/raw/tafheem/001_Surah_Al_Fatihah.pdf
"""

import argparse
from pathlib import Path

from pol import tafheem


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pdf", type=Path, default=tafheem.PDF)
    args = ap.parse_args()
    m = tafheem.build(args.pdf, transcript=tafheem.TRANSCRIPT)
    for p in m["parts"]:
        print(f"  {p['target']:5} {p['label']:<28} page {p['book_page']}  -> {p['image']}")
    print(f"PDF fingerprint OK. Saved {len(m['parts'])} images and manifest.json in {tafheem.OUT}")
    notes = m["notes"]
    if notes:
        done = [k for k, v in notes.items() if v["checked"]]
        print(f"Typed text: {len(notes)} pieces from {tafheem.TRANSCRIPT}; checked: {len(done)}"
              + (f" ({', '.join(done)})" if done else " (none yet)"))
    else:
        print(f"No typed text yet ({tafheem.TRANSCRIPT}): the app shows the page images.")


if __name__ == "__main__":
    main()
