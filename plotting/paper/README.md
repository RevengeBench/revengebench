# `plotting/paper/` — paper-figure pipeline

Two-stage pipeline that turns pool log directories into the figures that go into the paper.

```
[ logs/<pool_dir> ]                                                  [ figures/paper/ ]
        │                                                                    ▲
        ▼                                                                    │
┌────────────────────┐    JSON      ┌────────────────────┐                   │
│  Stage 1:          │  per-model   │  Stage 2:          │   matplotlib      │
│  extract.py        │ ───────────► │  plot_all.py       │ ─────────────────►│
│  (slow, log-bound) │              │  (fast, JSON-only) │                   │
└────────────────────┘              └────────────────────┘                   │
        │                                                                    │
        └──► plotting/paper/results/<model_slug>.json (committed) ───────────┘
```

**The contract:** Stage 2 may only read the committed JSONs under `plotting/paper/results/`. Logs are *only* touched by Stage 1. Re-rendering after a style tweak is a 2-second JSON read, not a 5-minute log walk.

---

## Quick start

```bash
# Render every paper figure from the committed JSONs:
uv run python -m plotting.paper.plot_all \
    $(ls plotting/paper/results/*.json | sed 's|^|--result |' | xargs) \
    --output figures/paper

# Add a new model whose pool logs live under logs/foo_full_pool_…:
uv run python -m plotting.paper.extract \
    /path/to/logs/foo_full_pool_… \
    --model "Foo 1.0" --model-slug foo-1-0 --workers 4
# → writes plotting/paper/results/foo-1-0.json (≈100–500 KB)
# Commit that JSON; future plotting runs include the model.
```

---

## Stage 1 — Extraction (`extract.py`)

`extract.py` walks one pool log directory and emits one JSON per model. It handles two on-disk layouts transparently:

```
OLD: <run_dir>/<game>/target<hash>/metadata.json          (tournament.seed unset)
NEW: <run_dir>/<game>/target<hash>/seed<N>/metadata.json  (tournament.seed set)
```

Both come from `main.py:_get_target_subdir`. The extractor also reads:
- `players/learner/learner_r{N}.traj.json` — per-message LLM usage (cumulative across rounds; per-round costs are deltas between consecutive `r{N}` files).
- `tournament.log` (or `everything.log`) — for `Inline probe failed` line counts, attributed to rounds via the `Round N mean action distance` markers.
- `rounds/round_{R}.tar.gz/<R>/traces.json` — *only* with `--with-sim-distances` (~4 minutes per pool, walks every tarball). Used by the `seed_variance/` figures.

### CLI

```bash
uv run python -m plotting.paper.extract <run_dir> \
    --model "<display name>" \
    --model-slug "<slug>" \
    [--workers 4] \
    [--resume] \
    [--with-sim-distances] \
    [--output-dir plotting/paper/results]
```

- `--model` should match a key in `plotting/paper_style.py::MODEL_DISPLAY_NAMES` (otherwise legend labels and consistent colors are not guaranteed).
- `--model-slug` becomes the filename: `plotting/paper/results/<slug>.json`.
- `--resume` re-uses the existing JSON's run records for `(game, target, seed)` keys it already has, only extracting new ones. Use this when re-running with new logs added; **don't** use it when the schema or extraction logic has changed (do a clean re-extract instead).
- `--with-sim-distances` — only set this for pools whose `seed_variance` figures need per-simulation distance data. It walks every `rounds/round_*.tar.gz` and adds ~4 minutes of wall time per pool.

### Cost extraction

The extractor supports two cost shapes, in priority order:

1. **Per-message** — `messages[i].extra.response.usage.cost`. Summed across assistant messages in each cumulative trajectory file. This is what OpenRouter populates on every call. Calls where `usage.cost is None` count as `api_calls` but contribute 0 to the cost total.

2. **Tournament-level** — `info.model_stats.instance_cost`. Used when the per-message sum came back exactly 0.0. This is the sweagent-style harness convention: one number per trajectory file. Used by direct-API harnesses that don't log per-call cost.

Per-round costs are deltas between consecutive `r{N}` trajectories regardless of which shape is used. Both shapes are expected to be cumulative under this project's convention — verify by checking that consecutive `learner_rN.traj.json` files have monotonically non-decreasing total cost. (In this project's OpenRouter pools, `instance_cost` is always 0 because configs set `cost_tracking: ignore_errors`, so the per-message path runs and the fallback never fires; for non-OpenRouter pools the fallback is the standard path.)

No model-pricing fallback exists or is needed — every supported harness records cost in one of these two shapes.

### Proprietary-model handoff

When a model's logs live on a different machine (e.g., GPT-5 was run on a co-author's GPU box):

1. Run the extractor over there with the commands above.
2. Copy the resulting `<slug>.json` into this repo's `plotting/paper/results/`.
3. `git add` and commit. Stage 2 uses only JSONs, so plotting works without log access after the JSONs are committed.

---

## Stage 2 — Plotting (`plot_all.py`)

`plot_all.py` loads each per-model JSON via `data_loader.load_pool` (which validates schema and groups runs by game), then dispatches the 8 figure modules:

| Figure module | Output base name | What it shows |
|---|---|---|
| `fig_learning_curve` | `fig_learning_curve` | Mean action distance per round, faceted by game |
| `fig_improvement_per_game` | `fig_improvement_per_game` | % improvement over basis, grouped bars per (game, model) |
| `fig_improvement_aggregate` | `fig_improvement_aggregate` | Same metric aggregated across all games |
| `fig_failed_submissions` | `fig_failed_submissions` | eval_fail vs no_submit stacked grouped bars |
| `fig_probes_per_game` | `fig_probes_per_game` | Per-round probe counts, stacked bars |
| `fig_probe_failures` | `fig_probe_failures` | Per-round inline-probe-failure counts (silently skipped if no pool has parseable probe-failure log lines) |
| `fig_cost_breakdown` | `fig_cost_breakdown` | Input / reasoning / answer cost stacked bars |
| `fig_token_usage` | `fig_token_usage` | Same shape, in millions of tokens |

`paper_style.save_fig` writes both `.pdf` (vector for the paper) and `.png` (web preview) to the output directory.

### CLI

```bash
uv run python -m plotting.paper.plot_all \
    --result plotting/paper/results/<slug-a>.json \
    --result plotting/paper/results/<slug-b>.json \
    [...] \
    --output figures/paper
```

`--result` is repeatable; one entry per model. Models appear in the figures in the order listed.

### Seed-variance pipeline

The `seed_variance/` subpackage is a separate Stage 2 entry point that consumes JSONs which were extracted with `--with-sim-distances` and have `seed != null` records. It produces figures about cross-seed variance for a single model:

```bash
uv run python -m plotting.paper.seed_variance.plot_all \
    --result plotting/paper/results/gemma-4-31b-seeded.json \
    --output figures/paper/seed_variance
```

Currently only `gemma-4-31b-seeded.json` is in the right shape for this pipeline.

---

## JSON contract (`schema.py`)

The per-model JSON written by `extract_pool` is the contract between Stage 1 and Stage 2. **All paper figures must depend only on fields in this JSON; no figure may walk logs directly.**

Top-level fields (all required; see `schema.REQUIRED_TOP_FIELDS` and `schema.validate_payload`):

```json
{
  "schema_version": "1",
  "model": "DeepSeek v4 Flash",
  "model_slug": "deepseek-v4-flash",
  "source_dir": "/path/to/logs/<pool_dir>",
  "extracted_at": "2026-05-04T12:00:00+00:00",
  "n_runs": 75,
  "n_complete": 75,
  "summary": {
    "mean_best_distance": 0.146,
    "median_best_distance": 0.087,
    "total_cost_usd": 26.43,
    "total_tokens": 119932065,
    "mean_cost_per_run": 0.353
  },
  "runs": [ /* see below */ ]
}
```

Per-run record (each entry in `runs`; required fields enforced by `validate_payload`):

```json
{
  "game": "huskybench",
  "target": "target0787b4d66216",
  "target_display": "cs4-20250514",
  "seed": 42,                                 // null for old-layout (unseeded) runs
  "n_rounds": 5,
  "distances": {"0": 0.69, "1": 0.51, "2": null, "3": 0.30, "4": 0.25, "5": 0.23},
  "best_distance": 0.23,
  "best_round": 5,
  "evaluation_failed": {"1": false, "2": false, "3": false, "4": false, "5": false},
  "exit_status": {"1": "Submitted", "2": "Submitted", "3": "Submitted", "4": "Submitted", "5": "Submitted"},
  "per_round_failures": {"1": {"eval_fail": false, "no_submit": false}, ...},
  "per_round_probes": {"1": 15, "2": 10, ...},
  "total_probe_count": 62,
  "total_usage": {
    "prompt_tokens": 1676494, "completion_tokens": 124385,
    "reasoning_tokens": 58176, "answer_tokens": 66209,
    "api_calls": 76, "cost": 2.677
  },
  "per_round_usage": {"1": {"prompt_tokens": 200000, ...}, ...}
}
```

Optional fields (extractor populates when available; consumers must handle `null`):

- `per_round_probe_failures: {"1": int, ...}` — populated from `tournament.log`. `null` for older runs without the log lines.
- `total_probe_attempts: int` — same source.
- `per_round_sim_distances: {"1": [float, float, ...], ...}` — only when `--with-sim-distances` was passed.
- `per_round_sim_distance_stds: {"1": float, ...}` — same condition.

### A few invariants worth knowing

- **Round-keyed dicts use string keys** (JSON requirement). The data_loader (`_coerce_int_keys`) coerces them back to `int` on read.
- **`distances` may carry `null` for missing rounds** (a round that produced no measurable submission — see commit `e5be493`). Metrics and figures must skip `null` defensively. Non-finite values (`inf`/`nan`) are clamped to `1.0` (worst possible distance) by the extractor — semantically distinct from `null`.
- **`seed: null`** marks runs from the old layout (no `tournament.seed` was set in the YAML). The data_loader keeps these; figures that don't care about seeding ignore the value.
- **`distances` accepts both shapes on read.** The new shape is a string-keyed dict; the old upstream shape is `list[{"round": int, "distance": float|null}]`. `data_loader._normalize_distances` accepts either. The extractor only writes the dict shape.

---

## Conventions for new plots

### Adding a figure that uses the existing schema

1. Create `plotting/paper/fig_<name>.py` exposing one function:

   ```python
   def render(pools: list[Pool], output_dir: str | Path = "figures/paper") -> None:
   ```

   It receives a list of typed `Pool` objects (one per model, in the order the user supplied `--result` to `plot_all.py`). Each `Pool` has `.model`, `.model_slug`, and `.games: dict[str, GamePool]` keyed by display name (e.g. `"HuskyBench"`).

2. Use `paper_style` for ALL color, font, and layout decisions:

   - `paper_style.setup_style()` first, before any matplotlib calls.
   - `paper_style.model_color("Display Name")` for per-model lines/bars.
   - `paper_style.OKABE_ITO[i]` for condition/category colors (no model assignment needed).
   - `paper_style.GAME_ORDER` for consistent x-axis ordering.
   - `paper_style.FIGSIZE_GROUPED_BAR` / `FIGSIZE_LEARNING_CURVE` for size constants.
   - `paper_style.darker(hex, factor=0.7)` for derived edge colors.
   - `paper_style.save_fig(fig, "<save_name>", output_dir=output_dir)` — emits both PDF and PNG.

   **No inline hex colors anywhere** for model/condition/game colors. Neutral chrome (separator lines, neutral marker fills) at `#cccccc` / `#555555` is fine — those don't communicate data.

3. Compute all derived metrics from `plotting.paper.metrics`. If a needed pure function isn't there, add it (with a unit test in `tests/plotting/paper/test_metrics.py`) — don't compute statistics inline in `fig_*.py`.

4. Wire the new module into `plotting/paper/plot_all.py`:
   - Add it to the `from plotting.paper import (...)` import.
   - Add it to the `for mod in (...)` loop.

5. **No unit tests for figures.** They're verified visually by re-rendering with the committed JSONs. If you want assurance the function doesn't crash on edge cases (empty pool, pool with one game), exercise that in a metrics test instead.

### Adding data the JSON doesn't currently have

If your figure needs a field that's not in the schema today, you have to extend Stage 1, the schema, and the data_loader before the figure can read it. **This is the only path** — the figure must not walk logs directly. The order:

1. **Decide the JSON shape**: per-run scalar? round-keyed dict? list of per-call values?

   Document the new field in `schema.py`'s docstring near the run-record dataclass. Add it to `OPTIONAL_RUN_FIELDS` if it can be `null` for some pools (the usual case for new fields rolled out incrementally), or `REQUIRED_RUN_FIELDS` if every pool must have it (rare; only when it's structural).

2. **TDD a synthetic test** in `tests/plotting/paper/`. Build a synthetic log fixture (extend `conftest.py`'s `make_old_layout` / `make_new_layout` if you need new on-disk content) or write the new field directly into a metadata payload. Assert `parse_metadata` (or whichever `extract.py` function you're extending) populates the field correctly.

3. **Implement in `extract.py`.** The extractor is one file; per-run records are built by `parse_metadata(spec)` and decorated by `_extract_one(args)` (which is also where `extract_run_usage` / `extract_probe_failures` / `extract_sim_distances` get called). Add your new extraction step there.

4. **Update `TargetRun`** (the runtime dataclass in `schema.py`) to add the field as a typed attribute. If the field is optional, default to `None`.

5. **Update `data_loader._build_run`** to coerce/copy the new field from the JSON record into the `TargetRun`. Match the coercion pattern: `_coerce_int_keys` for round-keyed dicts, plain dict copy for nested structures, etc.

6. **Add a test** in `tests/plotting/paper/test_data_loader.py` that loads a JSON containing the new field and asserts the typed accessor works.

7. **Re-extract every pool** that should carry the new field. The extractor's `--resume` flag re-uses existing run records by `(game, target, seed)` key — so resuming an old JSON will *not* fill the new field for already-processed runs. Either drop the existing JSON and re-extract from scratch, or temporarily disable resume.

8. **Commit** the schema extension, extraction logic, loader update, and re-extracted JSONs together — they're a single semantic change.

For ablation modules (`compaction/`, `context_length/`, `probe_ablation/`, `nl_summary/`) that already have their own `extract.py` wrappers around `extract_pool`, the same pattern applies — those wrappers just delegate to `plotting.paper.extract.extract_pool`, so a schema extension automatically benefits them.

### Ablation extractors

Five sibling packages ship a thin CLI around `plotting.paper.extract.extract_pool` so each ablation's pool logs land in a colocated `results/` directory in the standard schema. They differ only in defaults (output dir, pre-set model registry) — the JSON payload is identical to what `plotting.paper.extract` writes, validated by `schema.validate_payload`.

| Module | Purpose | Notes |
|---|---|---|
| `plotting.bayesian_inference.extract` | Bayesian Program Inference ablation | Standard schema; one slug per pool. |
| `plotting.compaction.extract` | Compaction-condition ablation (`nocompact` / `compact` / `compact_k1`) | Adds optional top-level `condition` (see `schema.OPTIONAL_TOP_FIELDS`). |
| `plotting.nl_summary.extract` | NL-observation ablation | Standard schema; one slug per pool. |
| `plotting.probe_ablation.extract` | No-probe ablation | Batches three hardcoded pools from `logs_keep/no_probe/`. |
| `plotting.reset_memory.extract` | Reset-memory ablation | Standard schema; exposes `--with-sim-distances`. |

A separate `plotting.forward_pvp.extract` exists for the forward-PvP tournaments. It writes a different shape (per-(model, game, target, condition, round) win percentages parsed from `tournament.log`), so it is *not* a wrapper around `extract_pool`. Plotting under `plotting/forward_pvp/` reads the resulting `results/forward_pvp.json` only — there is no log-walking fallback at plot time.

### Things the schema deliberately does *not* capture

A few pieces of data live only in the raw logs because committing them would balloon JSON sizes:
- **Per-API-call prompt-token counts** (used by `compaction/fig_context_length_hist.py` and `context_length/fig_compaction_histogram.py`). Those figures walk `players/learner/*.traj.json` directly via `data_loader.collect_prompt_tokens` (the legacy pattern). Acceptable because those figures live in ablation modules whose source pools are local to one machine.
- **Per-round, per-step costs** (used by `compaction/fig_cost_per_step.py`). Same story; lazy-loaded via `data_loader.per_round_steps_for_run`.

If you add a paper-pipeline figure that needs per-call granularity, the right move is to add an opt-in extractor flag that emits a list field on each run (e.g. `per_call_prompt_tokens: list[int] | null`), gated behind a flag like `--with-sim-distances` is, and populate it only for the pools whose figures need it. Don't make the paper pipeline depend on log access.

---

## Pool log layout reference

```
<run_dir>/                                   # e.g. logs/deepseek_v4_flash_full_pool_…
├── benchmark_summary.json                   # pool-level summary (not consumed by extract.py)
├── <game>/                                  # battlesnake, halite, huskybench, robocode, robotrumble
│   ├── target<hash>/                        # 12+ hex chars
│   │   ├── metadata.json                    # OLD-layout: lives here (no tournament.seed)
│   │   └── seed<N>/                         # NEW-layout: lives in seed subdir (tournament.seed=N)
│   │       ├── metadata.json                # ← extract.parse_metadata reads this
│   │       ├── tournament.log               # ← extract.extract_probe_failures reads this
│   │       ├── everything.log               # ← (fallback for tournament.log)
│   │       ├── players/learner/learner_rN.traj.json   # ← extract.extract_run_usage walks these
│   │       └── rounds/round_R.tar.gz        # ← extract.extract_sim_distances reads <R>/traces.json inside
```

**Cumulative trajectories**: every `learner_rN.traj.json` contains every assistant message from rounds 1 through N, not just round N. `extract_run_usage` computes per-round usage as the delta between consecutive cumulative trajectories. The run total equals the highest-round cumulative directly. This is the project-wide convention; do not assume otherwise.

---

## Known limitations / deferred work

- **Re-run the pipeline whenever data is stale.** Any JSON that's missing fields the current schema requires (e.g. older proprietary-model JSONs that pre-date a schema extension) gets rejected by `validate_payload`. The fix is always to re-run `extract.py` on the source pool logs — preferably on the machine where those logs already live, then commit the refreshed JSON via the proprietary-model handoff above. The same applies when extraction logic itself changes (e.g. a new optional field): re-extract the affected pools from scratch (don't `--resume`) so the new field gets populated.

- **Ablation pools' source logs aren't always local.** The ablation modules under `compaction/`, `context_length/`, `probe_ablation/`, and `nl_summary/` each have their own `extract.py` wrapper around `extract_pool`. If the source logs aren't on the current machine, the wrapper exists but hasn't been smoke-tested end-to-end against real data — that verification happens whenever the corresponding logs sync onto a machine that runs the migration.

- **`probe_ablation/` plot scripts still walk logs directly** for their data layer (the legacy pattern). They were updated to use `paper_style` colors (Phase 14.2), but the data-loader migration to read from `plotting/probe_ablation/results/*-no-probe.json` was deferred until those JSONs can be re-extracted in unified schema (which requires the `logs_keep/no_probe/` data).

---

## Files

```
plotting/paper/
├── __init__.py
├── README.md                  # ← this file
├── schema.py                  # JSON contract + Pool/GamePool/TargetRun dataclasses
├── extract.py                 # Stage 1 CLI; one function per extraction concern
├── data_loader.py             # JSON → typed Pool
├── metrics.py                 # pure functions over GamePool
├── plot_all.py                # Stage 2 CLI; orchestrates the 8 figure modules
├── compute_pool_mean.py       # standalone baseline computer (no-learning reference)
├── fig_*.py                   # 8 figure modules (one render() each)
├── seed_variance/             # multi-seeded sub-pipeline
│   ├── multi_seed_loader.py   # loads per-model JSONs into seed-grouped dataclasses
│   ├── metrics.py
│   ├── fig_*.py
│   ├── table_summary.py       # writes a LaTeX summary table
│   └── plot_all.py            # seed-variance Stage 2 CLI
└── results/                   # committed per-model JSONs (the contract)
    ├── deepseek-v4-flash.json
    ├── deepseek-v4-pro.json
    ├── gemma-4-26b-a4b.json
    ├── gemma-4-31b-seeded.json     # has per_round_sim_distances (seed_variance input)
    ├── kimi-k2-6.json
    └── qwen3-6-35b-a3b.json
```

Tests for the pipeline live under `tests/plotting/paper/`. Figures are not unit-tested — they're verified visually after re-extraction.
