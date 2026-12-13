"""Live-read switch and honest saved-read fallback.

When live reading is off, full, or the model account refuses us, the app never
calls the model. It shows reads that were already made and says so plainly.
"""

import os
import re
from datetime import date

OFF_VALUES = {"0", "false", "off", "no"}
# The discovery shelf was published on this day. An item may carry its own "date".
SAVED_ON = "2026-12-12"
BILLING_WORDS = re.compile(
    r"HTTP (401|402|403|429)\b|quota|billing|insufficient|credit|payment"
    r"|unauthori[sz]ed|invalid api key|no SubQ key|SUBQ_API_KEY",
    re.I,
)
REASONS = {
    "off": "Live reads are paused right now.",
    "capacity": "Live reads are full right now.",
    "billing": "Live reads are paused right now.",
}


def live_enabled() -> bool:
    return os.getenv("LANTERN_LIVE_READS", "1").strip().lower() not in OFF_VALUES


def is_billing_failure(error: BaseException) -> bool:
    return bool(BILLING_WORDS.search(str(error)))


def label(item: dict) -> str:
    when = date.fromisoformat(item.get("date") or SAVED_ON)
    day = f"{when:%B} {when.day}, {when.year}"
    return (
        f"Saved read · Savant read these books on {day}"
        f" · {int(item.get('tokens') or 0):,} tokens"
    )


def closest(items: list[dict], world: str, other: str | None, limit: int = 3):
    """Return (exact, reads). Exact means the same two books; otherwise related ones."""
    want = {world, other} - {None}

    def rank(item):
        have = set(item.get("worlds") or [])
        return (have != want, -len(have & want))

    ordered = sorted(items, key=rank)
    exact = bool(ordered) and set(ordered[0].get("worlds") or []) == want
    if exact:
        ordered = [i for i in ordered if set(i.get("worlds") or []) == want]
    else:
        ordered = [i for i in ordered if set(i.get("worlds") or []) & want] or ordered
    reads = [
        {
            "id": i["id"],
            "worlds": i.get("worlds"),
            "question": i.get("question", ""),
            "idea": i.get("idea", ""),
            "discovery": {"challenge": i.get("challenge"), "next": i.get("next")},
            "sources": i.get("sources", []),
            "tokens": i.get("tokens", 0),
            "label": label(i),
        }
        for i in ordered[:limit]
    ]
    return exact, reads


def payload(reason: str, items: list[dict], world: str, other: str | None) -> dict:
    exact, reads = closest(items, world, other)
    if exact:
        tail = "Here is a saved read for these two books."
    else:
        tail = (
            "There is no saved read for these two books yet. "
            "Here are saved reads for other books."
        )
    return {
        "live": False,
        "reason": reason,
        "message": f"{REASONS[reason]} Your question is safe. {tail}",
        "exact": exact,
        "reads": reads,
    }
