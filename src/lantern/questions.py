"""The question deck.

The engine mines candidate probes from corpus statistics. Snap ranks how
curious each one is with typed decisions. The tribunal gates what is trivial.
Nothing is offered that cannot be answered.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from . import llm
from .index import term_tokens
from .tribunal import STOPWORDS, Computation, Tribunal

TEMPLATES = {
    "presence": 'How often does "{term}" appear, and where?',
    "absence": 'Where is "{term}" missing?',
    "first_last": 'When does "{term}" enter, and when does it leave?',
    "rarity": 'What appears exactly once? ("{term}")',
    "cooccurrence": 'Do "{a}" and "{b}" ever meet?',
    "open": "{text}",
}

# Question wording that is never a search term.
TYPING_STOPWORDS = frozenset(
    """where when how many much do does did ever first last enter leave missing
    absent only once unique rare meet together both share appears count times
    word words""".split()
)

_QUOTED = re.compile(r"['\"]([^'\"]{2,})['\"]")

# First matching hint wins.
HINTS: tuple[tuple[str, re.Pattern], ...] = (
    ("first_last", re.compile(r"\b(first|last|enter|leave|starts?|ends?)\b")),
    ("absence", re.compile(r"\b(missing|absent|lacks?|never appears)\b")),
    ("rarity", re.compile(r"\b(only once|unique|rare)\b")),
    ("cooccurrence", re.compile(r"\b(meet|together|both|co-?occur|share)\b")),
    ("presence", re.compile(r"\b(how many|how often|count|appears?|times)\b")),
)


@dataclass(frozen=True)
class Question:
    id: str
    family: str
    text: str
    params: dict
    curiosity: float | None = None


def summary(computation: Computation) -> str:
    value = computation.value
    if computation.family == "presence":
        return f'"{value["term"]}" appears {value["count"]} times in {len(computation.breakdown)} sections'
    if computation.family == "absence":
        return (
            f'"{value["term"]}" is missing from {len(value["missing_in"])} '
            f"of {computation.denominator} sections"
        )
    if computation.family == "first_last":
        return f'"{value["term"]}" has {value["count"]} hits, span {value["span_units"]} units'
    if computation.family == "rarity":
        if "term" in value:
            return f'"{value["term"]}" appears exactly {value["count"]} time(s)'
        return f"{value['rare_count']} terms appear exactly once"
    if computation.family == "cooccurrence":
        return (
            f'"{value["a"]}" and "{value["b"]}" share {value["both"]} units '
            f"out of {computation.denominator}"
        )
    return computation.family


def is_interesting(computation: Computation) -> bool:
    value = computation.value
    if computation.family == "presence":
        return 0 < value["count"] < computation.denominator
    if computation.family == "absence":
        return bool(value["present_in"]) and bool(value["missing_in"])
    if computation.family == "first_last":
        return value["count"] > 0
    if computation.family == "rarity":
        return bool(value.get("rare") or value.get("rare_count"))
    if computation.family == "cooccurrence":
        return value["both"] == 0 or value["both"] >= 2
    return True


def mine(court: Tribunal, limit: int = 40) -> list[dict]:
    """Deterministic candidate probes from corpus statistics."""
    stats = [
        (len(positions), token)
        for token, positions in court.index._positions.items()
        if token not in STOPWORDS and len(token) > 2
    ]
    stats.sort(key=lambda pair: (-pair[0], pair[1]))
    if not stats:
        return []

    def band(offset: int, size: int = 5) -> list[tuple[int, str]]:
        return stats[offset: offset + size]

    candidates: list[dict] = []
    for group in (band(0), band(len(stats) // 10), band(len(stats) // 3), band(max(0, len(stats) - 10), 5)):
        for _, token in group:
            for family in ("presence", "absence", "first_last"):
                candidates.append({"family": family, "params": {"term": token}})

    for _, token in [pair for pair in stats if pair[0] == 1][:5]:
        candidates.append({"family": "rarity", "params": {"term": token}})

    frequent = [token for _, token in stats[:4]]
    medium = [token for _, token in stats[len(stats) // 20: len(stats) // 20 + 4]]
    for a in frequent:
        for b in medium:
            if a != b:
                candidates.append({"family": "cooccurrence", "params": {"a": a, "b": b}})

    unique: list[dict] = []
    seen: set[tuple] = set()
    for candidate in candidates:
        key = (candidate["family"], tuple(sorted(candidate["params"].items())))
        if key not in seen:
            seen.add(key)
            unique.append(candidate)
    return unique[:limit]


def _digest(court: Tribunal, candidates: list[dict]) -> str:
    lines = [
        f"Corpus: {court.corpus.title} ({len(court.corpus.units)} units, "
        f"{len(court.corpus.sections)} sections).",
        "Candidates:",
    ]
    for index, candidate in enumerate(candidates):
        computation = court.run(candidate["family"], **candidate["params"])
        lines.append(f"{index}. [{candidate['family']}] {summary(computation)}")
    return "\n".join(lines)


def _rank_with_snap(court: Tribunal, candidates: list[dict]) -> list[float]:
    state = _digest(court, candidates)
    questions = {
        f"c{index}": {
            "type": "noul",
            "instructions": (
                f"Is candidate {index} surprising enough to show a curious reader? "
                "No if it is obvious from the corpus title or a first glance."
            ),
        }
        for index in range(len(candidates))
    }
    answers, _ = llm.decide(state, questions)
    return [float(answers[f"c{i}"]["noul"]) for i in range(len(candidates))]


def rank(
    court: Tribunal,
    *,
    snap: bool = True,
    limit: int = 40,
) -> list[Question]:
    """Every candidate that survives the gate, ranked. build_menu takes the top n."""
    candidates = mine(court, limit=limit)
    if not candidates:
        return []
    curiosity = _rank_with_snap(court, candidates) if snap else [0.0] * len(candidates)

    ranked: list[Question] = []
    seen: set[tuple] = set()
    for candidate, score in sorted(
        zip(candidates, curiosity), key=lambda pair: (-pair[1], pair[0]["family"])
    ):
        key = (candidate["family"], tuple(sorted(candidate["params"].items())))
        if key in seen:
            continue
        try:
            computation = court.run(candidate["family"], **candidate["params"])
        except ValueError:
            continue
        if not is_interesting(computation):
            continue
        seen.add(key)
        ranked.append(
            Question(
                id=f"q{len(ranked) + 1:03d}",
                family=candidate["family"],
                text=TEMPLATES[candidate["family"]].format(**candidate["params"]),
                params=candidate["params"],
                curiosity=round(score, 3),
            )
        )
    return ranked


def build_menu(
    court: Tribunal,
    n: int = 12,
    *,
    snap: bool = True,
    limit: int = 40,
) -> list[Question]:
    return rank(court, snap=snap, limit=limit)[:n]


def _terms(court: Tribunal, text: str) -> list[str]:
    quoted = " ".join(_QUOTED.findall(text))
    tokens: list[str] = []
    for token in term_tokens(quoted or text):
        if len(token) < 2 or token in STOPWORDS or token in TYPING_STOPWORDS:
            continue
        if token not in court.index._positions or token in tokens:
            continue
        tokens.append(token)
    if quoted and tokens and court.index.count(" ".join(tokens)) > 0:
        tokens = [" ".join(tokens)]
    return tokens


FAMILY_CRITERIA = {
    "presence": "how often or where one word appears",
    "absence": "where one word is missing",
    "first_last": "when one word enters or leaves",
    "rarity": "what is unique or rare",
    "cooccurrence": "whether two words ever meet",
    "open": "conceptual, interpretive, or none of the above",
}


def classify(court: Tribunal, text: str) -> dict:
    """Snap decides what kind of question this is, while Savant gets ready to read."""
    terms = _terms(court, text)
    state = (
        f"Corpus: {court.corpus.title} ({len(court.corpus.units)} units).\n"
        f"Question: {text}\n"
        f"Corpus words found in the question: {terms or 'none'}"
    )
    answers, usage = llm.decide(
        state,
        {
            "family": {
                "type": "choice",
                "instructions": "Which probe best fits the question? Pick open for conceptual or interpretive questions.",
                "criteria": FAMILY_CRITERIA,
            },
            "language": {
                "type": "choice",
                "instructions": "What language is the question in?",
                "criteria": {"en": "English", "es": "Spanish", "other": "another language"},
            },
        },
    )
    family, _ = _route(answers["family"]["choice"], terms)
    return {
        "family": family,
        "language": answers["language"]["choice"],
        "terms": terms,
        "cost": round(usage.cost_usd, 6),
    }


def _route(family: str, terms: list[str]) -> tuple[str, dict | None]:
    if family in ("presence", "absence", "first_last") and terms:
        return family, {"term": terms[0]}
    if family == "rarity":
        return family, ({"term": terms[0]} if terms else {})
    if family == "cooccurrence":
        if len(terms) >= 2:
            return family, {"a": terms[0], "b": terms[1]}
        if terms:
            return "presence", {"term": terms[0]}
        return "open", None
    if family == "open":
        return "open", None
    return "open", None


def from_text(court: Tribunal, text: str, intent: dict | None = None) -> Question:
    """Type a question the user wrote.

    With an intent from classify(), Snap decided the family. Without one, the
    deterministic hints decide (tests, offline). Anything untypeable runs open,
    with quotes verified and no computation.
    """
    terms = _terms(court, text)
    if intent is not None:
        family = intent.get("family", "open")
        terms = intent.get("terms") or terms
    else:
        family = next((name for name, pattern in HINTS if pattern.search(text.lower())), None)
        if family is None:
            family = "presence" if len(terms) == 1 else ("cooccurrence" if len(terms) >= 2 else "open")

    family, params = _route(family, terms)
    if family == "open" or params is None:
        return Question(id="custom", family="open", text=text, params={"text": text})
    return Question(
        id="custom",
        family=family,
        text=TEMPLATES[family].format(**params),
        params=params,
    )
