"""Token index over a corpus. Built once, queried many times.

Matching semantics: case-insensitive, token-based. A term matches when its
tokens appear consecutively as whole tokens. "god" matches "God's" and
"God-ward", never "godly".
"""
from __future__ import annotations

import re
import unicodedata
from array import array
from bisect import bisect_left

from .models import Corpus

_TOKEN = re.compile(r"[a-z0-9]+")


def normalize(text: str) -> str:
    """Lowercase, strip accents. 'Jesús' and 'Jesus' are the same token."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def term_tokens(term: str) -> list[str]:
    return _TOKEN.findall(normalize(term))


class TermIndex:
    def __init__(self, corpus: Corpus) -> None:
        self.corpus = corpus
        self._positions: dict[str, array] = {}
        self._unit_of_position = array("i")
        position = 0
        for unit_index, unit in enumerate(corpus.units):
            for match in _TOKEN.finditer(normalize(unit.text)):
                token = match.group(0)
                bucket = self._positions.get(token)
                if bucket is None:
                    bucket = self._positions[token] = array("i")
                bucket.append(position)
                self._unit_of_position.append(unit_index)
                position += 1

    def occurrence_units(self, term: str) -> list[int]:
        """Unit indices with one entry per match of the term, in corpus order."""
        parts = term_tokens(term)
        if not parts:
            return []
        starts = self._positions.get(parts[0], array("i"))
        if len(parts) == 1:
            return [self._unit_of_position[p] for p in starts]
        following = [self._positions.get(part, array("i")) for part in parts[1:]]
        matched: list[int] = []
        for start in starts:
            for offset, bucket in enumerate(following, start=1):
                index = bisect_left(bucket, start + offset)
                if index >= len(bucket) or bucket[index] != start + offset:
                    break
            else:
                matched.append(self._unit_of_position[start])
        return matched

    def count(self, term: str) -> int:
        return len(self.occurrence_units(term))
