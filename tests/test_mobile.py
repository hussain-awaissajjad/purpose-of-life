import json
import shutil
import subprocess
from pathlib import Path

import pytest

from pol.answering import AyahText, SurahInfo
from pol.mobile import build_bundle, export_model_a
from pol.models import TfidfModel
from pol.tafsir import TafsirStore

CORE = Path(__file__).parents[1] / "app" / "js" / "pol-core.js"
TRAIN = [("Sirat-e-Mustaqeem kya hai?", "Q1:6"), ("What is the straight path?", "Q1:6"),
         ("سیدھا راستہ کیا ہے؟", "Q1:6"), ("Who is the Lord of the worlds?", "Q1:2"),
         ("رب العالمین کون ہے؟", "Q1:2"), ("Rab kaun hai", "Q1:2"),
         ("How do I pray Eid?", "Not in library"), ("Zakat kitni hai?", "Not in library")]
ASK = ["sidha rasta", "Lord of all", "اللہ کون ہے؟", "", "Eid ki namaz!!", "ٱلصِّرَٰطَ"]

NODE = r"""
const fs = require('fs'); const core = require(process.argv[2]);
const m = new core.ModelA(JSON.parse(fs.readFileSync(process.argv[3], 'utf8')));
const qs = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'));
console.log(JSON.stringify(qs.map(q => ({norm: core.normalize(q), top: m.rank(q)}))));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
def test_javascript_model_a_gives_the_same_answers_as_python(tmp_path):
    from pol.textnorm import normalize
    model = TfidfModel()
    model.fit([q for q, _ in TRAIN], [a for _, a in TRAIN])
    (tmp_path / "m.json").write_text(json.dumps(export_model_a(model)), encoding="utf-8")
    (tmp_path / "q.json").write_text(json.dumps(ASK, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "run.js").write_text(NODE, encoding="utf-8")
    out = subprocess.run(["node", str(tmp_path / "run.js"), str(CORE), str(tmp_path / "m.json"),
                          str(tmp_path / "q.json")], capture_output=True, text=True, check=True)
    js = json.loads(out.stdout)
    for q, r in zip(ASK, js, strict=True):
        assert r["norm"] == normalize(q)
        py = dict(model.rank([q])[0])
        assert r["top"][0]["label"] == model.rank([q])[0][0][0]
        for item in r["top"]:
            assert abs(item["score"] - py[item["label"]]) < 1e-5


def test_bundle_has_every_ayah_and_stores_shared_passages_once(tmp_path):
    texts = {f"Q1:{i}": AyahText(f"Q1:{i}", f"ar{i}", f"ur{i}", f"en{i}") for i in range(1, 8)}
    surahs = {1: SurahInfo(1, "Al-Fatihah", "الفاتحة", "The Opener", 7)}
    tafsir = TafsirStore({"editions": [
        {"slug": "x", "name": "X", "scholar": "S", "language": "en", "kind": "full",
         "entries": [{"covers": [f"Q1:{i}" for i in range(1, 8)], "text": "whole surah"}]}]})
    model = TfidfModel()
    model.fit([q for q, _ in TRAIN], [a for _, a in TRAIN])
    b = build_bundle(tmp_path, model=model, texts=texts, surahs=surahs, tafsir=tafsir,
                     n_questions=len(TRAIN))
    assert b["ayat"] == 7 and b["passages"] == 1
    d = json.loads((tmp_path / "details.json").read_text(encoding="utf-8"))
    assert d["passages"] == {"x|Q1:1": "whole surah"}
    assert all(d["ayat"][f"Q1:{i}"]["tafsir"][0]["t"] == "x|Q1:1" for i in range(1, 8))
    # A question about the whole surah points at the same stored passage (no second copy)
    assert d["surahs"]["S1"]["tafsir"][0]["t"] == "x|Q1:1"
    pack = json.loads((tmp_path / "pack.json").read_text(encoding="utf-8"))
    assert [a["id"] for a in pack["surahs"][0]["ayat"]] == [f"Q1:{i}" for i in range(1, 8)]
    assert set(b["files"]) == {"pack.json", "details.json", "model_a.json", "agents.json",
                               "study.json", "related.json"}


def test_phone_model_learns_its_own_not_sure_line():
    from pol.mobile import train_model_a
    from pol.questions import TRAIN_FILES
    model, n = train_model_a(TRAIN_FILES)
    assert n > 700 and 0.0 <= model.min_confidence <= 0.6
    assert export_model_a(model)["min_confidence"] == model.min_confidence


def test_study_course_lists_lessons_tafsirs_hadith_and_questions():
    from pol.study import build_study
    pack = {"surahs": [{"number": 1, "name": "Al-Fatihah", "arabic_name": "الفاتحة",
                        "meaning": "The Opener", "ayat": [{"id": f"Q1:{i}"} for i in range(1, 8)]}]}
    tab = {"slug": "x", "name": "X", "scholar": "S", "language": "en"}
    per_ayah = {f"Q1:{i}": {"tafsir": [tab], "hadith": [
        {"id": "muslim:878", "level": "ayah", "why": "It quotes this ayah"},
        {"id": "bukhari:756", "level": "surah", "why": "It is about Surah Al-Fatihah"}]}
        for i in range(1, 8)}
    per_surah = {"S1": {"tafsir": [{**tab, "slug": "y", "name": "Y"}], "hadith": [
        {"id": "bukhari:756", "level": "surah", "why": "It is about Surah Al-Fatihah"}]}}
    notes = {"intro": {"target": "S1"}, "fn2": {"target": "Q1:2"}, "fn3": {"target": "Q1:2"},
             "fn10": {"target": "Q1:7"}, "fn9": {"target": "Q1:7"}}
    agents = {"topics": [{"label": "Q1:3"}, {"label": "S1"}],
              "bank": [["Why Rahim?", 0, "en"], ["رحیم کیوں؟", 0, "ur"], ["Names?", 1, "en"]]}
    s = build_study(pack, per_ayah, per_surah, notes, agents)
    c = s["surahs"]["S1"]
    assert [x["id"] for x in c["lessons"]] == ["S1"] + [f"Q1:{i}" for i in range(1, 8)]
    assert c["lessons"][0]["tafheem"] == ["intro"] and c["lessons"][2]["tafheem"] == ["fn2", "fn3"]
    assert c["lessons"][7]["tafheem"] == ["fn9", "fn10"]  # in book order, not text order
    assert c["lessons"][3]["questions"] == [0] and c["lessons"][0]["questions"] == [1]
    assert [t["slug"] for t in c["tafsirs"]] == ["y", "x"]
    assert {h["id"]: h["targets"] for h in c["hadith"]} == {
        "bukhari:756": ["S1"], "muslim:878": [f"Q1:{i}" for i in range(1, 8)]}
    assert s["topics"][0]["q"] == {"en": "Why Rahim?", "ur": "رحیم کیوں؟"}
    assert c["counts"] == {"lessons": 8, "tafsirs": 2, "hadith": 2, "questions": 2}


def test_app_has_a_separate_page_for_each_part():
    # Home, Ask (the chat), Study, Read and Library each have a tab and a page of their own.
    app = Path(__file__).parents[1] / "app"
    html = (app / "index.html").read_text(encoding="utf-8")
    js = (app / "js" / "pol-app.js").read_text(encoding="utf-8")
    for page in ["home", "ask", "study", "read", "library"]:
        assert f'href="#/{page}" data-page="{page}"' in html
        assert f"render{page.title()}" in js
    assert 'id="view"' in html and 'id="result"' not in html
    # The chat lives in memory only: questions are never written to storage.
    chat = js[js.index("const CHAT = []"):js.index("function renderAsk")]
    assert "localStorage" not in chat and "fetch(" not in chat
