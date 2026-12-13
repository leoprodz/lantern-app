"""On-disk corpus store. Idempotent by construction: same corpus, same bytes."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from .models import Corpus


def store_root() -> Path:
    return Path(os.environ.get("LANTERN_HOME", ".lantern"))


def corpora_dir() -> Path:
    return store_root() / "corpora"


def save(corpus: Corpus) -> Path:
    path = corpora_dir() / f"{corpus.id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(corpus.to_dict(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return path


def load(corpus_id: str) -> Corpus:
    path = corpora_dir() / f"{corpus_id}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    corpus = Corpus.from_dict(data)
    if corpus.sha256 != data["sha256"]:
        raise ValueError(
            f"corpus {corpus_id}: stored sha {data['sha256']} != recomputed {corpus.sha256}"
        )
    return corpus


def list_ids() -> list[str]:
    if not corpora_dir().exists():
        return []
    return sorted(path.stem for path in corpora_dir().glob("*.json"))
