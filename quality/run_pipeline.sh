#!/usr/bin/env bash
# Mini pipeline: load raw data, build with dbt, then check quality. Stops at the first failure.
set -e
cd "$(dirname "$0")/.."

echo "== 1. dbt seed (load the raw data) =="
(cd pfe_radar && dbt seed)

echo "== 2. dbt build (models and tests) =="
(cd pfe_radar && dbt build --exclude "resource_type:seed")

echo "== 3. Great Expectations checkpoint =="
python quality/run_checkpoint.py

echo "== Pipeline finished successfully =="
