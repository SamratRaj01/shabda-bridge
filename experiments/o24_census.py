import sys, re, collections
sys.path.insert(0, ".")
from core.cache_vectors import load_cached
words, _ = load_cached("cache/en", 100000)
rk = {w: i for i, w in enumerate(words)}
lower_set = set(words)
seed_en = sorted({l.split()[1] for l in open("data/ne_en_seed.txt", encoding="utf-8") if l.strip()})
def cat(w):
    if w == "</s>": return "eos_token"
    if "_" in w: return "phrase_underscore"
    if "#" in w: return "hash_digit_placeholder"
    if re.search(r"\d", w): return "has_digit"
    if re.fullmatch(r"[A-Za-z]", w): return "single_letter"
    if re.fullmatch(r"[a-z]+", w): return "lowercase_alpha"
    if re.fullmatch(r"[A-Z][a-z]+", w): return "Capitalized_alpha"
    if re.fullmatch(r"[A-Z]+", w): return "ALLCAPS_alpha"
    if re.fullmatch(r"[A-Za-z]+", w): return "mixedCase_alpha(iPhone, McCain)"
    if re.fullmatch(r"[A-Za-z]+(-[A-Za-z]+)+", w): return "hyphenated"
    if re.search(r"[^\x00-\x7f]", w): return "non_ascii"
    return "other_punct"
count = collections.Counter(); ex = collections.defaultdict(list)
for i, w in enumerate(words):
    c = cat(w); count[c] += 1
    if len(ex[c]) < 12 and i > 200: ex[c].append(f"{w}({i})")
print("top-100k English tokens by category:")
for c, n in count.most_common(): print(f"  {c:34} {n:>6}  e.g. " + " ".join(ex[c]))
# capitalized: how many have a lowercase twin in the 100k?
cap = [w for w in words if cat(w) == "Capitalized_alpha"]
twin = [w for w in cap if w.lower() in lower_set]
print(f"\nCapitalized alpha: {len(cap)}; with a lowercase twin in vocab: {len(twin)} ({len(twin)/len(cap):.0%}); no twin: {len(cap)-len(twin)}")
print("  no-twin examples (ranks 2000-2100):", " ".join(w for w in cap if w.lower() not in lower_set and 2000 <= rk[w] < 2400)[:300])
# lowercase alpha that also look like junk: very short
short = [w for w in words if re.fullmatch(r"[a-z]{1,2}", w)]
print(f"lowercase alpha of length <=2: {len(short)}: " + " ".join(f"{w}({rk[w]})" for w in short[:40]))
# seed targets
sc = collections.Counter(); bad = []
for w in seed_en:
    c = "NOT_IN_TOP100K" if w not in rk else cat(w)
    sc[c] += 1
    if c not in ("lowercase_alpha",): bad.append((w, c, w.lower() in rk and rk[w.lower()]))
print("\nseed English targets by category:", dict(sc))
print("non-lowercase seed targets (word, category, rank of lowercase twin or False):")
print("  ", [b for b in bad][:60])
