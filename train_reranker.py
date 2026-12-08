#!/usr/bin/env python3
"""
Fit the re-ranker (rerank.py) on all out-of-fold candidates and save it to models/current/rerank.json.

Needs 5-fold cross-fitted top-20 candidates over the train+dev pairs, made with the same mapping as the model:
  mapping lstsq (default since R22): results/crossfit/r21_crossfit_lstsq.pkl  <- experiments/r21_lstsq_rerank.py (about 25 minutes)
  mapping procrustes:                results/crossfit/o7_crossfit.pkl          <- experiments/o7_crossfit.py (about 7 minutes)
If the file is missing it is made. It is not remade when the dictionary changes: delete it first. The test split is never used.
"""
import argparse
import json
import os
import pickle
import subprocess
import sys

import numpy as np

from core.rerank import FEATURES, features, fit_logistic

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="models/current")
ap.add_argument("--l2", type=float, default=1.0)
a = ap.parse_args()
mapping = json.load(open(os.path.join(a.model, "meta.json"), encoding="utf-8")).get("mapping", "procrustes")
crossfit, maker = {"lstsq": ("results/crossfit/r21_crossfit_lstsq.pkl", "experiments/r21_lstsq_rerank.py"),
                   "procrustes": ("results/crossfit/o7_crossfit.pkl", "experiments/o7_crossfit.py")}[mapping]
if not os.path.exists(crossfit):
    subprocess.run([sys.executable, maker], check=True)
data = pickle.load(open(crossfit, "rb"))
print(f"model mapping: {mapping}; candidates from {crossfit}")
ne_words = open("cache/ne.words.txt", encoding="utf-8").read().split("\n")[:-1]
en_words = open("cache/en.words.txt", encoding="utf-8").read().split("\n")[:-1]
en_set = set(en_words)
out = {"n": 20, "features": FEATURES, "l2": a.l2, "mapping": mapping, "crossfit": crossfit}
for d in ("ne2en", "en2ne"):
    ws = en_words if d == "ne2en" else ne_words
    X, y = [], []
    for r in data[d]:
        X.append(features(d, r, ne_words, en_words, en_set))
        y.append([float((ws[c].lower() if d == "ne2en" else ws[c]) in r["gold"]) for c in r["cand"]])
    X, y = np.vstack(X), np.concatenate(y)
    mu, sd = X.mean(0), X.std(0) + 1e-9
    w = fit_logistic((X - mu) / sd, y, a.l2)
    out[d] = dict(w=w.tolist(), mu=mu.tolist(), sd=sd.tolist(), queries=len(data[d]))
    print(f"{d}: fitted on {len(data[d])} queries ({len(y)} candidate rows)")
with open(os.path.join(a.model, "rerank.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1)
print("saved", os.path.join(a.model, "rerank.json"))
