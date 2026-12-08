"""Apply the neighbour-based review of batch 2 -> dictionary/sources/batches/batch2_pairs.tsv, then check fixes against the model."""
import sys, collections, numpy as np
sys.path.insert(0, ".")
from core.nn_core import Model
from evaluate import train_pairs
RAW, OUT = "dictionary/sources/batches/batch2_translations_raw.txt", "dictionary/sources/batches/batch2_pairs.tsv"
FIX = {  # ne -> (new english, why from Nepali neighbours)
 "चिकित्सा": ("medicine", "neighbours स्वास्थ्य मेडिकल: medicine/health care"), "मैत्री": ("friendly", "neighbours लगानीमैत्री उद्योगमैत्री: used as -friendly"),
 "मञ्चन": ("staging", "neighbours नाटक रिहर्सल थिएटर: staging of a play"), "बराबरी": ("tie", "neighbours गोलरहित टाइब्रेकर गोलअन्तर: sports tie"),
 "सुगम": ("accessible", "neighbours दुर्गम विकट दूरदराज: opposite of remote"), "मादक": ("narcotic", "neighbours नशालु सूर्तिजन्य मदिराजन्य"),
 "कार्यभार": ("responsibility", "neighbours जिम्मेवारी दायित्व बागडोर"), "जिम्मा": ("responsibility", "neighbours जिम्मेवारी अभिभारा"),
 "अपरिचित": ("unknown", "neighbours नचिने अज्ञात"), "गडबडी": ("malfunction", "neighbours खराबी असामान्य"), "प्रकोप": ("calamity", "neighbours विपद् विपत्ति महामारी"),
 "ब्रेक": ("brake", "neighbours गियर रिभर्स लक: vehicle brake"), "मानवीय": ("human", "neighbours मानव मानविय"), "जफत": ("confiscation", "neighbours लिलाम बरामद सिलबन्दी"),
}
DROP = {
 "वृक्षरोपण": "phrase target", "मुटुरोग": "phrase target", "तिन": "oblique 'they' (neighbours तिनीहरू यिन); three is तीन", "लाइक": "social-media Like (neighbours फेसबुक कमेन्ट)",
 "एक्सप्रेस": "newspaper name (neighbours टाइम्स डेली)", "देव": "personal-name sense (neighbours जितेन्द्र देवप्रसाद)", "जय": "chant Jai (neighbours जयकार भोले)",
 "पिटर": "first name; no stable translation", "भिलेज": "resort-name sense (neighbours हेरिटेज रिसोर्ट)", "वाइड": "wide-body aircraft / cricket wide mixed", "भद्र": "neighbours inconsistent",
 "पंक्ति": "party-ranks sense (neighbours पार्टीप्रति जमात)", "कता": "function word (where)", "निशान": "personal-name sense (neighbours first names)", "सिलसिला": "function-like (in the course of)",
 "प्रिमियर": "Premier League sense", "चुस्त": "neighbours mixed (दुरुस्त छिटोछरितो)", "ब्याक": "football back (neighbours लेफ्ट राइट)", "साइन": "neighbours unrelated (अल्फा फिक्स डिपोजिट)",
 "दिल": "Hindi lyrics sense (neighbours Hindi words)", "ज्यादा": "comparative; no single English word", "सब": "Hindi text sense (neighbours नहीं गया)", "डिल": "embankment sense (neighbours पोखरी छेउ किनार)",
 "च्वाइस": "award-name sense (neighbours बेस्ट पपुलर)", "फास्ट": "Fast Track sense (neighbours द्रुतमार्ग)",
}
m = Model(mapping="procrustes"); tr, _ = train_pairs(m, {"train", "dev", "test"}); m.fit(tr)
rows = []
for l in open(RAW, encoding="utf-8"):
    w, e, c = l.split()
    tok, _ = m.resolver.resolve(e)
    if w in DROP: st, fin, note = "drop", "", DROP[w]
    elif w not in m.ne_idx or tok is None or tok not in m.en_idx: st, fin, note = "drop", "", "English target not in the top-200k vocabulary"
    elif w in FIX: st, fin, note = "fix", FIX[w][0], FIX[w][1]
    else: st, fin, note = "ok", e, ""
    rows.append(dict(ne=w, en_original=e, conf=c, status=st, en_final=fin, note=note))
cols = ["ne", "en_original", "conf", "status", "en_final", "note"]
open(OUT, "w", encoding="utf-8").write("\t".join(cols) + "\n" + "".join("\t".join(r[c] for c in cols) + "\n" for r in rows))
print(dict(collections.Counter(r["status"] for r in rows)), "total", len(rows))
keys = np.array([m.en_words[int(j)].lower() for j in m.sel_en])
def rank(ne, en):
    tok, _ = m.resolver.resolve(en)
    if tok is None or tok not in m.en_idx or ne not in m.ne_idx: return None
    s = 2 * (m.NE[m.ne_idx[ne]] @ m.W) @ m.EN[m.sel_en].T - m.r_en
    hit = keys == m.en_words[m.en_idx[tok]].lower()
    return int((s > s[hit].max()).sum()) + 1 if hit.any() else None
better = same = worse = 0
print("\nfixes: ne | original -> rank | corrected -> rank")
for r in rows:
    if r["status"] == "fix":
        a, b = rank(r["ne"], r["en_original"]), rank(r["ne"], r["en_final"]); print(f"  {r['ne']} | {r['en_original']} -> {a} | {r['en_final']} -> {b}")
        if a and b: better += b < a; same += b == a; worse += b > a
print("corrected ranks better/same/worse:", better, same, worse)
