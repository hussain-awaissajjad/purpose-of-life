# ADR 0006: the app looks like a printed Mushaf page

- Status: replaced by ADR 0007 (the layout of the answer stays)
- Date: 2026-12-29

## Context
Hussain tested the app and found the answers "so messy". An answer to one question was about
6,400 px tall on a phone: six best passages open at full length, a related-ayat box with every
ayah in Arabic, Urdu and English, a chip for each tafsir that quotes it, the same source line
under every card, and technical words on the answer itself (model confidence, "TF-IDF", agent
names, "Answers questions like"). Every page used grey cards inside cards, in dark green and gold.

He chose, from three looks, "Mushaf page"; for the answer, "ayah + best passage, rest in tabs";
for the technical details, "hide in 'How this was found'"; and dark mode.

## Decision
- **One ornament.** The frame around Qur'an text (a lapis line with a gold line inside, the
  reference set into its foot) is the only decoration. Everything else is text on white paper,
  divided by hairlines, not cards. Colour: ink black, lapis blue for what can be tapped, gold for
  thin lines and ayah numbers.
- **Type.** Literata (a book face made for long reading on screens) for the page; Figtree for the
  interface (tabs, buttons, labels), so the two never mix; Amiri Quran for the Qur'an; Noto
  Nastaliq for Urdu. All are in `app/fonts` under the SIL Open Font License: the app stays offline.
- **One thing open at a time.** An answer shows the ayah, its translations and one passage; the
  rest is in Tafsir / Hadith / Related ayat tabs, each text folded to its first lines.
- **The machinery is one tap away, not gone.** "How this answer was found" keeps the model, its
  confidence, the agents and the sources, so the ML can still be shown and checked.
- **Dark mode** follows the phone; a choice in the app is saved on the device only.

## Consequences
An answer is about 1,900 px tall (a third). Every citation number still opens its passage: it
switches to the tab that holds it. Nothing about how answers are chosen changed, except one fix
found while testing (ADR-free, see CHANGELOG): a course answer without a study word gives its
score to the whole surah. The old end-to-end scripts tested the old markup; the new one tests
every page at 360, 412 and 1280 px, light and dark.
