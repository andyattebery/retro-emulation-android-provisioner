"""The Kotlin a Compose settings screen is written in, read as text, and a setting as such a screen shows it
(docs/topics/scanning.md#building-or-fixing-a-scanner). An app whose screens are Compose has no preference XML: a
setting's label, its values and the heading above it are arguments of function calls. These find the calls; each app's
scanner knows which of them are settings.

`code` comes first: it blanks out the comments, so nothing commented out is read, and leaves every other character where
it was, so an index still gives its line. The rest take its text. A bracket or a comma inside a text never counts, and
one that never closes is a ScanError naming the file and the line. A name before a bracket inside a text does count, as a
call (`"Vulkan (beta)"` doesn't, `"Vulkan(beta)"` does): one call too many, never one too few."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, replace

from reap.appdata import Key
from reap.errors import ScanError

_OPEN, _CLOSE = "([{", ")]}"
# Where reading on one character at a time would go wrong: a comment, a text, a character, a bracket, a comma.
_NEXT = re.compile(r"""//|/\*|"{3}|"|'(?:\\u[0-9A-Fa-f]{4}|\\.|[^\\'\n])'|[()\[\]{},]""")
_COMMENT = re.compile(r"/\*|\*/")
_IN_TEXT = re.compile(r'\\.|\$\{|"|\n')
_PLAIN = re.compile(r'"([^"\\$]*)"')
_NAMED = re.compile(r"(\w+)\s*=(?!=)\s*")
_BLOCK = re.compile(r"\s*\{")
_GOES_ON = re.compile(r"\s*(?:\.|\?[.:])")  # how a line starts that goes on with the one above it
_DECLARED = re.compile(r"\bfun\s+(?:<[^<>]*>\s+)?$")  # what comes before a name that is being declared, not called
_TYPE = re.compile(r"(?:\b(?:class|object|interface)\s|(?<!\?):)\s*$")  # and before one whose braces are its body
_ALONE = re.compile(r" ?\{")  # the braces of a call that has nothing before them
_IN_TYPES = re.compile(r"->|[<>()]|[^\w\s.,?*:@]")  # an arrow, a bracket, or what no type holds
_FUNCTION = re.compile(r"^(?:(?:private|internal|public|inline) )*fun (?:<[^<>]*> )?(?:\w+\.)?(\w+)\(", re.MULTILINE)
_ANY_FUNCTION = re.compile(r"^[ \t]*(?:\S.*? )?fun (?:<[^{}]*?> )?(?:[^\n(]*?\.)?(\w+)\(", re.MULTILINE)  # however, and wherever


def line(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


def code(text: str, path: str) -> str:
    """`text` with every comment blanked out, a // one to its line's end and a /* one with those nested in it."""
    out: list[str] = []
    done = at = 0
    while match := _NEXT.search(text, at):
        start = match.start()
        if match[0] == "//":
            at = text.find("\n", start)
            at = len(text) if at < 0 else at
        elif match[0] == "/*":
            at = _comment_end(text, start, path)
        else:
            at = _text_end(text, start, path) if match[0].startswith('"') else match.end()
            continue
        out += [text[done:start], re.sub(r"[^\n]", " ", text[start:at])]
        done = at
    return "".join(out) + text[done:]


def _comment_end(text: str, start: int, path: str) -> int:
    depth = 0
    for match in _COMMENT.finditer(text, start):
        depth += 1 if match[0] == "/*" else -1
        if depth == 0:
            return match.end()
    raise ScanError(f"{path}:{line(text, start)}: a comment that never closes")


def _text_end(text: str, start: int, path: str) -> int:
    """The index after the text that starts at `start`: a \"\"\" one, or one on a line, whose ${…} may hold texts of its own."""
    if text.startswith('"""', start):
        end = text.find('"""', start + 3)
        if end >= 0:
            return re.compile('"+').match(text, end).end()  # the text's own last quotes come before the closing three
    else:
        at = start + 1
        while (match := _IN_TEXT.search(text, at)) and match[0] != "\n":
            if match[0] == '"':
                return match.end()
            at = close(text, match.end() - 1, path) if match[0] == "${" else match.end()
    raise ScanError(f"{path}:{line(text, start)}: a text that never closes")


def close(text: str, start: int, path: str) -> int:
    """The index after the bracket that closes the one at `start`."""
    depth, at = 0, start
    while match := _NEXT.search(text, at):
        at = match.end()
        if match[0] in _OPEN:
            depth += 1
        elif match[0] in _CLOSE:
            depth -= 1
            if depth == 0:
                return at
        elif match[0].startswith('"'):
            at = _text_end(text, match.start(), path)
    raise ScanError(f"{path}:{line(text, start)}: a {text[start]} that never closes")


def around(text: str, index: int, path: str, start: int) -> list[int]:
    """Where each bracket that is open at `index` opens, from `start` on, the outermost first."""
    opened, at = [], start
    while (match := _NEXT.search(text, at)) and match.start() < index:
        at = match.end()
        if match[0] in _OPEN:
            opened.append(match.start())
        elif match[0] in _CLOSE:
            opened.pop()
        elif match[0].startswith('"'):
            at = _text_end(text, match.start(), path)
    return opened


def split(text: str, path: str) -> list[str]:
    """What the commas outside any bracket or text divide: a call's arguments, a list's items. A comma between the types
    of a <…> divides too, so an argument with one reads as two."""
    parts: list[str] = []
    done = at = 0
    while match := _NEXT.search(text, at):
        if match[0] == ",":
            parts.append(text[done : match.start()])
            done = at = match.end()
        elif match[0] in _OPEN:
            at = close(text, match.start(), path)
        else:
            at = _text_end(text, match.start(), path) if match[0].startswith('"') else match.end()
    return [part for part in (part.strip() for part in [*parts, text[done:]]) if part]


def _types_end(text: str, start: int) -> int:
    """The index after the types a call is given (`<List<(Mode) -> Unit>>`), which start at `start`; `start` where there are
    none, or the < only compares."""
    opened = ""
    for token in _IN_TYPES.finditer(text, start) if text.startswith("<", start) else ():
        if token[0] in ("<", "("):
            opened += token[0]
        elif token[0] != "->":
            if opened[-1:] + token[0] not in ("<>", "()"):
                break
            opened = opened[:-1]
            if not opened:
                return token.end()
    return start


@dataclass(frozen=True)
class Call:
    """A call: its function's name without the package, where it starts and ends, its arguments as they are written, and
    the braces after them, which hold its last one. An argument given by name leaves "" at its place in `positional`."""

    name: str
    start: int
    end: int
    positional: tuple[str, ...]
    named: Mapping[str, str]
    block: tuple[int, int] | None

    def argument(self, name: str, position: int) -> str:
        """The argument given by name, else the one at `position`; "" where the call has neither."""
        return self.named.get(name) or (self.positional[position] if position < len(self.positional) else "")


def calls(text: str, names: str, path: str, start: int = 0, end: int | None = None) -> list[Call]:
    """Every call between two indices of a function whose name `names`, a regex, matches, in order, one inside another's
    arguments or block too, and one with a block alone (`Column { … }`)."""
    found = []
    for match in re.compile(rf"(?<![\w.])(?:\w+\.)*(?P<name>{names})(?=[<( {{])").finditer(text, start, len(text) if end is None else end):
        at = _types_end(text, match.end())
        bracket = text.startswith("(", at)
        if not bracket and not _ALONE.match(text, at):
            continue
        if (_DECLARED if bracket else _TYPE).search(text[max(0, match.start() - 100) : match.start()]):
            continue
        after = close(text, at, path) if bracket else at
        positional, named = [], {}
        for part in split(text[at + 1 : after - 1], path):
            given = _NAMED.match(part)
            if given:
                named[given[1]] = part[given.end() :]
            positional.append("" if given else part)
        brace = _BLOCK.match(text, after)
        block = (brace.end() - 1, close(text, brace.end() - 1, path)) if brace else None
        found.append(Call(match["name"], match.start(), block[1] if block else after, tuple(positional), named, block))
    return found


def functions(text: str, path: str) -> dict[str, tuple[int, int]]:
    """Each function declared at the left margin that returns nothing and has a body in braces, by name: where the braces
    start and end. A name the file declares twice, inside another function or a class too, is left out: this can't tell which
    one a call means."""
    declared_as, found = Counter(_ANY_FUNCTION.findall(text)), {}
    for match in _FUNCTION.finditer(text):
        body = _BLOCK.match(text, close(text, match.end() - 1, path))
        if body and declared_as[match[1]] == 1:
            found[match[1]] = (body.end() - 1, close(text, body.end() - 1, path))
    return found


def declared(text: str, name: str, path: str) -> str:
    """What the file's one `val <name>` is set to, to the end of its line or of the brackets left open there, and on over the
    lines that go on with it (`.reversed()`); "" where the file has none, more than one, or one that isn't set to a value."""
    found = re.search(rf"\bval {name}(?:: [^=\n]+)? =\s+", text)
    if found is None or len(re.findall(rf"\bva[lr] {name}\b", text)) != 1:
        return ""
    end = start = found.end()
    while end < len(text) and (text[end] != "\n" or _GOES_ON.match(text, end)):
        token = _NEXT.match(text, end)
        if token and token[0] in _OPEN:
            end = close(text, end, path)
        elif token and token[0].startswith('"'):
            end = _text_end(text, end, path)
        else:
            end = token.end() if token else end + 1
    return text[start:end].strip()


def items(expression: str, path: str, of: str = "listOf") -> list[str] | None:
    """The items of a `listOf(…)`, or of another such call; None for anything else, one with more added to it among them."""
    if not expression.startswith(f"{of}(") or close(expression, len(of), path) != len(expression):
        return None
    return split(expression[len(of) + 1 : -1], path)


def string(expression: str) -> str | None:
    """A text as the app shows it; None for anything else, a text with an escape or a template among them."""
    match = _PLAIN.fullmatch(expression)
    return match[1] if match else None


@dataclass(frozen=True)
class Row:
    """A setting as its screen shows it: its label, the titles above it from the settings' own down, a choice's values,
    each as the app stores it with the label it goes by, and the row's `path:line`."""

    label: str
    menu_path: tuple[str, ...]
    values: tuple[tuple[str, str], ...] | None
    at: str

    def describe(self, key: Key) -> Key:
        """`key` with what its row says of it. A choice is an enum, whatever the app stores it as."""
        if self.values is None:
            return replace(key, label=self.label, menu_path=self.menu_path)
        if key.default is not None and key.default not in [value for value, _label in self.values]:
            raise ScanError(f"{self.at}: {'/'.join(key.key)}'s default {key.default!r} isn't one of the values its row offers")
        return replace(key, type="enum", values=self.values, label=self.label, menu_path=self.menu_path)
