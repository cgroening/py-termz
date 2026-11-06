"""
The colours of the CLI's message panels.

`termcore.cli.output` prints errors, warnings, successes and notes in panels of
these colours. They default to the classic terminal colours and follow a
Textual theme once an application calls `set_cli_theme` with
`cli_theme_from_textual`, so the CLI and the TUI share one colour source. This
module holds the only colour values of `termcore.cli`.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from textual.theme import Theme

__all__ = [
    "CliTheme",
    "cli_theme",
    "cli_theme_from_textual",
    "set_cli_theme",
]


@dataclass(frozen=True, slots=True)
class CliTheme:
    """
    The panel colours, as Rich colour strings (`"red"`, `"#ff5252"`, ...).

    Attributes
    ----------
    error, warning, success, info : str
        The colour of the error, warning, success and info panels.
    """

    error: str = "red"
    warning: str = "yellow"
    success: str = "green"
    info: str = "cyan"


_lock = threading.Lock()
_current = CliTheme()


def cli_theme() -> CliTheme:
    """Returns the active panel colours."""
    with _lock:
        return _current


def set_cli_theme(theme: CliTheme) -> None:
    """
    Replaces the active panel colours for the whole process.

    Parameters
    ----------
    theme : CliTheme
        The colours every following `print_*` call uses.
    """
    # One process-wide setting, like Rich's console it serves.
    global _current  # noqa: PLW0603
    with _lock:
        _current = theme


def cli_theme_from_textual(theme: Theme) -> CliTheme:
    """
    Returns the panel colours of a Textual theme.

    Errors, warnings and successes take the theme's colours of that name,
    notes its primary colour. A colour the theme leaves to Textual's
    derivation keeps the default.

    Parameters
    ----------
    theme : Theme
        The theme the TUI shows, overrides applied.

    Returns
    -------
    CliTheme
        The matching panel colours.

    Examples
    --------
    >>> from textual.theme import Theme
    >>> theme = Theme(name="t", primary="#0178d4", error="#ff0000")
    >>> cli_theme_from_textual(theme)
    CliTheme(error='#ff0000', warning='yellow', success='green', info='#0178d4')
    """
    defaults = CliTheme()
    return CliTheme(
        error=theme.error or defaults.error,
        warning=theme.warning or defaults.warning,
        success=theme.success or defaults.success,
        info=theme.primary or defaults.info,
    )
