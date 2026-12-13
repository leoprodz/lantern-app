import json
import pytest
from lantern import collision, llm, explore
from lantern.models import Corpus, Unit


def edition(key):
    return Corpus(
        key,
        key,
        "test",
        "test",
        "text",
        tuple(
            Unit(f"{key}{i}", str(i), key, f"This exact passage {key}{i}.")
            for i in range(5)
        ),
    )


def lead(i):
    return dict(
        question=f"Why {i}?",
        idea="Something worth asking",
        challenge="This complicates it",
        next="Which rule changes?",
        kind="exception",
        sources=[
            dict(unit_id=k, quote=f"This exact passage {k}.")
            for k in [f"a{i}", f"b{i}", f"a{i + 1}"]
        ],
    )


def verify(rows):
    return collision.validate(
        collision.Evidence.of(edition("a"), edition("b")),
        json.dumps(dict(items=rows)),
        250,
        10,
    )


def test_bad_sibling_does_not_hide_others():
    fake = lead(1)
    fake["sources"][2]["quote"] = "Invented quotation"
    keep, errors = verify([lead(0), fake, lead(2), lead(2), None])
    assert len(keep) == 2 and sum(errors.values()) == 3 and errors["span mismatch"] == 1
    assert keep[0]["id"] == verify([lead(0)])[0][0]["id"]


@pytest.mark.parametrize("text", ["", "[1]", '{"items": [', '{"items": "x"}'])
def test_never_salvage_truncated_output(text):
    assert not collision.validate(
        collision.Evidence.of(edition("a"), edition("b")), text, 10, 5
    )[0]


def test_reject_duplicate_and_restricted_passages():
    row = lead(0)
    row["sources"][2] = row["sources"][0]
    assert not verify([row])[0]
    assert not verify([lead(4)])[0]
    assert len(verify([lead(0), lead(1)])[0]) == 1


def test_routing_has_offline_fallback_and_no_self_links(monkeypatch):
    a, b = verify([lead(0), lead(2)])[0]
    c = dict(b, id="new", worlds=["b", "c"])

    def offline(*a, **k):
        raise RuntimeError("offline")

    monkeypatch.setattr(llm, "decide", offline)
    collision.connect([a, b, c])
    assert a["related"] == ["new"] and a["routing"] == "local"
    monkeypatch.setattr(
        llm, "decide", lambda *a, **k: ({"follow": {"choice": "1"}}, None)
    )
    collision.connect([a, b, c])
    assert c["routing"] == "snap" and c["related"][0] == b["id"]


def test_published_collection_resolves_and_is_connected():
    data = explore.discoveries()
    ids = {i["id"]: i for i in data["items"]}
    assert len(ids) == len(data["items"]) and len(ids) > 1
    assert set(data["entries"].values()) <= ids.keys()
    assert "holmes/0" in data["entries"]
    for w, version in data["versions"].items():
        assert explore.edition(w).sha256 == version
    for item in ids.values():
        pair = item["worlds"]
        assert item["related"] and item["tokens"] > 0
        for target in item["related"]:
            assert len(set(pair) & set(ids[target]["worlds"])) == 1
        checked = collision.Evidence.of(*map(explore.edition, pair)).verify(
            item, item["tokens"]
        )
        assert checked["sources"] == item["sources"] and checked["id"] == item["id"]
        if "sections" in item:
            scopes = dict(zip(pair, item["sections"], strict=True))
            for source in item["sources"]:
                world = source["world"]
                index = explore.positions(world)[source["unit_id"]]
                assert explore.edition(world).units[index].section in scopes[world]


def test_live_cross_reviews_only_a_grounded_lead_and_preserves_its_sources(monkeypatch):
    from lantern.overlap import discover

    bad = lead(1)
    bad["sources"][2]["quote"] = "This is not in the text."
    calls = []

    def chat(model, messages, **kwargs):
        calls.append(model)
        if len(calls) == 2:
            drafts = json.loads(messages[-1]["content"])["drafts"]
            assert len(drafts) == 1 and len(drafts[0]["scenes"]) == 3
            return llm.Reply(
                json.dumps(
                    dict(
                        edits=[
                            dict(
                                id=drafts[0]["id"],
                                idea="Edited",
                                challenge="But what if",
                                next="What next?",
                                sources=[],
                            )
                        ]
                    )
                ),
                llm.Usage(44, 10, 54, 0.5),
                model,
            )
        return llm.Reply(
            json.dumps({"items": [lead(0), bad, lead(2)]}),
            llm.Usage(66, 10, 76, 0.5),
            model,
        )

    monkeypatch.setattr(llm, "chat", chat)
    data = discover(edition("a"), edition("b"), "What happens?")
    assert calls == [llm.SAVANT] * 2 and len(data["items"]) == 1
    assert data["sources"] == data["items"][0]["sources"]
    assert (
        data["items"][0]["tokens"] == 66
        and data["idea"] == "Edited"
        and len(data["sources"]) == 3
    )


@pytest.mark.parametrize("mode", ["unknown", "duplicate", "statement", "clean"])
def test_editor_cannot_redirect_or_duplicate_a_reading(monkeypatch, mode):
    ev = collision.Evidence.of(edition("a"), edition("b"))
    original = ev.verify(lead(0), 42)

    def chat(model, messages, **kwargs):
        row = dict(
            id="bad" if mode == "unknown" else original["id"],
            idea="Diferencia: Check the timing.",
            challenge="El tercer pasaje: Someone arrived early.",
            next="Think again." if mode == "statement" else "Who arrived first?",
            sources=[],
        )
        return llm.Reply(
            json.dumps(dict(edits=[row] * (2 if mode == "duplicate" else 1))),
            llm.Usage(1, 1, 2, 0.1),
            model,
        )

    monkeypatch.setattr(llm, "chat", chat)
    results, _ = collision.edit(ev, [original], "What happened?")
    if mode != "clean":
        assert not results
    else:
        assert results[0]["idea"] == "Check the timing."
        assert results[0]["challenge"] == "Someone arrived early."
        assert results[0]["sources"] == original["sources"]


@pytest.mark.parametrize("repair_ok", [True, False])
def test_forced_choice_gets_one_bounded_repair(monkeypatch, repair_ok):
    ev = collision.Evidence.of(edition("a"), edition("b"))
    original = ev.verify(lead(0), 42)
    forced = (
        "¿Qué harías tú al ver la túnica: preguntar quién la trajo o creer a la fiera?"
    )
    responses = iter(
        [
            dict(edits=[dict(original, next=forced)]),
            dict(
                challenge="A closer look.",
                next="¿Qué buscarías en la túnica?" if repair_ok else forced,
                idea="Changed",
                sources=[],
            ),
        ]
    )
    monkeypatch.setattr(
        llm,
        "chat",
        lambda model, *args, **kw: llm.Reply(
            json.dumps(next(responses)), llm.Usage(21, 1, 22, 1), model
        ),
    )
    results, _ = collision.edit(ev, [original], "¿Cómo se descubren las cosas?")
    assert bool(results) == repair_ok
    if repair_ok:
        assert results[0]["sources"] == original["sources"]
        assert results[0]["idea"] == original["idea"]
        assert results[0]["next"] == "¿Qué buscarías en la túnica?"
