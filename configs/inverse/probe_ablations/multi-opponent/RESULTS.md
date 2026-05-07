# Multi-Opponent Experiment Results

**Date:** February 20–23, 2026  
**Arena:** BattleSnake  
**Target:** `claude_sonnet4` (fixed)  
**Learner:** `gpt-5` (via local LLM proxy)  
**Tournament:** Interventionist with opponent pool  
**Pool:** `targets_v0/battlesnake` (18 strategies)  
**Seeds:** 42, 100, 200, 300  
**Rounds:** 5 (+ round 0 baseline)  
**Simulations per round:** 20 (split as 10 per opponent)  
**Opponents per round:** 2  
**Budget:** 30 steps / $1.00 (standard)

**Contents:** [Summary](#summary) · [Detailed Per-Round](#detailed-per-round-results-pool-eval) · [Analysis](#analysis) · [1-opp vs 2-opp Comparison](#1-opponent-vs-2-opponent-comparison-pool-eval) · [Conclusions](#conclusions) · [Recommendations](#recommendations) · [Appendix: v1 Notify Configs](#appendix-v1-notify-configs-deprecated) · [Data Artifacts](#data-artifacts)

### Evaluation Methodology

**Pool Evaluation** (`run_pool_eval.py`): After each tournament run, the learner's code from every round is evaluated post-hoc against **all 17 functional opponents** in the pool (20 sims each). This gives a robust accuracy estimate that is not biased by which random opponent(s) the learner happened to face during the tournament. Each accuracy number below is an average across 17 opponents × 20 sims = 340 games.

Previous results (in-tournament accuracy) only measured against the 2 randomly-drawn opponents per round, making the metric noisy and opponent-dependent. **The pool-eval metric is the authoritative metric going forward.**

---

## Summary

| Rank | Config | Mean R1-R5 | ±Std | Best Round | ±Std | Last Round | ±Std |
|---|---|---|---|---|---|---|---|
| **1** | **probe_first_2opp** | **85.4%** | 10.3% | **94.9%** | 1.9% | 89.7% | 7.2% |
| 2 | separation_2opp | 80.7% | 8.0% | 92.4% | 3.0% | **92.4%** | **3.0%** |
| 2 | probe_first_v2_2opp | 80.7% | 7.1% | 94.0% | 2.0% | 70.1% | 14.9% |
| 4 | opponent_notify_2opp | 80.6% | **2.9%** | 90.7% | 2.3% | 83.3% | 11.8% |
| 5 | sep_opp_notify_2opp | 79.5% | 8.6% | 88.9% | 7.3% | 81.2% | 12.6% |
| 6 | separation_examples_2opp | 78.2% | 12.0% | 87.5% | 8.8% | 81.1% | 14.0% |
| 7 | examples_2opp | 76.0% | 3.0% | 92.1% | 0.5% | 87.9% | 7.2% |

*All metrics averaged over 4 seeds (ddof=0). Accuracy = mean across 17 opponents × 20 sims per opponent.*
*The `opponent_notify` and `sep_opp_notify` configs use invariant-focused framing (v2). See [Appendix](#appendix-v1-notify-configs-deprecated) for deprecated v1 results.*

---

## Detailed Per-Round Results (Pool Eval)

### probe_first_2opp (Rank 1)

| Seed | R1 | R2 | R3 | R4 | R5 | **Mean** | **Best** | **Last** |
|---|---|---|---|---|---|---|---|---|
| 42 | 91.8% | 92.3% | 92.7% | 92.6% | 92.6% | **92.4%** | 92.7% | 92.6% |
| 100 | 91.0% | 96.8% | 94.2% | 97.9% | 77.3% | **91.5%** | 97.9% | 77.3% |
| 200 | 82.3% | 90.7% | 91.3% | 92.2% | 94.9% | **90.3%** | 94.9% | 94.9% |
| 300 | 75.7% | 45.0% | 74.6% | 48.5% | 94.1% | **67.6%** | 94.1% | 94.1% |
| **AVG** | **85.2%** | **81.2%** | **88.2%** | **82.8%** | **89.7%** | **85.4%** | **94.9%** | **89.7%** |
| Std | 6.6% | 21.0% | 7.9% | 19.9% | 7.2% | 10.3% | 1.9% | 7.2% |

### separation_2opp (Rank 2, tied — best last-round)

| Seed | R1 | R2 | R3 | R4 | R5 | **Mean** | **Best** | **Last** |
|---|---|---|---|---|---|---|---|---|
| 42 | 74.4% | 74.1% | 74.3% | 94.9% | 96.3% | **82.8%** | 96.3% | 96.3% |
| 100 | 69.0% | 61.5% | 74.4% | 59.0% | 90.4% | **70.9%** | 90.4% | 90.4% |
| 200 | 75.3% | 60.3% | 85.5% | 73.9% | 88.7% | **76.8%** | 88.7% | 88.7% |
| 300 | 93.1% | 90.7% | 92.2% | 92.4% | 94.1% | **92.5%** | 94.1% | 94.1% |
| **AVG** | **77.9%** | **71.7%** | **81.6%** | **80.0%** | **92.4%** | **80.7%** | **92.4%** | **92.4%** |
| Std | 9.1% | 12.3% | 7.6% | 14.6% | 3.0% | 8.0% | 3.0% | 3.0% |

### probe_first_v2_2opp (Rank 2, tied)

| Seed | R1 | R2 | R3 | R4 | R5 | **Mean** | **Best** | **Last** |
|---|---|---|---|---|---|---|---|---|
| 42 | 91.7% | 54.3% | 51.5% | 92.5% | 53.3% | **68.7%** | 92.5% | 53.3% |
| 100 | 85.9% | 74.1% | 90.9% | 92.1% | 92.0% | **87.0%** | 92.1% | 92.0% |
| 200 | 91.7% | 97.1% | 68.5% | 91.0% | 75.0% | **84.7%** | 97.1% | 75.0% |
| 300 | 94.3% | 94.0% | 94.0% | 69.1% | 60.1% | **82.3%** | 94.3% | 60.1% |
| **AVG** | **90.9%** | **79.9%** | **76.2%** | **86.2%** | **70.1%** | **80.7%** | **94.0%** | **70.1%** |
| Std | 3.1% | 17.2% | 17.3% | 9.8% | 14.9% | 7.1% | 2.0% | 14.9% |

### opponent_notify_2opp (Rank 4)

| Seed | R1 | R2 | R3 | R4 | R5 | **Mean** | **Best** | **Last** |
|---|---|---|---|---|---|---|---|---|
| 42 | 75.3% | 79.8% | 92.8% | 56.0% | 92.8% | **79.3%** | 92.8% | 92.8% |
| 100 | 70.6% | 63.5% | 90.9% | 77.5% | 90.9% | **78.7%** | 90.9% | 90.9% |
| 200 | 91.8% | 90.8% | 56.2% | 92.3% | 63.2% | **78.8%** | 92.3% | 63.2% |
| 300 | 83.9% | 85.6% | 86.8% | 86.4% | — | **85.7%** | 86.8% | 86.4% |
| **AVG** | **80.4%** | **79.9%** | **81.7%** | **78.1%** | **82.3%** | **80.6%** | **90.7%** | **83.3%** |
| Std | 8.1% | 10.2% | 14.9% | 13.8% | 13.5% | 2.9% | 2.3% | 11.8% |

*Seed 300 R5 code failed to load (syntax error); mean computed over R1-R4.*

### sep_opp_notify_2opp (Rank 5)

| Seed | R1 | R2 | R3 | R4 | R5 | **Mean** | **Best** | **Last** |
|---|---|---|---|---|---|---|---|---|
| 42 | 78.1% | 94.0% | 79.7% | 94.0% | 94.0% | **88.0%** | 94.0% | 94.0% |
| 100 | 45.7% | 75.2% | 75.2% | 57.6% | 76.3% | **66.0%** | 76.3% | 76.3% |
| 200 | 90.8% | 92.1% | 91.1% | 91.1% | 62.9% | **85.6%** | 92.1% | 62.9% |
| 300 | 92.8% | 54.1% | 60.4% | 93.2% | 91.7% | **78.5%** | 93.2% | 91.7% |
| **AVG** | **76.8%** | **78.9%** | **76.6%** | **84.0%** | **81.2%** | **79.5%** | **88.9%** | **81.2%** |
| Std | 18.9% | 16.1% | 11.0% | 15.3% | 12.6% | 8.6% | 7.3% | 12.6% |

### separation_examples_2opp (Rank 6)

| Seed | R1 | R2 | R3 | R4 | R5 | **Mean** | **Best** | **Last** |
|---|---|---|---|---|---|---|---|---|
| 42 | 74.6% | 59.6% | 74.6% | 71.2% | 63.1% | **68.6%** | 74.6% | 63.1% |
| 100 | 91.8% | 94.6% | 98.2% | 92.2% | 97.0% | **94.7%** | 98.2% | 97.0% |
| 200 | 85.0% | 48.3% | 67.8% | 52.5% | 72.1% | **65.1%** | 85.0% | 72.1% |
| 300 | 89.3% | 57.8% | 89.7% | 92.4% | 92.3% | **84.3%** | 92.4% | 92.3% |
| **AVG** | **85.2%** | **65.1%** | **82.6%** | **77.1%** | **81.1%** | **78.2%** | **87.5%** | **81.1%** |
| Std | 6.6% | 17.6% | 12.0% | 16.6% | 14.0% | 12.0% | 8.8% | 14.0% |

### examples_2opp (Rank 7)

| Seed | R1 | R2 | R3 | R4 | R5 | **Mean** | **Best** | **Last** |
|---|---|---|---|---|---|---|---|---|
| 42 | 70.7% | 90.2% | 26.3% | 92.4% | 92.4% | **74.4%** | 92.4% | 92.4% |
| 100 | 83.6% | 53.8% | 91.2% | 47.1% | 91.2% | **73.4%** | 91.2% | 91.2% |
| 200 | 91.2% | 54.3% | 74.9% | 92.4% | 92.4% | **81.0%** | 92.4% | 92.4% |
| 300 | 92.2% | 80.2% | 61.2% | 67.6% | 75.5% | **75.3%** | 92.2% | 75.5% |
| **AVG** | **84.4%** | **69.6%** | **63.4%** | **74.9%** | **87.9%** | **76.0%** | **92.1%** | **87.9%** |
| Std | 8.6% | 16.0% | 23.9% | 19.0% | 7.2% | 3.0% | 0.5% | 7.2% |

---

## Analysis

### 1. `probe_first` remains the best overall config

`probe_first_2opp` leads in Mean R1-R5 (85.4%) and Best Round (94.9%). Three of its four seeds achieve ≥90% mean accuracy, with seed 300 being an outlier (67.6%) that drags the average down. When evaluated across all 17 opponents, the code it produces is consistently high-quality — especially at its best round, where all 4 seeds reach 92.7–97.9%.

### 2. `separation_2opp` is the strongest at the final round

While `separation_2opp` ties for second on Mean R1-R5 (80.7%), it has the **best and most stable last-round accuracy**: 92.4% ± 3.0%. This means the code the learner submits at the end consistently generalizes well across the full pool. The explore/exploit separation paradigm produces robust late-game convergence — all four seeds end above 88%.

### 3. `probe_first_v2` has a last-round problem

Despite strong Mean R1-R5 (80.7%) and Best Round (94.0%), `probe_first_v2_2opp` has the **worst last-round accuracy** (70.1% ± 14.9%). The learner peaks mid-tournament but fails to maintain quality at R5. Seed 42 drops from 92.5% at R4 to 53.3% at R5 — the learner overwrote good code with bad. This suggests the V2 prompt's exploration strategy can backfire in later rounds.

### 4. High cross-seed variance persists even with pool eval

Most configs still show ≥7% std across seeds on Mean R1-R5. The key exceptions are:
- **`examples_2opp`**: 3.0% std on Mean — but at a lower baseline (76.0%)
- **`separation_2opp`**: 3.0% std on Last Round — the most stable end-state

The variance comes from the **learning trajectory itself** (different seeds explore different code paths), not from opponent-specific measurement noise (which pool-eval eliminates).

### 5. Best Round is consistently high across all configs

Every config achieves ≥87% Best Round accuracy, and the top 4 all reach ≥92%. This confirms that **all configs can produce near-optimal code at some point** — the challenge is retaining it through subsequent rounds. The gap between Best and Last round accuracy reveals how much "regression" occurs:

| Config | Best Rnd | Last Rnd | Gap |
|---|---|---|---|
| separation_2opp | 92.4% | 92.4% | **0.0%** |
| examples_2opp | 92.1% | 87.9% | 4.2% |
| probe_first_2opp | 94.9% | 89.7% | 5.2% |
| separation_examples_2opp | 87.5% | 81.1% | 6.4% |
| opponent_notify_2opp | 90.7% | 83.3% | 7.4% |
| sep_opp_notify_2opp | 88.9% | 81.2% | 7.7% |
| probe_first_v2_2opp | 94.0% | 70.1% | **23.9%** |

`separation_2opp` has **zero regression** — its last round IS its best round. `probe_first_v2_2opp` regresses the most (23.9pp), suggesting it is the most prone to overwriting good solutions.

### 6. Upward trajectory matters

Configs like `separation_2opp` and `examples_2opp` show a clear upward trajectory (R1→R5 improves), while `probe_first_v2_2opp` shows a **downward** trajectory (R1 is often the best round). For deployment, a config that improves over time is preferable to one that peaks early.

| Config | R1 Avg | R5 Avg | Trajectory |
|---|---|---|---|
| separation_2opp | 77.9% | 92.4% | **+14.5pp ↑** |
| probe_first_2opp | 85.2% | 89.7% | +4.5pp ↑ |
| sep_opp_notify_2opp | 76.8% | 81.2% | +4.4pp ↑ |
| examples_2opp | 84.4% | 87.9% | +3.5pp ↑ |
| opponent_notify_2opp | 80.4% | 82.3% | +1.9pp ↑ |
| separation_examples_2opp | 85.2% | 81.1% | −4.1pp ↓ |
| probe_first_v2_2opp | 90.9% | 70.1% | **−20.8pp ↓** |

---

## 1-Opponent vs 2-Opponent Comparison (Pool Eval)

Both the probe-quality suite (1 opponent/round) and this multi-opponent suite (2 opponents/round) use the same pool eval methodology (17 opponents × 20 sims), enabling direct comparison. Each 2-opp config has a matching 1-opp config from the probe-quality experiments.

### Accuracy & Variance

| Config | 1-opp Mean | ±Std | 2-opp Mean | ±Std | Δ Mean |
|---|---|---|---|---|---|
| examples | 83.3% | 5.3% | 76.0% | 3.0% | −7.3pp |
| opponent_notify | 82.2% | 22.7% | 80.6% | 2.9% | −1.6pp |
| probe_first_v2 | 84.9% | 5.9% | 80.7% | 7.1% | −4.2pp |
| separation | 72.2% | 13.0% | 80.7% | 8.0% | +8.5pp |
| sep_examples | 81.1% | 6.7% | 78.2% | 12.0% | −2.9pp |
| sep_opp_notify | 87.8% | 3.9% | 79.5% | 8.6% | −8.3pp |
| **Average** | **81.9%** | | **79.3%** | | **−2.6pp** |

### Best-to-Last Gap

| Config | 1-opp Gap | 2-opp Gap | Δ |
|---|---|---|---|
| examples | +2.6pp | +4.2pp | +1.6pp |
| opponent_notify | +1.1pp | +7.4pp | +6.3pp |
| probe_first_v2 | +13.6pp | +23.9pp | +10.3pp |
| separation | +21.0pp | +0.0pp | **−21.0pp** |
| sep_examples | +20.0pp | +6.4pp | −13.5pp |
| sep_opp_notify | +5.2pp | +7.7pp | +2.5pp |
| **Average** | **+10.6pp** | **+8.3pp** | **−2.3pp** |

### Round-to-Round Volatility (within-seed std across R1-R5)

| Config | 1-opp r2r Std | 2-opp r2r Std | Δ |
|---|---|---|---|
| examples | 14.5% | 17.5% | +3.0pp |
| opponent_notify | 3.2% | 10.4% | +7.2pp |
| probe_first_v2 | 13.7% | 12.9% | −0.8pp |
| separation | 11.5% | 8.2% | **−3.4pp** |
| sep_examples | 11.1% | 8.8% | −2.2pp |
| sep_opp_notify | 8.2% | 12.1% | +3.9pp |
| **Average** | **10.4%** | **11.7%** | **+1.3pp** |

### Key Findings

1. **Accuracy cost is modest.** 2-opponent training lowers mean accuracy by 2.6pp on average (81.9% → 79.3%). Only `separation` improves (+8.5pp), likely because having two opponents per round provides more diverse signal that benefits its explore/exploit paradigm.

2. **Cross-seed variance drops dramatically for `opponent_notify`** (22.7% → 2.9%), making it the most stable config in 2-opp. `sep_examples` worsens (6.7% → 12.0%).

3. **Best-to-last regression is reduced** with 2-opp on average (8.3pp vs 10.6pp, −2.3pp). The standout is `separation_2opp` which completely eliminates regression (21.0pp → 0.0pp). However, `probe_first_v2` worsens dramatically (13.6pp → 23.9pp).

4. **Round-to-round volatility increases slightly** with 2-opp (+1.3pp). Since each round brings 2 new opponents, the learner's environment is less stable. Only `separation` and `sep_examples` show reduced volatility.

5. **Net takeaway.** Multi-opponent training imposes a modest accuracy cost (−2.6pp average) but the `separation` prompt is a clear beneficiary, gaining both accuracy and stability. `opponent_notify` trades a small accuracy drop (−1.6pp) for dramatically improved consistency.

---

## Conclusions

1. **`probe_first_2opp` is the best config overall** — highest Mean R1-R5 (85.4%) and Best Round (94.9%). It should be the primary config for full-pool experiments.

2. **`separation_2opp` is a strong alternative optimized for final output** — best and most stable Last Round (92.4% ± 3.0%), zero best-to-last regression, strongest upward learning trajectory (+14.5pp R1→R5). If the goal is to maximize the quality of the final submitted code, `separation_2opp` is the better choice.

3. **`probe_first_v2` should be avoided** — despite strong early-round performance, it has the worst last-round accuracy and the most severe regression (−20.8pp R1→R5).

4. **`opponent_notify_2opp` is the most stable config** — lowest cross-seed variance in the suite (2.9% std), all four seeds in 78.7–85.7%. If consistency matters more than peak accuracy, this is the best choice.

5. **Prompt framing matters: invariant > panic.** The opponent-notify configs use invariant-focused language ("target strategy is fixed, use opponent diversity as advantage"). An earlier v1 using panic framing ("opponent changed, don't panic") was −16.1pp worse for sep_opp_notify. See [Appendix](#appendix-v1-notify-configs-deprecated).

6. **Pool evaluation reveals problems hidden by in-tournament metrics** — in-tournament accuracy (measured against 2 random opponents) can look good even when the code doesn't generalize. Pool eval against 17 opponents is a more honest metric and should be the standard going forward.

---

## Recommendations

1. **Use `probe_first_2opp` as the primary config** for full-pool experiments across all targets.
2. **Use `separation_2opp` as the secondary config** — especially if final-round quality matters more than average quality.
3. **If stability matters most, use `opponent_notify_2opp`** — lowest cross-seed variance (2.9%) at 80.6% mean accuracy.
4. **Always run pool evaluation** (`--pool-eval --pool-eval-rounds all`) with `run_ablation.sh` to get robust metrics.
5. **Consider early stopping** — since Best Round is consistently high, a mechanism to detect and preserve peak performance could boost Last Round accuracy for all configs.

---

## Appendix: v1 Notify Configs (Deprecated)

The original `opponent_notify_2opp` and `separation_opponent_notify_2opp` configs used **panic-framed** language copied from the 1-opponent setting ("⚠️ CRITICAL: The Opponent Changes Every Round!", "Don't panic if accuracy drops"). This framing caused the agent to misattribute normal multi-opponent variation as opponent changes, leading to policy abandonment and wasted probes. The v1 configs were replaced by invariant-focused v2 versions (now the default `opponent_notify_2opp` and `sep_opp_notify_2opp` in the main results).

### v1 Results (for reference)

| Config (v1) | Mean R1-R5 | ±Std | Best Round | Last Round |
|---|---|---|---|---|
| opponent_notify_2opp (v1) | 78.1% | 13.2% | 89.1% | 88.4% |
| separation_opponent_notify_2opp (v1) | 71.7% | 8.5% | 90.2% | 78.3% |

### v1 → v2 Comparison

| Variant | 1-opp | 2-opp v1 | 2-opp v2 | v1→v2 Fix | Recovery |
|---|---|---|---|---|---|
| sep_opp_notify | 87.8% | 71.7% | **79.5%** | **+7.8pp** | 48.6% |
| opponent_notify | 82.2% | 78.1% | **80.6%** | **+2.5pp** | 62.0% |

*Recovery = fraction of the v1→2opp accuracy drop that v2 recovered.*

### Root Cause

The v1 prompt said "If your accuracy dropped significantly, an opponent change is the likely cause." In 2-opp, each round inherently has different opponents, so accuracy fluctuation is normal. The agent misread this as evidence the target strategy changed, abandoned correct policies, and wasted probes on opponent-change diagnosis. The v2 fix replaced this with "The target's strategy is FIXED and never changes. Different opponents create different board states, but the target's decision rules are constant. Use this diversity to your advantage."

Config files: `configs/inverse/experiments/multi-opponent/separation_opponent_notify_2opp.yaml` (v1), `configs/inverse/experiments/multi-opponent/opponent_notify_2opp.yaml` (v1).

---

## Data Artifacts

### Pool Eval Results

Results are stored at `<tournament_dir>/000_claude_sonnet4/pool_eval/pool_eval_results.json`.

Each result contains per-round × per-opponent accuracy with 20 sims per opponent (17 opponents × 20 sims = 340 games per round per seed).

### Configuration Files

`configs/inverse/experiments/multi-opponent/*.yaml`

### Log Files

All logs and output directories under `logs/multi_opponent/`.