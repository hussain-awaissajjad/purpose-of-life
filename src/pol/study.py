"""Study courses: everything the app has about a surah, arranged as lessons.

"I want to study Surah Al-Fatihah" (or the Qur'an, tafsir, hadith) is answered with a course,
not one ayah: an introduction lesson, then one lesson per ayah. Each lesson points at what the
library already holds: the ayah, Maududi's typed note, every tafsir tab, the proved hadith, and
the questions the tafsirs answer about it (the tafsir training questions, each anchored to the
section that answers it, in the reader's language). The course only points; every text it
shows is the stored text, so nothing here is written by AI.
"""

from __future__ import annotations


def build_study(pack: dict, per_ayah: dict, per_surah: dict, tafheem_notes: dict,
                agents: dict) -> dict:
    """pack.json's surahs, details.json's ayat/surahs, the typed Tafheem notes, agents.json."""
    # One question per language for every tafsir topic (the first one written in it).
    topics = []
    for t in agents["topics"]:
        topics.append({"label": t.get("label", ""), "q": {}})
    for text, topic, *rest in agents["bank"]:
        lang = rest[0] if rest else "en"
        topics[topic]["q"].setdefault(lang, text)

    by_target: dict[str, list[int]] = {}
    for i, t in enumerate(topics):
        by_target.setdefault(t["label"], []).append(i)
    notes_for: dict[str, list[str]] = {}
    for part, n in tafheem_notes.items():
        notes_for.setdefault(n["target"], []).append(part)

    surahs = {}
    for s in pack["surahs"]:
        label = f"S{s['number']}"
        targets = [label] + [a["id"] for a in s["ayat"]]
        lessons = []
        for target in targets:
            lessons.append({
                "id": target,
                "title": "Introduction to the surah" if target == label
                else f"Ayah {target.split(':')[1]}",
                "target": target,
                "tafheem": sorted(notes_for.get(target, []), key=lambda p: (len(p), p)),
                "questions": by_target.get(target, []),
            })
        tafsirs, seen = [], set()
        for target in targets:
            d = per_surah.get(target) if target == label else per_ayah.get(target)
            for t in (d or {}).get("tafsir", []):
                if t["slug"] not in seen:
                    seen.add(t["slug"])
                    tafsirs.append({k: t[k] for k in ("slug", "name", "scholar", "language")})
        hadith: dict[str, dict] = {}
        for target in targets:
            d = per_surah.get(target) if target == label else per_ayah.get(target)
            for h in (d or {}).get("hadith", []):
                own = h["level"] == "surah" and target == label or h["level"] == "ayah"
                if not own:
                    continue  # surah-level hadith are listed once, under the introduction
                e = hadith.setdefault(h["id"], {"id": h["id"], "targets": [], "why": h["why"]})
                e["targets"].append(target)
        surahs[label] = {
            "number": s["number"], "name": s["name"], "arabic_name": s["arabic_name"],
            "meaning": s["meaning"], "ayat": len(s["ayat"]), "lessons": lessons,
            "tafsirs": tafsirs, "hadith": list(hadith.values()),
            "counts": {"lessons": len(lessons), "tafsirs": len(tafsirs),
                       "hadith": len(hadith),
                       "questions": sum(len(x["questions"]) for x in lessons)},
        }
    return {"version": 1, "surahs": surahs, "topics": topics}
