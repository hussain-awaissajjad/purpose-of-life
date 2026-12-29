"""The hadith authenticator: find a hadith in the 9 books and show how the scholars graded it.

Asked for by Hussain: paste a hadith (Arabic, English or Urdu) or a reference ("Abu Dawud
604"), and the agent says where it is, what each scholar said about it, who narrated it, and a
final number out of 10.

Look it up, never memorise. The app does not judge a hadith itself; grading is the work of the
scholars of hadith. So:
- the hadith are found in the Hadith API (fawazahmed0/hadith-api, public domain): Bukhari,
  Muslim, Abu Dawud, Tirmidhi, Nasa'i, Ibn Majah, Muwatta Malik, and the forty of an-Nawawi,
  the Qudsi forty and Shah Waliullah Dehlawi's forty;
- the grades are the ones recorded there, word for word (Al-Albani, Zubair Ali Zai, ...);
  Bukhari and Muslim have no grade per hadith in the source: the scholars accept what is in
  these two books as sahih, and the app says so as the book's own grade;
- the number out of 10 is only the scholars' agreement: of the scholars who graded it, how many
  accept it (Sahih or Hasan) and how many do not (Da'if, Munkar, Shadh, Mawdu', Batil). It is
  counted, not judged, and the app shows the count;
- the narrators are shown as written in the hadith's chain. The app does not rate narrators:
  that needs a narrator (rijal) source with a licence, which the app does not have yet.
A hadith that is not found is not called weak or fabricated: it is "not in these books".

Roman letters ("innamal a'malu binniyat", "aamal ka daromadar niyyat par hai"): many people
write Arabic and Urdu in English letters. Those words are in no book, so they are compared by
how they sound: each text becomes its consonants, the same way for both scripts (sound()), and
the hadith must hold the query's consonants with very few changes. Short queries need an exact
match, so a few common sounds do not pick a hadith by chance; the app says the hadith was found
by sound, so the person reads it and makes sure it is the one they mean.

The phone does the same search on its own (app/js/pol-authenticator.js), on the same files.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
import urllib.request
from pathlib import Path

URL = "https://raw.githubusercontent.com/fawazahmed0/hadith-api/{ref}/editions/{lang}-{book}.min.json"
REF = "1"
RAW = Path("data/raw/hadith-books")
OUT_DIR = "books"  # inside app/data
CHUNK = 500  # hadith per display file on the phone

# slug, name, Sahih collection (the book's own grade), how people write its name
BOOKS = [
    ("bukhari", "Sahih al-Bukhari", True,
     ["sahih al-bukhari", "sahih al bukhari", "sahih bukhari", "al-bukhari", "bukhari",
      "bukhaari", "صحيح البخاري", "صحیح بخاری", "البخاري", "بخاری", "بخاري"]),
    ("muslim", "Sahih Muslim", True,
     ["sahih muslim", "muslim", "صحيح مسلم", "صحیح مسلم", "مسلم"]),
    ("abudawud", "Sunan Abi Dawud", False,
     ["sunan abi dawud", "sunan abu dawud", "abu dawud", "abu dawood", "abu daud", "abudawud",
      "abi dawud", "سنن أبي داود", "أبي داود", "أبو داود", "ابو داود", "ابوداود", "ابوداؤد",
      "ابو داؤد", "ابی داود", "ابی داؤد"]),
    ("tirmidhi", "Jami at-Tirmidhi", False,
     ["jami at-tirmidhi", "jami tirmidhi", "tirmidhi", "tirmizi", "tirmazi", "الترمذي",
      "ترمذی", "ترمذي"]),
    ("nasai", "Sunan an-Nasa'i", False,
     ["sunan an-nasai", "sunan nasai", "an-nasai", "nasa'i", "nasai", "النسائي", "نسائی",
      "نسائي"]),
    ("ibnmajah", "Sunan Ibn Majah", False,
     ["sunan ibn majah", "ibn majah", "ibn maja", "ibne majah", "ابن ماجه", "ابن ماجہ",
      "ابن ماجة"]),
    ("malik", "Muwatta Malik", False,
     ["muwatta malik", "muwatta", "muwata", "malik", "موطأ مالك", "موطا", "موطأ", "مؤطا",
      "مالک"]),
    ("nawawi", "Forty Hadith of an-Nawawi", False,
     ["40 hadith nawawi", "forty hadith nawawi", "nawawi", "الأربعين النووية", "نووی",
      "النووي"]),
    ("qudsi", "Forty Hadith Qudsi", False,
     ["40 hadith qudsi", "forty hadith qudsi", "hadith qudsi", "qudsi", "قدسی", "القدسي"]),
    ("dehlawi", "Forty Hadith of Shah Waliullah Dehlawi", False,
     ["shah waliullah", "dehlawi", "dehlvi", "دہلوی", "الدهلوي"]),
]
ORDER = {slug: i for i, (slug, *_rest) in enumerate(BOOKS)}
NAME = {slug: name for slug, name, *_rest in BOOKS}
SAHIH = {slug for slug, _n, sahih, _w in BOOKS if sahih}

# ---------------------------------------------------------------- text, the same on the phone
MARKS = re.compile("[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u08d3-\u08ff\u0640]")
FOLD = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ٲ": "ا", "ٳ": "ا", "ة": "ه", "ۃ": "ه", "ہ": "ه",
    "ھ": "ه", "ۀ": "ه", "ۂ": "ه", "ى": "ي", "ی": "ي", "ې": "ي", "ے": "ي", "ۓ": "ي", "ئ": "ي",
    "ؤ": "و", "ک": "ك", "ڪ": "ك", "ں": "ن", "’": "", "'": "", "`": "", "ʼ": "", "‘": "",
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4", "٥": "5", "٦": "6", "٧": "7", "٨": "8",
    "٩": "9", "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4", "۵": "5", "۶": "6", "۷": "7",
    "۸": "8", "۹": "9"})
OTHER = re.compile("[^a-z0-9\u0621-\u063a\u0641-\u064a\u0671-\u06d3]+")
ARABIC_LETTER = re.compile("[\u0621-\u063a\u0641-\u064a\u0671-\u06d3]")


def words(text: str) -> list[str]:
    """The words of a text, written one way (no vowel marks, one form of each letter,
    lowercase), so a pasted hadith matches the stored one. Words of one letter are left out."""
    t = OTHER.sub(" ", MARKS.sub("", text.lower()).translate(FOLD))
    return [w for w in t.split() if len(w) > 1]


def search_text(text: str) -> str:
    return " " + " ".join(words(text)) + " " if text else ""


# Words in almost every hadith: a pair of two of these says nothing about which hadith it is.
STOP_WORDS = """
a about after all also am an and any are as at be because been but by can did do does for from
had has have he her him his how if in into is it its me my no not of on or our she so than that
the their them then there they this to upon us was we were what when which who whom will with
would you your said say says one o ye thee thou unto
في من على عن الى إلى ان أن إن انه أنه قال قالت قالوا فقال ثم او أو ما لا لم لن هو هي هم انا أنا
انت كان كانت يا ذلك هذا هذه التي الذي الذين اذا إذا اذ حتى قد كل بن ابن ابي أبي ابو أبو عبد الله
رسول النبي صلى عليه وسلم رضي عنه عنها حدثنا حدثني اخبرنا أخبرنا يقول سمعت به له لها فيه منه بها
وهو وهي وقال فلما لما مع عند بين غير اي أي نعم بل
کے کی کا نے میں سے کو ہے ہیں تھا تھی تھے اور یہ وہ کہ جو بھی تو پر اس ان ایک کر کیا گیا ہو ہوں
اللہ رسول صلی علیہ وسلم رضی عنہ آپ نبی فرمایا کہا بیان روایت
"""
STOP = frozenset(w for line in STOP_WORDS.split("\n") for raw in line.split() for w in words(raw))


# ---------------------------------------------------------------- sound: Roman letters
# Arabic and Urdu letters -> one letter per sound, the same letters a Roman spelling gives.
# Vowels, alif, ain, hamza, waw and ya are left out (Roman spellings show them in many ways);
# letters people write alike share one: s (س ص ث), t (ت ط ة ٹ), d (د ذ ز ض ظ ڈ), k (ك ق خ).
SOUND_LETTERS = {
    "ب": "b", "پ": "b", "ت": "t", "ٹ": "t", "ط": "t", "ة": "t", "ث": "s", "س": "s", "ص": "s",
    "ج": "j", "چ": "c", "ح": "h", "ه": "h", "ھ": "h", "ہ": "h", "خ": "k", "ك": "k", "ک": "k",
    "ق": "k", "گ": "g", "غ": "g", "د": "d", "ڈ": "d", "ذ": "d", "ز": "d", "ژ": "d", "ظ": "d",
    "ض": "d", "ر": "r", "ڑ": "r", "ش": "x", "ف": "f", "ل": "l", "م": "m", "ن": "n", "ں": "n"}
SUN = frozenset("تثدذرزسشصضطظلن")  # al- before these is said as the letter: an-niyyah
ARTICLE = re.compile("^([وفبك]?)(ال|لل)(.)")
SCRIPT_WORD = re.compile("[\u0621-\u06d3]+")
URDU_END_H = re.compile("[ہه]$")  # a last he in Urdu is mostly a vowel: صدقہ "sadqa"
# Roman letters: two letters for one sound first (per word), then one letter each.
ROMAN_PAIRS = {"ar": [("sh", "X"), ("kh", "K"), ("gh", "G"), ("th", "S"), ("dh", "D"),
                      ("ch", "C"), ("ph", "F"), ("zh", "D")],
               "ur": [("sh", "X"), ("kh", "K"), ("gh", "G"), ("ch", "C"), ("zh", "D")]}
ROMAN_LETTERS = {"b": "b", "p": "b", "t": "t", "s": "s", "j": "j", "c": "k", "h": "h", "k": "k",
                 "q": "k", "g": "g", "d": "d", "z": "d", "r": "r", "x": "x", "f": "f", "l": "l",
                 "m": "m", "n": "n", "X": "x", "K": "k", "G": "g", "S": "s", "D": "d", "C": "c",
                 "F": "f"}
NOT_ROMAN = re.compile("[^a-z ]")
ASPIRATED = re.compile("([bptdkgjr])h")  # Urdu bh, ph, th, dh...: the h is one letter (ھ)
ROMAN_END_H = re.compile("([aeiou])h$")
DOUBLE = re.compile(r"(.)\1+")
SOUND_GRAM = 4  # the query's sounds are looked up four at a time
SOUND_MIN = 8  # fewer sounds than this are too few to pick one hadith
SOUND_EDITS = 15  # changes allowed: 15 in 100 sounds, after the first SOUND_EXACT
SOUND_EXACT = 3
SOUND_SHARE = 30  # a hadith is compared closely if it has 30 in 100 of the query's sound-fours
SOUND_POOL = 40  # how many are compared closely


def sound(text: str, lang: str) -> str:
    """The sounds of an Arabic ("ar") or Urdu ("ur") text, as letters (see SOUND_LETTERS)."""
    out = []
    for w in SCRIPT_WORD.findall(MARKS.sub("", text)):
        if lang == "ar":
            m = ARTICLE.match(w)
            if m and m.group(3) in SUN:
                w = m.group(1) + "ا" + w[m.end(2):]
        else:
            w = URDU_END_H.sub("", w.replace("ھ", ""))
        out.append("".join(SOUND_LETTERS.get(c, "") for c in w))
    return "".join(out)


def roman_sound(text: str, lang: str) -> str:
    """The sounds of a text in Roman letters, read as Arabic ("ar") or as Urdu ("ur")."""
    t = NOT_ROMAN.sub("", unicodedata.normalize("NFKD", text.lower()).replace("-", " "))
    ws = []
    for w in t.split():
        for a, b in ROMAN_PAIRS[lang]:
            w = w.replace(a, b)
        if lang == "ur":
            w = ROMAN_END_H.sub(r"\1", ASPIRATED.sub(r"\1", w))
        ws.append(w)
    # A letter written twice is said once (niyyah, an-niyyah); then the vowels go.
    return "".join(ROMAN_LETTERS.get(c, "") for c in DOUBLE.sub(r"\1", "".join(ws)))


def edits(q: str, t: str) -> int:
    """The fewest changes (a letter added, left out or changed) that make q a part of t."""
    prev = [0] * (len(t) + 1)
    for i, qc in enumerate(q, 1):
        cur = [i] + [0] * len(t)
        for j, tc in enumerate(t, 1):
            cur[j] = min(prev[j - 1] + (qc != tc), prev[j] + 1, cur[j - 1] + 1)
        prev = cur
    return min(prev)


def sound_ok(n: int, d: int) -> bool:
    """Is a hadith with d changes close enough to a query of n sounds?"""
    return n >= SOUND_MIN and d * 100 <= SOUND_EDITS * (n - SOUND_EXACT)


def grams(s: str) -> list[str]:
    return list(dict.fromkeys(s[i:i + SOUND_GRAM] for i in range(len(s) - SOUND_GRAM + 1)))


# ---------------------------------------------------------------- the books
def fetch_books(folder: Path = RAW, ref: str = REF) -> list[Path]:
    """Download the books once into data/raw/hadith-books/ exactly as received (not in git)."""
    folder.mkdir(parents=True, exist_ok=True)
    got = []
    for slug, *_rest in BOOKS:
        for lang in ("ara", "eng", "urd"):
            path = folder / f"{lang}-{slug}.min.json"
            if not path.exists():
                try:
                    with urllib.request.urlopen(URL.format(ref=ref, lang=lang, book=slug),
                                                timeout=120) as r:
                        path.write_bytes(r.read())
                except OSError as e:  # the Urdu of the three forties does not exist
                    if lang != "urd":
                        raise
                    print(f"  (no {lang}-{slug}: {e})")
                    continue
            got.append(path)
    return got


def display_number(slug: str, arabic_number, number) -> str:
    """The number people quote (sunnah.com): 'Sahih Muslim 395', not the API's running 878."""
    n = arabic_number if arabic_number is not None else number
    s = str(n)
    if slug == "muslim":
        return s.split(".")[0]
    return s[:-2] if s.endswith(".0") else s


def load_books(folder: Path = RAW) -> list[dict]:
    """Every hadith of the books, in book order: Arabic, English and Urdu side by side."""
    records = []
    for slug, *_rest in BOOKS:
        files = {lang: folder / f"{lang}-{slug}.min.json" for lang in ("ara", "eng", "urd")}
        if not files["ara"].exists():
            continue
        data = {lang: json.loads(p.read_text(encoding="utf-8")) for lang, p in files.items()
                if p.exists()}
        sections = data.get("eng", data["ara"])["metadata"].get("sections", {})
        by = {lang: {str(h["hadithnumber"]): h for h in d["hadiths"]} for lang, d in data.items()}
        for h in data["ara"]["hadiths"]:
            num = str(h["hadithnumber"])
            en, ur = by.get("eng", {}).get(num, {}), by.get("urd", {}).get(num, {})
            texts = {"ar": h.get("text", "").strip(), "en": en.get("text", "").strip(),
                     "ur": ur.get("text", "").strip()}
            if not any(texts.values()):
                continue  # a chapter heading
            grades = en.get("grades") or h.get("grades") or []
            ref = en.get("reference") or h.get("reference") or {}
            book = ref.get("book")
            records.append({
                "id": f"{slug}:{num}", "book": slug, "number": num,
                "display": display_number(slug, h.get("arabicnumber", en.get("arabicnumber")),
                                          h["hadithnumber"]),
                "chapter": book, "section": (sections.get(str(book)) or "").strip(),
                "in_book": ref.get("hadith"),
                "grades": [[g["name"].strip(), g["grade"].strip()] for g in grades
                           if g.get("grade", "").strip() not in ("", "-")],
                **texts})
    return records


# ---------------------------------------------------------------- grades and the score
NOT_ACCEPTED = ("daif", "da'if", "weak", "munkar", "shadh", "mawdu", "fabricat", "batil",
                "matruk", "maudu")
ACCEPTED = ("sahih", "hasan", "authentic")
NOT_PROPHET = ("mauquf", "muquf", "mawquf", "maqtu")


def grade_kind(grade: str) -> str:
    """'accepted' (Sahih, Hasan), 'not' (Da'if, Munkar, Shadh, Mawdu', Batil) or 'other'
    (a grade the app does not count, such as Mursal), from the scholar's own words."""
    g = grade.lower().replace("ʿ", "'")
    if any(k in g for k in NOT_ACCEPTED):
        return "not"
    if any(k in g for k in ACCEPTED):
        return "accepted"
    return "other"


def count(rows: list[dict]) -> dict:
    yes = sum(1 for r in rows if r["kind"] == "accepted")
    no = sum(1 for r in rows if r["kind"] == "not")
    n = yes + no
    tenths = (100 * yes + n // 2) // n if n else None
    verdict = ("none" if not n else "accept" if yes == n else "weak" if no == n else "differ")
    return {"accepted": yes, "not": no, "counted": n,
            "score": None if tenths is None else tenths / 10, "verdict": verdict}


def final(results: list[dict], also: list[dict]) -> dict | None:
    """The final answer: the scholars' agreement on this hadith in all the books where it was
    found (the hadith asked about, and the copies close enough to be the same hadith)."""
    copies = results + [x for x in also if x.get("same")]
    if not copies:
        return None
    rows = [r for c in copies for r in c["agreement"]["rows"]]
    books = list(dict.fromkeys(c["book_name"] for c in copies))
    return {**count(rows), "copies": len(copies), "books": books,
            "refs": [f"{c['book_name']} {c['display']}" for c in copies]}


def agreement(rec: dict) -> dict:
    """The scholars' agreement on one hadith, counted from their recorded grades."""
    rows = []
    if rec["book"] in SAHIH:
        rows.append({"name": NAME[rec["book"]], "grade": "Sahih (in the book itself)",
                     "kind": "accepted", "book": True})
    for name, grade in rec["grades"]:
        rows.append({"name": name, "grade": grade, "kind": grade_kind(grade), "book": False})
    notes = []
    low = " ".join(g for _n, g in rec["grades"]).lower()
    if any(k in low for k in NOT_PROPHET):
        notes.append("companion")  # a Companion's or a Successor's words, not the Prophet's
    if "isnaad" in low or "isnad" in low or "sanad" in low:
        notes.append("chain")  # a grade about the chain only
    if any(r["kind"] == "other" for r in rows):
        notes.append("other")
    return {"rows": rows, **count(rows), "notes": notes}


# ---------------------------------------------------------------- narrators
PROPHET = re.compile("(?:رسول الله|النبي|نبي الله)")
LINKS = re.compile("(?:^|\\s)(?:حدثنا|حدثني|حدثه|حدثهم|حدثناه|حدثنيه|وحدثناه|وحدثنيه|اخبرنا|"
                   "اخبرناه|اخبرني|اخبره|انبانا|انباني|قالا|قالوا|"
                   "عن|سمعت|سمع|قال|قالت|ان|انه|انها|يقول|يحدث|ح|وحدثنا|وحدثني|واخبرنا|"
                   "واخبرني|وعن|وقال|فقال|كلاهما|جميعا)(?=\\s|$)")
PRAISE = re.compile("رضي الله عنهما|رضي الله عنها|رضي الله عنهم|رضي الله عنه|رحمه الله|"
                    "صلى الله عليه وسلم")
NARRATED = re.compile(r"^\s*(?:it was )?narrated(?: by)? ([^:\n]{2,80}?)\s*:", re.I)


def chain(ar: str, en: str = "") -> dict:
    """The narrators as written in the hadith's chain (isnad), before the Prophet is named.
    Shown only; the app does not rate them."""
    t = MARKS.sub("", ar)
    t = PRAISE.sub(" ", re.sub("[أإآٱ]", "ا", t))
    m = PROPHET.search(t)
    names: list[str] = []
    if m and m.start() < 0.7 * len(t):
        head = re.sub("[،,.:؛\"«»()\\[\\]{}]", " ", t[:m.start()])
        for part in LINKS.split(head):
            name = " ".join(part.split())
            n = len(name.split())
            if 1 <= n <= 6 and len(name) >= 3 and (not names or names[-1] != name):
                names.append(name)
    first = NARRATED.match(en or "")
    return {"narrators": names[:14], "companion": first.group(1).strip() if first else ""}


# ---------------------------------------------------------------- finding a hadith
NUMBER = re.compile("([0-9]+)")
MIN_MATCH = 0.4  # share of the pasted words (in pairs) that must be in the hadith
STRONG = 0.8  # a copy this close is the same hadith: its grades count in the final score
MAX_RESULTS = 8
MAX_ALSO = 8
MIN_WORDS = 3  # a pasted text needs this many words that are not very common
ANCHORS = 5
MAX_WORDS = 160


def book_names() -> list[tuple[str, str]]:
    """Every way of writing a book's name, longest first, in the search's own spelling."""
    out = []
    for slug, _name, _s, ways in BOOKS:
        for w in ways:
            out.append((" ".join(words(w)), slug))
    return sorted(set(out), key=lambda x: (-len(x[0]), x[0], x[1]))


NAMES = book_names()


def parse_reference(query: str) -> tuple[str, str] | None:
    """'Abu Dawud 604', 'ابو داؤد ۶۰۴', 'bukhari:756' -> ('abudawud', '604')."""
    ws = OTHER.sub(" ", MARKS.sub("", query.replace(":", " ").lower()).translate(FOLD)).split()
    if not ws or len(ws) > 8:
        return None
    text = " " + " ".join(ws) + " "
    nums = [w for w in ws if NUMBER.fullmatch(w)]
    if len(nums) != 1:
        return None
    for name, slug in NAMES:
        if name and f" {name} " in text:
            return slug, nums[0]
    return None


class Authenticator:
    """The 9 books, searchable. `records` is what load_books() returns (or a part of it)."""

    def __init__(self, records: list[dict]):
        self.records = records
        self.index = [{"ar": search_text(r["ar"]), "en": search_text(r["en"]),
                       "ur": search_text(r["ur"])} for r in records]
        # How many hadith have each word: a rare word tells more about which hadith it is.
        self.df: dict[str, dict[str, int]] = {}
        for f in ("ar", "en", "ur"):
            df: dict[str, int] = {}
            for ix in self.index:
                for w in set(ix[f].split()):
                    df[w] = df.get(w, 0) + 1
            self.df[f] = df
        self.ids = {r["id"]: i for i, r in enumerate(records)}
        self.by_ref: dict[tuple[str, str], list[int]] = {}
        for i, r in enumerate(records):
            self.by_ref.setdefault((r["book"], r["display"]), []).append(i)
        self._sound: dict | None = None

    @classmethod
    def load(cls, folder: Path = RAW) -> Authenticator:
        return cls(load_books(folder))

    def prepare(self, query: str) -> dict | None:
        """The query's word pairs, how much each counts, and its rarest words."""
        ws = words(query)[:MAX_WORDS]
        if not ws:
            return None
        fields = ("ar", "ur") if any(ARABIC_LETTER.search(w) for w in ws) else ("en",)
        # Pairs of words; a pair of two very common words ("if you", "عن ابي") does not count.
        pairs = [(a, b) for a, b in zip(ws, ws[1:], strict=False) if not (a in STOP and b in STOP)]
        grams = list(dict.fromkeys(pairs))
        if not grams:
            grams = [(w,) for w in dict.fromkeys([w for w in ws if w not in STOP] or ws)]
        keys = [" " + " ".join(g) + " " for g in grams]
        weights = {f: [max(weight(self.df[f].get(w, 0)) for w in g) for g in grams]
                   for f in fields}
        uniq = list(dict.fromkeys(w for w in ws if w not in STOP)) or list(dict.fromkeys(ws))
        # A hadith is only scored if it has one of the query's rarest words (that are in the
        # books at all): more of them for a longer query.
        k = max(ANCHORS, len(uniq) // 4)
        anchors = {}
        for f in fields:
            df = self.df[f]
            known = [w for w in uniq if df.get(w, 0) > 0]
            anchors[f] = [f" {w} " for w in sorted(known, key=lambda w: (df[w], uniq.index(w)))
                          [:k]]
        return {"fields": fields, "keys": keys, "weights": weights, "anchors": anchors}

    def score(self, prep: dict, i: int, anchored: bool = True) -> tuple[float, str, int, int]:
        """How much of the query is in hadith i: (share, language, weight found, weight)."""
        best, lang, hw_b, tw_b = 0.0, "", 0, 1
        keys = prep["keys"]
        for f in prep["fields"]:
            t = self.index[i][f]
            if not t or (anchored and not any(a in t for a in prep["anchors"][f])):
                continue
            got = [k in t for k in keys]
            if sum(got) < min(2, len(keys)):
                continue
            wf = prep["weights"][f]
            hw, tw = sum(w for w, g in zip(wf, got, strict=True) if g), sum(wf)
            if hw / tw > best:
                best, lang, hw_b, tw_b = hw / tw, f, hw, tw
        return best, lang, hw_b, tw_b

    def find(self, query: str, skip: set[int] | None = None, n: int = MAX_RESULTS,
             minimum: float = MIN_MATCH) -> list[tuple[float, int, str]]:
        """The hadith whose text holds the most of the query's word pairs: (score, index,
        language), best first. Arabic-script queries are compared with the Arabic and Urdu."""
        prep = self.prepare(query)
        if not prep:
            return []
        found = []
        for i in range(len(self.index)):
            if skip and i in skip:
                continue
            best, lang, hw, tw = self.score(prep, i)
            if best >= minimum:  # rounded to 4 places with whole numbers, as on the phone
                found.append((rounded(hw, tw), i, lang))
        found.sort(key=lambda x: (-x[0], x[1]))
        return found[:n]

    def sounds(self) -> dict:
        """Each hadith's sounds (the Arabic after the chain, and the Urdu) and how many hadith
        have each sound-four. Made the first time a query in Roman letters needs them."""
        if self._sound is None:
            text = {"ar": [sound(matn(r["ar"]) or r["ar"], "ar") for r in self.records],
                    "ur": [sound(r["ur"], "ur") for r in self.records]}
            df: dict[str, dict[str, int]] = {}
            for f, texts in text.items():
                c: dict[str, int] = {}
                for t in texts:
                    for g in grams(t):
                        c[g] = c.get(g, 0) + 1
                df[f] = c
            self._sound = {"text": text, "df": df}
        return self._sound

    def find_sound(self, query: str, n: int = MAX_RESULTS) -> list[tuple[float, int, str]] | None:
        """The hadith that sound like a query in Roman letters: (score, index, language), best
        first. None when the query has too few sounds to pick one hadith."""
        qs = {f: roman_sound(query, f) for f in ("ar", "ur")}
        if max(len(q) for q in qs.values()) < SOUND_MIN:
            return None
        snd = self.sounds()
        pool = []
        for fo, f in enumerate(("ar", "ur")):
            q = qs[f]
            if len(q) < SOUND_MIN:
                continue
            gs, df = grams(q), snd["df"][f]
            ws = [weight(df.get(g, 0)) for g in gs]
            tw = sum(ws)
            known = [g for g in gs if df.get(g, 0) > 0]
            anchors = sorted(known, key=lambda g: (df[g], gs.index(g)))[:ANCHORS]
            for i, t in enumerate(snd["text"][f]):
                if not t or not any(a in t for a in anchors):
                    continue
                hw = sum(w for g, w in zip(gs, ws, strict=True) if g in t)
                if hw * 100 >= tw * SOUND_SHARE:
                    pool.append((rounded(hw, tw), fo, i, f))
        pool.sort(key=lambda x: (-x[0], x[1], x[2]))
        best: dict[int, tuple] = {}
        for share, fo, i, f in pool[:SOUND_POOL]:
            q = qs[f]
            d = edits(q, snd["text"][f][i])
            if sound_ok(len(q), d):
                sc = rounded(len(q) - d, len(q))
                key = (-sc, -share, fo, i)
                if i not in best or key < best[i][0]:
                    best[i] = (key, sc, f)
        return [(sc, key[3], f) for key, sc, f in sorted(best.values())][:n]

    def same(self, i: int, j: int) -> bool:
        """Is hadith j the same as hadith i both ways? A longer hadith that only contains
        this one (with more words and its own chain) is not counted as the same."""
        prep = self.prepare(matn(self.records[j]["ar"]) or self.records[j]["en"])
        if not prep:
            return False
        _, _, hw, tw = self.score(prep, i, anchored=False)
        return hw > 0 and rounded(hw, tw) >= STRONG

    def result(self, i: int, score: float | None, lang: str) -> dict:
        r = self.records[i]
        return {"id": r["id"], "book": r["book"], "book_name": NAME[r["book"]],
                "number": r["number"], "display": r["display"], "chapter": r["chapter"],
                "section": r["section"], "in_book": r["in_book"],
                "match": score, "language": lang, "agreement": agreement(r),
                "chain": chain(r["ar"], r["en"]), "texts": {k: r[k] for k in ("ar", "en", "ur")}}

    def check(self, query: str) -> dict:
        """The authenticator's answer: the hadith found, its grades and score, the books that
        also have it. kind: 'reference', 'text', 'none' or 'short' (too few words)."""
        ref = parse_reference(query)
        if ref:
            hits = self.by_ref.get(ref, [])
            if hits:
                main = [self.result(i, None, "") for i in hits]
                also = self.also(hits)
                self.mark_same(hits[0], also)
                return {"query": query, "kind": "reference", "results": main, "also": also,
                        "final": final(main, also)}
            return {"query": query, "kind": "none", "reference": list(ref),
                    "results": [], "also": [], "final": None}
        if len({w for w in words(query) if w not in STOP}) < MIN_WORDS:
            return {"query": query, "kind": "short", "results": [], "also": [], "final": None}
        found, by = self.find(query), "words"
        if not found and not any(ARABIC_LETTER.search(w) for w in words(query)):
            found, by = self.find_sound(query), "sound"  # Arabic or Urdu in Roman letters?
            if found is None:
                return {"query": query, "kind": "short", "results": [], "also": [],
                        "final": None}
        if not found:
            return {"query": query, "kind": "none", "results": [], "also": [], "final": None}
        top = found[0]
        main = [self.result(top[1], top[0], top[2])]
        also = self.also([top[1]])
        seen = {(x["book"], x["display"]) for x in also} | {(main[0]["book"], main[0]["display"])}
        for s, i, lang in found[1:]:
            r = self.records[i]
            if s >= 0.5 and (r["book"], r["display"]) not in seen and len(also) < MAX_ALSO:
                seen.add((r["book"], r["display"]))
                also.append(self.result(i, s, lang))
        self.mark_same(top[1], also)
        return {"query": query, "kind": "text", "by": by, "results": main, "also": also,
                "final": final(main, also)}

    def mark_same(self, i: int, also: list[dict]) -> None:
        """Mark the copies that are the same hadith both ways: their grades count in the final
        score."""
        for x in also:
            x["same"] = bool(x["match"] is not None and x["match"] >= STRONG
                             and self.same(i, self.ids[x["id"]]))

    def also(self, hits: list[int]) -> list[dict]:
        """The same hadith in the other books: found by its words after the chain."""
        r = self.records[hits[0]]
        text = matn(r["ar"]) or r["en"]
        found = self.find(text, skip=set(hits), n=12, minimum=0.5)
        out, seen = [], set()
        for s, i, lang in found:
            rec = self.records[i]
            if rec["book"] == r["book"] and rec["display"] == r["display"]:
                continue
            key = (rec["book"], rec["display"])
            if key in seen:
                continue
            seen.add(key)
            out.append(self.result(i, s, lang))
        return out[:MAX_ALSO]


def rounded(hw: int, tw: int) -> float:
    """hw / tw rounded to 4 places with whole numbers only (the phone rounds the same way)."""
    return (hw * 20000 + tw) // (2 * tw) / 10000


def weight(df: int) -> int:
    """A word in few hadith counts more: 17 for a word in none, 9 in about 300, 3 in 30,000.
    Whole numbers, so the phone gets exactly the same scores."""
    return max(1, 18 - (df + 1).bit_length())


def matn(ar: str) -> str:
    """The words of a hadith after its chain (from where the Prophet is named)."""
    t = MARKS.sub("", ar)
    m = PROPHET.search(t)
    if not m:
        return ""
    t = t[m.start():]
    end = t.find(" رواه ")  # "narrated by al-Bukhari and Muslim" at the end of the forties
    return t[:end] if end > 40 else t


# ---------------------------------------------------------------- the phone's files
def write_bundle(records: list[dict], out: Path, sources: dict | None = None) -> dict:
    """app/data/books/: per book, the search text (one file per language, loaded when needed)
    and the hadith themselves in files of CHUNK, loaded for the hadith shown."""
    folder = out / OUT_DIR
    folder.mkdir(parents=True, exist_ok=True)
    books = []
    for slug, name, sahih, ways in BOOKS:
        recs = [r for r in records if r["book"] == slug]
        if not recs:
            continue
        meta = {"n": [r["number"] for r in recs], "d": [r["display"] for r in recs]}
        _dump(folder / f"{slug}-meta.json", meta)
        langs = []
        for lang in ("ar", "en", "ur"):
            if any(r[lang] for r in recs):
                _dump(folder / f"{slug}-{lang}.json", [search_text(r[lang]) for r in recs])
                langs.append(lang)
        _dump(folder / f"{slug}-snd.json",
              {"ar": [sound(matn(r["ar"]) or r["ar"], "ar") for r in recs],
               "ur": [sound(r["ur"], "ur") for r in recs]})
        chunks = 0
        for c in range(0, len(recs), CHUNK):
            part = [{**{k: r[k] for k in ("number", "display", "chapter", "section", "in_book",
                                          "grades", "ar", "en", "ur")},
                     "chain": chain(r["ar"], r["en"])} for r in recs[c:c + CHUNK]]
            _dump(folder / f"{slug}-c{c // CHUNK}.json", part)
            chunks += 1
        books.append({"slug": slug, "name": name, "sahih": sahih, "count": len(recs),
                      "langs": langs, "chunks": chunks, "chunk": CHUNK, "sound": True,
                      "names": [" ".join(words(w)) for w in ways]})
    index = {"version": 1, "source": sources or {}, "books": books,
             "count": sum(b["count"] for b in books), "stop": sorted(STOP),
             "settings": {"min_match": MIN_MATCH, "strong": STRONG, "anchors": ANCHORS,
                          "max_words": MAX_WORDS, "max_results": MAX_RESULTS,
                          "max_also": MAX_ALSO, "min_words": MIN_WORDS},
             "sound": {"letters": ROMAN_LETTERS, "pairs": ROMAN_PAIRS, "gram": SOUND_GRAM,
                       "min": SOUND_MIN, "edits": SOUND_EDITS, "exact": SOUND_EXACT,
                       "share": SOUND_SHARE, "pool": SOUND_POOL}}
    _dump(folder / "index.json", index)
    return index


def _dump(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8")


def sources(folder: Path = RAW) -> dict:
    files = sorted(folder.glob("*.min.json"))
    return {"name": "Hadith API (fawazahmed0/hadith-api), branch 1",
            "url": "https://github.com/fawazahmed0/hadith-api",
            "licence": "Public domain (the repo); the translations keep their own rights",
            "files": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()[:16] for p in files}}
