# usage: o21_suffix_probe.py WORDLIST   (one Nepali word per line, most frequent first); same for o21_suffix_probe2.py
import statistics, sys
words = open(sys.argv[1], encoding="utf-8").read().split("\n")[:-1]
rank = {w: i + 1 for i, w in enumerate(words)}
N = len(words)
top = [w for w in words[:5000] if len(w) >= 3]          # frequent candidate stems
sufs = ["को","का","की","ले","मा","लाई","बाट","देखि","सँग","सँगै","भन्दा","सम्म","नै","मै","हरू","हरु","हरूको","हरूले","हरूलाई","एको","एका","एकी","ने","नु","दै","एर","इन्","छ","छन्","थियो","पनि","द्वारा","वाट","बाट","मात्र"]
print(f"{'suffix':8} {'#vocab_end':>10} {'median_rank':>11} {'stem_in_vocab':>13} | {'top5k stems w/ stem+suf':>24}  example")
for s in sufs:
    ends = [w for w in words if w.endswith(s) and len(w) > len(s)]
    if ends:
        med = int(statistics.median(rank[w] for w in ends))
        with_stem = sum(1 for w in ends if w[:-len(s)] in rank)
    else:
        med, with_stem = 0, 0
    have = [w for w in top if w + s in rank]
    ex = ""
    if have:
        w = have[0]; ex = f"{w}->{w+s} (ranks {rank[w]}/{rank[w+s]})"
    print(f"{s:8} {len(ends):>10} {med:>11} {with_stem:>13} | {len(have):>6} of {len(top)} ({len(have)/len(top):5.1%})  {ex}")
