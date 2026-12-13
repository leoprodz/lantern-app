import pytest

from lantern.models import Corpus, Unit
from lantern.questions import build_menu, from_text, mine, rank
from lantern.tribunal import Tribunal


@pytest.fixture()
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


@pytest.fixture()
def court(tiny) -> Tribunal:
    return Tribunal(tiny)


def test_mine_is_deterministic_and_deduplicated(court):
    first = mine(court, limit=50)
    second = mine(court, limit=50)
    assert first == second
    keys = [(c["family"], tuple(sorted(c["params"].items()))) for c in first]
    assert len(keys) == len(set(keys))


def test_rank_gates_out_trivial_probes(court):
    deck = rank(court, snap=False)
    assert deck
    for question in deck:
        computation = court.run(question.family, **question.params)
        assert computation.value
    families = {q.family for q in deck}
    assert "presence" in families


def test_every_offered_question_can_be_answered(court):
    deck = rank(court, snap=False)
    for question in deck:
        court.run(question.family, **question.params)  # must not raise


def test_build_menu_takes_the_top_n(court):
    assert len(build_menu(court, n=2, snap=False)) == 2


def test_from_text_types_with_corpus_vocabulary(court):
    one = from_text(court, "how many cat are there")
    assert one.family == "presence" and one.params == {"term": "cat"}
    two = from_text(court, "do cat and dog ever meet")
    assert two.family == "cooccurrence" and two.params == {"a": "cat", "b": "dog"}
    quoted = from_text(court, "where is 'cat' missing")
    assert quoted.family == "absence" and quoted.params == {"term": "cat"}
    hinted = from_text(court, "when does whale enter")
    assert hinted.family == "first_last" and hinted.params == {"term": "whale"}
    none = from_text(court, "what is love")
    assert none.family == "open"


def test_accents_normalize_to_ascii_tokens():
    from lantern.index import term_tokens

    assert term_tokens("Jesús") == ["jesus"]
    assert term_tokens("tecnología") == ["tecnologia"]


def test_one_letter_tokens_are_never_terms(court):
    # 'Jesús' used to split into 'jes' + 's', and 's' exists in the corpus.
    question = from_text(court, "¿Cómo vería Jesús la tecnología de hoy?")
    assert question.params.get("term") != "s"


def test_classify_clamps_a_family_with_missing_terms(court, monkeypatch):
    from lantern import llm
    from lantern.questions import classify

    def fake_decide(state, questions):
        usage = llm.Usage(10, 0, 10, 0.1)
        return (
            {
                "family": {"type": "choice", "choice": "cooccurrence"},
                "language": {"type": "choice", "choice": "es"},
            },
            usage,
        )

    monkeypatch.setattr(llm, "decide", fake_decide)
    intent = classify(court, "¿los gatos? cat")
    assert intent["family"] == "presence"  # only one known term, cooccurrence impossible
    assert intent["language"] == "es"
    assert intent["terms"] == ["cat"]


def test_from_text_uses_the_intent(court):
    intent = {"family": "absence", "terms": ["cat"], "language": "en"}
    question = from_text(court, "where is cat missing", intent=intent)
    assert question.family == "absence" and question.params == {"term": "cat"}
