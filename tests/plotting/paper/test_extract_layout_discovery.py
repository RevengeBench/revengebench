# tests/plotting/paper/test_extract_layout_discovery.py
"""Layout-discovery: walk both old and new log layouts."""
from __future__ import annotations

from plotting.paper import extract


def test_discover_old_layout(make_old_layout):
    run_dir = make_old_layout(games=["huskybench", "battlesnake"], targets_per_game=2)
    specs = sorted(extract.discover_runs(run_dir), key=lambda s: (s.game, s.target))
    assert len(specs) == 4
    assert all(s.seed is None for s in specs)
    assert {s.game for s in specs} == {"huskybench", "battlesnake"}
    # data_dir is where metadata.json lives — for old layout, target_dir itself
    for s in specs:
        assert (s.data_dir / "metadata.json").exists()


def test_discover_new_layout(make_new_layout):
    run_dir = make_new_layout(games=["huskybench"], targets_per_game=3, seeds=[42, 100])
    specs = sorted(extract.discover_runs(run_dir), key=lambda s: (s.target, s.seed))
    assert len(specs) == 6
    assert all(s.seed in (42, 100) for s in specs)
    for s in specs:
        assert (s.data_dir / "metadata.json").exists()
        assert s.data_dir.name == f"seed{s.seed}"


def test_discover_skips_non_game_dirs(make_old_layout, tmp_path):
    run_dir = make_old_layout()
    # Stray top-level dir without metadata.json children
    (run_dir / "wandb").mkdir()
    (run_dir / "wandb" / "logs").mkdir()
    specs = list(extract.discover_runs(run_dir))
    assert all(s.game != "wandb" for s in specs)
