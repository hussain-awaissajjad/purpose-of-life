"""Ask the trained model a question about the surahs in the app, from the terminal.

Usage:
    python scripts/ask.py "Sirat-e-Mustaqeem kya hai?"
    python scripts/ask.py            (then type questions; empty line to stop)
    python scripts/ask.py --summary "..."   also the short answer by Gemini or Claude (needs
                                            pip install -e ".[writer]" and GEMINI_API_KEY
                                            or ANTHROPIC_API_KEY)

Run scripts/train_eval.py first: it saves ml/models/best.joblib.
Arabic needs data/library/quran.json from Brick 1 (python scripts/import_tanzil.py).
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

from pol.agents import AgentLibrary, question_language
from pol.answering import answer_question, load_texts, min_confidence
from pol.models import load_model
from pol.writer import explain_error, refs_from_answer, write_summary, writer_status


def print_summary(q, refs, agents, provider) -> None:
    started = time.time()
    try:
        s = write_summary(q, refs, agents)
    except Exception as e:  # no traceback: say what went wrong
        print(f"\nShort answer: {provider} did not answer: {explain_error(e)}")
        return
    print(f"\nShort answer ({s.model}, {time.time() - started:.0f} s):")
    for x in s.sentences:
        print("  " + x.text + " " + "".join(f"[{n}]" for n in x.cites))
    if s.note:
        print("  " + s.note)
    if s.removed:
        print("  Removed by the checker: " + "; ".join(s.removed))
    print("  [n] = the n-th best passage above")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    model = load_model("ml/models/best.joblib")
    texts = load_texts()
    bundle = Path("app/data")
    agents = AgentLibrary.load(bundle) if (bundle / "agents.json").exists() else None
    print(f"Model: {model.name}" + ("" if agents else
          "  (no agents: run python scripts/build_mobile.py to see the best passages)") + "\n")
    args = sys.argv[1:]
    summary = "--summary" in args
    if summary:
        args.remove("--summary")
        status = writer_status()
        if not status["ready"]:
            sys.exit(f"Short answers are off: {status['why']}")
        print(f"Short answers by {status['provider']} ({status['model']})\n")
    asked = " ".join(args).strip()
    questions = [asked] if asked else iter(lambda: input("Question: ").strip(), "")
    for q in questions:
        ans = answer_question(model, q, texts)
        guesses = ", ".join(f"{lab} {100 * s:.0f}%" for lab, s in ans.top)
        print(f"\nQ: {q}\nTop guesses: {guesses}\nAnswer: {ans.label}")
        if ans.label.startswith("Course:"):
            print(f"  -> A request to study ({ans.label[7:]}): the app opens the study course, "
                  "lesson by lesson, with every tafsir and hadith it has.")
        elif ans.label.startswith("S"):
            print(f"  -> A question about the whole of Surah {ans.label[1:]}: the app shows the "
                  "surah's introduction in the tafsirs and the hadith about it.")
        elif ans.ayah is None:
            print("  -> Not in our library yet. The surahs in the app do not answer this.")
        else:
            print(f"  {ans.ayah.arabic}\n  UR: {ans.ayah.urdu}\n  EN: {ans.ayah.english}")
        if agents and ans.label != "Not in library":
            a = agents.answer(q, ans.top, min_confidence(model), question_language(q))
            print("\nBest passages (the agents):")
            for r in a.results:
                for e in r.items:
                    about = ", ".join(e.covers)
                    print(f"  [{r.agent}] {e.name}, {e.scholar or 'hadith'} ({about}), "
                          f"score {e.score:.2f}")
                    print("     " + e.text[:300].replace("\n", " ")
                          + ("..." if len(e.text) > 300 else ""))
                    if e.matched:
                        print(f"     (answers questions like: {e.matched})")
                if not r.items:
                    print(f"  [{r.agent}] {r.note}")
            if a.related:
                print("\nRelated ayat in the Quran (the related-ayat agent):")
                for x in a.related:
                    cited = ", ".join(f"{p.name} ({p.language})" for p in x.proofs)
                    print(f"  {x.ref}: {x.note} (quoted by {cited}; score {x.score:.2f})")
            refs = refs_from_answer(a)
            if summary and refs:
                print_summary(q, refs, agents, status["provider"])
        print()


if __name__ == "__main__":
    main()
