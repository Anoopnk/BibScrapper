#!/bin/bash

echo "🚀 Starting Bibliography Validator..."
echo "=================================================="

# Optionally activate a conda environment if CONDA_ENV is set and conda exists,
# otherwise run with whatever Python is on PATH (e.g. an activated venv).
if [[ -n "${CONDA_ENV:-}" ]] && command -v conda >/dev/null 2>&1; then
  # shellcheck disable=SC1091
  source "$(conda info --base)/etc/profile.d/conda.sh"
  conda activate "$CONDA_ENV"
fi

python run.py