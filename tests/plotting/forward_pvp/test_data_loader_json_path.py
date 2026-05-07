"""Test that forward_pvp.data_loader prefers extracted JSON when present.

Synthesises a minimal forward_pvp.json with a known shape and asserts each
of the three collectors returns it without touching disk logs.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from plotting.forward_pvp import data_loader as dl


@pytest.fixture
def fake_results_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    results = tmp_path / "results"
    results.mkdir()
    # Shape mirrors plotting/forward_pvp/extract.py output:
    #   results[model][game][thash][cond] = {rounds: {r: v}, rounds_std: {r: v}, mean_post_edit: float}
    #   per_seed[model][si_str][game][thash][cond] = {r_str: v}
    payload = {
        "models": ["gpt-5"],
        "games": ["battlesnake", "halite", "robocode", "robotrumble"],
        "conditions": ["blind", "recovered", "oracle"],
        "ood_distances": {},
        "model_summaries": {},
        "results": {
            "gpt-5": {
                "battlesnake": {
                    "263cb1cf": {
                        "blind": {
                            "rounds": {"0": 50.0, "1": 55.0},
                            "rounds_std": {"0": 1.0, "1": 2.0},
                            "mean_post_edit": 55.0,
                        },
                    },
                    "halite": {},
                    "robocode": {},
                    "robotrumble": {},
                },
                "halite": {},
                "robocode": {},
                "robotrumble": {},
            },
        },
        "per_seed": {
            "gpt-5": {
                "0": {
                    "battlesnake": {
                        "263cb1cf": {
                            "blind": {"0": 50.0, "1": 55.0},
                        },
                    },
                },
            },
        },
        "full_names": {
            "gpt-5": {
                "battlesnake": {
                    "263cb1cf": "battlesnake__263cb1cf3a8f",
                },
            },
        },
    }
    (results / "forward_pvp.json").write_text(json.dumps(payload))
    monkeypatch.setattr(dl, "RESULTS_DIR", results)
    return results


def test_collect_all_prefers_json(fake_results_dir, monkeypatch):
    # If the JSON is read, collect_all must NOT call the log-walking helper.
    called = {"log_walk": False}

    def _fake_logs():
        called["log_walk"] = True
        return {}, {}

    monkeypatch.setattr(dl, "_collect_all_from_logs", _fake_logs)
    data, data_std = dl.collect_all()
    assert called["log_walk"] is False
    assert isinstance(data, dict)
    assert isinstance(data_std, dict)
    assert "gpt-5" in data
    # Round keys must be cast back to int.
    assert data["gpt-5"]["battlesnake"]["263cb1cf"]["blind"][0] == 50.0


def test_collect_per_seed_prefers_json(fake_results_dir, monkeypatch):
    called = {"log_walk": False}

    def _fake_logs():
        called["log_walk"] = True
        return {}

    monkeypatch.setattr(dl, "_collect_per_seed_from_logs", _fake_logs)
    per_seed = dl.collect_per_seed()
    assert called["log_walk"] is False
    assert isinstance(per_seed, dict)
    assert "gpt-5" in per_seed
    # Seed index keys must be cast back to int.
    assert 0 in per_seed["gpt-5"]
    assert per_seed["gpt-5"][0]["battlesnake"]["263cb1cf"]["blind"][1] == 55.0


def test_collect_sim_data_prefers_json(fake_results_dir, monkeypatch):
    called = {"log_walk": False}

    def _fake_logs(model):
        called["log_walk"] = True
        return {}

    monkeypatch.setattr(dl, "_collect_sim_data_from_logs", _fake_logs)
    sim = dl.collect_sim_data("gpt-5")
    assert called["log_walk"] is False
    assert isinstance(sim, dict)
    # All games present, blind condition has one entry for battlesnake.
    assert "battlesnake" in sim
    assert any(entry["target"] == "263cb1cf" for entry in sim["battlesnake"]["blind"])


def test_collect_sim_data_json_returns_full_name(fake_results_dir):
    """JSON path must return the full target directory name (e.g.
    'battlesnake__263cb1cf3a8f'), matching the log-walking implementation,
    not the truncated 8-char thash."""
    sim = dl.collect_sim_data("gpt-5")
    entries = sim["battlesnake"]["blind"]
    matches = [e for e in entries if e["target"] == "263cb1cf"]
    assert len(matches) == 1
    assert matches[0]["full_name"] == "battlesnake__263cb1cf3a8f"
    # Sanity: full_name must NOT be the 8-char hash.
    assert matches[0]["full_name"] != "263cb1cf"
