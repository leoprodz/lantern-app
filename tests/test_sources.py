import pytest

from lantern.sources import UnknownSource, parse_kjv, parse_paragraphs, resolve

KJV_SAMPLE = """\
Header to ignore

*** START OF THE PROJECT GUTENBERG EBOOK THE KING JAMES VERSION OF THE BIBLE ***

The Old Testament of the King James Version of the Bible
The First Book of Moses: Called Genesis
The Second Book of Moses: Called Exodus

The First Book of Moses: Called Genesis
1:1 In the beginning God created the heaven and the earth.

1:2 And the earth was without form, and void.

1:3 And God said, Let there be light: and there was light.

2:1 Thus the heavens and the earth were finished.

The Second Book of Moses: Called Exodus
1:1 Now these are the names of the children of Israel.

1:2 Reuben, Simeon, Levi.

*** END OF THE PROJECT GUTENBERG EBOOK THE KING JAMES VERSION OF THE BIBLE ***
"""


def test_kjv_parses_books_verses_and_ignores_headings():
    corpus = parse_kjv(KJV_SAMPLE, corpus_id="bible", title="Bible", source="memory")
    assert [u.id for u in corpus.units] == [
        "bible:gen:1:1",
        "bible:gen:1:2",
        "bible:gen:1:3",
        "bible:gen:2:1",
        "bible:exo:1:1",
        "bible:exo:1:2",
    ]
    assert corpus.units[0].text == "In the beginning God created the heaven and the earth."
    # The book heading never trails the previous verse.
    assert "The Second Book of Moses" not in corpus.units[3].text
    assert corpus.units[3].section == "GEN"
    assert corpus.units[4].section == "EXO"


def test_kjv_detects_a_verse_gap():
    broken = KJV_SAMPLE.replace("1:3 And God said", "1:4 And God said")
    with pytest.raises(ValueError, match="verse gap"):
        parse_kjv(broken, corpus_id="bible", title="Bible", source="memory")


def test_paragraphs_split_and_normalize():
    raw = "First paragraph\nwrapped over lines.\n\n\nSecond   paragraph.\n"
    corpus = parse_paragraphs(
        raw, corpus_id="local-x", title="X", source="memory", strip_gutenberg=False
    )
    assert [u.text for u in corpus.units] == [
        "First paragraph wrapped over lines.",
        "Second paragraph.",
    ]
    assert corpus.units[0].id == "local-x:p0000"


def test_unknown_source_names_the_known_titles():
    with pytest.raises(UnknownSource, match="The Bible"):
        resolve("not a real source")


def test_html_to_text_drops_scripts_and_keeps_paragraphs():
    from lantern.sources import html_to_text

    raw = (
        "<html><head><script>var x = 1;</script><style>p{}</style></head>"
        "<body><h1>Title</h1><p>First para.</p><p>Second <b>para</b>.</p></body></html>"
    )
    text = html_to_text(raw)
    assert "var x" not in text and "p{}" not in text
    assert "First para." in text and "Second para." in text


def test_url_resolves_to_a_corpus(monkeypatch):
    html = "<html><body><p>Alpha beta.</p><p>Gamma delta.</p></body></html>"
    monkeypatch.setattr("lantern.sources.fetch", lambda url, name: html)
    corpus = resolve("https://example.com/paper")
    assert corpus.id.startswith("web-example-com-")
    assert [unit.text for unit in corpus.units] == ["Alpha beta.", "Gamma delta."]
    assert corpus.license == "public-web"
    assert corpus.source == "https://example.com/paper"


def test_directory_gathers_text_files(tmp_path):
    (tmp_path / "notes").mkdir()
    (tmp_path / "notes" / "a.md").write_text("First.\n\nSecond.")
    (tmp_path / "b.txt").write_text("Third.")
    (tmp_path / "skip.bin").write_bytes(b"\x00\x01")
    corpus = resolve(str(tmp_path))
    assert len(corpus.units) == 3
    assert {unit.section for unit in corpus.units} == {"notes/a.md", "b.txt"}
    assert corpus.license == "local"


def test_empty_directory_is_an_error(tmp_path):
    with pytest.raises(UnknownSource, match="no readable text"):
        resolve(str(tmp_path))
