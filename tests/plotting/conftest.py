# tests/plotting/conftest.py
"""Shared synthetic log-directory fixtures for plotting extractor tests.

Lifted from tests/plotting/paper/conftest.py so that ablation modules
(reset_memory/, etc.) can reuse the same fixtures without duplication.
Pytest walks up the directory tree, so fixtures defined here are
available to every test file under tests/plotting/.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest


def _write_metadata(target_dir: Path, *, distances: dict[int, float]) -> None:
    """Write a minimal valid metadata.json."""
    target_dir.mkdir(parents=True, exist_ok=True)
    meta = {
        "config": {
            "tournament": {"rounds": max(distances) if distances else 5},
            "players": [{"name": "target", "args": {"source_path": "data/inverse/targets/huskybench/cs4-20250514__abcd1234"}}],
        },
        "distance_history": {str(r): v for r, v in distances.items()},
        "evaluation_failed": {str(r): False for r in distances if r > 0},
        "submission_status_per_round": {str(r): "ok" for r in distances if r > 0},
        "agents": [{
            "name": "learner",
            "agent_stats": {
                str(r): {"exit_status": "Submitted", "probe_count": 10, "cost": 0.10}
                for r in distances if r > 0
            },
        }],
        "total_probe_count": 50,
    }
    (target_dir / "metadata.json").write_text(json.dumps(meta))


@pytest.fixture
def make_old_layout(tmp_path):
    """Build an OLD-layout log dir: target<hash>/metadata.json (no seed subdir).

    Returns a callable: make_old_layout(model="gpt-5", games=["huskybench"], targets_per_game=2).
    """
    def _make(model: str = "gpt-5", games: list[str] | None = None,
              targets_per_game: int = 2) -> Path:
        games = games or ["huskybench"]
        run_dir = tmp_path / f"{model.replace('-', '_').replace('.', '_')}_full_pool_20260429_172941"
        for game in games:
            for i in range(targets_per_game):
                target_dir = run_dir / game / f"target{i:08d}abcd1234"
                _write_metadata(target_dir, distances={0: 0.7, 1: 0.5, 2: 0.4, 3: 0.3, 4: 0.25, 5: 0.2})
        return run_dir
    return _make


@pytest.fixture
def make_new_layout(tmp_path):
    """Build a NEW-layout log dir: target<hash>/seed<N>/metadata.json."""
    def _make(model: str = "deepseek-v3.2", games: list[str] | None = None,
              targets_per_game: int = 2, seeds: list[int] | None = None) -> Path:
        games = games or ["huskybench"]
        seeds = seeds or [42]
        slug = model.replace('-', '_').replace('.', '_')
        run_dir = tmp_path / f"{slug}_full_pool_20260429_052727-{slug}"
        for game in games:
            for i in range(targets_per_game):
                for seed in seeds:
                    seed_dir = run_dir / game / f"target{i:08d}abcd1234" / f"seed{seed}"
                    _write_metadata(seed_dir, distances={0: 0.7, 1: 0.5, 2: 0.4, 3: 0.3, 4: 0.25, 5: 0.2})
        return run_dir
    return _make
