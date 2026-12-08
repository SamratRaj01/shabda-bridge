# How good can ONE rotation be at best? Fit it on the very pairs we score (in-sample = cheating on purpose).
# If even that is low, the limit is the embeddings, not the training method. train+dev only, test untouched.
import sys; sys.path.insert(0, ".")
import numpy as np
from core.nn_core import Model
from evaluate import load_pairs, eval_ne_to_en, eval_en_to_ne
m = Model(mapping="procrustes")
pairs, _ = load_pairs(m, {"train", "dev"}, flag="train_ok")
ij = [(r["ne_i"], r["en_i"]) for r in pairs]
def score(tag):
    for name, rows in (("ne->en", eval_ne_to_en(m, pairs, False, 20)), ("en->ne", eval_en_to_ne(m, pairs, 20))):
        n = len(rows); P = lambda k: 100 * sum(1 for r in rows if r["rank"] and r["rank"] <= k) / n
        print(f"  {tag:<44} {name}  n={n}  P@1 {P(1):5.1f}  P@5 {P(5):5.1f}  P@20 {P(20):5.1f}")
m.fit(ij, rounds=0); score("rotation fitted ON the scored pairs")
# unconstrained linear map in-sample: any 300x300 matrix (more freedom than a rotation)
X, Y = m.NE[[a for a, _ in ij]], m.EN[[b for _, b in ij]]
W = np.linalg.lstsq(X, Y, rcond=None)[0]
m.W = W / np.linalg.norm(W, 2); m.Wf, m.Wb = m.W, m.W.T; m.prepare()
# rows of NE@W are not unit length any more; _top uses raw dot products, so normalise queries through a wrapper
base = m._ne_to_en_base
def ne_base(idx, topn):
    Q = m.NE[idx] @ W; Q /= np.linalg.norm(Q, axis=1, keepdims=True)
    res = m._top(Q, m.EN[m.sel_en], m.r_en, topn)
    return [[(int(m.sel_en[c]), cs, sc) for c, cs, sc in row] for row in res]
m._ne_to_en_base = ne_base
rows = eval_ne_to_en(m, pairs, False, 20); n = len(rows)
P = lambda k: 100 * sum(1 for r in rows if r["rank"] and r["rank"] <= k) / n
print(f"  {'any linear map fitted ON the scored pairs':<44} ne->en  n={n}  P@1 {P(1):5.1f}  P@5 {P(5):5.1f}  P@20 {P(20):5.1f}")
