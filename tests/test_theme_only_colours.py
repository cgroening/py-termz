"""
Every colour comes from a theme.

No colour value may appear in the package outside the files in `ALLOWED`, each
listed with its reason. Stylesheets (`.tcss`, `.css`, and the `DEFAULT_CSS`
strings in Python) may only use theme variables; any other Python string may
not be a Rich style or carry Rich markup with a colour. Comments and
docstrings are not scanned. What counts as a colour is decided by Textual's and
Rich's own parsers, so the test follows their lists of colour names.
"""
import ast
import io
import re
import tokenize
from fnmatch import fnmatch
from pathlib import Path

from rich.errors import StyleSyntaxError
from rich.style import Style
from textual.color import Color, ColorParseError

PACKAGE = Path(__file__).parent.parent / "termcore"

# Files that may hold colour values, and why.
ALLOWED: dict[str, str] = {
    "tui/themes/*/theme.py": "the built-in themes",
    "cli/cli_theme.py": "the default colours of the CLI panels",
}

STYLESHEETS = (".tcss", ".css")

# Textual parses these as colours, but they carry none.
NOT_A_COLOR = frozenset({"transparent"})

DECLARATION = re.compile(r"[\w-]+\s*:\s*([^;{}]+)")
CSS_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
# One value word: a function such as `rgb(1, 2, 3)` or a run without spaces.
VALUE_WORD = re.compile(r"\w+\([^)]*\)|\S+")
MARKUP_TAG = re.compile(r"\[/?([^\[\]]+)\]")


def test_colours_come_only_from_the_themes() -> None:
    found = [
        f"{path.relative_to(PACKAGE)}:{number}: {value}"
        for path in sorted(PACKAGE.rglob("*"))
        if path.is_file() and not is_allowed(path)
        for number, value in colour_literals(path)
    ]
    assert not found, "colour literals outside a theme:\n" + "\n".join(found)


class TestTheScanner:
    """The scanner finds what it guards against and nothing else."""

    def test_a_stylesheet_colour_is_found_a_variable_is_not(self) -> None:
        css = "A { color: $error; background: red 20%; tint: #fff; }"
        assert stylesheet_colours(css) == ["red", "#fff"]

    def test_a_rich_style_and_markup_colour_are_found(self) -> None:
        assert string_colours("bold red") == ["bold red"]
        assert string_colours("[on blue]x[/]") == ["on blue"]
        assert string_colours("[bold]plain text[/bold]") == []

    def test_docstrings_and_comments_are_skipped(self) -> None:
        source = '"""red"""\n# "red"\nX = "green"\n'
        assert python_colours(source) == [(3, "green")]


def is_allowed(path: Path) -> bool:
    """Whether `path` is one of the files that may hold colours."""
    relative = path.relative_to(PACKAGE).as_posix()
    return any(fnmatch(relative, pattern) for pattern in ALLOWED)


def colour_literals(path: Path) -> list[tuple[int, str]]:
    """Returns the numbered colour literals of a Python file or stylesheet."""
    if path.suffix == ".py":
        return python_colours(path.read_text(encoding="utf-8"))
    if path.suffix in STYLESHEETS:
        text = CSS_COMMENT.sub("", path.read_text(encoding="utf-8"))
        return [
            (text.count("\n", 0, text.find(value)) + 1, value)
            for value in stylesheet_colours(text)
        ]
    return []


def python_colours(source: str) -> list[tuple[int, str]]:
    """Returns the colours in the strings of `source`, docstrings left out."""
    docstrings = {
        (node.lineno, node.col_offset)
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    }
    found: list[tuple[int, str]] = []
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        text = string_content(token)
        if text is None or token.start in docstrings:
            continue
        found.extend((token.start[0], value) for value in string_colours(text))
    return found


def string_content(token: tokenize.TokenInfo) -> str | None:
    """Returns the text of a string token, `None` for any other token."""
    if token.type == tokenize.FSTRING_MIDDLE:
        return token.string
    if token.type == tokenize.STRING:
        value = ast.literal_eval(token.string)
        return value if isinstance(value, str) else None
    return None


def string_colours(text: str) -> list[str]:
    """Returns the colours of a stylesheet string or a Rich style string."""
    if "{" in text and ":" in text:
        return stylesheet_colours(text)
    candidates = [text, *MARKUP_TAG.findall(text)]
    return [style for style in candidates if is_rich_colour(style)]


def stylesheet_colours(text: str) -> list[str]:
    """Returns every colour value in the declarations of a stylesheet."""
    return [
        word
        for value in DECLARATION.findall(text)
        for word in VALUE_WORD.findall(value)
        if is_textual_colour(word)
    ]


def is_textual_colour(word: str) -> bool:
    """Whether Textual reads `word` as a colour (a `$variable` is none)."""
    if word.startswith("$") or word in NOT_A_COLOR:
        return False
    try:
        _ = Color.parse(word)
    except ColorParseError:
        return False
    return True


def is_rich_colour(style: str) -> bool:
    """Whether `style` is a Rich style that sets a colour of its own."""
    try:
        parsed = Style.parse(style.strip())
    except StyleSyntaxError:
        return False
    return any(
        colour is not None and not colour.is_default
        for colour in (parsed.color, parsed.bgcolor)
    )
