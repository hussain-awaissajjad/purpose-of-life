# ADR 0005: the hadith checker counts the scholars' grades, it does not judge

Date: 28 Dec 2026 · Status: accepted

## Context
Hussain asked for a hadith authenticator: check a hadith in the 9 books, the scholars' reviews,
the narrators, and give a final number out of 10, "how authentic it is".

## Decision
- The app finds the hadith and shows the grades the scholars gave it, word for word. It never
  works out a "probability that the hadith is authentic": grading is the work of the scholars of
  hadith, and a number the app made up could lead someone to act on a weak hadith.
- The number out of 10 is the **agreement of the scholars**: of the recorded grades, the share
  that accept the hadith (Sahih or Hasan). Bukhari's and Muslim's books count as a Sahih grade.
  It is shown with the count ("3 of 3 grades accept it") and the words "not a ruling".
- Other books' copies count only when the texts match both ways; a longer narration that only
  contains the hadith keeps its own grades (e.g. Tirmidhi 311, 3.3/10, does not pull Bukhari 756
  down).
- Narrators are shown as written in the chain, not rated, until a narrator source with a licence
  is found.
- Not found is "not in these books", never "fabricated".

## Consequences
The number is easy to check by hand and the same on the phone and the laptop. It cannot speak
about hadith outside the 9 books, and it is only as good as the grades in the Hadith API.

## Addendum (28 Dec 2026): hadith in English letters
Many people write a hadith in English letters ("innamal a'malu binniyat"). Those words are in
no book, so when no words match, the checker compares sounds (consonants, the same way for the
Arabic or Urdu text and the Roman spelling). The query is never turned into Arabic by an AI
model: that would type hadith text, and a model could "correct" a made-up saying into a real
hadith, so the checker would seem to confirm something the person never wrote. Matching by
sound only finds what is already in the books, and the page says the hadith was found by
sound, so the person reads it. Short queries must match exactly: in a few sounds, different
hadith can sound alike.
