#!/usr/bin/env bash
# Mini pipeline: build with dbt, then check quality. Stops at the first failure.
set -e
cd "$(dirname "$0")/.."

echo "== 1. dbt build =="
(cd pfe_radar && dbt build)

echo "== 2. Great Expectations checkpoint =="
python quality/run_checkpoint.py

echo "== Pipeline finished successfully =="
