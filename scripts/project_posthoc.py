"""Post-hoc secondary analysis, written AFTER the runs and labelled as such. No API call.

The frozen validator (src/lantern/projectcase.py) rejects a card whose passage id is not exactly an id from the prompt.
Several replies cited a history passage without its "h/S/" prefix (for example "README.md:3" for "h/S/README.md:3"),
so the card is dropped as "unknown passage" although the quote may be exact. This script repairs only that: if an id is
unknown and adding "h/S/" or "h/" makes it a known id, the id is replaced. The quote must still match exactly.
The primary results do not use this repair. Output: results/ten/posthoc.json and a printed table.

  LANTERN_LIBRARY=<texts> python scripts/project_posthoc.py
"""
import copy
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
TEN = ROOT / "results" / "ten"


def repair(data, known):
    n = 0
    for card in data.get("cards", []) if isinstance(data, dict) else []:
        for k in ("history_quote", "world1_quote", "world2_quote", "objection_quote"):
            ref = card.get(k) if isinstance(card, dict) else None
            if isinstance(ref, dict) and isinstance(ref.get("unit_id"), str) and ref["unit_id"] not in known:
                for pre in ("h/S/", "h/"):
                    if pre + ref["unit_id"] in known:
                        ref["unit_id"] = pre + ref["unit_id"]
                        n += 1
                        break
    return data, n


def main():
    import project_worktable as pw

    cases, manifest, works, histories, pc = pw.load_inputs()
    cmap = {c["id"]: c for c in cases}
    out, tot = {}, {}
    for p in sorted((TEN / "runs").glob("*.json")):
        rec = json.loads(p.read_text())
        if not rec["reply"]:
            continue
        h = histories[rec["case"]]
        ordered = [works[w] for w in rec["world_order"]]
        lk = pc.make_lookup(h, ordered)
        try:
            start = rec["reply"].index("{")
            data, _ = json.JSONDecoder().raw_decode(rec["reply"][start:])
        except ValueError:
            continue
        data, fixed = repair(copy.deepcopy(data), lk.units)
        cards, returned, reasons = pc.validate(json.dumps(data), h, ordered, lk)
        cons = pc.check_constraints(cards, cmap[rec["case"]]["constraints"])
        out[p.stem] = dict(arm=rec["arm"], case=rec["case"], repeat=rec["repeat"], ids_repaired=fixed, valid_cards=len(cards), respected=sum(v["respected"] for v in cons.values()),
                           cited=sum(v["cited"] for v in cons.values()), violated=sum(v["violated"] for v in cons.values()), primary_valid_cards=len(rec["cards"]))
    for v in out.values():
        t = tot.setdefault(v["arm"], dict(runs=0, ids_repaired=0, valid_cards=0, primary_valid_cards=0, respected=0, violated=0))
        t["runs"] += 1
        for k in ("ids_repaired", "valid_cards", "primary_valid_cards", "respected", "violated"):
            t[k] += v[k]
    (TEN / "posthoc.json").write_text(json.dumps(dict(runs=out, totals=tot), indent=1) + "\n", encoding="utf-8")
    print(json.dumps(tot))


if __name__ == "__main__":
    os.environ.setdefault("LANTERN_LIBRARY", "")
    main()
