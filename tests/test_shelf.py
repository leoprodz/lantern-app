"""Offline tests for the shelf: routes, card validation, tolerant reach merge."""

import json

import pytest

from lantern import explore, shelf


def test_routes_serve_the_shelf_and_keep_the_old_pages():
    page = explore.first_screen()
    assert page == explore.shelf_page()
    assert "Ideas you didn't know to look for." in page
    assert "SHELF_STYLES" not in page and "SHELF_SCRIPT" not in page
    assert "<script src" not in page and "https://" not in page
    assert "Follow this question" in page and "/trail" in page
    assert "One clue at a time" in explore.trail()  # /trail untouched
    assert "Follow an idea anywhere" in explore.home()  # earlier home still reachable


def test_shelf_cards_from_real_files_are_valid():
    cards = explore.shelf_cards()["cards"]
    assert cards
    ids = [c["id"] for c in cards]
    assert len(ids) == len(set(ids))
    for c in cards:
        assert isinstance(c["tokens"], int) and c["tokens"] > 0
        assert c["sources"]
        for s in c["sources"]:
            assert s["quote"].strip() and s["unit_id"]
        if c["follow"]:
            assert c["follow"]["world"] in explore.CATALOG
            assert c["follow"]["other"] in explore.CATALOG
            assert c["follow"]["question"]


def test_quotes_are_exact_spans_of_the_edition():
    norm = lambda t: " ".join(t.split())
    for c in explore.shelf_cards()["cards"]:
        for s in c["sources"]:
            if s.get("world") not in explore.CATALOG:
                continue
            i = explore.positions(s["world"]).get(s["unit_id"])
            assert i is not None, s
            assert s["quote"] in norm(explore.edition(s["world"]).units[i].text)


def item(**kw):
    base = dict(
        id="x1",
        question="Q?",
        idea="I",
        challenge="C",
        next="N?",
        tokens=123,
        worlds=["a", "b"],
        sources=[
            dict(unit_id="a.1", world="a", label="A 1", quote="one"),
            dict(unit_id="b.1", world="b", label="B 1", quote="two"),
            dict(unit_id="a.2", world="a", label="A 2", quote="three"),
        ],
    )
    return base | kw


TITLES = {"a": "Book A", "b": "Book B"}


def test_card_omits_what_is_missing_and_never_invents():
    c = shelf.card(item(challenge="", next="", fields={"a": "physics"}), TITLES, {})
    assert c["challenge"] == "" and c["next"] == "" and c["follow"] is None
    assert c["fields"] == ["physics"]  # no label invented for work b
    assert "reach" not in c
    assert shelf.card(item(tokens="many"), TITLES, {}) is None
    assert shelf.card(item(sources=[dict(unit_id="a.1", quote="  ")]), TITLES, {}) is None


def test_reach_merge_tolerates_missing_and_broken_files(tmp_path):
    assert shelf.reach_index(tmp_path / "none.json") == {}
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    assert shelf.reach_index(bad) == {}
    bad.write_text(json.dumps({"records": [{"ids": ["a.1"]}, 5]}))
    assert shelf.reach_index(bad) == {}


def test_reach_merge_picks_data_up_when_the_file_appears(tmp_path):
    side = dict(kw_quote=40, kw_unit=7, n_units=1000)
    rec = dict(
        ids=["a.1", "b.1", "a.2"],
        main_pair=[0, 1],
        pairs=[dict(pair=[0, 1], a_to_b=side, b_to_a=dict(side, kw_unit=900), best_meaning=12)],
    )
    path = tmp_path / "reach.json"
    assert shelf.reach_index(path) == {}
    path.write_text(json.dumps({"records": [rec]}))
    reach = shelf.reach_index(path)
    c = shelf.card(item(), TITLES, reach)
    assert c["reach"] == {"keyword": 7, "passages": 1000, "meaning": 12}


def test_build_reads_dec13_file_when_present(tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "discoveries-dec13.json").write_text(json.dumps({"items": [item()]}))
    assert shelf.build(tmp_path, TITLES, tmp_path / "no.json")["cards"][0]["id"] == "x1"
    assert shelf.build(tmp_path / "empty", TITLES)["cards"] == []


def test_map_has_one_arc_per_pair_of_works_in_the_data():
    from itertools import combinations

    data = explore.shelf_cards()
    expected = sum(
        len(list(combinations(dict.fromkeys(s["world"] for s in c["sources"]), 2)))
        for c in data["cards"]
    )
    m = data["map"]
    assert len(m["arcs"]) == expected > 0
    ids = {n["id"] for n in m["nodes"]}
    assert all(a["a"] in ids and a["b"] in ids for a in m["arcs"])
    assert all(n["title"] for n in m["nodes"])  # no invented labels


def test_map_depth_comes_only_from_reach_data():
    cards = [shelf.card(item(), TITLES, {}), shelf.card(item(id="x2"), TITLES, {("a.1", "b.1", "a.2"): {"keyword": 10, "passages": 100}})]
    arcs = shelf.graph(cards)["arcs"]
    assert [a["depth"] for a in arcs] == [None, 0.5]
    three = item(
        id="x3",
        worlds=["a", "b", "c"],
        sources=[dict(unit_id=f"{w}.1", world=w, label=w, quote="q") for w in "abc"],
    )
    g = shelf.graph([shelf.card(three, TITLES | {"c": "Book C"}, {})])
    assert len(g["arcs"]) == 3  # three works: an arc between each pair


def test_curation_rule_flags_alone_do_not_hide(tmp_path):
    (tmp_path / "data").mkdir()
    good = dict(surprise=4, checkable=4, challenge=4)
    items = [
        item(id="ok"),
        item(id="translator", ratings=good | {"flags": ["translator-wording (Giles)", "famous-passage"]}),
        item(id="care", ratings=good | {"flags": ["living-religion-care"]}),
        item(id="low", ratings=dict(surprise=3, checkable=3, challenge=3, flags=[])),  # total 9
        item(id="edge", ratings=dict(surprise=4, checkable=3, challenge=3, flags=[])),  # total 10 stays
        item(id="stereotype", ratings=good | {"flags": ["dated-ethnic-stereotype-care"]}),
        item(id="origin", ratings=good | {"flags": ["religion-origin-care"]}),
        item(id="hid", hidden=True),
        item(id="listed"),
    ]
    (tmp_path / "data" / "discoveries-dec13.json").write_text(json.dumps({"items": items}))
    (tmp_path / "data" / "shelf-hidden.json").write_text(json.dumps(["listed"]))
    data = shelf.build(tmp_path, TITLES)
    assert [c["id"] for c in data["cards"]] == ["ok", "translator", "care", "edge"]
    assert "rating" not in json.dumps(data) and "flags" not in json.dumps(data)
    assert {a["id"] for a in data["map"]["arcs"]} == {"ok", "translator", "care", "edge"}
    (tmp_path / "data" / "shelf-hidden.json").write_text("not json")  # tolerant
    assert "listed" in [c["id"] for c in shelf.build(tmp_path, TITLES)["cards"]]


def test_hidden_file_in_repo_is_a_list_of_ids():
    hidden = json.loads((explore.ROOT / "data" / "shelf-hidden.json").read_text())
    assert isinstance(hidden, list) and all(isinstance(i, str) for i in hidden)


def test_author_only_when_the_title_does_not_name_it():
    assert shelf.author_for("Essays", "Michel de Montaigne") == "Michel de Montaigne"
    assert shelf.author_for("Darwin · Ten volumes", "Charles Darwin") is None
    assert shelf.author_for("The Foundations of Science", "Henri Poincaré") == "Henri Poincaré"
    assert shelf.author_for("Works of Hippocrates · Vol. I", "Hippocratic tradition") is None
    assert shelf.author_for("The Bible · KJV", "Multiple authors") is None
    assert shelf.author_for("Essays", None) is None
    c = shelf.card(item(), TITLES, {}, {"a": "Jane Doe", "b": "Jane Doe"})
    assert c["works"][0]["author"] == "Jane Doe"


def test_catalogue_authors_reach_the_cards():
    data = explore.shelf_cards()
    authors = {n["id"]: n.get("author") for n in data["map"]["nodes"]}
    for wid, author in authors.items():
        if author:
            assert author == explore.CATALOG[wid]["author"]


def test_every_card_carries_a_saved_read_label_and_live_flag(monkeypatch):
    monkeypatch.setenv("LANTERN_LIVE_READS", "0")
    data = explore.shelf_cards()
    assert data["live"] is False
    for c in data["cards"]:
        assert f"{c['tokens']:,} tokens" in c["savedLabel"]
        assert c["savedLabel"].startswith("Saved read")
    monkeypatch.delenv("LANTERN_LIVE_READS")
    assert explore.shelf_cards()["live"] is True


def test_dated_cards_use_their_own_read_date():
    c = shelf.card(item(read_on="2026-12-13"), TITLES, {})
    assert "December 13, 2026" in c["savedLabel"] and "123 tokens" in c["savedLabel"]


def test_every_shown_card_is_in_english():
    for c in explore.shelf_cards()["cards"]:
        for key in ("title", "idea", "challenge", "next"):
            assert shelf.is_english(c[key]), (c["id"], key)


def test_data_files_are_english_and_fallback_restores_raw_wording():
    for name in shelf.DATA_FILES:
        data = json.loads((explore.ROOT / "data" / name).read_text())
        for it in data["items"]:
            for key in shelf.TEXT_FIELDS:
                assert shelf.is_english(it.get(key) or ""), (name, it["id"], key)
    spanish = item(id="x", idea="Both show worth.", challenge="La tercera escena habla del Banco de Inglaterra y su capital.",
                   next="Next?", raw={"idea": "Raw idea.", "challenge": "Raw challenge.", "next": "Raw next?"}, edited=True)
    assert shelf.english_fallback(spanish)
    assert (spanish["idea"], spanish["challenge"], spanish["next"], spanish["edited"]) == (
        "Raw idea.", "Raw challenge.", "Raw next?", False)
    assert not shelf.english_fallback(item(id="y", raw={"idea": "a"}))
