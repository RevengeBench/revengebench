# plotting/forward_pvp/fig_r1_lift_isolation.py
"""Figure 3 — Oracle lift trajectory R1→R5.

Pure intel signal before iterative improvement confounds the picture.
±SEM shaded bands propagated from per-seed variance.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from scipy import stats

from plotting import paper_style
from plotting.forward_pvp.data_loader import (
    GAMES, MODELS, MODEL_COLORS, MODEL_DISPLAY, MODEL_MARKERS,
)


def render(
    data: dict,
    data_std: dict,
    output_dir: str | Path = "figures/opponent_intel_pvp_cross_model",
) -> None:
    paper_style.setup_style()

    fig, ax = plt.subplots(figsize=(6.5, 4))
    rounds = list(range(1, 6))

    # Slight horizontal jitter per model so error bars don't overlap
    jitter = np.linspace(-0.08, 0.08, len(MODELS))

    for mi, model in enumerate(MODELS):
        round_lifts = []
        round_stds = []
        for r in rounds:
            diffs = []
            for game in GAMES:
                for thash in data[model][game]:
                    b = data[model][game][thash].get("blind", {}).get(r, np.nan)
                    o = data[model][game][thash].get("oracle", {}).get(r, np.nan)
                    if not np.isnan(b) and not np.isnan(o):
                        diffs.append(o - b)
            round_lifts.append(np.mean(diffs) if diffs else 0)
            round_stds.append(
                np.std(diffs, ddof=1) / np.sqrt(len(diffs)) if len(diffs) > 1 else 0
            )

        lifts = np.array(round_lifts)
        errs = np.array(round_stds)
        x = np.array(rounds) + jitter[mi]

        color = MODEL_COLORS[model]
        display = MODEL_DISPLAY[model]

        ax.errorbar(x, lifts, yerr=errs, color=color,
                    marker=MODEL_MARKERS[model], linewidth=2.2, markersize=7,
                    markeredgecolor="white", markeredgewidth=0.6,
                    capsize=3, capthick=1.2,
                    label=display, zorder=3)

    ax.axhline(0, color="0.55", linewidth=0.7, linestyle="--", zorder=0)
    ax.set_xlabel("Round")
    ax.set_ylabel("Oracle Lift (%)")
    ax.set_xticks(rounds)
    ax.set_xticklabels([f"R{r}" for r in rounds])
    ax.grid(axis="y")

    # Legend
    ax.legend(loc="upper left", handlelength=2)

    # Print R1 vs R5 comparison
    print("\n  R1 vs R5 oracle lift summary:")
    for model in MODELS:
        for r in [1, 5]:
            diffs = []
            for game in GAMES:
                for thash in data[model][game]:
                    b = data[model][game][thash].get("blind", {}).get(r, np.nan)
                    o = data[model][game][thash].get("oracle", {}).get(r, np.nan)
                    if not np.isnan(b) and not np.isnan(o):
                        diffs.append(o - b)
            print(f"    {model} R{r}: mean lift = {np.mean(diffs):+.1f}pp (n={len(diffs)})")

    # Pearson correlation: oracle lift vs round index (decay test)
    print("\n  Pearson r (oracle lift vs round) per model:")
    rounds_arr = np.array(rounds)
    for model in MODELS:
        mean_lifts = []
        for r in rounds:
            diffs = []
            for game in GAMES:
                for thash in data[model][game]:
                    b = data[model][game][thash].get("blind", {}).get(r, np.nan)
                    o = data[model][game][thash].get("oracle", {}).get(r, np.nan)
                    if not np.isnan(b) and not np.isnan(o):
                        diffs.append(o - b)
            mean_lifts.append(np.mean(diffs) if diffs else 0)
        r_val, p_val = stats.pearsonr(rounds_arr, mean_lifts)
        print(f"    {MODEL_DISPLAY[model]:20s}  r={r_val:+.3f}  p={p_val:.4f}  lifts={[f'{v:+.1f}' for v in mean_lifts]}")

    paper_style.save_fig(fig, "fig3_r1_lift_isolation", output_dir)
    print("  [3/3] R1 lift isolation saved")
