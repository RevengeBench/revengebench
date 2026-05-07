import matplotlib as mpl
import pytest

from plotting import paper_style as ps


def test_okabe_ito_palette_has_eight_distinct_hex_colors():
    assert len(ps.OKABE_ITO) == 8
    assert all(c.startswith("#") and len(c) == 7 for c in ps.OKABE_ITO)
    assert len(set(ps.OKABE_ITO)) == 8  # all distinct


def test_game_color_for_returns_stable_color():
    c1 = ps.game_color("BattleSnake")
    c2 = ps.game_color("BattleSnake")
    assert c1 == c2
    assert c1.startswith("#")


def test_game_color_for_unknown_game_falls_back_to_grey():
    assert ps.game_color("NoSuchGame") == ps.NEUTRAL_GREY


def test_model_color_returns_stable_color_for_known_model():
    c1 = ps.model_color("Gemma-4 26B-A4B")
    c2 = ps.model_color("Gemma-4 26B-A4B")
    assert c1 == c2
    assert c1 in ps.OKABE_ITO


def test_model_color_assigns_distinct_colors_to_distinct_models():
    a = ps.model_color("Gemma-4 26B-A4B")
    b = ps.model_color("DeepSeek v4 Pro")
    assert a != b


def test_setup_style_sets_serif_font_and_disables_top_right_spines():
    ps.setup_style()
    assert mpl.rcParams["font.family"] == ["serif"]
    assert mpl.rcParams["axes.spines.top"] is False
    assert mpl.rcParams["axes.spines.right"] is False


def test_model_color_unregistered_model_does_not_collide_with_registered():
    """Unregistered models must not be assigned a color already claimed by a
    registered one (when there's still palette headroom).

    Note: paired Inverse vs. PvP models in `_MODEL_COLOR_ASSIGNMENT` may
    intentionally share an OKABE_ITO slot (see the docstring of
    `paper_style._MODEL_COLOR_ASSIGNMENT`). This test only exercises the
    *unregistered-fallback* path, so we filter out any candidate that has
    since been registered.
    """
    occupied = set(ps._MODEL_COLOR_ASSIGNMENT.values())
    # Names chosen to exercise the SHA-1-bucket fallback. If any of these
    # gets registered later, it'll be skipped here automatically — and the
    # registered-vs-registered collision (if any) is by design.
    candidates = ("GPT-5", "Claude-4", "Llama-4", "Mistral-Large")
    unregistered = [n for n in candidates if n not in ps._MODEL_COLOR_ASSIGNMENT]
    assert unregistered, (
        "Test needs at least one unregistered candidate; all of "
        f"{candidates} are now in _MODEL_COLOR_ASSIGNMENT. Pick fresh names."
    )
    for name in unregistered:
        assert ps.model_color(name) not in occupied, (
            f"{name} (unregistered) collides with a registered model color"
        )


def test_game_order_and_colors_cover_all_loader_games():
    """Adding a 6th game requires updates in three places: GAME_DISPLAY_NAME
    (loader), GAME_ORDER, and GAME_COLORS. Drift between them silently
    drops the new game from figures. Pin them together with a single check.
    """
    from plotting.paper.schema import GAME_DISPLAY_NAME

    expected_games = set(GAME_DISPLAY_NAME.values())
    assert set(ps.GAME_ORDER) == expected_games
    assert set(ps.GAME_COLORS) == expected_games


def test_save_fig_writes_pdf_and_png(tmp_path):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1])
    ps.save_fig(fig, "smoke_test", output_dir=str(tmp_path))
    assert (tmp_path / "smoke_test.pdf").exists()
    assert (tmp_path / "smoke_test.png").exists()
