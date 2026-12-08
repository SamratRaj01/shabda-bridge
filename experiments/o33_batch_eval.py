"""Score a drafted batch against an alignment trained on the existing dictionary and print Nepali-side neighbours for review.
usage: o33_batch_eval.py dictionary/sources/batches/batchN_translations_raw.txt  (lines: ne en conf)"""
import sys, collections, numpy as np
sys.path.insert(0, ".")
from core.nn_core import Model
from evaluate import train_pairs
from core.ne_filter import candidate_mask as ne_mask
raw = sys.argv[1]
TH = int(sys.argv[2]) if len(sys.argv) > 2 else 5      # review pairs ranked worse than this
# trained on all splits on purpose: this only flags doubtful drafts for review, no accuracy is reported from it
m = Model(mapping="procrustes")
tr, _ = train_pairs(m, {"train", "dev", "test"})
m.fit(tr); print("trained on", len(tr), "existing pairs")
rows, miss = [], []
for l in open(raw, encoding="utf-8"):
    w, e, c = l.split()
    tok, _ = m.resolver.resolve(e.replace("_", " ") if False else e)
    if w in m.ne_idx and tok in m.en_idx: rows.append((w, e, c, m.ne_idx[w], m.en_idx[tok]))
    else: miss.append((w, e, "ne not in 100k" if w not in m.ne_idx else "en not in vocab"))
print("usable", len(rows), "unusable", len(miss), miss[:30])
keys = np.array([m.en_words[int(j)].lower() for j in m.sel_en])
Q = m.NE[[r[3] for r in rows]] @ m.W
S = 2 * Q @ m.EN[m.sel_en].T - m.r_en[None, :]
ranks = []
for s, r in zip(S, rows):
    gk = m.en_words[r[4]].lower(); hit = keys == gk
    ranks.append(int((s > s[hit].max()).sum()) + 1 if hit.any() else 10**6)
ranks = np.array(ranks); conf = np.array([r[2] for r in rows]); nr = np.array([r[3] for r in rows])
def stat(mask, label):
    r = ranks[mask]; print(f"  {label:22} n={len(r):>3} P@1 {np.mean(r==1):5.1%} P@5 {np.mean(r<=5):5.1%} P@10 {np.mean(r<=10):5.1%} rank>5: {np.sum(r>5)} rank>20: {np.sum(r>20)} rank>100: {np.sum(r>100)}")
stat(np.ones(len(rows), bool), "all"); stat(conf == "h", "high"); stat(conf == "m", "medium")
for lo, hi in ((0, 1000), (1000, 3000), (3000, 6000), (6000, 10000)): stat((nr >= lo) & (nr < hi), f"ne rank {lo}-{hi}")
Xn = m.NE; nm = np.array(ne_mask(m.ne_words)[0])
def nbrs(i, k=7):
    s = Xn @ Xn[i]; s[~nm] = -9; s[i] = -9
    return " ".join(m.ne_words[j] for j in np.argsort(-s)[:k])
def top(i):
    s = S[i]; return ",".join(m.en_words[int(m.sel_en[j])] for j in np.argsort(-s)[:3])
print(f"\n=== REVIEW: rank > {TH}, worst first. word=english[conf,rank] top3 | Nepali neighbours")
for i in np.argsort(-ranks):
    if ranks[i] > TH: print(f"{rows[i][0]}={rows[i][1]}[{rows[i][2]},{ranks[i] if ranks[i]<10**6 else 'unreach'}] {top(i)} | {nbrs(rows[i][3])}")
np.save(raw.replace(".txt", "_ranks.npy"), ranks)
