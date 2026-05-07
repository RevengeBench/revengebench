# plotting/compaction/data_loader.py
"""Shared data loading for the history-compaction ablation.

Aggregate data is read from per-condition JSONs produced by extract.py
(stored under plotting/compaction/results/). Granular per-step / per-call
data is still loaded lazily from trajectory files via per_round_steps_for_run().
"""
from __future__ import annotations

import json
import glob
import os
from pathlib import Path

import numpy as np

from plotting import paper_style

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
KEEP = REPO_ROOT / "logs_keep" / "compaction"

GAMES = ["battlesnake", "halite"]
CONDS = ["compact", "compact_k1", "nocompact"]
COND_LABELS = {"compact": "k=3", "compact_k1": "k=1", "nocompact": "no-compact"}
GAME_LABELS = {"battlesnake": "BattleSnake", "halite": "Halite"}

# Token pricing (fitted from all 180 trajectory files via least-squares)
PRICE_INPUT = 1.2505e-6        # $ per input token
PRICE_TEXT_OUT = 0.0            # negligible
PRICE_REASONING = 10.0067e-6   # $ per reasoning token

CHARS_PER_TOKEN = 3.5
INPUT_COST_PER_TOKEN = 1.25 / 1_000_000

# Colors from OKABE_ITO
COND_COLORS = {
    "nocompact":  paper_style.OKABE_ITO[5],  # vermillion
    "compact":    paper_style.OKABE_ITO[0],  # blue
    "compact_k1": paper_style.OKABE_ITO[2],  # bluish green
}
COND_MARKERS = {
    "compact": "o",
    "compact_k1": "s",
    "nocompact": "D",
}


def _step_costs_from_traj(traj_path: str) -> list[float]:
    """Extract per-step cost from a trajectory file using token usage."""
    with open(traj_path) as f:
        t = json.load(f)
    step_costs: list[float] = []
    for m in t["messages"]:
        if "extra" not in m or "response" not in m["extra"]:
            continue
        u = m["extra"]["response"].get("usage", {})
        prompt = u.get("prompt_tokens", 0)
        comp = u.get("completion_tokens", 0)
        cd = u.get("completion_tokens_details") or {}
        reasoning = cd.get("reasoning_tokens", 0) or 0
        text_out = comp - reasoning
        cost = prompt * PRICE_INPUT + text_out * PRICE_TEXT_OUT + reasoning * PRICE_REASONING
        step_costs.append(cost)
    return step_costs


def load_all(results_dir: Path = Path("plotting/compaction/results")) -> list[dict]:
    """Load all condition JSONs and return a flat list of run records.

    Run records carry per-round aggregates (distances, costs, api_calls) ready for
    plotting. Granular per-step / per-call data still goes through the trajectory
    walkers below (which need the original log dir referenced by `source_dir`).
    """
    out = []
    for jp in sorted(results_dir.glob("*.json")):
        payload = json.loads(jp.read_text())
        cond = payload.get("condition", jp.stem)
        source_dir = payload.get("source_dir")  # for downstream traj walking
        for run in payload["runs"]:
            # Translate unified schema → compaction's expected per-round dicts.
            dists = {int(k): float(v) for k, v in run["distances"].items() if v is not None}
            costs = {int(k): float(v.get("cost") or 0.0) for k, v in run["per_round_usage"].items()}
            api_calls = {int(k): int(v.get("api_calls") or 0) for k, v in run["per_round_usage"].items()}
            out.append({
                "game": run["game"], "cond": cond,
                "tgt": run["target"], "seed": run["seed"],
                "source_dir": source_dir,
                "dists": dists, "costs": costs, "api_calls": api_calls,
                # per_round_steps is filled lazily by per_round_steps_for_run()
            })
    return out


def per_round_steps_for_run(run: dict) -> dict[int, list[float]]:
    """Walk traj files under source_dir for one (game, target, seed) run.

    Returns dict mapping round → list of per-call cost deltas. Empty if source_dir
    is unavailable or trajectories are missing.
    """
    source_dir = run.get("source_dir")
    if not source_dir:
        return {}
    # Build the per-target data dir matching the source layout.
    base = Path(source_dir) / run["game"] / run["tgt"]
    if run["seed"] is not None:
        base = base / f"seed{run['seed']}"
    traj_dir = base / "players" / "learner"
    if not traj_dir.exists():
        return {}
    # Cumulative trajectory files: per-round costs are deltas between rN and r{N-1}.
    out: dict[int, list[float]] = {}
    prev_costs: list[float] = []  # cumulative list of step costs across previous rounds
    for tf in sorted(traj_dir.glob("learner_r*.traj.json")):
        try:
            r = int(tf.stem.split("_r")[1].split(".")[0])
        except (IndexError, ValueError):
            continue
        data = json.loads(tf.read_text())
        all_costs = [
            float(((m.get("extra") or {}).get("response") or {}).get("usage", {}).get("cost") or 0.0)
            for m in data.get("messages", [])
            if m.get("role") == "assistant"
        ]
        # This round's step costs = the new tail beyond what previous rounds covered.
        new_costs = all_costs[len(prev_costs):]
        out[r] = new_costs
        prev_costs = all_costs
    return out


def collect_prompt_tokens() -> dict[str, np.ndarray]:
    """Collect prompt tokens per API call for each condition (across games)."""
    data: dict[str, list[int]] = {c: [] for c in CONDS}
    for game in GAMES:
        for cond in CONDS:
            pattern = str(KEEP / game / cond / "**" / "*.traj.json")
            for tp in sorted(glob.glob(pattern, recursive=True)):
                with open(tp) as f:
                    t = json.load(f)
                for m in t["messages"]:
                    if m.get("role") != "assistant":
                        continue
                    u = m.get("extra", {}).get("response", {}).get("usage", {})
                    pt = u.get("prompt_tokens", 0)
                    if pt > 0:
                        data[cond].append(pt)
    return {c: np.array(v) for c, v in data.items()}
