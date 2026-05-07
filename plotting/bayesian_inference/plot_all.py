"""Render the Bayesian Program Inference ablation figures.

Loads per-model JSONs (each extracted by plotting/bayesian_inference/extract.py)
and dispatches them through the standard paper-figure renderers, writing
output PDFs/PNGs under figures/bayesian_inference/.

Usage:
    uv run python -m plotting.bayesian_inference.plot_all \\
        --result plotting/bayesian_inference/results/gpt-5.4-mini-bpi.json \\
        --result plotting/bayesian_inference/results/gpt-5-bpi.json \\
        --output figures/bayesian_inference
"""
from __future__ import annotations

import argparse
from pathlib import Path

from plotting.paper import (
    data_loader,
    fig_cost_breakdown,
    fig_failed_submissions,
    fig_improvement_aggregate,
    fig_improvement_per_game,
    fig_learning_curve,
    fig_probe_failures,
    fig_probes_per_game,
    fig_token_usage,
)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--result", action="append", required=True, type=Path,
                   help="Per-model JSON; repeatable. Order is preserved in figures.")
    p.add_argument("--output", type=Path, default=Path("figures/bayesian_inference"))
    args = p.parse_args(argv)

    pools = [data_loader.load_pool(r) for r in args.result]
    print(f"Loaded {len(pools)} pool(s):")
    for pool in pools:
        n_targets = sum(len(g.runs) for g in pool.games.values())
        print(f"  - {pool.model:25s}  {n_targets:4d} runs across {sorted(pool.games)}")
    args.output.mkdir(parents=True, exist_ok=True)
    for mod in (
        fig_learning_curve,
        fig_improvement_per_game,
        fig_improvement_aggregate,
        fig_failed_submissions,
        fig_probes_per_game,
        fig_probe_failures,
        fig_cost_breakdown,
        fig_token_usage,
    ):
        print(f"Rendering {mod.__name__}…")
        mod.render(pools, output_dir=args.output)


if __name__ == "__main__":
    main()
