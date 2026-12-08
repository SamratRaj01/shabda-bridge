"""Apply the neighbour-based review of a batch -> dictionary/sources/batches/batchN_pairs.tsv (usage: o33_batch_finalize.py N), then check fixes against the model."""
import sys, collections, numpy as np
sys.path.insert(0, ".")
from core.nn_core import Model
from evaluate import train_pairs
N0 = sys.argv[1]
RAW, OUT = f"dictionary/sources/batches/batch{N0}_translations_raw.txt", f"dictionary/sources/batches/batch{N0}_pairs.tsv"
import importlib.util
N = sys.argv[1]
spec = importlib.util.spec_from_file_location("rv", f"dictionary/sources/batches/batch{N}_review.py"); rv = importlib.util.module_from_spec(spec); spec.loader.exec_module(rv)
FIX, DROP = rv.FIX, rv.DROP
m = Model(mapping="procrustes"); tr, _ = train_pairs(m, {"train", "dev", "test"}); m.fit(tr)
rows = []
for l in open(RAW, encoding="utf-8"):
    w, e, c = l.split()
    tok, _ = m.resolver.resolve(e)
    if w in DROP: st, fin, note = "drop", "", DROP[w]
    elif w not in m.ne_idx or tok is None or tok not in m.en_idx: st, fin, note = "drop", "", "English target not in the top-200k vocabulary"
    elif w in FIX and (m.resolver.resolve(FIX[w][0])[0] not in m.en_idx): st, fin, note = "drop", "", "fix target not in vocabulary: " + FIX[w][0]
    elif w in FIX: st, fin, note = "fix", FIX[w][0], FIX[w][1]
    else: st, fin, note = "ok", e, ""
    rows.append(dict(ne=w, en_original=e, conf=c, status=st, en_final=fin, note=note))
keys = np.array([m.en_words[int(j)].lower() for j in m.sel_en])
def rank(ne, en):
    tok, _ = m.resolver.resolve(en)
    if tok is None or tok not in m.en_idx or ne not in m.ne_idx: return None
    s_ = 2 * (m.NE[m.ne_idx[ne]] @ m.W) @ m.EN[m.sel_en].T - m.r_en
    hit = keys == m.en_words[m.en_idx[tok]].lower()
    return int((s_ > s_[hit].max()).sum()) + 1 if hit.any() else None
better = same = worse = 0
print("fixes: ne | original -> rank | corrected -> rank   (a fix that ranks worse is reverted, as in the pilot)")
for r in rows:
    if r["status"] == "fix":
        a, b = rank(r["ne"], r["en_original"]), rank(r["ne"], r["en_final"])
        tag = ""
        if a and b and b > a:
            worse += 1; tag = "  REVERTED"; r["status"], r["en_final"], r["note"] = "ok", r["en_original"], "fix reverted (ranked worse): " + r["note"]
        elif a and b: better += b < a; same += b == a
        print(f"  {r['ne']} | {r['en_original']} -> {a} | {FIX[r['ne']][0]} -> {b}{tag}")
cols = ["ne", "en_original", "conf", "status", "en_final", "note"]
open(OUT, "w", encoding="utf-8").write("\t".join(cols) + "\n" + "".join("\t".join(r[c] for c in cols) + "\n" for r in rows))
print(dict(collections.Counter(r["status"] for r in rows)), "total", len(rows), "| fixes better/same/worse(reverted):", better, same, worse)
