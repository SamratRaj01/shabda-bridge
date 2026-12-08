#!/bin/bash
# R22: train the least-squares model, fit its re-ranker, score the test split for it and for the archived rotation model.
cd "$(dirname "$0")/.."   # run from the project folder
set -e
PY=.venv/bin/python
$PY train.py --mapping lstsq > results/experiments/r22_train.log 2>&1
$PY train_reranker.py > results/experiments/r22_reranker.log 2>&1
$PY experiments/r20_grouped_topk.py results/crossfit/r21_crossfit_lstsq.pkl > results/experiments/r22_grouped_topk_cv.log 2>&1
$PY evaluate.py --model models/current --eval test --no-rerank > results/test_scores/final_test_v3_lstsq_alignment_only.log 2>&1
$PY evaluate.py --model models/current --eval test > results/test_scores/final_test_v3_lstsq_reranked.log 2>&1
$PY evaluate.py --model models/v2_procrustes --eval test --no-rerank > results/test_scores/final_test_v3_procrustes_alignment_only.log 2>&1
$PY evaluate.py --model models/v2_procrustes --eval test > results/test_scores/final_test_v3_procrustes_reranked.log 2>&1
echo done
