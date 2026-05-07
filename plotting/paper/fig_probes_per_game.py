# plotting/paper/fig_probes_per_game.py
"""Per-round probe counts — grouped bar, x-axis games, bars per model with rounds stacked."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from plotting import paper_style
from plotting.paper.metrics import probes_per_round
from plotting.paper.schema import Pool


def render(pools: list[Pool], output_dir: str | Path = "figures/paper") -> None:
    paper_style.setup_style()
    games = paper_style.GAME_ORDER
    models = [p.model for p in pools]
    fig, ax = plt.subplots(figsize=paper_style.FIGSIZE_GROUPED_BAR)
    bar_w = 0.8 / max(len(models), 1)
    base_x = np.arange(len(games))
    # Per-round shading: lighter for later rounds.
    round_alphas = {1: 1.0, 2: 0.85, 3: 0.7, 4: 0.55, 5: 0.4}
    for mi, model in enumerate(models):
        pool = pools[mi]
        offsets = base_x + (mi - (len(models) - 1) / 2) * bar_w
        color = paper_style.model_color(model)
        running = np.zeros(len(games))
        for rnd in range(1, 6):
            heights = np.array([
                (probes_per_round(pool.games[g]).get(rnd, 0.0) if g in pool.games else 0.0)
                for g in games
            ])
            ax.bar(offsets, heights, bar_w, bottom=running, color=color,
                   alpha=round_alphas.get(rnd, 0.4),
                   edgecolor="white", linewidth=0.4,
                   label=model if rnd == 1 else None)
            running = running + heights
    ax.set_xticks(base_x)
    ax.set_xticklabels(games)
    ax.set_ylabel("Mean probes per tournament")
    ax.legend(loc="upper left", bbox_to_anchor=(1.0, 1.0))
    fig.tight_layout()
    paper_style.save_fig(fig, "fig_probes_per_game", output_dir=output_dir)
