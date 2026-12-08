# Diagnosis on cross-fitted (out-of-fold) train+dev candidates only. Test split untouched.
# usage: r17_diagnosis.py OUT.pkl   (where to save the per-query results)
import pickle, random, collections, sys
import numpy as np
sys.path.insert(0, ".")
from core.rerank import features, fit_logistic

data = pickle.load(open("results/crossfit/o7_crossfit.pkl", "rb"))
ne_words = open("cache/ne.words.txt", encoding="utf-8").read().split("\n")[:-1]
en_words = open("cache/en.words.txt", encoding="utf-8").read().split("\n")[:-1]
en_set = set(en_words)

def cpl(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y: break
        n += 1
    return n

# same word up to its ending (vaccine ~ vaccines): the shared beginning covers about 80% of the shorter word
def variant(a, b, minlen):
    a, b = a.lower(), b.lower()
    if a == b: return True
    s = min(len(a), len(b))
    if s < minlen: return False
    return cpl(a, b) >= max(minlen, int(0.8 * s + 0.5))

out = {}
for d in ("ne2en", "en2ne"):
    rows = data[d]
    ws = en_words if d == "ne2en" else ne_words
    norm = (lambda c: ws[c].lower()) if d == "ne2en" else (lambda c: ws[c])
    minlen = 4 if d == "ne2en" else 3
    F = [features(d, r, ne_words, en_words, en_set) for r in rows]
    Y = [np.array([float(norm(c) in r["gold"]) for c in r["cand"]]) for r in rows]
    folds = np.array([r["fold"] for r in rows])
    order = [None] * len(rows)
    for f in sorted(set(folds)):
        tr = np.where(folds != f)[0]
        X = np.vstack([F[i] for i in tr]); y = np.concatenate([Y[i] for i in tr])
        mu, sd = X.mean(0), X.std(0) + 1e-9
        w = fit_logistic((X - mu) / sd, y, 1.0)
        for i in np.where(folds == f)[0]:
            s = ((F[i] - mu) / sd) @ w[:-1]
            order[i] = list(np.argsort(-s))
    res = []
    for i, r in enumerate(rows):
        base = [norm(c) for c in r["cand"]]
        rr = [base[j] for j in order[i]]
        def rank(lst, lenient=False):
            for k, c in enumerate(lst, 1):
                if c in r["gold"] or (lenient and any(variant(c, g, minlen) for g in r["gold"])):
                    return k
            return None
        heads = []
        for c in rr:
            if not any(variant(c, h, minlen) for h in heads):
                heads.append(c)
        qrank = r["q"] if d == "ne2en" else min(ne_words.index(g) if g in ne_words[:100000] else 10**6 for g in r["gold"])
        res.append(dict(q=ws and (ne_words[r["q"]] if d == "ne2en" else en_words[r["q"]]), gold=sorted(r["gold"]), src=r["source"],
                        b=rank(base), r=rank(rr), rl=rank(rr, True), dl=rank(heads, True), top=rr[:5], heads=heads[:5], qrank=qrank))
    out[d] = res
    n = len(res)
    P = lambda key, k: 100 * sum(1 for x in res if x[key] and x[key] <= k) / n
    print(f"\n== {d}  n={n}")
    print(f"  alignment only      P@1 {P('b',1):5.1f}  P@5 {P('b',5):5.1f}  P@20 {P('b',20):5.1f}")
    print(f"  + re-ranker         P@1 {P('r',1):5.1f}  P@5 {P('r',5):5.1f}")
    print(f"  + count word-form variants as correct (vaccine~vaccines, west~western)   P@1 {P('rl',1):5.1f}  P@5 {P('rl',5):5.1f}")
    print(f"  + top-5 shows 5 different words (variants folded together)               P@5 {P('dl',5):5.1f}  P@10 {P('dl',10):5.1f}")
    b = collections.Counter()
    for x in res:
        k = x["rl"]
        b["1" if k == 1 else "2-5" if k and k <= 5 else "6-20" if k else "not in top 20"] += 1
    print("  where the right answer sits (re-ranked, variants ok):", {k: f"{100*v/n:.1f}%" for k, v in sorted(b.items())})
    print("  P@1 / P@5 by Nepali frequency rank (re-ranked, variants ok):")
    for lo, hi in ((0, 1000), (1000, 3000), (3000, 6000), (6000, 10000), (10000, 10**7)):
        s = [x for x in res if lo <= x["qrank"] < hi]
        if s:
            print(f"    rank {lo:>5}-{hi if hi < 10**6 else '':<6} n={len(s):>4}  P@1 {100*sum(1 for x in s if x['rl']==1)/len(s):5.1f}  P@5 {100*sum(1 for x in s if x['rl'] and x['rl']<=5)/len(s):5.1f}")
pickle.dump(out, open(sys.argv[1], "wb"))
