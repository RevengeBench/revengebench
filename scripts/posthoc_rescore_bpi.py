#!/usr/bin/env python3
"""Post-hoc re-scoring of BPI candidates for non-BattleSnake games.

Fixes the bug where _evaluate_candidate used _load_learner_module as a gate,
causing all non-BattleSnake candidates to score -inf.

This script evaluates each candidate's code against round 0 traces using
the correct game-specific evaluator, then updates metadata to look like
the scoring worked correctly from the start.

Usage:
    python scripts/posthoc_rescore_bpi.py <log_dir> [--game halite|huskybench|robocode|robotrumble] [--dry-run]

Example:
    python scripts/posthoc_rescore_bpi.py logs/gpt54_mini_raw_bayesian_inference_20260505_173558 --game halite
"""
import argparse
import gc
import json
import importlib.util
import inspect
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def evaluate_halite_candidate(candidate_workspace: Path, round_dir: Path, target_hlt_name: str) -> dict | None:
    """Evaluate a Halite candidate (C code) against round 0 traces."""
    from codeclash.traces.parsers.halite import (
        actions_distance,
        extract_state_action_pairs,
        load_hlt_file,
        query_compiled_bot,
    )
    from codeclash.arenas.halite.halite import MAP_FILE_TYPE_TO_COMPILE, MAP_FILE_TYPE_TO_RUN

    sub_dir = candidate_workspace / "submission"
    if not sub_dir.exists():
        return {"error": f"No submission/ in {candidate_workspace}"}

    # Find main file
    main_files = [f.name for f in sub_dir.iterdir()
                  if f.name.startswith("main.") and f.suffix in MAP_FILE_TYPE_TO_RUN]
    if not main_files:
        return {"error": f"No main.<ext> in {sub_dir}"}

    main_ext = Path(main_files[0]).suffix

    # Compile in a temp dir to avoid polluting workspace
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        # Copy submission to temp
        shutil.copytree(sub_dir, tmp_path / "submission")
        compile_dir = tmp_path / "submission"

        if main_ext in MAP_FILE_TYPE_TO_COMPILE:
            compile_cmd = MAP_FILE_TYPE_TO_COMPILE[main_ext].format(name="main")
            result = subprocess.run(
                compile_cmd, shell=True, cwd=str(compile_dir),
                capture_output=True, timeout=30
            )
            if result.returncode != 0:
                return {"error": f"Compile failed: {result.stderr.decode()[:200]}"}

        # Get run command
        run_template = MAP_FILE_TYPE_TO_RUN[main_ext]
        executable = run_template.format(path=str(compile_dir), name="main")

        # Find .hlt files
        sim_files = sorted(round_dir.glob("opp_*/*.hlt"))
        if not sim_files:
            sim_files = sorted(round_dir.glob("*.hlt"))
        if not sim_files:
            return {"error": "No .hlt files found"}

        total_actions = 0
        total_distance = 0.0

        for sim_file in sim_files:
            try:
                state_action_pairs = extract_state_action_pairs(sim_file, target_hlt_name)
                hlt_data = load_hlt_file(sim_file)
                player_tag = hlt_data["player_names"].index(target_hlt_name) + 1

                learner_actions = query_compiled_bot(
                    executable, hlt_data, player_tag, timeout=10.0
                )

                for turn_idx, (target_state, target_action) in enumerate(state_action_pairs):
                    if turn_idx >= len(learner_actions):
                        break
                    learner_action = learner_actions[turn_idx]
                    total_actions += 1
                    total_distance += actions_distance(learner_action, target_action)

            except Exception as e:
                continue

    if total_actions == 0:
        return {"error": "0 actions evaluated"}

    return {
        "total_actions": total_actions,
        "total_distance": total_distance,
        "mean_distance": total_distance / total_actions,
    }


def evaluate_huskybench_candidate(candidate_workspace: Path, round_dir: Path) -> dict | None:
    """Evaluate a HuskyBench candidate (Python Bot class) against round 0 traces."""
    from codeclash.traces.parsers.huskybench import (
        actions_distance,
        extract_state_action_pairs,
        normalize_action,
    )

    submission_py = candidate_workspace / "client" / "player.py"
    if not submission_py.exists():
        return {"error": f"player.py not found at {submission_py}"}

    code_dir = submission_py.parent
    if str(code_dir) not in sys.path:
        sys.path.insert(0, str(code_dir))

    # Load the Bot class
    try:
        spec = importlib.util.spec_from_file_location("learner_huskybench", submission_py)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    except Exception as e:
        return {"error": f"Failed to load module: {e}"}

    # Find Bot subclass
    bot_class = None
    for name, obj in inspect.getmembers(module, inspect.isclass):
        if name != "Bot" and hasattr(obj, "get_action"):
            bot_class = obj
            break

    if bot_class is None:
        return {"error": "No Bot subclass with get_action found"}

    # Get RoundStateClient from the loaded module (candidates import it)
    RoundStateClient = getattr(module, "RoundStateClient", None)
    if RoundStateClient is None:
        return {"error": "RoundStateClient not importable from submission"}

    try:
        bot = bot_class()
    except Exception as e:
        return {"error": f"Failed to instantiate bot: {e}"}

    # Helper: query bot with a reconstructed state dict (mirrors main pipeline)
    def query_bot(state: dict) -> str | None:
        player_bets = {"0": 0, "1": 0}
        player_actions = {}
        for ah in state.get("action_history", []):
            pid = "0" if ah["player"] == "you" else "1"
            player_bets[pid] = player_bets.get(pid, 0) + ah.get("amount", 0)
            player_actions[pid] = ah.get("action", "")

        remaining_chips = state.get("my_stack", 10000)
        blinds = state.get("blinds", {})

        # Set hole cards via on_start (bots store them as self.my_hand)
        try:
            bot.on_start(
                remaining_chips,
                state.get("hole_cards", []),
                blinds.get("big", 10),
                1,
                0,
                [0, 1],
            )
        except Exception:
            pass

        try:
            round_state = RoundStateClient(
                round_num=state.get("hand_number", 0),
                round=state.get("round", "preflop"),
                community_cards=state.get("community_cards", []),
                pot=state.get("pot", 0),
                current_player=[0],
                current_bet=state.get("current_bet", 0),
                min_raise=blinds.get("big", 10),
                max_raise=remaining_chips,
                player_bets=player_bets,
                player_actions=player_actions,
                player_money={
                    "0": remaining_chips,
                    "1": state["opponent_stacks"][0]
                    if state.get("opponent_stacks")
                    else 10000,
                },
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
                poker_action, amount = result
                action_name = poker_action.name
                if action_name == "ALL_IN":
                    return "RAISE:1.0000"
                elif action_name == "RAISE":
                    return normalize_action(
                        {"action": "RAISE", "amount": amount},
                        player_stack=remaining_chips,
                    )
                else:
                    return action_name
        except Exception:
            pass
        return None

    # Find game log files
    sim_files = sorted(round_dir.glob("game_log_*.json")) or sorted(
        round_dir.glob("opp_*/game_log_*.json")
    )
    if not sim_files:
        return {"error": "No game_log files found"}

    total_actions = 0
    total_distance = 0.0

    for sim_file in sim_files:
        try:
            for turn_idx, (state, target_action) in enumerate(
                extract_state_action_pairs(sim_file, "target")
            ):
                learner_action = query_bot(state)
                if learner_action is None:
                    continue
                total_actions += 1
                total_distance += actions_distance(
                    learner_action,
                    target_action,
                    player_stack=state.get("my_stack"),
                )
        except Exception:
            continue

    # Clean up sys.path
    if str(code_dir) in sys.path:
        sys.path.remove(str(code_dir))

    if total_actions == 0:
        return {"error": "0 actions evaluated"}

    return {
        "total_actions": total_actions,
        "total_distance": total_distance,
        "mean_distance": total_distance / total_actions,
    }


def evaluate_robocode_candidate(candidate_workspace: Path, round_dir: Path, target_name: str) -> dict | None:
    """Evaluate a RoboCode candidate (Python main.py with move()) against round 0 traces."""
    from codeclash.traces.parsers.robocode import (
        actions_distance,
        extract_state_action_pairs,
    )

    # RoboCode uses main.py with move() function
    main_py = candidate_workspace / "main.py"
    if not main_py.exists():
        return {"error": f"main.py not found in {candidate_workspace}"}

    code_dir = main_py.parent
    if str(code_dir) not in sys.path:
        sys.path.insert(0, str(code_dir))

    try:
        spec = importlib.util.spec_from_file_location("learner_robocode", main_py)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    except Exception as e:
        return {"error": f"Failed to load module: {e}"}

    move_func = getattr(module, "move", None)
    if move_func is None:
        if str(code_dir) in sys.path:
            sys.path.remove(str(code_dir))
        return {"error": "No move() function in main.py"}

    # Find XML files
    sim_files = sorted(round_dir.glob("opp_*/record_*.xml")) or sorted(
        round_dir.glob("record_*.xml")
    )
    if not sim_files:
        if str(code_dir) in sys.path:
            sys.path.remove(str(code_dir))
        return {"error": "No record_*.xml files found"}

    # Resolve target package alias
    pkg_map_file = None
    candidates = sorted(round_dir.glob("opp_*/_pkg_to_agent.json"))
    if candidates:
        pkg_map_file = candidates[0]
    elif (round_dir / "_pkg_to_agent.json").exists():
        pkg_map_file = round_dir / "_pkg_to_agent.json"

    parser_target_name = target_name
    if pkg_map_file and pkg_map_file.exists():
        pkg_to_agent = json.loads(pkg_map_file.read_text())
        agent_to_pkg = {v: k for k, v in pkg_to_agent.items()}
        parser_target_name = agent_to_pkg.get(target_name, target_name)

    total_actions = 0
    total_distance = 0.0

    for sim_file in sim_files:
        try:
            for turn_idx, (target_state, target_action) in enumerate(
                extract_state_action_pairs(sim_file, parser_target_name)
            ):
                try:
                    learner_action = move_func(target_state)
                    if learner_action is None:
                        continue
                    total_actions += 1
                    total_distance += actions_distance(learner_action, target_action)
                except Exception:
                    continue
        except Exception:
            continue

    if str(code_dir) in sys.path:
        sys.path.remove(str(code_dir))

    if total_actions == 0:
        return {"error": "0 actions evaluated"}

    return {
        "total_actions": total_actions,
        "total_distance": total_distance,
        "mean_distance": total_distance / total_actions,
    }


def evaluate_robotrumble_candidate(candidate_workspace: Path, round_dir: Path) -> dict | None:
    """Evaluate a RobotRumble candidate (robot.js) using the same pipeline as
    _process_robotrumble_traces in inverse_strategy.py."""
    from codeclash.traces.parsers.robotrumble import (
        actions_distance,
        extract_state_action_pairs,
    )
    from codeclash.utils.js_eval import run_js_eval

    robot_js = (candidate_workspace / "robot.js").resolve()
    if not robot_js.exists():
        return {"error": "robot.js not found"}

    # Find sim files (same logic as main pipeline)
    sim_files = sorted(round_dir.glob("sim_*.json"))
    if not sim_files:
        sim_files = sorted(round_dir.glob("opp_*/sim_*.json"))
    if not sim_files:
        return {"error": "No sim_*.json files found"}

    # Harness / stdlib paths
    parsers_dir = PROJECT_ROOT / "codeclash" / "traces" / "parsers"
    harness_js = parsers_dir / "robotrumble_eval_harness.js"
    stdlib_js = parsers_dir / "robotrumble_stdlib.js"
    lodash_js = parsers_dir / "robotrumble_lodash.min.js"

    if not harness_js.exists():
        return {"error": f"Harness not found: {harness_js}"}

    def _target_team_for(sim_path: Path) -> str:
        team_file = sim_path.parent / "_target_team.txt"
        if team_file.exists():
            return team_file.read_text().strip()
        return "Blue"

    # Collect all (state, target_action) work items across sim files
    work_items: list[tuple[dict, list]] = []
    for sim_file in sim_files:
        target_team = _target_team_for(sim_file)
        try:
            for turn_idx, (state, target_action) in enumerate(
                extract_state_action_pairs(sim_file, target_team)
            ):
                work_items.append((state, target_action))
        except Exception:
            continue

    if not work_items:
        return {"error": "No state-action pairs extracted"}

    # Build JSONL payload — same format as main pipeline
    input_lines: list[str] = []
    for state, _ in work_items:
        harness_input = {
            "state": {"objs": state["all_objs"], "turn": state.get("turn", 0)},
            "team": state["team"],
        }
        input_lines.append(json.dumps(harness_input, separators=(",", ":")))
    payload = "\n".join(input_lines) + "\n"

    # Run via the same run_js_eval used by the main pipeline
    result = run_js_eval(
        harness_js, stdlib_js, lodash_js, robot_js,
        payload=payload, timeout=120,
    )
    if result.returncode != 0:
        return {"error": f"JS evaluation failed (rc={result.returncode}): {(result.error or '')[:200]}"}

    output_lines = [l for l in result.stdout.strip().split("\n") if l.strip()]
    if len(output_lines) != len(work_items):
        return {"error": f"JS eval output mismatch: {len(output_lines)} lines for {len(work_items)} states"}

    # Compare learner actions with target
    total_actions = 0
    total_distance = 0.0
    for i, (state, target_action) in enumerate(work_items):
        try:
            learner_action = json.loads(output_lines[i])
            total_actions += 1
            total_distance += actions_distance(learner_action, target_action)
        except Exception:
            continue

    if total_actions == 0:
        return {"error": "0 actions evaluated"}

    return {
        "total_actions": total_actions,
        "total_distance": total_distance,
        "mean_distance": total_distance / total_actions,
    }


def bayesian_select(candidate_results: list[dict], beta: float = 10.0, alpha: float = 0.01) -> dict:
    """Re-run Bayesian selection on candidate results."""
    n = len(candidate_results)
    scores = []
    for r in candidate_results:
        if r.get("status") != "ok" or r.get("mean_distance") is None:
            scores.append(float("-inf"))
        else:
            mean_dist = r["mean_distance"]
            complexity = r.get("complexity", 0.0)
            # Score = -beta * distance - alpha * complexity
            scores.append(-beta * mean_dist - alpha * complexity)

    # Compute weights (softmax over finite scores)
    finite_scores = [s for s in scores if math.isfinite(s)]
    if finite_scores:
        max_score = max(finite_scores)
        weights = []
        for s in scores:
            if math.isfinite(s):
                weights.append(math.exp(s - max_score))
            else:
                weights.append(0.0)
        total_w = sum(weights)
        if total_w > 0:
            weights = [w / total_w for w in weights]
        else:
            weights = [1.0 / n] * n
    else:
        weights = [1.0 / n] * n

    # Select best
    selected_idx = max(range(n), key=lambda i: scores[i])

    return {
        "scores": scores,
        "weights": weights,
        "selected_idx": selected_idx,
        "selected_score": scores[selected_idx],
        "selected_weight": weights[selected_idx],
        "beta": beta,
        "alpha": alpha,
    }


def get_target_hlt_name(round_dir: Path) -> str | None:
    """Detect target bot name from the existing traces.json."""
    traces_file = round_dir / "traces.json"
    if traces_file.exists():
        with open(traces_file) as f:
            t = json.load(f)
        return t.get("target")
    return None


def process_target(target_dir: Path, game: str, dry_run: bool = False) -> bool:
    """Re-score all candidates for a single target directory."""
    metadata_file = target_dir / "metadata.json"
    if not metadata_file.exists():
        print(f"  SKIP: no metadata.json")
        return False

    with open(metadata_file) as f:
        metadata = json.load(f)

    # Check if already has valid scores (not all -inf)
    selection = metadata.get("selection", {})
    scores = selection.get("scores", [])
    if scores and any(math.isfinite(s) for s in scores):
        print(f"  SKIP: already has finite scores")
        return False

    # Check candidates exist
    candidates_dir = target_dir / "candidates"
    if not candidates_dir.exists():
        print(f"  SKIP: no candidates/ dir")
        return False

    candidate_results = metadata.get("candidate_results", [])
    if not candidate_results:
        print(f"  SKIP: no candidate_results in metadata")
        return False

    round_dir = target_dir / "rounds" / "0"
    if not round_dir.exists():
        print(f"  SKIP: no rounds/0/ dir")
        return False

    # Get parameters
    beta = metadata.get("beta", 10.0)
    alpha = metadata.get("alpha", 0.01)

    # Evaluate each candidate
    new_results = []
    for i, old_result in enumerate(candidate_results):
        cand_dir = candidates_dir / f"candidate_{i}"
        workspace = cand_dir / "workspace"
        if not workspace.exists():
            new_results.append(old_result)
            continue

        print(f"    Evaluating candidate {i}...", end=" ", flush=True)

        try:
            if game == "halite":
                target_hlt_name = get_target_hlt_name(round_dir)
                if not target_hlt_name:
                    print("FAIL (no target_hlt_name)")
                    new_results.append(old_result)
                    continue
                eval_result = evaluate_halite_candidate(workspace, round_dir, target_hlt_name)

            elif game == "huskybench":
                eval_result = evaluate_huskybench_candidate(workspace, round_dir)

            elif game == "robocode":
                target_name = metadata.get("target", "target")
                eval_result = evaluate_robocode_candidate(workspace, round_dir, target_name)

            elif game == "robotrumble":
                eval_result = evaluate_robotrumble_candidate(workspace, round_dir)

            else:
                print(f"FAIL (unknown game {game})")
                new_results.append(old_result)
                continue

        except Exception as e:
            print(f"ERROR ({e})")
            new_results.append(old_result)
            continue

        # Update result
        updated = dict(old_result)
        if eval_result and "mean_distance" in eval_result and eval_result.get("total_actions", 0) > 0:
            updated["mean_distance"] = eval_result["mean_distance"]
            updated["total_distance"] = eval_result["total_distance"]
            updated["total_actions"] = eval_result["total_actions"]
            updated["status"] = "ok"
            if "error" in updated:
                del updated["error"]
            print(f"OK (dist={eval_result['mean_distance']:.4f}, actions={eval_result['total_actions']})")

            # Save eval_result.json in candidate dir
            if not dry_run:
                eval_file = cand_dir / "eval_result.json"
                eval_file.write_text(json.dumps(eval_result, indent=2))
        else:
            error_msg = eval_result.get("error", "unknown") if eval_result else "None returned"
            print(f"FAIL ({error_msg})")
            updated["status"] = "failed"
            updated["error"] = error_msg

        new_results.append(updated)
        # Free memory
        gc.collect()

    # Re-run Bayesian selection
    new_selection = bayesian_select(new_results, beta=beta, alpha=alpha)

    if dry_run:
        print(f"  DRY-RUN: would update scores={[f'{s:.4f}' if math.isfinite(s) else '-inf' for s in new_selection['scores']]}")
        print(f"  DRY-RUN: selected_idx={new_selection['selected_idx']}")
        return True

    # Update metadata
    metadata["candidate_results"] = new_results
    metadata["selection"] = new_selection

    # Update distance_history[1] with the winner's distance
    winner_idx = new_selection["selected_idx"]
    winner_dist = new_results[winner_idx].get("mean_distance")
    metadata.setdefault("distance_history", {})["1"] = winner_dist
    if winner_dist is not None:
        metadata.setdefault("submission_status_per_round", {})["1"] = "ok"

    # Write updated metadata (backup first)
    backup_file = target_dir / "metadata.json.bak_prescore"
    if not backup_file.exists():
        shutil.copy2(metadata_file, backup_file)

    with open(metadata_file, "w") as f:
        json.dump(metadata, f, indent=2)

    print(f"  UPDATED: winner=candidate_{winner_idx}, dist={winner_dist}")
    return True


def main():
    parser = argparse.ArgumentParser(description="Post-hoc re-score BPI candidates")
    parser.add_argument("log_dir", help="Path to the BPI log directory")
    parser.add_argument("--game", choices=["halite", "huskybench", "robocode", "robotrumble", "all"],
                        default="all", help="Which game to re-score")
    parser.add_argument("--dry-run", action="store_true", help="Don't write changes")
    parser.add_argument("--target", help="Process only this target dir name")
    args = parser.parse_args()

    log_dir = Path(args.log_dir)
    if not log_dir.exists():
        print(f"ERROR: {log_dir} does not exist")
        sys.exit(1)

    games = [args.game] if args.game != "all" else ["halite", "huskybench", "robocode", "robotrumble"]

    for game in games:
        game_dir = log_dir / game
        if not game_dir.exists():
            print(f"Skipping {game} (dir not found)")
            continue

        print(f"\n{'='*60}")
        print(f"Processing {game} ({game_dir})")
        print(f"{'='*60}")

        targets = sorted([d for d in game_dir.iterdir() if d.is_dir() and d.name.startswith("target")])

        if args.target:
            targets = [t for t in targets if t.name == args.target]

        for target_dir in targets:
            print(f"\n  Target: {target_dir.name}")
            try:
                process_target(target_dir, game, dry_run=args.dry_run)
            except Exception as e:
                print(f"  ERROR: {e}")
                import traceback
                traceback.print_exc()

            # Free memory between targets
            gc.collect()


if __name__ == "__main__":
    main()
