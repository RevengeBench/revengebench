#!/bin/bash
# Run the natural-language observation ablation across configured models and games.
# Usage:
#   bash scripts/release/ablations/nl_observation.sh [--seeds "42 100"] [--dry-run] [--resume] [--parallel N]
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
exec bash "$REPO_ROOT/run_pool.sh" \
    --config-dir configs/inverse/ablations/nl_observation \
    "$@"
