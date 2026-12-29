"""Download the 9 hadith books for the hadith checker (about 100 MB, once).

Usage:  python scripts/fetch_hadith_books.py

Saves the Hadith API's Arabic, English and Urdu of Sahih al-Bukhari, Sahih Muslim, Sunan Abi
Dawud, Jami at-Tirmidhi, Sunan an-Nasa'i, Sunan Ibn Majah, Muwatta Malik and the forty of
an-Nawawi, Qudsi and Shah Waliullah Dehlawi in data/raw/hadith-books/ (not in git), exactly as
received. Then python scripts/build_mobile.py puts them in the app.
"""

from pol.authenticator import RAW, fetch_books, load_books


def main() -> None:
    files = fetch_books()
    size = sum(p.stat().st_size for p in files) / 1e6
    print(f"{len(files)} files in {RAW} ({size:.0f} MB): {len(load_books()):,} hadith")


if __name__ == "__main__":
    main()
