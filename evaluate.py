#!/usr/bin/env python3
"""
Evaluation on dictionary/pairs.tsv (built by build_dictionary.py).

  python evaluate.py --train train --eval dev             # tuning
  python evaluate.py --train train,dev --eval test        # final numbers; run once, after tuning on dev

Both directions are scored. A query counts as a hit at k when one of its gold translations is among the top k
candidates (case-insensitive for English). "reachable" = a gold answer exists in the candidate set at all, so a
filter cannot hide a loss. 95% intervals are Wilson intervals.
"word forms merged" (R20) scores the list the translator shows: the top-20 candidates folded into groups of forms of one
word (wordforms.py: vaccine / vaccines / vaccination = one slot); a slot is a hit when any of its forms is a gold answer.
"""
import argparse
import collections
import csv
import math

import numpy as np

from core.nn_core import Model
from core.wordforms import group

GROUP_POOL = 20   # candidates fetched before folding word forms (the re-ranker re-orders 20)


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d


def load_pairs(model, splits, flag=None, path="dictionary/pairs.tsv"):
    """Pairs of the given splits whose words are in the loaded vocabularies. flag='train_ok'/'test_ok' filters."""
    out, skipped = [], 0
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["split"] not in splits or (flag and r[flag] != "1"):
                continue
            tok, _ = model.resolver.resolve(r["en"])
            if r["ne"] not in model.ne_idx or tok is None or tok not in model.en_idx:
                skipped += 1
                continue
            r.update(ne_i=model.ne_idx[r["ne"]], en_i=model.en_idx[tok], en_tok=tok)
            out.append(r)
    return out, skipped


def train_pairs(model, splits):
    pairs, skipped = load_pairs(model, splits, flag="train_ok")
    return [(r["ne_i"], r["en_i"]) for r in pairs], skipped


def rank_of(cands, gold_test, limit=10):
    for rank, c in enumerate(cands[:limit], 1):
        if gold_test(c):
            return rank
    return None


def group_rank(cands, gold, lang):
    """Rank of the first word-form group (wordforms.group) that contains a gold answer."""
    for rank, g in enumerate(group(cands, lang), 1):
        if any(c in gold for c in g):
            return rank
    return None


def eval_ne_to_en(model, pairs, normalized=False, topn=10):
    """normalized=False: look the Nepali word up exactly (isolates the alignment). True: go through ne_normalize."""
    groups = collections.defaultdict(list)
    for r in pairs:
        groups[r["ne"]].append(r)
    keys_ok = {model.en_words[i].lower() for i in model.sel_en}
    rows, qs = [], []
    for ne, rs in groups.items():
        idx = model.ne_idx[ne]
        if normalized:
            resolved = model.normalizer.resolve(ne)[0]
            idx = model.ne_idx[resolved] if resolved is not None else None
        qs.append((ne, rs, idx))
    live = [q for q in qs if q[2] is not None]
    tops = dict(zip([q[0] for q in live], model.ne_to_en_idx([q[2] for q in live], max(topn, GROUP_POOL)))) if live else {}
    for ne, rs, idx in qs:
        gold = {r["en_tok"].lower() for r in rs}
        cands = [model.en_words[i].lower() for i, _, _ in tops.get(ne, [])]
        rows.append(dict(q=ne, source=rs[0]["source"], tag=rs[0]["tag"], loan=rs[0]["loan"], rank=rank_of(cands, lambda c: c in gold, topn),
                         grank=group_rank(cands, gold, "en"),
                         reachable=bool(gold & keys_ok), top1=cands[0] if cands else None, gold=sorted(gold)))
    return rows


def eval_en_to_ne(model, pairs, topn=10):
    groups = collections.defaultdict(list)
    for r in pairs:
        groups[r["en_tok"].lower()].append(r)
    ne_ok = {model.ne_words[i] for i in model.sel_ne}
    qs = []
    for key, rs in groups.items():
        tok, _ = model.resolver.resolve(rs[0]["en"])
        qs.append((key, rs, model.en_idx[tok] if tok is not None else None))
    live = [q for q in qs if q[2] is not None]
    tops = dict(zip([q[0] for q in live], model.en_to_ne_idx([q[2] for q in live], max(topn, GROUP_POOL)))) if live else {}
    rows = []
    for key, rs, idx in qs:
        gold = {r["ne"] for r in rs}
        cands = [model.ne_words[i] for i, _, _ in tops.get(key, [])]
        rows.append(dict(q=key, source=rs[0]["source"], tag=rs[0]["tag"], loan=rs[0]["loan"], rank=rank_of(cands, lambda c: c in gold, topn),
                         grank=group_rank(cands, gold, "ne"),
                         reachable=bool(gold & ne_ok), top1=cands[0] if cands else None, gold=sorted(gold)))
    return rows


def summarize(rows, label, out=print):
    n = len(rows)
    if n == 0:
        out(f"  {label:34} n=0")
        return {}
    res = {}
    for k in (1, 5, 10):
        h = sum(1 for r in rows if r["rank"] is not None and r["rank"] <= k)
        lo, hi = wilson(h, n)
        res[k] = (h / n, lo, hi)
    unreach = sum(1 for r in rows if not r["reachable"])
    out(f"  {label:34} n={n:>4}  P@1 {res[1][0]:5.1%} [{res[1][1]:4.0%}-{res[1][2]:4.0%}]  P@5 {res[5][0]:5.1%}  P@10 {res[10][0]:5.1%}  unreachable {unreach}")
    # labels that start with a space are breakdowns (per source, loanwords): no merged-forms line for those
    if not label.startswith(" ") and all("grank" in r for r in rows):
        g = {k: sum(1 for r in rows if r["grank"] is not None and r["grank"] <= k) for k in (1, 5, 10)}
        lo, hi = wilson(g[5], n)
        out(f"  {'   word forms merged (as shown)':34} n={n:>4}  P@1 {g[1]/n:5.1%}  P@5 {g[5]/n:5.1%} [{lo:4.0%}-{hi:4.0%}]  P@10 {g[10]/n:5.1%}")
        res["grouped"] = {k: g[k] / n for k in g}
    return res


def report(model, pairs, title, out=print):
    out(f"\n{title}")
    results = {}
    for name, rows in (("ne->en (exact word)", eval_ne_to_en(model, pairs, False)),
                       ("ne->en (via normalizer)", eval_ne_to_en(model, pairs, True)),
                       ("en->ne", eval_en_to_ne(model, pairs))):
        results[name] = summarize(rows, name, out)
        if name != "ne->en (via normalizer)":
            for src in ("seed", "verb", "pilot", "expand"):
                summarize([r for r in rows if r["source"] == src], "   source=" + src, out)
            if name.startswith("ne->en"):
                summarize([r for r in rows if r["source"] == "seed" and r["loan"] == "1"], "   seed loanwords", out)
                summarize([r for r in rows if r["source"] == "seed" and r["loan"] == "0"], "   seed native words", out)
        results[name + " rows"] = rows
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--train", default="train")
    ap.add_argument("--eval", default="dev")
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--en-n", type=int, default=200000)
    ap.add_argument("--no-csls", action="store_true")
    ap.add_argument("--no-filters", action="store_true")
    ap.add_argument("--allow-phrases", action="store_true")
    ap.add_argument("--mapping", default="lstsq", choices=["lstsq", "procrustes"])
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--model", help="evaluate a saved model (from train.py) instead of training")
    ap.add_argument("--no-rerank", action="store_true", help="with --model: switch the re-ranker off")
    a = ap.parse_args()
    if a.model:
        model = Model.load(a.model)
        print(f"loaded {a.model}/ (trained on splits {model.meta.get('train_splits')}, {model.meta.get('train_pairs')} pairs)")
        model.use_rerank = not a.no_rerank
        print("mapping:", model.cfg["mapping"])
        print("re-ranker:", "on" if model.reranker is not None and model.use_rerank else "off")
    else:
        model = Model(en_n=a.en_n, k=a.k, csls=not a.no_csls, use_filters=not a.no_filters, allow_phrases=a.allow_phrases, mapping=a.mapping)
        tr, skipped = train_pairs(model, set(a.train.split(",")))
        induced = model.fit(tr, rounds=a.rounds)
        print(f"trained on splits {a.train}: {len(tr)} pairs ({skipped} skipped: word not in vocabulary), last refinement added {induced}")
    pairs, sk = load_pairs(model, set(a.eval.split(",")), flag="test_ok")
    report(model, pairs, f"split={a.eval} ({len(pairs)} pairs, {sk} skipped)")


if __name__ == "__main__":
    main()
