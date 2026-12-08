#!/usr/bin/env python3
"""
Word-to-word Nepali <-> English translator (embedding alignment). Direction is chosen by script:
Devanagari -> English, Latin letters -> Nepali.

  python translate.py                     # interactive prompt
  python translate.py घरमा school पानी     # translate the words given
  python translate.py --batch words.txt   # one word per line -> input, direction, resolved form, confidence, candidates
  python translate.py -k 10 --model models/v2_procrustes
  python translate.py --no-group खोप       # raw list, without merging word forms

The top 5 are 5 different words: forms of one word (vaccine, vaccines, vaccination) share one slot and are listed
after it ("also: ..."), see wordforms.py.

This is single-word translation. Several words on a line are translated one by one, with no reordering and no
grammar. Nepali function words (र, छ) have no vectors and are reported as not found; English function words
(of, to) get a LOW-confidence guess. Every result carries a confidence label.
Typed-in forms are cleaned first: Nepali case markers are stripped (घरमा -> घर), spellings are normalized,
English is case-folded (CHINA -> China).
"""
import argparse
import sys

from core.nn_core import Model, has_devanagari
from core.wordforms import group

POOL = 20   # candidates fetched before word forms are merged (the re-ranker re-orders 20)

HOW = {
    "as_typed": "",
    "strip_case": "stripped a case marker",
    "strip_plural": "stripped the plural",
    "strip_case+plural": "stripped case marker and plural",
    "lowercase_spelling": "",
    "capitalized_spelling": "used the capitalized spelling",
    "best_ranked_spelling": "",
    "only_spelling": "",
    "acronym_as_typed": "",
}


def explain(how):
    if how.startswith("variant:"):
        return "corrected the spelling"
    return HOW.get(how, how)


STOPWORDS = {"the", "a", "an", "of", "in", "on", "to", "and", "or", "for", "with", "at", "by", "is", "are"}
# Confidence cut-offs on the top-1 similarity: (high if >=, LOW if <), per mapping and direction. Measured on
# cross-fitted train+dev words with the re-ranker (R20 for procrustes, R22 for lstsq): high = first answer right
# about 70% of the time and the right word in the 5 slots about 88%; LOW = first answer right about 30%, in the list about half.
CUTS = {"lstsq": {"ne->en": (0.60, 0.43), "en->ne": (0.64, 0.50)},
        "procrustes": {"ne->en": (0.55, 0.45), "en->ne": (0.55, 0.45)}}
CUT = CUTS["lstsq"]   # replaced by the loaded model's cut-offs in main() and web/server.py
NOTE = ("(Forms of one word share a slot (also: ...). Candidates are re-ordered by a small trained re-ranker (it prefers common base "
        "forms), so the similarities are not strictly decreasing. Confidence comes from the top similarity, measured on held-out "
        "training words: high = first answer right about 70% of the time, right word in the list about 88%; medium = about 47% / 70%; "
        "LOW = about 30% / 50%.)")


def confidence(r):
    top = r["results"][0][1]
    hi, lo = CUT[r.get("direction", "ne->en")]
    if top >= hi:
        return "high"
    if top >= lo:
        return "medium"
    return "LOW - the first answer is usually wrong; the right word is in this list about half the time"


def format_result(r):
    if r["resolved"] is None:
        why = "empty input" if r["how"] == "empty" else "not found in the vocabulary (very rare words, names, and function words like र, छ, of, to have no usable vector)"
        return f"  {r['input']}: {why}"
    head = f"  {r['input']}"
    note = explain(r["how"])
    if r["resolved"] != r["input"] or note:
        head += f"  ->  {r['resolved']}" + (f"  ({note})" if note else "")
    lines = [head + f"   [confidence: {confidence(r)}]"]
    for i, (w, cos, _, *rest) in enumerate(r["results"], 1):
        also = f"   also: {', '.join(rest[0])}" if rest and rest[0] else ""
        lines.append(f"    {i}. {w:<22} similarity {cos:.2f}{also}")
    return "\n".join(lines)


def fold(r, k, merge=True):
    """Keep the k best slots; with merge, forms of one word share a slot: (head, cos, score, [other forms])."""
    if not r.get("results"):
        return r
    if not merge:
        r["results"] = r["results"][:k]
        return r
    lang = "en" if r["direction"] == "ne->en" else "ne"
    # reversed: if a word occurs twice, its better-ranked entry wins
    info = {w: (cos, sc) for w, cos, sc in reversed(r["results"])}
    r["results"] = [(g[0], *info[g[0]], g[1:]) for g in group([w for w, _, _ in r["results"]], lang)[:k]]
    return r


def translate_text(model, text, topn, merge=True):
    """One entry per word; an English phrase that exists as a single vector (new york) is kept whole."""
    text = text.strip()
    if not text:
        return []
    n = max(topn, POOL) if merge else topn
    if not has_devanagari(text) and " " in text and text.split()[0].lower() not in STOPWORDS:
        r = model.translate_en(text, n)
        # all-caps phrases in GoogleNews are mostly headline fragments (THIS_IS, IN_THE): translate those word by word
        if r["resolved"] is not None and not r["resolved"].isupper():
            r["direction"] = "en->ne"
            return [fold(r, topn, merge)]
    return [fold(model.translate(tok, n), topn, merge) for tok in text.split()]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("words", nargs="*")
    ap.add_argument("--model", default="models/current")
    ap.add_argument("-k", type=int, default=5, help="number of candidates to show")
    ap.add_argument("--batch", help="file with one word per line; prints word<TAB>direction<TAB>candidates")
    ap.add_argument("--no-group", action="store_true", help="do not merge forms of one word into one slot")
    a = ap.parse_args()

    try:
        model = Model.load(a.model)
        global CUT
        CUT = CUTS[model.cfg["mapping"]]
    except FileNotFoundError:
        sys.exit(f"no trained model in {a.model}/ - run: python train.py")

    if a.batch:
        with open(a.batch, encoding="utf-8") as f:
            for line in f:
                for r in translate_text(model, line, a.k, not a.no_group):
                    cands = ", ".join(x[0] for x in r["results"]) if r["resolved"] else "NOT FOUND"
                    conf = confidence(r).split()[0] if r["resolved"] else ""
                    print(f"{r['input']}\t{r['direction']}\t{r['resolved'] or ''}\t{conf}\t{cands}")
        return
    if a.words:
        for w in a.words:
            for r in translate_text(model, w, a.k, not a.no_group):
                print(format_result(r))
        print("\n" + NOTE)
        return

    print("Nepali <-> English word translator. Type a Nepali word (-> English) or an English word (-> Nepali).")
    print("Blank line or Ctrl-D quits.\n" + NOTE)
    while True:
        try:
            line = input("> ")
        except EOFError:
            break
        if not line.strip():
            break
        for r in translate_text(model, line, a.k, not a.no_group):
            print(format_result(r))


if __name__ == "__main__":
    main()
