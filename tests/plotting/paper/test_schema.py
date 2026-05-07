"""Schema constants + runtime dataclass behavior."""
from __future__ import annotations

import pytest

from plotting.paper import schema


def test_schema_version_is_1():
    assert schema.SCHEMA_VERSION == "1"


def test_required_run_fields():
    """The minimal mandatory keys per run record."""
    assert schema.REQUIRED_RUN_FIELDS == frozenset({
        "game", "target", "target_display", "seed", "n_rounds",
        "distances", "best_distance", "best_round",
        "evaluation_failed", "exit_status",
        "per_round_failures", "per_round_probes", "total_probe_count",
        "total_usage", "per_round_usage",
    })


def test_validate_payload_rejects_missing_run_field():
    bad = {
        "schema_version": "1", "model": "X", "model_slug": "x",
        "source_dir": "", "extracted_at": "", "n_runs": 0, "n_complete": 0,
        "summary": {}, "runs": [{"game": "huskybench"}],
    }
    with pytest.raises(schema.SchemaError, match="missing required field"):
        schema.validate_payload(bad)


def test_validate_payload_accepts_minimal_valid():
    good = {
        "schema_version": "1", "model": "X", "model_slug": "x",
        "source_dir": "", "extracted_at": "", "n_runs": 0, "n_complete": 0,
        "summary": {}, "runs": [],
    }
    schema.validate_payload(good)  # no exception
