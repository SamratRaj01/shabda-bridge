"""R21: does the unconstrained least-squares map (+2.6 P@1 alone, R18) still help once the re-ranker is on top?

Rebuilds the 5-fold cross-fitted top-20 candidates (same pairs and folds as experiments/o7_crossfit.py) with two ridge
least-squares maps per fold: Wf (Nepali -> English) and Wb (English -> Nepali), fitted on the training pairs plus the
mutual-nearest-neighbour pairs induced by the current Procrustes + refinement map (as in o7_mapping.py). CSLS, filters
and the reverse-rank feature work as in nn_core, with Wb taking the place of W.T. Then the re-ranker is refitted per
fold on each candidate set and the two are compared on the same queries. Train+dev only; test split not used.
  python experiments/r21_lstsq_rerank.py
"""
import collections
import pickle
import random
import sys
import time

import numpy as np

sys.path.insert(0, ".")
from core.align_ne_en import mutual_nn, topk_mean
from evaluate import load_pairs
from core.nn_core import Model
from core.rerank import features, fit_logistic

K, N, LAM, POOL = 5, 20, 1.0, 50000
unit = lambda A: A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9)
ridge = lambda X, Y, lam: np.linalg.solve(X.T @ X + lam * np.eye(X.shape[1]), X.T @ Y)

m = Model(en_n=200000, mapping="procrustes")
pairs, _ = load_pairs(m, {"train", "dev"}, flag="train_ok")
pairs = [r for r in pairs if r["test_ok"] == "1"]
groups = sorted({r["group"] for r in pairs}); random.Random(1).shuffle(groups)
fold_of = {g: i % K for i, g in enumerate(groups)}
for r in pairs:
    r["fold"] = fold_of[r["group"]]
ENs, NEs = m.EN[m.sel_en], m.NE[m.sel_ne]
pos_en = {int(v): i for i, v in enumerate(m.sel_en)}
pos_ne = {int(v): i for i, v in enumerate(m.sel_ne)}


def top(Q, T, r, n=N):
    cos = Q @ T.T
    sc = 2 * cos - r[None, :]
    idx = np.argsort(-sc, axis=1)[:, :n]
    return idx, np.take_along_axis(cos, idx, 1), np.take_along_axis(sc, idx, 1)


def rev(src_vecs, A, T, r, qpos):
    sc = 2 * (unit(src_vecs @ A) @ T.T) - r[None, :]
    return [int((row > row[qpos]).sum()) + 1 if qpos is not None else 10 ** 5 for row in sc]


data = {"ne2en": [], "en2ne": []}
for f in range(K):
    t = time.time()
    tr = [(r["ne_i"], r["en_i"]) for r in pairs if r["fold"] != f]
    m.fit(tr, rounds=3)
    induced = mutual_nn(m.NE @ m.W, m.EN, 15000, 10)
    allp = list(set(tr) | set(induced))
    Xa, Ya = m.NE[[a for a, _ in allp]], m.EN[[b for _, b in allp]]
    Wf, Wb = ridge(Xa, Ya, LAM), ridge(Ya, Xa, LAM)
    r_en = topk_mean(ENs, unit(NEs[:POOL] @ Wf), 10)
    r_ne = topk_mean(NEs, unit(ENs[:POOL] @ Wb), 10)
    te = [r for r in pairs if r["fold"] == f]
    g = collections.defaultdict(list)
    for r in te:
        g[r["ne_i"]].append(r)
    qs = list(g)
    idx, cos, sc = top(unit(m.NE[qs] @ Wf), ENs, r_en)
    for q, ix, cs, ss in zip(qs, idx, cos, sc):
        cands = [int(m.sel_en[i]) for i in ix]
        data["ne2en"].append(dict(q=q, fold=f, source=g[q][0]["source"], gold={r["en_tok"].lower() for r in g[q]}, cand=cands,
                                  cos=cs.tolist(), score=ss.tolist(), rev=rev(m.EN[cands], Wb, NEs, r_ne, pos_ne.get(q))))
    g = collections.defaultdict(list)
    for r in te:
        g[r["en_tok"].lower()].append(r)
    qs = [(k, rs[0]["en_i"]) for k, rs in g.items()]
    idx, cos, sc = top(unit(m.EN[[q for _, q in qs]] @ Wb), NEs, r_ne)
    for (k, q), ix, cs, ss in zip(qs, idx, cos, sc):
        cands = [int(m.sel_ne[i]) for i in ix]
        data["en2ne"].append(dict(q=q, fold=f, source=g[k][0]["source"], gold={r["ne"] for r in g[k]}, cand=cands,
                                  cos=cs.tolist(), score=ss.tolist(), rev=rev(m.NE[cands], Wf, ENs, r_en, pos_en.get(q))))
    print(f"fold {f}: {len(tr)} train + {len(induced)} induced pairs, {time.time() - t:.0f}s", flush=True)
pickle.dump(data, open("results/crossfit/r21_crossfit_lstsq.pkl", "wb"))

# ---- compare: current crossfit candidates vs least-squares candidates, each with an out-of-fold re-ranker ----
cur = pickle.load(open("results/crossfit/o7_crossfit.pkl", "rb"))
ne_words, en_words = m.ne_words, m.en_words
en_set = set(en_words)


def ranks(rows, d):
    ws = en_words if d == "ne2en" else ne_words
    norm = (lambda c: ws[c].lower()) if d == "ne2en" else (lambda c: ws[c])
    F = [features(d, r, ne_words, en_words, en_set) for r in rows]
    Y = [np.array([float(norm(c) in r["gold"]) for c in r["cand"]]) for r in rows]
    folds = np.array([r["fold"] for r in rows])
    out = {}
    for fo in sorted(set(folds)):
        tri = np.where(folds != fo)[0]
        X = np.vstack([F[i] for i in tri]); y = np.concatenate([Y[i] for i in tri])
        mu, sd = X.mean(0), X.std(0) + 1e-9
        w = fit_logistic((X - mu) / sd, y, 1.0)
        for i in np.where(folds == fo)[0]:
            o = np.argsort(-(((F[i] - mu) / sd) @ w[:-1]))
            base = next((k for k in range(N) if Y[i][k]), None)
            rr = next((k for k, j in enumerate(o) if Y[i][j]), None)
            out[(rows[i]["q"], rows[i]["fold"])] = (None if base is None else base + 1, None if rr is None else rr + 1)
    return out


for d in ("ne2en", "en2ne"):
    A, B = ranks(cur[d], d), ranks(data[d], d)
    common = sorted(set(A) & set(B))
    n = len(common)
    for label, j in (("alignment only", 0), ("with re-ranker", 1)):
        for k in (1, 5):
            a = np.array([1.0 if A[q][j] and A[q][j] <= k else 0.0 for q in common])
            b = np.array([1.0 if B[q][j] and B[q][j] <= k else 0.0 for q in common])
            dd = b - a
            se = dd.std() / np.sqrt(n)
            print(f"{d} {label:15} P@{k}: Procrustes {100*a.mean():5.1f}  least squares {100*b.mean():5.1f}  "
                  f"change {100*dd.mean():+.1f} (95% CI {100*(dd.mean()-1.96*se):+.1f} to {100*(dd.mean()+1.96*se):+.1f})  n={n}")
