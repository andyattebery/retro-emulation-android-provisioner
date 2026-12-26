"""Readers for an Android app's preference screens and Kotlin settings code, for any Android app's scanner
(docs/topics/scanning.md#building-or-fixing-a-scanner).

A scanner gives the readers its Layout (where its source keeps classes, preference screens, values files and the
Gradle settings) and its Spec (its code files, the constants and helpers they name keys by, its secrets, its row
classes, and what the sweep reads). The readers find the preference screens from the layout's main screen through
the R.xml reference of each fragment an element opens (android:fragment or app:fragment) and each
ms_includedPrefScreen, a screen in an earlier screen folder replacing a later one's of the same name; type each
element from its class (Android's own, the master-switch library's, or a custom class read for its persist call or
for the class it extends); read the keys the code names, per getter or setter call, with their defaults where a
literal or a constant gives them; place the preferences files; and sweep the build's source files for one that
touches the storage mechanism and that the scanner neither parses nor lists. A fragment that names no screen, opened from an element that stores its own
key, is that key's editor and is read as a code file if it makes a getter or setter call. The melonDS family's
layout, build and places are in reap.scan.apps.melondsfamily.

A token that has gone, an element the readers don't know, or a call they can't read is a ScanError naming the file:
nothing is guessed and nothing is dropped silently. Line numbers go to `where`, for the report only.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, replace
from functools import lru_cache
from typing import Callable, Mapping

from reap.appdata import Alternative, Key, Place, key_item, place_item
from reap.errors import ScanError
from reap.scan.apps import kotlin
from reap.scan.apps.cpp import find
from reap.scan.tree import Tree

Reader = Callable[[str], str]

ANDROID = "{http://schemas.android.com/apk/res/android}"
APP = "{http://schemas.android.com/apk/res-auto}"

_INCLUDE = re.compile(r'\binclude\(\s*"?:([\w-]+)"?\s*\)')
_INCLUDE_CALL = re.compile(r"\binclude\s*\(")  # every include call, which _INCLUDE must read
_INCLUDE_BUILD = re.compile(r"\bincludeBuild\s*\(")  # a composite build: another build's modules, which the sweep doesn't list
_SOURCE = (".kt", ".java")

# Android's own preference elements and what each stores; a custom class (a dotted tag) is read for its persist call.
_BUILT_IN = {"SwitchPreference": "bool", "ListPreference": "enum", "SeekBarPreference": "int", "EditTextPreference": "string", "MultiSelectListPreference": "string_set"}
# A library switch (melonDS vendors it under masterswitch/, outside the folder custom classes are read from).
_LIBRARY = {"com.smp.masterswitchpreference.MasterSwitchPreference": "bool"}
_ROW = "Preference"  # opens a screen or runs an action; stores nothing
_CONTAINERS = frozenset({"PreferenceScreen", "PreferenceCategory"})
_PERSISTS = (("persistStringSet(", "picker_uri"), ("persistInt(", "int"), ("persistString(", "string"), ("persistBoolean(", "bool"))
_ANY_PERSIST = re.compile(r"\bpersist[A-Z]\w*\(")  # any persist call, typed or not: a listed row class has none
_PARENT = re.compile(r"^(?:open |abstract )?class \w+[^{]*?\)\s*:\s*(\w+)\(", re.MULTILINE)  # the class header's parent, over one line or several
_SCREEN_REF = re.compile(r"\bR\.xml\.(\w+)")
_GETTER = re.compile(r"\.get(String|Boolean|Int|Long|StringSet)\(\s*(?:\"(\w+)\"|([A-Za-z_][\w.]*))\s*,\s*(.*)$")
_SETTER = re.compile(r"\bput(String|Boolean|Int|Long|StringSet)\(\s*(?:\"(\w+)\"|([A-Za-z_][\w.]*))\s*,")
_CALL = re.compile(r"(?:\.get|\bput)(String|Boolean|Int|Long|StringSet|Float)\(")  # every getter or setter call
_RESOURCE_READ = re.compile(r"\.getString\(\s*(?:[\w.]+\.)?R\.string\.\w+")  # a string resource (context.getString(R.string.x)), not a preference

# An escape, a quote, another text's name, a place for a value, or a line break or a run of spaces: Android shows none of
# them as it is written.
_NOT_PLAIN = re.compile(r'\\|"|^@|%(?:\d+\$)?[sd]|\s\s|[^\S ]')


@dataclass(frozen=True)
class Helper:
    """A key helper a Spec names: a function taking `key: String` whose body holds `token`. Its calls record
    `kind`, with `default` fixed, or, when `default` is None, taken from the call's second argument, an
    Enum.CONST, lower-cased."""

    token: str
    kind: str
    default: str | None = None


_FUN = re.compile(r"^\s*(?:[\w<>,]+\s+)*fun\s+(?:<[^>]*>\s+)?(\w+)\(([^)]*)\)")  # a function's name and parameters; a modifier holds no space, so a line that isn't a function can't backtrack through every split of its spaces
_KEY_PARAMETER = re.compile(r"\bkey: String\b")
_EDIT = re.compile(r"\??\.edit\b")
_RECEIVER = re.compile(r"(\w+)\s*$")  # the variable a call or an .edit is on
_FUN_START = re.compile(r"^\s*(?:@\w+(?:\([^)]*\))?\s+|[\w<>,]+\s+)*fun\b|\bfun\s+(?:<[^>]*>\s+)?[\w.]+\(|\binit\s*\{|\bconstructor\(")  # where a function, an init block or a constructor starts: its modifiers (annotations too) and fun, nothing after required; or fun <name>( anywhere on the line
_CONST = re.compile(r'^[ \t]*(?:[\w@]+[ \t]+)*const val (\w+)(?:\s*:\s*\w+)?\s*=\s*(?:"([^"\\$]*)"|(true|false)|(-?\d+)L?)[ \t]*(?://.*)?$', re.MULTILINE)  # a const val whose value the source spells out: only modifiers before it, so never a commented-out one; no sum, and no string with an escape or a $template
_DECLARED = re.compile(r"\bconst val (\w+)")  # any const val, whatever its value
_NAMED = re.compile(r"^([A-Za-z_][\w.]*)\s*,?\s*\)")  # a call's last argument that is a name alone: a constant, or Class.CONSTANT
_LITERAL = re.compile(r'^(?:"((?:[^"\\]|\\.)*)"|(true|false)|(-?\d+)L?|null|emptySet\(\))\s*,?\s*\)')  # a Kotlin long's L is not part of the number; a comma may follow the last argument
# A string set the code reads is a string_set unless a screen declares the key a pick, which compatible allows.
_KINDS = {"String": "string", "Boolean": "bool", "Int": "int", "Long": "int", "StringSet": "string_set"}
_PREFS_NAME = re.compile(r'getSharedPreferences\((?:"([^"]+)"|([A-Z_][A-Z0-9_]*)), Context\.MODE_PRIVATE\)')
_OPENED = re.compile(r'(?:\bgetDefaultSharedPreferences\([^()]*\)|\bgetSharedPreferences\((?:"([^"]+)"|([A-Z_][A-Z0-9_]*)), Context\.MODE_PRIVATE\))\s*$')  # the call that opens a preferences file, with the next call chained on it
_INT = re.compile(r"^-?\d+$")


@lru_cache(maxsize=None)
def _helper_calls(names: tuple[str, ...]) -> tuple[re.Pattern[str], re.Pattern[str]]:
    """For a Spec's helpers: a call in the shape code_keys reads, and any call of one. With no helpers, neither
    matches."""
    if not names:
        never = re.compile(r"(?!)")
        return never, never
    alternatives = "|".join(names)
    return (
        re.compile(r"\b(" + alternatives + r")\(\s*(?:\"(\w+)\"|([A-Za-z_][\w.]*))\s*(?:,\s*\w+\.(\w+))?\s*\)"),
        re.compile(r"\b(" + alternatives + r")\("),
    )


@dataclass(frozen=True)
class CodeFile:
    """A Kotlin file whose getter and setter calls name keys, and the role of the preferences file they write:
    "default" (the file named after the package) or a role the scanner names another file by (melonDS's
    Spec.named_files). A class that holds two
    preference files names them in `receivers`: (Kotlin variable, role) pairs; a getter's receiver is the name
    before `.get…`, a setter's the name before the nearest preceding `.edit` in its own function. Either may be
    chained on the call that opens the file instead (`getSharedPreferences("<name>", …).getString(…)`), which names
    the file itself. `skip` names
    functions whose bodies take their keys from data (a restore loop over a backup file), not from the source:
    they aren't read for keys, each must exist, and one that names a key by a string literal or a constant is a
    scanner problem."""

    path: str
    role: str = "default"
    receivers: tuple[tuple[str, str], ...] | None = None
    skip: tuple[str, ...] = ()


@dataclass(frozen=True)
class Unread:
    """A file the sweep finds that the scanner doesn't parse, and why that is right: one path, never a pattern,
    so a file a release adds is a scanner problem and never slides under a glob."""

    path: str
    why: str


@dataclass(frozen=True, kw_only=True)
class Layout:
    """Where an app's source keeps what the readers read, each a path from the repository's root. Only `settings` is
    needed by every scanner: the rest are for the preference-screen readers. An app with no such screens leaves them out,
    but for `strings` and `values` where its scanner reads the app's texts (hakuX, whose screens are Compose)."""

    settings: str  # the Gradle settings file; the modules it includes are folders beside it
    java: str = ""  # the folder classes are read from, ending in /: a custom class or a fragment is <java><its dotted name as folders>.kt
    main_screen: str = ""  # the screen the walk starts from, by name
    screen_dirs: tuple[str, ...] = ()  # the folders a screen is looked for in, in order: the first that has it wins; the last is named when none does
    arrays: str = ""  # the values file named when a screen refers to an array no values file holds
    strings: str = ""  # the values file named when a screen refers to a string no values file holds
    values: tuple[str, ...] = ()  # every values file read, in order: a later file's string or array replaces an earlier one's


@dataclass(frozen=True, kw_only=True)
class Spec:
    """What one app's scanner tells the generic readers. A family of apps extends it with what its own readers need
    (reap.scan.apps.melondsfamily.Spec)."""

    code_files: tuple[CodeFile, ...]  # the files whose calls name keys; each key's editor fragment is read too
    constants_from: tuple[tuple[str, str | None], ...]  # (file, qualifier): const vals every code file may name a key by; a qualifier prefixes them "Qualifier."
    secrets: frozenset[str]
    helpers: tuple[tuple[str, Helper], ...] = ()  # (function name, Helper): the key helpers the readers know
    row_classes: tuple[str, ...] = ()  # custom classes (fully qualified) that show a row and store nothing; each is checked for a persist call
    built: tuple[str, ...] = ()  # source-set names the flavor and build type include (main, gitHub, gitHubProd, release, …)
    unbuilt: tuple[str, ...] = ()  # the rest, named (debug, nightly, playStore, test, androidTest, …); a set in neither list is a scanner problem
    markers: tuple[str, ...] = ()  # lower-case texts that mark a file as touching the storage mechanism; empty: no sweep
    unread: tuple[Unread, ...] = ()  # marked files the scanner doesn't parse, each with its reason
    beyond: tuple[str, ...] = ()  # storage the scanner knows exists and leaves alone, as prose

    def __post_init__(self) -> None:
        if self.markers and not self.built:
            raise ValueError("a Spec with markers without built source sets can't sweep")
        upper = [marker for marker in self.markers if marker != marker.lower()]
        if upper:  # the sweep lower-cases the text, so such a marker would never match
            raise ValueError(f"a marker must be lower case: {', '.join(upper)}")
        both = sorted(set(self.built) & set(self.unbuilt))
        if both:  # the sweep would skip it as unbuilt
            raise ValueError(f"a source set is both built and unbuilt: {', '.join(both)}")


# --- reading the source ------------------------------------------------------------------------------


def xml(text: str, file: str) -> ET.Element:
    try:
        return ET.fromstring(text)
    except ET.ParseError as exc:
        raise ScanError(f"{file}: not well-formed XML ({exc})") from exc


def resource_text(value: str | None) -> str:
    """A resource string as Android shows it: the XML text with its escaped quotes unescaped."""
    return (value or "").strip().replace("\\'", "'").replace('\\"', '"')


class Resources:
    """The strings and string arrays the screens refer to, from the layout's values files. A later file's array
    replaces an earlier one's of the same name (melonDS's values-v29 theme labels win over values')."""

    def __init__(self, read: Reader, *, layout: Layout) -> None:
        self.layout = layout
        self.strings: dict[str, str] = {}
        self.arrays: dict[str, list[str]] = {}
        for path in layout.values:
            root = xml(read(path), path)
            for element in root.findall("string"):
                self.strings[element.get("name", "")] = resource_text(element.text)
            for element in root.findall("string-array"):
                self.arrays[element.get("name", "")] = [resource_text(item.text) for item in element.findall("item")]

    def string(self, ref: str, file: str) -> str:
        if not ref.startswith("@string/"):
            raise ScanError(f"{file}: {ref!r} isn't a @string reference")
        name = ref[len("@string/") :]
        if name not in self.strings:
            raise ScanError(f"{self.layout.strings}: no string {name}, which {file} refers to")
        return self.strings[name]

    def array(self, ref: str | None, file: str, key: str) -> list[str]:
        if ref is None or not ref.startswith("@array/"):
            raise ScanError(f"{file}: {key} has no @array reference for its entries")
        name = ref[len("@array/") :]
        if name not in self.arrays:
            raise ScanError(f"{self.layout.arrays}: no array {name}, which {file} refers to for {key}")
        return [self.string(item, file) if item.startswith("@string/") else item for item in self.arrays[name]]


def shown_text(texts: Resources, xml: str, name: str, path: str) -> str:
    """The app's text `name`, which the file at `path` shows, where the app shows it as it is written. `xml` is the layout's
    strings file, which has to write it."""
    text = texts.string(f"@string/{name}", path)
    written = re.search(rf'<string [^<>]*\bname="{name}"[^<>]*>([^<]*</string>)?', xml)
    if _NOT_PLAIN.search(text) or written is None or written[1] is None:
        at = f"{texts.layout.strings}:{kotlin.line(xml, written.start())}" if written else texts.layout.strings
        raise ScanError(f"{at}: {name} is a text this scanner doesn't read: {text}")
    return text


def shown(read: Reader, lines: tuple[tuple[str, str, str], ...]) -> str:
    """Where a fact's first line is, once every one of its lines is there, whole."""
    found: list[str] = []
    for path, line, what in lines:
        number = next((number for number, text in enumerate(read(path).splitlines(), 1) if text.strip() == line), None)
        if number is None:
            raise ScanError(f"{path}: {what} no longer has the line {line!r}")
        found.append(f"{path}:{number}")
    return found[0]


# --- screens -----------------------------------------------------------------------------------------


def read_screen(read: Reader, name: str, *, layout: Layout) -> tuple[str, str]:
    for folder in layout.screen_dirs:
        path = f"{folder}{name}.xml"
        try:
            return path, read(path)
        except ScanError:
            continue
    raise ScanError(f"{layout.screen_dirs[-1]}{name}.xml: no such screen")


def screens(read: Reader, rows: tuple[str, ...] = (), *, layout: Layout) -> tuple[dict[str, tuple[str, str]], list[str]]:
    """Every preference screen, from the layout's main screen through each fragment an element opens
    (android:fragment or app:fragment) and its R.xml reference, and each included screen: name -> (path, text). And
    the editors: a
    fragment that names no screen, opened from an element that stores its own key, is that key's editor, read as
    a code file, if it makes at least one getter or setter call. Any other fragment that names no screen is a
    scanner problem, unless the element that names it also includes a screen (a master switch's fragment shows
    the included screen)."""
    if not layout.main_screen or not layout.screen_dirs:
        raise ScanError("this scanner's Layout names no main screen or no folder of preference screens")
    found: dict[str, tuple[str, str]] = {}
    editors: list[str] = []
    pending = [layout.main_screen]
    while pending:
        name = pending.pop(0)
        if name in found:
            continue
        path, text = read_screen(read, name, layout=layout)
        found[name] = (path, text)
        for element in xml(text, path).iter():
            included = element.get(APP + "ms_includedPrefScreen")
            if included is not None:
                if not included.startswith("xml/"):
                    raise ScanError(f"{path}: ms_includedPrefScreen {included!r} isn't xml/<screen>")
                pending.append(included[len("xml/") :])
            fragment = element.get(ANDROID + "fragment") or element.get(APP + "fragment")
            if fragment:
                fragment_path = layout.java + fragment.replace(".", "/") + ".kt"
                fragment_text = read(fragment_path)
                refs = _SCREEN_REF.findall(fragment_text)
                if not refs and included is None:
                    if not element.get(ANDROID + "key") or kind(element.tag, read, {}, path, rows, layout=layout) is None or not _CALL.search(fragment_text):
                        raise ScanError(f"{fragment_path}: {fragment} names no R.xml screen")
                    if fragment_path not in editors:
                        editors.append(fragment_path)
                pending.extend(refs)
    return found, editors


def kind(tag: str, read: Reader, custom: dict[str, str], file: str, rows: tuple[str, ...] = (), *, layout: Layout) -> str | None:
    """What a preference element stores: None for a plain row, a container, or a custom class the Spec lists as a
    row. Any other custom class is read for its persist call, or for the class it extends."""
    if tag in _CONTAINERS or tag == _ROW:
        return None
    if tag in rows:  # a custom class the Spec lists as a row: shown, not stored, and checked to persist nothing
        text = read(layout.java + tag.replace(".", "/") + ".kt")
        if _ANY_PERSIST.search(text):
            raise ScanError(f"{file}: {tag} is listed as a row that stores nothing, but it persists a value")
        return None
    if tag in _BUILT_IN:
        return _BUILT_IN[tag]
    if tag in _LIBRARY:
        return _LIBRARY[tag]
    if "." not in tag:
        raise ScanError(f"{file}: a {tag} element, which this scanner doesn't know")
    if tag not in custom:
        custom[tag] = custom_kind(tag, read, set(), file, layout=layout)
    return custom[tag]


def custom_kind(class_name: str, read: Reader, seen: set[str], screen: str, *, layout: Layout) -> str:
    path = layout.java + class_name.replace(".", "/") + ".kt"
    text = read(path)
    for token, stored in _PERSISTS:
        if token in text:
            return stored
    match = _PARENT.search(text)
    parent = match.group(1) if match else None
    if parent in _BUILT_IN:
        return _BUILT_IN[parent]
    if parent is None or parent == _ROW or parent in seen:
        raise ScanError(f"{screen}: {class_name} ({path}) persists nothing this scanner knows")
    seen.add(parent)
    return custom_kind(class_name.rsplit(".", 1)[0] + "." + parent, read, seen, screen, layout=layout)


def screen_keys(
    read: Reader, found: dict[str, tuple[str, str]], resources: Resources, prefs: str, keys: list[Key], where: dict[str, str], secrets: frozenset[str], rows: tuple[str, ...] = (), *, layout: Layout
) -> dict[str, tuple[str, ET.Element]]:
    """Every key a screen declares, with its type, default, values, labels and title. Returns each key's file
    and element, for the places that read a screen's attributes."""
    elements: dict[str, tuple[str, ET.Element]] = {}
    custom: dict[str, str] = {}
    for path, text in found.values():
        lines = text.splitlines()
        for element in xml(text, path).iter():
            key = element.get(ANDROID + "key")
            if element.get(ANDROID + "persistent") == "false":  # shown, not stored
                if element.get(ANDROID + "defaultValue") is not None:
                    raise ScanError(f"{path}: {key} isn't persistent but has a default, which this scanner can't place")
                continue
            stored = kind(element.tag, read, custom, path, rows, layout=layout)
            if stored == "string_set" and (element.get(ANDROID + "entries") is not None or element.get(ANDROID + "entryValues") is not None):
                raise ScanError(f"{path}: {key} is a MultiSelectListPreference with entry values, which this scanner doesn't record")
            if stored == "enum" and element.get(ANDROID + "entries") is None and element.get(ANDROID + "entryValues") is None:
                stored = "string"  # a list whose entries are set in code: a string with no values
            if stored is None:
                if (element.tag == _ROW or element.tag in rows) and element.get(ANDROID + "defaultValue") is not None:
                    raise ScanError(f"{path}: {key} is a plain Preference with a default, which this scanner can't type")
                continue
            if not key:
                raise ScanError(f"{path}: a {element.tag} has no android:key")
            if key in elements:
                raise ScanError(f"{path}: {key} is declared on two screens")
            number = find(lines, f'android:key="{key}"', path, "the screen")
            default = element.get(ANDROID + "defaultValue")
            title = element.get(ANDROID + "title")
            values = None
            if stored == "enum":
                entry_values = resources.array(element.get(ANDROID + "entryValues"), path, key)
                entries = resources.array(element.get(ANDROID + "entries"), path, key)
                if len(entry_values) != len(entries):
                    raise ScanError(f"{path}: {key} has {len(entry_values)} values and {len(entries)} labels")
                if default is not None and default not in entry_values:
                    raise ScanError(f"{path}: {key}'s default {default!r} isn't one of its values")
                values = tuple(zip(entry_values, entries))
            elif stored == "bool" and default not in (None, "true", "false"):
                raise ScanError(f"{path}: {key}'s default {default!r} isn't true or false")
            elif stored == "int" and default is not None and not _INT.match(default):
                raise ScanError(f"{path}: {key}'s default {default!r} isn't a whole number")
            elif stored == "picker_uri" and default is not None:
                raise ScanError(f"{path}: {key} is a pick, which has no default")
            elif stored == "string_set" and default is not None:
                raise ScanError(f"{path}: {key} is a MultiSelectListPreference with a default, which this scanner doesn't record")
            label = resources.string(title, path) if title else None
            keys.append(Key(prefs, (key,), stored, default, values=values, label=label, secret=key in secrets))
            where[key_item(prefs, (key,))] = f"{path}:{number}"
            elements[key] = (path, element)
    if not elements:
        raise ScanError(f"{layout.screen_dirs[-1]}: no screen declares a key")
    return elements


# --- keys the code names -------------------------------------------------------------------------------


def constants(text: str) -> dict[str, str]:
    """The string constants of a file: what a key or a preferences file can be named by."""
    return {name: value for name, (value, string) in _spelled_out(text).items() if string}


def constant_values(text: str) -> dict[str, str]:
    """The string, bool and number constants of a file, as text: what a getter's default can be named by."""
    return {name: value for name, (value, _string) in _spelled_out(text).items()}


def _spelled_out(text: str) -> dict[str, tuple[str, bool]]:
    """Each const val whose value the source spells out, with whether it is a string. A name the file sets to two
    values (in two objects) is left out, since this can't tell whose is meant: a key named by it is a scanner problem,
    and a default named by it is none."""
    found: dict[str, set[tuple[str, bool]]] = {}
    for name, string, flag, number in _CONST.findall(text):
        found.setdefault(name, set()).add((flag or number or string, not (flag or number)))
    return {name: values.pop() for name, values in found.items() if len(values) == 1}


def argument(line: str, start: int) -> str:
    """A call's first argument: the text from its ( to the first top-level comma, or the rest of the line."""
    depth = 0
    for index in range(start, len(line)):
        char = line[index]
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        elif char == "," and depth == 0:
            return line[start:index].strip()
    return line[start:].strip()


def literal(rest: str, values: Mapping[str, str] | None = None) -> str | None:
    """A getter's default where it is a literal, or a constant `values` holds; None for null, an empty set, or a
    computed value. `rest` runs from the default to the end of the line, but only a default closed by the call's own )
    counts, so a later call on the line never becomes this one's default."""
    match = _LITERAL.match(rest.strip())
    if match is None:
        named = _NAMED.match(rest.strip())
        return (values or {}).get(named[1]) if named else None
    if match.group(1) is not None:
        return match.group(1).replace('\\"', '"')
    return match.group(2) or match.group(3)


def compatible(screen: str, code: str) -> bool:
    return screen == code or (screen, code) in {("enum", "string"), ("picker_uri", "string_set")}


def code_keys(read: Reader, spec: Spec, files: dict[str, str], editors: list[str], screen_kinds: dict[str, str], keys: list[Key], where: dict[str, str]) -> None:
    """The keys the code reads or writes by name, in the Spec's code files and each key's editor fragment (which
    writes the default file). Those no screen declares join the keys, with their type from the getter or setter
    and their first default that is a literal or a constant the Spec's files hold; those a screen declares must agree
    with it in type. A screen key's default comes from the screen, or from the code where the screen gives none. A
    constant the code file declares is its own, never another file's of the same name. Every getter or setter call is
    read on its own, its arguments joined when they run over several lines; one whose key isn't a string literal
    or a constant, or one for a Float, is a scanner problem; a getString of a string resource (R.string.x) is not a
    preference read and is passed over. A function whose parameters take a key and whose body reads a preference
    is a key helper: one the Spec's helpers name is read at its call sites in the file that defines it, once its
    body holds its token, and its calls record its rule's type and default, fixed or taken from the call's
    Enum.CONST (in the melonDS family, readScore's int 0; getEnumPreference's string, the constant's lower-cased
    name). A call whose arguments don't fit its rule, or one in a file that doesn't define that helper with its
    token, is a scanner problem, as is a known helper without its token or any other helper. A CodeFile's `skip` functions aren't read for keys. A skipped or helper
    body takes its keys from data or from its caller, so a getter, setter or helper call in it whose key is a string
    literal or a constant is a scanner problem. A CodeFile with `receivers` routes each call to a preferences file
    by the variable it is called on."""
    prefs = files["default"]
    helpers = dict(spec.helpers)
    helper_call, any_helper_call = _helper_calls(tuple(helpers))
    shared: dict[str, str] = {}
    shared_values: dict[str, str] = {}
    for path, qualifier in spec.constants_from:
        prefix, text = f"{qualifier}." if qualifier else "", read(path)
        shared.update({prefix + name: value for name, value in constants(text).items()})
        shared_values.update({prefix + name: value for name, value in constant_values(text).items()})
    found: dict[tuple[str, str], list] = {}  # (file, key) -> [kind, default, where]
    sources = tuple(spec.code_files) + tuple(CodeFile(editor) for editor in editors)
    for code in sources:
        text = read(code.path)
        own = set(_DECLARED.findall(text))  # a name this file declares is never another file's, even where its value isn't spelled out
        names = {**{name: value for name, value in shared.items() if name not in own}, **constants(text)}
        values = {**{name: value for name, value in shared_values.items() if name not in own}, **constant_values(text)}
        lines = text.splitlines()
        skipped: set[str] = set()
        defined: set[str] = set()  # the known helpers this file defines with their token
        called: dict[str, int] = {}  # each known helper this file calls, at its first call's line
        index = 0
        while index < len(lines):
            line = lines[index]
            number = index + 1
            function = _FUN.match(line)
            if function and (function.group(1) in code.skip or _KEY_PARAMETER.search(function.group(2))):  # only these bodies are used
                name = function.group(1)
                end = _body_end(lines, index, code.path, name)
                if name in code.skip:
                    skipped.add(name)
                    _no_named_key(lines, index + 1, end, code.path, names, f"{name} is skipped", helper_call, any_helper_call)
                    index = end
                    continue
                body = "\n".join(lines[index + 1 : end])
                if _CALL.search(body):
                    if name not in helpers:
                        raise ScanError(f"{code.path}:{number}: {name} takes a key and reads a preference with it, a key helper this scanner can't read")
                    if helpers[name].token not in body:
                        raise ScanError(f"{code.path}:{number}: {name} no longer reads {helpers[name].token}, so this scanner can't read its calls")
                    defined.add(name)
                    _no_named_key(lines, index + 1, end, code.path, names, f"{name} is a key helper", helper_call, any_helper_call)
                    index = end
                    continue
            if _CALL.search(line) or any_helper_call.search(line):
                line, consumed = _whole_call(lines, index, code.path)
            else:
                consumed = 1
            for call in _CALL.finditer(line):
                if call.group(1) == "Float":
                    name = call.group(0).lstrip(".").rstrip("(")
                    raise ScanError(f"{code.path}:{number}: {name} names {argument(line, call.end())}, a Float key, which this scanner doesn't type")
                if call.group(1) == "String" and _RESOURCE_READ.match(line, call.start()):
                    continue
                match = _GETTER.match(line, call.start()) or _SETTER.match(line, call.start())
                if match is None:
                    raise ScanError(f"{code.path}:{number}: the key is {argument(line, call.end())}, which isn't a string literal or constant this scanner reads")
                file = _route(code, files, lines, index, line, call.start(), call.group(0).startswith("."))
                key = _resolve(names, match.group(2), match.group(3), code.path, number)
                _record(found, keys, prefs, screen_kinds, code.path, number, file, _KINDS[match.group(1)], key, literal(match.group(4), values) if match.re is _GETTER else None)
            for call in any_helper_call.finditer(line):
                match = helper_call.match(line, call.start())
                if match is None:
                    raise ScanError(f"{code.path}:{number}: the key is {argument(line, call.end())}, which isn't a string literal or constant this scanner reads")
                helper = helpers[match.group(1)]
                called.setdefault(match.group(1), number)
                if (helper.default is None) != (match.group(4) is not None):
                    raise ScanError(f"{code.path}:{number}: {match.group(1)} is called with {'two arguments, not the one' if match.group(4) else 'one argument, not the two'} its rule reads")
                file = _route(code, files, lines, index, line, call.start(), True)
                key = _resolve(names, match.group(2), match.group(3), code.path, number)
                _record(found, keys, prefs, screen_kinds, code.path, number, file, helper.kind, key, helper.default if helper.default is not None else match.group(4).lower())
            index += consumed
        for name in code.skip:
            if name not in skipped:
                raise ScanError(f"{code.path}: no function {name} to skip")
        for name, number in called.items():
            if name not in defined:
                raise ScanError(f"{code.path}:{number}: {name} is called here, but this file defines no {name} this scanner reads")
    for (file, key), (stored, default, at) in found.items():
        keys.append(Key(file, (key,), stored, default, secret=key in spec.secrets))
        where[key_item(file, (key,))] = at


def _no_named_key(
    lines: list[str], start: int, end: int, path: str, names: dict[str, str], what: str, helper_call: re.Pattern[str], any_helper_call: re.Pattern[str]
) -> None:
    """A body code_keys doesn't read for keys (lines[start:end]) names none: a getter, setter or helper call
    in it whose key is a string literal, or a constant `names` resolves, is a scanner problem, since the scan would
    drop it. Calls are joined over lines as code_keys joins them. A key the body computes or takes from its caller
    (a restore loop's key, a cursor's column, a helper's parameter) stays allowed, and a Float call, which has no
    getter or setter shape here, is left alone."""
    index = start
    while index < end:
        if not (_CALL.search(lines[index]) or any_helper_call.search(lines[index])):
            index += 1
            continue
        text, used = _whole_call(lines, index, path)
        matches = [_GETTER.match(text, call.start()) or _SETTER.match(text, call.start()) for call in _CALL.finditer(text)]
        matches += [helper_call.match(text, call.start()) for call in any_helper_call.finditer(text)]
        for match in matches:
            if match is None:
                continue
            key = match.group(2) or names.get(match.group(3) or "")
            if key is not None:
                raise ScanError(f"{path}:{index + 1}: {what}, but it names the key {key!r}")
        index += used


def _body_end(lines: list[str], start: int, path: str, name: str) -> int:
    """The index after a function's body. A body in braces ends at the first later non-blank line indented no
    deeper than its signature, which must begin with } (a comment may follow it); braces inside strings and
    comments are never counted. A } line that opens a brace again (} else {, } catch (…) {, }.also {) continues
    the body. A signature line that leaves no brace open (an expression body, or braces that close on that line)
    is that line alone. A body that dedents to something other than a }, or never dedents, is a scanner problem,
    never a skip into the next function or to the end of the file; so is indentation that mixes tabs and spaces,
    whose depths can't be compared."""
    signature = lines[start]
    if signature.count("{") <= signature.count("}"):
        return start + 1
    indent = signature[: len(signature) - len(signature.lstrip())]
    for index in range(start + 1, len(lines)):
        text = lines[index]
        if not text.strip():
            continue
        lead = text[: len(text) - len(text.lstrip())]
        if not (lead.startswith(indent) or indent.startswith(lead)):
            raise ScanError(f"{path}:{start + 1}: the indentation around {name} mixes tabs and spaces, which this scanner can't follow")
        if len(lead) <= len(indent):
            rest = text.lstrip()
            if rest.startswith("}") and "{" not in rest:
                return index + 1
            if not rest.startswith("}"):
                break
    raise ScanError(f"{path}:{start + 1}: {name}'s body never closes: no }} at its signature's indent")


def _whole_call(lines: list[str], start: int, path: str) -> tuple[str, int]:
    """The line at `start` with the following lines joined on, while a call's parentheses are still open: a
    getter whose arguments continue on the next lines reads as one call. Returns the text and the lines used."""
    text = lines[start]
    used = 1
    while text.count("(") > text.count(")"):
        if start + used >= len(lines) or used > 12:
            raise ScanError(f"{path}:{start + 1}: a call that never closes")
        text = text + " " + lines[start + used].strip()
        used += 1
    return text, used


def _resolve(names: dict[str, str], quoted: str | None, identifier: str | None, path: str, number: int) -> str:
    """A call's key: the quoted literal, or the constant the identifier names (a bare name, or Class.NAME through
    a qualifier in Spec.constants_from)."""
    key = quoted or names.get(identifier or "")
    if key is None:
        raise ScanError(f"{path}:{number}: the key is {identifier}, which isn't a string literal or constant this scanner reads")
    return key


def _route(code: CodeFile, files: dict[str, str], lines: list[str], index: int, line: str, start: int, getter: bool) -> str:
    """The preferences file a call writes: the CodeFile's role, or, where it names receivers, the role of the
    variable the call is on (a getter's receiver precedes it; a setter's is the nearest preceding .edit in its
    own function: the look back stops where its function, init block or constructor starts), or the file opened by
    the call it is chained on, which may end on an earlier line."""
    if code.receivers is None:
        return files[code.role]
    if getter:
        return _receiver(code, files, lines, index, line[:start], "a preference read on {}, which this scanner doesn't route to a file", index)
    text = line[:start]
    for at in range(index, -1, -1):
        if at < index:
            text = lines[at]
        edits = list(_EDIT.finditer(text))
        if edits:
            return _receiver(code, files, lines, at, text[: edits[-1].start()], "a preference write through {}.edit, which this scanner doesn't route to a file", index)
        if _FUN_START.search(text):
            break
    raise ScanError(f"{code.path}:{index + 1}: a preference write with no .edit before it, which this scanner can't route to a file")


def _receiver(code: CodeFile, files: dict[str, str], lines: list[str], at: int, before: str, problem: str, index: int) -> str:
    """The preferences file of what a call or an .edit is on: `before` is the text before it on its line, `at`. With
    nothing before it there, the line above is what it is chained on."""
    if not before.strip() and at > 0:
        before = lines[at - 1]
    opened = _OPENED.search(before)
    if opened:
        text = "\n".join(lines)
        name = opened.group(1) or constants(text).get(opened.group(2) or "")
        file = f"{name}.xml" if opened.group(1) or opened.group(2) else files["default"]
        if file not in files.values():
            raise ScanError(f"{code.path}:{index + 1}: a preference call on {file}, which isn't a preferences file this scanner names")
        return file
    match = _RECEIVER.search(before)
    receiver = match.group(1) if match else None
    roles = dict(code.receivers or ())
    if receiver not in roles:
        raise ScanError(f"{code.path}:{index + 1}: {problem.format(receiver or 'something')}")
    return files[roles[receiver]]


def _record(found: dict, keys: list[Key], prefs: str, screen_kinds: dict[str, str], path: str, number: int, file: str, stored: str, key: str, default: str | None) -> None:
    """One call's key: a screen key's type is checked and its default filled; any other key joins `found`."""
    if file == prefs and key in screen_kinds:
        if not compatible(screen_kinds[key], stored):
            raise ScanError(f"{path}:{number}: {key} is read as {stored}, but its screen stores {screen_kinds[key]}")
        if default is not None:
            fill_default(keys, prefs, key, default)
        return
    entry = found.setdefault((file, key), [stored, None, f"{path}:{number}"])
    if entry[0] != stored:
        raise ScanError(f"{path}:{number}: {key} is read as {stored} and elsewhere as {entry[0]}")
    if entry[1] is None and default is not None:
        entry[1] = default


def fill_default(keys: list[Key], prefs: str, name: str, default: str) -> None:
    """A screen key with no android:defaultValue takes the code's default (firmware_settings_colour's 0)."""
    for index, key in enumerate(keys):
        if key.file == prefs and key.key == (name,) and key.default is None and key.type not in ("picker_uri", "string_set"):
            keys[index] = replace(key, default=default)
            return


def sweep(tree: Tree, spec: Spec, parsed: set[str], opened: set[str], *, layout: Layout) -> None:
    """Every Kotlin and Java file in a built source set of every module the build includes, whose text holds a
    marker, is parsed or listed as unread; anything else is a scanner problem naming the file and the line of its
    first marker. A file in `opened` is read only for the call that opens its preferences file, so a getter or setter
    in it is a scanner problem naming the line of the first one, listed as unread or not. Every such file goes into
    one ScanError, a line each. The build is checked first, and its first problem is the error alone: an
    includeBuild (a composite build), an include the sweep can't read (it reads one module per include(":module")
    call), no include, an included module with no source set, or a source set the Spec names neither way, so no
    module goes unswept. An unread path the commit lacks is ignored, so a Spec written for a newer release still
    scans the reviewed one. The modules are folders beside the layout's settings file."""
    settings = tree.read(layout.settings)
    base = layout.settings.rpartition("/")[0]
    beside = f"{base}/" if base else ""
    if _INCLUDE_BUILD.search(settings):
        raise ScanError(f"{layout.settings}: includeBuild is a composite build this scanner can't sweep")
    modules = _INCLUDE.findall(settings)
    if len(_INCLUDE_CALL.findall(settings)) != len(modules):
        raise ScanError(f"{layout.settings}: an include the scanner can't read (one module per include(\":module\") call)")
    if not modules:
        raise ScanError(f"{layout.settings}: no include(\":module\") line")
    paths = tree.paths()
    built: list[str] = []  # each built set's folder, <module>/src/<set>/
    for module in modules:
        root = f"{beside}{module}/src/"
        sets = sorted({path[len(root) :].split("/", 1)[0] for path in paths if path.startswith(root) and "/" in path[len(root) :]})
        if not sets:
            raise ScanError(f"{root} has no source set at this commit")
        for name in sets:
            if name in spec.unbuilt:
                continue
            if name not in spec.built:
                raise ScanError(f"{root}{name} is a source set this scanner names neither as built nor as unbuilt")
            built.append(f"{root}{name}/")
    folders = tuple(built)
    listed = {entry.path for entry in spec.unread}
    unlisted: list[tuple[str, int, str]] = []  # (path, its first marked line, the marker there)
    getters: list[tuple[str, int]] = []  # (path, the line of its first getter or setter)
    unknown = [
        path for path in paths
        if path.startswith(folders) and path.endswith(_SOURCE) and path not in parsed and (path not in listed or path in opened)
    ]
    tree.fetch(unknown)  # only what the loop reads, in one go: an app's repository can hold hundreds of megabytes
    for path in unknown:
        lines = tree.read(path).splitlines()
        marked = next(((number, marker) for number, line in enumerate(lines, 1) for marker in spec.markers if marker in line.lower()), None)
        if marked is None:
            continue
        if path not in opened:
            unlisted.append((path, *marked))
            continue
        call = next((number for number, line in enumerate(lines, 1) if _CALL.search(line)), None)
        if call is not None:
            getters.append((path, call))
    problems: list[str] = []
    if unlisted:
        markers = " or ".join(marker for marker in spec.markers if marker in {found for _path, _number, found in unlisted})
        if len(unlisted) == 1:
            path, number, _marker = unlisted[0]
            problems.append(f"{path}:{number} touches {markers}, and the scanner neither parses it nor lists it as unread")
        else:
            problems.append(f"{len(unlisted)} files touch {markers}, and the scanner neither parses them nor lists them as unread:")
            problems += [f"  {path}:{number}" for path, number, _marker in unlisted]
    if len(getters) == 1:
        problems.append(f"{getters[0][0]}:{getters[0][1]} holds a preferences getter or setter the scanner doesn't read")
    elif getters:
        problems.append(f"{len(getters)} files hold a preferences getter or setter the scanner doesn't read:")
        problems += [f"  {path}:{number}" for path, number in getters]
    if problems:
        raise ScanError("\n".join(problems))


# --- preferences files -------------------------------------------------------------------------------


def default_preferences_file(read: Reader, module_path: str, prefs: str, places: dict[str, Place], where: dict[str, str]) -> None:
    """The default SharedPreferences file, named after the package, where a module opens it. Private: adb can't read
    or write it."""
    module = read(module_path).splitlines()
    line = find(module, "PreferenceManager.getDefaultSharedPreferences(context)", module_path, "the preferences provider")
    places[prefs] = Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{prefs}"),))
    where[place_item(prefs)] = f"{module_path}:{line}"


def named_preferences_file(read: Reader, module_path: str, places: dict[str, Place], where: dict[str, str]) -> str:
    """A second SharedPreferences file, named where a module opens it with getSharedPreferences, by a string or
    by a constant of that file. Returns its name."""
    text = read(module_path)
    names = constants(text)
    for number, line in enumerate(text.splitlines(), 1):
        match = _PREFS_NAME.search(line)
        if match:
            name = match.group(1) or names.get(match.group(2) or "")
            if name is None:
                raise ScanError(f"{module_path}:{number}: the preferences file is named by {match.group(2)}, which isn't a string constant this scanner reads")
            name = f"{name}.xml"
            places[name] = Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{name}"),))
            where[place_item(name)] = f"{module_path}:{number}"
            return name
    raise ScanError(f'{module_path}: no getSharedPreferences("…", Context.MODE_PRIVATE)')
