# tests/plotting/paper/test_extract_sim_distances.py
"""extract_sim_distances: stream traces.json out of round_<R>.tar.gz."""
from __future__ import annotations

import json
import tarfile
from io import BytesIO
from pathlib import Path

from plotting.paper import extract


def _make_round_tarball(round_dir: Path, *, round_num: int,
                        per_simulation_distances: list[float],
                        distance_std: float | None) -> None:
    """Build rounds/round_<R>.tar.gz containing <R>/traces.json."""
    round_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "per_simulation": [{"mean_distance": d} for d in per_simulation_distances],
        "distance_std": distance_std,
    }
    payload_bytes = json.dumps(payload).encode()
    tar_path = round_dir / f"round_{round_num}.tar.gz"
    with tarfile.open(tar_path, "w:gz") as tf:
        info = tarfile.TarInfo(name=f"{round_num}/traces.json")
        info.size = len(payload_bytes)
        tf.addfile(info, BytesIO(payload_bytes))


def test_extract_sim_distances_reads_two_rounds(tmp_path):
    rounds_dir = tmp_path / "rounds"
    _make_round_tarball(rounds_dir, round_num=1,
                        per_simulation_distances=[0.5, 0.6, 0.7], distance_std=0.08)
    _make_round_tarball(rounds_dir, round_num=2,
                        per_simulation_distances=[0.3, 0.4], distance_std=0.05)
    sims, stds = extract.extract_sim_distances(tmp_path, n_rounds=5)
    assert sims == {"1": [0.5, 0.6, 0.7], "2": [0.3, 0.4]}
    assert stds == {"1": 0.08, "2": 0.05}


def test_extract_sim_distances_returns_none_when_no_tarballs(tmp_path):
    sims, stds = extract.extract_sim_distances(tmp_path, n_rounds=5)
    assert sims is None
    assert stds is None


def test_extract_sim_distances_skips_missing_round_files(tmp_path):
    rounds_dir = tmp_path / "rounds"
    _make_round_tarball(rounds_dir, round_num=3,
                        per_simulation_distances=[0.2], distance_std=0.0)
    sims, stds = extract.extract_sim_distances(tmp_path, n_rounds=5)
    # Only round 3 present — others absent, not zero.
    assert sims == {"3": [0.2]}
    assert "1" not in sims
