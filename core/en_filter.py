#!/usr/bin/env python3
"""
O2.4 / O2.5: English side of the pipeline (GoogleNews vectors).

candidate_mask(words, allow_phrases=False)
    Which English tokens may appear as TRANSLATION CANDIDATES (Nepali -> English output).
    A token is rejected for the first matching reason:
      eos_token     "</s>"
      hash_digit    contains "#" (GoogleNews' placeholder for digits: ##.#, ####s)
      digit         contains a digit (3, 2nd, 3D)
      non_ascii     contains a non-ASCII character (symbols, currency, accents)
      single_letter one letter (R, s)
      punct         any other character that is not a letter or "_" (Mr., 'll, &, e-mail)
      phrase        contains "_" (New_York, health_care)            [unless allow_phrases]
      case_duplicate  not the chosen spelling of its case-insensitive group. Pick the lowercase token, unless the
                      best capitalized/ALLCAPS/mixed token ranks at least CAP_RATIO times better, then pick that one.
                      Measured: common nouns have lowercase/capitalized rank ratio <= 1.8 (bank 1.1, army 1.2, sun 1.8:
                      headlines capitalize them), names are >= 7 (apple 7.4, god 8.4, congress 15, china 90, friday 424),
                      so China wins over the junk token "china" while bank wins over Bank. A group with no lowercase
                      token keeps its best-ranked spelling (Nepal, Kathmandu, Monday).
    Rank = position in `words` (most frequent first).

EnglishResolver(words).resolve(typed)
    Map typed English to the vocabulary token with the best vector -> (token, how) or (None, "oov").
      1. strip whitespace and surrounding punctuation; inner spaces become "_" (new york -> New_York)
      2. typed ALL CAPS of length >= 2, in vocab, with NO lowercase twin in vocab: keep it (true acronyms: UK, DNA).
         Typed ALL CAPS with a lowercase twin (BANK, CHINA, US) falls through to rule 3, so "US" gives "us" (known limitation).
      3. otherwise ignore the typed case and pick among the vocabulary spellings of the lowercase key with the
         same rule as candidate_mask (lowercase unless a capitalized spelling ranks CAP_RATIO times better)
    No stemming: "governments" is its own token.
"""
import re

CAP_RATIO = 5
_PUNCT = re.compile(r"[^A-Za-z_]")


def reject_reason(w, allow_phrases=False):
    if w == "</s>":
        return "eos_token"
    if "#" in w:
        return "hash_digit"
    if re.search(r"\d", w):
        return "digit"
    if re.search(r"[^\x00-\x7f]", w):
        return "non_ascii"
    if re.fullmatch(r"[A-Za-z]", w):
        return "single_letter"
    if _PUNCT.search(w) or w.strip("_") == "" or w.startswith("_") or w.endswith("_"):
        return "punct"
    if "_" in w and not allow_phrases:
        return "phrase"
    return None


def candidate_mask(words, allow_phrases=False, cap_ratio=CAP_RATIO):
    """(mask, {reason: count}); mask[i] True = words[i] may be a translation candidate."""
    reason = [reject_reason(w, allow_phrases) for w in words]
    groups = {}
    for i, w in enumerate(words):
        if reason[i] is None:
            groups.setdefault(w.lower(), []).append(i)          # indices are in rank order
    for key, idx in groups.items():
        if len(idx) == 1:
            continue
        lower = next((i for i in idx if words[i] == key), None)
        others = [i for i in idx if words[i] != key]
        cap = others[0] if others else None                      # best-ranked non-lowercase spelling
        if lower is None:
            keep = idx[0]
        elif cap is not None and cap * cap_ratio < lower:        # same as rank(lower) / rank(cap) > cap_ratio, safe for rank 0
            keep = cap
        else:
            keep = lower
        for i in idx:
            if i != keep:
                reason[i] = "case_duplicate"
    counts = {}
    for r in reason:
        if r:
            counts[r] = counts.get(r, 0) + 1
    return [r is None for r in reason], counts


class EnglishResolver:
    def __init__(self, words, cap_ratio=CAP_RATIO):
        self.words, self.cap_ratio = words, cap_ratio
        self.rank = {}
        self.by_key = {}
        for i, w in enumerate(words):
            self.rank.setdefault(w, i)
            self.by_key.setdefault(w.lower(), []).append(i)

    def resolve(self, typed):
        t = "_".join(typed.strip().strip(".,;:!?\"'()[]{}").split())
        if not t:
            return None, "empty"
        if len(t) >= 2 and t.isupper() and t in self.rank and self.by_key[t.lower()] == [self.rank[t]]:
            return t, "acronym_as_typed"
        idx = self.by_key.get(t.lower())
        if not idx:
            return None, "oov"
        if len(idx) == 1:
            return self.words[idx[0]], "only_spelling"
        key = t.lower()
        lower = next((i for i in idx if self.words[i] == key), None)
        if lower is None:
            return self.words[idx[0]], "best_ranked_spelling"
        cap = next((i for i in idx if self.words[i] != key), None)
        if cap is not None and cap * self.cap_ratio < lower:
            return self.words[cap], "capitalized_spelling"
        return self.words[lower], "lowercase_spelling"
