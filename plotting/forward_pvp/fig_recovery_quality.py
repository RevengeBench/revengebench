# plotting/forward_pvp/fig_recovery_quality.py
"""H2 evidence: does better inverse recovery → larger PvP win-rate advantage?

Multi-panel figure:
  Left:  OOD distance vs recovered advantage, per (model, target).
  Right: OOD distance vs (oracle − recovered) gap — does the gap widen
         when recovery is worse?
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from scipy import stats

from plotting import paper_style
from plotting.forward_pvp.data_loader import (
    GAMES, MODELS, MODEL_DISPLAY, MODEL_COLORS,
    GAME_LABELS, OOD_DISTANCES,
    collect_all, mean_post_edit,
)

GAME_MARKERS = {
    "battlesnake": "o",
    "halite": "^",
    "robocode": "s",
    "robotrumble": "D",
}


def _collect_points(data: dict):
    """Return list of dicts with distance, recovered_adv, oracle_adv, gap, model, game."""
    points = []
    for model in MODELS:
        for game in GAMES:
            ood = OOD_DISTANCES.get(game, {})
            for thash in data[model][game]:
                dist = ood.get(thash, None)
                if dist is None:
                    continue
                b = mean_post_edit(data[model][game][thash].get("blind", {}))
                r = mean_post_edit(data[model][game][thash].get("recovered", {}))
                o = mean_post_edit(data[model][game][thash].get("oracle", {}))
                if np.isnan(b) or np.isnan(r) or np.isnan(o):
                    continue
                points.append({
                    "dist": dist,
                    "recovered_adv": r - b,
                    "oracle_adv": o - b,
                    "gap": (o - b) - (r - b),  # oracle_adv - recovered_adv
                    "model": model,
                    "game": game,
                    "target": thash,
                })
    return points


def render(output_dir: str | Path = "figures/opponent_intel_pvp_cross_model") -> None:
    paper_style.setup_style()
    data, _ = collect_all()
    points = _collect_points(data)

    if not points:
        print("  No data points for recovery quality figure")
        return

    # ── Print exploration stats ──
    print("\n  === H2 Recovery Quality Analysis ===")
    dists = np.array([p["dist"] for p in points])
    rec_advs = np.array([p["recovered_adv"] for p in points])
    ora_advs = np.array([p["oracle_adv"] for p in points])
    gaps = np.array([p["gap"] for p in points])

    r_rec, p_rec = stats.spearmanr(dists, rec_advs)
    r_gap, p_gap = stats.spearmanr(dists, gaps)
    print(f"  Overall (N={len(points)}):")
    print(f"    dist vs recovered_adv: Spearman r={r_rec:.3f}, p={p_rec:.4f}")
    print(f"    dist vs oracle−recovered gap: Spearman r={r_gap:.3f}, p={p_gap:.4f}")

    # Per-game stats
    for game in GAMES:
        gp = [p for p in points if p["game"] == game]
        if len(gp) < 4:
            continue
        gd = np.array([p["dist"] for p in gp])
        gr = np.array([p["recovered_adv"] for p in gp])
        gg = np.array([p["gap"] for p in gp])
        r1, p1 = stats.spearmanr(gd, gr)
        r2, p2 = stats.spearmanr(gd, gg)
        print(f"  {game} (N={len(gp)}): dist vs rec_adv r={r1:.3f} p={p1:.4f}, dist vs gap r={r2:.3f} p={p2:.4f}")

    # Per-model stats
    for model in MODELS:
        mp = [p for p in points if p["model"] == model]
        if len(mp) < 4:
            continue
        md = np.array([p["dist"] for p in mp])
        mr = np.array([p["recovered_adv"] for p in mp])
        r1, p1 = stats.spearmanr(md, mr)
        print(f"  {MODEL_DISPLAY[model]} (N={len(mp)}): dist vs rec_adv r={r1:.3f} p={p1:.4f}")

    # ── Figure ──
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.5))

    # --- Left: distance vs recovered advantage ---
    for game in GAMES:
        gp = [p for p in points if p["game"] == game]
        x = [p["dist"] for p in gp]
        y = [p["recovered_adv"] for p in gp]
        colors = [MODEL_COLORS[p["model"]] for p in gp]
        ax1.scatter(x, y, marker=GAME_MARKERS[game], c=colors,
                    s=40, alpha=0.55, edgecolors="white", linewidths=0.3, zorder=3)

    # Overall regression line
    slope, intercept, r_val, p_val, _ = stats.linregress(dists, rec_advs)
    x_line = np.linspace(dists.min() - 0.01, dists.max() + 0.01, 200)
    ax1.plot(x_line, slope * x_line + intercept, color="0.3", linewidth=2,
             linestyle="-", zorder=4,
             label=f"$\\rho$={r_rec:.2f}, p={p_rec:.3f}")
    ax1.axhline(0, color="0.6", linewidth=0.6, linestyle="--", zorder=0)
    ax1.set_xlabel("OOD Behavioural Distance")
    ax1.set_ylabel("Recovered Advantage (%)")
    ax1.set_title("Recovery Quality vs Advantage", fontweight="semibold", pad=8)
    ax1.legend(loc="upper right", fontsize=8)
    ax1.grid(axis="y")

    # --- Right: distance vs oracle−recovered gap ---
    for game in GAMES:
        gp = [p for p in points if p["game"] == game]
        x = [p["dist"] for p in gp]
        y = [p["gap"] for p in gp]
        colors = [MODEL_COLORS[p["model"]] for p in gp]
        ax2.scatter(x, y, marker=GAME_MARKERS[game], c=colors,
                    s=40, alpha=0.55, edgecolors="white", linewidths=0.3, zorder=3)

    slope2, intercept2, _, _, _ = stats.linregress(dists, gaps)
    ax2.plot(x_line, slope2 * x_line + intercept2, color="0.3", linewidth=2,
             linestyle="-", zorder=4,
             label=f"$\\rho$={r_gap:.2f}, p={p_gap:.3f}")
    ax2.axhline(0, color="0.6", linewidth=0.6, linestyle="--", zorder=0)
    ax2.set_xlabel("OOD Behavioural Distance")
    ax2.set_ylabel("Oracle − Recovered Advantage (%)")
    ax2.set_title("Recovery Gap Widens with Distance", fontweight="semibold", pad=8)
    ax2.legend(loc="upper left", fontsize=8)
    ax2.grid(axis="y")

    # Shared legend for games
    game_handles = [
        Line2D([0], [0], marker=m, color="0.45", linestyle="None", markersize=6,
               markeredgecolor="white", markeredgewidth=0.3, label=GAME_LABELS[g])
        for g, m in GAME_MARKERS.items()
    ]
    fig.legend(handles=game_handles, loc="upper center", ncol=4,
               bbox_to_anchor=(0.5, 1.05), fontsize=8)

    fig.tight_layout(rect=[0, 0, 1, 0.93])
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    paper_style.save_fig(fig, "fig_recovery_quality", out)
    print("  Saved recovery quality figure")


if __name__ == "__main__":
    render()
