"""Pairwise seed-vs-seed Spearman heatmap on per-target bri rankings.

Each cell holds Spearman ρ between two seeds' rankings of the 15 targets.
Diagonal is trivially 1. Off-diagonal cells show how stable the per-target
ranking is across seed runs — values near 1 mean target ordering barely
changes when you reseed.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt

from plotting import paper_style
from plotting.paper.seed_variance.metrics import target_ranking_stability
from plotting.paper.seed_variance.multi_seed_loader import MultiSeedPool


def render(pools: list[MultiSeedPool], output_dir: Path | str) -> None:
    paper_style.setup_style()
    output_dir = Path(output_dir)
    for pool in pools:
        n_games = len(pool.games)
        if n_games == 0:
            continue
        fig, axes = plt.subplots(
            1, n_games, figsize=(3.6 * n_games, 3.4), squeeze=False
        )
        last_im = None
        for col, (game_name, game) in enumerate(pool.games.items()):
            res = target_ranking_stability(game)
            ax = axes[0, col]
            ax.grid(False)
            for spine in ax.spines.values():
                spine.set_visible(False)
            im = ax.imshow(res.matrix, vmin=0.0, vmax=1.0, cmap="viridis")
            last_im = im
            n_seeds = len(res.seeds)
            seed_labels = [f"Seed {i + 1}" for i in range(n_seeds)]
            ax.set_xticks(range(n_seeds))
            ax.set_yticks(range(n_seeds))
            ax.set_xticklabels(seed_labels, rotation=45, ha="right")
            ax.set_yticklabels(seed_labels)
            for i in range(n_seeds):
                for j in range(n_seeds):
                    val = res.matrix[i, j]
                    ax.text(
                        j,
                        i,
                        f"{val:.2f}",
                        ha="center",
                        va="center",
                        color="white" if val < 0.55 else "black",
                        fontsize=8,
                    )
            ax.set_title(
                f"Cross-seed ranking agreement on {game_name}\n"
                f"(mean ρ = {res.mean_rho:.2f})"
            )
        if last_im is not None:
            cbar = fig.colorbar(
                last_im,
                ax=axes[0, -1],
                shrink=0.8,
                ticks=[0.0, 0.25, 0.5, 0.75, 1.0],
                label="Spearman ρ",
            )
            cbar.outline.set_visible(False)
        fig.tight_layout()
        paper_style.save_fig(fig, "ranking_stability", output_dir=output_dir)
