# plotting/nl_summary/extract.py
"""Extract NL-observation ablation results into per-model JSONs.

Usage:
    uv run python -m plotting.nl_summary.extract \\
        logs/<nl_observation_pool_dir> \\
        --model "GPT-5.4-mini (NL)" --model-slug gpt-5.4-mini-nl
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
    p.add_argument("--model", required=True)
    p.add_argument("--model-slug", required=True)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--output-dir", type=Path,
                   default=Path("plotting/nl_summary/results"))
    args = p.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    out = args.output_dir / f"{args.model_slug}.json"
    existing: dict[str, dict] = {}
    if args.resume and out.exists():
        for r in json.loads(out.read_text()).get("runs", []):
            existing[f"{r['game']}/{r['target']}/seed{r['seed']}"] = r
    payload = extract_pool(args.run_dir, model=args.model,
                           model_slug=args.model_slug,
                           workers=args.workers, existing_runs=existing)
    validate_payload(payload)
    out.write_text(json.dumps(payload, indent=2))
    print(f"Written: {out} ({payload['n_runs']} runs)")


if __name__ == "__main__":
    main()
