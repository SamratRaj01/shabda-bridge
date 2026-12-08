import sys, random, collections, numpy as np
sys.path.insert(0, ".")
from core.cache_vectors import load_cached
from core.align_ne_en import normalize, procrustes, mutual_nn, topk_mean, load_dict
from core.ne_filter import candidate_mask, reject_reason

N = 100000
ne_words, NE = load_cached("cache/ne", N); en_words, EN = load_cached("cache/en", N)
ne2i = {w: i for i, w in enumerate(ne_words)}; en2i = {w: i for i, w in enumerate(en_words)}
mask, counts = candidate_mask(ne_words)
mask = np.array(mask)
print(f"NE top {N}: kept {mask.sum():,}, rejected {(~mask).sum():,}  {counts}")
seed_all = [l.split() for l in open("data/ne_en_seed.txt", encoding="utf-8") if l.strip()]
print("seed Nepali words rejected by filter:", [w for w, _ in seed_all if reject_reason(w)])

NE, EN = normalize(NE.copy()), normalize(EN.copy())
pairs = load_dict("data/ne_en_seed.txt", ne2i, en2i)
random.seed(0); random.shuffle(pairs)
nt = max(1, len(pairs) // 5); test, train = pairs[:nt], pairs[nt:]       # identical split to baseline
fit = lambda p: procrustes(NE[[a for a, _ in p]], EN[[b for _, b in p]])
W = fit(train)
for _ in range(3):
    W = fit(list(set(train) | set(mutual_nn(NE @ W, EN, 15000, 10))))
NEm, ENm = NE @ W, EN @ W.T

# gold for en->ne: every Nepali word paired with that English word anywhere in the seed
gold = collections.defaultdict(set)
for s, t in pairs: gold[t].add(s)
qs = sorted({t for _, t in test})
def run(use_mask, k=10, pool=50000):
    T = NE if True else None
    sel = np.where(mask)[0] if use_mask else np.arange(len(NE))
    Tm = NE[sel]
    r_t = topk_mean(Tm, ENm[:pool], k)               # hubness of each candidate wrt English queries
    Q = ENm[qs]
    scores = 2 * Q @ Tm.T - r_t[None, :]
    top = np.argsort(-scores, axis=1)[:, :10]
    return [[sel[j] for j in row] for row in top]
for use in (False, True):
    res = run(use)
    p1 = np.mean([r[0] in gold[q] for q, r in zip(qs, [[ne2i and x for x in row] for row in res])])
    p5 = np.mean([any(x in gold[q] for x in r[:5]) for q, r in zip(qs, res)])
    p10 = np.mean([any(x in gold[q] for x in r[:10]) for q, r in zip(qs, res)])
    junk5 = np.mean([not mask[x] for r in res for x in r[:5]])
    print(f"en->ne filter={'ON ' if use else 'OFF'}: P@1 {p1:.1%}  P@5 {p5:.1%}  P@10 {p10:.1%}  (n={len(qs)})  share of top-5 slots that are junk: {junk5:.1%}")
    if not use:
        bad = [(en_words[q] if False else q, [ne_words[x] for x in r[:5]]) for q, r in zip(qs, res) if any(not mask[x] for x in r[:5])]
        print("   examples of junk in unfiltered top-5:", [(b[0], b[1]) for b in bad[:6]])
    else:
        # what remains that looks bad? list top-5 Nepali that are very short or high-rank oddities
        flat = collections.Counter(ne_words[x] for r in res for x in r[:5])
        print("   most frequently returned Nepali candidates (hubs):", flat.most_common(12))
