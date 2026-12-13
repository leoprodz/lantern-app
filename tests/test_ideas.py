from itertools import combinations
import pytest
from fastapi import HTTPException
from lantern import explore as e, ideas, catalog


def test_all_ideas():
    bank = ideas.bank(e.ROOT)
    assert set(bank["books"]) == set(e.CATALOG)
    for key, row in e.CATALOG.items():
        cards = bank["books"][key]["cards"]
        assert list(cards) == row["sections"]
        units = {u.id: u.section for u in catalog.load(row).units}
        for part, card in cards.items():
            assert units[card["unit"]] == part
    for x, y in combinations(e.CATALOG, 2):
        qs = e.question_ideas(x, y)["questions"]
        assert qs == e.question_ideas(y, x)["questions"]
        assert len(set(qs)) == 3 and all(
            q.endswith("?") and len(q.split()) <= 18 for q in qs
        )


def test_parts():
    for (x, a), (y, b) in ideas.FEATURES:
        assert e.question_ideas(x, y)["questions"] == ideas.FEATURES[((x, a), (y, b))]
    assert "coat" in e.question_ideas("holmes", "bible", "3", "0")["questions"][0]
    assert "coat" not in str(e.question_ideas("holmes", "bible", "3", "1"))
    for args in [
        ("bible", "bible"),
        ("none", "bible"),
        ("bible", "holmes", "-1"),
        ("bible", "holmes", "0", "6"),
    ]:
        with pytest.raises(HTTPException):
            e.question_ideas(*args)


def test_pick(monkeypatch):
    calls = []
    monkeypatch.setattr(ideas, "_cache", ideas.OrderedDict())
    monkeypatch.setattr(ideas, "_calls", ideas.deque())

    def choose(*args, **kw):
        calls.append(args)
        if len(calls) == 3:
            raise RuntimeError()
        return {"pick": {"choice": "1" if len(calls) == 1 else "skip"}}, None

    monkeypatch.setattr(ideas.llm, "decide", choose)
    assert e.pick_idea("bible", "holmes", "1,0", "3")["pick"] == 1
    assert e.pick_idea("holmes", "bible", "3", "0,1")["pick"] == 1
    assert len(calls) == 1
    assert e.pick_idea("holmes", "bible", "3", "0")["pick"] is None
    assert e.pick_idea("holmes", "bible", "2", "0")["pick"] is None
    assert len(calls) == 3
