"""Per-model σ_sim boxplots (one per arena) at a fixed round.

Tests whether the within-round opponent-draw noise is an arena-level
property (consistent across models) or model-specific.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from plotting import paper_style
from plotting.paper.seed_variance.multi_model import (
    group_by_arena,
    sigma_sim_per_model_per_arena,
)
from plotting.paper.seed_variance.multi_seed_loader import MultiSeedPool


def render(
    pools: list[MultiSeedPool], output_dir: Path | str, *, round_num: int = 5,
) -> None:
    paper_style.setup_style()
    output_dir = Path(output_dir)
    grouped = group_by_arena(pools)
    arenas = sorted(grouped.keys())
    if not arenas:
        return
    n_cols = len(arenas)
    fig, axes = plt.subplots(
        1, n_cols, figsize=(3.5 * n_cols, 3.0), squeeze=False, sharey=True,
    )
    for col, arena in enumerate(arenas):
        per_model = grouped[arena]
        per_model_stds = sigma_sim_per_model_per_arena(per_model, round_num=round_num)
        models = sorted(per_model_stds.keys())
        data = [per_model_stds[m] if per_model_stds[m] else [0.0] for m in models]
        ax = axes[0, col]
        bp = ax.boxplot(
            data, labels=models, vert=True, widths=0.5,
            patch_artist=True, medianprops={"color": "black"},
        )
        for patch in bp["boxes"]:
            patch.set_facecolor(paper_style.OKABE_ITO[0])
            patch.set_alpha(0.6)
        ax.set_title(arena)
        if col == 0:
            ax.set_ylabel(f"σ_sim at round {round_num}")
        ax.tick_params(axis="x", labelrotation=45)
        for tick in ax.get_xticklabels():
            tick.set_horizontalalignment("right")
            tick.set_fontsize(7)
    fig.suptitle("Within-round σ_sim distribution by model", y=1.02)
    fig.tight_layout()
    paper_style.save_fig(fig, "sigma_sim_per_model", output_dir=output_dir)
