# plotting/compaction/extract.py
"""Extract compaction-ablation results into per-condition JSONs.

Usage:
    uv run python -m plotting.compaction.extract \
        logs/compaction_pool_nocompact \
        --condition nocompact --model gpt-5
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from plotting.paper.extract import extract_pool
from plotting.paper.schema import validate_payload


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run_dir", type=Path)
    p.add_argument("--condition", required=True, choices=["nocompact", "compact", "compact_k1"])
    p.add_argument("--model", required=True)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--output-dir", type=Path,
                   default=Path("plotting/compaction/results"))
    args = p.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    payload = extract_pool(args.run_dir, model=args.model,
                           model_slug=f"{args.model}-{args.condition}",
                           workers=args.workers)
    payload["condition"] = args.condition  # extra top-level for compaction figs
    validate_payload(payload)  # base schema
    out = args.output_dir / f"{args.condition}.json"
    out.write_text(json.dumps(payload, indent=2))
    print(f"Written: {out} ({payload['n_runs']} runs)")


if __name__ == "__main__":
    main()
