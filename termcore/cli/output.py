"""
Provides utility functions for styled CLI output using Rich.

Includes helpers for printing color-coded panels (error, warning, success and
info, in the colours of `termcore.cli.cli_theme`) and a function to clear
previously printed lines from the terminal.
"""
import sys

from rich.console import Console
from rich.panel import Panel

from termcore.cli.cli_theme import cli_theme

__all__ = [
    "clear_lines",
    "console",
    "get_console",
    "print_custom_panel",
    "print_error",
    "print_info",
    "print_panel",
    "print_success",
    "print_warning",
]

console = Console()


def get_console() -> Console:
    """Returns the Rich Console instance."""
    return console


def print_error(message: str) -> None:
    """Prints an error message in a panel of the theme's error colour."""
    print_panel(f"✗ {message}", cli_theme().error)


def print_warning(message: str) -> None:
    """Prints a warning message in a panel of the theme's warning colour."""
    print_panel(f"⚠ {message}", cli_theme().warning)


def print_success(message: str) -> None:
    """Prints a success message in a panel of the theme's success colour."""
    print_panel(f"✓ {message}", cli_theme().success)


def print_info(message: str) -> None:
    """Prints an info message in a panel of the theme's info colour."""
    # RUF001: the glyph is the icon
    print_panel(f"ℹ {message}", cli_theme().info)  # noqa: RUF001


def print_panel(message: str, color: str) -> None:
    """Prints a message in a panel of the given colour using Rich."""
    formatted_message = f"[{color} bold]{message}[/{color} bold]"
    print_custom_panel(formatted_message, color)


def print_custom_panel(formatted_message: str, panel_color: str) -> None:
    """Prints a pre-formatted message in a coloured Rich panel."""
    console.print(Panel(
        formatted_message,
        border_style=panel_color,
        padding=(1, 2)
    ))


def clear_lines(count: int) -> None:
    """Move cursor up `count` lines and clear everything below."""
    _ = sys.stdout.write(f"\033[{count}A\033[0J")
    _ = sys.stdout.flush()
