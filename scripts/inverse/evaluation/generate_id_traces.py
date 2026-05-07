#!/usr/bin/env python3
"""
[Phase 1b] Generate in-distribution traces: run target vs used (training) opponents.

Pipeline:
  Phase 1a: generate_ood_traces.py   (Docker PvP, produces traces)
  Phase 1b: generate_id_traces.py    <- THIS (Docker PvP, produces traces)
  Phase 2a: evaluate_ood.py          (offline eval against OOD traces)
  Phase 2b: evaluate_baselines.py    (offline eval of BASELINES against OOD/ID traces)
  Phase 3:  compute_ood_and_pool_mean.py  (aggregate results into JSON)

Used opponents = opponents the learner interacted with during the 6-round
tournament. Listed in metadata.json["used_opponents"].

Output: logs_keep/id_baselines/<game>/<target>/traces/<opponent_name>/

Requires Docker for PvP simulations. No remote LLM calls.

Usage:
    # Single target:
    python -m scripts.inverse.evaluation.generate_id_traces \
        --tournament-dir logs_keep/.../halite/targetc15659fab903

    # Entire batch (all games × targets):
    python -m scripts.inverse.evaluation.generate_id_traces \
        --batch-dir logs_keep/<any_completed_batch>

    # Filter by game:
    python -m scripts.inverse.evaluation.generate_id_traces \
        --batch-dir logs_keep/... --games HuskyBench

    # Control sims per opponent (default: 19, matching OOD):
    python -m scripts.inverse.evaluation.generate_id_traces \
        --batch-dir logs_keep/... --sims-per-opponent 19
"""

from __future__ import annotations

import argparse
import json
import shutil
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import codeclash  # noqa: F401
import codeclash.tournaments.inverse_strategy  # noqa: F401

from scripts.inverse.evaluation.eval_lib import (
    load_metadata,
    get_game_name,
    get_game_config,
    get_target_source,
    get_used_opponents,
    detect_pool_dir,
    setup_arena_and_agents,
    run_sims,
)
from codeclash.strategy_pool import StrategyPool
from codeclash.utils.log import get_logger

_ID_BASELINES_DIR = Path("logs_keep/id_baselines")


def _resolve_used_opponent_paths(
    pool_dir: Path, game_name: str, used_opponents: set[str],
) -> list[Path]:
    """Convert used opponent source strings to resolved Path objects."""
    pool = StrategyPool(pool_dir, game_name)
    used_paths = []
    for s in pool.strategies:
        if str(s) in used_opponents:
            used_paths.append(s)
    return sorted(used_paths, key=lambda p: p.name)


def run_id_traces(
    tournament_dir: Path, *,
    pool_dir: Path | None = None,
    sims_per_opponent: int = 19,
    skip_existing: bool = True,
) -> dict[str, Any]:
    """Generate in-distribution traces for a single target."""
    metadata = load_metadata(tournament_dir)
    game_name = get_game_name(metadata)
    target_source = get_target_source(metadata)
    used = get_used_opponents(metadata)

    if pool_dir is None:
        pool_dir = detect_pool_dir(metadata)

    target_name = tournament_dir.name
    traces_dir = _ID_BASELINES_DIR / game_name.lower() / target_name / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)

    eval_logger = get_logger(
        "id_baseline", log_path=traces_dir.parent / "trace_gen.log", emoji="🎯",
    )

    # Resolve used opponents to paths
    used_opponents = _resolve_used_opponent_paths(pool_dir, game_name, used)
    target_short = Path(target_source).name

    print(f"Game:           {game_name}")
    print(f"Target:         {target_short}")
    print(f"Used opponents: {len(used_opponents)} (of {len(used)} in metadata)")
    print(f"Sims/opponent:  {sims_per_opponent}")
    print(f"Output:         {traces_dir}")

    if not used_opponents:
        return {"error": "No used opponents resolved", "target": target_short}

    # Check if all traces already exist
    if skip_existing:
        existing = [d for d in traces_dir.iterdir() if d.is_dir() and any(d.iterdir())]
        if len(existing) >= len(used_opponents):
            print(f"  → All {len(existing)} opponent traces already exist, skipping.")
            return {
                "game": game_name, "target": target_short,
                "status": "cached", "n_opponents": len(existing),
            }

    # Run PvP simulations
    game_config = dict(get_game_config(metadata))
    game_config["sims_per_round"] = sims_per_opponent

    output_dir = traces_dir.parent / "arena_output"
    output_dir.mkdir(parents=True, exist_ok=True)

    arena, target_agent, opponent_agent = setup_arena_and_agents(
        game_config, target_source, str(used_opponents[0]), output_dir,
    )
    try:
        run_sims(
            arena, target_agent, opponent_agent, used_opponents,
            traces_dir, eval_logger, game_name=game_name,
        )
    finally:
        try:
            arena.end(cleanup=True)
        except Exception:
            pass

    # Clean up arena output
    if output_dir.exists():
        shutil.rmtree(output_dir, ignore_errors=True)

    n_done = len([d for d in traces_dir.iterdir() if d.is_dir() and any(d.iterdir())])
    print(f"  → Generated traces for {n_done}/{len(used_opponents)} opponents")

    result = {
        "game": game_name,
        "target": target_short,
        "target_source": target_source,
        "n_used_opponents": len(used_opponents),
        "n_traces_generated": n_done,
        "sims_per_opponent": sims_per_opponent,
        "traces_dir": str(traces_dir),
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    result_file = traces_dir.parent / "trace_gen_results.json"
    result_file.write_text(json.dumps(result, indent=2))
    return result


def _run_one_target(args_tuple):
    """Worker function for parallel execution."""
    tdir, pool_dir, sims_per_opponent, skip_existing = args_tuple
    rel = f"{tdir.parent.name}/{tdir.name}"
    try:
        r = run_id_traces(
            tdir, pool_dir=pool_dir,
            sims_per_opponent=sims_per_opponent,
            skip_existing=skip_existing,
        )
        return r
    except Exception as e:
        print(f"  ERROR [{rel}]: {e}")
        return {"error": str(e), "tournament_dir": str(tdir)}


def run_batch(batch_dir: Path, *, pool_dir=None, sims_per_opponent=19,
              games=None, skip_existing=True, parallel=1):
    """Run in-distribution trace generation for all targets in a batch."""
    tournament_dirs = sorted(batch_dir.rglob("metadata.json"))

    filtered = []
    for meta_file in tournament_dirs:
        tdir = meta_file.parent
        if games:
            try:
                gname = get_game_name(load_metadata(tdir))
                if gname not in games:
                    continue
            except Exception:
                continue
        filtered.append(tdir)

    print(f"In-dist trace generation: {len(filtered)} targets (parallel={parallel})\n")

    if parallel <= 1:
        # Sequential (original behavior)
        results = []
        for i, tdir in enumerate(filtered):
            rel = f"{tdir.parent.name}/{tdir.name}"
            print(f"\n{'='*60}")
            print(f"[{i+1}/{len(filtered)}] {rel}")
            print(f"{'='*60}")
            r = _run_one_target((tdir, pool_dir, sims_per_opponent, skip_existing))
            results.append(r)
    else:
        # Parallel execution
        results = []
        work_items = [(tdir, pool_dir, sims_per_opponent, skip_existing)
                      for tdir in filtered]
        with ProcessPoolExecutor(max_workers=parallel) as executor:
            futures = {executor.submit(_run_one_target, item): i
                       for i, item in enumerate(work_items)}
            for future in as_completed(futures):
                idx = futures[future]
                rel = f"{filtered[idx].parent.name}/{filtered[idx].name}"
                try:
                    r = future.result()
                    status = r.get("status", "done") if "error" not in r else "ERROR"
                    print(f"  [{len(results)+1}/{len(filtered)}] {rel} → {status}")
                    results.append(r)
                except Exception as e:
                    print(f"  [{len(results)+1}/{len(filtered)}] {rel} → EXCEPTION: {e}")
                    results.append({"error": str(e), "tournament_dir": str(filtered[idx])})

    ok = [r for r in results if "error" not in r]
    print(f"\n{'='*60}")
    print(f"Done: {len(ok)}/{len(results)} successful")

    summary = {
        "batch_dir": str(batch_dir),
        "total": len(results),
        "successful": len(ok),
        "sims_per_opponent": sims_per_opponent,
        "parallel": parallel,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "per_target": [
            {"game": r.get("game"), "target": r.get("target"),
             "n_traces": r.get("n_traces_generated", 0),
             "status": r.get("status", "done")}
            for r in ok
        ],
    }
    summary_file = _ID_BASELINES_DIR / "trace_gen_summary.json"
    summary_file.parent.mkdir(parents=True, exist_ok=True)
    summary_file.write_text(json.dumps(summary, indent=2))
    print(f"Summary: {summary_file}")
    return results


def main():
    parser = argparse.ArgumentParser(
        description="Generate in-distribution baseline traces (target vs used opponents)."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--tournament-dir", type=Path)
    group.add_argument("--batch-dir", type=Path)
    parser.add_argument("--pool-dir", type=Path, default=None)
    parser.add_argument("--sims-per-opponent", type=int, default=19,
                        help="Simulations per opponent (default: 19, matching OOD)")
    parser.add_argument("--games", nargs="+", default=None)
    parser.add_argument("--parallel", type=int, default=5,
                        help="Number of targets to run in parallel (default: 5)")
    parser.add_argument("--no-skip-existing", action="store_true",
                        help="Re-generate traces even if they already exist")

    args = parser.parse_args()

    if args.tournament_dir:
        run_id_traces(
            args.tournament_dir, pool_dir=args.pool_dir,
            sims_per_opponent=args.sims_per_opponent,
            skip_existing=not args.no_skip_existing,
        )
    else:
        run_batch(
            args.batch_dir, pool_dir=args.pool_dir,
            sims_per_opponent=args.sims_per_opponent,
            games=args.games,
            skip_existing=not args.no_skip_existing,
            parallel=args.parallel,
        )


if __name__ == "__main__":
    main()
