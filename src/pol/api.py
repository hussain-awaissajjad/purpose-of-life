"""The Purpose of Life web API and web page.

Run it with:  python scripts/serve.py      then open  http://127.0.0.1:8000

Endpoints
    GET  /              the web page (app/index.html)
    GET  /health        is the server up, and which model is loaded
    GET  /surah/1       the 7 ayat of Al-Fatihah: Arabic, Urdu, English
    POST /ask           {"question": "..."} -> the answer, its confidence, the exact ayah

Questions are not stored or logged: people may ask about private matters.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from pol.answering import AyahText, answer_question, load_surah_texts
from pol.models import load_model

MODEL_PATH = Path("ml/models/best.joblib")
PAGE = Path("app/index.html")


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


def _ayah_json(a: AyahText | None) -> dict | None:
    if a is None:
        return None
    return {"id": a.id, "arabic": a.arabic, "urdu": a.urdu, "english": a.english}


def create_app(model=None, texts: dict[str, AyahText] | None = None) -> FastAPI:
    """Build the app. Tests pass a small model and texts; the real server loads them from disk."""
    state: dict = {"model": model, "texts": texts}

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if state["model"] is None:
            state["model"] = load_model(str(MODEL_PATH))
        if state["texts"] is None:
            state["texts"] = load_surah_texts(1)
        # Warm-up: BGE-M3 loads on its first use (10-30 seconds). Doing it now means the first
        # real question in the demo is answered at once.
        state["model"].rank(["warm up"])
        yield

    app = FastAPI(title="Purpose of Life", version="0.1.0", lifespan=lifespan)
    # Lets the page also work when opened from another local address during development.
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"],
                       allow_headers=["*"])

    @app.get("/")
    def page():
        return FileResponse(PAGE)

    @app.get("/health")
    def health():
        return {"status": "ok", "model": getattr(state["model"], "name", "unknown")}

    @app.get("/surah/1")
    def surah():
        texts = state["texts"]
        ordered = sorted(texts.values(), key=lambda a: int(a.id.split(":")[1]))
        return {"surah": 1, "name": "Al-Fatihah", "ayat": [_ayah_json(a) for a in ordered]}

    @app.post("/ask")
    def ask(req: AskRequest):
        ans = answer_question(state["model"], req.question.strip(), state["texts"])
        return {
            "question": ans.question,
            "answer": ans.label,
            "confidence": round(ans.confidence, 4),
            "top": [{"label": lab, "score": round(s, 4)} for lab, s in ans.top],
            "ayah": _ayah_json(ans.ayah),
            "model": getattr(state["model"], "name", "unknown"),
        }

    return app


app = create_app()
