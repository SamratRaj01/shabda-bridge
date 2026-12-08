"""O3.1 audit: writes dictionary/sources/seed_audit.tsv from ne_en_seed.txt."""
import sys, re, random, collections, difflib, numpy as np
sys.path.insert(0, ".")
from core.cache_vectors import load_cached
from core.align_ne_en import normalize, procrustes
from core.ne_filter import reject_reason as ne_reject
from core.ne_normalize import NepaliNormalizer
from core.en_filter import candidate_mask as en_mask, reject_reason as en_reject

N = 100000
ne_words, NE = load_cached("cache/ne", N); en_words, EN = load_cached("cache/en", N)
ne2i = {w: i for i, w in enumerate(ne_words)}; en2i = {w: i for i, w in enumerate(en_words)}
raw = [l.split() for l in open("data/ne_en_seed.txt", encoding="utf-8") if len(l.split()) >= 2]
pairs = [(a, b) for a, b, *_ in raw]

# ---- tags (hand-made lists from reading the whole file) ----
NUMBERS = set("thousand hundred two three lakh eight seven five four nine one ten twenty thirty fifty billion million zero first second third fourth".split())
ADJ = set("""local new international economic political public big good constitutional difficult easy correct foreign mental hilly famous modern rural poor rich
red black white blue yellow brown large small long short tall heavy light old beautiful bad warm cold bitter salty sweet hot deep holy innocent private nuclear vertical
seasonal deserted young unemployed indigenous historic final green male deceased released astonished communist Korean Italian French British Muslim Arab Saudi Hindu
Indian Nepali Hindi English youth""".split()) - {"youth", "Hindu", "English", "Hindi", "Nepali"}   # nationalities/languages handled as names
OTHER = set("we many much few all any some today tomorrow yesterday hello thanks morning afternoon night".split())
def tag(ne, en):
    if en in NUMBERS: return "number"
    if en[0].isupper() or "_" in en: return "name"
    if en in OTHER: return "other"
    if en in ADJ: return "adjective"
    return "noun"            # the seed has no verbs

# ---- crude loanword detector: consonant skeleton of a romanised Devanagari word vs the English word ----
C = {"क":"k","ख":"k","ग":"g","घ":"g","ङ":"n","च":"c","छ":"c","ज":"j","झ":"j","ञ":"n","ट":"t","ठ":"t","ड":"d","ढ":"d","ण":"n","त":"t","थ":"t","द":"d","ध":"d","न":"n","प":"p","फ":"f","ब":"b","भ":"b","म":"m","य":"y","र":"r","ल":"l","व":"v","श":"s","ष":"s","स":"s","ह":"h","क्ष":"ks","ज्ञ":"gy"}
def skel_ne(w):
    w = w.replace("क्ष", "क्स")
    return "".join(C.get(ch, "") for ch in w)
def skel_en(w):
    w = w.lower().replace("ph", "f").replace("ck", "k").replace("qu", "kw").replace("x", "ks").replace("c", "k").replace("w", "v").replace("z", "j").replace("q", "k")
    w = re.sub(r"th|dh|sh|ch|gh|kh|bh", lambda m: m.group(0)[0], w)
    return re.sub(r"[aeiouy]", "", w)
def loan_score(ne, en):
    a, b = skel_ne(ne), skel_en(en.replace("_", ""))
    return difflib.SequenceMatcher(None, a, b).ratio() if len(a) >= 2 and len(b) >= 2 else 0.0

# ---- connected components: a NE word and an EN word (case-insensitive) in the same pair are in one group ----
parent = {}
def find(x):
    while parent.setdefault(x, x) != x: parent[x] = parent[parent[x]]; x = parent[x]
    return x
for a, b in pairs: parent[find(("ne", a))] = find(("en", b.lower()))
comp = {p: find(("ne", p[0])) for p in pairs}
csize = collections.Counter(comp.values())
cid = {c: i for i, c in enumerate(sorted(csize, key=lambda c: -csize[c]))}

# ---- cross-fitted rank of the gold English word (5 folds grouped by component, Procrustes only) ----
NEn, ENn = normalize(NE.copy()), normalize(EN.copy())
mask = np.array(en_mask(en_words)[0])
usable = [p for p in pairs if p[0] in ne2i and p[1] in en2i]
groups = sorted({comp[p] for p in usable}); random.seed(0); random.shuffle(groups)
fold_of = {g: i % 5 for i, g in enumerate(groups)}
cvrank = {}
for f in range(5):
    tr = [p for p in usable if fold_of[comp[p]] != f]; te = [p for p in usable if fold_of[comp[p]] == f]
    W = procrustes(NEn[[ne2i[a] for a, _ in tr]], ENn[[en2i[b] for _, b in tr]])
    Q = NEn[[ne2i[a] for a, _ in te]] @ W
    S = Q @ ENn.T                                             # cosine, all 100k english
    for r, (a, b) in zip(S, te):
        g = en2i[b]; key = b.lower()
        better = (r > r[g]) & mask
        # do not count other spellings of the gold word itself as misses
        same = np.array([en_words[j].lower() == key for j in np.where(better)[0]]) if better.any() else np.array([])
        cvrank[(a, b)] = int(better.sum() - (same.sum() if same.size else 0)) + 1

# ---- automated flags ----
norm = NepaliNormalizer(ne_words)
by_ne = collections.defaultdict(list); by_en = collections.defaultdict(list)
for a, b in pairs: by_ne[a].append(b); by_en[b.lower()].append(a)
LOAN = set("""पार्टी बैंक कम्पनी फोटो फिल्म क्रिकेट फुटबल होटल डलर इन्टरनेट फोन डाक्टर मोबाइल मिडिया स्कुल कम्युनिस्ट मेयर फोरम क्याम्पस प्रेस बम टिकट ग्यास इन्जिनियर क्यान्सर कार्ड
मेसिन सिमेन्ट कार रेडियो टेलिभिजन रिपोर्ट नोट पेट्रोल ट्रक टन कम्प्युटर फाइल एयरलाइन्स पार्किङ सर जिप नेटवर्क पाइप ओलम्पिक ट्याक्सी क्यामेरा एम्बुलेन्स कफी प्लास्टिक नर्स पाइलट
मिलियन डिग्री इन्स्योरेन्स वेबसाइट ग्यारेन्टी बक्स एयरपोर्ट डिजेल डाटा एजेन्ट मोटर गल्फ एल्बम थिएटर पेन्सन स्टेसन रेस्टुरेन्ट क्याफे फेसन हस्पिटल जर्सी सिनेमा बाइक पासपोर्ट
इन्जिन टेबल स्टोर हलो ट्रेलर फारम कोर्ट ट्याक्टर टेनिस बुक स्टेडियम फर्निचर बोतल क्लिनिक अक्सिजन बक्सिङ रोबोट भिटामिन गाइड डिएनए भाइरस फाइबर गोल्ड पोस्टर रिक्सा ट्वीट फेस्टिभल
हेड फिचर ट्वान्टी फाइभ पुलिस बस मोटरसाइकल साइकल रेल मिनेट सेकेन्ड जेल कलेज टिभी चर्च कापी बास्केटबल क्लिनिक हाइवे""".split())
# action: drop | exclude_train | fix | review | phrase | keep_note ; evidence = nearest Nepali neighbours in the corpus (checked 2026-11-13)
MANUAL = {
 ("कपाल","forehead"): ("drop", "wrong: neighbours दाह्री केश रौं (beard, hair); कपाल=hair is also in the file"),
 ("हलो","hello"): ("drop", "corpus sense is plough: neighbours जोत्ने जोते (ploughing)"),
 ("सिंह","lion"): ("exclude_train", "corpus sense is the surname Singh: neighbours गुप्ता शाह श्रेष्ठ"),
 ("लाल","red"): ("exclude_train", "corpus sense is a personal name: neighbours गिरिशचन्द्र झा ठाकुर"),
 ("जवान","young"): ("exclude_train", "corpus sense is security personnel: neighbours हवल्दार असई निरिक्षक; maybe soldier"),
 ("जवान","youth"): ("exclude_train", "corpus sense is security personnel: neighbours हवल्दार असई निरिक्षक; maybe soldier"),
 ("रेशम","silk"): ("exclude_train", "corpus sense is a personal name: neighbours रेशमलाल तेजुलाल"),
 ("वसन्त","spring"): ("exclude_train", "corpus sense is a personal name: neighbours बसन्त रत्ननिधि विनोद"),
 ("शरद","autumn"): ("exclude_train", "corpus sense is a personal name: neighbours बसन्त दीपेन्द्रसिंह"),
 ("बुढा","old"): ("exclude_train", "corpus sense is a surname: neighbours बुढामगर खत्री रावत"),
 ("साग","vegetable"): ("review", "mixed: neighbours एसियाड गेम्स ओलम्पिक (SAG games) and मुला गाँजर (greens)"),
 ("रङ","Colour"): ("fix", "capitalised British spelling; suggest colour (रंग=color exists)"),
 ("थिएटर","Theatre"): ("fix", "capitalised; suggest theatre"),
 ("व्रत","fast"): ("fix", "meaning right (neighbours उपवास निराहार) but English 'fast' is the speed sense; suggest fasting"),
 ("तिहार","festival"): ("review", "Tihar is a specific festival (neighbours दशैं चाडपर्व), not the generic word"),
 ("अवकाश","retirement"): ("keep_note", "corpus-correct: neighbours निवृत्तिभरण पेन्सन सेवानिवृत्त; dictionary sense leave/holiday"),
 ("फारम","form"): ("keep_note", "corpus-correct: neighbours आवेदक दरखास्त आवेदन (application form), not farm"),
 ("ट्रम्प","Trump"): ("keep_note", "Nepali side fine (neighbours ओबामा पुटिन); low rank is the 2013 English vectors (era mismatch)"),
 ("श्रीमान","husband"): ("review", "also Mr/sir; low confidence"),
 ("हेड","head"): ("review", "neighbours ट्रेभिस क्रस टेल कर्नर: sports/names, sense unclear"),
 ("प्रधानमन्त्री","premier"): ("review", "usual translation is the phrase prime_minister; premier acceptable"),
 ("बाजा","instrument"): ("review", "musical instrument; 'instrument' is vague"),
 ("पण्डित","scholar"): ("review", "also priest"),
 ("श्रीमती","Mrs"): ("review", "title token; Mrs / Mrs. variants"),
 ("चाइना","China"): ("review", "transliteration duplicate of चीन"),
 ("ट्वान्टी","twenty"): ("review", "English number in Devanagari; rare in real Nepali"),
 ("फाइभ","five"): ("review", "English number in Devanagari; rare in real Nepali"),
 ("हङकङ","Hong_Kong"): ("phrase", "gold is a phrase token; rejected by the English candidate filter"),
 ("श्रीलंका","Sri_Lanka"): ("phrase", "gold is a phrase token"),
 ("न्युयोर्क","New_York"): ("phrase", "gold is a phrase token"),
 ("उपराष्ट्रपति","vice_president"): ("phrase", "gold is a phrase token"),
}
en200, _ = load_cached("cache/en", 200000); en200 = {w: i for i, w in enumerate(en200)}
rows = []
for a, b in pairs:
    fl = []
    if a not in ne2i: fl.append("ne_not_in_top100k")
    if b not in en2i: fl.append("en_not_in_top100k")
    else:
        r = en_reject(b)
        if r: fl.append("en_candidate_rejected:" + r)
        elif not mask[en2i[b]]: fl.append("en_spelling_collapsed_to_other_case")
    if ne_reject(a): fl.append("ne_filter:" + ne_reject(a))
    if norm.resolve(a)[0] != a: fl.append("normalizer_changes_to:" + str(norm.resolve(a)[0]))
    cr = cvrank.get((a, b))
    if cr is not None and cr > 100: fl.append("cv_rank>100")
    if b not in en2i and b in en200: fl.append("en_in_top200k_only")
    if len(by_ne[a]) > 1: fl.append("ne_multi_translation")
    ls = loan_score(a, b)
    rows.append(dict(ne=a, en=b, ne_rank=ne2i.get(a, -1), en_rank=en2i.get(b, -1), tag=tag(a, b), loan=int(a in LOAN and tag(a, b) != 'name'), loan_auto=round(ls, 2),
                     comp=cid[comp[(a, b)]], comp_size=csize[comp[(a, b)]], cv_rank=cr if cr else "", flags=";".join(fl), action=MANUAL.get((a, b), ("", ""))[0], note=MANUAL.get((a, b), ("", ""))[1], en_rank_200k=en200.get(b, -1)))
with open("dictionary/sources/seed_audit.tsv", "w", encoding="utf-8") as f:
    cols = list(rows[0]); f.write("\t".join(cols) + "\n")
    for r in rows: f.write("\t".join(str(r[c]) for c in cols) + "\n")
print("wrote dictionary/sources/seed_audit.tsv:", len(rows), "rows")
