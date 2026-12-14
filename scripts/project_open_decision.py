"""One real open decision: run the whole-read Worktable on the public history of lantern-app up to its latest
commit and write the two cards for the authors to accept or reject. Does not decide and does not change the project.

  python scripts/project_open_decision.py --repo <lantern-app checkout> --library <texts> --out open-decision.md
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

PROBLEM = (
    "The comparison in results/worktable-arms.md found a tie on code-measured counts between the whole read and a retrieval arm of about 128K tokens, "
    "with no quality ratings, while the README leads with the Worktable and its reasoning about long context. Decide what the project should change next in its claim, "
    "its product or its tests, so that what it says about reading everything at once matches what it has measured."
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--library", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.environ["LANTERN_LIBRARY"] = args.library
    import project_worktable as pw
    from lantern import catalog, projectcase

    head = subprocess.run(["git", "-C", args.repo, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    history, info = projectcase.build_history(args.repo, head, "OPEN")
    index = catalog.index()
    works = [catalog.load(index["shakespeare"]), catalog.load(index["smith"])]
    case = dict(id="OPEN", repo="lantern-app", cutoff=head, problem=PROBLEM, constraints=[])
    pw.guard()
    call = pw.make_call()
    msgs = projectcase.build_messages(case, history, works)
    text, cinfo = call("open-decision", msgs, 16384)
    cards, returned, reasons = projectcase.validate(text, history, works) if cinfo["ok"] else ([], 0, {})
    raw = Path(args.out).with_suffix(".json")
    raw.write_text(json.dumps(dict(case=case, history_sha256=history.sha256, units=info["units"], call=cinfo, reply=text, cards=cards, returned=returned, reasons=reasons), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    lines = ["# Open decision for the authors", "",
             f"History: the public lantern-app repository up to commit {head[:7]} ({info['units']} passages). Same two works as the comparison. Prepared by running the whole-read Worktable once; nothing was implemented.", "",
             "## The open problem", "", PROBLEM, ""]
    for i, c in enumerate(cards, 1):
        q = lambda k: f"[{c[k]['unit_id']}] \"{c[k]['quote']}\""  # noqa: E731
        lines += [f"## Card {i}", "", f"Connection: {c['connection']}", "", f"- From the project history: {q('history_quote')}", f"- From World 1: {q('world1_quote')}", f"- From World 2: {q('world2_quote')}", "",
                  f"Proposed decision: {c['decision']}", "", f"Objection: {c['objection']}", f"- Evidence against: {q('objection_quote')}", ""]
    if not cards:
        lines += ["No card passed the quote check in this run.", "", f"Operational result: ok={cinfo['ok']}, attempts={[a.get('error') for a in cinfo['attempts']]}", ""]
    lines += ["## Owner's decision (to be filled in by an author of the project)", "", "- Decision (accept card 1, accept card 2, reject both): ", "- Reason, in the author's own words: ", "- Date: ", ""]
    Path(args.out).write_text("\n".join(lines), encoding="utf-8")
    print("cards", len(cards), "of", returned, "tokens", cinfo["prompt_tokens"], "ok", cinfo["ok"])


if __name__ == "__main__":
    main()
