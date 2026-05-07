"""Compute average number of actions per player per game from arena logs.

Each arena logs games differently; this script knows the shape of each.
For every arena with available logs, returns the mean actions per player
per game across all sampled games.
"""

from __future__ import annotations

import argparse
import json
import re
import tarfile
from pathlib import Path


def battlesnake_actions(tar_path: Path) -> list[tuple[int, int]]:
    """Return list of (actions, num_players) per sim in a round archive.

    Battlesnake sim_*.jsonl: first line is game config, last line is winner,
    middle lines are per-turn board snapshots. Each turn, every alive snake
    takes one action. So total actions per sim = sum over turns of (alive count).
    """
    out = []
    with tarfile.open(tar_path, "r:gz") as tf:
        for m in tf.getmembers():
            if not re.search(r"sim_\d+\.jsonl$", m.name):
                continue
            f = tf.extractfile(m)
            if f is None:
                continue
            lines = f.read().decode("utf-8", errors="ignore").splitlines()
            if len(lines) < 3:
                continue
            total_actions = 0
            seen_players: set[str] = set()
            for line in lines[1:-1]:
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                snakes = rec.get("board", {}).get("snakes") or []
                total_actions += len(snakes)
                for s in snakes:
                    if s.get("name"):
                        seen_players.add(s["name"])
            if seen_players and total_actions:
                out.append((total_actions, max(len(seen_players), 2)))
    return out


def huskybench_actions(tar_path: Path) -> list[tuple[int, int]]:
    """Huskybench poker: each game_log_*.json is one hand; count actions
    across all betting rounds, with 2 players per hand."""
    out = []
    with tarfile.open(tar_path, "r:gz") as tf:
        for m in tf.getmembers():
            if "game_log_" not in m.name or not m.name.endswith(".json"):
                continue
            f = tf.extractfile(m)
            if f is None:
                continue
            raw = f.read()
            try:
                data = json.loads(raw.decode("utf-8", errors="ignore"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
            if not isinstance(data, dict):
                continue
            rounds = data.get("rounds", {})
            if not rounds:
                continue
            actions = 0
            for r in rounds.values():
                seq = r.get("action_sequence") or r.get("actions") or []
                actions += len(seq)
            num_players = len(data.get("playerNames") or {}) or 2
            if actions:
                out.append((actions, num_players))
    return out


def halite_actions(tar_path: Path) -> list[tuple[int, int]]:
    """Halite sim_*.log text: count 'Turn N' lines and parse the two
    'last alive on frame #N' lines at the end. Actions per player =
    last-alive-frame (each frame the player issues commands)."""
    out = []
    with tarfile.open(tar_path, "r:gz") as tf:
        for m in tf.getmembers():
            if not re.search(r"sim_\d+\.log$", m.name):
                continue
            f = tf.extractfile(m)
            if f is None:
                continue
            txt = f.read().decode("utf-8", errors="ignore")
            # per-player frames alive
            frames = [int(x) for x in re.findall(
                r"was last alive on frame #(\d+)", txt)]
            if len(frames) < 2:
                continue
            total_actions = sum(frames)
            out.append((total_actions, len(frames)))
    return out


def robocode_actions(tar_path: Path) -> list[tuple[int, int]]:
    """RoboCode record_*.xml: each <turn> element contains <robot> entries
    for the tanks active that turn. A tank that has died is not listed, so
    total <robot id=...> count across all turns = total player-actions."""
    out = []
    with tarfile.open(tar_path, "r:gz") as tf:
        for m in tf.getmembers():
            if not re.search(r"record_\d+\.xml$", m.name):
                continue
            f = tf.extractfile(m)
            if f is None:
                continue
            txt = f.read().decode("utf-8", errors="ignore")
            robot_actions = len(re.findall(r"<robot\s+id=", txt))
            rc_info = re.search(r'robotCount="(\d+)"', txt)
            n_robots = int(rc_info.group(1)) if rc_info else 2
            if robot_actions == 0:
                continue
            out.append((robot_actions, n_robots))
    return out


def robotrumble_actions(tar_path: Path) -> list[tuple[int, int]]:
    """RobotRumble sim_*.json: full game record. Each 'turn' array element
    contains actions for both robots."""
    out = []
    with tarfile.open(tar_path, "r:gz") as tf:
        for m in tf.getmembers():
            if not re.search(r"sim_\d+\.json$", m.name):
                continue
            f = tf.extractfile(m)
            if f is None:
                continue
            raw = f.read()
            if not raw.strip():
                continue
            try:
                data = json.loads(raw.decode("utf-8", errors="ignore"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
            if not isinstance(data, dict):
                continue
            turns = data.get("turns") or data.get("history") or []
            if not turns:
                continue
            # Each turn, each robot issues commands. Rough proxy: count
            # command events.
            total = 0
            players = set()
            for t in turns:
                acts = t.get("actions") or t.get("robot_actions") or []
                total += len(acts)
                for a in acts:
                    pid = a.get("team") or a.get("player")
                    if pid is not None:
                        players.add(pid)
            if total:
                out.append((total, max(len(players), 2)))
    return out


EXTRACTORS = {
    "huskybench": ("logs/elo/HuskyBench/matches", huskybench_actions),
    "battlesnake": ("logs/elo_action_probe/BattleSnake/matches", battlesnake_actions),
    "halite": ("logs/elo_action_probe/Halite/matches", halite_actions),
    "robocode": ("logs/elo_action_probe/RoboCode/matches", robocode_actions),
    "robotrumble": ("logs/elo_action_probe/RobotRumble/matches", robotrumble_actions),
}


def analyze(game: str, matches_root: Path, extractor) -> dict:
    tarballs = sorted(matches_root.glob("*/*/rounds/round_0.tar.gz"))
    # Limit sampling for quick turnaround on HuskyBench (300 matches × 100 hands).
    if game == "huskybench":
        import random as _r
        _r.seed(0)
        tarballs = _r.sample(tarballs, min(15, len(tarballs)))

    games = 0
    total_actions = 0
    total_player_slots = 0
    for tgz in tarballs:
        for actions, nplayers in extractor(tgz):
            games += 1
            total_actions += actions
            total_player_slots += nplayers

    if games == 0:
        return {"game": game, "n_games": 0, "actions_per_player": None, "note": "no usable logs"}
    return {
        "game": game,
        "n_games": games,
        "n_matches_scanned": len(tarballs),
        "actions_per_player": total_actions / total_player_slots,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", default="all")
    args = ap.parse_args()

    rows = []
    games = list(EXTRACTORS) if args.game == "all" else [args.game]
    for g in games:
        relpath, fn = EXTRACTORS[g]
        root = Path(relpath)
        if not root.exists():
            rows.append({"game": g, "n_games": 0, "actions_per_player": None,
                         "note": f"no logs at {relpath}"})
            continue
        rows.append(analyze(g, root, fn))

    header = f"{'Game':<14} {'Games':>6}  {'Actions/player/game':>22}  {'Note':<30}"
    print(header)
    print("-" * len(header))
    for r in rows:
        ap_str = f"{r['actions_per_player']:.2f}" if r['actions_per_player'] is not None else "—"
        note = r.get("note", "")
        print(f"{r['game']:<14} {r['n_games']:>6}  {ap_str:>22}  {note:<30}")


if __name__ == "__main__":
    main()
