import pytest

from lantern import corpus as store
from lantern import server
from lantern.models import Corpus, Unit


def tiny(corpus_id: str) -> Corpus:
    return Corpus(
        id=corpus_id,
        title=corpus_id,
        source="memory",
        license="public-domain",
        unit_kind="paragraph",
        units=(Unit(id=f"{corpus_id}:p0", label="p", section="body", text="x"),),
    )


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("LANTERN_HOME", str(tmp_path / ".lantern"))


def test_bootstrap_fills_an_empty_store_once(monkeypatch):
    calls = []

    def fake_resolve(ref):
        calls.append(ref)
        return tiny(ref.lower().replace(" ", "-"))

    monkeypatch.setattr(server, "resolve", fake_resolve)
    server.ensure_demo_worlds()
    assert len(store.list_ids()) == 2
    server.ensure_demo_worlds()  # store is not empty: no-op
    assert len(calls) == 2


def test_bootstrap_never_blocks_boot(monkeypatch, capsys):
    def broken(ref):
        raise RuntimeError("gutenberg down")

    monkeypatch.setattr(server, "resolve", broken)
    server.ensure_demo_worlds()  # must not raise
    assert store.list_ids() == []
    assert "bootstrap failed" in capsys.readouterr().out


def test_add_world_resolves_then_stores(monkeypatch):
    monkeypatch.setattr(server, "resolve", lambda ref: tiny("gathered"))
    row = server.add_world(server.GatherRequest(ref="The Gathered"))
    assert row["id"] == "gathered"
    assert store.list_ids() == ["gathered"]


def test_add_world_reports_a_bad_source(monkeypatch):
    from fastapi import HTTPException

    def broken(ref):
        raise ValueError("unknown source")

    monkeypatch.setattr(server, "resolve", broken)
    with pytest.raises(HTTPException) as error:
        server.add_world(server.GatherRequest(ref="nope"))
    assert error.value.status_code == 422


def test_start_ask_records_the_snap_intent(monkeypatch):
    from lantern.answer import Finding

    store.save(tiny("bible"))
    monkeypatch.setattr(
        server,
        "classify",
        lambda court, text: {"family": "open", "language": "es", "terms": ["jesus"], "cost": 0.0},
    )
    monkeypatch.setattr(
        server,
        "ask",
        lambda court, question: Finding(question, "", (), None, "rejected", ("no citation survived",)),
    )
    monkeypatch.setattr(server, "wonders", lambda corpus_id: [])
    job = server.start_ask(server.AskRequest(corpus="bible", text="¿Cómo vería Jesús la tecnología?"))
    assert job["intent"]["family"] == "open"
    assert job["intent"]["language"] == "es"
    assert job["question"]["family"] == "open"
    assert job["receipt"] is None  # open questions have no deterministic receipt
