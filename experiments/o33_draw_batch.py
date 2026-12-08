"""Draw a random batch of Nepali words (ranks 100-10,000) that are not yet in the dictionary. usage: o33_draw_batch.py N SEED OUT"""
import sys, csv, random
sys.path.insert(0, ".")
from core.cache_vectors import load_cached
from core.ne_filter import candidate_mask
n, seed, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
lo = int(sys.argv[4]) if len(sys.argv) > 4 else 99          # optional rank window (0-indexed), default 100-10,000
hi = int(sys.argv[5]) if len(sys.argv) > 5 else 10000
words, _ = load_cached("cache/ne", 100000)
ok = candidate_mask(words)[0]
used = {r["ne"] for r in csv.DictReader(open("dictionary/pairs.tsv", encoding="utf-8"), delimiter="\t")}
used |= {l.split()[1] for l in open("dictionary/sources/pilot_sample.txt", encoding="utf-8") if l.strip()}
used |= {l.split("\t")[0] for l in open("dictionary/sources/pilot_pairs.tsv", encoding="utf-8")}
for l in open("dictionary/sources/verbs_draft.tsv", encoding="utf-8"):
    used.update(l.rstrip("\n").split("\t")[:3])
import glob
for f in glob.glob("dictionary/sources/batches/batch*_sample.txt"):
    used |= {l.split()[1] for l in open(f, encoding="utf-8") if l.strip()}
pool = [i for i in range(lo, hi) if ok[i] and words[i] not in used]
print("pool", len(pool))
random.Random(seed).shuffle(pool)
pick = sorted(pool[:n])
open(out, "w", encoding="utf-8").write("".join(f"{i+1}\t{words[i]}\n" for i in pick))
