# plotting/compaction/fig_distance_over_rounds.py
"""Distance over rounds: 1×2 panel showing compaction doesn't hurt performance."""
from __future__ import annotations

import statistics
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

from plotting import paper_style
from plotting.compaction.data_loader import (
    GAMES, CONDS, COND_LABELS, COND_COLORS, COND_MARKERS, GAME_LABELS, load_all,
)


def _mean_std(vals):
    if not vals:
        return np.nan, 0.0
    m = statistics.mean(vals)
    s = statistics.stdev(vals) if len(vals) > 1 else 0.0
    return m, s


def render(rows: list[dict] | None = None,
           output_dir: str | Path = "figures/history_compaction") -> None:
    paper_style.setup_style()
    if rows is None:
        rows = load_all()

    rounds = list(range(0, 6))
    fig, axes = plt.subplots(1, 2, figsize=(14, 4.5), sharey=True)

    for col, game in enumerate(GAMES):
        ax = axes[col]
        for cond in CONDS:
            color = COND_COLORS[cond]
            label = COND_LABELS[cond]
            marker = COND_MARKERS[cond]

            means, stds = [], []
            for r in rounds:
                vals = [e["dists"][r] for e in rows
                        if e["game"] == game and e["cond"] == cond and r in e["dists"]]
                m, s = _mean_std(vals)
                means.append(m)
                stds.append(s)

            means_arr = np.array(means, dtype=float)
            stds_arr = np.array(stds, dtype=float)

            ax.plot(rounds, means_arr, color=color, label=label, linewidth=2.2,
                    marker=marker, markersize=6, markeredgecolor="white",
                    markeredgewidth=1.2, alpha=0.95, zorder=3)
            ax.fill_between(rounds, means_arr - stds_arr, means_arr + stds_arr,
                            color=color, alpha=0.12)

        ax.set_title(GAME_LABELS[game], fontweight="bold", pad=10)
        ax.set_xlabel("Round")
        ax.set_xticks(rounds)
        ax.set_xticklabels([f"R{r}" for r in rounds])
        ax.set_ylim(0, 1.0)

        if col == 0:
            ax.set_ylabel("Distance to target strategy")
            ax.legend(loc="upper right", handlelength=2.5)

    fig.tight_layout()
    paper_style.save_fig(fig, "compaction_distance_over_rounds", output_dir)
