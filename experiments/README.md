# Experiments

One script per experiment. The prefix is the objective or result it belongs to: `oXY_` = objective OX.Y in
`PROGRESS.md`, `rNN_` = result entry RNN. Each finding, with its numbers, is written up in `PROGRESS.md` under the entry listed.
Run every script from the **project folder**, e.g. `.venv/bin/python experiments/r20_grouped_topk.py`. Outputs go to
`results/` (logs in `results/experiments/`, candidate files in `results/crossfit/`). None of them uses the test split
unless the entry says so.

Older scripts were written for the setup of their time (smaller dictionary, flat folder layout; paths have since been updated).
They document how a finding was reached; rerunning them can give different numbers today because the dictionary has grown.

| Script | PROGRESS.md | What it does |
|---|---|---|
| `o21_suffix_probe.py`, `o21_suffix_probe2.py` | R3 | which Nepali suffixes were stripped from the corpus (stem vs suffixed form ranks) |
| `o22_eval.py`, `o22_eval2.py` | R4 | tunes the Nepali input normalizer (case-marker peeling, spelling variants) |
| `o23_junk_census.py`, `o23_filter_eval.py` | R5 | census of junk Nepali tokens; effect of the Nepali candidate filter |
| `o24_census.py`, `o24_filter_eval.py`, `o24_output_quality.py` | R6 | English vocabulary census (case, phrases, `#`); effect of the English candidate filter |
| `o25_resolver_eval.py` | R7 | English input resolver (case folding, acronyms) under different typing styles |
| `o31_audit.py` | R8 | audit of the 1,053-pair seed dictionary -> `dictionary/sources/seed_audit.tsv` |
| `o32_verbs_data.py`, `o32_verbs_eval.py` | R9 | hand-written verb forms; which forms help training |
| `o32_pilot_eval.py`, `o32_pilot_finalize.py` | R10 | dictionary expansion pilot: neighbour review and corrections |
| `o33_draw_batch.py` | R13-R15 | draws a batch of unused Nepali words for the dictionary expansion |
| `o33_batch_eval.py` | R13-R15 | scores a drafted batch and prints neighbours for review |
| `o33_batch_finalize.py` (`o33_batch2_/3_finalize.py`) | R13-R15 | applies a batch review -> `dictionary/sources/batches/batchN_pairs.tsv` |
| `o4_dev.py` | R11 | settings tuned on the dev split (CSLS, filters, refinement, vocabulary size) |
| `o5_errors.py` | R11 | error analysis of a saved model |
| `o6_confidence.py` | R11 | accuracy by top-1 similarity (first confidence labels) |
| `o7_crossfit.py` | R12, R16 | 5-fold cross-fitted top-20 candidates (rotation) -> `results/crossfit/o7_crossfit.pkl` |
| `o7_rerank.py` | R12 | the re-ranker, tested with the same folds |
| `o7_mapping.py` | R12, R18 | rotation vs least squares vs MLP, plus a learning curve |
| `r17_diagnosis.py` | R17 | where the misses come from (rank buckets, frequency bands, word-form variants) |
| `r17_rotation_ceiling.py` | R17 | best case of a rotation / linear map fitted on the pairs it is scored on |
| `r18_embedding_compare.py` | R18 | IEEE vs fastText Nepali embeddings with GoogleNews English |
| `r19_embedding_grid.py` | R19 | 2 x 2 grid: Nepali {IEEE, fastText} x English {GoogleNews, fastText} |
| `r20_grouped_topk.py` | R20, R22 | top-5 with word forms merged; accuracy by confidence label (argument: candidate file) |
| `r21_lstsq_rerank.py` | R21 | least-squares maps + re-ranker -> `results/crossfit/r21_crossfit_lstsq.pkl` (the current model's re-ranker data) |
| `r22_calibrate.py` | R22 | confidence cut-offs for the least-squares model |
| `r27_rcsls.py` | R27 | rotation vs least squares vs RCSLS (unconstrained and rotation-only) maps, each with CSLS search and its own re-ranker -> `results/crossfit/r27_crossfit_rcsls.pkl` |
