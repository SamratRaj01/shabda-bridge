import sys
words = open(sys.argv[1], encoding="utf-8").read().split("\n")[:-1]
rank = {w: i + 1 for i, w in enumerate(words)}
case = ["को","का","की","ले","मा","लाई","बाट","वाट","देखि","हरू","हरु"]
verb = ["एको","एका","एर","दै","नु","छन्","थियो"]
buckets = [(0,5000),(5000,20000),(20000,100000),(100000,300000),(300000,len(words))]
def frac(sufs, lo, hi):
    seg = words[lo:hi]
    n = sum(1 for w in seg if any(w.endswith(s) and len(w) > len(s)+1 for s in sufs))
    return n / len(seg)
print("share of vocabulary ENDING in a suffix, by rank bucket")
print(f"{'bucket':>16} {'case/plural':>12} {'verb-ish':>9}")
for lo, hi in buckets:
    print(f"{lo+1:>7}-{hi:<8} {frac(case,lo,hi):>11.1%} {frac(verb,lo,hi):>9.1%}")
print()
for s in ["को","ले","मा","लाई","हरू","एको"]:
    ends = [w for w in words if w.endswith(s) and len(w) > len(s)+1][:8]
    print(f"top-ranked words ending {s}: " + "  ".join(f"{w}({rank[w]})" for w in ends))
print()
print("bare tokens:", "  ".join(f"{s}={rank.get(s,'-')}" for s in ["को","का","की","ले","मा","लाई","बाट","देखि","सँग","भन्दा","सम्म","हरू","नै","पनि","र","छ","हो","थियो","भयो"]))
# does the suffixed form sit near its stem in rank? (if stripping was blanket, suffixed forms are junk)
pairs = [(w, w+"को") for w in words[:3000] if (w+"को") in rank]
print(f"\ntop-3000 stems with a stem+को form in vocab: {len(pairs)}; sample:", "  ".join(f"{a}({rank[a]}) -> {b}({rank[b]})" for a,b in pairs[:8]))
