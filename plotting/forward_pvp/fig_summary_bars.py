# plotting/forward_pvp/fig_summary_bars.py
"""Two summary plots:

1) Models × Games: for each (model, game), horizontal bars = mean win rate
   across rounds 1-5, dim points = per-round values.  Three conditions.
2) Models × Rounds: for each (model, round), horizontal bars = mean win rate
   across games, dim points = per-game values.  Three conditions.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from plotting import paper_style
from plotting.forward_pvp.data_loader import (
    GAMES, MODELS, CONDITIONS, ROUNDS, MODEL_DISPLAY,
    GAME_LABELS, COND_COLORS, MODEL_MARKERS, collect_all,
)

paper_style.setup_style()

OUT_DIR = Path("figures/opponent_intel_pvp_summary")
OUT_DIR.mkdir(parents=True, exist_ok=True)

COND_LABEL = {"blind": "Blind", "recovered": "Recovered", "oracle": "Oracle"}
MODEL_ORDER = list(MODELS.keys())  # top-to-bottom in figure
GAME_ORDER = GAMES
ROUND_ORDER = list(range(1, 6))  # skip round 0

TICK_WIDTH = 0.22  # width per condition within a sub-column
GROUP_GAP = 0.35   # extra gap between models


def _collect_table(data):
    """Build two dicts:
    by_game[model][game][cond]  = {mean_over_rounds, per_round_vals}
    by_round[model][round][cond] = {mean_over_games, per_game_vals}
    """
    by_game = {}
    by_round = {}
    for m in MODEL_ORDER:
        by_game[m] = {}
        by_round[m] = {}
        for g in GAME_ORDER:
            by_game[m][g] = {}
            for c in CONDITIONS:
                round_vals = []
                for r in ROUND_ORDER:
                    tvals = [data[m][g][th][c][r]
                             for th in data[m][g]
                             if r in data[m][g][th].get(c, {})]
                    if tvals:
                        round_vals.append(np.mean(tvals))
                by_game[m][g][c] = {
                    "mean": np.mean(round_vals) if round_vals else np.nan,
                    "pts": round_vals,
                }
        for r in ROUND_ORDER:
            by_round[m][r] = {}
            for c in CONDITIONS:
                game_vals = []
                for g in GAME_ORDER:
                    tvals = [data[m][g][th][c][r]
                             for th in data[m][g]
                             if r in data[m][g][th].get(c, {})]
                    if tvals:
                        game_vals.append(np.mean(tvals))
                by_round[m][r][c] = {
                    "mean": np.mean(game_vals) if game_vals else np.nan,
                    "pts": game_vals,
                }
    return by_game, by_round


def _plot_vertical(ax, x_positions, col_labels, cond_data, ylabel):
    """Generic vertical line + scatter plot.

    cond_data: list of (x_pos, {cond: {mean, pts}}) in plotting order.
    x-axis = categories, y-axis = win rate.
    """
    offsets = {c: (i - 1) * TICK_WIDTH for i, c in enumerate(CONDITIONS)}

    for x_base, cd in cond_data:
        for c in CONDITIONS:
            x = x_base + offsets[c]
            mean_val = cd[c]["mean"]
            pts = cd[c]["pts"]
            color = COND_COLORS[c]

            # small vertical line for mean
            ax.plot([x - TICK_WIDTH * 0.4, x + TICK_WIDTH * 0.4],
                    [mean_val, mean_val],
                    color=color, linewidth=2.0, solid_capstyle="round",
                    zorder=4)
            # dim scatter points
            if pts:
                jitter = np.linspace(-TICK_WIDTH * 0.25, TICK_WIDTH * 0.25,
                                     len(pts))
                ax.scatter([x + j for j in jitter], pts, s=14, color=color,
                           alpha=0.35, edgecolors="none", zorder=3)

    ax.set_xticks(x_positions)
    ax.set_xticklabels(col_labels, rotation=45, ha="right")
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, None)


def plot_models_x_games(by_game):
    """Plot 1: x-axis = models (grouped by game sub-columns), y-axis = win rate."""
    n_games = len(GAME_ORDER)
    n_models = len(MODEL_ORDER)

    fig, ax = plt.subplots(figsize=(0.7 + n_models * n_games * 0.36, 4.0))

    x_positions = []
    col_labels = []
    cond_data = []
    x = 0
    model_label_xs = []

    for mi, m in enumerate(MODEL_ORDER):
        mname = MODEL_DISPLAY[m]
        model_center_x = x + (n_games - 1) * (TICK_WIDTH * 3 + 0.05) / 2
        model_label_xs.append((model_center_x, mname))

        for gi, g in enumerate(GAME_ORDER):
            x_positions.append(x)
            col_labels.append(GAME_LABELS[g])
            cond_data.append((x, by_game[m][g]))
            x += TICK_WIDTH * 3 + 0.05

        if mi < n_models - 1:
            sep_x = x + GROUP_GAP / 2 - 0.1
            ax.axvline(sep_x, color="#cccccc", linewidth=0.5, zorder=0)
            x += GROUP_GAP

    _plot_vertical(ax, x_positions, col_labels, cond_data,
                   ylabel="Win Rate (%)")

    # Add model name annotations at top with highlighted background
    for cx, mname in model_label_xs:
        mc = paper_style.model_color(mname)
        ax.annotate(mname, xy=(cx, 1.02), xycoords=("data", "axes fraction"),
                    fontsize=9, fontweight="bold", va="bottom", ha="center",
                    color="black",
                    bbox=dict(boxstyle="round,pad=0.3", facecolor=mc,
                              alpha=0.25, edgecolor=mc, linewidth=1.0))

    # Legend
    handles = [Line2D([0], [0], color=COND_COLORS[c], linewidth=2.5)
               for c in CONDITIONS]
    labels = [COND_LABEL[c] for c in CONDITIONS]
    ax.legend(handles, labels, loc="upper right", fontsize=8)

    fig.subplots_adjust(top=0.87)
    paper_style.save_fig(fig, "summary_models_x_games", OUT_DIR)
    print(f"Saved → {OUT_DIR}/summary_models_x_games.{{pdf,png}}")


def plot_models_x_rounds(by_round):
    """Plot 2: x-axis = models (grouped by round sub-columns), y-axis = win rate."""
    n_rounds = len(ROUND_ORDER)
    n_models = len(MODEL_ORDER)

    fig, ax = plt.subplots(figsize=(0.7 + n_models * n_rounds * 0.36, 4.0))

    x_positions = []
    col_labels = []
    cond_data = []
    x = 0
    model_label_xs = []

    for mi, m in enumerate(MODEL_ORDER):
        mname = MODEL_DISPLAY[m]
        model_center_x = x + (n_rounds - 1) * (TICK_WIDTH * 3 + 0.05) / 2
        model_label_xs.append((model_center_x, mname))

        for ri, r in enumerate(ROUND_ORDER):
            x_positions.append(x)
            col_labels.append(f"R{r}")
            cond_data.append((x, by_round[m][r]))
            x += TICK_WIDTH * 3 + 0.05

        if mi < n_models - 1:
            sep_x = x + GROUP_GAP / 2 - 0.1
            ax.axvline(sep_x, color="#cccccc", linewidth=0.5, zorder=0)
            x += GROUP_GAP

    _plot_vertical(ax, x_positions, col_labels, cond_data,
                   ylabel="Win Rate (%)")

    for cx, mname in model_label_xs:
        mc = paper_style.model_color(mname)
        ax.annotate(mname, xy=(cx, 1.02), xycoords=("data", "axes fraction"),
                    fontsize=9, fontweight="bold", va="bottom", ha="center",
                    color="black",
                    bbox=dict(boxstyle="round,pad=0.3", facecolor=mc,
                              alpha=0.25, edgecolor=mc, linewidth=1.0))

    handles = [Line2D([0], [0], color=COND_COLORS[c], linewidth=2.5)
               for c in CONDITIONS]
    labels = [COND_LABEL[c] for c in CONDITIONS]
    ax.legend(handles, labels, loc="upper right", fontsize=8)

    fig.subplots_adjust(top=0.87)
    paper_style.save_fig(fig, "summary_models_x_rounds", OUT_DIR)
    print(f"Saved → {OUT_DIR}/summary_models_x_rounds.{{pdf,png}}")


def plot_models_avg(by_game):
    """Plot 3: x-axis = models, y-axis = win rate averaged over rounds 1-5.
    Scatter points = per-game values (each game averaged over rounds & targets).
    """
    n_models = len(MODEL_ORDER)

    fig, ax = plt.subplots(figsize=(5.5, 3.2))

    x_positions = []
    cond_data = []

    for mi, m in enumerate(MODEL_ORDER):
        x = mi * 1.3
        x_positions.append(x)

        cd = {}
        for c in CONDITIONS:
            # per-game means (each averaged over rounds & targets)
            game_vals = []
            game_keys = []
            for g in GAME_ORDER:
                round_vals = []
                for r in ROUND_ORDER:
                    tvals = [by_game[m][g][c]["mean"]]
                    if not np.isnan(by_game[m][g][c]["mean"]):
                        pass
                # use by_game which already has mean over rounds per game
                val = by_game[m][g][c]["mean"]
                if not np.isnan(val):
                    game_vals.append(val)
                    game_keys.append(g)
            cd[c] = {
                "mean": np.mean(game_vals) if game_vals else np.nan,
                "pts": game_vals,
                "games": game_keys,
            }
        cond_data.append((x, cd))

    col_labels = [MODEL_DISPLAY[m] for m in MODEL_ORDER]

    GAME_MARKER = {
        "battlesnake": "o",
        "halite": "^",
        "robocode": "s",
        "robotrumble": "D",
    }

    offsets = {c: (i - 1) * TICK_WIDTH for i, c in enumerate(CONDITIONS)}
    for x_base, cd in cond_data:
        for c in CONDITIONS:
            x = x_base + offsets[c]
            mean_val = cd[c]["mean"]
            pts = cd[c]["pts"]
            games = cd[c]["games"]
            color = COND_COLORS[c]

            ax.plot([x - TICK_WIDTH * 0.6, x + TICK_WIDTH * 0.6],
                    [mean_val, mean_val],
                    color=color, linewidth=2.5, solid_capstyle="round",
                    zorder=4)
            if pts:
                jitter = np.linspace(-TICK_WIDTH * 0.25, TICK_WIDTH * 0.25,
                                     len(pts))
                for j, val, g in zip(jitter, pts, games):
                    ax.scatter(x + j, val, s=22, color=color,
                              marker=GAME_MARKER[g], alpha=0.5,
                              edgecolors="none", zorder=3)

    ax.set_xticks(x_positions)
    ax.set_xticklabels(col_labels, fontsize=8, fontweight="bold",
                       rotation=20, ha="right")
    ax.set_ylabel("Win Rate (%)")
    ax.set_ylim(0, None)

    handles = [Line2D([0], [0], color=COND_COLORS[c], linewidth=2.5)
               for c in CONDITIONS]
    labels = [COND_LABEL[c] for c in CONDITIONS]
    # Game legend (markers)
    for g in GAME_ORDER:
        handles.append(Line2D([0], [0], marker=GAME_MARKER[g], color="none",
                              markerfacecolor="#555555", markersize=5,
                              markeredgecolor="none"))
        labels.append(GAME_LABELS[g])
    ax.legend(handles, labels, loc="upper right", fontsize=7, ncol=2)

    paper_style.save_fig(fig, "summary_models_avg", OUT_DIR)
    print(f"Saved → {OUT_DIR}/summary_models_avg.{{pdf,png}}")


def plot_games_avg(by_game):
    """Plot 4: x-axis = games, y-axis = win rate averaged over rounds 1-5 & models.
    Scatter points = per-model values (each model averaged over rounds & targets).
    """
    n_games = len(GAME_ORDER)

    fig, ax = plt.subplots(figsize=(0.6 + n_games * 1.1, 3.8))

    x_positions = []
    cond_data = []

    for gi, g in enumerate(GAME_ORDER):
        x = gi * 1.2
        x_positions.append(x)

        cd = {}
        for c in CONDITIONS:
            model_vals = []
            model_markers_list = []
            for m in MODEL_ORDER:
                val = by_game[m][g][c]["mean"]
                if not np.isnan(val):
                    model_vals.append(val)
                    model_markers_list.append(MODEL_MARKERS.get(m, "o"))
            cd[c] = {
                "mean": np.mean(model_vals) if model_vals else np.nan,
                "pts": model_vals,
                "pt_markers": model_markers_list,
            }
        cond_data.append((x, cd))

    col_labels = [GAME_LABELS[g] for g in GAME_ORDER]

    offsets = {c: (i - 1) * TICK_WIDTH for i, c in enumerate(CONDITIONS)}
    for x_base, cd in cond_data:
        for c in CONDITIONS:
            x = x_base + offsets[c]
            mean_val = cd[c]["mean"]
            pts = cd[c]["pts"]
            pt_markers = cd[c]["pt_markers"]
            color = COND_COLORS[c]

            ax.plot([x - TICK_WIDTH * 0.6, x + TICK_WIDTH * 0.6],
                    [mean_val, mean_val],
                    color=color, linewidth=2.5, solid_capstyle="round",
                    zorder=4)
            if pts:
                jitter = np.linspace(-TICK_WIDTH * 0.25, TICK_WIDTH * 0.25,
                                     len(pts))
                for j, val, mk in zip(jitter, pts, pt_markers):
                    ax.scatter(x + j, val, s=22, color=color,
                              marker=mk, alpha=0.55, edgecolors="none",
                              zorder=3)

    ax.set_xticks(x_positions)
    ax.set_xticklabels(col_labels, fontsize=9, fontweight="bold")
    ax.set_ylabel("Win Rate (%)")
    ax.set_ylim(0, 110)
    handles = [Line2D([0], [0], color=COND_COLORS[c], linewidth=2.5)
               for c in CONDITIONS]
    labels = [COND_LABEL[c] for c in CONDITIONS]
    # Model legend (markers)
    for m in MODEL_ORDER:
        mname = MODEL_DISPLAY[m]
        mk = MODEL_MARKERS.get(m, "o")
        handles.append(Line2D([0], [0], marker=mk, color="none",
                              markerfacecolor="#555555", markersize=5,
                              markeredgecolor="none"))
        labels.append(mname)
    ax.legend(handles, labels, loc="upper right", fontsize=7, ncol=2)

    paper_style.save_fig(fig, "summary_games_avg", OUT_DIR)
    print(f"Saved → {OUT_DIR}/summary_games_avg.{{pdf,png}}")


def main():
    data, _ = collect_all()
    by_game, by_round = _collect_table(data)
    plot_models_x_games(by_game)
    plot_models_x_rounds(by_round)
    plot_models_avg(by_game)
    plot_games_avg(by_game)


if __name__ == "__main__":
    main()
