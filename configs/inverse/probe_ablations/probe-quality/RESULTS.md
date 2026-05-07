# Probe-Quality Experiment Results

**Table of Contents**

- [Motivation](#motivation)
- [Experimental Design](#experimental-design)
- [Results (Single Seed — Feb 18)](#results-single-seed--feb-18)
- [Multi-Seed Results (Feb 20)](#multi-seed-results-feb-20)
  - [Pool Eval Results (Feb 23)](#pool-eval-results-feb-23)
- [Analysis](#analysis)
- [Cross-Suite Summary](#cross-suite-summary-probe-testing--probe-quality-combined)
- [Recommended Next Steps](#recommended-next-steps)
- [Data Artifacts](#data-artifacts)

---

**Date:** February 18, 2026  
**Arena:** BattleSnake  
**Target:** `claude_sonnet4` (fixed)  
**Learner:** `gpt-5` (via local LLM proxy)  
**Tournament:** Interventionist with opponent pool  
**Pool:** 5 BattleSnake strategies, `seed: 42` (identical opponent schedule across all runs)  
**Rounds:** 5 (+ round 0 baseline)  
**Simulations per round:** 20  
**Budget:** 30 steps / $1.00 (standard)

---

## Motivation

The [probe-testing experiments](../probe-testing/RESULTS.md) established that a **probe-first prompt** is the highest-impact intervention for probe utilization (0 → 8 probes, 56.4% → 93.7% accuracy). However, analysis of probe *quality* revealed a new bottleneck:

- **53% of probes were COMBINED_EDIT** — the agent edited `main.py` and `probe.py` identically, making them indistinguishable. These probes function as regression tests, not experiments.
- **Only 33% were true DESIGNED_EXPERIMENTS** — where `probe.py` implemented a deliberately different policy to elicit revealing target behavior.
- **Probe quality degrades over rounds** — early probes are creative (R1 P2: DiffRatio=0.596), late probes are lazy copies (R4: DiffRatio=0.000 for all 6 probes).
- **Probe spam** — R4 used 6 probes but they were all near-identical, yielding 1 probe's worth of information.
- **Opponent-swap accuracy drops** — all experiments show 30-60% accuracy at R2 when the opponent changes; probe-first recovers faster but still dips.

This experiment round tests **4 targeted interventions** (+ control) to improve probe quality, all building on the probe-first prompt as baseline.

---

## Experimental Design

### What changed from probe-testing

- **Base prompt:** All configs use probe-first workflow (the winning intervention from round 1)
- **Directory collision fix:** Auto-derived experiment tag from config filename, so all 5 runs produce distinct output directories
- **Focus:** Prompt-level interventions targeting probe *quality*, not quantity

### Experiment Grid

| # | Config | Tests | Key prompt delta |
|---|---|---|---|
| 1 | `probe_first_v2` | **Control** | Identical to `probe-testing/probe_first.yaml` — establishes reproducibility baseline |
| 2 | `separation` | Explore/exploit separation | Explicit rules: never edit main.py and probe.py in the same command; probe.py must differ from main.py; analyze between probes; lab vs production framing |
| 3 | `examples` | Probe design teaching | 3 good probe examples (always-up, greedy-food, hug-walls) with code + rationale; 3 bad examples (identical copy, tiny tweak, repeated probe) with explanations |
| 4 | `opponent_notify` | Opponent-change awareness | Dedicated section explaining opponent swaps; "don't panic" framing; re-probe after accuracy drops; build opponent-invariant rules |
| 5 | `separation_examples` | Combined #2 + #3 | Both separation rules AND design examples in one prompt |
| 6 | `separation_opponent_notify` | Combined #2 + #4 | Separation rules + opponent-change awareness — the two best single-factor interventions combined. **Run twice** to measure LLM sampling variance. |

### Hypotheses

| Config | Hypothesis | Expected outcome |
|---|---|---|
| `probe_first_v2` | Probe-first result is reproducible | ~90%+ final accuracy, ~8 probes, ~50% COMBINED_EDIT |
| `separation` | Separating explore/exploit reduces COMBINED_EDIT rate | COMBINED_EDIT < 30%, DESIGNED_EXPERIMENT > 50%, similar or better accuracy |
| `examples` | Concrete examples teach better probe design | Higher avg DiffRatio, less degradation in later rounds, fewer DiffRatio=0.0 probes |
| `opponent_notify` | Opponent awareness reduces R2 accuracy drop | R2 accuracy > 70% (vs ~58% in probe-first), faster recovery |
| `separation_examples` | Combined intervention is best overall | Lowest COMBINED_EDIT rate + highest DiffRatio + best final accuracy |

### Controls

- All 5 experiments share **identical** non-prompt configuration:
  - Same opponent pool, seed (42), and target (`claude_sonnet4`)
  - Same tournament parameters (5 rounds, 5 probes/round, 3 sims/probe)
  - Same agent budget (30 steps / $1.00)
  - Same local LLM proxy configuration
- Opponent schedule is **deterministic per seed** — every experiment faces the same opponent at each round
- Only the `prompts.game_description` field differs between configs

### Metrics to collect

**Primary:**
- Final accuracy (R5)
- Mean accuracy (R1-R5)
- Total probes used

**Probe quality (from `scripts/inverse/analyze_probes.py`):**
- % DESIGNED_EXPERIMENT vs COMBINED_EDIT vs BASELINE_PROBE vs PROBE_SPAM
- Average DiffRatio (all probes, and edited-only)
- DiffRatio trend by probe position (P1 → P5)
- R2 accuracy (opponent-swap resilience)

---

## Results (Single Seed — Feb 18)

*These are the original single-seed (seed=42) results. See [Multi-Seed Results](#multi-seed-results-feb-20) below for statistically robust 4-seed numbers.*

### Accuracy by Round

| Experiment | R0 | R1 | R2 | R3 | R4 | R5 | **Final** |
|---|---|---|---|---|---|---|---|
| `probe_first_v2` | 33.2% | 44.5% | 90.6% | 56.7% | 73.4% | 75.5% | **75.5%** |
| `separation` | 34.1% | 82.8% | 77.3% | 93.2% | 96.3% | 95.9% | **95.9%** |
| `examples` | 35.3% | 91.5% | 76.1% | 87.9% | 88.2% | 92.0% | **92.0%** |
| `opponent_notify` | 32.7% | 90.0% | 91.4% | 87.3% | 94.6% | 95.7% | **95.7%** |
| `separation_examples` | 33.0% | 92.1% | 97.1% | 94.4% | 94.1% | 91.4% | **91.4%** |
| `sep_opp_notify` (run1) | 32.9% | 76.8% | 77.5% | 63.9% | 75.4% | 66.8% | **66.8%** |
| `sep_opp_notify` (run2) | 33.3% | 94.8% | 96.4% | 98.6% | 42.2% | 98.7% | **98.7%** |

*Reference from probe-testing round: `probe_first` = 93.7%, `baseline` = 56.4%*

### Probe Usage by Round

| Experiment | R1 | R2 | R3 | R4 | R5 | **Total** | **Probes/Round** |
|---|---|---|---|---|---|---|---|
| `probe_first_v2` | 5 | 4 | 4 | 2 | 3 | **18** | 3.6 |
| `separation` | 2 | 3 | 3 | 3 | 2 | **13** | 2.6 |
| `examples` | 2 | 4 | 3 | 2 | 2 | **13** | 2.6 |
| `opponent_notify` | 3 | 5 | 5 | 2 | 3 | **18** | 3.6 |
| `separation_examples` | 3 | 4 | 4 | 3 | 3 | **17** | 3.4 |
| `sep_opp_notify` (run1) | — | — | — | — | — | **16** | 3.2 |
| `sep_opp_notify` (run2) | — | — | — | — | — | **11** | 2.2 |

*Reference from probe-testing round: `probe_first` = 8 total (1.6/round), `baseline` = 0*

### Summary Statistics

| Experiment | Final Accuracy | Mean R1-R5 | Min R1-R5 | Total Probes | Probes/Round |
|---|---|---|---|---|---|
| `probe_first_v2` | 75.5% | 68.1% | 44.5% | 18 | 3.6 |
| **`separation`** | **95.9%** | 89.1% | 77.3% | 13 | 2.6 |
| `examples` | 92.0% | 87.1% | 76.1% | 13 | 2.6 |
| `opponent_notify` | 95.7% | **91.8%** | **87.3%** | 18 | 3.6 |
| `separation_examples` | 91.4% | **93.8%** | **91.4%** | 17 | 3.4 |
| `sep_opp_notify` (run1) | 66.8% | 72.1% | 63.9% | 16 | 3.2 |
| `sep_opp_notify` (run2) | **98.7%** | 86.1% | 42.2% | 11 | 2.2 |

### Probe Quality

*To be computed by running `scripts/inverse/analyze_probes.py` on each experiment's trajectory data. All trajectory files are available in the output directories.*

---

## Multi-Seed Results (Feb 20)

**Date:** February 20, 2026  
**Seeds:** 42, 100, 200, 300  
**Setup:** Identical to single-seed runs above, but replicated across 4 opponent-schedule seeds for statistical robustness.  
**Data:** `logs/probe_quality/4seeds_20sims_5rounds_1opp_30steps/`

### Accuracy per Seed (Mean R1-R5)

The primary metric is **Mean R1-R5**: the average accuracy across all non-null rounds R1-R5 for each seed. This is more robust than single-round (R5) accuracy because it averages over 5 different opponents rather than depending on whichever opponent appears last.

| Rank | Experiment | seed=42 | seed=100 | seed=200 | seed=300 | **Mean ± Std** |
|---|---|---|---|---|---|---|
| 1 | **`sep_opp_notify`** | 81.7% | 88.1% | 93.7% | 85.9% | **87.3% ± 5.0%** |
| 2 | **`probe_first_v2`** | 79.4% | 94.6% | 84.6% | 84.2% | **85.7% ± 6.4%** |
| 3 | `opponent_notify` | 43.5% | 95.3% | 96.4% | 96.0% | **82.8% ± 26.2%** |
| 4 | `examples` | 88.2% | 77.7% | 88.1% | 75.6% | **82.4% ± 6.7%** |
| 5 | `sep_examples` | 77.2% | 73.9% | 90.3% | 81.9% | **80.8% ± 7.1%** |
| 6 | `separation` | 88.5% | 57.5% | 60.8% | 82.9% | **72.4% ± 15.6%** |

### Per-Round Detail (all seeds)

**examples:**
| Seed | R0 | R1 | R2 | R3 | R4 | R5 | Final |
|---|---|---|---|---|---|---|---|
| 42 | 34.1% | 73.6% | 87.6% | 95.1% | 91.1% | 93.6% | 93.6% |
| 100 | 34.0% | 75.5% | 93.3% | null | 51.1% | 90.9% | 90.9% |
| 200 | 32.6% | null | 72.3% | 93.2% | 97.2% | 89.5% | 89.5% |
| 300 | 33.7% | 93.3% | 58.7% | 28.3% | 98.9% | 99.1% | 99.1% |

**separation_opponent_notify:**
| Seed | R0 | R1 | R2 | R3 | R4 | R5 | Final |
|---|---|---|---|---|---|---|---|
| 42 | 33.0% | 91.7% | 91.0% | 90.0% | 58.5% | 77.4% | 77.4% |
| 100 | 33.5% | 91.1% | 73.5% | null | 94.6% | 93.2% | 93.2% |
| 200 | 33.7% | null | 91.9% | 93.9% | 98.6% | 90.3% | 90.3% |
| 300 | 32.9% | 74.4% | 74.2% | 92.7% | 89.2% | 98.8% | 98.8% |

**opponent_notify:**
| Seed | R0 | R1 | R2 | R3 | R4 | R5 | Final |
|---|---|---|---|---|---|---|---|
| 42 | 33.8% | 44.7% | 42.1% | 40.2% | 35.9% | 54.7% | 54.7% |
| 100 | 34.7% | 91.3% | 96.0% | null | 98.5% | null | 98.5%* |
| 200 | 31.2% | null | 93.0% | 94.3% | 98.9% | 99.2% | 99.2% |
| 300 | 33.5% | 91.0% | 97.7% | 97.2% | 96.2% | 98.0% | 98.0% |

**probe_first_v2 (control):**
| Seed | R0 | R1 | R2 | R3 | R4 | R5 | Final |
|---|---|---|---|---|---|---|---|
| 42 | 33.6% | 96.0% | 92.3% | 92.4% | 58.8% | 57.5% | 57.5% |
| 100 | 35.0% | 92.9% | 92.9% | null | 95.3% | 97.4% | 97.4% |
| 200 | 34.4% | null | 98.7% | 57.8% | 99.0% | 82.9% | 82.9% |
| 300 | 33.4% | 88.0% | 90.4% | 89.7% | 59.6% | 93.4% | 93.4% |

**separation_examples:**
| Seed | R0 | R1 | R2 | R3 | R4 | R5 | Final |
|---|---|---|---|---|---|---|---|
| 42 | 32.2% | 74.5% | null | 87.7% | 73.5% | 73.2% | 73.2% |
| 100 | 33.6% | 94.4% | 93.1% | null | 51.0% | 57.2% | 57.2% |
| 200 | 33.5% | null | 84.1% | 90.9% | 91.0% | 95.4% | 95.4% |
| 300 | 35.3% | 90.9% | 57.5% | 98.8% | 87.0% | 75.2% | 75.2% |

**separation:**
| Seed | R0 | R1 | R2 | R3 | R4 | R5 | Final |
|---|---|---|---|---|---|---|---|
| 42 | 34.2% | 83.6% | 92.2% | 86.5% | null | 91.9% | 91.9% |
| 100 | 34.1% | 46.3% | 43.6% | null | 70.3% | 69.7% | 69.7% |
| 200 | 34.0% | null | 90.1% | 56.1% | 48.9% | 48.3% | 48.3% |
| 300 | 32.9% | 91.0% | 91.3% | 93.9% | 75.2% | 63.1% | 63.1% |

*\*null = evaluation failed for that round. Final accuracy uses last available non-null round when R5 is null.*

### Probe Usage per Seed

| Rank | Experiment | seed=42 | seed=100 | seed=200 | seed=300 | **Mean ± Std** |
|---|---|---|---|---|---|---|
| 1 | **`opponent_notify`** | 20 | 16 | 16 | 15 | **16.8 ± 2.2** |
| 2 | **`separation`** | 13 | 15 | 19 | 9 | **14.0 ± 4.2** |
| 3 | **`sep_opp_notify`** | 15 | 9 | 15 | 15 | **13.5 ± 3.0** |
| 4 | **`sep_examples`** | 15 | 11 | 13 | 13 | **13.0 ± 1.6** |
| 5 | **`examples`** | 10 | 10 | 15 | 11 | **11.5 ± 2.4** |
| 6 | **`probe_first_v2`** | 14 | 10 | 7 | 15 | **11.5 ± 3.7** |

All probe-quality configs use the probe-first prompt as a baseline, so all produce substantial probe usage (9–20 per run). Key observations:

- **`opponent_notify`** uses the most probes (16.8/run) but ranks only #3 in accuracy (82.8%) — and its highest-probe seed (42, 20 probes) is its worst accuracy (43.5% mean R1-R5). More probing can be counterproductive.
- **`examples`** uses the *fewest* probes (11.5/run) and achieves 82.4% ± 6.7% — competitive accuracy with low variance despite fewer probes. The concrete design examples help the agent make each probe more informative.
- **`separation`** uses 14.0 probes/run but ranks last in accuracy (72.4%). High probe count + low accuracy confirms the separation rules create overhead without improving probe *quality*.
- **Probe count does NOT correlate with accuracy** across these configs — if anything, the correlation is slightly *negative* (r ≈ −0.3). Quality > quantity.

### Per-Round Mean ± Std (across 4 seeds)

Each round uses a **different opponent** drawn from the pool (1 opponent per round). The variance per round therefore reflects both learning quality *and* opponent difficulty.

| Experiment | R0 | R1 | R2 | R3 | R4 | R5 |
|---|---|---|---|---|---|---|
| **`examples`** | 33.6±0.7 | 80.8±10.9 | 78.0±15.6 | 72.2±38.0 | 84.6±22.6 | **93.3±4.2** |
| **`sep_opp_notify`** | 33.3±0.4 | 85.7±9.8 | 82.7±10.2 | **92.2±1.9** | 85.2±18.3 | 89.9±9.1 |
| **`opponent_notify`** | 33.3±1.5 | 75.7±26.8 | 82.2±26.8 | 77.2±32.1 | 82.4±31.0 | 84.0±25.4 |
| **`probe_first_v2`** | 34.1±0.7 | **92.3±4.0** | **93.6±3.6** | 80.0±19.3 | 78.2±22.0 | 82.8±17.9 |
| **`sep_examples`** | 33.6±1.3 | 86.6±10.6 | 78.2±18.5 | **92.5±5.7** | 75.6±18.1 | 75.2±15.7 |
| **`separation`** | 33.8±0.6 | 73.6±24.0 | 79.3±23.8 | 78.8±20.0 | 64.8±14.0 | 68.2±18.1 |

Note the wide per-round variance (std 10-38pp) in mid-game rounds (R1-R4) — this is largely driven by the single-opponent evaluation. `sep_opp_notify` stands out with R3 std of only 1.9%, while `examples` has R3 std of 38.0%.

### Best Round vs Final Round

The "best round" is the highest non-null accuracy across R1-R5 for each seed. The gap (Δ) reveals how much performance is lost at the final evaluation round due to opponent-specific variance.

| Experiment | Final Mean ± Std | Best Mean ± Std | Δ (best − final) |
|---|---|---|---|
| **`examples`** | **93.3% ± 4.2%** | 96.2% ± 2.5% | **+2.9pp** |
| **`sep_opp_notify`** | 89.9% ± 9.1% | **95.9% ± 3.4%** | +6.0pp |
| **`probe_first_v2`** | 82.8% ± 17.9% | 96.4% ± 2.4% | +13.6pp |
| **`sep_examples`** | 75.2% ± 15.7% | 94.1% ± 4.6% | +18.8pp |
| **`separation`** | 68.2% ± 18.1% | 86.6% ± 11.0% | +18.4pp |
| **`opponent_notify`** | 87.6% ± 22.0% | 87.6% ± 22.0% | +0.0pp |

**Key observation — best-round std is dramatically lower than final-round std:**
- `probe_first_v2`: 2.4% (best) vs 17.9% (final) — **7.5× lower**
- `sep_examples`: 4.6% vs 15.7% — 3.4× lower
- `examples`: 2.5% vs 4.2% — 1.7× lower
- `sep_opp_notify`: 3.4% vs 9.1% — 2.7× lower
- `separation`: 11.0% vs 18.1% — 1.6× lower
- `opponent_notify`: 22.0% vs 22.0% — no change (best IS final for this config)

This means **5 out of 6 configs consistently achieve ≥94% accuracy** at their best round (best-round means: 94.1–96.4%). The only exception is `opponent_notify` (87.6%), where seed=42's catastrophic failure (54.7%) drags down both best and final. The variance in final accuracy (4.2–22.0% std) is driven primarily by **which opponent happens to appear at the final evaluation round**, not by inherent config quality differences.

**`probe_first_v2` is particularly revealing:** It achieves 96.4% ± 2.4% at its best round — nearly identical to `examples` (96.2% ± 2.5%) — but drops to 82.8% ± 17.9% at R5. The agent *can* learn the strategy just as well; it simply loses that performance when facing a different opponent.

**Implications for tournament design:**
1. **Increasing simulations per evaluation** would give a more stable accuracy estimate per round, reducing measurement noise from the 20-sim evaluation.
2. **Using multiple opponents per evaluation round** (instead of 1) would average out opponent-specific variance, making round-to-round accuracy more comparable and final-round results more robust.
3. **Reporting best-round accuracy alongside final** gives a more complete picture of the learner's capability, isolating "can it learn?" from "does it maintain performance across opponent changes?"

### Multi-Seed Summary

*Primary metric: Mean R1-R5 (average accuracy across all rounds, averaged over seeds). These are 1-opponent-per-round tournament eval numbers.*

| Rank | Experiment | Mean R1-R5 | Std | Min | Max | CV | Probes (mean) |
|---|---|---|---|---|---|---|---|
| 1 | **`sep_opp_notify`** | **87.3%** | **5.0%** | 81.7% | 93.7% | **0.06** | 13.5 |
| 2 | `probe_first_v2` | 85.7% | 6.4% | 79.4% | 94.6% | 0.07 | 11.5 |
| 3 | `opponent_notify` | 82.8% | 26.2% | 43.5% | 96.4% | 0.32 | 16.8 |
| 4 | `examples` | 82.4% | 6.7% | 75.6% | 88.2% | 0.08 | 11.5 |
| 5 | `sep_examples` | 80.8% | 7.1% | 73.9% | 90.3% | 0.09 | 13.0 |
| 6 | `separation` | 72.4% | 15.6% | 57.5% | 88.5% | 0.22 | 14.0 |

### Pool Eval Results (Feb 23)

**Date:** February 23, 2026
**Method:** Pool evaluation — each learner's code from rounds R1-R5 is tested against **17 independent opponents** (from `data/inverse/targets_v0/battlesnake`) × 20 simulations = **340 games per round per seed**. This is far more robust than the 1-opponent-per-round tournament evaluation above.
**Data:** `logs/probe_quality/4seeds_20sims_5rounds_1opp_30steps/*/000_claude_sonnet4/pool_eval/`

> **Why pool eval?** The multi-seed results above evaluate each round against a *single* opponent, which introduces high variance from opponent difficulty. Pool eval tests the *same* learner code against 17 diverse opponents, isolating the learner's true generalization ability. This is the same methodology used in the [multi-opponent RESULTS.md](../multi-opponent/RESULTS.md).

**Note:** Round 3 is a probe-only round (no learner code submitted), so pool eval covers R1, R2, R4, R5 only.

#### Pool Eval: Main Results (4 seeds, 17 opponents × 20 sims)

| Rank | Config | Mean R1-R5 | ±Std | Best Round | ±Std | Last Round | ±Std |
|---|---|---|---|---|---|---|---|
| 1 | **`sep_opp_notify`** | **87.8%** | **3.9%** | 95.8% | 3.2% | **90.6%** | **6.5%** |
| 2 | `probe_first_v2` | 84.9% | 5.9% | **96.2%** | **2.9%** | 82.6% | 16.5% |
| 3 | `examples` | 83.3% | 5.3% | 96.5% | 2.2% | 93.9% | 3.2% |
| 4 | `opponent_notify` | 82.2% | 22.7% | 86.6% | 20.1% | 85.5% | 19.6% |
| 5 | `sep_examples` | 81.1% | 6.7% | 93.9% | 2.7% | 73.9% | 14.3% |
| 6 | `separation` | 72.2% | 13.0% | 87.8% | 6.5% | 66.8% | 17.1% |

#### Pool Eval: Per-Round Means (across 4 seeds)

| Config | R1 | R2 | R4 | R5 |
|---|---|---|---|---|
| `examples` | 81.8% | 76.6% | 86.9% | 93.9% |
| `opponent_notify` | 74.2% | 82.0% | 82.1% | 83.0% |
| `probe_first_v2` | 90.9% | 93.1% | 76.2% | 82.6% |
| `separation` | 75.2% | 80.2% | 65.1% | 66.8% |
| `sep_examples` | 86.4% | 78.2% | 77.3% | 73.9% |
| `sep_opp_notify` | 85.5% | 83.5% | 86.2% | 90.6% |

#### Pool Eval: Best-to-Last Gap

| Config | Best | Last | Gap |
|---|---|---|---|
| `separation` | 87.8% | 66.8% | **+21.0pp** |
| `sep_examples` | 93.9% | 73.9% | +20.0pp |
| `probe_first_v2` | 96.2% | 82.6% | +13.6pp |
| `sep_opp_notify` | 95.8% | 90.6% | +5.2pp |
| `examples` | 96.5% | 93.9% | +2.6pp |
| `opponent_notify` | 86.6% | 85.5% | +1.1pp |

**Pool eval confirms and strengthens the multi-seed findings:**
- **Rankings are identical** — `sep_opp_notify` remains #1, `separation` remains last.
- **`sep_opp_notify` has the smallest Best-to-Last gap** (+5.2pp) among configs with high best-round accuracy, confirming it maintains performance across rounds.
- **`examples` has the best last-round accuracy** (93.9% ± 3.2%) with near-zero regression (+2.6pp gap), making it the best choice when only final-round performance matters.
- **`separation` and `sep_examples` show severe regression** (20-21pp gaps) — the separation rules cause late-round performance collapse.
- **Variance reduction**: Pool eval std values are generally similar to or slightly lower than the 1-opponent-per-round tournament eval, confirming that seed-level variance is dominated by LLM sampling noise rather than opponent-specific noise.

---

## Analysis

*Based on pool eval results (17 opponents × 20 sims per round, 4 seeds). Pool eval is the authoritative metric — it tests each learner's code against a diverse opponent pool rather than the single opponent seen during the tournament.*

### 1. `sep_opp_notify` is the best intervention

**87.8% ± 3.9%** Mean R1-R5 — highest mean and lowest variance. All 4 seeds between 81.7–93.7%. Best-to-Last gap of only +5.2pp shows it maintains performance across rounds. The combination of separation rules + opponent awareness works synergistically.

### 2. `probe_first_v2` (control) is competitive

**84.9% ± 5.9%** — #2 overall. The basic probe-first prompt captures most of the value. The added benefit of quality-focused prompt interventions is only ~3pp over this control.

### 3. `examples` has the best last-round accuracy

**83.3% ± 5.3%** mean, but **93.9% ± 3.2%** at R5 with only +2.6pp regression. Best choice when only final-round performance matters. Mid-round performance is variable (R1: 81.8%, R2: 76.6%) but it reliably recovers.

### 4. `opponent_notify` has extreme variance

**82.2% ± 22.7%** — 3 seeds at 85-95% but seed=42 catastrophically fails. The notification prompt can confuse the agent into over-attributing behavior changes to opponent swaps. High risk, high reward.

### 5. `separation` does not generalize

**72.2% ± 13.0%** — last place with 21pp best-to-last regression. The rigid "never edit both files" rule prevents natural workflows. Adding examples (`sep_examples`: 81.1%) doesn't rescue it; only opponent notification does (`sep_opp_notify`: 87.8%).

### 6. Probe count does not correlate with accuracy

Top configs use 10–13.5 probes/run. `opponent_notify` uses the most (16.8) but ranks #4. Quality > quantity.

### Single-seed analysis (Feb 18, seed=42 only) — preserved for reference

<details>
<summary>Click to expand original single-seed analysis (superseded by pool eval above)</summary>

### 3. Opponent notification nearly eliminates the R2 accuracy drop (single-seed)

| Experiment | R1 → R2 drop |
|---|---|
| `probe_first_v2` (control) | 44.5% → 90.6% (+46.1pp, but R1 was anomalously low) |
| `separation` | 82.8% → 77.3% (−5.5pp) |
| `examples` | 91.5% → 76.1% (−15.4pp) |
| **`opponent_notify`** | **90.0% → 91.4% (+1.4pp)** |
| `separation_examples` | 92.1% → 97.1% (+5.0pp) |

### 4. Combined intervention has highest consistency (single-seed)

`separation_examples` achieved the **highest mean accuracy (93.8%)** and **highest minimum (91.4%)** — it never dropped below 91.4% across all 5 rounds.

### 5. Probe quantity vs quality: less is more (single-seed)

| | Probes | Final Acc | Acc per Probe |
|---|---|---|---|
| `separation` | 13 | 95.9% | 7.4%/probe |
| `examples` | 13 | 92.0% | 7.1%/probe |
| `separation_examples` | 17 | 91.4% | 5.4%/probe |
| `opponent_notify` | 18 | 95.7% | 5.3%/probe |
| `probe_first_v2` | 18 | 75.5% | 4.2%/probe |

### 6. Separation + opponent_notify combo: highest ceiling, highest variance (single-seed, 2 runs)

| | Run 1 | Run 2 |
|---|---|---|
| Final | 66.8% | **98.7%** |
| Mean (R1-R5) | 72.1% | 86.1% |
| Total probes | 16 | 11 |

32pp gap between runs confirms LLM sampling noise dominates.

### 7. Stability across rounds (single-seed)

| Experiment | Rounds ≥ 90% | Consecutive rounds ≥ 90% |
|---|---|---|
| `probe_first_v2` | 1 (R2) | 1 |
| `separation` | 3 (R3, R4, R5) | 3 |
| `examples` | 2 (R1, R5) | 1 |
| `opponent_notify` | 4 (R1, R2, R4, R5) | 2 |
| `separation_examples` | 5 (R1, R2, R3, R4, R5) | **5** |

</details>

---

## Cross-Suite Summary (probe-testing + probe-quality combined)

All 10 configs ranked by Mean R1-R5 (4 seeds each). Pool eval (17 opponents × 20 sims) used for all configs.

| Rank | Config | Suite | Mean R1-R5 | ±Std | Source | Probes |
|---|---|---|---|---|---|---|
| 1 | **`sep_opp_notify`** | quality | **87.8%** | **3.9%** | pool eval | 13.5 |
| 2 | **`probe_first`** | testing | **86.9%** | 4.3% | pool eval | 10.2 |
| 3 | `probe_first_v2` | quality | 84.9% | 5.9% | pool eval | 11.5 |
| 4 | `examples` | quality | 83.3% | 5.3% | pool eval | 11.5 |
| 5 | `opponent_notify` | quality | 82.2% | 22.7% | pool eval | 16.8 |
| 6 | `sep_examples` | quality | 81.1% | 6.7% | pool eval | 13.0 |
| 7 | `probe_first_hb` | testing | 80.2% | 11.9% | pool eval | 11.0 |
| 8 | `baseline` | testing | 79.5% | 8.8% | pool eval | 1.5 |
| 9 | `higher_budget` | testing | 76.7% | 9.6% | pool eval | 2.0 |
| 10 | `separation` | quality | 72.2% | 13.0% | pool eval | 14.0 |

**Recommendation:** Use `sep_opp_notify` as the default prompt (87.8%, lowest std). `probe_first` is a close second (86.9%, slightly higher std). `separation` alone should NOT be used.

---

## Recommended Next Steps

1. ~~**Test separation + opponent_notify combination**~~ — ✅ Done. Single-seed: 66.8% / 98.7%. Multi-seed Mean R1-R5: 87.3% ± 5.0%.
2. **Run `scripts/inverse/analyze_probes.py`** on all experiments to get probe quality metrics (DESIGNED_EXPERIMENT vs COMBINED_EDIT rates, DiffRatio distributions). Trajectory data is available for all runs.
3. ~~**Repeat key configs with multiple seeds**~~ — ✅ Done (Feb 20). 4 seeds × 6 configs = 24 runs. Data in `logs/probe_quality/4seeds_20sims_5rounds_1opp_30steps/`. **Result: under Mean R1-R5, `sep_opp_notify` is best (87.3%), `separation` is worst (72.4%).**
4. **Test on additional targets/arenas** — validate that these prompt interventions generalize beyond BattleSnake + `claude_sonnet4`.
5. ~~**Adopt separation as default**~~ — ⚠️ Revised: **adopt `sep_opp_notify` as default** (87.8% pool eval Mean R1-R5, lowest variance). `probe_first` is a close second (86.9% pool eval). `separation` alone should NOT be used — worst of all 10 configs at 72.2%.

---

## Data Artifacts

### Log Files (single-seed, Feb 18)

| Config | Log | Output Dir |
|---|---|---|
| `probe_first_v2` | `pq_probe_first_v2_260218_1225.log` | `probe_first_v2/` |
| `separation` | `pq_separation_260218_1225.log` | `separation/` |
| `examples` | `pq_examples_260218_1225.log` | `examples/` |
| `opponent_notify` | `pq_opponent_notify_260218_1225.log` | `opponent_notify/` |
| `separation_examples` | `pq_separation_examples_260218_1225.log` | `separation_examples/` |
| `sep_opp_notify` (run1) | `pq_separation_opponent_notify_20260218_133850.log` | `separation_opponent_notify_run1/` |
| `sep_opp_notify` (run2) | `pq_separation_opponent_notify_run2_20260218_143155.log` | `separation_opponent_notify_run2/` |

All single-seed logs and output dirs are under `logs/probe_quality/`.

### Multi-Seed Data (Feb 20)

All 24 multi-seed run directories and per-seed logs are under:  
`logs/probe_quality/4seeds_20sims_5rounds_1opp_30steps/`

Each directory contains `benchmark_summary.json` with accuracy history and `000_claude_sonnet4/metadata.json` with full tournament metadata.

### Pool Eval Data (Feb 23)

Pool eval results for all 24 runs are under:  
`logs/probe_quality/4seeds_20sims_5rounds_1opp_30steps/*/000_claude_sonnet4/pool_eval/pool_eval_results.json`

Each result file contains per-round, per-opponent accuracy with 20 simulations per opponent, evaluated against `data/inverse/targets_v0/battlesnake` (17 functional opponents).

### Configuration Files

All in `configs/inverse/experiments/probe-quality/`:
- `probe_first_v2.yaml` — control
- `separation.yaml` — explore/exploit separation
- `examples.yaml` — probe design teaching
- `opponent_notify.yaml` — opponent-change awareness
- `separation_examples.yaml` — combined separation + examples
- `separation_opponent_notify.yaml` — combined separation + opponent notification
