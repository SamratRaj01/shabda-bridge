import sys, csv, random, collections, numpy as np
sys.path.insert(0, ".")
from core.cache_vectors import load_cached
from core.align_ne_en import normalize, procrustes, mutual_nn, topk_mean
from core.en_filter import candidate_mask, EnglishResolver
from core.ne_filter import candidate_mask as ne_mask
N = 100000
ne_words, NE0 = load_cached("cache/ne", N); en_words, EN0 = load_cached("cache/en", N)
ne2i = {w: i for i, w in enumerate(ne_words)}; en2i = {w: i for i, w in enumerate(en_words)}
NE, EN = normalize(NE0.copy()), normalize(EN0.copy())
R = EnglishResolver(en_words)
sel = np.where(np.array(candidate_mask(en_words)[0]))[0]; Tm = EN[sel]
audit = list(csv.DictReader(open("dictionary/sources/seed_audit.tsv", encoding="utf-8"), delimiter="\t"))
bad = {(r["ne"], r["en"]) for r in audit if r["action"] in ("drop", "exclude_train")}
seed = [(ne2i[r["ne"]], en2i[r["en"]]) for r in audit if r["ne"] in ne2i and r["en"] in en2i and (r["ne"], r["en"]) not in bad]
fit = lambda p: procrustes(NE[[a for a, _ in p]], EN[[b for _, b in p]])
W = fit(seed)
for _ in range(3): W = fit(list(set(seed) | set(mutual_nn(NE @ W, EN, 15000, 10))))
pil = []
for l in open("dictionary/sources/pilot_translations_raw.txt", encoding="utf-8"):
    w, e, c = l.split()
    tok, _ = R.resolve(e)
    if w in ne2i and tok in en2i: pil.append((w, e, c, ne2i[w], en2i[tok]))
print("pilot pairs usable (both in top-100k):", len(pil))
NEm = NE @ W; r_t = topk_mean(Tm, NEm[:50000], 10)
sc = 2 * NEm[[p[3] for p in pil]] @ Tm.T - r_t[None, :]
key = lambda i: en_words[i].lower()
selkeys = np.array([key(int(j)) for j in sel])
ranks = []
for row, p in zip(sc, pil):
    gk = key(p[4]); order = np.argsort(-row)
    ranks.append(int(np.argmax(selkeys[order] == gk)) + 1 if (selkeys == gk).any() else 10**6)
ranks = np.array(ranks)
def stat(mask, label):
    r = ranks[mask]
    print(f"  {label:22} n={len(r):>3}  P@1 {np.mean(r==1):5.1%}  P@5 {np.mean(r<=5):5.1%}  P@10 {np.mean(r<=10):5.1%}  rank>100: {np.sum(r>100)}  rank>1000: {np.sum(r>1000)}")
conf = np.array([p[2] for p in pil]); rk = np.array([p[3] for p in pil])
print("\nPilot pairs scored by an alignment trained on the existing clean seed (nothing from the pilot used):")
stat(np.ones(len(pil), bool), "all")
stat(conf == "h", "confidence high"); stat(conf == "m", "confidence medium")
for lo, hi in ((0, 1000), (1000, 3000), (3000, 6000), (6000, 10000)): stat((rk >= lo) & (rk < hi), f"ne rank {lo}-{hi}")
# neighbours check
Xn = NE0 / np.linalg.norm(NE0, axis=1, keepdims=True); nmask = np.array(ne_mask(ne_words)[0])
def nbrs(i, k=7):
    s = Xn @ Xn[i]; s[~nmask] = -9; s[i] = -9
    return " ".join(ne_words[j] for j in np.argsort(-s)[:k])
print("\n=== A. pairs with rank > 100 (model disagrees strongly): word=english | Nepali neighbours")
for p, r in sorted(zip(pil, ranks), key=lambda x: -x[1]):
    if r > 100: print(f"{p[0]}={p[1]}[{p[2]},{r if r<10**6 else 'unreach'}] | {nbrs(p[3])}")
random.seed(7); idx = random.sample(range(len(pil)), 40)
print("\n=== B. 40 random pairs (any rank): word=english | Nepali neighbours")
for i in idx: print(f"{pil[i][0]}={pil[i][1]}[{pil[i][2]},{ranks[i]}] | {nbrs(pil[i][3])}")

print("\n=== C. pairs with rank 6-100: word=english | Nepali neighbours")
for p, r in sorted(zip(pil, ranks), key=lambda x: x[1]):
    if 5 < r <= 100: print(f"{p[0]}={p[1]}[{p[2]},{r}] | {nbrs(p[3], 6)}")
