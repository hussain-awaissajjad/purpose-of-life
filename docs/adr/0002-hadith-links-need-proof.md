# ADR 0002: Every hadith link needs a reason a script can check

- Status: accepted
- Date: 2026-12-24

## Context
Showing a hadith next to an ayah tells the user "this explains that ayah". If an AI (or I) pick
hadith by topic, a wrong or weak link looks just as convincing as a right one. Hadith text must
also never be typed (ADR 0001).

## Decision
`data/hadith/links.csv` holds references only. Each link has a basis the importer checks:
- `quotes`: the hadith's Arabic contains the ayah's words (compared letter by letter with the
  Tanzil library, ignoring harakat and alifs);
- `surah`: the hadith names the surah;
- `tafsir:<edition>`: a tafsir in the app cites it there. A tafsir passage that covers several
  ayat only supports a link to the whole surah.
If any check fails, the import stops. The proof is stored and the app shows "Why it's here".
Hadith that only seem related wait until a tafsir or a qualified teacher makes the link.

## Consequences
- Some useful hadith are left out for now (e.g. "Allah has forgiven the thoughts that occur to
  the mind" for An-Nas 114:5: no tafsir in the app cites it there).
- Every link can be audited, and the link-checking method itself is research material.
- A person still reviews each link (Checked column) before any public launch.
