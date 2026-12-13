"""Reach rank: could a search engine have paired these two passages?  (new file, offline, no model API calls)

For every verified connection (quotes a in work A, b in work B, optional challenge quote c), take one quoted
passage as the search query, search ALL units of the OTHER work, and record the rank of the partner unit.

Keyword search : BM25 (pure python, k1=1.5, b=0.75, Lucene idf), lowercase, tokens = runs of letters/digits
                 (apostrophes dropped), len>=2, stopwords removed, no stemming.
Meaning search : local sentence-transformers model (default BAAI/bge-small-en-v1.5), cosine, unit embeddings
                 cached per work on disk (numpy .npy) under <out>/emb/ (git-ignored).
Variants       : (q) the exact quote as query, (u) the whole unit containing the quote as query.
Directions     : a->B and b->A (and every other cross-work pair when a challenge quote exists).
Rank           : 1 + (#units with strictly higher score) + (#units with equal score and lower unit index).
                 Deterministic. The connection's best rank is the smallest over variants and directions.

Usage (repo root):  PYTHONPATH=src python scripts/reach_rank.py [--no-embed] [--out results]
Embedding needs sentence-transformers (use a separate venv; the repo environment is not touched).
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import math
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

STOPWORDS = frozenset("""
a about above after again against all also am an and any are aren't as at be because been before being below
between both but by can can't cannot could couldn't did didn't do does doesn't doing don't down during each few
for from further had hadn't has hasn't have haven't having he he'd he'll he's her here here's hers herself him
himself his how how's i i'd i'll i'm i've if in into is isn't it it's its itself let's me more most mustn't my
myself no nor not of off on once only or other ought our ours ourselves out over own same shan't she she'd she'll
she's should shouldn't so some such than that that's the their theirs them themselves then there there's these they
they'd they'll they're they've this those through to too under until up very was wasn't we we'd we'll we're we've
were weren't what what's when when's where where's which while who who's whom why why's with won't would wouldn't
you you'd you'll you're you've your yours yourself yourselves
shall unto thee thou thy thine ye hath doth hast art yea lo upon may might must will yet however thus
""".split())
_TOK = re.compile(r"[^\W_]+", re.UNICODE)
K1, B = 1.5, 0.75
EMB_MODEL = "BAAI/bge-small-en-v1.5"


def norm(t: str) -> str:
    return " ".join(t.split())


def tokenize(text: str) -> list[str]:
    text = text.casefold().replace("'", "").replace("’", "")
    return [w for w in _TOK.findall(text) if len(w) >= 2 and w not in STOPWORDS]


class BM25:
    """Inverted-index BM25 over a list of texts. Scores for all docs via .scores(query)."""

    def __init__(self, texts):
        self.n = len(texts)
        self.postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
        self.dl = []
        for i, t in enumerate(texts):
            toks = tokenize(t)
            self.dl.append(len(toks))
            for w, c in Counter(toks).items():
                self.postings[w].append((i, c))
        self.avg = (sum(self.dl) / self.n) if self.n else 0.0
        self.idf = {w: math.log(1 + (self.n - len(p) + 0.5) / (len(p) + 0.5)) for w, p in self.postings.items()}

    def scores(self, query: str):
        s = [0.0] * self.n
        for w in set(tokenize(query)):  # query terms counted once
            p = self.postings.get(w)
            if not p:
                continue
            idf = self.idf[w]
            for i, tf in p:
                denom = tf + K1 * (1 - B + B * self.dl[i] / (self.avg or 1.0))
                s[i] += idf * tf * (K1 + 1) / denom
        return s


def rank_of(scores, target: int) -> int:
    """1 + strictly greater + equal-with-lower-index. Deterministic, ties broken by unit order."""
    t = scores[target]
    return 1 + sum(1 for i, v in enumerate(scores) if v > t or (v == t and i < target))


def tie_size(scores, target: int) -> int:
    t = scores[target]
    return sum(1 for v in scores if v == t)


def shared_words(a: str, b: str) -> list[str]:
    return sorted(set(tokenize(a)) & set(tokenize(b)))


# ---------------------------------------------------------------- loading works / connections
class Library:
    def __init__(self):
        from lantern import catalog
        self.index = catalog.index()
        self._catalog = catalog
        self.books, self.pos, self.text_by_id, self._bm25 = {}, {}, {}, {}

    def book(self, key):
        if key not in self.books:
            b = self._catalog.load(self.index[key])
            self.books[key] = b
            self.pos[key] = {u.id: i for i, u in enumerate(b.units)}
        return self.books[key]

    def bm25(self, key):
        if key not in self._bm25:
            self._bm25[key] = BM25([u.text for u in self.book(key).units])
        return self._bm25[key]

    def world_of_unit(self, uid, worlds):
        hits = []
        for w in worlds:
            self.book(w)
            if uid in self.pos[w]:
                hits.append(w)
        return hits


def verify_item(lib: Library, worlds, raw):
    """Same rule as the repo's exact-span check, any number of works. Returns (item|None, reason)."""
    try:
        refs = raw["sources"]
        if len(refs) != 3:
            return None, "need three sources"
        out, used = [], set()
        for r in refs:
            uid, quote = r["unit_id"], norm(r["quote"])
            hits = lib.world_of_unit(uid, worlds)
            if len(hits) != 1 or uid in used:
                return None, "unknown or repeated passage"
            w = hits[0]
            u = lib.book(w).units[lib.pos[w][uid]]
            if len(quote) < 8 or len(quote) > 600 or quote not in norm(u.text):
                return None, "span mismatch"
            used.add(uid)
            out.append(dict(unit_id=uid, world=w, quote=quote))
        if out[0]["world"] == out[1]["world"]:
            return None, "first two quotes from the same work"
        return dict(question=raw.get("question", ""), sources=out), None
    except (KeyError, TypeError):
        return None, "malformed item"


def items_from_file(path: Path):
    """Yield (arm, worlds, raw_items) for every file layout we know. Unknown layout -> reported by caller."""
    d = json.loads(path.read_text())
    if isinstance(d, dict) and "text" in d and "worlds" in d:  # mining / dec13 raw reply
        try:
            items = json.loads(d["text"]).get("items", [])
        except Exception:
            raise ValueError(f"reply is not valid JSON (finish_reason={d.get('finish_reason')}), no connections recoverable")
        yield d.get("mode", "?"), d["worlds"], items
    elif isinstance(d, dict) and "items" in d and "versions" in d:  # web/data/discoveries*.json (published)
        by = defaultdict(list)
        for it in d["items"]:
            by[tuple(it["worlds"])].append(it)
        for w, its in by.items():
            yield "published", list(w), its
    elif isinstance(d, dict) and "worlds" in d and "items" in d:  # shelf req-*.json
        yield "shelf", [w if isinstance(w, str) else w["id"] for w in d["worlds"]], d["items"]
    else:
        return


def arm_of(path: Path, mode: str):
    n = path.name
    if "/web/data/" in str(path):
        return "published"
    if n.startswith("retrieval-overlap"):
        return "short:retrieval-overlap"
    if n.startswith("retrieval-naive"):
        return "short:retrieval-naive"
    if n.startswith("condensed"):
        return "short:condensed"
    if n.startswith("full-three") or n.startswith("req-shelf") or "shelf" in n:
        return "full:multi-work"
    if n.startswith("full-") or n.startswith("req-"):
        return "full:pair"
    return mode


def collect(root: Path):
    files = (
        sorted(glob.glob(str(root / "_data/mining/full-*.json")))
        + sorted(glob.glob(str(root / "_data/mining/condensed-*.json")))
        + sorted(glob.glob(str(root / "_data/lantern-dec13/*.json")))
        + sorted(glob.glob(str(root / "_data/dec13-shelf/req-*.json")))
        + sorted(glob.glob(str(root / "web/data/discoveries*.json")))
    )
    return [Path(f) for f in files if not f.endswith("metrics.json")]


# ---------------------------------------------------------------- embeddings
class Embedder:
    def __init__(self, model_name, cache_dir: Path, lib: Library):
        from sentence_transformers import SentenceTransformer
        import numpy as np
        self.np = np
        self.name = model_name
        self.model = SentenceTransformer(model_name, device=None)
        self.model.max_seq_length = 256
        self.cache = cache_dir
        self.cache.mkdir(parents=True, exist_ok=True)
        self.lib = lib
        self.mats = {}
        self.units_embedded = 0
        self.embed_seconds = 0.0
        self.device = str(self.model.device)

    def _enc(self, texts, bs=64):
        t0 = time.time()
        v = self.model.encode(texts, batch_size=bs, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)
        self.embed_seconds += time.time() - t0
        return v

    def matrix(self, key):
        if key in self.mats:
            return self.mats[key]
        b = self.lib.book(key)
        tag = hashlib.sha256((self.name + b.sha256 + "256").encode()).hexdigest()[:16]
        f = self.cache / f"{key}-{tag}.npy"
        if f.exists():
            m = self.np.load(f)
        else:
            print(f"  embedding {key}: {len(b.units)} units", flush=True)
            # sort by length for speed; restore order after
            order = sorted(range(len(b.units)), key=lambda i: len(b.units[i].text))
            v = self._enc([b.units[i].text for i in order])
            m = self.np.zeros_like(v)
            m[order] = v
            self.np.save(f, m.astype("float32"))
            self.units_embedded += len(b.units)
        self.mats[key] = m
        return m

    def scores(self, key, query_text):
        q = self._enc([query_text])[0]
        return (self.matrix(key) @ q).tolist()


# ---------------------------------------------------------------- core measurement
def measure_pair(lib, emb, src_q, src_t):
    """Query = passage from src_q's work, searched over src_t's work, target = src_t's unit."""
    tw = src_t["world"]
    tpos = lib.pos[tw][src_t["unit_id"]]
    qunit = lib.book(src_q["world"]).units[lib.pos[src_q["world"]][src_q["unit_id"]]]
    out = {"query_unit": src_q["unit_id"], "target_unit": src_t["unit_id"], "searched_work": tw,
           "n_units": len(lib.book(tw).units)}
    bm = lib.bm25(tw)
    for name, qtext in (("quote", src_q["quote"]), ("unit", qunit.text)):
        s = bm.scores(qtext)
        out[f"kw_{name}"] = rank_of(s, tpos)
        out[f"kw_{name}_ties"] = tie_size(s, tpos)
        if emb is not None:
            s2 = emb.scores(tw, qtext)
            out[f"mn_{name}"] = rank_of(s2, tpos)
    return out


def measure_connection(lib, emb, item):
    srcs = item["sources"]
    pairs = []
    for i in range(3):
        for j in range(i + 1, 3):
            if srcs[i]["world"] == srcs[j]["world"]:
                continue
            fwd = measure_pair(lib, emb, srcs[i], srcs[j])
            bwd = measure_pair(lib, emb, srcs[j], srcs[i])
            ua = lib.book(srcs[i]["world"]).units[lib.pos[srcs[i]["world"]][srcs[i]["unit_id"]]].text
            ub = lib.book(srcs[j]["world"]).units[lib.pos[srcs[j]["world"]][srcs[j]["unit_id"]]].text
            kws = [fwd["kw_quote"], fwd["kw_unit"], bwd["kw_quote"], bwd["kw_unit"]]
            rec = dict(pair=[i, j], units=[srcs[i]["unit_id"], srcs[j]["unit_id"]],
                       works=[srcs[i]["world"], srcs[j]["world"]], a_to_b=fwd, b_to_a=bwd, best_keyword=min(kws),
                       shared_content_words=shared_words(srcs[i]["quote"] + " " + ua, srcs[j]["quote"] + " " + ub),
                       shared_words_quotes_only=shared_words(srcs[i]["quote"], srcs[j]["quote"]))
            if emb is not None:
                rec["best_meaning"] = min(fwd["mn_quote"], fwd["mn_unit"], bwd["mn_quote"], bwd["mn_unit"])
            pairs.append(rec)
    return pairs


def prompt_offsets(lib, worlds):
    """Char offset of each unit in a prompt that renders works in order as '[id] text' lines (collision.render)."""
    offs, pos = {}, 0
    for w in worlds:
        for u in lib.book(w).units:
            offs[u.id] = pos
            pos += len(f"[{u.id}] {u.text}") + 1
        pos += 40  # header and blank lines between works (approximate)
    return offs


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="results")
    ap.add_argument("--no-embed", action="store_true")
    ap.add_argument("--model", default=EMB_MODEL)
    ap.add_argument("--only", default="", help="substring filter on file path")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(root / "src"))
    t0 = time.time()
    lib = Library()
    emb = None if a.no_embed else Embedder(a.model, out / "emb", lib)
    records, skipped, included = [], [], []
    for path in collect(root):
        if a.only and a.only not in str(path):
            continue
        rel = str(path.relative_to(root))
        n_before = len(records)
        seen_layout = False
        try:
            gen = list(items_from_file(path))
        except Exception as e:
            skipped.append(dict(file=rel, reason=str(e)))
            continue
        for mode, worlds, raws in gen:
            seen_layout = True
            for k, raw in enumerate(raws):
                try:
                    item, why = verify_item(lib, worlds, raw)
                except KeyError as e:
                    item, why = None, f"unknown work {e}"
                if item is None:
                    skipped.append(dict(file=rel, index=k, question=str(raw.get("question", ""))[:90], reason=why))
                    continue
                pairs = measure_connection(lib, emb, item)
                if not pairs:
                    skipped.append(dict(file=rel, index=k, question=item["question"][:90], reason="no cross-work pair"))
                    continue
                offs = prompt_offsets(lib, worlds)
                main_pair = next((p for p in pairs if p["pair"] == [0, 1]), pairs[0])
                best = min(pairs, key=lambda p: (p["best_keyword"] + p.get("best_meaning", 0)))
                dist = None
                arm = arm_of(path, mode)
                if arm.startswith("short:") is False and all(s["unit_id"] in offs for s in item["sources"]):
                    c = [offs[s["unit_id"]] for s in item["sources"]]
                    dist = round(abs(c[0] - c[1]) / 3.9)
                rec = dict(file=rel, arm=arm, worlds=worlds, question=item["question"],
                           ids=[s["unit_id"] for s in item["sources"]], quotes=[s["quote"] for s in item["sources"]],
                           source_works=[s["world"] for s in item["sources"]], pairs=pairs,
                           main_pair=main_pair["pair"], best_pair=best["pair"],
                           keyword_rank_main=main_pair["best_keyword"], keyword_rank_best_pair=best["best_keyword"],
                           best_keyword_rank=min(p["best_keyword"] for p in pairs),
                           n_units_searched=[p["a_to_b"]["n_units"] for p in (main_pair,)] + [main_pair["b_to_a"]["n_units"]],
                           token_distance_ab_est=dist)
                if emb is not None:
                    rec["meaning_rank_main"] = main_pair["best_meaning"]
                    rec["meaning_rank_best_pair"] = best["best_meaning"]
                    rec["best_meaning_rank"] = min(p["best_meaning"] for p in pairs)
                records.append(rec)
        if not seen_layout:
            skipped.append(dict(file=rel, reason="no connection layout (no quotes in file)"))
        included.append(dict(file=rel, connections=len(records) - n_before))
    first = {}
    for r in records:  # an item published from a mining file appears twice: flag the published copy
        key = frozenset(r["ids"])
        if r["arm"] != "published":
            first.setdefault(key, r["file"])
    for r in records:
        r["duplicate_of"] = first.get(frozenset(r["ids"])) if r["arm"] == "published" else None
    meta = dict(model=None if emb is None else emb.name, device=None if emb is None else emb.device,
                bm25=dict(k1=K1, b=B, idf="lucene", stopwords=len(STOPWORDS)),
                units_embedded_this_run=0 if emb is None else emb.units_embedded,
                embed_seconds=0 if emb is None else round(emb.embed_seconds, 1),
                wall_seconds=round(time.time() - t0, 1), files=included, skipped=skipped)
    (out / "reach.json").write_text(json.dumps(dict(meta=meta, records=records), ensure_ascii=False, indent=1))
    print(f"{len(records)} connections, {len(skipped)} skipped, {meta['wall_seconds']}s -> {out/'reach.json'}")
    return records, meta


if __name__ == "__main__":
    main()
