import sys, numpy as np
sys.path.insert(0, ".")
from core.nn_core import Model
from evaluate import load_pairs
m = Model.load("models/current")
pairs, _ = load_pairs(m, {"test"}, flag="test_ok")
import collections
for direction in ("ne->en", "en->ne"):
    g = collections.defaultdict(set)
    if direction == "ne->en":
        for r in pairs: g[r["ne_i"]].add(r["en_tok"].lower())
        qs = list(g); res = m.ne_to_en_idx(qs, 5); words = m.en_words; hit = lambda q, w: w.lower() in g[q]
    else:
        for r in pairs: g[r["en_i"]].add(r["ne"])
        qs = list(g); res = m.en_to_ne_idx(qs, 5); words = m.ne_words; hit = lambda q, w: w in g[q]
    top1 = np.array([row[0][1] for row in res]); ok = np.array([hit(q, words[row[0][0]]) for q, row in zip(qs, res)])
    print(f"\n{direction}: {len(qs)} test queries; top-1 cosine median for correct {np.median(top1[ok]):.2f}, for wrong {np.median(top1[~ok]):.2f}")
    for t in (0.0, 0.40, 0.45, 0.50, 0.55, 0.60):
        s = top1 >= t
        print(f"  top-1 cosine >= {t:.2f}: {s.sum():>3} queries ({s.mean():4.0%}), P@1 {ok[s].mean():5.1%}" + (f" | below: {(~s).sum()} queries P@1 {ok[~s].mean():5.1%}" if (~s).any() else ""))
