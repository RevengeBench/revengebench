# tests/plotting/paper/test_extract_traj_cost.py
"""extract_traj_usage: aggregate token usage and cost from one traj.json."""
from __future__ import annotations

import json
import math
from pathlib import Path

from plotting.paper import extract


def _make_traj(path: Path, *, prompt: int, completion: int, reasoning: int,
               cost: float, n_assistant_msgs: int = 1,
               cost_in: str = "per_message") -> None:
    """Write a minimal traj.json with synthetic per-message usage.

    Token totals are distributed across messages with the last message absorbing
    any integer-division remainder so the assertions on totals stay exact.

    `cost_in`:
      - "per_message" (default, OpenRouter shape): cost is split across
        assistant messages and written to `extra.response.usage.cost`.
      - "instance_cost" (legacy proprietary shape): cost is written to
        `info.model_stats.instance_cost` only; per-message `cost` is absent.
    """
    msgs: list[dict] = []
    per_call_prompt = prompt // n_assistant_msgs
    per_call_completion = completion // n_assistant_msgs
    per_call_reasoning = reasoning // n_assistant_msgs
    per_call_cost = cost / n_assistant_msgs if cost_in == "per_message" else None
    for i in range(n_assistant_msgs):
        is_last = (i == n_assistant_msgs - 1)
        p = prompt - per_call_prompt * (n_assistant_msgs - 1) if is_last else per_call_prompt
        c = completion - per_call_completion * (n_assistant_msgs - 1) if is_last else per_call_completion
        r = reasoning - per_call_reasoning * (n_assistant_msgs - 1) if is_last else per_call_reasoning
        usage: dict = {
            "prompt_tokens": p,
            "completion_tokens": c,
            "completion_tokens_details": {"reasoning_tokens": r},
        }
        if per_call_cost is not None:
            usage["cost"] = per_call_cost
        msgs.append({"role": "assistant", "extra": {"response": {"usage": usage}}})
    path.parent.mkdir(parents=True, exist_ok=True)
    instance_cost = cost if cost_in == "instance_cost" else 0.0
    path.write_text(json.dumps({
        "messages": msgs,
        "info": {"model_stats": {"instance_cost": instance_cost}},
    }))


def test_extract_traj_usage_sums_per_message_cost(tmp_path):
    """OpenRouter shape: cost lives in extra.response.usage.cost on every call."""
    tf = tmp_path / "learner_r1.traj.json"
    _make_traj(tf, prompt=1000, completion=200, reasoning=50, cost=0.42, n_assistant_msgs=4)
    u = extract.extract_traj_usage(tf)
    assert u["prompt_tokens"] == 1000
    assert u["completion_tokens"] == 200
    assert u["reasoning_tokens"] == 50
    assert u["answer_tokens"] == 150  # completion - reasoning
    assert u["api_calls"] == 4
    assert math.isclose(u["cost"], 0.42)


def test_extract_traj_usage_falls_back_to_instance_cost(tmp_path):
    """Legacy proprietary shape: no per-message cost, single instance_cost field."""
    tf = tmp_path / "learner_r1.traj.json"
    _make_traj(tf, prompt=1000, completion=200, reasoning=50,
               cost=0.42, n_assistant_msgs=4, cost_in="instance_cost")
    u = extract.extract_traj_usage(tf)
    assert math.isclose(u["cost"], 0.42)
    assert u["api_calls"] == 4


def test_extract_traj_usage_skips_calls_with_none_cost(tmp_path):
    """Some OpenRouter calls have usage.cost = None (no pricing data).
    Those calls still count as api_calls but contribute 0 to the cost total.
    """
    tf = tmp_path / "learner_r1.traj.json"
    tf.parent.mkdir(parents=True, exist_ok=True)
    tf.write_text(json.dumps({
        "messages": [
            {"role": "assistant", "extra": {"response": {"usage": {
                "prompt_tokens": 100, "completion_tokens": 20,
                "completion_tokens_details": {"reasoning_tokens": 5},
                "cost": 0.10}}}},
            {"role": "assistant", "extra": {"response": {"usage": {
                "prompt_tokens": 100, "completion_tokens": 20,
                "completion_tokens_details": {"reasoning_tokens": 5},
                "cost": None}}}},
        ],
        "info": {"model_stats": {"instance_cost": 0.0}},
    }))
    u = extract.extract_traj_usage(tf)
    assert u["api_calls"] == 2
    assert math.isclose(u["cost"], 0.10)


def test_extract_traj_usage_handles_grok_separate_reasoning(tmp_path):
    """Grok reports reasoning_tokens NOT as a subset of completion_tokens.

    Detection: total_answer = completion - reasoning < 0 → fix to answer = completion.
    """
    tf = tmp_path / "learner_r1.traj.json"
    _make_traj(tf, prompt=1000, completion=100, reasoning=200, cost=0.0)
    u = extract.extract_traj_usage(tf)
    assert u["answer_tokens"] == 100  # not -100


def test_extract_run_usage_deltas_from_cumulative_trajs(tmp_path):
    """Trajectory files are always cumulative — `learner_rN.traj.json` contains
    rounds 1..N. Per-round usage is the delta between consecutive cumulative files;
    the run total equals the highest-round cumulative.
    """
    learner_dir = tmp_path / "players" / "learner"
    learner_dir.mkdir(parents=True)
    # R1 cumulative: 5 calls, $0.10
    _make_traj(learner_dir / "learner_r1.traj.json",
               prompt=500, completion=100, reasoning=20, cost=0.10, n_assistant_msgs=5)
    # R2 cumulative: 12 calls, $0.30 (R2 alone = 7 calls, $0.20)
    _make_traj(learner_dir / "learner_r2.traj.json",
               prompt=1200, completion=240, reasoning=48, cost=0.30, n_assistant_msgs=12)
    total, per_round = extract.extract_run_usage(tmp_path)
    assert total["api_calls"] == 12
    assert math.isclose(total["cost"], 0.30)
    assert per_round[1]["api_calls"] == 5
    assert math.isclose(per_round[1]["cost"], 0.10)
    assert per_round[2]["api_calls"] == 7
    assert math.isclose(per_round[2]["cost"], 0.20)


def test_extract_run_usage_returns_zero_when_no_traj(tmp_path):
    total, per_round = extract.extract_run_usage(tmp_path)
    assert total["api_calls"] == 0
    assert total["cost"] == 0.0
    assert per_round == {}


def test_extract_run_usage_sorts_rounds_numerically_not_lexically(tmp_path):
    """Lexicographic sort would order r10 before r2, breaking deltas. Pin
    numerical sort by setting up a 10-round run where r10's cumulative is
    strictly larger than r9's — if we sort lexicographically, r10 would
    appear in slot 2, the delta r9-r10 would go negative, and the run total
    would be r9's cumulative (not r10's).
    """
    learner_dir = tmp_path / "players" / "learner"
    learner_dir.mkdir(parents=True)
    # Cumulative cost grows linearly with round number; each round adds 1 call/$0.01.
    for r in range(1, 11):
        _make_traj(
            learner_dir / f"learner_r{r}.traj.json",
            prompt=100 * r, completion=20 * r, reasoning=5 * r,
            cost=0.01 * r, n_assistant_msgs=r,
        )
    total, per_round = extract.extract_run_usage(tmp_path)
    # Total = r10's cumulative.
    assert total["api_calls"] == 10
    assert math.isclose(total["cost"], 0.10)
    # Every per-round delta is exactly 1 call / $0.01 (no negatives).
    for r in range(1, 11):
        assert per_round[r]["api_calls"] == 1, f"round {r}: {per_round[r]}"
        assert math.isclose(per_round[r]["cost"], 0.01), f"round {r}: {per_round[r]}"
