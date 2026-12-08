# Nepali <-> English word-to-word translation from word2vec embeddings

Progress, decisions, results and open items live in `PROGRESS.md`. Update it after every task.

## Goal and scope
Translate **single words** between Nepali and English by aligning an existing 300-d Nepali word2vec
model with English GoogleNews word2vec (cross-lingual embedding alignment: linear maps learned from a dictionary).

**In scope:** single-word translation in both directions (top-k candidates with scores), evaluation,
a command-line demo.
**Out of scope:** sentence translation, word reordering, grammar or inflection, NLLB / seq2seq,
retraining embeddings, transliteration of unseen names. Do not build these unasked.
Web demo: built at the user's request (2026-11-14, R24): `web/server.py` (API, serves the build) + `web/frontend/` (React 18 + Vite, JSX components; `npm run build` -> `dist/`).
Open questions (function-word table, word-by-word gloss of multi-word input) are listed in `PROGRESS.md`.

## Data (original inputs in `data/`, never modified)
- `data/embeddings/nepali_embeddings_word2vec.txt`: IEEE DataPort, "300-Dimensional Word Embeddings for Nepali Language"
  (Rabindra Lamsal, DOI 10.21227/dz6s-my90). word2vec text format, header `515851 300`, UTF-8, 1.8 GB.
  CBOW, window 10, 15 negative samples, min count 2, ~90M words of Nepali news. Most frequent words first.
- `data/embeddings/en_news.vec`: top 200,000 words of GoogleNews word2vec 300-d, converted to text (source:
  `data/embeddings/googlenews/GoogleNews-vectors-negative300.bin.gz`).
- `data/ne_en_seed.txt`: 1,053 `nepali english` pairs (1,000 unique Nepali words; 1,041 pairs are in both
  top-100k vocabularies). Space separated, no tabs. Nepali spellings match the embedding file exactly.
  Mostly nouns, numbers, names and loanwords; 51 Nepali words have more than one translation.

### Data quirks (measured, affect every design choice)
- **The Nepali corpus was suffix-stripped and stopword-removed before training.** `नेपाल` is rank 10 but
  `नेपालको` is rank 336,531; `यसको`/`यसले` do not exist; `र` and `छ` are missing. Broken stems sit near the
  top (`उन`, `कु`, `अर्`, `गरि`, `भन्`) along with punctuation tokens (‘ ’ —). So Nepali input must be
  reduced to its stem before lookup, and function words have no vectors.
- **GoogleNews English is case-sensitive and noisy.** No `a`, `of`, `to`, `and`; digits appear as `#`;
  `</s>` is token #1. In the top 100k: 23,658 phrases (`New_York`), 54,791 capitalized, 35,769 plain
  lowercase. Candidates need filtering and input needs case folding.
- On macOS use `LC_ALL=C` with `sort -u` / `uniq`, or Devanagari words get collapsed.

## Folder layout
Commands at the top (`translate.py`, `train.py`, `train_reranker.py`, `evaluate.py`, `build_dictionary.py`), run from the
project folder; library in `core/` (import as `from core.nn_core import Model`); `data/` original inputs; `cache/` binary
vectors; `dictionary/` (`pairs.tsv`, test word lists, `history/`, `sources/` incl. `sources/batches/`); `models/current/` (used),
`models/v2_procrustes/`, `models/v1_1302/`; `experiments/` (index in `experiments/README.md`); `results/` (`test_scores/`,
`crossfit/`, `dictionary_review/`, `experiments/`); `scripts/`; `report/` (course paper R25, slides R26). Full tree: `README.md` section 4. PROGRESS.md entries before
2026-11-14 R23 use the old flat paths (mapping in PROGRESS.md R23).

## Code (the working system)
```
python build_dictionary.py     # dictionary/pairs.tsv from the seed, verb and pilot files (grouped train/dev/test split)
python train.py                # trains on train+dev, saves models/current/   (about 85 s)
python train_reranker.py       # fits the re-ranker into models/current/rerank.json from cross-fitted candidates of the same mapping
                               # (lstsq: results/crossfit/r21_crossfit_lstsq.pkl, else runs experiments/r21_lstsq_rerank.py, ~25 min)
python evaluate.py --model models/current --eval test     # held-out numbers (run the test split once)
python translate.py            # interactive translator; or: translate.py घरमा school ; translate.py --batch words.txt   (prints 5 different words; forms of one word share a slot, --no-group for the raw list)
```
Pipeline (`core/nn_core.py`): Nepali input -> `ne_normalize.py` (strip case markers, fix spelling) -> vector -> linear map Wf
-> CSLS nearest English words among candidates kept by `en_filter.py`. English input -> `EnglishResolver` (case folding)
-> Wb -> Nepali candidates kept by `ne_filter.py`. W = Procrustes + 3 mutual-nearest-neighbour refinement rounds; with `mapping="lstsq"` (default, R22)
two ridge least-squares maps Wf / Wb are then fitted on the pairs plus the pairs W induces (`mapping="procrustes"` uses W / W.T).
A small re-ranker (`core/rerank.py`, logistic regression) then re-orders the top 20 candidates; it is on by default.
`core/align_ne_en.py` is the original single-file script (baseline, `python -m core.align_ne_en`); its helpers are reused.
`python -m core.cache_vectors` builds `cache/`.
Direction is chosen by script (Devanagari -> English, Latin -> Nepali). Every result carries a confidence label.
`core/wordforms.py` merges forms of one word (vaccine / vaccines / vaccination) into one slot for the display and the
"word forms merged" line of `evaluate.py`. `Model(ne_cache=..., en_cache=...)` selects the embeddings (default IEEE + GoogleNews);
fastText alternatives `cache/ft_ne`, `cache/ft_en` (from `data/embeddings/fasttext_*`) are for experiments only (R18, R19: worse).

Current results (details and caveats in `PROGRESS.md`, R22): held-out test of 752 pairs never seen in training (737 / 550 queries, 95% intervals about +/-3-4 points).
As shown (5 different words, word forms merged): right word in the 5 for 76.8% (Nepali->English) / 79.6% (English->Nepali), first 56.4% / 59.3%.
Strict scoring with the re-ranker: P@1 52.5% / 58.9%, P@5 75.7% / 79.3% (rotation model: 51.3% / 58.5%, 73.9% / 78.4%).
Rarer words are harder (expansion words 50.5% / 57.7% P@1 vs seed words 60.3% / 62.8%). Why accuracy is capped: R17. Rejected: MLP mapping (R18),
fastText Nepali / English embeddings (R18, R19: worse), RCSLS-trained map (R27: no gain once the re-ranker is on).
Open: re-ranker upgrades (PROGRESS.md O8.2).
Dictionary: 5,074 pairs (the 5k target is reached); `models/current/` is the least-squares model (`mapping: lstsq`, R22) trained on its train+dev part (4,310 pairs);
archived: `models/v2_procrustes/` (rotation, same pairs, R16) and `models/v1_1302/` (rotation, 1,302-pair dictionary). Verbs work as infinitives (translate.py खान), not as inflected forms.

Environment: `.venv` (Python 3.13, numpy, scipy, gensim). Machine: Apple M4, 24 GB RAM.

## Workflow rules
- Planning phases: write no code. Implementation phases: one objective at a time, record it in `PROGRESS.md`.
- Evaluation discipline: tune on dev only; the test split is run once at the end. Never remove test pairs because the model gets them wrong.
- Write dictionary entries from own knowledge first; use the model only to flag disagreements (otherwise the dictionary is biased toward what the model already gets right).
