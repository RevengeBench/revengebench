#!/usr/bin/env python3
"""
Compute pool-mean baseline distances from a pool log directory.

Reads pool log metadata.json files and computes the round-0 (d0) baseline
distance per (game, target) — the "no-learning" reference used in paper figures.
Writes pool_mean.json to the output directory.

Usage:
    # Extract from one pool log dir:
    python -m plotting.paper.compute_pool_mean <pool_dir> \
        --output-dir plotting/paper/results

    # Multiple pool dirs (distances are averaged across all):
    python -m plotting.paper.compute_pool_mean <pool_dir1> <pool_dir2> \
        --output-dir plotting/paper/results
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

# ═══════════════════════════════════════════════════════════════════════════
# Pool log extraction (from metadata.json files)
# ═══════════════════════════════════════════════════════════════════════════

def extract_pool_mean(pool_dir: Path) -> list[dict]:
    """Read metadata.json files from a pool log directory; extract d0 distances.

    Supports both layouts:
      OLD: <pool_dir>/<game>/target<hash>/metadata.json
      NEW: <pool_dir>/<game>/target<hash>/seed<N>/metadata.json
    """
    meta_files = sorted(pool_dir.rglob("metadata.json"))
    if not meta_files:
        print(f"  WARN: No metadata.json found in {pool_dir}", file=sys.stderr)
        return []

    per_entry = []
    for mf in meta_files:
        try:
            data = json.loads(mf.read_text())
        except (json.JSONDecodeError, OSError) as e:
            print(f"  WARN: Could not read {mf}: {e}", file=sys.stderr)
            continue

        game_raw = data.get("game")
        target = data.get("target")
        if not target:
            continue
        # game field may be a dict (with a "name" key) or a plain string
        if isinstance(game_raw, dict):
            game = str(game_raw.get("name", "")).lower()
        else:
            game = str(game_raw or "").lower()
        if not game:
            continue

        dh = data.get("distance_history") or {}
        d0 = dh.get("0") if isinstance(dh.get("0"), (int, float)) else dh.get(0)
        if d0 is None:
            continue

        per_entry.append({
            "game": game,
            "target": target,
            "mean_distance": float(d0),
            "source_file": str(mf),
        })

    return per_entry


def aggregate_pool_mean(per_target: list[dict]) -> dict:
    """Aggregate per-target d0 distances into per-game and overall statistics."""
    if not per_target:
        return {"per_game": {}, "overall": {"mean_distance": None, "n_targets": 0}}

    games = sorted(set(t["game"] for t in per_target))
    per_game = {}
    for game in games:
        dists = [t["mean_distance"] for t in per_target if t["game"] == game]
        per_game[game] = {
            "mean_distance": float(np.mean(dists)),
            "std_distance": float(np.std(dists)),
            "n_targets": len(dists),
            "per_target_distances": dists,
        }

    all_dists = [t["mean_distance"] for t in per_target]
    overall = {
        "mean_distance": float(np.mean(all_dists)),
        "std_distance": float(np.std(all_dists)),
        "n_targets": len(all_dists),
    }

    return {"overall": overall, "per_game": per_game}


# ═══════════════════════════════════════════════════════════════════════════
# Printing
# ═══════════════════════════════════════════════════════════════════════════

def _print_pool_mean(agg: dict):
    """Print pool-mean summary table."""
    if not agg["per_game"]:
        print("  (no data)")
        return
    print(f"  {'Game':<14} {'mean_dist':<12} {'std':<10} {'n_targets'}")
    print(f"  {'-'*46}")
    for game, stats in sorted(agg["per_game"].items()):
        print(f"  {game:<14} {stats['mean_distance']:<12.4f} "
              f"{stats['std_distance']:<10.4f} {stats['n_targets']}")
    print(f"  {'-'*46}")
    o = agg["overall"]
    print(f"  {'OVERALL':<14} {o['mean_distance']:<12.4f} "
          f"{o['std_distance']:<10.4f} {o['n_targets']}")
    print()


# ═══════════════════════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="Compute pool-mean baseline (d0 distances) from pool log directories.",
    )
    parser.add_argument(
        "pool_dirs", type=Path, nargs="+",
        help="Pool log directory (or directories) containing game/target/metadata.json",
    )
    parser.add_argument(
        "--output-dir", type=Path, default=Path("plotting/paper/results/"),
        help="Directory for output JSON files (default: plotting/paper/results/)",
    )
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)

    # Gather per-target entries from all pool dirs
    all_per_target: list[dict] = []
    for pool_dir in args.pool_dirs:
        print(f"[Pool-mean] Source: {pool_dir}")
        entries = extract_pool_mean(pool_dir)
        print(f"[Pool-mean]   found {len(entries)} (game, target) entries")
        all_per_target.extend(entries)

    agg = aggregate_pool_mean(all_per_target)

    pool_mean_results = {
        "baseline": "pool_mean",
        "description": (
            "Pool-mean baseline: average round-0 (d0) behavioral distance across all "
            "pool targets. Represents the no-learning reference level. "
            "Lower = easier game."
        ),
        "source_dirs": [str(p) for p in args.pool_dirs],
        "overall": agg["overall"],
        "per_game": agg["per_game"],
        "per_target": all_per_target,
    }

    pm_file = args.output_dir / "pool_mean.json"
    pm_file.write_text(json.dumps(pool_mean_results, indent=2) + "\n")
    print(f"[Pool-mean] Output: {pm_file}")
    _print_pool_mean(agg)

    print("Done.")


if __name__ == "__main__":
    main()
