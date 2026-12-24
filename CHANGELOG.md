# Changelog

## [Unreleased]
### Brick API: the app
- FastAPI server (`pol/api.py`): /ask, /surah/1, /health; model warm-up at start; questions not stored
- Shared answering logic (`pol/answering.py`) used by the API and scripts/ask.py
- Al-Fatihah web page (`app/index.html`): ask box, exact ayah card, confidence bar, "also see", full surah
- scripts/serve.py (with --phone for same-Wi-Fi access); 6 API tests
- Set-100 laptop run: D 95.9% (top-2 99.0%), A 94.9%, C 92.9%, B 72.4%, 0 41.8% -> D goes in the app

### Brick M: demo model
- Text normaliser for Urdu, Arabic, Roman Urdu and English
- Question bank loader with checks; models 0 (translation match), A (TF-IDF), B (MiniLM), C (BGE-M3)
- Evaluation: accuracy, top-2, macro-F1, per-language, confusion matrix; scripts train_eval.py and ask.py
- First DEV result (63 held-out synthetic questions): Model 0 38.1%, Model A 63.5%
- Laptop DEV run with all models: 0 50.8%, A 63.5%, B 69.8%, C 82.5% (top-2 92.1%)
- Model D (BGE-M3 + TF-IDF ensemble); --extra flag; 60 Roman Urdu training questions
- DEV, Model A: Roman Urdu 47.4% -> 73.7% with the extra questions (same test set)
- Laptop DEV run with extras: D 90.5% (top-2 95.2%), C 88.9%; Roman Urdu C 68.4%, D 78.9%
- Set-100 test file (98 questions after label review); --test and --test-name options
- Set-100 preview, Model A: 94.9% (close in style to training, so optimistic)
- Leakage guard: training questions identical to a test question are removed from training
- Every training run archived automatically (ml/results/runs/, runs.csv); docs/lab-notebook.md

### Brick 1: Qur'an library
- Repo structure, tests, CI
- Tanzil importer: parse, load, validate, fingerprint, save (25 tests passing)
- 315 synthetic training questions for Al-Fatihah in data/questions/
