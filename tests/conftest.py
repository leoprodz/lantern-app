"""Make `make check` pass from a clean clone.

The 100 published editions (library/*.txt) are not in this repository. library/index.tsv, the
catalogue, is. Tests that read the real editions are skipped when the texts are missing.
"""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


# Tests that read the real published editions. They need every text in library/index.tsv.
# `make fetch` rebuilds only the works whose digest it can reproduce, so on a fresh clone these are skipped.
NEEDS_TEXTS = (
    "test_catalog.py::test_all_worlds_can_share_one_context_without_ambiguous_ids",
    "test_catalog_ask.py::test_every_catalog_world_accepts_single_ask",
    "test_catalog_ask.py::test_paragraph_ask_sends_complete_selection_and_checks_citations",
    "test_catalog_ask.py::test_single_snap_respects_selected_work_without_published_stories",
    "test_collision.py::test_published_collection_resolves_and_is_connected",
    "test_explore.py::test_saved_routes_resolve_to_correct_editions",
    "test_explore.py::test_snap_detour_never_changes_question",
    "test_explore.py::test_gather_limits_reader_to_selected_book",
    "test_explore.py::test_edited_discovery_uses_sources_in_context",
    "test_ideas.py::test_all_ideas",
    "test_overlap.py::test_question_specific_detours",
    "test_overlap.py::test_darwin_bible_in_both_orders",
    "test_saved_fallback.py::test_upstream_billing_failure_pauses_and_blocks_next_read",
    "test_shelf.py::test_quotes_are_exact_spans_of_the_edition",
    "test_trail.py::test_scene_quotes_exist_in_the_public_editions",
)


def _all_texts_present() -> bool:
    lines = (ROOT / "library" / "index.tsv").read_text(encoding="utf-8").splitlines()[1:]
    return all((ROOT / "library" / (ln.split("\t")[0] + ".txt")).is_file() for ln in lines if ln)


def pytest_collection_modifyitems(config, items):
    if _all_texts_present():
        return
    skip = pytest.mark.skip(reason="needs all 100 published editions in library/, which this clean repo does not ship")
    for item in items:
        if any(n.split("::")[0] in item.nodeid and n.split("::")[1] in item.nodeid for n in NEEDS_TEXTS):
            item.add_marker(skip)
