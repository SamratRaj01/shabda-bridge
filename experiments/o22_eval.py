import sys
sys.path.insert(0, ".")
from core.cache_vectors import load_cached
from core.ne_normalize import NepaliNormalizer

words, _ = load_cached("cache/ne", 200000)
seed = sorted({l.split()[0] for l in open("data/ne_en_seed.txt", encoding="utf-8") if l.strip()})
rk = {w: i for i, w in enumerate(words)}
MARK = ["को", "मा", "ले", "लाई", "बाट"]
HAND = [("घरमा","घर"),("नेपालको","नेपाल"),("सरकारले","सरकार"),("जनताको","जनता"),("गाउँमा","गाउँ"),
        ("किताबबाट","किताब"),("विद्यालयमा","विद्यालय"),("प्रधानमन्त्रीले","प्रधानमन्त्री"),("शिक्षकलाई","शिक्षक"),
        ("बजारमा","बजार"),("नेताहरूले","नेता|नेताहरू"),("महिलाहरूलाई","महिला|महिलाहरू"),("विद्यार्थीहरूको","विद्यार्थी|विद्यार्थीहरू"),
        ("नयां","नयाँ"),("पानि","पानी"),("काठमाडौंमा","काठमाडौं|काठमाडौँ"),("रुपैयां","रुपैयाँ"),
        ("गर्यो","गर्‍यो"),("अर्को","अर्को"),("शर्मा","शर्मा"),("अहिले","अहिले"),("जुलाई","जुलाई"),("टाउको","टाउको"),
        ("भएको","भएको"),("गरेको","गरेको"),("सडकमा","सडक"),("देशको","देश"),("समयमा","समय"),("मान्छेले","मान्छे"),("पसलबाट","पसल")]

for T in (5000, 10000, 20000, 50000, 100000):
    n = NepaliNormalizer(words, good_rank=T)
    # A: invariance
    seed_ch = [(w, n.resolve(w)[0]) for w in seed if n.resolve(w)[0] != w]
    top_ch  = [(w, n.resolve(w)[0]) for w in words[:5000] if n.resolve(w)[0] != w]
    # B: seed + marker -> seed
    tot = ok = 0; bad = []
    for w in seed:
        if w not in rk or rk[w] > 20000 or len(w) < 3: continue
        for m in MARK:
            tot += 1
            got = n.resolve(w + m)[0]
            if got == w: ok += 1
            elif len(bad) < 400: bad.append((w + m, got))
    # C: plural + marker -> seed or seed+plural
    tc = oc = 0
    for w in seed:
        if w not in rk or rk[w] > 20000 or len(w) < 3: continue
        for m in ("ले", "लाई", "को"):
            tc += 1
            if n.resolve(w + "हरू" + m)[0] in (w, w + "हरू"): oc += 1
    # D: hand list
    hok = 0; hbad = []
    for q, exp in HAND:
        got = n.resolve(q)[0]
        if got in exp.split("|"): hok += 1
        else: hbad.append((q, got, exp))
    print(f"T={T:>6} | A seed changed {len(seed_ch):>3}/{len(seed)}  top5k changed {len(top_ch):>4}/5000 | B {ok}/{tot} = {ok/tot:.1%} | C {oc}/{tc} = {oc/tc:.1%} | D {hok}/{len(HAND)}")
    if T == 20000:
        print("   A seed changed:", seed_ch[:12])
        print("   A top5k changed (first 25):", top_ch[:25])
        print("   B failures (first 25):", bad[:25])
        print("   D failures:", hbad)
    if T == 5000: print("   D failures:", hbad)
