"""R18: does a different Nepali embedding align better with GoogleNews English?

Compares the IEEE word2vec Nepali vectors (cache/ne, the current system) with fastText Common Crawl Nepali vectors
(cache/ft_ne, cc.ne.300) on exactly the same dictionary pairs, the same 5 grouped folds and the same pipeline
(Procrustes + 3 refinement rounds, CSLS, candidate filters, no re-ranker). Only train+dev pairs; test split not used.
Pairs are kept only if the Nepali word is in BOTH top-100k vocabularies, so neither embedding gets easier words.

Also reports the in-sample ceiling (rotation fitted on the very pairs it is scored on) for each embedding.
  python experiments/r18_embedding_compare.py
"""
import collections
import random
import sys
import time

sys.path.insert(0, ".")
from evaluate import eval_en_to_ne, eval_ne_to_en, load_pairs, wilson
from core.nn_core import Model

K = 5
EMB = {"IEEE word2vec (current)": "cache/ne", "fastText cc.ne.300": "cache/ft_ne"}


def cpl(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


def variant(a, b, minlen):
    """Same word up to its ending (vaccine ~ vaccines, सरकार ~ सरकारको); same rule as R17."""
    a, b = a.lower(), b.lower()
    if a == b:
        return True
    s = min(len(a), len(b))
    return s >= minlen and cpl(a, b) >= max(minlen, int(0.8 * s + 0.5))


both = None
for path in EMB.values():
    words = set(open(path + ".words.txt", encoding="utf-8").read().split("\n")[:100000])
    both = words if both is None else both & words

groups_ref = None
summary = collections.OrderedDict()
for name, path in EMB.items():
    t0 = time.time()
    m = Model(ne_cache=path, mapping="procrustes")
    pairs, skipped = load_pairs(m, {"train", "dev"}, flag="train_ok")
    pairs = [r for r in pairs if r["test_ok"] == "1" and r["ne"] in both]
    groups = sorted({r["group"] for r in pairs})
    random.Random(1).shuffle(groups)
    fold_of = {g: i % K for i, g in enumerate(groups)}
    print(f"\n== {name}: {len(pairs)} pairs ({skipped} outside this vocabulary), {len(groups)} groups", flush=True)
    rows = {"ne->en": [], "en->ne": []}
    for f in range(K):
        tr = [(r["ne_i"], r["en_i"]) for r in pairs if fold_of[r["group"]] != f]
        te = [r for r in pairs if fold_of[r["group"]] == f]
        m.fit(tr, rounds=3)
        a, b = eval_ne_to_en(m, te, False, 20), eval_en_to_ne(m, te, 20)
        rows["ne->en"] += a
        rows["en->ne"] += b
        print(f"  fold {f}: {len(tr)} train pairs, {len(a)} / {len(b)} queries, {time.time() - t0:.0f}s", flush=True)
    # in-sample ceiling: rotation fitted on all the pairs, scored on the same pairs (no refinement)
    m.fit([(r["ne_i"], r["en_i"]) for r in pairs], rounds=0)
    ceil = {"ne->en": eval_ne_to_en(m, pairs, False, 20), "en->ne": eval_en_to_ne(m, pairs, 20)}
    summary[name] = (rows, ceil, m)

print("\nCross-validated, alignment only (no re-ranker). 'lenient' = word-form variants count (R17 rule).")
for name, (rows, ceil, m) in summary.items():
    for d in ("ne->en", "en->ne"):
        R = rows[d]
        n = len(R)
        P = lambda k: sum(1 for r in R if r["rank"] and r["rank"] <= k)
        lo, hi = wilson(P(1), n)
        minlen = 4 if d == "ne->en" else 3
        # lenient top-1 / top-5 needs the candidate lists; eval_* only keeps top1, so lenient P@1 only
        L1 = sum(1 for r in R if r["rank"] == 1 or (r["top1"] and any(variant(r["top1"], g, minlen) for g in r["gold"])))
        C = ceil[d]
        cP = lambda k: 100 * sum(1 for r in C if r["rank"] and r["rank"] <= k) / len(C)
        print(f"  {name:26} {d}  n={n}  P@1 {100*P(1)/n:5.1f} [{100*lo:4.1f}-{100*hi:4.1f}]  P@5 {100*P(5)/n:5.1f}  P@10 {100*P(10)/n:5.1f}"
              f"  P@20 {100*P(20)/n:5.1f}  lenient P@1 {100*L1/n:5.1f}   | in-sample ceiling P@1 {cP(1):5.1f} P@5 {cP(5):5.1f}")

# paired comparison on queries both runs share
names = list(summary)
for d in ("ne->en", "en->ne"):
    A = {r["q"]: r for r in summary[names[0]][0][d]}
    B = {r["q"]: r for r in summary[names[1]][0][d]}
    common = sorted(set(A) & set(B))
    for k in (1, 5):
        diff = [(1 if B[q]["rank"] and B[q]["rank"] <= k else 0) - (1 if A[q]["rank"] and A[q]["rank"] <= k else 0) for q in common]
        mu = sum(diff) / len(diff)
        se = (sum((x - mu) ** 2 for x in diff) / len(diff)) ** 0.5 / len(diff) ** 0.5
        print(f"  paired {d} P@{k}: fastText minus IEEE = {100*mu:+.1f} points (95% CI {100*(mu-1.96*se):+.1f} to {100*(mu+1.96*se):+.1f}), n={len(common)}")

# examples: same Nepali queries, both embeddings
print("\nExamples (ne->en top-1, IEEE vs fastText):")
A = {r["q"]: r for r in summary[names[0]][0]["ne->en"]}
B = {r["q"]: r for r in summary[names[1]][0]["ne->en"]}
for q in random.Random(3).sample(sorted(set(A) & set(B)), 25):
    print(f"  {q:<14} gold={','.join(A[q]['gold']):<18} IEEE={A[q]['top1'] or '-':<16} fastText={B[q]['top1'] or '-'}")
