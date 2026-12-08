"""Numbers printed on the vector-space diagram slides (PROGRESS.md R28). Run: python -m scripts.diagram_numbers"""
import numpy as np
from core.align_ne_en import normalize
from core.cache_vectors import load_cached

PAIRS = [("नदी", "river"), ("पानी", "water"), ("घर", "house"), ("विद्यालय", "school"), ("आमा", "mother"), ("छोरी", "daughter")]


def cos(a, b):
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))


ne_words, ne = load_cached("cache/ne", 100000)
en_words, en = load_cached("cache/en", 200000)
ni, ei = [ne_words.index(a) for a, _ in PAIRS], [en_words.index(b) for _, b in PAIRS]
raw_n, raw_e = np.linalg.norm(ne[ni], axis=1), np.linalg.norm(en[ei], axis=1)
N, E = normalize(np.array(ne))[ni], normalize(np.array(en))[ei]
W, Wf = np.load("models/current/W.npy"), np.load("models/current/Wf.npy")
for name, m in (("W", W), ("Wf", Wf)):
    sv = np.linalg.svd(m, compute_uv=False)
    print(f"{name}: singular values {sv[0]:.2f} to {sv[-1]:.2f}")
split = {tuple(r[:2]): r[8] for r in (l.rstrip("\n").split("\t") for l in open("dictionary/pairs.tsv", encoding="utf8"))}
print("pair | split | raw length ne, en | cosine: no map, W, Wf")
for i, p in enumerate(PAIRS):
    x, y = N[i], E[i]
    print(*p, split.get(p), f"{raw_n[i]:.1f} {raw_e[i]:.1f}", f"{cos(x, y):.2f} {cos(x @ W, y):.2f} {cos(x @ Wf, y):.2f}", sep=" | ")
