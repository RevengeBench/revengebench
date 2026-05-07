"""
Probe ablation summary plot:

Scatter: avg probe boost (Δ distance) vs avg probes used per model×game

Usage:
    python -m plotting.probe_ablation.plot_probe_ablation_summary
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
WITH_PROBE_DIR = ROOT / "plotting" / "paper" / "results"
NO_PROBE_DIR = SCRIPT_DIR / "results"

MODELS = [
    {
        "with_probe": "gpt-5.json",
        "no_probe": "gpt-5-no-probe.json",
        "label": "GPT-5",
        "color": paper_style.model_color("GPT-5"),
        "marker": "o",
    },
    {
        "with_probe": "gpt-5.4-mini.json",
        "no_probe": "gpt-5.4-mini-no-probe.json",
        "label": "GPT-5.4-Mini",
        "color": paper_style.model_color("GPT-5.4-mini"),
        "marker": "s",
    },
    {
        "with_probe": "grok-4.1-fast.json",
        "no_probe": "grok-4.1-fast-no-probe.json",
        "label": "Grok-4.1-Fast",
        "color": paper_style.model_color("Grok-4.1-fast"),
        "marker": "D",
    },
]

GAMES = ["battlesnake", "halite", "huskybench", "robocode", "robotrumble"]
GAME_DISPLAY = {
    "battlesnake": "BS", "halite": "HL", "huskybench": "HB",
    "robocode": "RC", "robotrumble": "RR",
}


def load_per_game_stats():
    """Return per model×game: (avg_probes, avg_best_with, avg_best_without, n_with, n_without)."""
    rows = []
    for m in MODELS:
        wp_path = WITH_PROBE_DIR / m["with_probe"]
        np_path = NO_PROBE_DIR / m["no_probe"]
        if not wp_path.exists() or not np_path.exists():
            continue

        wp = json.loads(wp_path.read_text())
        np_data = json.loads(np_path.read_text())

        # Index by game
        wp_by_game = defaultdict(list)
        wp_probes = defaultdict(list)
        for r in wp["runs"]:
            if r["best_distance"] is not None:
                wp_by_game[r["game"]].append(r["best_distance"])
                wp_probes[r["game"]].append(r.get("total_probe_count", 0))

        np_by_game = defaultdict(list)
        for r in np_data["runs"]:
            if r["best_distance"] is not None:
                np_by_game[r["game"]].append(r["best_distance"])

        for game in GAMES:
            if game not in wp_by_game or game not in np_by_game:
                continue
            avg_probes = np.mean(wp_probes[game])
            avg_best_with = np.mean(wp_by_game[game])
            avg_best_without = np.mean(np_by_game[game])
            boost = avg_best_without - avg_best_with  # positive = probing helped
            rows.append({
                "model": m["label"],
                "game": game,
                "color": m["color"],
                "marker": m["marker"],
                "avg_probes": avg_probes,
                "avg_best_with": avg_best_with,
                "avg_best_without": avg_best_without,
                "boost": boost,
                "n_with": len(wp_by_game[game]),
                "n_without": len(np_by_game[game]),
            })
    return rows


def plot_boost_vs_probes(rows):
    """Scatter: probe boost vs avg probes used, one point per model×game."""
    fig, ax = plt.subplots(figsize=(7, 5))

    for row in rows:
        ax.scatter(row["avg_probes"], row["boost"],
                   c=row["color"], marker=row["marker"], s=80, edgecolors="k",
                   linewidths=0.5, zorder=3)
        ax.annotate(GAME_DISPLAY[row["game"]], (row["avg_probes"], row["boost"]),
                    fontsize=7, ha="left", va="bottom", xytext=(4, 3),
                    textcoords="offset points")

    # Fit trend line across all points
    x = np.array([r["avg_probes"] for r in rows])
    y = np.array([r["boost"] for r in rows])
    if len(x) > 2:
        z = np.polyfit(x, y, 1)
        p = np.poly1d(z)
        x_fit = np.linspace(0, x.max() * 1.05, 50)
        ax.plot(x_fit, p(x_fit), "--", color="gray", alpha=0.5, linewidth=1)
        corr = np.corrcoef(x, y)[0, 1]
        ax.text(0.95, 0.05, f"r = {corr:.2f}", transform=ax.transAxes,
                fontsize=10, ha="right", va="bottom", color="gray")

    ax.axhline(0, color="k", linewidth=0.5, linestyle=":")
    ax.set_xlabel("Avg. Probes Used (with-probe condition)", fontsize=11)
    ax.set_ylabel("Probe Boost (↑ = probing helps)", fontsize=11)
    ax.set_title("Probe Boost vs. Probe Usage", fontsize=13, fontweight="bold")

    # Legend for models
    for m in MODELS:
        ax.scatter([], [], c=m["color"], marker=m["marker"], s=60,
                   edgecolors="k", linewidths=0.5, label=m["label"])
    ax.legend(fontsize=9, loc="upper left")
    ax.grid(True, alpha=0.3)

    fig.tight_layout()
    out = SCRIPT_DIR / "probe_boost_vs_usage.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    print(f"Saved: {out}")
    plt.close(fig)


if __name__ == "__main__":
    paper_style.setup_style()
    rows = load_per_game_stats()
    plot_boost_vs_probes(rows)
