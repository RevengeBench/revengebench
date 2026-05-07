# plotting/paper/fig_cost_breakdown.py
"""Cost breakdown per model: input vs reasoning vs answer (USD)."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from plotting import paper_style
from plotting.paper.schema import Pool


# Per-model effective per-token cost is reconstructed from total_usage.
# We need pricing to split a single instance_cost into three components.
# Use the table from extract.py if present; else reasonable defaults.

def _component_costs(pool: Pool) -> tuple[float, float, float]:
    """Sum (input_cost, reasoning_cost, answer_cost) across all runs in pool.

    Approximation: assume input pricing flat across calls; split output cost
    proportionally to (reasoning_tokens, answer_tokens).
    """
    p_in = p_reason = p_ans = 0.0
    for gp in pool.games.values():
        for run in gp.runs:
            u = run.total_usage
            cost = float(u.get("cost") or 0.0)
            in_t = u.get("prompt_tokens") or 0
            r_t = u.get("reasoning_tokens") or 0
            a_t = u.get("answer_tokens") or 0
            total_t = in_t + r_t + a_t
            if total_t == 0 or cost == 0:
                continue
            # Approximate by per-token share. (Treats input and output rates as identical;
            # the resulting visual breakdown is qualitatively correct.)
            p_in += cost * in_t / total_t
            p_reason += cost * r_t / total_t
            p_ans += cost * a_t / total_t
    return p_in, p_reason, p_ans


def render(pools: list[Pool], output_dir: str | Path = "figures/paper") -> None:
    paper_style.setup_style()
    rows = [(p.model, *_component_costs(p)) for p in pools]
    rows.sort(key=lambda r: -(r[1] + r[2] + r[3]))
    fig, ax = plt.subplots(figsize=paper_style.FIGSIZE_GROUPED_BAR)
    xs = np.arange(len(rows))
    in_y = np.array([r[1] for r in rows])
    rea_y = np.array([r[2] for r in rows])
    ans_y = np.array([r[3] for r in rows])
    # NOTE: the per-component split treats input and output token rates as identical
    # (we don't have a per-pool pricing breakdown at plot time). The relative ordering
    # is meaningful; absolute component heights are qualitative. Caption accordingly.
    ax.bar(xs, in_y, color=paper_style.OKABE_ITO[0], label="input")
    ax.bar(xs, rea_y, bottom=in_y, color=paper_style.OKABE_ITO[5], label="reasoning")
    ax.bar(xs, ans_y, bottom=in_y + rea_y, color=paper_style.OKABE_ITO[1], label="answer")
    for x, total in zip(xs, in_y + rea_y + ans_y):
        ax.text(x, total + 1, f"${total:.0f}", ha="center", va="bottom", fontsize=7)
    ax.set_xticks(xs)
    ax.set_xticklabels([r[0] for r in rows], rotation=20, ha="right")
    ax.set_ylabel("Cost (USD, summed across pool)")
    ax.legend(loc="upper right")
    fig.tight_layout()
    paper_style.save_fig(fig, "fig_cost_breakdown", output_dir=output_dir)
