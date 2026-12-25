"""Download the tafsir for every ayah in the app and save data/library/tafsir.json.

Usage:  python scripts/import_tafsir.py
Needs internet once (GitHub). The text is stored exactly as published, with fingerprints.
"""

from pol import tafsir
from pol.download import fetch


def main() -> None:
    def show(url: str) -> bytes:
        print("  downloading", url.split("/tafsir/")[1])
        return fetch(url)

    print(f"Tafsir API, release {tafsir.REF}")
    lib = tafsir.build(show)
    tafsir.save(lib)
    for ed in lib["editions"]:
        missing = f", no text for {', '.join(ed['missing'])}" if ed["missing"] else ""
        print(f"  {ed['name']} ({ed['language']}): {len(ed['entries'])} passages{missing}")
    print(f"Saved {tafsir.OUT}")


if __name__ == "__main__":
    main()
