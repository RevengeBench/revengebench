# plotting/compaction/fig_cost_per_step.py
"""Cost per step: 2×2 grid (top = per-step, bottom = cumulative) × 2 games."""
from __future__ import annotations

import statistics
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

from plotting import paper_style
from plotting.compaction.data_loader import (
    GAMES, CONDS, COND_LABELS, COND_COLORS, GAME_LABELS, load_all,
    per_round_steps_for_run,
)

WINDOW = 5  # rolling average window


def render(rows: list[dict] | None = None,
           output_dir: str | Path = "figures/history_compaction") -> None:
    paper_style.setup_style()
    if rows is None:
        rows = load_all()

    # Populate per_round_steps lazily from traj files (source_dir in each run dict).
    for e in rows:
        if "per_round_steps" not in e:
            e["per_round_steps"] = per_round_steps_for_run(e)

    fig, axes = plt.subplots(2, 2, figsize=(10, 8),
                             gridspec_kw={"hspace": 0.15, "wspace": 0.38})

    # Global max step count for shared x-axis
    global_max_steps = 0
    for e in rows:
        total = sum(len(e["per_round_steps"].get(r, [])) for r in range(1, 6))
        global_max_steps = max(global_max_steps, total)

    for col, game in enumerate(GAMES):
        ax_step = axes[0, col]
        ax_cum = axes[1, col]

        # Round end positions averaged across runs
        round_end_positions: dict[int, list[int]] = {r: [] for r in range(1, 6)}
        for e in rows:
            if e["game"] != game:
                continue
            offset = 0
            for r in range(1, 6):
                offset += len(e["per_round_steps"].get(r, []))
                round_end_positions[r].append(offset)
        avg_round_end = {r: np.mean(ps) for r, ps in round_end_positions.items() if ps}

        for cond in CONDS:
            subset = [e for e in rows if e["game"] == game and e["cond"] == cond]
            color = COND_COLORS[cond]
            label = COND_LABELS[cond]

            # Per-run step sequences
            all_step_costs = []
            for e in subset:
                steps: list[float] = []
                for r in range(1, 6):
                    steps.extend(e["per_round_steps"].get(r, []))
                all_step_costs.append(steps)

            max_len = max(len(s) for s in all_step_costs)
            padded = np.full((len(all_step_costs), max_len), np.nan)
            for i, s in enumerate(all_step_costs):
                padded[i, :len(s)] = s

            x = np.arange(max_len)
            mean_cost = np.nanmean(padded, axis=0)
            std_cost = np.nanstd(padded, axis=0)

            kernel = np.ones(WINDOW) / WINDOW
            smooth = np.convolve(mean_cost, kernel, mode="same")

            ax_step.plot(x, smooth, color=color, label=label, linewidth=2.2, alpha=0.95)
            ax_step.fill_between(x, mean_cost - std_cost, mean_cost + std_cost,
                                 color=color, alpha=0.10)

            # Cumulative cost
            all_cum = []
            for e in subset:
                steps = []
                for r in range(1, 6):
                    steps.extend(e["per_round_steps"].get(r, []))
                all_cum.append(np.cumsum(steps))
            max_len_c = max(len(c) for c in all_cum)
            padded_c = np.full((len(all_cum), max_len_c), np.nan)
            for i, c in enumerate(all_cum):
                padded_c[i, :len(c)] = c
            mean_cum = np.nanmean(padded_c, axis=0)
            std_cum = np.nanstd(padded_c, axis=0)
            ax_cum.plot(np.arange(max_len_c), mean_cum, color=color, label=label,
                        linewidth=2.2, alpha=0.95)
            ax_cum.fill_between(np.arange(max_len_c), mean_cum - std_cum,
                                mean_cum + std_cum, color=color, alpha=0.10)

        # Round boundary lines
        for ax in [ax_step, ax_cum]:
            for r, pos in avg_round_end.items():
                ax.axvline(x=pos, color="#888", linestyle=":", alpha=0.5, linewidth=0.9)
            ax.set_xlim(0, global_max_steps)
            ax.set_ylim(bottom=0)
            ax.xaxis.set_major_locator(ticker.MaxNLocator(5, integer=True))
            ax.yaxis.set_major_locator(ticker.MaxNLocator(4))

        ax_step.set_title(GAME_LABELS[game], fontweight="bold", pad=8)
        if col == 0:
            ax_step.set_ylabel("Cost per step ($)")
        ax_step.set_xlabel("")
        ax_step.set_xticklabels([])
        ax_step.tick_params(axis="x", length=0)

        if col == 0:
            ax_cum.set_ylabel("Cumulative cost ($)")
        ax_cum.set_xlabel("Agent step")
        ax_cum.yaxis.set_major_formatter(ticker.FormatStrFormatter("$%.1f"))

    # Round labels on top row
    for col, game in enumerate(GAMES):
        ax_step = axes[0, col]
        round_end_positions = {r: [] for r in range(1, 6)}
        for e in rows:
            if e["game"] != game:
                continue
            offset = 0
            for r in range(1, 6):
                offset += len(e["per_round_steps"].get(r, []))
                round_end_positions[r].append(offset)

        ylim = ax_step.get_ylim()
        for r in range(1, 6):
            ps = round_end_positions[r]
            if ps:
                avg_pos = float(np.mean(ps))
                ax_step.text(avg_pos - 1.5, ylim[1] * 0.97, f"R{r}",
                             color="#444", fontweight="bold", va="top", ha="right")

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3,
               bbox_to_anchor=(0.5, 1.01), handlelength=2.5, columnspacing=2.0)

    paper_style.save_fig(fig, "compaction_cost_per_step", output_dir)
