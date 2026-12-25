"""Download the hadith listed in data/hadith/links.csv, check every link, save hadith.json.

Usage:  python scripts/import_hadith.py
Run scripts/import_tanzil.py and scripts/import_tafsir.py first: the checks need both.
"""

from pol import hadith
from pol.answering import load_texts
from pol.download import fetch
from pol.tafsir import TafsirStore


def main() -> None:
    links = hadith.load_links()
    print(f"{len(links)} links in {hadith.LINKS}")
    ayat = {k: a.arabic for k, a in load_texts().items()}
    store = TafsirStore.load()
    lib = hadith.build(links, fetch, ayat, store)
    hadith.save(lib)
    for link in lib["links"]:
        h = lib["hadith"][link["hadith"]]
        print(f"  {link['target']:7} {h['collection_name']} {h['display_number']:>5}  "
              f"{link['proof'][:90]}")
    print(f"All {len(lib['links'])} links proved. Saved {hadith.OUT} "
          f"({len(lib['hadith'])} hadith in Arabic, English and Urdu)")


if __name__ == "__main__":
    main()
