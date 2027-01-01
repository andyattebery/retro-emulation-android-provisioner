"""ES-DE's menus, read from its C++ source (docs/topics/scanning.md#es-des-menus): for each key a menu sets, its name on
screen, the menu it is in and its choices.

The tie between a key and its row is the code that saves the menu: it sets the key from a control, and the control has a row
with a name, and, for a list, the choices. The reader goes through a file's functions word by word, as an Android build
compiles them. Whatever it can't tie or read is a ScanError with the file and line, never a guess, and so is a file that sets
a key and is neither one of MENUS nor in NO_MENU."""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field

from reap.appdata import Key
from reap.errors import ScanError
from reap.scan.apps.cpp import compiled_lines, strip_comment, without_comments
from reap.scan.tree import Tree

_GUIS = "es-app/src/guis/"
MAIN_MENU = "GuiMenu"
MENUS = tuple(
    f"{_GUIS}{name}.cpp"
    for name in (MAIN_MENU, "GuiScraperMenu", "GuiCollectionSystemsOptions", "GuiScreensaverOptions", "GuiMediaViewerOptions", "GuiSystemStatusOptions", "GuiGameImporter")
)
SETTINGS_HEADER = "es-core/src/Settings.h"
SORTS = "es-app/src/FileSorts.cpp"
SOURCES = ("es-app/src/", "es-core/src/")
# Each other file that sets a key, and why it is no menu.
NO_MENU = {
    "es-app/src/ApplicationUpdater.cpp": "the day of the last check for an update",
    "es-app/src/CollectionSystemsManager.cpp": "the theme it falls back to",
    "es-app/src/FileData.cpp": "when a game was launched",
    "es-app/src/UIModeController.cpp": "the mode left with the passkey",
    "es-app/src/guis/GuiApplicationUpdater.cpp": "the folder the last update went to",
    "es-app/src/main.cpp": "the command line, and the start-up",
    "es-app/src/scrapers/Scraper.cpp": "a scraper that isn't there, put back to one that is",
    "es-app/src/views/ViewController.cpp": "the ROM folder, which has no key on Android, and a start-up system that is gone",
    "es-core/src/AudioManager.cpp": "a volume out of range",
    "es-core/src/Settings.cpp": "the keys themselves",
    SETTINGS_HEADER: "the keys themselves",
    "es-core/src/ThemeData.cpp": "the theme it falls back to, and its transitions",
    "es-core/src/Window.cpp": "the debug shortcuts",
    "es-core/src/renderers/Renderer.cpp": "a display that isn't there",
    "es-core/src/renderers/RendererOpenGL.cpp": "VSync where the driver has none",
    "es-core/src/resources/TextureDataManager.cpp": "a VRAM limit out of range",
    "es-core/src/utils/LocalizationUtil.cpp": "the language found",
}
# The keys whose choices ES-DE puts together as it runs: from a theme, or from the systems and collections there are.
AS_IT_RUNS = frozenset({
    "Theme", "ThemeVariant", "ThemeColorScheme", "ThemeFontSize", "ThemeAspectRatio", "ThemeTransitions", "ThemeLanguage",
    "CollectionSystemsAuto", "CollectionSystemsCustom", "StartupSystem", "ImporterTargetSystem",
})
# What a menu sets along with another key, and shows no row for.
ALONG = frozenset({"Debug", "ForceFull", "ForceKid", "ForceKiosk"})
# The rows that set no key: the systems to scrape, which last as long as ES-DE runs.
NO_KEY = frozenset({"SCRAPE THESE SYSTEMS"})
# A key with choices that a menu also sets by itself: one that isn't a sort order is put back to its default.
PUT_BACK = frozenset({"DefaultSortOrder"})

_C_FILES = (".cpp", ".h", ".cc", ".cxx", ".hpp", ".hh", ".inl", ".mm")
_SETTER = re.compile(r"(?<!\w)set(Bool|Int|Float|String)(?!\w)")  # by its name alone: it may be handed on, as `&Settings::setBool`
_SETTERS = {"setBool", "setInt", "setFloat", "setString"}
_NO_KEYS = {"Settings", "getInstance", "loadFile", "saveFile", "setDefaults"}  # the other methods of ES-DE's settings
_KEYED = _SETTERS | {f"get{default}{kind}" for default in ("", "Default") for kind in ("Bool", "Int", "Float", "String")}
_METHOD = re.compile(r"(\w+)\s*\(")
_CONTROL = re.compile(r"(?<!\w)(OptionListComponent|SwitchComponent|SliderComponent|addSaveFunc|addWithLabel|addEditableTextComponent)(?!\w)")
_TOKEN = re.compile(r'\s*(?:"((?:\\.|[^"\\])*)"|(\'(?:\\.|[^\'\\])+\')|([A-Za-z_]\w*)|(\d[\w.]*)|(->|::|<<|&&|\|\||[=!<>+\-*/|&^%]=|\+\+|--|\S))')
_OPEN, _CLOSE = {"(": ")", "[": "]", "{": "}"}, {")": "(", "]": "[", "}": "{"}
_ESCAPES = {"n": "\n", "t": "\t", '"': '"', "'": "'", "\\": "\\"}
_LIST, _SWITCH, _SLIDER, _TEXT = "OptionListComponent", "SwitchComponent", "SliderComponent", "TextComponent"
_KINDS = (_LIST, _SWITCH, _SLIDER, _TEXT)
_GETTERS = ("getSelected", "getSelectedId", "getSelectedObjects", "getState", "getValue", "getHiddenValue")
_TYPES = {"Bool": "bool", "Int": "int", "Float": "float", "String": "string"}
# What a menu asks of a list, or does to it, that leaves its choices as they are.
_HARMLESS = frozenset({
    *_GETTERS, "getNumEntries", "getEnabled", "getParent", "getChildIndex", "selectEntry", "unselectEntry", "setEnabled", "setOpacity", "setCallback",
    "add", "clearEntries",  # and these two are read
})
# How a list's choice reaches the file, `$` standing for the control: as the choice's value, as its place in the list, or as a sort order's words.
_VALUE = ("$ -> getSelected ( )", "atoi ( $ -> getSelected ( ) . c_str ( ) )")
_PLACE = "$ -> getSelectedId ( )"
_SORT = "$ . get ( ) -> getSelected ( ) -> description"
# What a menu does with the sort orders: it lists every one but the last two, each by its own words. Nothing else there may name their number.
_SORTS_COUNTED = "unsigned int numSortTypes { static_cast < unsigned int > ( FileSorts :: SortTypes . size ( ) - 2 ) } ;"
_SORT_NAME = "Utils :: String :: toUpper ( _ ( sort . description . c_str ( ) ) ) , & sort"
_SORTS_LISTED = (
    "for ( unsigned int i { 0 } ; i < numSortTypes ; ++ i ) { const FileData :: SortType & sort { FileSorts :: SortTypes [ i ] } ; if ( sort . description == sortOrder ) "
    f"$ -> add ( {_SORT_NAME} , true ) ; else $ -> add ( {_SORT_NAME} , false ) ; }}"
)
_ALL_SORTS = "SortTypes { typesArr , typesArr + sizeof ( typesArr ) / sizeof ( typesArr [ 0 ] ) } ;"
# How a slider's number reaches the file: as it is, or times a number, where the screen shows another unit than the file holds.
_SLID = re.compile(r"static_cast < int > \( (?:\$ -> getValue \( \)|std :: round \( \$ -> getValue \( \) \)(?: \* \( (\d+(?: \* \d+)*) \))?) \)")


@dataclass(frozen=True)
class Shown:
    """A key as a menu shows it: its name on screen, the entries that lead there, its choices (None for any but a list
    written out in the source), how many of the file's units make one on the screen (None where they are the same), and the
    file and line of its row."""

    label: str
    menu_path: tuple[str, ...]
    values: tuple[tuple[str, str], ...] | None
    scale: int | None
    where: str


@dataclass(frozen=True)
class _Token:
    kind: str  # text, name, number or mark
    text: str
    line: int


@dataclass(eq=False)
class _Control:
    """A control of a menu. `made_in` is the method it was made in, and `block` the brace; `entries` a list's choices, each a value, or None for one that
    isn't written out, its name and its line, in order; `unsure` is why they may not be all there is, with the line, and
    `strange` the same for what no loop explains."""

    kind: str
    name: str
    file: str
    line: int
    made_in: str
    block: int
    title: str | None
    rows: list[_Row] = field(default_factory=list)
    entries: list[tuple[str | None, str | None, int]] = field(default_factory=list)
    unsure: str | None = None
    strange: str | None = None
    starts_from: set[str] = field(default_factory=set)  # the keys a switch starts from, each as it is


@dataclass(eq=False)
class _Function:
    """A method of a menu's class, and where the entries in it lead: (the entry's name, or None for a menu it opens itself,
    the class, the method)."""

    file: str
    cls: str
    name: str
    tokens: list[_Token]
    leads: list[tuple[str | None, str, str]] = field(default_factory=list)
    settings: list[tuple[str, int]] = field(default_factory=list)  # each GuiSettings made in it: its variable, and the brace it is made in


_Row = tuple[str | None, str, _Function, int]  # a row's name, what it is added to, the method that adds it, and the line


@dataclass(frozen=True)
class _Tie:
    control: _Control
    shape: str
    setter: str
    line: int


def read(tree: Tree, condition: Callable[[str, int, str], bool], keys: dict[str, Key]) -> dict[str, Shown]:
    """Each key a menu sets, by its name. `condition(expression, line, file)` is whether an Android build takes a #if, and `keys`
    the app's own keys by name, which each one a menu sets must be among."""
    _sweep(tree)
    reader = _Reader(tree, condition)
    for file in MENUS:
        reader.file(file)
    return reader.shown(keys)


def _sweep(tree: Tree) -> None:
    """Every source file that sets a key is a menu parsed here, or one named in NO_MENU, which shows none of the controls."""
    declared = {name for line in tree.read(SETTINGS_HEADER).splitlines() for name in _METHOD.findall(strip_comment(line))} - _NO_KEYS
    if not _SETTERS <= declared <= _KEYED:
        found = f"has {', '.join(sorted(declared - _KEYED))}, which may set a key" if declared - _KEYED else f"no longer has {', '.join(sorted(_SETTERS - declared))}"
        raise ScanError(f"{SETTINGS_HEADER}: {found}: find how ES-DE sets a key now")
    setting: dict[str, str] = {}
    for prefix in SOURCES:
        for path, line in tree.lines_holding(sorted(_SETTERS), _C_FILES, prefix):
            if _SETTER.search(strip_comment(line)):
                setting.setdefault(path, line.strip())
    strange = [f"{path} (`{line}`)" for path, line in sorted(setting.items()) if path not in MENUS and path not in NO_MENU]
    if strange:
        raise ScanError(f"sets a key, and is neither a menu this scanner parses nor listed as none: {', '.join(strange)}")
    for path in MENUS:  # a menu's header only declares: code there could change a control unseen
        header = path.removesuffix(".cpp") + ".h"
        for number, line in enumerate(without_comments(tree.read(header).splitlines(), header), 1):
            if "->" in strip_comment(line):
                raise ScanError(f"{header}:{number}: has code, which this reader doesn't read: find what it does to the menu")
    for path in sorted(setting.keys() & NO_MENU.keys()):
        lines = tree.read(path).splitlines()
        for number, line in enumerate(without_comments(lines, path), 1):
            if (found := _CONTROL.search(strip_comment(line))) and not line.lstrip().startswith("#"):
                raise ScanError(f"{path}:{number}: has {found[1]}, and is listed as no menu: parse it, or fix why it is listed")


# --- words ---------------------------------------------------------------------------------------------


def _tokens(lines: list[tuple[int, str]], file: str) -> list[_Token]:
    got: list[_Token] = []
    for number, line in lines:
        if line.lstrip().startswith("#"):
            define = re.match(r"\s*#\s*define\s+\w+(\()?", line)
            if define and (define[1] or line.rstrip().endswith("\\") or _SETTER.search(line) or _CONTROL.search(line)):
                raise ScanError(f"{file}:{number}: a macro that may hold a menu's code, which this reader doesn't follow")
            if re.match(r"\s*#\s*include\b", line):
                got.append(_Token("include", "#include", number))
            continue
        text, at = line.rstrip(), 0
        while at < len(text):
            found = _TOKEN.match(text, at)
            at = found.end()  # a mark is any character, so there is always a match
            quoted, character, name, digits, mark = found.groups()
            if quoted is not None:
                if got and got[-1].kind == "name" and got[-1].text.endswith("R") and found.start() == found.start(1) - 1:
                    raise ScanError(f"{file}:{number}: a raw text, which this reader doesn't follow")
                if got and got[-1].kind == "text":  # two texts side by side are one
                    got[-1] = _Token("text", got[-1].text + quoted, got[-1].line)
                else:
                    got.append(_Token("text", quoted, number))
            elif name:
                got.append(_Token("name", name, number))
            elif digits or character:
                got.append(_Token("number", digits or character, number))
            else:
                got.append(_Token("mark", mark, number))
    return got


def _pairs(tokens: list[_Token], file: str) -> dict[int, int]:
    """Each opening bracket's index, with its closing one's."""
    pairs: dict[int, int] = {}
    stack: list[int] = []
    for index, token in enumerate(tokens):
        if token.kind != "mark":
            continue
        if token.text in _OPEN:
            stack.append(index)
        elif token.text in _CLOSE:
            if not stack or tokens[stack[-1]].text != _CLOSE[token.text]:
                raise ScanError(f"{file}:{token.line}: a {token.text} that closes nothing")
            pairs[stack.pop()] = index
    if stack:
        raise ScanError(f"{file}:{tokens[stack[-1]].line}: a {tokens[stack[-1]].text} that is never closed")
    return pairs


def _plain(tokens: list[_Token]) -> str:
    return " ".join(f'"{token.text}"' if token.kind == "text" else token.text for token in tokens)


def _text(tokens: list[_Token], file: str) -> str | None:
    """A text written out in the source, as it is or to be translated, `_("…")` and `_p("…", "…")`; None for anything else."""
    words = list(tokens)
    while len(words) > 2 and words[0].text == "(" and words[-1].text == ")" and words[0].kind == "mark":
        words = words[1:-1]
    if len(words) == 4 and words[0].text == "_" and words[1].text == "(":
        words = words[2:3]
    elif len(words) == 6 and words[0].text == "_p" and words[1].text == "(" and words[2].kind == "text" and words[3].text == ",":
        words = words[4:5]
    if len(words) != 1 or words[0].kind != "text":
        return None

    def character(found: re.Match[str]) -> str:
        if found[1] not in _ESCAPES:
            raise ScanError(f"{file}:{words[0].line}: can't read {found[0]} in a text")
        return _ESCAPES[found[1]]

    return re.sub(r"\\(.)", character, words[0].text)


# --- a file's functions --------------------------------------------------------------------------------


class _Reader:
    def __init__(self, tree: Tree, condition: Callable[[str, int, str], bool]) -> None:
        self.tree, self.condition = tree, condition
        self.functions: dict[tuple[str, str], _Function] = {}
        self.ties: dict[str, list[_Tie]] = {}
        self.rows: list[_Row] = []
        self.loose: dict[str, str] = {}  # a key set from something that is no control, or to a fixed value, and where

    def compiled(self, file: str) -> list[_Token]:
        lines = without_comments(self.tree.read(file).splitlines(), file)
        taken = compiled_lines(lines, 0, len(lines) - 1, lambda expression, number: self.condition(expression, number, file), file)
        return _tokens([(number, strip_comment(line)) for number, line in taken], file)

    def file(self, file: str) -> None:
        tokens = self.compiled(file)
        pairs = _pairs(tokens, file)
        members: dict[str, _Control] = {}
        outside = list(tokens)
        found: list[_Function] = []
        for cls, name, start, end in self._methods(tokens, pairs, file):
            function = _Function(file, cls, name, tokens[start + 1 : end])
            if (cls, name) in self.functions:
                raise ScanError(f"{file}:{tokens[start].line}: {cls}::{name} is there twice")
            self.functions[cls, name] = function
            found.append(function)
            outside[start + 1 : end] = [None] * (end - start - 1)
            if included := next((token for token in function.tokens if token.kind == "include"), None):
                raise ScanError(f"{file}:{included.line}: a file included in the middle of {cls}::{name}, which this reader doesn't read")
        for token in outside:
            if token is not None and (_sets(token) or token.text == "->"):
                raise ScanError(f"{file}:{token.line}: {token.text} outside the methods of its class, where this reader doesn't look")
        own = {function.name for function in found}
        for function in sorted(found, key=lambda one: one.name != one.cls):  # a constructor first: it makes the controls the others use
            _Body(self, function, members, own).read()

    def _methods(self, tokens: list[_Token], pairs: dict[int, int], file: str) -> Iterator[tuple[str, str, int, int]]:
        """(class, method, its opening brace, its closing one) of each method the file defines."""
        at = 0
        while at < len(tokens):
            if tokens[at].text == "::" and at and at + 2 < len(tokens):
                name = at + 2 if tokens[at + 1].text == "~" else at + 1
                if tokens[name].kind == "name" and name + 1 < len(tokens) and tokens[name + 1].text == "(":
                    after = pairs[name + 1] + 1
                    while after < len(tokens) and tokens[after].text in ("const", "override", "noexcept"):
                        after += 1
                    if after < len(tokens) and tokens[after].text == ":":  # what a constructor starts its members as
                        after += 1
                        while after < len(tokens) and not (tokens[after].text == "{" and tokens[after - 1].text in ("}", ")")):
                            after = pairs[after] + 1 if tokens[after].text in _OPEN and tokens[after].kind == "mark" else after + 1
                    if after < len(tokens) and tokens[after].text == "{":
                        yield tokens[at - 1].text, ("~" if name == at + 2 else "") + tokens[name].text, after, pairs[after]
                        at = pairs[after] + 1
                        continue
            at = pairs[at] + 1 if at in pairs else at + 1

    # --- what the files say, together ---------------------------------------------------------------------

    def paths(self) -> dict[tuple[str, str], list[tuple[str, ...]]]:
        """Every way to each method from the main menu, as the entries you open. A menu a method opens by itself adds none."""
        ways: dict[tuple[str, str], list[tuple[str, ...]]] = {method: [] for method in self.functions}

        def follow(method: tuple[str, str], path: tuple[str, ...], through: tuple[tuple[str, str], ...]) -> None:
            if path not in ways[method]:
                ways[method].append(path)
                for label, cls, name in self.functions[method].leads:
                    if (cls, name) in ways and (cls, name) not in through:
                        follow((cls, name), path if label is None else (*path, label), (*through, (cls, name)))

        start = (MAIN_MENU, MAIN_MENU)
        if start not in ways:
            raise ScanError(f"{MENUS[0]}: no {MAIN_MENU}::{MAIN_MENU}, which lists the main menu")
        follow(start, (), (start,))
        return ways

    def shown(self, keys: dict[str, Key]) -> dict[str, Shown]:
        paths = self.paths()
        got: dict[str, Shown] = {}
        for name, ties in sorted(self.ties.items()):
            first = ties[0]
            at = f"{first.control.file}:{first.line}"
            controls = {tie.control for tie in ties}
            if len(controls) > 1:
                raise ScanError(f"{at}: {name} is set from two controls, {' and '.join(sorted(f'{one.name} (line {one.line})' for one in controls))}")
            if name not in keys:
                raise ScanError(f"{at}: a menu sets {name}, which Settings.cpp doesn't have in an Android build")
            if keys[name].type != _TYPES[first.setter]:
                raise ScanError(f"{at}: set{first.setter} sets {name}, which is a {keys[name].type}")
            label, path, line = self._row(name, first.control, paths)
            values, scale = self._values(name, ties, keys[name]), self._scale(name, ties)
            if values is not None and name in self.loose and name not in PUT_BACK:
                raise ScanError(f"{self.loose[name]}: {name} is set to something else than the choice here too: find when, and teach the reader")
            got[name] = Shown(label, path, values, scale, f"{first.control.file}:{line}")
        for name, where in sorted(self.loose.items()):
            if name not in self.ties and name not in ALONG:
                raise ScanError(f"{where}: {name} is set here, and this reader can't tie it to a control")
        self._rows_without(self.ties.values())
        return got

    def _rows_without(self, tied: Iterable[list[_Tie]]) -> None:
        """Each row whose name is written out shows a key, or is a stand-in for one that does, switched off, by the same name."""
        known = {(row[0], row[2].cls) for ties in tied for tie in ties for row in tie.control.rows}
        for label, _receiver, function, line in self.rows:
            if label is not None and (label, function.cls) not in known and label not in NO_KEY:
                raise ScanError(f"{function.file}:{line}: the row {label!r} sets no key this reader sees")

    def _row(self, name: str, control: _Control, paths: dict[tuple[str, str], list[tuple[str, ...]]]) -> tuple[str, tuple[str, ...], int]:
        at = f"{control.file}:{control.line}"
        if not control.rows:
            raise ScanError(f"{at}: {control.name}, which {name} is set from, has no row in a menu")
        label, receiver, function, line = control.rows[0]
        at = f"{control.file}:{line}"
        if label is None or any(row[0] != label for row in control.rows):
            raise ScanError(f"{at}: can't read the one name {name} has on screen")
        # the one menu the method makes, or its class's own where it makes none
        made = [menu for menu, block in function.settings if block == -1]
        own = receiver in ("", "mMenu") and not made
        if any(row[1] != receiver for row in control.rows) or not (own or [menu for menu, _block in function.settings if menu == receiver] == made == [receiver]):
            raise ScanError(f"{at}: {name}'s row may be in another menu than {function.cls}::{function.name}'s one, which this reader doesn't follow")
        ways = [path for path in paths[function.cls, function.name] if path]
        if len(ways) != 1:
            found = f"{len(ways)} entries" if ways else "no entry"
            raise ScanError(f"{at}: {found} of a menu lead{'' if ways else 's'} to {function.cls}::{function.name}, where {name} is")
        return label, ways[0], line

    def _values(self, name: str, ties: list[_Tie], key: Key) -> tuple[tuple[str, str], ...] | None:
        control, shape = ties[0].control, ties[0].shape
        at = f"{control.file}:{ties[0].line}"
        if any(tie.shape != shape for tie in ties):
            raise ScanError(f"{at}: {name} is set from {control.name} in two ways")
        if control.kind == _SWITCH:
            if shape not in ("$ -> getState ( )", "") or control.starts_from != {name}:
                raise ScanError(f"{at}: the switch {control.name} doesn't start from {name} and save it as it is")
            return None
        if control.kind != _LIST:
            return None
        choices, why = self._choices(control, shape)
        if name in AS_IT_RUNS:
            if choices is not None:
                raise ScanError(f"{at}: every choice of {name} can be read now: take it out of the lists ES-DE makes as it runs")
            return None
        if choices is None:
            raise ScanError(why)
        values = [value for value, _label in choices]
        if len(set(values)) != len(values):
            raise ScanError(f"{at}: a choice of {name} is there twice")
        if key.type == "int" and not all(re.fullmatch("-?[0-9]+", value) for value in values):
            raise ScanError(f"{at}: {name} is a whole number, and a choice of it isn't: {', '.join(values)}")
        if key.default not in values:
            raise ScanError(f"{at}: {name} starts as {key.default!r}, which isn't among its choices: {', '.join(values)}")
        return tuple(choices)

    def _scale(self, name: str, ties: list[_Tie]) -> int | None:
        control, shape = ties[0].control, ties[0].shape
        if control.kind != _SLIDER:
            return None
        found = _SLID.fullmatch(shape)
        if found is None:
            raise ScanError(f"{control.file}:{ties[0].line}: {name}'s number reaches the file as `{shape}`, which this reader doesn't follow")
        scale = math.prod(int(part) for part in found[1].split(" * ")) if found[1] else 1
        return scale if scale != 1 else None

    def _choices(self, control: _Control, shape: str) -> tuple[list[tuple[str, str]] | None, str]:
        """A list's choices, each with its name, or None and why they can't be read."""
        if control.strange is not None:
            return None, control.strange
        if shape == _SORT:
            return self._sorts(control), ""
        if shape not in (*_VALUE, _PLACE):
            return None, f"{control.file}:{control.line}: {control.name}'s choice reaches the file as `{shape}`, which this reader doesn't follow"
        if not control.entries:
            return None, f"{control.file}:{control.line}: {control.name} has no choices this reader sees"
        if control.unsure is not None:
            return None, control.unsure
        choices = []
        for place, (value, label, line) in enumerate(control.entries):
            if shape == _PLACE:
                value = str(place)
            if value is None or label is None:
                return None, f"{control.file}:{line}: can't read this choice of {control.name}"
            choices.append((value, label))
        return choices, ""

    def _sorts(self, control: _Control) -> list[tuple[str, str]]:
        """The sort orders a list offers: FileSorts.cpp's, less the last two."""
        function = control.rows[0][2]
        body = _plain(function.tokens)
        for wanted in (_SORTS_COUNTED, _SORTS_LISTED.replace("$", control.name)):
            if wanted not in body:
                raise ScanError(f"{control.file}:{control.line}: {function.cls}::{function.name} no longer lists the sort orders as this reader knows: `{wanted}`")
        if len(control.entries) != 2 or sum(token.text == "numSortTypes" for token in function.tokens) != 3:  # the count, the loop that looks for yours, and this one
            raise ScanError(f"{control.file}:{control.line}: {function.cls}::{function.name} does more with the sort orders than this reader knows")
        tokens = self.compiled(SORTS)
        pairs = _pairs(tokens, SORTS)
        start = next((index for index in range(len(tokens)) if tokens[index].text == "typesArr" and [t.text for t in tokens[index + 1 : index + 4]] == ["[", "]", "{"]), None)
        if start is None or _ALL_SORTS not in _plain(tokens):
            raise ScanError(f"{SORTS}: no typesArr, the sort orders, or SortTypes isn't all of it")
        names = []
        for part in _split(tokens[start + 4 : pairs[start + 3]]):
            if [token.text for token in part[:5]] != ["FileData", "::", "SortType", "(", "&"] or len(part) != 9 or part[7].kind != "text":
                raise ScanError(f"{SORTS}:{part[0].line}: can't read this sort order")
            names.append(_text(part[7:8], SORTS) or "")
        if len(names) < 3 or not all(name.startswith("system, ") for name in names[-2:]):
            raise ScanError(f"{SORTS}: the last two sort orders aren't the system's, which the menu leaves out")
        return [(name, name.upper()) for name in names[:-2]]


def _sets(token: _Token) -> bool:
    return token.kind == "name" and token.text in _SETTERS


def _split(tokens: list[_Token]) -> list[list[_Token]]:
    """What is between the commas that stand outside every bracket."""
    parts: list[list[_Token]] = [[]]
    deep = 0
    for token in tokens:
        if token.kind == "mark":
            deep += (token.text in _OPEN) - (token.text in _CLOSE)
            if token.text == "," and deep == 0:
                parts.append([])
                continue
        parts[-1].append(token)
    return [part for part in parts if part]


# --- one function --------------------------------------------------------------------------------------


class _Body:
    """One method's code, read in order: the controls it makes, their choices and rows, what saves them, and where its entries
    lead. `members` are the class's own controls, shared by its methods."""

    def __init__(self, reader: _Reader, function: _Function, members: dict[str, _Control], own: set[str]) -> None:
        self.reader, self.function, self.members, self.own = reader, function, members, own
        self.tokens, self.file = function.tokens, function.file
        self.pairs = _pairs(self.tokens, self.file)
        self.at = 0  # the word being read
        self.controls: list[_Control] = []
        self.labels: list[list] = []  # each row: its variable, the brace it is declared in, and its name so far, in a list of one
        self.edits: dict[str, tuple[str, str, int]] = {}  # a function that saves what is typed: its key, the setter and the line
        self.tied: set[int] = set()  # the calls that set a key, already accounted for
        self.blocks: list[int] = []  # the brace each token stands in, -1 for the method's own
        self.brackets: list[int] = []  # and the bracket of any kind, or -1
        blocks, brackets = [-1], [-1]
        for index, token in enumerate(self.tokens):
            mark = token.text if token.kind == "mark" else ""
            if mark in _CLOSE:
                brackets.pop()
            if mark == "}":
                blocks.pop()
            self.blocks.append(blocks[-1])
            self.brackets.append(brackets[-1])
            if mark in _OPEN:
                brackets.append(index)
            if mark == "{":
                blocks.append(index)

    def control(self, name: str) -> _Control | None:
        """The control a name stands for at the word being read: the last one made under it whose brace is still open."""
        return next((one for one in reversed(self.controls) if one.name == name and self._open(one.block)), None) or self.members.get(name)

    def _row_named(self, name: str) -> list | None:
        return next((row for row in reversed(self.labels) if row[0] == name and self._open(row[1])), None)

    def _open(self, block: int) -> bool:
        inside = self.blocks[self.at]
        while inside != block and inside != -1:
            inside = self.blocks[inside]
        return inside == block

    def arguments(self, index: int) -> list[list[_Token]]:
        """The arguments of the call whose opening parenthesis is at an index."""
        return _split(self.tokens[index + 1 : self.pairs[index]])

    def read(self) -> None:
        for index, token in enumerate(self.tokens):
            if token.kind != "name" or index + 1 >= len(self.tokens):
                continue
            self.at = index
            self._use(index)
            following = self.tokens[index + 1].text
            if token.text == "make_shared" and following == "<":
                self._made(index)
            elif token.text == "new" and self.tokens[index + 1].kind == "name":
                self._new(index)
            elif following == "(":
                handler = {
                    "add": self._add, "addWithLabel": self._label, "addEditableTextComponent": self._label, "addSaveFunc": self._save, "setState": self._state,
                    "addEntry": self._entry, "addElement": self._element, "makeAcceptInputHandler": self._opens, "clearEntries": self._cleared,
                    "setValue": self._reworded, "setText": self._reworded,
                }.get(token.text)
                if handler is not None:
                    handler(index)
                elif _sets(token):
                    self._set(index)
            elif _sets(token):
                raise ScanError(f"{self.file}:{token.line}: {token.text} handed on, which this reader doesn't follow")
            elif token.text == "elements" and [t.text for t in self.tokens[index + 1 : index + 3]] == [".", "clear"]:
                if (row := self._row_named(self.tokens[index - 2].text)) is not None:
                    row[2:] = []
            elif token.text == "ComponentListRow" and self.tokens[index + 1].kind == "name":
                self.labels.append([self.tokens[index + 1].text, self.blocks[index]])
            elif following == "=" and (row := self._row_named(token.text)) is not None:
                row[2:] = []

    def _receiver(self, index: int) -> str:
        """What a call is made on: the name before its `->` or `.`, or nothing for the menu's own."""
        if index and self.tokens[index - 1].text in ("->", "."):
            return self.tokens[index - 2].text if index >= 2 and self.tokens[index - 2].kind == "name" else "?"
        return ""

    def _use(self, index: int) -> None:
        """A list named any other way than this reader follows may get a choice there: handed to a function, or asked for something
        this reader doesn't know."""
        control = self.control(self.tokens[index].text)
        owner = self.tokens[index - 2].text if index >= 2 and self.tokens[index - 1].text in ("->", ".", "::") else "this"
        if control is None or control.kind != _LIST or owner != "this":
            return
        after = [token.text for token in self.tokens[index + 1 : index + 7]]
        if after[:4] == [".", "get", "(", ")"]:
            after = after[4:]
        if after[0] == "->" and after[1] in _HARMLESS:
            return
        opening = self.brackets[index]
        captured = opening >= 0 and self.tokens[opening].text == "[" and self.tokens[index - 1].text in ("[", ",", "&") and after[0] in (",", "]")
        if captured or (opening >= 1 and self.tokens[opening - 1].text == "addWithLabel"):
            return
        control.strange = control.strange or f"{self.file}:{self.tokens[index].line}: `{control.name}` used in a way this reader doesn't follow, which may add a choice"

    def _made(self, index: int) -> None:
        """`auto x = std::make_shared<OptionListComponent<…>>(…)`, or a member's, or one a declared pointer starts as."""
        kind = self.tokens[index + 2].text
        if kind not in _KINDS:
            return
        opening = next(at for at in range(index, len(self.tokens)) if self.tokens[at].text == "(")
        before = index - 3 if self.tokens[index - 1].text == "::" else index - 1
        if before < 1 or self.tokens[before].text not in ("=", "{") or self.tokens[before - 1].kind != "name":
            if kind == _TEXT:
                return  # a row's own text, or an argument
            raise ScanError(f"{self.file}:{self.tokens[index].line}: a {kind} with no name this reader sees")
        name = self.tokens[before - 1].text
        arguments = self.arguments(opening)
        title = _text(arguments[0], self.file) if arguments and kind == _TEXT else None
        control = _Control(kind, name, self.file, self.tokens[index].line, self.function.name, self.blocks[index], title)
        declared = self.tokens[before].text == "{" or (before >= 2 and self.tokens[before - 2].kind == "name")
        if kind == _LIST and [[token.text for token in one] for one in arguments[1:]] not in ([], [["false"]]):
            control.strange = f"{self.file}:{control.line}: {name} is made as more than a list to choose one from, which this reader doesn't follow"
        if declared:
            self.controls.append(control)
        else:
            self.members[name] = control

    def _new(self, index: int) -> None:
        made = self.tokens[index + 1].text
        if made == "GuiSettings":
            before = self.tokens[index - 1].text
            if index >= 2 and before in ("=", "{", "("):
                self.function.settings.append((self.tokens[index - 2].text, self.blocks[index]))
        elif made.startswith("Gui") and not self._inside_an_entry(index):
            self.function.leads.append((None, made, made))

    def _inside_an_entry(self, index: int) -> bool:
        """Whether a token is in what an entry or a row of the menu does when it is opened."""
        return any(
            opening < index < closing and opening and self.tokens[opening - 1].text in ("addEntry", "makeAcceptInputHandler")
            for opening, closing in self.pairs.items()
        )

    def _add(self, index: int) -> None:
        name = self._receiver(index)
        control = self.control(name)
        line = self.tokens[index].line
        if control is None or control.kind != _LIST:
            raise ScanError(f"{self.file}:{line}: a choice added to `{name}`, which this reader knows as no list")
        arguments = self.arguments(index + 1)
        if len(arguments) < 3:
            raise ScanError(f"{self.file}:{line}: can't read this choice of {name}")
        label, value = _text(arguments[0], self.file), _text(arguments[1], self.file)
        chosen = {token.text for token in arguments[2] if token.kind == "text"}  # it's the chosen one where the file has its value
        if value is not None and chosen and value not in chosen:
            raise ScanError(f"{self.file}:{line}: a choice of {name} whose value isn't the one it is chosen by")
        control.entries.append((value, label, line))
        if self.tokens[index - 3].text not in (";", "{", "}") or (self.function.name, self.blocks[index]) != (control.made_in, control.block):
            control.unsure = control.unsure or f"{self.file}:{line}: a choice of {name} that is there only sometimes"

    def _cleared(self, index: int) -> None:
        control = self.control(self._receiver(index))
        if control is not None:
            control.strange = control.strange or f"{self.file}:{self.tokens[index].line}: the choices of {control.name} are taken out and put together again"

    def _reworded(self, index: int) -> None:
        control = self.control(self._receiver(index))
        if control is not None and control.kind == _TEXT and control.title:
            raise ScanError(f"{self.file}:{self.tokens[index].line}: {control.title!r}, a row's name, is changed here, which this reader doesn't follow")

    def _label(self, index: int) -> None:
        arguments = self.arguments(index + 1)
        control = self.control(arguments[1][0].text) if len(arguments) > 1 and len(arguments[1]) == 1 else None
        if control is None:
            raise ScanError(f"{self.file}:{self.tokens[index].line}: a row for a control this reader doesn't know")
        control.rows.append((_text(arguments[0], self.file), self._receiver(index), self.function, self.tokens[index].line))
        self.reader.rows.append(control.rows[-1])

    def _state(self, index: int) -> None:
        control = self.control(self._receiver(index))
        given = self.tokens[index + 2 : self.pairs[index + 1]]
        if control is not None and (key := _stored(given)) is not None:
            control.starts_from.add(key)
        elif control is not None and any(token.text in ("getBool", "getString", "getInt", "getFloat") for token in given):
            control.starts_from.add(_plain(given))  # something worked out from a key: no key's name

    # --- what saves a key ----------------------------------------------------------------------------------

    def _getter(self, tokens: list[_Token]) -> dict[str, _Control]:
        """The controls an expression asks for their value, by name."""
        got = {}
        for at, token in enumerate(tokens):
            if token.kind == "name" and token.text in _GETTERS and at >= 2 and tokens[at - 1].text in ("->", "."):
                back = at - 2
                if tokens[back].text == ")" and back >= 3 and tokens[back - 2].text == "get":  # x.get()->
                    back -= 4
                if (control := self.control(tokens[back].text)) is not None:
                    got[tokens[back].text] = control
        return got

    def _save(self, index: int) -> None:
        """A function run when the menu is left: each key it sets from a control is that control's. One that sets a key only to
        fixed values, as a switch's may, is tied by the key it compares the one control with."""
        body = self.tokens[index + 2 : self.pairs[index + 1]]
        offset = index + 2
        local: dict[str, tuple[_Control, str]] = {}
        sets: list[tuple[str, str, int]] = []
        whole: set[int] = set()  # where a local is all a key is set to
        tied = False
        for at, token in enumerate(body):
            where = offset + at
            if token.kind == "name" and token.text in local and where not in whole and not self._only_looks(where):
                control, shape = local[token.text]
                local[token.text] = (control, f"{shape}, perhaps changed after")
            elif token.text in ("{", "=") and at and body[at - 1].kind == "name":
                end = self.pairs[where] - offset if token.text == "{" else next((i for i in range(at, len(body)) if body[i].text == ";"), len(body))
                given = body[at + 1 : end]
                if (asked := self._getter(given)) and len(asked) == 1 and not any(one.text in ("{", ";") for one in given):
                    ((name, control),) = asked.items()
                    local[body[at - 1].text] = (control, _shape(given, name))
            if not _sets(token) or body[at + 1].text != "(":  # one handed on is a problem where `read` comes to it
                continue
            key, value = self._call(where)
            self.tied.add(where)
            sets.append((key, token.text[3:], token.line))
            asked = self._getter(value)
            named = [local[one.text] for one in value if one.text in local]
            if len(asked) + len(named) > 1:
                raise ScanError(f"{self.file}:{token.line}: {key} is set from two controls at once")
            if asked:
                ((name, control),) = asked.items()
                found = (control, _shape(value, name))
            elif named:
                found = (named[0][0], named[0][1] if len(value) == 1 else _plain(value))
                if len(value) == 1:
                    whole.add(self.pairs[where + 1] - 1)
            else:
                self.reader.loose.setdefault(key, f"{self.file}:{token.line}")
                continue
            tied = True
            self.reader.ties.setdefault(key, []).append(_Tie(found[0], found[1], token.text[3:], token.line))
        if sets and not tied:
            controls = self._getter(body)
            compared = {key for at in range(len(body)) if (key := _stored(body[at : at + 10])) is not None} & {key for key, _setter, _line in sets}
            if len(controls) == 1 and len(compared) == 1:
                (control,), (key,) = controls.values(), compared
                setter, line = next((setter, line) for name, setter, line in sets if name == key)
                self.reader.ties.setdefault(key, []).append(_Tie(control, "", setter, line))

    def _only_looks(self, index: int) -> bool:
        """Whether a local is compared, logged or captured here, which leaves it as it is."""
        before, after = self.tokens[index - 1].text, self.tokens[index + 1].text
        captured = self.brackets[index] >= 0 and self.tokens[self.brackets[index]].text == "[" and before in ("[", ",") and after in (",", "]")
        return captured or before in ("==", "!=", "<<") or after in ("==", "!=")

    def _call(self, index: int) -> tuple[str, list[_Token]]:
        """The key a call sets, and what to."""
        arguments = self.arguments(index + 1)
        key = _text(arguments[0], self.file) if arguments else None
        if key is None or len(arguments) != 2:
            raise ScanError(f"{self.file}:{self.tokens[index].line}: can't read which key this sets")
        return key, arguments[1]

    def _set(self, index: int) -> None:
        """A key set anywhere but in a save function: to what was typed, where the function that does it has a name and one
        parameter, which is all it sets the key to."""
        if index in self.tied:
            return
        key, value = self._call(index)
        line = self.tokens[index].line
        opening = self.blocks[index]
        if opening > 0:
            head = self._lambda(opening)
            if head is not None and len(value) == 1 and value[0].text == head[1]:
                if head[0] in self.edits:
                    raise ScanError(f"{self.file}:{line}: {head[0]} sets {self.edits[head[0]][0]} and {key} to what is typed, and a row's name is for one")
                self.edits[head[0]] = (key, self.tokens[index].text[3:], line)
        self.reader.loose.setdefault(key, f"{self.file}:{line}")

    def _lambda(self, opening: int) -> tuple[str, str] | None:
        """The name and the one parameter of `auto name = [..](const std::string& parameter) {`, by its brace."""
        if self.tokens[opening - 1].text != ")":
            return None
        start = next((at for at, closing in self.pairs.items() if closing == opening - 1), 0)
        capture = next((at for at, closing in self.pairs.items() if closing == start - 1), 0)
        if capture < 2 or self.tokens[capture].text != "[" or self.tokens[capture - 1].text != "=" or _plain(self.tokens[start + 1 : opening - 2]) != "const std :: string &":
            return None
        return self.tokens[capture - 2].text, self.tokens[opening - 2].text

    # --- where the entries lead ------------------------------------------------------------------------------

    def _leads(self, tokens: list[_Token], label: str | None) -> None:
        for at, token in enumerate(tokens):
            if token.text == "new" and at + 1 < len(tokens) and tokens[at + 1].text.startswith("Gui"):
                self.function.leads.append((label, tokens[at + 1].text, tokens[at + 1].text))
            elif token.kind == "name" and token.text in self.own and (at == 0 or tokens[at - 1].text not in ("->", ".") or tokens[at - 2].text == "this"):
                if at + 1 < len(tokens) and tokens[at + 1].text in ("(", ","):
                    self.function.leads.append((label, self.function.cls, token.text))

    def _entry(self, index: int) -> None:
        arguments = self.arguments(index + 1)
        if arguments and (label := _text(arguments[0], self.file)) is not None:
            self._leads([token for part in arguments[1:] for token in part], label)

    def _element(self, index: int) -> None:
        """A row's first text is its name."""
        row, arguments = self._row_named(self._receiver(index)), self.arguments(index + 1)
        if row is None or len(row) > 2 or not arguments:
            return
        first = arguments[0]
        if len(first) == 1:
            control = self.control(first[0].text)
            row.append(control.title if control is not None else None)
        elif (made := next((at for at, token in enumerate(first) if token.text == _TEXT), None)) is not None:
            inner = _split(first[made + 3 : -1])
            row.append(_text(inner[0], self.file) if inner else None)

    def _opens(self, index: int) -> None:
        """What a row does when it is opened: another menu, or a text typed and saved."""
        row = self._receiver(index)
        known = self._row_named(row)
        label = known[2] if known is not None and len(known) > 2 else None
        given = self.tokens[index + 2 : self.pairs[index + 1]]
        if label is not None:
            self._leads(given, label)
        for name, (key, setter, line) in self.edits.items():
            if any(token.text == name for token in given):
                control = _Control(_TEXT, row, self.file, self.tokens[index].line, self.function.name, self.blocks[index], label)
                added = [at for at, token in enumerate(self.tokens) if token.text == "addRow" and self.tokens[at + 2].text == row and at > index]
                if added:
                    control.rows.append((label, self._receiver(added[0]), self.function, line))
                self.reader.ties.setdefault(key, []).append(_Tie(control, "", setter, line))


def _stored(tokens: list[_Token]) -> str | None:
    """The key whose stored value an expression is, and nothing more: `Settings::getInstance()->getBool("…")`."""
    words = [token.text for token in tokens]
    if len(words) == 10 and words[:6] == ["Settings", "::", "getInstance", "(", ")", "->"] and words[6] in ("getBool", "getInt", "getFloat", "getString") and tokens[8].kind == "text":
        return words[8]
    return None


def _shape(tokens: list[_Token], name: str) -> str:
    return " ".join("$" if token.text == name and token.kind == "name" else token.text for token in tokens)
