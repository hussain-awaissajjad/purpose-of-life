"""The namaz agent's library: what in this app is about Al-Fatihah in namaz (the ritual prayer).

Asked for by Hussain: Al-A'raf 7:204 ("when the Qur'an is recited, listen to it and be silent")
is about Al-Fatihah in namaz, so the app gathers that in one place: the namaz agent in answers
and a Namaz view in the study course.

Look it up, never memorise. Nothing here is written: the build only marks what is already in
the library, by counting words that are about namaz in the text itself:
- tafsir sections: words like نماز, رکعت, مقتدی, الصلاة, المأموم, salah, rak'ah, "in the prayer";
- hadith: those words in at least two of the hadith's languages (Arabic, English, Urdu), so a
  hadith that only happened during a prayer is not counted;
- related ayat: marked "namaz" in the Topic column of data/quran/related-ayat.csv, or quoted by a
  tafsir in a section that is about namaz.
"Prayer" alone is not counted (it is also used for dua), nor "Imam" before a scholar's name
(Imam Ahmad), nor the salawat (صلى الله عليه وسلم, عليه الصلاة والسلام).
"""

from __future__ import annotations

import re

from pol.related import MARKS

_SCHOLARS_EN = ("ahmad|malik|ash-shafi|shafi|abu|al-bukhari|bukhari|muslim|at-tirmidhi|"
                "tirmidhi|an-nawawi|nawawi|ibn|ar-razi|razi|al-hakim|hakim|al-qurtubi|qurtubi")
_SCHOLARS_UR = "احمد|مالک|شافعی|ابو|بخاری|مسلم|ترمذی|ابن|رازی|حاکم|نووی|اعظم|قرطبی|زہری|بیہقی"
_SCHOLARS_AR = "أحمد|مالك|الشافعي|أبو|أبي|البخاري|مسلم|الترمذي|النووي|ابن|الرازي|الحاكم|القرطبي"

STRONG = {
    "en": re.compile(
        r"(?<![a-z])(?:salah|salat|rak[`'’]?a+[`'’]?a*h?t?s?|congregation|"
        r"imam(?! (?:" + _SCHOLARS_EN + r"))|"
        r"(?:in|of|during|throughout|after|before) (?:the|his|her|every|each|their|our|your|a) "
        r"prayers?|"
        r"(?:obligatory|congregational|night|fajr|maghrib|isha|zuhr|dhuhr|asr|silent|loud|"
        r"audible) prayers?|prayer (?:is|was) (?:invalid|incomplete|deficient|void)|"
        r"prostrat\w*|bowing|takbir)(?![a-z])", re.I),
    "ur": re.compile(r"نماز|رکعت|رکعات|مقتدی|باجماعت|سجدہ|سجدے|رکوع|تکبیر|"
                     r"امام(?! (?:" + _SCHOLARS_UR + r"))"),
    "ar": re.compile(r"صلاة|الصلوات|ركعة|ركعات|ركعتين|"
                     r"المأموم|الجهرية|السرية|تكبيرة|الركوع|السجود|"
                     r"الإمام(?! (?:" + _SCHOLARS_AR + r"))"),
}
SALAWAT = re.compile(r"(?:عليهم?|عليهما) الصلاة والسلام|الصلاة والسلام")  # not about namaz
CAPITAL = re.compile(r"(?<![A-Za-z])Prayers?(?![a-z])")  # Ibn Kathir writes the namaz "Prayer"

# A question about namaz, in English, Roman Urdu, Urdu or Arabic. The phone uses the same
# pattern (app/js/pol-agents.js): the question is lowercased and its vowel marks removed first.
# "A prayer" and "pray for ..." are left out: they are dua ("why pray for guidance?").
QUESTION = re.compile(
    r"(?<![a-z])(?:namaa?z|nimaa?z|namaz[a-z]*|salaa?h|salaa?t|rak[`'’]?a+[`'’]?a*h?t?s?|imam|"
    r"jamaa?t|jamaah|jama'at|congregation|sajdah?|sajood|sujood|ruku|muqtadi|takbee?r|"
    r"pray(?! for)|praying|prays|(?<!a )prayers?(?! for)|behind the imam)"
    r"(?![a-z])|نماز|رکعت|امام|مقتدی|جماعت|سجد|رکوع|تکبیر|صلاة|صلاه|الصلوات|ركعة|"
    r"ركعات|الإمام|الامام|المأموم|جماعة|السجود|الركوع")

MIN_SECTION = 2  # namaz words a section needs to be in the namaz agent's library
MIN_STUDY = 3  # and to be shown in the course's Namaz view (and to make a related ayah "namaz")
MIN_HADITH_LANGS = 2


def strength(text: str, lang: str) -> int:
    """How many words about namaz the text has."""
    if lang == "en":
        return len(STRONG["en"].findall(text)) + len(CAPITAL.findall(text))
    plain = SALAWAT.sub("", MARKS.sub("", text))
    return len(STRONG.get(lang, STRONG["ur"]).findall(plain))


def is_namaz_question(question: str) -> bool:
    return QUESTION.search(MARKS.sub("", question.lower())) is not None


def build_namaz(agents: dict, texts: dict[str, str], hadith: dict[str, dict],
                related: dict | None) -> dict:
    """agents.json's "namaz" part; also marks namaz related ayat (topics) in related.json."""
    sections, study = [], {}
    for key, m in agents["passages"].items():
        if key.startswith("tafheem|"):  # Maududi's notes: searched by the Tafheem agent
            continue
        for i, (a, b) in enumerate(m["sections_py"]):
            s = strength(texts[key][a:b], m["language"])
            if s >= MIN_SECTION:
                sections.append([key, i, s])
            if s >= MIN_STUDY:
                study[(key, i)] = s
    ids = []
    for hid, h in hadith.items():
        per = [strength(t, lang) for lang, t in (h.get("texts") or {}).items() if t]
        if sum(1 for n in per if n) >= MIN_HADITH_LANGS:
            ids.append([hid, sum(per)])
    links = []
    for x in (related or {}).get("links", []):
        topics = set(x.get("topics", []))
        for p in x["proofs"]:
            spans = agents["passages"].get(p["passage"], {}).get("sections_py", [])
            if any(a <= p["start"] < b and (p["passage"], i) in study
                   for i, (a, b) in enumerate(spans)):
                topics.add("namaz")
        x["topics"] = sorted(topics)
        if "namaz" in topics:
            links.append([x["target"], x["ref"]])
    return {"version": 1, "sections": sections, "study": [[k, i, s] for (k, i), s in study.items()],
            "hadith": ids, "related": links}
