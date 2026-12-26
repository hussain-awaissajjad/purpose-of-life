# Lab notebook

One entry per experiment, newest at the top. Each entry answers four questions in a few lines:
**what I changed, what happened, what it means, what next.**
The exact numbers and files for every run are saved automatically in `ml/results/runs/` and
`ml/results/runs.csv`. Copy the run's folder name here so the entry points to its evidence.

---

## Template (copy this for each new run)

### YYYY-MM-DD: short title
- **Run:** `ml/results/runs/<folder>`
- **Changed:** what is different from the last run (data, model, setting)
- **Result:** the key numbers (accuracy, top-2, the language or label that moved)
- **Meaning:** why I think it happened; how sure I am (test size!)
- **Next:** the one thing I will try because of this

---

### 2026-12-26: 506 more questions from Bayan ul Quran
- **Run:** `ml/results/runs/` (two runs per test set: `--skip data/questions/bayan-synthetic.csv`
  for before, then without it)
- **Changed:** added `bayan-synthetic.csv` (506 questions, 47 topics, every Bayan passage on
  Al-Fatihah) and a separate `bayan-test.csv` (63). Training: 1,485 -> 1,991 questions.
- **Result (Model A, in the app):** Bayan test 79.4% -> 87.3% (top-2 87.3% -> 96.8%; Arabic
  70% -> 90%, Roman Urdu 82% -> 100%, Urdu and English the same); tafsir test 90.6% -> 93.3%;
  Set-100 94.9% -> 96.9%; study test 88.9% -> 88.9%.
- **Meaning:** the new questions help on Bayan topics and do not hurt the other tests. The first
  version had one topic ("where does the praise part end", labelled ayah 4) that taught "hamd o
  sana" -> ayah 4 and broke a Set-100 question; dropping it fixed that. Tests are small (63, 98)
  and written by me, so one question is 1-1.6 points.
- **Next:** the same for Fi Zilal, Al-Mukhtasar and Al-Muyassar; the laptop run with D.

### 2026-12-25 (evening): 956 tafsir questions in four languages
- **Run:** Claude's workspace, Model A, `--extra` (Roman Urdu). "Before" = the 365 round-1 tafsir
  questions; "after" = all 956. Same test files for both.
- **Changed:** +591 tafsir questions (193 Arabic; new topics from all seven tafsirs), +61 test
  questions (35 Arabic), +12 Arabic off-topic questions. 1,424 training questions in all.
- **Result (in the app):** tafsir test (149) 83.2% -> 89.9%, top-2 89.3% -> 96.6%. Arabic
  80.0% -> 94.3%, Urdu 88.9% -> 91.7%, Roman Urdu 81.2% -> 87.5%, English 82.6% -> 89.1%.
  Set-100 94.9% -> 93.9% (1 of 98 questions).
- **Meaning:** new topics need their own questions: the round-1 model could not know about
  anger and isti'adhah, Ghazali's forms of worship or tawfiq. Most mistakes left are between
  neighbours (S1 vs Q1:5 "the central ayah", Q1:3 vs Q1:4 "mercy and fear"). Same author for
  training and test, so still optimistic.
- **Next:** laptop run with C and D (BGE-M3 understands meaning, not just letters); people's
  questions; then open the tafsir tab that answers the question.

### 2026-12-25 (later): Al-Fatihah only, surah by surah
- **Run:** Claude's workspace, models 0 and A, with `--extra` (Roman Urdu)
- **Changed:** took out Al-Ikhlas, Al-Falaq and An-Nas (their questions, hadith links,
  translations, labels): the app is built one surah at a time. 9 answers now (7 ayat, S1,
  Not in library). 31 questions about the Quls kept as Not in library ("not in the app yet").
- **Result (in the app):** tafsir test (88 Al-Fatihah questions) 93.2%, top-2 100%; Set-100
  94.9%. Without the tafsir questions the tafsir test is 76.1%.
- **Meaning:** fewer answers make each one easier; the tafsir questions still add about 17
  points on tafsir-style questions. Questions about the Quls that do not name the surah ("does
  Allah have a son?") can still land on an Al-Fatihah ayah with a low score; the app marks them
  "Not sure".
- **Next:** laptop run with C and D; review the questions (Checked column); people's questions.

### 2026-12-25: Tafsir questions, whole-surah answers, a learned "not sure" line
- **Run:** Claude's workspace, Model A only (B, C, D need the laptop):
  `--skip data/questions/tafsir-synthetic.csv --skip data/questions/off-topic-synthetic.csv`
  for "before", without `--skip` for "after"; both with `--extra` (Roman Urdu)
- **Changed:** 558 training questions taken from the tafsir passages (each names its passage),
  50 off-topic questions, 4 whole-surah answers (27 answers in all), and each model's "not
  sure" line chosen by cross-validation instead of a fixed 40%.
- **Result (in the app):** tafsir test (139 separate questions) 77.0% -> 93.5%, top-2 100%;
  Urdu 88.9%, Roman Urdu 97.6%, English 94.3%. Set-100 91.8% -> 92.9%.
  With the old fixed 40% line the same model would show only 79.9% and 70.4%: the line, not
  the model, was refusing right answers.
- **Meaning:** questions in the style of the tafsir (why Rahim after Rahman, who earned anger,
  why Ikhlas was revealed) need their own training examples; the translation questions alone
  do not cover them. The tafsir test was written by the same author (Claude) as the training
  questions, so 93.5% is optimistic: people will phrase things in ways neither set has.
  A low line lets some off-topic questions through with low scores; the app now marks any
  answer under 40% as "Not sure" and shows the next answers.
- **Next:** laptop run with `--models 0,A,C,D` on both tests; people's questions after the
  vacation; then pick the tafsir passage inside the answer (open the tab that answers it).

### 2026-12-24: Pack 1, four surahs (Al-Fatihah + Al-Ikhlas, Al-Falaq, An-Nas)
- **Run:** Claude's workspace, models 0 and A only (B, C, D need the laptop)
- **Changed:** 15 new ayat, so 23 answers instead of 8; 564 new training questions (36 per ayah).
- **Result (DEV, 176 synthetic test questions):** A 56.2% (top-2 72.7%), 0 38.6%. A picks the
  right surah 74.4% of the time. Set-100 (Al-Fatihah only): A 91.8% (94.9% with 8 answers).
- **Meaning:** more answers make the task harder, as expected; Al-Fatihah barely dropped, so the
  new surahs did not confuse the old ones much. TF-IDF is the weakest real model; the laptop
  run with C and D is the number that counts.
- **Next:** laptop run with `--models 0,A,C,D`; check Q114:4 vs Q114:5 and Q113:1 vs Q114:1.

### 2026-12-23: Roman Urdu extras and Model D (BGE-M3 + TF-IDF)
- **Run:** laptop run on 23 Dec (before auto-archiving existed)
- **Changed:** added 60 Roman Urdu training questions with mixed spellings (`--extra`, train only);
  added Model D, which averages the probabilities of C (BGE-M3) and A (TF-IDF).
- **Result (DEV, 63 synthetic test questions):** D 90.5% (top-2 95.2%), C 88.9%, A 71.4%,
  B 66.7%, 0 50.8%. Roman Urdu: C 47.4% -> 68.4% with the extras; D 78.9%.
- **Meaning:** the extra Roman Urdu data clearly helped. D vs C is one question out of 63, so
  it is a tie, not a win. MiniLM (B) is poor on Roman Urdu (21.1%).
- **Next:** real test on classmates' questions (24 Dec) decides between C and D.

### 2026-12-23: first full run, all four models
- **Run:** laptop run on 23 Dec (before auto-archiving existed)
- **Changed:** first run of models 0, A, B, C; train on 252 synthetic questions.
- **Result (DEV, 63 synthetic test questions):** C 82.5% (top-2 92.1%), B 69.8%, A 63.5%,
  0 50.8%. Model 0 rose from 38.1% to 50.8% once the Brick 1 library added the Arabic text.
  Roman Urdu was the weakest language for every model (best 47.4%).
- **Meaning:** training clearly helps (51% -> 82.5%). The test questions are mine, so the
  numbers are optimistic. Roman Urdu needs more varied training data.
- **Next:** add Roman Urdu training questions; try combining BGE-M3 with TF-IDF.
