import json

import pytest

from lantern import corpus as store
from lantern.models import Corpus, Unit


def make_corpus() -> Corpus:
    return Corpus(
        id="tiny",
        title="Tiny World",
        source="memory",
        license="public-domain",
        unit_kind="paragraph",
        units=(
            Unit(id="tiny:p0000", label="Paragraph 0", section="body", text="alpha beta"),
            Unit(id="tiny:p0001", label="Paragraph 1", section="body", text="gamma delta"),
        ),
    )


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("LANTERN_HOME", str(tmp_path / ".lantern"))
    return tmp_path


def test_save_load_roundtrip():
    corpus = make_corpus()
    path = store.save(corpus)
    assert path.exists()
    loaded = store.load("tiny")
    assert loaded == corpus
    assert loaded.sha256 == corpus.sha256


def test_save_is_idempotent_byte_for_byte():
    corpus = make_corpus()
    first = store.save(corpus).read_bytes()
    second = store.save(corpus).read_bytes()
    assert first == second


def test_load_rejects_tampered_store():
    store.save(make_corpus())
    path = store.corpora_dir() / "tiny.json"
    data = json.loads(path.read_text())
    data["units"][0]["text"] = "tampered"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="stored sha"):
        store.load("tiny")


def test_list_ids_sorted():
    for corpus_id in ("b-world", "a-world"):
        store.save(
            Corpus(
                id=corpus_id,
                title=corpus_id,
                source="memory",
                license="public-domain",
                unit_kind="paragraph",
                units=(Unit(id=f"{corpus_id}:p0", label="p", section="body", text="x"),),
            )
        )
    assert store.list_ids() == ["a-world", "b-world"]
