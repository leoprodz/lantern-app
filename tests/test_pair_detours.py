from types import SimpleNamespace

from lantern import detours, llm
from lantern.models import Corpus, Unit


def book(key, sections):
    return Corpus(
        key,
        key.title(),
        "local",
        "public-domain",
        "paragraph",
        tuple(
            Unit(f"{key}:{section}:{n}", f"{section} · ¶{n}", section, text)
            for section, rows in sections.items()
            for n, text in enumerate(rows)
        ),
    )


def request(**overrides):
    values = dict(
        question="How do people recognize a disguise?",
        sections=["Memoirs"],
        other_sections=["GEN"],
    )
    values.update(overrides)
    return SimpleNamespace(**values)


def test_pair_detours_are_scoped_and_snap_ranks_them(monkeypatch):
    holmes = book(
        "holmes",
        {
            "Memoirs": [
                "A familiar voice can hide a brother, but hands reveal the disguise.",
                "The gold tooth proves that a stranger is wearing a borrowed name.",
            ],
            "Other": ["This unrelated section must never be offered."],
        },
    )
    genesis = book(
        "bible",
        {
            "GEN": [
                "The voice is Jacob's voice, but the hands are the hands of Esau.",
                "Jacob wore the garment and the family recognized the deception.",
            ],
            "EXO": ["This other section must never be offered."],
        },
    )
    calls = []

    def decide(state, questions, **kwargs):
        calls.append((state, questions, kwargs))
        if "theme" in questions:
            return {"theme": {"choice": "family"}}, None
        assert set(questions) == {"line0", "line1"}
        assert all(
            "Other" not in value
            for task in questions.values()
            for value in task["criteria"].values()
        )
        return {name: {"choice": "0"} for name in questions}, None

    monkeypatch.setattr(llm, "decide", decide)
    cards, state = detours.paired(request(), holmes, genesis)
    assert state == "selected"
    assert cards
    assert calls[0][0] == "How do people recognize a disguise?"
    assert calls[0][1]["theme"]["criteria"]["family"] == "family and loyalty"
    assert calls[1][0] == "How do people recognize a disguise?"
    assert all(card["worlds"] == ["holmes", "bible"] for card in cards)
    assert all(len(card["sources"]) == 2 for card in cards)
    assert all(card["sources"][0]["world"] == "holmes" for card in cards)
    assert all(card["sources"][1]["world"] == "bible" for card in cards)
    for card in cards:
        assert card["sources"][0]["quote"] in holmes.text
        assert card["sources"][1]["quote"] in genesis.text


def test_unrelated_or_invalid_choices_never_turn_into_generic_questions(monkeypatch):
    first = book("one", {"Memoirs": ["The family held a secret for many years."]})
    second = book("two", {"GEN": ["A family can decide to keep a secret."]})
    for response, state in [
        ("none", "unrelated"),
        ("-1", "unavailable"),
        ("23", "unavailable"),
    ]:

        def decide(question, tasks, **kw):
            if "theme" in tasks:
                assert "familia" in tasks["theme"]["criteria"]["family"]
                return {"theme": {"choice": "family"}}, None
            return {"line0": {"choice": "0"}, "line1": {"choice": response}}, None

        monkeypatch.setattr(llm, "decide", decide)
        assert detours.paired(
            request(question="¿Qué oculta la familia?"), first, second
        ) == ([], state)


def test_unavailable_snap_does_not_invent_a_preview(monkeypatch):
    def unavailable(*args, **kwargs):
        raise RuntimeError("offline")

    monkeypatch.setattr(llm, "decide", unavailable)
    first = book("one", {"Memoirs": ["A disguise was often necessary to enter."]})
    second = book("two", {"GEN": ["A clever disguise changed everything here."]})
    assert detours.paired(request(), first, second) == ([], "unavailable")


def test_pair_detours_reject_bad_scope_and_no_shared_world():
    first = book("one", {"A": ["A complete scene about a witness."]})
    second = book("two", {"B": ["B complete scene about a witness."]})
    assert detours.paired(request(sections=["missing"]), first, second) == (
        [],
        "unavailable",
    )
    assert detours.paired(request(), first, first) == ([], "unavailable")


def test_long_paragraph_reveals_the_matching_sentence():
    line = "In the middle of a dream I knew the truth."
    first = book("one", {"A": ["Another thought. " * 45 + line + " A new idea."]})
    assert detours._lines(first, first.units, "¿Sueños?", "dreams")[0]["quote"] == line
    assert not detours._lines(first, first.units, "Justice?", "justice")


def test_reveal_keeps_the_attribution_from_the_original_paragraph():
    text = 'Plato taught that the wise man was free. "A wise man can be happy in a state of slavery."'
    edition = book("other", {"A": [text]})
    line = detours._lines(edition, edition.units, "slavery", "freedom")[0]
    assert line["quote"] == '"A wise man can be happy in a state of slavery."'
    assert line["context"] == text


def test_short_theme_words_are_valid_clues():
    text="Love is the only way to live a good life."
    edition=book("one",{"A":[text]})
    assert detours._lines(edition,edition.units,"¿Amor?","love")[0]["quote"]==text
