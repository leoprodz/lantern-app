"""The cabinet web server. FastAPI, one page, async jobs.

The wait is designed: the deterministic receipt lands before the model reads,
and the page shows real wonder cards while Savant works. No fake progress.
"""
from __future__ import annotations

import threading
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from . import corpus as store
from .answer import ask
from .questions import Question, build_menu, classify, from_text, mine, summary
from .sources import resolve
from .tribunal import Tribunal

PAGE = Path(__file__).resolve().parents[2] / "web" / "index.html"

app = FastAPI(title="Lantern")

_COURTS: dict[str, Tribunal] = {}
_WONDERS: dict[str, list[str]] = {}
_JOBS: dict[str, dict] = {}

DEMO_WORLDS = ("The Bible", "The Federalist Papers")


def ensure_demo_worlds() -> None:
    """A fresh container has an empty store. Fill it once, never fail to boot."""
    if store.list_ids():
        return
    for ref in DEMO_WORLDS:
        try:
            store.save(resolve(ref))
        except Exception as error:  # network down, Gutenberg throttled
            print(f"shelf bootstrap failed for {ref!r}: {error}")


@app.on_event("startup")
def _startup() -> None:
    ensure_demo_worlds()


def court(corpus_id: str) -> Tribunal:
    if corpus_id not in _COURTS:
        _COURTS[corpus_id] = Tribunal(store.load(corpus_id))
    return _COURTS[corpus_id]


def wonders(corpus_id: str, limit: int = 6) -> list[str]:
    """Real one-liners precomputed from the corpus. Never invented."""
    if corpus_id in _WONDERS:
        return _WONDERS[corpus_id]
    engine = court(corpus_id)
    cards: list[str] = []
    for candidate in mine(engine, limit=20):
        try:
            computation = engine.run(candidate["family"], **candidate["params"])
        except ValueError:
            continue
        cards.append(summary(computation))
        if len(cards) == limit:
            break
    _WONDERS[corpus_id] = cards
    return cards


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return PAGE.read_text(encoding="utf-8")


@app.get("/api/shelf")
def shelf() -> list[dict]:
    rows = []
    for corpus_id in store.list_ids():
        engine = court(corpus_id)
        rows.append(
            {
                "id": engine.corpus.id,
                "title": engine.corpus.title,
                "units": len(engine.corpus.units),
                "tokens": engine.corpus.token_estimate,
            }
        )
    return rows


class GatherRequest(BaseModel):
    ref: str


@app.post("/api/shelf/add")
def add_world(request: GatherRequest) -> dict:
    """Gather a world by title or local path. Resolve, then store, then show."""
    try:
        corpus = resolve(request.ref)
    except (ValueError, RuntimeError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    store.save(corpus)
    _COURTS.pop(corpus.id, None)
    _WONDERS.pop(corpus.id, None)
    return {
        "id": corpus.id,
        "title": corpus.title,
        "units": len(corpus.units),
        "tokens": corpus.token_estimate,
        "sha256": corpus.sha256,
    }


@app.post("/api/menu")
def menu(payload: dict) -> list[dict]:
    corpus_id = payload.get("corpus")
    if not corpus_id:
        raise HTTPException(status_code=400, detail="corpus is required")
    deck = build_menu(court(corpus_id), n=int(payload.get("n", 8)))
    return [question.__dict__ for question in deck]


class AskRequest(BaseModel):
    corpus: str
    family: str | None = None
    params: dict | None = None
    text: str | None = None


def _run(job_id: str, engine: Tribunal, question: Question) -> None:
    _JOBS[job_id]["status"] = "reading"
    try:
        finding = ask(engine, question)
        _JOBS[job_id].update(status=finding.verdict, finding=finding.to_dict())
    except Exception as error:  # surfaced to the page, never swallowed
        _JOBS[job_id].update(status="failed", error=str(error)[:300])


@app.post("/api/ask")
def start_ask(request: AskRequest) -> dict:
    engine = court(request.corpus)
    intent = None
    if request.family and request.params is not None:
        question = Question(
            id="custom",
            family=request.family,
            text=request.text or "",
            params=request.params,
        )
    elif request.text:
        intent = classify(engine, request.text)
        question = from_text(engine, request.text, intent=intent)
    else:
        raise HTTPException(status_code=400, detail="need family+params or text")

    receipt = None
    if question.family != "open":
        receipt = engine.run(question.family, **question.params).to_dict()

    job_id = uuid.uuid4().hex[:12]
    _JOBS[job_id] = {
        "status": "prefanned",
        "question": question.__dict__,
        "intent": intent,
        "receipt": receipt,
        "finding": None,
        "wonders": wonders(request.corpus),
    }
    threading.Thread(target=_run, args=(job_id, engine, question), daemon=True).start()
    return _JOBS[job_id] | {"job_id": job_id}


@app.get("/api/job/{job_id}")
def job(job_id: str) -> dict:
    if job_id not in _JOBS:
        raise HTTPException(status_code=404, detail="unknown job")
    return _JOBS[job_id] | {"job_id": job_id}
