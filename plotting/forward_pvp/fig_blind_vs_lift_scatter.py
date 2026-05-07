# plotting/forward_pvp/fig_blind_vs_lift_scatter.py
"""Figure 1 — Blind baseline vs intel lift scatter.

X = blind win%, Y = condition−blind lift.  Two panels: oracle lift, recovered
lift.  One regression line per model with 95% CI band.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from scipy import stats

from plotting import paper_style
from plotting.forward_pvp.data_loader import (
    GAMES, MODELS, MODEL_COLORS, MODEL_DISPLAY, MODEL_MARKERS,
    GAME_LABELS, mean_post_edit,
)

GAME_MARKERS = {
    "battlesnake": "o",
    "halite": "^",
    "robocode": "s",
    "robotrumble": "D",
}


def render(data: dict, output_dir: str | Path = "figures/opponent_intel_pvp_cross_model") -> None:
    paper_style.setup_style()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)

    for ax, (lift_label, lift_cond) in zip(
        axes, [("Oracle Lift", "oracle"), ("Recovered Lift", "recovered")]
    ):
        for model in MODELS:
            blinds, lifts, game_labels = [], [], []
            for game in GAMES:
                for thash in data[model][game]:
                    b = mean_post_edit(data[model][game][thash].get("blind", {}))
                    c = mean_post_edit(data[model][game][thash].get(lift_cond, {}))
                    if np.isnan(b) or np.isnan(c):
                        continue
                    blinds.append(b)
                    lifts.append(c - b)
                    game_labels.append(game)

            blinds = np.array(blinds)
            lifts_arr = np.array(lifts)

            for game in GAMES:
                mask = np.array([g == game for g in game_labels])
                if mask.sum() == 0:
                    continue
                ax.scatter(
                    blinds[mask], lifts_arr[mask],
                    marker=GAME_MARKERS[game],
                    color=MODEL_COLORS[model],
                    s=35, alpha=0.35, edgecolors="white", linewidths=0.3,
                    zorder=2,
                )

            if len(blinds) >= 3:
                slope, intercept, r, p, se = stats.linregress(blinds, lifts_arr)
                x_line = np.linspace(blinds.min() - 5, blinds.max() + 5, 200)
                y_hat = slope * x_line + intercept
                ax.plot(x_line, y_hat, color=MODEL_COLORS[model],
                        linewidth=1.8, alpha=0.85, zorder=2,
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
        ax.set_title(lift_label, fontweight="semibold", pad=8)
        ax.yaxis.set_major_locator(plt.MultipleLocator(20))
        ax.grid(axis="y")
        ax.legend(loc="upper right", handlelength=1.5)

    axes[0].set_ylabel("Intel Lift (%)")

    game_legend = [
        Line2D([0], [0], marker=m, color="0.45", linestyle="None", markersize=5.5,
               markeredgecolor="white", markeredgewidth=0.3, label=GAME_LABELS[g])
        for g, m in GAME_MARKERS.items()
    ]
    fig.legend(handles=game_legend, loc="upper center", ncol=4,
               bbox_to_anchor=(0.5, 1.06))

    paper_style.save_fig(fig, "fig1_blind_vs_lift_scatter", output_dir)
    print("  [1/3] Blind vs lift scatter saved")

    # Print correlation table (blind WR vs lift) for paper verification
    print("\n  Blind WR vs Intel Lift — Pearson correlations:")
    print(f"  {'Model':20s}  {'Oracle r':>9s} {'p':>10s}  {'Recov r':>9s} {'p':>10s}  n")
    for model in MODELS:
        row = {}
        for cond in ["oracle", "recovered"]:
            blinds, lifts = [], []
            for game in GAMES:
                for thash in data[model][game]:
                    b = mean_post_edit(data[model][game][thash].get("blind", {}))
                    c = mean_post_edit(data[model][game][thash].get(cond, {}))
                    if np.isnan(b) or np.isnan(c):
                        continue
                    blinds.append(b)
                    lifts.append(c - b)
            if len(blinds) >= 3:
                r, p = stats.pearsonr(blinds, lifts)
                row[cond] = (r, p, len(blinds))
            else:
                row[cond] = (float("nan"), float("nan"), len(blinds))
        or_, op, on = row["oracle"]
        rr, rp, rn = row["recovered"]
        print(f"  {MODEL_DISPLAY[model]:20s}  r={or_:+.2f}  p={op:.4f}   r={rr:+.2f}  p={rp:.4f}   n={on}")
