import sys, random, collections
sys.path.insert(0, ".")
from core.nn_core import Model
from evaluate import load_pairs, eval_ne_to_en, eval_en_to_ne
m = Model.load("models/current")
pairs, _ = load_pairs(m, {"test"}, flag="test_ok")
rows = eval_ne_to_en(m, pairs, False)
miss = [r for r in rows if r["rank"] != 1]
print(f"ne->en test: {len(rows)} queries, {len(miss)} not top-1; of those, in top-5: {sum(1 for r in miss if r['rank'] and r['rank']<=5)}, top-10: {sum(1 for r in miss if r['rank'] and r['rank']<=10)}, not in top-10: {sum(1 for r in miss if not r['rank'])}")
random.seed(5)
res = {r["q"]: m.ne_to_en_idx([m.ne_idx[r["q"]]], 5)[0] for r in random.sample(miss, 36)}
print("\nrandom top-1 misses: nepali | gold | model's top-5")
for r in random.sample(miss, 0) or [x for x in miss if x["q"] in res]:
    print(f"{r['q']} | {','.join(r['gold'])} | {' '.join(m.en_words[i] for i,_,_ in res[r['q']])}  [gold rank {r['rank']}]")
