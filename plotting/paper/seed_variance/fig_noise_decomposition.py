"""Grouped-bar variance components per round: σ_sim / σ_seed / σ_target.

One panel per game. Three bars per round, side-by-side rather than stacked,
because adding σ values is not statistically meaningful (variances σ² are
additive; standard deviations are not). Bars use semantic colors:

    σ_sim    — neutral grey   (the irreducible noise floor)
    σ_seed   — OKABE_ITO[1]   (orange — the "concerning" noise layer)
    σ_target — OKABE_ITO[0]   (paper-primary blue — the signal)
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from plotting import paper_style
from plotting.paper.seed_variance.metrics import (
    across_seed_variance_at_target_round,
    across_target_std_at_round,
    within_round_sim_variance,
)
from plotting.paper.seed_variance.multi_seed_loader import MultiSeedPool


def render(pools: list[MultiSeedPool], output_dir: Path | str) -> None:
    paper_style.setup_style()
    output_dir = Path(output_dir)
    for pool in pools:
        n_games = len(pool.games)
        if n_games == 0:
            continue
        fig, axes = plt.subplots(
            1, n_games,
            figsize=(4.0 * n_games, 3.0),
            squeeze=False,
            sharey=True,
        )
        for col, (game_name, game) in enumerate(pool.games.items()):
            rounds = sorted(
                {
                    r
                    for tss in game.targets.values()
                    for sr in tss.runs
                    for r in sr.distance_history
                }
            )
            sim, seed_band, tgt = [], [], []
            for r in rounds:
                sim.append(within_round_sim_variance(game, r).mean_std)
                seed_band.append(across_seed_variance_at_target_round(game, r).mean_std)
                tgt.append(across_target_std_at_round(game, r))
            x = np.arange(len(rounds))
            width = 0.27
            ax = axes[0, col]
            ax.bar(
                x - width,
                sim,
                width,
                label=r"$\sigma_{\rm sim}$ (within seed)",
                color=paper_style.NEUTRAL_GREY,
            )
            ax.bar(
                x,
                seed_band,
                width,
                label=r"$\sigma_{\rm seed}$ (across seeds)",
                color=paper_style.OKABE_ITO[1],
            )
            ax.bar(
                x + width,
                tgt,
                width,
                label=r"$\sigma_{\rm target}$ (signal)",
                color=paper_style.OKABE_ITO[0],
            )
            ax.set_xticks(x)
            ax.set_xticklabels([str(r) for r in rounds])
            ax.set_xlabel("Round")
            if col == 0:
                ax.set_ylabel("Std of mean action distance")
            ax.set_title(game_name)
        # Single legend below the figure, three columns.
        handles, labels = axes[0, 0].get_legend_handles_labels()
        fig.legend(
            handles,
            labels,
            loc="lower center",
            ncol=3,
            bbox_to_anchor=(0.5, -0.04),
            frameon=False,
            fontsize=8,
        )
        fig.tight_layout(rect=(0, 0.06, 1, 1))
        paper_style.save_fig(fig, "noise_decomposition", output_dir=output_dir)
