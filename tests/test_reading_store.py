import time
from types import SimpleNamespace

from lantern import explore, reading_store


def use_db(monkeypatch, tmp_path):
    monkeypatch.setenv("LANTERN_READ_DB", str(tmp_path / "readings.sqlite3"))


def test_round_trip_keeps_request_and_receipt(monkeypatch, tmp_path):
    use_db(monkeypatch, tmp_path)
    reading_store.save(
        "long-random-key",
        {"world": "holmes", "question": "What changed?", "other": "bible"},
        {"status": "ready", "idea": "A quiet clue.", "_store_key": "secret"},
    )

    row = reading_store.get("long-random-key")

    assert row["status"] == "ready"
    assert row["request"]["other"] == "bible"
    assert row["payload"] == {"status": "ready", "idea": "A quiet clue."}
    assert reading_store.public(row)["request"]["question"] == "What changed?"


def test_restart_marks_in_flight_work_instead_of_rerunning(monkeypatch, tmp_path):
    use_db(monkeypatch, tmp_path)
    reading_store.save(
        "interrupted-key",
        {"world": "holmes", "question": "Where is the clue?"},
        {"status": "reading", "world": "holmes", "question": "Where is the clue?"},
    )

    assert reading_store.mark_interrupted() == 1
    row = reading_store.get("interrupted-key")

    assert row["status"] == "interrupted"
    assert "saved" in row["payload"]["message"].lower()
    assert row["request"]["question"] == "Where is the clue?"


def test_old_rows_are_not_returned(monkeypatch, tmp_path):
    use_db(monkeypatch, tmp_path)
    reading_store.save(
        "old-key",
        {"world": "holmes", "question": "Old?"},
        {"status": "ready", "idea": "Old."},
        created_at=time.time() - reading_store.RETENTION_SECONDS - 1,
    )

    assert reading_store.get("old-key") is None


def test_client_key_makes_start_idempotent_and_sequential_keys_survive(
    monkeypatch, tmp_path
):
    use_db(monkeypatch, tmp_path)
    monkeypatch.setattr(explore, "jobs", {})
    monkeypatch.setattr(explore, "starts", explore.deque())
    monkeypatch.setattr(explore, "LIMIT", 10)
    monkeypatch.setattr(
        explore.threading,
        "Thread",
        lambda target, args, daemon: SimpleNamespace(start=lambda: None),
    )
    first = explore.Request(
        world="holmes",
        question="What changed?",
        read_key="a" * 32,
    )
    second = explore.Request(
        world="plato",
        question="What changed?",
        read_key="b" * 32,
    )

    one = explore.start(first)
    same = explore.start(first)
    explore.jobs[one["id"]]["status"] = "ready"
    two = explore.start(second)

    assert one["id"] == same["id"] == "a" * 32
    assert two["id"] == "b" * 32
    assert set(explore.jobs) == {"a" * 32, "b" * 32}
