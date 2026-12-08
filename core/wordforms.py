#!/usr/bin/env python3
"""
Group candidates that are forms of the same word, so a top-5 list shows 5 different words (R20).

  vaccine, vaccination, vaccines, vaccinations, vaccinate  ->  one slot: vaccine (+ vaccination, vaccines, ...)
  सरकार, सरकारको, सरकारहरू                                    ->  one slot: सरकार (+ सरकारको, सरकारहरू)

Rule: two words are forms of one word when they share a stem after removing ONE ending from a short list
(English: plural, -ed, -ing, -ion, -er, -al, -ly, ...; Nepali: the case markers and plurals of ne_normalize).
Stems must be at least 3 letters (4 for English) so short words are never merged. The rule is deliberately
crude: it also merges a few true pairs of different words (form / former, port / portion). Nothing is hidden by
it: the merged forms are printed next to the slot, and the evaluation counts a slot as correct when any of its
forms is the gold answer.

  group(words, lang) -> [[head, variant, ...], ...] in input order; the head is the best-ranked form.
"""
from .ne_normalize import CASE_MARKERS, PLURALS

EN_SUFFIXES = sorted(["s", "es", "ies", "ed", "d", "ing", "ion", "ions", "ation", "ations", "ition", "er", "ers", "or",
                      "ors", "al", "ally", "ly", "ity", "ities", "ness", "ment", "ments", "ic", "ical", "ive", "ism",
                      "ist", "ists", "ate", "ated", "ates", "ating", "ern", "ese", "ian", "ians", "an", "y"], key=len, reverse=True)
NE_SUFFIXES = sorted(set(CASE_MARKERS) | set(PLURALS) | {p + m for p in PLURALS for m in CASE_MARKERS}, key=len, reverse=True)


def stems(w, lang):
    """The word and every stem reachable by removing one ending (English also tries the dropped final e / y)."""
    if lang == "en":
        w, suffixes, minlen = w.lower(), EN_SUFFIXES, 4
    else:
        suffixes, minlen = NE_SUFFIXES, 3
    out = {w}
    for s in suffixes:
        if w.endswith(s) and len(w) - len(s) >= minlen:
            st = w[:-len(s)]
            out.add(st)
            if lang == "en":
                out.add(st + "e")                       # vaccin(ation) -> vaccine
                if s in ("ies", "ied", "ities"):
                    out.add(st + "y")                   # stud(ies) -> study
                if len(st) > 4 and st[-1] == st[-2]:
                    out.add(st[:-1])                    # stopp(ed) -> stop
    if lang == "en" and w.endswith("e") and len(w) - 1 >= minlen:
        out.add(w[:-1])
    return out


def same_word(a, b, lang):
    return bool(stems(a, lang) & stems(b, lang))


def group(words, lang):
    """Fold words (best first) into groups of forms of one word; returns a list of lists, best group first."""
    groups, keys = [], []
    for w in words:
        st = stems(w, lang)
        for g, k in zip(groups, keys):
            if st & k:
                g.append(w)
                k |= st                                 # later words may match any form already in the group
                break
        else:
            groups.append([w])
            keys.append(set(st))
    return groups
