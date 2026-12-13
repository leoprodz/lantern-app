import json
import pytest
from lantern import llm, overlap
from lantern.models import Corpus, Unit


def book(k):
    return Corpus(
        k,
        k,
        "local",
        "test",
        "text",
        tuple(Unit(k + str(i), k, k, "Text of " + k + str(i)) for i in range(2)),
    )


@pytest.mark.parametrize(
    "ids,ok",
    [
        (("a0", "b0", "a1"), True),
        (("a0", "a1", "b0"), False),
        (("a0", "x0", "b1"), False),
        (("b0", "a1", "a0"), False),
    ],
)
def test_pair_requires_verified_scenes_in_both_editions(monkeypatch, ids, ok):
    def chat(model, messages, **kw):
        assert model == llm.SAVANT
        assert all(
            "Text of " + k in messages[-1]["content"] for k in ("a0", "a1", "b0", "b1")
        )
        return llm.Reply(
            json.dumps(
                dict(
                    items=[
                        dict(
                            kind="parallel",
                            question="Why?",
                            challenge="Complication",
                            next="Next?",
                            idea="Two texts",
                            sources=[
                                dict(unit_id=i, quote="Text of " + i) for i in ids
                            ],
                        )
                    ]
                )
            ),
            llm.Usage(10, 1, 11, 1),
            model,
        )

    monkeypatch.setattr(llm, "chat", chat)
    monkeypatch.setattr(
        overlap,
        "edit",
        lambda evidence, items, question: (
            items,
            type("Review", (), {"usage": llm.Usage(4, 1, 5, 0.1)})(),
        ),
    )
    answer = overlap.discover(book("a"), book("b"), "What connects them?")
    assert bool(answer) == ok
    if ok:
        assert [s["world"] for s in answer["sources"]] == ["a", "b", "a"]


def test_joint_rejects_ambiguous_ids():
    with pytest.raises(ValueError):
        overlap.Evidence.of(book("a"), book("a"))


def test_question_specific_detours(monkeypatch):
    from lantern import explore

    monkeypatch.setattr(
        llm, "decide", lambda *a, **k: ({"detour": {"choice": "1"}}, None)
    )
    r = explore.Request(question="how does Jesus see friendship?", world="bible")
    job = {}
    explore.suggestions(r, job)
    assert job["detours"][0]["unit_id"] == "bible:mat:26:50"
    for card in job["detours"]:
        assert card["quote"] in explore.passage("bible", card["unit_id"])["text"]
    r.sections = [explore.passage("bible", "bible:jhn:15:13")["section"]]
    explore.suggestions(r, job)
    assert all(c["unit_id"].startswith("bible:jhn:") for c in job["detours"])


def test_pair_input_restrictions():
    from lantern import explore

    for other in ["holmes", "../secret", ""]:
        with pytest.raises(explore.HTTPException):
            explore.start(explore.Request(world="holmes", question="Why?", other=other))


def test_darwin_bible_in_both_orders(monkeypatch):
    from lantern import explore
    from types import SimpleNamespace

    started = []
    monkeypatch.setattr(explore, "jobs", {})
    monkeypatch.setattr(explore, "starts", explore.deque())
    monkeypatch.setattr(
        explore.threading,
        "Thread",
        lambda target, args, daemon: SimpleNamespace(
            start=lambda: started.append(target)
        ),
    )
    for first, second in [("bible", "darwin"), ("darwin", "bible")]:
        r = explore.Request(world=first, other=second, question="Which patterns recur?")
        token = explore.start(r)
        assert token["id"] and len(started) == 2
        explore.jobs.clear()
        started.clear()
        r.sections = [explore.edition(first).sections[0]]
        r.other_sections = [explore.edition(second).sections[1]]

        def check(a, b, q):
            assert (
                list(a.sections) == r.sections and list(b.sections) == r.other_sections
            )
            return dict(status="ready")

        monkeypatch.setattr(overlap, "discover", check)
        job = {}
        explore.read(r, job)
        assert job["status"] == "ready"
        r.other_sections = ["private"]
        with pytest.raises(explore.HTTPException):
            explore.start(r)
