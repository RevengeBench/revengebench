#!/usr/bin/env python3
"""
Extract per-game mean distances for the method-comparison table.

Gathers results from four conditions:
  1. Probe (active)       — from plotting/paper/results/<model>.json
  2. No Probe (passive)   — from plotting/probe_ablation/results/<model>-no-probe.json
  3. CSRO (Desc-Only)     — from plotting/nl_summary/results/<model>-nl-observation.json
  4. ROTE (BPI)           — from plotting/bayesian_inference/results/<model>-bpi.json

Outputs a single JSON to plotting/paper/results/method_comparison.json following
the two-stage pipeline contract (Stage 2 reads only committed JSONs).

Usage:
    python -m plotting.paper.extract_method_comparison
    python -m plotting.paper.extract_method_comparison --models gpt-5.4-mini gpt-5
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[1]

# Source directories for each condition
SOURCES = {
    "probe":          SCRIPT_DIR / "results",
    "no_probe":       REPO_ROOT / "plotting" / "probe_ablation" / "results",
    "nl_observation": REPO_ROOT / "plotting" / "nl_summary" / "results",
    "bpi":            REPO_ROOT / "plotting" / "bayesian_inference" / "results",
}

# Filename patterns per condition: slug → filename
FILENAME_PATTERNS = {
    "probe":          "{slug}.json",
    "no_probe":       "{slug}-no-probe.json",
    "nl_observation": "{slug}-nl-observation.json",
    "bpi":            "{slug}-bpi.json",
}

GAMES = ["battlesnake", "halite", "huskybench", "robocode", "robotrumble"]
GAME_DISPLAY = {
    "battlesnake": "BattleSnake", "halite": "Halite",
    "huskybench": "HuskyBench", "robocode": "RoboCode",
    "robotrumble": "RobotRumble",
}

# Models to include (slug as used in filenames)
DEFAULT_MODELS = ["gpt-5.4-mini", "gpt-5"]


def _normalize_distances(rec_distances) -> dict[int, float | None]:
    """Accept dict-by-string-key or list-of-dicts form."""
    if isinstance(rec_distances, dict):
        return {int(k): (None if v is None else float(v)) for k, v in rec_distances.items()}
    out: dict[int, float | None] = {}
    for entry in rec_distances or []:
        out[int(entry["round"])] = (
            None if entry.get("distance") is None else float(entry["distance"])
        )
    return out


def _best_distance(distances: dict[int, float | None]) -> float | None:
    """Get best (min) valid distance across rounds >=1."""
    valid = [v for r, v in distances.items() if r >= 1 and v is not None and v < 1.0]
    return min(valid) if valid else None


def load_condition(condition: str, model_slug: str) -> dict[str, dict] | None:
    """Load results for one (condition, model) pair. Returns {game: {n, mean, std, targets}} or None."""
    src_dir = SOURCES[condition]
    filename = FILENAME_PATTERNS[condition].format(slug=model_slug)
    json_path = src_dir / filename
    if not json_path.exists():
        return None

    payload = json.loads(json_path.read_text())
    runs = payload.get("runs", [])
    if not runs:
        return None

    # Group by game
    by_game: dict[str, list[float]] = {g: [] for g in GAMES}
    for rec in runs:
        game = rec["game"].lower()
        if game not in by_game:
            continue
        distances = _normalize_distances(rec["distances"])
        # Use best_distance if present, else compute from distances
        bd = rec.get("best_distance")
        if bd is None:
            bd = _best_distance(distances)
        if bd is not None and bd < 1.0:
            by_game[game].append(bd)

    results = {}
    for game in GAMES:
        dists = by_game[game]
        if dists:
            results[game] = {
                "n": len(dists),
                "mean": float(np.mean(dists)),
                "std": float(np.std(dists)),
                "min": float(np.min(dists)),
                "max": float(np.max(dists)),
            }
    return results if results else None


def extract_comparison(model_slugs: list[str]) -> dict:
    """Build the full comparison payload."""
    models_data = {}
    for slug in model_slugs:
        conditions_data = {}
        for condition in ["probe", "no_probe", "nl_observation", "bpi"]:
            result = load_condition(condition, slug)
            if result:
                conditions_data[condition] = result
        if conditions_data:
            models_data[slug] = conditions_data

    # Build output
    payload = {
        "description": "Method comparison: per-game mean best-distance across conditions",
        "extracted_at": datetime.now(timezone.utc).isoformat(),
        "games": GAMES,
        "game_display": GAME_DISPLAY,
        "conditions": {
            "probe": "Active probing (full method)",
            "no_probe": "Passive observation only (no probes)",
            "nl_observation": "Description-only refinement (CSRO-style)",
            "bpi": "Bayesian Program Inference (ROTE-style)",
        },
        "models": models_data,
    }
    return payload


def print_summary(payload: dict) -> None:
    """Print a human-readable summary table."""
    games = payload["games"]
    header = f"{'Model':<16} {'Condition':<22} " + " ".join(f"{g:<12}" for g in games) + " Mean"
    print(header)
    print("-" * len(header))

    for slug, conditions in payload["models"].items():
        for cond, game_data in conditions.items():
            vals = []
            row = f"{slug:<16} {cond:<22} "
            for game in games:
                if game in game_data:
                    v = game_data[game]["mean"]
                    row += f"{v:<12.4f} "
                    vals.append(v)
                else:
                    row += f"{'--':<12} "
            if vals:
                row += f"{np.mean(vals):.4f}"
            print(row)
        print()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--models", nargs="+", default=DEFAULT_MODELS,
                   help="Model slugs to include (default: gpt-5.4-mini gpt-5)")
    p.add_argument("--output", type=Path,
                   default=SCRIPT_DIR / "results" / "method_comparison.json")
    p.add_argument("--print-only", action="store_true",
                   help="Print summary without writing JSON")
    args = p.parse_args()

    payload = extract_comparison(args.models)
    print_summary(payload)

    if not args.print_only:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(payload, indent=2))
        print(f"\nWritten: {args.output}")


if __name__ == "__main__":
    main()
