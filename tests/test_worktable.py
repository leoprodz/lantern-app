"""Offline tests for the Worktable. A fake model client stands in for the API."""

import json
from types import SimpleNamespace

import pytest

from lantern import explore, llm, worktable
from lantern.models import Corpus, Unit

USER = (
    "The lamp on my desk burns down faster than the story I keep trying to tell about my "
    "grandmother. She kept every receipt in a biscuit tin and read them aloud like letters. "
    "I cannot decide whether the tin is the subject or only the way in to it, and the scene "
    "keeps going soft when I try to describe the smell of the kitchen."
)
USER_QUOTE = "She kept every receipt in a biscuit tin and read them aloud like letters."


def corpus():
    units = (
        Unit("w.1", "Law 1", "Laws", "If a man owes a debt, the tablet of the debt shall be read before the elders."),
        Unit("w.2", "Law 2", "Laws", "If the elders cannot read the tablet, the debt is forgiven in the presence of the god."),
        Unit("w.3", "Law 3", "Laws", "The field shall be measured again at the end of every third year by the king's surveyor."),
    )
    return Corpus("hammurabi", "Code of Hammurabi", "test", "public-domain", "paragraph", units)


def corpus2():
    units = (
        Unit("x.1", "Book 1", "Trade", "The merchant weighed every coin twice and spoke the sum aloud to the whole market."),
        Unit("x.2", "Book 2", "Trade", "A ledger that no one reads is only paper, and the debt it records is not yet a debt."),
    )
    return Corpus("merchant", "The Merchant's Book", "test", "public-domain", "paragraph", units)


def both():
    return [corpus(), corpus2()]


def card(**over):
    base = dict(
        pairing="Both treat a written record as something that must be read aloud to be binding.",
        user_quote=USER_QUOTE,
        world1_quote=dict(unit_id="w.1", quote="the tablet of the debt shall be read before the elders"),
        world2_quote=dict(unit_id="x.1", quote="spoke the sum aloud to the whole market"),
        breaks=dict(unit_id="w.3", quote="measured again at the end of every third year"),
        question="What does your grandmother's reading give the receipts that a silent archive would not?",
        moves=["Invert it: let the listener keep the tin.", "Shrink it to one receipt.", "Remove the grandmother and keep the voice."],
    )
    return {**base, **over}


def fake_chat(cards, tokens=1234):
    def chat(model, messages, **kw):
        fake_chat.messages = messages
        usage = llm.Usage(prompt_tokens=tokens, completion_tokens=50, total_tokens=tokens + 50, latency_s=1.5)
        return llm.Reply(text=json.dumps({"cards": cards}), usage=usage, model=model)

    return chat


def test_user_and_work_quotes_are_verified_and_labelled(monkeypatch):
    monkeypatch.setattr(llm, "chat", fake_chat([card()]))
    result = worktable.run(USER, both())
    assert result["dropped"] == 0 and len(result["cards"]) == 1
    kept = result["cards"][0]
    assert kept["user_quote"]["quote"] == USER_QUOTE
    assert kept["user_quote"]["source"].startswith("Your text, characters")
    assert kept["world1_quote"]["title"] == "Code of Hammurabi"
    assert kept["breaks"]["label"] == "Law 3"
    assert kept["world2_quote"]["title"] == "The Merchant's Book"
    assert 0 <= kept["user_quote"]["position_pct"] <= 100 and kept["breaks"]["position_pct"] > 0
    assert result["tokens"] == 1234 and result["seconds"] == 1.5
    sent = fake_chat.messages[1]["content"]
    assert USER in sent and "[w.2]" in sent and "[x.2]" in sent  # text and both whole works in one request


@pytest.mark.parametrize(
    "bad",
    [
        card(user_quote="She kept every receipt in a shoebox and read them aloud."),
        card(world1_quote=dict(unit_id="w.1", quote="the tablet of the debt shall be burned before the elders")),
        card(world2_quote=dict(unit_id="x.1", quote="the merchant counted nothing at all today")),
        card(world2_quote=dict(unit_id="w.2", quote="the debt is forgiven in the presence of the god")),
        card(breaks=dict(unit_id="w.1", quote="the tablet of the debt shall be read before")),
        card(question="Say what your grandmother's reading gives the receipts."),
        card(moves=["only one"]),
    ],
)
def test_card_with_a_bad_quote_or_shape_is_dropped(monkeypatch, bad):
    other = card(
        question="What would change if the elders were the ones who could not read?",
        user_quote="I cannot decide whether the tin is the subject or only the way in to it",
    )
    monkeypatch.setattr(llm, "chat", fake_chat([bad, other]))
    result = worktable.run(USER, both())
    assert result["dropped"] == 1 and len(result["cards"]) == 1
    assert result["cards"][0]["question"] == other["question"]


def test_too_short_input_is_refused_before_any_model_call(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("the model must not be called")

    monkeypatch.setattr(llm, "chat", boom)
    with pytest.raises(worktable.WorktableError):
        worktable.run("too short", both())
    with pytest.raises(worktable.WorktableError):
        worktable.check_input("x" * (worktable.MAX_CHARS + 1))


def test_endpoint_refuses_short_text_with_422():
    with pytest.raises(explore.HTTPException) as error:
        explore.worktable_run(explore.WorktableRequest(text="short", works=["holmes", "darwin"]))
    assert error.value.status_code == 422


def test_live_reads_off_returns_paused_message_and_the_example(monkeypatch):
    monkeypatch.setenv("LANTERN_LIVE_READS", "0")
    monkeypatch.setattr(explore, "billing_tripped", False)
    monkeypatch.setattr(explore, "worktable_example", lambda: {"cards": [], "note": "saved"})
    monkeypatch.setattr(llm, "chat", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no model call")))
    with pytest.raises(explore.HTTPException) as error:
        explore.worktable_run(explore.WorktableRequest(text=USER, works=["holmes", "darwin"]))
    detail = error.value.detail
    assert error.value.status_code == 503
    assert detail["live"] is False and "paused" in detail["message"]
    assert detail["example"]["note"] == "saved"


def test_endpoint_end_to_end_with_fake_client(monkeypatch):
    monkeypatch.delenv("LANTERN_LIVE_READS", raising=False)
    monkeypatch.setattr(explore, "billing_tripped", False)
    monkeypatch.setattr(explore, "jobs", {})
    monkeypatch.setattr(explore, "starts", explore.deque())
    monkeypatch.setattr(explore, "worktable_busy", False)
    monkeypatch.setattr(explore, "edition", lambda key: {"holmes": corpus(), "darwin": corpus2()}[key])
    monkeypatch.setattr(llm, "chat", fake_chat([card()]))
    result = explore.worktable_run(explore.WorktableRequest(text=USER, works=["holmes", "darwin"]))
    assert len(result["cards"]) == 1 and result["tokens"] == 1234
    assert explore.worktable_busy is False


def test_surprise_is_deterministic_and_avoids_the_usual():
    pick = worktable.surprise("abc123", explore.CATALOG)
    assert pick == worktable.surprise("abc123", explore.CATALOG)
    a, b = pick
    assert a != b and explore.CATALOG[a]["category"] != explore.CATALOG[b]["category"]
    assert all(explore.CATALOG[k]["tokens"] >= worktable.LARGE_TOKENS for k in pick)


def test_worktable_page_serves_and_front_page_links_to_it():
    assert "Read them together" in explore.worktable_page()
    assert "Bring your own material" in explore.shelf_page()


def test_own_worlds_cli(tmp_path, monkeypatch, capsys):
    """Bring your own two worlds: folders in, cards out, quotes cite file names. Stubbed client."""
    from lantern import cli

    w1, w2 = tmp_path / "lab", tmp_path / "other"
    (w1 / "notes").mkdir(parents=True)
    w2.mkdir()
    (w1 / "notes" / "b.md").write_text("Second file.\n\nThe tablet of the debt shall be read before the elders.", encoding="utf-8")
    (w1 / "a.txt").write_text("First file opens here.", encoding="utf-8")
    (w1 / "skip.pdf").write_text("ignored", encoding="utf-8")
    (w2 / "c.md").write_text("The merchant weighed every coin twice and spoke the sum aloud to the whole market.", encoding="utf-8")
    obj = tmp_path / "q.txt"
    obj.write_text(USER, encoding="utf-8")
    seen = {}

    def fake_chat(model, messages, **kw):
        seen["prompt"] = messages[1]["content"]
        body = json.dumps(dict(cards=[card(
            world1_quote=dict(unit_id="world1/notes/b.md:2", quote="tablet of the debt shall be read before the elders"),
            world2_quote=dict(unit_id="world2/c.md:1", quote="spoke the sum aloud to the whole market"),
            breaks=dict(unit_id="world1/a.txt:1", quote="First file opens here."),
        )]))
        return SimpleNamespace(text=body, usage=SimpleNamespace(prompt_tokens=123, latency_s=0.1))

    monkeypatch.setattr(llm, "chat", fake_chat)
    code = cli.main(["worktable", "--object", str(obj), "--world1", str(w1), "--world2", str(w2), "--json"])
    assert code == 0
    out = capsys.readouterr().out
    assert "about" in out and "tokens" in out
    result = json.loads(out[out.index("{"):])
    assert len(result["cards"]) == 1, result["dropped_reasons"]
    assert result["cards"][0]["world1_quote"]["label"] == "notes/b.md paragraph 2"
    assert seen["prompt"].index("[world1/a.txt:1]") < seen["prompt"].index("[world1/notes/b.md:1]")
    assert "ignored" not in seen["prompt"]
    assert cli.main(["worktable", "--object", str(obj), "--world1", str(w1), "--world2", str(w2), "--dry-run"]) == 0
