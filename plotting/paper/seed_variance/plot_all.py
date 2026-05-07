# plotting/paper/seed_variance/plot_all.py
"""Render the seed-variance figure suite + LaTeX summary tables.

When passed multiple --result arguments, also renders the cross-model
benchmark-validity figures and the cross-model summary table.

Single model (within-model figures only):
    uv run python -m plotting.paper.seed_variance.plot_all \\
        --result plotting/paper/results/gemma-4-31b-seeded.json \\
        --output figures/paper/seed_variance

Multiple models (within-model + cross-model):
    uv run python -m plotting.paper.seed_variance.plot_all \\
        --result plotting/paper/results/gemma-4-31b-seeded.json \\
        --result plotting/paper/results/deepseek-v4-flash.json \\
        --result plotting/paper/results/deepseek-v4-pro.json \\
        --result plotting/paper/results/gemma-4-26b-a4b.json \\
        --result plotting/paper/results/kimi-k2-6.json \\
        --result plotting/paper/results/qwen3-6-35b-a3b.json \\
        --output figures/paper/seed_variance
"""
from __future__ import annotations

import argparse
from pathlib import Path

from plotting.paper.seed_variance import (
    fig_cross_model_ranking,
    fig_learning_curve_with_band,
    fig_noise_decomposition,
    fig_per_target_seed_spread,
    fig_ranking_stability,
    fig_sigma_sim_per_model,
    fig_target_difficulty_agreement,
    table_summary,
)
from plotting.paper.seed_variance.multi_seed_loader import load_multi_seed


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--result", type=Path, action="append", required=True,
                   help="Path to a per-model seeded JSON (repeatable).")
    p.add_argument("--output", type=Path, default=Path("figures/paper/seed_variance"))
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    pools = load_multi_seed(args.result)

    # Within-model figures: only render for pools that actually have multiple
    # seeds per target. Single-seed pools come through with one SeedRun per
    # target — the figures would render trivially (σ_seed=0, no variance band)
    # AND their fixed-name PNG/PDF outputs would clobber the meaningful figures
    # from a multi-seed pool earlier in the list. Skip them outright.
    def _has_multi_seed(pool) -> bool:
        return any(
            len(tss.runs) >= 2
            for game in pool.games.values()
            for tss in game.targets.values()
        )

    for pool in pools:
        if not pool.games:
            print(f"[plot_all] no within-model data in {pool.model}; skipping")
            continue
        if not _has_multi_seed(pool):
            print(f"[plot_all] {pool.model} has only single-seed targets; "
                  "skipping within-model figures")
            continue
        print(f"[plot_all] rendering within-model figures for {pool.model}")
        for mod in (
            fig_per_target_seed_spread, fig_noise_decomposition,
            fig_ranking_stability, fig_learning_curve_with_band,
        ):
            mod.render([pool], output_dir=args.output)
        # Per-model summary table — filename includes model so multi-pool
        # runs don't clobber each other.
        slug = pool.model_slug or pool.model.replace(" ", "_")
        table_summary.render_table(
            pool, output_path=args.output / f"summary_table_{slug}.tex",
        )

    # Cross-model figures and table — only meaningful with ≥2 pools.
    if len(pools) >= 2:
        print(f"[plot_all] rendering cross-model figures across {len(pools)} pools")
        for mod in (
            fig_cross_model_ranking, fig_target_difficulty_agreement,
            fig_sigma_sim_per_model,
        ):
            mod.render(pools, output_dir=args.output)
        table_summary.render_cross_model_table(
            pools, output_path=args.output / "cross_model_summary.tex",
        )


if __name__ == "__main__":
    main()
