# plotting/paper/fig_learning_curve.py
"""Mean action distance per round, faceted by game."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from plotting import paper_style
from plotting.paper.metrics import mean_curve_per_round
from plotting.paper.schema import Pool


def render(pools: list[Pool], output_dir: str | Path = "figures/paper") -> None:
    paper_style.setup_style()
    games = paper_style.GAME_ORDER
    fig, axes = plt.subplots(1, len(games), figsize=paper_style.FIGSIZE_LEARNING_CURVE,
                             sharey=True)
    for ax, game in zip(axes, games):
        for pool in pools:
            gp = pool.games.get(game)
            if gp is None:
                continue
            means, sems = mean_curve_per_round(gp)
            if not means:
                continue
            xs = sorted(means)
            ys = np.asarray([means[r] for r in xs])
            es = np.asarray([sems[r] for r in xs])
            color = paper_style.model_color(pool.model)
            ax.plot(xs, ys, "-o", color=color, lw=1.2, ms=3, label=pool.model)
            ax.fill_between(xs, ys - es, ys + es, color=color, alpha=0.18, linewidth=0)
        ax.set_title(game, fontsize=paper_style.FONT_SIZE)
        ax.set_xlabel("Round")
        ax.set_xticks(range(0, 6))
    axes[0].set_ylabel("Mean action distance")
    axes[0].set_ylim(0, 1)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.02),
               ncol=max(1, len(handles)), frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    paper_style.save_fig(fig, "fig_learning_curve", output_dir=output_dir)
