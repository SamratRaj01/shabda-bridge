#!/usr/bin/env python3
"""
The translation model: one orthogonal map W between the Nepali and English word2vec spaces plus all the
preprocessing, wired together.

  Nepali word -> ne_normalize (strip case markers / spelling variants) -> vector -> @W -> CSLS nearest English
                 words among the filtered English candidates (en_filter)
  English word -> en_filter.EnglishResolver (case folding) -> vector -> @W.T -> CSLS nearest Nepali words
                 among the filtered Nepali candidates (ne_filter)

Model.fit(pairs) learns W (Procrustes + mutual-nearest-neighbour refinement, as in align_ne_en.py).
mapping="lstsq" (R22, the default for new models) then fits two unconstrained linear maps by ridge least squares on the
dictionary pairs plus the pairs induced by W: Wf (Nepali -> English) and Wb (English -> Nepali). mapping="procrustes"
uses W and W.T (the rotation; models saved before R22 load this way). Mapped vectors are rescaled to unit length.
Model.save(dir) / Model.load(dir) keep W and the CSLS hubness terms so translating needs no retraining.
"""
import json
import os
import time

import numpy as np

from .align_ne_en import mutual_nn, normalize, procrustes, topk_mean
from .cache_vectors import load_cached
from .en_filter import EnglishResolver
from .en_filter import candidate_mask as en_candidate_mask
from .ne_filter import candidate_mask as ne_candidate_mask
from .ne_normalize import NepaliNormalizer
from .rerank import Reranker, features


def has_devanagari(s):
    return any("ऀ" <= c <= "ॿ" for c in s)


class Model:
    def __init__(self, ne_n=100000, en_n=200000, k=10, pool=50000, csls=True, use_filters=True,
                 allow_phrases=False, good_rank=50000, ne_cache="cache/ne", en_cache="cache/en", mapping="lstsq", ridge=1.0):
        # ne_cache / en_cache: which embeddings to use. Defaults = IEEE Nepali word2vec + GoogleNews English (the system);
        # "cache/ft_ne" / "cache/ft_en" = fastText Common Crawl vectors (experiments R18, R19)
        self.cfg = dict(ne_n=ne_n, en_n=en_n, k=k, pool=pool, csls=csls, use_filters=use_filters,
                        allow_phrases=allow_phrases, good_rank=good_rank, ne_cache=ne_cache, en_cache=en_cache,
                        mapping=mapping, ridge=ridge)
        self.ne_words, ne = load_cached(ne_cache, ne_n)
        self.en_words, en = load_cached(en_cache, en_n)
        self.NE, self.EN = normalize(ne), normalize(en)
        self.ne_idx = {w: i for i, w in enumerate(self.ne_words)}
        self.en_idx = {w: i for i, w in enumerate(self.en_words)}
        self.normalizer = NepaliNormalizer(self.ne_words, good_rank=good_rank)
        self.resolver = EnglishResolver(self.en_words)
        self.W = self.Wf = self.Wb = None
        self.reranker = None
        self.use_rerank = True
        self.en_set = set(self.en_words)
        self.set_candidates(use_filters, allow_phrases)
        self.csls = csls
        self.k = k
        self.pool = pool

    # ---- candidate sets -----------------------------------------------------------------------------------
    def set_candidates(self, use_filters=True, allow_phrases=False):
        self.cfg.update(use_filters=use_filters, allow_phrases=allow_phrases)
        if use_filters:
            self.sel_ne = np.where(ne_candidate_mask(self.ne_words)[0])[0]
            self.sel_en = np.where(en_candidate_mask(self.en_words, allow_phrases=allow_phrases)[0])[0]
        else:
            self.sel_ne, self.sel_en = np.arange(len(self.ne_words)), np.arange(len(self.en_words))
        self.sel_ne_pos = {int(v): i for i, v in enumerate(self.sel_ne)}
        self.sel_en_pos = {int(v): i for i, v in enumerate(self.sel_en)}
        self.r_en = self.r_ne = None
        if self.W is not None:
            self.prepare()

    # ---- learning -----------------------------------------------------------------------------------------
    def fit(self, pairs, rounds=3, refine_vocab=15000):
        """pairs: list of (ne_index, en_index). Learns W; returns the number of induced pairs in the last round."""
        fit1 = lambda p: procrustes(self.NE[[a for a, _ in p]], self.EN[[b for _, b in p]])
        pairs = list(set(pairs))
        W, induced = fit1(pairs), []
        for _ in range(rounds):
            induced = mutual_nn(self.NE @ W, self.EN, refine_vocab, self.cfg["k"])
            W = fit1(list(set(pairs) | set(induced)))
        self.W = W
        if self.cfg["mapping"] == "lstsq":
            # same recipe as experiments/r21_lstsq_rerank.py: training pairs + mutual-NN pairs induced by the final W
            allp = list(set(pairs) | set(mutual_nn(self.NE @ W, self.EN, refine_vocab, self.cfg["k"])))
            X, Y = self.NE[[a for a, _ in allp]], self.EN[[b for _, b in allp]]
            lam = self.cfg["ridge"]
            self.Wf = np.linalg.solve(X.T @ X + lam * np.eye(X.shape[1]), X.T @ Y)
            self.Wb = np.linalg.solve(Y.T @ Y + lam * np.eye(Y.shape[1]), Y.T @ X)
        else:
            self.Wf, self.Wb = W, W.T
        self.prepare()
        return len(induced)

    def to_en(self, X):
        """Map Nepali vectors into the English space (unit length)."""
        Y = X @ self.Wf
        return Y / (np.linalg.norm(Y, axis=1, keepdims=True) + 1e-9)

    def to_ne(self, X):
        """Map English vectors into the Nepali space (unit length)."""
        Y = X @ self.Wb
        return Y / (np.linalg.norm(Y, axis=1, keepdims=True) + 1e-9)

    def prepare(self):
        """CSLS hubness terms: how close each candidate is to its k nearest neighbours on the other side."""
        k, pool = self.cfg["k"], self.cfg["pool"]
        NEm = self.to_en(self.NE[self.sel_ne][:pool])
        ENm = self.to_ne(self.EN[self.sel_en][:pool])
        self.r_en = topk_mean(self.EN[self.sel_en], NEm, k)
        self.r_ne = topk_mean(self.NE[self.sel_ne], ENm, k)

    # ---- retrieval ----------------------------------------------------------------------------------------
    def _top(self, Q, T, r, topn, batch=256):
        out = []
        for i in range(0, len(Q), batch):
            cos = Q[i:i + batch] @ T.T
            score = 2 * cos - r[None, :] if self.csls else cos
            idx = np.argpartition(-score, topn, axis=1)[:, :topn]
            order = np.argsort(-np.take_along_axis(score, idx, axis=1), axis=1)
            idx = np.take_along_axis(idx, order, axis=1)
            for row, cols in enumerate(idx):
                out.append([(int(c), float(cos[row, c]), float(score[row, c])) for c in cols])
        return out

    def _ne_to_en_base(self, ne_indices, topn):
        res = self._top(self.to_en(self.NE[ne_indices]), self.EN[self.sel_en], self.r_en, topn)
        return [[(int(self.sel_en[c]), cs, sc) for c, cs, sc in row] for row in res]

    def _en_to_ne_base(self, en_indices, topn):
        res = self._top(self.to_ne(self.EN[en_indices]), self.NE[self.sel_ne], self.r_ne, topn)
        return [[(int(self.sel_ne[c]), cs, sc) for c, cs, sc in row] for row in res]

    # ---- reverse ranks and re-ranking ---------------------------------------------------------------------
    def _rev_ranks(self, direction, cands, query):
        """Rank (1 = best) of the query among the other language's candidates, seen from each candidate."""
        if direction == "ne2en":
            T, pos, r, A = self.NE[self.sel_ne], self.sel_ne_pos.get(query), self.r_ne, self.to_ne
            src = self.EN[cands]
        else:
            T, pos, r, A = self.EN[self.sel_en], self.sel_en_pos.get(query), self.r_en, self.to_en
            src = self.NE[cands]
        out = []
        for i in range(0, len(cands), 256):
            cos = A(src[i:i + 256]) @ T.T
            sc = 2 * cos - r[None, :] if self.csls else cos
            for row in sc:
                out.append(int((row > row[pos]).sum()) + 1 if pos is not None else 10 ** 5)
        return out

    def _rerank(self, direction, queries, base_fn, topn):
        n = self.reranker.n
        base = base_fn(queries, n)
        out = []
        for q, row in zip(queries, base):
            cands = [c for c, _, _ in row]
            feat_row = dict(q=q, cand=cands, cos=[c for _, c, _ in row], score=[s for _, _, s in row],
                            rev=self._rev_ranks(direction, cands, q))
            F = features(direction, feat_row, self.ne_words, self.en_words, self.en_set)
            order, score = self.reranker.order(direction, F)
            out.append([(cands[i], row[i][1], float(score[i])) for i in order[:topn]])
        return out

    def ne_to_en_idx(self, ne_indices, topn=10):
        """Top English candidates for Nepali vocabulary indices -> [[(en_index, cosine, score), ...], ...]."""
        if self.reranker is not None and self.use_rerank:
            return self._rerank("ne2en", ne_indices, self._ne_to_en_base, topn)
        return self._ne_to_en_base(ne_indices, topn)

    def en_to_ne_idx(self, en_indices, topn=10):
        if self.reranker is not None and self.use_rerank:
            return self._rerank("en2ne", en_indices, self._en_to_ne_base, topn)
        return self._en_to_ne_base(en_indices, topn)

    # ---- user-facing --------------------------------------------------------------------------------------
    def translate_ne(self, word, topn=5):
        resolved, how, _ = self.normalizer.resolve(word)
        if resolved is None:
            return dict(input=word, resolved=None, how=how, results=[])
        row = self.ne_to_en_idx([self.ne_idx[resolved]], topn)[0]
        return dict(input=word, resolved=resolved, how=how, results=[(self.en_words[i], cs, sc) for i, cs, sc in row])

    def translate_en(self, word, topn=5):
        tok, how = self.resolver.resolve(word)
        if tok is None:
            return dict(input=word, resolved=None, how=how, results=[])
        row = self.en_to_ne_idx([self.en_idx[tok]], topn)[0]
        return dict(input=word, resolved=tok, how=how, results=[(self.ne_words[i], cs, sc) for i, cs, sc in row])

    def translate(self, word, topn=5):
        """Direction chosen by script: Devanagari -> English, otherwise English -> Nepali."""
        word = word.strip()
        r = self.translate_ne(word, topn) if has_devanagari(word) else self.translate_en(word, topn)
        r["direction"] = "ne->en" if has_devanagari(word) else "en->ne"
        return r

    # ---- persistence --------------------------------------------------------------------------------------
    def save(self, directory, info=None):
        os.makedirs(directory, exist_ok=True)
        np.save(os.path.join(directory, "W.npy"), self.W)
        if self.cfg["mapping"] == "lstsq":
            np.save(os.path.join(directory, "Wf.npy"), self.Wf)
            np.save(os.path.join(directory, "Wb.npy"), self.Wb)
        np.save(os.path.join(directory, "r_en.npy"), self.r_en)
        np.save(os.path.join(directory, "r_ne.npy"), self.r_ne)
        meta = dict(self.cfg, saved=time.strftime("%Y-%m-%d %H:%M:%S"), **(info or {}))
        with open(os.path.join(directory, "meta.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, directory):
        with open(os.path.join(directory, "meta.json"), encoding="utf-8") as f:
            meta = json.load(f)
        cfg = {k: meta[k] for k in ("ne_n", "en_n", "k", "pool", "csls", "use_filters", "allow_phrases", "good_rank")}
        cfg["ne_cache"] = meta.get("ne_cache", "cache/ne")
        cfg["en_cache"] = meta.get("en_cache", "cache/en")
        cfg["mapping"] = meta.get("mapping", "procrustes")      # models saved before R22 are rotations
        cfg["ridge"] = meta.get("ridge", 1.0)
        m = cls(**cfg)
        m.W = np.load(os.path.join(directory, "W.npy"))
        if cfg["mapping"] == "lstsq":
            m.Wf, m.Wb = np.load(os.path.join(directory, "Wf.npy")), np.load(os.path.join(directory, "Wb.npy"))
        else:
            m.Wf, m.Wb = m.W, m.W.T
        m.r_en = np.load(os.path.join(directory, "r_en.npy"))
        m.r_ne = np.load(os.path.join(directory, "r_ne.npy"))
        m.meta = meta
        rp = os.path.join(directory, "rerank.json")
        if os.path.exists(rp):
            m.reranker = Reranker.load(rp)
        return m
