"""Small durable store for long-running Lantern readings.

The model work stays in the process that started it. SQLite keeps the request
and its final receipt available after a tab closes or the web process restarts.
"""

from __future__ import annotations

import json
import os
import sqlite3
import time
from pathlib import Path
from typing import Any

RETENTION_SECONDS = 30 * 24 * 60 * 60
_DEFAULT_PATH = Path(__file__).resolve().parents[2] / "_data" / "readings.sqlite3"


def path() -> Path:
    raw = os.getenv("LANTERN_READ_DB")
    if raw:
        return Path(raw).expanduser()
    volume = os.getenv("RAILWAY_VOLUME_MOUNT_PATH")
    if volume:
        return Path(volume) / "lantern-readings.sqlite3"
    return _DEFAULT_PATH


def _connect() -> sqlite3.Connection:
    target = path()
    target.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(target, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout=30000")
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS readings (
            key TEXT PRIMARY KEY,
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL,
            status TEXT NOT NULL,
            request_json TEXT NOT NULL,
            payload_json TEXT NOT NULL
        )
        """
    )
    connection.commit()
    return connection


def _clean_payload(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in payload.items()
        if key not in {"created", "_store_key", "_created_at", "request"}
    }


def save(
    key: str,
    request: dict[str, Any],
    payload: dict[str, Any],
    *,
    created_at: float | None = None,
) -> None:
    """Upsert a job snapshot without ever storing the client key in a response."""
    now = time.time()
    connection = _connect()
    try:
        connection.execute(
            "DELETE FROM readings WHERE created_at < ?",
            (now - RETENTION_SECONDS,),
        )
        current = connection.execute(
            "SELECT created_at FROM readings WHERE key = ?", (key,)
        ).fetchone()
        created = float(current["created_at"]) if current else (created_at or now)
        connection.execute(
            """
            INSERT INTO readings
                (key, created_at, updated_at, status, request_json, payload_json)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET
                updated_at=excluded.updated_at,
                status=excluded.status,
                request_json=excluded.request_json,
                payload_json=excluded.payload_json
            """,
            (
                key,
                created,
                now,
                str(payload.get("status", "reading")),
                json.dumps(request, ensure_ascii=False, sort_keys=True),
                json.dumps(_clean_payload(payload), ensure_ascii=False),
            ),
        )
        connection.commit()
    finally:
        connection.close()


def _row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "key": row["key"],
        "created_at": float(row["created_at"]),
        "updated_at": float(row["updated_at"]),
        "status": row["status"],
        "request": json.loads(row["request_json"]),
        "payload": json.loads(row["payload_json"]),
    }


def get(key: str) -> dict[str, Any] | None:
    connection = _connect()
    try:
        row = connection.execute(
            "SELECT * FROM readings WHERE key = ?", (key,)
        ).fetchone()
        if row is None:
            return None
        record = _row(row)
        if time.time() - record["created_at"] > RETENTION_SECONDS:
            connection.execute("DELETE FROM readings WHERE key = ?", (key,))
            connection.commit()
            return None
        return record
    finally:
        connection.close()


def mark_interrupted() -> int:
    """Make abandoned in-flight work explicit after a process restart."""
    connection = _connect()
    try:
        connection.execute(
            "DELETE FROM readings WHERE created_at < ?",
            (time.time() - RETENTION_SECONDS,),
        )
        rows = connection.execute(
            "SELECT key, payload_json FROM readings WHERE status = 'reading'"
        ).fetchall()
        now = time.time()
        for row in rows:
            payload = json.loads(row["payload_json"])
            payload.update(
                status="interrupted",
                message=(
                    "This reading stopped when Lantern restarted. "
                    "Your question is saved. Start it again when you are ready."
                ),
            )
            connection.execute(
                """
                UPDATE readings
                SET updated_at=?, status='interrupted', payload_json=?
                WHERE key=?
                """,
                (now, json.dumps(payload, ensure_ascii=False), row["key"]),
            )
        connection.commit()
        return len(rows)
    finally:
        connection.close()


def public(record: dict[str, Any]) -> dict[str, Any]:
    """Turn a durable row into the same shape used by the old in-memory API."""
    result = dict(record["payload"])
    result["request"] = record["request"]
    return result
