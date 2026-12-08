#!/usr/bin/env python3
"""
Word-level Nepali <-> English translation from 300-d word vectors.

How it works
  1. Load Nepali and English word vectors (fastText / word2vec .vec text format).
  2. Normalize them (unit length -> mean-center -> unit length).
  3. Learn an orthogonal matrix W with Procrustes so that  nepali_vec @ W ~ english_vec,
     using a seed dictionary of known word pairs.
  4. Refine W a few times by adding confident mutual-nearest-neighbour pairs.
  5. "Decode" a vector by CSLS nearest-neighbour retrieval in the other language's
     vocabulary (cosine similarity corrected for "hub" words that are close to everything).
     English -> Nepali uses W.T, because W is orthogonal (its inverse is its transpose).

Usage
  python -m core.align_ne_en --ne cc.ne.300.vec --en cc.en.300.vec --dict ne_en_seed.txt

  Seed dictionary: one pair per line, "nepali_word english_word" (tab or space separated).
  A few thousand pairs is ideal; a few hundred can work.
  At the prompt, type a Nepali word, or "en:word" for English -> Nepali. Blank line quits.

Requires: numpy
"""
import argparse
import random
import sys

import numpy as np


def load_vec(path, max_words):
    """Read a .vec text file (optional 'count dim' header, then 'word v1 ... vd' lines)."""
    words, vecs, seen = [], [], set()
    with open(path, encoding="utf-8", errors="ignore") as f:
        first = f.readline().rstrip().split(" ")
        if len(first) == 2 and first[0].isdigit() and first[1].isdigit():
            dim = int(first[1])
        else:
            dim = len(first) - 1
            f.seek(0)
        for line in f:
            parts = line.rstrip().split(" ")
            if len(parts) != dim + 1 or parts[0] in seen:
                continue
            seen.add(parts[0])
            words.append(parts[0])
            vecs.append(np.asarray(parts[1:], dtype=np.float32))
            if len(words) >= max_words:
                break
    print(f"loaded {len(words):,} words x {dim} dims from {path}", file=sys.stderr)
    return words, np.vstack(vecs)


def normalize(X):
    """Unit length, subtract the mean, unit length again. Changes X in place: pass a copy to keep the raw vectors."""
    X /= np.linalg.norm(X, axis=1, keepdims=True) + 1e-8
    X -= X.mean(axis=0, keepdims=True)
    X /= np.linalg.norm(X, axis=1, keepdims=True) + 1e-8
    return X


def procrustes(A, B):
    """Orthogonal W minimising ||A @ W - B|| where rows of A and B are paired: W = U V^T, U S V^T = svd(A^T B)."""
    U, _, Vt = np.linalg.svd(A.T @ B)
    return U @ Vt


def topk_mean(Q, K, k, batch=1024):
    """For each row of Q, the mean cosine similarity to its k nearest rows of K (rows are unit length)."""
    k = min(k, len(K))
    out = np.empty(len(Q), dtype=np.float32)
    for i in range(0, len(Q), batch):
        sims = Q[i:i + batch] @ K.T
        out[i:i + batch] = np.partition(sims, -k, axis=1)[:, -k:].mean(axis=1)
    return out


def load_dict(path, s2i, t2i):
    pairs = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            p = line.split()
            if len(p) >= 2 and p[0] in s2i and p[1] in t2i:
                pairs.append((s2i[p[0]], t2i[p[1]]))
    return pairs


def mutual_nn(S, T, n, k, batch=1024):
    """Confident pairs among the n most frequent words: i and j that are each other's CSLS nearest neighbour."""
    Sn, Tn = S[:n], T[:n]
    rs, rt = topk_mean(Sn, Tn, k), topk_mean(Tn, Sn, k)
    fwd = np.empty(len(Sn), dtype=np.int64)
    for i in range(0, len(Sn), batch):
        # full CSLS also subtracts the query's own term; it is the same for every candidate, so argmax can skip it
        fwd[i:i + batch] = (2 * Sn[i:i + batch] @ Tn.T - rt[None, :]).argmax(axis=1)
    bwd = np.empty(len(Tn), dtype=np.int64)
    for j in range(0, len(Tn), batch):
        bwd[j:j + batch] = (2 * Tn[j:j + batch] @ Sn.T - rs[None, :]).argmax(axis=1)
    return [(i, int(fwd[i])) for i in range(len(Sn)) if bwd[fwd[i]] == i]


class Retriever:
    """CSLS nearest-neighbour search from query vectors (already mapped into the target space) to target words."""

    def __init__(self, mapped_src, T, k, pool):
        self.T = T
        self.r_t = topk_mean(T, mapped_src[:pool], k)

    def search(self, Q, topn=5, batch=256):
        topn = min(topn, len(self.T) - 1)
        out = []
        for i in range(0, len(Q), batch):
            scores = 2 * Q[i:i + batch] @ self.T.T - self.r_t[None, :]
            idx = np.argpartition(-scores, topn, axis=1)[:, :topn]
            order = np.take_along_axis(scores, idx, axis=1).argsort(axis=1)[:, ::-1]
            out.extend(np.take_along_axis(idx, order, axis=1))
        return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ne", required=True, help="Nepali vectors (.vec text format)")
    ap.add_argument("--en", required=True, help="English vectors (.vec text format)")
    ap.add_argument("--dict", required=True, help="seed dictionary: 'nepali english' per line")
    ap.add_argument("--max-words", type=int, default=100000, help="vocabulary size to load per language")
    ap.add_argument("--refine", type=int, default=3, help="refinement iterations (0 to disable)")
    ap.add_argument("--refine-vocab", type=int, default=15000, help="frequent words used for refinement")
    ap.add_argument("--k", type=int, default=10, help="CSLS neighbourhood size")
    ap.add_argument("--pool", type=int, default=50000, help="words used to estimate CSLS hubness")
    ap.add_argument("--save", help="optional path to save the learned W as .npy")
    args = ap.parse_args()

    ne_words, NE = load_vec(args.ne, args.max_words)
    en_words, EN = load_vec(args.en, args.max_words)
    if NE.shape[1] != EN.shape[1]:
        sys.exit(f"dimension mismatch: Nepali {NE.shape[1]} vs English {EN.shape[1]}")
    NE, EN = normalize(NE), normalize(EN)
    ne2i = {w: i for i, w in enumerate(ne_words)}
    en2i = {w: i for i, w in enumerate(en_words)}

    pairs = load_dict(args.dict, ne2i, en2i)
    if len(pairs) < 50:
        sys.exit(f"only {len(pairs)} seed pairs found in both vocabularies; need at least a few hundred")
    random.seed(0)
    random.shuffle(pairs)
    n_test = max(1, len(pairs) // 5)
    test, train = pairs[:n_test], pairs[n_test:]
    print(f"seed pairs: {len(train)} train / {len(test)} held out", file=sys.stderr)

    def fit(p):
        a, b = zip(*p)
        return procrustes(NE[list(a)], EN[list(b)])

    W = fit(train)
    for it in range(args.refine):
        induced = mutual_nn(NE @ W, EN, args.refine_vocab, args.k)
        W = fit(list(set(train) | set(induced)))
        print(f"refinement {it + 1}: {len(induced)} induced pairs", file=sys.stderr)
    if args.save:
        np.save(args.save, W)

    NEm = NE @ W                      # Nepali mapped into English space
    fwd = Retriever(NEm, EN, args.k, args.pool)

    gold = {}
    for s, t in test:
        gold.setdefault(s, set()).add(t)
    qs = list(gold)
    hits = fwd.search(NEm[qs], topn=1)
    p1 = np.mean([h[0] in gold[q] for q, h in zip(qs, hits)])
    print(f"held-out precision@1 (ne->en): {p1:.1%}", file=sys.stderr)

    ENm = EN @ W.T                    # English mapped into Nepali space
    bwd = None
    print("type a Nepali word, or en:word for English -> Nepali (blank line quits)", file=sys.stderr)
    while True:
        try:
            q = input("> ").strip()
        except EOFError:
            break
        if not q:
            break
        if q.startswith("en:"):
            w = q[3:]
            if w not in en2i:
                print("  not in English vocabulary")
                continue
            if bwd is None:
                bwd = Retriever(ENm, NE, args.k, args.pool)
            print("  " + ", ".join(ne_words[j] for j in bwd.search(ENm[[en2i[w]]])[0]))
        else:
            if q not in ne2i:
                print("  not in Nepali vocabulary")
                continue
            print("  " + ", ".join(en_words[j] for j in fwd.search(NEm[[ne2i[q]]])[0]))


if __name__ == "__main__":
    main()
