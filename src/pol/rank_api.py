"""The smallest possible Model D server: it only ranks questions, it holds no texts.

The phone app has all the texts offline; it sends the question here and gets back the three
best labels with their scores. Questions are not stored or logged.

    uvicorn pol.rank_api:app --host 0.0.0.0 --port 7860
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from pol.api import AskRequest, rank_json
from pol.models import load_model

MODEL_PATH = Path("ml/models/best.joblib")


def create_rank_app(model=None) -> FastAPI:
    state = {"model": model}

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if state["model"] is None:
            state["model"] = load_model(str(MODEL_PATH))
        state["model"].rank(["warm up"])  # loads BGE-M3 now, not on the first real question
        yield

    app = FastAPI(title="Purpose of Life ranker", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"],
                       allow_headers=["*"])

    @app.get("/health")
    def health():
        return {"status": "ok", "model": getattr(state["model"], "name", "unknown")}

    @app.post("/rank")
    def rank(req: AskRequest):
        return rank_json(state["model"], req.question.strip())

    return app


app = create_rank_app()
