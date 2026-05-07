# plotting/context_length/fig_compaction_histogram.py
"""Context-length distribution: raw vs S1-compacted, with S3 cost-savings curve.

Overlays two histograms (raw and after S1 k=3 observation compaction) and
plots the residual input-cost savings that S3 (max_context_chars) would
achieve *on top of* S1.
"""
from __future__ import annotations

import json
import glob
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

from plotting import paper_style

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
POOL_DIR = REPO_ROOT / "logs_keep" / "gpt5_full_pool_nocompact_20260426_225721"

CHARS_PER_TOKEN = 3.5
INPUT_COST_PER_TOKEN = 1.25 / 1_000_000
COMPACT_THRESHOLD = 500
K = 3  # keep_recent_observations window

# Import the real summariser so results match production
sys.path.insert(0, str(REPO_ROOT))
from codeclash.agents.minisweagent import ClashAgent  # noqa: E402


def _collect_raw_and_s1() -> tuple[np.ndarray, np.ndarray]:
    """Return (raw_chars, s1_chars) arrays — one entry per API call."""
    raw_list: list[float] = []
    s1_list: list[float] = []

    for traj_path in sorted(glob.glob(
            str(POOL_DIR / "**" / "*.traj.json"), recursive=True)):
        with open(traj_path) as f:
            t = json.load(f)
        msgs = t["messages"]

        for j, m in enumerate(msgs):
            if m["role"] != "assistant":
                continue
            u = m.get("extra", {}).get("response", {}).get("usage", {})
            pt = u.get("prompt_tokens", 0)
            if pt <= 0:
                continue

            context = msgs[:j]
            raw_total = sum(len(c.get("content", "") or "") for c in context)
            raw_list.append(raw_total)

            # Simulate S1 (k=K)
            obs_idx = [i for i, c in enumerate(context)
                       if c["role"] == "user" and i > 1]
            if len(obs_idx) > K:
                to_compact = set(obs_idx[:-K])
                s1_total = 0
                for i, c in enumerate(context):
                    content = c.get("content", "") or ""
                    if i in to_compact and len(content) > COMPACT_THRESHOLD:
                        s1_total += len(
                            ClashAgent._summarize_observation(content))
                    else:
                        s1_total += len(content)
            else:
                s1_total = raw_total
            s1_list.append(s1_total)

    return np.array(raw_list), np.array(s1_list)


def _cost_savings(chars: np.ndarray, cap_points_chars: np.ndarray) -> np.ndarray:
    """Cumulative input $ saved if context were capped at each point."""
    savings = np.empty(len(cap_points_chars))
    for i, cap in enumerate(cap_points_chars):
        cap_tok = cap / CHARS_PER_TOKEN
        tok = chars / CHARS_PER_TOKEN
        excess = np.maximum(tok - cap_tok, 0)
        savings[i] = excess.sum() * INPUT_COST_PER_TOKEN
    return savings


def render(output_dir: str | Path = "figures/context_length") -> None:
    paper_style.setup_style()

    raw, s1 = _collect_raw_and_s1()
    raw_k, s1_k = raw / 1000, s1 / 1000
    print(f"  API calls: {len(raw)}")
    for tag, arr in [("Raw", raw_k), ("S1(k=3)", s1_k)]:
        print(f"    {tag}: median={np.median(arr):.0f}K  "
              f"p90={np.percentile(arr, 90):.0f}K  "
              f"p95={np.percentile(arr, 95):.0f}K  "
              f"max={arr.max():.0f}K")

    # Colors from OKABE_ITO
    raw_color = paper_style.OKABE_ITO[5]     # vermillion
    raw_edge = paper_style.darker(paper_style.OKABE_ITO[5])
    s1_color = paper_style.OKABE_ITO[2]      # bluish green
    s1_edge = paper_style.darker(paper_style.OKABE_ITO[2])
    savings_color = paper_style.NEUTRAL_GREY

    BIN_W = 5
    bins = np.arange(0, 145, BIN_W)

    fig, ax = plt.subplots(figsize=(8.5, 4.8))

    # Raw histogram (background, lighter)
    ax.hist(raw_k, bins=bins,
            color=raw_color, alpha=0.55, edgecolor=raw_edge, linewidth=0.5,
            label="No compaction")

    # S1 histogram (foreground)
    ax.hist(s1_k, bins=bins,
            color=s1_color, alpha=0.55, edgecolor=s1_edge, linewidth=0.5,
            label="After observation summary ($k$=3)")

    ax.set_xlabel("Context length (K chars)")
    ax.set_ylabel("API calls")
    ax.set_xlim(0, 140)
    ax.yaxis.set_major_locator(ticker.MaxNLocator(5, integer=True))
    ax.xaxis.set_major_locator(ticker.MultipleLocator(20))

    # Median lines
    med_raw = float(np.median(raw_k))
    med_s1 = float(np.median(s1_k))
    ax.axvline(med_raw, color=raw_edge, ls="--", lw=1.3, alpha=0.75,
               label=f"median = {med_raw:.0f}K (raw)")
    ax.axvline(med_s1, color=s1_edge, ls="--", lw=1.3, alpha=0.75,
               label=f"median = {med_s1:.0f}K (summarized)")

    # Arrow between medians
    ylim_top = ax.get_ylim()[1]
    ax.annotate("", xy=(med_s1, ylim_top * 0.92),
                xytext=(med_raw, ylim_top * 0.92),
                arrowprops=dict(arrowstyle="<->", color="#444", lw=1.0))
    ax.text((med_raw + med_s1) / 2, ylim_top * 0.95,
            f"$-${med_raw - med_s1:.0f}K",
            ha="center", va="bottom", color="#444")

    # Secondary axis: S3 cost savings after S1
    cap_k = np.arange(0, 145, 2.5)
    cap_chars = cap_k * 1000
    sav = _cost_savings(s1, cap_chars)

    ax2 = ax.twinx()
    ax2.plot(cap_k, sav, color=savings_color, lw=2.4, alpha=0.85,
             label="Context-cap savings (after summary)")
    ax2.set_ylabel("Residual context-cap savings (\\$)", color="#555555")
    ax2.tick_params(axis="y", colors="#555555")
    ax2.spines["right"].set_visible(True)
    ax2.spines["right"].set_color("#555555")
    ax2.spines["right"].set_linewidth(0.8)
    ax2.spines["top"].set_visible(False)

    # Highlight knee region (50K–70K)
    knee_mask = (cap_k >= 50) & (cap_k <= 70)
    ax2.fill_between(cap_k[knee_mask], 0, sav[knee_mask],
                     color=savings_color, alpha=0.10)

    # Annotated dots on the savings curve
    label_positions = [
        (50, 95, 16),
        (60, 95, 10),
        (70, 95,  4),
    ]
    for ref, tx, ty in label_positions:
        idx = int(np.argmin(np.abs(cap_k - ref)))
        s = sav[idx]
        clipped = int((s1 > ref * 1000).sum())
        pct = 100 * clipped / len(s1)
        emph = (ref == 60)
        ax2.plot(ref, s, "o",
                 ms=7 if emph else 5,
                 mfc="#333" if emph else "#888",
                 mec="white", mew=1.5, zorder=5)
        ax2.annotate(
            f"{ref}K · \\${s:.0f} · {pct:.0f}%",
            xy=(ref, s), xytext=(tx, ty),
            fontweight="bold" if emph else "normal",
            arrowprops=dict(arrowstyle="->", color="#999", lw=0.8,
                            shrinkA=0, shrinkB=4),
        )

    # Combined legend
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper right")

    fig.tight_layout()
    paper_style.save_fig(fig, "context_length_compaction_histogram", output_dir)

    # Console table
    print("\n  S3 savings (after S1 k=3) by max_context_chars cap:")
    for ref in [30, 40, 50, 60, 70, 80, 90, 100, 120]:
        idx = int(np.argmin(np.abs(cap_k - ref)))
        clipped = int((s1 > ref * 1000).sum())
        pct = 100 * clipped / len(s1)
        print(f"    cap={ref:>4d}K: ${sav[idx]:>5.1f} saved, "
              f"{clipped:>4d} calls clipped ({pct:.1f}%)")
