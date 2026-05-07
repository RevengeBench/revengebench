#!/bin/bash
# Run the Bayesian Program Inference ablation across configured models and games.
# Usage:
#   bash scripts/release/ablations/bpi.sh [--seeds "42 100"] [--dry-run] [--resume] [--parallel N]
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
exec bash "$REPO_ROOT/run_pool.sh" \
    --config-dir configs/inverse/ablations/bayesian_program_inference \
    "$@"
