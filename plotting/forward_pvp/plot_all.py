# plotting/forward_pvp/plot_all.py
"""Render all forward PvP figures.

Usage:
    python -m plotting.forward_pvp.plot_all                     # all figures
    python -m plotting.forward_pvp.plot_all --model gpt-5       # single model only
    python -m plotting.forward_pvp.plot_all --cross-model-only  # cross-model figs only
"""
from __future__ import annotations

import argparse
from pathlib import Path

from plotting.forward_pvp import (
    fig_blind_vs_lift_scatter,
    fig_cdf_targets_beaten,
    fig_combined_pvp,
    fig_combined_winrate,
    fig_r1_lift_isolation,
    fig_per_model_winrate,
    fig_per_model_heatmap,
    fig_summary_bars,
)
from plotting.forward_pvp.data_loader import (
    MODELS, MODEL_SEED_DIRS, collect_all, collect_per_seed,
)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", type=str, action="append", default=None,
                   help="Restrict per-model figs to these models. Repeatable.")
    p.add_argument("--cross-model-only", action="store_true",
                   help="Only generate cross-model comparison figures.")
    p.add_argument("--per-model-only", action="store_true",
                   help="Only generate per-model figures.")
    p.add_argument("--output", type=Path,
                   default=Path("figures/opponent_intel_pvp_cross_model"),
                   help="Output dir for cross-model figures.")
    args = p.parse_args()

    if not args.per_model_only:
        print("Loading data from tournament logs (multi-seed)...")
        data, data_std = collect_all()
        per_seed = collect_per_seed()

        for model in MODELS:
            n = sum(len(data[model][g]) for g in ["battlesnake", "halite", "robocode", "robotrumble"])
            print(f"  {model}: {n} targets")

        print("\nGenerating cross-model figures...")
        fig_blind_vs_lift_scatter.render(data, args.output)
        fig_cdf_targets_beaten.render(data, per_seed, args.output)
        fig_r1_lift_isolation.render(data, data_std, args.output)
        fig_combined_pvp.render(data, args.output)
        fig_combined_winrate.render()
        fig_summary_bars.main()
        print(f"Cross-model figures saved to {args.output}/")

    if not args.cross_model_only:
        models = args.model if args.model else list(MODEL_SEED_DIRS.keys())
        print("\nGenerating per-model figures...")
        for model in models:
            if model not in MODEL_SEED_DIRS:
                print(f"  Unknown model: {model}, skipping")
                continue
            fig_per_model_winrate.render(model)
            fig_per_model_heatmap.render(model)

    print("\nDone.")


if __name__ == "__main__":
    main()
