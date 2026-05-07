# plotting/compaction/plot_all.py
"""Render all history-compaction figures.

Usage:
    python -m plotting.compaction.plot_all
"""
from __future__ import annotations

from plotting.compaction.data_loader import load_all
from plotting.compaction import (
    fig_cost_per_step,
    fig_distance_over_rounds,
)


def main() -> None:
    print("Loading compaction ablation data...")
    rows = load_all()
    print(f"  {len(rows)} runs loaded")

    print("\nGenerating figures...")
    fig_cost_per_step.render(rows)
    fig_distance_over_rounds.render(rows)
    print("\nDone.")


if __name__ == "__main__":
    main()
