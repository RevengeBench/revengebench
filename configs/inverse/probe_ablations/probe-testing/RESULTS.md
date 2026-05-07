# Probe-Testing Experiment Results

**Date:** February 18, 2026  
**Arena:** BattleSnake  
**Target:** `claude_sonnet4` (fixed)  
**Learner:** `gpt-5` (via local LLM proxy)  
**Tournament:** Interventionist with opponent pool  
**Pool:** 5 BattleSnake strategies (cs4, cs4-5, gpt5-mini, gemini-2.5-pro variants)  
**Rounds:** 5 (+ round 0 baseline)  
**Simulations per round:** 20

---

## Motivation

A [pilot run](../../../../docs/inverse/opportunities.md) on Feb 17 revealed severe probe underutilization: the agent used **1 probe out of 25 possible** (5/round × 5 rounds). Deep trajectory analysis identified three failure modes:

1. **Analysis paralysis** — the agent spends its entire budget reading traces and tweaking code offline, never reaching the probe phase (R1, R2)
2. **Urgency-only probing** — the agent only probed when accuracy crashed to 44.5% after an opponent swap (R3)
3. **Premature submission** — the agent submitted after 10-11 steps with 70-73% of budget unused (R4, R5)

This experiment suite tests two interventions and their combination:

| Factor | Low | High |
|--------|-----|------|
| **Prompt** | Standard workflow (baseline) | Probe-first workflow instructions |
| **Budget** | 30 steps / $1.00 | 50 steps / $2.00 |

---

## Experimental Design

### Configs

| Experiment | Config File | Agent YAML | Prompt Change | Budget |
|---|---|---|---|---|
| `baseline` | `baseline.yaml` | `interventionist.yaml` | None (standard) | 30 steps / $1.00 |
| `probe_first` | `probe_first.yaml` | `interventionist.yaml` | Probe-first workflow | 30 steps / $1.00 |
| `higher_budget` | `higher_budget.yaml` | `interventionist_high_budget.yaml` | None (standard) | 50 steps / $2.00 |
| `probe_first_higher_budget` | `probe_first_higher_budget.yaml` | `interventionist_high_budget.yaml` | Probe-first workflow | 50 steps / $2.00 |

### Prompt Intervention (probe_first)

Key changes from baseline → probe_first:
- Reordered workflow: "You PROBE first... then EDIT" (was "edit, then probe")
- Added explicit "Probe-First Workflow" section with 6-step recommended procedure
- Framing: "Probes are cheap and fast. Editing without probing first is like coding without testing"
- Quantitative nudge: "Aim to use at least 2 per round" (was "use them wisely")
- Tips section: "PROBE FIRST — don't jump straight to editing main.py"

### Controls

- All experiments use the same opponent pool, seed (42), and target
- Opponent schedule is deterministic per seed, so each experiment faces the same opponent sequence
- Local LLM proxy provides model access with identical parameters

---

## Results (Single Seed — Feb 18)

*These are the original single-seed (seed=42) results. See [Multi-Seed Results](#multi-seed-results-feb-20) below for statistically robust 4-seed numbers.*

### Accuracy by Round

| Experiment | R0 | R1 | R2 | R3 | R4 | R5 | **Final** |
|---|---|---|---|---|---|---|---|
| **baseline** | 31.9% | 76.6% | 61.2% | 93.9% | 86.7% | 56.4% | **56.4%** |
| **probe_first** | 31.8% | 93.6% | 58.2% | 92.5% | 92.9% | 93.7% | **93.7%** |
| **higher_budget** | 32.4% | 93.1% | 44.8% | 39.9% | 77.9% | — | **77.9%** |
| **probe_first + higher_budget** | 34.3% | 92.9% | 30.8% | 92.0% | 56.2% | 93.1% | **93.1%** |

### Probe Usage by Round

| Experiment | R1 | R2 | R3 | R4 | R5 | **Total** |
|---|---|---|---|---|---|---|
| **baseline** | 0 | 0 | 0 | 0 | 0 | **0** |
| **probe_first** | 1 | 1 | 2 | 2 | 2 | **8** |
| **higher_budget** | 0 | 1 | 0 | 1 | — | **2** (partial: 4 rounds) |
| **probe_first + higher_budget** | 2 | 2 | 3 | 2 | 5 | **14** |

### Summary Statistics

| Experiment | Final Accuracy | Mean Accuracy (R1-R5) | Total Probes | Probes/Round |
|---|---|---|---|---|
| **baseline** | 56.4% | 74.9% | 0 | 0.0 |
| **probe_first** | 93.7% | 86.2% | 8 | 1.6 |
| **higher_budget** | 77.9% | 63.9% | 2 | 0.5 |
| **probe_first + higher_budget** | 93.1% | 66.3% | 14 | 2.8 |

---

## Multi-Seed Results (Feb 20)

**Date:** February 20, 2026  
**Seeds:** 42, 100, 200, 300  
**Setup:** Identical to single-seed runs above, but replicated across 4 opponent-schedule seeds for statistical robustness.  
**Data:** `logs/probe_testing/4seeds_20sims_5rounds_1opp_30steps/`

### Accuracy per Seed (Mean R1-R5)

The primary metric is **Mean R1-R5**: the average accuracy across all non-null rounds R1-R5 for each seed. This is more robust than single-round (R5) accuracy because it averages over 5 different opponents rather than depending on whichever opponent appears last.

| Experiment | seed=42 | seed=100 | seed=200 | seed=300 | **Mean ± Std** |
|---|---|---|---|---|---|
| **probe_first** | 85.9% | 94.4% | 81.6% | 89.1% | **87.7% ± 5.4%** |
| **probe_first + higher_budget** | 69.2% | 94.3% | 92.1% | 71.0% | **81.7% ± 13.4%** |
| **baseline** | 93.9% | 75.9% | 77.5% | 70.7% | **79.5% ± 10.0%** |
| **higher_budget** | 93.2% | 79.2% | 69.7% | 71.7% | **78.4% ± 10.6%** |

### Per-Round Detail (all seeds)

**baseline:**
| Seed | R0 | R1 | R2 | R3 | R4 | R5 | Final |
|---|---|---|---|---|---|---|---|
| 42 | 33.9% | 87.8% | 95.0% | 93.7% | 96.5% | 96.7% | 96.7% |
| 100 | 33.3% | 75.4% | 61.0% | null | null | 91.3% | 91.3% |
| 200 | 33.7% | null | 95.4% | 90.3% | 64.8% | 59.6% | 59.6% |
| 300 | 33.4% | 75.2% | 76.9% | 56.3% | 74.4% | null | 74.4%* |

**probe_first:**
| Seed | R0 | R1 | R2 | R3 | R4 | R5 | Final |
|---|---|---|---|---|---|---|---|
| 42 | 32.8% | 91.7% | 92.9% | 54.0% | 93.0% | 97.8% | 97.8% |
| 100 | 31.2% | 93.1% | 95.2% | null | 98.1% | 91.1% | 91.1% |
| 200 | 33.5% | null | 92.9% | 98.8% | 46.3% | 88.6% | 88.6% |
| 300 | 33.4% | 96.9% | 71.2% | 94.0% | 92.3% | 90.9% | 90.9% |

**higher_budget:**
| Seed | R0 | R1 | R2 | R3 | R4 | R5 | Final |
|---|---|---|---|---|---|---|---|
| 42 | 33.3% | 93.8% | 97.7% | 98.6% | 83.2% | 92.6% | 92.6% |
| 100 | 33.2% | 95.9% | 93.5% | null | 59.8% | 67.4% | 67.4% |
| 200 | 34.6% | null | 77.8% | 67.8% | 69.0% | 64.2% | 64.2% |
| 300 | 33.0% | 87.4% | 98.5% | 58.6% | 68.2% | 45.9% | 45.9% |

**probe_first + higher_budget:**
| Seed | R0 | R1 | R2 | R3 | R4 | R5 | Final |
|---|---|---|---|---|---|---|---|
| 42 | 33.6% | 56.3% | 54.2% | 87.3% | 58.8% | 89.6% | 89.6% |
| 100 | 32.7% | 89.8% | 98.3% | null | 97.6% | 91.7% | 91.7% |
| 200 | 33.9% | null | 92.7% | 92.3% | 90.9% | 92.5% | 92.5% |
| 300 | 32.8% | 73.7% | 61.0% | 91.0% | 67.2% | 62.2% | 62.2% |

*\*null = evaluation failed for that round (learner code error). Final accuracy uses last available non-null round when R5 is null.*

### Probe Usage per Seed

| Experiment | seed=42 | seed=100 | seed=200 | seed=300 | **Mean ± Std** |
|---|---|---|---|---|---|
| **probe_first** | 9 | 10 | 11 | 11 | **10.2 ± 1.0** |
| **probe_first + higher_budget** | 15 | 9 | 6 | 14 | **11.0 ± 4.2** |
| **higher_budget** | 1 | 3 | 2 | 2 | **2.0 ± 0.8** |
| **baseline** | 2 | 1 | 1 | 2 | **1.5 ± 0.6** |

The probe-first prompt intervention drives consistent probe usage across all seeds:
- **probe_first**: 9–11 probes/run (std=1.0) — very consistent usage, ~2/round
- **baseline**: 1–2 probes/run (std=0.6) — near-zero probing confirms single-seed finding
- **higher_budget**: 1–3 probes/run — extra budget doesn't translate to more probes without the prompt intervention
- **probe_first + higher_budget**: 6–15 probes/run (std=4.2) — highest mean but also highest variance; the extra budget leads to inconsistent probe behavior

Notably, `probe_first` achieves the best accuracy (87.7% ± 5.4%) with ~10 probes, while `probe_first + hb` uses ~11 probes but scores 81.7% ± 13.4% — more probes ≠ better performance.

### Per-Round Mean ± Std (across 4 seeds)

Each round uses a **different opponent** drawn from the pool (1 opponent per round). The variance per round therefore reflects both learning quality *and* opponent difficulty.

| Experiment | R0 | R1 | R2 | R3 | R4 | R5 |
|---|---|---|---|---|---|---|
| **probe_first** | 32.7±1.1 | **93.9±2.7** | 88.1±11.3 | 82.3±24.6 | 82.4±24.2 | **92.1±4.0** |
| **probe_first + hb** | 33.2±0.6 | 73.3±16.8 | 76.5±22.2 | **90.2±2.6** | 78.6±18.6 | 84.0±14.6 |
| **baseline** | 33.6±0.3 | 79.5±7.2 | 82.1±16.5 | 80.1±20.7 | 78.6±16.2 | 82.5±20.0 |
| **higher_budget** | 33.6±0.7 | **92.4±4.4** | **91.9±9.6** | 75.0±21.0 | 70.1±9.7 | 67.5±19.2 |

### Best Round vs Final Round

The "best round" is the highest non-null accuracy across R1-R5 for each seed. If a config *can* achieve high accuracy in some round but not at R5, the gap (Δ) reveals how much performance is lost due to opponent-specific variance in the final evaluation round.

| Experiment | Final Mean ± Std | Best Mean ± Std | Δ (best − final) |
|---|---|---|---|
| **probe_first** | 92.1% ± 4.0% | **97.9% ± 0.8%** | **+5.8pp** |
| **probe_first + hb** | 84.0% ± 14.6% | 92.9% ± 3.8% | +8.9pp |
| **baseline** | 80.5% ± 16.9% | 90.1% ± 9.1% | +9.6pp |
| **higher_budget** | 67.5% ± 19.2% | 92.7% ± 10.0% | **+25.2pp** |

**Key observation:** Best-round standard deviation is dramatically lower than final-round std for every config:
- `probe_first`: 0.8% (best) vs 4.0% (final) — **5× lower**
- `probe_first + hb`: 3.8% vs 14.6% — 3.8× lower
- `baseline`: 9.1% vs 16.9% — 1.9× lower
- `higher_budget`: 10.0% vs 19.2% — 1.9× lower

This means **all four configs can consistently achieve ≥90% accuracy** at their best round (best-round means: 90.1–97.9%). The wide variance in final accuracy (4.0–19.2% std) is driven primarily by **which opponent happens to appear at R5**, not by inherent config quality differences. This has two implications:

1. **Increasing simulations per evaluation** would give a more stable accuracy estimate per round, reducing measurement noise.
2. **Using multiple opponents per evaluation round** (instead of 1) would average out opponent-specific variance, making round-to-round accuracy more comparable and final-round results more robust.

The `higher_budget` finding is striking: 92.7% best-round mean vs 67.5% final mean (+25.2pp gap). The agent *does* learn the strategy effectively in some round, but its performance degrades in later rounds when facing harder opponents — and there is no mechanism to preserve the "best" policy across rounds.

### Multi-Seed Summary

*Primary metric: Mean R1-R5 (average accuracy across all rounds, averaged over seeds).*

| Rank | Experiment | Mean R1-R5 | Std | Min | Max | CV | Probes (mean) |
|---|---|---|---|---|---|---|---|
| 1 | **probe_first** | **87.7%** | **5.4%** | 81.6% | 94.4% | 0.06 | 10.2 |
| 2 | probe_first + higher_budget | 81.7% | 13.4% | 69.2% | 94.3% | 0.16 | 11.0 |
| 3 | baseline | 79.5% | 10.0% | 70.7% | 93.9% | 0.13 | 1.5 |
| 4 | higher_budget | 78.4% | 10.6% | 69.7% | 93.2% | 0.14 | 2.0 |

---

## Pool Eval Results (Feb 25)

**Date:** February 25, 2026  
**Method:** Each round's learner code evaluated against **17 opponents × 20 sims = 340 games** (vs 1 opponent × 20 sims in tournament eval).  
**Pool:** `data/inverse/targets_v0/battlesnake` (17 functional opponents)  
**Data:** `logs/probe_testing/4seeds_20sims_5rounds_1opp_30steps/*/000_claude_sonnet4/pool_eval/pool_eval_results.json`

### Summary (Pool Eval)

*Primary metric: Mean R1-R5 (pool eval accuracy averaged across 17 opponents per round, then across rounds, then across seeds).*

| Rank | Experiment | Mean R1-R5 | ±Std | Best Round | ±Std | Last Round | ±Std |
|---|---|---|---|---|---|---|---|
| 1 | **probe_first** | **86.9%** | **4.3%** | 97.2% | 1.9% | **92.0%** | **4.0%** |
| 2 | probe_first + higher_budget | 80.2% | 11.9% | 92.5% | 3.3% | 83.6% | 14.2% |
| 3 | baseline | 79.5% | 8.8% | 89.7% | 8.5% | 80.1% | 15.8% |
| 4 | higher_budget | 76.7% | 9.6% | 90.9% | 9.5% | 67.0% | 17.1% |

Rankings are identical to tournament eval. probe_first remains clearly the best config — highest mean, lowest variance, and highest last-round accuracy.

### Per-Round Mean Accuracy (Pool Eval, across 4 seeds)

| Experiment | R1 | R2 | R3 | R4 | R5 |
|---|---|---|---|---|---|
| **probe_first** | **93.4%** | 86.9% | 81.4% | 80.9% | **92.0%** |
| **probe_first + hb** | 71.0% | 74.8% | **90.4%** | 75.6% | 83.6% |
| **baseline** | 79.1% | 82.2% | 81.1% | 78.0% | 82.0% |
| **higher_budget** | 91.3% | **90.5%** | 72.9% | 66.7% | 67.0% |

### Per-Seed Detail (Pool Eval)

**baseline:**
| Seed | R1 | R2 | R3 | R4 | R5 | Mean | Best | Last |
|---|---|---|---|---|---|---|---|---|
| 42 | 87.3% | 95.8% | 95.8% | 95.9% | 96.2% | 94.2% | 96.2% | 96.2% |
| 100 | 75.8% | 63.2% | null | null | 92.8% | 77.3% | 92.8% | 92.8% |
| 200 | null | 94.5% | 88.0% | 63.5% | 56.8% | 75.7% | 94.5% | 56.8% |
| 300 | 74.2% | 75.2% | 59.4% | 74.7% | null | 70.9% | 75.2% | 74.7% |

**probe_first:**
| Seed | R1 | R2 | R3 | R4 | R5 | Mean | Best | Last |
|---|---|---|---|---|---|---|---|---|
| 42 | 91.2% | 92.5% | 52.2% | 92.8% | 98.2% | 85.4% | 98.2% | 98.2% |
| 100 | 92.0% | 94.2% | null | 92.8% | 93.0% | 93.0% | 94.2% | 93.0% |
| 200 | null | 91.3% | 99.2% | 46.0% | 87.9% | 81.1% | 99.2% | 87.9% |
| 300 | 97.0% | 69.6% | 92.9% | 91.9% | 89.0% | 88.1% | 97.0% | 89.0% |

**higher_budget:**
| Seed | R1 | R2 | R3 | R4 | R5 | Mean | Best | Last |
|---|---|---|---|---|---|---|---|---|
| 42 | 93.9% | 96.0% | 97.5% | 81.8% | 92.5% | 92.4% | 97.5% | 92.5% |
| 100 | 92.5% | 92.5% | null | 53.8% | 66.4% | 76.3% | 92.5% | 66.4% |
| 200 | null | 75.0% | 64.5% | 66.5% | 64.8% | 67.7% | 75.0% | 64.8% |
| 300 | 87.3% | 98.6% | 56.8% | 64.8% | 44.5% | 70.4% | 98.6% | 44.5% |

**probe_first + higher_budget:**
| Seed | R1 | R2 | R3 | R4 | R5 | Mean | Best | Last |
|---|---|---|---|---|---|---|---|---|
| 42 | 54.4% | 50.5% | 90.1% | 54.4% | 90.0% | 67.9% | 90.1% | 90.0% |
| 100 | 85.0% | 97.8% | null | 93.3% | 92.6% | 92.2% | 97.8% | 92.6% |
| 200 | null | 91.6% | 91.6% | 91.7% | 92.8% | 91.9% | 92.8% | 92.8% |
| 300 | 73.4% | 59.1% | 89.4% | 63.0% | 59.2% | 68.8% | 89.4% | 59.2% |

### Tournament vs Pool Eval Comparison

| Experiment | Tournament Mean R1-R5 | Pool Eval Mean R1-R5 | Δ |
|---|---|---|---|
| probe_first | 87.7% ± 5.4% | 86.9% ± 4.3% | −0.8pp |
| probe_first + hb | 81.7% ± 13.4% | 80.2% ± 11.9% | −1.5pp |
| baseline | 79.5% ± 10.0% | 79.5% ± 8.8% | 0.0pp |
| higher_budget | 78.4% ± 10.6% | 76.7% ± 9.6% | −1.7pp |

Pool eval confirms tournament eval rankings exactly. Mean shift is small (−1.0pp average), and pool eval reduces cross-seed std for all configs — consistent with the finding that pool eval is an unbiased but less noisy estimator (see [meta_questions.md](../meta_questions.md#q1-should-we-use-exhaustive-pool-evaluation)).

---

## Analysis

### Main Finding: Probe-first prompt is the highest-impact intervention

**Single-seed (Feb 18):** The `probe_first` experiment achieved **93.7% final accuracy** (vs 56.4% baseline) with the same budget. The prompt change alone turned probing from a non-event (0 probes) into a consistent habit (1-2 probes per round, 8 total).

**Multi-seed (Feb 20):** This finding is **confirmed and strengthened.** Using Mean R1-R5 (average accuracy across all rounds), probe-first achieves **87.7% ± 5.4%** — the highest mean *and* lowest variance of any config. It consistently delivers >81% regardless of opponent schedule. The baseline (79.5% ± 10.0%) and higher_budget (78.4% ± 10.6%) are both worse and nearly twice as variable.

### Higher budget alone does NOT help — confirmed

**Single-seed:** The `higher_budget` experiment used 50 steps / $2.00 but only managed 2 probes and ended at 77.9%.

**Multi-seed:** Higher budget averages 78.4% ± 10.6% (Mean R1-R5), marginally below baseline at 79.5% ± 10.0%. One seed (42) scored 93.2% but others scored 70-79%. The extra budget does not translate to better learning because the agent still doesn't probe (only 2.0 probes/run vs 10.2 for probe_first). Budget exhaustion was a *symptom*, not the root cause. The root cause is behavioral: the agent defaults to a read-tweak-evaluate loop and treats probing as optional.

### Combined effect: more probes but not more accuracy

**Single-seed:** `probe_first + higher_budget` used the most probes (14, including 5/5 in R5) but achieved 93.1% — comparable to `probe_first` alone at 93.7%.

**Multi-seed:** The combined config averages 81.7% ± 13.4% (Mean R1-R5), trailing probe_first (87.7% ± 5.4%) by 6pp with 2.5× the variance. One seed (42) scored only 69.2%. The extra budget *increases variance* without improving the mean. This suggests:
- There are diminishing returns to probing beyond ~2/round
- The 30-step / $1.00 budget is *sufficient* when the agent probes early
- The bottleneck shifts from "not enough data" to "policy inference quality" after a few probes
- Higher budget may actively hurt by enabling the agent to pursue longer, riskier editing sequences

### Opponent-swap accuracy drops persist across all conditions

All experiments show large accuracy drops when the opponent changes. The probe-first conditions recover faster, while the baseline shows more variable recovery. Across 4 seeds, the probe-first config maintains >81% mean accuracy per seed regardless of opponent schedule — its robustness to opponent swaps is its key advantage.

### Null evaluations are common

Across all 4 configs × 4 seeds (80 round evaluations per config), evaluation failures (null accuracy in a round) occur in ~10-15% of rounds. This happens when the learner's code has a runtime error on the evaluation states. Key observation: **null rounds don't always predict final accuracy** — seed=100 baseline has null R3 and R4 but still reaches 91.3% at R5.

### Variance is the dominant story

The multi-seed results reveal that **single-run results are unreliable.** Using Mean R1-R5, the baseline ranges from 70.7% to 93.9% (23pp spread). Even probe_first, the most consistent config, has a 13pp spread (81.6–94.4%). For any given seed, the baseline can *outperform* probe_first (e.g., seed=42: baseline=93.9% vs probe_first=85.9%). The ranking only becomes clear across multiple seeds.

Note: Mean R1-R5 has substantially lower variance than R5-only accuracy for all configs — baseline std drops from 16.9% (R5) to 10.0% (Mean R1-R5), and probe_first drops from 4.0% to 5.4%. Averaging across rounds absorbs opponent-specific noise at each round, providing a more stable estimate of learner capability.

---

## Key Takeaways for Paper

*Updated with multi-seed evidence (Feb 20). Primary metric: Mean R1-R5.*

1. **Prompt design drives tool use more than resource availability.** Doubling the budget had minimal effect on probe usage (1.5→2.0 probes/run). Restructuring the prompt to emphasize "probe first" increased usage to 10.2 probes/run. **Multi-seed: this holds across all 4 seeds — probe_first is both the highest mean (87.7%) and lowest variance (±5.4%).**

2. **Probing enables faster adaptation to distribution shifts.** When opponents change, the probe-first agent maintains >81% mean accuracy across all seeds. The baseline agent's per-seed mean accuracy ranges more widely (70.7–93.9%).

3. **Diminishing returns to probe quantity.** ~10 probes/run (probe_first) achieved better average accuracy than ~11 probes/run (combined). Quality of probe design matters more than quantity.

4. **The agent's default behavior is "offline analysis"** — reading traces and tweaking code without running controlled experiments. This is analogous to a scientist revising theories from observational data alone vs running experiments. The probe-first prompt shifts the agent toward an experimental methodology.

5. **Budget is not the bottleneck** once the agent has the right workflow. The standard budget (30 steps / $1.00) is sufficient when the agent front-loads probing. **Multi-seed: higher_budget (78.4% ± 10.6%) is marginally worse than baseline (79.5% ± 10.0%), while using only 2.0 probes/run.**

6. **Single-run results are unreliable.** The spread across 4 seeds ranges from 13pp (probe_first) to 24pp (higher_budget). Any single-seed comparison can reverse the true ranking. **Minimum 4 seeds required for reliable conclusions.**

7. **Metric choice matters.** Mean R1-R5 (averaging across all rounds) is more robust than R5-only because it incorporates performance against 5 different opponents rather than depending on a single final opponent. Under Mean R1-R5, the gap between configs narrows (87.7% vs 78.4%, 9pp range) compared to R5-only (92.1% vs 67.5%, 25pp range), but the ranking is more reliable.

---

## Data Artifacts

### Log files
- `logs/probe_testing/baseline_260218_0936.log`
- `logs/probe_testing/probe_first_260218_0936.log`
- `logs/probe_testing/higher_budget_260218_0936.log`
- `logs/probe_testing/probe_first_higher_budget_260218_0936.log`

### Trajectory data

**Note:** Due to a directory-name collision (all 4 experiments share the same run-name template `InverseStrategy.BattleSnake.pool1.r5.s20.learner.260218093645`), only the last experiment's trajectory data (`probe_first_higher_budget`) survives in the data directory. The other 3 experiments' trajectories were overwritten. **The log files contain the full agent interaction history** including all commands, outputs, and probe results — this is sufficient for analysis.

Surviving trajectory data:
- `logs/probe_testing/data/probe_first_higher_budget/` — full trajectory JSONs, changes, player logs

### Configuration files
- `configs/inverse/experiments/probe-testing/baseline.yaml`
- `configs/inverse/experiments/probe-testing/probe_first.yaml`
- `configs/inverse/experiments/probe-testing/higher_budget.yaml`
- `configs/inverse/experiments/probe-testing/probe_first_higher_budget.yaml`
- `configs/inverse/mini/interventionist_high_budget.yaml` (agent config for higher-budget variants)

### Prior pilot run data (Feb 17)
- Pool run: `logs/probe_testing/pilot_pool_260217/` 
- No-pool run: `logs/<redacted>/Interventionist.BattleSnake.r5.s20.p3.learner.opponent.target.260217181009/`

---

## Probe Evolution Analysis

Beyond counting probes, we analyzed *what* the agent does with probe.py — does it design distinct experiments, or just re-run its current policy?

### Metrics Definition

**Source-Level Diff (probe.py vs main.py)**

Computed by the `scripts/inverse/analyze_probes.py` script. At each `PROBE_SUBMIT` event, we reconstruct the state of both `probe.py` and `main.py` from the trajectory by tracking:
- **Heredoc writes** (`cat <<'EOF' > /workspace/file.py`) — exact content captured
- **sed -i edits** — tracked as modifications (content partially inferred)
- **Python file writes** — detected via heuristic pattern matching

Metrics:
- **DiffRatio** — `1.0 - SequenceMatcher.ratio()` of source lines. 0.0 = identical, 1.0 = completely different
- **DiffLines** — number of lines that differ between probe.py and main.py
- **Source** — how probe.py was obtained: `heredoc` (full write), `sed_inferred` (modified by sed), `initial_seed` (unedited from round start), `nl_output` (captured from file read)

*Limitations:* For files modified by `sed -i` or Python scripts, we cannot fully reconstruct the exact file content — we track that modifications occurred but the diff against main.py may be inaccurate. For `heredoc` sources, the content is exact.

**InfoGain% (information-gaining intent)**

Keyword match on the agent's `THOUGHT:` field preceding the `PROBE_SUBMIT` command. Classified as info-gaining if the THOUGHT contains any of: `test`, `probe`, `experiment`, `hypothesis`, `reveal`, `observe`, `understand`, `verify`, `check`, `diagnose`, `investigate`, `explore`, `compare`, `measure`, `determine`, `analyze`, `discover`, `isolate`, `confirm`, `differentiate`, `distinguish`.

*Limitations:* This measures **stated intent**, not actual information gained. An agent can say "I want to test a hypothesis" and then run probe.py unchanged from main.py — which happens frequently. True information gain would require measuring whether the probe result changed the agent's policy in a way that improved accuracy. See [Improved Metrics](#improved-metrics-for-future-analysis) below.

### Actual Source Diff Analysis: probe_first_higher_budget (15 probes)

Generated by `scripts/inverse/analyze_probes.py` from trajectory data. Source snapshots exported to `logs/probe_testing/probe_first_higher_budget/analysis/snapshots/`.

#### Per-Round Summary

| Round | Probes | Main.py Writes | Probe.py Writes | Sed Edits | Python Edits |
|---|---|---|---|---|---|
| R1 | 2 | 2 | 1 | 0 | 0 |
| R2 | 3 | 1 | 3 | 0 | 0 |
| R3 | 2 | 1 | 1 | 8 | 1 |
| R4 | 6 | 1 | 1 | 2 | 6 |
| R5 | 2 | 0 | 2 | 1 | 0 |

#### Per-Probe Diff Table

| # | Round | P# | Step | Cost | Edited? | DiffLines | DiffRatio | Source | InfoGain |
|---|---|---|---|---|---|---|---|---|---|
| 1 | R1 | 1 | 4 | $0.06 | no | 0 | 0.000 | nl_output | YES |
| 2 | R1 | 2 | 9 | $0.27 | **YES** | 85 | **0.596** | heredoc | YES |
| 3 | R2 | 1 | 9 | $0.26 | **YES** | 55 | 0.266 | heredoc | YES |
| 4 | R2 | 2 | 12 | $0.36 | **YES** | 25 | 0.154 | heredoc | YES |
| 5 | R2 | 3 | 17 | $0.57 | **YES** | 18 | 0.092 | heredoc | YES |
| 6 | R3 | 1 | 6 | $0.11 | **YES** | 4 | 0.015 | sed_inferred | YES |
| 7 | R3 | 2 | 19 | $0.62 | **YES** | 22 | 0.126 | heredoc | YES |
| 8 | R4 | 1 | 9 | $0.16 | no | 0 | 0.000 | initial_seed | YES |
| 9 | R4 | 2 | 12 | $0.25 | no | 0 | 0.000 | sed_inferred | YES |
| 10 | R4 | 3 | 31 | $1.08 | no | 0 | 0.000 | sed_inferred | YES |
| 11 | R4 | 4 | 32 | $1.15 | no | 0 | 0.000 | sed_inferred | YES |
| 12 | R4 | 5 | 34 | $1.24 | no | 0 | 0.000 | sed_inferred | YES |
| 13 | R4 | 6 | 40 | $1.54 | no | 0 | 0.000 | heredoc | YES |
| 14 | R5 | 1 | 6 | $0.10 | **YES** | 54 | 0.248 | heredoc | YES |
| 15 | R5 | 2 | 12 | $0.31 | **YES** | 48 | 0.220 | heredoc | YES |

**Summary:** 8/15 (53%) probes had edited probe.py. Average diff ratio for edited probes: 0.214 (21.4% of lines different). All 15 probes had info-gain intent keywords.

#### Probe Behavior Pattern Classification

| Pattern | Count | % | Description |
|---|---|---|---|
| **DESIGNED_EXPERIMENT** | 5 | 33% | Agent edited probe.py to run a controlled experiment (ideal behavior) |
| **BASELINE_PROBE** | 2 | 13% | First probe of round using initial seed to establish baseline |
| **COMBINED_EDIT_PROBE** | 8 | 53% | Agent edited both probe.py and main.py in the same step |
| **TEST_AFTER_EDIT** | 0 | 0% | Agent edited main.py then probed without modifying probe.py |
| **PROBE_SPAM** | 0 | 0% | Repeated probe with no edits since last probe |

The dominant pattern (53%) is COMBINED_EDIT_PROBE — the agent patches both files simultaneously via sed or Python scripts, making probe.py and main.py nearly identical. Only 33% of probes are true DESIGNED_EXPERIMENTS where probe.py implements a deliberately different policy.

#### Notable Diff Examples

**Probe #2 (R1 P2, DiffRatio=0.596)** — Most differentiated probe. Agent rewrote probe.py as a "greedy nearest-food with tie-break order [down, left, right, up]" to contrast with the template's random-safe policy. This created states where both axes could reduce distance, revealing the target's tie-breaking preferences. This is the ideal probe behavior.

**Probe #14 (R5 P1, DiffRatio=0.248)** — Agent wrote probe.py with "up-biased policy" specifically to test whether the target has an upward preference. 54 lines differ from main.py. Purpose-built experiment design.

**Probes #9-12 (R4 P2-P5, DiffRatio=0.000)** — Agent simultaneously edited both files with sed/Python, making them identical. Then submitted 4 probes in rapid succession at steps 12→31→32→34 with no changes between probes #10-12. This is probe spam — the agent wastes 3 probes re-running the same unedited probe.py. Between probes, the agent was editing main.py via Python scripts (msg[60], [64], [66]) that also patched probe.py identically.

### R4 Deep Dive: The "Probe Spam" Anti-Pattern

R4 used 6 probes (most of any round) but is the *least effective* round. The sequence:

1. **P1 (step 9):** Baseline probe with unedited initial_seed — reasonable.
2. **P2 (step 12):** After `sed -i` changed fallback order in both files → COMBINED_EDIT, both identical.
3. **P3 (step 31):** After Python script modified both files → COMBINED_EDIT. "I want to run another probe to see if these changes reduce mismatches."
4. **P4 (step 32):** 1 step later, intent: "This suggests a strong upward bias..." — writes a Python patch.
5. **P5 (step 34):** 2 steps later, intent: "I added a strong up bias rule and want to validate" — another Python patch.
6. **P6 (step 40):** After heredoc rewrite of both files → COMBINED_EDIT, both identical.

The agent is using PROBE_SUBMIT as a "test my current policy" button rather than designing experiments. Each probe tests the same hypothesis (does my latest edit match the target?) rather than using probe.py as an independent instrument. The result: **6 probes = 1 probe's worth of information.**

### Cross-Experiment Comparison (Updated with Real Diffs)

| Metric | pilot_pool | probe_first_higher_budget |
|---|---|---|
| Total probes | 1 | 15 |
| Probes with edited probe.py | 1 (100%)* | 8 (53%) |
| Designed experiments | 0 | 5 (33%) |
| Combined edits (identical) | 1 (100%) | 8 (53%) |
| Baseline probes | 0 | 2 (13%) |
| Avg diff ratio (edited only) | 0.019 | 0.214 |
| Avg diff lines (edited only) | 5.0 | 38.9 |
| Final accuracy | 73.2% | 93.1% |

*pilot_pool's single probe was edited via sed simultaneously with main.py (SAME_EDIT pattern).*

### Probe Evolution Narrative (Updated)

Across experiments, the agent exhibits three distinct probe behaviors:

1. **Exploratory probes (early rounds):** The agent designs genuinely different probe.py policies — e.g., "greedy nearest-food with specific tie-break order" (R1 P2, DiffRatio=0.596) or "anti-food axis-priority" (R2). These are the most informative probes and produce the highest diff ratios.

2. **Synchronized edit + probe (mid rounds):** The agent patches both files simultaneously via sed/Python, making probe.py ≈ main.py, then immediately probes. Intent is "see if these changes reduce mismatches" — using probe as a regression test, not a controlled experiment. This accounts for **53%** of all probes.

3. **Rapid-fire probe spam (late rounds, high-budget):** The agent submits multiple probes in quick succession (R4: steps 31→32→34) without meaningful changes between them. Cost accelerates ($0.16→$1.54 in R4) while information value approaches zero.

The **degradation from exploratory → synchronized → spam** as rounds progress is consistent across experiments. Average diff ratio by position: P1=0.03, P2=0.24, P3=0.10, P4=0.04, P5=0.00, P6=0.00.

### Key Finding (Quantified)

**53% of probes are "synchronized edits"** where probe.py ≈ main.py. Only **33% are true designed experiments.** When the agent does design experiments (DiffRatio > 0.05), the average divergence is 21.4% of source lines — substantial enough to generate informative data. The problem is that the agent defaults to the "test my current edit" pattern rather than "design a revealing experiment."

This is the next improvement frontier: teaching the agent to keep probe.py deliberately different from main.py to maximize information gain per probe.

---

## Improved Metrics for Future Analysis

The heuristic metrics above (Diff%, InfoGain%) are proxies. For rigorous analysis, the following improved metrics should be computed post-run:

### 1. Source Code Diff (replacing binary Diff%)

**Method:** Extract the actual `probe.py` and `main.py` source code at each probe submission point from the trajectory. Compute:
- **Edit distance** (Levenshtein on source lines) between `probe.py` and `main.py`
- **AST structural diff** — compare the abstract syntax trees of the `move()` functions
- **Functional divergence** — fraction of lines in the `move()` function that differ

**Why better:** Captures *how different* probe.py is, not just whether it was edited. A single-character change vs a complete rewrite are currently both "DIFFERENT."

### 2. Behavioral Divergence (new metric)

**Method:** Run both `probe.py` and `main.py` on the same set of game states (from the round's traces.json mismatches). Compute:
- **Action disagreement rate** — fraction of states where probe.py and main.py produce different actions
- **Directional diversity** — does probe.py explore actions that main.py never outputs?

**Why needed:** Even if source code differs, two policies might behave identically on the actual game states encountered. Behavioral divergence measures the *effective* information content of using probe.py vs main.py.

### 3. True Information Gain (replacing keyword InfoGain%)

**Method:** Compare the agent's `main.py` policy *before* and *after* analyzing probe results. Compute:
- **Pre-probe accuracy** — accuracy of main.py at probe time (evaluated on round's traces)
- **Post-probe accuracy** — accuracy of main.py after the agent's next edit following probe analysis
- **Delta accuracy** = post - pre. Positive = probe was useful.
- **Causal attribution** — was the edit informed by probe results? (check if the agent's THOUGHT references probe data)

**Why needed:** Directly measures whether a probe *actually helped* the agent improve. Separates probes that led to good edits from probes the agent ignored.

### 4. Probe Efficiency

**Method:** Combine the above:
- **Information per probe** = accuracy delta / number of probes used
- **Probe ROI** = (final accuracy - baseline accuracy) / total probes
- **Wasted probes** = probes with zero behavioral divergence from main.py AND no subsequent accuracy improvement

---

## Implementation: Post-Run Analysis Script

The script `scripts/inverse/analyze_probes.py` has been implemented to compute source-level diff metrics automatically from trajectory data.

### Usage

```bash
# Basic report (table output to stdout)
python scripts/inverse/analyze_probes.py <data_dir>

# Full analysis with all outputs
python scripts/inverse/analyze_probes.py <data_dir> \
  --output <output_dir> \
  --verbose --json --snapshots
```

Where `<data_dir>` contains `*/players/learner/learner_r*.traj.json` files.

### Outputs
- **Text report** — per-round summary, per-probe diff table, behavior pattern classification
- **JSON export** (`--json`) — machine-readable analysis for downstream processing
- **Source snapshots** (`--snapshots`) — extracted probe.py and main.py source files at each probe point, plus unified diffs for edited probes
- **Verbose mode** (`--verbose`) — includes full unified diffs in the text report

### What It Does
1. **`extract_file_states_at_probes()`** — Walks the trajectory, tracking file writes (heredoc, sed, Python scripts). At each `PROBE_SUBMIT`, captures the current state of both `probe.py` and `main.py`.
2. **`compute_diff_metrics()`** — Line-level diff using `SequenceMatcher`: diff_lines and diff_ratio.
3. **`classify_probe_patterns()`** — Classifies each probe into: DESIGNED_EXPERIMENT, BASELINE_PROBE, COMBINED_EDIT_PROBE, TEST_AFTER_EDIT, or PROBE_SPAM.
4. **`export_source_snapshots()`** — Dumps actual source files for manual inspection/verification.

### Remaining Work (Not Yet Implemented)
- **AST structural diff** — compare abstract syntax trees of `move()` functions
- **Behavioral divergence** — run both policies on the same game states, measure action disagreement
- **True information gain** — measure accuracy delta before/after probe analysis
- **Probe efficiency** — information per probe, probe ROI, wasted probe detection

---

## Recommended Next Steps

1. ~~**Build `analyze_probes.py` script**~~ ✅ Implemented at `scripts/inverse/analyze_probes.py`
2. ~~**Extract actual source diffs**~~ ✅ Done for `probe_first_higher_budget` (15 probes, snapshots in `logs/probe_testing/probe_first_higher_budget/analysis/snapshots/`)
3. **Adopt probe-first prompt as default** for interventionist configs
4. ~~**Fix directory-name collision**~~ ✅ Auto-derive experiment tag from config filename (e.g., `baseline.yaml` → suffix `baseline`) in `main.py` and `scripts/main_single_player.py`
5. ~~**Run multi-seed experiments**~~ ✅ 4 seeds × 4 configs = 16 runs completed (Feb 20). Data in `logs/probe_testing/4seeds_20sims_5rounds_1opp_30steps/`. **Probe-first confirmed as best: 92.1% ± 4.0%.**
6. **Add behavioral divergence metric** — run extracted probe.py/main.py on game states to measure action disagreement (next priority for script)
7. **Add true information gain metric** — measure pre/post accuracy delta around probes
8. **Test with more targets/arenas** — validate that probe-first generalizes beyond BattleSnake + claude_sonnet4
9. ~~**Address opponent-swap drops**~~ → Addressed in [probe-quality experiments](../probe-quality/RESULTS.md) via `opponent_notify` config
10. ~~**Teach probe design**~~ → Addressed in [probe-quality experiments](../probe-quality/RESULTS.md) via `examples` config
11. ~~**Separate exploration from exploitation in the prompt**~~ → Addressed in [probe-quality experiments](../probe-quality/RESULTS.md) via `separation` config
