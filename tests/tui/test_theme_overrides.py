"""Tests for the per-colour overrides and their use by the ThemeLoader."""
import logging
from pathlib import Path

import pytest
from textual.app import App
from textual.theme import BUILTIN_THEMES

from termcore.tui.theme_loader import ThemeLoader
from termcore.tui.theme_overrides import (
    BASE_COLORS,
    apply_color_overrides,
    color_override_problems,
    known_color_names,
    unknown_color_names,
)
from tests.tui.conftest import MakeTheme

DARK = BUILTIN_THEMES["textual-dark"]


class TestApplyColorOverrides:
    def test_a_base_colour_replaces_the_field(self) -> None:
        themed = apply_color_overrides(DARK, {"surface": "#101010"})
        assert themed.surface == "#101010"
        assert DARK.surface != "#101010", "the original is left alone"

    def test_any_other_known_name_becomes_a_variable(self) -> None:
        themed = apply_color_overrides(
            DARK, {"footer-background": "#202020"}
        )
        assert themed.variables["footer-background"] == "#202020"

    def test_unknown_names_and_bad_values_are_logged_and_skipped(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        with caplog.at_level(logging.WARNING):
            themed = apply_color_overrides(
                DARK, {"surfce": "#101010", "error": "not-a-colour"}
            )
        assert "surfce" in caplog.text
        assert "not-a-colour" in caplog.text
        assert themed.error == DARK.error
        assert "surfce" not in themed.variables

    def test_the_known_names_cover_the_base_and_generated_colours(
        self,
    ) -> None:
        names = known_color_names()
        assert set(BASE_COLORS) <= names
        assert {"footer-background", "text-muted"} <= names
        assert unknown_color_names({"primary": "red", "nope": "red"}) == [
            "nope"
        ]

    def test_the_problems_name_every_skipped_override(self) -> None:
        problems = color_override_problems(
            {"surfce": "#101010", "error": "not-a-colour", "primary": "red"}
        )
        assert problems == [
            "unknown colour name 'surfce'",
            "invalid colour 'not-a-colour' for 'error'",
        ]


class TestLoaderOverrides:
    def test_get_theme_applies_the_overrides(
        self, theme_root: Path, make_theme: MakeTheme
    ) -> None:
        make_theme(theme_root, "mine")
        loader = ThemeLoader.custom_only(str(theme_root))
        loader.set_color_overrides({"primary": "#ff8800"})
        theme = loader.get_theme("CUSTOM_mine")
        assert theme is not None
        assert theme.primary == "#ff8800"

    def test_get_theme_finds_a_builtin_and_none_for_an_unknown_name(
        self, theme_root: Path
    ) -> None:
        loader = ThemeLoader.custom_only(str(theme_root))
        assert loader.get_theme("textual-dark") == DARK
        assert loader.get_theme("no-such-theme") is None

    def test_registration_overrides_every_theme_builtins_included(
        self, theme_root: Path, make_theme: MakeTheme
    ) -> None:
        make_theme(theme_root, "mine")
        loader = ThemeLoader.custom_only(str(theme_root))
        loader.set_color_overrides({"primary": "#ff8800"})
        app: App[None] = App()
        loader.register_themes_in_textual_app(app)

        assert app.available_themes["CUSTOM_mine"].primary == "#ff8800"
        assert app.available_themes["textual-dark"].primary == "#ff8800"

    def test_without_overrides_the_builtins_stay_as_textual_ships_them(
        self, theme_root: Path
    ) -> None:
        loader = ThemeLoader.custom_only(str(theme_root))
        app: App[None] = App()
        loader.register_themes_in_textual_app(app)
        assert app.available_themes["textual-dark"] == DARK
