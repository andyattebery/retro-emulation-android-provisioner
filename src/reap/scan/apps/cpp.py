"""Source-reading helpers the scanners share: `find`, a token's line, and `strip_comment`, a line without its //
comment, for every scanner that needs them; and the C++ readers esde, ppsspp and dolphin use: a method's body, an
enum's names and numbers, and the lines a build compiles under #if, #ifdef, #ifndef, #elif, #else and #endif. Each
app's scanner decides which macros its build defines; the walk is the same."""

from __future__ import annotations

import re
from typing import Callable

from reap.errors import ScanError

_DIRECTIVE = re.compile(r"^\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)$")
_ENUMERATOR = re.compile(r"(\w+)(?:\s*=\s*(-?(?:0[xX][0-9a-fA-F]+|0|[1-9]\d*)))?")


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


def compiled_lines(lines: list[str], start: int, end: int, condition: Callable[[str, int], bool], file: str) -> list[tuple[int, str]]:
    """(1-based line, text) of the lines the build compiles between two 0-based indices, following #if,
    #ifdef, #ifndef, #elif, #else and #endif. `condition(expression, number)` says whether the build takes a
    #if; #ifdef and #ifndef reach it as defined(NAME) and !defined(NAME)."""
    stack: list[list[bool]] = []  # per open #if: [the enclosing branches hold, a branch was taken, this branch holds]
    out: list[tuple[int, str]] = []
    for index in range(start, end + 1):
        line, number = lines[index], index + 1
        directive = _DIRECTIVE.match(line)
        if directive is None:
            if all(level[2] for level in stack):
                out.append((number, line))
            continue
        word, rest = directive.group(1), directive.group(2)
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
    return out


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
