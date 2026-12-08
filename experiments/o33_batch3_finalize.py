"""Apply the neighbour-based review of batch 3 -> dictionary/sources/batches/batch3_pairs.tsv, then check fixes against the model."""
import sys, collections, numpy as np
sys.path.insert(0, ".")
from core.nn_core import Model
from evaluate import train_pairs
RAW, OUT = "dictionary/sources/batches/batch3_translations_raw.txt", "dictionary/sources/batches/batch3_pairs.tsv"
FIX = {  # ne -> (new english, why from Nepali neighbours)
 "संगत": ("companionship", "neighbours उठबस सामीप्यता सान्निध्य"), "पकड": ("grip", "neighbours वर्चस्व प्रभुत्व दबदबा"), "लिमिटेड": ("Ltd", "neighbours प्रालि प्राली: company suffix Ltd"),
 "बदली": ("cloudy", "neighbours मेघ मेघगर्जन हल्का: cloudy weather"), "पिक": ("peak", "neighbours पीक ट्रेक्स बेसक्याम्प"), "बोरिङ": ("drilling", "neighbours ट्युबवेल डिपबोरिङ: well boring"),
 "अन्वेषण": ("exploration", "neighbours खोज भूगर्भ युरेनियम"), "स्वामी": ("swami", "neighbours सन्त महर्षि विवेकानन्द: religious title"), "मोर्चा": ("alliance", "neighbours गठबन्धन राजपा: political front"),
 "निकास": ("solution", "neighbours समाधान निकाश"), "परिचय": ("identity", "neighbours पहिचान परिचयपत्र नामथर"), "निर्देशन": ("instruction", "neighbours सुझाव आदेश परिपत्र"),
 "ममी": ("mom", "neighbours मम्मी ड्याडी"), "राष्ट्रियता": ("nationalism", "neighbours राष्ट्रवाद देशभक्ति स्वाभिमान"), "मौज्दात": ("reserves", "neighbours जगेडा सञ्चिती तरलता"),
 "पुनरागमन": ("comeback", "neighbours कमब्याक डेब्यु"), "प्रगाढ": ("close", "neighbours घनिष्ट सुमधुर सुदृढ"), "फ्रिज": ("freeze", "neighbours निकासा विनियोजित रकमान्तर: budget freeze"),
 "कसरत": ("effort", "neighbours प्रयत्न प्रयास कोसिस"),
 "अन्तराल": ("period", "neighbours बितिसके बिते अवधि"),
 "अभिनन्दन": ("felicitation", "neighbours स्वागत विदाइ सम्मान"), "दिउसो": ("afternoon", "neighbours अपरान्ह मध्याह्न साझ"),
 "सद्भाव": ("harmony", "neighbours सहिष्णुता भाइचारा सौहार्दता"), "दृष्य": ("scenery", "neighbours मनमोहक मनोरम हिमशृंखला"), "प्रशंसक": ("fan", "neighbours फ्यान समर्थक"),
 "केन्द्रबिन्दु": ("epicenter", "neighbours इपिसेन्टर रिक्टर परकम्प"),
}
DROP = {
 "ओभर": "cricket over; English over is a preposition", "मुखिया": "caste/surname sense (neighbours राजबंशी कुर्मी केवट)", "संगी": "nickname sense (neighbours बौचा मैचा कान्छा)",
 "सन्ध्या": "first-name sense (neighbours रजनी श्रेया)", "शाही": "surname sense (neighbours रावत बुढा बोहोरा)", "क्लिन": "weightlifting clean-and-jerk sense", "मिस": "pageant title sense",
 "हाजिर": "sense mixed (attendance / reporting for duty)", "डायमण्ड": "brand-name sense (neighbours न्युडायमण्ड होराइजन)", "रनिङ": "tournament name (neighbours शिल्ड ट्रायथलन)",
 "ग्यालेक्सी": "phone brand sense (neighbours सामसुङ रेडमी)", "अनन्त": "first-name sense (neighbours हेम तेज रुपेश)", "विशाल": "first-name sense (neighbours बिशाल रुपेश)",
 "दाखिला": "money-deposit sense (neighbours असुल कट्टी दाखिल)", "पिच": "road paving sense (neighbours कालोपत्रे ग्राभेल)", "बुझाइ": "sense unclear (neighbours भनाइ कथन)",
 "वृत्ति": "career/scholarship sense unclear", "रोजाई": "football sentence context (neighbours हाफसम्म खेलबाटै)", "यती": "airline name Yeti (neighbours एअरलाइन्स)", "रिपोर्टर्स": "organisation name / plural",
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
