# plotting/paper/metrics.py
"""Pure functions over GamePool. Each returns scalar(s) suitable for plotting."""
from __future__ import annotations

import math

import numpy as np

from plotting.paper.schema import GamePool


def pct_improvement_over_basis(gp: GamePool) -> tuple[float, float]:
    """Mean % reduction (capped at 100) from round-0 to best of rounds 1..N.

    Returns (mean, sem). Targets without a round-0 distance are excluded.
    """
    vals = []
    for r in gp.runs:
        d0 = r.distances.get(0)
        if d0 is None:
            continue
        if d0 <= 0:
            vals.append(0.0)
            continue
        best = r.best_distance_rounds_1_to_n()
        if best is None:
            vals.append(0.0)
            continue
        imp = max(0.0, (d0 - best) / d0) * 100.0
        vals.append(min(imp, 100.0))
    if not vals:
        return (0.0, 0.0)
    mean = float(np.mean(vals))
    sem = float(np.std(vals, ddof=1) / np.sqrt(len(vals))) if len(vals) > 1 else 0.0
    return (mean, sem)


def failed_submission_rates(gp: GamePool) -> tuple[float, float]:
    """(eval_fail_rate, no_submit_rate) over all (target, round) pairs in 1..N."""
    total = sum(r.n_rounds for r in gp.runs)
    if total == 0:
        return (0.0, 0.0)
    eval_fail = no_submit = 0
    for r in gp.runs:
        for rnd in range(1, r.n_rounds + 1):
            f = r.per_round_failures.get(rnd, {})
            if f.get("eval_fail"):
                eval_fail += 1
            if f.get("no_submit"):
                no_submit += 1
    return (eval_fail / total, no_submit / total)


def probes_per_round(gp: GamePool) -> dict[int, float]:
    """Per-round mean probe count across targets."""
    if not gp.runs:
        return {}
    n_rounds = max(r.n_rounds for r in gp.runs)
    out: dict[int, float] = {}
    for rnd in range(1, n_rounds + 1):
        counts = [r.per_round_probes[rnd] for r in gp.runs if rnd in r.per_round_probes]
        if counts:
            out[rnd] = float(np.mean(counts))
    return out


def mean_curve_per_round(gp: GamePool) -> tuple[dict[int, float], dict[int, float]]:
    """Per-round (mean, sem) of distance, dropping evaluation_failed, None,
    and non-finite values."""
    if not gp.runs:
        return {}, {}
    max_round = max(r.n_rounds for r in gp.runs)
    means: dict[int, float] = {}
    sems: dict[int, float] = {}
    for rnd in range(0, max_round + 1):
        vals = []
        for r in gp.runs:
            d = r.distances.get(rnd)
            if d is None:
                continue
            if r.evaluation_failed.get(rnd, False):
                continue
            if not math.isfinite(d):
                continue
            vals.append(d)
        if not vals:
            continue
        a = np.asarray(vals)
        means[rnd] = float(a.mean())
        sems[rnd] = float(a.std(ddof=1) / np.sqrt(len(a))) if len(a) > 1 else 0.0
    return means, sems


def probe_failure_rate_per_round(gp: GamePool) -> dict[int, float]:
    """Mean per-round probe-failure count across targets, only for runs that
    have `per_round_probe_failures` populated. Returns {} if none do."""
    eligible = [r for r in gp.runs if r.per_round_probe_failures is not None]
    if not eligible:
        return {}
    n_rounds = max(r.n_rounds for r in eligible)
    out: dict[int, float] = {}
    for rnd in range(1, n_rounds + 1):
        counts = [r.per_round_probe_failures.get(rnd, 0) for r in eligible]
        if counts:
            out[rnd] = float(np.mean(counts))
    return out
