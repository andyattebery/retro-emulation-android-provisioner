"""Readers for an Android app's preference screens and Kotlin settings code, shared by the scanners of
melonDS-android and its forks (docs/topics/scanning.md#building-or-fixing-a-scanner).

A scanner describes its app in a Spec (source, flavor, named preference files, code files, the tokens its places
rest on, its BIOS places, its secrets) and calls scan(spec, tree). The readers find the preference screens from
pref_main.xml through the R.xml reference of each fragment an element opens (android:fragment or app:fragment) and
each ms_includedPrefScreen, a gitHub-flavor file replacing main's of the same name; type each element from its class
(Android's own, the master-switch library's, or a custom class read for its persist call or for the class it
extends); read the keys the code names, per getter or setter call, with their literal defaults; and read the
places from the tokens the Spec names: the ROM folder, saves and save states, the BIOS folders and what each must
hold, the preference files. A fragment that names no screen, opened from an element that stores its own key, is
that key's editor and is read as a code file if it makes a getter or setter call.

A token that has gone, an element the readers don't know, or a call they can't read is a ScanError naming the file:
nothing is guessed and nothing is dropped silently. Line numbers go to `where`, for the report only.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Callable

from reap.appdata import Alternative, BiosFile, Build, Condition, Facts, Input, Key, Mover, Place, Scan, key_item, place_item
from reap.errors import ScanError
from reap.scan.apps.cpp import find
from reap.scan.tree import Tree

Reader = Callable[[str], str]

# The tree melonDS-android and its forks share: the namespace stays me.magnum.melonds in both.
JAVA = "app/src/main/java/"
PKG = JAVA + "me/magnum/melonds/"
APP_CONFIG = "buildSrc/src/main/kotlin/AppConfig.kt"
GRADLE = "app/build.gradle.kts"
WORKFLOW = ".github/workflows/release.yaml"
SETTINGS = "settings.gradle.kts"
_INCLUDE = re.compile(r'\binclude\(\s*"?:([\w-]+)"?\s*\)')
_INCLUDE_CALL = re.compile(r"\binclude\s*\(")  # every include call, which _INCLUDE must read
_INCLUDE_BUILD = re.compile(r"\bincludeBuild\s*\(")  # a composite build: another build's modules, which the sweep doesn't list
_SOURCE = (".kt", ".java")
MAIN_SCREEN = "pref_main"
SCREEN_DIRS = ("app/src/gitHub/res/xml/", "app/src/main/res/xml/")  # a gitHub file replaces main's of the same name
ARRAYS = "app/src/main/res/values/arrays.xml"
STRINGS = "app/src/main/res/values/strings.xml"
THEME_STRINGS = "app/src/main/res/values/strings_theme.xml"
THEME_STRINGS_V29 = "app/src/main/res/values-v29/strings_theme.xml"  # wins: reap's devices are SDK 29 or later
REPOSITORY = PKG + "impl/SharedPreferencesSettingsRepository.kt"
APP_MODULE = PKG + "di/AppModule.kt"
GITHUB_MODULE = "app/src/gitHubProd/java/me/magnum/melonds/di/GitHubProdModule.kt"
UPDATES = "app/src/gitHubProd/java/me/magnum/melonds/github/repositories/GitHubProdUpdatesRepository.kt"
GITHUB_CONSTANTS = "app/src/gitHub/java/me/magnum/melonds/github/GitHubConstants.kt"
RA_AUTH = PKG + "common/retroachievements/AndroidRAUserAuthStore.kt"
RA_REPOSITORY = PKG + "impl/AndroidRetroAchievementsRepository.kt"
MIGRATOR = PKG + "migrations/Migrator.kt"
PICKER_CONTRACT = PKG + "common/contracts/DirectoryPickerContract.kt"
PERMISSIONS = PKG + "common/UriPermissionManager.kt"
PREFERENCE_HELPER = PKG + "ui/settings/PreferenceFragmentHelper.kt"
ROM_LIST = PKG + "ui/romlist/RomListViewModel.kt"
ROMS_REPOSITORY = PKG + "impl/FileSystemRomsRepository.kt"
SRAM = PKG + "impl/emulator/SramProvider.kt"
VERIFIER = PKG + "impl/FileSystemConfigurationDirectoryVerifier.kt"
BIOS_PICKER = PKG + "ui/settings/preferences/BiosDirectoryPickerPreference.kt"
INPUT_PROCESSOR = PKG + "ui/emulator/input/InputProcessor.kt"
BACKUP_MANAGER = PKG + "impl/SettingsBackupManager.kt"

ANDROID = "{http://schemas.android.com/apk/res/android}"
APP = "{http://schemas.android.com/apk/res-auto}"

# Android's own preference elements and what each stores; a custom class (a dotted tag) is read for its persist call.
_BUILT_IN = {"SwitchPreference": "bool", "ListPreference": "enum", "SeekBarPreference": "int", "EditTextPreference": "string", "MultiSelectListPreference": "string_set"}
# A library switch, vendored under masterswitch/ (outside app/src/main/java, where custom classes are read).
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


@dataclass(frozen=True)
class Helper:
    """A key helper the readers know: a function taking `key: String` whose body holds `token`. Its calls record
    `kind`, with `default` fixed, or, when `default` is None, taken from the call's second argument, an
    Enum.CONST, lower-cased."""

    token: str
    kind: str
    default: str | None = None


KNOWN_HELPERS = {
    "getEnumPreference": Helper("getString(key, default.name.lowercase())", "string"),
    "readScore": Helper("getLong(key, 0L)", "int", "0"),  # a Long read with an Int fallback the store migrates on read
}
_FUN = re.compile(r"^\s*(?:[\w<>,]+\s+)*fun\s+(?:<[^>]*>\s+)?(\w+)\(([^)]*)\)")  # a function's name and parameters; a modifier holds no space, so a line that isn't a function can't backtrack through every split of its spaces
_KEY_PARAMETER = re.compile(r"\bkey: String\b")
_HELPER_CALL = re.compile(r"\b(" + "|".join(KNOWN_HELPERS) + r")\(\s*(?:\"(\w+)\"|([A-Za-z_][\w.]*))\s*(?:,\s*\w+\.(\w+))?\s*\)")
_ANY_HELPER_CALL = re.compile(r"\b(" + "|".join(KNOWN_HELPERS) + r")\(")
_EDIT_RECEIVER = re.compile(r"(\w+)\.edit\b")
_FUN_START = re.compile(r"^\s*(?:@\w+(?:\([^)]*\))?\s+|[\w<>,]+\s+)*fun\b|\bfun\s+(?:<[^>]*>\s+)?[\w.]+\(|\binit\s*\{|\bconstructor\(")  # where a function, an init block or a constructor starts: its modifiers (annotations too) and fun, nothing after required; or fun <name>( anywhere on the line
_STRING_CONST = re.compile(r'\bconst val (\w+) =\s*"([^"]*)"')
_INT_CONST = re.compile(r"\bconst val (\w+) = (\w+)\s*$", re.MULTILINE)
_LITERAL = re.compile(r'^(?:"((?:[^"\\]|\\.)*)"|(true|false)|(-?\d+)L?|null|emptySet\(\))\s*\)')  # a Kotlin long's L is not part of the number
# A string set the code reads is a string_set unless a screen declares the key a pick, which compatible allows.
_KINDS = {"String": "string", "Boolean": "bool", "Int": "int", "Long": "int", "StringSet": "string_set"}
_APP_ID = re.compile(r'^\s*applicationId = "([^"]+)"\s*$')
_TARGET = re.compile(r"^\s*targetSdk = (?:AppConfig\.(\w+)|(\d+))\s*$")
_VERSION = re.compile(r'\bconst val versionName = "([^"]+)"')
_ASSEMBLE = re.compile(r":app:assemble(\w+)Release\b")
_RELEASED_BLOCK = re.compile(r'^\s*(?:create\("(?:gitHub|prod)"\)|getByName\("release"\)|release)\s*\{')  # gitHubProd's flavors and release type
_PREFS_NAME = re.compile(r'getSharedPreferences\((?:"([^"]+)"|([A-Z_][A-Z0-9_]*)), Context\.MODE_PRIVATE\)')
_BIOS_BLOCK = re.compile(r"^\s*ConsoleType\.(\w+) -> mapOf\(\s*$")
_BIOS_ENTRY = re.compile(r'^\s*"([^"]+)" to this::(\w+),?\s*$')
_BIOS_FUNCTION = re.compile(r"^\s*(?:\w+ )*fun (\w+)\(")  # any function: a table function's body ends at the next one
_HEX_SIZE = re.compile(r"\b0x([0-9A-Fa-f]+)\.toLong\(\)")
_BIN_NAME = re.compile(r'"([\w.-]+\.bin)"')
_INT = re.compile(r"^-?\d+$")


@dataclass(frozen=True)
class CodeFile:
    """A Kotlin file whose getter and setter calls name keys, and the role of the preferences file they write:
    "default" (the file named after the package) or a role from Spec.named_files. A class that holds two
    preference files names them in `receivers`: (Kotlin variable, role) pairs; a getter's receiver is the name
    before `.get…`, a setter's the name before the nearest preceding `.edit` in its own function. `skip` names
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


@dataclass(frozen=True)
class BiosPick:
    """Where one console's BIOS folder is picked. On a screen: a BiosDirectoryPickerPreference with app:consoleType,
    kept in `key` as a one-element string set the repository reads. Or in code: a picker `profile` (a fragment)
    launches and whose grant it persists, kept as a JSON profile's directoryUri in `profile_key`, which the
    repository reads. A commit is read in whichever shape it has, so a reviewed release still scans while the
    Spec also names the next release's shape."""

    console: str  # as the verifier names it: DS, DSi
    place: str  # bios_ds, bios_dsi
    key: str  # the screen shape's key
    profile: str | None = None  # the code shape's fragment
    profile_key: str | None = None  # the code shape's key

    def __post_init__(self) -> None:
        if (self.profile is None) != (self.profile_key is None):
            raise ValueError(f"{self.place}: a profile pick names its fragment and its key, or neither")


@dataclass(frozen=True)
class Spec:
    """What one app's scanner tells the shared readers."""

    source: str  # the repository's clone URL
    flavor: str  # the Gradle variant the release workflow assembles
    named_files: tuple[tuple[str, str], ...]  # (Kotlin file, role): each holds one getSharedPreferences("<name>" or a const val of it, Context.MODE_PRIVATE)
    code_files: tuple[CodeFile, ...]  # the files whose calls name keys; each key's editor fragment is read too
    constants_from: tuple[tuple[str, str | None], ...]  # (file, qualifier): const vals every code file may name a key by; a qualifier prefixes them "Qualifier."
    saves_tokens: tuple[str, ...]  # every token getSaveFileDirectory(rom) and its helpers rest on, in REPOSITORY
    rom_branch: str  # the saves token after which the next line must return the ROM's own folder
    states_tokens: tuple[str, ...]  # the save-state rule's tokens in REPOSITORY; the first reads save_state_location
    rom_tokens: tuple[tuple[str, str], ...]  # (token, context) in ROMS_REPOSITORY: a ROM opened by URI, a scanned ROM
    sram_tokens: tuple[tuple[str, str], ...]  # (token, context) in SRAM: the save file's name
    grant_tokens: tuple[tuple[str, str, str], ...]  # (file, token, context): every pick persists its grant
    bios_places: tuple[BiosPick, ...]  # each console's BIOS folder: its place and where it is picked, on a screen or in code
    secrets: frozenset[str]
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


def scan(spec: Spec, tree: Tree) -> Scan:
    if spec.markers:
        tree.paths()  # a scanner that sweeps fetches the commit's files in one go, before its first read
    read = tree.read
    where: dict[str, str] = {}
    app_config = read(APP_CONFIG).splitlines()
    build_, where["build"] = build(read(GRADLE).splitlines(), app_config, read(WORKFLOW).splitlines(), spec.flavor)
    version_, where["version"] = version(app_config)
    prefs = f"{build_.package}_preferences.xml"
    places: dict[str, Place] = {}
    files = {"default": prefs}
    default_preferences_file(read, prefs, places, where)
    for module, role in spec.named_files:
        files[role] = named_preferences_file(read, module, places, where)
    resources = Resources(read)
    keys: list[Key] = []
    found, editors = screens(read, spec.row_classes)
    elements = screen_keys(read, found, resources, prefs, keys, where, spec.secrets, spec.row_classes)
    code_keys(read, spec, files, editors, {key.key[0]: key.type for key in keys}, keys, where)
    roms(read, spec, elements, prefs, places, where)
    saves_and_states(read, spec, elements, prefs, keys, places, where)
    bios(read, spec, elements, places, where)
    if spec.markers:
        parsed = {code.path for code in spec.code_files} | set(editors)
        opened = ({module for module, _role in spec.named_files} | {APP_MODULE}) - parsed  # read for their opener only
        sweep(tree, spec, parsed, opened)
    input_, where["input"] = input_mode(read(INPUT_PROCESSOR).splitlines())
    return Scan(Facts(build_, version_, places, input_, tuple(keys)), where)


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
    """The strings and string arrays the screens refer to. A later file's array replaces an earlier one's of
    the same name, so values-v29's three theme labels win over values' two."""

    def __init__(self, read: Reader) -> None:
        self.strings: dict[str, str] = {}
        self.arrays: dict[str, list[str]] = {}
        for path in (ARRAYS, STRINGS, THEME_STRINGS, THEME_STRINGS_V29):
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
            raise ScanError(f"{STRINGS}: no string {name}, which {file} refers to")
        return self.strings[name]

    def array(self, ref: str | None, file: str, key: str) -> list[str]:
        if ref is None or not ref.startswith("@array/"):
            raise ScanError(f"{file}: {key} has no @array reference for its entries")
        name = ref[len("@array/") :]
        if name not in self.arrays:
            raise ScanError(f"{ARRAYS}: no array {name}, which {file} refers to for {key}")
        return [self.string(item, file) if item.startswith("@string/") else item for item in self.arrays[name]]


# --- screens -----------------------------------------------------------------------------------------


def read_screen(read: Reader, name: str) -> tuple[str, str]:
    for folder in SCREEN_DIRS:
        path = f"{folder}{name}.xml"
        try:
            return path, read(path)
        except ScanError:
            continue
    raise ScanError(f"{SCREEN_DIRS[-1]}{name}.xml: no such screen")


def screens(read: Reader, rows: tuple[str, ...] = ()) -> tuple[dict[str, tuple[str, str]], list[str]]:
    """Every preference screen, from pref_main.xml through each fragment an element opens (android:fragment or
    app:fragment) and its R.xml reference, and each included screen: name -> (path, text). And the editors: a
    fragment that names no screen, opened from an element that stores its own key, is that key's editor, read as
    a code file, if it makes at least one getter or setter call. Any other fragment that names no screen is a
    scanner problem, unless the element that names it also includes a screen (a master switch's fragment shows
    the included screen)."""
    found: dict[str, tuple[str, str]] = {}
    editors: list[str] = []
    pending = [MAIN_SCREEN]
    while pending:
        name = pending.pop(0)
        if name in found:
            continue
        path, text = read_screen(read, name)
        found[name] = (path, text)
        for element in xml(text, path).iter():
            included = element.get(APP + "ms_includedPrefScreen")
            if included is not None:
                if not included.startswith("xml/"):
                    raise ScanError(f"{path}: ms_includedPrefScreen {included!r} isn't xml/<screen>")
                pending.append(included[len("xml/") :])
            fragment = element.get(ANDROID + "fragment") or element.get(APP + "fragment")
            if fragment:
                fragment_path = JAVA + fragment.replace(".", "/") + ".kt"
                fragment_text = read(fragment_path)
                refs = _SCREEN_REF.findall(fragment_text)
                if not refs and included is None:
                    if not element.get(ANDROID + "key") or kind(element.tag, read, {}, path, rows) is None or not _CALL.search(fragment_text):
                        raise ScanError(f"{fragment_path}: {fragment} names no R.xml screen")
                    if fragment_path not in editors:
                        editors.append(fragment_path)
                pending.extend(refs)
    return found, editors


def kind(tag: str, read: Reader, custom: dict[str, str], file: str, rows: tuple[str, ...] = ()) -> str | None:
    """What a preference element stores: None for a plain row, a container, or a custom class the Spec lists as a
    row. Any other custom class is read for its persist call, or for the class it extends."""
    if tag in _CONTAINERS or tag == _ROW:
        return None
    if tag in rows:  # a custom class the Spec lists as a row: shown, not stored, and checked to persist nothing
        text = read(JAVA + tag.replace(".", "/") + ".kt")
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
        custom[tag] = custom_kind(tag, read, set(), file)
    return custom[tag]


def custom_kind(class_name: str, read: Reader, seen: set[str], screen: str) -> str:
    path = JAVA + class_name.replace(".", "/") + ".kt"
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
    return custom_kind(class_name.rsplit(".", 1)[0] + "." + parent, read, seen, screen)


def screen_keys(
    read: Reader, found: dict[str, tuple[str, str]], resources: Resources, prefs: str, keys: list[Key], where: dict[str, str], secrets: frozenset[str], rows: tuple[str, ...] = ()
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
            stored = kind(element.tag, read, custom, path, rows)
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
        raise ScanError(f"{SCREEN_DIRS[-1]}: no screen declares a key")
    return elements


# --- keys the code names -------------------------------------------------------------------------------


def constants(text: str) -> dict[str, str]:
    return dict(_STRING_CONST.findall(text))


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


def literal(rest: str) -> str | None:
    """A getter's default where it is a literal; None for null, an empty set, or a computed value. `rest` runs
    from the default to the end of the line, but only a literal closed by the call's own ) counts, so a later
    call on the line never becomes this one's default."""
    match = _LITERAL.match(rest.strip())
    if match is None:
        return None
    if match.group(1) is not None:
        return match.group(1).replace('\\"', '"')
    return match.group(2) or match.group(3)


def compatible(screen: str, code: str) -> bool:
    return screen == code or (screen, code) in {("enum", "string"), ("picker_uri", "string_set")}


def code_keys(read: Reader, spec: Spec, files: dict[str, str], editors: list[str], screen_kinds: dict[str, str], keys: list[Key], where: dict[str, str]) -> None:
    """The keys the code reads or writes by name, in the Spec's code files and each key's editor fragment (which
    writes the default file). Those no screen declares join the keys, with their type from the getter or setter
    and their first literal default; those a screen declares must agree with it in type. A screen key's default
    comes from the screen, or from the code's literal where the screen gives none. Every getter or setter call is
    read on its own, its arguments joined when they run over several lines; one whose key isn't a string literal
    or a constant, or one for a Float, is a scanner problem; a getString of a string resource (R.string.x) is not a
    preference read and is passed over. A function whose parameters take a key and whose body reads a preference
    is a key helper: a known one is read at its call sites in the file that defines it, once its body holds its
    token, and its calls record its rule's type and default, fixed or taken from the call's Enum.CONST (readScore's
    int 0; getEnumPreference's string, the constant's lower-cased name). A call whose arguments don't fit its rule,
    or one in a file that doesn't define that helper with its token, is a scanner problem, as is a known helper
    without its token or any other helper. A CodeFile's `skip` functions aren't read for keys. A skipped or helper
    body takes its keys from data or from its caller, so a getter, setter or helper call in it whose key is a string
    literal or a constant is a scanner problem. A CodeFile with `receivers` routes each call to a preferences file
    by the variable it is called on."""
    prefs = files["default"]
    shared: dict[str, str] = {}
    for path, qualifier in spec.constants_from:
        for name, value in constants(read(path)).items():
            shared[f"{qualifier}.{name}" if qualifier else name] = value
    found: dict[tuple[str, str], list] = {}  # (file, key) -> [kind, default, where]
    sources = tuple(spec.code_files) + tuple(CodeFile(editor) for editor in editors)
    for code in sources:
        text = read(code.path)
        names = {**shared, **constants(text)}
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
                    _no_named_key(lines, index + 1, end, code.path, names, f"{name} is skipped")
                    index = end
                    continue
                body = "\n".join(lines[index + 1 : end])
                if _CALL.search(body):
                    if name not in KNOWN_HELPERS:
                        raise ScanError(f"{code.path}:{number}: {name} takes a key and reads a preference with it, a key helper this scanner can't read")
                    if KNOWN_HELPERS[name].token not in body:
                        raise ScanError(f"{code.path}:{number}: {name} no longer reads {KNOWN_HELPERS[name].token}, so this scanner can't read its calls")
                    defined.add(name)
                    _no_named_key(lines, index + 1, end, code.path, names, f"{name} is a key helper")
                    index = end
                    continue
            if _CALL.search(line) or _ANY_HELPER_CALL.search(line):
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
                _record(found, keys, prefs, screen_kinds, code.path, number, file, _KINDS[match.group(1)], key, literal(match.group(4)) if match.re is _GETTER else None)
            for call in _ANY_HELPER_CALL.finditer(line):
                match = _HELPER_CALL.match(line, call.start())
                if match is None:
                    raise ScanError(f"{code.path}:{number}: the key is {argument(line, call.end())}, which isn't a string literal or constant this scanner reads")
                helper = KNOWN_HELPERS[match.group(1)]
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


def _no_named_key(lines: list[str], start: int, end: int, path: str, names: dict[str, str], what: str) -> None:
    """A body code_keys doesn't read for keys (lines[start:end]) names none: a getter, setter or known helper call
    in it whose key is a string literal, or a constant `names` resolves, is a scanner problem, since the scan would
    drop it. Calls are joined over lines as code_keys joins them. A key the body computes or takes from its caller
    (a restore loop's key, a cursor's column, a helper's parameter) stays allowed, and a Float call, which has no
    getter or setter shape here, is left alone."""
    index = start
    while index < end:
        if not (_CALL.search(lines[index]) or _ANY_HELPER_CALL.search(lines[index])):
            index += 1
            continue
        text, used = _whole_call(lines, index, path)
        matches = [_GETTER.match(text, call.start()) or _SETTER.match(text, call.start()) for call in _CALL.finditer(text)]
        matches += [_HELPER_CALL.match(text, call.start()) for call in _ANY_HELPER_CALL.finditer(text)]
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
    own function: the look back stops where its function, init block or constructor starts)."""
    if code.receivers is None:
        return files[code.role]
    roles = dict(code.receivers)
    if getter:
        before = re.search(r"(\w+)\s*$", line[:start])
        receiver = before.group(1) if before else None
        if receiver not in roles:
            raise ScanError(f"{code.path}:{index + 1}: a preference read on {receiver}, which this scanner doesn't route to a file")
        return files[roles[receiver]]
    for text in [line[:start], *reversed(lines[:index])]:
        edits = _EDIT_RECEIVER.findall(text)
        if edits:
            receiver = edits[-1]
            if receiver not in roles:
                raise ScanError(f"{code.path}:{index + 1}: a preference write through {receiver}.edit, which this scanner doesn't route to a file")
            return files[roles[receiver]]
        if _FUN_START.search(text):
            break
    raise ScanError(f"{code.path}:{index + 1}: a preference write with no .edit before it, which this scanner can't route to a file")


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
    """A screen key with no android:defaultValue takes the code's literal (firmware_settings_colour's 0)."""
    for index, key in enumerate(keys):
        if key.file == prefs and key.key == (name,) and key.default is None and key.type not in ("picker_uri", "string_set"):
            keys[index] = Key(key.file, key.key, key.type, default, values=key.values, label=key.label, secret=key.secret)
            return


def sweep(tree: Tree, spec: Spec, parsed: set[str], opened: set[str]) -> None:
    """Every Kotlin and Java file in a built source set of every module the build includes, whose text holds a
    marker, is parsed or listed as unread; anything else is a scanner problem naming the file and the line of its
    first marker. A file in `opened` is read only for the call that opens its preferences file, so a getter or setter
    in it is a scanner problem naming the line of the first one, listed as unread or not. Every such file goes into
    one ScanError, a line each. The build is checked first, and its first problem is the error alone: an
    includeBuild (a composite build), an include the sweep can't read (it reads one module per include(":module")
    call), no include, an included module with no source set, or a source set the Spec names neither way, so no
    module goes unswept. An unread path the commit lacks is ignored, so a Spec written for a newer release still
    scans the reviewed one."""
    settings = tree.read(SETTINGS)
    if _INCLUDE_BUILD.search(settings):
        raise ScanError(f"{SETTINGS}: includeBuild is a composite build this scanner can't sweep")
    modules = _INCLUDE.findall(settings)
    if len(_INCLUDE_CALL.findall(settings)) != len(modules):
        raise ScanError(f"{SETTINGS}: an include the scanner can't read (one module per include(\":module\") call)")
    if not modules:
        raise ScanError(f"{SETTINGS}: no include(\":module\") line")
    paths = tree.paths()
    built: list[str] = []  # each built set's folder, <module>/src/<set>/
    for module in modules:
        root = f"{module}/src/"
        sets = sorted({path[len(root) :].split("/", 1)[0] for path in paths if path.startswith(root) and "/" in path[len(root) :]})
        if not sets:
            raise ScanError(f"{module}/src/ has no source set at this commit")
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
    for path in paths:
        if not (path.startswith(folders) and path.endswith(_SOURCE)) or path in parsed:
            continue
        if path in listed and path not in opened:
            continue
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


# --- places ------------------------------------------------------------------------------------------


def default_preferences_file(read: Reader, prefs: str, places: dict[str, Place], where: dict[str, str]) -> None:
    """The default SharedPreferences file, named after the package. Private: adb can't read or write it."""
    module = read(APP_MODULE).splitlines()
    line = find(module, "PreferenceManager.getDefaultSharedPreferences(context)", APP_MODULE, "the preferences provider")
    places[prefs] = Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{prefs}"),))
    where[place_item(prefs)] = f"{APP_MODULE}:{line}"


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


def declared(elements: dict[str, tuple[str, ET.Element]], key: str) -> tuple[str, ET.Element]:
    if key not in elements:
        raise ScanError(f"{SCREEN_DIRS[-1]}: no screen declares {key}")
    return elements[key]


def roms(read: Reader, spec: Spec, elements: dict[str, tuple[str, ET.Element]], prefs: str, places: dict[str, Place], where: dict[str, str]) -> None:
    """The ROM folder: picked on the ROMs screen or from the ROM list, with the grant persisted. No default, no
    marker: the app writes nothing of its own into it."""
    path, element = declared(elements, "rom_search_dirs")
    if element.get(APP + "persistPermissions") != "true" or element.get(APP + "type") != "directory":
        raise ScanError(f"{path}: rom_search_dirs isn't a directory pick with persistPermissions")
    for token_path, token, context in spec.grant_tokens:
        find(read(token_path).splitlines(), token, token_path, context)
    find(read(REPOSITORY).splitlines(), 'preferences.getStringSet("rom_search_dirs", emptySet())', REPOSITORY, "the ROM folder's getter")  # at: none
    places["roms"] = Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
    where[place_item("roms")] = where[key_item(prefs, ("rom_search_dirs",))]


def saves_and_states(
    read: Reader, spec: Spec, elements: dict[str, tuple[str, ET.Element]], prefs: str, keys: list[Key], places: dict[str, Place], where: dict[str, str]
) -> None:
    """Saves go beside a ROM the app found under its ROM folder, else to Android/data/<pkg>/files/saves; a
    picked folder takes effect once use_rom_dir is off. Save states follow the saves folder unless the private
    save_state_location moves them."""
    repository = read(REPOSITORY).splitlines()
    for token in spec.saves_tokens:
        find(repository, token, REPOSITORY, "the saves rule")
    branch = find(repository, spec.rom_branch, REPOSITORY, "the saves rule")
    if branch == len(repository) or repository[branch].strip() != "getRomParentDirectory(rom)":
        raise ScanError(f"{REPOSITORY}:{branch + 1}: the saves rule's ROM branch no longer returns getRomParentDirectory(rom)")
    for token in spec.states_tokens:
        find(repository, token, REPOSITORY, "the states rule")
    roms_repository = read(ROMS_REPOSITORY).splitlines()
    for token, context in spec.rom_tokens:
        find(roms_repository, token, ROMS_REPOSITORY, context)
    sram = read(SRAM).splitlines()
    for token, context in spec.sram_tokens:
        find(sram, token, SRAM, context)
    path, element = declared(elements, "sram_dir")
    if element.get(APP + "persistPermissions") != "true" or element.get(APP + "type") != "directory":
        raise ScanError(f"{path}: sram_dir isn't a directory pick with persistPermissions")
    if element.get(ANDROID + "dependency") != "use_rom_dir":
        raise ScanError(f"{path}: sram_dir no longer depends on use_rom_dir")
    switch_path, switch = declared(elements, "use_rom_dir")
    if switch.get(ANDROID + "disableDependentsState") != "true":
        raise ScanError(f"{switch_path}: use_rom_dir no longer disables its dependents while on")
    location = next((key for key in keys if key.file == prefs and key.key == ("save_state_location",)), None)
    if location is None or location.default != "save_dir":
        raise ScanError(f"{REPOSITORY}: the states rule defaults to save_dir, but the screen's default is {location.default if location else None!r}")
    needs = (Condition(prefs, ("use_rom_dir",), "false"),)
    places["saves"] = Place(
        "folder",
        purpose="saves",
        at=(Alternative("beside_rom", when="in_roms"), Alternative("app_external", "saves")),
        moved_by=(Mover("picker", kept="grant", needs=needs),),
    )
    where[place_item("saves")] = f"{REPOSITORY}:{branch}"
    places["states"] = Place("folder", purpose="states", at=(Alternative("saves"),), moved_by=(Mover("preference", name="save_state_location"),))
    where[place_item("states")] = f"{REPOSITORY}:{find(repository, spec.states_tokens[0], REPOSITORY, 'the states rule')}"


def bios(read: Reader, spec: Spec, elements: dict[str, tuple[str, ET.Element]], places: dict[str, Place], where: dict[str, str]) -> None:
    """The BIOS folders, each picked, and the files each must hold, from the verifier's table. A file only one
    folder holds is that folder's marker. A folder is picked in one of two shapes (BiosPick): on a screen, a
    picker element with app:consoleType whose key the repository reads as a string set; or in code, a picker the
    profile fragment launches (DirectoryPickerContract) and whose grant it persists, the folder kept in a JSON
    profile string the repository reads. Either way the place is the same, picked and kept in the grant table. A
    pick in neither shape is a scanner problem naming the profile fragment, or the screens where the pick names none."""
    verifier = read(VERIFIER).splitlines()
    tables: dict[str, dict[str, str]] = {}  # console -> file name -> function
    rows: dict[str, int] = {}
    console = None
    for number, line in enumerate(verifier, 1):
        match = _BIOS_BLOCK.match(line)
        if match:
            console = match.group(1)
            tables[console] = {}
            rows[console] = number
            continue
        if console is None:
            continue
        entry = _BIOS_ENTRY.match(line)
        if entry:
            tables[console][entry.group(1)] = entry.group(2)
        elif line.strip() == ")":
            console = None
        elif line.strip():
            raise ScanError(f"{VERIFIER}:{number}: can't read this line of the {console} BIOS table")
    consoles = [pick.console for pick in spec.bios_places]
    if set(tables) != set(consoles):
        raise ScanError(f"{VERIFIER}: BIOS tables for {sorted(tables) or 'no console'}, not {' and '.join(consoles)}")
    holds = {console: tuple(BiosFile(name, sizes(verifier, function, name)) for name, function in table.items()) for console, table in tables.items()}
    pickers = {element.get(APP + "consoleType"): path for path, element in elements.values() if element.get(APP + "consoleType")}
    repository = read(REPOSITORY).splitlines()
    for pick in spec.bios_places:  # at: none
        if pick.console.lower() in pickers:  # the screen shape
            find(repository, f'preferences.getStringSet("{pick.key}", null)', REPOSITORY, f"the {pick.console} BIOS folder's getter")
        elif pick.profile is not None:  # the code shape: a profile's folder
            find(repository, f'preferences.getString("{pick.profile_key}", null)', REPOSITORY, f"the {pick.console} profiles' getter")
            fragment = read(pick.profile).splitlines()
            if not any("DirectoryPickerContract(" in line for line in fragment):
                raise ScanError(f"{pick.profile}: no screen picks the {pick.console} BIOS folder (app:consoleType), and this fragment doesn't launch its picker (DirectoryPickerContract)")
            if not any("persistDirectoryPermissions(uri" in line for line in fragment):
                raise ScanError(f"{pick.profile}: the {pick.console} profile picker doesn't persist its grant")
        else:
            raise ScanError(f"{SCREEN_DIRS[-1]}: no screen picks the {pick.console} BIOS folder (app:consoleType)")
        elsewhere = {entry.name for other, entries in holds.items() if other != pick.console for entry in entries}
        unique = [entry.name for entry in holds[pick.console] if entry.name not in elsewhere]
        places[pick.place] = Place(
            "folder", purpose="bios", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),), marker=unique[0] if len(unique) == 1 else None, holds=holds[pick.console]
        )
        where[place_item(pick.place)] = f"{VERIFIER}:{rows[pick.console]}"


def sizes(verifier: list[str], function: str, name: str) -> tuple[int, ...] | None:
    """The sizes a verifier function accepts for its file, or None where it only checks the file exists."""
    start = find(verifier, f"private fun {function}(configurationDir: DocumentFile)", VERIFIER, "the BIOS table")
    end = next((index for index in range(start, len(verifier)) if _BIOS_FUNCTION.match(verifier[index]) or verifier[index].startswith("}")), len(verifier))
    body = "\n".join(verifier[start:end])
    names = set(_BIN_NAME.findall(body))
    if names != {name}:
        raise ScanError(f"{VERIFIER}:{start}: {function} checks {sorted(names) or 'no file'}, not {name}")
    found = tuple(int(size, 16) for size in _HEX_SIZE.findall(body))
    if found:
        return found
    if "isFile" in body:
        return None
    raise ScanError(f"{VERIFIER}:{start}: {function} has no size rule and no isFile check")


# --- build, version, input ---------------------------------------------------------------------


def int_constant(app_config: list[str], name: str) -> int:
    found = dict(_INT_CONST.findall("\n".join(app_config)))
    seen: set[str] = set()
    while name in found and name not in seen:
        seen.add(name)
        name = found[name]
    if _INT.match(name):
        return int(name)
    raise ScanError(f"{APP_CONFIG}: can't resolve {name} to a number")


def build(gradle: list[str], app_config: list[str], workflow: list[str], flavor: str) -> tuple[Build, str]:
    """The package and target SDK from defaultConfig, and the variant the release workflow assembles, which
    adds no applicationIdSuffix."""
    start = find(gradle, "defaultConfig {", GRADLE, "the Android build")
    package = target = number = None
    for index in range(start, len(gradle)):
        line = gradle[index]
        if line.startswith("    }"):
            break
        if (match := _APP_ID.match(line)) and package is None:
            package, number = match.group(1), index + 1
        if match := _TARGET.match(line):
            target = int(match.group(2)) if match.group(2) else int_constant(app_config, match.group(1))
    if package is None or target is None:
        raise ScanError(f"{GRADLE}: defaultConfig has no applicationId or no targetSdk")
    variants = [match.group(1)[0].lower() + match.group(1)[1:] for line in workflow if (match := _ASSEMBLE.search(line))]
    if not variants:
        raise ScanError(f"{WORKFLOW}: no :app:assemble<Variant>Release step")
    if flavor not in variants:  # the workflow's Play Store job assembles playStoreProd too
        raise ScanError(f"{WORKFLOW}: the release is built from {', '.join(variants)}, not {flavor}")
    find(workflow, f"apk/{flavor}/release/", WORKFLOW, "the release asset")
    for created in ("gitHub", "prod"):
        find(gradle, f'create("{created}")', GRADLE, "the product flavors")
    for index, line in enumerate(gradle):
        if _RELEASED_BLOCK.match(line):
            no_suffix(gradle, index)
    return Build(package, flavor, target), f"{GRADLE}:{number}"


def no_suffix(gradle: list[str], start: int) -> None:
    """A block of the released variant, from its opening line to the brace that closes it, adds no
    applicationIdSuffix: the package, and the preferences file named after it, are applicationId's."""
    depth = 0
    for index in range(start, len(gradle)):
        if "applicationIdSuffix" in gradle[index]:
            raise ScanError(f"{GRADLE}:{index + 1}: the released variant has an applicationIdSuffix, so the package isn't applicationId")
        depth += gradle[index].count("{") - gradle[index].count("}")
        if depth <= 0:
            return


def version(app_config: list[str]) -> tuple[str, str]:
    for number, line in enumerate(app_config, 1):
        match = _VERSION.search(line)
        if match:
            return match.group(1), f"{APP_CONFIG}:{number}"
    raise ScanError(f"{APP_CONFIG}: no versionName")


def input_mode(processor: list[str]) -> tuple[Input, str]:
    """A bind matches by keycode from any pad; nothing holds a modifier."""
    line = find(processor, "controllerConfiguration.keyToInput(keyEvent.keyCode)", INPUT_PROCESSOR, "the key handler")
    return Input("by_keycode", None), f"{INPUT_PROCESSOR}:{line}"
