"""Aggregate the saved runs in results/ten/runs into results/ten/summary.json and results/ten/table.md. No API call.

Per case and arm: valid cards, constraints respected, cited, violated, tokens, calls, seconds, operational failures,
for each of the two repeats and as a mean. Then the pass bar from the plan: the whole read beats the better of the two
other arms in at least five of six cases (higher mean constraints respected, failures counted as zero) and the
direction holds in both repeats.

  python scripts/project_summary.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEN = ROOT / "results" / "ten"
ARMS = ("whole", "rival", "control")


def tokens(rec):
    return sum(c["prompt_tokens"] for c in rec["calls"])


def row(rec):
    cons = rec["constraints"]
    return dict(
        valid_cards=len(rec["cards"]), returned=rec["returned"],
        respected=sum(v["respected"] for v in cons.values()), cited=sum(v["cited"] for v in cons.values()),
        violated=sum(v["violated"] for v in cons.values()), constraints=len(cons),
        tokens=tokens(rec), calls=len(rec["calls"]), attempts=sum(len(c["attempts"]) for c in rec["calls"]),
        seconds=round(sum(c["seconds"] for c in rec["calls"]), 1), wall_seconds=rec.get("wall_seconds"),
        max_call_tokens=max((c["prompt_tokens"] for c in rec["calls"]), default=0),
        failed=bool(rec["operational_failure"]), failure=rec["operational_failure"],
    )


def main():
    cases = json.loads((TEN / "cases.json").read_text())
    runs = {p.stem: json.loads(p.read_text()) for p in sorted((TEN / "runs").glob("*.json"))}
    out = dict(cases={}, bar={})
    wins, consistent, counted = 0, 0, 0
    for c in cases:
        per = {}
        for arm in ARMS:
            reps = []
            for k in (1, 2):
                rec = runs.get(f"{arm}__{c['id']}__r{k}")
                reps.append(row(rec) if rec else None)
            per[arm] = reps
        out["cases"][c["id"]] = per

        def mean(arm, key="respected"):
            vals = [r[key] if r else 0 for r in per[arm]]
            return sum(vals) / 2

        complete = all(per[a][k] is not None for a in ARMS for k in (0, 1))
        if not complete:
            continue
        counted += 1
        best_other = max(mean("rival"), mean("control"))
        win = mean("whole") > best_other
        direction = all(per["whole"][k]["respected"] >= max(per["rival"][k]["respected"], per["control"][k]["respected"]) for k in (0, 1))
        wins += win
        consistent += win and direction
        out["bar"][c["id"]] = dict(whole_mean=mean("whole"), rival_mean=mean("rival"), control_mean=mean("control"), whole_beats_best_other=win, direction_holds_in_both_repeats=direction,
                                   whole_cards_mean=mean("whole", "valid_cards"), rival_cards_mean=mean("rival", "valid_cards"), control_cards_mean=mean("control", "valid_cards"))
    out["totals"] = dict(cases_counted=counted, whole_beats_best_other=wins, and_direction_holds=consistent, bar="at least 5 of 6 with the direction held in both repeats", met=(counted == 6 and consistent >= 5))
    agg = {}
    for arm in ARMS:
        recs = [r for c in out["cases"].values() for r in c[arm] if r]
        n = len(recs) or 1
        agg[arm] = dict(runs=len(recs), failed=sum(r["failed"] for r in recs), valid_cards=sum(r["valid_cards"] for r in recs), respected=sum(r["respected"] for r in recs),
                        cited=sum(r["cited"] for r in recs), violated=sum(r["violated"] for r in recs), constraints=sum(r["constraints"] for r in recs),
                        tokens=sum(r["tokens"] for r in recs), calls=sum(r["calls"] for r in recs), seconds=round(sum(r["seconds"] for r in recs), 1), mean_tokens=round(sum(r["tokens"] for r in recs) / n))
    out["arms"] = agg
    (TEN / "summary.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    lines = ["| case | arm | repeat 1 cards / respected / cited / violated | repeat 2 cards / respected / cited / violated | tokens (r1, r2) | calls (r1, r2) | seconds (r1, r2) | failures |", "|---|---|---|---|---|---|---|---|"]
    for c in cases:
        for arm in ARMS:
            r = out["cases"][c["id"]][arm]
            f = lambda x: f"{x['valid_cards']} / {x['respected']} / {x['cited']} / {x['violated']}" if x else "not run"  # noqa: E731
            g = lambda key: ", ".join(f"{x[key]:,}" if x else "-" for x in r)  # noqa: E731
            fails = ", ".join(("yes" if x["failed"] else "no") if x else "-" for x in r)
            lines.append(f"| {c['id']} | {arm} | {f(r[0])} | {f(r[1])} | {g('tokens')} | {g('calls')} | {g('seconds')} | {fails} |")
    (TEN / "table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(out["totals"]), json.dumps(out["arms"]))


if __name__ == "__main__":
    main()
