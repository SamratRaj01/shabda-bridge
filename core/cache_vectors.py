#!/usr/bin/env python3
"""
O1.2: convert the top-N lines of a .vec text file into a fast binary cache.

  python -m core.cache_vectors --vec data/embeddings/en_news.vec --out cache/en --max-words 200000

Writes <out>.npy (float32, N x dim) and <out>.words.txt (one word per line, same order).
Parsing rules match load_vec() in align_ne_en.py: skip malformed lines and duplicate words.

In code:  from core.cache_vectors import load_cached;  words, X = load_cached("cache/en", 100000)
"""
import argparse
import os
import sys
import time

import numpy as np


def build(vec_path, out, max_words):
    words, rows, seen, skipped = [], [], set(), 0
    with open(vec_path, encoding="utf-8", errors="ignore") as f:
        first = f.readline().rstrip().split(" ")
        if len(first) == 2 and first[0].isdigit() and first[1].isdigit():
            dim = int(first[1])
        else:
            dim = len(first) - 1
            f.seek(0)
        for line in f:
            parts = line.rstrip().split(" ")
            if len(parts) != dim + 1 or parts[0] in seen:
                skipped += 1
                continue
            seen.add(parts[0])
            words.append(parts[0])
            rows.append(np.asarray(parts[1:], dtype=np.float32))
            if len(words) >= max_words:
                break
    X = np.vstack(rows)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    np.save(out + ".npy", X)
    with open(out + ".words.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(words) + "\n")
    return len(words), dim, skipped


def load_cached(out, max_words=None):
    X = np.load(out + ".npy", mmap_mode="r")
    with open(out + ".words.txt", encoding="utf-8") as f:
        words = f.read().split("\n")[:-1]
    if max_words is not None:
        words, X = words[:max_words], X[:max_words]
    return words, np.array(X)      # a copy in memory: the file is opened read-only and normalize() writes in place


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vec", required=True)
    ap.add_argument("--out", required=True, help="output prefix, e.g. cache/ne")
    ap.add_argument("--max-words", type=int, default=200000)
    a = ap.parse_args()
    t = time.time()
    n, dim, skipped = build(a.vec, a.out, a.max_words)
    print(f"cached {n:,} words x {dim} dims (skipped {skipped} lines) in {time.time() - t:.1f}s -> {a.out}.npy", file=sys.stderr)


if __name__ == "__main__":
    main()
