# data/questions

| File | What | Used for |
| --- | --- | --- |
| `al-fatihah-synthetic.csv` | 315 questions written by Claude, labelled, in Urdu, Roman Urdu, English and Arabic | **Training** the demo model |
| `al-fatihah-synthetic-roman-extra.csv` | 60 more Roman Urdu questions by Claude, mixed spellings | **Training** only, with `--extra` |
| `al-fatihah-human.csv` (coming) | Questions written by classmates, exported from the Google Sheet | **Testing** the demo model |

Columns: Question, Language, Answer (Q1:1 to Q1:7 or Not in library), Writer, Split, Checked, Notes.
Synthetic questions must be reviewed by a person before the final training run (Checked column).
