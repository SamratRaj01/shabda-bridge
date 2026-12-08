import sys, time
sys.path.insert(0, ".")
from core.nn_core import Model
from evaluate import train_pairs, load_pairs, eval_ne_to_en, eval_en_to_ne, wilson

def score(rows):
    n = len(rows); return [sum(1 for r in rows if r["rank"] is not None and r["rank"] <= k) / n for k in (1, 5, 10)], sum(1 for r in rows if not r["reachable"]), n

def line(label, m):
    pairs, _ = load_pairs(m, {"dev"}, flag="test_ok")
    (a1, a5, a10), ua, na = score(eval_ne_to_en(m, pairs, False)); (b1, b5, b10), ub, nb = score(eval_en_to_ne(m, pairs))
    print(f"{label:46} ne->en P@1 {a1:5.1%} P@5 {a5:5.1%} P@10 {a10:5.1%} (unr {ua}) | en->ne P@1 {b1:5.1%} P@5 {b5:5.1%} P@10 {b10:5.1%} (unr {ub}) | n={na}/{nb}", flush=True)

for en_n in (200000, 100000):
    m = Model(en_n=en_n, mapping="procrustes")
    tr, _ = train_pairs(m, {"train"})
    tag = f"EN vocab {en_n//1000}k"
    rounds_list = (0, 1, 3, 5) if en_n == 200000 else (3,)
    for rounds in rounds_list:
        t = time.time(); m.cfg["k"] = 10; m.fit(tr, rounds=rounds)
        line(f"{tag}, rounds={rounds}, CSLS, filters", m)
        if en_n == 200000 and rounds == 3:
            m.csls = False; line(f"{tag}, rounds=3, plain NN (no CSLS), filters", m); m.csls = True
            m.set_candidates(False, False); line(f"{tag}, rounds=3, CSLS, NO filters", m)
            m.set_candidates(True, True); line(f"{tag}, rounds=3, CSLS, filters + phrases allowed", m)
            m.set_candidates(True, False)
    if en_n == 200000:
        for k in (5, 20):
            m.cfg["k"] = k; m.fit(tr, rounds=3); line(f"{tag}, rounds=3, CSLS k={k}", m)
