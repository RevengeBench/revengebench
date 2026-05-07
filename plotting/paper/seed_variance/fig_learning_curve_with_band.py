"""Per-game mean distance per round with nested noise bands.

Inner band = within-seed (sim) std, averaged across (target, seed). Outer
band = across-seed std at fixed (target, round), averaged across targets. If
the inner band fits inside the outer, seed reshuffling adds variance on top
of the irreducible opponent draw; if they overlap, seed reshuffling adds
~nothing.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from plotting import paper_style
from plotting.paper.seed_variance.metrics import (
    across_seed_variance_at_target_round,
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
            means: list[float] = []
            sim_band: list[float] = []
            seed_band: list[float] = []
            for r in rounds:
                vals = [
                    sr.distance_history.get(r)
                    for tss in game.targets.values()
                    for sr in tss.runs
                    if sr.distance_history.get(r) is not None
                ]
                means.append(float(np.mean(vals)) if vals else float("nan"))
                sim_band.append(within_round_sim_variance(game, r).mean_std)
                seed_band.append(
                    across_seed_variance_at_target_round(game, r).mean_std
                )
            ax = axes[0, col]
            x = np.array(rounds)
            m = np.array(means)
            sb = np.array(sim_band)
            sd = np.array(seed_band)
            ax.fill_between(
                x,
                m - sd,
                m + sd,
                alpha=0.18,
                color=paper_style.OKABE_ITO[1],
                label=r"$\pm 1\,\sigma_{\rm seed}$",
            )
            ax.fill_between(
                x,
                m - sb,
                m + sb,
                alpha=0.30,
                color=paper_style.NEUTRAL_GREY,
                label=r"$\pm 1\,\sigma_{\rm sim}$",
            )
            ax.plot(
                x, m, "o-", color=paper_style.OKABE_ITO[0], linewidth=1.5,
                markersize=5, label="mean across (target × seed)",
            )
            ax.set_xticks(x)
            ax.set_xticklabels([str(r) for r in x])
            ax.set_xlabel("Round")
            if col == 0:
                ax.set_ylabel("Mean action distance")
            ax.set_title(f"Learning curve with noise bands on {game_name}")
            if col == 0:
                ax.legend(loc="best", fontsize=8)
        fig.tight_layout()
        paper_style.save_fig(fig, "learning_curve_with_bands", output_dir=output_dir)
