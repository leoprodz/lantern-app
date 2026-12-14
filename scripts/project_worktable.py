"""Project Worktable comparison: whole read, hierarchical 64K rival, 128K hybrid control.

Same model (subq-savant-1.4), same frozen prompt, same validator, six frozen cases, two repeats. See results/ten/.

  python scripts/project_worktable.py calibrate               # chars per token of each source, three small calls
  python scripts/project_worktable.py index-works             # the rival's shared block index of both works
  python scripts/project_worktable.py run [--only ARM] [--limit N]
  python scripts/project_worktable.py measure                 # table from the saved runs (no API)
  python scripts/project_worktable.py verify                  # re-check every saved card's quotes (no API)
  python scripts/project_worktable.py sheet                   # blinded rating sheet and key (no API)

The key is read from the environment (SUBQ_API_KEY or SUBQ_SNAP_API_KEY) and never printed or written.
Embeddings are not used: no embedding model is installed here. Every "hybrid" retrieval below is BM25 only.
Before every batch the script checks that the public pricing page still lists Savant text input as free.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

OUT = ROOT / "results" / "ten"
RUNS = OUT / "runs"
CACHE = OUT / "rival-cache"
ARMS = ("whole", "rival", "control")
REPEATS = 2
TIMEOUT = 240
SEED = 20261213
MAX_CONCURRENT = 8
TOKEN_LIMIT = 4_800_000  # the provider allows 5M concurrent input tokens
CONTROL_TOKENS = 115_000
PRICING = "https://docs.subq.ai/markdown/using-the-api/models.md"


def load_inputs():
    from lantern import catalog, projectcase
    from lantern.models import Corpus, Unit

    cases = json.loads((OUT / "cases.json").read_text(encoding="utf-8"))
    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    index = catalog.index()
    works = {w["id"]: catalog.load(index[w["id"]]) for w in manifest["works"]}
    for w in manifest["works"]:
        if works[w["id"]].sha256 != w["sha256"]:
            sys.exit(f"work {w['id']} differs from the frozen manifest")
    histories = {}
    for c in cases:
        d = json.loads((OUT / "histories" / f"{c['id']}.json").read_text(encoding="utf-8"))
        h = Corpus(d["id"], d["title"], c["repo"], "public-repo", "paragraph", tuple(Unit(u["id"], u["label"], u["section"], u["text"]) for u in d["units"]))
        histories[c["id"]] = h
        m = next(x for x in manifest["cases"] if x["id"] == c["id"])
        if h.sha256 != m["history_sha256"]:
            sys.exit(f"history {c['id']} differs from the frozen manifest")
    return cases, manifest, works, histories, projectcase


def guard():
    """Stop unless the public pricing page still lists Savant text input as free."""
    r = subprocess.run(f"curl -sL {PRICING} | grep -q 'Text input (Free)'", shell=True)
    if r.returncode != 0:
        sys.exit("cost guard failed: Savant text input is no longer listed as free. Stopping.")


class TokenGate:
    """Weighted semaphore on estimated input tokens, so concurrent requests stay under the provider limit."""

    def __init__(self, limit):
        self.limit, self.used, self.cv = limit, 0, threading.Condition()

    def acquire(self, n):
        with self.cv:
            while self.used + n > self.limit and self.used > 0:
                self.cv.wait()
            self.used += n

    def release(self, n):
        with self.cv:
            self.used -= n
            self.cv.notify_all()


GATE = TokenGate(TOKEN_LIMIT)
DEADLINE = [None]
SPACING = threading.Lock()


def make_call(attempts_allowed=2, timeout=TIMEOUT, effort="low"):
    """call(stage, messages, max_tokens) -> (text, info). One retry by default; every attempt is recorded."""
    from lantern import llm

    def call(stage, messages, max_tokens):
        est = int(sum(len(m["content"]) for m in messages) / 3.6)
        info = dict(stage=stage, attempts=[], ok=False, prompt_tokens=0, completion_tokens=0, seconds=0.0)
        text = ""
        real, limited = 0, 0
        while real < attempts_allowed:
            if DEADLINE[0] and time.time() > DEADLINE[0]:
                info["attempts"].append(dict(error="not started: request cutoff reached"))
                break
            GATE.acquire(est)
            t0 = time.time()
            rate_limited = False
            try:
                r = llm.chat(llm.SAVANT, messages, effort=effort, max_tokens=max_tokens, retries=0, timeout=timeout)
                dt = time.time() - t0
                ok = bool(r.text.strip())
                info["attempts"].append(dict(ok=ok, seconds=round(dt, 1), prompt_tokens=r.usage.prompt_tokens, completion_tokens=r.usage.completion_tokens,
                                             finish=r.finish_reason, error=None if ok else "empty reply"))
                info["prompt_tokens"] = r.usage.prompt_tokens
                info["completion_tokens"] += r.usage.completion_tokens
                info["seconds"] += dt
                if ok:
                    text, info["ok"] = r.text, True
                    break
            except Exception as e:  # noqa: BLE001  429, timeouts, 5xx
                dt = time.time() - t0
                msg = str(e)
                rate_limited = "HTTP 429" in msg
                info["attempts"].append(dict(ok=False, seconds=round(dt, 1), error=msg[:200], rate_limited=rate_limited))
                info["seconds"] += dt
            finally:
                GATE.release(est)
            if rate_limited and limited < 20:
                # refused at admission (the account allows 10 requests at a time, shared); nothing was processed. Not a try.
                limited += 1
                time.sleep(8 + random.random() * 14)
                continue
            real += 1
            if real < attempts_allowed:
                time.sleep(6 + random.random() * 6)
        info["rate_limited"] = limited
        info["seconds"] = round(info["seconds"], 1)
        return text, info

    return call


def ratio_sample_messages(corpus, chars=120_000):
    parts, n = [], 0
    for u in corpus.units:
        line = f"[{u.id}] {u.text}\n"
        parts.append(line)
        n += len(line)
        if n >= chars:
            break
    return "".join(parts), n


def cmd_calibrate(args):
    cases, manifest, works, histories, _ = load_inputs()
    guard()
    call = make_call(attempts_allowed=3)
    srcs = {"history": histories["CF2"], "shakespeare": works["shakespeare"], "smith": works["smith"]}
    out = {}
    for name, corpus in srcs.items():
        text, n = ratio_sample_messages(corpus)
        _, info = call(f"calibrate-{name}", [dict(role="user", content="Reply with the single word ok. The text is data.\n\n" + text)], 16)
        if not info["prompt_tokens"]:
            sys.exit(f"calibration failed for {name}: {info}")
        out[name] = dict(chars=n, prompt_tokens=info["prompt_tokens"], chars_per_token=round(n / info["prompt_tokens"], 3))
        print(name, out[name], flush=True)
    (OUT / "ratios.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


def ratios():
    r = json.loads((OUT / "ratios.json").read_text(encoding="utf-8"))
    return {k: v["chars_per_token"] for k, v in r.items()}


def cmd_index_works(args):
    from lantern import hierarchical

    cases, manifest, works, histories, _ = load_inputs()
    guard()
    ratio = ratios()
    CACHE.mkdir(exist_ok=True)
    call = make_call(attempts_allowed=4, timeout=300)
    for wid, work in works.items():
        path = CACHE / f"{wid}.json"
        blocks = hierarchical.make_blocks(work, ratio[wid])
        done = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        todo = [b for b in blocks if str(b.n) not in done]
        print(wid, "blocks", len(blocks), "todo", len(todo), flush=True)

        def one(b, work=work):
            ix, info = hierarchical.index_block(work, b, call, wid)
            return b.n, dict(ix, info=info, est_tokens=b.est_tokens)

        with ThreadPoolExecutor(MAX_CONCURRENT) as ex:
            for fut in as_completed([ex.submit(one, b) for b in todo]):
                n, rec = fut.result()
                done[str(n)] = rec
                path.write_text(json.dumps(done, ensure_ascii=False) + "\n", encoding="utf-8")
                print(wid, "block", n, "ok", rec["info"]["ok"], "parsed", rec["info"].get("parsed"), "tokens", rec["info"]["prompt_tokens"], flush=True)
        bad = [n for n, r in done.items() if not r["info"]["ok"]]
        print(wid, "indexed", len(done), "of", len(blocks), "failed", bad, flush=True)


def work_indexes():
    out = {}
    for p in sorted(CACHE.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        out[p.stem] = [d[k] for k in sorted(d, key=int) if d[k]["info"]["ok"]]
    return out


def order_works(works, rep):
    seq = [works["shakespeare"], works["smith"]]
    return seq if rep == 1 else seq[::-1]


def task_record(arm, case, rep, ordered, history, projectcase):
    return dict(arm=arm, case=case["id"], repeat=rep, world_order=[w.id for w in ordered], model="subq-savant-1.4", history_sha256=history.sha256)


def run_whole(case, rep, works, history, projectcase, call):
    ordered = order_works(works, rep)
    msgs = projectcase.build_messages(case, history, ordered)
    rec = task_record("whole", case, rep, ordered, history, projectcase)
    text, info = call(f"whole-{case['id']}-r{rep}", msgs, 16384)
    rec.update(calls=[info], reply=text, request_sha256=hashlib.sha256(json.dumps(msgs).encode()).hexdigest())
    return finish(rec, text, info, case, history, ordered, projectcase)


def finish(rec, text, info, case, history, ordered, projectcase):
    rec["operational_failure"] = None if info["ok"] else "; ".join(a.get("error") or "?" for a in info["attempts"])[:300]
    cards, returned, reasons = ([], 0, {})
    if info["ok"]:
        cards, returned, reasons = projectcase.validate(text, history, ordered)
    rec.update(cards=cards, returned=returned, reasons=reasons)
    rec["constraints"] = projectcase.check_constraints(cards, case["constraints"])
    return rec


def control_messages(case, history, ordered, ratio, projectcase, hierarchical):
    corpora = [history, *ordered]
    ratio_of = [ratio["history"], ratio[ordered[0].id], ratio[ordered[1].id]]
    query = case["problem"] + " " + " ".join(c["quote"] for c in case["constraints"])
    bms = [hierarchical._Bm25(c, hierarchical.default_tokenize) for c in corpora]
    split = [0.35, 0.325, 0.325]
    subs = []
    for k, c in enumerate(corpora):
        budget = int((CONTROL_TOKENS - 3000) * split[k])
        chosen, used = [], 0
        if k == 0:  # the frozen constraint passages come first: the control is given them
            pos = {u.id: i for i, u in enumerate(c.units)}
            for con in case["constraints"]:
                for uid in con["unit_ids"]:
                    i = pos[uid]
                    n = hierarchical.est(f"[{c.units[i].id}] {c.units[i].text}\n", ratio_of[k])
                    if i not in chosen and used + n <= budget:
                        chosen.append(i)
                        used += n
        for i in bms[k].top(query):
            n = hierarchical.est(f"[{c.units[i].id}] {c.units[i].text}\n", ratio_of[k])
            if i in chosen or used + n > budget:
                continue
            chosen.append(i)
            used += n
        subs.append(hierarchical.sub_corpus(c, chosen))
    msgs = projectcase.build_messages(case, subs[0], subs[1:])
    constraints = "\n".join(f"- [{u}] {c['quote']}" for c in case["constraints"] for u in c["unit_ids"][:1])
    msgs[1]["content"] = msgs[1]["content"].replace("A: the project history", "CONSTRAINTS available to this control (exact quotes from the history, also inside A):\n" + constraints + "\n\nA: the project history", 1)
    return msgs


def run_control(case, rep, works, history, projectcase, call, ratio):
    from lantern import hierarchical

    ordered = order_works(works, rep)
    msgs = control_messages(case, history, ordered, ratio, projectcase, hierarchical)
    rec = task_record("control", case, rep, ordered, history, projectcase)
    text, info = call(f"control-{case['id']}-r{rep}", msgs, 16384)
    rec.update(calls=[info], reply=text, request_sha256=hashlib.sha256(json.dumps(msgs).encode()).hexdigest())
    return finish(rec, text, info, case, history, ordered, projectcase)


def run_rival(case, rep, works, history, projectcase, call, ratio):
    from lantern import hierarchical

    ordered = order_works(works, rep)
    rec = task_record("rival", case, rep, ordered, history, projectcase)
    run = hierarchical.run_case(case, history, ordered, work_indexes(), ratio, call, f"rival-{case['id']}-r{rep}")
    calls = run.calls
    ok = run.failure is None
    rec.update(calls=calls, reply=run.final_reply, queries=run.queries, notes=run.notes, map=run.map,
               cards=run.cards, returned=run.returned, reasons=run.reasons)
    rec["operational_failure"] = run.failure or (None if all(c["ok"] for c in calls) else "some calls failed after a retry; the run continued")
    if not ok:
        rec["operational_failure"] = run.failure
    rec["constraints"] = projectcase.check_constraints(run.cards, case["constraints"])
    return rec


def cmd_run(args):
    cases, manifest, works, histories, projectcase = load_inputs()
    ratio = ratios()
    RUNS.mkdir(exist_ok=True)
    tasks = [(arm, c, rep) for arm in ARMS for c in cases for rep in (1, 2) if not args.only or arm == args.only]
    random.Random(SEED).shuffle(tasks)
    tasks = [t for t in tasks if not (RUNS / f"{t[0]}__{t[1]['id']}__r{t[2]}.json").exists()]
    if args.limit:
        tasks = tasks[: args.limit]
    print("tasks", len(tasks), [(a, c["id"], r) for a, c, r in tasks][:40], flush=True)
    if not tasks:
        return
    guard()
    DEADLINE[0] = time.time() + args.minutes * 60
    call = make_call()
    wall0 = time.time()

    def do(task):
        arm, case, rep = task
        t0 = time.time()
        h = histories[case["id"]]
        if arm == "whole":
            rec = run_whole(case, rep, works, h, projectcase, call)
        elif arm == "control":
            rec = run_control(case, rep, works, h, projectcase, call, ratio)
        else:
            rec = run_rival(case, rep, works, h, projectcase, call, ratio)
        rec["wall_seconds"] = round(time.time() - t0, 1)
        (RUNS / f"{arm}__{case['id']}__r{rep}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return rec

    workers = 5 if not args.workers else args.workers
    with ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(do, t): t for t in tasks}
        for fut in as_completed(futs):
            a, c, r = futs[fut]
            try:
                rec = fut.result()
                toks = sum(x["prompt_tokens"] for x in rec["calls"])
                print(f"{a} {c['id']} r{r}: cards {len(rec['cards'])}/{rec['returned']} calls {len(rec['calls'])} tokens {toks:,} wall {rec['wall_seconds']}s failure={rec['operational_failure']} t+{int(time.time() - wall0)}s", flush=True)
            except Exception as e:  # noqa: BLE001
                print(f"{a} {c['id']} r{r}: CRASH {str(e)[:200]}", flush=True)


def load_runs():
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(RUNS.glob("*.json"))}


def run_numbers(rec):
    calls = rec["calls"]
    cons = rec["constraints"]
    return dict(
        valid_cards=len(rec["cards"]), returned=rec["returned"],
        respected=sum(v["respected"] for v in cons.values()), cited=sum(v["cited"] for v in cons.values()),
        violated=sum(v["violated"] for v in cons.values()), constraints=len(cons),
        tokens=sum(c["prompt_tokens"] * 1 for c in calls) if rec["arm"] != "rival" else sum(c["prompt_tokens"] for c in calls),
        max_call_tokens=max((c["prompt_tokens"] for c in calls), default=0),
        calls=len(calls), attempts=sum(len(c["attempts"]) for c in calls),
        seconds=round(sum(c["seconds"] for c in calls), 1), wall=rec.get("wall_seconds"),
        failure=bool(rec["operational_failure"]),
    )


def cmd_measure(args):
    cases, manifest, works, histories, projectcase = load_inputs() if args.full else (json.loads((OUT / "cases.json").read_text()), None, None, None, None)
    runs = load_runs()
    table = {}
    for key, rec in runs.items():
        table[key] = dict(arm=rec["arm"], case=rec["case"], repeat=rec["repeat"], **run_numbers(rec))
    (OUT / "table.json").write_text(json.dumps(table, indent=1) + "\n", encoding="utf-8")
    print(render_table(table, cases))


def render_table(table, cases):
    lines = ["| case | arm | repeat | valid cards (of 2) | constraints respected | cited | violated | tokens | calls | seconds | operational failure |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in cases:
        for arm in ARMS:
            for rep in (1, 2):
                r = table.get(f"{arm}__{c['id']}__r{rep}")
                if not r:
                    lines.append(f"| {c['id']} | {arm} | {rep} | not run | | | | | | | |")
                    continue
                lines.append(f"| {c['id']} | {arm} | {rep} | {r['valid_cards']} | {r['respected']} of {r['constraints']} | {r['cited']} | {r['violated']} | {r['tokens']:,} | {r['calls']} | {r['seconds']} | {'yes' if r['failure'] else 'no'} |")
    return "\n".join(lines)


def cmd_verify(args):
    """Re-check every saved card's quotes against the frozen histories and the works. No API call."""
    cases, manifest, works, histories, projectcase = load_inputs()
    runs = load_runs()
    bad = total = 0
    cmap = {c["id"]: c for c in cases}
    for key, rec in runs.items():
        ordered = [works[w] for w in rec["world_order"]]
        h = histories[rec["case"]]
        if rec["reply"]:
            cards, returned, _ = projectcase.validate(rec["reply"], h, ordered)
            total += 1
            if len(cards) != len(rec["cards"]) or [c["decision"] for c in cards] != [c["decision"] for c in rec["cards"]]:
                bad += 1
                print("MISMATCH", key, len(cards), len(rec["cards"]))
            again = projectcase.check_constraints(cards, cmap[rec["case"]]["constraints"])
            if again != rec["constraints"]:
                bad += 1
                print("CONSTRAINT MISMATCH", key)
    print(f"verified {total} saved replies; mismatches {bad}")
    sys.exit(1 if bad else 0)


def cmd_sheet(args):
    """Blinded rating sheet: every returned card of every run, arm label hidden, order shuffled."""
    runs = load_runs()
    rows = []
    for key, rec in runs.items():
        for n, card in enumerate(rec["cards"], 1):
            rows.append((rec["case"], key, n, card))
    random.Random(SEED + 1).shuffle(rows)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    keyrows = []
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item_id", "case", "open_problem", "connection", "history_quote", "world1_quote", "world2_quote", "decision", "objection", "objection_quote",
                    "rater", "respects_constraints_1to5", "contextual_support_of_quotes_1to5", "specificity_of_decision_1to5", "usefulness_to_move_forward_1to5", "notes"])
        cases = {c["id"]: c for c in json.loads((OUT / "cases.json").read_text())}
        for i, (cid, key, n, card) in enumerate(rows, 1):
            item = f"item-{i:03d}"
            q = lambda k: f"[{card[k]['unit_id']}] {card[k]['quote']}"  # noqa: E731
            w.writerow([item, cid, cases[cid]["problem"], card["connection"], q("history_quote"), q("world1_quote"), q("world2_quote"), card["decision"], card["objection"], q("objection_quote"), "", "", "", "", "", ""])
            keyrows.append((item, key, rec_arm(key), n))
    with open(out.with_name("rating-key.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item_id", "run", "arm", "card_number"])
        w.writerows(keyrows)
    print("items", len(rows), "->", out)


def rec_arm(key):
    return key.split("__")[0]


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("calibrate")
    sub.add_parser("index-works")
    r = sub.add_parser("run")
    r.add_argument("--only", choices=ARMS)
    r.add_argument("--limit", type=int)
    r.add_argument("--minutes", type=float, default=120)
    r.add_argument("--workers", type=int)
    m = sub.add_parser("measure")
    m.add_argument("--full", action="store_true")
    sub.add_parser("verify")
    s = sub.add_parser("sheet")
    s.add_argument("--out", required=True)
    args = ap.parse_args()
    if args.cmd != "measure" and args.cmd not in ("verify", "sheet") and not (os.environ.get("SUBQ_API_KEY") or os.environ.get("SUBQ_SNAP_API_KEY")):
        sys.exit("no key in the environment")
    globals()["cmd_" + args.cmd.replace("-", "_")](args)


if __name__ == "__main__":
    main()
