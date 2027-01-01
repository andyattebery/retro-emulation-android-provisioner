"""Dart source as a scanner reads it: by its tokens (docs/topics/scanning.md#building-or-fixing-a-scanner).

Dart's formatter breaks a line wherever it gets long, so no line says much by itself. `Source` cuts a file into tokens, each
with its line: a name, a number, a whole text with whatever it has in its ${…}, or a sign. Comments and spacing are gone, and
so is a comma before a closing bracket, which the formatter adds by itself. Code a scanner looks for is written as Dart and
cut the same way, so `find("prefs?.setInt(")` finds the call however it is laid out."""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

from reap.errors import ScanError

_OPEN, _CLOSE = "([{", ")]}"
_SKIPPED = re.compile(r"\s+|//[^\n]*")
_TOKEN = re.compile(r"[A-Za-z_$][\w$]*|0[xX][0-9a-fA-F]+|\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|=>|\?\?=|\?\?|\?\.|\.\.\.|\.\.|&&|\|\||[=!<>]=|\S")
_QUOTE = re.compile(r"""r?('{3}|"{3}|'|")""")
_COMMENT = re.compile(r"/\*|\*/")
_PLAIN = re.compile(r"""(['"])([^'"\\$]*)\1""")
_GIVEN = (",", ")", "]", "}", ";")  # what comes after a call or a list that is given as it is
_AFTER_ARGUMENTS = ("{", "=>", "async", "sync")


@dataclass(frozen=True)
class Argument:
    """One of a call's arguments, or a list's items: its name where it has one, and its tokens, from `start` up to `end`."""

    name: str | None
    start: int
    end: int


def cut(text: str, path: str) -> Iterator[tuple[str, int]]:
    """Each token of a text, with its line."""
    at, line, held = 0, 1, None
    while at < len(text):
        end, token = _next(text, at, path, line)
        if token is not None:
            if held is not None and token not in _CLOSE:
                yield held
            held = (token, line) if token == "," else None
            if held is None:
                yield token, line
        line += text.count("\n", at, end)
        at = end
    if held is not None:
        yield held


def _next(text: str, at: int, path: str, line: int) -> tuple[int, str | None]:
    """Where what is at `at` ends, and it, or None for spacing and a comment."""
    if skipped := _SKIPPED.match(text, at):
        return skipped.end(), None
    if text.startswith("/*", at):
        return _comment_end(text, at, path, line), None
    quote = _QUOTE.match(text, at)
    end = _text_end(text, quote, path, line) if quote else _TOKEN.match(text, at).end()
    return end, text[at:end]


def _comment_end(text: str, start: int, path: str, line: int) -> int:
    depth = 0
    for match in _COMMENT.finditer(text, start):
        depth += 1 if match[0] == "/*" else -1
        if depth == 0:
            return match.end()
    raise ScanError(f"{path}:{line}: a comment that never closes")


def _text_end(text: str, quote: re.Match[str], path: str, line: int) -> int:
    """The index after a text, whose ${…} may hold code with texts of its own. A raw one has none, and no escapes."""
    closing, raw, at = quote[1], quote[0][0] == "r", quote.end()
    while at < len(text) and (text[at] != "\n" or len(closing) == 3):
        if text.startswith(closing, at):
            return at + len(closing)
        if raw or text[at] not in "\\$":
            at += 1
        elif text.startswith("${", at):
            at = _code_end(text, at + 2, path, line)
        else:
            at += 2 if text[at] == "\\" else 1
    raise ScanError(f"{path}:{line}: a text that never closes")


def _code_end(text: str, at: int, path: str, line: int) -> int:
    """The index after the } that closes a ${, from after it."""
    depth = 1
    while at < len(text):
        at, token = _next(text, at, path, line)
        depth += {"{": 1, "}": -1}.get(token or "", 0)
        if depth == 0:
            return at
    raise ScanError(f"{path}:{line}: a ${{ that never closes")


class Source:
    """A file's tokens, and what can be asked of them. A token is named by its index."""

    def __init__(self, text: str, path: str) -> None:
        self.path = path
        cut_up = list(cut(text, path))
        self.tokens, self._lines = [token for token, _line in cut_up], [line for _token, line in cut_up]
        self._pairs = self._matched()

    def _matched(self) -> dict[int, int]:
        pairs, opened = {}, []
        for index, token in enumerate(self.tokens):
            if token in _OPEN:
                opened.append(index)
            elif token in _CLOSE:
                if not opened or _OPEN.index(self.tokens[opened[-1]]) != _CLOSE.index(token):
                    raise ScanError(f"{self.path}:{self._lines[index]}: a {token} that closes nothing")
                pairs[index] = opened[-1]
                pairs[opened.pop()] = index
        if opened:
            raise ScanError(f"{self.path}:{self._lines[opened[-1]]}: a {self.tokens[opened[-1]]} that never closes")
        return pairs

    # --- where -----------------------------------------------------------------------------------

    def at(self, index: int) -> str:
        """`path:line` of a token, for a report or a problem."""
        return f"{self.path}:{self._lines[index]}"

    def text(self, start: int, end: int) -> str:
        return " ".join(self.tokens[start:end])

    def peek(self, index: int) -> str:
        """The token at `index`, or "" past the last one."""
        return self.tokens[index] if index < len(self.tokens) else ""

    def find(self, code: str, start: int = 0, end: int | None = None) -> list[int]:
        """Where each run of tokens that `code` makes starts, between two indices."""
        wanted = tokens(code)
        last = (len(self.tokens) if end is None else end) - len(wanted)
        return [index for index in range(start, last + 1) if self.tokens[index] == wanted[0] and self.tokens[index : index + len(wanted)] == wanted]

    def one(self, code: str, what: str, start: int = 0, end: int | None = None) -> int:
        """Where the one place is that holds `code`. None, or more than one, is a ScanError naming `what` it is."""
        found = self.find(code, start, end)
        if len(found) != 1:
            where = f" ({', '.join(self.at(index) for index in found)})" if found else ""
            raise ScanError(f"{self.path}: {what}: `{code}` is there {len(found)} times{where}, not once")
        return found[0]

    def close(self, index: int) -> int:
        """The index of the bracket that closes the one at `index`."""
        return self._pairs[index]

    # --- what ------------------------------------------------------------------------------------

    def body(self, name: str, what: str) -> tuple[int, int]:
        """The tokens of the body of the file's one function, method or getter called `name`: inside its braces, or, for
        one that is an expression, from after its => to its semicolon."""
        found = list(self._bodies(name))
        if len(found) != 1:
            raise ScanError(f"{self.path}: {what}: {name} is declared {len(found)} times, not once")
        return found[0]

    def _bodies(self, name: str) -> Iterator[tuple[int, int]]:
        for index, token in enumerate(self.tokens):
            if token != name or index == 0 or self.tokens[index - 1] in (".", "?.", "set"):
                continue
            after = index + 1
            if self.tokens[index - 1] != "get":
                if self.tokens[after : after + 1] == ["<"]:
                    after = self.tokens.index(">", after) + 1
                if self.tokens[after : after + 1] != ["("]:
                    continue
                after = self._pairs[after] + 1
            if after >= len(self.tokens) or self.tokens[after] not in _AFTER_ARGUMENTS:
                continue
            while self.tokens[after] in ("async", "sync", "*"):
                after += 1
            if self.tokens[after] == "{":
                yield after + 1, self._pairs[after]
            elif self.tokens[after] == "=>":
                yield after + 1, self._expression_end(after + 1)

    def getters(self) -> list[tuple[str, int, int]]:
        """Each getter's name, and the tokens of its body as `body` gives them."""
        found = []
        for index, token in enumerate(self.tokens):
            if token == "get" and self.peek(index + 2) == "{":
                found.append((self.tokens[index + 1], index + 3, self._pairs[index + 2]))
            elif token == "get" and self.peek(index + 2) == "=>":
                found.append((self.tokens[index + 1], index + 3, self._expression_end(index + 3)))
        return found

    def _expression_end(self, index: int) -> int:
        while index < len(self.tokens) and self.tokens[index] != ";" and self.tokens[index] not in _CLOSE:
            index = self._pairs[index] + 1 if self.tokens[index] in _OPEN else index + 1
        return index

    def declares(self, index: int) -> bool:
        """Whether the name at `index`, with a ( after it, is being declared there, not called: a body comes after it."""
        return self.tokens[self._pairs[index + 1] + 1 : self._pairs[index + 1] + 2] in [[token] for token in _AFTER_ARGUMENTS]

    def same(self, name: str, code: str, what: str) -> tuple[int, int]:
        """The body of `name`, which has to be `code`, token for token. A difference is a ScanError at its first line."""
        start, end = self.body(name, what)
        wanted = tokens(code)
        for index, token in enumerate(wanted):
            if start + index >= end or self.tokens[start + index] != token:
                is_ = self.text(start + index, min(start + index + 8, end)) or "its end"
                raise ScanError(f"{self.at(min(start + index, end))}: {what}: {name} has changed: `{is_}` where it had `{' '.join(wanted[index : index + 8])}`")
        if start + len(wanted) != end:
            raise ScanError(f"{self.at(start + len(wanted))}: {what}: {name} has changed: it goes on with `{self.text(start + len(wanted), min(start + len(wanted) + 8, end))}`")
        return start, end

    def arguments(self, index: int) -> list[Argument]:
        """What the commas divide between the bracket at `index` and the one that closes it: a call's arguments, or a list's
        items. A comma between the types of a <…> divides too."""
        found, start, end = [], index + 1, self._pairs[index]
        at = start
        while at <= end:
            if at == end or self.tokens[at] == ",":
                if at > start:
                    named = self.tokens[start + 1 : start + 2] == [":"] and re.fullmatch(r"\w+", self.tokens[start]) is not None
                    found.append(Argument(self.tokens[start] if named else None, start + 2 if named else start, at))
                start = at = at + 1
            else:
                at = self._pairs[at] + 1 if self.tokens[at] in _OPEN else at + 1
        return found

    def argument(self, index: int, name: str, what: str) -> Argument:
        """The argument called `name` of the call whose bracket is at `index`."""
        found = [each for each in self.arguments(index) if each.name == name]
        if len(found) != 1:
            raise ScanError(f"{self.at(index)}: {what}: no {name}")
        return found[0]

    def condition(self, index: int) -> int | None:
        """Where it is decided that the widget at `index` isn't always in what its function gives back: an `if`, a `for`, a `?`, a
        `??` or a switch around it, a return before its own, something done to a list or a widget it is in, or a statement that only
        keeps it. None where the function always gives it back. Whether the widgets around it show it is for `around`."""
        if self.peek(index + 1) == "(" and self.peek(self._pairs[index + 1] + 1) not in _GIVEN:
            return index
        while index > 0:
            before = self.tokens[index - 1]
            if before in (",", "(", "["):
                opened = self._opener(index)
                if opened < 0:
                    return index
                if self.tokens[opened] == "{" or self.peek(self._pairs[opened] + 1) not in _GIVEN:  # a switch's arms, a map or a set
                    return opened
                index = opened
            elif before == "=>":
                outside = self._function(index - 1)
                if outside is None or outside < 0:
                    return None if outside is None else index - 1
                index = outside
            elif before in (";", "{"):
                return index
            else:
                index = self._pairs[index - 1] if before in _CLOSE else index - 1
                if self.tokens[index] in ("if", "for", "?", "??"):
                    return index
                if self.tokens[index] == "return":
                    opened = self._opener(index)
                    if self.tokens[index - 1] not in (";", "{", "}") or "return" in self.tokens[opened:index]:
                        return index
                    outside = self._function(opened)
                    if outside is None or outside < 0:
                        return None if outside is None else opened
                    index = outside
        return None

    def around(self, index: int) -> list[str]:
        """What each call is named that the token at `index` is given to, from the one nearest to it out to the function it is in."""
        names = []
        while True:
            opened = self._opener(index)
            if opened <= 0:
                return names
            if self.tokens[opened] == "{":
                outside = self._function(opened)
                if outside is None or outside < 0:
                    return names
                index = outside
                continue
            if self.tokens[opened] == "(":
                names.append(self.tokens[opened - 1])
            index = opened

    def _opener(self, index: int) -> int:
        """The bracket that the token at `index` is in, or -1."""
        index -= 1
        while index >= 0 and self.tokens[index] not in _OPEN:
            index = (self._pairs[index] if self.tokens[index] in _CLOSE else index) - 1
        return index

    def _function(self, body: int) -> int | None:
        """Whose body starts with the { or the => at `body`: None for a function with a name or a getter, where one without a
        name starts, and -1 for what is neither: a condition's block, a loop's, a switch's arm, a function declared in another."""
        opened = self._opener(body)
        if self.tokens[body] == "=>" and opened > 0 and self.tokens[opened] == "{" and self.tokens[opened - 1] == ")" and self.tokens[self._pairs[opened - 1] - 1] == "switch":
            return -1
        end = body - 1
        while self.tokens[end] in ("async", "sync", "*"):
            end -= 1
        if self.tokens[end] != ")":
            return None if self.tokens[end - 1] == "get" else -1
        start = self._pairs[end]
        named = self.tokens[start - 1]
        if named in ("if", "for", "while", "switch", "catch"):
            return -1
        if not re.fullmatch(r"\w+", named) or named in ("return", "await"):
            return start
        opened = self._opener(start)  # a function declared in another may be called only sometimes
        return -1 if opened > 0 and self.tokens[opened] == "{" and self.tokens[opened - 1] in (")", "async") else None

    def string(self, start: int, end: int) -> str | None:
        """The text that is all there is between two indices, as the app has it; None for anything else, one with an escape
        or a ${…} among them."""
        match = _PLAIN.fullmatch(self.tokens[start]) if end - start == 1 else None
        return match[2] if match else None

    def constant(self, name: str) -> str | None:
        """The text that the file's one `const String <name>` is, or None."""
        found = [index + 2 for index, token in enumerate(self.tokens[:-3]) if token == name and self.tokens[index + 1] == "=" and "const" in self.tokens[max(0, index - 2) : index]]
        return self.string(found[0], found[0] + 1) if len(found) == 1 and self.tokens[found[0] + 1] == ";" else None


def tokens(code: str) -> list[str]:
    """Code a scanner looks for, which may open a bracket it doesn't close."""
    return [token for token, _line in cut(code, "the code looked for")]
