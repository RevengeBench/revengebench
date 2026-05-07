# plotting/paper/extract.py
"""Stage-1 extractor: walk a pool log directory, write a typed JSON.

Handles both layouts:
  OLD: <run_dir>/<game>/target<hash>/metadata.json          (tournament.seed unset)
  NEW: <run_dir>/<game>/target<hash>/seed<N>/metadata.json  (tournament.seed set)

Both come from main.py:_get_target_subdir; the difference is whether the YAML
config sets `tournament.seed`. The extractor accepts either, transparently.

Usage (one pool at a time):

    uv run python -m plotting.paper.extract \\
        /path/to/logs/<pool_dir> \\
        --model "GPT-5" --model-slug gpt-5 --workers 4

`--model` should match a key in `plotting/paper_style.py::MODEL_DISPLAY_NAMES`.
`--model-slug` becomes the filename: plotting/paper/results/<slug>.json.

For proprietary models whose logs live on a different machine:
  1. Run the extractor over there with the commands above.
  2. Copy the resulting <slug>.json into this repo's plotting/paper/results/.
  3. `git add` and commit. The plot stage uses only JSONs, so plotting works
     without log access after the JSONs are committed.
"""
from __future__ import annotations

import datetime as _dt
import json
import math
import re
import sys
import tarfile
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

from plotting.paper.schema import SCHEMA_VERSION


@dataclass(frozen=True)
class RunSpec:
    """One (game, target, optional seed) tuple discovered under a pool dir."""
    game: str
    target: str
    seed: int | None
    target_dir: Path  # <run_dir>/<game>/target<hash>
    data_dir: Path    # where metadata.json lives (target_dir or target_dir/seed<N>)


def discover_runs(run_dir: Path) -> Iterator[RunSpec]:
    """Yield one RunSpec per (game, target, seed)."""
    if not run_dir.is_dir():
        return
    for game_dir in sorted(run_dir.iterdir()):
        if not game_dir.is_dir():
            continue
        target_dirs = [d for d in game_dir.iterdir() if d.is_dir() and d.name.startswith("target")]
        if not target_dirs:
            continue  # not a game dir
        game = game_dir.name
        for target_dir in sorted(target_dirs):
            target = target_dir.name
            # Old layout: metadata.json directly under target_dir.
            if (target_dir / "metadata.json").exists():
                yield RunSpec(game=game, target=target, seed=None,
                              target_dir=target_dir, data_dir=target_dir)
                continue
            # New layout: glob seed<N> subdirs.
            for seed_dir in sorted(target_dir.glob("seed*")):
                if not (seed_dir / "metadata.json").exists():
                    continue
                try:
                    seed = int(seed_dir.name[len("seed"):])
                except ValueError:
                    continue
                yield RunSpec(game=game, target=target, seed=seed,
                              target_dir=target_dir, data_dir=seed_dir)


_FRIENDLY_TARGET_RE = re.compile(r"^(.+?)__[0-9a-f]{8,}$")


def _coerce_round_keyed(d: dict | None, cast, *, keep_none: bool = False) -> dict[str, Any]:
    """JSON dict with stringified round keys → dict[str, cast(value)]; drop bad keys.

    When `keep_none=True`, None values are preserved as None (used for `distances`
    where a missing round is meaningful and must be distinguishable from "round
    produced an unparseable value"). Otherwise, None values are dropped.
    """
    if not d:
        return {}
    out: dict[str, Any] = {}
    for k, v in d.items():
        try:
            int(k)
        except (TypeError, ValueError):
            continue
        if v is None:
            if keep_none:
                out[str(int(k))] = None
            continue
        try:
            out[str(int(k))] = cast(v)
        except (TypeError, ValueError):
            continue
    return out


def _learner_stats(meta: dict) -> dict[str, dict]:
    for agent in (meta.get("agents") or []):
        if agent.get("name") == "learner":
            return agent.get("agent_stats") or {}
    return {}


def _target_display(meta: dict, fallback: str) -> str:
    for player in (meta.get("config", {}).get("players") or []):
        if player.get("name") == "target":
            sp = (player.get("args") or {}).get("source_path", "")
            tail = sp.rstrip("/").split("/")[-1]
            m = _FRIENDLY_TARGET_RE.match(tail)
            if m:
                return m.group(1)
    return fallback


def parse_metadata(spec: RunSpec) -> dict:
    """Read metadata.json and produce a partial run record.

    The fields filled by later passes (extract_traj_usage, extract_sim_distances)
    are pre-populated with safe defaults: total_usage=zeros, per_round_usage={},
    per_round_sim_distances=None, per_round_sim_distance_stds=None.
    """
    meta = json.loads((spec.data_dir / "metadata.json").read_text())

    # Distances:
    #   - None values are preserved (round produced no measurable submission).
    #   - Non-finite (inf/nan) are clamped to 1.0 (worst possible distance).
    raw_dist = _coerce_round_keyed(meta.get("distance_history"), float, keep_none=True)
    distances: dict[str, float | None] = {}
    for k, v in raw_dist.items():
        if v is None:
            distances[k] = None
        else:
            distances[k] = v if math.isfinite(v) else 1.0

    if distances:
        n_rounds = max(int(k) for k in distances)
    else:
        n_rounds = int((meta.get("config", {}).get("tournament", {}) or {}).get("rounds") or 5)

    eval_failed = _coerce_round_keyed(meta.get("evaluation_failed"), bool)
    submission_status = meta.get("submission_status_per_round") or {}

    learner_stats = _learner_stats(meta)
    exit_status = {
        str(int(k)): str(v.get("exit_status"))
        for k, v in learner_stats.items()
        if v and "exit_status" in v
    }
    probes = {
        str(int(k)): int(v.get("probe_count"))
        for k, v in learner_stats.items()
        if v and v.get("probe_count") is not None
    }

    per_round_failures: dict[str, dict[str, bool]] = {}
    for r in range(1, n_rounds + 1):
        rs = str(r)
        eval_fail = bool(eval_failed.get(rs)) or (
            rs in submission_status and submission_status[rs] != "ok"
        )
        no_submit = exit_status.get(rs) == "LimitsExceeded"
        per_round_failures[rs] = {"eval_fail": eval_fail, "no_submit": no_submit}

    later = [(int(k), v) for k, v in distances.items() if int(k) >= 1 and v is not None]
    if later:
        best_round, best_distance = min(later, key=lambda x: x[1])
    else:
        best_round, best_distance = None, None

    return {
        "game": spec.game,
        "target": spec.target,
        "target_display": _target_display(meta, fallback=spec.target),
        "seed": spec.seed,
        "n_rounds": n_rounds,
        "distances": distances,
        "best_distance": best_distance,
        "best_round": best_round,
        "evaluation_failed": eval_failed,
        "exit_status": exit_status,
        "per_round_failures": per_round_failures,
        "per_round_probes": probes,
        "total_probe_count": int(meta.get("total_probe_count", 0) or 0),
        "total_usage": {"prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0,
                        "answer_tokens": 0, "api_calls": 0, "cost": 0.0},
        "per_round_usage": {},
        "per_round_probe_failures": None,
        "total_probe_attempts": None,
        "per_round_sim_distances": None,
        "per_round_sim_distance_stds": None,
    }


_PROBE_LINE_RE = re.compile(r"Running inline probe #")
_PROBE_FAIL_RE = re.compile(r"Inline probe failed")
_ROUND_END_RE = re.compile(r"Round (\d+) mean action distance")


def extract_probe_failures(
    data_dir: Path, *, max_rounds: int = 5
) -> tuple[dict[int, int] | None, int | None]:
    """Return (per_round_failures, total_attempts) or (None, None) if no log file.

    Walks tournament.log first, falls back to everything.log. The round attribution
    follows main_full_pool_persistent/plot_probe_failures.py:_parse_per_round_probe_failures
    — probes appearing AFTER 'Round N mean action distance' belong to round N+1.
    """
    for log_name in ("tournament.log", "everything.log"):
        log_path = data_dir / log_name
        if log_path.exists():
            content = log_path.read_text()
            if _PROBE_LINE_RE.search(content) or _PROBE_FAIL_RE.search(content):
                break
    else:
        return None, None

    per_round = {r: 0 for r in range(1, max_rounds + 1)}
    # Intentional divergence from upstream's plot_probe_failures.py (commit 16f4be0),
    # which initializes current_round = 0. Probes appearing before any "Round N mean..."
    # line belong to round 1 in our scheme (round 0 is the basis evaluation; no probes
    # happen there). The unit test in Phase 2.4 Step 1 locks this in.
    current_round = 1
    for line in content.split("\n"):
        m = _ROUND_END_RE.search(line)
        if m:
            current_round = min(int(m.group(1)) + 1, max_rounds)
            continue
        if _PROBE_FAIL_RE.search(line):
            per_round[current_round] += 1
    total_attempts = len(_PROBE_LINE_RE.findall(content))
    return per_round, total_attempts


def extract_traj_usage(traj_path: Path) -> dict:
    """Aggregate token usage and cost from one trajectory file.

    Two cost shapes are supported, in priority order:

    1. **Per-message** (`messages[i].extra.response.usage.cost`):
       summed across assistant messages. This is what OpenRouter populates
       on every call. Calls where `usage.cost is None` are counted as
       api_calls but contribute 0 to the cost total.

    2. **Tournament-level** (`info.model_stats.instance_cost`):
       used when the per-message sum came back exactly 0.0. This is the
       sweagent-style harness convention — one number per trajectory.
       Used by direct-API harnesses that don't log per-call cost. (In this
       project's OpenRouter pools, `instance_cost` is always 0 because
       configs set `cost_tracking: ignore_errors`, so the per-message path
       runs and the fallback never fires.)

    NOTE: trajectory files are CUMULATIVE — `learner_rN.traj.json` contains
    every assistant message from rounds 1..N, not just round N. Callers
    handle per-round delta computation in `extract_run_usage`.

    Both shapes are expected to be cumulative under this convention. The
    per-message path is naturally cumulative (each `r{N}` traj has all
    messages from rounds 1..N, so summing them yields the cumulative
    total). The `instance_cost` path is cumulative when the harness
    writes the running total to each saved trajectory (sweagent does
    this). If a harness instead writes per-round `instance_cost` deltas,
    `extract_run_usage`'s subtraction would double-count — verify
    cumulativity by checking that consecutive `learner_rN.traj.json`
    files have monotonically non-decreasing `instance_cost`.
    """
    data = json.loads(traj_path.read_text())
    total_prompt = total_completion = total_reasoning = api_calls = 0
    total_cost = 0.0
    for msg in data.get("messages", []):
        if msg.get("role") != "assistant":
            continue
        usage = (((msg.get("extra") or {}).get("response") or {}).get("usage") or {})
        if not usage:
            continue
        api_calls += 1
        total_prompt += int(usage.get("prompt_tokens") or 0)
        total_completion += int(usage.get("completion_tokens") or 0)
        details = usage.get("completion_tokens_details") or {}
        total_reasoning += int(details.get("reasoning_tokens") or 0)
        c = usage.get("cost")
        if c is not None:
            total_cost += float(c)
    answer = total_completion - total_reasoning
    if answer < 0:
        # Provider reports reasoning separately from completion (Grok pattern).
        answer = total_completion
    if total_cost == 0.0:
        # Older proprietary pools recorded a single tournament-level number.
        total_cost = float(((data.get("info") or {}).get("model_stats") or {}).get("instance_cost") or 0.0)
    return {
        "prompt_tokens": total_prompt,
        "completion_tokens": total_completion,
        "reasoning_tokens": total_reasoning,
        "answer_tokens": answer,
        "api_calls": api_calls,
        "cost": total_cost,
    }


_USAGE_KEYS = ("prompt_tokens", "completion_tokens", "reasoning_tokens",
               "answer_tokens", "api_calls", "cost")
_ZERO_USAGE = {k: 0 if k != "cost" else 0.0 for k in _USAGE_KEYS}


def extract_run_usage(data_dir: Path) -> tuple[dict, dict[int, dict]]:
    """Return (total_usage, per_round_usage) for all traj files under data_dir.

    data_dir is the dir containing `players/learner/`. Trajectory files are
    cumulative (each rN contains rounds 1..N), so per-round usage is the
    delta between consecutive cumulative files; the run total equals the
    highest-round cumulative directly.
    """
    traj_dir = data_dir / "players" / "learner"
    if not traj_dir.exists():
        return dict(_ZERO_USAGE), {}

    def _round_of(p: Path) -> int:
        try:
            return int(p.stem.split("_r")[1].split(".")[0])
        except (IndexError, ValueError):
            return -1

    # Sort numerically by round, not lexicographically — otherwise r10
    # would sort before r2 once a pool exceeds 9 rounds, breaking the
    # cumulative-delta computation.
    traj_files = sorted(
        (p for p in traj_dir.glob("learner_r*.traj.json") if _round_of(p) >= 0),
        key=_round_of,
    )
    if not traj_files:
        return dict(_ZERO_USAGE), {}

    per_round: dict[int, dict] = {}
    prev_cumulative = dict(_ZERO_USAGE)
    last_cumulative: dict = dict(_ZERO_USAGE)
    for tf in traj_files:
        r = _round_of(tf)
        cumulative = extract_traj_usage(tf)
        per_round[r] = {k: cumulative[k] - prev_cumulative[k] for k in _USAGE_KEYS}
        prev_cumulative = cumulative
        last_cumulative = cumulative
    return last_cumulative, per_round


def _read_traces_from_tar(tar_path: Path, round_num: int) -> dict | None:
    if not tar_path.exists():
        return None
    candidates = [f"{round_num}/traces.json", f"./{round_num}/traces.json"]
    try:
        with tarfile.open(tar_path, "r:gz") as tf:
            for cand in candidates:
                try:
                    member = tf.getmember(cand)
                except KeyError:
                    continue
                f = tf.extractfile(member)
                if f is None:
                    continue
                try:
                    return json.loads(f.read())
                except (json.JSONDecodeError, UnicodeDecodeError):
                    return None
    except (tarfile.TarError, OSError):
        return None
    return None


def extract_sim_distances(
    data_dir: Path, *, n_rounds: int
) -> tuple[dict[str, list[float]] | None, dict[str, float] | None]:
    """Return (per_round_sim_distances, per_round_sim_distance_stds) or (None, None)."""
    rounds_dir = data_dir / "rounds"
    if not rounds_dir.is_dir() or not any(rounds_dir.glob("round_*.tar.gz")):
        return None, None
    sims: dict[str, list[float]] = {}
    stds: dict[str, float] = {}
    for r in range(1, n_rounds + 1):
        tar_path = rounds_dir / f"round_{r}.tar.gz"
        payload = _read_traces_from_tar(tar_path, r)
        if payload is None:
            continue
        per_sim = [
            float(s.get("mean_distance"))
            for s in (payload.get("per_simulation") or [])
            if s.get("mean_distance") is not None and math.isfinite(float(s["mean_distance"]))
        ]
        if per_sim:
            sims[str(r)] = per_sim
        std_raw = payload.get("distance_std")
        try:
            if std_raw is not None and math.isfinite(float(std_raw)):
                stds[str(r)] = float(std_raw)
        except (TypeError, ValueError):
            pass
    return (sims or None), (stds or None)


def _extract_one(args: tuple[RunSpec, bool]) -> dict | None:
    spec, with_sim = args
    try:
        rec = parse_metadata(spec)
    except (json.JSONDecodeError, OSError) as e:
        print(f"  ERROR parse_metadata({spec.data_dir}): {e}", file=sys.stderr)
        return None
    total, per_round = extract_run_usage(spec.data_dir)
    rec["total_usage"] = total
    rec["per_round_usage"] = {str(k): v for k, v in per_round.items()}
    pf, total_attempts = extract_probe_failures(spec.data_dir, max_rounds=rec["n_rounds"])
    rec["per_round_probe_failures"] = (
        {str(k): v for k, v in pf.items()} if pf is not None else None
    )
    rec["total_probe_attempts"] = total_attempts
    if with_sim:
        sims, stds = extract_sim_distances(spec.data_dir, n_rounds=rec["n_rounds"])
        rec["per_round_sim_distances"] = sims
        rec["per_round_sim_distance_stds"] = stds
    return rec


def extract_pool(
    run_dir: Path, *, model: str, model_slug: str,
    with_sim_distances: bool = False, workers: int = 4,
    existing_runs: dict[str, dict] | None = None,
) -> dict:
    """Orchestrate: discover → parse → aggregate → return JSON-ready payload.

    `existing_runs` is keyed by f"{game}/{target}/seed{seed}" (or seedNone) and
    lets the caller resume an interrupted extraction.
    """
    existing_runs = existing_runs or {}
    specs = list(discover_runs(run_dir))
    todo = []
    resumed: list[dict] = []
    for spec in specs:
        key = f"{spec.game}/{spec.target}/seed{spec.seed}"
        if key in existing_runs:
            resumed.append(existing_runs[key])
        else:
            todo.append((spec, with_sim_distances))

    # Catch the common --resume footgun: caller asked for sim-distances but
    # resumed runs were extracted without them. The merged JSON will validate
    # but mix records with and without `per_round_sim_distances`, which
    # downstream metrics treat as "no sim data" — silently halving coverage.
    if with_sim_distances and resumed:
        missing_sim = sum(1 for r in resumed if not r.get("per_round_sim_distances"))
        if missing_sim:
            print(
                f"  WARNING: --resume + --with-sim-distances: {missing_sim} of "
                f"{len(resumed)} resumed runs lack per_round_sim_distances. "
                f"Drop the existing JSON and re-extract from scratch to populate "
                f"sim data uniformly across the pool.",
                file=sys.stderr,
            )

    new_runs: list[dict] = []
    if workers > 1 and todo:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            for rec in ex.map(_extract_one, todo):
                if rec is not None:
                    new_runs.append(rec)
    else:
        for tup in todo:
            rec = _extract_one(tup)
            if rec is not None:
                new_runs.append(rec)

    all_runs = sorted(resumed + new_runs,
                       key=lambda r: (r["game"], r["target"], r["seed"] or -1))
    bests = [r["best_distance"] for r in all_runs if r["best_distance"] is not None]
    total_cost = sum(r["total_usage"]["cost"] for r in all_runs)
    total_tokens = sum(r["total_usage"]["prompt_tokens"] + r["total_usage"]["completion_tokens"]
                       for r in all_runs)
    summary = {
        "mean_best_distance": (sum(bests) / len(bests)) if bests else None,
        "median_best_distance": sorted(bests)[len(bests) // 2] if bests else None,
        "total_cost_usd": total_cost,
        "total_tokens": total_tokens,
        "mean_cost_per_run": (total_cost / len(all_runs)) if all_runs else 0.0,
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "model": model,
        "model_slug": model_slug,
        "source_dir": str(run_dir),
        "extracted_at": _dt.datetime.now(_dt.UTC).isoformat(),
        "n_runs": len(all_runs),
        "n_complete": sum(1 for r in all_runs if r["n_rounds"] >= 5),
        "summary": summary,
        "runs": all_runs,
    }


def main() -> None:
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run_dir", type=Path)
    p.add_argument("--model", required=True, help="Display name (e.g. 'GPT-5')")
    p.add_argument("--model-slug", required=True, help="Filename slug (e.g. 'gpt-5')")
    p.add_argument("--with-sim-distances", action="store_true",
                   help="Also walk rounds/round_*.tar.gz for per-simulation distances (~4 min per pool)")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--output-dir", type=Path,
                   default=Path("plotting/paper/results"))
    args = p.parse_args()

    run_dir = args.run_dir.resolve()
    if not run_dir.exists():
        sys.exit(f"ERROR: {run_dir} not found")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    output_path = args.output_dir / f"{args.model_slug.replace('/', '_').replace(' ', '_')}.json"

    existing: dict[str, dict] = {}
    if args.resume and output_path.exists():
        prev = json.loads(output_path.read_text())
        for r in prev.get("runs", []):
            existing[f"{r['game']}/{r['target']}/seed{r['seed']}"] = r
        print(f"Resume: loaded {len(existing)} existing runs")

    payload = extract_pool(
        run_dir, model=args.model, model_slug=args.model_slug,
        with_sim_distances=args.with_sim_distances, workers=args.workers,
        existing_runs=existing,
    )
    from plotting.paper.schema import validate_payload
    validate_payload(payload)
    output_path.write_text(json.dumps(payload, indent=2))
    print(f"Written: {output_path} ({payload['n_runs']} runs)")
    if payload["summary"]["total_cost_usd"]:
        print(f"  total cost: ${payload['summary']['total_cost_usd']:.2f}")


if __name__ == "__main__":
    main()
