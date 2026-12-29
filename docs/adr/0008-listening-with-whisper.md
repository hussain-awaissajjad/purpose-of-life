# ADR 0008: the checker listens with Whisper on the laptop, not with a chat model

- Status: accepted
- Date: 2026-12-29

## Context
Hussain asked for a microphone on the hadith checker: a video is playing (someone quotes a
hadith), the app listens, finds the language and the words, puts them in the search box and
checks them. Three ways to turn speech into text were possible: Whisper on the laptop, Gemini
(his free key), or the phone's own speech recognition. He chose Whisper on the laptop, and the
microphone (not uploading a clip).

## Decision
- **Whisper (faster-whisper) on the laptop**, behind `POST /transcribe`; the phone records with
  its microphone (up to 30 seconds) and sends the sound. Whisper detects the language itself.
- **Not a chat model.** Gemini or Claude could "correct" what they hear into a famous hadith, and
  the checker would then seem to confirm something nobody said. Whisper writes sounds; it also
  gets no prompt, earlier text does not steer later text, and silence and music are cut first,
  where it would otherwise invent words.
- **The text is the person's query, shown as "heard".** It goes into the box, where it can be
  corrected; the hadith shown is always the one found in the books (ADR 0005).
- **Arabic, Urdu or English only.** Spoken Urdu and Hindi are one language to Whisper; Hindi
  letters would find nothing, so it is asked again for Urdu.
- **Nothing is saved.** The sound is in memory while Whisper reads it, then gone; nothing is
  logged, as for questions.
- The phone's own speech recognition does not work inside the Android app (only in Chrome) and
  needs the language chosen first, so it is not used.

## Consequences
The phone needs the laptop online (like short answers) and the laptop needs one download (the
"small" model, about 0.5 GB); a 30-second recording takes a few seconds on a laptop CPU.
Accuracy depends on the sound: a clear speaker works best. PyAV 19 broke faster-whisper 1.2's
way of opening sound, so `av<19` is pinned (checked December 2026).
