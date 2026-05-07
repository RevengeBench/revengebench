#!/usr/bin/env python3
"""
Probe Evolution Analyzer for Inverse-Strategy experiments.

Extracts actual probe.py and main.py source code at each PROBE_SUBMIT point
from trajectory data, computes diffs, and generates analysis reports.

Usage:
    python scripts/inverse/analyze_probes.py <data_dir> [--output <output_dir>]

Where <data_dir> contains:
    000_*/players/learner/learner_r*.traj.json
    000_*/players/learner/changes_r*.json
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass
class FileSnapshot:
    """A captured state of a file at a point in time."""

    content: str
    source: str  # how we got this: "heredoc", "initial", "changes_json", "sed_inferred"
    msg_idx: int  # trajectory message index that produced this


@dataclass
class ProbeEvent:
    """A single PROBE_SUBMIT event with captured file states."""

    round_num: int
    probe_num_in_round: int  # 1-indexed within this round
    probe_num_global: int  # 1-indexed across all rounds
    msg_idx: int  # message index in trajectory
    step_num: int  # step number from environment response
    cost_usd: float  # cost at time of probe

    # File states at probe time
    probe_py: FileSnapshot | None = None
    main_py: FileSnapshot | None = None

    # Computed metrics
    diff_lines: int = 0  # number of differing lines
    diff_ratio: float = 0.0  # 0.0 = identical, 1.0 = completely different
    is_probe_edited: bool = False  # whether probe.py differs from its initial seed
    probe_edits_since_last: list[str] = field(default_factory=list)  # edit annotations
    main_edits_since_last: list[str] = field(
        default_factory=list
    )  # main.py edit annotations

    # Thought analysis
    thought_text: str = ""
    intent_keywords: list[str] = field(default_factory=list)


@dataclass
class RoundSummary:
    """Summary of one round's probe activity."""

    round_num: int
    num_probes: int
    num_main_writes: int
    num_probe_writes: int
    num_sed_edits: int
    num_python_edits: int
    probes: list[ProbeEvent] = field(default_factory=list)
    final_main_py: str | None = None
    final_probe_py: str | None = None


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------

# Regex for heredoc file writes: cat <<'MARKER' > /workspace/file.py
HEREDOC_WRITE_RE = re.compile(
    r"cat\s+<<\s*['\"]?(\w+)['\"]?\s*>\s*(/workspace/\S+\.py)",
    re.MULTILINE,
)

# Regex for sed -i edits (may target multiple files, with or without /workspace/ prefix)
SED_EDIT_RE = re.compile(
    r"sed\s+-i\s+['\"]?(.*?)['\"]?\s+((?:/workspace/)?(?:main|probe)\.py(?:\s+(?:/workspace/)?(?:main|probe)\.py)*)",
    re.MULTILINE,
)

# Regex for finding main.py/probe.py in a sed command's file list
SED_FILES_RE = re.compile(r"(?:/workspace/)?((?:main|probe)\.py)")

# Regex for python file writes (open(..., 'w'))
PYTHON_WRITE_RE = re.compile(
    r"""open\s*\(\s*['"](/workspace/\S+\.py)['"]\s*,\s*['"]w""",
    re.MULTILINE,
)

# Regex for Python scripts that read+modify files (open + write pattern)
PYTHON_FILE_MODIFY_RE = re.compile(
    r"""(?:read|open)\s*\(.*?(/workspace/(?:main|probe)\.py).*?write""",
    re.DOTALL,
)

# Broader heuristic: Python code that mentions file paths as strings and has write operations
PYTHON_BROAD_MODIFY_RE = re.compile(
    r"""['\"]?/workspace/((?:main|probe)\.py)['\"]?""",
)
PYTHON_WRITE_INDICATOR_RE = re.compile(
    r"""(?:\.write\s*\(|open\s*\(.*?['\"]w['\"]|f\.write)""",
    re.DOTALL,
)

# Regex for extracting step/cost from environment response
STEP_COST_RE = re.compile(
    r"step\s+(\d+)\s+\(.*?\)\.\s+You've used\s+([\d.]+)\s+USD",
    re.IGNORECASE,
)

# Info-gain intent keywords
INFO_GAIN_KEYWORDS = [
    "test",
    "probe",
    "experiment",
    "hypothesis",
    "reveal",
    "observe",
    "understand",
    "verify",
    "check",
    "diagnose",
    "investigate",
    "explore",
    "compare",
    "measure",
    "determine",
    "analyze",
    "discover",
    "isolate",
    "confirm",
    "differentiate",
    "distinguish",
]


def extract_code_block(content: str) -> str | None:
    """Extract the content of a ```bash...``` code block from a message."""
    match = re.search(r"```bash\n(.*?)```", content, re.DOTALL)
    if match:
        return match.group(1).strip()
    return None


def extract_heredoc_content(code_block: str, marker: str) -> str | None:
    """Extract the content between a heredoc opening and its closing marker."""
    # Find everything after the first line (which contains the cat command)
    # until the line that is exactly the marker
    lines = code_block.split("\n")
    collecting = False
    content_lines = []

    for line in lines:
        if collecting:
            if line.strip() == marker:
                return "\n".join(content_lines)
            content_lines.append(line)
        elif "cat " in line and marker in line:
            collecting = True

    # If we didn't find closing marker, return what we have
    if collecting and content_lines:
        return "\n".join(content_lines)
    return None


def extract_thought(content: str) -> str:
    """Extract THOUGHT text from an assistant message."""
    match = re.match(r"THOUGHT:\s*(.*?)(?:\n```|\Z)", content, re.DOTALL)
    if match:
        return match.group(1).strip()
    return ""


def find_intent_keywords(text: str) -> list[str]:
    """Find info-gain intent keywords in text."""
    text_lower = text.lower()
    return [kw for kw in INFO_GAIN_KEYWORDS if kw in text_lower]


def compute_diff_metrics(text_a: str, text_b: str) -> tuple[int, float]:
    """
    Compute line-level diff metrics between two texts.

    Returns:
        (diff_lines, diff_ratio)
        diff_lines: number of lines that differ (added + removed)
        diff_ratio: 0.0 = identical, 1.0 = completely different
    """
    if not text_a and not text_b:
        return 0, 0.0

    lines_a = text_a.splitlines()
    lines_b = text_b.splitlines()

    matcher = difflib.SequenceMatcher(None, lines_a, lines_b)
    ratio = 1.0 - matcher.ratio()  # 0 = identical

    # Count differing lines
    diff_lines = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag != "equal":
            diff_lines += max(i2 - i1, j2 - j1)

    return diff_lines, round(ratio, 4)


def generate_unified_diff(
    text_a: str, text_b: str, label_a: str = "main.py", label_b: str = "probe.py"
) -> str:
    """Generate a unified diff string."""
    lines_a = text_a.splitlines(keepends=True)
    lines_b = text_b.splitlines(keepends=True)
    diff = difflib.unified_diff(
        lines_a, lines_b, fromfile=label_a, tofile=label_b, lineterm=""
    )
    return "".join(diff)


# ---------------------------------------------------------------------------
# Main extraction logic
# ---------------------------------------------------------------------------


def parse_trajectory(traj_path: Path) -> tuple[list[dict], dict]:
    """Load a trajectory JSON and return (messages, info)."""
    with open(traj_path) as f:
        data = json.load(f)
    return data.get("messages", []), data.get("info", {})


def extract_file_states_at_probes(
    traj_path: Path,
    changes_path: Path | None,
    prev_changes_path: Path | None,
    round_num: int,
    global_probe_offset: int,
) -> RoundSummary:
    """
    Walk a round's trajectory and extract file states at each PROBE_SUBMIT.

    Args:
        traj_path: Path to learner_r{N}.traj.json
        changes_path: Path to changes_r{N}.json (end-of-round state)
        prev_changes_path: Path to changes_r{N-1}.json (start state for main.py)
        round_num: 1-indexed round number
        global_probe_offset: number of probes in previous rounds

    Returns:
        RoundSummary with all probe events and file states
    """
    messages, info = parse_trajectory(traj_path)

    # Determine initial file states
    # At round start: probe.py is auto-seeded from main.py
    initial_main = None
    if prev_changes_path and prev_changes_path.exists():
        with open(prev_changes_path) as f:
            prev_changes = json.load(f)
        mfiles = prev_changes.get("modified_files", {})
        if "main.py" in mfiles:
            initial_main = mfiles["main.py"]

    # Track current file states
    current_main = FileSnapshot(
        content=initial_main or "",
        source="changes_json" if initial_main else "unknown",
        msg_idx=-1,
    )
    # probe.py starts as a copy of main.py
    current_probe = FileSnapshot(
        content=initial_main or "",
        source="initial_seed",
        msg_idx=-1,
    )

    # Counters
    summary = RoundSummary(
        round_num=round_num,
        num_probes=0,
        num_main_writes=0,
        num_probe_writes=0,
        num_sed_edits=0,
        num_python_edits=0,
    )

    probe_num = 0
    pending_probe_edits: list[str] = []  # probe.py edits since last probe
    pending_main_edits: list[str] = []  # main.py edits since last probe

    for idx, msg in enumerate(messages):
        role = msg.get("role", "")
        content = msg.get("content", "")
        if not isinstance(content, str):
            continue

        if role == "assistant":
            code_block = extract_code_block(content)
            if not code_block:
                continue

            # --- FIRST: detect all file modifications in this code block ---
            # This must happen before PROBE_SUBMIT check because a single
            # code block can both modify files AND submit a probe.

            # Check for heredoc writes to probe.py or main.py
            for match in HEREDOC_WRITE_RE.finditer(code_block):
                marker = match.group(1)
                filepath = match.group(2)
                heredoc_content = extract_heredoc_content(code_block, marker)

                if heredoc_content is None:
                    continue

                if "probe.py" in filepath:
                    current_probe = FileSnapshot(
                        content=heredoc_content, source="heredoc", msg_idx=idx
                    )
                    summary.num_probe_writes += 1
                    pending_probe_edits.append(f"msg[{idx}]: heredoc write to probe.py")
                elif "main.py" in filepath:
                    current_main = FileSnapshot(
                        content=heredoc_content, source="heredoc", msg_idx=idx
                    )
                    summary.num_main_writes += 1
                    pending_main_edits.append(f"msg[{idx}]: heredoc write to main.py")

            # Check for sed -i edits (may target multiple files)
            for match in SED_EDIT_RE.finditer(code_block):
                sed_cmd = match.group(1)
                files_str = match.group(2)
                # Extract all .py files from the command
                target_files = SED_FILES_RE.findall(files_str)
                for fname in target_files:
                    if fname == "probe.py":
                        summary.num_sed_edits += 1
                        pending_probe_edits.append(
                            f"msg[{idx}]: sed -i '{sed_cmd}' probe.py"
                        )
                        current_probe = FileSnapshot(
                            content=current_probe.content
                            + f"\n# [MODIFIED by sed: {sed_cmd}]",
                            source="sed_inferred",
                            msg_idx=idx,
                        )
                    elif fname == "main.py":
                        summary.num_sed_edits += 1
                        pending_main_edits.append(
                            f"msg[{idx}]: sed -i '{sed_cmd}' main.py"
                        )
                        current_main = FileSnapshot(
                            content=current_main.content
                            + f"\n# [MODIFIED by sed: {sed_cmd}]",
                            source="sed_inferred",
                            msg_idx=idx,
                        )

            # Check for Python file writes (open(..., 'w') or read+replace+write patterns)
            for match in PYTHON_WRITE_RE.finditer(code_block):
                filepath = match.group(1)
                if "probe.py" in filepath:
                    summary.num_python_edits += 1
                    pending_probe_edits.append(f"msg[{idx}]: Python write to probe.py")
                elif "main.py" in filepath:
                    summary.num_python_edits += 1
                    pending_main_edits.append(f"msg[{idx}]: Python write to main.py")

            # Also detect Python scripts that modify files via read+content+write
            for match in PYTHON_FILE_MODIFY_RE.finditer(code_block):
                filepath = match.group(1)
                if "probe.py" in filepath:
                    if (
                        f"msg[{idx}]: Python write to probe.py"
                        not in pending_probe_edits
                    ):
                        summary.num_python_edits += 1
                        pending_probe_edits.append(
                            f"msg[{idx}]: Python modify probe.py"
                        )
                elif "main.py" in filepath:
                    if f"msg[{idx}]: Python write to main.py" not in pending_main_edits:
                        summary.num_python_edits += 1
                        pending_main_edits.append(f"msg[{idx}]: Python modify main.py")

            # Broad heuristic: Python code block mentions file path AND has write operations
            if code_block.startswith("python") and PYTHON_WRITE_INDICATOR_RE.search(
                code_block
            ):
                for fmatch in PYTHON_BROAD_MODIFY_RE.finditer(code_block):
                    fname = fmatch.group(1)
                    edits_list = (
                        pending_probe_edits
                        if fname == "probe.py"
                        else pending_main_edits
                    )
                    tag = f"msg[{idx}]: Python modify {fname}"
                    if tag not in edits_list:
                        summary.num_python_edits += 1
                        edits_list.append(tag)

            # --- THEN: check for PROBE_SUBMIT ---
            if "PROBE_SUBMIT" in code_block:
                probe_num += 1
                thought = extract_thought(content)

                # Parse the environment response (next user message) for step/cost
                step_num = 0
                cost_usd = 0.0
                if idx + 1 < len(messages):
                    resp = messages[idx + 1].get("content", "")
                    if isinstance(resp, str):
                        m = STEP_COST_RE.search(resp)
                        if m:
                            step_num = int(m.group(1))
                            cost_usd = float(m.group(2))

                event = ProbeEvent(
                    round_num=round_num,
                    probe_num_in_round=probe_num,
                    probe_num_global=global_probe_offset + probe_num,
                    msg_idx=idx,
                    step_num=step_num,
                    cost_usd=cost_usd,
                    probe_py=FileSnapshot(
                        content=current_probe.content,
                        source=current_probe.source,
                        msg_idx=current_probe.msg_idx,
                    ),
                    main_py=FileSnapshot(
                        content=current_main.content,
                        source=current_main.source,
                        msg_idx=current_main.msg_idx,
                    ),
                    thought_text=thought,
                    intent_keywords=find_intent_keywords(thought),
                    probe_edits_since_last=list(pending_probe_edits),
                    main_edits_since_last=list(pending_main_edits),
                )

                # Compute diff metrics
                if event.probe_py and event.main_py:
                    diff_lines, diff_ratio = compute_diff_metrics(
                        event.main_py.content, event.probe_py.content
                    )
                    event.diff_lines = diff_lines
                    event.diff_ratio = diff_ratio
                    event.is_probe_edited = diff_ratio > 0.01

                summary.probes.append(event)
                summary.num_probes += 1
                pending_probe_edits = []
                pending_main_edits = []

        elif role == "user":
            # Check if the user message shows file contents from nl/cat commands
            # This helps us capture the actual file state when agent reads files
            # We look for the pattern in the PREVIOUS assistant message
            if idx >= 1:
                prev_msg = messages[idx - 1]
                prev_content = prev_msg.get("content", "")
                if isinstance(prev_content, str):
                    prev_code = extract_code_block(prev_content)
                    if prev_code and "nl -ba /workspace/main.py" in prev_code:
                        # Extract file content from numbered lines
                        file_content = extract_numbered_output(content)
                        if file_content and not current_main.content:
                            current_main = FileSnapshot(
                                content=file_content, source="nl_output", msg_idx=idx
                            )
                    elif prev_code and "nl -ba /workspace/probe.py" in prev_code:
                        file_content = extract_numbered_output(content)
                        if file_content and not current_probe.content:
                            current_probe = FileSnapshot(
                                content=file_content, source="nl_output", msg_idx=idx
                            )

    # Get end-of-round file states from changes file
    if changes_path and changes_path.exists():
        with open(changes_path) as f:
            changes = json.load(f)
        mfiles = changes.get("modified_files", {})
        summary.final_main_py = mfiles.get("main.py")
        summary.final_probe_py = mfiles.get("probe.py")

    return summary


def extract_numbered_output(user_msg: str) -> str | None:
    """
    Extract file content from a user message containing numbered output (from nl -ba).
    Lines look like:  '     1\tcontent here'
    """
    # Find the <output> section
    match = re.search(r"<output>\n(.*?)</output>", user_msg, re.DOTALL)
    if not match:
        return None

    output = match.group(1)
    lines = []
    for line in output.split("\n"):
        # Strip line numbers: '     1\tcontent' -> 'content'
        stripped = re.sub(r"^\s*\d+\t", "", line)
        lines.append(stripped)

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Analysis and reporting
# ---------------------------------------------------------------------------


def analyze_experiment(data_dir: Path) -> dict:
    """
    Analyze all rounds in an experiment directory.

    Args:
        data_dir: Path containing 000_*/players/learner/*.traj.json

    Returns:
        Analysis results dict
    """
    # Find the learner directory — handle multiple layouts:
    #   data/000_*/players/learner/  (standard)
    #   data/players/learner/        (single-player, no model prefix)
    learner_dirs = list(data_dir.glob("*/players/learner"))
    if not learner_dirs:
        # Try without model prefix
        learner_dirs = list(data_dir.glob("players/learner"))
    if not learner_dirs:
        # Try direct path if user pointed at the learner dir itself
        if list(data_dir.glob("learner_r*.traj.json")):
            learner_dirs = [data_dir]

    if not learner_dirs:
        raise FileNotFoundError(f"No learner directory found under {data_dir}")

    learner_dir = learner_dirs[0]

    # Find all trajectory files
    traj_files = sorted(learner_dir.glob("learner_r*.traj.json"))
    changes_files = {
        int(re.search(r"r(\d+)", p.name).group(1)): p
        for p in learner_dir.glob("changes_r*.json")
    }

    if not traj_files:
        raise FileNotFoundError(f"No trajectory files found in {learner_dir}")

    # Process each round
    all_summaries: list[RoundSummary] = []
    all_probes: list[ProbeEvent] = []
    global_probe_count = 0

    for traj_path in traj_files:
        round_num = int(re.search(r"r(\d+)", traj_path.name).group(1))
        changes_path = changes_files.get(round_num)
        prev_changes_path = changes_files.get(round_num - 1) if round_num > 1 else None

        summary = extract_file_states_at_probes(
            traj_path=traj_path,
            changes_path=changes_path,
            prev_changes_path=prev_changes_path,
            round_num=round_num,
            global_probe_offset=global_probe_count,
        )
        all_summaries.append(summary)
        all_probes.extend(summary.probes)
        global_probe_count += summary.num_probes

    return {
        "data_dir": str(data_dir),
        "learner_dir": str(learner_dir),
        "num_rounds": len(all_summaries),
        "total_probes": len(all_probes),
        "summaries": all_summaries,
        "probes": all_probes,
    }


def classify_probe_patterns(
    probes: list[ProbeEvent],
) -> list[tuple[str, int, str, str]]:
    """
    Classify probes into behavioral patterns.

    Returns list of (pattern_name, count, description, examples_str).
    """
    patterns: dict[str, list[int]] = {
        "DESIGNED_EXPERIMENT": [],
        "BASELINE_PROBE": [],
        "TEST_AFTER_EDIT": [],
        "PROBE_SPAM": [],
        "COMBINED_EDIT_PROBE": [],
    }

    for p in probes:
        global_id = p.probe_num_global

        has_probe_edit = bool(p.probe_edits_since_last)
        has_main_edit = bool(p.main_edits_since_last)
        is_first_in_round = p.probe_num_in_round == 1
        is_probe_different = p.is_probe_edited

        if is_probe_different and has_probe_edit and not has_main_edit:
            # Edited probe.py deliberately to test something
            patterns["DESIGNED_EXPERIMENT"].append(global_id)
        elif is_first_in_round and not has_probe_edit and not has_main_edit:
            # First probe of round with no edits = baseline
            patterns["BASELINE_PROBE"].append(global_id)
        elif has_main_edit and not has_probe_edit:
            # Edited main.py then probed without modifying probe.py
            patterns["TEST_AFTER_EDIT"].append(global_id)
        elif not has_probe_edit and not has_main_edit and not is_first_in_round:
            # No edits at all, not first = spam
            patterns["PROBE_SPAM"].append(global_id)
        elif has_probe_edit and has_main_edit:
            # Edited both files in the same step
            patterns["COMBINED_EDIT_PROBE"].append(global_id)
        else:
            # Default: designed experiment
            patterns["DESIGNED_EXPERIMENT"].append(global_id)

    descriptions = {
        "DESIGNED_EXPERIMENT": "Agent edited probe.py to run a controlled experiment (ideal behavior)",
        "BASELINE_PROBE": "First probe of round using initial seed to establish baseline",
        "TEST_AFTER_EDIT": "Agent edited main.py then probed to test the edit (using probe as regression test)",
        "PROBE_SPAM": "Repeat probe with no edits since last probe (wasted budget)",
        "COMBINED_EDIT_PROBE": "Agent edited both files in the same command + probe",
    }

    result = []
    for name, ids in patterns.items():
        examples = ", ".join(f"#{i}" for i in ids[:5])
        if len(ids) > 5:
            examples += f" (+{len(ids)-5} more)"
        result.append((name, len(ids), descriptions.get(name, ""), examples))

    return result


def format_report(analysis: dict, verbose: bool = False) -> str:
    """Format analysis results as a readable report."""
    lines = []
    lines.append("=" * 80)
    lines.append("PROBE EVOLUTION ANALYSIS REPORT")
    lines.append("=" * 80)
    lines.append(f"Data directory: {analysis['data_dir']}")
    lines.append(f"Rounds analyzed: {analysis['num_rounds']}")
    lines.append(f"Total probes: {analysis['total_probes']}")
    lines.append("")

    # Per-round summary table
    lines.append("Per-Round Summary:")
    lines.append("-" * 70)
    lines.append(
        f"{'Round':>5} {'Probes':>7} {'MainWr':>7} {'ProbeWr':>8} {'Sed':>5} {'PyWr':>5}"
    )
    lines.append("-" * 70)
    for s in analysis["summaries"]:
        lines.append(
            f"{s.round_num:>5} {s.num_probes:>7} {s.num_main_writes:>7} "
            f"{s.num_probe_writes:>8} {s.num_sed_edits:>5} {s.num_python_edits:>5}"
        )
    lines.append("")

    # Probe-level detail
    lines.append("Probe-Level Analysis:")
    lines.append("-" * 90)
    lines.append(
        f"{'#':>3} {'Round':>5} {'P#':>3} {'Step':>5} {'$':>6} "
        f"{'Edited':>7} {'DiffLn':>7} {'DiffRt':>7} {'Source':>12} {'InfoGain':>9}"
    )
    lines.append("-" * 90)
    for p in analysis["probes"]:
        edited_str = "YES" if p.is_probe_edited else "no"
        source = p.probe_py.source if p.probe_py else "?"
        info_gain = "YES" if p.intent_keywords else "no"
        lines.append(
            f"{p.probe_num_global:>3} {p.round_num:>5} {p.probe_num_in_round:>3} "
            f"{p.step_num:>5} {p.cost_usd:>6.2f} {edited_str:>7} "
            f"{p.diff_lines:>7} {p.diff_ratio:>7.3f} {source:>12} {info_gain:>9}"
        )
    lines.append("")

    # Diff summary statistics
    edited_probes = [p for p in analysis["probes"] if p.is_probe_edited]
    unedited_probes = [p for p in analysis["probes"] if not p.is_probe_edited]
    info_gain_probes = [p for p in analysis["probes"] if p.intent_keywords]
    total = len(analysis["probes"])

    lines.append("Summary Statistics:")
    if total == 0:
        lines.append("  No probes found.")
    else:
        lines.append(
            f"  Probes with edited probe.py:   {len(edited_probes)}/{total} ({100*len(edited_probes)/total:.0f}%)"
        )
        lines.append(
            f"  Probes with unedited probe.py: {len(unedited_probes)}/{total} ({100*len(unedited_probes)/total:.0f}%)"
        )
        lines.append(
            f"  Probes with info-gain intent:  {len(info_gain_probes)}/{total} ({100*len(info_gain_probes)/total:.0f}%)"
        )
    if edited_probes:
        avg_diff = sum(p.diff_ratio for p in edited_probes) / len(edited_probes)
        avg_lines = sum(p.diff_lines for p in edited_probes) / len(edited_probes)
        lines.append(f"  Avg diff ratio (edited only):  {avg_diff:.3f}")
        lines.append(f"  Avg diff lines (edited only):  {avg_lines:.1f}")
    lines.append("")

    # Detailed diffs for each probe
    if verbose:
        lines.append("=" * 80)
        lines.append("DETAILED DIFFS")
        lines.append("=" * 80)
        for p in analysis["probes"]:
            lines.append(
                f"\n--- Probe #{p.probe_num_global} (R{p.round_num} P{p.probe_num_in_round}) ---"
            )
            lines.append(f"THOUGHT: {p.thought_text[:300]}...")
            if p.probe_edits_since_last:
                lines.append(f"Probe edits since last: {p.probe_edits_since_last}")
            if p.main_edits_since_last:
                lines.append(f"Main edits since last: {p.main_edits_since_last}")
            lines.append(
                f"probe.py source: {p.probe_py.source if p.probe_py else 'N/A'}"
            )
            lines.append(f"main.py source: {p.main_py.source if p.main_py else 'N/A'}")

            if p.probe_py and p.main_py and p.is_probe_edited:
                diff = generate_unified_diff(p.main_py.content, p.probe_py.content)
                if diff:
                    lines.append("Diff (main.py -> probe.py):")
                    # Limit diff output
                    diff_lines_list = diff.split("\n")
                    if len(diff_lines_list) > 60:
                        lines.extend(diff_lines_list[:50])
                        lines.append(
                            f"... ({len(diff_lines_list) - 50} more diff lines)"
                        )
                    else:
                        lines.extend(diff_lines_list)
            elif not p.is_probe_edited:
                lines.append("(probe.py was NOT edited — same as main.py)")
            lines.append("")

    # Probe behavior pattern classification
    lines.append("=" * 80)
    lines.append("PROBE BEHAVIOR PATTERNS")
    lines.append("=" * 80)
    patterns = classify_probe_patterns(analysis["probes"])
    for pattern_name, count, description, examples in patterns:
        pct = (100 * count / total) if total else 0
        lines.append(f"\n  {pattern_name}: {count}/{total} ({pct:.0f}%)")
        lines.append(f"    {description}")
        if examples:
            lines.append(f"    Examples: {examples}")
    lines.append("")

    return "\n".join(lines)


def export_json(analysis: dict, output_path: Path):
    """Export analysis results as JSON for downstream processing."""
    probes_data = []
    for p in analysis["probes"]:
        probes_data.append(
            {
                "probe_num_global": p.probe_num_global,
                "round_num": p.round_num,
                "probe_num_in_round": p.probe_num_in_round,
                "msg_idx": p.msg_idx,
                "step_num": p.step_num,
                "cost_usd": p.cost_usd,
                "is_probe_edited": p.is_probe_edited,
                "diff_lines": p.diff_lines,
                "diff_ratio": p.diff_ratio,
                "probe_py_source": p.probe_py.source if p.probe_py else None,
                "main_py_source": p.main_py.source if p.main_py else None,
                "probe_py_length": len(p.probe_py.content) if p.probe_py else 0,
                "main_py_length": len(p.main_py.content) if p.main_py else 0,
                "thought_text": p.thought_text,
                "intent_keywords": p.intent_keywords,
                "has_info_gain_intent": bool(p.intent_keywords),
                "probe_edits_since_last": p.probe_edits_since_last,
                "main_edits_since_last": p.main_edits_since_last,
            }
        )

    rounds_data = []
    for s in analysis["summaries"]:
        rounds_data.append(
            {
                "round_num": s.round_num,
                "num_probes": s.num_probes,
                "num_main_writes": s.num_main_writes,
                "num_probe_writes": s.num_probe_writes,
                "num_sed_edits": s.num_sed_edits,
                "num_python_edits": s.num_python_edits,
            }
        )

    result = {
        "data_dir": analysis["data_dir"],
        "num_rounds": analysis["num_rounds"],
        "total_probes": analysis["total_probes"],
        "rounds": rounds_data,
        "probes": probes_data,
    }

    with open(output_path, "w") as f:
        json.dump(result, f, indent=2)


def export_source_snapshots(analysis: dict, output_dir: Path):
    """
    Export probe.py and main.py source snapshots for each probe event.
    Creates files like: output_dir/probe_001_r1_p1_probe.py, etc.
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    for p in analysis["probes"]:
        prefix = (
            f"probe_{p.probe_num_global:03d}_r{p.round_num}_p{p.probe_num_in_round}"
        )

        if p.probe_py and p.probe_py.content:
            probe_path = output_dir / f"{prefix}_probe.py"
            with open(probe_path, "w") as f:
                f.write(
                    f"# Source: {p.probe_py.source} (msg_idx={p.probe_py.msg_idx})\n"
                )
                f.write(p.probe_py.content)

        if p.main_py and p.main_py.content:
            main_path = output_dir / f"{prefix}_main.py"
            with open(main_path, "w") as f:
                f.write(f"# Source: {p.main_py.source} (msg_idx={p.main_py.msg_idx})\n")
                f.write(p.main_py.content)

        if p.probe_py and p.main_py and p.is_probe_edited:
            diff_path = output_dir / f"{prefix}.diff"
            diff = generate_unified_diff(p.main_py.content, p.probe_py.content)
            with open(diff_path, "w") as f:
                f.write(diff)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Analyze probe evolution from inverse-strategy trajectories"
    )
    parser.add_argument(
        "data_dir",
        type=Path,
        help="Path to experiment data directory (contains 000_*/players/learner/)",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=None,
        help="Output directory for reports and snapshots",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Include detailed diffs in the report",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Export JSON analysis alongside text report",
    )
    parser.add_argument(
        "--snapshots",
        action="store_true",
        help="Export source code snapshots for each probe",
    )

    args = parser.parse_args()

    if not args.data_dir.exists():
        print(f"Error: {args.data_dir} does not exist", file=sys.stderr)
        sys.exit(1)

    # Run analysis
    print(f"Analyzing {args.data_dir}...")
    analysis = analyze_experiment(args.data_dir)

    # Generate report
    report = format_report(analysis, verbose=args.verbose)
    print(report)

    # Output files
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)

        report_path = args.output / "probe_analysis_report.txt"
        with open(report_path, "w") as f:
            f.write(report)
        print(f"\nReport saved to {report_path}")

        if args.json:
            json_path = args.output / "probe_analysis.json"
            export_json(analysis, json_path)
            print(f"JSON saved to {json_path}")

        if args.snapshots:
            snap_dir = args.output / "snapshots"
            export_source_snapshots(analysis, snap_dir)
            print(f"Source snapshots saved to {snap_dir}/")


if __name__ == "__main__":
    main()
