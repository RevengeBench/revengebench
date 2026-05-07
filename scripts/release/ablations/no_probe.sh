#!/bin/bash
# Run the "no probe" ablation across configured models and games.
# Targets: 5 games x 5 models x 15 ELO-ranked targets per game.
# Usage:
#   bash scripts/release/ablations/no_probe.sh [--seeds "42 100"] [--dry-run] [--resume] [--parallel N]
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
exec bash "$REPO_ROOT/run_pool.sh" \
    --config-dir configs/inverse/ablations/no_probe \
    "$@"
