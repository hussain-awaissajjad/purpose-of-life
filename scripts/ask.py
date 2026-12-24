"""Ask the trained model a question about Al-Fatihah from the terminal.

Usage:
    python scripts/ask.py "Sirat-e-Mustaqeem kya hai?"
    python scripts/ask.py            (then type questions; empty line to stop)

Run scripts/train_eval.py first: it saves ml/models/best.joblib.
Arabic needs data/library/quran.json from Brick 1 (python scripts/import_tanzil.py).
"""

from __future__ import annotations

import sys

from pol.answering import answer_question, load_surah_texts
from pol.models import load_model


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    model = load_model("ml/models/best.joblib")
    texts = load_surah_texts(1)
    print(f"Model: {model.name}\n")
    asked = " ".join(sys.argv[1:]).strip()
    questions = [asked] if asked else iter(lambda: input("Question: ").strip(), "")
    for q in questions:
        ans = answer_question(model, q, texts)
        guesses = ", ".join(f"{lab} {100 * s:.0f}%" for lab, s in ans.top)
        print(f"\nQ: {q}\nTop guesses: {guesses}\nAnswer: {ans.label}")
        if ans.ayah is None:
            print("  -> Not in our library yet. Al-Fatihah does not answer this question.")
        else:
            print(f"  {ans.ayah.arabic}\n  UR: {ans.ayah.urdu}\n  EN: {ans.ayah.english}")
        print()


if __name__ == "__main__":
    main()
