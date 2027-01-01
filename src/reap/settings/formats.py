"""The format handlers (docs/topics/writing.md#encoders-and-formats): each reads a file's bytes into its lines, reads
and changes named keys, and renders the bytes back. Only the lines of the keys it changes are rewritten, and a key it
adds goes on new lines; every other line, every line's ending and any byte that isn't UTF-8 come back as they were
(docs/topics/writing.md#the-file-route). A shader preset and a JSON file are only read."""

from __future__ import annotations

import json
import re
from collections.abc import Collection, Iterator
from typing import Protocol
from xml.sax.saxutils import escape, unescape

from reap.appdata import parse_lines
from reap.errors import ReapError

FORMATS_HANDLED = ("retroarch_cfg", "ini", "es_settings_xml", "es_gamelist_xml", "flycast_mapping", "shader_preset", "json")

_BOM = "\ufeff"
_LINE_END = re.compile(r"(\r\n|\r|\n)")  # only these: the apps read lines so, and the raw-value refusal matches
_CFG_KEY = re.compile(r"^(\s*)([A-Za-z0-9_-]+)\s*=\s*(.*?)\s*$")  # a hyphen: four cores' options have one
_INI_COMMENT = re.compile(r"^\s*[;#]")
_INI_HEADER = re.compile(r"^\s*\[([^\]]+)\]\s*$")
_INI_KEY = re.compile(r"^\s*([^=;#\[][^=]*?)\s*=\s*(.*?)\s*$")
_ES_ELEMENT = re.compile(r'^\s*<(\w+)\s+name="([^"]*)"\s+value="([^"]*)"\s*/>\s*$')
_ES_OTHER = (re.compile(r"^\s*$"), re.compile(r"^\s*<\?xml.*\?>\s*$"), re.compile(r"^\s*<!--.*-->\s*$"))
_ES_ELEMENTS = {"bool": "bool", "int": "int", "float": "float"}  # by the stored key's type; any other is a string
_QUOTES = {'"': "&quot;", "'": "&apos;"}  # escape() and unescape() do &, < and > themselves
_GAMELIST_KEY = ("alternativeEmulator", "label")
_GAMELIST_ONE_LINE = re.compile(r"^\s*<alternativeEmulator>\s*<label>([^<]*)</label>\s*</alternativeEmulator>\s*$")
_GAMELIST_OPEN = re.compile(r"^\s*<alternativeEmulator>\s*$")
_GAMELIST_LABEL = re.compile(r"^\s*<label>([^<]*)</label>\s*$")
_GAMELIST_CLOSE = re.compile(r"^\s*</alternativeEmulator>\s*$")
_GAMELIST_ROOT = re.compile(r"<gameList\b")
_FLYCAST_FORMS = {  # what each section of a pad's file binds: a keycode, an axis and its way, several pressed together
    "digital": re.compile(r"[0-9]+"), "analog": re.compile(r"[0-9]+[+-]"), "combo": re.compile(r"[0-9]+[+-]?(?:,[0-9]+[+-]?)+"),
}
_FLYCAST_BIND = re.compile(r"[ \t]*bind(0|[1-9]\d*)[ \t]*=[ \t]*([^:]*):(\w+)(:.*)?", re.ASCII)


class FormatError(ReapError):
    """A file reap can't follow in its format, or a change the format can't make."""


class Document(Protocol):
    """A file, parsed. A key is its key path in the stored scan: one name, or section and name for an INI file."""

    def get(self, key: tuple[str, ...]) -> str | None:
        """The value of the key's last occurrence, unquoted and unescaped; None when the file doesn't have it."""

    def set(self, key: tuple[str, ...], value: str, *, key_type: str | None = None) -> None:
        """Rewrite every occurrence of the key with `value`, or add the key when the file doesn't have it. `key_type`
        is the stored key's type, which names the element es_settings_xml adds. A value holding a line break raises
        FormatError, since every format reap writes key by key keeps a key on one line; and so does any value in a format
        reap only reads (shader_preset, json)."""

    def keys(self) -> list[tuple[str, ...]]:
        """Every key in the file, in file order, each once."""

    def render(self) -> bytes:
        """The file's bytes, changes included."""


def parse(format: str, data: bytes) -> Document:
    """`data`, a file in `format`, as a Document. A format other than FORMATS_HANDLED raises FormatError, and so does a
    line its handler can't follow."""
    handler = _HANDLERS.get(format)
    if handler is None:
        raise FormatError(f"{format}: no handler for this format; reap reads {', '.join(FORMATS_HANDLED)}")
    return handler(data)


def without_values(format: str, data: bytes, keys: Collection[tuple[str, ...]]) -> tuple[bytes, int]:
    """`data`, a file in `format`, with every one of `keys` that has a value emptied, and how many had one; the bytes as they were where
    none had. Only a format whose handler goes key by key (`_Handler`) holds such keys; another is a FormatError."""
    doc = parse(format, data)
    if not isinstance(doc, _Handler):
        raise FormatError(f"{format}: reap can't empty a key in this format")
    emptied = doc.empty(keys)
    return (doc.render() if emptied else data), emptied


class _Lines:
    """A file's lines, each as (text, ending), so every ending survives; a last line without one stays so until a line
    is added after it. A line ends at CRLF, CR or LF and nowhere else. A new line takes the first line's ending when
    that is CRLF, else LF. A leading UTF-8 byte order mark (an INI writer may put one there) is kept apart, so the
    first line reads as the app reads it."""

    def __init__(self, data: bytes):
        text = data.decode("utf-8", "surrogateescape")
        self.bom = _BOM if text.startswith(_BOM) else ""
        parts = _LINE_END.split(text[len(self.bom) :])  # text, ending, text, ending, …, the text after the last ending
        self.lines = list(zip(parts[:-1:2], parts[1::2])) + ([(parts[-1], "")] if parts[-1] else [])
        self.newline = "\r\n" if self.lines and self.lines[0][1] == "\r\n" else "\n"

    def replace(self, index: int, text: str) -> None:
        self.lines[index] = (text, self.lines[index][1])

    def insert(self, index: int, text: str) -> None:
        """A new line before `index`, with the file's newline; a last line without an ending gets one first."""
        if index > 0 and not self.lines[index - 1][1]:
            self.lines[index - 1] = (self.lines[index - 1][0], self.newline)
        self.lines.insert(index, (text, self.newline))

    def append(self, text: str) -> None:
        self.insert(len(self.lines), text)

    def render(self) -> bytes:
        return (self.bom + "".join(text + ending for text, ending in self.lines)).encode("utf-8", "surrogateescape")


def _shown(text: str) -> str:
    """A line as an error message shows it: a byte that isn't UTF-8 as \\xNN, so the message prints."""
    return text.encode("utf-8", "surrogateescape").decode("utf-8", "backslashreplace")


class _Handler:
    """What the formats share: get, set, keys and render over the file's lines. Each format says which lines hold
    which key (`_entries`), how a value reads (`_read`), how a key's line is rewritten (`_rewrite`), and where a
    missing key goes (`_add`)."""

    format = ""

    def __init__(self, data: bytes):
        self._lines = _Lines(data)

    def _entries(self) -> Iterator[tuple[int, tuple[str, ...], re.Match[str]]]:
        raise NotImplementedError

    def _read(self, match: re.Match[str]) -> str:
        raise NotImplementedError

    def _rewrite(self, key: tuple[str, ...], value: str, match: re.Match[str]) -> str:
        raise NotImplementedError

    def _add(self, key: tuple[str, ...], value: str, key_type: str | None) -> None:
        raise NotImplementedError

    def get(self, key: tuple[str, ...]) -> str | None:
        values = [self._read(match) for _index, found, match in self._entries() if found == tuple(key)]
        return values[-1] if values else None

    def set(self, key: tuple[str, ...], value: str, *, key_type: str | None = None) -> None:
        key = tuple(key)
        if _LINE_END.search(value):
            raise FormatError(f"{self.format}: the value for {'/'.join(key)} can't hold a line break")
        occurrences = [(index, match) for index, found, match in self._entries() if found == key]
        for index, match in occurrences:
            self._lines.replace(index, self._rewrite(key, value, match))
        if not occurrences:
            self._add(key, value, key_type)

    def empty(self, keys: Collection[tuple[str, ...]]) -> int:
        """Every line of these keys that holds a value, given none; of how many keys."""
        held = [(index, found, match) for index, found, match in self._entries() if found in keys and self._read(match)]
        for index, found, match in held:
            self._lines.replace(index, self._rewrite(found, "", match))
        return len({found for _index, found, _match in held})

    def keys(self) -> list[tuple[str, ...]]:
        return list(dict.fromkeys(found for _index, found, _match in self._entries()))

    def render(self) -> bytes:
        return self._lines.render()


class _RetroArchCfg(_Handler):
    """retroarch_cfg: `name = "value"` lines, the value quoted or bare. Comments, blank lines and any other line are
    kept as they are. The app quotes every value it writes, so a line written here is quoted too."""

    format = "retroarch_cfg"

    def _entries(self):
        for index, (text, _ending) in enumerate(self._lines.lines):
            if match := _CFG_KEY.match(text):
                yield index, (match[2],), match

    def _read(self, match):
        value = match[3]
        return value[1:-1] if len(value) >= 2 and value[0] == value[-1] == '"' else value

    def _rewrite(self, key, value, match):
        return _cfg_line(key, value)

    def _add(self, key, value, key_type):
        self._lines.append(_cfg_line(key, value))


def _cfg_line(key: tuple[str, ...], value: str) -> str:
    (name,) = key
    return f'{name} = "{value}"'


class _Ini(_Handler):
    """ini: `[Section]` headers and `name = value` lines; a name may hold spaces. A key is (section, name); a key line
    before any header is in section "". Comments (`;`, `#`, indented or not), blank lines and any other line are kept
    as they are."""

    format = "ini"

    def _rows(self) -> Iterator[tuple[int, str, re.Match[str] | None]]:
        """(index, section, match) for each header (match None) and each key line, in file order."""
        section = ""
        for index, (text, _ending) in enumerate(self._lines.lines):
            if _INI_COMMENT.match(text):
                continue
            if header := _INI_HEADER.match(text):
                section = header[1]
                yield index, section, None
            elif match := _INI_KEY.match(text):
                yield index, section, match

    def _entries(self):
        for index, section, match in self._rows():
            if match is not None:
                yield index, (section, match[1]), match

    def _read(self, match):
        return match[2]

    def _rewrite(self, key, value, match):
        return f"{key[1]} = {value}"

    def _add(self, key, value, key_type):
        """After the section's last key line (so before the blank lines that end it), or its header when it has no
        key; a missing section goes at the end, after a blank line."""
        section, name = key
        rows = [(index, match) for index, found, match in self._rows() if found == section]
        after = [index for index, match in rows if match is not None] or [index for index, _match in rows]
        if after or not section:
            self._lines.insert(max(after, default=-1) + 1, f"{name} = {value}")
            return
        if self._lines.lines and self._lines.lines[-1][0].strip():
            self._lines.append("")
        self._lines.append(f"[{section}]")
        self._lines.append(f"{name} = {value}")


class _EsSettingsXml(_Handler):
    """es_settings_xml: no root element, one element per line, named after the key's type
    (`<bool name="…" value="…" />`). Blank lines, the XML declaration and one-line comments are kept; any other line
    is one reap can't follow, so parsing fails rather than guess."""

    format = "es_settings_xml"

    def __init__(self, data: bytes):
        super().__init__(data)
        for number, (text, _ending) in enumerate(self._lines.lines, 1):
            if not _ES_ELEMENT.match(text) and not any(other.match(text) for other in _ES_OTHER):
                raise FormatError(f"es_settings_xml: can't follow line {number}")  # not its text: an account may be on it

    def _entries(self):
        for index, (text, _ending) in enumerate(self._lines.lines):
            if match := _ES_ELEMENT.match(text):
                yield index, (match[2],), match

    def _read(self, match):
        return unescape(match[3], {entity: char for char, entity in _QUOTES.items()})

    def _rewrite(self, key, value, match):
        return match.string[: match.start(3)] + escape(value, _QUOTES) + match.string[match.end(3) :]

    def _add(self, key, value, key_type):
        (name,) = key
        if key_type is None:
            raise FormatError(f"es_settings_xml needs the key's type to add {name}")
        element = _ES_ELEMENTS.get(key_type, "string")
        self._lines.append(f'<{element} name="{name}" value="{escape(value, _QUOTES)}" />')


class _EsGamelistXml:
    """es_gamelist_xml: ES-DE's gamelist for one system. reap reads one key, the system's alternative emulator, in
    `<alternativeEmulator><label>…</label></alternativeEmulator>`, an element on one line or on three (the start tag,
    the label, the end tag). ES-DE writes it before the `<gameList>` root and reads it there or as the root's child;
    either is followed, and nesting isn't tracked. Every other line, each game's included, is kept unread, so parsing
    never fails. Built on `_Lines` rather than `_Handler`: whether a line is the key's depends on the lines around
    it."""

    format = "es_gamelist_xml"

    def __init__(self, data: bytes):
        self._lines = _Lines(data)

    def _labels(self) -> list[tuple[int, re.Match[str]]]:
        """(index, match) for each line holding an alternativeEmulator's label, in file order; match[1] is its text."""
        texts = [text for text, _ending in self._lines.lines]
        labels = []
        for index, text in enumerate(texts):
            if match := _GAMELIST_ONE_LINE.match(text):
                labels.append((index, match))
            elif (
                _GAMELIST_OPEN.match(text)
                and index + 2 < len(texts)
                and (match := _GAMELIST_LABEL.match(texts[index + 1]))
                and _GAMELIST_CLOSE.match(texts[index + 2])
            ):
                labels.append((index + 1, match))
        return labels

    def get(self, key: tuple[str, ...]) -> str | None:
        labels = self._labels() if tuple(key) == _GAMELIST_KEY else []
        if not labels:
            return None
        _index, match = labels[-1]
        return unescape(match[1], {entity: char for char, entity in _QUOTES.items()})

    def set(self, key: tuple[str, ...], value: str, *, key_type: str | None = None) -> None:
        """The label rewritten where it is, or the element added before the first `<gameList` line. An empty file
        becomes what ES-DE writes for a system with no games, less the `launchOnOtherScreen` it adds on its next save;
        a file without `<gameList>`, which ES-DE refuses, raises FormatError. The value is escaped as element text:
        &, < and >, the quotes kept."""
        if tuple(key) != _GAMELIST_KEY:
            raise FormatError("es_gamelist_xml holds one key, alternativeEmulator/label")
        if _LINE_END.search(value):
            raise FormatError("es_gamelist_xml: the value for alternativeEmulator/label can't hold a line break")
        labels = self._labels()
        for index, match in labels:
            self._lines.replace(index, match.string[: match.start(1)] + escape(value) + match.string[match.end(1) :])
        if labels:
            return
        if not self._lines.lines:
            self._lines.append('<?xml version="1.0"?>')
            self._lines.append("<gameList />")
        root = next((index for index, (text, _ending) in enumerate(self._lines.lines) if _GAMELIST_ROOT.search(text)), None)
        if root is None:
            raise FormatError("es_gamelist_xml: no <gameList> element")
        for offset, text in enumerate(("<alternativeEmulator>", f"\t<label>{escape(value)}</label>", "</alternativeEmulator>")):
            self._lines.insert(root + offset, text)

    def keys(self) -> list[tuple[str, ...]]:
        return [_GAMELIST_KEY] if self._labels() else []

    def render(self) -> bytes:
        return self._lines.render()


class _FlycastMapping:
    """flycast_mapping: Flycast's file for one pad, an INI file whose keys only count (`bind0 = 109,99:btn_menu:1`). A
    key here is the action, `("btn_menu",)`, and its value the inputs bound to it: a keycode, `109`, in [digital]; an
    axis and its way, `18+`, in [analog]; or several pressed together, `109,99`, in [combo]. An action bound twice
    reads as both, joined by " and ", which no wanted value equals, so writing it leaves one.

    Writing an action takes its binds out and adds the new one last in its section, since Flycast gives an input two
    binds want to the later one; "" adds none. The section's binds are then numbered from 0, since Flycast reads no
    further than a missing number. A combo ends in `:1`, its inputs pressed in that order, unless the action had one
    that says otherwise. Every other line is kept. A form other than version 4 is refused, and so is a file edited by
    hand into something Flycast reads another way than this does."""

    format = "flycast_mapping"
    _VERSION = "4"

    def __init__(self, data: bytes):
        self._ini = _Ini(data)
        if b"\r" in data:
            raise FormatError(f"{self.format}: the file has carriage returns, and Flycast takes them for part of a name")
        if self._ini._lines.bom:
            raise FormatError(f"{self.format}: the file starts with a byte order mark, and Flycast loses the section after it")
        for number, (line, _ending) in enumerate(self._ini._lines.lines, 1):
            if line.lstrip().startswith("[") and _INI_HEADER.match(line) is None:
                raise FormatError(f"{self.format}: can't follow line {number}: {_shown(line)}")
        version = self._ini.get(("emulator", "version"))
        if version != self._VERSION:
            raise FormatError(f"{self.format}: the file is version {version or 'unknown'}; reap follows version {self._VERSION}")
        self._binds = {section: self._read(section) for section in _FLYCAST_FORMS}  # each (inputs, action, what follows)
        self._changed: set[str] = set()

    def _rows(self, section: str) -> list[int]:
        """The lines of a section's binds."""
        return [index for index, name, match in self._ini._rows() if match is not None and name == section]

    def _read(self, section: str) -> list[tuple[str, str, str]]:
        found: dict[int, tuple[str, str, str]] = {}
        for index in self._rows(section):
            line = self._ini._lines.lines[index][0]
            bind = _FLYCAST_BIND.fullmatch(line)
            follows = bind is not None and _FLYCAST_FORMS[section].fullmatch(bind[2]) and (section == "combo" or bind[4] is None)
            if not follows or int(bind[1]) in found or len(set(bind[2].split(","))) != bind[2].count(",") + 1:
                raise FormatError(f"{self.format}: can't follow line {index + 1}: {_shown(line)}")
            found[int(bind[1])] = (bind[2], bind[3], bind[4] or "")
        if set(found) != set(range(len(found))):
            raise FormatError(f"{self.format}: the numbers in [{section}] have a gap, and Flycast reads no further")
        return [found[number] for number in sorted(found)]

    def get(self, key: tuple[str, ...]) -> str | None:
        return " and ".join(inputs for binds in self._binds.values() for inputs, action, _rest in binds if (action,) == key) or None

    def set(self, key: tuple[str, ...], value: str, *, key_type: str | None = None) -> None:
        if _LINE_END.search(value):
            raise FormatError(f"{self.format}: the value for {'/'.join(key)} can't hold a line break")
        wanted = next((section for section, form in _FLYCAST_FORMS.items() if form.fullmatch(value)), None)
        if value and wanted is None:
            raise FormatError(f"{self.format}: {_shown(value)} isn't an input, or inputs joined by commas")
        if value == (self.get(key) or ""):
            return
        (action,) = key
        for section, binds in self._binds.items():
            kept = [bind for bind in binds if bind[1] != action]
            if section == wanted:
                old = next((rest for _inputs, bound, rest in binds if bound == action), ":1" if section == "combo" else "")
                kept.append((value, action, old))
            if kept != binds:
                self._binds[section] = kept
                self._changed.add(section)

    def keys(self) -> list[tuple[str, ...]]:
        return list(dict.fromkeys((action,) for binds in self._binds.values() for _inputs, action, _rest in binds))

    def render(self) -> bytes:
        for section in sorted(self._changed):
            rows = self._rows(section)
            for index in reversed(rows):
                del self._ini._lines.lines[index]
            for number, (inputs, action, rest) in enumerate(self._binds[section]):
                self._ini.set((section, f"bind{number}"), f"{inputs}:{action}{rest}")
        self._changed.clear()
        return self._ini.render()


class _ShaderPreset:
    """shader_preset: RetroArch's preset syntax, `#reference` lines and `key = "value"` lines, read by the rules of
    its own parser (reap.appdata.parse_lines). A preset isn't a file of independent keys: a line left from another
    look changes this one. So reap never edits one in place: `set` refuses, and a preset is written whole
    (docs/topics/writing.md#retroarchs-shader-presets). `text` is the file as text, a byte that isn't UTF-8 kept as it
    is, for reap.appdata.loaded_text to say what RetroArch would load from it. Parsing never fails: a file reap can't
    follow is one it leaves, not a file it can't read."""

    format = "shader_preset"

    def __init__(self, data: bytes):
        self._data = data
        self.text = data.decode("utf-8", "surrogateescape")
        try:
            self.references, self._entries = parse_lines(self.text)
        except ValueError:  # an #include line, which nothing here follows: loaded_text says so of the text
            self.references, self._entries = [], {}

    def get(self, key: tuple[str, ...]) -> str | None:
        return self._entries.get(key[0]) if len(key) == 1 else None

    def set(self, key: tuple[str, ...], value: str, *, key_type: str | None = None) -> None:
        raise FormatError(f"{self.format}: a preset is written whole, never one line of it")

    def keys(self) -> list[tuple[str, ...]]:
        return [(name,) for name in self._entries]

    def render(self) -> bytes:
        return self._data


def _json_text(value: object) -> str | None:
    """A JSON value as the text reap compares: true and false, a whole number without a point, any other to six places at
    most, since an app may save a 32-bit float (1.1 as 1.100000023841858), text as it is. An object, a list or null is no
    one value."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return f"{value:z.6f}".rstrip("0").rstrip(".")  # z: no -0
    return value if isinstance(value, str) else None


class _Json:
    """json: a file whose top level is an object, read by nested names: a key path is the names down to a value. reap
    reads one, a settings copy, and doesn't write it (docs/topics/writing.md#reading-a-setting-back). `keys` holds
    every path that ends in anything but an object with names of its own, and `lacks` tells a key that isn't there from one
    `get` has no text for."""

    format = "json"

    def __init__(self, data: bytes):
        try:
            loaded = json.loads(data.decode("utf-8"))
        except json.JSONDecodeError as exc:  # where, and not what is there
            raise FormatError(f"not JSON (line {exc.lineno}, column {exc.colno})") from None
        except UnicodeDecodeError:
            raise FormatError("not JSON (not UTF-8 text)") from None
        except RecursionError:
            raise FormatError("not JSON (nested too deeply)") from None
        if not isinstance(loaded, dict):
            raise FormatError("not a JSON object")
        self._loaded, self._data = loaded, data

    def get(self, key: tuple[str, ...]) -> str | None:
        at: object = self._loaded
        for name in key:
            if not isinstance(at, dict) or name not in at:
                return None
            at = at[name]
        return _json_text(at)

    def lacks(self, key: tuple[str, ...]) -> bool:
        """Whether the file says nothing of a key: the way down to it ends at an object without the next name. Something else
        there (null, a list, one value), where an object should hold the rest, says no such thing."""
        at: object = self._loaded
        for name in key:
            if not isinstance(at, dict):
                return False
            if name not in at:
                return True
            at = at[name]
        return False

    def set(self, key: tuple[str, ...], value: str, *, key_type: str | None = None) -> None:
        raise FormatError(f"{self.format}: reap reads this format and doesn't write it")

    def keys(self) -> list[tuple[str, ...]]:
        def leaves(at: dict, prefix: tuple[str, ...]) -> Iterator[tuple[str, ...]]:
            for name, value in at.items():
                if isinstance(value, dict) and value:
                    yield from leaves(value, (*prefix, name))
                else:
                    yield (*prefix, name)

        return list(leaves(self._loaded, ()))

    def render(self) -> bytes:
        return self._data


_HANDLERS: dict[str, type[_Handler] | type[_EsGamelistXml] | type[_FlycastMapping] | type[_ShaderPreset] | type[_Json]] = {
    handler.format: handler
    for handler in (_RetroArchCfg, _Ini, _EsSettingsXml, _EsGamelistXml, _FlycastMapping, _ShaderPreset, _Json)
}
