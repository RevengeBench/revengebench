# plotting/probe_ablation/extract.py
"""Extract no-probe ablation results into JSONs using the unified extractor."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from plotting.paper.extract import extract_pool
from plotting.paper.schema import validate_payload

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[1]
DEFAULT_OUTPUT = SCRIPT_DIR / "results"

MODELS = {
    "gpt-5-no-probe":         ("GPT-5 (no probe)",         "gpt5_no_probe_20260502_125147"),
    "gpt-5.4-mini-no-probe":  ("GPT-5.4-mini (no probe)",  "gpt54_mini_no_probe_20260502_125147"),
    "grok-4.1-fast-no-probe": ("Grok-4.1-fast (no probe)", "grok41_fast_full_pool_20260502_125147"),
}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--logs-dir", type=Path,
                   default=REPO_ROOT / "logs_keep" / "no_probe")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = p.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    for slug, (display, log_dir) in MODELS.items():
        run_dir = args.logs_dir / log_dir
        if not run_dir.exists():
            print(f"SKIP: {slug} — {run_dir} not found")
            continue
        out = args.output_dir / f"{slug}.json"
        existing: dict[str, dict] = {}
        if args.resume and out.exists():
            for r in json.loads(out.read_text()).get("runs", []):
                existing[f"{r['game']}/{r['target']}/seed{r['seed']}"] = r
        payload = extract_pool(run_dir, model=display, model_slug=slug,
                               workers=args.workers, existing_runs=existing)
        validate_payload(payload)
        out.write_text(json.dumps(payload, indent=2))
        print(f"Written: {out} ({payload['n_runs']} runs)")


if __name__ == "__main__":
    main()
