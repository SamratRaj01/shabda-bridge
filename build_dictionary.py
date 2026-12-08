#!/usr/bin/env python3
"""
Assemble the final training/evaluation dictionary -> dictionary/pairs.tsv

Sources
  seed   ne_en_seed.txt (1,053 pairs) with the O3.1 audit decisions from dictionary/sources/seed_audit.tsv
  verb   dictionary/sources/verbs_draft.tsv: infinitive and past forms only (progressive/participle are eval-only and left out)
  pilot  dictionary/sources/pilot_pairs.tsv: expansion pilot, corrected English (en_final), drops removed

Decisions applied (recommended defaults from dictionary/sources/review_list.md; the user has not answered it yet, so change
the tables below to override):
  A drop          removed completely
  B exclude_train kept out of training AND out of the test set (the corpus uses the word in another sense)
  C fix           English side replaced (SEED_FIX)
  E phrase        used for training, never in the test set (the English candidate filter rejects phrases)
  D review/keep   kept as they are

Split: pairs are linked into groups (same Nepali word, or same English word ignoring case); whole groups are
assigned to train / dev / test (70/15/15), stratified by source, so a test word never has a near-twin in training.
"""
import collections
import csv
import glob
import os
import random

SEED_FIX = {("रङ", "Colour"): "colour", ("थिएटर", "Theatre"): "theatre", ("व्रत", "fast"): "fasting"}
SEED = "data/ne_en_seed.txt"
AUDIT = "dictionary/sources/seed_audit.tsv"
VERBS = "dictionary/sources/verbs_draft.tsv"
PILOT = "dictionary/sources/pilot_pairs.tsv"
# sorted by batch number (as text, batch10 would come before batch2)
BATCHES = sorted(glob.glob("dictionary/sources/batches/batch*_pairs.tsv"), key=lambda p: int("".join(c for c in os.path.basename(p) if c.isdigit())))   # later expansion batches (source "expand"), same columns as the pilot file
OUT = "dictionary/pairs.tsv"
SPLIT_SEED = 0
FRACTIONS = (("train", 0.70), ("dev", 0.15), ("test", 0.15))


def read_tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def main():
    rows, seen = [], set()

    def add(ne, en, source, tag, loan, conf, train_ok, test_ok, note=""):
        if (ne, en) in seen:
            return
        seen.add((ne, en))
        rows.append(dict(ne=ne, en=en, source=source, tag=tag, loan=loan, conf=conf,
                         train_ok=train_ok, test_ok=test_ok, note=note))

    audit = {(r["ne"], r["en"]): r for r in read_tsv(AUDIT)}
    for line in open(SEED, encoding="utf-8"):
        p = line.split()
        if len(p) < 2:
            continue
        ne, en = p[0], p[1]
        a = audit[(ne, en)]
        act = a["action"]
        if act == "drop":
            continue
        en2 = SEED_FIX.get((ne, en), en)
        train_ok, test_ok = 1, 1
        if act == "exclude_train":
            train_ok = test_ok = 0
        elif act == "phrase":
            test_ok = 0
        add(ne, en2, "seed", a["tag"], int(a["loan"]), "", train_ok, test_ok, ("fixed from " + en if en2 != en else act))

    for r in read_tsv(VERBS):
        if r["use"] != "ok":
            continue
        add(r["ne"], r["en"], "verb", "verb_" + r["form"], 0, "", 1, 1)

    for r in read_tsv(PILOT):
        if r["status"] == "drop":
            continue
        add(r["ne"], r["en_final"], "pilot", "pilot", 0, r["conf"], 1, 1, r["status"])

    for path in BATCHES:
        if os.path.exists(path):
            for r in read_tsv(path):
                if r["status"] != "drop":
                    add(r["ne"], r["en_final"], "expand", "expand", 0, r["conf"], 1, 1, r["status"])

    # groups: union-find over Nepali words and lowercase English words
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for r in rows:
        parent[find(("ne", r["ne"]))] = find(("en", r["en"].lower()))
    for r in rows:
        r["group"] = find(("ne", r["ne"]))
    groups = collections.defaultdict(list)
    for r in rows:
        groups[r["group"]].append(r)

    # splits already assigned in an earlier build stay frozen (so the test groups never change); only new groups are drawn
    old = {}
    if os.path.exists(OUT):
        old = {(r["ne"], r["en"]): r["split"] for r in read_tsv(OUT)}
    split_of, conflicts = {}, 0
    for g, rs in groups.items():
        have = {old[(r["ne"], r["en"])] for r in rs if (r["ne"], r["en"]) in old}
        if len(have) == 1:
            split_of[g] = have.pop()
        elif len(have) > 1:      # a new pair joined groups from different splits: keep the whole group on the safest side
            split_of[g] = "test" if "test" in have else "dev"
            conflicts += 1
    print(f"frozen from earlier build: {len(split_of)} groups; merge conflicts resolved: {conflicts}")

    # stratify the NEW groups by the group's most common source
    by_source = collections.defaultdict(list)
    for g, rs in groups.items():
        if g in split_of:
            continue
        by_source[collections.Counter(r["source"] for r in rs).most_common(1)[0][0]].append(g)
    rng = random.Random(SPLIT_SEED)
    for src, gs in sorted(by_source.items()):
        gs.sort(key=str)                    # fixed order before shuffling, so the split is reproducible
        rng.shuffle(gs)
        n = len(gs)
        n_test, n_dev = round(n * FRACTIONS[2][1]), round(n * FRACTIONS[1][1])
        for i, g in enumerate(gs):
            split_of[g] = "test" if i < n_test else ("dev" if i < n_test + n_dev else "train")
    for r in rows:
        r["split"] = split_of[r["group"]]
        r["group"] = r["group"][1]          # root word of the group, readable and stable

    os.makedirs("dictionary", exist_ok=True)
    cols = ["ne", "en", "source", "tag", "loan", "conf", "train_ok", "test_ok", "split", "group", "note"]
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\t".join(cols) + "\n")
        for r in rows:
            f.write("\t".join(str(r[c]) for c in cols) + "\n")

    print(f"wrote {OUT}: {len(rows)} pairs, {len(groups)} groups")
    for s in ("seed", "verb", "pilot", "expand"):
        c = collections.Counter(r["split"] for r in rows if r["source"] == s)
        print(f"  {s:6} {sum(c.values()):>5} pairs  split {dict(c)}")
    c = collections.Counter(r["split"] for r in rows)
    print("  all    ", dict(c))
    print("  usable for training:", sum(r["train_ok"] for r in rows), " usable for testing:", sum(r["test_ok"] for r in rows))


if __name__ == "__main__":
    main()
