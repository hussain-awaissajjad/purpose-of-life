"""Ask the trained model a question about Al-Fatihah.

Usage:
    python scripts/ask.py "Sirat-e-Mustaqeem kya hai?"
    python scripts/ask.py            (then type questions; empty line to stop)

Run scripts/train_eval.py first: it saves ml/models/best.joblib.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from pol.models import MatchModel, load_model
from pol.questions import NOT_IN_LIBRARY

MIN_CONFIDENCE = 0.40  # below this, a trained model's best guess is treated as "Not in library"
TRANSLATIONS = Path("data/raw/al-fatihah-translations.json")
LIBRARY = Path("data/library/quran.json")


def answer(model, question: str) -> tuple[str, list[tuple[str, float]]]:
    ranking = model.rank([question])[0]
    top, score = ranking[0]
    if not isinstance(model, MatchModel) and score < MIN_CONFIDENCE:
        top = NOT_IN_LIBRARY
    return top, ranking


def show(label: str) -> None:
    """Print the ayah exactly as stored in the library: the model never writes this text."""
    if label == NOT_IN_LIBRARY:
        print("  -> Not in our library yet. Al-Fatihah does not answer this question.")
        return
    tr = json.loads(TRANSLATIONS.read_text(encoding="utf-8"))["ayat"][label]
    if LIBRARY.exists():
        lib = json.loads(LIBRARY.read_text(encoding="utf-8"))
        arabic = next(a["text"] for a in lib["ayat"] if a["id"] == label)
        print(f"  {arabic}")
    print(f"  UR: {tr['ur']}")
    print(f"  EN: {tr['en']}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    model = load_model("ml/models/best.joblib")
    print(f"Model: {model.name}\n")
    asked = " ".join(sys.argv[1:]).strip()
    questions = [asked] if asked else iter(lambda: input("Question: ").strip(), "")
    for q in questions:
        label, ranking = answer(model, q)
        guesses = ", ".join(f"{lab} {100 * s:.0f}%" for lab, s in ranking[:3])
        print(f"\nQ: {q}\nTop guesses: {guesses}\nAnswer: {label}")
        show(label)
        print()


if __name__ == "__main__":
    main()
