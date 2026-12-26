"""Source-reading helpers the scanners share: `find`, a token's line, and `strip_comment`, a line without its //
comment, for every scanner that needs them; and the C and C++ readers:
- `compiled_lines`, the lines a build compiles under #if, #ifdef, #ifndef, #elif, #else and #endif, which esde,
  ppsspp, dolphin, flycastoptions and retroarch use. Each app's scanner decides which macros its build defines; the
  walk is the same. `compiled` is the walk itself, a line at a time, for a list whose end only the compiled lines show.
  `without_comments` and `directive` are how it, and retroarch's own walk, tell a directive;
- `code_only`, a text with its comments, quoted texts and characters blanked, which the core options reader sweeps;
- `if_holds`, whether a #if's expression holds, by C's rules, which retroarch and the core options reader use;
- `method`, a method's body, which esde and dolphin use;
- `enum`, an enum's names and numbers, which dolphin uses."""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Callable

from reap.errors import ScanError

_DIRECTIVE = re.compile(r"^\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)$")
_UNREAD = re.compile(r"^\s*#\s*(elifdef|elifndef)\b")
_SET = re.compile(r"^\s*#\s*(define|undef)\s+(\w+)")
_NAME = re.compile(r"(?<!\w)[A-Za-z_]\w*")
# A text (a raw one too), a character, a // comment, a /* one, and a /* that never closes.
_COMMENT = re.compile(
    r"""(?<!\w)(?:u8|[uUL])?R"([^()\\\s]{0,16})\(.*?\)\1"|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|//[^\n]*|(?P<block>/\*.*?\*/)|(?P<open>/\*)""", re.DOTALL
)
_ENUMERATOR = re.compile(r"(\w+)(?:\s*=\s*(-?(?:0[xX][0-9a-fA-F]+|0|[1-9]\d*)))?")
_IF_COMMENT = re.compile(r"/\*.*?\*/")
_IF_TOKEN = re.compile(r"\s*(?:([A-Za-z_]\w*)|(0[xX][0-9a-fA-F]+|\d+)[uUlL]*|(&&|\|\||[=!<>]=|[!<>()]))")
_IF_LEVELS: tuple[dict[str, Callable[[int, int], bool]], ...] = (  # the binary operators, loosest first
    {"||": lambda a, b: bool(a) or bool(b)},
    {"&&": lambda a, b: bool(a) and bool(b)},
    {"==": lambda a, b: a == b, "!=": lambda a, b: a != b},
    {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, ">=": lambda a, b: a >= b},
)


def find(lines: list[str], token: str, file: str, context: str) -> int:
    """The 1-based line of the first line holding `token`; its absence is a scanner problem."""
    for number, line in enumerate(lines, 1):
        if token in line:
            return number
    raise ScanError(f"{file}: {context} no longer has {token!r}")


def method(lines: list[str], signature: str, file: str) -> tuple[int, int]:
    """0-based (start, end) of a method: its signature line to the next line that is a lone `}`."""
    for index, line in enumerate(lines):
        if line.strip() == signature:
            for end in range(index + 1, len(lines)):
                if lines[end].rstrip() == "}":
                    return index, end
            raise ScanError(f"{file}: {signature} never ends")
    raise ScanError(f"{file}: no {signature}")


def strip_comment(line: str) -> str:
    """The line without a trailing // comment, leaving // inside a string alone."""
    quoted = False
    for index, char in enumerate(line):
        if char == '"' and (index == 0 or line[index - 1] != "\\"):
            quoted = not quoted
        elif not quoted and line.startswith("//", index):
            return line[:index]
    return line


def without_comments(lines: list[str], file: str) -> list[str]:
    """The lines with every /* comment blanked out, each character left where it was. A // comment stays."""

    def blank(found: re.Match[str]) -> str:
        if found["open"]:
            raise ScanError(f"{file}:{found.string.count(chr(10), 0, found.start()) + 1}: a block comment that never closes")
        return re.sub(r"[^\n]", " ", found[0]) if found["block"] else found[0]

    return _COMMENT.sub(blank, "\n".join(lines)).split("\n")


def directive(line: str, bare: str, where: str) -> re.Match[str] | None:
    """The #if, #ifdef, #ifndef, #elif, #else or #endif a line is, or None. `bare` is the line as `without_comments` gives
    it. A line that is one of these, or a #define or #undef, only with its /* comments or only without them, is a scanner
    problem at `where`, and so is C23's #elifdef or #elifndef, which would pass as text and leave its branch misread."""
    if unread := _UNREAD.match(bare):
        raise ScanError(f"{where}: #{unread[1]}, which this reader doesn't follow")
    for kind in (_DIRECTIVE, _SET):
        found, really = kind.match(line), kind.match(bare)
        if (found is None) != (really is None):
            raise ScanError(f"{where}: #{(found or really)[1]} in a block comment, or after one, which this reader doesn't follow")
    return _DIRECTIVE.match(line)


def code_only(text: str) -> str:
    """The text with its comments, quoted texts and characters blanked, each line left where it was."""
    return _COMMENT.sub(lambda found: re.sub(r"[^\n]", " ", found[0]), text)


def compiled_lines(lines: list[str], start: int, end: int, condition: Callable[[str, int], bool], file: str) -> list[tuple[int, str]]:
    """(1-based line, text) of the lines the build compiles between two 0-based indices, following #if,
    #ifdef, #ifndef, #elif, #else and #endif. `condition(expression, number)` says whether the build takes a
    #if; #ifdef and #ifndef reach it as defined(NAME) and !defined(NAME). It knows the build's macros, not the file's:
    a condition that asks for a name an earlier line of the file defines or undefines, in a branch the build takes or
    not, is a scanner problem."""
    return list(compiled(lines, start, end, condition, file))


def compiled(
    lines: list[str], start: int, end: int, condition: Callable[[str, int], bool], file: str, *, follows_file: bool = False
) -> Iterator[tuple[int, str]]:
    """compiled_lines, a line at a time: no condition after the last line taken is asked. With `follows_file`, `condition`
    knows what the file itself has defined by the line it is asked at, so a name the file sets is no problem."""
    bare = without_comments(lines, file)
    sets: dict[str, tuple[str, int]] = {}  # each name the file itself has set so far: how, and the line
    stack: list[list[bool]] = []  # per open #if: [the enclosing branches hold, a branch was taken, this branch holds]
    for index in range(end + 1):
        line, number = lines[index], index + 1
        if (own := _SET.match(bare[index])) and not follows_file:
            sets[own[2]] = own[1], number
        if index < start:
            continue
        found = directive(line, bare[index], f"{file}:{number}")
        if found is None:
            if all(level[2] for level in stack):
                yield number, line
            continue
        word, rest = found.group(1), found.group(2)
        for name in _NAME.findall(_IF_COMMENT.sub(" ", rest).split("//")[0]) if word not in ("else", "endif") else ():
            if name in sets:
                how, at = sets[name]
                raise ScanError(f"{file}:{number}: #{word} asks for {name}, which line {at} of the file itself {how}s, and this reader doesn't follow that")
        if word in ("if", "ifdef", "ifndef"):
            enclosing = all(level[2] for level in stack)
            if word != "if":
                rest = f"{'!' if word == 'ifndef' else ''}defined({rest.strip()})"
            holds = condition(rest, number)
            stack.append([enclosing, holds, enclosing and holds])
        elif not stack:
            raise ScanError(f"{file}:{number}: #{word} without #if")
        elif word == "elif":
            enclosing, taken, _ = stack[-1]
            holds = condition(rest, number) and not taken
            stack[-1] = [enclosing, taken or holds, enclosing and holds]
        elif word == "else":
            enclosing, taken, _ = stack[-1]
            stack[-1] = [enclosing, True, enclosing and not taken]
        else:
            stack.pop()
    if stack:
        raise ScanError(f"{file}: a #if never ends")


def if_holds(expression: str, value: Callable[[str], str | None], where: str) -> bool:
    """Whether a #if's expression holds, by C's rules: `defined NAME` and `defined(NAME)`, whole numbers, `!`, `&&`,
    `||`, `==`, `!=`, `<`, `<=`, `>`, `>=` and parentheses. `value(name)` is a macro's value as text, or None when the
    build doesn't define it; it may raise for a name it refuses. A bare NAME is its value as a whole number, 0 when it
    isn't defined. Anything else (another operator, a call, a bare name whose value isn't a number, an expression cut
    short) is a scanner problem at `where`, a file and line."""
    problem = ScanError(f"{where}: can't read #if {expression.strip()}")
    text = _IF_COMMENT.sub(" ", expression).split("//")[0].rstrip()
    tokens: list[tuple[str, str, str]] = []  # (name, number, operator), one of them set
    at = 0
    while at < len(text):
        match = _IF_TOKEN.match(text, at)
        if match is None:
            raise problem
        tokens.append((match.group(1) or "", match.group(2) or "", match.group(3) or ""))
        at = match.end()
    position = 0

    def take() -> tuple[str, str, str]:
        nonlocal position
        if position >= len(tokens):
            raise problem
        position += 1
        return tokens[position - 1]

    def operator() -> str:
        return tokens[position][2] if position < len(tokens) else ""

    def name() -> str:
        found = take()[0]
        if not found or found == "defined":
            raise problem
        return found

    def primary() -> int:
        found, number, op = take()
        if found == "defined":
            if operator() != "(":
                return int(value(name()) is not None)
            take()
            is_defined = value(name()) is not None
            if take()[2] != ")":
                raise problem
            return int(is_defined)
        if found:
            text = value(found)
            try:
                return 0 if text is None else int(text, 0)
            except ValueError:
                raise problem from None
        if number:
            try:
                return int(number, 0)
            except ValueError:  # an octal number, 010: no file read today has one
                raise problem from None
        if op == "!":
            return int(not primary())
        if op == "(":
            inner = level(0)
            if take()[2] != ")":
                raise problem
            return inner
        raise problem

    def level(depth: int) -> int:
        if depth == len(_IF_LEVELS):
            return primary()
        left = level(depth + 1)
        while operator() in _IF_LEVELS[depth]:
            left = int(_IF_LEVELS[depth][take()[2]](left, level(depth + 1)))
        return left

    result = level(0)
    if position != len(tokens):
        raise problem
    return bool(result)


def enum(lines: list[str], name: str, file: str) -> list[tuple[str, int]]:
    """An enum's enumerators, in order, each with its number: the one it is given, a decimal or a hexadecimal, else the
    one after the last. A declaration with no body is passed over. An enum that isn't there, a body that never ends,
    and an enumerator the reader can't follow (an expression, a macro) are scanner problems."""
    head = re.compile(rf"^\s*enum(?:\s+(?:class|struct))?\s+{re.escape(name)}\b[^;{{]*(?:\{{.*)?$")
    start = next((index for index, line in enumerate(lines) if head.match(strip_comment(line))), None)
    if start is None:
        raise ScanError(f"{file}: no enum {name}")
    found: list[tuple[str, int]] = []
    following, opened = 0, False
    for index in range(start, len(lines)):
        text = strip_comment(lines[index])
        if not opened:
            _, brace, text = text.partition("{")
            opened = bool(brace)
            if not opened:
                continue
        body, closed, _ = text.partition("}")
        for part in filter(None, (part.strip() for part in body.split(","))):
            match = _ENUMERATOR.fullmatch(part)
            if match is None:
                raise ScanError(f"{file}:{index + 1}: can't read this enumerator of {name}")
            value = int(match.group(2), 0) if match.group(2) is not None else following
            found.append((match.group(1), value))
            following = value + 1
        if closed:
            return found
    raise ScanError(f"{file}: the enum {name} never ends")
