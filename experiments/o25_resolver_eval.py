import sys, random, collections, numpy as np
sys.path.insert(0, ".")
from core.cache_vectors import load_cached
from core.align_ne_en import normalize, procrustes, mutual_nn, topk_mean, load_dict
from core.en_filter import EnglishResolver, candidate_mask
from core.ne_filter import candidate_mask as ne_mask
N = 100000
ne_words, NE = load_cached("cache/ne", N); en_words, EN = load_cached("cache/en", N)
ne2i = {w: i for i, w in enumerate(ne_words)}; en2i = {w: i for i, w in enumerate(en_words)}
NE, EN = normalize(NE.copy()), normalize(EN.copy())
pairs = load_dict("data/ne_en_seed.txt", ne2i, en2i); random.seed(0); random.shuffle(pairs)
test, train = pairs[:len(pairs)//5], pairs[len(pairs)//5:]
fit = lambda p: procrustes(NE[[a for a, _ in p]], EN[[b for _, b in p]])
W = fit(train)
for _ in range(3): W = fit(list(set(train) | set(mutual_nn(NE @ W, EN, 15000, 10))))
ENm = EN @ W.T
sel = np.where(np.array(ne_mask(ne_words)[0]))[0]
Tm = NE[sel]; r_t = topk_mean(Tm, ENm[:50000], 10)
gold = collections.defaultdict(set)
for s, t in test: gold[en_words[t]].add(s)            # keyed by the seed's English spelling
R = EnglishResolver(en_words)
def p_at(token_by_query, k):
    ok = 0
    for q, tok in token_by_query.items():
        if tok is None or tok not in en2i: continue
        sc = 2 * ENm[en2i[tok]] @ Tm.T - r_t
        top = {int(sel[j]) for j in np.argsort(-sc)[:k]}
        ok += bool(top & gold[q])
    return ok / len(token_by_query)
queries = sorted(gold)
styles = {"as in seed": lambda w: w, "lowercase": lambda w: w.lower(), "UPPERCASE": lambda w: w.upper(), "Capitalized": lambda w: w.capitalize()}
print(f"{len(queries)} English test queries; en->ne, Nepali output filtered\n")
print(f"{'typed as':14} {'lookup':22} {'OOV':>4} {'P@1':>6} {'P@5':>6}")
for name, f in styles.items():
    exact = {q: (f(q) if f(q) in en2i else None) for q in queries}
    res = {q: R.resolve(f(q))[0] for q in queries}
    for lab, d in (("exact string only", exact), ("EnglishResolver", res)):
        oov = sum(v is None for v in d.values())
        print(f"{name:14} {lab:22} {oov:>4} {p_at(d,1):6.1%} {p_at(d,5):6.1%}")
print()
for t in ["china", "CHINA", "Bank", "BANK", "US", "us", "DNA", "new york", "Kathmandu", "kathmandu", "government", "GOVERNMENT.", "xyzzy", "", "nepal"]:
    print(f"  {t!r:16} -> {R.resolve(t)}")
