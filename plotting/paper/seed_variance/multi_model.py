"""Cross-model benchmark validity analysis.

Loads multiple seeded JSONs (one per model), aligns them by arena and
target hash, and computes:

- `cross_model_ranking_stability`: pairwise Spearman ρ between models on
  per-target bri rankings.
- `cross_model_icc`: ICC(C,1) on the (target × model) matrix of per-model
  mean bri.
- `sigma_sim_per_model_per_arena`: per-model σ_sim distribution at a given
  round, useful for testing whether σ_sim is an arena-level property.
- `gemma_seed_mean_bri`: helper for the target-difficulty-agreement figure
  that uses the multi-seed Gemma pool's seed-aggregated mean as a stable
  reference.

Note: the `RankingStability.seeds` field returned by
`cross_model_ranking_stability` is repurposed to hold model display names
(so figure code can label rows/cols of the heatmap with model names).
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import numpy as np

from plotting.paper.seed_variance.metrics import (
    RankingStability,
    best_improvement_pct,
)
from plotting.paper.seed_variance.multi_seed_loader import (
    GameMultiSeed,
    MultiSeedPool,
    load_multi_seed,
)


def load_seeded_models(json_paths: list[Path | str]) -> list[MultiSeedPool]:
    """Load multiple per-model seeded JSONs. Thin wrapper around
    `multi_seed_loader.load_multi_seed`."""
    return load_multi_seed([Path(p) for p in json_paths])


def group_by_arena(
    pools: list[MultiSeedPool],
) -> dict[str, dict[str, GameMultiSeed]]:
    """Return {arena: {model: GameMultiSeed}}."""
    out: dict[str, dict[str, GameMultiSeed]] = defaultdict(dict)
    for pool in pools:
        for arena, gms in pool.games.items():
            out[arena][pool.model] = gms
    return dict(out)


def per_model_target_means(
    per_model: dict[str, GameMultiSeed],
) -> tuple[list[str], dict[str, dict[str, float]]]:
    """Return (sorted target_hashes intersection, {model: {hash: mean_bri}}).

    Each model's bri value at a target is the mean across its seeds of
    `best_improvement_pct`. Targets missing a value (None) for any model
    are dropped from the intersection.
    """
    per_model_map: dict[str, dict[str, float]] = {}
    for model, gms in per_model.items():
        m: dict[str, float] = {}
        for tss in gms.targets.values():
            vals = [best_improvement_pct(sr) for sr in tss.runs]
            vals = [v for v in vals if v is not None]
            if vals:
                m[tss.target] = float(np.mean(vals))
        per_model_map[model] = m
    if not per_model_map:
        return [], {}
    common = set.intersection(*(set(m) for m in per_model_map.values()))
    return sorted(common), per_model_map


def cross_model_ranking_stability(
    per_model: dict[str, GameMultiSeed],
) -> RankingStability:
    """Pairwise Spearman ρ between models' per-target bri rankings.

    The returned `RankingStability.seeds` field holds model display names
    (so figure code can label rows/cols with model names — the dataclass
    field is repurposed for this cross-model use).
    """
    from scipy import stats

    common, per_model_map = per_model_target_means(per_model)
    models = sorted(per_model_map.keys())
    n = len(models)
    if n < 2 or len(common) < 3:
        return RankingStability(mean_rho=1.0, matrix=np.eye(max(n, 1)),
                                seeds=models)
    M = np.full((n, len(common)), np.nan)
    for i, model in enumerate(models):
        for j, h in enumerate(common):
            v = per_model_map[model].get(h)
            if v is not None:
                M[i, j] = v
    mat = np.eye(n)
    rhos: list[float] = []
    for i in range(n):
        for j in range(i + 1, n):
            mask = ~(np.isnan(M[i]) | np.isnan(M[j]))
            if mask.sum() < 3:
                rho = float("nan")
            else:
                rho_val, _ = stats.spearmanr(M[i, mask], M[j, mask])
                rho = float(rho_val) if not np.isnan(rho_val) else 0.0
            mat[i, j] = mat[j, i] = rho
            if not np.isnan(rho):
                rhos.append(rho)
    mean_rho = float(np.mean(rhos)) if rhos else 1.0
    # `seeds` is repurposed for model labels.
    return RankingStability(mean_rho=mean_rho, matrix=mat, seeds=models)


def cross_model_icc(per_model: dict[str, GameMultiSeed]) -> float:
    """ICC(C,1) Shrout–Fleiss two-way random-effects single-rater consistency
    on the (target × model) matrix of per-model mean bri."""
    common, per_model_map = per_model_target_means(per_model)
    models = sorted(per_model_map.keys())
    if len(common) < 2 or len(models) < 2:
        return 0.0
    rows = []
    for h in common:
        rows.append([per_model_map[m].get(h, np.nan) for m in models])
    M = np.asarray(rows, dtype=float)
    M = M[~np.isnan(M).any(axis=1)]
    n_t, n_m = M.shape
    if n_t < 2 or n_m < 2:
        return 0.0
    grand = M.mean()
    target_means = M.mean(axis=1)
    rater_means = M.mean(axis=0)
    SST = ((M - grand) ** 2).sum()
    SSBT = n_m * ((target_means - grand) ** 2).sum()
    SSBR = n_t * ((rater_means - grand) ** 2).sum()
    SSE = SST - SSBT - SSBR
    df_t = n_t - 1
    df_e = (n_t - 1) * (n_m - 1)
    if df_t == 0 or df_e == 0:
        return 0.0
    MSBT = SSBT / df_t
    MSE = SSE / df_e if SSE >= 0 else 0.0
    denom = MSBT + (n_m - 1) * MSE
    if denom <= 0:
        return 0.0
    return float(np.clip((MSBT - MSE) / denom, 0.0, 1.0))


def sigma_sim_per_model_per_arena(
    per_model: dict[str, GameMultiSeed], *, round_num: int = 5,
) -> dict[str, list[float]]:
    """Per model, list of σ_sim values (one per (target, seed) pair) at the
    given round. Empty list when no data available."""
    out: dict[str, list[float]] = {}
    for model, gms in per_model.items():
        stds: list[float] = []
        for tss in gms.targets.values():
            for sr in tss.runs:
                arr = sr.sim_distances.get(round_num) if sr.sim_distances else None
                if not arr or len(arr) < 2:
                    continue
                # Short-circuit identical values to exactly 0.0 (avoid FP
                # residue from `np.std`, which otherwise returns ~5e-17 for
                # 20 bit-identical floats).
                a = np.asarray(arr, dtype=float)
                if float(a.max() - a.min()) == 0.0:
                    stds.append(0.0)
                else:
                    stds.append(float(np.std(a, ddof=1)))
        out[model] = stds
    return out


def gemma_seed_mean_bri(
    gemma_pool: MultiSeedPool, arena: str,
) -> dict[str, float]:
    """{target_hash: mean across seeds of best_improvement_pct} for the
    given arena. Empty if the arena is absent."""
    gms = gemma_pool.games.get(arena)
    if gms is None:
        return {}
    out: dict[str, float] = {}
    for tss in gms.targets.values():
        vals = [best_improvement_pct(sr) for sr in tss.runs]
        vals = [v for v in vals if v is not None]
        if vals:
            out[tss.target] = float(np.mean(vals))
    return out
