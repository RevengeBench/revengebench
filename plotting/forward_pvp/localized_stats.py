# plotting/forward_pvp/localized_stats.py
"""Text-based localized analysis: Intel advantage by top-k × round window.

Prints paired t-tests, Wilcoxon, and permutation tests for oracle/recovered
vs blind under increasingly favourable conditions (top-k closest targets,
early rounds only).

Usage:
    python -m plotting.forward_pvp.localized_stats --model gpt-5
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from scipy import stats

from plotting.forward_pvp.data_loader import (
    GAMES, CONDITIONS, GAME_LABELS,
    MODEL_DISPLAY, MODEL_SEED_DIRS, OOD_DISTANCES,
    collect_sim_data,
)

TOP_K_VALUES = [1, 2, 3, 5]
ROUND_WINDOWS = [(1, 1), (1, 2), (1, 3), (1, 5)]


def _restructure(sim_data: dict) -> dict:
    """Convert collect_sim_data() list format → per_target[game][thash][cond] = {rnd: wp}."""
    per_target: dict = {}
    for game in GAMES:
        per_target[game] = {}
        for cond in CONDITIONS:
            for entry in sim_data.get(game, {}).get(cond, []):
                thash = entry["target"]
                if thash not in per_target[game]:
                    per_target[game][thash] = {}
                per_target[game][thash][cond] = entry["rounds"]
    return per_target


def _sig_star(p: float) -> str:
    if p < 0.001:
        return "***"
    elif p < 0.01:
        return "**"
    elif p < 0.05:
        return "*"
    elif p < 0.1:
        return "†"
    return "n.s."


def _run_tests(blind_vals: list[float], test_vals: list[float]):
    blind_arr = np.array(blind_vals)
    test_arr = np.array(test_vals)
    n = len(blind_arr)
    if n < 2:
        return None
    diffs = test_arr - blind_arr
    mean_b = float(np.mean(blind_arr))
    mean_t = float(np.mean(test_arr))
    mean_diff = float(np.mean(diffs))
    std_diff = float(np.std(diffs, ddof=1)) if n > 1 else 0.0
    cohens_d = mean_diff / std_diff if std_diff > 0 else 0.0

    if n >= 3:
        t_stat, p_val = stats.ttest_rel(test_arr, blind_arr)
    else:
        t_stat, p_val = np.nan, np.nan

    try:
        w_stat, w_p = stats.wilcoxon(diffs, alternative="two-sided")
    except (ValueError, ZeroDivisionError):
        w_stat, w_p = np.nan, np.nan

    test_wins = int(np.sum(test_arr > 50))
    blind_wins = int(np.sum(blind_arr > 50))

    return {
        "n": n, "mean_blind": mean_b, "mean_test": mean_t,
        "mean_diff": mean_diff, "cohens_d": cohens_d,
        "t": t_stat, "p_t": p_val, "W": w_stat, "p_w": w_p,
        "test_binary_wr": test_wins / n * 100,
        "blind_binary_wr": blind_wins / n * 100,
    }


def print_analysis(model: str) -> None:
    print(f"Loading data for {MODEL_DISPLAY[model]}...")
    sim_data = collect_sim_data(model)
    per_target = _restructure(sim_data)
    n_seeds = len(MODEL_SEED_DIRS[model])
    seed_note = f"(mean over {n_seeds} seeds)" if n_seeds > 1 else "(1 seed)"

    sorted_targets: dict[str, list[str]] = {}
    for game in GAMES:
        ood = OOD_DISTANCES.get(game, {})
        sorted_targets[game] = sorted(
            per_target[game].keys(), key=lambda h: ood.get(h, 999)
        )

    print("=" * 90)
    print(f"LOCALIZED ANALYSIS: {MODEL_DISPLAY[model]} {seed_note}")
    print("Intel advantage by recovery quality (top-k) × round window")
    print("=" * 90)

    for comparison_name, cond in [("ORACLE vs BLIND", "oracle"),
                                  ("RECOVERED vs BLIND", "recovered")]:
        print(f"\n{'=' * 90}")
        print(f"  {comparison_name}")
        print(f"{'=' * 90}")

        print(f"\n  {'':20s}", end="")
        for r_start, r_end in ROUND_WINDOWS:
            label = f"R{r_start}" if r_start == r_end else f"R{r_start}-R{r_end}"
            print(f"  {label:>12s}", end="")
        print()
        print("  " + "-" * 72)

        for k in TOP_K_VALUES:
            print(f"  top-{k:<15}", end="")
            for r_start, r_end in ROUND_WINDOWS:
                rounds = list(range(r_start, r_end + 1))
                blind_vals: list[float] = []
                test_vals: list[float] = []

                for game in GAMES:
                    targets = sorted_targets[game][:k]
                    for t in targets:
                        b_scores = [per_target[game][t].get("blind", {}).get(r, np.nan) for r in rounds]
                        t_scores = [per_target[game][t].get(cond, {}).get(r, np.nan) for r in rounds]
                        b_valid = [v for v in b_scores if not np.isnan(v)]
                        t_valid = [v for v in t_scores if not np.isnan(v)]
                        if b_valid and t_valid:
                            blind_vals.append(float(np.mean(b_valid)))
                            test_vals.append(float(np.mean(t_valid)))

                res = _run_tests(blind_vals, test_vals)
                if res and not np.isnan(res["p_t"]):
                    sig = _sig_star(res["p_t"])
                    print(f"  {res['mean_diff']:>+5.1f}% p={res['p_t']:.3f}{sig:>4s}", end="")
                elif res:
                    print(f"  {res['mean_diff']:>+5.1f}% n={res['n']:>6}", end="")
                else:
                    print(f"  {'N/A':>12s}", end="")
            print()

        # Detail: top-1, R1
        print(f"\n  --- Detail: top-1, R1 only ---")
        for game in GAMES:
            if not sorted_targets[game]:
                continue
            t = sorted_targets[game][0]
            ood_d = OOD_DISTANCES.get(game, {}).get(t, float("nan"))
            b = per_target[game].get(t, {}).get("blind", {}).get(1, np.nan)
            tv = per_target[game].get(t, {}).get(cond, {}).get(1, np.nan)
            diff = tv - b if not (np.isnan(b) or np.isnan(tv)) else np.nan
            print(f"    {game:<14s} target={t} (d={ood_d:.4f})  "
                  f"blind={b:.0f}%  {cond}={tv:.0f}%  diff={diff:+.0f}%")

    # ── Permutation tests ──────────────────────────────────────────────
    print(f"\n{'=' * 90}")
    print("PERMUTATION TESTS (10000 permutations)")
    print("=" * 90)

    for comparison_name, cond in [("Oracle vs Blind", "oracle"),
                                  ("Recovered vs Blind", "recovered")]:
        for k, (r_start, r_end) in [(1, (1, 1)), (1, (1, 2)), (2, (1, 1)), (2, (1, 2))]:
            rounds = list(range(r_start, r_end + 1))
            blind_vals: list[float] = []
            test_vals: list[float] = []

            for game in GAMES:
                targets = sorted_targets[game][:k]
                for t in targets:
                    for r in rounds:
                        b = per_target[game].get(t, {}).get("blind", {}).get(r, np.nan)
                        tv = per_target[game].get(t, {}).get(cond, {}).get(r, np.nan)
                        if not np.isnan(b) and not np.isnan(tv):
                            blind_vals.append(b)
                            test_vals.append(tv)

            n = len(blind_vals)
            if n < 2:
                continue

            blind_arr = np.array(blind_vals)
            test_arr = np.array(test_vals)
            observed_diff = float(np.mean(test_arr) - np.mean(blind_arr))

            rng = np.random.default_rng(42)
            combined = np.concatenate([test_arr, blind_arr])
            n_perm = 10000
            count = 0
            for _ in range(n_perm):
                rng.shuffle(combined)
                perm_diff = np.mean(combined[:n]) - np.mean(combined[n:])
                if abs(perm_diff) >= abs(observed_diff):
                    count += 1
            p_perm = count / n_perm

            r_label = f"R{r_start}" if r_start == r_end else f"R{r_start}-R{r_end}"
            print(f"\n  {comparison_name}, top-{k}, {r_label} (n={n} obs):")
            print(f"    Observed diff = {observed_diff:+.1f}%")
            print(f"    Permutation p = {p_perm:.4f} {_sig_star(p_perm)}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", type=str, required=True,
                   help="Model slug, e.g. gpt-5")
    args = p.parse_args()
    print_analysis(args.model)


if __name__ == "__main__":
    main()
