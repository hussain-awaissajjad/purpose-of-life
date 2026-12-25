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
pytest -v                          # 79 passed, 1 skipped until the Tanzil file is added
```

Then download the Tanzil Uthmani text into `data/raw/quran-uthmani.txt` (see `data/raw/README.md`) and run:

```bash
python scripts/import_tanzil.py
```

## Brick M: the demo model (question -> ayah, Al-Fatihah)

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
| A | Character TF-IDF + logistic regression | 1,485 questions |
| B | Multilingual MiniLM embeddings + logistic regression | 1,485 questions |
| C | BGE-M3 embeddings + logistic regression | 1,485 questions |
| D | C and A together, probabilities averaged | 1,485 questions (+ extras) |

The app grows **surah by surah**: Al-Fatihah is built completely (translation, 9 tafsirs,
hadith, questions) before the next surah is added. The model chooses between 9 answers: the 7
ayat, `S1` (a question about the whole surah: its names, virtues, why it was revealed) and
"Not in library". The pack is one line in `src/pol/questions.py` (`PACK = {1: 7}`); a new surah
needs that line, its questions and its translations.

Training data (all Al-Fatihah): 103 study requests ("I want to study ..."), 315 synthetic
questions on the translation, 974 questions taken
from the tafsir passages in English, Urdu, Roman Urdu and Arabic (each names the passage that
answers it: Tafheem, Ibn Kathir, Maarif-ul-Quran, Bayan ul Quran, Fi Zilal, Al-Muyassar,
Al-Mukhtasar) and 93 off-topic questions (35 of them about the three Quls, which are "not in the
app yet"), all written by Claude and to be reviewed by hand, plus 60 extra Roman Urdu questions
with mixed spellings (`--extra`, added to training only).

Each trained model also learns its "not sure" line: below it the app says "Not in library".
The line is chosen by cross-validation on the training questions (never the test set); a
fixed 40% refused many questions the model had right. The report's "In the app" column is the
accuracy a person really sees.
Test data: questions written by classmates (`data/questions/al-fatihah-human.csv`).
Until that file exists, the script tests on 20% of the synthetic questions and says so.
Results go to `ml/results/report.md` with a confusion-matrix PNG. Every run is also archived in
`ml/results/runs/<date_time>/` and logged in `ml/results/runs.csv`; what each run meant is
written up in [docs/lab-notebook.md](docs/lab-notebook.md).

## Brick API: the app

```bash
python scripts/serve.py          # loads ml/models/best.joblib, then open http://127.0.0.1:8000
python scripts/serve.py --phone  # also open it on your phone (same Wi-Fi): http://<laptop IP>:8000
```

| Endpoint | What it returns |
| --- | --- |
| `GET /` | The web page (`app/index.html`) |
| `POST /ask` `{"question": "..."}` | The ayah label, confidence, top 3 guesses and the exact ayah text |
| `GET /surahs` | The surahs in the app: number, names, number of ayat |
| `GET /surah/{n}` | All ayat of surah n: Arabic (Tanzil), Urdu (Maududi), English (Saheeh International) |
| `GET /health` | Server status and the loaded model |

The model only returns a label; the server attaches the ayah text from `data/library/quran.json`.
Tanzil puts the Bismillah inside ayah 1 of every surah except 1 and 9; the server takes it off
the front of that ayah and the page shows it above the surah, as a printed mushaf does.
Questions are not stored. Interactive API docs: http://127.0.0.1:8000/docs

## Brick S: study courses ("I want to study Surah Al-Fatihah")

A request to study (the Qur'an, a surah, tafsir or hadith, in any of the four languages) opens a
course instead of one ayah: an introduction lesson, then one lesson per ayah, each with the ayah,
Maududi's note, all 9 tafsirs, the hadith and the questions the tafsirs answer (tap one to read
the scholar's own words). Progress is kept on the device. The model has 4 course answers
(`Course:quran`, `Course:S1`, `Course:tafsir`, `Course:hadith`); a course opens only if the
request has a study word ("study", "learn", "سیکھنا", "پڑھنا", "أدرس"...), so "What is Surah
Al-Fatihah about?" stays a question. Data: `app/data/study.json`, built by `pol/study.py`;
`GET /study/1` on the server. The Study page lists the courses; every surah on the Read page also
has a "Study this surah" button.

## Brick G: the agents (best passages for each question)

The router (the question model) picks the ayah; then three agents search their own libraries and
bring the exact passages that answer the question: the **Tafheem agent** (Maududi's notes), the
**Tafsir agent** (8 tafsirs cut into sections) and the **Hadith agent** (proved hadith links).
A **checker** removes anything that is not exactly the stored text. The app shows them as "Best
passages", each opening the full tafsir at the highlighted place. Python: `src/pol/agents.py`
(also `POST /answer` and `scripts/ask.py`); phone: `app/js/pol-agents.js`, same results.
Design and what comes next (Sahaba agent): [ADR 0004](docs/adr/0004-agents.md).

## Brick W: the short answer (writer agent: Gemini or Claude)

When the app is online, each answer starts with a **short answer** written by an AI model from the
best passages only. Every sentence ends with numbers; tapping a number opens that passage with
the words the sentence rests on marked. Each sentence must name its passages and the words it
rests on (Gemini: a fixed JSON form; Claude: its Citations feature), and a checker removes any
sentence with no source, any quote that is not in its passage, and any sentence that quotes
vocalised Arabic (the Qur'an and hadith are always shown from the library, never written by AI).

**Gemini (free key):** get a key in Google AI Studio (aistudio.google.com, "Get API key"). In
VS Code make a new file called `.env` in the project folder (next to `README.md`; see
`.env.example`) with one line, `GEMINI_API_KEY=your-key`, and save. Then:

```bash
pip install -e ".[writer]"                 # once: google-genai and anthropic
python scripts/ask.py --summary "why ayah 7 is needed after ayah 6?"   # try it in the terminal
python scripts/serve.py                    # prints "Short answers: on, by gemini ..."
```

The `.env` file works in any terminal. (A key set with `setx` only reaches terminals opened after
it, and not the ones inside a VS Code window that was already open.)

**Claude (paid key):** `ANTHROPIC_API_KEY=sk-ant-...` in `.env`. If both keys are set, Gemini is
used; `POL_WRITER=claude` chooses Claude. Models: `gemini-3.8-flash` and `claude-sonnet-5-6`;
change with `POL_WRITER_MODEL`.

The key stays on the laptop (never in the app or in git). `/health` says whether short answers
are on and, if not, what is missing. Offline, or without a key, the app works as before with no
short answer. Questions are not stored; for the short answer the question and its passages are
sent to Google or Anthropic, and on Gemini's free tier Google may use them to improve its
products. Code: `src/pol/writer.py`, `POST /summary`.

## Brick T + H: tafsir and hadith

```bash
python scripts/import_tafsir.py   # 8 tafsirs for the 7 ayat -> data/library/tafsir.json
python scripts/import_hadith.py   # hadith in data/hadith/links.csv, every link checked -> hadith.json
python scripts/import_tafheem.py  # Maududi's footnotes cut from the scanned PDF -> images
```

**Tafheem ul Quran (Maududi), Al-Fatihah:** put the scanned PDF in `data/raw/tafheem/` and run
`python scripts/import_tafheem.py`. Each footnote is cut from the page and shown as an image under
its ayah, so not one word is retyped ([data/tafheem/README.md](data/tafheem/README.md)).

Each answer now shows the ayah, then **tafsir** (tabs: Al-Mukhtasar, Al-Muyassar, Bayan ul Quran
by Dr. Israr Ahmad, Ibn Kathir in English/Urdu/Arabic, Maarif-ul-Quran by Mufti Shafi, Fi Zilal
by Sayyid Qutb) and **hadith** (Bukhari, Muslim, Tirmidhi, Abu Dawud in Arabic, English and Urdu,
with grades). The page opens in the language of the question. Every text is pasted from its
source; `GET /ayah/{id}/details` returns both. Why a hadith is linked to an ayah, and how that is
checked: [ADR 0002](docs/adr/0002-hadith-links-need-proof.md). Licences: [docs/sources.md](docs/sources.md).

## Brick App: the phone app (Android) and the website

```bash
python scripts/build_mobile.py --android   # offline data bundle + Model A for the phone
python scripts/go_online.py --push         # Model D online from this laptop (free tunnel)
```
One web app (`app/`) runs on the laptop server, as a website, and inside the Android app
(`mobile/`, Capacitor 9, API 37). Everything is inside the app; Model A answers on the phone,
Model D answers when its server is reachable. See [mobile/README.md](mobile/README.md) and
[ADR 0003](docs/adr/0003-model-on-phone-and-server.md).

**Pages.** The app has a tab bar (at the bottom on a phone, on the left on a laptop) with a page
for each part:

| Page | Address | What it is for |
| --- | --- | --- |
| Home | `#/home` | The Bismillah, a quick question box, and the way into each page |
| Ask | `#/ask` | A chat, like Claude or ChatGPT: ask, read the answer, ask again. The full tafsir list under each answer is folded; "Open in the full tafsir" unfolds it at the passage. Kept in memory only, never saved; "New chat" clears it |
| Study | `#/study`, `#/study/S1`, `#/study/S1/tafsir`, `#/study/S1/hadith` | The courses, then one course with Lessons, Tafsir and Hadith views |
| Read | `#/read`, `#/read/1`, `#/read/1/6` | The surahs, then one surah ayah by ayah (an address with an ayah marks it) |
| Library | `#/library` | The tafsirs, hadith and translations in the app, how an answer is made, and this build |

A study request in the chat answers with a button that opens the course on the Study page; "Also
see" and "Read the surah" open the Read page at that ayah.

## Roadmap

| Brick | What | Status |
| --- | --- | --- |
| 1 | Qur'an library from Tanzil, with tests and fingerprint | Done (needs the Tanzil file) |
| M | Demo model: question → ayah for Al-Fatihah (models 0, A, B, C, D) | In progress |
| T, H | Tafsir (8 scholars) and proved hadith links for the pack | Done (review links) |
| 2 | Translations + sources register | After the demo |
| 3 | Arabic normaliser | |
| 4 | Keyword search (BM25) | |
| 5 | Question bank v0 (100 questions) | |
| 6 | Evaluation harness (Recall@10, MRR) | |
| 7 | Meaning search (BGE-M3) + hybrid | |

## Credits

Qur'an text: [Tanzil Project](https://tanzil.net), used under its terms (unchanged text, with credit and link).
