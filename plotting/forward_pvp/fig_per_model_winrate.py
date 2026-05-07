# plotting/forward_pvp/fig_per_model_winrate.py
"""Per-model sim-level win rate per round.

For each model, produce a 1×4 panel (one panel per game) showing
mean win rate per round with individual target dots and ±SEM bands.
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
    MODEL_DISPLAY, MODEL_FIG_STEM, MODEL_SEED_DIRS, GAME_LABELS,
    collect_sim_data,
)


def _plot_sim_panel(ax, game_data: dict, title: str, n_seeds: int) -> None:
    """Plot one game panel with target dots + mean line + ±SEM band."""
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
                ax.scatter(jx, vals, color=COND_COLORS[c], alpha=0.35, s=18,
                           marker=COND_MARKERS[c], edgecolors="none", zorder=3)

        means_arr = np.array(means)
        stds_arr = np.array(stds)
        ax.plot(valid_rounds, means_arr, color=COND_COLORS[c],
                marker=COND_MARKERS[c], linewidth=2, markersize=6,
                label=c.capitalize(), zorder=4)
        if n_seeds > 1:
            ax.fill_between(valid_rounds, means_arr - stds_arr, means_arr + stds_arr,
                            color=COND_COLORS[c], alpha=0.12, zorder=2)

    ax.set_title(title, fontweight="bold", pad=6)
    ax.set_xlabel("Round")
    ax.set_xticks(ROUNDS)
    ax.set_xticklabels([f"R{r}" for r in ROUNDS])
    ax.set_ylim(-5, 110)
    ax.axhline(50, color="gray", linestyle="--", linewidth=0.7, alpha=0.5)
    ax.grid(axis="y")


def render(model: str, output_dir: str | Path | None = None) -> None:
    paper_style.setup_style()

    n_seeds = len(MODEL_SEED_DIRS[model])
    data = collect_sim_data(model)
    fig_stem = MODEL_FIG_STEM[model]

    if output_dir is None:
        output_dir = Path(f"figures/{fig_stem}")
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    seed_note = f"(mean over {n_seeds} seeds)" if n_seeds > 1 else "(1 seed)"

    fig = plt.figure(figsize=(12, 3.2))
    gs = GridSpec(1, 4, figure=fig, wspace=0.25, left=0.06, right=0.97,
                  top=0.84, bottom=0.15)

    for i, game in enumerate(GAMES):
        ax = fig.add_subplot(gs[0, i])
        _plot_sim_panel(ax, data[game], GAME_LABELS[game], n_seeds)
        if i == 0:
            ax.set_ylabel("Challenger Win Rate (%)")

    handles = [
        Line2D([0], [0], color=COND_COLORS[c], marker=COND_MARKERS[c],
               linewidth=2, markersize=6, label=c.capitalize())
        for c in CONDITIONS
    ]
    fig.legend(handles=handles, loc="upper center", ncol=3,
               bbox_to_anchor=(0.5, 0.98))

    fig.text(0.005, 0.96, MODEL_DISPLAY[model], fontsize=11,
             fontweight="bold", ha="left", va="top")

    paper_style.save_fig(fig, f"{fig_stem}_sim_winrate", out)
    print(f"  Saved sim_winrate for {MODEL_DISPLAY[model]}")
