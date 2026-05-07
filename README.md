# RevengeBench

Reverse-engineering code-space policies from behavioral experiments.

RevengeBench poses an inverse problem in code-space: given only behavioral
traces of an opaque target agent acting in a programming-game arena, can a
learner reconstruct a runnable program that reproduces the target's behavior?
The benchmark is built on **75 LLM-generated, Elo-calibrated target policies**
across five arenas — BattleSnake, Halite, HuskyBench, RoboCode, RobotRumble —
chosen to span discrete cardinal moves, per-cell move grids, sequential
betting, and multi-unit / continuous actuator control. Targets are
programmatic and regenerable, so the pool is resistant to pre-training
contamination: a learner cannot succeed by retrieving target source from
memory.

The protocol pairs **passive observation with constrained active intervention**.
The learner watches the hidden target play sampled opponents, and may also
author *probe opponents* — runnable policies whose interaction with the
target induces trajectories the learner would not otherwise see. A probe is
a hypothesis dressed as an opponent: it acts only through the same gameplay
channel as natural play, with no privileged access to the target's source
or internal state. The learner then submits a single executable hypothesis,
which we score in two ways: (1) **action-distance** — replaying held-out
target states through the learner's code and comparing the resulting actions
against the hidden target's, reported as fraction of distance closed relative
to a dummy-policy baseline; and (2) **downstream player-versus-player
tournaments** — does the recovered code carry actionable strategic signal
when an LLM uses it to design a counter-policy?

This repository ships the executable benchmark, all 75 target policies, the
configuration sets used to evaluate **15 frontier and open-weight models**
plus five ablations (no-probe, reset-memory, history-compaction, Desc-Only /
CSRO, BPI / ROTE) and a forward-PvP experiment, and the per-figure
regeneration code keyed to extracted result JSONs. On the evaluated frontier
models, recovery closes between **33% and 72%** of initial behavioral
distance, with consistent gains from probing for the stronger models and
measurable downstream PvP advantage from the recovered code — most strikingly
for weaker models that otherwise fail to design effective counters.

> Submission for NeurIPS 2026 (Datasets & Benchmarks Track). Anonymized for double-blind review.

## Layout

```
revengebench/
├── codeclash/                  # Package directory (historical name retained for import-path stability)
│   ├── arenas/                 # 5 arena implementations (BattleSnake, Halite, HuskyBench, RoboCode, RobotRumble)
│   ├── tournaments/            # Inverse-strategy, forward-PvP, and Bayesian-program-inference tournaments
│   ├── agents/                 # LLM agent wrappers (mini-swe-agent + Codex)
│   ├── traces/                 # Per-arena trace parsers
│   ├── analysis/               # Per-run / per-pool post-hoc analysis
│   ├── strategy_pool.py        # Strategy-pool sampler
│   └── utils/
├── configs/
│   ├── inverse/
│   │   ├── pool/               # Main results: per-model x per-game configs (15 models, 5 games)
│   │   ├── ablations/          # BPI, history-compaction, NL-observation, no-probe, reset-memory
│   │   ├── probe_ablations/    # Probe-quality / probe-prompting ablations
│   │   ├── prompts/            # Runtime prompt templates
│   │   ├── examples/           # Reference single-target configs
│   │   └── litellm/            # LiteLLM router configs
│   ├── forward_pvp/            # Per-challenger x per-game forward-PvP configs
│   ├── test/                   # Smoke-test configs
│   └── models.yaml             # Shared model alias table
├── data/
│   └── inverse/
│       ├── targets/            # 75 target policies (15 per arena, plus debug fixtures)
│       └── test_fixtures/      # Test fixtures
├── plotting/                   # Figure-regeneration code (one subpackage per figure family)
├── scripts/
│   ├── release/                # Canonical entry-point scripts (ablations + forward-PvP)
│   ├── inverse/                # Pipeline utilities
│   ├── codex/                  # Codex-agent helpers
│   └── newtonbench/            # NewtonBench utilities
├── tests/                      # Unit + integration tests
├── main.py                     # Tournament entry point invoked by run_pool.sh
├── run_pool.sh                 # Top-level entry point for pool runs
└── watchdog_oom.sh             # OOM watchdog for long-running batches
```

## Installation

```bash
uv venv .venv --python 3.11
source .venv/bin/activate
uv pip install -e .
```

You also need:

- Docker (or Singularity / Apptainer for HPC clusters); the runtime is selected
  via the `CODECLASH_RUNTIME` environment variable, and defaults to `docker`.
- Pre-built arena images. Each arena ships a `Dockerfile` under
  `codeclash/arenas/<arena>/`; see the per-arena directory for build
  instructions.
- API keys for the LLMs you want to evaluate. Copy `.env.example` to `.env` and
  fill in the relevant entries. The pipeline uses `litellm` and supports
  OpenRouter, Portkey, OpenAI, Anthropic, Google, and several other providers.

## Reproducing the paper

### Main pool results

```bash
bash run_pool.sh --seeds "42"
```

This iterates over `configs/inverse/pool/<model>/<model>_<game>.yaml` for all
15 models x 5 arenas x 15 target policies per arena.

### Ablations

The directory names under `configs/inverse/ablations/` predate the paper terminology. Mapping:

| Paper name (alias) | Config directory                                       | Notes                                                                                                                                                                                          |
| ------------------ | ------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Desc-Only (CSRO)   | `configs/inverse/ablations/nl_observation/`            | Learner receives a natural-language summary of game traces instead of raw observations. No active probing.                                                                                     |
| BPI (ROTE)         | `configs/inverse/ablations/bayesian_program_inference/`| Generates N candidate policies and selects via MAP. Two observation modes: NL-summarized (`<model>/`) and raw simulation traces (`<model>_raw/`). The paper reports the `_raw` variants.       |
| No-probe           | `configs/inverse/ablations/no_probe/`                  | Active inverse-strategy with probing disabled.                                                                                                                                                 |
| Reset-memory       | `configs/inverse/ablations/reset_memory/`              | Active inverse-strategy with the persistent agent notes wiped between rounds.                                                                                                                  |
| History compaction | `configs/inverse/ablations/history_compaction/`        | Compaction (k=1, k=3) vs no-compact comparison. Requires `data/inverse/targets_selected/` (see below).                                                                                         |

Run any ablation via its wrapper under `scripts/release/ablations/`:

| Ablation                                | Command                                                  |
| --------------------------------------- | -------------------------------------------------------- |
| Desc-Only / CSRO                        | `bash scripts/release/ablations/nl_observation.sh`       |
| BPI / ROTE (NL + raw variants)          | `bash scripts/release/ablations/bpi.sh`                  |
| No-probe                                | `bash scripts/release/ablations/no_probe.sh`             |
| Reset-memory                            | `bash scripts/release/ablations/reset_memory.sh`         |
| History-compaction                      | `bash scripts/release/ablations/history_compaction.sh`   |

Each ablation script forwards its arguments to `run_pool.sh`, so
`--seeds`, `--dry-run`, `--resume`, `--parallel N`, and `--configs ...` all
work.

To run only the BPI `_raw` (canonical paper) variants, filter by config name:

```bash
bash run_pool.sh --config-dir configs/inverse/ablations/bayesian_program_inference \
  --configs "gpt5_raw_battlesnake gpt5_raw_halite gpt5_raw_huskybench gpt5_raw_robocode gpt5_raw_robotrumble"
```

The history-compaction ablation expects a curated subset of targets at
`data/inverse/targets_selected/{battlesnake,halite}`. Generate it once with:

```bash
python -m scripts.inverse.select_targets --games battlesnake halite
```

This symlinks 5-per-tier strategies from `data/inverse/targets/` into
`data/inverse/targets_selected/`. Without this step, both runs and dry runs of
`history_compaction.sh` will exit early because the strategy pool is empty.

### Forward-PvP

```bash
bash scripts/release/forward_pvp.sh \
  --challengers "gpt5 gpt5-mini gpt-oss-120b grok-4.1-fast kimi-k2.6 deepseek-v3.2"
```

Forward-PvP seeds are baked into the per-challenger YAML configs under
`configs/forward_pvp/`. The script accepts `--games`, `--condition`,
`--parallel`, `--dry-run`, `--resume`, and `--tag-suffix`.

## Reproducing the figures

Most figures regenerate purely from the result JSONs under
`plotting/<module>/results/`. Outputs land under `figures/`.

```bash
python -m plotting.paper.plot_all                              # Main paper figures (per-model)
python -m plotting.forward_pvp.plot_all                        # Forward-PvP figures
python -m plotting.bayesian_inference                          # BPI / ROTE baseline
python -m plotting.probe_ablation.plot_probe_ablation_summary  # Probe-ablation summary
python -m plotting.reset_memory.plot_all                       # Reset-memory ablation
```

The Desc-Only / CSRO baseline numbers feed into `plotting/paper`'s
method-comparison panels via `plotting/nl_summary/results/*.json` (already
shipped); no separate invocation is required.

Two plotting modules additionally need per-call trajectory data that is too
large to ship with the release; both walk `logs_keep/` directly:

```bash
python -m plotting.compaction.plot_all                         # History-compaction figures
python -m plotting.context_length.plot_all                     # Context-length + cost-savings histograms
```

- `plotting/compaction/plot_all.py` — distance-over-rounds + cost-per-step.
  Either re-run the ablation locally to populate `logs_keep/compaction/`
  (`bash scripts/release/ablations/history_compaction.sh`, see
  [Ablations](#ablations)) and then `python -m plotting.compaction.extract`
  per condition, or rely on the appendix table that summarises the same
  data.
- `plotting/context_length/plot_all.py` — context-length and per-API-call
  cost histograms. Requires raw `logs_keep/gpt5_full_pool_nocompact_*` pool
  trajectories. Re-run the no-compact pool locally (`bash run_pool.sh`
  with a `nocompact` config) to regenerate.

## Naming conventions

The `configs/inverse/pool/` and `configs/forward_pvp/` directories use slightly
different naming conventions:

- `pool/` uses snake_case keys (e.g. `gpt54_mini`, `gpt_oss_120b`, `kimi_k2_6`)
  for compatibility with code-side identifier conventions.
- `forward_pvp/` uses upstream model slugs verbatim (e.g. `gpt5-mini`,
  `gpt-oss-120b`, `kimi-k2.6`) for direct correspondence with `litellm` /
  OpenRouter routes.

Both are internally consistent.

## Adding target policies

Create a directory under `data/inverse/targets/<arena>/<policy_name>/` with a
`main.py` that implements the arena's player API. See the existing targets
under `data/inverse/targets/battlesnake/` for examples, and
`data/inverse/targets/README.md` for the full convention.

## Acknowledgements

This codebase builds on top of
[CodeClash](https://github.com/CodeClash-ai/CodeClash) by Yang et al. (2025),
which is MIT-licensed. The arena implementations, tournament harness, and core
agent infrastructure derive from CodeClash. Modifications introduced for
RevengeBench include the inverse-strategy tournament types
(`codeclash/tournaments/inverse_strategy*.py`,
`codeclash/tournaments/bayesian_program_inference.py`,
`codeclash/tournaments/observation_summarizer.py`), the strategy-pool sampler
(`codeclash/strategy_pool.py`), the forward-PvP harness, the per-paper
plotting code under `plotting/`, the configuration sets under
`configs/inverse/` and `configs/forward_pvp/`, and the release scripts under
`scripts/release/` and at the repo root.

## License

MIT (see [LICENSE](LICENSE)).
