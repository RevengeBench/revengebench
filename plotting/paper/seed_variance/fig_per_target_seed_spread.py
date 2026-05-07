"""Per-target dotplot: one dot per seed, x = target rank by mean bri, y = bri.

Fifteen columns, five dots each (one per seed). Targets sorted left → right by
mean improvement, so an "easier" target sits on the left and a "harder" one
on the right. A black bar marks the mean. Tight clusters = low seed noise;
wide spreads = high seed noise.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from plotting import paper_style
from plotting.paper.seed_variance.metrics import best_improvement_pct
from plotting.paper.seed_variance.multi_seed_loader import MultiSeedPool


def render(pools: list[MultiSeedPool], output_dir: Path | str) -> None:
    paper_style.setup_style()
    output_dir = Path(output_dir)
    for pool in pools:
        for game_name, game in pool.games.items():
            target_means: list[tuple[float, list[float]]] = []
            for tss in game.targets.values():
                bris = [best_improvement_pct(sr) for sr in tss.runs]
                bris = [v for v in bris if v is not None]
                mean = float(np.mean(bris)) if bris else 0.0
                target_means.append((mean, bris))
            target_means.sort(key=lambda x: x[0], reverse=True)

            all_bri = [v for _, vs in target_means for v in vs]
            pop_mean = float(np.mean(all_bri)) if all_bri else 0.0

            fig, ax = plt.subplots(figsize=(7.5, 3.2))
            ax.axhline(
                pop_mean,
                color=paper_style.NEUTRAL_GREY,
                linewidth=0.8,
                linestyle="--",
                zorder=1,
                label=f"population mean ({pop_mean:.1f}%)",
            )
            for x, (mean, bris) in enumerate(target_means):
                if bris:
                    # range whisker (light, behind the dots)
                    ax.plot(
                        [x, x],
                        [min(bris), max(bris)],
                        color=paper_style.OKABE_ITO[0],
                        alpha=0.25,
                        linewidth=1.0,
                        zorder=2,
                    )
                    ax.scatter(
                        [x] * len(bris),
                        bris,
                        s=18,
                        alpha=0.75,
                        color=paper_style.OKABE_ITO[0],
                        zorder=3,
                    )
                ax.plot(
                    [x - 0.32, x + 0.32],
                    [mean, mean],
                    color="black",
                    linewidth=1.4,
                    zorder=4,
                )
            ax.set_xlabel("Target (sorted by mean improvement; 1 = easiest)")
            ax.set_ylabel("Best improvement over round 0 (%)")
            ax.set_title(f"Per-target seed spread on {game_name}")
            ax.set_xticks(range(len(target_means)))
            ax.set_xticklabels(
                [f"Target {i + 1}" for i in range(len(target_means))],
                rotation=45,
                ha="right",
                fontsize=8,
            )
            ax.set_ylim(bottom=0)
            ax.legend(loc="upper right", fontsize=8)
            paper_style.save_fig(
                fig,
                f"per_target_seed_spread_{game_name.lower()}",
                output_dir=output_dir,
            )
