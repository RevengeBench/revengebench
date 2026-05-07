# tests/plotting/paper/test_metrics.py
"""Pure-function tests for derived metrics over GamePool."""
from __future__ import annotations

import math

from plotting.paper import metrics
from plotting.paper.schema import GamePool, TargetRun


def _run(*, distances: dict[int, float],
         evaluation_failed: dict[int, bool] | None = None,
         per_round_failures: dict[int, dict] | None = None,
         per_round_probes: dict[int, int] | None = None) -> TargetRun:
    n_rounds = max(distances)
    return TargetRun(
        game="huskybench", target="t", target_display="t", seed=42, n_rounds=n_rounds,
        distances=distances,
        evaluation_failed=evaluation_failed or {r: False for r in distances if r > 0},
        exit_status={}, per_round_failures=per_round_failures or {},
        per_round_probes=per_round_probes or {}, total_probe_count=0,
        total_usage={"prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0,
                     "answer_tokens": 0, "api_calls": 0, "cost": 0.0},
        per_round_usage={}, best_distance=min(distances.values()),
        best_round=min(distances, key=distances.get),
    )


def _gp(runs: list[TargetRun]) -> GamePool:
    return GamePool(model="X", game="HuskyBench", runs=runs)


def test_pct_improvement_basic():
    runs = [_run(distances={0: 1.0, 1: 0.5}), _run(distances={0: 1.0, 1: 0.0})]
    mean, sem = metrics.pct_improvement_over_basis(_gp(runs))
    assert mean == 75.0  # mean of 50% and 100%
    assert sem > 0


def test_pct_improvement_drops_targets_without_basis():
    """A target with d0=None contributes nothing to numerator or denominator."""
    runs = [_run(distances={1: 0.5}), _run(distances={0: 1.0, 1: 0.5})]
    runs[0] = TargetRun(**{**runs[0].__dict__, "distances": {1: 0.5}})  # no round 0
    mean, _ = metrics.pct_improvement_over_basis(_gp(runs))
    assert mean == 50.0


def test_pct_improvement_caps_at_100():
    runs = [_run(distances={0: 0.5, 1: -0.1})]  # nonsense negative — cap at 100
    mean, _ = metrics.pct_improvement_over_basis(_gp(runs))
    assert mean == 100.0


def test_failed_submission_rate_eval_and_no_submit():
    runs = [_run(
        distances={0: 0.5, 1: 0.4, 2: 0.4, 3: 0.4, 4: 0.4, 5: 0.4},
        per_round_failures={
            1: {"eval_fail": False, "no_submit": False},
            2: {"eval_fail": True,  "no_submit": False},
            3: {"eval_fail": False, "no_submit": True},
            4: {"eval_fail": False, "no_submit": False},
            5: {"eval_fail": False, "no_submit": False},
        },
    )]
    eval_rate, no_submit_rate = metrics.failed_submission_rates(_gp(runs))
    assert eval_rate == 0.2  # 1 of 5
    assert no_submit_rate == 0.2  # 1 of 5


def test_probes_per_round_breakdown():
    runs = [_run(distances={0: 0.5, 1: 0.4, 2: 0.4, 3: 0.4, 4: 0.4, 5: 0.4},
                 per_round_probes={1: 10, 2: 8, 3: 5, 4: 7, 5: 6})]
    means = metrics.probes_per_round(_gp(runs))
    assert means == {1: 10.0, 2: 8.0, 3: 5.0, 4: 7.0, 5: 6.0}


def test_mean_curve_per_round_handles_missing_rounds():
    """If a target's distance_history is missing a round, that round's mean
    excludes that target."""
    runs = [
        _run(distances={0: 0.5, 1: 0.3, 2: 0.2}),
        _run(distances={0: 0.7, 1: 0.5}),  # missing round 2
    ]
    means, sems = metrics.mean_curve_per_round(_gp(runs))
    assert means[0] == 0.6  # (0.5+0.7)/2
    assert means[1] == 0.4
    assert means[2] == 0.2  # only one target contributes
    assert sems[2] == 0.0
