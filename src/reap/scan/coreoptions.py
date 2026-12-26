"""A RetroArch core's own options, read from its source as its Android arm64 build declares them
(docs/topics/scanning.md#a-cores-options). One reader, read_options, serves every core whose options are one list in the
source, driven by the Options of its Spec (reap.scan.corespecs): the file the list is in, the headers it takes text from, and
what the build defines. A core that puts its list together as it runs is read by reap.scan.assembled, over the same parts.
What was read is then looked for in the built core, by reap.scan.builtcore.

The list is the one RetroArch takes, chosen by its C type. It's read as a compiler would: the lines the build compiles,
C's texts, names replaced by their text. What this can't read, or what nothing settles, is a ScanError naming the file
and line; nothing is guessed."""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from fnmatch import fnmatchcase

from reap.appdata import CoreOption
from reap.errors import ScanError
from reap.scan.apps.cpp import code_only, compiled, if_holds, without_comments
from reap.scan.apps.native import Pin, held
from reap.scan.tree import Tree

# --- What a Spec says ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class Set:
    """A name this core's build defines, to `value` as C text, with the build lines that define it."""

    rests_on: tuple[Pin, ...]
    value: str = "1"


@dataclass(frozen=True)
class Unset:
    """A name this core's build doesn't define: the build files that don't hold it, and, where one it includes sets it for
    another build, the lines that show this build passes it by."""

    absent_from: tuple[str, ...]
    rests_on: tuple[Pin, ...] = ()


@dataclass(frozen=True)
class Table:
    """The core fills the option's choices when it starts, from the rows of a table in its source: the first text of each
    row of the array `name` in `file`. `rests_on` names the lines that fill it."""

    file: str
    name: str
    rests_on: tuple[Pin, ...]


@dataclass(frozen=True)
class Open:
    """The core makes the option's choices when it runs, from what its source can't say. `always` holds those the lines
    of `rests_on` add whatever it finds, each with its label. `makes_default` says it makes the default then too."""

    rests_on: tuple[Pin, ...]
    always: tuple[tuple[str, str | None], ...] = ()
    makes_default: bool = False


@dataclass(frozen=True)
class Family:
    """Keys the core makes as it runs, `one_for` each of something its source can't list. `rests_on` names the lines that
    build them, and those that put them in the core's list."""

    one_for: str
    rests_on: tuple[Pin, ...]


@dataclass(frozen=True)
class Texts:
    """A table of the menu's texts, a row for each language, that the core copies one of into the array `used` as it starts:
    the array `name` in `file`, whose first row is English. `rests_on` names the lines that copy it."""

    file: str
    name: str
    used: str
    rests_on: tuple[Pin, ...]


@dataclass(frozen=True)
class Structs:
    """A core that keeps a struct for each option and puts them in its list as it starts. `function` does that, by a
    statement `adds` matches, its marks a space apart: its group `struct` is the struct's name, and `slot`, where there is
    one, a name of the enum `slots`, (header, name), that orders the list. `lists` are the names the list goes by. `known`
    are the other lines that name the list or a struct, and change no option. `texts` is the table some of an option's texts
    are replaced from."""

    function: str
    adds: str
    lists: tuple[str, ...]
    known: tuple[Pin, ...]
    slots: tuple[str, str] | None = None
    texts: Texts | None = None


@dataclass(frozen=True)
class Calls:
    """A core that fills one struct again for each option, and copies it into its list. `function` does that: by a call of
    `fills` with the struct `option`, the key, the label, the category, the default and the list of choices, or of a function
    of the option's own, then by a statement `adds` matches, its marks a space apart. `lists`, `known` as in Structs."""

    function: str
    fills: str
    option: str
    adds: str
    lists: tuple[str, ...]
    known: tuple[Pin, ...]


@dataclass(frozen=True)
class Options:
    """Where a core's options are read. `file` declares the list. `headers` are the files it takes text or a condition's
    names from, in the order the compiler meets them, all before the list. `flags` settles each name a condition asks for
    that no define does. `filled` says how the core fills an option's choices when it runs, by the option's key; a key
    ending in * stands for every option it starts. `passed` names each other file the sweep would stop on, or its
    folder (ending in /), with why it doesn't count. `by_name` holds each option the build doesn't declare whose name the
    core still asks RetroArch for, so that the built core holds it, with the lines that ask. `assembled` says how a core with
    no list in its source puts one together. `families` holds the keys the core makes as it runs, which aren't read: by a
    pattern, where * stands for any text."""

    file: str
    headers: tuple[str, ...] = ()
    flags: dict[str, Set | Unset] = field(default_factory=dict)
    filled: dict[str, Table | Open] = field(default_factory=dict)
    passed: dict[str, str] = field(default_factory=dict)
    by_name: dict[str, tuple[Pin, ...]] = field(default_factory=dict)
    assembled: Structs | Calls | None = None
    families: dict[str, Family] = field(default_factory=dict)

    def passes(self, path: str) -> bool:
        """Whether `passed` names a file, or a folder it's in."""
        return any(path.startswith(passed) if passed.endswith("/") else path == passed for passed in self.passed)


@dataclass(frozen=True)
class OptionsReading:
    """What was read: the options by key, the path:line of each, and the keys whose declared default is none of the
    option's choices, or is left out, so that RetroArch starts them at the first. `left_out` gives the path:line of each
    option the list has and the build doesn't declare, but for those of the Options' `by_name`, and `unread` that of each
    row the build leaves out whose key can't be read. `made_keys` gives each of the Options' `families` what it's one for."""

    options: dict[str, CoreOption]
    where: dict[str, str]
    first_choice: tuple[str, ...] = ()
    left_out: dict[str, str] = field(default_factory=dict)
    unread: tuple[str, ...] = ()
    made_keys: dict[str, str] = field(default_factory=dict)


_ANDROID = ("ANDROID", "__ANDROID__")  # what the toolchain defines for every Android build: the one list here held to no line
_FIX = "read what the build does now, and fix the core's Options"

# --- The other files that send options ----------------------------------------------------------------

_SENDS = "RETRO_ENVIRONMENT_SET_"
_CALL = re.compile(rf"\b{_SENDS}(?:CORE_OPTIONS(?:_V2)?(?:_INTL)?|VARIABLES)\b")  # not the calls that hide an option
_OWN_DEFINE = re.compile(rf"^[ \t]*#[ \t]*define[ \t]+{_SENDS}\w+", re.MULTILINE)  # each core's libretro.h has them
_C_FILES = (".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx", ".inc", ".inl", ".m", ".mm")


def _sweep(tree: Tree, options: Options) -> set[str]:
    """The calls the options file sends its options by, once no other C or C++ file of the tree, but for those the Spec
    passes over, does one of two things. It sends options: a core does by five named calls, so a list anywhere else shows
    here. Or it defines or undefines a name of `flags`, which the build files then don't settle alone."""
    calls: set[str] = set()
    sends, defines = [], []
    own_define = re.compile(rf"^[ \t]*#[ \t]*(?:define|undef)[ \t]+({'|'.join(map(re.escape, options.flags)) or '(?!)'})(?!\w)", re.MULTILINE)
    read = (options.file, *options.headers)
    marked = {path for path, line in tree.lines_holding((_SENDS, *options.flags), _C_FILES) if _SENDS in line or (path not in read and own_define.match(line))}
    for path in sorted(marked):
        if options.passes(path):
            continue
        code = _OWN_DEFINE.sub(lambda found: " " * len(found[0]), code_only(tree.read(path)))
        found = list(_CALL.finditer(code))
        if path == options.file:
            calls = {call[0].removeprefix(_SENDS) for call in found}
        elif found:
            sends.append(f"{path}:{code.count(chr(10), 0, found[0].start()) + 1}")
        if path not in read:
            defines += [f"{path}:{code.count(chr(10), 0, define.start()) + 1} ({define[1]})" for define in own_define.finditer(code)]
    if sends:
        raise ScanError(
            f"{', '.join(sends)}: sends options to RetroArch, and the core's Options neither reads it "
            "nor passes it over: read what it sends, and make it the file read or list it in `passed` with why"
        )
    if defines:
        raise ScanError(f"{', '.join(defines)}: sets a name the core's Options settles by the build files alone: find whether the options file sees it, and name it in `headers`, or in `passed` with why")
    if not calls:
        raise ScanError(f"{options.file}: sends no options to RetroArch now: find the file that does, and fix the core's Options")
    return calls


# --- C, as this core's build compiles it --------------------------------------------------------------

_DIRECTIVE = re.compile(r"^\s*#\s*(\w+)\b(.*)$")
_DEFINE = re.compile(r"\s+(\w+)(\()?(.*)", re.DOTALL)
_TOKEN = re.compile(r'\s*(?://.*|"((?:\\.|[^"\\])*)"|([A-Za-z_]\w*)|(\d\w*)|(\S))')
_ESCAPES = {"n": "\n", "t": "\t", '"': '"', "'": "'", "\\": "\\"}
_NULL = ("NULL", "nullptr", "0")


@dataclass(frozen=True)
class _Token:
    kind: str  # text, name, null or the mark itself
    text: str  # a text's with its escapes, for _unescaped
    line: int  # in the options file: a name's text counts at the line that uses it


@dataclass(frozen=True)
class _Define:
    line: int
    body: str | None  # None for an #undef
    takes_arguments: bool = False


class _Source:
    """A file's lines, /* comments blanked, with its directives and what it defines."""

    def __init__(self, file: str, text: str) -> None:
        self.file = file
        self.lines = without_comments(text.replace("\r\n", "\n").split("\n"), file)
        self.text = "\n".join(self.lines)
        self.code = code_only(self.text)
        for number, (line, code) in enumerate(zip(self.lines, self.code.split("\n")), 1):
            if line.endswith("\\") and not code.endswith("\\"):  # C takes the next line into it too
                raise ScanError(f"{file}:{number}: a // comment or a text that goes on past a backslash at the line's end, which this reader doesn't follow")
        self.defines: dict[str, list[_Define]] = {}
        self._conditions: list[tuple[int, str, str]] = []  # (line, word, the rest) of each #if, #elif, #else and #endif
        directives = []
        for number, line in enumerate(self.lines, 1):
            found = _DIRECTIVE.match(line)
            if found is None:
                continue
            word, rest = found.groups()
            directives.append((word, rest.split("//")[0].split()))
            if word in ("elifdef", "elifndef"):
                raise ScanError(f"{file}:{number}: #{word}, which this reader doesn't follow")
            if word in ("if", "ifdef", "ifndef", "elif", "else", "endif"):
                self._conditions.append((number, word, rest))
            elif word in ("define", "undef"):
                following = number
                while rest.endswith("\\") and following < len(self.lines):
                    rest, following = rest[:-1] + "\n" + self.lines[following], following + 1
                if (named := _DEFINE.match(rest)) is None:
                    continue  # C compiles none without a name, so this is one the build passes by
                name, arguments, body = named.groups()
                self.defines.setdefault(name, []).append(_Define(number, body.strip() if word == "define" else None, bool(arguments)))
        # A header's own guard: its first directive, whose name the second defines, closed by the last.
        guarded = len(directives) > 2 and directives[0][0] == "ifndef" and directives[1] == ("define", directives[0][1]) and directives[-1][0] == "endif"
        self._guard = self._conditions[0][0] if guarded else None

    def around(self, number: int) -> list[list[tuple[int, str]]]:
        """The conditions a line is under: for each open #if, its branches down to the line's, each its line and expression,
        with an #else as `1`. The header's own guard is left out."""
        open_: list[list[tuple[int, str]]] = []
        for line, word, rest in self._conditions:
            if line >= number:
                break
            if word in ("endif", "elif", "else") and not open_:
                raise ScanError(f"{self.file}:{line}: #{word} without #if")
            if word == "endif":
                open_.pop()
            elif word in ("elif", "else"):
                open_[-1].append((line, rest if word == "elif" else "1"))
            else:
                open_.append([(line, rest if word == "if" else f"{'!' if word == 'ifndef' else ''}defined({rest.split('//')[0].strip()})")])
        return [branches for branches in open_ if branches[0][0] != self._guard]


class _Build:
    """The headers and the options file, as this core's build compiles them."""

    def __init__(self, tree: Tree, options: Options) -> None:
        self._options = options
        self.sources = [_Source(file, tree.read(file)) for file in (*options.headers, options.file)]
        for name, flag in options.flags.items():
            if isinstance(flag, Unset):
                for file in flag.absent_from:
                    _absent(tree, file, name)
            if flag.rests_on:
                held(tree, f"{name} {'being set' if isinstance(flag, Set) else 'not being set'}", flag.rests_on, _FIX)
            elif isinstance(flag, Set) or not flag.absent_from:
                raise ScanError(f"the core's Options settles {name} by no line of a build file")

    def holds(self, source: int, expression: str, number: int) -> bool:
        """Whether a condition at a line of a source holds."""

        def value(name: str) -> str | None:
            found = self._defined(source, name, number)
            if found is not None:
                return found.body
            flag = self._options.flags.get(name)
            if flag is None and name not in _ANDROID:
                raise ScanError(f"{where}: asks for {name}, which nothing settles: find whether the core's Android arm64 build defines it, and add it to the core's Options")
            return "1" if flag is None else flag.value if isinstance(flag, Set) else None

        where = f"{self.sources[source].file}:{number}"
        return if_holds(expression, value, where)

    def compiles(self, source: int, number: int) -> bool:
        """Whether the build compiles a line, by the conditions around it alone."""
        return all(
            not any(self.holds(source, expression, line) for line, expression in branches[:-1]) and self.holds(source, branches[-1][1], branches[-1][0])
            for branches in self.sources[source].around(number)
        )

    def _defined(self, source: int, name: str, before: int) -> _Define | None:
        """What the #define or #undef in effect at a line says of a name: the last one compiled above it in its own file,
        else in the headers before that. None where there is none."""
        for index in range(source, -1, -1):
            for define in reversed(self.sources[index].defines.get(name, ())):
                if (index < source or define.line < before) and self.compiles(index, define.line):
                    return define
        return None

    def after(self, source: int, offset: int) -> tuple[int, Iterator[_Token]]:
        """The tokens the build compiles from an offset in a source's text on, and the line that is on."""
        text, file = self.sources[source].text, self.sources[source].file
        start, column = text.count("\n", 0, offset) + 1, offset - (text.rfind("\n", 0, offset) + 1)
        lines = self.sources[source].lines
        walk = compiled(lines, start - 1, len(lines) - 1, lambda expression, number: self.holds(source, expression, number), file, follows_file=True)
        return start, self.tokens((number, line[column:] if number == start else line) for number, line in walk)

    def tokens(self, lines: Iterable[tuple[int, str]]) -> Iterator[_Token]:
        """The tokens of some lines of the options file."""
        for number, line in lines:
            yield from _tokens(line, number)

    def spelled_out(self, tokens: Iterable[_Token], within: tuple[str, ...] = ()) -> Iterator[_Token]:
        """The tokens with each name replaced by the text it stands for."""
        for token in tokens:
            if token.kind != "name":
                yield token
                continue
            where = f"{self.sources[-1].file}:{token.line}"
            if token.text in within:
                raise ScanError(f"{where}: {token.text} stands for itself")
            yield from self.spelled_out(_tokens(self._text(token.text, token.line, where), token.line), (*within, token.text))

    def _text(self, name: str, number: int, where: str) -> str:
        define = self._defined(len(self.sources) - 1, name, number)
        if define is None:
            flag = self._options.flags.get(name)
            if isinstance(flag, Set):
                return flag.value
        elif define.takes_arguments:
            raise ScanError(f"{where}: {name} is a macro that takes arguments, which this reader doesn't follow")
        elif define.body is not None:
            return define.body
        self.set_once(name, where)
        constant = re.compile(
            rf'^[ \t]*(?:(?:static|constexpr|inline|const)\s+)*char\s*(?:const\s*)?(?:\*\s*(?:(?:const|constexpr)\s+)?{name}|{name}\s*\[\s*\])\s*=\s*("(?:\\.|[^"\\\n])*")\s*;',
            re.MULTILINE,
        )
        found = [
            match[1] for index, source in enumerate(self.sources) for match in constant.finditer(source.text)
            if self.compiles(index, source.text.count("\n", 0, match.start()) + 1)
        ]
        if len(found) != 1:
            raise ScanError(f"{where}: {name} has {'no text' if not found else f'{len(found)} texts'} this reader finds: name the header that defines it in the core's Options, or teach the reader")
        return found[0]


    def set_once(self, name: str, where: str) -> None:
        """A name is set where it's declared and nowhere else. One set again as the core runs stands for more than that text or list."""
        for source in self.sources:
            for found in re.finditer(rf"^(.*?)(?<![\w.>]){name}\s*(?:\[[^\]\n]*\]\s*)*=(?!=)", source.code, re.MULTILINE):
                if re.fullmatch(r"\s*(?!else\b)(?:(?:\w+::)*\w+[\s*]+)+", found[1]) is None:  # else the type it's declared with
                    raise ScanError(f"{where}: {name} is set again on line {source.code.count(chr(10), 0, found.start(1)) + 1} of {source.file}, so what it stands for as the core runs has to be read")


def _absent(tree: Tree, file: str, name: str) -> None:
    """A build file that doesn't hold a name, on its own or as -DNAME."""
    for number, line in enumerate(tree.read(file).splitlines(), 1):
        if re.search(rf"(?:(?<!\w)|-D){re.escape(name)}(?!\w)", line):
            raise ScanError(f"{file}:{number}: holds {name}, which the core's Options says the build doesn't define: {_FIX}")


def _tokens(text: str, line: int) -> Iterator[_Token]:
    at = 0
    text = text.rstrip()
    while at < len(text):
        found = _TOKEN.match(text, at)
        at = found.end()  # a mark is any character, so there is always a match
        quoted, name, number, mark = found.groups()
        if quoted is not None:
            yield _Token("text", quoted, line)
        elif name in _NULL or number in _NULL:
            yield _Token("null", name or number, line)
        elif name:
            yield _Token("name", name, line)
        elif number or mark:
            yield _Token(number or mark, number or mark, line)


def _unescaped(quoted: str, where: str) -> str:
    """A C text's characters, by the escapes the cores use."""
    if "\ufffd" in quoted:  # what the git cache leaves where the file's bytes aren't UTF-8
        raise ScanError(f"{where}: {quoted!r} isn't UTF-8")

    def character(found: re.Match[str]) -> str:
        if found[1] not in _ESCAPES:
            raise ScanError(f"{where}: can't read {found[0]} in a text")
        return _ESCAPES[found[1]]

    return re.sub(r"\\(.)", character, quoted)


# --- The list -----------------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Layout:
    """A list type: the last call of its generation, the fields a row has, and where the ones read are."""

    call: str
    fields: int
    values: int | None = None  # None: the label's text holds the choices too


_LAYOUTS = {  # newest first: the first the file has is the one RetroArch takes
    "retro_core_option_v2_definition": _Layout("CORE_OPTIONS_V2", 8, 6),  # key, label, label in a category, help, help in one, category, values, default
    "retro_core_option_definition": _Layout("CORE_OPTIONS", 5, 3),  # key, label, help, values, default
    "retro_variable": _Layout("VARIABLES", 2),  # key, "Label; first|second"
}


@dataclass(frozen=True)
class _Field:
    value: str | None | list[_Field]
    line: int


def read_options(tree: Tree, options: Options) -> OptionsReading:
    """The core's options, from the one list RetroArch takes."""
    calls = _sweep(tree, options)
    build = _Build(tree, options)
    kind, start, column = _list(build, calls)
    source = len(build.sources) - 1
    lines = build.sources[-1].lines
    walk = compiled(lines, start - 1, len(lines) - 1, lambda expression, number: build.holds(source, expression, number), options.file, follows_file=True)
    end = start

    def listed() -> Iterator[tuple[int, str]]:
        nonlocal end  # the last line read is the list's
        for end, line in walk:
            yield end, line[column:] if end == start else line

    tokens = build.spelled_out(build.tokens(listed()))
    found = Found(tree, options)
    ended = 0
    for row in _braced(tokens, options.file, start):
        at = f"{options.file}:{row.line}"
        if ended:
            raise ScanError(f"{at}: a row after the one that ends the list, on line {ended}")
        if not isinstance(row.value, list):
            raise ScanError(f"{at}: a row that isn't in braces")
        if not row.value or not row.value[0].value:  # NULL or "", as RetroArch ends it
            ended = row.line
            continue
        found.add(*_row(row.value, _LAYOUTS[kind], at), at)
    return found.reading(start, _keys(build, start, column, end))


class Found:
    """The options of a core as a reader finds them, each settled as it's added: its choices, by the Options' `filled` where the
    core makes them, and the default RetroArch starts at."""

    def __init__(self, tree: Tree, options: Options) -> None:
        self._tree, self._options = tree, options
        self._read: dict[str, CoreOption] = {}
        self._where: dict[str, str] = {}
        self._first_choice: list[str] = []
        self._filled: set[str] = set()

    def add(self, key: str, label: str, declared: str | None, values: list[tuple[str, str | None]], at: str, worded: bool = False) -> None:
        """An option as the source declares it, at a path:line. `worded` says some of its choices, or its default, are in the
        language RetroArch is set to, so that `values`, the English ones, aren't the whole of them."""
        options = self._options
        if key in self._read:
            raise ScanError(f"{at}: {key} is declared twice, first at {self._where[key]}")
        names = [name for name in options.filled if (key.startswith(name[:-1]) if name.endswith("*") else key == name)]
        self._filled.update(names)
        fill = options.filled[names[0]] if names else None
        if fill is not None:
            held(self._tree, f"{key}'s choices", fill.rests_on, _FIX)
        if isinstance(fill, Table):
            values = _table(self._tree, options, fill)
        elif isinstance(fill, Open):
            values = [*fill.always, *(choice for choice in values if choice not in fill.always)]
        elif len(values) < 2:
            raise ScanError(f"{at}: {key} has {'one choice' if values else 'no choice'}: find how the core fills its list, and add it to `filled` in the core's Options")
        chosen = [value for value, _label in values]
        default = declared
        if isinstance(fill, Open) and fill.makes_default:
            if declared:
                raise ScanError(f"{at}: {key} is declared with the default {declared!r}, and the core's Options says the core makes it as it runs")
            default = None
        elif declared not in chosen and not (isinstance(fill, Open) and declared):  # an open list may gain the default as the core runs
            if not chosen:
                raise ScanError(f"{at}: {key} has no default and no choice to start at")
            default = chosen[0]
            if declared or fill is None:  # a list the core fills may well declare none
                self._first_choice.append(key)
        try:
            self._read[key] = CoreOption(label, default, tuple(values), worded or isinstance(fill, Open))
        except ValueError as exc:
            raise ScanError(f"{at}: {key}: {exc}") from exc
        self._where[key] = at

    def reading(self, start: int, rows: Iterable[tuple[str | None, int]]) -> OptionsReading:
        """What was read, once it's held against `rows`: the key and line of each row the source has, whether the build
        compiles it or not, with None for a key that can't be read. `start` is the line the options begin at."""
        options, read, where = self._options, self._read, self._where
        if not read:
            raise ScanError(f"{options.file}:{start}: the list holds no option")
        if unused := options.filled.keys() - self._filled:
            raise ScanError(f"{options.file}: declares no {', '.join(sorted(unused))}, which the core's Options says how the core fills")
        keys: dict[str, int] = {}
        unread: dict[str, None] = {}
        for key, number in rows:
            if key is None:
                unread[f"{options.file}:{number}"] = None
            else:
                keys[key] = number
        if lost := read.keys() - keys.keys():
            raise ScanError(f"{options.file}:{start}: {', '.join(sorted(lost))} not found again among the list's rows in every branch: teach _keys the row's form")
        left_out = {key: f"{options.file}:{number}" for key, number in keys.items() if key not in read}
        for key, pins in options.by_name.items():
            held(self._tree, f"{key} being asked for by name", pins, "find whether the core still asks for it, and fix the core's Options")
            if left_out.pop(key, None) is None:
                raise ScanError(f"{options.file}: {key}, which the core's Options says the build doesn't declare, {f'is declared at {where[key]}' if key in read else 'is in no row of the list: the row has gone, or the start of every key is read wrong'}")
        for pattern, family in options.families.items():
            held(self._tree, f"the keys {pattern}", family.rests_on, "read how the core makes those keys now, and fix the core's Options")
            if one := next((key for key in read if fnmatchcase(key, pattern)), None):
                raise ScanError(f"{where[one]}: {one} is one of the keys {pattern}, which the core's Options says the core makes as it runs")
        made = {pattern: family.one_for for pattern, family in options.families.items()}
        return OptionsReading(read, where, tuple(sorted(self._first_choice)), left_out, tuple(unread), made)


def _keys(build: _Build, start: int, column: int, end: int) -> Iterator[tuple[str | None, int]]:
    """The key and line of each row of the list, in every branch of every condition. A branch begins as deep in braces as
    the #if it belongs to, since the list has to be whole whichever the build takes. A key is None where it can't be read,
    as in a branch for another platform, whose names nothing here defines: that's no reason to stop, since the build has no such row."""
    source = build.sources[-1]
    depth, keys = 0, ()  # `keys`: what the key being read may be so far, by the branches it has passed; none outside a key
    opened: list[tuple[int, tuple[str, ...], list[str], bool]] = []  # per open #if: the depth and `keys` it began with, the `keys` its branches gave, whether it has an #else
    for number in range(start, end + 1):
        line = source.lines[number - 1]
        if found := _DIRECTIVE.match(line):
            word = found[1]
            if word in ("if", "ifdef", "ifndef"):
                opened.append((depth, keys, [], False))
            elif word in ("elif", "else"):
                depth, began, given, _ = opened.pop()
                opened.append((depth, began, [*given, *keys], word == "else"))
                keys = began
            elif word == "endif":
                _, began, given, whole = opened.pop()
                # with no #else the key may go on as it began, unless the branch ended it: a row whose key is in some branch needs one of them
                keys = tuple(dict.fromkeys((*given, *keys, *(() if whole or not keys else began))))
            continue
        for raw in build.tokens([(number, line[column:] if number == start else line)]):
            try:
                tokens = list(build.spelled_out([raw])) if depth == 0 or keys else [raw]  # a name may stand for a key, or for a whole row
            except ScanError:
                yield None, number
                keys = ()
                continue
            for token in tokens:
                if keys and token.kind == "text":
                    try:
                        keys = tuple(key + _unescaped(token.text, "") for key in keys)
                    except ScanError:
                        yield None, number
                        keys = ()
                    continue
                if any(keys):
                    yield from ((key, number) for key in keys if key)
                elif keys and token.kind not in ("null", ",", "}"):  # a row that opens with something else: `.key = "…"`, say
                    yield None, number
                keys = ()
                if token.kind == "{":
                    depth += 1
                    keys = ("",) if depth == 1 else ()
                elif token.kind == "}":
                    depth -= 1
                    if depth < 0:
                        return


def _list(build: _Build, calls: set[str]) -> tuple[str, int, int]:
    """The list RetroArch takes: its type, and the line and column after its opening brace. It is chosen by the newest type
    a list compiled in the options file has, which has to be the newest the file sends: else the list it sends is
    somewhere this doesn't look."""
    source = build.sources[-1]
    for kind, layout in _LAYOUTS.items():
        head = re.compile(rf"^[ \t]*(?:(?:static|const|constexpr)\s+)*(?:struct\s+)?{kind}\s+\w+\s*\[[^\]\n]*\]\s*=\s*\{{", re.MULTILINE)
        found = []
        for match in head.finditer(source.text):
            if build.compiles(len(build.sources) - 1, source.text.count("\n", 0, match.start()) + 1):
                found.append(match)
        sent = layout.call in calls or f"{layout.call}_INTL" in calls
        if len(found) > 1:
            lines = " and ".join(str(source.text.count("\n", 0, match.start()) + 1) for match in found)
            raise ScanError(f"{source.file}: {len(found)} lists of the type RetroArch takes, on lines {lines}: which one is sent has to be read")
        if bool(found) != sent:
            raise ScanError(f"{source.file}: {'has a list of' if found else 'sends options by a call for'} {kind}, and {'sends none by its call' if found else 'has no such list'}")
        if found:
            end = found[0].end()
            return kind, source.text.count("\n", 0, end) + 1, end - (source.text.rfind("\n", 0, end) + 1)
    raise ScanError(f"{source.file}: has no list of options")  # _sweep found a call, so one type above answered


def _braced(tokens: Iterator[_Token], file: str, start: int) -> list[_Field]:
    """The items of a braced list whose opening brace is taken, each a text, None for NULL, or a list of its own."""
    items: list[_Field] = []
    line, after = start, None  # `after` is the token an item was followed by, once read

    def following() -> _Token:
        token = next(tokens, None)
        if token is None:
            raise ScanError(f"{file}:{start}: the list that opens here never ends")
        return token

    while True:
        token = following()
        line = token.line
        if token.kind == "}":
            return items
        if token.kind == "{":
            items.append(_Field(_braced(tokens, file, line), line))
            after = following()
        elif token.kind == "null":
            items.append(_Field(None, line))
            after = following()
        elif token.kind == "text":
            text = _unescaped(token.text, f"{file}:{line}")
            while (after := following()).kind == "text":  # C joins neighbours
                text += _unescaped(after.text, f"{file}:{after.line}")
            items.append(_Field(text, line))
        else:
            raise ScanError(f"{file}:{line}: can't read {token.text!r} here")
        if after.kind == "}":
            return items
        if after.kind != ",":
            raise ScanError(f"{file}:{after.line}: can't read {after.text!r} here")


def _row(fields: list[_Field], layout: _Layout, at: str) -> tuple[str, str, str | None, list[tuple[str, str | None]]]:
    """A row's key, label, declared default and choices. A default left out is NULL, to C."""
    if len(fields) != layout.fields and not (layout.values is not None and len(fields) == layout.fields - 1):
        raise ScanError(f"{at}: a row of {len(fields)} fields, not {layout.fields}")
    texts = [item.value for index, item in enumerate(fields) if index != layout.values]
    if any(isinstance(text, list) for text in texts):
        raise ScanError(f"{at}: a list where the row has a text")
    key, label = texts[0], texts[1]
    if not label:
        raise ScanError(f"{at}: {key} has no label")
    if layout.values is None:
        label, _, choices = label.partition("; ")
        values = [(value, None) for value in choices.split("|") if value]
        return key, label, values[0][0] if values else None, values
    listed = fields[layout.values].value
    if not isinstance(listed, list):
        raise ScanError(f"{at}: {key}'s choices aren't a list")
    return key, label, texts[-1] if len(fields) == layout.fields else None, _choices(listed, key, at)


def _choices(listed: list[_Field], key: str, at: str) -> list[tuple[str, str | None]]:
    """The choices of a braced list: down to its NULL pair, or to its end where it has none."""
    values: list[tuple[str, str | None]] = []
    file = at.rpartition(":")[0]
    for index, choice in enumerate(listed):
        pair = choice.value
        if not isinstance(pair, list) or not 1 <= len(pair) <= 2 or any(isinstance(part.value, list) for part in pair):
            raise ScanError(f"{file}:{choice.line}: a choice of {key} that isn't a value and its label")
        if not pair[0].value:  # NULL or "", as RetroArch ends it
            if index != len(listed) - 1:
                raise ScanError(f"{file}:{choice.line}: {key} has a choice after the one that ends its list")
            break
        values.append((pair[0].value, pair[1].value if len(pair) == 2 else None))
    return values


def _table(tree: Tree, options: Options, table: Table) -> list[tuple[str, str | None]]:
    """The first text of each row of a table, as the choices the core makes of it."""
    start, tokens = _array(tree, options, table.file, table.name)
    values: list[tuple[str, str | None]] = []
    depth, row = 0, None  # `row`: the first text of the row that is open, None once it is whole
    for token in tokens:
        where = f"{table.file}:{token.line}"
        if row is not None and token.kind == "text":
            row += _unescaped(token.text, where)
        elif row is not None:
            if not row or token.kind not in (",", "}"):
                raise ScanError(f"{where}: a row of {table.name} that doesn't start with a text alone")
            values.append((row, None))
            row = None
        elif depth == 0 and token.kind not in ("{", "}", ","):
            raise ScanError(f"{where}: can't read {token.text!r} between the rows of {table.name}")
        if depth == 0 and token.kind == "{":
            row = ""
        depth += {"{": 1, "}": -1}.get(token.kind, 0)
        if depth < 0:
            return values
    raise ScanError(f"{table.file}:{start}: the table {table.name} never ends")


def _array(tree: Tree, options: Options, file: str, name: str) -> tuple[int, Iterator[_Token]]:
    """The one array `name` of a file, as the build compiles it: the line its list starts on, and the tokens after the opening
    brace, on past the list's end."""
    build = _Build(tree, Options(file, flags=options.flags))
    source = build.sources[0]
    declared = list(re.finditer(rf"^[^\n;#]*\b{re.escape(name)}(?:\s*\[[^\]\n]*\])+\s*=\s*\{{", source.code, re.MULTILINE))
    heads = [head for head in declared if build.compiles(0, source.code.count("\n", 0, head.start()) + 1)]
    if declared and not heads:
        raise ScanError(f"{file}:{source.code.count(chr(10), 0, declared[0].end()) + 1}: the build doesn't compile the table {name}")
    if len(heads) != 1:
        raise ScanError(f"{file}: declares {len(heads)} tables {name}, not one")
    build.set_once(re.escape(name), file)
    return build.after(0, heads[0].end())
