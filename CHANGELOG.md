# Changelog

## [Unreleased]
### Brick M: demo model
- Text normaliser for Urdu, Arabic, Roman Urdu and English
- Question bank loader with checks; models 0 (translation match), A (TF-IDF), B (MiniLM), C (BGE-M3)
- Evaluation: accuracy, top-2, macro-F1, per-language, confusion matrix; scripts train_eval.py and ask.py
- First DEV result (63 held-out synthetic questions): Model 0 38.1%, Model A 63.5%

### Brick 1: Qur'an library
- Repo structure, tests, CI
- Tanzil importer: parse, load, validate, fingerprint, save (25 tests passing)
- 315 synthetic training questions for Al-Fatihah in data/questions/
