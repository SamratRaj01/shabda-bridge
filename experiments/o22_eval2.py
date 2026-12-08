import sys
sys.path.insert(0, ".")
from core.cache_vectors import load_cached
from core.ne_normalize import NepaliNormalizer
# runs the setup part of o22_eval.py (from its last import to its main loop) to get words, seed and HAND
exec(open("experiments/o22_eval.py").read().split("for T in")[0].split("from core.ne_normalize import NepaliNormalizer")[1])
for T, ratio in ((20000, 1e9), (20000, 5), (20000, 20), (20000, 100), (50000, 20)):
    n = NepaliNormalizer(words, good_rank=T, variant_ratio=ratio)
    seed_ch = [(w, n.resolve(w)[0]) for w in seed if n.resolve(w)[0] != w]
    top_ch  = [(w, n.resolve(w)[0]) for w in words[:5000] if n.resolve(w)[0] != w]
    mid_ch  = [(w, n.resolve(w)[0]) for w in words[5000:20000] if n.resolve(w)[0] != w]
    hok = sum(n.resolve(q)[0] in e.split("|") for q, e in HAND)
    hbad = [(q, n.resolve(q)[0]) for q, e in HAND if n.resolve(q)[0] not in e.split("|")]
    print(f"T={T} ratio={ratio:g}: seed changed {len(seed_ch)}  top5k changed {len(top_ch)}  ranks5k-20k changed {len(mid_ch)}/15000  hand {hok}/{len(HAND)}")
    print("   seed changes:", seed_ch[:8], "| hand fails:", hbad)
    if ratio == 20 and T == 20000:
        print("   5k-20k sample of changes:", mid_ch[:30])
