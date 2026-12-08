#!/usr/bin/env python3
"""
O2.3: decide which Nepali tokens may appear as TRANSLATION CANDIDATES (English -> Nepali output).
Input words are not filtered by this module (see ne_normalize.py).

A token is rejected for one reason (first match wins, listed in REASONS order):
  non_devanagari   contains a character outside Devanagari and zero-width joiners (Latin, symbols, mojibake, punctuation)
  digit            contains a Devanagari digit
  danda            contains a danda
  single_char      one character, except ALLOWED_SINGLE
  starts_matra     starts with a dependent vowel sign / virama / modifier (broken fragment)
  double_matra     two dependent vowel signs in a row (legacy-font damage: थियाे for थियो, सुुरु)
  ends_virama      ends in a virama, except (a) after न् or त् (real: छन्, हुन्छन्, विद्युत्), or (b) when fewer than
                   EXT_MIN other tokens in the vocabulary start with it. Truncated stems are prefixes of many words
                   (गर्=684, अर्=545, हेर्=136 extensions); real virama-ending words are not (सम्राट्=0, भनोस्=0,
                   न्यायपरिषद्=2). Needs the vocabulary, so only candidate_mask() applies (b).
  zw_duplicate     same word as a better-ranked token once zero-width characters are removed (गर्‍यो vs गर्यो)

Truncated stems that do not end in a virama (उन, कु, गरि) cannot be caught by rules; see PROGRESS.md.
"""
import bisect
import re

ZW = "‍‌​﻿"
VIRAMA = "्"
ALLOWED_SINGLE = {"म"}
ALLOWED_VIRAMA_AFTER = {"न", "त"}
EXT_MIN = 10   # gap measured on the top-200k vocab: real words <= 3 extensions, truncated stems >= 38 (one outlier at 3)
# signs that cannot start a word: U+0900-0903 (nasal signs, visarga) and U+093A-094F (vowel signs, nukta, virama)
_MATRA_START = {chr(c) for c in range(0x0900, 0x0904)} | {chr(c) for c in range(0x093a, 0x0950)} - {"ऽ"}
_DOUBLE_MATRA = re.compile("[ा-ौ]{2}")
REASONS = ["non_devanagari", "digit", "danda", "single_char", "starts_matra", "double_matra", "ends_virama", "zw_duplicate"]


def reject_reason(w):
    # the quoted strings that look empty hold invisible zero-width joiners (U+200D, U+200C)
    if any(not ("ऀ" <= c <= "ॿ" or c in "‍‌") for c in w):
        return "non_devanagari"
    if any("०" <= c <= "९" for c in w):
        return "digit"
    if any(c in "।॥" for c in w):
        return "danda"
    core = w.replace("‍", "").replace("‌", "")
    if len(core) == 0 or (len(core) == 1 and core not in ALLOWED_SINGLE):
        return "single_char"
    if core[0] in _MATRA_START:
        return "starts_matra"
    if _DOUBLE_MATRA.search(core):
        return "double_matra"
    if core.endswith(VIRAMA) and core[-2] not in ALLOWED_VIRAMA_AFTER:
        return "ends_virama"
    return None


def candidate_mask(words):
    """(mask, {reason: count}); mask[i] True = words[i] may be a translation candidate.
    Extension counts are taken within `words`, so pass the same vocabulary the alignment uses."""
    srt = sorted(words)
    # how many other words start with w (they are neighbours in the sorted list)
    ext = lambda w: bisect.bisect_left(srt, w + "\U0010ffff") - bisect.bisect_left(srt, w) - 1
    mask, counts, best = [], {}, {}
    for w in words:
        r = reject_reason(w)
        if r == "ends_virama" and ext(w) < EXT_MIN:
            r = None
        if r is None:
            key = w.replace("‍", "").replace("‌", "")
            if key in best:
                r = "zw_duplicate"
            else:
                best[key] = w
        mask.append(r is None)
        if r:
            counts[r] = counts.get(r, 0) + 1
    return mask, counts
