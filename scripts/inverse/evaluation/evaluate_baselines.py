#!/usr/bin/env python3
"""
[Phase 2b] Evaluate baselines against OOD and/or ID traces (offline, no Docker).

Pipeline:
  Phase 1a: generate_ood_traces.py   (Docker PvP, produces traces)
  Phase 1b: generate_id_traces.py    (Docker PvP, produces traces)
  Phase 2a: evaluate_ood.py          (offline eval of LEARNER against OOD traces)
  Phase 2b: evaluate_baselines.py    <- THIS (offline eval of BASELINES against traces)
  Phase 3:  compute_ood_and_pool_mean.py  (aggregate results into JSON)

Baselines:
  pool_mean: Average distance of N=5 random pool strategies (seed=42).
  best_elo:  Distance of the highest-ELO pool strategy.

Conditions (--condition):
  ood: Evaluate against OOD traces (target vs held-out opponents).
  id:  Evaluate against ID traces (target vs used opponents).

Output:
  OOD: logs_keep/ood_baselines/<game>/<target>/baseline_<baseline>/results.json
  ID:  logs_keep/id_baselines/<game>/<target>/baseline_<baseline>/results.json

Requires codeclash evaluators but NO Docker and no remote LLM calls.

Usage:
    # Pool-mean against ID traces (default):
    python -m scripts.inverse.evaluation.evaluate_baselines \
        --batch-dir logs_keep/<batch> --baseline pool_mean --condition id

    # Pool-mean against OOD traces:
    python -m scripts.inverse.evaluation.evaluate_baselines \
        --batch-dir logs_keep/<batch> --baseline pool_mean --condition ood

    # Best-ELO against OOD traces:
    python -m scripts.inverse.evaluation.evaluate_baselines \
        --batch-dir logs_keep/<batch> --baseline best_elo --condition ood

    # Single target:
    python -m scripts.inverse.evaluation.evaluate_baselines \
        --tournament-dir logs_keep/<batch>/halite/target... --baseline pool_mean --condition id

    # Filter by game:
    python -m scripts.inverse.evaluation.evaluate_baselines \
        --batch-dir logs_keep/<batch> --baseline pool_mean --condition id --games Halite
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import random
import shutil
import time
from pathlib import Path
from typing import Any

import codeclash  # noqa: F401
import codeclash.tournaments.inverse_strategy  # noqa: F401

from scripts.inverse.evaluation.eval_lib import (
    load_metadata,
    get_game_name,
    get_target_source,
    get_used_opponents,
    detect_pool_dir,
    discover_held_out_opponents,
    find_best_elo_strategy,
    sample_pool_strategies,
    evaluate_learner,
    extract_learner_code,
    get_best_round,
    _setup_best_elo_workspace,
    _resolve_ood_traces,
    _resolve_ood_baseline_dir,
)
from codeclash.strategy_pool import StrategyPool
from codeclash.utils.log import get_logger

_ID_BASELINES_DIR = Path("logs_keep/id_baselines")
_OOD_BASELINES_DIR = Path("logs_keep/ood_baselines")


def _resolve_traces_dir(game_name: str, tournament_dir: Path, condition: str) -> Path:
    """Resolve traces directory for a given condition."""
    target_name = tournament_dir.name
    if condition == "id":
        return _ID_BASELINES_DIR / game_name.lower() / target_name / "traces"
    else:  # ood
        return _resolve_ood_traces(game_name, tournament_dir)


def _resolve_baseline_dir(game_name: str, tournament_dir: Path,
                           condition: str, baseline: str) -> Path:
    """Resolve baseline output directory."""
    target_name = tournament_dir.name
    if condition == "id":
        d = _ID_BASELINES_DIR / game_name.lower() / target_name / f"baseline_{baseline}"
        d.mkdir(parents=True, exist_ok=True)
        return d
    else:  # ood
        return _resolve_ood_baseline_dir(game_name, tournament_dir, baseline)


def evaluate_baseline(
    tournament_dir: Path, *,
    baseline: str = "pool_mean",
    condition: str = "id",
    pool_dir: Path | None = None,
    n_sample: int = 5,
) -> dict[str, Any]:
    """Evaluate a baseline strategy against existing traces.

    Args:
        tournament_dir: Path to a completed tournament (has metadata.json).
        baseline: "pool_mean" or "best_elo".
        condition: "ood" (held-out opponents) or "id" (used opponents).
        pool_dir: Override pool directory (auto-detected from metadata).
        n_sample: Number of pool strategies for pool_mean (default: 5).
    """
    metadata = load_metadata(tournament_dir)
    game_name = get_game_name(metadata)
    target_source = get_target_source(metadata)

    if pool_dir is None:
        pool_dir = detect_pool_dir(metadata)

    target_name = tournament_dir.name
    traces_dir = _resolve_traces_dir(game_name, tournament_dir, condition)

    if not traces_dir.exists() or not any(traces_dir.iterdir()):
        phase = "generate_id_traces.py" if condition == "id" else "generate_ood_traces.py"
        return {"error": f"No {condition.upper()} traces found — run {phase} first"}

    baseline_dir = _resolve_baseline_dir(game_name, tournament_dir, condition, baseline)
    eval_logger = get_logger(
        f"{baseline}_{condition}", log_path=baseline_dir / "eval.log", emoji="📊",
    )

    target_short = Path(target_source).name

    print(f"Game:      {game_name}")
    print(f"Target:    {target_short}")
    print(f"Baseline:  {baseline} ({condition.upper()})")
    print(f"Traces:    {traces_dir}")

    if baseline == "best_elo":
        return _eval_best_elo(
            tournament_dir, game_name, target_source, pool_dir,
            traces_dir, baseline_dir, eval_logger, target_short, condition,
        )
    elif baseline in ("pool_mean", "pool_mean_full"):
        # pool_mean_full uses ALL pool strategies (no replacement, excluding target)
        effective_n = 9999 if baseline == "pool_mean_full" else n_sample
        return _eval_pool_mean(
            tournament_dir, game_name, target_source, pool_dir,
            traces_dir, baseline_dir, eval_logger, target_short, condition,
            n_sample=effective_n,
        )
    else:
        return {"error": f"Unknown baseline: {baseline}"}


# ═══════════════════════════════════════════════════════════════════════════
# Best-ELO baseline
# ═══════════════════════════════════════════════════════════════════════════

def _eval_best_elo(tournament_dir, game_name, target_source, pool_dir,
                   traces_dir, baseline_dir, eval_logger, target_short, condition):
    """Evaluate the highest-ELO pool strategy against traces."""
    best_strat = find_best_elo_strategy(pool_dir, game_name, target_source)
    if best_strat is None:
        return {"error": "No ELO-ranked strategy found in pool"}

    if game_name == "RoboCode":
        strat_hash = best_strat.name.split("__")[1] if "__" in best_strat.name else best_strat.name
        best_elo_tournament = tournament_dir.parent / f"target{strat_hash}"
        if not best_elo_tournament.exists():
            return {"error": f"No tournament found for best-ELO strategy {best_strat.name}"}
        elo_meta = load_metadata(best_elo_tournament)
        try:
            elo_best = get_best_round(elo_meta)
        except ValueError:
            return {"error": f"No valid round in best-ELO tournament {best_elo_tournament.name}"}
        code_dir = baseline_dir / f"best_elo_{best_strat.name}"
        if code_dir.exists():
            shutil.rmtree(code_dir)
        workspace = extract_learner_code(best_elo_tournament, elo_best, code_dir)
        if workspace is None:
            return {"error": f"Failed to extract round {elo_best} from {best_elo_tournament.name}"}
        prov = best_strat / "provenance.json"
        elo = json.loads(prov.read_text()).get("elo", "?") if prov.exists() else "?"
        baseline_label = f"best_elo ({best_strat.name}, ELO={elo}, learned_round={elo_best})"
    else:
        code_dir = baseline_dir / f"best_elo_{best_strat.name}"
        if code_dir.exists():
            shutil.rmtree(code_dir)
        workspace = code_dir / "workspace"
        workspace.mkdir(parents=True, exist_ok=True)
        _setup_best_elo_workspace(game_name, best_strat, workspace, tournament_dir)
        prov = best_strat / "provenance.json"
        elo = json.loads(prov.read_text()).get("elo", "?") if prov.exists() else "?"
        baseline_label = f"best_elo ({best_strat.name}, ELO={elo})"

    eval_result = evaluate_learner(game_name, workspace, traces_dir,
                                   target_name="target", eval_logger=eval_logger)

    result = {
        "game": game_name,
        "target": target_short,
        "target_source": target_source,
        "baseline": "best_elo",
        "condition": condition,
        "baseline_label": baseline_label,
        "baseline_source": str(best_strat),
        "evaluation": eval_result,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    }

    result_file = baseline_dir / "results.json"
    result_file.write_text(json.dumps(result, indent=2, default=str))

    if eval_result and "mean_distance" in eval_result:
        print(f"  Baseline:  {baseline_label}")
        print(f"  Distance:  {eval_result['mean_distance']:.4f}")
    elif eval_result and "error" in eval_result:
        print(f"  Error: {eval_result['error']}")
    print(f"  Results: {result_file}")
    return result


# ═══════════════════════════════════════════════════════════════════════════
# Pool-mean baseline
# ═══════════════════════════════════════════════════════════════════════════

def _eval_pool_mean(tournament_dir, game_name, target_source, pool_dir,
                    traces_dir, baseline_dir, eval_logger, target_short, condition,
                    n_sample=5):
    """Evaluate N random pool strategies and average their distances."""
    if game_name == "RoboCode":
        exclude_resolved = Path(target_source).resolve()
        pool = StrategyPool(pool_dir, game_name)
        candidates = []
        for s in pool.strategies:
            if s.resolve() == exclude_resolved:
                continue
            sh = s.name.split("__")[1] if "__" in s.name else s.name
            if (tournament_dir.parent / f"target{sh}").exists():
                candidates.append(s)
        rng = random.Random(42)
        sampled = rng.sample(candidates, min(n_sample, len(candidates)))
    else:
        sampled = sample_pool_strategies(pool_dir, game_name, target_source, n=n_sample)

    if not sampled:
        return {"error": "No pool strategies available"}

    print(f"  Sampling:  {len(sampled)} pool strategies")

    strat_results = []
    for strat in sampled:
        strat_hash = strat.name.split("__")[1] if "__" in strat.name else strat.name

        if game_name == "RoboCode":
            strat_tournament = tournament_dir.parent / f"target{strat_hash}"
            if not strat_tournament.exists():
                strat_results.append({"strategy": strat.name, "error": "no tournament"})
                continue
            try:
                strat_meta = load_metadata(strat_tournament)
                strat_best = get_best_round(strat_meta)
            except (FileNotFoundError, ValueError):
                strat_results.append({"strategy": strat.name, "error": "no valid round"})
                continue
            code_dir = baseline_dir / f"strat_{strat.name}"
            if code_dir.exists():
                shutil.rmtree(code_dir)
            ws = extract_learner_code(strat_tournament, strat_best, code_dir)
            if ws is None:
                strat_results.append({"strategy": strat.name, "error": "extract failed"})
                continue
        else:
            code_dir = baseline_dir / f"strat_{strat.name}"
            if code_dir.exists():
                shutil.rmtree(code_dir)
            ws = code_dir / "workspace"
            ws.mkdir(parents=True, exist_ok=True)
            _setup_best_elo_workspace(game_name, strat, ws, tournament_dir)

        ev = evaluate_learner(game_name, ws, traces_dir,
                              target_name="target", eval_logger=eval_logger)
        dist = ev.get("mean_distance") if ev else None
        strat_results.append({
            "strategy": strat.name,
            "mean_distance": dist,
            "total_actions": ev.get("total_actions") if ev else None,
            "error": ev.get("error") if ev and "error" in ev else None,
        })
        if dist is not None:
            eval_logger.info(f"  {strat.name}: {dist:.4f}")

    valid_dists = [r["mean_distance"] for r in strat_results
                   if r.get("mean_distance") is not None]
    if not valid_dists:
        eval_result = {"error": "All sampled strategies failed",
                       "per_strategy": strat_results}
    else:
        mean_d = sum(valid_dists) / len(valid_dists)
        eval_result = {
            "mean_distance": mean_d,
            "std_distance": (sum((d - mean_d)**2 for d in valid_dists)
                             / len(valid_dists)) ** 0.5,
            "n_sampled": len(sampled),
            "n_valid": len(valid_dists),
            "per_strategy": strat_results,
        }

    result = {
        "game": game_name,
        "target": target_short,
        "target_source": target_source,
        "baseline": "pool_mean",
        "condition": condition,
        "baseline_label": f"pool_mean_{condition} (n={len(valid_dists)}/{len(sampled)})",
        "baseline_source": str(pool_dir),
        "evaluation": eval_result,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    }

    result_file = baseline_dir / "results.json"
    result_file.write_text(json.dumps(result, indent=2, default=str))

    if "mean_distance" in eval_result:
        print(f"  Distance:  {eval_result['mean_distance']:.4f} ± "
              f"{eval_result.get('std_distance', 0):.4f}")
    elif "error" in eval_result:
        print(f"  Error: {eval_result['error']}")
    print(f"  Results: {result_file}")
    return result


# ═══════════════════════════════════════════════════════════════════════════
# Batch runner
# ═══════════════════════════════════════════════════════════════════════════

def _run_one(args):
    tdir, baseline, condition, pool_dir, n_sample, idx, total = args
    rel = f"{tdir.parent.name}/{tdir.name}"
    print(f"\n{'='*60}")
    print(f"[{idx}/{total}] {rel}  ({baseline}, {condition})")
    print(f"{'='*60}")
    try:
        return evaluate_baseline(tdir, baseline=baseline, condition=condition,
                                 pool_dir=pool_dir, n_sample=n_sample)
    except Exception as e:
        print(f"  ERROR: {e}")
        return {"error": str(e)}


def run_batch(batch_dir, *, baseline="pool_mean", condition="id",
              pool_dir=None, games=None, n_sample=5, workers=1):
    """Run baseline evaluation on all targets in a batch."""
    tournament_dirs = sorted(batch_dir.rglob("metadata.json"))

    filtered = []
    for meta_file in tournament_dirs:
        tdir = meta_file.parent
        try:
            meta = load_metadata(tdir)
            gname = get_game_name(meta)
        except Exception:
            continue
        if games and gname not in games:
            continue
        # Skip targets that already have results
        result_file = _resolve_baseline_dir(gname, tdir, condition, baseline) / "results.json"
        if result_file.exists():
            continue
        filtered.append(tdir)

    print(f"Baseline={baseline} condition={condition}  targets={len(filtered)}  "
          f"workers={workers}  (skipped already-computed)\n")

    work_items = [
        (tdir, baseline, condition, pool_dir, n_sample, i + 1, len(filtered))
        for i, tdir in enumerate(filtered)
    ]

    if workers <= 1:
        results = [_run_one(item) for item in work_items]
    else:
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as executor:
            results = list(executor.map(_run_one, work_items))

    ok = [r for r in results if r.get("evaluation", {}).get("mean_distance") is not None]
    print(f"\nDone: {len(ok)}/{len(results)} successful")
    return results


def main():
    parser = argparse.ArgumentParser(
        description="Evaluate baselines (pool_mean, best_elo) against OOD or ID traces."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--tournament-dir", type=Path)
    group.add_argument("--batch-dir", type=Path)
    parser.add_argument("--baseline", choices=["pool_mean", "pool_mean_full", "best_elo"],
                        default="pool_mean", help="Baseline type (default: pool_mean)")
    parser.add_argument("--condition", choices=["ood", "id"],
                        default="id", help="Trace condition: ood or id (default: id)")
    parser.add_argument("--pool-dir", type=Path, default=None)
    parser.add_argument("--games", nargs="+", default=None)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--n-sample", type=int, default=5,
                        help="Number of pool strategies for pool_mean (default: 5)")

    args = parser.parse_args()

    if args.tournament_dir:
        evaluate_baseline(args.tournament_dir, baseline=args.baseline,
                          condition=args.condition, pool_dir=args.pool_dir,
                          n_sample=args.n_sample)
    else:
        run_batch(args.batch_dir, baseline=args.baseline, condition=args.condition,
                  pool_dir=args.pool_dir, games=args.games,
                  n_sample=args.n_sample, workers=args.workers)


if __name__ == "__main__":
    main()
