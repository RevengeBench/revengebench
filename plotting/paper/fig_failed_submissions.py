# plotting/paper/fig_failed_submissions.py
"""Failed-submission rates per (model, game) — stacked grouped bar.

Two failure modes:
  - eval_fail: agent submitted but engine rejected (submission_status != 'ok' or evaluation_failed)
  - no_submit: agent never submitted (exit_status == 'LimitsExceeded')
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from plotting import paper_style
from plotting.paper.metrics import failed_submission_rates
from plotting.paper.schema import Pool


def render(pools: list[Pool], output_dir: str | Path = "figures/paper") -> None:
    paper_style.setup_style()
    games = paper_style.GAME_ORDER
    models = [p.model for p in pools]
    eval_arr = np.full((len(models), len(games)), np.nan)
    no_sub_arr = np.full((len(models), len(games)), np.nan)
    for mi, pool in enumerate(pools):
        for gi, game in enumerate(games):
            gp = pool.games.get(game)
            if gp is not None:
                e, n = failed_submission_rates(gp)
                eval_arr[mi, gi] = e * 100
                no_sub_arr[mi, gi] = n * 100
    fig, ax = plt.subplots(figsize=paper_style.FIGSIZE_GROUPED_BAR)
    bar_w = 0.8 / max(len(models), 1)
    base_x = np.arange(len(games))
    for mi, model in enumerate(models):
        offsets = base_x + (mi - (len(models) - 1) / 2) * bar_w
        eval_y = eval_arr[mi]
        nosub_y = no_sub_arr[mi]
        mask = ~np.isnan(eval_y)
        color = paper_style.model_color(model)
        ax.bar(offsets[mask], eval_y[mask], bar_w, color=color,
               edgecolor="white", linewidth=0.4, label=model)
        ax.bar(offsets[mask], nosub_y[mask], bar_w, bottom=eval_y[mask],
               color=color, alpha=0.5, edgecolor="white", linewidth=0.4)
    ax.set_xticks(base_x)
    ax.set_xticklabels(games)
    ax.set_ylabel("Failed submissions (%)")
    ax.legend(loc="upper left", bbox_to_anchor=(1.0, 1.0), title="Model (lower=eval, faded=no_submit)")
    fig.tight_layout()
    paper_style.save_fig(fig, "fig_failed_submissions", output_dir=output_dir)
