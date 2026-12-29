# ADR 0007: Nur, a quiet room at Fajr

- Status: accepted
- Date: 2026-12-29

## Context
The same day as ADR 0006, Hussain sent a reference: a meditation app, dark and calm, with frosted
glass cards, soft light falling across the screen, round glass buttons, an album card and a
player. He asked for that design language "in terms of the context of Islam" and related to the
app's name, Purpose of Life.

## Decision
- **The room.** Olive stone (the colours of the reference, and of the olive tree), with dawn
  light falling diagonally through a mashrabiya: the light comes through eight-pointed stars
  (khatam), softly blurred. Glass surfaces float over it. Fajr is the start of the day and of
  guidance ("guide us to the straight path"); light is the app's theme, hence the name Nur.
- **No people, no animals, no photos.** The art is the mihrab arch drawn in light, the lattice,
  and an olive branch (An-Nur 24:35, "a blessed olive tree"). All of it is SVG drawn in code:
  offline, no licence to clear, nothing for an image model to get wrong (no fake Arabic script).
- **Qur'an text is never in a picture.** The ayah is real text from the library, set in Amiri
  Quran over the art.
- **The player.** The Read page borrows the reference's "now playing" screen: one ayah in its
  card, a slider over the surah, the ayah before and after, and one big button for its tafsirs,
  hadith and related ayat (a sheet). It suits reading one ayah at a time and studying it.
- **Home.** The Hijri date (Umm al-Qura, from the phone's calendar), "Assalamu alaikum", the ayah
  of the day (one of the surah's ayat each day), the parts of the app as round glass buttons, the
  course to continue, and questions to begin with. Nothing is stored but the course progress, as
  before: questions are still never saved.
- **Type.** Figtree for every Latin word (the reference uses a clean sans), Amiri Quran, Noto
  Nastaliq. Literata (ADR 0006) is removed.
- **Night is the look;** day is the same room at noon (linen, the lattice's shadow), chosen in
  Library > Appearance, or the phone's setting.

## Consequences
Glass needs backdrop blur: where it is missing, and for readers who ask for less transparency,
surfaces turn solid. Long texts sit on darker glass, so they stay readable. The answer's layout
from ADR 0006 (ayah, best passage, tabs, "How this answer was found") is kept.
