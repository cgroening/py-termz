"""Tests for the CLI panel colours and their link to a Textual theme."""
from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from textual.theme import Theme

from termcore.cli import output
from termcore.cli.cli_theme import (
    CliTheme,
    cli_theme,
    cli_theme_from_textual,
    set_cli_theme,
)

if TYPE_CHECKING:
    from collections.abc import Iterator

    from rich.panel import Panel


@pytest.fixture(autouse=True)
def _reset_cli_theme() -> Iterator[None]:
    """Restores the default panel colours after each test."""
    yield
    set_cli_theme(CliTheme())


class TestCliTheme:
    def test_the_defaults_keep_the_classic_colours(self) -> None:
        assert cli_theme() == CliTheme("red", "yellow", "green", "cyan")

    def test_a_textual_theme_gives_its_roles_and_primary(self) -> None:
        theme = Theme(
            name="t",
            primary="#0178d4",
            error="#ff0000",
            success="#00ff00",
        )
        assert cli_theme_from_textual(theme) == CliTheme(
            error="#ff0000",
            warning="yellow",
            success="#00ff00",
            info="#0178d4",
        )

    def test_the_panels_use_the_active_colours(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        printed: list[Panel] = []
        monkeypatch.setattr(output.console, "print", printed.append)
        set_cli_theme(CliTheme(error="#123456"))

        output.print_error("boom")

        assert printed[0].border_style == "#123456"
