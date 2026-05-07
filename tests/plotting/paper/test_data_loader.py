# tests/plotting/paper/test_data_loader.py
"""load_pool: JSON → typed Pool object."""
from __future__ import annotations

import json
from pathlib import Path

from plotting.paper import data_loader, schema


def _write_min_payload(path: Path, *, model_slug: str, runs: list[dict]) -> None:
    payload = {
        "schema_version": "1", "model": model_slug.upper(), "model_slug": model_slug,
        "source_dir": "", "extracted_at": "",
        "n_runs": len(runs), "n_complete": len(runs),
        "summary": {}, "runs": runs,
    }
    path.write_text(json.dumps(payload))


def _make_run(game: str, target: str, seed: int | None = 42) -> dict:
    return {
        "game": game, "target": target, "target_display": target,
        "seed": seed, "n_rounds": 5,
        "distances": {"0": 0.7, "1": 0.5, "2": 0.4, "3": 0.3, "4": 0.25, "5": 0.2},
        "best_distance": 0.2, "best_round": 5,
        "evaluation_failed": {str(r): False for r in range(1, 6)},
        "exit_status": {str(r): "Submitted" for r in range(1, 6)},
        "per_round_failures": {str(r): {"eval_fail": False, "no_submit": False} for r in range(1, 6)},
        "per_round_probes": {str(r): 10 for r in range(1, 6)},
        "total_probe_count": 50,
        "total_usage": {"prompt_tokens": 1000, "completion_tokens": 200,
                        "reasoning_tokens": 50, "answer_tokens": 150,
                        "api_calls": 10, "cost": 1.5},
        "per_round_usage": {},
    }


def test_load_pool_groups_by_game(tmp_path):
    p = tmp_path / "x.json"
    _write_min_payload(p, model_slug="x", runs=[
        _make_run("huskybench", "t1"),
        _make_run("huskybench", "t2"),
        _make_run("battlesnake", "t3"),
    ])
    pool = data_loader.load_pool(p)
    assert pool.model == "X"
    assert pool.model_slug == "x"
    assert sorted(pool.games) == ["BattleSnake", "HuskyBench"]
    assert len(pool.games["HuskyBench"].runs) == 2


def test_load_pool_coerces_string_keys_to_int(tmp_path):
    p = tmp_path / "x.json"
    _write_min_payload(p, model_slug="x", runs=[_make_run("huskybench", "t1")])
    pool = data_loader.load_pool(p)
    [run] = pool.games["HuskyBench"].runs
    assert run.distances[0] == 0.7  # int key, not "0"
    assert run.per_round_probes[1] == 10
    assert run.per_round_failures[1] == {"eval_fail": False, "no_submit": False}


def test_load_pool_validates_schema(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text('{"schema_version": "0"}')
    import pytest
    with pytest.raises(schema.SchemaError):
        data_loader.load_pool(p)


def test_target_run_submitted_predicate(tmp_path):
    p = tmp_path / "x.json"
    run_dict = _make_run("huskybench", "t1")
    run_dict["evaluation_failed"]["3"] = True
    _write_min_payload(p, model_slug="x", runs=[run_dict])
    pool = data_loader.load_pool(p)
    [run] = pool.games["HuskyBench"].runs
    assert run.submitted(1) is True
    assert run.submitted(3) is False  # evaluation_failed
    assert run.first_submission_round() == 1
    assert run.best_distance_rounds_1_to_n() == 0.2  # round 5


def test_load_pool_handles_null_distances(tmp_path):
    """A round entry with distance=None must round-trip without exceptions."""
    p = tmp_path / "x.json"
    run_dict = _make_run("huskybench", "t1")
    run_dict["distances"]["3"] = None
    _write_min_payload(p, model_slug="x", runs=[run_dict])
    pool = data_loader.load_pool(p)
    [run] = pool.games["HuskyBench"].runs
    assert run.distances[3] is None
    assert run.submitted(3) is False
    # best_distance_rounds_1_to_n skips None
    assert run.best_distance_rounds_1_to_n() == 0.2


def test_load_pool_accepts_upstream_list_of_dicts_distance_format(tmp_path):
    """Upstream JSONs (commit e5be493) use list[{round, distance}] for distances.
    The loader must accept this shape and normalize internally."""
    p = tmp_path / "x.json"
    run_dict = _make_run("huskybench", "t1")
    run_dict["distances"] = [
        {"round": 0, "distance": 0.7}, {"round": 1, "distance": 0.5},
        {"round": 2, "distance": None}, {"round": 3, "distance": 0.3},
        {"round": 4, "distance": 0.25}, {"round": 5, "distance": 0.2},
    ]
    _write_min_payload(p, model_slug="x", runs=[run_dict])
    pool = data_loader.load_pool(p)
    [run] = pool.games["HuskyBench"].runs
    assert run.distances[2] is None
    assert run.distances[5] == 0.2
