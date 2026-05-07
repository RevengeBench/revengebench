# plotting/forward_pvp/fig_combined_winrate.py
"""Combined 5×4 grid: one row per model, one column per game.

Game titles only on top row, legend only once at top, model names as row labels.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.lines import Line2D

from plotting import paper_style
from plotting.forward_pvp.data_loader import (
    GAMES, CONDITIONS, ROUNDS, COND_COLORS, COND_MARKERS,
    MODEL_DISPLAY, MODEL_SEED_DIRS, GAME_LABELS,
    collect_sim_data,
)

MODELS_ORDERED = ["gpt-5", "gpt-5-mini", "gpt-oss-120b", "deepseek-v3.2", "grok-4.1-fast"]


def _plot_cell(ax, game_data: dict, n_seeds: int) -> None:
    jitter_offsets = {"blind": -0.12, "recovered": 0.0, "oracle": 0.12}

    for c in CONDITIONS:
        targets = game_data[c]
        if not targets:
            continue
        means, stds, valid_rounds = [], [], []
        for r in ROUNDS:
            vals = [t["rounds"][r] for t in targets if r in t["rounds"]]
            if vals:
                means.append(np.mean(vals))
                stds.append(
                    np.std(vals, ddof=1) / np.sqrt(len(vals)) if len(vals) > 1 else 0
                )
                valid_rounds.append(r)
                jx = [r + jitter_offsets[c]] * len(vals)
                ax.scatter(jx, vals, color=COND_COLORS[c], alpha=0.35, s=12,
                           marker=COND_MARKERS[c], edgecolors="none", zorder=3)

        means_arr = np.array(means)
        stds_arr = np.array(stds)
        ax.plot(valid_rounds, means_arr, color=COND_COLORS[c],
                marker=COND_MARKERS[c], linewidth=1.5, markersize=4, zorder=4)
        if n_seeds > 1:
            ax.fill_between(valid_rounds, means_arr - stds_arr, means_arr + stds_arr,
                            color=COND_COLORS[c], alpha=0.12, zorder=2)

    ax.set_xticks(ROUNDS)
    ax.set_xticklabels([f"R{r}" for r in ROUNDS])
    ax.set_ylim(-5, 110)
    ax.axhline(50, color="gray", linestyle="--", linewidth=0.7, alpha=0.5)
    ax.grid(axis="y")


def render(output_dir: str | Path = "figures/opponent_intel_pvp_combined") -> None:
    paper_style.setup_style()
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    n_rows = len(MODELS_ORDERED)
    n_cols = len(GAMES)

    fig = plt.figure(figsize=(12, 13))
    gs = GridSpec(n_rows, n_cols, figure=fig,
                  wspace=0.22, hspace=0.25,
                  left=0.12, right=0.97, top=0.93, bottom=0.05)

    axes = {}
    for row, model in enumerate(MODELS_ORDERED):
        n_seeds = len(MODEL_SEED_DIRS[model])
        data = collect_sim_data(model)

        for col, game in enumerate(GAMES):
            ax = fig.add_subplot(gs[row, col])
            axes[(row, col)] = ax
            _plot_cell(ax, data[game], n_seeds)

            # Game titles only on top row
            if row == 0:
                ax.set_title(GAME_LABELS[game], fontweight="bold", fontsize=11)

            # "Win Rate (%)" y-label on leftmost column
            if col == 0:
                ax.set_ylabel("Win Rate (%)")

            # "Round" x-label on bottom row
            if row == n_rows - 1:
                ax.set_xlabel("Round")

    # Model names as row labels on the far left, with background highlight
    for row, model in enumerate(MODELS_ORDERED):
        ax = axes[(row, 0)]
        display = MODEL_DISPLAY[model]
        color = paper_style.model_color(display)
        fig.text(0.01, (ax.get_position().y0 + ax.get_position().y1) / 2,
                 display, fontsize=10, fontweight="bold",
                 ha="left", va="center", rotation=90,
                 bbox=dict(boxstyle="round,pad=0.3", facecolor=color,
                           alpha=0.25, edgecolor=color, linewidth=1.0))

    # Single legend at top
    handles = [
        Line2D([0], [0], color=COND_COLORS[c], marker=COND_MARKERS[c],
               linewidth=2, markersize=6, label=c.capitalize())
        for c in CONDITIONS
    ]
    fig.legend(handles=handles, loc="upper center", ncol=3,
               bbox_to_anchor=(0.5, 0.98), fontsize=10)

    paper_style.save_fig(fig, "pvp_combined_sim_winrate", out)
    print("  Saved combined sim winrate grid")


if __name__ == "__main__":
    render()
