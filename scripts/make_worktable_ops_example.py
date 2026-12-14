"""Build web/data/worktable-ops-example.json: the saved example's same three sources read under operations.

Same object (Leonardo passage), same two worlds (Shakespeare, Smith) as web/data/worktable-example.json.
One run per operation, run in parallel (at most 3), up to 2 retries when a run fails or comes back empty.
Needs the texts (LANTERN_LIBRARY) and a SubQ key. The key is read here and never printed or written.
Usage: python scripts/make_worktable_ops_example.py contrast invert estrange
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from lantern import catalog, operations, worktable  # noqa: E402

HEADER = "HOW SOMETHING MAY BE LEARNT EVERYWHERE."
WORKS = ["shakespeare", "smith"]
TARGET_WORDS = 25000
BUDGET = 16384
RETRIES = 2
VAULT = Path.home() / ".vault" / ".env.master"


def load_key():
    if os.environ.get("SUBQ_SNAP_API_KEY") or os.environ.get("SUBQ_API_KEY"):
        return
    for line in VAULT.read_text(encoding="utf-8").splitlines():
        name, _, value = line.partition("=")
        if name.strip() == "SUBQ_SNAP_API_KEY" and value.strip():
            os.environ["SUBQ_SNAP_API_KEY"] = value.strip().strip("\"'")
            return
    raise SystemExit("no key available")


def example_text(index):
    units = list(catalog.load(index["leonardo"]).units)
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
    return "\n\n".join(paras), words


def one(key, text, works):
    attempts = []
    for attempt in range(RETRIES + 1):
        try:
            result = worktable.run(text, works, budget=BUDGET, operation=key)
            attempts.append(dict(attempt=attempt + 1, returned=result["returned"], kept=len(result["cards"]), tokens=result["tokens"]))
            if result["returned"] > 0:
                result["attempts"] = attempts
                return key, result
        except Exception as error:  # report failures as failures
            attempts.append(dict(attempt=attempt + 1, error=type(error).__name__ + ": " + str(error)[:200]))
            if "429" in str(error):
                time.sleep(75)  # the per-minute token limit: wait for the window to clear
    return key, dict(failed=True, operation=key, attempts=attempts)


def main():
    keys = [operations.get(k).key for k in sys.argv[1:]]
    load_key()
    index = catalog.index()
    text, words = example_text(index)
    works = [catalog.load(index[k]) for k in WORKS]
    out = Path(__file__).resolve().parents[1] / "web" / "data" / "worktable-ops-example.json"
    saved = json.loads(out.read_text()) if out.exists() else {"operations": {}, "failures": {}}
    with ThreadPoolExecutor(max_workers=min(3, len(keys))) as pool:
        for key, result in pool.map(lambda k: one(k, text, works), keys):
            if result.get("failed"):
                saved["failures"][key] = result["attempts"]
                print(key, "FAILED", result["attempts"], flush=True)
            else:
                result["note"] = f"Saved read of the example under {operations.get(key).name}."
                saved["operations"][key] = result
                saved["failures"].pop(key, None)
                print(key, "returned", result["returned"], "verified", len(result["cards"]), "tokens", result["tokens"], "seconds", result["seconds"], flush=True)
    saved["note"] = (
        "Same sources as the saved example: a passage from The Notebooks of Leonardo da Vinci "
        f"({words:,} words, public domain) read together with the complete works of Shakespeare and The Wealth of Nations, "
        "one request per operation. Saved reads, not a read of your text."
    )
    out.write_text(json.dumps(saved, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


main()
