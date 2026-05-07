# plotting/paper/fig_improvement_aggregate.py
"""Aggregated improvement-over-basis: one bar per model, averaged across games (aggregate over all games).

Bar height = mean of pct_improvement_over_basis across the five games.
Per-game stds are not drawn — averaging across heterogeneous game
distributions made the bars misleading. Future revisions may add bootstrap
CIs from the per-target distance data.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from plotting import paper_style
from plotting.paper.metrics import pct_improvement_over_basis
from plotting.paper.schema import Pool


def render(pools: list[Pool], output_dir: str | Path = "figures/paper") -> None:
    paper_style.setup_style()
    games = paper_style.GAME_ORDER

    rows = []
    for pool in pools:
        per_game = []
        for game in games:
            gp = pool.games.get(game)
            if gp is None:
                continue
            v, _ = pct_improvement_over_basis(gp)
            if np.isfinite(v):
                per_game.append(v)
        if per_game:
            rows.append((pool.model, float(np.mean(per_game)), len(per_game)))

    rows.sort(key=lambda r: -r[1])  # best → worst

    fig, ax = plt.subplots(figsize=paper_style.FIGSIZE_GROUPED_BAR)
    xs = np.arange(len(rows))
    means = [r[1] for r in rows]
    colors = [paper_style.model_color(r[0]) for r in rows]

    ax.bar(xs, means, 0.7, color=colors, edgecolor="white", linewidth=0.4)

    for x, m in zip(xs, means):
        ax.text(x, m + 1.5, f"{m:.1f}", ha="center", va="bottom", fontsize=7)

    ax.set_xticks(xs)
    ax.set_xticklabels([r[0] for r in rows], rotation=20, ha="right")
    ax.set_ylabel("Improvement over basis (%)")
    ax.set_ylim(0, 105)
    fig.tight_layout()

    paper_style.save_fig(fig, "fig_improvement_aggregate", output_dir=output_dir)
