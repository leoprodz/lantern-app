"""Offline tests for scripts/reach_rank.py on a tiny synthetic corpus. No network, no model."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import reach_rank as rr  # noqa: E402
from lantern.models import Corpus, Unit  # noqa: E402


def corpus(key, texts):
    return Corpus(key, key, "synthetic", "test", "paragraph",
                  tuple(Unit(f"{key}:{i}", f"p{i}", "s", t) for i, t in enumerate(texts)))


class FakeLib:
    def __init__(self, *books):
        self.books = {b.id: b for b in books}
        self.pos = {b.id: {u.id: i for i, u in enumerate(b.units)} for b in books}
        self._bm = {}

    def book(self, k):
        return self.books[k]

    def bm25(self, k):
        if k not in self._bm:
            self._bm[k] = rr.BM25([u.text for u in self.books[k].units])
        return self._bm[k]

    world_of_unit = rr.Library.world_of_unit


A = corpus("a", ["the lamp burns a golden flame in the dark cellar",
                 "sailors argue about the harbour tax",
                 "an orchard of apple trees wilts in drought"])
B = corpus("b", ["a golden flame of the lamp burns in a cellar",
                 "merchants argue about harbour tax and ships",
                 "apple trees in the orchard wilt during drought",
                 "completely unrelated sentence about mountains and snow"])


def test_identical_passage_ranks_first():
    bm = rr.BM25([u.text for u in B.units])
    assert rr.rank_of(bm.scores(A.units[0].text), 0) == 1
    assert rr.rank_of(bm.scores(A.units[2].text), 2) == 1


def test_deterministic_across_runs():
    r1 = [rr.rank_of(rr.BM25([u.text for u in B.units]).scores(A.units[1].text), i) for i in range(4)]
    r2 = [rr.rank_of(rr.BM25([u.text for u in B.units]).scores(A.units[1].text), i) for i in range(4)]
    assert r1 == r2


def test_ties_are_stable_and_distinct():
    scores = [0.0, 0.0, 0.0, 1.0]
    assert [rr.rank_of(scores, i) for i in range(4)] == [2, 3, 4, 1]
    assert rr.tie_size(scores, 1) == 3


def test_stopwords_removed_and_tokenization():
    assert rr.tokenize("The Lamp's flame, and THE dark!") == ["lamps", "flame", "dark"]


def test_measure_pair_reports_rank_and_pool_size():
    lib = FakeLib(A, B)
    src_a = dict(unit_id="a:0", world="a", quote="golden flame in the dark cellar")
    src_b = dict(unit_id="b:0", world="b", quote="golden flame of the lamp")
    out = rr.measure_pair(lib, None, src_a, src_b)
    assert out["kw_quote"] == 1 and out["kw_unit"] == 1 and out["n_units"] == 4


def test_missing_unit_id_is_reported_not_guessed():
    lib = FakeLib(A, B)
    raw = dict(question="q", sources=[dict(unit_id="a:0", quote="golden flame in the dark"),
                                      dict(unit_id="b:99", quote="golden flame of the lamp"),
                                      dict(unit_id="b:1", quote="merchants argue about harbour")])
    item, why = rr.verify_item(lib, ["a", "b"], raw)
    assert item is None and why == "unknown or repeated passage"


def test_span_mismatch_rejected_and_good_item_accepted():
    lib = FakeLib(A, B)
    good = dict(question="q", sources=[dict(unit_id="a:0", quote="golden flame in the dark"),
                                       dict(unit_id="b:0", quote="golden   flame of the lamp"),
                                       dict(unit_id="b:1", quote="merchants argue about harbour")])
    item, why = rr.verify_item(lib, ["a", "b"], good)
    assert why is None and [s["world"] for s in item["sources"]] == ["a", "b", "b"]
    bad = dict(good, sources=[dict(unit_id="a:0", quote="invented words here"), *good["sources"][1:]])
    assert rr.verify_item(lib, ["a", "b"], bad)[1] == "span mismatch"


def test_connection_pairs_skip_same_work_and_report_best_pair():
    lib = FakeLib(A, B)
    item = dict(question="q", sources=[dict(unit_id="a:0", world="a", quote="golden flame in the dark"),
                                       dict(unit_id="b:0", world="b", quote="golden flame of the lamp"),
                                       dict(unit_id="b:1", world="b", quote="merchants argue about harbour")])
    pairs = rr.measure_connection(lib, None, item)
    assert [p["pair"] for p in pairs] == [[0, 1], [0, 2]]  # (1,2) is same work, skipped
    assert pairs[0]["best_keyword"] == 1
    assert "flame" in pairs[0]["shared_content_words"]
