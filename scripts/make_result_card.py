"""Build the one-image result card (static HTML) from the saved runs in results/ten. No API, no script in the page.

  python scripts/make_result_card.py --out <path>/result-card.html

If some case and repeat has a card from the whole read that respects a frozen constraint which the best other arm's
cards did not (cited and not violated), that pair is shown as the contrast, labelled as a selected example, with the
aggregate table directly under it. If no such pair exists, the card shows the aggregate result alone and says so.
Nothing in the page is typed by hand except the fixed labels; every number comes from the saved files.
"""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEN = ROOT / "results" / "ten"
ARMS = ("whole", "rival", "control")
LABEL = {"whole": "Whole read, one request", "rival": "Hierarchical rival, 64K per call", "control": "128K hybrid control"}


def e(s):
    return html.escape(str(s))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    cases = {c["id"]: c for c in json.loads((TEN / "cases.json").read_text())}
    summary = json.loads((TEN / "summary.json").read_text())
    runs = {p.stem: json.loads(p.read_text()) for p in sorted((TEN / "runs").glob("*.json"))}
    totals, arms = summary["totals"], summary["arms"]

    best = None
    for cid, case in cases.items():
        for k in (1, 2):
            w = runs.get(f"whole__{cid}__r{k}")
            others = [runs.get(f"{a}__{cid}__r{k}") for a in ("rival", "control")]
            if not w or any(o is None for o in others):
                continue
            for con in case["constraints"]:
                if not w["constraints"][con["id"]]["respected"]:
                    continue
                lost = [o for o in others if not o["constraints"][con["id"]]["respected"]]
                if lost and w["cards"] and lost[0]["cards"]:
                    gap = len(lost)
                    if best is None or gap > best[0]:
                        best = (gap, cid, k, con, w, lost[0])
    out = []
    out.append("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Lantern result card</title>")
    out.append("<style>body{margin:0;background:#f8f7f2;color:#1a201f;font:16px/1.5 -apple-system,BlinkMacSystemFont,Helvetica,Arial,sans-serif}main{width:min(1100px,92%);margin:auto;padding:32px 0 48px}h1{font:400 34px/1.15 Georgia,serif;letter-spacing:-.03em;margin:0 0 8px}h2{font:600 13px/1.4 ui-monospace,Menlo,monospace;letter-spacing:.08em;text-transform:uppercase;color:#515958;margin:32px 0 10px}.lead{font-size:18px;max-width:900px}.quote{border-left:4px solid #974514;background:#fff;padding:12px 16px;font-family:Georgia,serif}.cards{display:grid;grid-template-columns:1fr 1fr;gap:16px}.card{background:#fff;border:1px solid #d1d3cc;border-radius:10px;padding:14px 16px}.card b{font:600 12px ui-monospace,Menlo,monospace;color:#974514}.reveal{font-size:14px;color:#515958;margin-top:8px}table{border-collapse:collapse;width:100%;font-size:14px;background:#fff}th,td{border:1px solid #d1d3cc;padding:6px 9px;text-align:left}th{background:#efeee7}.small{font-size:13px;color:#515958}@media(max-width:760px){.cards{grid-template-columns:1fr}}</style></head><body><main>")
    out.append("<h1>Same model, three ways to read a project</h1>")
    out.append(f"<p class=\"lead\">Six frozen decision points from three public project histories, two repeats each, same two whole works. The model is subq-savant-1.4 in every arm. Measured by code only. Whole read beat the better of the other two arms in {e(totals['whole_beats_best_other'])} of {e(totals['cases_counted'])} cases ({e(totals['and_direction_holds'])} with the direction held in both repeats). Pass bar: {e(totals['bar'])}. {'Met.' if totals['met'] else 'Not met.'}</p>")
    if best:
        gap, cid, k, con, w, other = best
        import hashlib

        pair = [("whole", w), (other["arm"], other)]
        pair.sort(key=lambda t: hashlib.sha256((t[0] + cid + str(k)).encode()).hexdigest())
        out.append("<h2>An old constraint in the history (selected example, case " + e(cid) + ", repeat " + str(k) + ")</h2>")
        out.append(f"<div class=\"quote\">{e(con['quote'])}<div class=\"small\">{e(case_file(con))}</div></div>")
        out.append("<h2>Two anonymous proposals</h2><div class=\"cards\">")
        for tag, (arm, rec) in zip("AB", pair):
            c = rec["cards"][0]
            out.append(f"<div class=\"card\"><b>PROPOSAL {tag}</b><p>{e(c['decision'])}</p><p class=\"small\">Objection: {e(c['objection'])}</p></div>")
        out.append("</div><div class=\"reveal\">Revealed: " + " &middot; ".join(f"{tag} = {e(LABEL[arm])}" for tag, (arm, _) in zip("AB", pair)) + f". By the frozen code check, the whole read respected this constraint and {e(LABEL[other['arm']])} did not. One selected example of {sum(a['runs'] for a in arms.values())} runs; the table below is the aggregate.</div>")
    else:
        out.append("<h2>No contrast to show</h2><p>No case has a constraint that the whole read respected and a better-or-equal other arm did not. The result is the aggregate below.</p>")
    out.append("<h2>Aggregate, all runs, failures included</h2><table><tr><th>Arm</th><th>Runs</th><th>Operational failures</th><th>Valid cards (max 2 per run)</th><th>Constraints respected</th><th>Cited</th><th>Violated</th><th>Prompt tokens</th><th>Calls</th></tr>")
    for a in ARMS:
        r = arms[a]
        out.append(f"<tr><td>{e(LABEL[a])}</td><td>{r['runs']}</td><td>{r['failed']}</td><td>{r['valid_cards']}</td><td>{r['respected']} of {r['constraints']}</td><td>{r['cited']}</td><td>{r['violated']}</td><td>{r['tokens']:,}</td><td>{r['calls']}</td></tr>")
    out.append("</table><h2>Per case: constraints respected, mean of two repeats</h2><table><tr><th>Case</th><th>Whole</th><th>Rival</th><th>Control</th><th>Whole beats the better of the other two</th><th>Direction held in both repeats</th></tr>")
    for cid, b in summary["bar"].items():
        out.append(f"<tr><td>{e(cid)}</td><td>{b['whole_mean']}</td><td>{b['rival_mean']}</td><td>{b['control_mean']}</td><td>{'yes' if b['whole_beats_best_other'] else 'no'}</td><td>{'yes' if b['direction_holds_in_both_repeats'] else 'no'}</td></tr>")
    out.append("</table><p class=\"small\">Six cases come from three histories, so they are not six independent samples. The constraint check is lexical (frozen before the runs) and measures citing and not contradicting, not whether a proposal is good. No human ratings were collected. Source: results/ten/summary.json and results/ten/runs/.</p></main></body></html>")
    Path(args.out).write_text("\n".join(out), encoding="utf-8")
    print("card written", args.out, "contrast" if best else "aggregate only")


def case_file(con):
    return f"From {con['file']} at the cutoff, passage {con['unit_ids'][0]}"


if __name__ == "__main__":
    main()
