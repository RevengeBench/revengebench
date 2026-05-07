# plotting/forward_pvp/fig_combined_pvp.py
"""Combined PvP figure: (a) summary bars + (b) blind-vs-lift scatter side by side."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from scipy import stats

from plotting import paper_style
from plotting.forward_pvp.data_loader import (
    GAMES, MODELS, CONDITIONS, ROUNDS, MODEL_DISPLAY,
    GAME_LABELS, COND_COLORS, MODEL_COLORS, MODEL_MARKERS,
    collect_all, mean_post_edit,
)

GAME_MARKER = {
    "battlesnake": "o",
    "halite": "^",
    "robocode": "s",
    "robotrumble": "D",
}
COND_LABEL = {"blind": "Blind", "recovered": "Recovered", "oracle": "Oracle"}
MODEL_ORDER = list(MODELS.keys())
GAME_ORDER = GAMES
ROUND_ORDER = list(range(1, 6))
TICK_WIDTH = 0.22


def render(data: dict, output_dir: str | Path = "figures/opponent_intel_pvp_cross_model") -> None:
    paper_style.setup_style()
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(1, 3, figsize=(14, 3.8),
                             gridspec_kw={"width_ratios": [1, 1, 1], "wspace": 0.32})

    # ── Panel (a): summary bars ──────────────────────────────────────────────
    ax = axes[0]
    # Compute by_game
    by_game = {}
    for m in MODEL_ORDER:
        by_game[m] = {}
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

    x_positions = []
    cond_data = []
    for mi, m in enumerate(MODEL_ORDER):
        x = mi * 1.3
        x_positions.append(x)
        cd = {}
        for c in CONDITIONS:
            game_vals = []
            game_keys = []
            for g in GAME_ORDER:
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
                    color=color, linewidth=2.5, solid_capstyle="round", zorder=4)
            if pts:
                jitter = np.linspace(-TICK_WIDTH * 0.25, TICK_WIDTH * 0.25, len(pts))
                for j, val, g in zip(jitter, pts, games):
                    ax.scatter(x + j, val, s=22, color=color,
                               marker=GAME_MARKER[g], alpha=0.5,
                               edgecolors="none", zorder=3)

    col_labels = [MODEL_DISPLAY[m] for m in MODEL_ORDER]
    ax.set_xticks(x_positions)
    ax.set_xticklabels(col_labels, fontsize=7.5, fontweight="bold", rotation=20, ha="right")
    ax.set_ylabel("Win Rate (%)")
    ax.set_ylim(0, None)

    handles = [Line2D([0], [0], color=COND_COLORS[c], linewidth=2.5) for c in CONDITIONS]
    labels = [COND_LABEL[c] for c in CONDITIONS]
    for g in GAME_ORDER:
        handles.append(Line2D([0], [0], marker=GAME_MARKER[g], color="none",
                              markerfacecolor="#555555", markersize=5,
                              markeredgecolor="none"))
        labels.append(GAME_LABELS[g])
    ax.legend(handles, labels, loc="upper right", fontsize=6, ncol=2)

    # ── Panels (b) and (c): blind-vs-lift scatter ────────────────────────────
    for panel_idx, (ax, (lift_label, lift_cond)) in enumerate(zip(
        axes[1:], [("Oracle Lift", "oracle"), ("Recovered Lift", "recovered")]
    )):
        for model in MODELS:
            blinds, lifts, game_labels_list = [], [], []
            for game in GAMES:
                for thash in data[model][game]:
                    b = mean_post_edit(data[model][game][thash].get("blind", {}))
                    c = mean_post_edit(data[model][game][thash].get(lift_cond, {}))
                    if np.isnan(b) or np.isnan(c):
                        continue
                    blinds.append(b)
                    lifts.append(c - b)
                    game_labels_list.append(game)

            blinds = np.array(blinds)
            lifts_arr = np.array(lifts)

            for game in GAMES:
                mask = np.array([g == game for g in game_labels_list])
                if mask.sum() == 0:
                    continue
                ax.scatter(
                    blinds[mask], lifts_arr[mask],
                    marker=GAME_MARKER[game],
                    color=MODEL_COLORS[model],
                    s=30, alpha=0.35, edgecolors="white", linewidths=0.3,
                    zorder=2,
                )

            if len(blinds) >= 3:
                slope, intercept, r, p, se = stats.linregress(blinds, lifts_arr)
                x_line = np.linspace(blinds.min() - 5, blinds.max() + 5, 200)
                y_hat = slope * x_line + intercept
                ax.plot(x_line, y_hat, color=MODEL_COLORS[model],
                        linewidth=1.6, alpha=0.85, zorder=2,
                        label=f"{MODEL_DISPLAY[model]}  $r$={r:.2f}")
                n = len(blinds)
                x_mean = blinds.mean()
                se_line = np.sqrt(
                    np.sum((lifts_arr - (slope * blinds + intercept))**2) / (n - 2)
                    * (1/n + (x_line - x_mean)**2 / np.sum((blinds - x_mean)**2))
                )
                ax.fill_between(x_line, y_hat - 1.96*se_line, y_hat + 1.96*se_line,
                                color=MODEL_COLORS[model], alpha=0.08, zorder=1)

        ax.axhline(0, color="0.6", linewidth=0.6, linestyle="--", zorder=0)
        ax.set_xlabel("Blind Win Rate (%)")
        ax.set_title(lift_label, fontweight="semibold", loc="center", fontsize=10)
        ax.yaxis.set_major_locator(plt.MultipleLocator(20))
        ax.grid(axis="y")
        handles, labels = ax.get_legend_handles_labels()
        if handles:
            ax.legend(loc="upper right", fontsize=6, handlelength=1.5)

    axes[1].set_ylabel("Intel Lift (%)")

    paper_style.save_fig(fig, "pvp_combined_summary_lift", output_dir)
    print(f"  Combined PvP figure saved to {output_dir}/pvp_combined_summary_lift.pdf")


if __name__ == "__main__":
    print("Loading data...")
    data, _ = collect_all()
    render(data)
