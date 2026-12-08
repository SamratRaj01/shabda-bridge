"""Compare mappings (ne->en only) with the same 5 grouped folds as o7_crossfit.py: Procrustes+refinement (current),
unconstrained ridge least squares, a small residual MLP on top of Procrustes, and a learning curve.
All variants are scored by one function (CSLS, filtered candidates, hubness pool 20k) so they are comparable.
Test split not used."""
import sys, random, collections, time
import numpy as np
sys.path.insert(0, ".")
from core.nn_core import Model
from evaluate import load_pairs
from core.align_ne_en import mutual_nn, topk_mean, procrustes

K, POOL = 5, 20000
m = Model(en_n=200000, mapping="procrustes"); m.cfg["pool"] = POOL
pairs, _ = load_pairs(m, {"train", "dev"}, flag="train_ok")
pairs = [r for r in pairs if r["test_ok"] == "1"]
groups = sorted({r["group"] for r in pairs}); random.Random(1).shuffle(groups)
fold_of = {g: i % K for i, g in enumerate(groups)}
ENsel = m.EN[m.sel_en]; NEpool = m.NE[m.sel_ne][:POOL]
keys_sel = [m.en_words[i].lower() for i in m.sel_en]

def unit(A): return A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9)

def score(mapfn, queries):
    r_t = topk_mean(ENsel, unit(mapfn(NEpool)), 10)
    Q = unit(mapfn(m.NE[[q for q, _ in queries]]))
    sc = 2 * Q @ ENsel.T - r_t[None, :]
    top = np.argsort(-sc, axis=1)[:, :10]
    hits = np.zeros((len(queries), 3))
    for i, ((_, gold), row) in enumerate(zip(queries, top)):
        ks = [keys_sel[j] for j in row]
        for c, k in enumerate((1, 5, 10)): hits[i, c] = any(x in gold for x in ks[:k])
    return hits

def ridge(X, Y, lam):
    return np.linalg.solve(X.T @ X + lam * np.eye(X.shape[1]), X.T @ Y)

# f(x) = x W0 + tanh(x A + a) B, where W0 is the fixed rotation and B starts at 0, so training starts from the rotation.
# Loss = 1 - cosine; Adam written out by hand; stops after 5 validation checks without improvement.
def train_mlp(X, Y, W0, Xv, Yv, hidden=256, wd=1e-3, lr=1e-3, epochs=400, seed=0):
    rng = np.random.default_rng(seed)
    A = rng.normal(0, 0.05, (X.shape[1], hidden)); a = np.zeros(hidden); B = np.zeros((hidden, Y.shape[1]))
    params = [A, a, B]; mom = [np.zeros_like(p) for p in params]; vel = [np.zeros_like(p) for p in params]
    def fwd(Xb): H = np.tanh(Xb @ A + a); return Xb @ W0 + H @ B, H
    def vloss(): yh, _ = fwd(Xv); return float(np.mean(1 - (unit(yh) * Yv).sum(1)))
    best, best_p, bad = vloss(), [p.copy() for p in params], 0
    for ep in range(1, epochs + 1):
        yh, H = fwd(X); n = np.linalg.norm(yh, axis=1, keepdims=True) + 1e-9
        # gradient of the mean of 1 - cos(yh, Y) with respect to yh (Y is unit length)
        g = -(Y / n - ((yh * Y).sum(1, keepdims=True)) * yh / n ** 3) / len(X)
        dB = H.T @ g + wd * B; dpre = (g @ B.T) * (1 - H ** 2)
        grads = [X.T @ dpre + wd * A, dpre.sum(0), dB]
        for i, (p, gr) in enumerate(zip(params, grads)):
            mom[i] = 0.9 * mom[i] + 0.1 * gr; vel[i] = 0.999 * vel[i] + 0.001 * gr ** 2
            p -= lr * (mom[i] / (1 - 0.9 ** ep)) / (np.sqrt(vel[i] / (1 - 0.999 ** ep)) + 1e-8)
        if ep % 10 == 0:
            v = vloss()
            if v < best - 1e-5: best, best_p, bad = v, [p.copy() for p in params], 0
            else:
                bad += 1
                if bad >= 5: break
    A[:], a[:], B[:] = best_p
    return lambda Xb: Xb @ W0 + np.tanh(Xb @ A + a) @ B, ep

results = collections.defaultdict(list)
sizes = collections.defaultdict(list)
for f in range(K):
    t0 = time.time()
    te = [r for r in pairs if fold_of[r["group"]] == f]
    g = collections.defaultdict(set)
    for r in te: g[r["ne_i"]].add(r["en_tok"].lower())
    queries = list(g.items())
    trainrows = [r for r in pairs if fold_of[r["group"]] != f]
    # learning curve + baseline
    tg = sorted({r["group"] for r in trainrows}); random.Random(f).shuffle(tg)
    for frac in (0.25, 0.5, 0.75, 1.0):
        use = set(tg[:int(len(tg) * frac)])
        tr = [(r["ne_i"], r["en_i"]) for r in trainrows if r["group"] in use]
        m.fit(tr, rounds=3)
        results[f"Procrustes+refine, {int(frac*100)}% of training pairs" if frac < 1 else "Procrustes+refine, 100% of training pairs (current)"].append(score(lambda X: X @ m.W, queries))
        sizes[int(frac * 100)].append(len(tr))
    W0 = m.W
    tr = [(r["ne_i"], r["en_i"]) for r in trainrows]
    induced = mutual_nn(m.NE @ W0, m.EN, 15000, 10)
    allp = list(set(tr) | set(induced))
    Xa, Ya = m.NE[[a for a, _ in allp]], m.EN[[b for _, b in allp]]
    for lam in (1.0, 10.0):
        Wl = ridge(Xa, Ya, lam)
        results[f"unconstrained least squares (ridge {lam:g}), same pairs"].append(score(lambda X: X @ Wl, queries))
    # MLP: validation = 15% of the real training pairs
    rng = random.Random(f); idx = list(range(len(tr))); rng.shuffle(idx); nv = int(0.15 * len(tr))
    val = [tr[i] for i in idx[:nv]]; real_train = [tr[i] for i in idx[nv:]]
    fit_pairs = list(set(real_train) | set(induced) - set(val))
    Xt, Yt = m.NE[[a for a, _ in fit_pairs]], m.EN[[b for _, b in fit_pairs]]
    Xv, Yv = m.NE[[a for a, _ in val]], m.EN[[b for _, b in val]]
    mapfn, ep = train_mlp(Xt, Yt, W0, Xv, Yv)
    results["small MLP correction on top of Procrustes (256 hidden)"].append(score(mapfn, queries))
    print(f"fold {f}: {len(queries)} queries, {len(induced)} induced pairs, MLP stopped at epoch {ep}, {time.time()-t0:.0f}s", flush=True)

import pickle
pickle.dump((dict(results), dict(sizes)), open("results/experiments/o7_mapping.pkl", "wb"))
print("\ntraining pairs per fold at each fraction (mean):", {k: int(np.mean(v)) for k, v in sorted(sizes.items())})
print("\nne->en, 5-fold cross-fitted, hubness pool 20k for all rows (so numbers differ slightly from the 50k-pool results):")
for name, hs in results.items():
    H = np.vstack(hs); n = len(H); p = H.mean(0)
    se = np.sqrt(p[0] * (1 - p[0]) / n)
    print(f"  {name:62} n={n}  P@1 {p[0]:5.1%} (+/-{1.96*se*100:.1f})  P@5 {p[1]:5.1%}  P@10 {p[2]:5.1%}")
base = np.vstack(results["Procrustes+refine, 100% of training pairs (current)"])[:, 0]
for name, hs in results.items():
    if "current" in name: continue
    d = np.vstack(hs)[:, 0] - base
    if len(d) == len(base): print(f"  P@1 vs current: {name[:60]:60} {d.mean()*100:+.1f} pts (paired se {d.std()/np.sqrt(len(d))*100:.1f})")
