# plotting/paper/plot_all.py
"""Render every paper figure from extracted JSON results.

Usage:
    uv run python -m plotting.paper.plot_all \
        --result plotting/paper/results/gpt-5.json \
        --result plotting/paper/results/deepseek-v4-flash.json \
        --output figures/paper
"""
from __future__ import annotations

import argparse
from pathlib import Path

from plotting.paper import (
    data_loader, fig_cost_breakdown, fig_failed_submissions, fig_improvement_aggregate,
    fig_improvement_per_game, fig_learning_curve, fig_probe_failures,
    fig_probes_per_game, fig_token_usage,
)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--result", type=Path, action="append", required=True,
                   help="Path to a per-model JSON in plotting/paper/results/. Repeatable.")
    p.add_argument("--output", type=Path, default=Path("figures/paper"))
    args = p.parse_args()
    pools = [data_loader.load_pool(r) for r in args.result]
    print(f"Loaded {len(pools)} pool(s):")
    for pool in pools:
        n_targets = sum(len(g.runs) for g in pool.games.values())
        print(f"  - {pool.model:25s}  {n_targets:4d} runs across {sorted(pool.games)}")
    for mod in (
        fig_learning_curve, fig_improvement_per_game, fig_improvement_aggregate,
        fig_failed_submissions, fig_probes_per_game, fig_probe_failures,
        fig_cost_breakdown, fig_token_usage,
    ):
        print(f"Rendering {mod.__name__}…")
        mod.render(pools, output_dir=args.output)


if __name__ == "__main__":
    main()
