"""The tribunal. The model proposes, these checkers prove.

Every family is a pure function of the corpus. Nothing here calls a model.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .index import TermIndex, normalize, term_tokens
from .models import Corpus

STOPWORDS = frozenset(
    """a an and are as at be but by for from had has have he her him his i if in
    is it its me my not of on or our she so that the their them then there these
    they this to unto up upon us was we were what when which who will with you
    your all any no now shall thou thee thy ye""".split()
)


@dataclass(frozen=True)
class Evidence:
    unit_id: str
    label: str
    quote: str


@dataclass(frozen=True)
class Computation:
    family: str
    value: dict
    denominator: int
    breakdown: dict[str, int]
    evidence: tuple[Evidence, ...]

    def to_dict(self) -> dict:
        return {
            "family": self.family,
            "value": self.value,
            "denominator": self.denominator,
            "breakdown": self.breakdown,
            "evidence": [
                {"unit_id": e.unit_id, "label": e.label, "quote": e.quote}
                for e in self.evidence
            ],
        }


def _require(term: str | None) -> str:
    if not term or not term.strip():
        raise ValueError("this family needs a term")
    return term


def _evidence(corpus: Corpus, unit_indices: list[int], limit: int = 3) -> tuple[Evidence, ...]:
    seen: list[int] = []
    for index in unit_indices:
        if index not in seen:
            seen.append(index)
        if len(seen) == limit:
            break
    return tuple(
        Evidence(unit_id=corpus.units[i].id, label=corpus.units[i].label, quote=corpus.units[i].text)
        for i in seen
    )


class Tribunal:
    """One corpus, one index, six families."""

    def __init__(self, corpus: Corpus) -> None:
        self.corpus = corpus
        self.index = TermIndex(corpus)

    def run(self, family: str, **params) -> Computation:
        checker = FAMILIES.get(family)
        if checker is None:
            raise ValueError(f"unknown family {family!r}. Known: {sorted(FAMILIES)}")
        return checker(self, **params)

    # presence: does it appear, how often, where?
    def presence(self, term: str) -> Computation:
        term = _require(term)
        occurrences = self.index.occurrence_units(term)
        breakdown: dict[str, int] = {}
        for unit_index in occurrences:
            section = self.corpus.units[unit_index].section
            breakdown[section] = breakdown.get(section, 0) + 1
        return Computation(
            family="presence",
            value={"term": term, "count": len(occurrences)},
            denominator=len(self.corpus.units),
            breakdown=breakdown,
            evidence=_evidence(self.corpus, occurrences),
        )

    # absence: where is it missing that it exists elsewhere?
    def absence(self, term: str) -> Computation:
        term = _require(term)
        occurrences = self.index.occurrence_units(term)
        counts: dict[str, int] = {section: 0 for section in self.corpus.sections}
        for unit_index in occurrences:
            section = self.corpus.units[unit_index].section
            counts[section] += 1
        present = [s for s, n in counts.items() if n > 0]
        missing = [s for s, n in counts.items() if n == 0]
        return Computation(
            family="absence",
            value={
                "term": term,
                "count": len(occurrences),
                "present_in": present,
                "missing_in": missing,
            },
            denominator=len(counts),
            breakdown=counts,
            evidence=_evidence(self.corpus, occurrences),
        )

    # first and last: when does it enter or leave?
    def first_last(self, term: str) -> Computation:
        term = _require(term)
        occurrences = self.index.occurrence_units(term)
        if not occurrences:
            return Computation(
                family="first_last",
                value={"term": term, "count": 0, "first": None, "last": None, "span_units": 0},
                denominator=len(self.corpus.units),
                breakdown={},
                evidence=(),
            )
        first, last = occurrences[0], occurrences[-1]
        return Computation(
            family="first_last",
            value={
                "term": term,
                "count": len(occurrences),
                "first": self.corpus.units[first].id,
                "last": self.corpus.units[last].id,
                "span_units": last - first,
            },
            denominator=len(self.corpus.units),
            breakdown={},
            evidence=_evidence(self.corpus, [first, last]),
        )

    # rarity: what exists exactly once?
    def rarity(self, term: str | None = None) -> Computation:
        if term:
            count = self.index.count(term)
            occurrences = self.index.occurrence_units(term)
            return Computation(
                family="rarity",
                value={"term": term, "count": count, "rare": count == 1},
                denominator=len(self.corpus.units),
                breakdown={},
                evidence=_evidence(self.corpus, occurrences),
            )
        rare = sorted(
            token
            for token, positions in self.index._positions.items()
            if len(positions) == 1 and token not in STOPWORDS and len(token) > 2
        )
        occurrences = [self.index._positions[t][0] for t in rare[:50]]
        unit_indices = [self.index._unit_of_position[p] for p in occurrences]
        return Computation(
            family="rarity",
            value={"rare_terms": rare[:50], "rare_count": len(rare)},
            denominator=len(self.corpus.units),
            breakdown={},
            evidence=_evidence(self.corpus, unit_indices),
        )

    # improbable co-occurrence: which ideas never meet?
    def cooccurrence(self, a: str, b: str) -> Computation:
        a, b = _require(a), _require(b)
        units_a = set(self.index.occurrence_units(a))
        units_b = set(self.index.occurrence_units(b))
        both = sorted(units_a & units_b)
        return Computation(
            family="cooccurrence",
            value={
                "a": a,
                "b": b,
                "both": len(both),
                "only_a": len(units_a - units_b),
                "only_b": len(units_b - units_a),
            },
            denominator=len(units_a | units_b),
            breakdown={},
            evidence=_evidence(self.corpus, both or sorted(units_a)[:1] + sorted(units_b)[:1]),
        )

    # contradiction: two quotes cannot both be true. Quotes are verified, the conflict is a claim.
    def contradiction(self, quote_a: str, quote_b: str) -> Computation:
        quote_a, quote_b = _require(quote_a), _require(quote_b)
        unit_a = self._find_quote(quote_a)
        unit_b = self._find_quote(quote_b)
        shared = sorted(
            set(term_tokens(quote_a)) & set(term_tokens(quote_b)) - STOPWORDS
        )
        return Computation(
            family="contradiction",
            value={
                "quote_a_unit": self.corpus.units[unit_a].id,
                "quote_b_unit": self.corpus.units[unit_b].id,
                "shared_terms": shared,
                "same_entity": bool(shared),
                "conflict": "model_claim",
            },
            denominator=len(self.corpus.units),
            breakdown={},
            evidence=(
                Evidence(
                    unit_id=self.corpus.units[unit_a].id,
                    label=self.corpus.units[unit_a].label,
                    quote=quote_a,
                ),
                Evidence(
                    unit_id=self.corpus.units[unit_b].id,
                    label=self.corpus.units[unit_b].label,
                    quote=quote_b,
                ),
            ),
        )

    def _find_quote(self, quote: str) -> int:
        needle = " ".join(quote.split())
        for index, unit in enumerate(self.corpus.units):
            if needle in " ".join(unit.text.split()):
                return index
        raise ValueError(f"quote not found in corpus: {quote[:80]!r}")


FAMILIES = {
    "presence": Tribunal.presence,
    "absence": Tribunal.absence,
    "first_last": Tribunal.first_last,
    "rarity": Tribunal.rarity,
    "cooccurrence": Tribunal.cooccurrence,
    "contradiction": Tribunal.contradiction,
}


def naive_count(corpus: Corpus, term: str) -> int:
    """Independent baseline for the same semantics: regex over every unit."""
    parts = [re.escape(part) for part in term_tokens(term)]
    if not parts:
        return 0
    pattern = re.compile(r"(?<![a-z0-9])" + r"[^a-z0-9]+".join(parts) + r"(?![a-z0-9])")
    return sum(len(pattern.findall(normalize(unit.text))) for unit in corpus.units)
