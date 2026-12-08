"""R22: confidence cut-offs for the least-squares model, from cross-fitted train+dev candidates with an out-of-fold
re-ranker (results/crossfit/r21_crossfit_lstsq.pkl). Test split not used. Prints accuracy by top-1 cosine band per direction and
the cut-offs that give the old meaning: 'high' = first answer right about 70%+, 'LOW' = first answer right about 30% or less."""
import pickle, sys
import numpy as np
sys.path.insert(0, ".")
from core.rerank import features, fit_logistic
from core.wordforms import group

data = pickle.load(open("results/crossfit/r21_crossfit_lstsq.pkl", "rb"))
ne_words = open("cache/ne.words.txt", encoding="utf-8").read().split("\n")[:-1]
en_words = open("cache/en.words.txt", encoding="utf-8").read().split("\n")[:-1]
en_set = set(en_words)
for d, lang in (("ne2en", "en"), ("en2ne", "ne")):
    rows = data[d]
    ws = en_words if d == "ne2en" else ne_words
    norm = (lambda c: ws[c].lower()) if d == "ne2en" else (lambda c: ws[c])
    F = [features(d, r, ne_words, en_words, en_set) for r in rows]
    Y = [np.array([float(norm(c) in r["gold"]) for c in r["cand"]]) for r in rows]
    folds = np.array([r["fold"] for r in rows])
    res = []
    for f in sorted(set(folds)):
        tr = np.where(folds != f)[0]
        X = np.vstack([F[i] for i in tr]); y = np.concatenate([Y[i] for i in tr])
        mu, sd = X.mean(0), X.std(0) + 1e-9
        w = fit_logistic((X - mu) / sd, y, 1.0)
        for i in np.where(folds == f)[0]:
            o = list(np.argsort(-(((F[i] - mu) / sd) @ w[:-1])))
            cands = [norm(rows[i]["cand"][j]) for j in o]
            g = group(cands, lang)
            first = any(c in rows[i]["gold"] for c in g[0])
            top5 = any(c in rows[i]["gold"] for gg in g[:5] for c in gg)
            res.append((rows[i]["cos"][o[0]], first, top5))
    cos = np.array([x[0] for x in res]); f1 = np.array([x[1] for x in res]); t5 = np.array([x[2] for x in res])
    print(f"\n== {d}  n={len(res)}  top-1 cosine band -> share, first answer right, answer in the 5 slots")
    edges = np.quantile(cos, np.linspace(0, 1, 11))
    for lo, hi in zip(edges[:-1], edges[1:]):
        s = (cos >= lo) & (cos <= hi)
        print(f"  {lo:.2f}-{hi:.2f}  {100*s.mean():4.1f}%  first {100*f1[s].mean():5.1f}%  top5 {100*t5[s].mean():5.1f}%")
    best = None
    for hi_cut in np.arange(0.40, 0.90, 0.01):
        s = cos >= hi_cut
        if s.sum() >= 50 and f1[s].mean() >= 0.70:
            best = hi_cut; break
    low = None
    for lo_cut in np.arange(0.90, 0.30, -0.01):
        s = cos < lo_cut
        if s.sum() >= 50 and f1[s].mean() <= 0.30:
            low = lo_cut; break
    for name, c in (("high cut-off", best), ("LOW cut-off", low)):
        print(f"  {name}: {c:.2f}" if c is not None else f"  {name}: none")
    if best is not None and low is not None:
        for name, s in (("high", cos >= best), ("medium", (cos >= low) & (cos < best)), ("LOW", cos < low)):
            print(f"    {name:7} {100*s.mean():5.1f}% of queries  first {100*f1[s].mean():5.1f}%  top5 {100*t5[s].mean():5.1f}%")
