"""Analyze probe usage across all models/games/targets to select ablation targets.

Stratifies targets into:
  - HIGH: total probes across 5 rounds >= 8
  - MEDIUM: total probes 3-5
  - LOW: total probes 0-2

Picks 3 targets per tier per game (aggregating across models).
"""

import json
from pathlib import Path
from collections import defaultdict
import sys

LOGS_DIR = Path("logs_keep/main_persistent_memory")
MODELS = [
    "gpt5_full_pool_20260429_172941",
    "gpt55_full_pool_20260429_172941",
    "gpt54_mini_full_pool_20260429_172941",
    "gpt_oss_120b_full_pool_20260429_234841",
    "grok41_fast_full_pool_20260429_234841",
]
GAMES = ["battlesnake", "halite", "huskybench", "robocode", "robotrumble"]

# Tier thresholds (total probes across all 5 rounds, averaged across models)
# Max possible = 25 (5 probes × 5 rounds)
# Actual range: ~1-10 avg, so:
HIGH_MIN = 6      # Top tier: avg ≥ 6 probes
MEDIUM_MIN = 3    # Middle tier: 3-5.9
MEDIUM_MAX = 5.9
LOW_MAX = 2.9     # Low tier: < 3

TARGETS_PER_TIER = 3
TARGETS_PER_GAME = 3  # Total targets per game (pick from available tiers)


def count_probes_in_traj(traj_path: Path) -> int:
    """Count cumulative probes in a single trajectory file.
    
    Trajectory files use persistent memory, so later rounds contain all
    previous rounds' messages. The probe counter resets each round (new phase).
    We track 'Probes: N/5 used' and detect resets to count total probes.
    """
    import re
    try:
        text = traj_path.read_text()
    except Exception:
        return 0
    
    prev = 0
    total = 0
    for match in re.findall(r'Probes: (\d+)/\d+ used', text):
        n = int(match)
        if n < prev:
            # Phase reset — commit previous phase's count
            total += prev
        prev = n
    total += prev
    return total


def count_probes(traj_dir: Path) -> int:
    """Count total probes from metadata.json (ground truth).
    
    Falls back to trajectory-based counting if metadata unavailable.
    """
    # metadata.json is at target_dir level (parent of players/learner)
    meta_path = traj_dir.parent.parent / "metadata.json"
    if meta_path.exists():
        import json
        meta = json.loads(meta_path.read_text())
        if "total_probe_count" in meta:
            return meta["total_probe_count"]
    
    # Fallback: delta method from trajectory files
    last_traj = None
    for r in range(5, 0, -1):
        candidate = traj_dir / f"learner_r{r}.traj.json"
        if candidate.exists():
            last_traj = candidate
            break
    
    if last_traj is None:
        return 0
    
    return count_probes_in_traj(last_traj)


def main():
    # Structure: game -> target -> {model: probe_count}
    probe_data = defaultdict(lambda: defaultdict(dict))

    for model_dir_name in MODELS:
        model_dir = LOGS_DIR / model_dir_name
        if not model_dir.exists():
            print(f"WARNING: {model_dir} not found, skipping")
            continue

        model_label = model_dir_name.split("_full_pool")[0]

        for game in GAMES:
            game_dir = model_dir / game
            if not game_dir.exists():
                continue

            for target_dir in sorted(game_dir.iterdir()):
                if not target_dir.is_dir():
                    continue
                target_name = target_dir.name  # e.g., target263cb1cfefb2
                learner_dir = target_dir / "players" / "learner"
                if not learner_dir.exists():
                    continue

                probes = count_probes(learner_dir)
                probe_data[game][target_name][model_label] = probes

    # Print summary and select targets per tier
    print("=" * 80)
    print("PROBE USAGE ANALYSIS — Full Pool Persistent Memory Experiments")
    print("=" * 80)

    selected = {}  # game -> {tier: [targets]}
    all_target_avg_probes = {}  # game -> target -> info

    for game in GAMES:
        targets = probe_data[game]
        if not targets:
            print(f"\n{'='*40}\n{game.upper()}: NO DATA\n{'='*40}")
            continue

        print(f"\n{'='*40}")
        print(f"  {game.upper()}")
        print(f"{'='*40}")

        # Compute average probes per target (across models)
        target_avg_probes = {}
        for target, model_probes in sorted(targets.items()):
            avg = sum(model_probes.values()) / len(model_probes) if model_probes else 0
            total = sum(model_probes.values())
            target_avg_probes[target] = {
                "avg": avg,
                "total": total,
                "per_model": model_probes,
                "n_models": len(model_probes),
            }

        # Sort by average probes
        sorted_targets = sorted(
            target_avg_probes.items(), key=lambda x: x[1]["avg"], reverse=True
        )

        all_target_avg_probes[game] = target_avg_probes

        # Print table
        print(f"\n{'Target':<25} {'Avg':>5} {'Total':>6}  Per-model breakdown")
        print("-" * 80)
        for target, info in sorted_targets:
            per_model_str = "  ".join(
                f"{m}={v}" for m, v in sorted(info["per_model"].items())
            )
            print(f"{target:<25} {info['avg']:>5.1f} {info['total']:>6}  {per_model_str}")

        # Classify into tiers
        high = [(t, info) for t, info in sorted_targets if info["avg"] >= HIGH_MIN]
        medium = [
            (t, info)
            for t, info in sorted_targets
            if MEDIUM_MIN <= info["avg"] < HIGH_MIN
        ]
        low = [(t, info) for t, info in sorted_targets if info["avg"] < MEDIUM_MIN]

        print(f"\n  Tiers: HIGH(≥{HIGH_MIN})={len(high)}, "
              f"MEDIUM({MEDIUM_MIN}-{MEDIUM_MAX})={len(medium)}, "
              f"LOW(≤{LOW_MAX})={len(low)}")

        # Select targets per tier (prioritize high, then medium, then low)
        game_selected = {}
        remaining = TARGETS_PER_GAME
        for tier_name, tier_list in [("high", high), ("medium", medium), ("low", low)]:
            if remaining <= 0:
                game_selected[tier_name] = []
                continue
            # Pick up to remaining from this tier (first=highest, last=lowest within tier)
            n = min(remaining, len(tier_list))
            if n == 0:
                game_selected[tier_name] = []
                continue
            if n >= len(tier_list):
                game_selected[tier_name] = [t for t, _ in tier_list]
            elif n == 1:
                game_selected[tier_name] = [tier_list[0][0]]
            elif n == 2:
                game_selected[tier_name] = [tier_list[0][0], tier_list[-1][0]]
            else:
                # Pick first, middle, last
                indices = [0, len(tier_list) // 2, len(tier_list) - 1][:n]
                game_selected[tier_name] = [tier_list[i][0] for i in indices]
            remaining -= len(game_selected[tier_name])

        selected[game] = game_selected

        print(f"\n  SELECTED:")
        for tier_name in ["high", "medium", "low"]:
            targets_list = game_selected.get(tier_name, [])
            if targets_list:
                probes_str = ", ".join(
                    f"{t} (avg={target_avg_probes[t]['avg']:.1f})"
                    for t in targets_list
                )
                print(f"    {tier_name.upper()}: {probes_str}")
            else:
                print(f"    {tier_name.upper()}: (none available)")

    # Final summary
    print("\n\n" + "=" * 80)
    print("FINAL SELECTION SUMMARY")
    print("=" * 80)

    total_targets = 0
    for game in GAMES:
        if game not in selected:
            continue
        game_sel = selected[game]
        game_probes = all_target_avg_probes[game]
        all_targets = []
        for tier in ["high", "medium", "low"]:
            all_targets.extend(game_sel.get(tier, []))
        total_targets += len(all_targets)
        print(f"\n{game}: {len(all_targets)} targets")
        for tier in ["high", "medium", "low"]:
            for t in game_sel.get(tier, []):
                avg = game_probes[t]["avg"]
                print(f"  [{tier:6s}] {t} (avg probes: {avg:.1f})")

    print(f"\nTotal targets selected: {total_targets}")
    print(f"Total runs needed (5 models × {total_targets} targets): {5 * total_targets}")

    # Output as JSON for downstream use
    output = {
        "selection": selected,
        "probe_data": {
            game: {
                target: {"avg": info["avg"], "total": info["total"], "per_model": info["per_model"]}
                for target, info in target_avg_probes.items()
            }
            for game, targets in probe_data.items()
            for target_avg_probes in [
                {
                    t: {
                        "avg": sum(mp.values()) / len(mp) if mp else 0,
                        "total": sum(mp.values()),
                        "per_model": mp,
                    }
                    for t, mp in targets.items()
                }
            ]
        },
    }

    output_path = Path("scripts/inverse/probe_ablation_targets.json")
    output_path.write_text(json.dumps(output, indent=2))
    print(f"\nSelection saved to: {output_path}")


if __name__ == "__main__":
    main()
