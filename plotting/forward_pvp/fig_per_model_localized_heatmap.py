# plotting/forward_pvp/fig_per_model_localized_heatmap.py
"""Per-model localized heatmap: Intel advantage (Cohen's d) by top-k × round window.

Produces a 2×5 grid (oracle vs blind, recovered vs blind) ×
(4 games + aggregate), where each panel is a top-k (rows) × round-window
(columns) heatmap coloured by Cohen's d with Δ% annotations.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
import matplotlib.colors as mcolors

from plotting import paper_style
from plotting.forward_pvp.data_loader import (
    GAMES, CONDITIONS, GAME_LABELS,
    MODEL_DISPLAY, MODEL_FIG_STEM, MODEL_SEED_DIRS,
    OOD_DISTANCES, collect_sim_data,
)

TOP_K_VALUES = [1, 2, 3, 5]
ROUND_WINDOWS = [(1, 1), (1, 2), (1, 3), (1, 5)]
COMPARISONS = [("Oracle vs Blind", "oracle"), ("Recovered vs Blind", "recovered")]


def _restructure(sim_data: dict) -> dict:
    """Convert collect_sim_data() list format to dict keyed by target hash.

    Returns per_target[game][target_hash][condition] = {rnd: winpct}
    """
    per_target: dict[str, dict[str, dict[str, dict[int, float]]]] = {}
    for game in GAMES:
        per_target[game] = {}
        for cond in CONDITIONS:
            for entry in sim_data.get(game, {}).get(cond, []):
                thash = entry["target"]
                if thash not in per_target[game]:
                    per_target[game][thash] = {}
                per_target[game][thash][cond] = entry["rounds"]
    return per_target


def _compute_grid(per_target: dict, sorted_targets: dict,
                  games: list[str], cond: str):
    """Compute mean-diff and Cohen's d grids for condition vs blind."""
    diff_grid = np.full((len(TOP_K_VALUES), len(ROUND_WINDOWS)), np.nan)
    d_grid = np.full((len(TOP_K_VALUES), len(ROUND_WINDOWS)), np.nan)

    for ki, k in enumerate(TOP_K_VALUES):
        for ri, (r_start, r_end) in enumerate(ROUND_WINDOWS):
            rounds = list(range(r_start, r_end + 1))
            blind_vals: list[float] = []
            test_vals: list[float] = []
            for game in games:
                targets = sorted_targets[game][:k]
                for t in targets:
                    for r in rounds:
                        bv = per_target[game].get(t, {}).get("blind", {}).get(r, np.nan)
                        tv = per_target[game].get(t, {}).get(cond, {}).get(r, np.nan)
                        if not np.isnan(bv) and not np.isnan(tv):
                            blind_vals.append(bv)
                            test_vals.append(tv)

            if blind_vals:
                diffs = np.array(test_vals) - np.array(blind_vals)
                diff_grid[ki, ri] = float(np.mean(diffs))
                if len(diffs) >= 2:
                    std = float(np.std(diffs, ddof=1))
                    d_grid[ki, ri] = float(np.mean(diffs)) / std if std > 0 else 0.0
    return diff_grid, d_grid


def render(model: str, output_dir: str | Path | None = None) -> None:
    paper_style.setup_style()

    sim_data = collect_sim_data(model)
    per_target = _restructure(sim_data)
    fig_stem = MODEL_FIG_STEM[model]
    n_seeds = len(MODEL_SEED_DIRS[model])

    if output_dir is None:
        output_dir = Path(f"figures/{fig_stem}")
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    # Sort targets per game by OOD distance
    sorted_targets: dict[str, list[str]] = {}
    for game in GAMES:
        ood = OOD_DISTANCES.get(game, {})
        sorted_targets[game] = sorted(
            per_target[game].keys(), key=lambda h: ood.get(h, 999)
        )

    game_labels = [GAME_LABELS[g] for g in GAMES] + ["Aggregate"]
    game_sets: list[list[str]] = [[g] for g in GAMES] + [GAMES]

    fig = plt.figure(figsize=(14, 5.2))
    gs = GridSpec(2, 6, figure=fig, width_ratios=[1, 1, 1, 1, 1, 0.06],
                  hspace=0.35, wspace=0.30, left=0.07, right=0.93,
                  top=0.88, bottom=0.08)

    norm = mcolors.Normalize(vmin=-1.0, vmax=1.5)
    cmap = plt.get_cmap("RdYlGn")

    cell_fs = paper_style.FONT_SIZE - 3.5  # ~5.5pt for cell annotations

    for row, (comp_label, cond) in enumerate(COMPARISONS):
        for col, (glabel, gset) in enumerate(zip(game_labels, game_sets)):
            ax = fig.add_subplot(gs[row, col])
            diff_grid, d_grid = _compute_grid(per_target, sorted_targets, gset, cond)

            ax.imshow(d_grid, aspect="auto", cmap=cmap, norm=norm, origin="upper")

            # Annotate cells
            for yi in range(diff_grid.shape[0]):
                for xi in range(diff_grid.shape[1]):
                    dv = diff_grid[yi, xi]
                    dd = d_grid[yi, xi]
                    if not np.isnan(dv):
                        if np.isnan(dd):
                            txt = f"{dv:+.0f}%\nn=1"
                            color = "black"
                        else:
                            txt = f"{dv:+.0f}%\nd={dd:.2f}"
                            color = "white" if (dd < -0.3 or dd > 1.2) else "black"
                        ax.text(xi, yi, txt, ha="center", va="center",
                                fontsize=cell_fs, color=color, fontweight="bold")

            ax.set_xticks(range(len(ROUND_WINDOWS)))
            x_labels = ["R1" if s == e else f"R1\u2013R{e}" for s, e in ROUND_WINDOWS]
            ax.set_xticklabels(x_labels)
            ax.set_yticks(range(len(TOP_K_VALUES)))
            ax.set_yticklabels([f"top-{k}" for k in TOP_K_VALUES])

            if row == 0:
                ax.set_title(glabel, fontweight="bold", pad=6)
            if col == 0:
                ax.set_ylabel(comp_label, fontweight="bold")
            if row == 1:
                ax.set_xlabel("Round window")

            # Cell-separating gridlines
            ax.set_xticks([x - 0.5 for x in range(1, len(ROUND_WINDOWS))], minor=True)
            ax.set_yticks([y - 0.5 for y in range(1, len(TOP_K_VALUES))], minor=True)
            ax.grid(which="minor", color="white", linewidth=1.2)
            ax.tick_params(which="minor", length=0)

    # Colorbar
    cbar_ax = fig.add_subplot(gs[:, 5])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap),
                      cax=cbar_ax, orientation="vertical")
    cb.set_label("Cohen's d")

    seed_note = f"(mean over {n_seeds} seeds)" if n_seeds > 1 else "(1 seed)"
    fig.suptitle(
        f"{MODEL_DISPLAY[model]}: Intel Advantage by Target Proximity × Round Window  {seed_note}",
        fontweight="bold", y=0.96,
    )

    name = f"{fig_stem}_localized_heatmap"
    paper_style.save_fig(fig, name, output_dir=out)
    print(f"  {name}")
    plt.close(fig)
