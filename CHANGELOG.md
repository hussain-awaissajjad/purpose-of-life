# Changelog

## [Unreleased]
### Short answers in the installed app; Home tidier (29 Dec 2026)
- Library > Your laptop: paste the https address go_online.py prints, and the installed app
  (or any browser) gets short answers and the hadith microphone from the laptop; saved on the
  device only. No GitHub file is needed
- An answer says why it has no short answer when the laptop answers but cannot write one (no
  key, no package), and a failed short answer shows the reason the server gave
- Home: the row of six round buttons is gone (the tab bar has the same pages)
- New logo: a mihrab niche with a star-lamp hanging in it and two olive leaves at the sill,
  from the Light Verse (An-Nur 24:35), in the Nur colours. It is the phone icon (square, round
  and adaptive), the opening screen, the app bar mark and the browser tab icon.
  `python scripts/make_logo.py` draws them all again
- `build_mobile.py --android` puts back mobile/android/build.gradle when the Cordova plugins'
  build file has taken its place (Gradle's "unknown property 'cdvPluginPostBuildExtras'")
- go_online.py: waits until the server has loaded before starting the tunnel; reads cloudflared's
  log all the time (unread, the pipe filled up and the tunnel stopped answering); points the
  tunnel at 127.0.0.1 (localhost can be IPv6 on Windows) over http2; checks the public address
  itself and prints ONLINE with the address to paste, whether short answers are on, or why not
- Library > Your laptop: Connect tests the address itself (up to 15 seconds) and says why it
  failed, with a link to test the address in the phone's browser; it says when the laptop has no
  key for short answers; the page no longer jumps to the top
### Brick L: listening for the hadith checker (29 Dec 2026)
- A microphone on the Check page: it listens up to 30 seconds while a video plays nearby, the
  laptop's Whisper writes what was said and its language (Arabic, Urdu, English; Urdu heard as
  Hindi is written again in Urdu), the text goes into the box ("Heard in Arabic by Whisper
  small"), and the checker looks it up. Cancel, too short and "nothing clear" are handled
- `POST /transcribe` and `pol/listen.py` (faster-whisper, no prompt, no steering by earlier text,
  silence cut); the sound stays in memory on the laptop and is never saved
- `scripts/listen.py clip.mp4 --check` to try it on the laptop; `/health` says whether listening
  is on and why not; the Android app asks for the microphone (RECORD_AUDIO)
- Note: PyAV 19 cannot open sound for faster-whisper 1.2, so `av<19` (the server says so)
### The app redesigned again: Nur, a quiet room at Fajr (29 Dec 2026)
- Hussain's reference: a calm, dark, glass app. In the context of Islam: olive stone, dawn light
  through a mashrabiya, frosted glass; the ayah in a card with a mihrab arch drawn in light; an
  olive branch on Home. Drawn in code, offline; Literata is gone (Figtree for all Latin text)
- Home: the day in the Hijri calendar (Umm al-Qura, by the phone), "Assalamu alaikum", the ayah of
  the day with "Read its tafsir", the six parts of the app, the course to continue, and the
  questions to begin with
- Read is an ayah player: one ayah in its card, the translations, a slider over the surah, the
  ayah before and after (also swipe and the arrow keys), and the big button opens the ayah's
  tafsirs, hadith and related ayat in a sheet; the list icon shows the whole surah
- Night is the app's look; Library > Appearance: night, day or the phone's setting. The Android
  status bar is dark to match
- The answer, Study, Check and Library keep their layout from the morning, in glass; the scholars'
  agreement is a ring
### The app redesigned: a printed Mushaf page (29 Dec 2026, replaced the same day by Nur)
- One look on every page: white paper, black ink, lapis blue and a thin gold line; the ayah sits
  in a ruled frame whose reference opens it on the Read page. Literata (page) and Figtree
  (interface), with Amiri Quran and Noto Nastaliq, all in the app (offline)
- An answer is about a third as long: the ayah, its two translations (the question's language
  first), the best passage folded to a few lines, then Tafsir / Hadith / Related ayat tabs. The
  model, its confidence, the agents and the sources moved into "How this answer was found"
- Hadith: where the tafsirs quote it and the related ayat's quotes are folded; one source line
  per answer instead of one under every card; long Tafheem notes folded too
- Dark mode: follows the phone; the moon button and Library > Appearance choose (saved on the
  device). The Android status bar matches (dark icons on the white bar)
- Fix: a question that the model sends to a surah's course but has no study word ("Tell me about
  Surah Al-Fatihah") now gets the whole-surah answer; before, the course was dropped with its
  score and the answer fell to "Not in library". Python and the phone: 323 cases, 0 differences
### Hadith checker: hadith in English letters (28 Dec 2026)
- A hadith written in English letters (Arabic or Urdu, the way it sounds) is found by how it
  sounds, when no words match: "Found by how it sounds", with the match in sounds; short
  queries must match exactly, so a few common sounds do not pick a hadith by chance
- Test: 25 of 32 Arabic-in-English-letters hadith found, none wrong; Roman Urdu meanings only
  when close to the Urdu translation (2 of 8); 0 of 35 made-up sayings found
- The phone gets `<book>-snd.json` (11 MB, about 4 MB inside the Android app); Python and the
  phone give the same answers (111 queries, 0 differences)
### Brick C: the hadith checker (28 Dec 2026)
- A Check page (6th tab) and `scripts/check_hadith.py`: paste a hadith or type a reference;
  it is found in the 9 books of the Hadith API (36,311 hadith, Arabic, English, Urdu), offline
  on the phone
- Shows each scholar's grade as recorded, the narrator and the chain as written, the other books
  with the same hadith, and the agreement of the scholars out of 10, counted from the grades
  (Sahih/Hasan accepted; Da'if, Munkar, Shadh, Mawdu', Batil not); labelled "not a ruling"
- Not found means "not in these books", never "fabricated"; narrators are not rated (no
  licensed rijal source yet)
- Every hadith card has "Check in the 9 books"; Python and the phone give the same answers
### Hadith: Sunan Abi Dawud 604 (26 Dec 2026)
- "The imam is to be followed ... when he recites, keep silent", linked to Surah Al-Fatihah:
  Ibn Kathir (Arabic) cites it as Abu Dawud 604 on reciting behind the imam (basis
  `tafsir:ar-tafsir-ibn-kathir`). Abu Dawud's own remark that the addition is not preserved is
  part of the downloaded text, and the grades (Al-Albani: Sahih) are shown
- It is the 4th hadith about namaz; for a namaz question, namaz hadith are offered even when the
  question's words differ from the hadith's
### Brick N: namaz (26 Dec 2026)
- The namaz agent: for a question about namaz it adds the tafsirs' sections about Al-Fatihah in
  namaz; the hadith and related ayat about namaz come first (Python and phone: 0 differences)
- A Namaz view in the study course: Al-A'raf 7:204 and 2 more ayat, Bukhari 756, Muslim 395 and
  Bukhari 782, and 32 tafsir sections, by tafsir, with a "scholars differ; not a fatwa" note
- `data/quran/related-ayat.csv` gains a Topic column; 7:204 is marked `namaz`, and its note now
  says it is used in the discussion of reciting behind the imam (not one side's argument)
### Hadith quoted in the tafsirs (26 Dec 2026)
- Each hadith shows the tafsir passages that quote it, with "show where": Bukhari 4474 and 756 in
  Bayan ul Quran and Ibn Kathir, Muslim 395 (the prayer divided in two) and more; 14 quotes
- Found by matching each passage's Arabic with each hadith's Arabic, letter by letter; stock
  phrases and ayat inside a hadith do not count (`pol.related.hadith_quotes`)
### Brick R: related ayat (26 Dec 2026)
- 56 ayat from 41 other surahs linked to Al-Fatihah (5 to the whole surah, 51 to its ayat), each
  with proof: a tafsir in the library quotes it while explaining Al-Fatihah (103 quotes from
  Ibn Kathir in 3 languages, Maarif-ul-Quran, Bayan ul Quran and Fi Zilal)
- Found by matching the tafsirs' Arabic quotes with the whole Qur'an, not from memory; every
  build checks each quote is in its passage and points at its ayah
- The related-ayat agent picks the 3 closest to the question for each answer; Python and the
  phone agree on 310 questions
- Shown in every answer, in each ayah's tafsir and hadith, in each lesson, in a new "Related
  ayat" view of the course (`#/study/S1/related`) and on the Library page; "show where" opens
  the tafsir passage with the quote marked
- `scripts/find_related_ayat.py` lists the ayat the tafsirs quote that are not linked yet;
  `scripts/fetch_related_ayat.py` writes their texts; ready for the next surahs
### More questions from Bayan ul Quran (26 Dec 2026)
- `bayan-synthetic.csv`: 506 questions from Dr Israr Ahmad's Bayan ul Quran, 47 topics covering
  all six of its passages on Al-Fatihah, in English, Urdu, Roman Urdu and Arabic (Bayan had 88)
- `bayan-test.csv`: 63 test questions written separately; training questions too close to any
  test question were left out (one was)
- Model A before -> after: Bayan test 79.4% -> 87.3% (Arabic 70% -> 90%, Roman Urdu 82% -> 100%),
  tafsir test 90.6% -> 93.3%, Set-100 94.9% -> 96.9%, study test 88.9% (same)
- One topic was dropped after the first try: "where does the praise part end" taught
  "hamd o sana" -> ayah 4 and broke a Set-100 question
- The agents' question bank reads both files (206 topics, 1,463 questions); Python and the
  phone give the same passages on 310 test questions
### Brick W: the short answer (writer agent: Gemini or Claude)
- Online, each answer in the chat starts with a short answer written only from the best
  passages; each sentence ends with numbers that open the passage with its words marked
- `pol/writer.py`: Gemini (free key, default) answers in a Pydantic JSON form with the words it
  rests on; Claude uses its Citations feature. One checker for both removes sentences with no
  source, quotes not found in the passage and quoted vocalised Arabic
- `POST /summary`; `/health` reports whether short answers are on and which model;
  `scripts/ask.py --summary`; `pip install -e ".[writer]"`; `GEMINI_API_KEY` or
  `ANTHROPIC_API_KEY`, `POL_WRITER`, `POL_WRITER_MODEL`
- Best passages are numbered; the Library page says when short answers are on and where the
  question goes
- Fix for "504 DEADLINE_EXCEEDED" from Gemini: thinking set to low, 90 s instead of 45 s, and
  one more try with `gemini-3.5-flash-lite` when the first model is busy or too slow; errors
  are explained in one line instead of a traceback (`ask.py`, `/summary`)
- Keys can be written in a `.env` file in the project folder (`.env.example`), so they work in
  any terminal; `serve.py` prints whether short answers are on and what is missing
- The app keeps looking for the server every 15 seconds while it is offline, and also tries
  `http://127.0.0.1:8000` when the page was opened from another local address, so starting
  `serve.py` after opening the page still gives online answers and short answers
- Tested with stand-ins for both APIs: in Python, through the real SDKs against a local fake
  server, and in the browser; 115 tests

### Separate pages
- The app is no longer one long page: a tab bar (bottom on phones, a rail on the left on laptops)
  opens Home, Ask, Study, Read and Library, each with its own address (`#/ask`, `#/study/S1`,
  `#/read/1/6`...), so the browser's back button goes to the previous page
- Ask is a chat like Claude's: your questions on the right, the answers below, a composer fixed
  at the bottom, example questions in four languages, "New chat". The chat is kept in memory only,
  never saved; the full tafsir and hadith list under each answer is folded until opened
- A study request in the chat answers with "Open the course", which opens the Study page
- Study lists the courses with progress; a course has Lessons, Tafsir and Hadith views
- Library shows the Qur'an sources, the 9 tafsirs with their scholars, the hadith, how an answer is
  made and the build information (moved from the old footer)
- Checked in a phone (412 px) and a laptop (1280 px) browser, offline and with the server; 103 tests
### Brick S: study courses
- "I want to study Surah Al-Fatihah / the Qur'an / tafsir / hadith" opens a course: introduction
  + one lesson per ayah, each with the ayah, Maududi's note, all 9 tafsirs, the hadith and the
  questions the tafsirs answer (159, in the reader's language; tap = the scholar's own section);
  progress saved on the device; tafsir and hadith modes; "Study course" button in the reading list
- 4 course answers, 103 training and 18 separate test requests in four languages; a study-word
  rule (same in Python and JavaScript) keeps ordinary questions out of the course
- `pol/study.py` → `app/data/study.json`; `GET /study/{n}`; `/ask` kind "course"
- Model A: study test 88.9%, tafsir test 90.6%, Set-100 94.9%; 102 tests

### Brick G: the agents
- `pol/agents.py` + `app/js/pol-agents.js`: router, Tafheem agent, Tafsir agent, Hadith agent and
  a checker; typed with Pydantic; Python and JavaScript identical on 248 questions (0 differences,
  ~14 ms per question on the phone after a 0.5 s start). ADR 0004
- Passages cut into 478 sections (sentence cuts for the one-block Urdu tafsirs); each tafsir
  question anchored to its section; `agents.json` in the bundle (0.13 MB)
- App: "Best passages for your question" with the scholar, the ayah, the exact words and
  "answers questions like"; "Open in the full tafsir" opens the tab with the section marked
- `POST /answer` on the server; `scripts/ask.py` prints the best passages
- Tafsir tabs wrap (all 9 visible); the app and `build_mobile.py` say clearly when the 8 tafsirs
  are not installed
- 18 questions on "why ayah 7 after ayah 6" (4 languages); Model A: tafsir test 91.3%,
  Set-100 93.9%; 99 tests

### More Al-Fatihah tafsir questions, now also in Arabic
- `tafsir-synthetic.csv` 365 → 956 questions: Arabic for every topic, more phrasings, and new
  topics from Ibn Kathir (isti'adhah, anger, wudu and eating with Bismillah, Ubayy bin Ka'b,
  Amin), Maarif-ul-Quran (the 'Ba' of Bismillah, Ghazali's ten kinds of worship, three degrees of
  guidance, the Book and the men of Allah), Bayan ul Quran (fitrah, behind the imam, need for
  guidance in society), Fi Zilal and Al-Muyassar. English 271, Urdu 247, Roman Urdu 245, Arabic 193
- `tafsir-test.csv` 88 → 149 (35 Arabic), written separately; 12 Arabic off-topic questions
- Model A, in the app: tafsir test 83.2% → 89.9% (top-2 89.3% → 96.6%), Arabic 80.0% → 94.3%;
  Set-100 94.9% → 93.9% (one question)

### Al-Fatihah only: the app grows surah by surah
- `PACK = {1: 7}`: 9 answers (Q1:1-Q1:7, S1, Not in library). Al-Ikhlas, Al-Falaq and An-Nas are
  out of the app until Al-Fatihah is finished; they will come back one surah at a time
- Deleted: `quls-synthetic.csv` (564), the Quls rows of `tafsir-synthetic.csv` (193) and
  `tafsir-test.csv` (51), 19 Quls hadith links, the Quls translations. Kept for Al-Fatihah: all 9
  tafsirs, 12 hadith links (6 hadith), 365 tafsir questions, 88 tafsir test questions
- 31 questions about the Quls added to `off-topic-synthetic.csv` as Not in library ("not in the
  app yet"); new sample questions on the page
- Model A, in the app (761 training questions): tafsir test (88) 93.2%, top-2 100%;
  Set-100 94.9%; Urdu 93.1%, Roman Urdu 96.2%, English 93.9% on the tafsir test

### Tafsir questions, whole-surah answers, a learned "not sure" line
- `data/questions/tafsir-synthetic.csv`: 558 questions taken from the tafsir passages (English,
  Urdu, Roman Urdu); every row names the passage that answers it (`Source`), and a test checks
  that each source exists. `tafsir-test.csv`: 139 separate test questions. `off-topic-synthetic.csv`: 50
- 4 whole-surah labels (`S1`, `S112`, `S113`, `S114`): 27 answers in all. The API (`/ask` kind
  "surah", `GET /surah/{n}/details`), the phone bundle (`details.json` "surahs") and the app show
  Maududi's introduction, each full tafsir's opening passage and the surah's hadith.
  38 old "whole surah → Not in library" rows relabelled with a note (2 of them in Set-100)
- `choose_min_confidence`: each model's "not sure" line by 5-fold cross-validation on the
  training questions; saved with the model, sent by `/rank`, used by the app. The report adds
  "In the app" accuracy. With a fixed 40%, Model A refused right answers (Set-100: 70.4% shown
  vs 92.9% now)
- App: low-confidence answers say "Not sure" and offer the next answers; suggestions can be a
  whole surah. `train_eval.py --skip FILE` measures what one training file adds
- Model A, in the app: tafsir test 77.0% → 93.5% (top-2 100%), Set-100 91.8% → 92.9%; 89 tests

### Tafheem ul Quran as text (to be checked)
- Introduction and footnotes 1-10 of Al-Fatihah typed from the scan (80 printed lines) in
  `data/raw/tafheem/fatihah_text.txt`, kept line by line; `load_transcript` parser with checks
- `scripts/make_tafheem_check.py`: check page with each printed line as a picture above the typed
  line (lines found automatically, all 80 aligned)
- App: Tafheem tab shows the text per note, the words it explains, "checked / not checked yet",
  and the printed page one tap away; 83 tests passing
- All 11 pieces checked against the printed pages by Hussain Awais Sajjad (25 Dec 2026): no mistakes found

### Brick App: Android app + website, Model A on the phone, Model D online
- `app/js/pol-core.js`: Model A in JavaScript (normaliser, char_wb n-grams, TF-IDF, softmax);
  identical to Python on all 1,048 questions (0 top-1 differences, max difference 4e-8), 0.09 ms
- `pol/mobile.py` + `scripts/build_mobile.py`: offline bundle in app/data (texts, tafsir tabs,
  hadith, Tafheem images, Model A trained on all 939 questions), SHA-256 per file, 6.3 MB
- One front-end (`app/js/pol-app.js`) for laptop, website and Android: asks Model D at /rank
  when reachable, falls back to Model A on the phone; every answer says which model answered
- `pol/rank_api.py` (labels only), `deploy/server/Dockerfile`, `scripts/go_online.py`
  (laptop + free Cloudflare tunnel, writes server.json for the app)
- `mobile/`: Capacitor 9.2.1 Android project (targetSdk 37, minSdk 26), app icon and splash,
  Play Store icon in store/; ADR 0003; 79 tests passing

### Tafheem ul Quran (Maududi) for Al-Fatihah
- `pol/tafheem.py` + `scripts/import_tafheem.py`: footnotes 1-10 and the surah introduction cut
  from the scanned book (vol. 1, pp. 42-45) as images; positions in `data/tafheem/segments.csv`,
  snapped to the gaps between lines and checked by eye; the PDF's SHA-256 is checked first
- New tafsir tab "Tafheem ul Quran" (after the short tafsirs; opens first for Urdu questions),
  with "Maududi's introduction to the surah"; images served at /tafheem/
- Scans and cut-outs are kept out of git; pymupdf added; 75 tests passing

### Brick T + H: tafsir and hadith
- `pol/tafsir.py` + `scripts/import_tafsir.py`: 8 tafsir editions for the 22 ayat from the Tafsir API
  (pinned release v1.2.3), stored exactly with SHA-256 per file; one passage that explains several
  ayat is stored once with the ayat it covers
- `pol/hadith.py` + `scripts/import_hadith.py`: 19 hadith (Bukhari, Muslim, Tirmidhi, Abu Dawud) in
  Arabic, English and Urdu with grades; 31 links in `data/hadith/links.csv`, each proved by a check
  (quotes the ayah / names the surah / cited by a tafsir); the import stops if a check fails
- API `GET /ayah/{id}/details`; answer card and reading list show tafsir tabs and hadith cards
  ("why it's here", grades, EN/اردو/عربی); language follows the question
- Fonts served from app/fonts (OFL), so the page works offline in the demo
- Check: 176 tafsir passages and 57 hadith texts identical to the source files; 69 tests passing
- ADR 0002, docs/sources.md (licences to check before a public launch)

### Pack 1: Al-Fatihah + the three Quls (Al-Ikhlas, Al-Falaq, An-Nas)
- `PACK` in questions.py: 4 surahs, 22 ayat, 23 labels; everything else follows from it
- 564 synthetic training questions for 112-114 (36 per ayah: 12 Urdu, 9 Roman Urdu, 12 English,
  3 Arabic; 24 "Not in library"), checked for script, harakat and duplicates
- data/raw/translations.json replaces al-fatihah-translations.json: names + Saheeh International
  + Maududi for all 4 surahs
- Bismillah handling: taken off the front of ayah 1 (surahs other than 1 and 9), shown above the surah
- API: /surahs and /surah/{n} (404 for surahs not in the app); answers name their surah
- Web page: all 4 surahs with quick links; answer badge "Al-Falaq · Ayah 5 · Q113:5"; new sample questions
- Confusion table shows only labels that occur; 51 tests passing
- DEV (176 held-out synthetic), Model A: 56.2% (top-2 72.7%) on 23 answers; right surah 74.4%
- Set-100 (Al-Fatihah only), Model A: 91.8% (was 94.9% with 8 answers)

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
