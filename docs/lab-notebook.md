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
