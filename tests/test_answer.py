from lantern.answer import probe, verify
from lantern.models import Corpus, Unit
from lantern.tribunal import Tribunal


def tiny() -> Corpus:
    texts = [
        ("A", "The cat sat on the mat."),
        ("A", "The cat ate."),
        ("A", "A dog appeared."),
        ("B", "The cat returned with a whale."),
        ("B", "Nothing here."),
        ("B", "The whale sang."),
    ]
    return Corpus(
        id="tiny",
        title="Tiny",
        source="memory",
        license="public-domain",
        unit_kind="sentence",
        units=tuple(
            Unit(id=f"tiny:u{i}", label=f"U{i}", section=section, text=text)
            for i, (section, text) in enumerate(texts)
        ),
    )


def test_exact_quote_is_kept_and_the_number_is_recomputed():
    court = Tribunal(tiny())
    good, computation, reasons = verify(
        court,
        probe("presence", term="cat"),
        {"citations": [{"unit_id": "tiny:u0", "quote": "The cat sat on the mat."}]},
    )
    assert [c["unit_id"] for c in good] == ["tiny:u0"]
    assert computation is not None and computation.value["count"] == 3
    assert not any(r.startswith("citation rejected") for r in reasons)


def test_paraphrased_quote_is_rejected():
    court = Tribunal(tiny())
    good, _, reasons = verify(
        court,
        probe("presence", term="cat"),
        {"citations": [{"unit_id": "tiny:u0", "quote": "The feline rested on the rug."}]},
    )
    assert good == []
    assert any("quote not in" in r for r in reasons)


def test_unknown_unit_is_rejected():
    court = Tribunal(tiny())
    good, _, reasons = verify(
        court,
        probe("presence", term="cat"),
        {"citations": [{"unit_id": "tiny:zzz", "quote": "The cat sat on the mat."}]},
    )
    assert good == []
    assert any("unknown unit" in r for r in reasons)


def test_shortened_unit_id_is_repaired_and_the_quote_still_verified():
    court = Tribunal(tiny())
    good, _, reasons = verify(
        court,
        probe("presence", term="cat"),
        {"citations": [{"unit_id": "u0", "quote": "The cat sat on the mat."}]},
    )
    assert [c["unit_id"] for c in good] == ["tiny:u0"]
    assert any("normalized" in r for r in reasons)


def test_shortened_id_with_a_bad_quote_is_still_rejected():
    court = Tribunal(tiny())
    good, _, reasons = verify(
        court,
        probe("presence", term="cat"),
        {"citations": [{"unit_id": "u0", "quote": "The feline rested."}]},
    )
    assert good == []
    assert any("quote not in" in r for r in reasons)


def test_open_question_has_no_computation():
    court = Tribunal(tiny())
    good, computation, reasons = verify(
        court,
        probe("open", text="Why cats?"),
        {"citations": [{"unit_id": "tiny:u0", "quote": "The cat sat on the mat."}]},
    )
    assert good
    assert computation is None
    assert any("open question" in r for r in reasons)
