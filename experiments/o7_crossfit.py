"""5-fold grouped cross-fitting over train+dev pairs. For every held-out query, store the model's top-20 candidates with
features, so a re-ranker can be tested without recomputing alignments. Test split is NOT used."""
import sys, csv, pickle, random, collections, time
import numpy as np
sys.path.insert(0, ".")
from core.nn_core import Model
from evaluate import load_pairs

K, N = 5, 20
m = Model(en_n=200000, mapping="procrustes")
pairs, _ = load_pairs(m, {"train", "dev"}, flag="train_ok")
pairs = [r for r in pairs if r["test_ok"] == "1"]
print("pairs:", len(pairs), flush=True)
groups = sorted({r["group"] for r in pairs}); random.Random(1).shuffle(groups)
fold_of_group = {g: i % K for i, g in enumerate(groups)}
for r in pairs: r["fold"] = fold_of_group[r["group"]]
sel_ne_pos = {int(v): i for i, v in enumerate(m.sel_ne)}; sel_en_pos = {int(v): i for i, v in enumerate(m.sel_en)}

def rev_ranks_for_en_candidates(cands, query_ne):
    """rank (1 = best) of the Nepali query among all Nepali candidates, from each English candidate's point of view."""
    out = []
    T = m.NE[m.sel_ne]
    qpos = sel_ne_pos.get(query_ne)
    for i in range(0, len(cands), 256):
        c = cands[i:i + 256]
        cos = (m.EN[c] @ m.W.T) @ T.T
        sc = 2 * cos - m.r_ne[None, :] if m.csls else cos
        for row, q in zip(sc, [qpos] * len(c)):
            out.append(int((row > row[q]).sum()) + 1 if q is not None else 10**5)
    return out

def rev_ranks_for_ne_candidates(cands, query_en):
    out = []
    T = m.EN[m.sel_en]
    qpos = sel_en_pos.get(query_en)
    for i in range(0, len(cands), 256):
        c = cands[i:i + 256]
        cos = (m.NE[c] @ m.W) @ T.T
        sc = 2 * cos - m.r_en[None, :] if m.csls else cos
        for row in sc:
            out.append(int((row > row[qpos]).sum()) + 1 if qpos is not None else 10**5)
    return out

data = {"ne2en": [], "en2ne": []}
for f in range(K):
    t = time.time()
    tr = [(r["ne_i"], r["en_i"]) for r in pairs if r["fold"] != f]
    m.fit(tr, rounds=3)
    te = [r for r in pairs if r["fold"] == f]
    # ne -> en
    g = collections.defaultdict(list)
    for r in te: g[r["ne_i"]].append(r)
    qs = list(g); top = m.ne_to_en_idx(qs, N)
    for q, row in zip(qs, top):
        cands = [c for c, _, _ in row]
        rr = rev_ranks_for_en_candidates(cands, q)
        data["ne2en"].append(dict(q=q, fold=f, source=g[q][0]["source"], gold={r["en_tok"].lower() for r in g[q]},
                                  cand=cands, cos=[c for _, c, _ in row], score=[s for _, _, s in row], rev=rr))
    # en -> ne
    g = collections.defaultdict(list)
    for r in te: g[r["en_tok"].lower()].append(r)
    qs = [(k, rs[0]["en_i"]) for k, rs in g.items()]; top = m.en_to_ne_idx([q for _, q in qs], N)
    for (k, q), row in zip(qs, top):
        cands = [c for c, _, _ in row]
        rr = rev_ranks_for_ne_candidates(cands, q)
        data["en2ne"].append(dict(q=q, fold=f, source=g[k][0]["source"], gold={r["ne"] for r in g[k]},
                                  cand=cands, cos=[c for _, c, _ in row], score=[s for _, _, s in row], rev=rr))
    print(f"fold {f}: {len(te)} pairs, {time.time()-t:.0f}s", flush=True)
pickle.dump(data, open("results/crossfit/o7_crossfit.pkl", "wb"))
for d, words in (("ne2en", None), ("en2ne", None)):
    rows = data[d]; n = len(rows)
    def hit(r, k):
        ws = m.en_words if d == "ne2en" else m.ne_words
        keys = [ws[c].lower() if d == "ne2en" else ws[c] for c in r["cand"][:k]]
        return any(x in r["gold"] for x in keys)
    print(f"{d}: n={n}  P@1 {np.mean([hit(r,1) for r in rows]):.1%}  P@5 {np.mean([hit(r,5) for r in rows]):.1%}  P@10 {np.mean([hit(r,10) for r in rows]):.1%}  P@20 {np.mean([hit(r,20) for r in rows]):.1%}", flush=True)
