#!/usr/bin/env python3
"""
Train the alignment on dictionary/pairs.tsv and save it to models/current/. Run train_reranker.py afterwards.

  python train.py                     # trains on the train+dev groups; the test groups stay unseen
  python train.py --splits train,dev,test --out models/all     # final model on every pair (nothing left to test on)

Settings follow the dev-split experiments recorded in PROGRESS.md.
"""
import argparse
import time

from evaluate import train_pairs
from core.nn_core import Model


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--splits", default="train,dev", help="dictionary splits to train on")
    ap.add_argument("--out", default="models/current")
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--en-n", type=int, default=200000)
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--mapping", default="lstsq", choices=["lstsq", "procrustes"],
                    help="lstsq = two least-squares maps (R22, default); procrustes = the rotation")
    a = ap.parse_args()
    t = time.time()
    model = Model(en_n=a.en_n, k=a.k, mapping=a.mapping)
    pairs, skipped = train_pairs(model, set(a.splits.split(",")))
    induced = model.fit(pairs, rounds=a.rounds)
    model.save(a.out, info=dict(train_splits=a.splits, train_pairs=len(pairs), rounds=a.rounds, last_refinement_pairs=induced))
    print("mapping:", a.mapping)
    print(f"trained on {len(pairs)} pairs from splits [{a.splits}] ({skipped} skipped), refinement rounds {a.rounds}; "
          f"saved to {a.out}/ in {time.time() - t:.0f}s")


if __name__ == "__main__":
    main()
