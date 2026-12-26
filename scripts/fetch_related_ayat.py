"""Write data/raw/related-ayat.json: the texts of the ayat named in data/quran/related-ayat.csv.

Usage:  python scripts/fetch_related_ayat.py

Run it after adding a row with a new ayah to the links file. The first time it downloads the
whole Qur'an from quran-json (Arabic, Saheeh International, Maududi; about 5 MB) into
data/raw/quran-json/. Then python scripts/build_mobile.py checks every link and builds the app.
"""

import json

from pol.related import LINKS_CSV, TEXTS_JSON, fetch_quran_json, load_links, make_texts


def main() -> None:
    rows = load_links(LINKS_CSV)
    texts = make_texts(rows, fetch_quran_json())
    TEXTS_JSON.write_text(json.dumps(texts, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Saved {TEXTS_JSON}: {len(texts['ayat'])} ayat from {len(texts['surahs'])} surahs")


if __name__ == "__main__":
    main()
