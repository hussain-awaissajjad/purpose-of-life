# Changelog

## [Unreleased]
### Brick M: demo model
- Text normaliser for Urdu, Arabic, Roman Urdu and English
- Question bank loader with checks; models 0 (translation match), A (TF-IDF), B (MiniLM), C (BGE-M3)
- Evaluation: accuracy, top-2, macro-F1, per-language, confusion matrix; scripts train_eval.py and ask.py
- First DEV result (63 held-out synthetic questions): Model 0 38.1%, Model A 63.5%
- Laptop DEV run with all models: 0 50.8%, A 63.5%, B 69.8%, C 82.5% (top-2 92.1%)
- Model D (BGE-M3 + TF-IDF ensemble); --extra flag; 60 Roman Urdu training questions
- DEV, Model A: Roman Urdu 47.4% -> 73.7% with the extra questions (same test set)

### Brick 1: Qur'an library
- Repo structure, tests, CI
- Tanzil importer: parse, load, validate, fingerprint, save (25 tests passing)
- 315 synthetic training questions for Al-Fatihah in data/questions/
