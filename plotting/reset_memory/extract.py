"""Reset-memory ablation extractor.

Thin CLI wrapper around plotting.paper.extract.extract_pool. Writes
per-model JSON to plotting/reset_memory/results/<slug>.json that the
reset_memory plotters read.

Usage:
    uv run python -m plotting.reset_memory.extract \\
        logs/<reset_memory_pool_dir> \\
        --model "GPT-5 (reset)" --model-slug gpt-5-reset

See plotting/paper/README.md for the JSON contract.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from plotting.paper.extract import extract_pool
from plotting.paper.schema import validate_payload


DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent / "results"


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run_dir", type=Path,
                   help="Pool log directory (e.g. logs/<model>_reset_pool_...)")
    p.add_argument("--model", required=True,
                   help="Display name; must match plotting.paper_style.MODEL_DISPLAY_NAMES")
    p.add_argument("--model-slug", required=True,
                   help="Slug for the output filename: <slug>.json")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--resume", action="store_true",
                   help="Re-use existing JSON's run records keyed by (game, target, seed)")
    p.add_argument("--with-sim-distances", action="store_true",
                   help="Walk rounds/round_*.tar.gz for per-sim distances "
                        "(slow; +~4min per pool). Only for seed_variance figures.")
    p.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = p.parse_args(argv)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    out = args.output_dir / f"{args.model_slug}.json"

    existing: dict[str, dict] = {}
    if args.resume and out.exists():
        for r in json.loads(out.read_text()).get("runs", []):
            existing[f"{r['game']}/{r['target']}/seed{r['seed']}"] = r

    payload = extract_pool(
        args.run_dir,
        model=args.model,
        model_slug=args.model_slug,
        workers=args.workers,
        with_sim_distances=args.with_sim_distances,
        existing_runs=existing,
    )
    validate_payload(payload)
    out.write_text(json.dumps(payload, indent=2))
    print(f"Written: {out} ({payload['n_runs']} runs)")


if __name__ == "__main__":
    main()
