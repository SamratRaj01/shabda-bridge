"""Small re-ranker (logistic regression) over the model's top-20 candidates. Evaluated with the same 5 folds: the
re-ranker for fold f is trained only on queries from the other folds. Test split not used."""
import sys, pickle, difflib, re
import numpy as np
from scipy.optimize import minimize
sys.path.insert(0, ".")
data = pickle.load(open("results/crossfit/o7_crossfit.pkl", "rb"))
ne_words = open("cache/ne.words.txt", encoding="utf-8").read().split("\n")[:-1]
en_words = open("cache/en.words.txt", encoding="utf-8").read().split("\n")[:-1]
en_set = set(en_words)
C = {"क":"k","ख":"k","ग":"g","घ":"g","ङ":"n","च":"c","छ":"c","ज":"j","झ":"j","ञ":"n","ट":"t","ठ":"t","ड":"d","ढ":"d","ण":"n","त":"t","थ":"t","द":"d","ध":"d","न":"n","प":"p","फ":"f","ब":"b","भ":"b","म":"m","य":"y","र":"r","ल":"l","व":"v","श":"s","ष":"s","स":"s","ह":"h"}
def skel_ne(w): return "".join(C.get(ch, "") for ch in w.replace("क्ष", "क्स"))
def skel_en(w):
    w = w.lower().replace("ph","f").replace("ck","k").replace("qu","kw").replace("x","ks").replace("c","k").replace("w","v").replace("z","j").replace("q","k")
    return re.sub(r"[aeiouy]", "", re.sub(r"th|dh|sh|ch|gh|kh|bh", lambda m_: m_.group(0)[0], w))
def loan(ne, en):
    a, b = skel_ne(ne), skel_en(en.replace("_", ""))
    return difflib.SequenceMatcher(None, a, b).ratio() if len(a) >= 2 and len(b) >= 2 else 0.0
MARK = ("को","का","की","ले","मा","लाई","बाट","हरू","हरु","सँग","भन्दा","सम्म")

def features(d, row):
    cos, sc, rev, cand, q = np.array(row["cos"]), np.array(row["score"]), np.array(row["rev"]), row["cand"], row["q"]
    n = len(cand); F = []
    for i, c in enumerate(cand):
        if d == "ne2en":
            w = en_words[c]; qw = ne_words[q]
            extra = [float(w[:1].isupper()), float(w.endswith("s") and w[:-1] in en_set), float("_" in w), np.log(1 + len(w)), np.log(1 + c), np.log(1 + q), loan(qw, w)]
        else:
            w = ne_words[c]; qw = en_words[q]
            extra = [float(w.endswith(MARK)), 0.0, 0.0, np.log(1 + len(w)), np.log(1 + c), np.log(1 + q), loan(w, qw)]
        F.append([cos[i], sc[i], np.log(1 + i), np.log(rev[i]), cos[i] - cos.max(), sc[i] - sc.max(), float(i == 0), float(rev[i] == 1)] + extra)
    return np.array(F)

def labels(d, row):
    ws = en_words if d == "ne2en" else ne_words
    return np.array([float((ws[c].lower() if d == "ne2en" else ws[c]) in row["gold"]) for c in row["cand"]])

def fit_lr(X, y, l2=1.0):
    def f(w):
        z = X @ w[:-1] + w[-1]; p = 1 / (1 + np.exp(-z))
        loss = -(y * np.log(p + 1e-9) + (1 - y) * np.log(1 - p + 1e-9)).mean() + l2 * (w[:-1] ** 2).sum() / len(y)
        g = np.concatenate([X.T @ (p - y) / len(y) + 2 * l2 * w[:-1] / len(y), [(p - y).mean()]])
        return loss, g
    return minimize(f, np.zeros(X.shape[1] + 1), jac=True, method="L-BFGS-B").x

def hit_at(order_labels, k): return float(order_labels[:k].any())

rng = np.random.default_rng(0)
for d in ("ne2en", "en2ne"):
    rows = data[d]; folds = sorted({r["fold"] for r in rows})
    FX = [features(d, r) for r in rows]; Y = [labels(d, r) for r in rows]
    base = {k: np.array([hit_at(y, k) for y in Y]) for k in (1, 5, 10, 20)}
    print(f"\n=== {d}: {len(rows)} held-out queries (5-fold, cross-fitted)")
    print(f"  baseline (alignment order)     P@1 {base[1].mean():.1%}  P@5 {base[5].mean():.1%}  P@10 {base[10].mean():.1%}  | top-20 contains gold: {base[20].mean():.1%} (ceiling for a re-ranker)")
    for l2 in (1.0, 10.0):
        new = {k: np.zeros(len(rows)) for k in (1, 5, 10)}
        for f in folds:
            tr = [i for i, r in enumerate(rows) if r["fold"] != f]; te = [i for i, r in enumerate(rows) if r["fold"] == f]
            X = np.vstack([FX[i] for i in tr]); y = np.concatenate([Y[i] for i in tr])
            mu, sd = X.mean(0), X.std(0) + 1e-9
            w = fit_lr((X - mu) / sd, y, l2)
            for i in te:
                s = ((FX[i] - mu) / sd) @ w[:-1]; order = np.argsort(-s)
                for k in new: new[k][i] = hit_at(Y[i][order], k)
        diff = new[1] - base[1]
        boots = [diff[rng.integers(0, len(diff), len(diff))].mean() for _ in range(2000)]
        print(f"  re-ranked (LR, l2={l2:<4})      P@1 {new[1].mean():.1%}  P@5 {new[5].mean():.1%}  P@10 {new[10].mean():.1%}  | P@1 change {diff.mean()*100:+.1f} pts, 95% CI [{np.percentile(boots,2.5)*100:+.1f}, {np.percentile(boots,97.5)*100:+.1f}]")
        if l2 == 1.0:
            names = ["cos","csls","log fwd rank","log rev rank","cos gap","csls gap","is top1","is mutual-best","capitalized/marker","plural","phrase","log len","log cand freq rank","log query freq rank","loan sim"]
            X = np.vstack(FX); mu, sd = X.mean(0), X.std(0) + 1e-9; w = fit_lr((X - mu) / sd, np.concatenate(Y), l2)
            top = np.argsort(-np.abs(w[:-1]))[:6]
            print("  strongest features (standardized weight):", ", ".join(f"{names[i]} {w[i]:+.2f}" for i in top))
