#!/usr/bin/env python3
"""
Extract forward PvP tournament results into a JSON file.

Reads tournament.log files from logs_keep/forward/ across all models,
games, seeds, and conditions, and writes seed-averaged win percentages
per (model, game, target, condition, round).

Usage:
    python -m plotting.forward_pvp.extract
"""

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent

sys.path.insert(0, str(REPO_ROOT))
from plotting.forward_pvp.data_loader import (
    _collect_all_from_logs,
    _collect_full_names_from_logs,
    _collect_per_seed_from_logs,
    GAMES,
    CONDITIONS,
    MODELS,
    OOD_DISTANCES,
    mean_post_edit,
)


def main():
    parser = argparse.ArgumentParser(description="Extract forward PvP results")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    output_dir = SCRIPT_DIR / "results"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = args.output or (output_dir / "forward_pvp.json")

    print("Collecting seed-averaged data...")
    data, data_std = _collect_all_from_logs()

    print("Collecting per-seed data...")
    per_seed_raw = _collect_per_seed_from_logs()

    print("Collecting full target directory names...")
    full_names = _collect_full_names_from_logs()

    # Convert per-seed data for JSON
    per_seed_json = {}
    for model in per_seed_raw:
        per_seed_json[model] = {}
        for si in per_seed_raw[model]:
            per_seed_json[model][str(si)] = {}
            for game in GAMES:
                per_seed_json[model][str(si)][game] = {}
                for thash in per_seed_raw[model][si].get(game, {}):
                    per_seed_json[model][str(si)][game][thash] = {}
                    for cond, rd in per_seed_raw[model][si][game][thash].items():
                        per_seed_json[model][str(si)][game][thash][cond] = {
                            str(r): v for r, v in rd.items()
                        }

    # Convert defaultdicts to regular dicts for JSON serialization
    results = {}
    for model in data:
        results[model] = {}
        for game in GAMES:
            results[model][game] = {}
            game_data = data[model].get(game, {})
            game_std = data_std[model].get(game, {})
            for thash in game_data:
                results[model][game][thash] = {}
                for cond in CONDITIONS:
                    cond_data = game_data[thash].get(cond, {})
                    cond_std = game_std[thash].get(cond, {})
                    if cond_data:
                        results[model][game][thash][cond] = {
                            "rounds": {str(r): v for r, v in cond_data.items()},
                            "rounds_std": {str(r): v for r, v in cond_std.items()},
                            "mean_post_edit": mean_post_edit(cond_data),
                        }

    # Build per-model summaries
    model_summaries = {}
    for model in data:
        n_targets = 0
        all_blind = []
        all_recovered = []
        all_oracle = []
        for game in GAMES:
            game_data = data[model].get(game, {})
            for thash in game_data:
                n_targets += 1
                for cond, bucket in [("blind", all_blind), ("recovered", all_recovered), ("oracle", all_oracle)]:
                    cond_data = game_data[thash].get(cond, {})
                    if cond_data:
                        bucket.append(mean_post_edit(cond_data))

        n_seeds = len(MODELS[model].get(GAMES[0], []))
        model_summaries[model] = {
            "n_seeds": n_seeds,
            "n_targets": n_targets,
            "mean_blind_winpct": float(sum(all_blind) / len(all_blind)) if all_blind else None,
            "mean_recovered_winpct": float(sum(all_recovered) / len(all_recovered)) if all_recovered else None,
            "mean_oracle_winpct": float(sum(all_oracle) / len(all_oracle)) if all_oracle else None,
        }

    output = {
        "models": list(data.keys()),
        "games": GAMES,
        "conditions": CONDITIONS,
        "ood_distances": OOD_DISTANCES,
        "model_summaries": model_summaries,
        "results": results,
        "per_seed": per_seed_json,
        "full_names": full_names,
    }

    output_file.write_text(json.dumps(output, indent=2, default=str))
    print(f"\nWritten: {output_file}")
    for model, s in model_summaries.items():
        blind = f"{s['mean_blind_winpct']:.1f}%" if s['mean_blind_winpct'] else "N/A"
        rec = f"{s['mean_recovered_winpct']:.1f}%" if s['mean_recovered_winpct'] else "N/A"
        orac = f"{s['mean_oracle_winpct']:.1f}%" if s['mean_oracle_winpct'] else "N/A"
        print(f"  {model}: {s['n_targets']} targets ({s['n_seeds']} seeds), blind={blind}, recovered={rec}, oracle={orac}")


if __name__ == "__main__":
    main()
