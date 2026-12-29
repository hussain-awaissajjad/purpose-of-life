"""Check a hadith on the laptop: where it is in the 9 books and how the scholars graded it.

Usage:  python scripts/check_hadith.py "Abu Dawud 604"
        python scripts/check_hadith.py "لا صلاة لمن لم يقرأ بفاتحة الكتاب"

The app does not judge a hadith: the number out of 10 is only the agreement of the scholars,
counted from their recorded grades. Run scripts/fetch_hadith_books.py once first.
"""

import sys

from pol.authenticator import Authenticator

VERDICT = {"accept": "the scholars who graded it accept it", "weak": "the scholars who graded it "
           "do not accept it (weak)", "differ": "the scholars differ", "none": "no grade recorded"}


def show(x: dict) -> None:
    a = x["agreement"]
    m = "found by its reference" if x["match"] is None else f"{x['match']:.0%} of your words"
    print(f"\n{x['book_name']} {x['display']}  ({m})  Book {x['chapter']}: {x['section']}, "
          f"hadith {x['in_book']}")
    for r in a["rows"]:
        mark = {"accepted": "+", "not": "x"}.get(r["kind"], "-")
        print(f"   [{mark}] {r['name']}: {r['grade']}")
    c = x["chain"]
    if c["companion"]:
        print(f"   Narrated by: {c['companion']}")
    if c["narrators"]:
        print("   Chain: " + " <- ".join(c["narrators"]))
    print("   " + (x["texts"]["en"] or x["texts"]["ar"])[:300].replace("\n", " "))


def main() -> None:
    q = " ".join(sys.argv[1:]).strip()
    if not q:
        sys.exit(__doc__)
    print("Opening the 9 books...")
    r = Authenticator.load().check(q)
    if r["kind"] == "short":
        sys.exit("Paste more of the hadith (3 words or more that are not very common).")
    if r["kind"] == "none":
        print("Not found in the 9 books. That does not prove it is weak or made up: it may be in "
              "another book or worded differently. Ask a scholar.")
        return
    f = r["final"]
    if f and f["score"] is not None:
        print(f"Agreement of the scholars: {f['score']:g}/10, {VERDICT[f['verdict']]} "
              f"({f['accepted']} of {f['counted']} grades accept it, in {', '.join(f['books'])})")
    else:
        print("Agreement of the scholars: no grade recorded for this copy")
    for x in r["results"]:
        show(x)
    if r["also"]:
        print("\nAlso in:")
        for x in r["also"]:
            s = x["agreement"]["score"]
            grade = "no grade" if s is None else f"{s:g}/10"
            same = "  (same hadith)" if x["same"] else ""
            print(f"   {x['book_name']} {x['display']}  {x['match']:.0%}  {grade}{same}")
    print("\nNot a ruling: the number counts the scholars' recorded grades. Ask a scholar.")


if __name__ == "__main__":
    main()
