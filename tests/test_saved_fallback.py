"""Offline tests: live reads off, cap, billing failure, and the saved-read label."""

from types import SimpleNamespace

import pytest

from lantern import explore, saved

REQUEST = dict(world="holmes", other="federalist", question="Why a ruse?")


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setenv("LANTERN_READ_DB", str(tmp_path / "r.sqlite3"))
    monkeypatch.delenv("LANTERN_LIVE_READS", raising=False)
    monkeypatch.setattr(explore, "jobs", {})
    monkeypatch.setattr(explore, "starts", explore.deque())
    monkeypatch.setattr(explore, "LIMIT", 12)
    monkeypatch.setattr(explore, "billing_tripped", False)
    started = []
    monkeypatch.setattr(
        explore.threading,
        "Thread",
        lambda target, args, daemon: SimpleNamespace(
            start=lambda: started.append(target)
        ),
    )
    return started


def refused(status):
    with pytest.raises(explore.HTTPException) as error:
        explore.start(explore.Request(**REQUEST))
    assert error.value.status_code == status
    return error.value.detail


def test_label_text_is_plain_and_states_date_and_tokens():
    item = {"tokens": 878137, "worlds": ["holmes", "federalist"]}
    assert saved.label(item) == (
        "Saved read · Savant read these books on December 12, 2026 · 878,137 tokens"
    )
    assert "June 3, 2026" in saved.label(dict(item, date="2026-06-03"))


def test_flag_off_never_starts_model_work(monkeypatch, isolated):
    monkeypatch.setenv("LANTERN_LIVE_READS", "0")
    detail = refused(503)
    assert isolated == [] and not explore.starts and not explore.jobs
    assert detail["live"] is False and detail["reason"] == "off"
    assert detail["exact"] is True
    assert detail["reads"][0]["worlds"] == ["holmes", "federalist"]
    assert detail["reads"][0]["label"].startswith("Saved read · Savant read")
    assert "paused" in detail["message"]


def test_cap_reached_shows_saved_reads_not_a_dead_end(monkeypatch, isolated):
    monkeypatch.setattr(explore, "LIMIT", 0)
    detail = refused(429)
    assert isolated == []
    assert detail["reason"] == "capacity" and detail["reads"]


def test_pair_without_saved_read_is_not_faked(monkeypatch):
    monkeypatch.setenv("LANTERN_LIVE_READS", "0")
    detail = saved.payload("off", explore.discoveries()["items"], "darwin", "echo")
    assert detail["exact"] is False
    assert "no saved read for these two books" in detail["message"].lower()
    assert all(
        "darwin" not in r["worlds"] or "echo" not in r["worlds"]
        for r in detail["reads"]
    )
    detail = saved.payload("off", [], "darwin", "echo")
    assert detail["reads"] == [] and detail["exact"] is False


@pytest.mark.parametrize(
    "text,expected",
    [
        ("holmes: request failed after 1 tries: HTTP 402: payment required", True),
        ("request failed: HTTP 401: Invalid API key", True),
        ("HTTP 429: quota exceeded", True),
        ("no SubQ key. Set SUBQ_API_KEY in the environment", True),
        ("request failed: timed out", False),
    ],
)
def test_billing_failures_are_recognised(text, expected):
    assert saved.is_billing_failure(RuntimeError(text)) is expected


def test_upstream_billing_failure_pauses_and_blocks_next_read(monkeypatch, isolated):
    def boom(*a, **k):
        raise RuntimeError("subq-savant-1.4: request failed after 1 tries: HTTP 402: no credit")

    from lantern import overlap

    monkeypatch.setattr(overlap, "discover", boom)
    job = {}
    explore._read(explore.Request(**REQUEST), job)
    assert job["status"] == "paused" and job["reason"] == "billing"
    assert job["reads"] and job["live"] is False
    assert explore.billing_tripped is True
    refused(503)
    assert isolated == []


def test_other_failures_stay_ordinary_failures(monkeypatch):
    from lantern import overlap

    monkeypatch.setattr(
        overlap, "discover", lambda *a: (_ for _ in ()).throw(RuntimeError("timed out"))
    )
    job = {}
    explore._read(explore.Request(**REQUEST), job)
    assert job["status"] == "failed" and explore.billing_tripped is False


def test_question_and_books_survive_in_the_stored_request():
    # A stored read for the same key is returned even while live reads are off.
    explore.start(explore.Request(**REQUEST, read_key="k" * 40))
    import os

    os.environ["LANTERN_LIVE_READS"] = "0"
    try:
        again = explore.start(explore.Request(**REQUEST, read_key="k" * 40))
    finally:
        del os.environ["LANTERN_LIVE_READS"]
    assert again["request"]["question"] == REQUEST["question"]
    assert again["request"]["other"] == "federalist"
