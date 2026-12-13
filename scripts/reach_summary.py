"""Summaries of results/reach.json for the reach report. New file, offline.
Usage: python scripts/reach_summary.py [results/reach.json]   (prints markdown tables)"""
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ARM_ORDER = ["full:pair", "full:multi-work", "published", "short:condensed", "short:retrieval-overlap", "short:retrieval-naive"]


def q(vals):
    v = sorted(vals)
    if len(v) < 2:
        return (v[0],) * 3 if v else (None,) * 3
    a, b, c = statistics.quantiles(v, n=4, method="inclusive")
    return a, b, c


def f(x):
    return "-" if x is None else (str(int(x)) if float(x).is_integer() else f"{x:.1f}")


def depth(r):
    """Best a search engine can do: smaller of best keyword and best meaning rank (any pair, variant, direction)."""
    return min(r["best_keyword_rank"], r.get("best_meaning_rank", 10**9))


def share(rs, k, which):
    n = len(rs)
    if not n:
        return "-"
    if which == "both":
        c = sum(1 for r in rs if r["best_keyword_rank"] > k and r["best_meaning_rank"] > k)
    elif which == "kw":
        c = sum(1 for r in rs if r["best_keyword_rank"] > k)
    else:
        c = sum(1 for r in rs if r["best_meaning_rank"] > k)
    return f"{c}/{n} ({100*c/n:.0f}%)"


def table(groups, label="Arm"):
    L = [f"| {label} | n | kw median (Q1-Q3) | meaning median (Q1-Q3) | outside top 10 (both) | top 50 (both) | top 100 (both) |",
         "|---|---:|---|---|---|---|---|"]
    for name, rs in groups:
        if not rs:
            continue
        kq, mq = q([r["best_keyword_rank"] for r in rs]), q([r["best_meaning_rank"] for r in rs])
        L.append(f"| {name} | {len(rs)} | {f(kq[1])} ({f(kq[0])}-{f(kq[2])}) | {f(mq[1])} ({f(mq[0])}-{f(mq[2])}) | "
                 f"{share(rs,10,'both')} | {share(rs,50,'both')} | {share(rs,100,'both')} |")
    return "\n".join(L)


def main(path="results/reach.json"):
    d = json.loads(Path(path).read_text())
    recs = [r for r in d["records"] if "best_meaning_rank" in r]
    by_arm = defaultdict(list)
    for r in recs:
        by_arm[r["arm"]].append(r)
    uniq_full = [r for r in recs if r["arm"].startswith("full") or (r["arm"] == "published" and not r.get("duplicate_of"))]
    print("### Per arm (best over all cross-work pairs, both query variants, both directions)\n")
    print(table([(a, by_arm.get(a, [])) for a in ARM_ORDER] + [("FULL READ, all unique", uniq_full)]))
    print("\n### Per arm, main pair only (quote 1 vs quote 2, the two quotes from different works)\n")
    L = ["| Arm | n | kw median | meaning median | outside top 100 (both) |", "|---|---:|---|---|---|"]
    for a in ARM_ORDER:
        rs = by_arm.get(a, [])
        if not rs:
            continue
        kw = [r["keyword_rank_main"] for r in rs]
        mn = [r["meaning_rank_main"] for r in rs]
        c = sum(1 for r in rs if r["keyword_rank_main"] > 100 and r["meaning_rank_main"] > 100)
        L.append(f"| {a} | {len(rs)} | {f(statistics.median(kw))} | {f(statistics.median(mn))} | {c}/{len(rs)} ({100*c/len(rs):.0f}%) |")
    print("\n".join(L))
    print("\n### Median best rank as a share of the searched work (rank / units), per arm\n")
    L = ["| Arm | n | kw median % of pool | meaning median % of pool | median units searched | median shared content words (quotes+units) | median token distance (est, full arms) |", "|---|---:|---|---|---:|---:|---:|"]
    for a, rs in [(a, by_arm.get(a, [])) for a in ARM_ORDER] + [("FULL READ, all unique", uniq_full)]:
        if not rs:
            continue
        pool = [max(p["a_to_b"]["n_units"], 1) for p in (r["pairs"][0] for r in rs)]
        kwp = [100 * r["best_keyword_rank"] / n for r, n in zip(rs, pool)]
        mnp = [100 * r["best_meaning_rank"] / n for r, n in zip(rs, pool)]
        sh = [len(r["pairs"][0]["shared_content_words"]) for r in rs]
        dist = [r["token_distance_ab_est"] for r in rs if r.get("token_distance_ab_est")]
        L.append(f"| {a} | {len(rs)} | {statistics.median(kwp):.2f}% | {statistics.median(mnp):.2f}% | {f(statistics.median(pool))} | "
                 f"{f(statistics.median(sh))} | {f(statistics.median(dist)) if dist else '-'} |")
    print("\n".join(L))
    # by pair of works, within full-read arms (excluding published duplicates handled by caller via arm)
    pairs = defaultdict(list)
    for r in recs:
        if r in uniq_full:
            pairs[" x ".join(sorted(r["source_works"][:2]))].append(r)
    print("\n### Full-read connections by pair of works (published items counted once)\n")
    print(table(sorted(pairs.items()), "Pair of works"))
    shortp = defaultdict(list)
    for r in recs:
        if r["arm"].startswith("short"):
            shortp[" x ".join(sorted(r["source_works"][:2]))].append(r)
    print("\n### Short-context arms by pair of works\n")
    print(table(sorted(shortp.items()), "Pair of works"))

    def row(r):
        return (f"| {' / '.join(r['ids'])} | {r['arm']} | {' x '.join(r['source_works'][:2])} | "
                f"\"{r['quotes'][0]}\" / \"{r['quotes'][1]}\" | {r['best_keyword_rank']} | {r['best_meaning_rank']} | "
                f"{max(r['n_units_searched'])} |")
    hdr = ["| ids | arm | works | quotes (1 / 2) | best kw rank | best meaning rank | units searched |", "|---|---|---|---|---:|---:|---:|"]
    print("\n### 12 deepest connections (largest of: smaller of best keyword and best meaning rank), all arms\n")
    print("\n".join(hdr + [row(r) for r in sorted(recs, key=lambda r: -depth(r))[:12]]))
    full = uniq_full
    print("\n### 5 shallowest full-read connections\n")
    print("\n".join(hdr + [row(r) for r in sorted(full, key=depth)[:5]]))


if __name__ == "__main__":
    main(*sys.argv[1:])
