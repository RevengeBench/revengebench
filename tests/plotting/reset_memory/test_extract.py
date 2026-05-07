"""Smoke test for plotting.reset_memory.extract.

Reuses the synthetic-log fixtures from tests/plotting/conftest.py
to confirm the wrapper writes a schema-valid JSON to the configured
output directory. Does not assert on log shape — extract_pool itself is
tested in tests/plotting/paper/test_extract.py.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from plotting.reset_memory.extract import main as reset_extract_main


pytest.importorskip("plotting.paper.extract")  # ensures unified pipeline present


def test_reset_memory_extract_writes_schema_valid_json(
    tmp_path: Path,
    make_new_layout,  # fixture from tests/plotting/conftest.py
):
    # `make_new_layout` builds the run_dir under its own pytest-managed tmp_path;
    # the caller controls only model/games/seeds.
    run_dir = make_new_layout(model="gpt-5")
    out_dir = tmp_path / "out"

    reset_extract_main([
        str(run_dir),
        "--model", "GPT-5 (reset)",
        "--model-slug", "gpt-5-reset",
        "--output-dir", str(out_dir),
        "--workers", "1",
    ])

    json_path = out_dir / "gpt-5-reset.json"
    assert json_path.exists(), f"expected {json_path} to be written"
    payload = json.loads(json_path.read_text())
    # The unified schema requires these top-level fields:
    for key in ("schema_version", "model", "model_slug", "runs", "summary"):
        assert key in payload, f"missing required field {key}"
    assert payload["model_slug"] == "gpt-5-reset"
