"""melonDS's scanner: its keys and places, read from melonDS-android's source.

At the release's commit it reads:
- the preference screens under app/src/main/res/xml (a gitHub-flavor file of the same name replaces main's),
  found from pref_main.xml through the R.xml reference of each fragment an element opens (android:fragment or
  app:fragment) and each ms_includedPrefScreen: every key a screen declares, its stored type from the
  element's class (a custom class is read for its persist call), its default, its enum values (arrays.xml),
  their labels and its title (strings.xml, with values-v29's theme labels winning, since reap's devices are
  SDK 29 or later);
- impl/SharedPreferencesSettingsRepository.kt, the four other classes that read or write a preference by
  name, and each key's editor: the keys no screen declares, their types from the getter and their literal
  defaults; the default file's name (di/AppModule.kt) and the gitHubProd build's second file
  (GitHubProdModule.kt). A fragment that names no screen, opened from an element that stores its own key, is
  that key's editor if it makes a getter or setter call, and otherwise a scanner problem unless the element
  includes a screen;
- the saves and save-state rules in the repository, SramProvider.kt and FileSystemRomsRepository.kt;
- FileSystemConfigurationDirectoryVerifier.kt: the files each BIOS folder must hold and the sizes it accepts;
- DirectoryPickerContract.kt, UriPermissionManager.kt, PreferenceFragmentHelper.kt, RomListViewModel.kt and
  BiosDirectoryPickerPreference.kt: every picked folder is kept in Android's grant table;
- ui/emulator/input/InputProcessor.kt: binds match by keycode from any pad, with no modifier;
- buildSrc/src/main/kotlin/AppConfig.kt, app/build.gradle.kts and .github/workflows/release.yaml: the version,
  the package, the target SDK and the variant the release asset is built from.

Facts the code states are checked by their tokens, and a token that has gone is a ScanError naming the file
(docs/topics/scanning.md#building-or-fixing-a-scanner). The private binds file controller_config.json and the
per-ROM rom_data.json are not places: no reap setting reaches them.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Callable

from reap.appdata import Alternative, BiosFile, Build, Condition, Facts, Input, Key, Mover, Place, Scan, key_item, place_item
from reap.errors import ScanError
from reap.scan.apps.cpp import find
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, highest_tag

SOURCE = "https://github.com/rafaelvcaetano/melonDS-android.git"
JAVA = "app/src/main/java/"
PKG = JAVA + "me/magnum/melonds/"
APP_CONFIG = "buildSrc/src/main/kotlin/AppConfig.kt"
GRADLE = "app/build.gradle.kts"
WORKFLOW = ".github/workflows/release.yaml"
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
FLAVOR = "gitHubProd"
SECRETS = frozenset({"ra_token", "ra_username", "firmware_settings_nickname"})
BIOS_PLACES = {"DS": "bios_ds", "DSi": "bios_dsi"}

ANDROID = "{http://schemas.android.com/apk/res/android}"
APP = "{http://schemas.android.com/apk/res-auto}"

# Android's own preference elements and what each stores; a custom class (a dotted tag) is read for its persist call.
_BUILT_IN = {"SwitchPreference": "bool", "ListPreference": "enum", "SeekBarPreference": "int", "EditTextPreference": "string"}
# A library switch, vendored under masterswitch/ (outside app/src/main/java, where custom classes are read).
_LIBRARY = {"com.smp.masterswitchpreference.MasterSwitchPreference": "bool"}
_ROW = "Preference"  # opens a screen or runs an action; stores nothing
_CONTAINERS = frozenset({"PreferenceScreen", "PreferenceCategory"})
_PERSISTS = (("persistStringSet(", "picker_uri"), ("persistInt(", "int"), ("persistString(", "string"), ("persistBoolean(", "bool"))
_PARENT = re.compile(r"^(?:open )?class \w+\(context: Context, attrs: AttributeSet\?\) : (\w+)\(context, attrs\)", re.MULTILINE)
_SCREEN_REF = re.compile(r"\bR\.xml\.(\w+)")
_GETTER = re.compile(r"\.get(String|Boolean|Int|Long|StringSet)\(\s*(?:\"(\w+)\"|([A-Za-z_]\w*))\s*,\s*(.*)$")
_SETTER = re.compile(r"\bput(String|Boolean|Int|Long|StringSet)\(\s*(?:\"(\w+)\"|([A-Za-z_]\w*))\s*,")
_CALL = re.compile(r"(?:\.get|\bput)(String|Boolean|Int|Long|StringSet|Float)\(")  # every getter or setter call
_STRING_CONST = re.compile(r'\bconst val (\w+) = "([^"]*)"')
_INT_CONST = re.compile(r"\bconst val (\w+) = (\w+)\s*$", re.MULTILINE)
_LITERAL = re.compile(r'^(?:"((?:[^"\\]|\\.)*)"|(true|false)|(-?\d+)|null|emptySet\(\))\s*\)')
_KINDS = {"String": "string", "Boolean": "bool", "Int": "int", "Long": "int", "StringSet": "picker_uri"}
_APP_ID = re.compile(r'^\s*applicationId = "([^"]+)"\s*$')
_TARGET = re.compile(r"^\s*targetSdk = (?:AppConfig\.(\w+)|(\d+))\s*$")
_VERSION = re.compile(r'\bconst val versionName = "([^"]+)"')
_ASSEMBLE = re.compile(r":app:assemble(\w+)Release\b")
_RELEASED_BLOCK = re.compile(r'^\s*(?:create\("(?:gitHub|prod)"\)|getByName\("release"\)|release)\s*\{')  # gitHubProd's flavors and release type
_PREFS_NAME = re.compile(r'getSharedPreferences\("([^"]+)", Context\.MODE_PRIVATE\)')
_BIOS_BLOCK = re.compile(r"^\s*ConsoleType\.(\w+) -> mapOf\(\s*$")
_BIOS_ENTRY = re.compile(r'^\s*"([^"]+)" to this::(\w+),?\s*$')
_BIOS_FUNCTION = re.compile(r"^\s*(?:\w+ )*fun (\w+)\(")  # any function: a table function's body ends at the next one
_HEX_SIZE = re.compile(r"\b0x([0-9A-Fa-f]+)\.toLong\(\)")
_BIN_NAME = re.compile(r'"([\w.-]+\.bin)"')
_INT = re.compile(r"^-?\d+$")

# The files the code keys are read from, and which preferences file each writes; each key's editor fragment
# (_screens) is read too, for the default file.
_CODE_FILES = ((REPOSITORY, "default"), (RA_AUTH, "default"), (RA_REPOSITORY, "default"), (MIGRATOR, "default"), (UPDATES, "github"))
# The tokens the saves and states places rest on (docs/topics/scanning.md, melonDS's cases).
_SAVES_TOKENS = (
    'preferences.getBoolean("use_rom_dir", true)',
    'preferences.getStringSet("sram_dir", null)',
    "if (!saveNextToRomFile() && getSaveFileDirectory() != null) {",
    "if (rom.parentTreeUri != null) {",  # the next line must be the ROM branch's getRomParentDirectory(rom)
    'File(externalFilesDir, "saves")',
    "uriHandler.getUriTreeDocument(rom.parentTreeUri)",  # getRomParentDirectory: the ROM's own folder
)
_STATES_TOKENS = (
    'preferences.getString("save_state_location", "save_dir")!!',
    "SaveStateLocation.SAVE_DIR -> getSaveFileDirectory(rom)",
    'File(context.getExternalFilesDir(null), "savestates")',
)
# Every pick goes through the picker and persists its grant: the readable copy of the pick (kept: grant).
_GRANT_TOKENS = (
    (PICKER_CONTRACT, "Intent.ACTION_OPEN_DOCUMENT_TREE", "the folder picker"),
    (PICKER_CONTRACT, "Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION", "the folder picker"),
    (PERMISSIONS, "takePersistableUriPermission(", "the grant"),
    (PREFERENCE_HELPER, "persistDirectoryPermissions(", "a screen's pick"),
    (ROM_LIST, "persistDirectoryPermissions(", "the ROM list's pick"),
    (ROM_LIST, "addRomSearchDirectory(", "the ROM list's pick"),
    (BIOS_PICKER, "persistPermissions = true", "the BIOS picker"),
)


def newest(cache: GitCache) -> Release:
    """The highest N.N.N tag on GitHub; beta-N.N.N, alpha-N.N and nightly-release don't fit."""
    return highest_tag(cache, SOURCE, r"(\d+)\.(\d+)\.(\d+)")


def is_secret(name: str) -> bool:
    """The RetroAchievements token and user name, and the DS nickname other players see."""
    return name in SECRETS


def scan(read: Callable[[str], str]) -> Scan:
    where: dict[str, str] = {}
    app_config = read(APP_CONFIG).splitlines()
    build, where["build"] = _build(read(GRADLE).splitlines(), app_config, read(WORKFLOW).splitlines())
    version, where["version"] = _version(app_config)
    prefs = f"{build.package}_preferences.xml"
    places: dict[str, Place] = {}
    github_prefs = _preference_files(read, prefs, places, where)
    resources = _Resources(read)
    keys: list[Key] = []
    screens, editors = _screens(read)
    elements = _screen_keys(read, screens, resources, prefs, keys, where)
    _code_keys(read, prefs, github_prefs, editors, {key.key[0]: key.type for key in keys}, keys, where)
    _roms(read, elements, prefs, places, where)
    _saves_and_states(read, elements, prefs, keys, places, where)
    _bios(read, elements, places, where)
    input, where["input"] = _input(read(INPUT_PROCESSOR).splitlines())
    return Scan(Facts(build, version, places, input, tuple(keys)), where)


# --- reading the source ------------------------------------------------------------------------------


def _xml(text: str, file: str) -> ET.Element:
    try:
        return ET.fromstring(text)
    except ET.ParseError as exc:
        raise ScanError(f"{file}: not well-formed XML ({exc})") from exc


def _text(value: str | None) -> str:
    """A resource string as Android shows it: the XML text with its escaped quotes unescaped."""
    return (value or "").strip().replace("\\'", "'").replace('\\"', '"')


class _Resources:
    """The strings and string arrays the screens refer to. A later file's array replaces an earlier one's of
    the same name, so values-v29's three theme labels win over values' two."""

    def __init__(self, read: Callable[[str], str]) -> None:
        self.strings: dict[str, str] = {}
        self.arrays: dict[str, list[str]] = {}
        for path in (ARRAYS, STRINGS, THEME_STRINGS, THEME_STRINGS_V29):
            root = _xml(read(path), path)
            for element in root.findall("string"):
                self.strings[element.get("name", "")] = _text(element.text)
            for element in root.findall("string-array"):
                self.arrays[element.get("name", "")] = [_text(item.text) for item in element.findall("item")]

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


def _read_screen(read: Callable[[str], str], name: str) -> tuple[str, str]:
    for folder in SCREEN_DIRS:
        path = f"{folder}{name}.xml"
        try:
            return path, read(path)
        except ScanError:
            continue
    raise ScanError(f"{SCREEN_DIRS[-1]}{name}.xml: no such screen")


def _screens(read: Callable[[str], str]) -> tuple[dict[str, tuple[str, str]], list[str]]:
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
        path, text = _read_screen(read, name)
        found[name] = (path, text)
        for element in _xml(text, path).iter():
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
                    if not element.get(ANDROID + "key") or _kind(element.tag, read, {}, path) is None or not _CALL.search(fragment_text):
                        raise ScanError(f"{fragment_path}: {fragment} names no R.xml screen")
                    if fragment_path not in editors:
                        editors.append(fragment_path)
                pending.extend(refs)
    return found, editors


def _kind(tag: str, read: Callable[[str], str], custom: dict[str, str], file: str) -> str | None:
    """What a preference element stores: None for a plain row or a container. A custom class is read for its
    persist call, or for the class it extends."""
    if tag in _CONTAINERS or tag == _ROW:
        return None
    if tag in _BUILT_IN:
        return _BUILT_IN[tag]
    if tag in _LIBRARY:
        return _LIBRARY[tag]
    if "." not in tag:
        raise ScanError(f"{file}: a {tag} element, which this scanner doesn't know")
    if tag not in custom:
        custom[tag] = _custom_kind(tag, read, set(), file)
    return custom[tag]


def _custom_kind(class_name: str, read: Callable[[str], str], seen: set[str], screen: str) -> str:
    path = JAVA + class_name.replace(".", "/") + ".kt"
    text = read(path)
    for token, kind in _PERSISTS:
        if token in text:
            return kind
    match = _PARENT.search(text)
    parent = match.group(1) if match else None
    if parent in _BUILT_IN:
        return _BUILT_IN[parent]
    if parent is None or parent == _ROW or parent in seen:
        raise ScanError(f"{screen}: {class_name} ({path}) persists nothing this scanner knows")
    seen.add(parent)
    return _custom_kind(class_name.rsplit(".", 1)[0] + "." + parent, read, seen, screen)


def _screen_keys(
    read: Callable[[str], str], screens: dict[str, tuple[str, str]], resources: _Resources, prefs: str, keys: list[Key], where: dict[str, str]
) -> dict[str, tuple[str, ET.Element]]:
    """Every key a screen declares, with its type, default, values, labels and title. Returns each key's file
    and element, for the places that read a screen's attributes."""
    elements: dict[str, tuple[str, ET.Element]] = {}
    custom: dict[str, str] = {}
    for path, text in screens.values():
        lines = text.splitlines()
        for element in _xml(text, path).iter():
            key = element.get(ANDROID + "key")
            kind = _kind(element.tag, read, custom, path)
            if kind is None:
                if element.tag == _ROW and element.get(ANDROID + "defaultValue") is not None:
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
            if kind == "enum":
                entry_values = resources.array(element.get(ANDROID + "entryValues"), path, key)
                entries = resources.array(element.get(ANDROID + "entries"), path, key)
                if len(entry_values) != len(entries):
                    raise ScanError(f"{path}: {key} has {len(entry_values)} values and {len(entries)} labels")
                if default is not None and default not in entry_values:
                    raise ScanError(f"{path}: {key}'s default {default!r} isn't one of its values")
                values = tuple(zip(entry_values, entries))
            elif kind == "bool" and default not in (None, "true", "false"):
                raise ScanError(f"{path}: {key}'s default {default!r} isn't true or false")
            elif kind == "int" and default is not None and not _INT.match(default):
                raise ScanError(f"{path}: {key}'s default {default!r} isn't a whole number")
            elif kind == "picker_uri" and default is not None:
                raise ScanError(f"{path}: {key} is a pick, which has no default")
            label = resources.string(title, path) if title else None
            keys.append(Key(prefs, (key,), kind, default, values=values, label=label, secret=is_secret(key)))
            where[key_item(prefs, (key,))] = f"{path}:{number}"
            elements[key] = (path, element)
    if not elements:
        raise ScanError(f"{SCREEN_DIRS[-1]}: no screen declares a key")
    return elements


# --- keys the code names -------------------------------------------------------------------------------


def _constants(text: str) -> dict[str, str]:
    return dict(_STRING_CONST.findall(text))


def _argument(line: str, start: int) -> str:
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


def _literal(rest: str) -> str | None:
    """A getter's default where it is a literal; None for null, an empty set, or a computed value. `rest` runs
    from the default to the end of the line, but only a literal closed by the call's own ) counts, so a later
    call on the line never becomes this one's default."""
    match = _LITERAL.match(rest.strip())
    if match is None:
        return None
    if match.group(1) is not None:
        return match.group(1).replace('\\"', '"')
    return match.group(2) or match.group(3)


def _compatible(screen: str, code: str) -> bool:
    return screen == code or (screen == "enum" and code == "string")


def _code_keys(
    read: Callable[[str], str], prefs: str, github_prefs: str, editors: list[str], screen_kinds: dict[str, str], keys: list[Key], where: dict[str, str]
) -> None:
    """The keys the code reads or writes by name, in the code files and each key's editor fragment (which writes
    the default file). Those no screen declares join the keys, with their type from the getter or setter and
    their first literal default; those a screen declares must agree with it in type. A screen key's default comes
    from the screen, or from the code's literal where the screen gives none. Every getter or setter call on a
    line is read on its own; one whose key isn't a string literal or a constant, or one for a Float, is a scanner
    problem."""
    shared = _constants(read(GITHUB_CONSTANTS))
    found: dict[tuple[str, str], list] = {}  # (file, key) -> [kind, default, where]
    for path, which in _CODE_FILES + tuple((editor, "default") for editor in editors):
        file = prefs if which == "default" else github_prefs
        text = read(path)
        constants = {**shared, **_constants(text)}
        for number, line in enumerate(text.splitlines(), 1):
            for call in _CALL.finditer(line):
                if call.group(1) == "Float":
                    name = call.group(0).lstrip(".").rstrip("(")
                    raise ScanError(f"{path}:{number}: {name} names {_argument(line, call.end())}, a Float key, which this scanner doesn't type")
                match = _GETTER.match(line, call.start()) or _SETTER.match(line, call.start())
                if match is None:
                    raise ScanError(f"{path}:{number}: the key is {_argument(line, call.end())}, which isn't a string literal or constant this scanner reads")
                kind = _KINDS[match.group(1)]
                key = match.group(2) or constants.get(match.group(3) or "")
                if key is None:
                    raise ScanError(f"{path}:{number}: the key is {match.group(3)}, which isn't a string literal or constant this scanner reads")
                default = _literal(match.group(4)) if match.re is _GETTER else None
                if file == prefs and key in screen_kinds:
                    if not _compatible(screen_kinds[key], kind):
                        raise ScanError(f"{path}:{number}: {key} is read as {kind}, but its screen stores {screen_kinds[key]}")
                    if default is not None:
                        _fill_default(keys, prefs, key, default)
                    continue
                entry = found.setdefault((file, key), [kind, None, f"{path}:{number}"])
                if entry[0] != kind:
                    raise ScanError(f"{path}:{number}: {key} is read as {kind} and elsewhere as {entry[0]}")
                if entry[1] is None and default is not None:
                    entry[1] = default
    for (file, key), (kind, default, at) in found.items():
        keys.append(Key(file, (key,), kind, default, secret=is_secret(key)))
        where[key_item(file, (key,))] = at


def _fill_default(keys: list[Key], prefs: str, name: str, default: str) -> None:
    """A screen key with no android:defaultValue takes the code's literal (firmware_settings_colour's 0)."""
    for index, key in enumerate(keys):
        if key.file == prefs and key.key == (name,) and key.default is None and key.type != "picker_uri":
            keys[index] = Key(key.file, key.key, key.type, default, values=key.values, label=key.label, secret=key.secret)
            return


# --- places ------------------------------------------------------------------------------------------


def _preference_files(read: Callable[[str], str], prefs: str, places: dict[str, Place], where: dict[str, str]) -> str:
    """The default SharedPreferences file, named after the package, and the gitHubProd build's second file.
    Both are private: adb can't read or write them."""
    module = read(APP_MODULE).splitlines()
    line = find(module, "PreferenceManager.getDefaultSharedPreferences(context)", APP_MODULE, "the preferences provider")
    places[prefs] = Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{prefs}"),))
    where[place_item(prefs)] = f"{APP_MODULE}:{line}"
    for number, text in enumerate(read(GITHUB_MODULE).splitlines(), 1):
        match = _PREFS_NAME.search(text)
        if match:
            name = f"{match.group(1)}.xml"
            places[name] = Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{name}"),))
            where[place_item(name)] = f"{GITHUB_MODULE}:{number}"
            return name
    raise ScanError(f'{GITHUB_MODULE}: no getSharedPreferences("…", Context.MODE_PRIVATE)')


def _declared(elements: dict[str, tuple[str, ET.Element]], key: str) -> tuple[str, ET.Element]:
    if key not in elements:
        raise ScanError(f"{SCREEN_DIRS[-1]}: no screen declares {key}")
    return elements[key]


def _roms(read: Callable[[str], str], elements: dict[str, tuple[str, ET.Element]], prefs: str, places: dict[str, Place], where: dict[str, str]) -> None:
    """The ROM folder: picked on the ROMs screen or from the ROM list, with the grant persisted. No default, no
    marker: melonDS writes nothing of its own into it."""
    path, element = _declared(elements, "rom_search_dirs")
    if element.get(APP + "persistPermissions") != "true" or element.get(APP + "type") != "directory":
        raise ScanError(f"{path}: rom_search_dirs isn't a directory pick with persistPermissions")
    for token_path, token, context in _GRANT_TOKENS:
        find(read(token_path).splitlines(), token, token_path, context)
    find(read(REPOSITORY).splitlines(), 'preferences.getStringSet("rom_search_dirs", emptySet())', REPOSITORY, "the ROM folder's getter")  # at: none
    places["roms"] = Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
    where[place_item("roms")] = where[key_item(prefs, ("rom_search_dirs",))]


def _saves_and_states(
    read: Callable[[str], str], elements: dict[str, tuple[str, ET.Element]], prefs: str, keys: list[Key], places: dict[str, Place], where: dict[str, str]
) -> None:
    """Saves go beside a ROM melonDS found under its ROM folder, else to Android/data/<pkg>/files/saves; a
    picked folder takes effect once use_rom_dir is off. Save states follow the saves folder unless the private
    save_state_location moves them."""
    repository = read(REPOSITORY).splitlines()
    for token in _SAVES_TOKENS:
        find(repository, token, REPOSITORY, "the saves rule")
    branch = find(repository, _SAVES_TOKENS[3], REPOSITORY, "the saves rule")
    if branch == len(repository) or repository[branch].strip() != "getRomParentDirectory(rom)":
        raise ScanError(f"{REPOSITORY}:{branch + 1}: the saves rule's ROM branch no longer returns getRomParentDirectory(rom)")
    for token in _STATES_TOKENS:
        find(repository, token, REPOSITORY, "the states rule")
    roms_repository = read(ROMS_REPOSITORY).splitlines()
    find(roms_repository, "getRomFromUri(uri, null)", ROMS_REPOSITORY, "a ROM opened by URI")
    find(roms_repository, "getRomFromUri(file.uri, directory.uri)", ROMS_REPOSITORY, "a scanned ROM")
    find(read(SRAM).splitlines(), "replaceAfterLast('.', \"sav\"", SRAM, "the save file's name")
    path, element = _declared(elements, "sram_dir")
    if element.get(APP + "persistPermissions") != "true" or element.get(APP + "type") != "directory":
        raise ScanError(f"{path}: sram_dir isn't a directory pick with persistPermissions")
    if element.get(ANDROID + "dependency") != "use_rom_dir":
        raise ScanError(f"{path}: sram_dir no longer depends on use_rom_dir")
    switch_path, switch = _declared(elements, "use_rom_dir")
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
    where[place_item("states")] = f"{REPOSITORY}:{find(repository, _STATES_TOKENS[0], REPOSITORY, 'the states rule')}"


def _bios(read: Callable[[str], str], elements: dict[str, tuple[str, ET.Element]], places: dict[str, Place], where: dict[str, str]) -> None:
    """The DS and DSi BIOS folders, each picked, and the files each must hold, from the verifier's table. A file
    only one folder holds is that folder's marker."""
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
    if set(tables) != set(BIOS_PLACES):
        raise ScanError(f"{VERIFIER}: BIOS tables for {sorted(tables) or 'no console'}, not DS and DSi")
    holds = {console: tuple(BiosFile(name, _sizes(verifier, function, name)) for name, function in table.items()) for console, table in tables.items()}
    pickers = {element.get(APP + "consoleType"): path for path, element in elements.values() if element.get(APP + "consoleType")}
    repository = read(REPOSITORY).splitlines()
    for console, key in (("DS", "bios_dir"), ("DSi", "dsi_bios_dir")):  # at: none
        find(repository, f'preferences.getStringSet("{key}", null)', REPOSITORY, f"the {console} BIOS folder's getter")
    for console, place in BIOS_PLACES.items():
        if console.lower() not in pickers:
            raise ScanError(f"{SCREEN_DIRS[-1]}: no screen picks the {console} BIOS folder (app:consoleType)")
        elsewhere = {entry.name for other, files in holds.items() if other != console for entry in files}
        unique = [entry.name for entry in holds[console] if entry.name not in elsewhere]
        places[place] = Place(
            "folder", purpose="bios", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),), marker=unique[0] if len(unique) == 1 else None, holds=holds[console]
        )
        where[place_item(place)] = f"{VERIFIER}:{rows[console]}"


def _sizes(verifier: list[str], function: str, name: str) -> tuple[int, ...] | None:
    """The sizes a verifier function accepts for its file, or None where it only checks the file exists."""
    start = find(verifier, f"private fun {function}(configurationDir: DocumentFile)", VERIFIER, "the BIOS table")
    end = next((index for index in range(start, len(verifier)) if _BIOS_FUNCTION.match(verifier[index]) or verifier[index].startswith("}")), len(verifier))
    body = "\n".join(verifier[start:end])
    names = set(_BIN_NAME.findall(body))
    if names != {name}:
        raise ScanError(f"{VERIFIER}:{start}: {function} checks {sorted(names) or 'no file'}, not {name}")
    sizes = tuple(int(size, 16) for size in _HEX_SIZE.findall(body))
    if sizes:
        return sizes
    if "isFile" in body:
        return None
    raise ScanError(f"{VERIFIER}:{start}: {function} has no size rule and no isFile check")


# --- build, version, input ---------------------------------------------------------------------


def _int_constant(app_config: list[str], name: str) -> int:
    constants = dict(_INT_CONST.findall("\n".join(app_config)))
    seen: set[str] = set()
    while name in constants and name not in seen:
        seen.add(name)
        name = constants[name]
    if _INT.match(name):
        return int(name)
    raise ScanError(f"{APP_CONFIG}: can't resolve {name} to a number")


def _build(gradle: list[str], app_config: list[str], workflow: list[str]) -> tuple[Build, str]:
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
            target = int(match.group(2)) if match.group(2) else _int_constant(app_config, match.group(1))
    if package is None or target is None:
        raise ScanError(f"{GRADLE}: defaultConfig has no applicationId or no targetSdk")
    variants = [match.group(1)[0].lower() + match.group(1)[1:] for line in workflow if (match := _ASSEMBLE.search(line))]
    if not variants:
        raise ScanError(f"{WORKFLOW}: no :app:assemble<Variant>Release step")
    if FLAVOR not in variants:  # the workflow's Play Store job assembles playStoreProd too
        raise ScanError(f"{WORKFLOW}: the release is built from {', '.join(variants)}, not {FLAVOR}")
    find(workflow, f"apk/{FLAVOR}/release/", WORKFLOW, "the release asset")
    for flavor in ("gitHub", "prod"):
        find(gradle, f'create("{flavor}")', GRADLE, "the product flavors")
    for index, line in enumerate(gradle):
        if _RELEASED_BLOCK.match(line):
            _no_suffix(gradle, index)
    return Build(package, FLAVOR, target), f"{GRADLE}:{number}"


def _no_suffix(gradle: list[str], start: int) -> None:
    """A block of the released variant, from its opening line to the brace that closes it, adds no
    applicationIdSuffix: the package, and the preferences file named after it, are applicationId's."""
    depth = 0
    for index in range(start, len(gradle)):
        if "applicationIdSuffix" in gradle[index]:
            raise ScanError(f"{GRADLE}:{index + 1}: the released variant has an applicationIdSuffix, so the package isn't applicationId")
        depth += gradle[index].count("{") - gradle[index].count("}")
        if depth <= 0:
            return


def _version(app_config: list[str]) -> tuple[str, str]:
    for number, line in enumerate(app_config, 1):
        match = _VERSION.search(line)
        if match:
            return match.group(1), f"{APP_CONFIG}:{number}"
    raise ScanError(f"{APP_CONFIG}: no versionName")


def _input(processor: list[str]) -> tuple[Input, str]:
    """A bind matches by keycode from any pad; nothing holds a modifier."""
    line = find(processor, "controllerConfiguration.keyToInput(keyEvent.keyCode)", INPUT_PROCESSOR, "the key handler")
    return Input("by_keycode", None), f"{INPUT_PROCESSOR}:{line}"
