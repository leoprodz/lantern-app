"""Read allow-listed, versioned text editions without a network or a private store."""

import csv
import hashlib
import os
from pathlib import Path
from .models import Corpus, Unit
from .sources import BOOKS

ROOT = (
    Path(os.environ["LANTERN_LIBRARY"])
    if os.environ.get("LANTERN_LIBRARY")
    else Path.cwd() / "library"
    if (Path.cwd() / "library/index.tsv").is_file()
    else Path(__file__).resolve().parents[2] / "library"
)
NAMES = {code: name for name, code in BOOKS}


def index():
    with (ROOT / "index.tsv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    for row in rows:
        for key in ("words", "units", "tokens"):
            row[key] = int(row[key])
        row["sections"] = row["sections"].split("|")
        if row["id"] == "bible":
            row["sectionLabels"] = NAMES
    return {r["id"]: r for r in rows}


def parse(key, title, source, text):
    units = []
    for block in text.strip().split("\n\n"):
        header, *lines = block.splitlines()
        section = header.removeprefix("## ")
        if not header.startswith("## ") or not lines:
            raise ValueError((key, header[:48]))
        for line in lines:
            uid, body = line.split("\t", 1)
            if key == "bible":
                label = NAMES[section] + " " + uid.split(":", 2)[2]
            elif key == "federalist":
                label = "Paragraph " + str(len(units))
            elif key in ("darwin", "holmes"):
                label = section + " · ¶" + str(int(uid.split(".")[-1]) + 1)
            else:
                label = section + " · ¶" + str(len(units) + 1)
            units.append(Unit(uid, label, section, body))
    return Corpus(
        key,
        title,
        source,
        "public-domain",
        "verse" if key == "bible" else "paragraph",
        tuple(units),
    )


def load(record):
    key = record["id"]
    data = (ROOT / (key + ".txt")).read_bytes()
    if hashlib.sha256(data).hexdigest() != record["digest"]:
        raise ValueError("Edition has changed: " + key)
    return parse(key, record["title"], record["sources"], data.decode())
