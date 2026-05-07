"""Stable JSON contract between extractor (Stage 1) and plot_all (Stage 2)."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

SCHEMA_VERSION = "1"

REQUIRED_RUN_FIELDS = frozenset({
    "game", "target", "target_display", "seed", "n_rounds",
    "distances", "best_distance", "best_round",
    "evaluation_failed", "exit_status",
    "per_round_failures", "per_round_probes", "total_probe_count",
    "total_usage", "per_round_usage",
})

# Optional fields (extractor populates when available; figures skip absent values).
OPTIONAL_RUN_FIELDS = frozenset({
    "per_round_probe_failures", "total_probe_attempts",
    "per_round_sim_distances", "per_round_sim_distance_stds",
})

REQUIRED_TOP_FIELDS = frozenset({
    "schema_version", "model", "model_slug", "source_dir", "extracted_at",
    "n_runs", "n_complete", "summary", "runs",
})

# Optional top-level fields written by ablation extractors that need a tag
# beyond the model identity. `validate_payload` accepts any extra top-level
# keys, but listing them here documents the shape and gives plotters a
# canonical name to look up.
#   - condition: str (compaction/extract.py — "nocompact" | "compact" | "compact_k1")
OPTIONAL_TOP_FIELDS = frozenset({
    "condition",
})

# Game name canonicalization — used by data_loader to title-case game keys.
GAME_DISPLAY_NAME: dict[str, str] = {
    "battlesnake": "BattleSnake", "halite": "Halite", "huskybench": "HuskyBench",
    "robocode": "Robocode", "robotrumble": "RobotRumble",
}


class SchemaError(ValueError):
    """Raised when a payload violates the schema."""


def validate_payload(payload: dict) -> None:
    """Raise SchemaError if payload is missing required fields."""
    missing_top = REQUIRED_TOP_FIELDS - payload.keys()
    if missing_top:
        raise SchemaError(f"missing required field(s) at top level: {sorted(missing_top)}")
    if payload["schema_version"] != SCHEMA_VERSION:
        raise SchemaError(
            f"schema_version mismatch: got {payload['schema_version']!r}, "
            f"expected {SCHEMA_VERSION!r}"
        )
    for i, run in enumerate(payload["runs"]):
        missing = REQUIRED_RUN_FIELDS - run.keys()
        if missing:
            raise SchemaError(
                f"runs[{i}] missing required field(s): {sorted(missing)}"
            )


@dataclass(frozen=True)
class TargetRun:
    """In-memory representation of one (game, target, seed) run."""
    game: str
    target: str
    target_display: str
    seed: int | None
    n_rounds: int
    # `distances` values may be None (round produced no measurable submission).
    distances: dict[int, float | None]
    evaluation_failed: dict[int, bool]
    exit_status: dict[int, str]
    per_round_failures: dict[int, dict[str, bool]]
    per_round_probes: dict[int, int]
    total_probe_count: int
    total_usage: dict[str, float]
    per_round_usage: dict[int, dict[str, float]]
    best_distance: float | None
    best_round: int | None
    # Optional fields. Always present as attributes; values may be None.
    per_round_probe_failures: dict[int, int] | None = None
    total_probe_attempts: int | None = None
    per_round_sim_distances: dict[int, list[float]] | None = None
    per_round_sim_distance_stds: dict[int, float] | None = None

    def submitted(self, rnd: int) -> bool:
        d = self.distances.get(rnd)
        return d is not None and not self.evaluation_failed.get(rnd, False)

    def first_submission_round(self) -> int | None:
        for r in range(1, self.n_rounds + 1):
            if self.submitted(r):
                return r
        return None

    def best_distance_rounds_1_to_n(self) -> float | None:
        cands = [self.distances[r] for r in range(1, self.n_rounds + 1) if self.submitted(r)]
        # `submitted()` already filters out None entries.
        return min(cands) if cands else None


@dataclass(frozen=True)
class GamePool:
    model: str
    game: str
    runs: list[TargetRun]


@dataclass(frozen=True)
class Pool:
    model: str
    model_slug: str
    source_dir: Path
    games: dict[str, GamePool] = field(default_factory=dict)
