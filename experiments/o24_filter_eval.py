import sys, random, collections, numpy as np
sys.path.insert(0, ".")
from core.cache_vectors import load_cached
from core.align_ne_en import normalize, procrustes, mutual_nn, topk_mean, load_dict
from core.en_filter import candidate_mask as en_mask

N = 100000
ne_words, NE = load_cached("cache/ne", N); en_words, EN = load_cached("cache/en", N)
ne2i = {w: i for i, w in enumerate(ne_words)}; en2i = {w: i for i, w in enumerate(en_words)}
NE, EN = normalize(NE.copy()), normalize(EN.copy())
pairs = load_dict("data/ne_en_seed.txt", ne2i, en2i)
random.seed(0); random.shuffle(pairs)
nt = max(1, len(pairs) // 5); test, train = pairs[:nt], pairs[nt:]
fit = lambda W_p: procrustes(NE[[a for a, _ in W_p]], EN[[b for _, b in W_p]])

masks = {}
for ph in (False, True):
    m, c = en_mask(en_words, allow_phrases=ph); masks[ph] = np.array(m)
    print(f"allow_phrases={ph}: kept {sum(m):,} of {N:,}  rejected by reason: {c}")

def train_W(sel=None, rounds=3):
    W = fit(train)
    for _ in range(rounds):
        if sel is None: ind = mutual_nn(NE @ W, EN, 15000, 10)
        else:
            ENf = EN[sel]; ind = [(i, int(sel[j])) for i, j in mutual_nn(NE @ W, ENf, 15000, 10)]
        W = fit(list(set(train) | set(ind)))
    return W

gold_idx = collections.defaultdict(set); gold_key = collections.defaultdict(set)
for s, t in test: gold_idx[s].add(t); gold_key[s].add(en_words[t].lower())
qs = sorted(gold_idx)

def evaluate(W, sel, label, casefold):
    NEm = NE @ W
    Tm = EN[sel]
    r_t = topk_mean(Tm, NEm[:50000], 10)
    scores = 2 * NEm[qs] @ Tm.T - r_t[None, :]
    top = np.argsort(-scores, axis=1)[:, :10]
    top = [[int(sel[j]) for j in row] for row in top]
    if casefold:
        hit = lambda q, row: any(en_words[x].lower() in gold_key[q] for x in row)
        reach = np.mean([any(en_words[x].lower() in gold_key[q] for x in sel_keys) for q in qs]) if False else None
        selkeys = {en_words[x].lower() for x in sel}
        unreachable = [q for q in qs if not (gold_key[q] & selkeys)]
    else:
        hit = lambda q, row: any(x in gold_idx[q] for x in row)
        unreachable = [q for q in qs if not (gold_idx[q] & set(map(int, sel)))]
    p = lambda k: np.mean([hit(q, row[:k]) for q, row in zip(qs, top)])
    print(f"{label:62} P@1 {p(1):5.1%}  P@5 {p(5):5.1%}  P@10 {p(10):5.1%}  gold unreachable: {len(unreachable)}/{len(qs)}")
    return top, unreachable

allsel = np.arange(N)
W0 = train_W()
evaluate(W0, allsel, "1 no filter, exact match (baseline-equivalent)", False)
evaluate(W0, allsel, "2 no filter, case-insensitive match", True)
for ph in (False, True):
    sel = np.where(masks[ph])[0]
    top, unr = evaluate(W0, sel, f"3 filter phrases={'allowed' if ph else 'rejected'}, case-insens, plain W", True)
    if not ph:
        print("     unreachable gold (ne -> en):", [(ne_words[q], sorted(gold_key[q])) for q in unr][:10])
sel = np.where(masks[True])[0]
W1 = train_W(sel)
evaluate(W1, sel, "4 filter phrases allowed + refinement restricted to filtered", True)
sel0 = np.where(masks[False])[0]
W2 = train_W(sel0)
evaluate(W2, sel0, "5 filter phrases rejected + refinement restricted to filtered", True)
