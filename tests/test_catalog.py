from lantern import catalog


def test_all_worlds_can_share_one_context_without_ambiguous_ids():
    rows = catalog.index()
    assert len(rows) == len({r["digest"] for r in rows.values()}) == 100
    seen = set()
    for key, row in rows.items():
        book = catalog.load(row)
        assert len(book.units) == row["units"] > 0
        assert list(book.sections) == row["sections"], key
        ids = {unit.id for unit in book.units}
        assert len(ids) == len(book.units) and not seen.intersection(ids), key
        seen.update(ids)
    for key, n in [("bible", 66), ("plato", 4), ("shakespeare", 44)]:
        assert len(rows[key]["sections"]) == n
