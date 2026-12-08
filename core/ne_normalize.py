#!/usr/bin/env python3
"""
O2.2: map a typed Nepali word to the form that has a good vector in the embedding vocabulary.

The Nepali corpus had case markers (को, ले, मा, ...) stripped from nouns but kept plurals (-हरू) and
verb forms (see PROGRESS.md, R3), so सरकारको is a rare noisy token while सरकार is rank 15.

resolve(word) tries, in order:
  1. the word as typed (NFC), if its rank <= good_rank
  2. peeling one case marker, then optionally the plural -हरू/-हरु  (candidates are kept only if in vocab)
  3. among all candidates in vocab, the best-ranked one
  4. spelling variants (ि/ी, ु/ू, ँ/ं, ZWJ removal): tried when nothing is in vocab, and also when the chosen form
     ranks worse than variant_min_rank; a variant replaces it only if it ranks at least variant_ratio times
     better (alternate spellings usually have much weaker vectors: median cosine to the standard spelling 0.46)
Returns (resolved_word_or_None, how, rank_or_None).

"rank" = position in the loaded vocabulary list (0 = most frequent), so pass the same word list that
the alignment uses.
"""
import itertools
import unicodedata

CASE_MARKERS = sorted(["को", "का", "की", "ले", "मा", "लाई", "बाट", "वाट", "देखि", "सँग", "भन्दा", "सम्म"],
                      key=len, reverse=True)
PLURALS = ["हरू", "हरु"]
VARIANT_PAIRS = [("ि", "ी"), ("ु", "ू"), ("ँ", "ं")]
ZW = "‍‌​"


def clean(word):
    return unicodedata.normalize("NFC", word.strip())


class NepaliNormalizer:
    def __init__(self, words, good_rank=50000, min_stem=2, max_variant_edits=2, variant_ratio=20, variant_min_rank=1000):
        self.rank = {}
        for i, w in enumerate(words):
            self.rank.setdefault(w, i)
        self.good_rank = good_rank
        self.min_stem = min_stem
        self.max_edits = max_variant_edits
        self.variant_ratio = variant_ratio
        self.variant_min_rank = variant_min_rank

    # -- candidate generation -------------------------------------------------
    def _peel(self, w):
        """The word plus every form reachable by removing one case marker, then optionally a plural."""
        out = [(w, "as_typed")]
        for m in CASE_MARKERS:
            if w.endswith(m) and len(w) - len(m) >= self.min_stem:
                s = w[:-len(m)]
                out.append((s, "strip_case"))
                for p in PLURALS:
                    if s.endswith(p) and len(s) - len(p) >= self.min_stem:
                        out.append((s[:-len(p)], "strip_case+plural"))
        for p in PLURALS:
            if w.endswith(p) and len(w) - len(p) >= self.min_stem:
                out.append((w[:-len(p)], "strip_plural"))
        return out

    def _variants(self, w):
        """Spelling variants within max_edits swaps, plus ZWJ-free form."""
        seen = {w}
        if any(c in w for c in ZW):
            seen.add("".join(c for c in w if c not in ZW))
        slots = []
        for i, c in enumerate(w):
            for a, b in VARIANT_PAIRS:
                if c == a:
                    slots.append((i, b))
                elif c == b:
                    slots.append((i, a))
        for k in range(1, self.max_edits + 1):
            for combo in itertools.combinations(slots, k):
                idx = [i for i, _ in combo]
                if len(set(idx)) < k:
                    continue
                chars = list(w)
                for i, c in combo:
                    chars[i] = c
                seen.add("".join(chars))
        seen.discard(w)
        return list(seen)

    # -- public ---------------------------------------------------------------
    def resolve(self, word):
        w = clean(word)
        if not w:
            return None, "empty", None
        r = self.rank.get(w)
        if r is not None and r <= self.good_rank:
            best = (r, w, "as_typed")
        else:
            found = [(self.rank[c], c, how) for c, how in self._peel(w) if c in self.rank]
            best = min(found) if found else None
        if best is None or best[0] > self.variant_min_rank:
            base = [best[1]] if best else [c for c, _ in self._peel(w)]
            how0 = best[2] if best else "peeled"
            vfound = [(self.rank[v], v, "variant:" + how0) for c in base for v in self._variants(c) if v in self.rank]
            if vfound:
                v = min(vfound)
                if best is None or v[0] * self.variant_ratio < best[0]:
                    best = v
        if best is None:
            return None, "oov", None
        return best[1], best[2], best[0]
