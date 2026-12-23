# Purpose of Life

A Qur'an and hadith study app in Urdu, English and Arabic, and the research platform behind it.
Every point links to its source, and Qur'an and hadith text is always pasted from the library, never written by AI.

![CI](https://github.com/hussain-awaissajjad/purpose-of-life/actions/workflows/ci.yml/badge.svg)

## Principles

1. **Look it up, never memorise.** Models find, check and sort; the app pastes the exact text. See [ADR 0001](docs/adr/0001-look-up-not-memorise.md).
2. **Every point has a source**: book, volume and page, or a web address.
3. **Licence first**: nothing enters the library without a recorded licence.
4. **Measure before you claim**: a locked test set and published numbers.
5. **Show, don't rule**: views side by side, no fatwas.

## Repository layout

```
data/raw/        downloads exactly as received (never edited)
data/library/    clean passages with IDs, built by scripts
data/questions/  question bank for evaluation
src/pol/         the Python package (library, search, checker...)
scripts/         command-line entry points
tests/           pytest tests; every brick is defined by its tests
ml/              notebooks, experiments, model cards
app/             web and Android app
docs/adr/        architecture decision records
```

## Getting started

```bash
python -m venv .venv
.venv\Scripts\activate             # Mac/Linux: source .venv/bin/activate
pip install -e ".[dev]"
pytest -v                          # 25 passed, 1 skipped until the Tanzil file is added
```

Then download the Tanzil Uthmani text into `data/raw/quran-uthmani.txt` (see `data/raw/README.md`) and run:

```bash
python scripts/import_tanzil.py
```

## Brick M: the demo model (question -> ayah, Surah Al-Fatihah)

```bash
python scripts/train_eval.py                  # Model 0 + A, ~10 seconds, no download
pip install -e ".[ml]"                         # once: adds sentence-transformers for B and C
python scripts/train_eval.py --models 0,A,B,C  # all four; first run downloads B and C
python scripts/train_eval.py --models C,D --extra data/questions/al-fatihah-synthetic-roman-extra.csv
python scripts/ask.py "Sirat-e-Mustaqeem kya hai?"
```

| Model | How it works | Training |
| --- | --- | --- |
| 0 | Compares the question with each ayah's translation | None (only a threshold) |
| A | Character TF-IDF + logistic regression | 315 questions |
| B | Multilingual MiniLM embeddings + logistic regression | 315 questions |
| C | BGE-M3 embeddings + logistic regression | 315 questions |
| D | C and A together, probabilities averaged | 315 questions (+ extras) |

Training data: 315 synthetic questions written by Claude and reviewed by hand, plus
60 extra Roman Urdu questions with mixed spellings (`--extra`, added to training only).
Test data: questions written by classmates (`data/questions/al-fatihah-human.csv`).
Until that file exists, the script tests on 20% of the synthetic questions and says so.
Results go to `ml/results/report.md` with a confusion-matrix PNG. Every run is also archived in
`ml/results/runs/<date_time>/` and logged in `ml/results/runs.csv`; what each run meant is
written up in [docs/lab-notebook.md](docs/lab-notebook.md).

## Roadmap

| Brick | What | Status |
| --- | --- | --- |
| 1 | Qur'an library from Tanzil, with tests and fingerprint | Done (needs the Tanzil file) |
| M | Demo model: question → ayah for Al-Fatihah (models 0, A, B, C) | In progress |
| 2 | Translations + sources register | After the demo |
| 3 | Arabic normaliser | |
| 4 | Keyword search (BM25) | |
| 5 | Question bank v0 (100 questions) | |
| 6 | Evaluation harness (Recall@10, MRR) | |
| 7 | Meaning search (BGE-M3) + hybrid | |

## Credits

Qur'an text: [Tanzil Project](https://tanzil.net), used under its terms (unchanged text, with credit and link).
