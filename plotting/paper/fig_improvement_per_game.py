# plotting/paper/fig_improvement_per_game.py
"""Improvement over basis (%) — small-multiples grid, one panel per game.

3×2 grid: 5 game panels (BattleSnake, Halite, HuskyBench, Robocode, RobotRumble)
plus a shared legend in the 6th cell. Within each panel, one bar per model.
Per-bar SEMs are computed (see metrics.pct_improvement_over_basis) but not
drawn — averaging across heterogeneous targets made the error bars misleading.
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
    models = [p.model for p in pools]
    colors = [paper_style.model_color(m) for m in models]

    # values[gi, mi] = mean pct improvement for that (game, model) pair; nan if missing.
    values = np.full((len(games), len(models)), np.nan)
    for mi, pool in enumerate(pools):
        for gi, game in enumerate(games):
            gp = pool.games.get(game)
            if gp is not None:
                v, _ = pct_improvement_over_basis(gp)
                values[gi, mi] = v

    fig, axes = plt.subplots(2, 3, figsize=paper_style.FIGSIZE_FACET_GRID,
                             sharey=True)
    axes_flat = axes.flatten()

    xs = np.arange(len(models))
    legend_handles = []
    for gi, game in enumerate(games):
        ax = axes_flat[gi]
        ys = values[gi]
        mask = ~np.isnan(ys)
        ax.bar(xs[mask], ys[mask], 0.7,
               color=[colors[i] for i, m in enumerate(mask) if m],
               edgecolor="white", linewidth=0.4)
        ax.set_title(game, fontsize=paper_style.FONT_SIZE)
        ax.set_xticks([])  # model identity is in the shared legend
        ax.set_ylim(0, 105)
        if gi == 0:
            # Build legend handles from the first panel; all models appear in the
            # legend regardless of which games have data for them.
            for mi, m in enumerate(models):
                legend_handles.append(
                    plt.Rectangle((0, 0), 1, 1, color=colors[mi], label=m)
                )

    # Place ylabel only on the leftmost column (axes_flat[0] and [3]).
    for ax in axes_flat[:len(games)]:
        if ax is axes_flat[0] or ax is axes_flat[3]:
            ax.set_ylabel("Improvement over basis (%)")

    # 6th cell (bottom-right, axes_flat[5]) becomes the legend cell.
    legend_ax = axes_flat[5]
    legend_ax.set_axis_off()
    legend_ax.legend(handles=legend_handles, loc="center", frameon=False,
                     fontsize=paper_style.FONT_SIZE, title="Model",
                     title_fontsize=paper_style.FONT_SIZE)

    fig.tight_layout()
    paper_style.save_fig(fig, "fig_improvement_per_game", output_dir=output_dir)
