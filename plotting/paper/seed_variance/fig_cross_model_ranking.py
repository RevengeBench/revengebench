"""Per-arena pairwise Spearman ρ heatmap between models on per-target bri."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt

from plotting import paper_style
from plotting.paper.seed_variance.multi_model import (
    cross_model_ranking_stability,
    group_by_arena,
)
from plotting.paper.seed_variance.multi_seed_loader import MultiSeedPool


def render(pools: list[MultiSeedPool], output_dir: Path | str) -> None:
    paper_style.setup_style()
    output_dir = Path(output_dir)
    if len(pools) < 2:
        print("[fig_cross_model_ranking] need >=2 pools; skipping")
        return
    grouped = group_by_arena(pools)
    arenas = sorted(grouped.keys())
    n_arenas = len(arenas)
    if n_arenas == 0:
        return
    fig, axes = plt.subplots(
        1, n_arenas, figsize=(3.6 * n_arenas, 3.4), squeeze=False,
    )
    last_im = None
    for col, arena in enumerate(arenas):
        per_model = grouped[arena]
        if len(per_model) < 2:
            axes[0, col].set_visible(False)
            continue
        res = cross_model_ranking_stability(per_model)
        ax = axes[0, col]
        ax.grid(False)
        for spine in ax.spines.values():
            spine.set_visible(False)
        last_im = ax.imshow(res.matrix, vmin=0.0, vmax=1.0, cmap="viridis")
        labels = res.seeds  # repurposed for model display names
        ax.set_xticks(range(len(labels)))
        ax.set_yticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=7)
        ax.set_yticklabels(labels, fontsize=7)
        for i in range(len(labels)):
            for j in range(len(labels)):
                v = res.matrix[i, j]
                ax.text(j, i, f"{v:.2f}", ha="center", va="center",
                        color="white" if v < 0.55 else "black", fontsize=6)
        ax.set_title(f"{arena}\n(mean ρ = {res.mean_rho:.2f})")
    if last_im is not None:
        cbar = fig.colorbar(
            last_im, ax=axes[0, -1], shrink=0.8,
            ticks=[0.0, 0.25, 0.5, 0.75, 1.0], label="Spearman ρ",
        )
        cbar.outline.set_visible(False)
    fig.suptitle("Cross-model agreement on per-target bri rankings", y=1.02)
    fig.tight_layout()
    paper_style.save_fig(fig, "cross_model_ranking", output_dir=output_dir)
