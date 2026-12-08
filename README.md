# Nepali ⇄ English word translator (word2vec embedding alignment)

Translates **single words** between Nepali and English by mapping a Nepali word2vec space onto the English
GoogleNews word2vec space. For every input word it shows **5 different candidate words**, with a confidence label.

Course project for Advanced Algorithms (Sem 3). Full experiment log: `PROGRESS.md`; project rules: `CLAUDE.md`;
folder layout: [section 4](#4-folder-layout-files-and-data-formats).

| | |
|---|---|
| Nepali vectors | IEEE DataPort, *300-Dimensional Word Embeddings for Nepali Language* (Rabindra Lamsal, DOI 10.21227/dz6s-my90) |
| English vectors | GoogleNews word2vec 300-d (top 200,000 words) |
| Dictionary | 5,074 Nepali–English pairs, split train / dev / test by word group |
| Mapping | two linear maps fitted by ridge least squares (Nepali→English, English→Nepali), CSLS retrieval, trained re-ranker |
| Held-out test (752 pairs) | right word among the 5 shown: **76.8%** Nepali→English, **79.6%** English→Nepali; first: 56.4% / 59.3% |

Single words only: no sentences, grammar or word order. Names, very rare words and Nepali function words (र, छ) have no
usable vectors.

---

## Contents
1. [Quick start](#1-quick-start) (and the web demo)
2. [Command-line tools](#2-command-line-tools)
3. [Python API](#3-python-api)
4. [Folder layout, files and data formats](#4-folder-layout-files-and-data-formats)
5. [Rebuilding everything from scratch](#5-rebuilding-everything-from-scratch)
6. [Limits](#6-limits)

---

## 1. Quick start

First time only (Python 3.13; the project needs only numpy and scipy):

```bash
cd "Nepali-English-NN"
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

The submitted folder includes the vector caches (`cache/ne.*`, `cache/en.*`) and the trained model, so nothing else has
to be downloaded. The original embeddings (`data/embeddings/`, 2.5 GB) are only needed to rebuild the caches (section 5).

```bash
.venv/bin/python translate.py                  # interactive: type a word, empty line quits
.venv/bin/python translate.py पानी घरमा school  # translate the words given
```

Example output:

```
  खोप   [confidence: medium]
    1. vaccine                similarity 0.48   also: vaccination, vaccinations, vaccinate, vaccinated, vaccines, vaccinating
    2. immunization           similarity 0.49   also: immunizations, immunized, immunize, immunizing
    3. inoculation            similarity 0.43   also: inoculations
    4. preventive             similarity 0.43
    5. measles                similarity 0.45
```

Direction is chosen by script: Devanagari input → English, Latin letters → Nepali.

### Web demo

```bash
.venv/bin/python web/server.py --open          # opens http://127.0.0.1:8000 in the browser; Ctrl-C stops it
.venv/bin/python web/server.py --lan --port 8080   # also open to other devices on the same network (no login)
```

A React app (React 18 + Vite, in `web/frontend/`) in the style of Google Translate (light theme, monospace type, small corners, Twemoji flags for the two
languages): type a word on the left and the five candidates appear on the right, the first one large, the alternatives
with their similarity as a number, plus the merged word forms. Under the top answer: "Confidence: 0.69" (its similarity),
a bar in health-bar colours (green = confident, yellow = fairly sure, red = unsure) and a short explanation. Click any answer (or ⇄) to translate it back. `http://127.0.0.1:8000/?q=पानी` opens with a word filled in. Options: `--port 8080`,
`--model models/v2_procrustes`. The built app is in `web/frontend/dist/`, so the demo needs only Python;
it runs offline and listens on this computer only. Font: Consolas where it is installed, otherwise Inconsolata (open source, bundled); Nepali
text uses Mukta (bundled).
To change the interface (needs Node.js): `cd web/frontend && npm install`, then `npm run dev` for a live-reloading
version at http://localhost:5173 (keep `web/server.py` running for the API), and `npm run build` to update `dist/`.
Components: `src/App.jsx`, `src/components/` (`InputPane`, `ResultPane`, `ResultEntry`, `ConfidenceBar`, `LanguageBar`, `Emoji`),
`src/useTranslation.js` (API calls), `src/styles.css`, `src/constants.js`.
`GET /api/translate?q=WORD&k=5` returns the same results as `translate.py` as JSON:
`{"entries": [{"input", "resolved", "found", "direction", "note", "confidence", "hp", "results": [{"word", "similarity", "forms"}]}]}`
(`hp` = fill of the confidence bar, 0-1). Flag images: Twemoji by Twitter / jdecked (graphics CC-BY 4.0), via the `@twemoji/svg` package.

A trained model is already in `models/current/`.
Run every command from the project folder (paths are relative to it).

---

## 2. Command-line tools

Run every tool from the project folder with `.venv/bin/python`.

### 2.1 `translate.py`: the translator

```
translate.py [words ...] [--model DIR] [-k N] [--batch FILE] [--no-group]
```

| Option | Default | Meaning |
|---|---|---|
| `words` | (none) | words to translate; with no words and no `--batch` it starts the interactive prompt |
| `--model DIR` | `models/current` | which saved model to load (`models/v2_procrustes` = the older rotation model) |
| `-k N` | `5` | number of slots shown |
| `--batch FILE` | | one word per line; prints `input<TAB>direction<TAB>resolved<TAB>confidence<TAB>candidates` |
| `--no-group` | off | show the raw list instead of merging word forms (vaccine / vaccines / vaccination) into one slot |

```bash
.venv/bin/python translate.py -k 10 river
.venv/bin/python translate.py --batch dictionary/test_words_nepali.txt > out.tsv
.venv/bin/python translate.py --model models/v2_procrustes पश्चिम
```

What happens to the input:
- **Nepali**: case markers and plurals are stripped (`घरमा` → `घर`, `सरकारहरूको` → `सरकार`), spelling variants are fixed (ि/ी, ु/ू, ँ/ं).
- **English**: the case is folded (`CHINA` → `China`, `School` → `school`); real acronyms stay (`UK`); `new york` is looked up as one phrase.
- Several words on one line are translated one by one (a gloss, with no reordering).

Confidence labels (top-1 similarity; measured on held-out training words, `PROGRESS.md` R22):

| Label | Nepali→English | English→Nepali | First answer right | Right word among the 5 |
|---|---|---|---|---|
| high | ≥ 0.60 | ≥ 0.64 | about 70% | about 88% |
| medium | 0.43–0.60 | 0.50–0.64 | about 47% | about 70% |
| low | < 0.43 | < 0.50 | about 30% | about 50% |

### 2.2 `train.py`: train the mapping

```
train.py [--splits train,dev] [--out models/current] [--rounds 3] [--en-n 200000] [--k 10] [--mapping lstsq|procrustes]
```

| Option | Default | Meaning |
|---|---|---|
| `--splits` | `train,dev` | dictionary splits to train on (keep `test` out to be able to evaluate) |
| `--out` | `models/current` | output folder |
| `--rounds` | `3` | mutual-nearest-neighbour refinement rounds |
| `--en-n` | `200000` | English vocabulary size |
| `--k` | `10` | CSLS neighbourhood size |
| `--mapping` | `lstsq` | `lstsq` = two least-squares maps (current); `procrustes` = one rotation W and its transpose |

About 85 s. Writes `W.npy` (rotation), `Wf.npy` / `Wb.npy` (lstsq maps), `r_en.npy` / `r_ne.npy` (CSLS terms), `meta.json`.
Run `train_reranker.py` afterwards.

### 2.3 `train_reranker.py`: fit the re-ranker

```
train_reranker.py [--model models/current] [--l2 1.0]
```

Fits the logistic-regression re-ranker on cross-validated candidates made with the **same mapping** as the model and
writes `<model>/rerank.json`. It reads `meta.json` to pick the candidate file:

| model mapping | candidate file | made by (if missing) |
|---|---|---|
| `lstsq` | `results/crossfit/r21_crossfit_lstsq.pkl` | `experiments/r21_lstsq_rerank.py` (about 25 min) |
| `procrustes` | `results/crossfit/o7_crossfit.pkl` | `experiments/o7_crossfit.py` (about 7 min) |

Fitting itself takes a few seconds. The test split is never used.

### 2.4 `evaluate.py`: measure accuracy

```
evaluate.py --model DIR [--eval test] [--no-rerank]
evaluate.py [--train train] [--eval dev] [--mapping lstsq] [--rounds 3] [--en-n 200000] [--k 10]
            [--no-csls] [--no-filters] [--allow-phrases]
```

| Option | Default | Meaning |
|---|---|---|
| `--model DIR` | | evaluate a saved model; without it a model is trained on `--train` first |
| `--eval` | `dev` | split(s) to score, e.g. `test` or `dev,test` |
| `--no-rerank` | off | with `--model`: alignment only |
| `--train` | `train` | splits to train on (without `--model`) |
| `--mapping` | `lstsq` | without `--model`: `lstsq` or `procrustes` |
| `--no-csls` | off | plain cosine instead of CSLS |
| `--no-filters` | off | do not filter candidate words |
| `--allow-phrases` | off | allow English phrases (`New_York`) as candidates |

Prints P@1 / P@5 / P@10 with 95% Wilson intervals for both directions, broken down by dictionary source
(seed, verb, pilot, expand), plus a **"word forms merged (as shown)"** line that scores the list the translator
displays. The rule for the test split: tune on dev, run the test split once at the end.

```bash
.venv/bin/python evaluate.py --model models/current --eval test
.venv/bin/python evaluate.py --train train --eval dev --mapping procrustes
```

### 2.5 `build_dictionary.py`: assemble the dictionary

```
build_dictionary.py
```

No options. Reads `data/ne_en_seed.txt`, `dictionary/sources/seed_audit.tsv`, `dictionary/sources/verbs_draft.tsv`,
`dictionary/sources/pilot_pairs.tsv` and `dictionary/sources/batches/batch*_pairs.tsv`, applies the review decisions (tables at the top of the file) and writes
`dictionary/pairs.tsv`. Pairs are linked into groups (same Nepali word or same English word); whole groups go to
train / dev / test (70/15/15). Earlier split assignments are frozen, so rebuilding never moves a pair between splits.

### 2.6 `core/cache_vectors.py`: build the vector cache

```
python -m core.cache_vectors --vec FILE.vec --out PREFIX [--max-words 200000]
```

Converts the first N lines of a word2vec text file into `PREFIX.npy` (float32) and `PREFIX.words.txt` (one word
per line, same order). The model loads `cache/ne` and `cache/en`.

```bash
.venv/bin/python -m core.cache_vectors --vec data/embeddings/nepali_embeddings_word2vec.txt --out cache/ne --max-words 200000
.venv/bin/python -m core.cache_vectors --vec data/embeddings/en_news.vec --out cache/en --max-words 200000
```

### 2.7 `core/align_ne_en.py`: the original single-file baseline

```
python -m core.align_ne_en --ne NE.vec --en EN.vec --dict PAIRS.txt [--max-words 100000] [--refine 3]
               [--refine-vocab 15000] [--k 10] [--pool 50000] [--save W.npy]
```

The first version of the project (Procrustes + refinement + CSLS, no preprocessing). Kept as the baseline
(`PROGRESS.md` R1); its helper functions are reused by `nn_core.py`.

---

## 3. Python API

The library modules live in the `core/` package. Import them from the project folder, e.g. `from core.nn_core import Model`
(experiment scripts add the project folder to `sys.path` first).

### 3.1 `nn_core.Model`: the translator

```python
from core.nn_core import Model

m = Model.load("models/current")        # trained model with its re-ranker
r = m.translate("घरमा", topn=5)          # direction chosen by script
r["resolved"], r["how"], r["direction"]  # 'घर', 'strip_case', 'ne->en'
r["results"]                             # [('house', 0.69, 5.68), ('home', 0.55, 4.34), ...]  (word, cosine, re-ranker score)
```

**Constructor**

```python
Model(ne_n=100000, en_n=200000, k=10, pool=50000, csls=True, use_filters=True, allow_phrases=False,
      good_rank=50000, ne_cache="cache/ne", en_cache="cache/en", mapping="lstsq", ridge=1.0)
```

| Argument | Meaning |
|---|---|
| `ne_n`, `en_n` | vocabulary sizes loaded from the caches |
| `k` | CSLS neighbourhood size; also used in refinement |
| `pool` | number of candidate words used to estimate the CSLS hubness terms |
| `csls` | CSLS scores (True) or plain cosine (False) |
| `use_filters`, `allow_phrases` | candidate filters (`ne_filter`, `en_filter`); phrases such as `New_York` off by default |
| `good_rank` | Nepali normalizer: a typed form ranked worse than this is treated as weak |
| `ne_cache`, `en_cache` | which embeddings to use (`cache/ft_ne`, `cache/ft_en` = fastText, experiments only) |
| `mapping` | `"lstsq"` (two least-squares maps, default) or `"procrustes"` (rotation) |
| `ridge` | ridge strength for the least-squares maps |

**Methods**

| Method | Returns |
|---|---|
| `Model.load(directory)` (class method) | a trained model with `W`, `Wf`, `Wb`, CSLS terms and the re-ranker (if `rerank.json` exists) |
| `save(directory, info=None)` | writes the model files; `info` is added to `meta.json` |
| `fit(pairs, rounds=3, refine_vocab=15000)` | learns the map from `[(ne_index, en_index), ...]`; returns the number of induced pairs in the last refinement round |
| `translate(word, topn=5)` | dict for one word, direction by script (see below) |
| `translate_ne(word, topn=5)` | Nepali → English (normalizes the input first) |
| `translate_en(word, topn=5)` | English → Nepali (case-folds the input first) |
| `ne_to_en_idx(ne_indices, topn=10)` | batch: `[[(en_index, cosine, score), ...], ...]` for Nepali vocabulary indices |
| `en_to_ne_idx(en_indices, topn=10)` | batch, other direction |
| `to_en(X)`, `to_ne(X)` | map vectors into the other space (rows rescaled to unit length) |
| `set_candidates(use_filters=True, allow_phrases=False)` | rebuilds the candidate lists (and the CSLS terms if trained) |
| `prepare()` | recomputes the CSLS hubness terms (called by `fit`) |

Result dict of `translate*`:

| Key | Value |
|---|---|
| `input` | the word as typed |
| `resolved` | the vocabulary form actually looked up, or `None` when not found |
| `how` | what was done to the input: `as_typed`, `strip_case`, `strip_plural`, `strip_case+plural`, `variant:...`, `lowercase_spelling`, `capitalized_spelling`, `acronym_as_typed`, `oov`, ... |
| `results` | list of `(word, cosine, score)`, best first; `score` is the re-ranker score (or the CSLS score with the re-ranker off) |
| `direction` | `ne->en` or `en->ne` (set by `translate`) |

Useful attributes: `ne_words`, `en_words` (vocabulary lists, most frequent first), `ne_idx`, `en_idx`
(word → index), `NE`, `EN` (normalized vectors), `W`, `Wf`, `Wb`, `reranker`, `use_rerank` (set False to switch
the re-ranker off), `cfg` (settings), `meta` (contents of `meta.json` after `load`).

Other function: `nn_core.has_devanagari(s)` → True if the string has any Devanagari character.

### 3.2 `wordforms`: merge forms of one word

```python
from core.wordforms import group, same_word, stems

group(["vaccine", "vaccination", "immunization", "vaccines"], "en")
# [['vaccine', 'vaccination', 'vaccines'], ['immunization']]
same_word("सरकार", "सरकारको", "ne")    # True
stems("vaccination", "en")              # {'vaccination', 'vaccin', 'vaccine', ...}
```

| Function | Meaning |
|---|---|
| `group(words, lang)` | folds a ranked list into groups of forms of one word; the head of each group is its best-ranked form |
| `same_word(a, b, lang)` | True if the two share a stem after removing one ending |
| `stems(w, lang)` | the word and the stems reachable by removing one ending |

`lang` is `"en"` or `"ne"`. The rule is crude on purpose and occasionally merges different words (government ~ governor).

### 3.3 `ne_normalize.NepaliNormalizer`: clean Nepali input

```python
from core.ne_normalize import NepaliNormalizer, clean
norm = NepaliNormalizer(m.ne_words)
norm.resolve("सरकारहरूको")      # ('सरकार', 'strip_case+plural', 14)
```

`NepaliNormalizer(words, good_rank=50000, min_stem=2, max_variant_edits=2, variant_ratio=20, variant_min_rank=1000)`;
`resolve(word)` → `(resolved_word or None, how, rank or None)`. `clean(word)` → NFC-normalized, trimmed string.
Constants: `CASE_MARKERS`, `PLURALS`, `VARIANT_PAIRS`.

### 3.4 `en_filter`: English candidates and input resolution

```python
from core.en_filter import EnglishResolver, candidate_mask, reject_reason
EnglishResolver(m.en_words).resolve("CHINA")    # ('China', 'capitalized_spelling')
reject_reason("New_York")                       # 'phrase'
mask, counts = candidate_mask(m.en_words)       # which words may be English answers
```

| Function / class | Meaning |
|---|---|
| `reject_reason(w, allow_phrases=False)` | why a token cannot be an English answer (`eos_token`, `hash_digit`, `digit`, `non_ascii`, `single_letter`, `punct`, `phrase`), or `None` |
| `candidate_mask(words, allow_phrases=False, cap_ratio=5)` | `(mask, {reason: count})`; also keeps one spelling per case-insensitive word (`case_duplicate`) |
| `EnglishResolver(words, cap_ratio=5).resolve(typed)` | `(token or None, how)`: typed English → the vocabulary spelling with the best vector |

### 3.5 `ne_filter`: Nepali candidates

```python
from core.ne_filter import candidate_mask, reject_reason
reject_reason("गर्")        # 'ends_virama' (truncated stem)
mask, counts = candidate_mask(m.ne_words)
```

`reject_reason(w)` → `non_devanagari`, `digit`, `danda`, `single_char`, `starts_matra`, `double_matra`,
`ends_virama` or `None`. `candidate_mask(words)` → `(mask, {reason: count})`; it also checks how many words extend a
virama-ending token and drops zero-width duplicates (`zw_duplicate`).

### 3.6 `rerank`: the re-ranker

| Name | Meaning |
|---|---|
| `Reranker.load(path)` | loads `rerank.json` |
| `Reranker.order(direction, F)` | `(order, scores)` for a candidates × features matrix; `direction` is `"ne2en"` or `"en2ne"` |
| `features(direction, row, ne_words, en_words, en_set)` | the 15 features for one query's top-20 candidates (`FEATURES` lists their names) |
| `fit_logistic(X, y, l2=1.0)` | L2-regularized logistic regression (weights, last entry is the intercept) |
| `translit_sim(ne, en)` | 0–1 sound-alike score between a Nepali and an English word (for loanwords) |

### 3.7 `evaluate`: scoring helpers

| Function | Meaning |
|---|---|
| `load_pairs(model, splits, flag=None, path="dictionary/pairs.tsv")` | `(rows, skipped)`: dictionary rows of the given splits whose words are in the vocabulary; `flag="train_ok"` or `"test_ok"` filters |
| `train_pairs(model, splits)` | `([(ne_index, en_index), ...], skipped)` for `Model.fit` |
| `eval_ne_to_en(model, pairs, normalized=False, topn=10)` | one row per Nepali query: `rank` (strict), `grank` (word forms merged), `top1`, `gold`, `source`, ... |
| `eval_en_to_ne(model, pairs, topn=10)` | the same for English queries |
| `summarize(rows, label)`, `report(model, pairs, title)` | print P@1 / P@5 / P@10 tables |
| `wilson(k, n)` | 95% Wilson interval for k hits out of n |
| `rank_of(cands, gold_test, limit=10)`, `group_rank(cands, gold, lang)` | rank of the first correct candidate / group |

### 3.8 `cache_vectors` and `align_ne_en` helpers

| Function | Meaning |
|---|---|
| `cache_vectors.load_cached(prefix, max_words=None)` | `(words, vectors)` from a cache |
| `cache_vectors.build(vec_path, out, max_words)` | writes a cache; returns `(n_words, dim, skipped_lines)` |
| `align_ne_en.load_vec(path, max_words)` | read a word2vec text file |
| `align_ne_en.normalize(X)` | unit length, mean-centre, unit length again |
| `align_ne_en.procrustes(A, B)` | orthogonal W minimizing ‖AW − B‖ (via SVD) |
| `align_ne_en.topk_mean(Q, K, k)` | mean similarity of each row of Q to its k nearest rows of K (CSLS term) |
| `align_ne_en.mutual_nn(S, T, n, k)` | pairs that are each other's CSLS nearest neighbour among the n most frequent words |
| `align_ne_en.load_dict(path, s2i, t2i)`, `align_ne_en.Retriever` | dictionary reader and CSLS search used by the baseline script |

---

## 4. Folder layout, files and data formats

```
Nepali-English-NN/
├── README.md  CLAUDE.md  PROGRESS.md      this file, project rules, full experiment log
├── translate.py                           the translator                 ┐
├── train.py  train_reranker.py            training                       │ commands, run from this folder
├── evaluate.py                            accuracy                       │
├── build_dictionary.py                    builds dictionary/pairs.tsv    ┘
├── core/                                  library (imported by the commands)
│   ├── nn_core.py                         the Model: mapping, CSLS search, re-ranking, save / load
│   ├── ne_normalize.py  ne_filter.py      Nepali input cleaning, Nepali candidate filter
│   ├── en_filter.py                       English candidate filter and input resolver
│   ├── rerank.py  wordforms.py            re-ranker, merging word forms
│   └── cache_vectors.py  align_ne_en.py   vector cache, original baseline
├── data/                                  ORIGINAL inputs, never modified
│   ├── ne_en_seed.txt                     seed dictionary, 1,053 pairs
│   └── embeddings/                        nepali_embeddings_word2vec.txt, en_news.vec, googlenews/, fasttext_ne/, fasttext_en/
├── cache/                                 fast binary copies of the embeddings (ne, en; ft_ne, ft_en = fastText)
├── dictionary/
│   ├── pairs.tsv                          the final dictionary (5,074 pairs, train / dev / test)
│   ├── test_words*.tsv / .txt             held-out test words for trying the translator
│   ├── history/                           earlier builds (pairs_v1 ... v9) and old test lists
│   └── sources/                           what pairs.tsv is built from: seed audit, verbs, pilot, review list
│       └── batches/                       expansion batches 2-10: sample, draft, review, final pairs
├── models/
│   ├── current/                           the model translate.py uses (least squares + re-ranker)
│   ├── v2_procrustes/                     rotation model, same dictionary (for comparison)
│   └── v1_1302/                           rotation model, first 1,302-pair dictionary
├── experiments/                           one script per experiment, see experiments/README.md
├── results/
│   ├── test_scores/                       held-out test runs (final_test*.log)
│   ├── crossfit/                          cross-validated candidates the re-ranker is trained on (*.pkl)
│   ├── dictionary_review/                 model checks of each dictionary batch
│   └── experiments/                       logs and data of every other experiment (named after PROGRESS.md entries)
├── scripts/                               run_retrain.sh, run_r22.sh: chained training + test runs
├── report/                                CS680 Project 2 paper and slides (.docx, .pptx, .pdf); build_report.py / build_slides.js generate them
└── web/                                   demo: server.py (local server + JSON API), frontend/ (React + Vite app; dist/ = built)
```

`dictionary/pairs.tsv` columns:

| Column | Meaning |
|---|---|
| `ne`, `en` | the pair (Nepali spelling exactly as in the embedding vocabulary) |
| `source` | `seed`, `verb`, `pilot` or `expand` |
| `tag`, `loan`, `conf`, `note` | part of speech, loanword flag (1/0), drafting confidence, review note |
| `train_ok`, `test_ok` | may be used for training / testing (1/0) |
| `split` | `train`, `dev` or `test` |
| `group` | linked word group; whole groups share a split |

`dictionary/test_words.tsv`: `nepali, expected_english, source`. `test_words_nepali.txt` / `test_words_english.txt`: one
word per line, for `--batch`.

Saved model folder: `meta.json` (settings, including `mapping`, and training info), `W.npy`, `Wf.npy`, `Wb.npy`,
`r_en.npy`, `r_ne.npy`, `rerank.json`.

---

## 5. Rebuilding everything from scratch

```bash
.venv/bin/python -m core.cache_vectors --vec data/embeddings/nepali_embeddings_word2vec.txt --out cache/ne --max-words 200000
.venv/bin/python -m core.cache_vectors --vec data/embeddings/en_news.vec --out cache/en --max-words 200000
.venv/bin/python build_dictionary.py
.venv/bin/python experiments/r21_lstsq_rerank.py      # cross-validated candidates for the re-ranker (~25 min)
.venv/bin/python train.py                             # ~85 s
.venv/bin/python train_reranker.py
.venv/bin/python evaluate.py --model model --eval test
```

`scripts/run_r22.sh` runs the training, re-ranker and test steps in one go.

---

## 6. Limits

- **Same-kind words get confused** (directions, numbers, animals, body parts, opposites): word2vec places them
  together in both languages, so no map separates them (`PROGRESS.md` R17). That is why 5 slots are shown.
- **Rare words are weaker**: about 84% of the 1,000 most common Nepali words have the answer in the top 5, against
  about 63% beyond rank 10,000.
- **No vector, no translation**: names, very rare words, Nepali function words (र, छ, को) and inflected forms the
  normalizer cannot reduce.
- **Inflected verbs**: verbs work as infinitives (खान); most inflected forms do not.
- **Dictionary quality**: pairs beyond the 1,053-pair seed were drafted and checked by the assistant; spot checks
  are listed as open items in `PROGRESS.md`.
