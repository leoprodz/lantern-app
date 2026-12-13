"""Core corpus types. A unit is the smallest citable thing."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass


@dataclass(frozen=True)
class Unit:
    """A citable slice of a corpus: a verse, a paragraph, a page."""

    id: str
    label: str
    section: str
    text: str


@dataclass(frozen=True)
class Corpus:
    """A whole world: every unit of one work, in order."""

    id: str
    title: str
    source: str
    license: str
    unit_kind: str
    units: tuple[Unit, ...]

    @property
    def text(self) -> str:
        return "\n".join(unit.text for unit in self.units)

    @property
    def sha256(self) -> str:
        digest = hashlib.sha256()
        for unit in self.units:
            digest.update(unit.id.encode())
            digest.update(b"\0")
            digest.update(unit.text.encode())
            digest.update(b"\0")
        return digest.hexdigest()

    @property
    def token_estimate(self) -> int:
        # Heuristic: about 4 characters per token. An estimate, not a measurement.
        return (len(self.text) + 3) // 4

    @property
    def sections(self) -> tuple[str, ...]:
        seen: list[str] = []
        for unit in self.units:
            if unit.section not in seen:
                seen.append(unit.section)
        return tuple(seen)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "source": self.source,
            "license": self.license,
            "unit_kind": self.unit_kind,
            "sha256": self.sha256,
            "token_estimate": self.token_estimate,
            "units": [
                {"id": u.id, "label": u.label, "section": u.section, "text": u.text}
                for u in self.units
            ],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Corpus":
        return cls(
            id=data["id"],
            title=data["title"],
            source=data["source"],
            license=data["license"],
            unit_kind=data["unit_kind"],
            units=tuple(Unit(**unit) for unit in data["units"]),
        )
