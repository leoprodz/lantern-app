"""Build web/data/worktable-example.json: one real Worktable request on public-domain material.

Object A is a passage from Leonardo da Vinci's notebooks (library work "leonardo"), object B is a
whole distant work. Needs the texts (LANTERN_LIBRARY) and SUBQ_API_KEY. One request, no retries.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from lantern import catalog, worktable  # noqa: E402

START_UNIT = "4998.0"  # replaced below by a header search
HEADER = "HOW SOMETHING MAY BE LEARNT EVERYWHERE."
WORKS = sys.argv[1:3] or ["shakespeare", "smith"]
TARGET_WORDS = int(__import__("os").environ.get("EX_WORDS", "25000"))
CONTROL = __import__("os").environ.get("EX_CONTROL")  # tokens per world for the short-context control

index = catalog.index()
notebook = catalog.load(index["leonardo"])
units = list(notebook.units)
start = next(i for i, u in enumerate(units) if u.text.strip() == HEADER)
paras, words = [], 0
for u in units[start:]:
    t = u.text.strip()
    if t.startswith("[Footnote") or not t:
        continue
    paras.append(t)
    words += len(t.split())
    if words >= TARGET_WORDS:
        break
text = "\n\n".join(paras)
works = [catalog.load(index[k]) for k in WORKS]
if CONTROL:
    from dataclasses import replace
    cut = []
    for w in works:  # first N tokens of each world, using ~4 characters per token
        used, keep = 0, []
        for u in w.units:
            used += len(u.text) // 4 + 1
            if used > int(CONTROL):
                break
            keep.append(u)
        cut.append(replace(w, units=tuple(keep)))
    works = cut
result = worktable.run(text, works)
result["note"] = (
    "Example material: a passage from The Notebooks of Leonardo da Vinci (translated by Jean Paul Richter, 1888, "
    f"public domain), {words:,} words, read together with the complete {works[0].title} and {works[1].title}. Your own text works the same way."
)
result["object_a"] = dict(title="Leonardo da Vinci, Notebooks", words=words)
out = Path(__file__).resolve().parents[1] / "web" / "data" / ("worktable-control.json" if CONTROL else "worktable-example.json")
out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: result[k] for k in ("tokens", "seconds", "dropped", "dropped_reasons")}), "cards", len(result["cards"]), "words", words)
