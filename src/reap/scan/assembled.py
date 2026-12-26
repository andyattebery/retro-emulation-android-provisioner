"""The readers of a core that puts its list of options together as it runs, where reap.scan.coreoptions reads one that's
written out (docs/topics/scanning.md#a-core-that-puts-its-list-together). FinalBurn Neo and MAME 2003-Plus keep a struct for each
option (Structs), and NeoCD fills one struct again for each (Calls).

Each reads the function that does it, statement by statement, over the parts that read a list: the lines the build compiles, C's
texts, names replaced by their text. An option put in under a condition of the game's is an option like any other. A statement that
names the list, or an option's struct, and is none of the forms the reader knows is a ScanError, unless the core's Options lists
it: so is such a line anywhere else in the file."""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from reap.errors import ScanError
from reap.scan.apps.cpp import code_only, enum
from reap.scan.apps.native import Pin, _plain, held
from reap.scan.coreoptions import (
    _C_FILES, _DIRECTIVE, _FIX, _LAYOUTS, Calls, Found, Options, OptionsReading, Structs, Texts, _array, _braced, _Build, _Field, _keys, _row, _sweep, _Token, _tokens,
    _unescaped,
)
from reap.scan.tree import Tree

_TYPE = "retro_core_option_v2_definition"  # the newest type RetroArch takes, and the one these cores fill
_OUTER = "retro_core_options_v2"  # what holds a list of them, and is sent
_SEND = "RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2"
_REPEATS = re.compile(r"(?:for|while|do|switch)(?!\w)")
_NOT_READ = ("info", "desc_categorized", "info_categorized", "category_key")  # the fields of an option reap doesn't store


def read_assembled(tree: Tree, options: Options) -> OptionsReading:
    """The core's options, from the function that puts its list together."""
    how, calls, build = options.assembled, _sweep(tree, options), _Build(tree, options)
    if "CORE_OPTIONS_V2" not in calls:
        raise ScanError(f"{options.file}: sends no list of {_TYPE} now: find what it sends, and fix the core's Options")
    if sent := [number for number, line in enumerate(build.sources[-1].code.split("\n"), 1) if _SEND in line][1:]:
        raise ScanError(f"{options.file}:{sent[0]}: sends options a second time, and the reader reads one list: find which one RetroArch keeps")
    held(tree, "the core's list of options", how.known, _FIX)
    reader = _Structs(tree, options, build) if isinstance(how, Structs) else _Calls(tree, options, build)
    return reader.read()


# --- A function's statements --------------------------------------------------------------------------


@dataclass(frozen=True)
class _Statement:
    """A statement of a function, or what opens one of its blocks (`if ( x )`): `text` holds its marks a space apart. `blocks` are
    those it's in, the outermost first, each its number and what opens it."""

    tokens: tuple[_Token, ...]
    blocks: tuple[tuple[int, str], ...]

    @property
    def text(self) -> str:
        return " ".join(f'"{token.text}"' if token.kind == "text" else token.text for token in self.tokens)

    @property
    def lines(self) -> range:
        return range(self.tokens[0].line, self.tokens[-1].line + 1)

    @property
    def repeats(self) -> tuple[int, ...]:
        """The loops and switches it's in."""
        return tuple(number for number, opens in self.blocks if _REPEATS.match(opens))


class _Function:
    """A function of the options file, by its one definition the build compiles."""

    def __init__(self, build: _Build, name: str) -> None:
        source = build.sources[-1]
        heads = [
            head for head in re.finditer(rf"^\w[^\n;#=/(]*\b{re.escape(name)}\s*\([^;{{}}]*\)\s*\{{", source.code, re.MULTILINE)
            if build.compiles(len(build.sources) - 1, source.text.count("\n", 0, head.end()) + 1)
        ]
        if len(heads) != 1:
            raise ScanError(f"{source.file}: defines {len(heads)} functions {name}, not one: {_FIX}")
        self.name, self._build, self._offset = name, build, heads[0].end()
        self.lines = range(source.text.count("\n", 0, heads[0].start()) + 1, _closed(source.text, self._offset - 1, source.file) + 1)

    def statements(self) -> list[_Statement]:
        """Its statements in order, down to the one that sends the list, where it has one."""
        file = self._build.sources[-1].file
        found: list[_Statement] = []
        open_: list[_Token] = []  # the statement being read
        blocks: list[tuple[int, str]] = []
        opened = 0  # the blocks opened so far, for their numbers
        deep = 0  # the brackets open in it, and an initialiser's braces
        for token in self._build.after(len(self._build.sources) - 1, self._offset)[1]:
            at = f"{file}:{token.line}"
            if token.kind == "'":
                raise ScanError(f"{at}: a character in {self.name}, which this reader doesn't follow")
            if deep == 0 and token.kind in (";", "}", "{") and not (open_ and open_[-1].kind == "="):
                if open_:
                    found.append(_Statement(tuple(open_), tuple(blocks)))
                    if _SEND in found[-1].text:
                        return found
                if token.kind == "{":
                    opened += 1
                    blocks.append((opened, found[-1].text if open_ else ""))
                elif token.kind == "}":
                    if open_:
                        raise ScanError(f"{at}: a statement of {self.name} with no end")
                    if not blocks:
                        return found
                    blocks.pop()
                open_ = []
                continue
            open_.append(token)
            deep += 1 if token.kind in ("(", "[", "{") else -1 if token.kind in (")", "]", "}") else 0
        raise ScanError(f"{file}: {self.name} never ends")


def _closed(text: str, offset: int, file: str) -> int:
    """The line the brace at an offset is closed on, whatever the build compiles."""
    code, deep = code_only(text), 0
    for brace in re.compile(r"[{}]").finditer(code, offset):
        deep += 1 if brace[0] == "{" else -1
        if deep == 0:
            return code.count("\n", 0, brace.start()) + 1
    raise ScanError(f"{file}:{code.count(chr(10), 0, offset) + 1}: a brace that is never closed")


# --- What both readers do -----------------------------------------------------------------------------


class _Reader:
    """A core's options file, the function that puts the list together, and the lines of it the Options accounts for."""

    def __init__(self, tree: Tree, options: Options, build: _Build) -> None:
        self.tree, self.options, self.build = tree, options, build
        self.file, self.source = options.file, build.sources[-1]
        self.found = Found(tree, options)
        self.function = _Function(build, options.assembled.function)
        self.statements = self.function.statements()
        self.known = self._lines(options.assembled.known)
        self.families = self._lines(pin for family in options.families.values() for pin in family.rests_on)
        self._others(options.assembled.lists)

    def _lines(self, pins: Iterable[Pin]) -> set[int]:
        """The lines of the options file its pins match."""
        text = _plain(self.tree.read(self.file))
        lines: set[int] = set()
        for file, pattern in pins:
            for match in re.finditer(pattern, text, re.MULTILINE) if file == self.file else ():
                start = match.end() - len(match[0].lstrip())
                lines.update(range(text.count("\n", 0, start) + 1, text.count("\n", 0, match.end()) + 2))
        return lines

    def apart(self) -> tuple[list[_Statement], list[_Statement]]:
        """The function's statements that make a family's keys, whole loops at a time, and the rest, less those the Options
        lists as known."""
        loops = {statement.repeats[0] for statement in self.statements if statement.repeats and self.families & set(statement.lines)}
        made = [statement for statement in self.statements if loops & set(statement.repeats[:1])]
        rest = [
            statement for statement in self.statements
            if statement not in made and not (self.families | self.known) & set(statement.lines)
        ]
        for statement in rest:
            if not statement.blocks and statement.tokens[0].text in ("return", "goto"):
                raise ScanError(f"{self.at(statement)}: {self.function.name} ends here for every game, before it has sent its list or come to its end")
        return made, rest

    def at(self, statement: _Statement) -> str:
        return f"{self.file}:{statement.tokens[0].line}"

    def unread(self, statement: _Statement) -> ScanError:
        return ScanError(f"{self.at(statement)}: `{statement.text[:100]}` in {self.function.name}, which this reader doesn't follow: find what it does to the options, and teach the reader or list it in `known` in the core's Options")

    def elsewhere(self, names: Iterable[str], but: set[int]) -> None:
        """No other line of the file names the list or an option's struct, but for those the Options lists and those that only ask
        for a key: what it did to an option wouldn't show. `but` holds the lines read, and those of the structs themselves."""
        naming = re.compile(rf"(?<!\w)({'|'.join(map(re.escape, sorted(names)))})(?!\w)(?!(?:\s*\[\w+\])?\.key\s*[;,)])")
        for number, line in enumerate(code_only(self.source.text).split("\n"), 1):
            if (found := naming.search(line)) and number not in but | self.known:
                raise ScanError(f"{self.file}:{number}: names {found[1]} outside {self.function.name}: find what it does to the options, and list it in `known` in the core's Options, or teach the reader")

    def macros(self, names: Iterable[str]) -> None:
        """No macro of the file or of its headers can change an option unseen: none of the headers names one of `names`, and nothing
        pastes the rest of a name onto its start, as `var_##name` does."""
        for source in self.build.sources:
            for found in re.finditer(r"\w+", source.code):
                word = found[0]
                if (word in names and source is not self.source) or (word.endswith("_") and any(name.startswith(word) for name in names)):
                    what = "names an option's struct" if word in names else "starts a struct's name, for a macro to paste the rest onto"
                    raise ScanError(f"{source.file}:{source.code.count(chr(10), 0, found.start()) + 1}: {word} {what}, which this reader doesn't follow: find what it does to the options, and teach the reader")

    def _others(self, names: Iterable[str]) -> None:
        """No other file of the core's names a list or a struct of this one's that isn't `static`, and so is every file's to change."""
        types = rf"(?:struct\s+)?(?:{_TYPE}|{_OUTER})"
        shared = [
            name for name in dict.fromkeys((*names, *re.findall(rf"^(?:const\s+)?{types}\s+(\w+)\s*=", self.source.code, re.MULTILINE)))
            if re.search(rf"^(?!static\b)\w[\w \t]*[ \t*]{re.escape(name)}\s*(?:\[[^\]\n]*\]\s*)*[=;]", self.source.code, re.MULTILINE)
        ]
        named = re.compile(rf"(?<!\w)({'|'.join(map(re.escape, shared))})(?!\w)")
        for path in sorted({path for path, line in self.tree.lines_holding(shared, _C_FILES) if named.search(line)} if shared else ()):
            if path != self.file and not self.options.passes(path) and (found := named.search(code := code_only(self.tree.read(path)))):
                raise ScanError(f"{path}:{code.count(chr(10), 0, found.start()) + 1}: names {found[1]}, which {self.file} declares for every file: find what it does to the options, and pass it over in the core's Options with why, or teach the reader")

    def text(self, tokens: Iterable[_Token], table: _Menu | None = None) -> tuple[str | None, bool]:
        """What an expression gives, a text or None for NULL, and whether it comes from the table of the menu's texts."""
        tokens = list(tokens)
        line = tokens[0].line
        at, names = f"{self.file}:{line}", []
        while len(tokens) == 1 and tokens[0].kind == "name":
            if tokens[0].text in names:
                raise ScanError(f"{at}: {tokens[0].text} stands for itself")
            names.append(tokens[0].text)
            tokens = list(_tokens(self.build._text(names[-1], line, at), line))
        if table and (found := re.fullmatch(rf"{re.escape(table.used)} \[ (\d+) \]", " ".join(token.text for token in tokens))):
            return table.text(int(found[1]), at), True
        tokens = list(self.build.spelled_out(tokens))
        if len(tokens) == 1 and tokens[0].kind == "null":
            return None, False
        if not tokens or any(token.kind != "text" for token in tokens):
            raise ScanError(f"{at}: can't read the text here")
        return "".join(_unescaped(token.text, at) for token in tokens), False


class _Menu:
    """The English row of a core's table of texts."""

    def __init__(self, tree: Tree, options: Options, texts: Texts) -> None:
        held(tree, "the language of the menu's texts", texts.rests_on, _FIX)
        self.used, self._name = texts.used, texts.name
        start, tokens = _array(tree, options, texts.file, texts.name)
        if (first := next(tokens, None)) is None or first.kind != "{":
            raise ScanError(f"{texts.file}:{start}: {texts.name} doesn't start with a row of texts")
        self._row = _braced(tokens, texts.file, first.line)

    def text(self, index: int, at: str) -> str:
        found = self._row[index].value if index < len(self._row) else None
        if not isinstance(found, str):
            raise ScanError(f"{at}: the first row of {self._name} has no text {index}")
        return found


# --- A struct for each option -------------------------------------------------------------------------


@dataclass(frozen=True)
class _Change:
    """A field of a struct set before it's put in the list."""

    statement: _Statement
    field: str  # desc, default_value, or a choice's value or label
    choice: int | None  # which of the values, for one of theirs
    tokens: tuple[_Token, ...]


class _Structs(_Reader):
    def read(self) -> OptionsReading:
        how: Structs = self.options.assembled
        heads = list(re.finditer(rf"^[ \t]*(?:(?:static|const)\s+)*(?:struct\s+)?{_TYPE}\s+(\w+)\s*=\s*\{{", self.source.code, re.MULTILINE))
        starts = {head: self.source.text.count("\n", 0, head.end()) + 1 for head in heads}
        structs = {}
        for head in heads:
            if self.build.compiles(len(self.build.sources) - 1, starts[head]):
                if head[1] in structs:
                    raise ScanError(f"{self.file}:{starts[head]}: {head[1]} is defined twice, first on line {starts[structs[head[1]]]}")
                structs[head[1]] = head
        if not structs:
            raise ScanError(f"{self.file}: defines no {_TYPE} the build compiles: {_FIX}")
        names = {head[1] for head in heads}
        self.macros(names)
        named = re.compile(rf"(?<!\w)({'|'.join(map(re.escape, sorted(names | set(how.lists))))})(?!\w)")
        sets = re.compile(
            rf"({'|'.join(map(re.escape, sorted(names)))}) \. (?:(?:{'|'.join(_NOT_READ)})|(desc|default_value)|values \[ (\d+) \] \. (value|label)) = (.+)"
        )
        table = _Menu(self.tree, self.options, how.texts) if how.texts else None

        made, rest = self.apart()
        copies = self._made(made, named, names)
        changes: dict[str, list[_Change]] = {}
        added: dict[str, _Statement] = {}
        slots: dict[str, str] = {}
        for statement in rest:
            if named.search(statement.text) is None:
                continue
            if adds := re.fullmatch(how.adds, statement.text):
                name = adds["struct"]
                if name not in structs:
                    raise ScanError(f"{self.at(statement)}: puts {name} in the list, and no struct of that name is compiled")
                if name in added or statement.repeats:
                    raise ScanError(f"{self.at(statement)}: puts {name} in the list {f'twice, first on line {added[name].lines[0]}' if name in added else 'in a loop'}")
                added[name] = statement
                if how.slots:
                    if statement.blocks:
                        raise ScanError(f"{self.at(statement)}: fills the slot {adds['slot']} only under a condition: the list RetroArch gets ends at an empty one")
                    if adds["slot"] in slots:
                        raise ScanError(f"{self.at(statement)}: fills the slot {adds['slot']} again, which had {slots[adds['slot']]}")
                    slots[adds["slot"]] = name
            elif (found := sets.fullmatch(statement.text)) and named.search(found[5]) is None:  # `a.info = a.desc = …` sets two
                name, field, choice, part, _given = found.groups()
                if not (field or part):
                    continue
                if name in added:
                    raise ScanError(f"{self.at(statement)}: changes {name} once it's in the list")
                equals = next(index for index, token in enumerate(statement.tokens) if token.kind == "=")
                changes.setdefault(name, []).append(_Change(statement, field or part, int(choice) if choice else None, statement.tokens[equals + 1:]))
            else:
                raise self.unread(statement)

        ends = [self._option(structs[name], starts[structs[name]], statement, changes.get(name, ()), table) for name, statement in added.items()]
        if how.slots:
            self._full(how.slots, slots, copies, [name for name, end in zip(added, ends) if end])
        elif any(ends):
            raise ScanError(f"{self.file}: {', '.join(name for name, end in zip(added, ends) if end)} has no key, and is put in the list, which RetroArch then takes to end there")
        last = self.statements[-1].lines[-1]
        own = {number for head in heads for number in range(self.source.text.count("\n", 0, head.start()) + 1, starts[head] + 1)}
        self.elsewhere(names, own | set(range(self.function.lines[0], last + 1)))
        self.elsewhere(how.lists, own | set(self.function.lines))
        templates = {name for _statement, _index, name in copies}  # whose own key is never sent
        rows = [row for head in heads if head[1] not in templates for row in self._rows(head)]
        return self.found.reading(self.function.lines[0], rows)

    def _made(self, made: list[_Statement], named: re.Pattern[str], names: set[str]) -> list[tuple[_Statement, str, str]]:
        """The structs the families' loops copy into the list, each with its statement and place in the list. A loop touches no
        place but the one it gives a key, gives it no key but a family's, and names no struct but one it copies there."""
        lists = "|".join(map(re.escape, self.options.assembled.lists))
        places = {statement.repeats[0]: key[1] for statement in made if (key := re.fullmatch(rf"(?:{lists}) \[ ([^\[\]]+) \] \. key = .+", statement.text))}
        copies = []
        for statement in made:
            place = places.get(statement.repeats[0])
            if place is None:
                raise self.unread(statement)
            here = rf"(?:{lists}) \[ {re.escape(place)} \]"
            if copy := re.fullmatch(rf"{here} = (\w+)", statement.text):
                if copy[1] not in names:
                    raise self.unread(statement)
                copies.append((statement, place, copy[1]))
            elif named.search(re.sub(here, "", statement.text)) or (re.search(r"\. key =(?! =)", statement.text) and not self.families & set(statement.lines)):
                raise self.unread(statement)
        return copies

    def _rows(self, head: re.Match[str]) -> Iterator[tuple[str | None, int]]:
        """The key of a struct, whether the build compiles it or not, by each branch of the conditions in it."""
        brace = head.end() - 1
        text = self.source.text
        yield from _keys(self.build, text.count("\n", 0, brace) + 1, brace - (text.rfind("\n", 0, brace) + 1), _closed(text, brace, self.file))

    def _option(self, head: re.Match[str], start: int, added: _Statement, changes: Iterable[_Change], table: _Menu | None) -> bool:
        """The option a struct declares, with what the function changes in it. True for one with no key, which ends a list."""
        at = f"{self.file}:{start}"
        fields: list[_Field] = _braced(self.build.spelled_out(self.build.after(len(self.build.sources) - 1, head.end())[1]), self.file, start)
        if not fields or fields[0].value is None:
            return True
        key, label, default, values = _row(fields, _LAYOUTS[_TYPE], at)
        worded = False
        for change in changes:
            where = self.at(change.statement)
            if change.statement.blocks != added.blocks[:len(change.statement.blocks)]:
                raise ScanError(f"{where}: changes {key} under a condition of its own")
            text, from_table = self.text(change.tokens, table)
            if change.choice is None:
                label, default = (text, default) if change.field == "desc" else (label, text)
            elif change.choice >= len(values):
                raise ScanError(f"{where}: changes choice {change.choice} of {key}, which has {len(values)}")
            else:
                value, word = values[change.choice]
                values[change.choice] = (text, word) if change.field == "value" else (value, text)
            if from_table and change.field in ("value", "default_value"):
                worded = True
            if not text:
                raise ScanError(f"{where}: sets {key}'s {change.field} to no text")
        self.found.add(key, label, default, values, at, worded)
        return False

    def _full(self, enumerated: tuple[str, str], slots: dict[str, str], copies: list[tuple[_Statement, str, str]], ends: list[str]) -> None:
        """Every slot of the list has an option, or a key the core makes, and the last alone has none: RetroArch takes the list to
        end at the first without."""
        header, name = enumerated
        order = self._order(header, name)
        filled = dict(slots)
        for statement, place, struct in copies:
            loop = re.fullmatch(r"(\w+) \+ (\w+)", place)
            opens = loop and re.fullmatch(rf"for \( {loop[2]} = 0 ; {loop[2]} < (\w+) ; {loop[2]} \+ \+ \)", statement.blocks[-1][1])
            if not opens or len(statement.blocks) > 1 or loop[1] not in order:
                raise self.unread(statement)
            define = self.build._defined(len(self.build.sources) - 1, opens[1], statement.lines[0])
            count = define.body or "" if define else opens[1]
            if not count.isdecimal():
                raise ScanError(f"{self.at(statement)}: can't read {opens[1]}, how many slots this fills")
            for slot in order[order.index(loop[1]):][:int(count)]:
                if slot in filled:
                    raise ScanError(f"{self.at(statement)}: fills the slot {slot}, which has {filled[slot]}")
                filled[slot] = struct
        if strange := filled.keys() - set(order):
            raise ScanError(f"{self.file}: fills {', '.join(sorted(strange))}, which {name} in {header} doesn't list")
        if empty := [slot for slot in order if slot not in filled]:
            raise ScanError(f"{self.file}: nothing fills the slot {', '.join(empty)} of {name}, and the list RetroArch gets ends at an empty one")
        if ends != [filled[order[-1]]]:
            raise ScanError(f"{self.file}: the slots of {name} with no option are filled by {', '.join(ends) or 'none'}, and the last alone, {order[-1]}, should be")

    def _order(self, header: str, name: str) -> list[str]:
        """The names of an enum in a header, as the build compiles it, in order."""
        index = self.options.headers.index(header)
        source = self.build.sources[index]
        heads = list(re.finditer(rf"^[ \t]*enum\s+{re.escape(name)}\s*\{{", source.code, re.MULTILINE))
        if len(heads) != 1:
            raise ScanError(f"{header}: has {len(heads)} enums {name}, not one")
        first, last = source.text.count("\n", 0, heads[0].start()) + 1, _closed(source.text, heads[0].end() - 1, header)
        order = enum([
            line if first <= number <= last and _DIRECTIVE.match(line) is None and self.build.compiles(index, number) else ""
            for number, line in enumerate(source.lines, 1)
        ], name, header)
        if [number for _slot, number in order] != list(range(len(order))):
            raise ScanError(f"{header}:{first}: the slots of {name} aren't numbered one after another")
        return [slot for slot, _number in order]


# --- One struct, filled again for each option ---------------------------------------------------------


class _Calls(_Reader):
    def read(self) -> OptionsReading:
        how: Calls = self.options.assembled
        named = re.compile(rf"(?<!\w)({'|'.join(map(re.escape, (how.option, *how.lists)))})(?!\w)")
        fills = re.compile(rf"(\w+) \( {re.escape(how.option)}(?: ,.*)? \)")
        rows: list[tuple[str | None, int]] = []
        filled: tuple[_Statement, str, str, str | None, list[tuple[str, str | None]]] | None = None
        _made, rest = self.apart()
        for statement in rest:
            if named.search(statement.text) is None:
                continue
            if statement.repeats:
                raise ScanError(f"{self.at(statement)}: names the options in a loop")
            if call := fills.fullmatch(statement.text):
                if filled:
                    raise ScanError(f"{self.at(statement)}: fills {how.option} again before {filled[1]} is in the list")
                filled = (statement, *(self._given(statement) if call[1] == how.fills else self._own(call[1], statement)))
                rows.append((filled[1], statement.lines[0]))
            elif re.fullmatch(how.adds, statement.text):
                if filled is None or filled[0].blocks != statement.blocks:
                    raise ScanError(f"{self.at(statement)}: puts {how.option} in the list, and nothing fills it just before")
                self.found.add(*filled[1:], self.at(filled[0]))
                filled = None
            else:
                raise self.unread(statement)
        if filled:
            raise ScanError(f"{self.at(filled[0])}: fills {how.option} with {filled[1]}, and never puts it in the list")
        self.elsewhere(how.lists, set(self.function.lines))
        read = {line for _key, line in rows}
        code = code_only(self.source.text)
        for call in re.finditer(rf"(?<![.\w])(\w+)\s*\(\s*{re.escape(how.option)}\s*[,)]", code):
            number = code.count("\n", 0, call.start()) + 1
            if number not in read and number in self.function.lines:
                rows.append((None, number))  # a branch the build leaves out
        return self.found.reading(self.function.lines[0], rows)

    def _given(self, statement: _Statement) -> tuple[str, str, str | None, list[tuple[str, str | None]]]:
        """The key, label, default and choices of a call that gives them all."""
        given: list[list[_Token]] = [[]]
        for token in statement.tokens[2:-1]:
            if token.kind == ",":
                given.append([])
            else:
                given[-1].append(token)
        if len(given) != 6 or len(given[5]) != 1:
            raise self.unread(statement)
        (key, _), (label, _), (default, _) = (self.text(given[index]) for index in (1, 2, 4))
        name, at = given[5][0].text, self.at(statement)
        start, tokens = _array(self.tree, self.options, self.file, name)
        texts = [item.value for item in _braced(self.build.spelled_out(tokens), self.file, start)]
        if not texts or texts[-1] is not None or not all(isinstance(text, str) and text for text in texts[:-1]):
            raise ScanError(f"{self.file}:{start}: {name} isn't a list of texts that ends in NULL")
        if not key or not label:
            raise ScanError(f"{at}: an option with no {'label' if key else 'key'}")
        return key, label, default, [(text, text) for text in texts[:-1]]  # each is its own label, as `known` holds it to

    def _own(self, name: str, statement: _Statement) -> tuple[str, str, None, list[tuple[str, str | None]]]:
        """The key and label of an option a function of its own fills. Its choices are the Options' `filled`'s."""
        option = re.escape(self.options.assembled.option)
        given: dict[str, str | None] = {}
        for part in _Function(self.build, name).statements():
            if found := re.fullmatch(rf"{option} \. (key|desc) = .+", part.text):
                if found[1] in given or part.blocks:
                    raise ScanError(f"{self.at(part)}: {name} sets the option's {found[1]} {'twice' if found[1] in given else 'under a condition'}")
                given[found[1]], _ = self.text(part.tokens[4:])
        if not given.get("key") or not given.get("desc"):
            raise ScanError(f"{self.at(statement)}: {name} gives an option no key or no label this reader finds")
        if given["key"] not in self.options.filled:
            raise ScanError(f"{self.at(statement)}: {given['key']}'s choices are made by {name}: find how, and add it to `filled` in the core's Options")
        return given["key"], given["desc"], None, []
