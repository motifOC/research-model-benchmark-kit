#!/usr/bin/env bash
set -euo pipefail

MODEL="${MODEL:-your-model-id}"
ENDPOINT="${ENDPOINT:-http://127.0.0.1:8080/v1}"
ENGINE="${ENGINE:-local-server}"
RUN_DIR="${RUN_DIR:-runs/demo}"

python3 benchmark/run_smoke.py \
  --run-dir "$RUN_DIR" \
  --model "$MODEL" \
  --endpoint "$ENDPOINT" \
  --engine "$ENGINE"

python3 benchmark/run_tool_tests.py \
  --run-dir "$RUN_DIR" \
  --model "$MODEL" \
  --endpoint "$ENDPOINT" \
  --engine "$ENGINE"

python3 benchmark/run_bounded_suite.py \
  --run-dir "$RUN_DIR" \
  --model "$MODEL" \
  --endpoint "$ENDPOINT" \
  task_packs/toy_biology_assay/manifests/toy_assay_contrast_v1.json \
  task_packs/toy_biology_assay/manifests/project_term_calibration_v1.json

