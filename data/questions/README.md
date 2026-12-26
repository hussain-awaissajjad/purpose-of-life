# data/questions

| File | What | Used for |
| --- | --- | --- |
| `al-fatihah-synthetic.csv` | 315 questions written by Claude, labelled, in Urdu, Roman Urdu, English and Arabic | **Training** the demo model |
| `al-fatihah-synthetic-roman-extra.csv` | 60 more Roman Urdu questions by Claude, mixed spellings | **Training** only, with `--extra` |
| `tafsir-synthetic.csv` | 974 Al-Fatihah questions by Claude taken from the tafsir passages (Tafheem, Ibn Kathir, Maarif-ul-Quran, Bayan ul Quran, Fi Zilal al-Quran, Al-Muyassar, Al-Mukhtasar) in English (271), Urdu (247), Roman Urdu (245) and Arabic (193); the `Source` column names the passage that answers each one (`<edition>@<ayah>` or `tafheem@fn4`) and `Notes` says what it says | **Training** (always included) |
| `bayan-synthetic.csv` | 506 more questions by Claude from Bayan ul Quran (Dr Israr Ahmad), 47 topics covering every passage on Al-Fatihah (the introduction, Bismillah, the name Allah, Rahman and Rahim, Maliki yawm id-din, the central ayah, guidance, the blessed and those astray, the hadith qudsi, Amin), in English (148), Urdu (140), Roman Urdu (133) and Arabic (85); same columns as `tafsir-synthetic.csv`, `Notes` start with "Bayan:" | **Training** (always included) |
| `bayan-test.csv` | 63 Bayan ul Quran questions written separately in a different style; none appears in training, and training questions too close to any test question were left out | **Testing** what the Bayan questions add |
| `off-topic-synthetic.csv` | 93 off-topic questions in four languages (science, cooking, other Islamic topics, and 35 about the three Quls, which are "not in the app yet") so the model learns to say Not in library | **Training** (always included) |
| `study-synthetic.csv` | 103 requests to study, by Claude, in four languages: the Qur'an, Surah Al-Fatihah, tafsir, hadith (answers `Course:quran`, `Course:S1`, `Course:tafsir`, `Course:hadith`); every one has a study word | **Training** (always included) |
| `study-test.csv` | 18 study requests written separately | **Testing** the course answers |
| `tafsir-test.csv` | 149 Al-Fatihah tafsir questions (35 in Arabic) written separately in a different style (shorter, other spellings, people's own situations); none appears in training | **Testing** what the tafsir questions add |
| `al-fatihah-test-100.csv` | 98 questions written separately from training (Set-100); 6 labels fixed to Guide rule 4, 2 ambiguous questions dropped, every change noted | **Testing** with `--test` for the 5 January demo |
| `al-fatihah-human.csv` (after the vacation) | Questions written by classmates, exported from the Google Sheet | **Testing** the demo model |

Columns: Question, Language, Answer (an ayah ID such as Q1:6, S1 for the whole surah, or Not in library), Writer, Split, Checked, Notes (tafsir files also: Source).

The app grows surah by surah: only Al-Fatihah is in it now. Labels: `Q1:1` to `Q1:7`, `S1`,
`Not in library`. The three Quls were taken out on 25 Dec 2026 (to be added later, one by one);
questions about other surahs are Not in library until that surah is added.

Labelling rules:
- Questions about the whole surah (its names, virtue, when or why it was revealed, reciting it
  in every rak'ah or behind the imam) → `S1`. The app answers with the surah's introduction in
  each tafsir and the hadith about it. (Until 25 Dec 2026 these were Not in library; those rows
  were relabelled, with a note.)
- A word explained in several places → the ayah where the tafsir answers the question: "why
  Rahim after Rahman" → `Q1:3` (Tafheem note 4); Bismillah's own questions → `Q1:1`; saying
  Amin → `Q1:7` (Ibn Kathir explains it there); the names Allah and Ar-Rahman themselves (where
  the word comes from, its meanings, who may be called by it) → `Q1:1`, where Ibn Kathir explains
  them; the hadith qudsi that divides the prayer, even its answer to one ayah → `S1`
- Fiqh questions the tafsirs here do not answer → Not in library
- A request to study, learn, be taught or read everything ("I want to study Surah Al-Fatihah",
  "tafseer parhni hai", "أريد دراسة الحديث") → a `Course:` answer. A question about the surah
  ("What is Surah Al-Fatihah about?") is still `S1`. The app opens a course only when the request
  has a study word (`STUDY_CUES` in `pol/questions.py`), so every study request must have one

Synthetic questions must be reviewed by a person before the final training run (Checked column).
