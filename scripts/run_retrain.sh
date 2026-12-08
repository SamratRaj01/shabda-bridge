#!/bin/bash
# R16: retrain, refit the re-ranker and score the test split. Kept as a record, do not rerun: train.py now defaults to
# least squares (R22), so it would replace models/current and overwrite the rotation model's v2 test scores.
cd "$(dirname "$0")/.."   # run from the project folder
set -e
.venv/bin/python train.py > results/experiments/retrain_train.log 2>&1
.venv/bin/python train_reranker.py > results/experiments/retrain_reranker.log 2>&1
.venv/bin/python evaluate.py --model models/current --eval test --no-rerank > results/test_scores/final_test_v2_alignment_only.log 2>&1
.venv/bin/python evaluate.py --model models/current --eval test > results/test_scores/final_test_v2_reranked.log 2>&1
echo done > results/experiments/retrain_done.flag
