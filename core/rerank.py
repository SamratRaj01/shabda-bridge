#!/usr/bin/env python3
"""
Small re-ranker over the alignment's top-20 candidates (a logistic regression on 15 features).

Why: the right translation is in the top 10 about 75% of the time but first only about 45%. The alignment orders
candidates by similarity alone; this model also uses
  - how the candidate sees the query: rank of the query among the other language's candidates (reverse rank)
  - word frequency of both words (dictionary answers are common words)
  - plural / capitalized / phrase patterns on the English side, case-marker endings on the Nepali side
  - transliteration similarity (loanwords: फोन ~ phone)
  - gaps to the best candidate

It is trained on OUT-OF-FOLD candidates only (alignment fitted without the query's pair), so the features look
the way they do at translation time. Training data: see train_reranker.py.
"""
import difflib
import json
import re

import numpy as np
from scipy.optimize import minimize

# Names of the columns of features(), in the same order. rerank.json stores one weight per column, so after any change to
# the features (including the transliteration rules below) refit with train_reranker.py.
FEATURES = ["cos", "csls", "log fwd rank", "log rev rank", "cos gap", "csls gap", "is top1", "is mutual-best",
            "capitalized / case-marker ending", "plural-like", "phrase", "log length", "log candidate freq rank",
            "log query freq rank", "transliteration sim"]
# Transliteration: both words are reduced to a rough consonant skeleton (no vowels, aspirated = plain) and compared.
_C = {"क": "k", "ख": "k", "ग": "g", "घ": "g", "ङ": "n", "च": "c", "छ": "c", "ज": "j", "झ": "j", "ञ": "n", "ट": "t", "ठ": "t",
      "ड": "d", "ढ": "d", "ण": "n", "त": "t", "थ": "t", "द": "d", "ध": "d", "न": "n", "प": "p", "फ": "f", "ब": "b", "भ": "b",
      "म": "m", "य": "y", "र": "r", "ल": "l", "व": "v", "श": "s", "ष": "s", "स": "s", "ह": "h"}
MARK = ("को", "का", "की", "ले", "मा", "लाई", "बाट", "हरू", "हरु", "सँग", "भन्दा", "सम्म")


def _skel_ne(w):
    return "".join(_C.get(ch, "") for ch in w.replace("क्ष", "क्स"))


def _skel_en(w):
    w = (w.lower().replace("ph", "f").replace("ck", "k").replace("qu", "kw").replace("x", "ks")
         .replace("c", "k").replace("w", "v").replace("z", "j").replace("q", "k"))
    return re.sub(r"[aeiouy]", "", re.sub(r"th|dh|sh|ch|gh|kh|bh", lambda m: m.group(0)[0], w))


def translit_sim(ne, en):
    a, b = _skel_ne(ne), _skel_en(en.replace("_", ""))
    return difflib.SequenceMatcher(None, a, b).ratio() if len(a) >= 2 and len(b) >= 2 else 0.0


def features(direction, row, ne_words, en_words, en_set):
    """row: dict with q (query vocab index), cand (list of vocab indices), cos, score, rev (reverse ranks)."""
    cos, sc, rev = np.array(row["cos"]), np.array(row["score"]), np.array(row["rev"])
    q, out = row["q"], []
    for i, c in enumerate(row["cand"]):
        if direction == "ne2en":
            w, qw = en_words[c], ne_words[q]
            extra = [float(w[:1].isupper()), float(w.endswith("s") and w[:-1] in en_set), float("_" in w),
                     np.log(1 + len(w)), np.log(1 + c), np.log(1 + q), translit_sim(qw, w)]
        else:
            w, qw = ne_words[c], en_words[q]
            # plural and phrase are English-only features: 0.0 keeps the columns aligned
            extra = [float(w.endswith(MARK)), 0.0, 0.0, np.log(1 + len(w)), np.log(1 + c), np.log(1 + q), translit_sim(w, qw)]
        out.append([cos[i], sc[i], np.log(1 + i), np.log(rev[i]), cos[i] - cos.max(), sc[i] - sc.max(),
                    float(i == 0), float(rev[i] == 1)] + extra)
    return np.array(out)


def fit_logistic(X, y, l2=1.0):
    """L2-regularised logistic regression; returns the weights with the (unregularised) intercept last."""
    def f(w):
        p = 1 / (1 + np.exp(-(X @ w[:-1] + w[-1])))
        loss = -(y * np.log(p + 1e-9) + (1 - y) * np.log(1 - p + 1e-9)).mean() + l2 * (w[:-1] ** 2).sum() / len(y)
        g = np.concatenate([X.T @ (p - y) / len(y) + 2 * l2 * w[:-1] / len(y), [(p - y).mean()]])
        return loss, g
    return minimize(f, np.zeros(X.shape[1] + 1), jac=True, method="L-BFGS-B").x


class Reranker:
    def __init__(self, weights):
        """weights: {'ne2en': {'w': [...], 'mu': [...], 'sd': [...]}, 'en2ne': {...}, 'n': 20}"""
        self.p = weights
        self.n = weights.get("n", 20)

    def order(self, direction, F):
        """Indices of candidates, best first, for a feature matrix F (candidates x features)."""
        d = self.p[direction]
        # [:-1] leaves out the intercept, which shifts every candidate equally
        s = ((F - np.array(d["mu"])) / np.array(d["sd"])) @ np.array(d["w"])[:-1]
        return np.argsort(-s), s

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as f:
            return cls(json.load(f))
