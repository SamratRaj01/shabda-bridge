"""R27: is a map trained with the RCSLS loss better than the current least-squares map?

CSLS is the search score (used by every arm below). RCSLS (Joulin et al. 2018, "Loss in Translation") is a training loss
built from it: for each dictionary pair it raises the score of the right word and lowers the scores of the k words
nearest to the mapped query (and of the k mapped source words nearest to the target), so the map is trained for the
retrieval it is used for instead of for squared distance.

Same pairs, folds, filters, CSLS search, reverse-rank feature and out-of-fold re-ranker as experiments/r21_lstsq_rerank.py.
Per fold, starting from the same Procrustes + 3 refinement rounds and the same training set (train pairs + mutual-NN pairs
induced by that rotation), four maps are fitted in each direction (Nepali->English Wf, English->Nepali Wb):
  rotation    W / W.T (reference, = models/v2_procrustes recipe)
  lstsq       ridge least squares, ridge 1 (= models/current recipe)
  rcsls       RCSLS, unconstrained, initialised with the rotation, 10 steps (the paper's recipe)
  rcsls_20    the same run continued to 20 steps (exploratory: the loss was still falling at step 10 on fold 0)
  rcsls_orth  RCSLS with W projected back to the nearest rotation after every step, 10 steps
RCSLS settings are fixed from the paper's recipe, not tuned here: k=10 neighbours, negatives = the 50,000 most frequent
filtered candidates, full-batch gradient steps, learning rate 25 halved (and the step undone) when the loss goes up.
The RCSLS loss is symmetric in the two languages: the English->Nepali fit started from W.T is exactly the transpose of the
Nepali->English fit (checked on fold 0), so Wb = Wf.T and only one fit per arm is run.
Train+dev only; test split not used.
  python experiments/r27_rcsls.py            # all 5 folds (~ about 20-30 min)
  python experiments/r27_rcsls.py --folds 1  # quick check on fold 0
"""
import argparse
import collections
import pickle
import random
import sys
import time

import numpy as np

sys.path.insert(0, ".")
from core.align_ne_en import mutual_nn, procrustes, topk_mean
from evaluate import load_pairs
from core.nn_core import Model
from core.rerank import features, fit_logistic

ap = argparse.ArgumentParser()
ap.add_argument("--folds", type=int, default=5, help="run only the first N folds (quick check)")
ap.add_argument("--out", default="results/crossfit/r27_crossfit_rcsls.pkl")
args = ap.parse_args()

K, N, LAM, POOL = 5, 20, 1.0, 50000
KNN, NITER, LR0, NEG = 10, 10, 25.0, 50000
ARMS = ("rotation", "lstsq", "rcsls", "rcsls_20", "rcsls_orth")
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
print(f"{len(pairs)} train+dev pairs; candidates: {len(ENs)} English, {len(NEs)} Nepali; negatives: {NEG} per side",
      flush=True)


# ---- RCSLS ------------------------------------------------------------------------------------------------
def knn_idx(Q, P, k, batch=2048):
    """For each row of Q: indices of the k rows of P with the highest dot product, and the sum of those products."""
    idx = np.empty((len(Q), k), dtype=np.int64)
    tot = 0.0
    for i in range(0, len(Q), batch):
        s = Q[i:i + batch] @ P.T
        j = np.argpartition(s, -k, axis=1)[:, -k:]
        idx[i:i + batch] = j
        tot += float(np.take_along_axis(s, j, 1).sum())
    return idx, tot


def rcsls_loss_grad(W, X, Y, Zs, Zt, k=KNN):
    """RCSLS loss and gradient for the map x -> x @ W (rows are paired: X[i] translates to Y[i]).
    loss = 1/n sum_i [ -2 (x_i W).y_i + 1/k sum_{z in N_k(x_i W) among Zt} (x_i W).z + 1/k sum_{z in N_k(y_i) among Zs W} (z W).y_i ]"""
    n = len(X)
    XW = X @ W
    f = -2.0 * float((XW * Y).sum())
    g = -2.0 * (X.T @ Y)
    i_t, f_t = knn_idx(XW, Zt, k)                 # target-side neighbours of each mapped query
    St = Zt[i_t].sum(1)                           # n x d
    i_s, f_s = knn_idx(Y, Zs @ W, k)              # mapped source-side neighbours of each target
    Ss = Zs[i_s].sum(1)                           # n x d (unmapped source vectors)
    f += (f_t + f_s) / k
    g += (X.T @ St + Ss.T @ Y) / k
    return f / n, g / n


def nearest_rotation(W):
    U, _, Vt = np.linalg.svd(W)
    return U @ Vt


def fit_rcsls(W0, X, Y, Zs, Zt, orth=False, log=None, niter=NITER, keep=()):
    """Returns {step: W} for every step in keep, plus the final W under key niter."""
    W, lr = W0.astype(np.float32).copy(), LR0
    f, g = rcsls_loss_grad(W, X, Y, Zs, Zt)
    hist, snaps = [f], {}
    for it in range(1, niter + 1):
        Wn = W - lr * g
        if orth:
            Wn = nearest_rotation(Wn)
        fn, gn = rcsls_loss_grad(Wn, X, Y, Zs, Zt)
        if fn > f:                                # step overshot: undo it and halve the learning rate
            lr /= 2
            hist.append(f"x{fn:.4f}")
        else:
            W, f, g = Wn, fn, gn
            hist.append(f)
        if it in keep:
            snaps[it] = W.copy()
    if log is not None:
        log.append(hist)
    snaps[niter] = W.copy()
    return snaps


# ---- candidates (identical to r21) -------------------------------------------------------------------------
def top(Q, T, r, n=N, batch=1024):
    idx, cos, sc = [], [], []
    for i in range(0, len(Q), batch):
        c = Q[i:i + batch] @ T.T
        s = 2 * c - r[None, :]
        ix = np.argsort(-s, axis=1)[:, :n]
        idx.append(ix); cos.append(np.take_along_axis(c, ix, 1)); sc.append(np.take_along_axis(s, ix, 1))
    return np.vstack(idx), np.vstack(cos), np.vstack(sc)


def rev(src_vecs, A, T, r, qpos):
    sc = 2 * (unit(src_vecs @ A) @ T.T) - r[None, :]
    return [int((row > row[qpos]).sum()) + 1 if qpos is not None else 10 ** 5 for row in sc]


def candidates(Wf, Wb, te, f):
    r_en = topk_mean(ENs, unit(NEs[:POOL] @ Wf), 10)
    r_ne = topk_mean(NEs, unit(ENs[:POOL] @ Wb), 10)
    out = {"ne2en": [], "en2ne": []}
    g = collections.defaultdict(list)
    for r in te:
        g[r["ne_i"]].append(r)
    qs = list(g)
    idx, cos, sc = top(unit(m.NE[qs] @ Wf), ENs, r_en)
    for q, ix, cs, ss in zip(qs, idx, cos, sc):
        cands = [int(m.sel_en[i]) for i in ix]
        out["ne2en"].append(dict(q=q, fold=f, source=g[q][0]["source"], gold={r["en_tok"].lower() for r in g[q]},
                                 cand=cands, cos=cs.tolist(), score=ss.tolist(),
                                 rev=rev(m.EN[cands], Wb, NEs, r_ne, pos_ne.get(q))))
    g = collections.defaultdict(list)
    for r in te:
        g[r["en_tok"].lower()].append(r)
    qs = [(k, rs[0]["en_i"]) for k, rs in g.items()]
    idx, cos, sc = top(unit(m.EN[[q for _, q in qs]] @ Wb), NEs, r_ne)
    for (k, q), ix, cs, ss in zip(qs, idx, cos, sc):
        cands = [int(m.sel_ne[i]) for i in ix]
        out["en2ne"].append(dict(q=q, fold=f, source=g[k][0]["source"], gold={r["ne"] for r in g[k]}, cand=cands,
                                 cos=cs.tolist(), score=ss.tolist(), rev=rev(m.NE[cands], Wf, ENs, r_en, pos_en.get(q))))
    return out


data = {a: {"ne2en": [], "en2ne": []} for a in ARMS}
losses = collections.defaultdict(list)
Zne, Zen = NEs[:NEG], ENs[:NEG]
for f in range(min(args.folds, K)):
    t = time.time()
    tr = [(r["ne_i"], r["en_i"]) for r in pairs if r["fold"] != f]
    m.fit(tr, rounds=3)
    W = m.W
    induced = mutual_nn(m.NE @ W, m.EN, 15000, 10)
    allp = list(set(tr) | set(induced))
    Xa, Ya = m.NE[[a for a, _ in allp]], m.EN[[b for _, b in allp]]
    maps = {"rotation": (W, W.T), "lstsq": (ridge(Xa, Ya, LAM), ridge(Ya, Xa, LAM))}
    sn = fit_rcsls(W, Xa, Ya, Zne, Zen, False, losses["rcsls"], niter=20, keep=(10,))
    maps["rcsls"], maps["rcsls_20"] = (sn[10], sn[10].T), (sn[20], sn[20].T)
    sn = fit_rcsls(W, Xa, Ya, Zne, Zen, True, losses["rcsls_orth"])
    maps["rcsls_orth"] = (sn[NITER], sn[NITER].T)
    te = [r for r in pairs if r["fold"] == f]
    for arm, (Wf, Wb) in maps.items():
        c = candidates(Wf, Wb, te, f)
        for d in c:
            data[arm][d] += c[d]
    print(f"fold {f}: {len(tr)} train + {len(induced)} induced pairs, {time.time() - t:.0f}s", flush=True)
    for key in losses:
        h = losses[key][-1]
        print(f"   {key:16} loss " + " ".join(x if isinstance(x, str) else f"{x:.4f}" for x in h), flush=True)
pickle.dump(dict(data=data, losses=dict(losses), settings=dict(KNN=KNN, NITER=NITER, LR0=LR0, NEG=NEG, LAM=LAM)),
            open(args.out, "wb"))

# ---- compare, each arm with its own out-of-fold re-ranker ---------------------------------------------------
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
        if len(tri) == 0:                         # single-fold quick check: no out-of-fold data for a re-ranker
            for i in np.where(folds == fo)[0]:
                base = next((k for k in range(N) if Y[i][k]), None)
                out[(rows[i]["q"], fo)] = (None if base is None else base + 1, None)
            continue
        X = np.vstack([F[i] for i in tri]); y = np.concatenate([Y[i] for i in tri])
        mu, sd = X.mean(0), X.std(0) + 1e-9
        w = fit_logistic((X - mu) / sd, y, 1.0)
        for i in np.where(folds == fo)[0]:
            o = np.argsort(-(((F[i] - mu) / sd) @ w[:-1]))
            base = next((k for k in range(N) if Y[i][k]), None)
            rr = next((k for k, j in enumerate(o) if Y[i][j]), None)
            out[(rows[i]["q"], fo)] = (None if base is None else base + 1, None if rr is None else rr + 1)
    return out


hit = lambda R, q, j, k: 1.0 if R[q][j] and R[q][j] <= k else 0.0
for d in ("ne2en", "en2ne"):
    R = {a: ranks(data[a][d], d) for a in ARMS}
    common = sorted(set.intersection(*(set(R[a]) for a in ARMS)))
    n = len(common)
    print(f"\n{d}  n={n} queries  (change = arm minus lstsq, paired, 95% CI)")
    for label, j in (("alignment only", 0), ("with re-ranker", 1)):
        if j == 1 and args.folds < 2:
            continue
        for k in (1, 5, 20):
            if j == 1 and k == 20:
                continue                         # the re-ranker only reorders the top 20
            base = np.array([hit(R["lstsq"], q, j, k) for q in common])
            parts = []
            for a in ARMS:
                v = np.array([hit(R[a], q, j, k) for q in common])
                s = f"{a} {100 * v.mean():5.1f}"
                if a != "lstsq":
                    dd = v - base
                    se = dd.std() / np.sqrt(n)
                    s += f" ({100 * dd.mean():+.1f} [{100 * (dd.mean() - 1.96 * se):+.1f}, {100 * (dd.mean() + 1.96 * se):+.1f}])"
                parts.append(s)
            print(f"  {label:15} P@{k:<2}: " + " | ".join(parts), flush=True)
