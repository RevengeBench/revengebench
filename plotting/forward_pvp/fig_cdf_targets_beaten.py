# plotting/forward_pvp/fig_cdf_targets_beaten.py
"""Figure 2 — CDF of targets beaten at each win-rate threshold.

One panel per model.  Shaded bands show per-seed CDF range for 2-seed models.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

from plotting import paper_style
from plotting.forward_pvp.data_loader import (
    GAMES, MODELS, CONDITIONS, COND_COLORS, MODEL_DISPLAY,
    mean_post_edit,
)

COND_STYLES = {
    "blind":     {"color": COND_COLORS["blind"],     "linestyle": "-",  "linewidth": 2.0},
    "recovered": {"color": COND_COLORS["recovered"], "linestyle": "--", "linewidth": 2.0},
    "oracle":    {"color": COND_COLORS["oracle"],    "linestyle": "-",  "linewidth": 2.2},
}


def render(
    data: dict,
    per_seed: dict,
    output_dir: str | Path = "figures/opponent_intel_pvp_cross_model",
) -> None:
    paper_style.setup_style()

    n_models = len(MODELS)
    fig, axes = plt.subplots(1, n_models, figsize=(14, 3.2), sharey=True)
    if n_models == 1:
        axes = [axes]

    thresholds = np.linspace(0, 100, 200)

    for idx, (ax, model) in enumerate(zip(axes, MODELS)):
        color = paper_style.model_color(MODEL_DISPLAY[model])
        ax.set_title(MODEL_DISPLAY[model], fontweight="semibold", pad=8,
                     bbox=dict(boxstyle="round,pad=0.3", facecolor=color,
                               alpha=0.25, edgecolor=color, linewidth=1.0))
        n_seeds = len(per_seed[model])

        for cond in CONDITIONS:
            # ── Mean CDF (seed-averaged win rates) ──
            win_rates = []
            for game in GAMES:
                for thash in data[model][game]:
                    val = mean_post_edit(data[model][game][thash].get(cond, {}))
                    if not np.isnan(val):
                        win_rates.append(val)

            if not win_rates:
                continue

            wr = np.array(win_rates)
            n = len(wr)
            fracs = [np.sum(wr >= t) / n * 100 for t in thresholds]

            ax.plot(thresholds, fracs, label=cond.capitalize(),
                    **COND_STYLES[cond], alpha=0.9, zorder=3)

            # ── Per-seed CDF band ──
            if n_seeds >= 2:
                seed_fracs_all = []
                for si in per_seed[model]:
                    seed_wr = []
                    for game in GAMES:
                        for thash in per_seed[model][si][game]:
                            rd = per_seed[model][si][game][thash].get(cond, {})
                            val = mean_post_edit(rd)
                            if not np.isnan(val):
                                seed_wr.append(val)
                    if seed_wr:
                        sw = np.array(seed_wr)
                        ns = len(sw)
                        seed_fracs_all.append(
                            [np.sum(sw >= t) / ns * 100 for t in thresholds]
                        )
                if len(seed_fracs_all) >= 2:
                    lo = np.min(seed_fracs_all, axis=0)
                    hi = np.max(seed_fracs_all, axis=0)
                    ax.fill_between(thresholds, lo, hi,
                                    color=COND_STYLES[cond]["color"],
                                    alpha=0.10, zorder=1)

        ax.axvline(50, color="0.7", linewidth=0.5, linestyle=":", zorder=0)
        ax.set_xlabel("Win Rate Threshold (%)")
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 105)
        ax.grid(axis="y")
        if idx == 0:
            ax.legend(loc="upper right", handlelength=1.8)

    axes[0].set_ylabel("% of Targets Above Threshold")

    fig.tight_layout(w_pad=1.2)
    paper_style.save_fig(fig, "fig2_cdf_targets_beaten", output_dir)
    print("  [2/3] CDF targets beaten saved")
