import json
from pathlib import Path

import pytest

from plotting.paper.seed_variance.multi_model import (
    cross_model_icc,
    cross_model_ranking_stability,
    gemma_seed_mean_bri,
    group_by_arena,
    load_seeded_models,
    per_model_target_means,
    sigma_sim_per_model_per_arena,
)


def _tiny_seeded_payload(model_name: str, target_to_bri: dict[str, float]) -> dict:
    """Build a minimal payload conforming to plotting.paper.schema."""
    runs = []
    for target, bri in target_to_bri.items():
        # bri = 100 * (d0 - min(later)) / d0 with d0 = 1.0 → min(later) = 1 - bri/100
        later_min = 1.0 - bri / 100.0
        runs.append({
            "game": "battlesnake",
            "target": target,
            "target_display": target,
            "seed": 42,
            "n_rounds": 6,
            "distances": {str(r): v for r, v in enumerate(
                [1.0, later_min, 0.6, 0.5, 0.4, later_min]
            )},
            "best_distance": later_min,
            "best_round": 5,
            "evaluation_failed": False,
            "exit_status": "completed",
            "per_round_failures": {},
            "per_round_probes": {},
            "total_probe_count": 0,
            "total_usage": {},
            "per_round_usage": {},
            "per_round_probe_failures": {},
            "total_probe_attempts": 0,
            "per_round_sim_distances": {str(r): [later_min] * 20 for r in range(6)},
            "per_round_sim_distance_stds": {str(r): 0.05 for r in range(6)},
        })
    return {
        "schema_version": "1",
        "model": model_name,
        "model_slug": model_name,
        "source_dir": "logs/test",
        "extracted_at": "2026-01-01T00:00:00",
        "n_runs": len(runs),
        "n_complete": len(runs),
        "summary": {"mean_best_distance": 0.5},
        "runs": runs,
    }


def _write(payload: dict, path: Path) -> Path:
    path.write_text(json.dumps(payload))
    return path


def test_load_seeded_models_returns_one_pool_per_path(tmp_path):
    pA = _write(_tiny_seeded_payload("modelA", {"tA": 80, "tB": 60, "tC": 40}),
                tmp_path / "A.json")
    pB = _write(_tiny_seeded_payload("modelB", {"tA": 70, "tB": 65, "tC": 35}),
                tmp_path / "B.json")
    pools = load_seeded_models([pA, pB])
    assert len(pools) == 2
    assert {pool.model for pool in pools} == {"modelA", "modelB"}


def test_group_by_arena(tmp_path):
    pA = _write(_tiny_seeded_payload("modelA", {"tA": 80, "tB": 60}),
                tmp_path / "A.json")
    pB = _write(_tiny_seeded_payload("modelB", {"tA": 70, "tB": 65}),
                tmp_path / "B.json")
    pools = load_seeded_models([pA, pB])
    grouped = group_by_arena(pools)
    assert set(grouped) == {"BattleSnake"}
    assert set(grouped["BattleSnake"]) == {"modelA", "modelB"}


def test_cross_model_ranking_perfect_when_orderings_match(tmp_path):
    # Both models rank tA > tB > tC by bri.
    pA = _write(_tiny_seeded_payload("modelA", {"tA": 80, "tB": 60, "tC": 40}),
                tmp_path / "A.json")
    pB = _write(_tiny_seeded_payload("modelB", {"tA": 70, "tB": 50, "tC": 30}),
                tmp_path / "B.json")
    pools = load_seeded_models([pA, pB])
    grouped = group_by_arena(pools)
    res = cross_model_ranking_stability(grouped["BattleSnake"])
    assert res.mean_rho == pytest.approx(1.0)


def test_cross_model_icc_one_when_models_agree(tmp_path):
    pA = _write(_tiny_seeded_payload("modelA", {"tA": 80, "tB": 60, "tC": 40}),
                tmp_path / "A.json")
    pB = _write(_tiny_seeded_payload("modelB", {"tA": 80, "tB": 60, "tC": 40}),
                tmp_path / "B.json")
    pools = load_seeded_models([pA, pB])
    grouped = group_by_arena(pools)
    icc = cross_model_icc(grouped["BattleSnake"])
    assert icc == pytest.approx(1.0, abs=0.01)


def test_sigma_sim_per_model_per_arena_returns_per_model_lists(tmp_path):
    pA = _write(_tiny_seeded_payload("modelA", {"tA": 80, "tB": 60}),
                tmp_path / "A.json")
    pools = load_seeded_models([pA])
    grouped = group_by_arena(pools)
    out = sigma_sim_per_model_per_arena(grouped["BattleSnake"], round_num=5)
    assert "modelA" in out
    # All sims identical → σ = 0
    assert all(v == 0.0 for v in out["modelA"])
    assert len(out["modelA"]) == 2  # 2 targets × 1 seed
