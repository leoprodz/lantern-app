import pytest

from lantern.models import Corpus, Unit
from lantern.tribunal import Tribunal, naive_count


@pytest.fixture()
def tiny() -> Corpus:
    return Corpus(
        id="tiny",
        title="Tiny",
        source="memory",
        license="public-domain",
        unit_kind="sentence",
        units=(
            Unit(id="tiny:a1", label="A1", section="A", text="The cat sat on the mat."),
            Unit(id="tiny:a2", label="A2", section="A", text="A dog appeared."),
            Unit(id="tiny:b1", label="B1", section="B", text="The cat returned."),
            Unit(id="tiny:b2", label="B2", section="B", text="Nothing here."),
        ),
    )


@pytest.fixture()
def court(tiny) -> Tribunal:
    return Tribunal(tiny)


def test_presence_counts_with_breakdown(court):
    result = court.run("presence", term="cat")
    assert result.value["count"] == 2
    assert result.breakdown == {"A": 1, "B": 1}
    assert result.denominator == 4
    assert sum(result.breakdown.values()) == result.value["count"]
    assert [e.unit_id for e in result.evidence] == ["tiny:a1", "tiny:b1"]


def test_absence_names_where_it_is_missing(court):
    result = court.run("absence", term="dog")
    assert result.value["present_in"] == ["A"]
    assert result.value["missing_in"] == ["B"]
    assert result.denominator == 2


def test_first_last_span(court):
    result = court.run("first_last", term="cat")
    assert result.value["first"] == "tiny:a1"
    assert result.value["last"] == "tiny:b1"
    assert result.value["span_units"] == 2


def test_rarity_of_one_term(court):
    assert court.run("rarity", term="appeared").value["rare"] is True
    assert court.run("rarity", term="cat").value["rare"] is False
    listed = court.run("rarity")
    assert "appeared" in listed.value["rare_terms"]
    assert "the" not in listed.value["rare_terms"]


def test_cooccurrence(court):
    result = court.run("cooccurrence", a="cat", b="dog")
    assert result.value == {
        "a": "cat",
        "b": "dog",
        "both": 0,
        "only_a": 2,
        "only_b": 1,
    }
    assert result.denominator == 3


def test_contradiction_verifies_quotes_and_labels_the_claim(court):
    result = court.run(
        "contradiction",
        quote_a="The cat sat on the mat.",
        quote_b="The cat returned.",
    )
    assert result.value["quote_a_unit"] == "tiny:a1"
    assert result.value["quote_b_unit"] == "tiny:b1"
    assert result.value["same_entity"] is True
    assert result.value["conflict"] == "model_claim"


def test_contradiction_rejects_a_quote_that_does_not_exist(court):
    with pytest.raises(ValueError, match="quote not found"):
        court.run("contradiction", quote_a="The cat flew to Mars.", quote_b="The cat returned.")


def test_family_requires_a_term(court):
    with pytest.raises(ValueError, match="needs a term"):
        court.run("presence", term=" ")


def test_unknown_family(court):
    with pytest.raises(ValueError, match="unknown family"):
        court.run("vibes")


def test_naive_baseline_agrees_with_the_index(tiny):
    court = Tribunal(tiny)
    for term in ("cat", "dog", "the", "nothing here", "zebra"):
        assert court.index.count(term) == naive_count(tiny, term), term
