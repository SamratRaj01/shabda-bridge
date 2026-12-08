import sys, re, unicodedata as ud, collections
sys.path.insert(0, ".")
from core.cache_vectors import load_cached
words, _ = load_cached("cache/ne", 100000)
seed = {l.split()[0] for l in open("data/ne_en_seed.txt", encoding="utf-8") if l.strip()}
DEV = lambda c: "ऀ" <= c <= "ॿ"
VIRAMA = "्"
MATRA_START = set(chr(c) for c in range(0x0900, 0x0904)) | set(chr(c) for c in range(0x093a, 0x0950)) - {"ऽ"}
def cats(w):
    c = []
    if any(not DEV(ch) for ch in w):
        c.append("non_devanagari_char" if not all(ud.category(ch).startswith("P") or ud.category(ch).startswith("S") or ch in "‍‌​" for ch in w if not DEV(ch)) else "punct_symbol_or_zw")
    if any("०" <= ch <= "९" for ch in w): c.append("devanagari_digit")
    if any(ch in "।॥" for ch in w): c.append("danda")
    if len(w) == 1: c.append("single_char")
    if w[0] in MATRA_START: c.append("starts_with_matra")
    if w.endswith(VIRAMA) and len(w) > 1: c.append("ends_with_virama")
    if re.search("[ा-ौ]{2}", w): c.append("double_matra")
    if "‍" in w or "‌" in w or "​" in w: c.append("has_zw")
    return c
count = collections.Counter(); ex = collections.defaultdict(list); first = {}
for i, w in enumerate(words):
    for c in cats(w):
        count[c] += 1
        if len(ex[c]) < 14: ex[c].append(f"{w}({i})")
print("category counts in top 100k NE tokens (a token can be in several), and seed words caught:")
for c, n in count.most_common():
    sw = [w for w in seed if c in cats(w)]
    print(f"\n{c}: {n}  | seed words caught: {len(sw)} {sw[:6]}\n   e.g. " + "  ".join(ex[c]))
