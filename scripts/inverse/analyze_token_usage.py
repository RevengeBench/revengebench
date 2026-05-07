"""Aggregate token usage from trajectory files under a log directory.

Usage
-----
    python -m scripts.inverse.analyze_token_usage logs/deepseek-v3.2_260401123456
    python -m scripts.inverse.analyze_token_usage logs/deepseek-v3.2_260401123456 --arena battlesnake

Directory structure expected
----------------------------
    <root>/                              e.g. logs/deepseek-v3.2_260401123456/
      <arena>/                           e.g. battlesnake/
        target<hash>_seed<N>/            e.g. target6403c952e9eb_seed42/
          players/
            <agent>/
              <agent>_r<N>.traj.json

Model name is taken from the root directory name (everything before the trailing
12-digit timestamp, e.g. ``deepseek-v3.2_260401123456`` → ``deepseek-v3.2``).
"""

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

# Allow running as `python scripts/inverse/analyze_token_usage.py` from repo root
sys.path.insert(0, str(Path(__file__).resolve().parent))

from parse_trajectory import ALL_CATEGORIES, accumulate, analyze_traj, empty_by_category, empty_totals

# ── helpers ───────────────────────────────────────────────────────────────────

_BATCH_TS_RE = re.compile(r"^(.+)_(\d{12})$")


def model_from_batch_dir(name: str) -> str:
    """Extract the model name from a batch directory name.

    ``deepseek-v3.2_260401123456`` → ``deepseek-v3.2``
    Falls back to the full name if it doesn't match the expected pattern.
    """
    m = _BATCH_TS_RE.match(name)
    return m.group(1) if m else name


_ROUND_RE = re.compile(r"_r(\d+)\.traj\.json$")


def find_traj_files(root: Path, arena_filter: str | None, model_filter: str | None):
    """Yield (arena, model, round, traj_path) for every traj.json under root.

    Expected path structure (5 parts relative to root):
        <arena> / target<hash>_seed<N> / players / <agent> / <agent>_r<N>.traj.json
    """
    model = model_from_batch_dir(root.name)
    if model_filter and model_filter not in model:
        return

    for traj_path in sorted(root.rglob("*.traj.json")):
        parts = traj_path.relative_to(root).parts
        if len(parts) != 5:
            continue
        arena, target_dir_name = parts[0], parts[1]
        if arena_filter and arena != arena_filter:
            continue
        if not (target_dir_name.startswith("target") and "_seed" in target_dir_name):
            continue
        m = _ROUND_RE.search(traj_path.name)
        round_num = int(m.group(1)) if m else 0
        yield arena, model, round_num, traj_path


# ── formatting ────────────────────────────────────────────────────────────────


def _pct(part: float, total: float) -> str:
    if total <= 0:
        return "  n/a"
    return f"{100 * part / total:5.1f}%"


def _bar(fraction: float, width: int = 28) -> str:
    filled = round(fraction * width)
    return "█" * filled + "░" * (width - filled)


def print_summary(
    arena: str,
    model: str,
    totals: dict,
    by_category: dict,
) -> None:
    n = totals.get("traj_count", 0) or 1
    total_prompt = totals["total_prompt_tokens"]
    total_prompt_all = totals.get("total_prompt_tokens_all_calls", total_prompt)
    total_completion = totals["total_completion_tokens"]
    total_reasoning = totals["total_reasoning_tokens"]
    total_cached = totals["total_cached_tokens"]
    total_non_cached = total_prompt_all - total_cached
    api_calls = totals["api_calls"]
    total_cost = totals["total_cost"]

    total_input_delta = sum(v.get("incremental_prompt_tokens", 0) for v in by_category.values())
    total_output = sum(v.get("completion_tokens", 0) for v in by_category.values())

    W = 72
    print(f"\n{'━' * W}")
    print(f"  Arena : {arena}   Model : {model}")
    print(
        f"  Runs  : {n:,} trajectories  |  {api_calls:,} API calls  |  ${total_cost:.4f} total  (${total_cost / n:.4f}/traj)"
    )
    print(f"{'━' * W}")

    # ── INPUT ──────────────────────────────────────────────────────────────
    print(f"\n  INPUT TOKENS  {total_prompt:>12,}  ({total_prompt // n:,}/traj)")
    print(f"  {'─' * (W - 2)}")

    # Category breakdown (what caused context to grow)
    print(f"  {'Category':<14}  {'Calls':>5}  {'Tokens':>10}  {'%':>6}  Bar")
    for cat in ALL_CATEGORIES:
        s = by_category[cat]
        inp = s["incremental_prompt_tokens"]
        frac = inp / total_input_delta if total_input_delta else 0
        print(f"  {cat:<14}  {s['api_calls']:>5,}  {inp:>10,}  {frac * 100:>5.1f}%  {_bar(frac)}")
    print(f"  {'TOTAL':<14}  {api_calls:>5,}  {total_input_delta:>10,}  {'100.0%':>6}")

    # Cache breakdown — denominator is sum of prompt_tokens across ALL calls
    # (not just the last call), so cold-start calls with zero cache hits are included.
    print()
    cached_frac = total_cached / total_prompt_all if total_prompt_all else 0
    print(
        f"  Cache hits    {total_cached:>10,}  ({cached_frac * 100:.1f}%)  {_bar(cached_frac)}  [of all {total_prompt_all:,} prompt tokens sent]"
    )
    print(f"  Non-cached    {total_non_cached:>10,}  ({(1 - cached_frac) * 100:.1f}%)  {_bar(1 - cached_frac)}")

    # ── OUTPUT ─────────────────────────────────────────────────────────────
    print(f"\n  OUTPUT TOKENS {total_completion:>12,}  ({total_completion // n:,}/traj)")
    print(f"  {'─' * (W - 2)}")

    print(f"  {'Category':<14}  {'Calls':>5}  {'Tokens':>10}  {'%':>6}  Bar")
    for cat in ALL_CATEGORIES:
        s = by_category[cat]
        out = s["completion_tokens"]
        frac = out / total_output if total_output else 0
        print(f"  {cat:<14}  {s['api_calls']:>5,}  {out:>10,}  {frac * 100:>5.1f}%  {_bar(frac)}")
    print(f"  {'TOTAL':<14}  {api_calls:>5,}  {total_output:>10,}  {'100.0%':>6}")

    # Reasoning breakdown
    non_rea = total_completion - total_reasoning
    rea_frac = total_reasoning / total_completion if total_completion else 0
    print()
    print(f"  Reasoning     {total_reasoning:>10,}  ({rea_frac * 100:.1f}%)  {_bar(rea_frac)}")
    print(f"  Non-reasoning {non_rea:>10,}  ({(1 - rea_frac) * 100:.1f}%)  {_bar(1 - rea_frac)}")


# ── main ─────────────────────────────────────────────────────────────────────


def main(argv=None):
    parser = argparse.ArgumentParser(description="Aggregate token usage from trajectory files")
    parser.add_argument("root", type=Path, help="Root log directory (e.g. logs/deepseek__deepseek-v3.2)")
    parser.add_argument("--arena", help="Filter to a single arena (e.g. battlesnake)")
    parser.add_argument("--model", help="Filter by model name substring (e.g. cs4-20250514)")
    parser.add_argument("--by-arena", action="store_true", help="Show a combined summary per arena (across all models)")
    parser.add_argument("--by-round", action="store_true", help="Show a per-round breakdown (r1, r2, …) within each arena")
    args = parser.parse_args(argv)

    root = args.root
    if not root.is_dir():
        print(f"Error: {root} is not a directory", file=sys.stderr)
        sys.exit(1)

    show_by_arena = args.by_arena or (not args.model and not args.arena)

    # Collect per-(arena, model) and optionally per-arena / per-round totals
    stats: dict[tuple[str, str], tuple[dict, dict]] = defaultdict(lambda: (empty_totals(), empty_by_category()))
    arena_stats: dict[str, tuple[dict, dict]] = defaultdict(lambda: (empty_totals(), empty_by_category()))
    round_stats: dict[tuple[str, int], tuple[dict, dict]] = defaultdict(lambda: (empty_totals(), empty_by_category()))

    total_files = 0
    skipped = 0
    for arena, model, round_num, traj_path in find_traj_files(root, args.arena, args.model):
        result = analyze_traj(traj_path)
        if not result.get("totals"):
            skipped += 1
            continue
        accumulate(*stats[(arena, model)], result)
        if show_by_arena:
            accumulate(*arena_stats[arena], result)
        if args.by_round:
            accumulate(*round_stats[(arena, round_num)], result)
        total_files += 1

    if total_files == 0:
        print("No trajectory files with usage data found.")
        return

    print(f"\nParsed {total_files} trajectory files ({skipped} skipped — no usage data)")

    # ── Per (arena, model) breakdown ─────────────────────────────────────────
    for (arena, model), (totals, by_cat) in sorted(stats.items()):
        print_summary(arena, model, totals, by_cat)

    # ── Optional: combined per-arena ─────────────────────────────────────────
    if show_by_arena:
        print(f"\n{'═' * 72}")
        print("  COMBINED SUMMARY BY ARENA (all models)")
        for arena, (totals, by_cat) in sorted(arena_stats.items()):
            print_summary(arena, "(all models)", totals, by_cat)

    # ── Optional: per-round breakdown ────────────────────────────────────────
    if args.by_round:
        print(f"\n{'═' * 72}")
        print("  PER-ROUND BREAKDOWN")
        for (arena, round_num), (totals, by_cat) in sorted(round_stats.items()):
            print_summary(arena, f"r{round_num}", totals, by_cat)


if __name__ == "__main__":
    main()
