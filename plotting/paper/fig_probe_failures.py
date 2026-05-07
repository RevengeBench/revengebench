# plotting/paper/fig_probe_failures.py
"""Probe simulation failure rates per game per model — stacked bars per round.

Reads `per_round_probe_failures` (populated by Phase 2.4 from tournament.log)
out of each run record. Models without those fields are skipped silently.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from plotting import paper_style
from plotting.paper.metrics import probe_failure_rate_per_round
from plotting.paper.schema import Pool


_ROUNDS = [1, 2, 3, 4, 5]
_ROUND_ALPHAS = {1: 1.0, 2: 0.85, 3: 0.7, 4: 0.55, 5: 0.4}


def _has_probe_failures(pool: Pool) -> bool:
    return any(
        r.per_round_probe_failures is not None
        for gp in pool.games.values() for r in gp.runs
    )


def render(pools: list[Pool], output_dir: str | Path = "figures/paper") -> None:
    paper_style.setup_style()
    games = paper_style.GAME_ORDER
    eligible = [p for p in pools if _has_probe_failures(p)]
    if not eligible:
        print("  fig_probe_failures: no pools with per_round_probe_failures; skipping")
        return
    fig, ax = plt.subplots(figsize=paper_style.FIGSIZE_GROUPED_BAR)
    bar_w = 0.8 / max(len(eligible), 1)
    base_x = np.arange(len(games))
    for mi, pool in enumerate(eligible):
        offsets = base_x + (mi - (len(eligible) - 1) / 2) * bar_w
        color = paper_style.model_color(pool.model)
        running = np.zeros(len(games))
        for rnd in _ROUNDS:
            heights = np.array([
                (probe_failure_rate_per_round(pool.games[g]).get(rnd, 0.0)
                 if g in pool.games else 0.0)
                for g in games
            ])
            ax.bar(offsets, heights, bar_w, bottom=running, color=color,
                   alpha=_ROUND_ALPHAS[rnd], hatch="/",
                   edgecolor="white", linewidth=0.4,
                   label=pool.model if rnd == 1 else None)
            running = running + heights
    ax.set_xticks(base_x)
    ax.set_xticklabels(games)
    ax.set_ylabel("Mean inline probe failures per tournament")
    ax.legend(loc="upper left", bbox_to_anchor=(1.0, 1.0))
    fig.tight_layout()
    paper_style.save_fig(fig, "fig_probe_failures", output_dir=output_dir)
