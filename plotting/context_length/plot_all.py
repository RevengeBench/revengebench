# plotting/context_length/plot_all.py
"""Render all context-length figures.

Usage:
    python -m plotting.context_length.plot_all
"""
from __future__ import annotations

from plotting.context_length import fig_cost_histogram, fig_compaction_histogram


def main() -> None:
    print("Generating context-length figures...")
    fig_cost_histogram.render()
    fig_compaction_histogram.render()
    print("\nDone.")


if __name__ == "__main__":
    main()
