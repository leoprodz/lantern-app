from lantern.eval import compare, get_path, render, Result
from lantern.models import Corpus, Unit
from lantern.tribunal import Tribunal


def tiny() -> Corpus:
    return Corpus(
        id="tiny",
        title="Tiny",
        source="memory",
        license="public-domain",
        unit_kind="sentence",
        units=(
            Unit(id="tiny:a1", label="A1", section="A", text="The cat sat."),
            Unit(id="tiny:b1", label="B1", section="B", text="A dog appeared."),
        ),
    )


def test_get_path_walks_dicts_and_lists():
    data = {"evidence": [{"unit_id": "tiny:a1"}], "value": {"count": 2}}
    assert get_path(data, "evidence.0.unit_id") == "tiny:a1"
    assert get_path(data, "value.count") == 2


def test_compare_reports_each_mismatch():
    court = Tribunal(tiny())
    computation = court.run("presence", term="cat")
    assert compare(computation, {"value.count": 1}) == []
    failures = compare(computation, {"value.count": 9, "denominator": 2})
    assert len(failures) == 1 and "value.count" in failures[0]


def test_render_is_deterministic():
    results = [
        Result("a", "presence", "pass", "ok"),
        Result("b", "presence", "fail", "value.count: expected 1, got 2"),
    ]
    assert render(results) == render(results)
    assert "1/2 passed." in render(results)
