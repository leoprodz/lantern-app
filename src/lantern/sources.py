"""Resolve a world (a whole corpus) from a title or a local path.

Public works come from Project Gutenberg (public domain). Local files are read
as-is. Resolution is cached on disk so a second run is byte-identical and does
not touch the network.
"""
from __future__ import annotations

import hashlib
import re
import ssl
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

try:  # The uv-managed Python ships without the macOS root certificates.
    import certifi

    _SSL_CONTEXT: ssl.SSLContext | None = ssl.create_default_context(cafile=certifi.where())
except ImportError:  # pragma: no cover - falls back to the interpreter's store
    _SSL_CONTEXT = None

_USER_AGENT = "lantern/0.0.1 (open-source reading tool)"

from .corpus import store_root
from .models import Corpus, Unit

GUTENBERG_BASE = "https://www.gutenberg.org/cache/epub/{id}/pg{id}.txt"

PUBLIC_WORKS: dict[str, dict] = {
    "the bible": {
        "id": "bible",
        "gutenberg": 10,
        "title": "The Bible (King James Version)",
        "parser": "kjv",
    },
    "the federalist papers": {
        "id": "federalist",
        "gutenberg": 18,
        "title": "The Federalist Papers",
        "parser": "paragraphs",
    },
}

# The 66 books of the KJV, in order. Names match the Gutenberg edition.
BOOKS: tuple[tuple[str, str], ...] = (
    ("Genesis", "GEN"), ("Exodus", "EXO"), ("Leviticus", "LEV"), ("Numbers", "NUM"),
    ("Deuteronomy", "DEU"), ("Joshua", "JOS"), ("Judges", "JDG"), ("Ruth", "RUT"),
    ("1 Samuel", "1SA"), ("2 Samuel", "2SA"), ("1 Kings", "1KI"), ("2 Kings", "2KI"),
    ("1 Chronicles", "1CH"), ("2 Chronicles", "2CH"), ("Ezra", "EZR"), ("Nehemiah", "NEH"),
    ("Esther", "EST"), ("Job", "JOB"), ("Psalms", "PSA"), ("Proverbs", "PRO"),
    ("Ecclesiastes", "ECC"), ("Song of Solomon", "SNG"), ("Isaiah", "ISA"),
    ("Jeremiah", "JER"), ("Lamentations", "LAM"), ("Ezekiel", "EZK"),
    ("Daniel", "DAN"), ("Hosea", "HOS"), ("Joel", "JOL"), ("Amos", "AMO"),
    ("Obadiah", "OBA"), ("Jonah", "JON"), ("Micah", "MIC"), ("Nahum", "NAM"),
    ("Habakkuk", "HAB"), ("Zephaniah", "ZEP"), ("Haggai", "HAG"),
    ("Zechariah", "ZEC"), ("Malachi", "MAL"), ("Matthew", "MAT"), ("Mark", "MRK"),
    ("Luke", "LUK"), ("John", "JHN"), ("Acts", "ACT"), ("Romans", "ROM"),
    ("1 Corinthians", "1CO"), ("2 Corinthians", "2CO"), ("Galatians", "GAL"),
    ("Ephesians", "EPH"), ("Philippians", "PHP"), ("Colossians", "COL"),
    ("1 Thessalonians", "1TH"), ("2 Thessalonians", "2TH"), ("1 Timothy", "1TI"),
    ("2 Timothy", "2TI"), ("Titus", "TIT"), ("Philemon", "PHM"), ("Hebrews", "HEB"),
    ("James", "JAS"), ("1 Peter", "1PE"), ("2 Peter", "2PE"), ("1 John", "1JN"),
    ("2 John", "2JN"), ("3 John", "3JN"), ("Jude", "JUD"),
    ("Revelation", "REV"),
)

_START = re.compile(r"\*\*\* START OF THE PROJECT GUTENBERG EBOOK[^\n]*\*\*\*")
_END = re.compile(r"\*\*\* END OF THE PROJECT GUTENBERG EBOOK[^\n]*\*\*\*")
_VERSE = re.compile(r"(\d{1,3}):(\d{1,3})\s")


class UnknownSource(ValueError):
    """The reference is neither a known public work nor an existing local file."""


def fetch(url: str, name: str) -> str:
    cache = store_root() / "cache" / name
    if cache.exists():
        return cache.read_text(encoding="utf-8", errors="replace")
    cache.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    last_error: Exception | None = None
    for delay in (2, 5, 10):
        try:
            with urllib.request.urlopen(
                request, timeout=120, context=_SSL_CONTEXT
            ) as response:
                data = response.read().decode("utf-8", errors="replace")
            break
        except OSError as error:  # Gutenberg throttles intermittently.
            last_error = error
            time.sleep(delay)
    else:
        raise RuntimeError(f"could not fetch {url}: {last_error}")
    cache.write_text(data, encoding="utf-8")
    return data


def _gutenberg_body(raw: str) -> str:
    start = _START.search(raw)
    if not start:
        return raw
    end = _END.search(raw, start.end())
    return raw[start.end(): end.start() if end else len(raw)]


class _HtmlText(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg"}
    BREAK = {"p", "br", "div", "li", "h1", "h2", "h3", "h4", "h5", "tr", "section", "article", "header", "footer"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skipping = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skipping += 1
        elif tag in self.BREAK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skipping:
            self._skipping -= 1
        elif tag in self.BREAK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skipping:
            self.parts.append(data)


def html_to_text(raw: str) -> str:
    parser = _HtmlText()
    parser.feed(raw)
    return "".join(parser.parts)


TEXT_SUFFIXES = {".md", ".txt", ".rst", ".csv", ".jsonl", ".tsv", ".html", ".py", ".ts", ".js", ".sql"}


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "world"


def _strip_heading_lines(body: str, first_verse: int) -> str:
    """Drop TOC and book-heading lines, which otherwise trail the previous verse."""
    headings = {
        line.strip()
        for line in body[:first_verse].splitlines()
        if line.strip()
    }
    kept = [line for line in body.splitlines() if line.strip() not in headings]
    return "\n".join(kept)


def parse_kjv(
    raw: str,
    *,
    corpus_id: str,
    title: str,
    source: str,
    expected_books: int | None = None,
) -> Corpus:
    body = _gutenberg_body(raw)
    matches = list(_VERSE.finditer(body))
    if not matches:
        raise ValueError("no verse markers found in KJV text")
    body = _strip_heading_lines(body, matches[0].start())
    matches = list(_VERSE.finditer(body))

    units: list[Unit] = []
    book = 0
    previous = (0, 0)
    for index, match in enumerate(matches):
        chapter, verse = int(match.group(1)), int(match.group(2))
        if (chapter, verse) <= previous:
            book += 1
        if book >= len(BOOKS):
            raise ValueError(
                f"more than {len(BOOKS)} books detected at {chapter}:{verse}"
            )
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        text = " ".join(body[match.end():end].split())
        name, code = BOOKS[book]
        units.append(
            Unit(
                id=f"{corpus_id}:{code.lower()}:{chapter}:{verse}",
                label=f"{name} {chapter}:{verse}",
                section=code,
                text=text,
            )
        )
        previous = (chapter, verse)

    if expected_books is not None and book + 1 != expected_books:
        raise ValueError(f"expected {expected_books} books, detected {book + 1}")

    _validate_verses(units)
    return Corpus(
        id=corpus_id,
        title=title,
        source=source,
        license="public-domain",
        unit_kind="verse",
        units=tuple(units),
    )


def _validate_verses(units: list[Unit]) -> None:
    """Chapter numbers advance by one, verses restart at 1 and advance by one."""
    last_chapter: dict[str, int] = {}
    last_verse: dict[str, int] = {}
    for unit in units:
        chapter, verse = (int(part) for part in unit.id.split(":")[-2:])
        section = unit.section
        if section in last_chapter:
            expected_chapter = last_chapter[section]
            if chapter == expected_chapter:
                if verse != last_verse[section] + 1:
                    raise ValueError(f"{unit.id}: verse gap after {last_verse[section]}")
            elif chapter == expected_chapter + 1:
                if verse != 1:
                    raise ValueError(f"{unit.id}: chapter starts at verse {verse}")
            else:
                raise ValueError(f"{unit.id}: chapter jump from {expected_chapter}")
        elif (chapter, verse) != (1, 1):
            raise ValueError(f"{unit.id}: book does not start at 1:1")
        last_chapter[section] = chapter
        last_verse[section] = verse


def parse_paragraphs(
    raw: str,
    *,
    corpus_id: str,
    title: str,
    source: str,
    strip_gutenberg: bool = True,
    license: str = "public-domain",
) -> Corpus:
    body = _gutenberg_body(raw) if strip_gutenberg else raw
    paragraphs = [" ".join(block.split()) for block in re.split(r"\n\s*\n", body)]
    paragraphs = [p for p in paragraphs if p]
    units = tuple(
        Unit(
            id=f"{corpus_id}:p{index:04d}",
            label=f"Paragraph {index}",
            section="body",
            text=text,
        )
        for index, text in enumerate(paragraphs)
    )
    return Corpus(
        id=corpus_id,
        title=title,
        source=source,
        license=license,
        unit_kind="paragraph",
        units=units,
    )


def resolve(ref: str) -> Corpus:
    ref = ref.strip()
    key = ref.lower()
    if key in PUBLIC_WORKS:
        work = PUBLIC_WORKS[key]
        url = GUTENBERG_BASE.format(id=work["gutenberg"])
        raw = fetch(url, f"gutenberg-{work['gutenberg']}.txt")
        if work["parser"] == "kjv":
            return parse_kjv(
                raw,
                corpus_id=work["id"],
                title=work["title"],
                source=url,
                expected_books=len(BOOKS),
            )
        return parse_paragraphs(raw, corpus_id=work["id"], title=work["title"], source=url)

    if ref.startswith(("http://", "https://")):
        return _resolve_url(ref)

    path = Path(ref).expanduser()
    if path.is_dir():
        return _resolve_directory(path)
    if path.is_file():
        text = path.read_text(encoding="utf-8", errors="replace")
        return parse_paragraphs(
            text,
            corpus_id="local-" + _slug(path.stem),
            title=path.name,
            source=str(path.resolve()),
            strip_gutenberg=False,
            license="local",
        )

    known = ", ".join(sorted(work["title"] for work in PUBLIC_WORKS.values()))
    raise UnknownSource(
        f"unknown source {ref!r}. Known titles: {known}. "
        "Or pass a local file, a folder, or an http(s) URL."
    )


def _resolve_url(url: str) -> Corpus:
    digest = hashlib.sha256(url.encode()).hexdigest()[:8]
    host = re.sub(r"^https?://", "", url).split("/")[0]
    raw = fetch(url, f"web-{_slug(host)}-{digest}.txt")
    head = raw[:2000].lower()
    text = html_to_text(raw) if ("<html" in head or "<!doctype" in head) else raw
    return parse_paragraphs(
        text,
        corpus_id=f"web-{_slug(host)}-{digest}",
        title=url,
        source=url,
        strip_gutenberg=False,
        license="public-web",
    )


def _resolve_directory(path: Path) -> Corpus:
    corpus_id = "local-" + _slug(path.name)
    units: list[Unit] = []
    for file in sorted(path.rglob("*")):
        if not file.is_file() or file.suffix.lower() not in TEXT_SUFFIXES:
            continue
        relative = file.relative_to(path)
        blocks = [
            " ".join(block.split())
            for block in re.split(r"\n\s*\n", file.read_text(encoding="utf-8", errors="replace"))
        ]
        for block in blocks:
            if not block:
                continue
            units.append(
                Unit(
                    id=f"{corpus_id}:u{len(units):05d}",
                    label=f"{relative} ¶{len(units)}",
                    section=str(relative),
                    text=block,
                )
            )
    if not units:
        raise UnknownSource(f"no readable text files under {path}")
    return Corpus(
        id=corpus_id,
        title=f"{path.name}/",
        source=str(path.resolve()),
        license="local",
        unit_kind="paragraph",
        units=tuple(units),
    )
