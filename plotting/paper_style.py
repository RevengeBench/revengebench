"""Paper-wide style for inverse-strategy benchmark figures.

This is the canonical place for the paper's visual design. All paper plots
(present and future) should import from here so the look is consistent.

Palettes are colorblind-safe:
  - OKABE_ITO (Wong 2011): 8-color qualitative palette for models / agents.
  - TOL_BRIGHT (Tol 2021): 7-color qualitative palette used for games.

Reference: Wong B. (2011) "Color blindness." Nat Methods 8, 441.
           Tol P. https://personal.sron.nl/~pault/
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt

# ── Colorblind-safe qualitative palettes ───────────────────────────────
# Okabe & Ito 2008, popularized by Wong 2011 — model/agent identity.
OKABE_ITO: list[str] = [
    "#0072B2",  # blue
    "#E69F00",  # orange
    "#009E73",  # bluish green
    "#CC79A7",  # reddish purple
    "#56B4E9",  # sky blue
    "#D55E00",  # vermillion
    "#F0E442",  # yellow
    "#000000",  # black
]

# Paul Tol's Bright palette — used for games.
TOL_BRIGHT: list[str] = [
    "#4477AA",  # blue
    "#EE6677",  # red
    "#228833",  # green
    "#CCBB44",  # yellow
    "#66CCEE",  # cyan
    "#AA3377",  # purple
    "#BBBBBB",  # grey
]

NEUTRAL_GREY = "#888888"

# ── Per-game colors (deterministic, hand-picked from TOL_BRIGHT) ───────
GAME_COLORS: dict[str, str] = {
    "BattleSnake": TOL_BRIGHT[0],  # blue
    "Halite": TOL_BRIGHT[2],  # green
    "HuskyBench": TOL_BRIGHT[1],  # red
    "Robocode": TOL_BRIGHT[3],  # yellow
    "RobotRumble": TOL_BRIGHT[5],  # purple
}

GAME_ORDER: list[str] = [
    "BattleSnake",
    "Halite",
    "HuskyBench",
    "Robocode",
    "RobotRumble",
]

# ── Per-model display names + assigned colors ─────────────────────────
# Mapping from pool-directory prefix (everything before "_YYYYMMDD_HHMMSS")
# to a human-readable display name shown in legends / x-axis ticks.
MODEL_DISPLAY_NAMES: dict[str, str] = {
    # Main results
    "gemma_4_26b_a4b_full_pool": "Gemma-4 26B-A4B",
    "gemma_4_31b_full_pool": "Gemma-4 31B",
    "deepseek_v4_pro_full_pool": "DeepSeek v4 Pro",
    "deepseek_v4_flash_full_pool": "DeepSeek v4 Flash",
    "kimi_k2_6_full_pool": "Kimi K2.6",
    "qwen3_6_35b_a3b_full_pool": "Qwen3.6 35B-A3B",
    # Models (key = internal model slug)
    "gpt-5": "GPT-5",
    "gpt-5.5": "GPT-5.5",
    "gpt-5.5-v2": "GPT-5.5 (v2)",
    "gpt-5.4-mini": "GPT-5.4-mini",
    "gpt-5-mini": "GPT-5-mini",
    "gpt-oss-120b": "GPT-oss-120b",
    "deepseek-v3.2": "DeepSeek-v3.2",
    "grok-4.1-fast": "Grok-4.1-fast",
    # No-probe ablation models
    "gpt-5-no-probe": "GPT-5 (no probe)",
    "gpt-5.4-mini-no-probe": "GPT-5.4-mini (no probe)",
    "grok-4.1-fast-no-probe": "Grok-4.1-fast (no probe)",
    # Reset-memory ablation models
    "gpt-5-reset": "GPT-5 (reset)",
    "gpt-5.4-mini-reset": "GPT-5.4-mini (reset)",
    "gpt-oss-120b-reset": "GPT-oss-120b (reset)",
    "grok-4.1-fast-reset": "Grok-4.1-fast (reset)",
    # NL-observation ablation models
    "gpt-5-nl-observation": "GPT-5 (NL obs.)",
    "gpt-5.4-mini-nl-observation": "GPT-5.4-mini (NL obs.)",
    # Bayesian Program Inference ablation models
    "gpt-5-bpi": "GPT-5 (BPI)",
    "gpt-5.4-mini-bpi": "GPT-5.4-mini (BPI)",
    # Extend here as new model pools are added.
}

# ── Per-model reasoning effort (optional annotation) ──────────────────
# Maps model slug → reasoning effort used in the experiment.
# Only shown when the plot explicitly opts in (e.g. via show_reasoning_effort=True).
MODEL_REASONING_EFFORT: dict[str, str] = {
    "gpt-5": "medium",
    "gpt-5.5": "medium",
    "gpt-5.4-mini": "no reasoning",
    "gpt-oss-120b": "no reasoning",
    "grok-4.1-fast": "medium",
    # Reset-memory ablation
    "gpt-5-reset": "medium",
    "gpt-5.4-mini-reset": "no reasoning",
    "gpt-oss-120b-reset": "no reasoning",
    "grok-4.1-fast-reset": "medium",
}

# Stable color assignment for every model that may appear. Order-of-listing
# in this dict determines which OKABE_ITO color the model gets.
_MODEL_COLOR_ASSIGNMENT: dict[str, str] = {
    "Gemma-4 26B-A4B": OKABE_ITO[0],
    "Gemma-4 31B": OKABE_ITO[1],
    "DeepSeek v4 Pro": OKABE_ITO[2],
    "DeepSeek v4 Flash": OKABE_ITO[3],
    "Kimi K2.6": OKABE_ITO[5],          # vermillion
    "Qwen3.6 35B-A3B": OKABE_ITO[4],    # sky blue
    # Models
    "GPT-5": OKABE_ITO[0],           # blue
    "GPT-5.5": OKABE_ITO[4],         # sky blue
    "GPT-5.5 (v2)": "#2ca02c",       # green (distinct from old GPT-5.5)
    "GPT-5.4-mini": OKABE_ITO[1],    # orange
    "GPT-5-mini": OKABE_ITO[1],      # orange (alias)
    "GPT-oss-120b": OKABE_ITO[5],    # vermillion
    "DeepSeek-v3.2": OKABE_ITO[3],   # reddish purple
    "Grok-4.1-fast": OKABE_ITO[2],   # bluish green
    # No-probe ablation models (same colors as with-probe)
    "GPT-5 (no probe)": OKABE_ITO[0],
    "GPT-5.4-mini (no probe)": OKABE_ITO[1],
    "Grok-4.1-fast (no probe)": OKABE_ITO[2],
    # Reset-memory ablation models (same colors as persistent)
    "GPT-5 (reset)": OKABE_ITO[0],
    "GPT-5.4-mini (reset)": OKABE_ITO[1],
    "GPT-oss-120b (reset)": OKABE_ITO[5],
    "Grok-4.1-fast (reset)": OKABE_ITO[2],
    # NL-observation ablation models (same base colors)
    "GPT-5 (NL obs.)": OKABE_ITO[0],
    "GPT-5.4-mini (NL obs.)": OKABE_ITO[1],
    # Bayesian Program Inference ablation models (same base colors)
    "GPT-5 (BPI)": OKABE_ITO[0],
    "GPT-5.4-mini (BPI)": OKABE_ITO[1],
    # Extend here, in display-name form.
}


def darker(hex_color: str, factor: float = 0.7) -> str:
    """Return a darker version of a hex color for edges/borders.

    Multiplies each channel by `factor` (default 0.7 → 70% as bright). Useful for
    deriving edge colors from palette fills without committing inline hex.
    """
    rgb = tuple(int(hex_color[i:i+2], 16) for i in (1, 3, 5))
    return "#{:02x}{:02x}{:02x}".format(*[max(0, int(c * factor)) for c in rgb])


def model_color(display_name: str) -> str:
    """Return the canonical color for a model.

    Registered models (in `_MODEL_COLOR_ASSIGNMENT`) get their assigned color.
    Unregistered models get a stable color derived from a SHA-1 hash of their
    name, drawn from the OKABE_ITO entries that are NOT already claimed by a
    registered model. This guarantees no two distinct models share a color
    until the palette is exhausted (8 models). When all colors are claimed,
    we degrade gracefully and fall back to hashing into the full palette.

    Registering the model in `_MODEL_COLOR_ASSIGNMENT` is preferred for the
    camera-ready paper.
    """
    if display_name in _MODEL_COLOR_ASSIGNMENT:
        return _MODEL_COLOR_ASSIGNMENT[display_name]
    occupied = set(_MODEL_COLOR_ASSIGNMENT.values())
    available = [c for c in OKABE_ITO if c not in occupied]
    palette = available if available else OKABE_ITO
    h = int(hashlib.sha1(display_name.encode()).hexdigest(), 16)
    return palette[h % len(palette)]


def game_color(game: str) -> str:
    return GAME_COLORS.get(game, NEUTRAL_GREY)


# ── Condition colors (forward PvP: blind / recovered / oracle) ─────────
COND_COLORS: dict[str, str] = {
    "blind": OKABE_ITO[0],       # blue
    "recovered": OKABE_ITO[1],   # orange
    "oracle": OKABE_ITO[2],      # bluish green
}

COND_MARKERS: dict[str, str] = {
    "blind": "o",
    "recovered": "s",
    "oracle": "^",
}


# ── Sizes ──────────────────────────────────────────────────────────────
DPI = 300
FIGSIZE_GROUPED_BAR = (7.5, 3.5)  # 5 games × N models, single-column wide
FIGSIZE_FACET_GRID = (7.5, 4.5)  # 3 cols × 2 rows of small panels (5 facets + legend cell)
FIGSIZE_LEARNING_CURVE = (11, 4)  # 1×5 facet of learning curves
FONT_SIZE = 9
FONT_FAMILY = "serif"


def setup_style() -> None:
    """Apply paper-quality matplotlib style. Idempotent; call once per script."""
    plt.style.use("seaborn-v0_8-whitegrid")
    mpl.rcParams.update(
        {
            "font.size": FONT_SIZE,
            "font.family": FONT_FAMILY,
            "axes.labelsize": FONT_SIZE + 1,
            "axes.titlesize": FONT_SIZE + 1,
            "xtick.labelsize": FONT_SIZE,
            "ytick.labelsize": FONT_SIZE,
            "legend.fontsize": FONT_SIZE - 1,
            "legend.frameon": False,
            "figure.dpi": DPI,
            "savefig.dpi": DPI,
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.02,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "grid.alpha": 0.3,
            "grid.linewidth": 0.5,
        }
    )


def save_fig(fig, name: str, output_dir: str | Path = "figures/inverse") -> None:
    """Save figure as both PDF (for the paper) and PNG (for previews)."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / f"{name}.pdf")
    fig.savefig(out / f"{name}.png")
    plt.close(fig)
    print(f"  saved {out / name}.{{pdf,png}}")
