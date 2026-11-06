"""
Per-colour overrides of a Textual theme, read from an application's config.

A theme fixes every colour; a user who likes a theme but wants one colour
different writes that colour into the config instead of a new theme. The
overrides are a layer over whichever theme is active: the base colours of a
theme (`primary`, `surface`, `error`, ...) replace its fields, every other
name replaces the CSS variable of that name (`footer-background`,
`text-muted`, `block-cursor-background`, ...).
"""
import logging
from collections.abc import Mapping
from dataclasses import fields, replace
from functools import cache

from textual.color import Color, ColorParseError
from textual.theme import BUILTIN_THEMES, Theme

__all__ = [
    "BASE_COLORS",
    "apply_color_overrides",
    "color_override_problems",
    "known_color_names",
    "unknown_color_names",
]

_logger = logging.getLogger(__name__)

# The colour fields of a Textual theme; the rest (name, dark, variables, ...)
# are not colours.
BASE_COLORS: tuple[str, ...] = tuple(
    field.name for field in fields(Theme)
    if field.name not in {
        "name", "dark", "luminosity_spread", "text_alpha", "variables", "ansi"
    }
)


@cache
def known_color_names() -> frozenset[str]:
    """
    Returns every name an override may use.

    These are the base colours plus every CSS variable Textual generates for a
    theme, taken from a built-in theme so the list follows the installed
    Textual version.
    """
    sample = next(iter(BUILTIN_THEMES.values()))
    generated = sample.to_color_system().generate()
    return frozenset(BASE_COLORS) | frozenset(generated)


def unknown_color_names(colors: Mapping[str, str]) -> list[str]:
    """
    Returns the names in `colors` that no theme colour or variable carries.

    Parameters
    ----------
    colors : Mapping[str, str]
        The overrides as `name -> colour`.

    Returns
    -------
    list[str]
        The unknown names, sorted.
    """
    known = known_color_names()
    return sorted(name for name in colors if name not in known)


def color_override_problems(colors: Mapping[str, str]) -> list[str]:
    """
    Returns a message for every override `apply_color_overrides` skips.

    An application shows these to the user, since a skipped colour otherwise
    only reaches the log.

    Parameters
    ----------
    colors : Mapping[str, str]
        The overrides as `name -> colour`.

    Returns
    -------
    list[str]
        One message per unknown name or unparseable value, in input order.

    Examples
    --------
    >>> color_override_problems({"primary": "#ff8800", "primry": "red"})
    ["unknown colour name 'primry'"]
    >>> color_override_problems({"error": "reddish"})
    ["invalid colour 'reddish' for 'error'"]
    """
    known = known_color_names()
    problems: list[str] = []
    for name, value in colors.items():
        if name not in known:
            problems.append(f"unknown colour name {name!r}")
        elif not _parses(value):
            problems.append(f"invalid colour {value!r} for {name!r}")
    return problems


def apply_color_overrides(theme: Theme, colors: Mapping[str, str]) -> Theme:
    """
    Returns `theme` with `colors` layered on top.

    A base colour replaces the theme's field, any other known name the CSS
    variable of that name. An unknown name or a value Textual cannot parse is
    logged and skipped, so a typo in the config does not stop the app;
    `color_override_problems` lists them for the user.

    Parameters
    ----------
    theme : Theme
        The theme to override; it is not modified.
    colors : Mapping[str, str]
        The overrides as `name -> colour` (`"#ff8800"`, `"red"`, ...).

    Returns
    -------
    Theme
        A copy of `theme` with the overrides applied.

    Examples
    --------
    >>> from textual.theme import BUILTIN_THEMES
    >>> dark = BUILTIN_THEMES["textual-dark"]
    >>> themed = apply_color_overrides(
    ...     dark, {"primary": "#ff8800", "footer-background": "#101010"}
    ... )
    >>> themed.primary, themed.variables["footer-background"]
    ('#ff8800', '#101010')
    """
    for problem in color_override_problems(colors):
        _logger.warning("Colour override skipped: %s", problem)

    known = known_color_names()
    base: dict[str, str] = {}
    variables = dict(theme.variables)
    for name, value in colors.items():
        if name not in known or not _parses(value):
            continue
        if name in BASE_COLORS:
            base[name] = value
        else:
            variables[name] = value
    return replace(theme, variables=variables, **base)


def _parses(value: str) -> bool:
    """Whether Textual reads `value` as a colour."""
    try:
        _ = Color.parse(value)
    except ColorParseError:
        return False
    return True
