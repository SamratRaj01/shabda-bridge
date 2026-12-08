"""R19: 2 x 2 grid of embeddings. Nepali {IEEE word2vec, fastText cc.ne} x English {GoogleNews word2vec, fastText cc.en}.

Same dictionary pairs for every cell (pairs whose Nepali word is in both Nepali top-100k vocabularies AND whose English
word resolves in both English top-200k vocabularies), same 5 grouped folds, same pipeline (Procrustes + 3 refinement
rounds, CSLS, candidate filters, no re-ranker). Train+dev pairs only; the test split is not used.
Also reports the in-sample ceiling (rotation fitted on the very pairs it is scored on) for each cell.
  python experiments/r19_embedding_grid.py
"""
import pickle
import random
import sys
import time

sys.path.insert(0, ".")
from evaluate import eval_en_to_ne, eval_ne_to_en, load_pairs, wilson
from core.nn_core import Model

K = 5
NE = {"IEEE": "cache/ne", "fastText-ne": "cache/ft_ne"}
EN = {"GoogleNews": "cache/en", "fastText-en": "cache/ft_en"}
CELLS = [(a, b) for a in NE for b in EN]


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


# pass 1: which pairs can every cell use?
key = lambda r: (r["ne"], r["en"], r["split"])
usable = None
for a, b in CELLS:
    m = Model(ne_cache=NE[a], en_cache=EN[b], mapping="procrustes")
    pairs, _ = load_pairs(m, {"train", "dev"}, flag="train_ok")
    ks = {key(r) for r in pairs if r["test_ok"] == "1" and r["ne_i"] < 100000}
    usable = ks if usable is None else usable & ks
    print(f"{a:12} + {b:12}: {len(ks)} usable pairs", flush=True)
    del m
print(f"pairs usable in all four cells: {len(usable)}", flush=True)

results = {}
for a, b in CELLS:
    t0 = time.time()
    m = Model(ne_cache=NE[a], en_cache=EN[b], mapping="procrustes")
    pairs, _ = load_pairs(m, {"train", "dev"}, flag="train_ok")
    pairs = [r for r in pairs if key(r) in usable]
    groups = sorted({r["group"] for r in pairs})
    random.Random(1).shuffle(groups)
    fold_of = {g: i % K for i, g in enumerate(groups)}
    rows = {"ne->en": [], "en->ne": []}
    for f in range(K):
        tr = [(r["ne_i"], r["en_i"]) for r in pairs if fold_of[r["group"]] != f]
        te = [r for r in pairs if fold_of[r["group"]] == f]
        m.fit(tr, rounds=3)
        rows["ne->en"] += eval_ne_to_en(m, te, False, 20)
        rows["en->ne"] += eval_en_to_ne(m, te, 20)
    m.fit([(r["ne_i"], r["en_i"]) for r in pairs], rounds=0)
    ceil = {"ne->en": eval_ne_to_en(m, pairs, False, 20), "en->ne": eval_en_to_ne(m, pairs, 20)}
    results[(a, b)] = (rows, ceil)
    print(f"{a} + {b}: {len(pairs)} pairs, {time.time() - t0:.0f}s", flush=True)
    del m
pickle.dump(results, open("results/experiments/r19_embedding_grid.pkl", "wb"))

print("\nCross-validated, alignment only (no re-ranker). lenient = word-form variants count (R17 rule).")
for d in ("ne->en", "en->ne"):
    print(f"\n  {d}")
    for cell, (rows, ceil) in results.items():
        R, C = rows[d], ceil[d]
        n = len(R)
        P = lambda k, X=R: 100 * sum(1 for r in X if r["rank"] and r["rank"] <= k) / len(X)
        lo, hi = wilson(round(P(1) * n / 100), n)
        minlen = 4 if d == "ne->en" else 3
        L1 = 100 * sum(1 for r in R if r["rank"] == 1 or (r["top1"] and any(variant(r["top1"], g, minlen) for g in r["gold"]))) / n
        print(f"    {cell[0]:12} + {cell[1]:12} n={n}  P@1 {P(1):5.1f} [{100*lo:4.1f}-{100*hi:4.1f}]  P@5 {P(5):5.1f}  P@10 {P(10):5.1f}"
              f"  P@20 {P(20):5.1f}  lenient P@1 {L1:5.1f}  | in-sample ceiling P@1 {P(1, C):5.1f}")

base = ("IEEE", "GoogleNews")
for d in ("ne->en", "en->ne"):
    A = {r["q"]: r for r in results[base][0][d]}
    for cell in CELLS:
        if cell == base:
            continue
        B = {r["q"]: r for r in results[cell][0][d]}
        common = sorted(set(A) & set(B))
        diff = [(1 if B[q]["rank"] == 1 else 0) - (1 if A[q]["rank"] == 1 else 0) for q in common]
        mu = sum(diff) / len(diff)
        se = (sum((x - mu) ** 2 for x in diff) / len(diff)) ** 0.5 / len(diff) ** 0.5
        print(f"  paired {d} P@1, {cell[0]} + {cell[1]} minus current: {100*mu:+.1f} (95% CI {100*(mu-1.96*se):+.1f} to {100*(mu+1.96*se):+.1f}), n={len(common)}")

print("\nExamples (ne->en top-1 per cell):")
qs = {c: {r["q"]: r for r in results[c][0]["ne->en"]} for c in CELLS}
common = sorted(set.intersection(*[set(v) for v in qs.values()]))
for q in random.Random(3).sample(common, 25):
    print(f"  {q:<14} gold={','.join(qs[base][q]['gold']):<16} " + "  ".join(f"{c[0][:4]}+{c[1][:4]}={qs[c][q]['top1'] or '-':<14}" for c in CELLS))
