"""The shelf: every saved discovery in one list, ready for the first screen.

Reads files that already exist and never writes or completes any text. A field
that is missing from the source record is simply left out of the card.
Reach data (how hard a search engine would find the pairing) is merged in when
results/reach.json exists; a missing or unreadable file changes nothing.
"""

import json
import math
import unicodedata
from itertools import combinations
from pathlib import Path

from . import saved

# Field labels for works that the Dec 13 files do not label themselves.
# They match the labels used by scripts/mine_any.py.
FIELDS = {
    "holmes": "detective fiction",
    "federalist": "political theory",
    "bible": "scripture (Judaism and Christianity)",
    "darwin": "natural science (biology)",
}
DATA_FILES = ("discoveries-dec13.json", "discoveries.json")
REACH_FILE = Path("results/reach.json")
HIDDEN_FILE = "shelf-hidden.json"  # web/data/shelf-hidden.json: a JSON list of ids to hide
# Catalogue "authors" that name a tradition or a text rather than a person.
NOT_AUTHORS = {"multiple authors", "islamic scripture"}


_EN = frozenset("the of and to a in is that it but not are as with for was be by on this his her their its or an".split())
_ES = frozenset("el la los las de del que y en un una por con para se su al lo como pero es son esto eso entre".split())
TEXT_FIELDS = ("question", "idea", "challenge", "next")


def is_english(text: str) -> bool:
    """Cheap language check: False when Spanish function words clearly outnumber English ones."""
    words = "".join(c if c.isalpha() else " " for c in text.casefold()).split()
    es = sum(w in _ES for w in words)
    en = sum(w in _EN for w in words)
    return not (es >= 2 and es > en) and "\u00bf" not in text and "\u00a1" not in text


def english_fallback(item: dict) -> bool:
    """If an edited idea, challenge or next is not English, restore all three from item['raw'].

    Deterministic: uses only the model's original wording already stored in the item.
    Returns True when the item was changed.
    """
    raw = item.get("raw")
    if not isinstance(raw, dict):
        return False
    if all(is_english(str(item.get(k) or "")) for k in ("idea", "challenge", "next")):
        return False
    for k in ("idea", "challenge", "next"):
        if raw.get(k):
            item[k] = raw[k]
    item["edited"] = False
    return True


def _read(path: Path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def _source(s: dict) -> dict | None:
    quote = " ".join(str(s.get("quote") or "").split())
    if not quote or not s.get("unit_id"):
        return None
    return {
        k: s[k] for k in ("unit_id", "world", "label") if s.get(k)
    } | {"quote": quote}


def reach_index(path: Path | None = None) -> dict:
    """Map a tuple of quoted unit ids to the numbers worth showing, or {} if no file."""
    data = _read(path or REACH_FILE)
    out = {}
    records = data.get("records") if isinstance(data, dict) else None
    for rec in records or []:
        try:
            ids = tuple(rec["ids"])
            main = next(p for p in rec["pairs"] if p["pair"] == rec["main_pair"])
            best = None
            for side in ("a_to_b", "b_to_a"):
                d = main[side]
                rank = min(d["kw_quote"], d["kw_unit"])
                if best is None or rank < best[0]:
                    best = (rank, d["n_units"])
            reach = {"keyword": int(best[0]), "passages": int(best[1])}
            if isinstance(main.get("best_meaning"), int):
                reach["meaning"] = main["best_meaning"]
            out.setdefault(ids, reach)  # first record wins, files are read in order
        except (KeyError, TypeError, ValueError, StopIteration):
            continue
    return out


def _plain(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", text.casefold()) if not unicodedata.combining(c)
    )


def author_for(title: str, author: str | None) -> str | None:
    """The catalogue author, only when the title alone would not tell you whose work it is."""
    if (
        not author
        or author.strip().casefold() in NOT_AUTHORS
        or author.strip().casefold().endswith("tradition")
        or "&" in author
        or "," in author
    ):
        return None  # a group of authors: the title is what people know
    t = _plain(title)
    stems = [w[:6] for w in _plain(author).replace(".", "").split() if len(w) > 3]
    return None if any(w in t for w in stems) else author.strip()


def hidden_ids(root: Path) -> set:
    data = _read(root / "data" / HIDDEN_FILE)
    return {i for i in data if isinstance(i, str)} if isinstance(data, list) else set()


# Editorial rule (owner's decision, Dec 13): a rating flag alone does not hide a card.
# A card is hidden when it is marked hidden, listed in web/data/shelf-hidden.json,
# rated below MIN_TOTAL (surprise + checkable + challenge, best 15), or carries a deny flag.
MIN_TOTAL = 10
DENY_FLAGS = frozenset({"dated-ethnic-stereotype-care", "religion-origin-care"})


def rating_total(ratings: dict) -> int | None:
    parts = [ratings.get(k) for k in ("surprise", "checkable", "challenge")]
    return sum(parts) if all(isinstance(p, int) for p in parts) else None


def curated_out(item: dict, hidden: set) -> bool:
    """Ratings and hiding are curation inputs; they never leave the server."""
    if item.get("hidden") is True or item.get("id") in hidden:
        return True
    ratings = item.get("ratings")
    if not isinstance(ratings, dict):
        return False
    total = rating_total(ratings)
    if total is not None and total < MIN_TOTAL:
        return True
    return any(f in DENY_FLAGS for f in ratings.get("flags") or [])


def card(item: dict, titles: dict, reach: dict, authors: dict | None = None) -> dict | None:
    sources = [s for s in map(_source, item.get("sources") or []) if s]
    tokens = item.get("tokens")
    if not item.get("id") or not sources or not isinstance(tokens, int):
        return None
    worlds = list(item.get("worlds") or [])
    works = item.get("works") or [
        {"id": w, "title": titles.get(w)} for w in worlds if titles.get(w)
    ]
    fields = item.get("fields") or {}
    labels, field_of = [], {}
    for w in worlds:
        label = fields.get(w) or FIELDS.get(w)
        if label:
            field_of[w] = label
            if label not in labels:
                labels.append(label)
    out = {
        "id": item["id"],
        "title": item.get("question") or "",
        "idea": item.get("idea") or "",
        "challenge": item.get("challenge") or "",
        "next": item.get("next") or "",
        "fields": labels,
        "fieldOf": field_of,
        "works": [
            {"id": w["id"], "title": w["title"]}
            | ({"author": a} if (a := author_for(w["title"], (authors or {}).get(w["id"]))) else {})
            for w in works
            if w.get("id") and w.get("title")
        ],
        "sources": sources,
        "tokens": tokens,
        # Follow only fits a two-work read with a follow-up question.
        "follow": (
            {"world": worlds[0], "other": worlds[1], "question": item["next"]}
            if len(worlds) == 2 and item.get("next") and all(w in titles for w in worlds)
            else None
        ),
    }
    if item.get("read_on"):
        out["read_on"] = item["read_on"]
    out["savedLabel"] = saved.label({"tokens": tokens, "date": item.get("read_on")})
    found = reach.get(tuple(s["unit_id"] for s in sources))
    if found:
        out["reach"] = found
    return out


def depth(reach: dict | None) -> float | None:
    """0..1: how far down a keyword search's list the pairing sits (log scale)."""
    if not reach or reach["passages"] < 2:
        return None
    return round(min(1.0, math.log(max(reach["keyword"], 1)) / math.log(reach["passages"])), 3)


def graph(cards: list[dict]) -> dict:
    """Works that appear in a discovery, and one arc per pair of works it connects."""
    nodes, arcs = {}, []
    for c in cards:
        titles = {w["id"]: w["title"] for w in c["works"]}
        authors = {w["id"]: w.get("author") for w in c["works"]}
        worlds = list(dict.fromkeys(s["world"] for s in c["sources"] if s.get("world")))
        for w in worlds:
            nodes.setdefault(
                w,
                {"id": w, "title": titles.get(w), "field": c["fieldOf"].get(w)}
                | ({"author": authors[w]} if authors.get(w) else {}),
            )
            if not nodes[w]["field"]:
                nodes[w]["field"] = c["fieldOf"].get(w)
        for a, b in combinations(worlds, 2):
            arcs.append({"id": c["id"], "a": a, "b": b, "title": c["title"], "depth": depth(c.get("reach"))})
    return {"nodes": [n for n in nodes.values() if n["title"]], "arcs": arcs}


def build(
    root: Path, titles: dict, reach_path: Path | None = None, authors: dict | None = None
) -> dict:
    reach = reach_index(reach_path)
    hidden = hidden_ids(root)
    cards, seen = [], set()
    for name in DATA_FILES:
        data = _read(root / "data" / name)
        for item in (data or {}).get("items", []) if isinstance(data, dict) else []:
            if not isinstance(item, dict) or curated_out(item, hidden):
                continue
            c = card(item, titles, reach, authors)
            if c and c["id"] not in seen:
                seen.add(c["id"])
                cards.append(c)
    g = graph(cards)
    known = {n["id"] for n in g["nodes"]}
    g["arcs"] = [a for a in g["arcs"] if a["a"] in known and a["b"] in known]
    return {"cards": cards, "map": g}
