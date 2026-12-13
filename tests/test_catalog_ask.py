import json
from types import SimpleNamespace

import pytest

from lantern import explore, llm


def test_every_catalog_world_accepts_single_ask(monkeypatch):
    monkeypatch.setattr(explore, "jobs", {})
    monkeypatch.setattr(explore, "starts", explore.deque())
    monkeypatch.setattr(explore, "LIMIT", len(explore.CATALOG))
    monkeypatch.setattr(
        explore.threading,
        "Thread",
        lambda target, args, daemon: SimpleNamespace(start=lambda: None),
    )
    monkeypatch.setattr(explore, "choose", lambda req, book, routes: ([], "unrelated"))
    for world in explore.CATALOG:
        request = explore.Request(world=world, question="What changes?")
        key = explore.start(request)["id"]
        assert explore.result(key)["world"] == world
        job = explore.jobs.pop(key)
        if world not in {"holmes", "darwin", "federalist", "bible"}:
            explore.suggestions(request, job)
            assert job["snap"] == "unrelated"
            assert job["detours"] == [] and job["detour"] is None


@pytest.mark.parametrize("scoped", [True, False])
def test_paragraph_ask_sends_complete_selection_and_checks_citations(
    monkeypatch, scoped
):
    book = explore.edition("plato")
    sections = [book.sections[-1], book.sections[0]] if scoped else None
    units = [u for u in book.units if not sections or u.section in sections]
    request = explore.Request(
        world=book.id, question="What changes?", sections=sections
    )
    prompts = []
    citation = units[-1]

    def chat(model, messages, **kwargs):
        prompts.append(messages[-1]["content"])
        data = {
            "prose": "A reading.",
            "citations": [{"unit_id": citation.id, "quote": citation.text}],
        }
        return llm.Reply(json.dumps(data), llm.Usage(100, 1, 101, 0.1), model)

    monkeypatch.setattr(llm, "chat", chat)
    job = {}
    explore.read(request, job)
    expected = "\n".join(f"[{u.id}] {u.text}" for u in units)
    assert len(prompts) == 1 and expected in prompts[0]
    assert job["status"] == "ready"
    source = job["sources"][0]
    assert source["world"] == book.id and source["unit_id"] == citation.id
    assert source["label"] == explore.passage(book.id, citation.id)["label"]
    if scoped:
        citation = next(u for u in book.units if u.section not in sections)
        assert f"[{citation.id}]" not in prompts[0]
        rejected = {}
        explore.read(request, rejected)
        assert rejected["status"] == "unsupported" and "sources" not in rejected


def test_invalid_single_ask_never_starts_work(monkeypatch):
    monkeypatch.setattr(explore, "LIMIT", 0)
    title = explore.CATALOG["plato"]["sections"][0]
    for fields in [
        {"sections": []},
        {"sections": [title, "unknown"]},
        {"sections": [title, title]},
        {"other_sections": [title]},
        {"early": True},
    ]:
        with pytest.raises(explore.HTTPException) as error:
            explore.start(explore.Request(world="plato", question="Why?", **fields))
        assert error.value.status_code == 422


def test_single_snap_respects_selected_work_without_published_stories(monkeypatch):
    calls = []

    def decide(question, choices, **kw):
        key = next(iter(choices))
        calls.append(key)
        return {key: {"choice": "discovery" if key == "theme" else "0"}}, None

    monkeypatch.setattr(llm, "decide", decide)
    request = explore.Request(
        world="plato", sections=["Apology"], question="¿Cómo llegamos a saber algo?"
    )
    job = {}
    explore.suggestions(request, job)
    assert calls == ["theme", "detour"]
    assert job["snap"] == "selected"
    card = job["detours"][0]
    original = explore.passage("plato", card["unit_id"])
    assert original["section"] == "Apology" and card["quote"] in original["text"]
