# plotting/forward_pvp/data_loader.py
"""Shared data loading for forward PvP tournament logs.

Parses tournament.log files across multiple seeds and returns
seed-averaged win rates per (model, game, target, condition, round).
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

from plotting import paper_style

# Directory where extract.py writes forward_pvp.json. Module-level so tests
# can monkey-patch it without touching the real on-disk results directory.
RESULTS_DIR = Path(__file__).resolve().parent / "results"

# ── Registry ─────────────────────────────────────────────────────────────────

GAMES = ["battlesnake", "halite", "robocode", "robotrumble"]
CONDITIONS = ["blind", "recovered", "oracle"]
ROUNDS = list(range(0, 6))

# Each model maps to a dict of game -> list of (game_log_dir, seed_subdir).
# Models with 2 seeds have two entries per game; single-seed models have one.
MODELS: dict[str, dict[str, list[tuple[str, str]]]] = {
    "gpt-5": {
        "battlesnake": [
            ("logs_keep/forward/gpt5_forward_pvp_v2_20260423/battlesnake_forward_pvp_20260423_203949", "seed0"),
            ("logs_keep/forward/gpt5_forward_pvp_seed123_20260427/battlesnake_forward_pvp_20260427_seed123", "seed123"),
            ("logs_keep/forward/gpt5_forward_pvp_seed456_20260430/battlesnake_forward_pvp_20260430_seed456", "seed456"),
        ],
        "halite": [
            ("logs_keep/forward/gpt5_forward_pvp_v2_20260423/halite_forward_pvp_20260423_203949", "seed0"),
            ("logs_keep/forward/gpt5_forward_pvp_seed123_20260427/halite_forward_pvp_20260427_seed123", "seed123"),
            ("logs_keep/forward/gpt5_forward_pvp_seed456_20260430/halite_forward_pvp_20260430_seed456", "seed456"),
        ],
        "robocode": [
            ("logs_keep/forward/gpt5_forward_pvp_v2_20260423/robocode_forward_pvp_20260424_094200", "seed0"),
            ("logs_keep/forward/gpt5_forward_pvp_seed123_20260427/robocode_forward_pvp_20260427_seed123", "seed123"),
            ("logs_keep/forward/gpt5_forward_pvp_seed456_20260430/robocode_forward_pvp_20260430_seed456", "seed456"),
        ],
        "robotrumble": [
            ("logs_keep/forward/gpt5_forward_pvp_v2_20260423/robotrumble_forward_pvp_20260423_203949", "seed0"),
            ("logs_keep/forward/gpt5_forward_pvp_seed123_20260427/robotrumble_forward_pvp_20260427_seed123", "seed123"),
            ("logs_keep/forward/gpt5_forward_pvp_seed456_20260430/robotrumble_forward_pvp_20260430_seed456", "seed456"),
        ],
    },
    "gpt-5-mini": {
        "battlesnake": [
            ("logs_keep/forward/gpt5_mini_forward_pvp_v2_20260424/battlesnake_gpt_5_mini_forward_pvp_20260424_173051", "seed0"),
            ("logs_keep/forward/gpt5_mini_forward_pvp_seed123_20260427/battlesnake_gpt_5_mini_forward_pvp_20260427_seed123", "seed123"),
            ("logs_keep/forward/gpt5_mini_forward_pvp_seed456_20260430/battlesnake_gpt_5_mini_forward_pvp_20260430_seed456", "seed456"),
        ],
        "halite": [
            ("logs_keep/forward/gpt5_mini_forward_pvp_v2_20260424/halite_gpt_5_mini_forward_pvp_20260424_173051", "seed0"),
            ("logs_keep/forward/gpt5_mini_forward_pvp_seed123_20260427/halite_gpt_5_mini_forward_pvp_20260427_seed123", "seed123"),
            ("logs_keep/forward/gpt5_mini_forward_pvp_seed456_20260430/halite_gpt_5_mini_forward_pvp_20260430_seed456", "seed456"),
        ],
        "robocode": [
            ("logs_keep/forward/gpt5_mini_forward_pvp_v2_20260424/robocode_gpt_5_mini_forward_pvp_20260424_173051", "seed0"),
            ("logs_keep/forward/gpt5_mini_forward_pvp_seed123_20260427/robocode_gpt_5_mini_forward_pvp_20260427_seed123", "seed123"),
            ("logs_keep/forward/gpt5_mini_forward_pvp_seed456_20260430/robocode_gpt_5_mini_forward_pvp_20260430_seed456", "seed456"),
        ],
        "robotrumble": [
            ("logs_keep/forward/gpt5_mini_forward_pvp_v2_20260424/robotrumble_gpt_5_mini_forward_pvp_20260424_173051", "seed0"),
            ("logs_keep/forward/gpt5_mini_forward_pvp_seed123_20260427/robotrumble_gpt_5_mini_forward_pvp_20260427_seed123", "seed123"),
            ("logs_keep/forward/gpt5_mini_forward_pvp_seed456_20260430/robotrumble_gpt_5_mini_forward_pvp_20260430_seed456", "seed456"),
        ],
    },
    "gpt-oss-120b": {
        "battlesnake": [
            ("logs_keep/forward/gpt_oss_120b_forward_pvp_v2_20260424/battlesnake_gpt_oss_120b_forward_pvp_20260424_140317", "seed0"),
            ("logs_keep/forward/gpt_oss_120b_forward_pvp_seed123_20260427/battlesnake_gpt_oss_120b_forward_pvp_20260427_seed123", "seed123"),
            ("logs_keep/forward/gpt_oss_120b_forward_pvp_seed456_20260430/battlesnake_gpt_oss_120b_forward_pvp_20260430_seed456", "seed456"),
        ],
        "halite": [
            ("logs_keep/forward/gpt_oss_120b_forward_pvp_v2_20260424/halite_gpt_oss_120b_forward_pvp_20260424_140317", "seed0"),
            ("logs_keep/forward/gpt_oss_120b_forward_pvp_seed123_20260427/halite_gpt_oss_120b_forward_pvp_20260427_seed123", "seed123"),
            ("logs_keep/forward/gpt_oss_120b_forward_pvp_seed456_20260430/halite_gpt_oss_120b_forward_pvp_20260430_seed456", "seed456"),
        ],
        "robocode": [
            ("logs_keep/forward/gpt_oss_120b_forward_pvp_v2_20260424/robocode_gpt_oss_120b_forward_pvp_20260424_140317", "seed0"),
            ("logs_keep/forward/gpt_oss_120b_forward_pvp_seed123_20260427/robocode_gpt_oss_120b_forward_pvp_20260427_seed123", "seed123"),
            ("logs_keep/forward/gpt_oss_120b_forward_pvp_seed456_20260430/robocode_gpt_oss_120b_forward_pvp_20260430_seed456", "seed456"),
        ],
        "robotrumble": [
            ("logs_keep/forward/gpt_oss_120b_forward_pvp_v2_20260424/robotrumble_gpt_oss_120b_forward_pvp_20260424_140317", "seed0"),
            ("logs_keep/forward/gpt_oss_120b_forward_pvp_seed123_20260427/robotrumble_gpt_oss_120b_forward_pvp_20260427_seed123", "seed123"),
            ("logs_keep/forward/gpt_oss_120b_forward_pvp_seed456_20260430/robotrumble_gpt_oss_120b_forward_pvp_20260430_seed456", "seed456"),
        ],
    },
    "deepseek-v3.2": {
        "battlesnake": [
            ("logs_keep/forward/deepseek_v3.2_forward_pvp_v2_20260425/battlesnake_deepseek_v3.2_forward_pvp_20260425_000804", "seed0"),
            ("logs_keep/forward/deepseek_v3.2_forward_pvp_seed123_20260501/battlesnake_deepseek_v3.2_seed123_forward_pvp_20260501_dsv3_seeds", "seed123"),
        ],
        "halite": [
            ("logs_keep/forward/deepseek_v3.2_forward_pvp_v2_20260425/halite_deepseek_v3.2_forward_pvp_20260425_000804", "seed0"),
            ("logs_keep/forward/deepseek_v3.2_forward_pvp_seed123_20260501/halite_deepseek_v3.2_seed123_forward_pvp_20260501_dsv3_seeds", "seed123"),
        ],
        "robocode": [
            ("logs_keep/forward/deepseek_v3.2_forward_pvp_v2_20260425/robocode_deepseek_v3.2_forward_pvp_20260425_000804", "seed0"),
            ("logs_keep/forward/deepseek_v3.2_forward_pvp_seed123_20260501/robocode_deepseek_v3.2_seed123_forward_pvp_20260501_dsv3_seeds", "seed123"),
        ],
        "robotrumble": [
            ("logs_keep/forward/deepseek_v3.2_forward_pvp_v2_20260425/robotrumble_deepseek_v3.2_forward_pvp_20260425_000804", "seed0"),
            ("logs_keep/forward/deepseek_v3.2_forward_pvp_seed123_20260501/robotrumble_deepseek_v3.2_seed123_forward_pvp_20260501_dsv3_seeds", "seed123"),
        ],
    },
    "grok-4.1-fast": {
        "battlesnake": [
            ("logs_keep/forward/grok_4.1_fast_forward_pvp_20260426/battlesnake_grok_4.1_fast_forward_pvp_20260426_091639", "seed0"),
            ("logs_keep/forward/grok_4.1_fast_forward_pvp_seed123_20260427/battlesnake_grok_4.1_fast_forward_pvp_20260427_seed123", "seed123"),
            ("logs_keep/forward/grok_4.1_fast_forward_pvp_seed456_20260430/battlesnake_grok_4.1_fast_forward_pvp_20260430_seed456", "seed456"),
        ],
        "halite": [
            ("logs_keep/forward/grok_4.1_fast_forward_pvp_20260426/halite_grok_4.1_fast_forward_pvp_20260426_091639", "seed0"),
            ("logs_keep/forward/grok_4.1_fast_forward_pvp_seed123_20260427/halite_grok_4.1_fast_forward_pvp_20260427_seed123", "seed123"),
            ("logs_keep/forward/grok_4.1_fast_forward_pvp_seed456_20260430/halite_grok_4.1_fast_forward_pvp_20260430_seed456", "seed456"),
        ],
        "robocode": [
            ("logs_keep/forward/grok_4.1_fast_forward_pvp_20260426/robocode_grok_4.1_fast_forward_pvp_20260426_091639", "seed0"),
            ("logs_keep/forward/grok_4.1_fast_forward_pvp_seed123_20260427/robocode_grok_4.1_fast_forward_pvp_20260427_seed123", "seed123"),
            ("logs_keep/forward/grok_4.1_fast_forward_pvp_seed456_20260430/robocode_grok_4.1_fast_forward_pvp_20260430_seed456", "seed456"),
        ],
        "robotrumble": [
            ("logs_keep/forward/grok_4.1_fast_forward_pvp_20260426/robotrumble_grok_4.1_fast_forward_pvp_20260426_091639", "seed0"),
            ("logs_keep/forward/grok_4.1_fast_forward_pvp_seed123_20260427/robotrumble_grok_4.1_fast_forward_pvp_20260427_seed123", "seed123"),
            ("logs_keep/forward/grok_4.1_fast_forward_pvp_seed456_20260430/robotrumble_grok_4.1_fast_forward_pvp_20260430_seed456", "seed456"),
        ],
    },
}

# ── Display names & visual identity (derived from paper_style) ───────────────

MODEL_DISPLAY: dict[str, str] = {
    k: paper_style.MODEL_DISPLAY_NAMES[k]
    for k in ["gpt-5", "gpt-5-mini", "gpt-oss-120b", "deepseek-v3.2", "grok-4.1-fast"]
}

MODEL_COLORS: dict[str, str] = {
    k: paper_style.model_color(v) for k, v in MODEL_DISPLAY.items()
}

MODEL_MARKERS: dict[str, str] = {
    "gpt-5": "o",
    "gpt-5-mini": "D",
    "gpt-oss-120b": "s",
    "deepseek-v3.2": "^",
    "grok-4.1-fast": "P",
}

COND_COLORS: dict[str, str] = paper_style.COND_COLORS
COND_MARKERS: dict[str, str] = paper_style.COND_MARKERS

GAME_LABELS: dict[str, str] = {
    "battlesnake": "BattleSnake",
    "halite": "Halite",
    "robocode": "Robocode",
    "robotrumble": "RobotRumble",
}

# Map model key -> figure output directory stem
MODEL_FIG_STEM: dict[str, str] = {
    "gpt-5": "opponent_intel_pvp_gpt5",
    "gpt-5-mini": "opponent_intel_pvp_gpt5_mini",
    "gpt-oss-120b": "opponent_intel_pvp_gpt_oss_120b",
    "deepseek-v3.2": "opponent_intel_pvp_deepseek_v3.2",
    "grok-4.1-fast": "opponent_intel_pvp_grok_4.1_fast",
}

# Per-target OOD distances (used for heatmap ordering)
OOD_DISTANCES: dict[str, dict[str, float]] = {
    "battlesnake": {
        "263cb1cf": 0.0154, "e2e06157": 0.0167, "4349a491": 0.0423,
        "e2d9c3c4": 0.0763, "f80300d9": 0.0854,
    },
    "halite": {
        "f2ce731a": 0.0509, "7b3c5fdd": 0.1021, "f7034e6c": 0.2282,
        "c98b51a2": 0.2914, "efaca3c5": 0.3013,
    },
    "robocode": {
        "9ebdba6c": 0.0405, "fa313f0d": 0.0456, "52a747f9": 0.0477,
        "8436c8d7": 0.0575, "4df24b0b": 0.0583,
    },
    "robotrumble": {
        "d06de577": 0.0122, "8bcfd6d2": 0.0221, "a2cbf9ec": 0.0277,
        "366e38fc": 0.0341, "ef774852": 0.0498,
    },
}

# ── Log parsing ──────────────────────────────────────────────────────────────


def parse_scores(log_path: Path) -> dict[int, tuple[float, float]]:
    """Return {round_num: (challenger_score, target_score)}."""
    results = {}
    if not log_path.exists():
        return results
    text = log_path.read_text()
    for block in re.split(r"(?=\[PvpTournament\] INFO In round)", text):
        rm = re.search(r"In round (\d+), the winner is (\w+)", block)
        if not rm:
            continue
        rnd = int(rm.group(1))
        cs = ts = None
        for sm in re.finditer(r"- (challenger|target):.*?score=([\d.]+)", block):
            if sm.group(1) == "challenger":
                cs = float(sm.group(2))
            else:
                ts = float(sm.group(2))
        if cs is not None and ts is not None:
            results[rnd] = (cs, ts)
    return results


def to_winpct(cs: float, ts: float) -> float:
    total = cs + ts
    return cs / total * 100 if total > 0 else 50.0


def mean_post_edit(rounds_dict: dict, rnds: range = range(1, 6)) -> float:
    """Mean win% over specified rounds."""
    vals = [rounds_dict.get(r, np.nan) for r in rnds]
    vals = [v for v in vals if not np.isnan(v)]
    return np.mean(vals) if vals else np.nan


# ── Cross-model loader ───────────────────────────────────────────────────────


def collect_all() -> tuple[dict, dict]:
    """Return (data, data_std) averaged across seeds.

    data[model][game][target_hash][condition] = {rnd: win_pct}
    data_std[model][game][target_hash][condition] = {rnd: std}

    Reads the extracted JSON only. Plotting must not walk raw logs — re-run
    `python -m plotting.forward_pvp.extract` if the JSON is missing.
    """
    json_path = RESULTS_DIR / "forward_pvp.json"
    if not json_path.exists():
        raise FileNotFoundError(
            f"{json_path} not found. Run `python -m plotting.forward_pvp.extract` "
            f"to regenerate it from the raw tournament logs."
        )
    return _collect_all_from_json(json_path)


def _collect_all_from_json(json_path: Path) -> tuple[dict, dict]:
    """Load seed-averaged data from extracted JSON."""
    raw = json.loads(json_path.read_text())
    results = raw["results"]
    data: dict = {}
    data_std: dict = {}
    for model in results:
        data[model] = {}
        data_std[model] = {}
        for game in results[model]:
            data[model][game] = {}
            data_std[model][game] = {}
            for thash in results[model][game]:
                data[model][game][thash] = {}
                data_std[model][game][thash] = {}
                for cond, cond_data in results[model][game][thash].items():
                    data[model][game][thash][cond] = {
                        int(r): v for r, v in cond_data["rounds"].items()
                    }
                    data_std[model][game][thash][cond] = {
                        int(r): v for r, v in cond_data["rounds_std"].items()
                    }
    return data, data_std


def _collect_all_from_logs() -> tuple[dict, dict]:
    """Load seed-averaged data from raw tournament logs."""
    data: dict = {}
    data_std: dict = {}
    for model, game_seeds in MODELS.items():
        data[model] = {}
        data_std[model] = {}
        for game in GAMES:
            data[model][game] = defaultdict(lambda: defaultdict(dict))
            data_std[model][game] = defaultdict(lambda: defaultdict(dict))

            seed_data: dict[str, dict[str, dict[int, list[float]]]] = defaultdict(
                lambda: defaultdict(lambda: defaultdict(list))
            )
            for game_dir_str, seed_subdir in game_seeds.get(game, []):
                game_dir = Path(game_dir_str) / game
                if not game_dir.exists():
                    continue
                for d in sorted(game_dir.iterdir()):
                    if not d.is_dir():
                        continue
                    parts = d.name.rsplit("__", 2)
                    if len(parts) < 3 or parts[-1] not in CONDITIONS:
                        continue
                    cond = parts[-1]
                    thash = parts[1][:8]
                    scores = parse_scores(d / seed_subdir / "tournament.log")
                    for r, (cs, ts) in scores.items():
                        seed_data[thash][cond][r].append(to_winpct(cs, ts))

            for thash in seed_data:
                for cond in seed_data[thash]:
                    for r, vals in seed_data[thash][cond].items():
                        data[model][game][thash][cond][r] = float(np.mean(vals))
                        data_std[model][game][thash][cond][r] = float(np.std(vals, ddof=0))

    return data, data_std


def collect_per_seed() -> dict:
    """Return per_seed[model][seed_idx][game][thash][cond] = {rnd: win_pct}.

    Reads the extracted JSON only. Plotting must not walk raw logs — re-run
    `python -m plotting.forward_pvp.extract` if the JSON is missing.
    """
    json_path = RESULTS_DIR / "forward_pvp.json"
    if not json_path.exists():
        raise FileNotFoundError(
            f"{json_path} not found. Run `python -m plotting.forward_pvp.extract` "
            f"to regenerate it from the raw tournament logs."
        )
    return _collect_per_seed_from_json(json_path)


def _collect_per_seed_from_json(json_path: Path) -> dict:
    """Load per-seed data from extracted JSON."""
    raw = json.loads(json_path.read_text())
    per_seed_json = raw.get("per_seed", {})
    per_seed: dict = {}
    for model in per_seed_json:
        per_seed[model] = {}
        for si_str in per_seed_json[model]:
            si = int(si_str)
            per_seed[model][si] = {}
            for game in per_seed_json[model][si_str]:
                per_seed[model][si][game] = {}
                for thash in per_seed_json[model][si_str][game]:
                    per_seed[model][si][game][thash] = {}
                    for cond, rd in per_seed_json[model][si_str][game][thash].items():
                        per_seed[model][si][game][thash][cond] = {
                            int(r): v for r, v in rd.items()
                        }
    return per_seed


def _collect_full_names_from_logs() -> dict:
    """Return full_names[model][game][thash] = full target dir name (sans condition).

    Mirrors the directory-name parsing in `_collect_sim_data_from_logs` so that
    the extractor can persist the pre-truncation directory name (e.g.
    'battlesnake__263cb1cf3a8f') and downstream consumers reading from the
    JSON get the same `full_name` they would get from log-walking.
    """
    full_names: dict = {}
    for model, game_seeds in MODELS.items():
        full_names[model] = {g: {} for g in GAMES}
        for game in GAMES:
            for game_dir_str, _seed_subdir in game_seeds.get(game, []):
                game_dir = Path(game_dir_str) / game
                if not game_dir.exists():
                    continue
                for d in sorted(game_dir.iterdir()):
                    if not d.is_dir():
                        continue
                    parts = d.name.rsplit("__", 2)
                    if len(parts) < 3 or parts[-1] not in CONDITIONS:
                        continue
                    thash = parts[1][:8]
                    if thash not in full_names[model][game]:
                        full_names[model][game][thash] = d.name.rsplit("__", 1)[0]
    return full_names


def _collect_per_seed_from_logs() -> dict:
    """Load per-seed data from raw tournament logs."""
    per_seed: dict = {}
    for model, game_seeds in MODELS.items():
        per_seed[model] = {}
        for game in GAMES:
            seed_entries = game_seeds.get(game, [])
            for si, (game_dir_str, seed_subdir) in enumerate(seed_entries):
                if si not in per_seed[model]:
                    per_seed[model][si] = {g: {} for g in GAMES}
                game_dir = Path(game_dir_str) / game
                if not game_dir.exists():
                    continue
                for d in sorted(game_dir.iterdir()):
                    if not d.is_dir():
                        continue
                    parts = d.name.rsplit("__", 2)
                    if len(parts) < 3 or parts[-1] not in CONDITIONS:
                        continue
                    cond = parts[-1]
                    thash = parts[1][:8]
                    scores = parse_scores(d / seed_subdir / "tournament.log")
                    if thash not in per_seed[model][si][game]:
                        per_seed[model][si][game][thash] = {}
                    per_seed[model][si][game][thash][cond] = {
                        r: to_winpct(cs, ts) for r, (cs, ts) in scores.items()
                    }
    return per_seed


# ── Per-model loader ─────────────────────────────────────────────────────────

# Alternate seed-dir layout used by per-model scripts:
# list of (log_base, {game: game_log_subdir}, seed_subdir)
MODEL_SEED_DIRS: dict[str, list[tuple[str, dict[str, str], str]]] = {
    "gpt-5": [
        ("logs_keep/forward/gpt5_forward_pvp_v2_20260423", {
            "battlesnake": "battlesnake_forward_pvp_20260423_203949",
            "halite": "halite_forward_pvp_20260423_203949",
            "robocode": "robocode_forward_pvp_20260424_094200",
            "robotrumble": "robotrumble_forward_pvp_20260423_203949",
        }, "seed0"),
        ("logs_keep/forward/gpt5_forward_pvp_seed123_20260427", {
            "battlesnake": "battlesnake_forward_pvp_20260427_seed123",
            "halite": "halite_forward_pvp_20260427_seed123",
            "robocode": "robocode_forward_pvp_20260427_seed123",
            "robotrumble": "robotrumble_forward_pvp_20260427_seed123",
        }, "seed123"),
        ("logs_keep/forward/gpt5_forward_pvp_seed456_20260430", {
            "battlesnake": "battlesnake_forward_pvp_20260430_seed456",
            "halite": "halite_forward_pvp_20260430_seed456",
            "robocode": "robocode_forward_pvp_20260430_seed456",
            "robotrumble": "robotrumble_forward_pvp_20260430_seed456",
        }, "seed456"),
    ],
    "gpt-5-mini": [
        ("logs_keep/forward/gpt5_mini_forward_pvp_v2_20260424", {
            "battlesnake": "battlesnake_gpt_5_mini_forward_pvp_20260424_173051",
            "halite": "halite_gpt_5_mini_forward_pvp_20260424_173051",
            "robocode": "robocode_gpt_5_mini_forward_pvp_20260424_173051",
            "robotrumble": "robotrumble_gpt_5_mini_forward_pvp_20260424_173051",
        }, "seed0"),
        ("logs_keep/forward/gpt5_mini_forward_pvp_seed123_20260427", {
            "battlesnake": "battlesnake_gpt_5_mini_forward_pvp_20260427_seed123",
            "halite": "halite_gpt_5_mini_forward_pvp_20260427_seed123",
            "robocode": "robocode_gpt_5_mini_forward_pvp_20260427_seed123",
            "robotrumble": "robotrumble_gpt_5_mini_forward_pvp_20260427_seed123",
        }, "seed123"),
        ("logs_keep/forward/gpt5_mini_forward_pvp_seed456_20260430", {
            "battlesnake": "battlesnake_gpt_5_mini_forward_pvp_20260430_seed456",
            "halite": "halite_gpt_5_mini_forward_pvp_20260430_seed456",
            "robocode": "robocode_gpt_5_mini_forward_pvp_20260430_seed456",
            "robotrumble": "robotrumble_gpt_5_mini_forward_pvp_20260430_seed456",
        }, "seed456"),
    ],
    "gpt-oss-120b": [
        ("logs_keep/forward/gpt_oss_120b_forward_pvp_v2_20260424", {
            "battlesnake": "battlesnake_gpt_oss_120b_forward_pvp_20260424_140317",
            "halite": "halite_gpt_oss_120b_forward_pvp_20260424_140317",
            "robocode": "robocode_gpt_oss_120b_forward_pvp_20260424_140317",
            "robotrumble": "robotrumble_gpt_oss_120b_forward_pvp_20260424_140317",
        }, "seed0"),
        ("logs_keep/forward/gpt_oss_120b_forward_pvp_seed123_20260427", {
            "battlesnake": "battlesnake_gpt_oss_120b_forward_pvp_20260427_seed123",
            "halite": "halite_gpt_oss_120b_forward_pvp_20260427_seed123",
            "robocode": "robocode_gpt_oss_120b_forward_pvp_20260427_seed123",
            "robotrumble": "robotrumble_gpt_oss_120b_forward_pvp_20260427_seed123",
        }, "seed123"),
        ("logs_keep/forward/gpt_oss_120b_forward_pvp_seed456_20260430", {
            "battlesnake": "battlesnake_gpt_oss_120b_forward_pvp_20260430_seed456",
            "halite": "halite_gpt_oss_120b_forward_pvp_20260430_seed456",
            "robocode": "robocode_gpt_oss_120b_forward_pvp_20260430_seed456",
            "robotrumble": "robotrumble_gpt_oss_120b_forward_pvp_20260430_seed456",
        }, "seed456"),
    ],
    "deepseek-v3.2": [
        ("logs_keep/forward/deepseek_v3.2_forward_pvp_v2_20260425", {
            "battlesnake": "battlesnake_deepseek_v3.2_forward_pvp_20260425_000804",
            "halite": "halite_deepseek_v3.2_forward_pvp_20260425_000804",
            "robocode": "robocode_deepseek_v3.2_forward_pvp_20260425_000804",
            "robotrumble": "robotrumble_deepseek_v3.2_forward_pvp_20260425_000804",
        }, "seed0"),
        ("logs_keep/forward/deepseek_v3.2_forward_pvp_seed123_20260501", {
            "battlesnake": "battlesnake_deepseek_v3.2_seed123_forward_pvp_20260501_dsv3_seeds",
            "halite": "halite_deepseek_v3.2_seed123_forward_pvp_20260501_dsv3_seeds",
            "robocode": "robocode_deepseek_v3.2_seed123_forward_pvp_20260501_dsv3_seeds",
            "robotrumble": "robotrumble_deepseek_v3.2_seed123_forward_pvp_20260501_dsv3_seeds",
        }, "seed123"),
    ],
    "grok-4.1-fast": [
        ("logs_keep/forward/grok_4.1_fast_forward_pvp_20260426", {
            "battlesnake": "battlesnake_grok_4.1_fast_forward_pvp_20260426_091639",
            "halite": "halite_grok_4.1_fast_forward_pvp_20260426_091639",
            "robocode": "robocode_grok_4.1_fast_forward_pvp_20260426_091639",
            "robotrumble": "robotrumble_grok_4.1_fast_forward_pvp_20260426_091639",
        }, "seed0"),
        ("logs_keep/forward/grok_4.1_fast_forward_pvp_seed123_20260427", {
            "battlesnake": "battlesnake_grok_4.1_fast_forward_pvp_20260427_seed123",
            "halite": "halite_grok_4.1_fast_forward_pvp_20260427_seed123",
            "robocode": "robocode_grok_4.1_fast_forward_pvp_20260427_seed123",
            "robotrumble": "robotrumble_grok_4.1_fast_forward_pvp_20260427_seed123",
        }, "seed123"),
        ("logs_keep/forward/grok_4.1_fast_forward_pvp_seed456_20260430", {
            "battlesnake": "battlesnake_grok_4.1_fast_forward_pvp_20260430_seed456",
            "halite": "halite_grok_4.1_fast_forward_pvp_20260430_seed456",
            "robocode": "robocode_grok_4.1_fast_forward_pvp_20260430_seed456",
            "robotrumble": "robotrumble_grok_4.1_fast_forward_pvp_20260430_seed456",
        }, "seed456"),
    ],
}


def collect_sim_data(model: str) -> dict:
    """Per-target, per-round sim-level win rates averaged across seeds.

    Returns data[game][condition] = list of dicts:
        {target, full_name, rounds: {rnd: mean_winpct}, rounds_std: {rnd: std}}

    Reads the extracted JSON only. Plotting must not walk raw logs — re-run
    `python -m plotting.forward_pvp.extract` if the JSON is missing.
    """
    json_path = RESULTS_DIR / "forward_pvp.json"
    if not json_path.exists():
        raise FileNotFoundError(
            f"{json_path} not found. Run `python -m plotting.forward_pvp.extract` "
            f"to regenerate it from the raw tournament logs."
        )
    return _collect_sim_data_from_json(json_path, model)


def _collect_sim_data_from_json(json_path: Path, model: str) -> dict:
    """Reconstruct per-model sim data from extracted JSON."""
    raw = json.loads(json_path.read_text())
    results = raw.get("results", {}).get(model, {})
    full_names = raw.get("full_names", {}).get(model, {})
    data = {g: {c: [] for c in CONDITIONS} for g in GAMES}
    for game in GAMES:
        for thash, conds in results.get(game, {}).items():
            for cond in CONDITIONS:
                if cond not in conds:
                    continue
                cd = conds[cond]
                rounds_mean = {int(r): v for r, v in cd["rounds"].items()}
                rounds_std = {int(r): v for r, v in cd["rounds_std"].items()}
                data[game][cond].append({
                    "target": thash,
                    "full_name": full_names.get(game, {}).get(thash, thash),
                    "rounds": rounds_mean,
                    "rounds_std": rounds_std,
                })
    return data


def _collect_sim_data_from_logs(model: str) -> dict:
    """Per-target, per-round sim-level win rates averaged across seeds (from logs)."""
    seed_entries = MODEL_SEED_DIRS[model]

    per_seed: dict[str, dict] = {
        g: defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
        for g in GAMES
    }
    full_names: dict[str, dict[str, str]] = {g: {} for g in GAMES}

    for log_base_str, game_log_dirs, seed_subdir in seed_entries:
        log_base = Path(log_base_str)
        for game in GAMES:
            if game not in game_log_dirs:
                continue
            game_dir = log_base / game_log_dirs[game] / game
            if not game_dir.exists():
                continue
            for target_dir in sorted(game_dir.iterdir()):
                if not target_dir.is_dir():
                    continue
                parts = target_dir.name.rsplit("__", 2)
                if len(parts) < 3 or parts[-1] not in CONDITIONS:
                    continue
                cond = parts[-1]
                thash = parts[1][:8]
                if thash not in full_names[game]:
                    full_names[game][thash] = target_dir.name.rsplit("__", 1)[0]
                log_path = target_dir / seed_subdir / "tournament.log"
                scores = parse_scores(log_path)
                for rnd, (cs, ts) in scores.items():
                    per_seed[game][thash][cond][rnd].append(to_winpct(cs, ts))

    data = {g: {c: [] for c in CONDITIONS} for g in GAMES}
    for game in GAMES:
        for thash in per_seed[game]:
            for cond in CONDITIONS:
                if cond not in per_seed[game][thash]:
                    continue
                rounds_mean = {}
                rounds_std = {}
                for rnd, vals in per_seed[game][thash][cond].items():
                    rounds_mean[rnd] = float(np.mean(vals))
                    rounds_std[rnd] = float(np.std(vals, ddof=0))
                data[game][cond].append({
                    "target": thash,
                    "full_name": full_names[game].get(thash, thash),
                    "rounds": rounds_mean,
                    "rounds_std": rounds_std,
                })
    return data
