"""Scatter: Gemma 5-seed mean bri vs each other model's single-seed bri.

Tests whether the seed-aggregated Gemma estimate of per-target difficulty
predicts how other models will fare on the same targets — an external-
validity check on the Gemma seed sweep.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

from plotting import paper_style
from plotting.paper.seed_variance.multi_model import (
    gemma_seed_mean_bri,
    group_by_arena,
    per_model_target_means,
)
from plotting.paper.seed_variance.multi_seed_loader import MultiSeedPool


# Slug substring that identifies the Gemma 5-seed pool used as reference.
GEMMA_5SEED_SLUG_FRAGMENT = "gemma-4-31b"


def _is_gemma_5seed(pool: MultiSeedPool) -> bool:
    return GEMMA_5SEED_SLUG_FRAGMENT in (pool.model_slug or "").lower()


def render(pools: list[MultiSeedPool], output_dir: Path | str) -> None:
    paper_style.setup_style()
    output_dir = Path(output_dir)

    gemma = next((p for p in pools if _is_gemma_5seed(p)), None)
    others = [p for p in pools if not _is_gemma_5seed(p)]
    if gemma is None or not others:
        print("[fig_target_difficulty_agreement] need Gemma 5-seed + ≥1 other; skipping")
        return

    grouped = group_by_arena(pools)
    arenas_with_gemma = sorted(a for a in grouped if a in gemma.games)
    if not arenas_with_gemma:
        return

    n_rows = len(others)
    n_cols = len(arenas_with_gemma)
    fig, axes = plt.subplots(
        n_rows, n_cols,
        figsize=(2.6 * n_cols, 2.4 * n_rows),
        squeeze=False, sharex=True, sharey=True,
    )

    for row, other in enumerate(others):
        for col, arena in enumerate(arenas_with_gemma):
            ax = axes[row, col]
            if arena not in other.games:
                ax.set_visible(False)
                continue
            gemma_means = gemma_seed_mean_bri(gemma, arena)
            _, other_map = per_model_target_means({other.model: other.games[arena]})
            other_means = other_map.get(other.model, {})
            common = sorted(set(gemma_means) & set(other_means))
            xs = np.array([gemma_means[h] for h in common])
            ys = np.array([other_means[h] for h in common])
            if len(xs) >= 3:
                rho, _ = stats.spearmanr(xs, ys)
            else:
                rho = float("nan")
            ax.plot([0, 100], [0, 100], color=paper_style.NEUTRAL_GREY,
                    linewidth=0.8, linestyle="--", zorder=1)
            ax.scatter(xs, ys, s=18, alpha=0.75,
                       color=paper_style.OKABE_ITO[0], zorder=2)
            ax.set_xlim(0, 100); ax.set_ylim(0, 100)
            ax.set_aspect("equal", adjustable="box")
            if row == n_rows - 1:
                ax.set_xlabel("Gemma 5-seed bri (%)")
            if col == 0:
                ax.set_ylabel(f"{other.model}\nbri (%)", fontsize=7)
            ax.set_title(f"{arena}  ρ={rho:.2f}", fontsize=8)
    fig.suptitle("Per-target difficulty agreement: Gemma (5-seed mean) vs other models",
                 y=1.005)
    fig.tight_layout()
    paper_style.save_fig(fig, "target_difficulty_agreement", output_dir=output_dir)
