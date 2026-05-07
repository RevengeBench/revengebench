# plotting/context_length/fig_cost_histogram.py
"""Histogram of per-API-call context length (GPT-5, no compaction).

Shows the distribution of prompt tokens per API call averaged over two
independent runs (Apr 16 and Apr 26), with a cumulative cost curve on
the right y-axis.  ±1 s.d. shaded bands show inter-run variability.
"""
from __future__ import annotations

import json
import glob
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

from plotting import paper_style

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
LOGS_ROOT = REPO_ROOT / "logs_keep"

POOL_DIRS = [
    LOGS_ROOT / "gpt5_full_pool_nocompact_20260416_083632",
    LOGS_ROOT / "gpt5_full_pool_nocompact_20260426_225721",
]

# GPT-5 pricing (per token)
INPUT_COST_PER_TOKEN = 1.25 / 1e6    # $1.25 per 1M input tokens

# Empirical chars/token ratio
CHARS_PER_TOKEN = 3.5

# Bins
BIN_WIDTH = 5  # 5K chars
BINS = np.arange(0, 170, BIN_WIDTH)
BIN_CENTERS = (BINS[:-1] + BINS[1:]) / 2


def _collect_usage(pool_dir: Path):
    """Collect prompt tokens and per-call cost from one run."""
    prompt_tokens: list[int] = []
    per_call_cost: list[float] = []
    for traj_path in sorted(glob.glob(
            str(pool_dir / "**" / "players" / "learner" / "*.traj.json"),
            recursive=True)):
        with open(traj_path) as f:
            t = json.load(f)
        for m in t["messages"]:
            if m.get("role") != "assistant" or "extra" not in m:
                continue
            u = m["extra"].get("response", {}).get("usage", {})
            pt = u.get("prompt_tokens", 0)
            if pt > 0:
                prompt_tokens.append(pt)
                per_call_cost.append(pt * INPUT_COST_PER_TOKEN)
    return np.array(prompt_tokens), np.array(per_call_cost)


def _bin_one_run(pool_dir: Path):
    """Return histogram counts and cumulative cost arrays for one run."""
    tokens, costs = _collect_usage(pool_dir)
    chars_k = tokens * CHARS_PER_TOKEN / 1000
    counts, _ = np.histogram(chars_k, bins=BINS)

    bin_idx = np.digitize(chars_k, BINS) - 1
    bin_costs = np.zeros(len(BINS) - 1)
    for i, c in zip(bin_idx, costs):
        if 0 <= i < len(bin_costs):
            bin_costs[i] += c
    cum_cost = np.cumsum(bin_costs)

    total_cost = float(costs.sum())
    print(f"  {pool_dir.name}: {len(tokens)} calls, ${total_cost:.2f}")
    return counts, cum_cost, total_cost


def render(output_dir: str | Path = "figures/context_length") -> None:
    paper_style.setup_style()

    print("Loading runs...")
    all_counts, all_cum, all_totals = [], [], []
    for d in POOL_DIRS:
        counts, cum, total = _bin_one_run(d)
        all_counts.append(counts)
        all_cum.append(cum)
        all_totals.append(total)

    mean_counts = np.mean(all_counts, axis=0)
    std_counts = np.std(all_counts, axis=0)
    mean_cum = np.mean(all_cum, axis=0)
    std_cum = np.std(all_cum, axis=0)
    mean_total = np.mean(all_totals)
    print(f"  Mean total cost: ${mean_total:.2f}")

    # Colors from OKABE_ITO
    bar_color = paper_style.OKABE_ITO[5]   # vermillion
    bar_edge = paper_style.darker(paper_style.OKABE_ITO[5])
    line_color = paper_style.OKABE_ITO[0]  # blue

    fig, ax1 = plt.subplots(figsize=(5.5, 3.0))

    # Left axis: mean histogram with ±1σ error bars
    ax1.bar(BIN_CENTERS, mean_counts, width=BIN_WIDTH * 0.92,
            color=bar_color, alpha=0.65, edgecolor=bar_edge, linewidth=0.4,
            yerr=std_counts, error_kw=dict(ecolor=bar_edge, capsize=2,
                                           capthick=0.8, linewidth=0.8),
            label="API calls (mean ± 1 s.d.)")

    ax1.set_xlabel("Context length (K chars)")
    ax1.set_ylabel("API calls", color=bar_edge)
    ax1.set_xlim(0, 160)
    ax1.yaxis.set_major_locator(ticker.MaxNLocator(5, integer=True))
    ax1.xaxis.set_major_locator(ticker.MultipleLocator(20))
    ax1.tick_params(axis="y", colors=bar_edge)
    ax1.spines["right"].set_visible(False)

    # Right axis: mean cumulative cost with ±1σ band
    ax2 = ax1.twinx()
    ax2.spines["top"].set_visible(False)

    ax2.plot(BIN_CENTERS, mean_cum, color=line_color, linewidth=2.2,
             zorder=5, label="Cumulative input cost (mean)")
    ax2.fill_between(BIN_CENTERS,
                     np.maximum(mean_cum - std_cum, 0),
                     mean_cum + std_cum,
                     color=line_color, alpha=0.10, linewidth=0)

    ax2.set_ylabel("Cumulative input cost (\\$)", color=line_color)
    ax2.tick_params(axis="y", colors=line_color)
    ax2.set_ylim(0, mean_total * 1.08)
    ax2.yaxis.set_major_formatter(ticker.FormatStrFormatter("$%.0f"))

    # Combined legend
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="center right")

    fig.tight_layout()
    paper_style.save_fig(fig, "context_length_cost_histogram", output_dir)
