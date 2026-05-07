"""Render the reset-memory ablation figures.

Loads per-model JSONs (each was extracted by plotting/reset_memory/extract.py)
and dispatches them through the standard paper-figure renderers, writing
output PDFs/PNGs under figures/reset_memory/.

Usage:
    uv run python -m plotting.reset_memory.plot_all \\
        --result plotting/reset_memory/results/gpt-5-reset.json \\
        --result plotting/reset_memory/results/gpt-5.4-mini-reset.json \\
        --result plotting/reset_memory/results/gpt-oss-120b-reset.json \\
        --result plotting/reset_memory/results/grok-4.1-fast-reset.json \\
        --output figures/reset_memory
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
    p.add_argument("--output", type=Path, default=Path("figures/reset_memory"))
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
