"""The Purpose of Life web API and web page.

Run it with:  python scripts/serve.py      then open  http://127.0.0.1:8000

Endpoints
    GET  /              the web page (app/index.html); /fonts/... its fonts
    GET  /health        is the server up, and which model is loaded
    GET  /surahs        the surahs in the app: number, names, number of ayat
    GET  /surah/{n}     the ayat of surah n: Arabic, Urdu, English
    POST /ask           {"question": "..."} -> the answer, its confidence, the exact ayah
    POST /rank          {"question": "..."} -> only the top 3 labels and scores (for the phone)
    GET  /js, /data     the page's scripts and the offline data bundle (scripts/build_mobile.py)
    GET  /ayah/{id}/details   tafsir and hadith for one ayah, e.g. /ayah/Q1:7/details
    GET  /surah/{n}/details   for a question about a whole surah: its introduction and hadith
    POST /answer        {"question": "..."} -> the router's choice and each agent's best passages
    POST /summary       {"question": "...", "sources": [...]} -> a short answer by Gemini or
                        Claude, each sentence linked to the passages it rests on (needs
                        GEMINI_API_KEY or ANTHROPIC_API_KEY)
    GET  /study/{n}     the study course of surah n (lessons, tafsirs, hadith, questions)
    GET  /tafheem/...   Tafheem ul Quran footnotes, cut from the scanned book as images
    POST /transcribe    the sound of a recording (up to 30 s) -> what was said and its language,
                        by Whisper on this laptop (pol/listen.py), for the hadith checker

Questions are not stored or logged: people may ask about private matters. Only /summary
sends the question (with the passages) to Google or Anthropic, to write the short answer.
Recordings sent to /transcribe stay on this laptop, in memory, and are never saved.
"""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from pol import hadith as hadith_lib
from pol import tafheem as tafheem_lib
from pol import tafsir as tafsir_lib
from pol.agents import AgentLibrary, question_language
from pol.answering import (
    AyahText,
    SurahInfo,
    answer_question,
    load_surah_info,
    load_texts,
    min_confidence,
)
from pol.hadith import HadithStore, basis_label
from pol.listen import MAX_BYTES, TOO_LONG, Listener
from pol.models import load_model
from pol.questions import is_course, surah_of
from pol.tafheem import TafheemStore
from pol.tafsir import TafsirStore
from pol.writer import SourceRef, explain_error, refs_from_answer, write_summary, writer_status

MODEL_PATH = Path("ml/models/best.joblib")
APP = Path("app")
PAGE = APP / "index.html"
FONTS = Path("app/fonts")  # served locally so the page works without internet


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


class SummaryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    # The best passages the app shows, in order. Left out: the server finds them itself.
    sources: list[SourceRef] | None = Field(default=None, max_length=8)


def _ayah_json(a: AyahText | None) -> dict | None:
    if a is None:
        return None
    return {"id": a.id, "arabic": a.arabic, "urdu": a.urdu, "english": a.english}


def _surah_json(s: SurahInfo) -> dict:
    return {"number": s.number, "name": s.name, "arabic_name": s.arabic_name,
            "meaning": s.meaning, "ayat": s.ayat}


def ayah_details(ayah_id: str, surah: dict, tafsir: TafsirStore | None,
                 hadith: HadithStore | None, tafheem: TafheemStore | None) -> dict:
    """Tafsir tabs and hadith for one ayah. The API and the phone app's data use this."""
    hadiths = hadith.for_ayah(ayah_id) if hadith else []
    items = tafsir.for_ayah(ayah_id) if tafsir else []
    scans = tafheem.for_ayah(ayah_id) if tafheem else []
    # Order of the tabs: the short tafsirs, then Tafheem ul Quran, then the rest.
    items = ([t for t in items if t["kind"] == "short"] + scans
             + [t for t in items if t["kind"] != "short"])
    return {
        "ayah": ayah_id,
        "surah": surah,
        "tafsir": items,
        "hadith": [{**h, "why": basis_label(h["basis"], surah["name"])} for h in hadiths],
        "available": {"tafsir": tafsir is not None, "hadith": hadith is not None},
    }


def surah_details(number: int, surah: dict, tafsir: TafsirStore | None,
                  hadith: HadithStore | None, tafheem: TafheemStore | None) -> dict:
    """For a question about a whole surah: Maududi's introduction (if we have it), each full
    tafsir's opening passage, and the hadith about the surah."""
    items = (tafheem.for_surah(number) if tafheem else []) + (
        tafsir.for_surah(number) if tafsir else [])
    hadiths = hadith.for_surah(number) if hadith else []
    return {
        "surah_label": f"S{number}",
        "surah": surah,
        "tafsir": items,
        "hadith": [{**h, "why": basis_label(h["basis"], surah["name"])} for h in hadiths],
        "available": {"tafsir": tafsir is not None, "hadith": hadith is not None},
    }


def rank_json(model, question: str) -> dict:
    ranking = model.rank([question])[0]
    return {"top": [{"label": lab, "score": round(sc, 4)} for lab, sc in ranking[:3]],
            "model": getattr(model, "name", "unknown"),
            "min_confidence": min_confidence(model)}  # this model's own "not sure" line


def create_app(
    model=None,
    texts: dict[str, AyahText] | None = None,
    surahs: dict[int, SurahInfo] | None = None,
    tafsir: TafsirStore | None = None, hadith: HadithStore | None = None,
    tafheem: TafheemStore | None = None,
    agents: AgentLibrary | None = None, writer_client=None, listener: Listener | None = None,
) -> FastAPI:
    """Build the app. Tests pass a small model and texts; the real server loads them from disk."""
    state: dict = {"model": model, "texts": texts, "surahs": surahs, "tafsir": tafsir,
                   "hadith": hadith, "tafheem": tafheem, "writer_client": writer_client,
                   "listener": listener or Listener()}
    if agents is not None:
        state["agents"] = agents

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if state["model"] is None:  # the real server (tests bring their own model)
            if listener is None:
                state["listener"].load_in_background()  # Whisper, for the checker's microphone
            state["model"] = load_model(str(MODEL_PATH))
        if state["texts"] is None:
            state["texts"] = load_texts()
        if state["surahs"] is None:
            state["surahs"] = load_surah_info()
        # Tafsir and hadith are optional: without them the app still answers with the ayah.
        if state["tafsir"] is None and tafsir_lib.OUT.exists():
            state["tafsir"] = TafsirStore.load()
        if state["hadith"] is None and hadith_lib.OUT.exists():
            state["hadith"] = HadithStore.load()
        if state["tafheem"] is None and (tafheem_lib.OUT / "manifest.json").exists():
            state["tafheem"] = TafheemStore.load()
        # Warm-up: BGE-M3 loads on its first use (10-30 seconds). Doing it now means the first
        # real question in the demo is answered at once.
        state["model"].rank(["warm up"])
        yield

    app = FastAPI(title="Purpose of Life", version="0.1.0", lifespan=lifespan)
    # Lets the page also work when opened from another local address during development.
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"],
                       allow_headers=["*"])

    app.mount("/fonts", StaticFiles(directory=FONTS, check_dir=False), name="fonts")
    app.mount("/js", StaticFiles(directory=APP / "js", check_dir=False), name="js")
    app.mount("/data", StaticFiles(directory=APP / "data", check_dir=False), name="data")

    @app.get("/config.json")
    def config():
        return FileResponse(APP / "config.json")
    app.mount("/tafheem", StaticFiles(directory=tafheem_lib.OUT, check_dir=False), name="tafheem")

    @app.get("/")
    def page():
        return FileResponse(PAGE)

    @app.get("/health")
    def health():
        return {"status": "ok", "model": getattr(state["model"], "name", "unknown"),
                "writer": writer_status(), "listen": state["listener"].status()}

    @app.get("/surahs")
    def surahs():
        return {"surahs": [_surah_json(s) for s in sorted(state["surahs"].values(),
                                                          key=lambda s: s.number)]}

    @app.get("/surah/{number}")
    def surah(number: int):
        info = state["surahs"].get(number)
        if info is None:
            raise HTTPException(status_code=404, detail=f"Surah {number} is not in the app yet")
        prefix = f"Q{number}:"
        ayat = [a for a in state["texts"].values() if a.id.startswith(prefix)]
        ayat.sort(key=lambda a: int(a.id.split(":")[1]))
        return {**_surah_json(info), "ayat": [_ayah_json(a) for a in ayat]}

    @app.post("/ask")
    def ask(req: AskRequest):
        ans = answer_question(state["model"], req.question.strip(), state["texts"])
        n = surah_of(ans.label)
        info = state["surahs"].get(n) if n is not None else None
        return {
            "question": ans.question,
            "answer": ans.label,
            # "ayah": one ayah answers it; "surah": a question about the whole surah
            "kind": "ayah" if ans.ayah else ("surah" if ans.label.startswith("S") and info
                                              else "course" if is_course(ans.label)
                                              else "none"),
            "confidence": round(ans.confidence, 4),
            "top": [{"label": lab, "score": round(s, 4)} for lab, s in ans.top],
            "ayah": _ayah_json(ans.ayah),
            "surah": _surah_json(info) if info else None,
            "model": getattr(state["model"], "name", "unknown"),
        }

    @app.get("/ayah/{ayah_id}/details")
    def details(ayah_id: str):
        if ayah_id not in state["texts"]:
            raise HTTPException(status_code=404, detail=f"{ayah_id} is not in the app yet")
        surah = state["surahs"][int(ayah_id[1:].split(":")[0])]
        return ayah_details(ayah_id, _surah_json(surah), state["tafsir"], state["hadith"],
                            state["tafheem"])

    @app.get("/surah/{number}/details")
    def surah_detail(number: int):
        info = state["surahs"].get(number)
        if info is None:
            raise HTTPException(status_code=404, detail=f"Surah {number} is not in the app yet")
        return surah_details(number, _surah_json(info), state["tafsir"], state["hadith"],
                             state["tafheem"])

    @app.get("/study/{number}")
    def study(number: int):
        path = APP / "data" / "study.json"
        if not path.exists():
            raise HTTPException(status_code=503, detail="Run python scripts/build_mobile.py")
        course = json.loads(path.read_text(encoding="utf-8"))["surahs"].get(f"S{number}")
        if course is None:
            raise HTTPException(status_code=404, detail=f"Surah {number} is not in the app yet")
        return course

    def agents() -> AgentLibrary:
        if "agents" not in state:
            state["agents"] = (AgentLibrary.load(APP / "data")
                               if (APP / "data" / "agents.json").exists() else None)
        if state["agents"] is None:
            raise HTTPException(status_code=503,
                                detail="No agents data: run python scripts/build_mobile.py")
        return state["agents"]

    def agent_answer(q: str):
        top = state["model"].rank([q])[0][:3]
        return agents().answer(q, top, min_confidence(state["model"]), question_language(q))

    @app.post("/answer")
    def answer(req: AskRequest):
        """The agents (pol/agents.py), on the same data bundle the phone uses."""
        return agent_answer(req.question.strip()).model_dump()

    @app.post("/summary")
    def summary(req: SummaryRequest):
        """The writer agent (pol/writer.py): written from the passages, then checked."""
        status = writer_status()
        if not status["ready"]:
            raise HTTPException(status_code=503, detail=f"Short answers are off: {status['why']}")
        q = req.question.strip()
        refs = req.sources if req.sources is not None else refs_from_answer(agent_answer(q))
        if not refs:
            raise HTTPException(status_code=422, detail="No passages to write from")
        try:
            return write_summary(q, refs, agents(), client=state.get("writer_client")).model_dump()
        except ValueError as e:
            raise HTTPException(status_code=422, detail=str(e)) from e
        except Exception as e:  # the model could not be reached, the key is wrong, and so on
            raise HTTPException(status_code=502, detail=f"{status['provider']} did not answer: "
                                                        f"{explain_error(e)}") from e

    @app.post("/transcribe")
    async def transcribe(request: Request):
        """Speech -> text for the hadith checker (pol/listen.py). The sound is not saved."""
        lis = state["listener"]
        status = lis.status()
        if not status["ready"]:
            raise HTTPException(status_code=503, detail=f"Listening is off: {status['why']}")
        if int(request.headers.get("content-length") or 0) > MAX_BYTES:
            raise HTTPException(status_code=413, detail=TOO_LONG)
        audio = await request.body()
        try:
            return await run_in_threadpool(lis.transcribe, audio)
        except ValueError as e:
            raise HTTPException(status_code=422, detail=str(e)) from e
        except Exception as e:  # a sound Whisper cannot open, and so on
            raise HTTPException(status_code=500,
                                detail=f"Whisper could not read the sound: {e}") from e

    @app.post("/rank")
    def rank(req: AskRequest):
        """Only the model's best guesses (no texts): what the phone app asks Model D for."""
        return rank_json(state["model"], req.question.strip())

    return app


app = create_app()
