# plotting/forward_pvp/fig_per_model_heatmap.py
"""Per-model per-target heatmap (seed-averaged win rates).

For each model, produce a 1×4+colorbar panel ordered by OOD distance,
with blind/recovered/oracle rows grouped per target.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.lines import Line2D

from plotting import paper_style
from plotting.forward_pvp.data_loader import (
    GAMES, CONDITIONS, ROUNDS, COND_COLORS,
    MODEL_DISPLAY, MODEL_FIG_STEM, MODEL_SEED_DIRS, GAME_LABELS,
    OOD_DISTANCES, collect_sim_data,
)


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

    fig = plt.figure(figsize=(14, 9))
    gs = GridSpec(1, 5, figure=fig, width_ratios=[1, 1, 1, 1, 0.05],
                  wspace=0.35, left=0.08, right=0.93, top=0.90, bottom=0.05)

    last_im = None
    for gi, game in enumerate(GAMES):
        ax = fig.add_subplot(gs[0, gi])
        ood = OOD_DISTANCES.get(game, {})

        by_hash: dict[str, dict] = defaultdict(dict)
        by_hash_std: dict[str, dict] = defaultdict(dict)
        for c in CONDITIONS:
            for t in data[game][c]:
                by_hash[t["target"]][c] = t["rounds"]
                by_hash_std[t["target"]][c] = t["rounds_std"]

        sorted_hashes = sorted(by_hash.keys(), key=lambda h: ood.get(h, 999))

        labels, matrix, matrix_std, label_colors = [], [], [], []
        group_boundaries = []

        for h in sorted_hashes:
            group_boundaries.append(len(labels))
            dist = ood.get(h, None)
            dist_str = f"d={dist:.3f}" if dist is not None else ""
            for c in CONDITIONS:
                prefix = c[0].upper()
                labels.append(f"{prefix}  {h}  {dist_str}")
                label_colors.append(COND_COLORS[c])
                row = [by_hash[h].get(c, {}).get(r, np.nan) for r in ROUNDS]
                row_std = [by_hash_std[h].get(c, {}).get(r, 0) for r in ROUNDS]
                matrix.append(row)
                matrix_std.append(row_std)

        if not matrix:
            ax.set_title(GAME_LABELS[game], fontweight="bold")
            continue

        mat = np.array(matrix)
        mat_std = np.array(matrix_std)
        im = ax.imshow(mat, aspect="auto", cmap="RdYlGn", vmin=0, vmax=100)
        last_im = im

        for yi in range(mat.shape[0]):
            for xi in range(mat.shape[1]):
                v = mat[yi, xi]
                if not np.isnan(v):
                    color = "black" if 25 < v < 75 else "white"
                    s = mat_std[yi, xi]
                    if n_seeds > 1 and s > 0:
                        ax.text(xi, yi, f"{v:.0f}±{s:.0f}", ha="center",
                                va="center",
                                fontsize=paper_style.FONT_SIZE - 4.5,
                                color=color, fontweight="bold")
                    else:
                        ax.text(xi, yi, f"{v:.0f}", ha="center", va="center",
                                fontsize=paper_style.FONT_SIZE - 3.5,
                                color=color, fontweight="bold")

        for bdx, yb in enumerate(group_boundaries):
            if bdx > 0:
                ax.axhline(yb - 0.5, color="white", linewidth=2.5)
                ax.axhline(yb - 0.5, color="0.3", linewidth=0.6)

        ax.set_xticks(range(len(ROUNDS)))
        ax.set_xticklabels([f"R{r}" for r in ROUNDS])
        ax.set_yticks(range(len(labels)))
        ax.set_yticklabels(labels,
                          fontsize=paper_style.FONT_SIZE - 3.5,
                          fontfamily="monospace")
        for tick_label, col in zip(ax.get_yticklabels(), label_colors):
            tick_label.set_color(col)
        ax.set_title(GAME_LABELS[game], fontweight="bold", pad=6)
        ax.set_xlabel("Round")
        ax.set_xticks([x - 0.5 for x in range(1, len(ROUNDS))], minor=True)
        ax.grid(which="minor", axis="x", color="white", linewidth=0.8)
        ax.tick_params(which="minor", length=0)

    cbar_ax = fig.add_subplot(gs[0, 4])
    cb = fig.colorbar(last_im, cax=cbar_ax, orientation="vertical")
    cb.set_label("Challenger Win %")

    legend_elements = [
        Line2D([0], [0], color=COND_COLORS[c], lw=4, label=c.capitalize())
        for c in CONDITIONS
    ]
    fig.legend(handles=legend_elements, loc="upper center", ncol=3,
               bbox_to_anchor=(0.47, 0.97))
    fig.suptitle(
        f"{MODEL_DISPLAY[model]}: Per-Target Win Rate by Round {seed_note}",
        fontweight="bold", y=1.0,
    )

    paper_style.save_fig(fig, f"{fig_stem}_heatmap", out)
    print(f"  Saved heatmap for {MODEL_DISPLAY[model]}")
