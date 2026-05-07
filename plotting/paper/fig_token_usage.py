# plotting/paper/fig_token_usage.py
"""Token usage per model: prompt vs reasoning vs answer (millions of tokens)."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from plotting import paper_style
from plotting.paper.schema import Pool


def _component_tokens(pool: Pool) -> tuple[float, float, float]:
    p = r = a = 0
    for gp in pool.games.values():
        for run in gp.runs:
            u = run.total_usage
            p += u.get("prompt_tokens") or 0
            r += u.get("reasoning_tokens") or 0
            a += u.get("answer_tokens") or 0
    return p / 1e6, r / 1e6, a / 1e6


def render(pools: list[Pool], output_dir: str | Path = "figures/paper") -> None:
    paper_style.setup_style()
    rows = [(p.model, *_component_tokens(p)) for p in pools]
    rows.sort(key=lambda r: -(r[1] + r[2] + r[3]))
    fig, ax = plt.subplots(figsize=paper_style.FIGSIZE_GROUPED_BAR)
    xs = np.arange(len(rows))
    pr_y = np.array([r[1] for r in rows])
    re_y = np.array([r[2] for r in rows])
    an_y = np.array([r[3] for r in rows])
    ax.bar(xs, pr_y, color=paper_style.OKABE_ITO[0], label="prompt")
    ax.bar(xs, re_y, bottom=pr_y, color=paper_style.OKABE_ITO[5], label="reasoning")
    ax.bar(xs, an_y, bottom=pr_y + re_y, color=paper_style.OKABE_ITO[1], label="answer")
    ax.set_xticks(xs)
    ax.set_xticklabels([r[0] for r in rows], rotation=20, ha="right")
    ax.set_ylabel("Tokens (millions, summed across pool)")
    ax.legend(loc="upper right")
    fig.tight_layout()
    paper_style.save_fig(fig, "fig_token_usage", output_dir=output_dir)
