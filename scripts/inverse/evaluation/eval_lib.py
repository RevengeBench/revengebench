#!/usr/bin/env python3
"""Shared evaluation library for inverse-strategy experiments.

Provides utility functions used by the evaluation scripts:
- generate_ood_traces.py  (OOD trace generation)
- generate_id_traces.py   (ID trace generation)
- evaluate_ood.py         (OOD evaluation CLI)
- evaluate_baselines.py   (baseline evaluation: pool_mean, best_elo for OOD/ID)
- compute_ood_and_pool_mean.py  (aggregation)

Key exports:
- Metadata: load_metadata, get_game_name, get_target_source, get_used_opponents,
            get_game_config, get_best_round, get_distance_history
- Pool/opponents: detect_pool_dir, discover_held_out_opponents, sample_pool_strategies,
                  find_best_elo_strategy
- PvP infra: setup_arena_and_agents, run_sims
- Evaluation: evaluate_learner
- Code extraction: extract_learner_code, _setup_best_elo_workspace
"""

from __future__ import annotations

import json
import logging
import random
import shutil
import tarfile
import time
from pathlib import Path
from typing import Any

import codeclash  # noqa: F401 — register arenas/agents
import codeclash.tournaments.inverse_strategy  # noqa: F401
from codeclash.agents import get_agent
from codeclash.arenas import get_arena
from codeclash.constants import DIR_WORK
from codeclash.game_context import GameContext
from codeclash.strategy_pool import StrategyPool
from codeclash.utils.log import get_logger

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════════════
# Metadata helpers
# ═══════════════════════════════════════════════════════════════════════════

def load_metadata(tournament_dir: Path) -> dict:
    meta_file = tournament_dir / "metadata.json"
    if not meta_file.exists():
        raise FileNotFoundError(f"metadata.json not found in {tournament_dir}")
    return json.loads(meta_file.read_text())


def get_target_source(metadata: dict) -> str:
    for p in metadata.get("config", {}).get("players", []):
        if p.get("name") == "target":
            return p["args"]["source_path"]
    raise ValueError("No target source_path in metadata")


def get_game_name(metadata: dict) -> str:
    return metadata.get("config", {}).get("game", {}).get("name", "")


def get_game_config(metadata: dict) -> dict:
    return metadata.get("config", {}).get("game", {})


def get_used_opponents(metadata: dict) -> set[str]:
    oh = metadata.get("opponent_history", {})
    used = set()
    for opps in oh.values():
        used.update(opps)
    return used


def get_distance_history(metadata: dict) -> dict[str, float]:
    return metadata.get("distance_history", {})


def get_best_round(metadata: dict) -> int:
    dh = get_distance_history(metadata)
    candidates = {int(r): d for r, d in dh.items() if int(r) >= 1 and d is not None}
    if not candidates:
        raise ValueError("No distance history for rounds >= 1")
    return min(candidates, key=candidates.get)


def find_best_elo_strategy(pool_dir: Path, game_name: str, exclude_source: str) -> Path | None:
    """Find the highest-ELO strategy in the pool, excluding the target itself."""
    exclude_resolved = Path(exclude_source).resolve()
    best_elo, best_path = -1e9, None
    pool = StrategyPool(pool_dir, game_name)
    for s in pool.strategies:
        if s.resolve() == exclude_resolved:
            continue
        prov = s / "provenance.json"
        if not prov.exists():
            continue
        try:
            elo = json.loads(prov.read_text()).get("elo")
            if elo is not None and elo > best_elo:
                best_elo, best_path = elo, s
        except (json.JSONDecodeError, OSError):
            continue
    return best_path


def sample_pool_strategies(
    pool_dir: Path, game_name: str, exclude_source: str, n: int = 5, seed: int = 42,
) -> list[Path]:
    """Sample *n* random pool strategies, excluding the target itself."""
    exclude_resolved = Path(exclude_source).resolve()
    pool = StrategyPool(pool_dir, game_name)
    candidates = [s for s in pool.strategies if s.resolve() != exclude_resolved]
    rng = random.Random(seed)
    if len(candidates) <= n:
        return candidates
    return rng.sample(candidates, n)


# ═══════════════════════════════════════════════════════════════════════════
# Held-out opponent discovery
# ═══════════════════════════════════════════════════════════════════════════

def discover_held_out_opponents(
    pool_dir: Path, game_name: str, target_source: str, used_opponents: set[str],
) -> list[Path]:
    pool = StrategyPool(pool_dir, game_name)
    target_resolved = Path(target_source).resolve()
    return sorted(
        [s for s in pool.strategies
         if s.resolve() != target_resolved and str(s) not in used_opponents],
        key=lambda p: p.name,
    )


# ═══════════════════════════════════════════════════════════════════════════
# Learner code extraction
# ═══════════════════════════════════════════════════════════════════════════

def extract_learner_code(
    tournament_dir: Path, round_num: int, dest_dir: Path,
) -> Path | None:
    """Extract entire learner workspace from round archive. Returns workspace path."""
    archive = tournament_dir / "rounds" / f"round_{round_num}.tar.gz"
    if not archive.exists():
        return None

    workspace = dest_dir / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)

    prefix = f"{round_num}/learner_code/workspace/"
    try:
        with tarfile.open(archive, "r:gz") as tar:
            for member in tar.getmembers():
                if not member.name.startswith(prefix):
                    continue
                rel = member.name[len(prefix):]
                if not rel or ".git" in rel or "__pycache__" in rel:
                    continue
                dest = workspace / rel
                if member.isdir():
                    dest.mkdir(parents=True, exist_ok=True)
                elif member.isfile():
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    f = tar.extractfile(member)
                    if f is not None:
                        dest.write_bytes(f.read())
    except (tarfile.TarError, OSError) as e:
        logger.warning(f"Failed to extract round {round_num}: {e}")
        return None
    return workspace


# ═══════════════════════════════════════════════════════════════════════════
# Pool directory auto-detection
# ═══════════════════════════════════════════════════════════════════════════

_DEFAULT_POOL_DIRS = {
    "BattleSnake": "data/inverse/targets/battlesnake",
    "Halite": "data/inverse/targets/halite",
    "HuskyBench": "data/inverse/targets/huskybench",
    "RoboCode": "data/inverse/targets/robocode",
    "RobotRumble": "data/inverse/targets/robotrumble",
}

# ═══════════════════════════════════════════════════════════════════════════
# OOD baselines directory (model-independent traces + pool-mean results)
# ═══════════════════════════════════════════════════════════════════════════

_OOD_BASELINES_DIR = Path("logs_keep/ood_baselines")


def _resolve_ood_traces(game_name: str, tournament_dir: Path) -> Path:
    """Find OOD traces directory: check shared ood_baselines first, fall back to tournament."""
    target_name = tournament_dir.name  # e.g. "targetc15659fab903"
    shared = _OOD_BASELINES_DIR / game_name.lower() / target_name / "traces"
    if shared.exists():
        return shared
    # Legacy fallback
    return tournament_dir / "ood_eval" / "traces"


def _resolve_ood_baseline_dir(game_name: str, tournament_dir: Path, baseline: str) -> Path:
    """Resolve baseline output directory: shared location for model-independent baselines."""
    target_name = tournament_dir.name
    if baseline == "pool_mean":
        shared = _OOD_BASELINES_DIR / game_name.lower() / target_name / f"baseline_{baseline}"
        shared.mkdir(parents=True, exist_ok=True)
        return shared
    # Model-dependent baselines stay in tournament dir
    d = tournament_dir / "ood_eval" / f"baseline_{baseline}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def detect_pool_dir(metadata: dict) -> Path:
    pool_cfg = metadata.get("config", {}).get("strategy_pool", {})
    for key in ("pool_dir", "opponent_pool_dir"):
        d = pool_cfg.get(key)
        if d and Path(d).exists():
            return Path(d)
    default = _DEFAULT_POOL_DIRS.get(get_game_name(metadata))
    if default and Path(default).exists():
        return Path(default)
    raise ValueError(f"Cannot auto-detect pool dir. Use --pool-dir.")


# ═══════════════════════════════════════════════════════════════════════════
# Phase 2: PvP simulations  (reuses codeclash arenas + static agents)
# ═══════════════════════════════════════════════════════════════════════════

def setup_arena_and_agents(game_config, target_source, opponent_source, output_dir):
    """Mirrors run_pool_eval.py / InverseStrategyTournament.__init__."""
    tournament_id = f"ood_eval.{time.strftime('%y%m%d%H%M%S')}"
    if not Path(target_source).is_absolute():
        target_source = str(Path.cwd() / target_source)
    if not Path(opponent_source).is_absolute():
        opponent_source = str(Path.cwd() / opponent_source)

    config = {
        "game": game_config,
        "players": [
            {"agent": "static", "name": "target", "editable": False,
             "args": {"source_path": target_source}},
            {"agent": "static", "name": "opponent", "editable": False,
             "args": {"source_path": opponent_source}},
        ],
        "prompts": {},
        "tournament": {"rounds": 0},
    }
    arena = get_arena(config, tournament_id=tournament_id,
                      local_output_dir=output_dir, keep_containers=True)

    def _make(agent_conf):
        env = arena.get_environment(f"{arena.game_id}.{agent_conf['name']}")
        ctx = GameContext(
            id=arena.game_id, log_env=arena.log_env, log_local=arena.log_local,
            name=arena.name, player_id=agent_conf["name"], prompts={},
            round=1, rounds=0, working_dir=str(DIR_WORK),
        )
        return get_agent(agent_conf, ctx, env)

    return arena, _make(config["players"][0]), _make(config["players"][1])


def run_sims(arena, target_agent, opponent_agent, opponents, traces_dir, eval_logger,
             game_name=None):
    """Run target vs each opponent via arena.run_round() + update_strategy().

    After each run_round(), game_agents is shuffled in-place. We detect the
    post-shuffle order to write metadata needed by evaluators:
    - RobotRumble: _target_team.txt (Blue/Red)
    - Halite: _target_hlt_name (from first .hlt file)
    """
    game_agents = [target_agent, opponent_agent]

    for i, opp_path in enumerate(opponents):
        opp_name = opp_path.name
        opp_trace_dir = traces_dir / opp_name

        # Cache: skip if traces already exist
        existing = list(opp_trace_dir.glob("sim_*")) + list(opp_trace_dir.glob("*.hlt")) \
                 + list(opp_trace_dir.glob("record_*")) + list(opp_trace_dir.glob("game_log_*"))
        if opp_trace_dir.exists() and existing:
            eval_logger.info(f"  [{i+1}/{len(opponents)}] {opp_name:<45s}  cached ({len(existing)} files)")
            continue

        opponent_agent.update_strategy(opp_path)

        round_dir = arena.log_local / "rounds" / str(i)
        if round_dir.exists():
            shutil.rmtree(round_dir)

        t0 = time.time()
        try:
            arena.run_round(game_agents, i)
        except Exception as e:
            eval_logger.warning(f"  [{i+1}] {opp_name}: sim failed: {e}")
            continue

        # After run_round, game_agents is shuffled: [0]=first, [1]=second
        # RobotRumble: [0]=Blue, [1]=Red
        target_is_first = (game_agents[0] is target_agent)

        # Move trace files to per-opponent dir
        round_dir = arena.log_local / "rounds" / str(i)
        if not round_dir.exists():
            eval_logger.warning(f"  [{i+1}] {opp_name}: round dir missing")
            continue
        opp_trace_dir.mkdir(parents=True, exist_ok=True)
        for f in sorted(round_dir.iterdir()):
            if f.is_file():
                shutil.move(str(f), str(opp_trace_dir / f.name))

        # Write post-shuffle metadata for evaluators
        if game_name == "RobotRumble":
            team = "Blue" if target_is_first else "Red"
            (opp_trace_dir / "_target_team.txt").write_text(team)

        if game_name == "Halite":
            # Detect target's in-game bot name from first .hlt file
            hlt_files = sorted(opp_trace_dir.glob("*.hlt"))
            if hlt_files:
                try:
                    import json as _json
                    hlt_data = _json.loads(hlt_files[0].read_text())
                    names = hlt_data.get("player_names", [])
                    pos = 0 if target_is_first else 1
                    if pos < len(names):
                        (opp_trace_dir / "_target_hlt_name.txt").write_text(names[pos])
                except Exception:
                    pass

        n = len([f for f in opp_trace_dir.iterdir() if f.is_file()])
        eval_logger.info(f"  [{i+1}/{len(opponents)}] {opp_name:<45s}  {n} files  ({time.time()-t0:.1f}s)")


# ═══════════════════════════════════════════════════════════════════════════
# Phase 3: Offline evaluation  (reuses codeclash trace parsers)
#
# Learner loading mirrors:
#   - _load_learner_module()     for Python games
#   - _setup_compiled_learner()  for Halite (via MAP_FILE_TYPE_TO_COMPILE/RUN)
#   - _process_robotrumble_traces() Docker JS harness
#   - _process_huskybench_traces() Bot subclass loading
#
# Evaluation loop mirrors _process_*_traces():
#   extract_state_action_pairs() → query learner → actions_distance()
# ═══════════════════════════════════════════════════════════════════════════

def _load_python_learner(workspace: Path, submission: str):
    """Load a Python move function. Mirrors _load_learner_module()."""
    import importlib.util
    import sys

    submission_py = workspace / submission
    if submission_py.is_dir() or not submission_py.exists():
        fallback = workspace / "main.py"
        if fallback.exists():
            submission_py = fallback
    if not submission_py.exists():
        return None

    code_dir = str(submission_py.parent)
    if code_dir not in sys.path:
        sys.path.insert(0, code_dir)

    spec = importlib.util.spec_from_file_location("ood_learner", submission_py)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as e:
        logger.warning(f"Failed to load {submission_py}: {e}")
        return None

    for attr in ("move", "choose_move", "robot"):
        func = getattr(module, attr, None)
        if func is not None:
            return func, module
    return None


def _compile_halite_learner(workspace: Path) -> str | None:
    """Compile Halite learner. Mirrors _setup_compiled_learner().
    Returns executable command string via MAP_FILE_TYPE_TO_RUN."""
    import subprocess as sp
    from codeclash.arenas.halite.halite import MAP_FILE_TYPE_TO_COMPILE, MAP_FILE_TYPE_TO_RUN

    sub_dir = workspace / "submission"
    if not sub_dir.exists():
        return None

    main_files = [f.name for f in sub_dir.iterdir()
                  if f.name.startswith("main.") and f.suffix in MAP_FILE_TYPE_TO_RUN]
    if not main_files:
        return None

    main_ext = Path(main_files[0]).suffix
    if main_ext in MAP_FILE_TYPE_TO_COMPILE:
        result = sp.run(
            MAP_FILE_TYPE_TO_COMPILE[main_ext].format(name="main"),
            shell=True, cwd=sub_dir, capture_output=True, text=True, timeout=30,
        )
        if result.returncode != 0:
            logger.warning(f"Compilation failed: {result.stderr[:500]}")
            return None

    return MAP_FILE_TYPE_TO_RUN[main_ext].format(path=str(sub_dir), name="main")


# Game-specific sim file globs (same patterns as _process_*_traces)
_SIM_GLOBS = {
    "BattleSnake": ["sim_*.jsonl"],
    "Halite":      ["*.hlt"],
    "RoboCode":    ["record_*.xml"],
    "RobotRumble": ["sim_*.json"],
    "HuskyBench":  ["game_log_*.json"],
}

# Submission paths (same as codeclash arena configs)
_SUBMISSIONS = {
    "BattleSnake": "main.py",
    "Halite":      "submission/",
    "RoboCode":    "robots/custom/",
    "RobotRumble": "robot.js",
    "HuskyBench":  "client/player.py",
}


def _find_sim_files(traces_dir: Path, game_name: str) -> list[Path]:
    globs = _SIM_GLOBS.get(game_name, ["sim_*"])
    files = []
    for g in globs:
        files.extend(traces_dir.glob(f"*/{g}"))
        if not files:
            files.extend(traces_dir.glob(g))
    return sorted(files)


def _eval_python_game(game_name, workspace, traces_dir, target_name, eval_logger):
    """Generic eval for Python-based games (BattleSnake, RoboCode).
    Mirrors _process_battlesnake_traces / _process_robocode_traces."""
    parser = __import__(f"codeclash.traces.parsers.{game_name.lower()}",
                        fromlist=["extract_state_action_pairs", "actions_distance"])

    submission = _SUBMISSIONS.get(game_name, "main.py")
    result = _load_python_learner(workspace, submission)
    if result is None:
        return {"error": f"Failed to load learner ({submission})"}
    move_func, _ = result

    sim_files = _find_sim_files(traces_dir, game_name)
    if not sim_files:
        return {"error": f"No sim files found"}

    total_actions = 0
    total_distance = 0.0
    per_opponent = []

    for opp_dir in sorted(set(f.parent for f in sim_files)):
        opp_sims = [f for f in sim_files if f.parent == opp_dir]
        opp_actions, opp_distance = 0, 0.0

        # RoboCode uses pkg aliases; resolve via _pkg_to_agent.json
        parser_target = target_name
        pkg_map = opp_dir / "_pkg_to_agent.json"
        if not pkg_map.exists():
            pkg_map = traces_dir / "_pkg_to_agent.json"
        if pkg_map.exists():
            mapping = json.loads(pkg_map.read_text())
            parser_target = {v: k for k, v in mapping.items()}.get(target_name, target_name)

        for sim_file in opp_sims:
            try:
                pairs = parser.extract_state_action_pairs(sim_file, parser_target)
            except Exception as e:
                if eval_logger:
                    eval_logger.warning(f"Parse error {sim_file.name}: {e}")
                continue
            for state, target_action in pairs:
                try:
                    learner_action = move_func(state)
                    if isinstance(learner_action, dict) and "move" in learner_action:
                        learner_action = learner_action["move"]
                except Exception:
                    continue
                opp_actions += 1
                opp_distance += parser.actions_distance(learner_action, target_action)

        total_actions += opp_actions
        total_distance += opp_distance
        per_opponent.append({
            "opponent": opp_dir.name, "total_actions": opp_actions,
            "mean_distance": opp_distance / opp_actions if opp_actions else None,
        })

    if total_actions == 0:
        return {"error": "No actions evaluated"}
    return {"total_actions": total_actions, "mean_distance": total_distance / total_actions,
            "num_opponents": len(per_opponent), "per_opponent": per_opponent}


def _eval_halite(workspace, traces_dir, target_name, eval_logger):
    """Mirrors _process_halite_traces(). Uses eval_bot_against_hlt()."""
    from codeclash.traces.parsers.halite import actions_distance, eval_bot_against_hlt

    executable = _compile_halite_learner(workspace)
    if executable is None:
        return {"error": "Failed to compile Halite learner"}

    hlt_files = _find_sim_files(traces_dir, "Halite")
    if not hlt_files:
        return {"error": "No .hlt files found"}

    total_actions = 0
    total_distance = 0.0
    per_opponent = []

    for opp_dir in sorted(set(f.parent for f in hlt_files)):
        opp_hlts = [f for f in hlt_files if f.parent == opp_dir]
        opp_actions, opp_distance = 0, 0.0

        # Read per-opponent target bot name (written by run_sims after shuffle)
        hlt_name_file = opp_dir / "_target_hlt_name.txt"
        if hlt_name_file.exists():
            hlt_target_name = hlt_name_file.read_text().strip()
        else:
            # Fallback: use _target_team.txt to determine position, then read name from .hlt
            from codeclash.traces.parsers.halite import load_hlt_file as _load_hlt
            _data = _load_hlt(opp_hlts[0])
            names = _data.get("player_names", [])
            team_file = opp_dir / "_target_team.txt"
            if team_file.exists():
                team = team_file.read_text().strip()
                pos = 0 if team == "Blue" else 1
            else:
                pos = 0  # last resort
            hlt_target_name = names[pos] if pos < len(names) else names[0] if names else ""
        if eval_logger:
            eval_logger.info(f"  {opp_dir.name}: hlt_target_name={hlt_target_name}")

        for hlt_file in opp_hlts:
            try:
                pairs = eval_bot_against_hlt(executable, hlt_file, hlt_target_name)
                for bot_moves, target_moves in pairs:
                    opp_actions += 1
                    opp_distance += actions_distance(bot_moves, target_moves)
            except Exception as e:
                if eval_logger:
                    eval_logger.warning(f"Error {hlt_file.name}: {e}")
        total_actions += opp_actions
        total_distance += opp_distance
        per_opponent.append({
            "opponent": opp_dir.name, "total_actions": opp_actions,
            "mean_distance": opp_distance / opp_actions if opp_actions else None,
        })

    if total_actions == 0:
        return {"error": "No actions evaluated"}
    return {"total_actions": total_actions, "mean_distance": total_distance / total_actions,
            "num_opponents": len(per_opponent), "per_opponent": per_opponent}


def _eval_robotrumble(workspace, traces_dir, target_name, eval_logger):
    """Mirrors _process_robotrumble_traces(). Uses JS Docker harness."""
    import subprocess
    from codeclash.traces.parsers.robotrumble import actions_distance, extract_state_action_pairs

    robot_js = (workspace / "robot.js").resolve()
    if not robot_js.exists():
        return {"error": "robot.js not found"}

    # JS harness/stdlib shipped with codeclash (same as tournament)
    # eval_lib.py is at scripts/inverse/evaluation/ → 4 parents up to project root
    parsers_dir = Path(__file__).resolve().parent.parent.parent.parent / "codeclash" / "traces" / "parsers"
    harness_js = (parsers_dir / "robotrumble_eval_harness.js").resolve()
    stdlib_js = (parsers_dir / "robotrumble_stdlib.js").resolve()
    lodash_js = (parsers_dir / "robotrumble_lodash.min.js").resolve()

    sim_files = _find_sim_files(traces_dir, "RobotRumble")
    if not sim_files:
        return {"error": "No sim files found"}

    # Collect work items (same batching as tournament)
    # Target is always agents[0] = Blue in RobotRumble arena
    work_items = []
    for sim_file in sim_files:
        team_file = sim_file.parent / "_target_team.txt"
        team = team_file.read_text().strip() if team_file.exists() else "Blue"
        try:
            for state, target_action in extract_state_action_pairs(sim_file, team):
                work_items.append((
                    sim_file.parent.name,
                    {"state": {"objs": state["all_objs"], "turn": state.get("turn", 0)},
                     "team": state["team"]},
                    target_action,
                ))
        except Exception as e:
            if eval_logger:
                eval_logger.warning(f"Parse error {sim_file.name}: {e}")

    if not work_items:
        return {"error": "No state-action pairs extracted"}

    payload = "\n".join(json.dumps(w[1], separators=(",", ":")) for w in work_items) + "\n"
    docker_cmd = [
        "docker", "run", "--rm", "-i",
        "-v", f"{harness_js}:/eval/harness.js:ro",
        "-v", f"{stdlib_js}:/eval/stdlib.js:ro",
        "-v", f"{lodash_js}:/eval/lodash.js:ro",
        "-v", f"{robot_js}:/eval/robot.js:ro",
        "node:18-alpine", "node",
        "/eval/harness.js", "/eval/stdlib.js", "/eval/robot.js", "/eval/lodash.js",
    ]
    try:
        proc = subprocess.run(docker_cmd, input=payload, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return {"error": "JS evaluation timed out"}
    if proc.returncode != 0:
        return {"error": f"JS eval failed: {proc.stderr[:200]}"}

    output_lines = [l for l in proc.stdout.strip().split("\n") if l.strip()]
    if len(output_lines) != len(work_items):
        return {"error": f"JS output mismatch: {len(output_lines)} vs {len(work_items)}"}

    opp_stats: dict[str, dict] = {}
    for idx, (opp_name, _, target_action) in enumerate(work_items):
        learner_action = json.loads(output_lines[idx])
        s = opp_stats.setdefault(opp_name, {"actions": 0, "distance": 0.0})
        s["actions"] += 1
        s["distance"] += actions_distance(learner_action, target_action)

    total_actions = sum(s["actions"] for s in opp_stats.values())
    total_distance = sum(s["distance"] for s in opp_stats.values())
    return {
        "total_actions": total_actions,
        "mean_distance": total_distance / total_actions if total_actions else None,
        "num_opponents": len(opp_stats),
        "per_opponent": [
            {"opponent": n, "total_actions": s["actions"],
             "mean_distance": s["distance"] / s["actions"] if s["actions"] else None}
            for n, s in sorted(opp_stats.items())
        ],
    }


def _eval_huskybench(workspace, traces_dir, target_name, eval_logger):
    """Mirrors _process_huskybench_traces(). Uses Bot subclass + get_action()."""
    import importlib.util
    import inspect
    import sys
    from codeclash.traces.parsers.huskybench import actions_distance, extract_state_action_pairs, normalize_action

    submission_py = workspace / "client" / "player.py"
    for alt in ("bot.py", "main.py"):
        if submission_py.exists():
            break
        submission_py = workspace / "client" / alt
    if not submission_py.exists():
        return {"error": "No HuskyBench submission found in client/"}

    code_dir = str(submission_py.parent)
    if code_dir not in sys.path:
        sys.path.insert(0, code_dir)

    try:
        spec = importlib.util.spec_from_file_location("ood_huskybench", submission_py)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    except Exception as e:
        return {"error": f"Failed to load module: {e}"}

    bot_class = None
    for attr_name in dir(module):
        attr = getattr(module, attr_name, None)
        if inspect.isclass(attr) and hasattr(attr, "get_action") and attr_name != "Bot":
            bot_class = attr
            break
    if bot_class is None:
        return {"error": "No Bot subclass with get_action() found"}

    RoundStateClient = getattr(module, "RoundStateClient", None)
    if RoundStateClient is None:
        return {"error": "RoundStateClient not found"}

    try:
        bot = bot_class()
    except Exception as e:
        return {"error": f"Failed to instantiate bot: {e}"}

    # query_bot — copied from _process_huskybench_traces
    def query_bot(state):
        player_bets = {"0": 0, "1": 0}
        for ah in state.get("action_history", []):
            pid = "0" if ah["player"] == "you" else "1"
            player_bets[pid] = player_bets.get(pid, 0) + ah.get("amount", 0)
        remaining_chips = state.get("my_stack", 10000)
        blinds = state.get("blinds", {})
        try:
            bot.on_start(remaining_chips, state.get("hole_cards", []),
                         blinds.get("big", 10), 1, 0, [0, 1])
        except Exception:
            pass
        try:
            round_state = RoundStateClient(
                round_num=state.get("hand_number", 0), round=state.get("round", "preflop"),
                community_cards=state.get("community_cards", []), pot=state.get("pot", 0),
                current_player=[0], current_bet=state.get("current_bet", 0),
                min_raise=blinds.get("big", 10), max_raise=remaining_chips,
                player_bets=player_bets, player_actions={},
                player_money={"0": remaining_chips,
                              "1": state["opponent_stacks"][0] if state.get("opponent_stacks") else 10000},
                side_pots=[],
            )
        except Exception:
            return None
        try:
            try:
                bot.on_round_start(round_state, remaining_chips)
            except Exception:
                pass
            result = bot.get_action(round_state, remaining_chips)
            if isinstance(result, tuple) and len(result) == 2:
                action, amount = result
                name = action.name
                if name == "ALL_IN":
                    return "RAISE:1.0000"
                elif name == "RAISE":
                    return normalize_action({"action": "RAISE", "amount": amount},
                                            player_stack=remaining_chips)
                else:
                    return name
        except Exception:
            pass
        return None

    sim_files = _find_sim_files(traces_dir, "HuskyBench")
    if not sim_files:
        return {"error": "No game_log files found"}

    total_actions = 0
    total_distance = 0.0
    per_opponent = []

    for opp_dir in sorted(set(f.parent for f in sim_files)):
        opp_sims = [f for f in sim_files if f.parent == opp_dir]
        opp_actions, opp_distance = 0, 0.0
        for sim_file in opp_sims:
            try:
                for state, target_action in extract_state_action_pairs(sim_file, target_name):
                    learner_action = query_bot(state)
                    if learner_action is None:
                        continue
                    opp_actions += 1
                    opp_distance += actions_distance(learner_action, target_action)
            except Exception as e:
                if eval_logger:
                    eval_logger.warning(f"Error {sim_file.name}: {e}")
        total_actions += opp_actions
        total_distance += opp_distance
        per_opponent.append({
            "opponent": opp_dir.name, "total_actions": opp_actions,
            "mean_distance": opp_distance / opp_actions if opp_actions else None,
        })

    if total_actions == 0:
        return {"error": "No actions evaluated"}
    return {"total_actions": total_actions, "mean_distance": total_distance / total_actions,
            "num_opponents": len(per_opponent), "per_opponent": per_opponent}


# Dispatch table
_EVALUATORS = {
    "BattleSnake": lambda ws, td, tn, el: _eval_python_game("BattleSnake", ws, td, tn, el),
    "RoboCode":    lambda ws, td, tn, el: _eval_python_game("RoboCode", ws, td, tn, el),
    "Halite":      _eval_halite,
    "RobotRumble": _eval_robotrumble,
    "HuskyBench":  _eval_huskybench,
}


def evaluate_learner(game_name, workspace, traces_dir, target_name="target", eval_logger=None):
    evaluator = _EVALUATORS.get(game_name)
    if evaluator is None:
        return {"error": f"No evaluator for {game_name}"}
    return evaluator(workspace, traces_dir, target_name, eval_logger)


# ═══════════════════════════════════════════════════════════════════════════
# Baseline evaluation (zero-shot and best-ELO)
# ═══════════════════════════════════════════════════════════════════════════

# Map game → expected workspace layout for pool strategies.
# Pool dirs are flat (main.py, main.c, robot.js, player.py, MyTank.java)
# but evaluators expect specific subdirectory structures.
_POOL_TO_WORKSPACE = {
    "BattleSnake": None,  # flat — main.py at workspace root (already correct)
    "Halite": "submission",  # workspace/submission/main.c
    "RoboCode": "robots/custom",  # workspace/robots/custom/MyTank.java
    "RobotRumble": None,  # flat — robot.js at workspace root
    "HuskyBench": "client",  # workspace/client/player.py
}


def _setup_best_elo_workspace(
    game_name: str, strategy_dir: Path, workspace: Path,
    tournament_dir: Path | None = None,
):
    """Copy pool strategy files into the workspace layout expected by evaluators.

    For games that need SDK/header files (Halite→hlt.h, HuskyBench→bot.py+type/),
    extracts them from the round-0 archive of *tournament_dir*.
    """
    subdir = _POOL_TO_WORKSPACE.get(game_name)
    if subdir:
        dest = workspace / subdir
        dest.mkdir(parents=True, exist_ok=True)
    else:
        dest = workspace
    for f in strategy_dir.iterdir():
        if f.name == "provenance.json":
            continue
        if f.is_file():
            shutil.copy2(f, dest / f.name)
        elif f.is_dir():
            shutil.copytree(f, dest / f.name)

    # Extract SDK/header files from round-0 archive
    if tournament_dir is None:
        return
    archive = tournament_dir / "rounds" / "round_0.tar.gz"
    if not archive.exists():
        return

    if game_name == "Halite":
        # Need hlt.h in submission/ alongside main.c
        _extract_sdk_files(archive, "0/learner_code/workspace/submission/hlt.h",
                           dest / "hlt.h")
    elif game_name == "HuskyBench":
        # Need bot.py, config.py, type/ directory in client/
        sdk_prefix = "0/learner_code/workspace/client/"
        sdk_files = {"bot.py", "config.py"}
        sdk_dirs = {"type"}
        try:
            with tarfile.open(archive, "r:gz") as tar:
                for member in tar.getmembers():
                    if not member.name.startswith(sdk_prefix):
                        continue
                    rel = member.name[len(sdk_prefix):]
                    if not rel:
                        continue
                    top = rel.split("/")[0]
                    if top not in sdk_files and top not in sdk_dirs:
                        continue
                    target = dest / rel
                    if member.isdir():
                        target.mkdir(parents=True, exist_ok=True)
                    elif member.isfile() and not target.exists():
                        target.parent.mkdir(parents=True, exist_ok=True)
                        f = tar.extractfile(member)
                        if f is not None:
                            target.write_bytes(f.read())
        except (tarfile.TarError, OSError) as e:
            logger.warning(f"Failed to extract HuskyBench SDK: {e}")


def _extract_sdk_files(archive: Path, member_path: str, dest: Path):
    """Extract a single file from a tar.gz archive."""
    try:
        with tarfile.open(archive, "r:gz") as tar:
            member = tar.getmember(member_path)
            f = tar.extractfile(member)
            if f is not None:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(f.read())
    except (KeyError, tarfile.TarError, OSError) as e:
        logger.warning(f"Failed to extract {member_path}: {e}")

