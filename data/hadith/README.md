# data/hadith

`links.csv` says which hadith belongs to which ayah or surah. It holds **references only**: the
hadith text is downloaded by `scripts/import_hadith.py` and never typed by hand or by AI.

| Column | Meaning |
| --- | --- |
| Target | `Q1:7` for one ayah, `S1` for the whole surah (only surahs in the app: Al-Fatihah) |
| Collection | `bukhari`, `muslim`, `tirmidhi` or `abudawud` |
| Number | The Hadith API number. Bukhari, Tirmidhi and Abu Dawud use the standard numbers. Muslim uses a running number; the app shows the standard one (878 → Muslim 395). |
| Basis | Why the link exists; the importer checks it and stops if it fails |
| Key | The words that must be found for `surah` and `tafsir:` links |
| Checked | Your initials once you (or a teacher) have read the hadith and agree with the link |
| Notes | A short label |

Basis values:
- `quotes`: the hadith's Arabic contains the ayah's own words (compared with `quran.json`).
- `surah`: the hadith names the surah (Key = the words that name it).
- `tafsir:<edition>`: that tafsir cites the hadith in its commentary (Key = a phrase from the
  citation). For a single ayah, the commentary passage must cover only that ayah.

The app also shows where the tafsirs quote each linked hadith. That is found by the build, not
written in this file: see "Where the tafsirs quote each hadith" in the main README.

A hadith that only *seems* related to an ayah (my or your judgement) is not linked until a
tafsir or a qualified teacher makes the link. Grades come from the Hadith API (Al-Albani and
others); Bukhari and Muslim are shown as Sahih collections.
