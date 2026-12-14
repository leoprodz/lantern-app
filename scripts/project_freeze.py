"""Freeze the project cases before any model answer exists.

Reads results/ten/cases-spec.json, builds each case's history from the public git history, locates every
constraint quote in the frozen history, and writes results/ten/manifest.json, results/ten/cases.json,
results/ten/prompt.txt and results/ten/histories/<case>.json (the history units, so nobody needs the git repos
to rebuild what each arm received).

  python scripts/project_freeze.py --repos <folder holding lantern-app, context-fidelity, deal-proof> --library <folder with the texts>

Needs no API key and makes no network call.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

OUT = ROOT / "results" / "ten"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repos", required=True)
    ap.add_argument("--library", required=True)
    args = ap.parse_args()
    os.environ["LANTERN_LIBRARY"] = args.library
    from lantern import catalog, projectcase  # noqa: E402

    spec = json.loads((OUT / "cases-spec.json").read_text(encoding="utf-8"))
    index = catalog.index()
    works = [catalog.load(index[k]) for k in spec["works"]]
    (OUT / "histories").mkdir(exist_ok=True)
    cases, manifest_cases = [], []
    for c in spec["cases"]:
        repo = Path(args.repos) / c["repo"]
        history, info = projectcase.build_history(repo, c["cutoff"], c["id"])
        flat = {u.id: " ".join(u.text.split()) for u in history.units}
        cons = []
        for k in c["constraints"]:
            needle = " ".join(k["quote"].split())
            ids = [uid for uid, text in flat.items() if needle in text and uid.startswith(f"h/S/{k['file']}:")]
            if not ids:
                sys.exit(f"{k['id']}: quote not found in {k['file']} at {c['cutoff']}: {needle[:80]}")
            cons.append({**k, "quote": needle, "unit_ids": ids})
        full = info["cutoff"]
        case = dict(id=c["id"], repo=c["repo"], cutoff=full, outcome_commit=c["outcome_commit"], problem=c["problem"], constraints=cons)
        cases.append(case)
        (OUT / "histories" / f"{c['id']}.json").write_text(
            json.dumps(dict(id=history.id, title=history.title, units=[dict(id=u.id, label=u.label, section=u.section, text=u.text) for u in history.units]), ensure_ascii=False) + "\n",
            encoding="utf-8")
        manifest_cases.append(dict(id=c["id"], repo=c["repo"], cutoff_commit=full, outcome_commit_excluded=c["outcome_commit"],
                                   commits_included=info["commits"], files_included=info["files"], units=info["units"],
                                   chars=info["chars"], estimated_tokens=info["chars"] // 4, history_sha256=info["history_sha256"],
                                   file_sha256=info["file_sha256"], problem_sha256=hashlib.sha256(c["problem"].encode()).hexdigest(),
                                   constraints=[dict(id=k["id"], file=k["file"], quote=k["quote"], unit_ids=k["unit_ids"]) for k in cons]))
    (OUT / "cases.json").write_text(json.dumps(cases, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (OUT / "prompt.txt").write_text(projectcase.PROMPT + "\n", encoding="utf-8")
    chars = [sum(len(u.text) + len(u.id) + 4 for u in w.units) for w in works]
    manifest = dict(
        frozen_before_any_model_answer=True,
        model="subq-savant-1.4",
        cases=manifest_cases,
        works=[dict(id=w.id, title=w.title, units=len(w.units), sha256=w.sha256, chars=n, index_digest=index[w.id]["digest"],
                    index_tokens=index[w.id]["tokens"]) for w, n in zip(works, chars)],
        prompt_sha256=hashlib.sha256(projectcase.PROMPT.encode()).hexdigest(),
        constraint_check="src/lantern/projectcase.py check_constraints",
        history_rules=dict(suffixes=sorted(projectcase.TEXT_SUFFIXES), names=sorted(projectcase.TEXT_NAMES), excluded=list(projectcase.EXCLUDE_PARTS),
                           file_cap_chars=projectcase.FILE_CAP_CHARS, diff_cap_chars=projectcase.DIFF_CAP_CHARS, unit_chars=projectcase.UNIT_CHARS),
        independence="Six cases from three histories; they are not six independent samples.",
    )
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for m in manifest_cases:
        print(m["id"], m["repo"], m["cutoff_commit"][:7], "units", m["units"], "chars", m["chars"], "~tokens", m["estimated_tokens"])
    print("works", [(w["id"], w["chars"] // 4) for w in manifest["works"]])


if __name__ == "__main__":
    main()
