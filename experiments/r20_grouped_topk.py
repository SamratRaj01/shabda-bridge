"""R20: how often is the right answer among the 5 slots the translator shows, once word forms share a slot?
Cross-fitted train+dev candidates (results/crossfit/o7_crossfit.pkl), re-ranker refitted per fold (out of fold). Test split not used.
Also: is the answer in the shown list, by confidence label (top-1 cosine)?"""
import pickle, sys
import numpy as np
sys.path.insert(0, ".")
from core.rerank import features, fit_logistic
from core.wordforms import group
from evaluate import wilson

data = pickle.load(open(sys.argv[1] if len(sys.argv) > 1 else "results/crossfit/o7_crossfit.pkl", "rb"))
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
            r = rows[i]
            cands = [norm(r["cand"][j]) for j in o]
            top_cos = r["cos"][o[0]]
            rank = next((k for k, c in enumerate(cands, 1) if c in r["gold"]), None)
            grank = next((k for k, g in enumerate(group(cands, lang), 1) if any(c in r["gold"] for c in g)), None)
            res.append((rank, grank, top_cos))
    n = len(res)
    hit = lambda key, k, R=res: sum(1 for x in R if x[key] is not None and x[key] <= k)
    print(f"\n== {d} (n={n}, cross-validated, with re-ranker)")
    print(f"  raw list           P@1 {100*hit(0,1)/n:5.1f}  P@5 {100*hit(0,5)/n:5.1f}  P@10 {100*hit(0,10)/n:5.1f}")
    lo, hi = wilson(hit(1, 5), n)
    print(f"  word forms merged  P@1 {100*hit(1,1)/n:5.1f}  P@5 {100*hit(1,5)/n:5.1f} [{100*lo:.1f}-{100*hi:.1f}]  P@10 {100*hit(1,10)/n:5.1f}")
    print("  by confidence label (top-1 cosine): share of queries, answer 1st, answer in the 5 shown slots")
    for name, lo_, hi_ in (("high (>=0.55)", 0.55, 9), ("medium (0.45-0.55)", 0.45, 0.55), ("LOW (<0.45)", -9, 0.45)):
        R = [x for x in res if lo_ <= x[2] < hi_]
        if R:
            print(f"    {name:20} {100*len(R)/n:5.1f}% of queries   1st {100*hit(1,1,R)/len(R):5.1f}%   in top 5 {100*hit(1,5,R)/len(R):5.1f}%")
