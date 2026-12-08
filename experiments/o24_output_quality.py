import sys, random, collections, numpy as np
sys.path.insert(0, ".")
from core.cache_vectors import load_cached
from core.align_ne_en import normalize, procrustes, mutual_nn, topk_mean, load_dict
from core.en_filter import candidate_mask, reject_reason
N = 100000
ne_words, NE = load_cached("cache/ne", N); en_words, EN = load_cached("cache/en", N)
ne2i = {w: i for i, w in enumerate(ne_words)}; en2i = {w: i for i, w in enumerate(en_words)}
NE, EN = normalize(NE.copy()), normalize(EN.copy())
pairs = load_dict("data/ne_en_seed.txt", ne2i, en2i); random.seed(0); random.shuffle(pairs)
test, train = pairs[:len(pairs)//5], pairs[len(pairs)//5:]
fit = lambda p: procrustes(NE[[a for a, _ in p]], EN[[b for _, b in p]])
W = fit(train)
for _ in range(3): W = fit(list(set(train) | set(mutual_nn(NE @ W, EN, 15000, 10))))
NEm = NE @ W
qs = sorted({s for s, _ in test})
mask = np.array(candidate_mask(en_words)[0])
def top5(sel, q):
    Tm = EN[sel]; r_t = topk_mean(Tm, NEm[:50000], 10)
    sc = 2 * NEm[q] @ Tm.T - r_t[None, :]
    return [[en_words[int(sel[j])] for j in np.argsort(-sc[i])[:5]] for i in range(len(q))]
raw = top5(np.arange(N), qs); fil = top5(np.where(mask)[0], qs)
why = collections.Counter(reject_reason(w) or ("case_dup" if not mask[en2i[w]] else None) for r in raw for w in r)
n = sum(len(r) for r in raw); junk = sum(c for k, c in why.items() if k)
print(f"unfiltered top-5 slots over {len(qs)} queries: {n}; rejected-type tokens: {junk} ({junk/n:.1%});", {k: c for k, c in why.items() if k})
print(f"queries with at least one such token in their top-5: {sum(any(not mask[en2i[w]] for w in r) for r in raw)}/{len(qs)};  top-1 is one: {sum(not mask[en2i[r[0]]] for r in raw)}/{len(qs)}")
print("\nNepali | gold | unfiltered top-5 | filtered top-5")
gold = collections.defaultdict(list)
for s, t in test: gold[s].append(en_words[t])
for i, q in enumerate(qs):
    if any(not mask[en2i[w]] for w in raw[i]) and i % 2 == 0:
        print(f"{ne_words[q]} | {','.join(gold[q])} | {' '.join(raw[i])} | {' '.join(fil[i])}")
