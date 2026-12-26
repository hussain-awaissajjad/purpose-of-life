"""List the ayat the tafsirs quote that are not linked yet: candidates for related ayat.

Usage:  python scripts/find_related_ayat.py            (the surahs in the app)

For each tafsir passage it finds every ayah of the whole Qur'an the passage quotes (the Arabic
matched letter by letter) and writes data/quran/related-candidates.csv: the ayah, the passage
and the exact quote. To add one, copy its row to data/quran/related-ayat.csv, write the Target
(the surah S1 or an ayah like Q1:7) and the Relation (why it is related, in a line), then run
python scripts/fetch_related_ayat.py and python scripts/build_mobile.py.
"""

import csv
import json
from pathlib import Path

from pol import tafsir
from pol.related import LINKS_CSV, fetch_quran_json, find_quotes, load_links, parse_ref

OUT = Path("data/quran/related-candidates.csv")


def main() -> None:
    quran = fetch_quran_json()["en"]
    linked = {(r["Ayah"], r["Proof"]) for r in load_links(LINKS_CSV)}
    lib = json.loads(tafsir.OUT.read_text(encoding="utf-8"))
    rows = []
    for e in lib["editions"]:
        for en in e["entries"]:
            proof = f"{e['slug']}@{en['covers'][0]}"
            for ref, quote, _ in find_quotes(en["text"], quran):
                if parse_ref(ref)[0] in {int(c[1:].split(":")[0]) for c in en["covers"]}:
                    continue  # the surah quoting itself
                if (ref, proof) not in linked:
                    rows.append({"Target": "", "Ayah": ref, "Relation": "", "Topic": "",
                                 "Proof": proof, "Quote": quote,
                                 "Covers": " ".join(en["covers"])})
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["Target", "Ayah", "Relation", "Topic", "Proof", "Quote",
                                          "Covers"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} quotes not linked yet ({len({r['Ayah'] for r in rows})} ayat): {OUT}")


if __name__ == "__main__":
    main()
