"""Bring your own two worlds: turn a folder of text or markdown files into a Corpus for the Worktable.

Files are read in sorted order. Each file is cut into paragraphs (blank-line separated). A passage id is
"<world>/<file>:<n>", so every card cites the file name and paragraph it came from.
"""
from __future__ import annotations

from pathlib import Path

from .models import Corpus, Unit

SUFFIXES = (".txt", ".md", ".markdown")


class OwnWorldError(ValueError):
    """The folder cannot be used. The message is safe to show."""


def load_folder(folder: str | Path, world: str, title: str | None = None) -> Corpus:
    root = Path(folder)
    if not root.is_dir():
        raise OwnWorldError(f"{root} is not a folder.")
    files = sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in SUFFIXES)
    units = []
    for path in files:
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
        paragraphs = [" ".join(block.split()) for block in text.split("\n\n")]
        for n, para in enumerate((p for p in paragraphs if p), 1):
            units.append(Unit(f"{world}/{rel}:{n}", f"{rel} paragraph {n}", rel, para))
    if not units:
        raise OwnWorldError(f"No {'/'.join(SUFFIXES)} files with text in {root}.")
    return Corpus(world, title or root.name or world, str(root), "own", "paragraph", tuple(units))
