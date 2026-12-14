"""Worktable arms experiment: whole read vs a ~128K retrieval-and-exploration baseline.

Same object (Leonardo passage), same two works (Shakespeare, Smith), same PROMPT and the same
exact-quote validator as the Worktable. Needs the library texts (LANTERN_LIBRARY) and a SubQ key
in the environment (SUBQ_API_KEY or SUBQ_SNAP_API_KEY). Writes raw replies under results/worktable-arms/.

  python scripts/worktable_arms.py retrieval 1      # one retrieval run, id 1
  python scripts/worktable_arms.py whole 2          # one more whole run
  python scripts/worktable_arms.py measure          # per-arm numbers from the saved raw files
"""
import json
import math
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from lantern import catalog, llm, worktable  # noqa: E402
import reach_rank  # noqa: E402  (BM25 only; the embedding model is not installed here)

OUT = ROOT / "results" / "worktable-arms"
HEADER = "HOW SOMETHING MAY BE LEARNT EVERYWHERE."
WORKS = ["shakespeare", "smith"]
TARGET_WORDS = 25000
BUDGET_TOKENS = 128_000
WHOLE_TOKENS_SAVED = 2_169_598  # the saved example run, run 1 of the whole arm


def load_inputs():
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
    return text, works, words


def chat(messages, max_tokens, tries=6):
    """llm.chat with outer backoff on top of its own retries. Returns Reply or raises."""
    err = None
    for k in range(tries):
        try:
            r = llm.chat(llm.SAVANT, messages, effort="low", max_tokens=max_tokens, retries=1, timeout=800)
            if r.text.strip():
                return r, k
            err = RuntimeError(f"empty reply (finish {r.finish_reason}, prompt {r.usage.prompt_tokens}, completion {r.usage.completion_tokens}, {r.usage.latency_s:.0f}s)")
        except Exception as e:  # 429, timeouts: back off and retry
            err = e
        print(f"  try {k + 1} failed: {str(err)[:160]}", flush=True)
        time.sleep(min(20 * (k + 1), 120))
    raise RuntimeError(f"gave up after {tries} tries: {str(err)[:200]}")


def chars_per_token(text, works):
    total = len(worktable.PROMPT) + len(text) + sum(len(worktable.render(w)) for w in works)
    return total / WHOLE_TOKENS_SAVED


def fill(text, works, ranked, ratio):
    """ranked: per world, list of unit indexes in priority order. Fill ~BUDGET_TOKENS, keep document order."""
    fixed = len(worktable.PROMPT) + len(text) + 600
    per_world = (BUDGET_TOKENS * ratio - fixed) / 2
    chosen = []
    for w, order in zip(works, ranked):
        used, keep = 0, []
        for i in order:
            n = len(w.units[i].id) + len(w.units[i].text) + 4
            if used + n > per_world:
                continue
            keep.append(i)
            used += n
        chosen.append(sorted(set(keep)))
    return chosen


def sub_corpus(w, idx):
    from dataclasses import replace
    return replace(w, units=tuple(w.units[i] for i in idx))


def round_robin(lists):
    out, seen = [], set()
    for k in range(max((len(l) for l in lists), default=0)):
        for l in lists:
            if k < len(l) and l[k] not in seen:
                seen.add(l[k])
                out.append(l[k])
    return out


def top_by(bm, query):
    s = bm.scores(query)
    return [i for i in sorted(range(len(s)), key=lambda i: (-s[i], i)) if s[i] > 0]


EXPLORE = (
    'You have read the retrieved passages above and returned cards. The passages were retrieved by keyword search, '
    'so you did not see the whole of World 1 or World 2. Now say what you want to look for next. Return one JSON object '
    '{"world1":["theme or term or short phrase", ...],"world2":["theme or term or short phrase", ...]} with 6 to 10 items per world, '
    'chosen to find passages that would make better three-way pairings with the maker\'s object. Plain words, no quotation marks inside items.'
)


def run_retrieval(rid):
    text, works, words = load_inputs()
    ratio = chars_per_token(text, works)
    bms = [reach_rank.BM25([u.text for u in w.units]) for w in works]
    rec = dict(arm="retrieval", run=rid, chars_per_token=round(ratio, 3), failures=[])
    # round 1: object as the query
    ranked1 = [top_by(bm, text) for bm in bms]
    ctx1 = fill(text, works, ranked1, ratio)
    sub1 = [sub_corpus(w, i) for w, i in zip(works, ctx1)]
    print("round1 request", flush=True)
    r1, k1 = chat(worktable.build_messages(text, sub1), 16384)
    print("round1 done", r1.usage.prompt_tokens, flush=True)
    c1, d1, why1 = worktable.validate(text, works, r1.text)
    rec["round1"] = dict(prompt_tokens=r1.usage.prompt_tokens, seconds=round(r1.usage.latency_s, 1), attempts=k1 + 1,
                         units=[len(i) for i in ctx1], reply=r1.text, cards=c1, dropped=d1, reasons=why1)
    # exploration: the model names what to look for next
    msgs = worktable.build_messages(text, sub1) + [dict(role="assistant", content=r1.text), dict(role="user", content=EXPLORE)]
    r2, k2 = chat(msgs, 2000)
    terms = {}
    try:
        raw = r2.text[r2.text.index("{"): r2.text.rindex("}") + 1]
        data = json.loads(raw)
        terms = {k: [str(t) for t in data.get(k, []) if isinstance(t, str)][:10] for k in ("world1", "world2")}
    except ValueError:
        rec["failures"].append("exploration reply was not JSON")
    rec["explore"] = dict(prompt_tokens=r2.usage.prompt_tokens, seconds=round(r2.usage.latency_s, 1), attempts=k2 + 1, reply=r2.text, terms=terms)
    # round 2: retrieve with those terms first, then fill with round-1 top passages
    ranked2 = []
    for key, bm, base in zip(("world1", "world2"), bms, ranked1):
        lists = [top_by(bm, t) for t in terms.get(key, [])]
        ranked2.append(round_robin(lists) + base)
    ctx2 = fill(text, works, ranked2, ratio)
    sub2 = [sub_corpus(w, i) for w, i in zip(works, ctx2)]
    r3, k3 = chat(worktable.build_messages(text, sub2), 16384)
    c3, d3, why3 = worktable.validate(text, works, r3.text)
    rec["round2"] = dict(prompt_tokens=r3.usage.prompt_tokens, seconds=round(r3.usage.latency_s, 1), attempts=k3 + 1,
                         units=[len(i) for i in ctx2], reply=r3.text, cards=c3, dropped=d3, reasons=why3)
    rec["context_units"] = dict(round1=[[works[j].units[i].id for i in ctx1[j]] for j in range(2)],
                                round2=[[works[j].units[i].id for i in ctx2[j]] for j in range(2)])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"retrieval-{rid}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("retrieval", rid, "r1 tokens", rec["round1"]["prompt_tokens"], "cards", len(c1), "| r2 tokens", rec["round2"]["prompt_tokens"], "cards", len(c3))


def run_whole(rid):
    text, works, words = load_inputs()
    r, k = chat(worktable.build_messages(text, works), 8192)
    cards, dropped, why = worktable.validate(text, works, r.text)
    rec = dict(arm="whole", run=rid, prompt_tokens=r.usage.prompt_tokens, seconds=round(r.usage.latency_s, 1), attempts=k + 1,
               reply=r.text, cards=cards, dropped=dropped, reasons=why)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"whole-{rid}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("whole", rid, "tokens", rec["prompt_tokens"], "cards", len(cards), "dropped", dropped)


def raw_count(reply):
    try:
        return len(json.loads(reply)["cards"])
    except (ValueError, KeyError, TypeError):
        return 0


def quotes(cards):
    """(world, unit_id, kind, pct) for every verified work quote."""
    out = []
    for c in cards:
        for kind in ("world1_quote", "world2_quote", "breaks"):
            q = c[kind]
            out.append((q["work"], q["unit_id"], kind, q["position_pct"]))
    return out


def stats(label, cards, raw):
    q = quotes(cards)
    pcts = [p for _, _, _, p in q]
    mean = sum(pcts) / len(pcts) if pcts else float("nan")
    return dict(label=label, returned=raw, verified=len(cards), quotes=len(q), mean_depth=round(mean, 1),
                min_depth=min(pcts, default=None), max_depth=max(pcts, default=None),
                depths=[(w, k, p) for w, _, k, p in q])


def measure():
    results = []
    saved = json.loads((ROOT / "web/data/worktable-example.json").read_text())
    whole = [dict(run=1, prompt_tokens=saved["tokens"], cards=saved["cards"], raw=len(saved["cards"]) + saved["dropped"], source="web/data/worktable-example.json")]
    p = OUT / "whole-2.json"
    if p.exists():
        d = json.loads(p.read_text())
        whole.append(dict(run=2, prompt_tokens=d["prompt_tokens"], cards=d["cards"], raw=raw_count(d["reply"]), source=str(p.name)))
    whole_units = set()
    for w in whole:
        for _, uid, _, _ in quotes(w["cards"]):
            whole_units.add(uid)
    report = dict(whole=[], retrieval=[])
    for w in whole:
        s = stats(f"whole run {w['run']}", w["cards"], w["raw"])
        s["prompt_tokens"] = w["prompt_tokens"]
        report["whole"].append(s)
    for f in sorted(OUT.glob("retrieval-*.json")):
        d = json.loads(f.read_text())
        ctx1 = {u for l in d["context_units"]["round1"] for u in l}
        ctx2 = {u for l in d["context_units"]["round2"] for u in l}
        for name, rnd, ctx in (("round1", d["round1"], ctx1), ("round2 final", d["round2"], ctx2)):
            s = stats(f"retrieval run {d['run']} {name}", rnd["cards"], raw_count(rnd["reply"]))
            s["prompt_tokens"] = rnd["prompt_tokens"]
            report["retrieval"].append(s)
        # coverage of each whole run's verified passages
        d["_cov"] = {}
        for w in whole:
            ids = {uid for _, uid, _, _ in quotes(w["cards"])}
            d["_cov"][w["run"]] = dict(total=len(ids), in_final=len(ids & ctx2), in_either=len(ids & (ctx1 | ctx2)))
        report["retrieval"][-1]["coverage"] = d["_cov"]
        report["retrieval"][-1]["overlap_with_whole_cards"] = None
        # exact same passage chosen by retrieval cards as by whole cards
        rids = {uid for _, uid, _, _ in quotes(d["round2"]["cards"])}
        report["retrieval"][-1]["shared_passages_with_whole"] = len(rids & whole_units)
        report["retrieval"][-1]["final_passages"] = len(rids)
    print(json.dumps(report, indent=1, default=list))
    (OUT / "measure.json").write_text(json.dumps(report, indent=1, default=list) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if not (os.environ.get("SUBQ_API_KEY") or os.environ.get("SUBQ_SNAP_API_KEY")) and sys.argv[1] != "measure":
        sys.exit("no key in environment")
    cmd = sys.argv[1]
    if cmd == "retrieval":
        run_retrieval(int(sys.argv[2]))
    elif cmd == "whole":
        run_whole(int(sys.argv[2]))
    else:
        measure()
