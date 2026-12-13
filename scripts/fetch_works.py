"""Fetch the public-domain works from Project Gutenberg and rebuild library/<id>.txt.

Reads library/index.tsv (the catalogue shipped with this repository). For each work it
downloads the listed Gutenberg ebook(s), splits them into paragraphs the same way the
published edition was built, and writes library/<id>.txt. The result is accepted only if
its SHA-256 matches the digest in index.tsv; a text that does not match is not kept.

  uv run python scripts/fetch_works.py                  # all works in the catalogue
  uv run python scripts/fetch_works.py holmes federalist bible

No model is called. Downloads are cached in .lantern/cache and politely spaced.
"""

from __future__ import annotations

import csv
import hashlib
import sys
import time
from pathlib import Path

from lantern.sources import BOOKS, GUTENBERG_BASE, fetch, parse_kjv, parse_paragraphs

BOILERPLATE = "There are several editions of this ebook in the Project Gutenberg collection"
ROOT = Path(__file__).resolve().parents[1] / "library"


def _blocks(units) -> list[tuple[str, list[tuple[str, str]]]]:
    """Group (section, id, text) units into consecutive sections."""
    out: list[tuple[str, list[tuple[str, str]]]] = []
    for section, uid, text in units:
        if not out or out[-1][0] != section:
            out.append((section, []))
        out[-1][1].append((uid, text))
    return out


def build(row: dict) -> bytes:
    key = row["id"]
    ids = [int(i) for i in row["sources"].split(",")]
    sections = row["sections"].split("|")
    if key == "bible":
        raw = fetch(GUTENBERG_BASE.format(id=10), "gutenberg-10.txt")
        c = parse_kjv(raw, corpus_id="bible", title="", source="", expected_books=len(BOOKS))
        units = [(u.section, u.id, u.text) for u in c.units]
    elif key == "federalist":
        raw = fetch(GUTENBERG_BASE.format(id=18), "gutenberg-18.txt")
        c = parse_paragraphs(raw, corpus_id="federalist", title="", source="")
        units = [("body", u.id, u.text) for u in c.units]
    elif len(ids) == len(sections):  # one ebook per section
        units = []
        for num, name in zip(ids, sections):
            raw = fetch(GUTENBERG_BASE.format(id=num), f"gutenberg-{num}.txt")
            c = parse_paragraphs(raw, corpus_id=key, title=name, source="")
            units += [
                (name, f"{num}.{i}", u.text)
                for i, u in enumerate(c.units)
                if not u.text.startswith(BOILERPLATE)  # ids keep the original paragraph index
            ]
    else:  # one ebook holding several titled sections (the title is a paragraph of its own)
        num = ids[0]
        raw = fetch(GUTENBERG_BASE.format(id=num), f"gutenberg-{num}.txt")
        c = parse_paragraphs(raw, corpus_id=key, title="", source="")
        units, current = [], sections[0]
        pending = list(sections)
        for i, u in enumerate(c.units):
            if pending and u.text.casefold() == pending[0].casefold():
                current = pending.pop(0)
            units.append((current, f"{num}.{i}", u.text))
    blocks = ["## " + s + "\n" + "\n".join(f"{uid}\t{t}" for uid, t in us) for s, us in _blocks(units)]
    return ("\n\n".join(blocks) + "\n").encode()


def main(argv: list[str]) -> int:
    with (ROOT / "index.tsv").open(encoding="utf-8") as f:
        rows = {r["id"]: r for r in csv.DictReader(f, delimiter="\t")}
    wanted = argv or list(rows)
    ok, bad = [], []
    for key in wanted:
        row = rows[key]
        target = ROOT / f"{key}.txt"
        if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == row["digest"]:
            ok.append(key)
            continue
        try:
            data = build(row)
        except Exception as error:  # a download or parse problem; report and go on
            bad.append((key, f"{type(error).__name__}: {error}"))
            continue
        if hashlib.sha256(data).hexdigest() != row["digest"]:
            bad.append((key, "digest differs from library/index.tsv; file not written"))
            continue
        target.write_bytes(data)
        ok.append(key)
        print(f"ok  {key}", flush=True)
        time.sleep(1)
    print(f"{len(ok)} works ready, {len(bad)} not rebuilt")
    for key, why in bad:
        print(f"  {key}: {why}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
