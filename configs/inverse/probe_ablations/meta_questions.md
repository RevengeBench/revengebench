# Meta Questions: Prompt & Evaluation Design for Inverse Strategy

**Date:** February 23, 2026  
**Sources:**
- [probe-testing/RESULTS.md](probe-testing/RESULTS.md) — probe usage interventions (4 configs × 4 seeds, pool eval: 17 opp × 20 sims)
- [probe-quality/RESULTS.md](probe-quality/RESULTS.md) — probe quality interventions (6 configs × 4 seeds, pool eval: 17 opp × 20 sims)
- [multi-opponent/RESULTS.md](multi-opponent/RESULTS.md) — 2-opponent-per-round experiments (7 configs × 4 seeds, pool eval: 17 opp × 20 sims)

**Arena:** BattleSnake | **Target:** claude_sonnet4 | **Learner:** gpt-5

---

## Q1: Should we use exhaustive (pool) evaluation?

**Yes.**

| Eval Method | Games/Round | Metric Stability |
|---|---|---|
| Tournament (1 opponent) | 20 | R5 std: 4–22% across configs |
| Pool eval (17 opponents) | 340 | Cross-seed std drops; rankings stabilize |

Evidence:
- In probe-testing, best-round std is 5–7× lower than final-round std (e.g., probe_first: 0.8% vs 4.0%). Most of the final-round variance comes from **which opponent** appears, not learner quality.
- In probe-quality, pool eval **confirms** tournament-eval rankings identically but with tighter confidence intervals.
- In multi-opponent, individual rounds can diverge by 5–24pp between in-tournament (2 opponents, 20 games) and pool eval (17 opponents, 340 games), even though the average bias is near zero (−0.1pp). The tournament metric is unbiased but **noisy** — pool eval reduces per-round measurement noise, making cross-config comparisons more reliable.

**Use pool eval (`--pool-eval --pool-eval-rounds all`) as the authoritative metric.**

---

## Q2: How do we increase probe usage?

**Use the probe-first prompt.**

| Config | Probes/Run | Mean R1-R5 | ±Std |
|---|---|---|---|
| baseline (no prompt) | 1.5 | 79.5% | 8.8% |
| higher_budget (2× budget) | 2.0 | 76.7% | 9.6% |
| **probe_first** (prompt only) | **10.2** | **86.9%** | **4.3%** |
| probe_first + higher_budget | 11.0 | 80.2% | 11.9% |

- Prompt alone: 0 → 10 probes/run, +7.4pp accuracy, halved variance.
- Budget alone: 1.5 → 2.0 probes/run, −2.8pp accuracy. **Budget is not the bottleneck.**
- Combined: more probes but worse and more variable than prompt alone. Diminishing returns above ~10 probes.

**The agent's default is "offline analysis" (read traces, tweak code). The probe-first prompt shifts it to experimental methodology.**

---

## Q3: How do we improve probe quality?

**Combine separation rules with opponent-change awareness (`sep_opp_notify`).**

All probe-quality configs build on probe_first. Pool eval results (1-opp):

| Config | Mean R1-R5 | ±Std | Last Round | Best-to-Last Gap |
|---|---|---|---|---|
| **sep_opp_notify** | **87.8%** | **3.9%** | 90.6% | 5.2pp |
| probe_first_v2 (control) | 84.9% | 5.9% | 82.6% | 13.6pp |
| examples | 83.3% | 5.3% | **93.9%** | **2.6pp** |
| opponent_notify | 82.2% | 22.7% | 85.5% | 1.1pp |
| sep_examples | 81.1% | 6.7% | 73.9% | 20.0pp |
| separation | 72.2% | 13.0% | 66.8% | 21.0pp |

- **sep_opp_notify** is best on mean and variance. The two interventions are synergistic: separation forces the agent to keep probe.py distinct from main.py; opponent notification prevents it from misinterpreting accuracy drops.
- **examples** has the best last-round performance (93.9%, near-zero regression). Good when final output matters most.
- Probe count does NOT correlate with accuracy (r ≈ −0.3). Quality > quantity.

---

## Q4: Should we use multiple opponents per round? Mention it or not?

**Yes, use 2 opponents per round. Mention it with invariant framing.**

### Accuracy cost of 2-opp (pool eval, vs matched 1-opp configs):

| Metric | 1-opp | 2-opp | Δ |
|---|---|---|---|
| Mean accuracy | 81.9% | 79.3% | −2.6pp |
| Best-to-last regression | 10.6pp | 8.3pp | −2.3pp (better) |
| Round-to-round volatility | 10.4% | 11.7% | +1.3pp |

**Modest cost (−2.6pp) for better generalization and reduced regression.**

### Should we mention it?

| Approach | 2-opp Result | Notes |
|---|---|---|
| **Don't mention** (separation_2opp) | 80.7%, 92.4% last, 0pp regression | Best final output, zero regression |
| **Mention with invariant framing** (opponent_notify_2opp) | 80.6%, **2.9% std** | Most stable config in entire suite |
| Mention with panic framing (v1, deprecated) | 71.7–78.1% | Agent misattributes normal variation → policy abandonment |

- **Invariant framing** ("target strategy is fixed, use diversity to your advantage") works. Panic framing ("opponent changed, don't panic!") backfires (−7.8 to −16.1pp).
- Whether to mention depends on priority: stability → mention (invariant); final-round quality → don't mention (separation).

---

## Q5: Should we separate exploration from exploitation?

**It depends on the number of opponents.**

| Setting | separation | Without separation |
|---|---|---|
| **1-opp** | 72.2% (worst, −15.6pp vs best) | 87.8% (sep_opp_notify, best) |
| **2-opp** | **80.7%** (rank 2, best last-round: **92.4%**, zero regression) | 85.4% (probe_first, rank 1) |

- **1-opp:** Separation alone hurts badly. The rigid "never edit both files" rule creates overhead. Only works when combined with opponent notification (sep_opp_notify: 87.8%).
- **2-opp:** Separation is a clear winner for final output. Two opponents per round give the explore/exploit paradigm 2× signal diversity, and the learning trajectory is the strongest (+14.5pp R1→R5). The rule that failed in 1-opp becomes an asset in 2-opp.

**Recommendation:** Use separation in multi-opponent settings. In single-opponent settings, use it only combined with opponent notification.

---

## Q6: Should we give examples of good probing?

**Helps in 1-opp (especially last-round), does not help in 2-opp.**

| Setting | examples | Best non-example config |
|---|---|---|
| **1-opp** | 83.3%, last: **93.9%** (best, 2.6pp gap) | sep_opp_notify: 87.8%, last: 90.6% |
| **2-opp** | 76.0% (rank 7/7, last) | probe_first: 85.4% (rank 1) |

- **1-opp:** Examples teach the agent to make each probe more informative. Uses the fewest probes (11.5/run) but achieves competitive accuracy. Best choice when only final-round performance matters.
- **2-opp:** Examples don't transfer. The concrete probe designs (always-up, greedy-food, hug-walls) may be too specific to single-opponent scenarios, providing little value when the agent faces 2 opponents simultaneously.

**Recommendation:** Include examples in single-opponent configs if final-round quality is the priority. Omit in multi-opponent settings.

---

## Summary Decision Table

| Question | Answer | Key Evidence |
|---|---|---|
| **Pool eval?** | **Yes** | Reduces opponent-specific noise; stabilizes rankings |
| **Increase probe usage?** | **probe_first prompt** | 0→10 probes, +7.4pp. Budget doesn't help |
| **Improve probe quality?** | **sep_opp_notify** | 87.8% ± 3.9% (1-opp), combines separation + opponent awareness |
| **Multiple opponents?** | **Yes (2-opp)** | −2.6pp cost, better generalization, less regression |
| **Mention opponents?** | **Invariant framing** | Stability (2.9% std). Panic framing backfires |
| **Separate explore/exploit?** | **Yes in 2-opp, cautious in 1-opp** | 2-opp: rank 2, zero regression. 1-opp: worst alone, best combined |
| **Give examples?** | **Yes in 1-opp, no in 2-opp** | 1-opp: best last-round. 2-opp: last place |

### Recommended Default Config

| Setting | Config | Mean R1-R5 | Why |
|---|---|---|---|
| **1-opp** | sep_opp_notify | 87.8% ± 3.9% | Best mean, lowest variance, low regression |
| **2-opp** | probe_first_2opp | 85.4% ± 10.3% | Best mean; or separation_2opp (80.7%) if final-round quality matters |
