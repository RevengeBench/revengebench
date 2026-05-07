"""Noise-decomposition metrics over a `MultiSeedPool`.

All public functions take a `GameMultiSeed` (one game's worth of seeded data)
and return a small frozen result dataclass. Aggregation across games is done
in figure code.

Metrics implemented:
- `within_round_sim_variance(g, r)` — std across the 20 per-opponent distances
  per (target, seed), aggregated. The "irreducible noise floor."
- `across_seed_variance_at_target_round(g, r)` — std of round-r mean distance
  across seeds, aggregated across targets. "What 5 seeds buy you."
- `across_target_std_at_round(g, r)` — std of per-target means at round r.
  The "signal" band.
- `icc_consistency(g)` — ICC(C,1) two-way random-effects, single-rater,
  consistency form on the (target × seed) `bri` matrix. Closed-form.
- `target_ranking_stability(g)` — pairwise Spearman rho between seeds on the
  per-target bri ranking. Returns mean rho + the n×n matrix.
- `paired_round0_test(g)` — per round k≥1, one-sided Wilcoxon over (target,
  seed) on `(d_k - d_0)`. H1: round-k distance < round-0 distance.
- `bootstrap_ci_bri(g, n_boot, seed, alpha)` — hierarchical bootstrap CI on
  the mean of `best_improvement_pct` across (target × seed). Resamples
  targets with replacement, then seeds within each chosen target with
  replacement.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from plotting.paper.seed_variance.multi_seed_loader import GameMultiSeed


@dataclass(frozen=True)
class StdSummary:
    mean_std: float
    median_std: float
    p25: float
    p75: float
    n_observations: int


@dataclass(frozen=True)
class RankingStability:
    mean_rho: float
    matrix: np.ndarray  # shape (n_seeds, n_seeds)
    seeds: list[int]


@dataclass(frozen=True)
class PairedTestResult:
    p_value_per_round: dict[int, float]
    median_diff_per_round: dict[int, float]
    n_targets: int
    n_seeds: int


def _summary_from_stds(stds: list[float]) -> StdSummary:
    if not stds:
        return StdSummary(0.0, 0.0, 0.0, 0.0, 0)
    a = np.asarray(stds)
    return StdSummary(
        mean_std=float(a.mean()),
        median_std=float(np.median(a)),
        p25=float(np.percentile(a, 25)),
        p75=float(np.percentile(a, 75)),
        n_observations=len(stds),
    )


def best_improvement_pct(sr) -> float | None:
    """Compute best improvement % from round 0 to any later round.

    Public helper — also used by `fig_per_target_seed_spread` and the
    cross-model `multi_model` module.
    """
    d0 = sr.distance_history.get(0)
    if d0 is None or d0 <= 0:
        return None
    later = [sr.distance_history[r] for r in range(1, sr.n_rounds + 1)
             if r in sr.distance_history]
    if not later:
        return None
    return max(0.0, (d0 - min(later)) / d0) * 100.0


def within_round_sim_variance(game: GameMultiSeed, round_num: int) -> StdSummary:
    stds: list[float] = []
    for tss in game.targets.values():
        for sr in tss.runs:
            arr = sr.sim_distances.get(round_num) if sr.sim_distances else None
            if not arr or len(arr) < 2:
                continue
            stds.append(float(np.std(arr, ddof=1)))
    return _summary_from_stds(stds)


def across_seed_variance_at_target_round(
    game: GameMultiSeed, round_num: int
) -> StdSummary:
    stds: list[float] = []
    for tss in game.targets.values():
        vals = [sr.distance_history.get(round_num) for sr in tss.runs]
        vals = [v for v in vals if v is not None]
        if len(vals) < 2:
            continue
        stds.append(float(np.std(vals, ddof=1)))
    return _summary_from_stds(stds)


def across_target_std_at_round(game: GameMultiSeed, round_num: int) -> float:
    """Std of per-target means at round_num; the 'signal' band."""
    means: list[float] = []
    for tss in game.targets.values():
        vals = [sr.distance_history.get(round_num) for sr in tss.runs]
        vals = [v for v in vals if v is not None]
        if vals:
            means.append(float(np.mean(vals)))
    return float(np.std(means, ddof=1)) if len(means) >= 2 else 0.0


def _bri_matrix(game: GameMultiSeed) -> tuple[np.ndarray, list[int]]:
    """Return (M, seeds) where M[t, s] = bri for target t, seed s.
    NaN where a value is missing. Targets with all-NaN rows are dropped."""
    seeds_present = sorted({sr.seed for tss in game.targets.values() for sr in tss.runs})
    seed_idx = {s: i for i, s in enumerate(seeds_present)}
    rows: list[list[float]] = []
    for tss in game.targets.values():
        row = [np.nan] * len(seeds_present)
        for sr in tss.runs:
            v = best_improvement_pct(sr)
            if v is not None:
                row[seed_idx[sr.seed]] = v
        rows.append(row)
    M = np.asarray(rows, dtype=float)
    if M.size:
        keep = ~np.isnan(M).all(axis=1)
        M = M[keep]
    return M, seeds_present


def icc_consistency(game: GameMultiSeed) -> float:
    """ICC(C,1), Shrout–Fleiss two-way random-effects single-rater consistency."""
    M, _ = _bri_matrix(game)
    if M.size == 0:
        return 0.0
    M = M[~np.isnan(M).any(axis=1)]
    n_t, n_s = M.shape
    if n_t < 2 or n_s < 2:
        return 0.0
    grand = M.mean()
    target_means = M.mean(axis=1)
    seed_means = M.mean(axis=0)
    SST = ((M - grand) ** 2).sum()
    SSBT = n_s * ((target_means - grand) ** 2).sum()
    SSBR = n_t * ((seed_means - grand) ** 2).sum()
    SSE = SST - SSBT - SSBR
    df_t = n_t - 1
    df_e = (n_t - 1) * (n_s - 1)
    if df_t == 0 or df_e == 0:
        return 0.0
    MSBT = SSBT / df_t
    MSE = SSE / df_e if SSE >= 0 else 0.0
    denom = MSBT + (n_s - 1) * MSE
    if denom <= 0:
        return 0.0
    return float(np.clip((MSBT - MSE) / denom, 0.0, 1.0))


def target_ranking_stability(game: GameMultiSeed) -> RankingStability:
    """Pairwise Spearman rho between seeds on per-target `bri` rankings."""
    from scipy import stats

    M, seeds = _bri_matrix(game)
    n = len(seeds)
    if n < 2 or M.shape[0] < 3:
        return RankingStability(mean_rho=1.0, matrix=np.eye(max(n, 1)), seeds=seeds)
    # M is (targets × seeds). Transpose so rows=seeds for pairwise iteration.
    M_seed_first = M.T
    mat = np.eye(n)
    rhos: list[float] = []
    for i in range(n):
        for j in range(i + 1, n):
            mask = ~(np.isnan(M_seed_first[i]) | np.isnan(M_seed_first[j]))
            if mask.sum() < 3:
                rho = np.nan
            else:
                rho_val, _ = stats.spearmanr(
                    M_seed_first[i, mask], M_seed_first[j, mask]
                )
                rho = float(rho_val) if not np.isnan(rho_val) else 0.0
            mat[i, j] = mat[j, i] = rho
            if not np.isnan(rho):
                rhos.append(rho)
    mean_rho = float(np.mean(rhos)) if rhos else 1.0
    return RankingStability(mean_rho=mean_rho, matrix=mat, seeds=seeds)


def paired_round0_test(game: GameMultiSeed) -> PairedTestResult:
    """Per round k≥1, paired Wilcoxon over (target × seed) on (d_k − d_0)."""
    from scipy import stats

    rounds_present = sorted(
        {
            r
            for tss in game.targets.values()
            for sr in tss.runs
            for r in sr.distance_history
            if r >= 1
        }
    )
    p_per_round: dict[int, float] = {}
    median_per_round: dict[int, float] = {}
    n_targets = len(game.targets)
    n_seeds = len({sr.seed for tss in game.targets.values() for sr in tss.runs})
    for r in rounds_present:
        diffs: list[float] = []
        for tss in game.targets.values():
            for sr in tss.runs:
                d0 = sr.distance_history.get(0)
                dk = sr.distance_history.get(r)
                if d0 is None or dk is None:
                    continue
                diffs.append(dk - d0)
        if not diffs:
            continue
        median_per_round[r] = float(np.median(diffs))
        if all(d == 0 for d in diffs):
            p_per_round[r] = 1.0
            continue
        try:
            _, p = stats.wilcoxon(diffs, alternative="less")  # H1: d_k < d_0
        except ValueError:
            p = 1.0
        p_per_round[r] = float(p)
    return PairedTestResult(
        p_value_per_round=p_per_round,
        median_diff_per_round=median_per_round,
        n_targets=n_targets,
        n_seeds=n_seeds,
    )


def bootstrap_ci_bri(
    game: GameMultiSeed,
    *,
    n_boot: int = 2000,
    seed: int = 0,
    alpha: float = 0.05,
) -> tuple[float, float, float]:
    """Hierarchical bootstrap on mean(best_improvement_pct).

    Resamples targets with replacement, then seeds within each chosen target
    with replacement. Returns (lower, point_estimate, upper) where the
    point_estimate is the SAMPLE mean of best_improvement_pct across all
    (target, seed) pairs in the original data — NOT the mean of the
    bootstrap distribution (which is biased relative to the sample mean,
    especially for small N). The (lower, upper) bounds are the bootstrap
    quantiles at the given alpha.
    """
    rng = np.random.default_rng(seed)
    targets = list(game.targets.values())
    if not targets:
        return (0.0, 0.0, 0.0)

    # Sample point estimate: mean of best_improvement_pct across every
    # (target, seed) pair that produced a value.
    sample_vals: list[float] = []
    for tss in targets:
        for sr in tss.runs:
            v = best_improvement_pct(sr)
            if v is not None:
                sample_vals.append(v)
    if not sample_vals:
        return (0.0, 0.0, 0.0)
    sample_mean = float(np.mean(sample_vals))

    # Bootstrap distribution for the CI bounds.
    n = len(targets)
    boots: list[float] = []
    for _ in range(n_boot):
        chosen_t = rng.integers(0, n, size=n)
        bri_vals: list[float] = []
        for ti in chosen_t:
            runs = targets[ti].runs
            if not runs:
                continue
            chosen_s = rng.integers(0, len(runs), size=len(runs))
            for si in chosen_s:
                v = best_improvement_pct(runs[si])
                if v is not None:
                    bri_vals.append(v)
        if bri_vals:
            boots.append(float(np.mean(bri_vals)))
    if not boots:
        return (sample_mean, sample_mean, sample_mean)
    arr = np.asarray(boots)
    lo = float(np.quantile(arr, alpha / 2))
    hi = float(np.quantile(arr, 1 - alpha / 2))
    return (lo, sample_mean, hi)
