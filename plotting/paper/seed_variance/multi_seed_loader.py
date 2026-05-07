# plotting/paper/seed_variance/multi_seed_loader.py
"""Load multiple per-model seeded JSONs and bucket runs by (game, target, seed)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from plotting.paper.schema import GAME_DISPLAY_NAME, validate_payload


@dataclass(frozen=True)
class SeedRun:
    model: str
    game: str
    target: str
    target_display: str
    seed: int
    distance_history: dict[int, float]
    sim_distances: dict[int, list[float]] | None
    n_rounds: int
    best_distance: float | None


@dataclass(frozen=True)
class TargetSeedSet:
    game: str
    target: str
    runs: list[SeedRun]              # one per seed


@dataclass(frozen=True)
class GameMultiSeed:
    model: str
    game: str
    targets: dict[str, TargetSeedSet]  # keyed by target hash


@dataclass(frozen=True)
class MultiSeedPool:
    model: str
    games: dict[str, GameMultiSeed] = field(default_factory=dict)
    model_slug: str = ""


def load_multi_seed(json_paths: list[Path]) -> list[MultiSeedPool]:
    """Load N per-model JSONs and bucket each into (game, target, seed)."""
    pools: list[MultiSeedPool] = []
    for jp in json_paths:
        payload = json.loads(Path(jp).read_text())
        validate_payload(payload)
        # Group runs by (game_display, target).
        by_game: dict[str, dict[str, list[SeedRun]]] = {}
        for rec in payload["runs"]:
            if rec["seed"] is None:
                continue  # not a seeded record; skip
            game_display = GAME_DISPLAY_NAME.get(rec["game"].lower(), rec["game"])
            by_game.setdefault(game_display, {}).setdefault(rec["target"], []).append(
                SeedRun(
                    model=payload["model"],
                    game=game_display, target=rec["target"],
                    target_display=rec["target_display"], seed=int(rec["seed"]),
                    distance_history={
                        int(k): float(v)
                        for k, v in rec["distances"].items()
                        if v is not None
                    },
                    sim_distances=(
                        {int(k): list(v) for k, v in rec["per_round_sim_distances"].items()}
                        if rec.get("per_round_sim_distances") else None
                    ),
                    n_rounds=int(rec["n_rounds"]),
                    best_distance=rec["best_distance"],
                )
            )
        games = {
            g: GameMultiSeed(model=payload["model"], game=g, targets={
                tgt: TargetSeedSet(game=g, target=tgt, runs=sorted(rs, key=lambda r: r.seed))
                for tgt, rs in tgts.items()
            })
            for g, tgts in by_game.items()
        }
        pools.append(MultiSeedPool(
            model=payload["model"],
            games=games,
            model_slug=payload.get("model_slug", ""),
        ))
    return pools
