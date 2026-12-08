import sys, csv, collections, numpy as np
sys.path.insert(0, ".")
from core.cache_vectors import load_cached
from core.align_ne_en import normalize, procrustes, mutual_nn, topk_mean
from core.en_filter import candidate_mask, EnglishResolver
N = 100000
ne_words, NE0 = load_cached("cache/ne", N); en_words, EN0 = load_cached("cache/en", N)
ne2i = {w: i for i, w in enumerate(ne_words)}; en2i = {w: i for i, w in enumerate(en_words)}
NE, EN = normalize(NE0.copy()), normalize(EN0.copy()); R = EnglishResolver(en_words)
# corrections found from Nepali-side neighbours (not from the model): ne -> (action, new_en, why)
FIX = {
 "सेफ": ("fix","chef","neighbours गेस्ट वेटर किचन लाउन्ज: chef"), "फिट": ("fix","feet","neighbours मिटर फीट इन्च: unit feet"),
 "लेबर": ("fix","Labour","neighbours कन्जरभेटिभ लिबरल डेमोक्रेटिक: Labour party"), "अन्तशुल्क": ("fix","excise","neighbours सूर्तीजन्य मदिराजन्य: excise duty"),
 "निष्कासन": ("fix","issuance","neighbours आईपीओ हकप्रद: share issuance"), "मध्य": ("fix","central","neighbours पूर्वी पश्चिमी मैदानी: central region"),
 "बचाउ": ("fix_weak","defense","neighbours प्रतिवाद आलोचना: defence; model rank still 838, treat as medium"), "संकल्प": ("fix","pledge","neighbours अठोट प्रण प्रतिज्ञा"),
 "मान": ("fix","honor","neighbours शान इज्जत सम्मान"), "विश्वस्त": ("fix","confident","neighbours आशावादी ढुक्क निश्चिन्त"),
 "निश्चय": ("fix","surely","neighbours अवश्य त्यसकारण यसर्थ"), "प्रस्तावना": ("fix","preamble","neighbours अनुसूची परिच्छेद"),
 "धमिलो": ("fix","murky","neighbours दूषित सङ्लो"), "निवेदक": ("fix","petitioner","neighbours रिट बन्दीप्रत्यक्षीकरण दरपीठ"),
 "पलायन": ("fix","emigration","neighbours विदेशिने विदेशिए"), "शीघ्र": ("fix","speedy","neighbours यथाशीघ्र स्वास्थ्यलाभ"),
 "बगान": ("fix","plantation","neighbours चियापत्ती चिया"),
 "मेगा": ("drop","","bank name (neighbours एनएमबी नबिल)"), "पर्फेक्ट": ("drop","","brand/website sense"), "तर्फ": ("drop","","function word"),
 "भने": ("drop","","function word"), "यो": ("drop","","function word"), "संज्ञा": ("drop","","neighbours inconsistent"), "अन्त": ("drop","","corpus sense elsewhere (अन्तै)"),
 "बादी": ("drop","","caste name Badi; plaintiff is वादी"), "जनाउ": ("drop","","weak, neighbours warning/information"), "बिम्स्टेक": ("drop","","English token not in vocab"),
 "रोड": ("drop","","corpus sense is Belt and Road (neighbours बेल्ट सिल्क बीआरआई)"),
}
rows = []
for l in open("dictionary/sources/pilot_translations_raw.txt", encoding="utf-8"):
    w, e, c = l.split(); a, ne_, why = FIX.get(w, ("ok", e, ""))
    rows.append(dict(ne=w, en_original=e, conf=c, status=a, en_final=(ne_ if a != "drop" else ""), note=why))
with open("dictionary/sources/pilot_pairs.tsv", "w", encoding="utf-8") as f:
    cols = list(rows[0]); f.write("\t".join(cols) + "\n")
    for r in rows: f.write("\t".join(r[c] for c in cols) + "\n")
print(dict(collections.Counter(r["status"] for r in rows)), " total", len(rows))
bad_en = [(r["ne"], r["en_final"]) for r in rows if r["en_final"] and R.resolve(r["en_final"])[0] is None]
print("fixed English not in vocab:", bad_en)
# independent validation: does the corrected English rank better than my first translation, under a model trained on the clean seed?
audit = list(csv.DictReader(open("dictionary/sources/seed_audit.tsv", encoding="utf-8"), delimiter="\t"))
badp = {(r["ne"], r["en"]) for r in audit if r["action"] in ("drop", "exclude_train")}
seed = [(ne2i[r["ne"]], en2i[r["en"]]) for r in audit if r["ne"] in ne2i and r["en"] in en2i and (r["ne"], r["en"]) not in badp]
fit = lambda p: procrustes(NE[[a for a, _ in p]], EN[[b for _, b in p]])
W = fit(seed)
for _ in range(3): W = fit(list(set(seed) | set(mutual_nn(NE @ W, EN, 15000, 10))))
sel = np.where(np.array(candidate_mask(en_words)[0]))[0]; Tm = EN[sel]; NEm = NE @ W; r_t = topk_mean(Tm, NEm[:50000], 10)
selkeys = np.array([en_words[int(j)].lower() for j in sel])
def rank_of(ne, en):
    tok, _ = R.resolve(en)
    if tok is None or ne not in ne2i: return None
    gk = tok.lower()
    if not (selkeys == gk).any(): return None
    row = 2 * NEm[ne2i[ne]] @ Tm.T - r_t
    return int(np.argmax(selkeys[np.argsort(-row)] == gk)) + 1
import collections as _c
print("\nfixed pairs: nepali | original -> rank | corrected -> rank")
better = same = worse = 0
for r in rows:
    if r["status"] in ("fix", "fix_weak"):
        a, b = rank_of(r["ne"], r["en_original"]), rank_of(r["ne"], r["en_final"])
        print(f"  {r['ne']} | {r['en_original']} -> {a} | {r['en_final']} -> {b}")
        if a and b: better += b < a; same += b == a; worse += b > a
print(f"corrected English ranks better: {better}, same: {same}, worse: {worse}")
