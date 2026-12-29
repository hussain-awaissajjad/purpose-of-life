# Purpose of Life

A Qur'an and hadith study app in Urdu, English and Arabic, and the research platform behind it.
Every point links to its source, and Qur'an and hadith text is always pasted from the library, never written by AI.

![CI](https://github.com/YOUR-USERNAME/purpose-of-life/actions/workflows/ci.yml/badge.svg)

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
| A | Character TF-IDF + logistic regression | 1,991 questions |
| B | Multilingual MiniLM embeddings + logistic regression | 1,991 questions |
| C | BGE-M3 embeddings + logistic regression | 1,991 questions |
| D | C and A together, probabilities averaged | 1,991 questions (+ extras) |

The app grows **surah by surah**: Al-Fatihah is built completely (translation, 9 tafsirs,
hadith, questions) before the next surah is added. The model chooses between 9 answers: the 7
ayat, `S1` (a question about the whole surah: its names, virtues, why it was revealed) and
"Not in library". The pack is one line in `src/pol/questions.py` (`PACK = {1: 7}`); a new surah
needs that line, its questions and its translations.

Training data (all Al-Fatihah): 103 study requests ("I want to study ..."), 315 synthetic
questions on the translation, 974 questions taken
from the tafsir passages in English, Urdu, Roman Urdu and Arabic (each names the passage that
answers it: Tafheem, Ibn Kathir, Maarif-ul-Quran, Bayan ul Quran, Fi Zilal, Al-Muyassar,
Al-Mukhtasar), 506 more from Bayan ul Quran (Dr Israr Ahmad), every passage of it, topic by topic and 93 off-topic questions (35 of them about the three Quls, which are "not in the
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
| `GET /health` | Server status, the loaded model, short answers and listening |
| `POST /transcribe` (the sound) | What was said and its language, by Whisper (Brick L) |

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

## Brick R: related ayat (other ayat of the Quran that explain the surah)

Al-Hijr 15:87, "We have given you seven of the oft-repeated and the great Qur'an", is about
Al-Fatihah; An-Nisa 4:69 explains "those You have blessed" in its last ayah. The app links **56
such ayat from 41 surahs** to Al-Fatihah: 5 to the whole surah and 51 to its seven ayat.
They show in four places:
- **every answer:** a "Related ayat in the Quran" box with the 3 that the **related-ayat agent**
  finds closest to the question;
- **the ayah's tafsir and hadith** (Read page and answers): all of them for that ayah;
- **the study course:** in each lesson, and as its own **Related ayat** view (`#/study/S1/related`);
- **the Library page.**

Each one shows its Arabic, the Urdu (Maududi) and English (Saheeh International), why it is
related, and **"show where"**: the tafsir passage that quotes it opens with the quote marked.

Look it up, never memorise: a link is kept only with proof. A tafsir in the library must quote
the ayah while it explains Al-Fatihah; the quote must be word for word in the stored passage, and
its Arabic must be in that ayah (letters compared without vowel marks, since printings differ)
or the tafsir gives the ayah's number. The ayat were found by matching the tafsirs' Arabic quotes
against the whole Qur'an, not from memory. `build_mobile.py` checks every link again and leaves
out (with a WARNING) any it cannot prove.

| File | What |
| --- | --- |
| `data/quran/related-ayat.csv` | One row per proof: Target (`S1` or `Q1:7`), Ayah (`4:69-70`), Relation (why), Proof (`<tafsir>@<ayah>`), Quote, Checked |
| `data/raw/related-ayat.json` | The texts of exactly those ayat (from quran-json: Arabic, Saheeh International, Maududi) |
| `src/pol/related.py` | The checks, the bundle (`app/data/related.json`) and the quote finder |
| `scripts/find_related_ayat.py` | Lists every ayah the tafsirs quote that is not linked yet (`data/quran/related-candidates.csv`) |
| `scripts/fetch_related_ayat.py` | Rewrites `related-ayat.json` after you add a row (downloads quran-json once) |

To add one: copy a row from the candidates file into the links file, write its Target and
Relation, then run `python scripts/fetch_related_ayat.py` and `python scripts/build_mobile.py`.
The same works for every surah the app grows to.

## Brick C: the hadith checker (authenticator)

Paste a hadith (Arabic, English or Urdu, also in English letters) or type a reference ("Abu Dawud 604", "ابو داؤد ۶۰۴",
"Muslim 395"), and the **Check** page (`#/check`, also on the phone, offline) shows:
- **where it is** in the 9 books (36,311 hadith of the Hadith API: Bukhari, Muslim, Abu Dawud,
  Tirmidhi, Nasa'i, Ibn Majah, Muwatta Malik and the forties of an-Nawawi, Qudsi and Dehlawi);
- **each scholar's grade**, word for word (Al-Albani, Zubair Ali Zai, Shuaib al-Arna'ut, ...);
  for Bukhari and Muslim, the book's own grade: the scholars accept its hadith as sahih;
- **a number out of 10: the agreement of the scholars**, only counted: of the grades recorded
  for this hadith, how many accept it (Sahih or Hasan) and how many do not (Da'if, Munkar,
  Shadh, Mawdu', Batil). Copies in other books count when the texts match both ways (a longer
  narration that only contains it has its own grades and is shown, not counted);
- **who narrated it**: the Companion (from the English) and the chain as written in the Arabic;
- **where else it is**, each with its own grades.

What it does not do: it does not judge a hadith itself (that is the scholars' work), and it does
not rate narrators: that needs a narrator (rijal) source with a licence. A hadith that is not
found is "not in these books", never "fabricated". Every result says it is not a ruling.

How it finds a hadith: words are written one way (no vowel marks, one form of each letter), and
the pasted text's pairs of words are looked for in each hadith; a pair of two very common words
does not count, and rare words count more (`weight()`: 17 for a word in no hadith, 3 for one in
30,000). The phone (`app/js/pol-authenticator.js`) gives exactly the same answers as Python
(`src/pol/authenticator.py`): 111 real queries and the test set, 0 differences.

**In English letters** ("innamal a'malu binniyat", "aamal ka daromadar niyyat par hai"): when no
words match, the checker compares how the text **sounds** (`sound()`, `roman_sound()`): both the
query and each hadith (the Arabic after the chain, and the Urdu) become their consonants, the
same way for both scripts (s for س ص ث, d for د ذ ز ض ظ, al- before a sun letter not said, a
letter written twice said once), and the hadith must hold the query's sounds with few changes
(at most 15 in 100 after the first 3; a query of 8–9 sounds must match exactly, fewer than 8
is "too short"). The page says the hadith was found by sound, so the person reads it and makes
sure it is the one they mean. Test (written for this, not in git): 25 of 32 well-known hadith
typed as Arabic in English letters found the right hadith, none a wrong one (4 of the 7 misses
were too short); a meaning typed in Roman Urdu is found only when it is close to the book's Urdu
translation (2 of 8); 0 of 35 made-up sayings and ordinary Roman Urdu sentences were "found".

```
python scripts\fetch_hadith_books.py           (once: about 100 MB into data/raw/hadith-books)
python scripts\check_hadith.py "Abu Dawud 604"  (on the laptop)
python scripts\build_mobile.py                  (puts the books in the app: about 165 MB,
                                                 about 38 MB inside the Android app)
```

## Brick L: listening (a hadith said in a video)

On the Check page, the **microphone** listens while a video plays nearby (on a second device or a
speaker: a video in another app on the same phone usually pauses). Up to 30 seconds; the app shows
the level and the time, and "Stop and check". The sound goes to the laptop, where **Whisper**
(`faster-whisper`, no key, offline once its model is downloaded) writes what was said and says
which language it is (Arabic, Urdu or English; Urdu that Whisper hears as Hindi is written again
in Urdu). The text goes into the search box, with "Heard in Arabic by Whisper small", and the
checker looks it up; if a word is wrong, the person corrects it and checks again.

Whisper is a speech recogniser, not a chat model, and it gets no prompt, so it writes what it
hears instead of "fixing" it into a famous hadith; the hadith shown is always the one in the
books ([ADR 0008](docs/adr/0008-listening-with-whisper.md)). The sound stays on the laptop, in
memory, and is never saved. Like short answers, the phone needs the laptop online.

```
pip install faster-whisper "av<19"          (once; PyAV 19 cannot open sound for faster-whisper 1.2)
python scripts/listen.py clip.mp4 --check   (try it on the laptop with a sound or video file)
python scripts/go_online.py                 (then the phone's microphone works through the laptop)
```
`POL_WHISPER_MODEL` in `.env` picks the model: `small` (default, about 0.5 GB), `medium` (better
Arabic, slower) or `base` (faster, weaker).

## Brick N: namaz (Al-Fatihah in the prayer)

Al-Fatihah is recited in every rak'ah, and Al-A'raf 7:204 ("when the Qur'an is recited, listen
to it and be silent") is used in the discussion of reciting it behind the imam. The app gathers
what its library says about Al-Fatihah in namaz:
- **the namaz agent:** for a question about namaz (English, Roman Urdu, Urdu or Arabic: namaz,
  salah, rak'ah, imam, نماز, رکعت, مقتدی, الصلاة, المأموم ...), it adds up to 3 tafsir sections
  about namaz (from different tafsirs), and the hadith and related ayat about namaz come first
  (the namaz hadith are offered even when an Urdu or Arabic question shares few words with them);
- **the study course's Namaz view** (`#/study/S1/namaz`): the ayat about namaz (7:204, 17:110,
  10:89), the hadith about namaz (Bukhari 756, Abu Dawud 604, Muslim 395, Bukhari 782) and the 32
  tafsir sections
  about namaz, by tafsir;
- a note on every one of these: scholars differ on some points (reciting behind the imam,
  Bismillah aloud, Amin aloud); each tafsir gives its own view; not a fatwa.

Nothing is chosen by AI. `src/pol/namaz.py` marks texts by the namaz words in them: a tafsir
section needs 2 (agent) or 3 (study view); a hadith needs them in 2 of its languages (so a hadith
that only happened during a prayer is not counted); a related ayah is about namaz when its Topic
column in `data/quran/related-ayat.csv` says `namaz` (7:204, as Hussain said) or a tafsir quotes
it in a section about namaz. "Prayer" alone (it is also dua), "Imam" before a scholar's name and
the salawat are not counted. Python and the phone give the same answers (323 questions, 0
differences).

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
change with `POL_WRITER_MODEL`. The model is asked to think little (`POL_WRITER_EFFORT=low`), and
when Gemini is busy or too slow (429, 5xx) the answer is asked once more from
`gemini-3.5-flash-lite` (`POL_WRITER_FALLBACK`). Errors are explained in one plain line.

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

**Where the tafsirs quote each hadith.** Bayan ul Quran explains Al-Fatihah with Bukhari 4474
(Al-Fatihah is the seven oft-repeated and the great Qur'an) and Bukhari 756 (no prayer without
Al-Fatihah). Each hadith card now says which tafsir passages quote it
("Quoted in 3 tafsir passages: Bayan ul Quran (اردو) · show where ..."), and "show where" opens
that part of the passage with the quoted words marked. `build_mobile.py` finds these itself: the
Arabic in each passage is matched letter by letter with each hadith's Arabic (vowel marks and
letter forms aside). The salawat, "the Messenger of Allah said" and ayat quoted inside a hadith
do not count; at least 20 other letters must match, in one hadith only. Now: 14 quotes of 5
hadith in Bayan ul Quran and Ibn Kathir (English and Arabic).

## Brick App: the phone app (Android) and the website

```bash
python scripts/build_mobile.py --android   # offline data bundle + Model A for the phone
python scripts/go_online.py --push         # Model D online from this laptop (free tunnel)
python scripts/make_logo.py                 # draw the logo, phone icons and opening screens again (needs Playwright)
```
One web app (`app/`) runs on the laptop server, as a website, and inside the Android app
(`mobile/`, Capacitor 9, API 37). Everything is inside the app; Model A answers on the phone,
Model D answers when its server is reachable. See [mobile/README.md](mobile/README.md) and
[ADR 0003](docs/adr/0003-model-on-phone-and-server.md).

**Pages.** The app has a tab bar (at the bottom on a phone, on the left on a laptop) with a page
for each part:

| Page | Address | What it is for |
| --- | --- | --- |
| Home | `#/home` | The Hijri date, the ayah of the day, a question box, the course to continue and questions to begin with |
| Ask | `#/ask` | A chat, like Claude or ChatGPT: ask, read the answer, ask again. Each answer: the ayah in its frame (tap the reference to open it on the Read page), the two translations (the question's language first), the best passage, then **Tafsir / Hadith / Related ayat** tabs; "How this answer was found" (folded) holds the model, its confidence, the agents and the sources. Kept in memory only, never saved; "New chat" clears it |
| Study | `#/study`, `#/study/S1`, `#/study/S1/tafsir`, `#/study/S1/hadith` | The courses, then one course with Lessons, Tafsir and Hadith views |
| Read | `#/read`, `#/read/1/6`, `#/read/1/6/tafsir`, `#/read/1/all` | An ayah player: one ayah at a time (swipe, the arrows or the slider), its tafsirs, hadith and related ayat in a sheet; or the whole surah |
| Check | `#/check` | The hadith checker (Brick C) |
| Library | `#/library` | The tafsirs, hadith and translations in the app, how an answer is made, light or dark pages, and this build |

**Design: Nur, a quiet room at Fajr** ([ADR 0007](docs/adr/0007-nur-design.md)). Olive stone,
dawn light falling through a mashrabiya (the lattice of eight-pointed stars), and frosted glass.
Qur'an text sits in a card with a mihrab arch drawn in light; Home has an olive branch ("a blessed
olive tree", An-Nur 24:35), the day in the Hijri calendar and an ayah of the day. All of it is
drawn in code (no photos), so it is offline and needs no licence. Figtree for every Latin word,
Amiri Quran for the Qur'an, Noto Nastaliq for Urdu (`app/fonts`, SIL Open Font License). Night is
the app's own look; day and "same as the phone" are in Library > Appearance.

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

Fonts (in `app/fonts`, each with its licence): Figtree, Amiri Quran and Noto Nastaliq Urdu, all
under the SIL Open Font License 1.1.
