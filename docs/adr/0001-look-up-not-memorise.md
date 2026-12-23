# ADR 0001: Look things up, never memorise

- Status: accepted
- Date: 2026-12-17

## Context
Language models trained on religious texts answer from memory by predicting the next word, and can misquote.
The project brief notes a 2025 test where the best of six small open models got only 63% of hadith quotations fully right.

## Decision
Qur'an and hadith text is stored in the library and always pasted by the app from there.
Models may search, rank, check, classify and write short guides that cite passage IDs. They never produce scripture text.

## Consequences
- Quotations are exact by construction; a checker can verify every cited ID.
- Adding a surah means adding data, not retraining.
- ML work focuses on retrieval, verification and classification, which is also where the research gaps are.
