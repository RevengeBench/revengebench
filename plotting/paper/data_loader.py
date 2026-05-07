# plotting/paper/data_loader.py
"""Load Stage-1 JSONs into typed Pool/GamePool/TargetRun objects."""
from __future__ import annotations

import json
from pathlib import Path

from plotting.paper.schema import (
    GAME_DISPLAY_NAME, GamePool, Pool, SchemaError, TargetRun, validate_payload,
)


def _coerce_int_keys(d: dict, value_cast=lambda v: v) -> dict:
    return {int(k): value_cast(v) for k, v in (d or {}).items()}


def _normalize_distances(rec_distances) -> dict[int, float | None]:
    """Accept either the new dict-by-string-key form or the upstream list-of-dicts form
    (entries like {'round': 3, 'distance': 0.4 | null}). Returns dict[int, float | None]."""
    if isinstance(rec_distances, dict):
        return {int(k): (None if v is None else float(v)) for k, v in rec_distances.items()}
    out: dict[int, float | None] = {}
    for entry in rec_distances or []:
        out[int(entry["round"])] = (
            None if entry.get("distance") is None else float(entry["distance"])
        )
    return out


def _build_run(rec: dict) -> TargetRun:
    pf_raw = rec.get("per_round_probe_failures")
    sim_raw = rec.get("per_round_sim_distances")
    sim_std_raw = rec.get("per_round_sim_distance_stds")
    return TargetRun(
        game=rec["game"], target=rec["target"], target_display=rec["target_display"],
        seed=rec["seed"], n_rounds=int(rec["n_rounds"]),
        distances=_normalize_distances(rec["distances"]),
        evaluation_failed=_coerce_int_keys(rec["evaluation_failed"], bool),
        exit_status=_coerce_int_keys(rec["exit_status"], str),
        per_round_failures=_coerce_int_keys(rec["per_round_failures"], dict),
        per_round_probes=_coerce_int_keys(rec["per_round_probes"], int),
        total_probe_count=int(rec["total_probe_count"]),
        total_usage=dict(rec["total_usage"]),
        per_round_usage=_coerce_int_keys(rec["per_round_usage"], dict),
        best_distance=rec["best_distance"], best_round=rec["best_round"],
        per_round_probe_failures=(_coerce_int_keys(pf_raw, int) if pf_raw else None),
        total_probe_attempts=rec.get("total_probe_attempts"),
        per_round_sim_distances=(_coerce_int_keys(sim_raw, list) if sim_raw else None),
        per_round_sim_distance_stds=(_coerce_int_keys(sim_std_raw, float) if sim_std_raw else None),
    )


def load_pool(json_path: Path | str) -> Pool:
    """Read a Stage-1 JSON and return a typed Pool."""
    json_path = Path(json_path)
    payload = json.loads(json_path.read_text())
    validate_payload(payload)
    runs_by_game: dict[str, list[TargetRun]] = {}
    for rec in payload["runs"]:
        game_display = GAME_DISPLAY_NAME.get(rec["game"].lower(), rec["game"])
        runs_by_game.setdefault(game_display, []).append(_build_run(rec))
    games = {
        g: GamePool(model=payload["model"], game=g, runs=runs)
        for g, runs in runs_by_game.items()
    }
    return Pool(model=payload["model"], model_slug=payload["model_slug"],
                source_dir=Path(payload["source_dir"]), games=games)
