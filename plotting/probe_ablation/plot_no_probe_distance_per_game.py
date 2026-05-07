"""
Plot distance vs round per game for no-probe ablation (all 15 targets).

Reads from plotting/probe_ablation/results/*.json (extracted via extract_no_probe_results.py).
Shows GPT-5 and GPT-5.4-Mini no-probe curves per game.

Usage:
    python plotting/probe_ablation/plot_no_probe_distance_per_game.py
"""

import json
import math
from pathlib import Path
from collections import defaultdict

import matplotlib.pyplot as plt
import numpy as np

from plotting import paper_style

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parents[1]
NO_PROBE_DIR = SCRIPT_DIR / "results"
WITH_PROBE_DIR = ROOT / "plotting" / "paper" / "results"

NO_PROBE_MODELS = [
    {"file": "gpt-5-no-probe.json", "label": "GPT-5 (no probe)", "color": paper_style.model_color("GPT-5 (no probe)"), "linestyle": "--"},
    {"file": "gpt-5.4-mini-no-probe.json", "label": "GPT-5.4-Mini (no probe)", "color": paper_style.model_color("GPT-5.4-mini (no probe)"), "linestyle": "--"},
    {"file": "grok-4.1-fast-no-probe.json", "label": "Grok-4.1-Fast (no probe)", "color": paper_style.model_color("Grok-4.1-fast (no probe)"), "linestyle": "--"},
]

WITH_PROBE_MODELS = [
    {"file": "gpt-5.json", "label": "GPT-5 (with probe)", "color": paper_style.model_color("GPT-5"), "linestyle": "-"},
    {"file": "gpt-5.4-mini.json", "label": "GPT-5.4-Mini (with probe)", "color": paper_style.model_color("GPT-5.4-mini"), "linestyle": "-"},
    {"file": "grok-4.1-fast.json", "label": "Grok-4.1-Fast (with probe)", "color": paper_style.model_color("Grok-4.1-fast"), "linestyle": "-"},
]

GAMES = ["battlesnake", "halite", "huskybench", "robocode", "robotrumble"]
GAME_DISPLAY = {
    "battlesnake": "BattleSnake",
    "halite": "Halite",
    "huskybench": "HuskyBench",
    "robocode": "RoboCode",
    "robotrumble": "RobotRumble",
}


def load_results(results_dir, models):
    """Load per-model, per-game, per-round distances from result JSONs."""
    # Returns: {model_label: {game: {round: [distances]}}}
    data = {}
    for model in models:
        fpath = results_dir / model["file"]
        if not fpath.exists():
            print(f"SKIP: {fpath.name} not found")
            continue
        d = json.loads(fpath.read_text())
        game_rounds = {}
        for run in d["runs"]:
            game = run["game"]
            if game not in game_rounds:
                game_rounds[game] = defaultdict(list)
            dists = run.get("distances", {})
            if isinstance(dists, dict):
                for rnd, val in dists.items():
                    if val is not None and math.isfinite(val):
                        game_rounds[game][int(rnd)].append(val)
            else:
                for rd in dists:
                    if rd["distance"] is not None and math.isfinite(rd["distance"]):
                        game_rounds[game][rd["round"]].append(rd["distance"])
        data[model["label"]] = game_rounds
    return data


def plot():
    paper_style.setup_style()
    no_probe_data = load_results(NO_PROBE_DIR, NO_PROBE_MODELS)
    with_probe_data = load_results(WITH_PROBE_DIR, WITH_PROBE_MODELS)

    all_models = NO_PROBE_MODELS + WITH_PROBE_MODELS
    all_data = {**no_probe_data, **with_probe_data}

    fig, axes = plt.subplots(1, len(GAMES), figsize=(4 * len(GAMES), 4), sharey=False)
    if len(GAMES) == 1:
        axes = [axes]

    for ax, game in zip(axes, GAMES):
        ax.set_title(GAME_DISPLAY.get(game, game), fontsize=12, fontweight="bold")
        ax.set_xlabel("Round")
        ax.set_ylabel("Mean Action Distance")

        for model in all_models:
            label = model["label"]
            color = model["color"]
            ls = model["linestyle"]
            if label not in all_data or game not in all_data[label]:
                continue

            round_dists = all_data[label][game]
            rounds = sorted(round_dists.keys())
            means = [np.mean(round_dists[r]) for r in rounds]
            sems = [np.std(round_dists[r]) / np.sqrt(len(round_dists[r]))
                    for r in rounds]
            n = len(round_dists[rounds[0]]) if rounds else 0

            ax.plot(rounds, means, marker="o", markersize=5, color=color,
                    linestyle=ls, linewidth=2.5 if ls == "-" else 1.8,
                    label=f"{label}")
            ax.fill_between(rounds,
                            [m - s for m, s in zip(means, sems)],
                            [m + s for m, s in zip(means, sems)],
                            alpha=0.15, color=color)

        ax.grid(True, alpha=0.3)

    # Single shared legend at the top
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, fontsize=9,
               handlelength=3, bbox_to_anchor=(0.5, 1.02), frameon=False)

    fig.suptitle("Probe Ablation: With Probe (solid) vs No Probe (dashed) — 15 targets per game",
                 fontsize=13, fontweight="bold", y=1.10)
    fig.tight_layout()

    out_path = SCRIPT_DIR / "no_probe_distance_per_game.png"
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    print(f"Saved: {out_path}")
    plt.close(fig)


if __name__ == "__main__":
    plot()
