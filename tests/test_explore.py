import pytest
from fastapi import HTTPException

from lantern import answer, explore, llm
from lantern.models import Corpus, Unit
from lantern.tribunal import Tribunal


def test_private_paths_and_legacy_api_are_unavailable():
    paths = {r.path for r in explore.app.routes}
    assert not paths.intersection({"/api/shelf/add", "/api/ask", "/api/menu"})
    for key in ["local-docs", "../secret", "https://example.org"]:
        with pytest.raises(HTTPException):
            explore.edition(key)


def test_cap_prevents_model_work(monkeypatch):
    monkeypatch.setattr(explore, "LIMIT", 0)
    with pytest.raises(HTTPException) as error:
        explore.start(explore.Request(world="holmes", question="A question"))
    assert error.value.status_code == 429


def test_verified_numbers_use_computation_and_rejected_text_is_hidden(monkeypatch):
    c = Corpus(
        "x",
        "X",
        "memory",
        "test",
        "sentence",
        (Unit("x:1", "First", "I", "Word word."),),
    )
    t = Tribunal(c)

    def run(quote):
        import json

        data = {
            "prose": "It occurs 39 times.",
            "citations": [dict(unit_id="x:1", quote=quote)],
        }
        monkeypatch.setattr(
            llm,
            "chat",
            lambda *a, **k: llm.Reply(json.dumps(data), llm.Usage(1, 1, 2, 1), "fake"),
        )
        return answer.ask(t, answer.probe("presence", term="word"))

    f = run("Word word.")
    assert "39" not in f.prose and "2 times" in f.prose
    assert run("Invented").prose == ""


def test_saved_routes_resolve_to_correct_editions():
    for key, d in explore.library().items():
        base = "holmes" if key == "early" else key
        if key not in ("bridge", "echo", "silence", "marks"):
            assert explore.edition(base).sha256 == d["version"]
        for r in d["routes"]:
            for tag in "abc":
                u = explore.passage(r.get(tag + "World", base), r[tag])
                assert u["text"].strip()
                if key == "early":
                    assert u["section"] in d["sections"]


def test_snap_detour_never_changes_question(monkeypatch):
    q = explore.Request(
        world="holmes", question="How does a mind choose what to forget?"
    )
    monkeypatch.setattr(
        llm, "decide", lambda *a, **k: ({"detour": {"choice": "0"}}, None)
    )
    job = {}
    explore.suggestions(q, job)
    assert job["snap"] == "selected" and job["detour"]["a"]
    assert q.question == "How does a mind choose what to forget?"


def test_unavailable_selection_never_calls_models():
    for selection in [[], ["private"], ["The Memoirs", "fake"]]:
        with pytest.raises(HTTPException) as error:
            explore.start(
                explore.Request(world="holmes", question="When?", sections=selection)
            )
        assert error.value.status_code == 422


def test_gather_limits_reader_to_selected_book(monkeypatch):
    from types import SimpleNamespace

    def reader(court, q, **kwargs):
        assert list(court.corpus.sections) == ["The Memoirs"]
        return SimpleNamespace(
            verdict="partial",
            prose="Reading",
            citations=[],
            usage=llm.Usage(20, 1, 21, 0.1),
        )

    monkeypatch.setattr(explore, "ask", reader)
    job = {}
    explore.read(
        explore.Request(world="holmes", question="Who?", sections=["The Memoirs"]), job
    )
    assert job["status"] == "ready"


def test_edited_discovery_uses_sources_in_context():
    marks = explore.library()["marks"]
    assert marks["tokens"] == 3304595
    story = marks["routes"][0]

    def scene(k):
        return explore.passage(story[k + "World"], story[k])

    assert "ringstraked" in scene("a")["text"]
    assert "W. Hunter told my father" in scene("b")["text"]
    assert "stronger" in scene("c")["text"] and "feeble" in scene("c")["after"]
