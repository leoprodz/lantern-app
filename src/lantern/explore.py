"""Public reader. Only allow-listed editions leave the host. One worker per deployment."""

import json
import os
import re
import secrets
import threading
import time
from collections import deque
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from . import catalog, detours, ideas, operations, reading_store, saved, shelf, worktable
from .answer import ask
from .detours import choose
from .questions import Question

ROOT = (
    Path.cwd() / "web"
    if (Path.cwd() / "web/index.html").is_file()
    else Path(__file__).resolve().parents[2] / "web"
)


@asynccontextmanager
async def lifespan(app):
    reading_store.mark_interrupted()
    yield


app = FastAPI(
    title="Lantern", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan
)
FEATURED = ("holmes", "darwin", "federalist", "bible")
CATALOG = catalog.index()
WORLDS = tuple(CATALOG)
LIMIT = int(os.getenv("LANTERN_DAILY_READS", "12"))
billing_tripped = False
jobs = {}
starts = deque()
lock = threading.Lock()


def _request_data(request: "Request") -> dict:
    data = request.model_dump() if hasattr(request, "model_dump") else request.dict()
    data.pop("read_key", None)
    return data


def _persist_job(job: dict) -> None:
    key = job.get("_store_key")
    if key:
        reading_store.save(
            key,
            job.get("request", {}),
            job,
            created_at=job.get("_created_at"),
        )


def _public_job(job: dict) -> dict:
    return {
        key: value
        for key, value in job.items()
        if key not in {"created", "_created_at", "_store_key"}
    }


@lru_cache(maxsize=4)
def edition(world):
    if world not in WORLDS:
        raise HTTPException(404, "Unknown edition")
    return catalog.load(CATALOG[world])


@lru_cache(maxsize=4)
def positions(world):
    return {u.id: i for i, u in enumerate(edition(world).units)}


def library():
    return json.loads((ROOT / "data" / "readings.json").read_text())


@app.get("/", response_class=HTMLResponse)
def first_screen():
    return shelf_page()


@app.get("/home", response_class=HTMLResponse)
def home():
    """The earlier home, kept reachable."""
    return (ROOT / "index.html").read_text()


@app.get("/shelf", response_class=HTMLResponse)
def shelf_page():
    parts = {name: (ROOT / name).read_text() for name in ("shelf.html", "shelf.css", "shelf.js")}
    return parts["shelf.html"].replace("/* SHELF_STYLES */", parts["shelf.css"]).replace(
        "/* SHELF_SCRIPT */", parts["shelf.js"]
    )


@app.get("/api/shelf")
def shelf_cards():
    titles = {k: v["title"] for k, v in CATALOG.items()}
    authors = {k: v.get("author") for k, v in CATALOG.items()}
    return shelf.build(
        ROOT, titles, ROOT.parent / "results" / "reach.json", authors
    ) | {"live": saved.live_enabled()}


@app.get("/trail", response_class=HTMLResponse)
def trail():
    """Keep the story prototype isolated from the main reader."""

    def join_files(*names):
        return "\n".join((ROOT / name).read_text() for name in names)

    return (
        join_files("trail.html")
        .replace("/* TRAIL_STYLES */", join_files("picker.css", "trail.css"))
        .replace(
            "/* TRAIL_SCRIPTS */",
            join_files(
                "picker.js",
                "trail-scenes.js",
                "trail-art.js",
                "trail-make.js",
                "trail.js",
            ),
        )
    )


@app.get("/app.js")
def javascript():
    return FileResponse(ROOT / "app.js", media_type="text/javascript")


@app.get("/art/{index}.jpg")
def art(index: int):
    if not 0 <= index <= 8:
        raise HTTPException(404)
    return FileResponse(ROOT / "art" / f"{index}.jpg")


@app.get("/assets/{name}")
def asset(name: str):
    if name not in {"picker.js", "picker.css", "wait.js", "wait.css"}:
        raise HTTPException(404)
    return FileResponse(ROOT / name)


@app.get("/api/worlds")
def worlds():
    return list(CATALOG.values())


@app.get("/api/ideas/{left}/{right}")
def question_ideas(left: str, right: str, a: str = "", b: str = ""):
    _, questions = ideas.build(ROOT, CATALOG, left, right, a, b)
    return {"questions": questions}


@app.post("/api/ideas/{left}/{right}/pick")
def pick_idea(left: str, right: str, a: str = "", b: str = ""):
    sides, questions = ideas.build(ROOT, CATALOG, left, right, a, b)
    return {"pick": ideas.pick(sides, questions, CATALOG), "questions": questions}


@app.get("/api/discoveries")
def discoveries():
    path = ROOT / "data" / "discoveries.json"
    return json.loads(path.read_text()) if path.exists() else {"items": []}


def paused(reason, world, other):
    return saved.payload(reason, discoveries().get("items", []), world, other)


@app.get("/api/library")
def get_library():
    return library()


@app.get("/api/passage/{world}/{uid}")
def passage(world: str, uid: str):
    i = positions(world).get(uid)
    if i is None:
        raise HTTPException(404, "Unknown source")
    units = edition(world).units
    u = units[i]
    return dict(
        id=uid,
        label=u.label,
        section=u.section,
        text=u.text,
        before=units[i - 1].text if i and units[i - 1].section == u.section else "",
        after=units[i + 1].text
        if i + 1 < len(units) and units[i + 1].section == u.section
        else "",
    )


class Request(BaseModel):
    world: str
    question: str = Field(min_length=3, max_length=480)
    early: bool = False
    other: str | None = None
    other_sections: list[str] | None = Field(default=None, max_length=66)
    sections: list[str] | None = Field(default=None, max_length=66)
    read_key: str | None = Field(default=None, min_length=32, max_length=128)


def suggestions(request, job):
    if request.other:
        try:
            cards, state = detours.paired(
                request, edition(request.world), edition(request.other)
            )
            job.update(snap=state, detours=cards)
        except Exception:
            job.update(snap="unavailable")
        return
    edition_key = "early" if request.early else request.world
    routes = library().get(edition_key, {}).get("routes", [])
    cards, state = choose(request, edition(request.world), routes)
    if cards:
        job["detour"] = dict(cards[0], a=cards[0]["unit_id"])
    job.update(detours=cards, snap=state)


def read(request, job):
    started = time.monotonic()
    try:
        _read(request, job)
    finally:
        _persist_job(job)
        print(
            json.dumps(
                dict(
                    event="lantern_read",
                    paired=bool(request.other),
                    status=job.get("status"),
                    seconds=round(time.monotonic() - started, 1),
                    snap=job.get("snap"),
                    tokens=job.get("tokens", 0),
                    results=len(job.get("items", [])),
                )
            ),
            flush=True,
        )


def _read(request, job):
    try:
        from dataclasses import replace
        from types import SimpleNamespace

        book = edition(request.world)
        if request.other:
            from .overlap import discover

            def subset(w, titles):
                if titles is None:
                    return w
                return replace(
                    w, units=tuple(u for u in w.units if u.section in titles)
                )

            result = discover(
                subset(book, request.sections),
                subset(edition(request.other), request.other_sections),
                request.question,
            )
            job.update(
                result
                or dict(
                    status="unsupported",
                    message="No complete three-passage reading survived the source checks. Explore a saved crossing or try a narrower selection.",
                )
            )
            return
        if request.early or request.sections:
            included = set(book.sections[:2] if request.early else request.sections)
            book = replace(
                book, units=tuple(u for u in book.units if u.section in included)
            )
        q = Question("reader", "open", request.question, {"text": request.question})
        finding = ask(
            SimpleNamespace(corpus=book), q, timeout=550, retries=0, retry_empty=False
        )
        if finding.verdict == "rejected":
            job.update(
                status="unsupported",
                message="No reading with intact quotations. Try a narrower question.",
            )
            return
        job.update(
            status="ready",
            idea=finding.prose,
            discovery=getattr(finding, "discovery", None),
            sources=[
                dict(
                    c,
                    world=book.id,
                    label=edition(book.id)
                    .units[positions(book.id)[c["unit_id"]]]
                    .label,
                )
                for c in finding.citations
            ],
            tokens=finding.usage.prompt_tokens,
        )
    except Exception as error:
        if saved.is_billing_failure(error):
            global billing_tripped
            billing_tripped = True
            job.update(
                status="paused",
                **paused("billing", request.world, request.other),
            )
            return
        job.update(
            status="failed",
            message="The reading could not finish. Saved explorations are still available.",
        )


@app.post("/api/read")
def start(request: Request):
    if (
        request.world not in WORLDS
        or (request.early and request.world != "holmes")
        or len(request.question.strip()) < 3
    ):
        raise HTTPException(422, "Choose an available collection and a question.")
    if request.other is not None and (
        request.other not in WORLDS or request.world == request.other or request.early
    ):
        raise HTTPException(422, "Choose two compatible editions.")
    if request.other_sections is not None and (
        not request.other
        or not request.other_sections
        or len(set(request.other_sections)) != len(request.other_sections)
        or not set(request.other_sections).issubset(CATALOG[request.other]["sections"])
    ):
        raise HTTPException(422, "Choose available works in the second edition.")
    if request.sections is not None:
        if (
            request.early
            or not request.sections
            or len(set(request.sections)) != len(request.sections)
            or not set(request.sections).issubset(CATALOG[request.world]["sections"])
        ):
            raise HTTPException(422, "Choose available works in one edition.")
    if (
        request.other
        and not request.sections
        and not request.other_sections
        and sum(CATALOG[k]["tokens"] for k in (request.world, request.other))
        > 4_000_000
    ):
        raise HTTPException(
            422,
            "These complete collections may exceed the context window. Select a work on either side.",
        )
    request_data = _request_data(request)
    if request.read_key and not re.fullmatch(
        r"[A-Za-z0-9_-]{32,128}", request.read_key
    ):
        raise HTTPException(422, "The reading key must be a random URL-safe value.")
    now = time.monotonic()
    with lock:
        key = request.read_key or secrets.token_urlsafe(32)
        existing = reading_store.get(key)
        if existing:
            if existing["request"] != request_data:
                raise HTTPException(409, "This reading key belongs to another request.")
            return reading_store.public(existing) | {"id": key}
        while starts and now - starts[0] >= 86400:
            starts.popleft()
        for old_key in list(jobs):
            if (
                now - jobs[old_key]["created"] > 3600
                and jobs[old_key].get("status") != "reading"
            ):
                jobs.pop(old_key)
        if not saved.live_enabled() or billing_tripped:
            raise HTTPException(
                503,
                paused(
                    "billing" if billing_tripped else "off",
                    request.world,
                    request.other,
                ),
            )
        if len(starts) >= LIMIT or any(j["status"] == "reading" for j in jobs.values()):
            raise HTTPException(
                429, paused("capacity", request.world, request.other)
            )
        job = dict(
            created=now,
            _created_at=time.time(),
            _store_key=key,
            status="reading",
            snap="pending",
            world=request.world,
            question=request.question,
            request=request_data,
            detours=[],
            detour=None,
        )
        reading_store.save(key, request_data, job, created_at=job["_created_at"])
        jobs[key] = job
        starts.append(now)
    for fn in (read, suggestions):
        threading.Thread(target=fn, args=(request, job), daemon=True).start()
    return {"id": key}


@app.get("/api/reading/{key}")
def result(key: str):
    job = jobs.get(key)
    if job and (
        job["status"] == "reading" or time.monotonic() - job["created"] <= 3600
    ):
        return _public_job(job)
    record = reading_store.get(key)
    if not record:
        raise HTTPException(404, "Reading expired")
    return reading_store.public(record)


# ---- Worktable: bring your own material -------------------------------------------------
worktable_busy = False


class WorktableRequest(BaseModel):
    text: str = Field(max_length=worktable.MAX_CHARS * 2)
    works: list[str] = Field(min_length=2, max_length=2)
    operation: str | None = Field(default=None, max_length=40)


def worktable_ops_example():
    """Saved reads of the example under some operations: {"operations": {key: result}}, or None."""
    path = ROOT / "data" / "worktable-ops-example.json"
    return json.loads(path.read_text()) if path.exists() else None


def _saved_for(operation):
    """The saved result for one operation, if there is one. None means saved example only."""
    data = worktable_ops_example() or {}
    return (data.get("operations") or {}).get(operation) if operation else worktable_example()


def worktable_example():
    path = ROOT / "data" / "worktable-example.json"
    return json.loads(path.read_text()) if path.exists() else None


@app.get("/worktable", response_class=HTMLResponse)
def worktable_page():
    parts = {
        name: (ROOT / name).read_text()
        for name in ("worktable.html", "shelf.css", "worktable.css", "worktable.js")
    }
    return (
        parts["worktable.html"]
        .replace("/* SHELF_STYLES */", parts["shelf.css"] + "\n" + parts["worktable.css"])
        .replace("/* WORKTABLE_SCRIPT */", parts["worktable.js"])
    )


@app.get("/api/worktable/example")
def worktable_example_route():
    return worktable_example() or {}


@app.get("/api/worktable/operations")
def worktable_operations_route():
    data = worktable_ops_example() or {}
    return {
        "operations": operations.listing(),
        "live": saved.live_enabled() and not billing_tripped,
        "saved": data.get("operations") or {},
        "note": data.get("note", ""),
    }


@app.get("/api/worktable/surprise")
def worktable_surprise(seed: str = ""):
    seed = seed[:64]
    if not seed:
        seed = secrets.token_hex(4)
    return {"seed": seed, "works": worktable.surprise(seed, CATALOG)}


@app.post("/api/worktable")
def worktable_run(request: WorktableRequest):
    global worktable_busy
    if len(set(request.works)) != len(request.works) or not set(request.works) <= set(WORLDS):
        raise HTTPException(422, "Pick two different works from the shelf.")
    try:
        text = worktable.check_input(request.text)
    except worktable.WorktableError as error:
        raise HTTPException(422, str(error))
    operation = None
    if request.operation:
        try:
            operation = operations.get(request.operation).key
        except operations.UnknownOperation as error:
            raise HTTPException(422, str(error))
    if not saved.live_enabled() or billing_tripped:
        example = _saved_for(operation)
        if operation and example:
            message = "Live reads are paused right now. Here is the saved example read under this operation."
        elif operation:
            message = "Live reads are paused right now. Saved example only: there is no saved read for this operation."
        else:
            message = "Live reads are paused right now. Here is the saved example."
        raise HTTPException(503, dict(live=False, message=message, operation=operation, example=example))
    tokens = {k: CATALOG[k]["tokens"] for k in request.works}
    if len(text) // worktable.CHARS_PER_TOKEN + sum(tokens.values()) > worktable.CONTEXT_LIMIT_TOKENS:
        raise HTTPException(422, "These works and your text may exceed the context window. Pick a shorter work.")
    now = time.monotonic()
    with lock:
        while starts and now - starts[0] >= 86400:
            starts.popleft()
        if len(starts) >= LIMIT or worktable_busy or any(j["status"] == "reading" for j in jobs.values()):
            raise HTTPException(
                429,
                dict(live=False, message="Live reads are full right now. Here is the saved example.", example=_saved_for(operation)),
            )
        worktable_busy = True
        starts.append(now)
    try:
        try:
            works = [edition(k) for k in request.works]
        except (FileNotFoundError, ValueError):
            raise HTTPException(503, dict(live=False, message="The texts of these works are not installed on this server.", example=_saved_for(operation)))
        try:
            return worktable.run(text, works, operation=operation)
        except worktable.WorktableError as error:
            raise HTTPException(422, str(error))
        except Exception as error:
            if saved.is_billing_failure(error):
                globals()["billing_tripped"] = True
                raise HTTPException(
                    503,
                    dict(live=False, message="Live reads are paused right now. Here is the saved example.", example=_saved_for(operation)),
                )
            raise HTTPException(502, "The reading could not finish. Your text was not stored.")
    finally:
        worktable_busy = False
