import sys, csv, random, collections, numpy as np
sys.path.insert(0, "."); sys.path.insert(0, "experiments")
from core.cache_vectors import load_cached
from core.align_ne_en import normalize, procrustes, mutual_nn, topk_mean
from core.en_filter import candidate_mask as en_mask
from core.ne_filter import candidate_mask as ne_mask
from o32_verbs_data import VERBS, FORMS
N = 100000
ne_words, NE = load_cached("cache/ne", N); en_words, EN = load_cached("cache/en", N)
ne2i = {w: i for i, w in enumerate(ne_words)}; en2i = {w: i for i, w in enumerate(en_words)}
NE, EN = normalize(NE.copy()), normalize(EN.copy())
sel = np.where(np.array(en_mask(en_words)[0]))[0]; Tm = EN[sel]
# noun/other seed pairs, minus the pairs the audit says to drop or exclude from training
audit = list(csv.DictReader(open("dictionary/sources/seed_audit.tsv", encoding="utf-8"), delimiter="\t"))
bad = {(r["ne"], r["en"]) for r in audit if r["action"] in ("drop", "exclude_train")}
seed = [(ne2i[r["ne"]], en2i[r["en"]]) for r in audit if r["ne"] in ne2i and r["en"] in en2i and (r["ne"], r["en"]) not in bad]
print("seed pairs used for training:", len(seed))
# verb pairs: (ne idx, en idx, verb id, form)
vp = []
for vid, v in enumerate(VERBS):
    for k, f in enumerate(FORMS):
        # second spelling: an invisible zero-width joiner (U+200D) after the virama
        w = v[1 + k]; hit = next((c for c in (w, w.replace("्य", "्‍य")) if c in ne2i), None)
        if hit and ne2i[hit] < N: vp.append((ne2i[hit], en2i[v[5 + k]], vid, f))
print("verb pairs available:", len(vp), dict(collections.Counter(f for *_, f in vp)))
# "lenient" scoring below: any English form of the same verb counts as correct
lemma_forms = {vid: {en2i[x] for x in v[5:]} for vid, v in enumerate(VERBS)}
fit = lambda p: procrustes(NE[[a for a, _ in p]], EN[[b for _, b in p]])
def train(pairs, rounds=3):
    W = fit(pairs)
    for _ in range(rounds): W = fit(list(set(pairs) | set(mutual_nn(NE @ W, EN, 15000, 10))))
    return W
def retrieve(W, queries):
    NEm = NE @ W; r_t = topk_mean(Tm, NEm[:50000], 10)
    sc = 2 * NEm[queries] @ Tm.T - r_t[None, :]
    return [[int(sel[j]) for j in np.argsort(-row)[:10]] for row in sc]
def report(title, W, test):
    tops = retrieve(W, [a for a, *_ in test])
    print(f"\n{title} (n={len(test)})")
    print(f"  {'form':6} {'n':>3} | strict P@1 P@5 P@10 | lenient P@1 P@5 P@10")
    for f in FORMS + ["ALL"]:
        idx = [i for i, t in enumerate(test) if f == "ALL" or t[3] == f]
        if not idx: continue
        s = lambda k: np.mean([test[i][1] in tops[i][:k] for i in idx])
        l = lambda k: np.mean([bool(lemma_forms[test[i][2]] & set(tops[i][:k])) for i in idx])
        print(f"  {f:6} {len(idx):>3} | {s(1):9.1%} {s(5):4.0%} {s(10):5.0%} | {l(1):10.1%} {l(5):4.0%} {l(10):5.0%}")
    return tops
W0 = train(seed)
topsA = report("A. trained on the existing seed only, tested on ALL verb pairs", W0, vp)
random.seed(0); vids = list(range(len(VERBS))); random.shuffle(vids); fold = {v: i % 5 for i, v in enumerate(vids)}
allB = []; topsB = {}
for f in range(5):
    tr = [(a, b) for a, b, vid, _ in vp if fold[vid] != f]; te = [t for t in vp if fold[t[2]] == f]
    W = train(seed + tr)
    for t, top in zip(te, retrieve(W, [a for a, *_ in te])): allB.append(t); topsB[t] = top
tops = [topsB[t] for t in allB]
print("\nB. seed + other verbs for training, tested on held-out verbs (5 folds grouped by verb), n=%d" % len(allB))
print(f"  {'form':6} {'n':>3} | strict P@1 P@5 P@10 | lenient P@1 P@5 P@10")
for f in FORMS + ["ALL"]:
    idx = [i for i, t in enumerate(allB) if f == "ALL" or t[3] == f]
    s = lambda k: np.mean([allB[i][1] in tops[i][:k] for i in idx]); l = lambda k: np.mean([bool(lemma_forms[allB[i][2]] & set(tops[i][:k])) for i in idx])
    print(f"  {f:6} {len(idx):>3} | {s(1):9.1%} {s(5):4.0%} {s(10):5.0%} | {l(1):10.1%} {l(5):4.0%} {l(10):5.0%}")
print("\nexamples from A (infinitive): nepali -> gold | top-5")
for (a, b, vid, f), top in zip(vp, topsA):
    if f == "inf" and vid % 4 == 0: print(f"  {ne_words[a]} -> {en_words[b]} | {' '.join(en_words[x] for x in top[:5])}")
