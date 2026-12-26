# data/quran

`related-ayat.csv`: ayat elsewhere in the Qur'an that explain a surah or one of its ayat, one
row per proof. The app shows them as "Related ayat in the Quran".

| Column | What |
| --- | --- |
| `Target` | What it explains: `S1` (the whole surah) or an ayah (`Q1:7`) |
| `Ayah` | The related ayah or ayat: `15:87`, `4:69-70` |
| `Relation` | Why it is related, in a line (shown in the app) |
| `Topic` | Optional: `namaz` puts it in the namaz agent and the course's Namaz view (as 7:204) |
| `Proof` | The tafsir passage that quotes it: `<edition>@<the ayah the passage starts at>` |
| `Quote` | The exact words of that passage that quote it (its Arabic, or the words and the number) |
| `Checked` | Blank until Hussain has checked the row |

Rules:
- A row is kept only when the quote is word for word in the stored passage and points at the
  ayah: its Arabic letters are found in the ayah, or it gives the ayah's number. `build_mobile.py`
  checks every row and leaves out (with a WARNING) any it cannot prove.
- The Target is the ayah (or the whole surah) the tafsir is explaining at that point.
- Al-Fatihah's own ayat are not related ayat.

`related-candidates.csv` (not in git) is written by `scripts/find_related_ayat.py`: every ayah
the tafsirs quote that is not linked yet.
