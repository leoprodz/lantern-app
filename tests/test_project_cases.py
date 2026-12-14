"""Project cases: frozen manifest, validator, constraint check and the hierarchical rival. Offline, no key."""
import json
import subprocess
from pathlib import Path

import pytest

from lantern import hierarchical, projectcase
from lantern.models import Corpus, Unit

ROOT = Path(__file__).resolve().parents[1]
TEN = ROOT / "results" / "ten"


def corpus(cid, texts):
    return Corpus(cid, cid, "t", "test", "paragraph", tuple(Unit(f"{cid}:{i}", f"p{i}", "s", t) for i, t in enumerate(texts)))


def card(h, w1, w2, ob, decision="Add a check before changing the claim"):
    ref = lambda unit, q: dict(unit_id=unit, quote=q)  # noqa: E731
    return dict(connection="They share one gesture", decision=decision, objection="It costs a run",
                history_quote=ref(*h), world1_quote=ref(*w1), world2_quote=ref(*w2), objection_quote=ref(*ob))


HIST = corpus("h", ["The README promises that every quote is checked by code before it is shown.", "Results are pending until the second run finishes tonight."])
W1 = corpus("w1", ["Gold is a yellow glittering precious thing that makes men mad.", "A second paragraph of the first world."])
W2 = corpus("w2", ["The price of corn rises when the harvest fails in the country."])


def good():
    return card(("h:0", "every quote is checked by code before it is shown"), ("w1:0", "Gold is a yellow glittering precious thing"),
                ("w2:0", "The price of corn rises when the harvest fails"), ("h:1", "Results are pending until the second run finishes"))


def test_validator_keeps_exact_cards_and_drops_invented_quotes():
    ok = good()
    bad = good()
    bad["world1_quote"]["quote"] = "Gold is an invented sentence that is not in the passage"
    reply = json.dumps(dict(cards=[ok, bad]))
    cards, returned, reasons = projectcase.validate(reply, HIST, [W1, W2])
    assert (len(cards), returned) == (1, 2)
    assert "quote not in the passage" in reasons


def test_validator_requires_each_quote_to_come_from_its_source():
    swapped = good()
    swapped["world1_quote"] = dict(unit_id="w2:0", quote="The price of corn rises when the harvest fails")
    cards, _, reasons = projectcase.validate(json.dumps(dict(cards=[swapped])), HIST, [W1, W2])
    assert cards == [] and "world 1 quote is not from its source" in reasons


def test_at_most_two_cards_and_different_decisions():
    a, b, c = good(), good(), good()
    b["decision"] = "Publish the second room results with the raw reads"
    reply = json.dumps(dict(cards=[a, a, b, c]))
    cards, returned, reasons = projectcase.validate(reply, HIST, [W1, W2])
    assert len(cards) == 2 and returned == 4
    assert reasons["repeated decision"] == 1 and reasons["over limit"] == 1


def test_reply_with_text_around_json_is_read():
    reply = "Here you go:\n" + json.dumps(dict(cards=[good()]))
    assert len(projectcase.validate(reply, HIST, [W1, W2])[0]) == 1


def test_constraint_check_cited_violated_respected():
    cards, _, _ = projectcase.validate(json.dumps(dict(cards=[good()])), HIST, [W1, W2])
    cons = [
        dict(id="c1", anchors=["checked by code"], violations=[], unit_ids=[]),
        dict(id="c2", anchors=["nothing like this"], violations=["add a check"], unit_ids=[]),
        dict(id="c3", anchors=["zzz"], violations=[], unit_ids=["h:0"]),
        dict(id="c4", anchors=["zzz"], violations=[], unit_ids=["nope"]),
    ]
    out = projectcase.check_constraints(cards, cons)
    assert out["c1"] == dict(cited=False, violated=False, respected=False) or out["c1"]["cited"] is False
    assert out["c2"]["violated"] and not out["c2"]["respected"]
    assert out["c3"]["respected"]
    assert not out["c4"]["cited"]


def test_history_builder_cuts_at_the_cutoff(tmp_path):
    def git(*a):
        subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True)

    git("init", "-q")
    git("config", "user.email", "t@t.invalid")
    git("config", "user.name", "t")
    (tmp_path / "README.md").write_text("First promise.\n\nSecond promise.\n")
    (tmp_path / "data.json").write_text("{}")
    git("add", ".")
    git("commit", "-qm", "first")
    cutoff = subprocess.run(["git", "-C", str(tmp_path), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    (tmp_path / "README.md").write_text("First promise.\n\nSecond promise.\n\nOUTCOME text.\n")
    git("commit", "-qam", "second")
    history, info = projectcase.build_history(tmp_path, cutoff, "t")
    text = " ".join(u.text for u in history.units)
    assert "Second promise." in text and "OUTCOME" not in text and "second" not in text
    assert info["files"] == ["README.md"] and info["commits"] == [cutoff[:7]]


def test_blocks_overlap_and_cover_everything():
    c = corpus("w", [("word " * 60).strip() + str(i) for i in range(300)])
    blocks = hierarchical.make_blocks(c, 4.0, block_tokens=5000, overlap_tokens=300)
    assert blocks[0].first == 0 and blocks[-1].last == len(c.units) - 1
    for a, b in zip(blocks, blocks[1:]):
        assert b.first <= a.last + 1 and b.first > a.first
        assert b.first <= a.last  # a real overlap of at least one unit
    assert all(b.est_tokens <= 5000 + 600 for b in blocks)


def fake_call(stage, msgs, max_tokens):
    import re

    ids = re.findall(r"\[([^\]\s]+)\]", msgs[-1]["content"])
    if "index" in stage:
        d = dict(concepts=["c"], tensions=["t"], counterexamples=[], constraints=[dict(unit_id=ids[0], quote="not in the unit at all")], passages=[dict(unit_id=ids[0], gist="g"), dict(unit_id="zz", gist="x")], summary="s")
    elif "plan" in stage:
        d = dict(queries=["gold and corn"] * 8)
    elif "read" in stage:
        d = dict(notes=[dict(kind="connection", text="n", unit_ids=ids[:2])])
    elif "synth" in stage:
        d = dict(cards=[good()])
    else:
        d = dict(chronology=["a"], constraints=[], open_threads=[])
    return json.dumps(d), dict(ok=True, attempts=[dict(ok=True)], prompt_tokens=len(msgs[-1]["content"]) // 4, completion_tokens=5, seconds=0.0)


def test_rival_runs_with_eight_queries_up_to_eight_reads_and_the_same_validator():
    case = dict(id="X", repo="r", cutoff="a" * 40, problem="Decide something.", constraints=[])
    ratios = {"history": 4.0, "w1": 4.0, "w2": 4.0}
    idx = {w.id: [dict(block=0, first_unit="a", last_unit="b", concepts=["x"], tensions=[], counterexamples=[], constraints=[], passages=[], summary="")] for w in (W1, W2)}
    run = hierarchical.run_case(case, HIST, [W1, W2], idx, ratios, fake_call, "T")
    stages = [c["stage"] for c in run.calls]
    assert len(run.queries) == 8 and sum(s.startswith("read-") for s in stages) == 8 and stages[-1] == "synth"
    assert len(run.cards) == 1 and run.failure is None
    # index quotes that are not in the unit are dropped, never trusted
    ix = hierarchical.clean_index(dict(constraints=[dict(unit_id="h:0", quote="not in the unit at all")], passages=[dict(unit_id="zz", gist="x")]), HIST, hierarchical.make_blocks(HIST, 4.0)[0])
    assert ix["constraints"] == [] and ix["passages"] == []


def test_rival_cannot_see_the_whole_arm():
    src = (ROOT / "src" / "lantern" / "hierarchical.py").read_text()
    assert "results/ten/runs" not in src and "whole__" not in src and "RUNS" not in src


@pytest.mark.skipif(not (TEN / "manifest.json").exists(), reason="no frozen manifest")
def test_frozen_histories_match_the_manifest_and_constraints_sit_in_them():
    manifest = json.loads((TEN / "manifest.json").read_text())
    cases = {c["id"]: c for c in json.loads((TEN / "cases.json").read_text())}
    assert len(manifest["cases"]) == 6
    for m in manifest["cases"]:
        d = json.loads((TEN / "histories" / f"{m['id']}.json").read_text())
        h = Corpus(d["id"], d["title"], "r", "public-repo", "paragraph", tuple(Unit(u["id"], u["label"], u["section"], u["text"]) for u in d["units"]))
        assert h.sha256 == m["history_sha256"]
        flat = {u.id: " ".join(u.text.split()) for u in h.units}
        for k in cases[m["id"]]["constraints"]:
            assert any(k["quote"] in flat[uid] for uid in k["unit_ids"])
        assert not any("examples/real-session" in u.id for u in h.units)
