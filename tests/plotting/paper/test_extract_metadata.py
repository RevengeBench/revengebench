# tests/plotting/paper/test_extract_metadata.py
"""parse_metadata: produce the run-level dict from metadata.json alone."""
from __future__ import annotations

import math

from plotting.paper import extract


def test_parse_metadata_old_layout(make_old_layout):
    run_dir = make_old_layout(targets_per_game=1)
    [spec] = list(extract.discover_runs(run_dir))
    rec = extract.parse_metadata(spec)
    assert rec["game"] == "huskybench"
    assert rec["target"] == "target00000000abcd1234"
    assert rec["target_display"] == "cs4-20250514"
    assert rec["seed"] is None
    assert rec["n_rounds"] == 5
    assert rec["distances"] == {"0": 0.7, "1": 0.5, "2": 0.4, "3": 0.3, "4": 0.25, "5": 0.2}
    assert math.isclose(rec["best_distance"], 0.2)
    assert rec["best_round"] == 5
    assert rec["evaluation_failed"] == {"1": False, "2": False, "3": False, "4": False, "5": False}
    assert rec["per_round_probes"] == {"1": 10, "2": 10, "3": 10, "4": 10, "5": 10}
    assert rec["total_probe_count"] == 50


def test_parse_metadata_new_layout_carries_seed(make_new_layout):
    run_dir = make_new_layout(seeds=[42])
    [spec] = list(extract.discover_runs(run_dir))[:1]
    rec = extract.parse_metadata(spec)
    assert rec["seed"] == 42


def test_parse_metadata_clamps_non_finite_distance(tmp_path):
    """Non-finite distances → 1.0 (worst); see plotting/inverse/data_loader.py:243-246."""
    import json as _json
    target_dir = tmp_path / "huskybench" / "target0000abcd"
    target_dir.mkdir(parents=True)
    (target_dir / "metadata.json").write_text(_json.dumps({
        "config": {"tournament": {"rounds": 5},
                   "players": [{"name": "target", "args": {"source_path": "x__abcd1234"}}]},
        "distance_history": {"0": 0.5, "1": float("inf")},
        "evaluation_failed": {"1": False},
        "agents": [],
        "total_probe_count": 0,
    }))
    spec = extract.RunSpec(game="huskybench", target="target0000abcd",
                            seed=None, target_dir=target_dir, data_dir=target_dir)
    rec = extract.parse_metadata(spec)
    assert rec["distances"]["1"] == 1.0  # clamped


def test_parse_metadata_preserves_null_distance(tmp_path):
    """A round with `null` in distance_history must NOT be clamped to 1.0;
    upstream commit e5be493 explicitly preserves None as 'no submission this round'."""
    import json as _json
    target_dir = tmp_path / "huskybench" / "target0000abcd"
    target_dir.mkdir(parents=True)
    (target_dir / "metadata.json").write_text(_json.dumps({
        "config": {"tournament": {"rounds": 5},
                   "players": [{"name": "target", "args": {"source_path": "x__abcd1234"}}]},
        "distance_history": {"0": 0.5, "1": None, "2": 0.3},
        "evaluation_failed": {"1": False, "2": False},
        "agents": [],
        "total_probe_count": 0,
    }))
    spec = extract.RunSpec(game="huskybench", target="target0000abcd",
                            seed=None, target_dir=target_dir, data_dir=target_dir)
    rec = extract.parse_metadata(spec)
    assert rec["distances"]["1"] is None
    assert rec["distances"]["2"] == 0.3
    # best_distance and best_round skip the None entry.
    assert rec["best_distance"] == 0.3
    assert rec["best_round"] == 2


def test_parse_metadata_failures_distinguish_eval_vs_no_submit(tmp_path):
    """eval_fail = submission_status != 'ok'; no_submit = exit_status 'LimitsExceeded'."""
    import json as _json
    target_dir = tmp_path / "huskybench" / "target0000abcd"
    target_dir.mkdir(parents=True)
    (target_dir / "metadata.json").write_text(_json.dumps({
        "config": {"tournament": {"rounds": 5},
                   "players": [{"name": "target", "args": {"source_path": "x__abcd1234"}}]},
        "distance_history": {"0": 0.5, "1": 0.4, "2": 0.4, "3": 0.4, "4": 0.4, "5": 0.4},
        "evaluation_failed": {"1": False, "2": True, "3": False, "4": False, "5": False},
        "submission_status_per_round": {"1": "ok", "2": "fail", "3": "ok", "4": "ok", "5": "ok"},
        "agents": [{
            "name": "learner",
            "agent_stats": {
                "1": {"exit_status": "Submitted"},
                "2": {"exit_status": "Submitted"},
                "3": {"exit_status": "LimitsExceeded"},
                "4": {"exit_status": "Submitted"},
                "5": {"exit_status": "Submitted"},
            }
        }],
        "total_probe_count": 0,
    }))
    spec = extract.RunSpec(game="huskybench", target="target0000abcd",
                            seed=None, target_dir=target_dir, data_dir=target_dir)
    rec = extract.parse_metadata(spec)
    assert rec["per_round_failures"]["2"] == {"eval_fail": True, "no_submit": False}
    assert rec["per_round_failures"]["3"] == {"eval_fail": False, "no_submit": True}
    assert rec["per_round_failures"]["1"] == {"eval_fail": False, "no_submit": False}


def test_extract_probe_failures_attributes_to_correct_round(tmp_path):
    """Probe-failure log lines fall into the round whose edit phase produced them.

    'Round N mean action distance' marks end of round N; subsequent
    'Inline probe failed' lines belong to round N+1.
    """
    target_dir = tmp_path / "huskybench" / "target0000abcd"
    target_dir.mkdir(parents=True)
    log_text = "\n".join([
        "Running inline probe #1",
        "Inline probe failed",  # round 1
        "Round 1 mean action distance: 0.5",
        "Running inline probe #2",
        "Inline probe failed",  # round 2
        "Inline probe failed",  # round 2
        "Round 2 mean action distance: 0.4",
        "Running inline probe #3",
        "Round 5 mean action distance: 0.3",  # jump to end
        "Inline probe failed",  # caps at round 5
    ])
    (target_dir / "tournament.log").write_text(log_text)
    pf, total = extract.extract_probe_failures(target_dir)
    assert pf == {1: 1, 2: 2, 3: 0, 4: 0, 5: 1}
    assert total == 3  # three "Running inline probe #" lines


def test_extract_probe_failures_returns_none_when_no_log(tmp_path):
    target_dir = tmp_path / "huskybench" / "target0000abcd"
    target_dir.mkdir(parents=True)
    pf, total = extract.extract_probe_failures(target_dir)
    assert pf is None
    assert total is None


def test_extract_probe_failures_falls_back_to_everything_log(tmp_path):
    target_dir = tmp_path / "huskybench" / "target0000abcd"
    target_dir.mkdir(parents=True)
    (target_dir / "everything.log").write_text(
        "Running inline probe #1\nInline probe failed\nRound 1 mean action distance: 0.5\n"
    )
    pf, total = extract.extract_probe_failures(target_dir)
    assert pf is not None
    assert total == 1
