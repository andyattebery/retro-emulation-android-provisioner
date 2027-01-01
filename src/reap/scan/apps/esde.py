"""ES-DE's scanner: its keys, places and systems, read from ES-DE's source.

At the release's commit it reads:
- es-core/src/Settings.cpp: every key (setDefaults, under the #ifs an Android build takes), its type and
  default, the keys ES-DE reads but never saves (settingsSkipSaving), and how es_settings.xml is written;
- es-core/src/ApplicationVersion.h and CMakeLists.txt: the version and the package;
- es-app/src/main.cpp and ANDROID.md: the data and ROM folders, which the closed first-run configurator has
  you pick in Android's folder picker. The code shows the calls into the configurator and the files ES-DE
  writes into both folders; the doc shows the defaults and the picker, so its sentences are checked word for
  word, and a reworded doc is a scanner problem for a maintainer to re-read;
- es-app/src/FileData.cpp, SystemData.cpp and GamelistFileParser.cpp: the ROM folder's source, the media
  folder's key, the gamelists and custom_systems folders, and the per-system alternativeEmulator key;
- es-core/src/InputManager.cpp: pads matched by SDL GUID; es_input.xml, the per-pad bindings InputManager
  writes, is checked for its path's token only and not read;
- resources/systems/android/es_systems.xml and es_find_rules.xml: every system, its folder, its commands and
  their emulators' packages;
- es-core/src/ThemeData.cpp, ThemeData.h and utils/FileSystemUtil.cpp, and es-app/src/guis/GuiThemeDownloader.cpp: the folders it
  looks for themes in and which of them wins, the theme it falls back to, the folder names it passes over, its own
  transitions, font sizes and aspect ratios, the words it reads in a theme's capabilities.xml, and its theme list's address and
  the words it reads there;
- themes/<name>/capabilities.xml: what each theme in its source declares;
- its seven menus, for each key's name on screen, its choices and the menu it is in (reap.scan.apps.esdemenus), with a sweep of every other source
  file that sets a key.

Facts the code states are checked by their tokens, and a token that has gone is a ScanError naming the file
(docs/topics/scanning.md#building-or-fixing-a-scanner).
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import replace

from reap.appdata import (
    Alternative, Build, Command, Facts, Input, Key, Mover, Place, Scan, System, Theme, Themes, ThemeWords, UnreadableTheme, key_item, place_item,
    read_capabilities, system_item, theme_item,
)
from reap.errors import ScanError
from reap.scan.apps import esdemenus
from reap.scan.apps.cpp import compiled_lines, find, method, strip_comment
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, highest_tag
from reap.scan.tree import Tree

SOURCE = "https://gitlab.com/es-de/emulationstation-de.git"
BEYOND = ("es_input.xml, the per-pad bindings InputManager writes", "collections under the data folder",
          "a theme's own files, but for its capabilities.xml")
SETTINGS = "es-core/src/Settings.cpp"
VERSION = "es-core/src/ApplicationVersion.h"
CMAKE = "CMakeLists.txt"
MAIN = "es-app/src/main.cpp"
ANDROID_DOC = "ANDROID.md"
FILEDATA = "es-app/src/FileData.cpp"
SYSTEMDATA = "es-app/src/SystemData.cpp"
GAMELIST_PARSER = "es-app/src/GamelistFileParser.cpp"
INPUT_MANAGER = "es-core/src/InputManager.cpp"
THEME_DATA = "es-core/src/ThemeData.cpp"
THEME_HEADER = "es-core/src/ThemeData.h"
FILE_SYSTEM = "es-core/src/utils/FileSystemUtil.cpp"
DOWNLOADER = "es-app/src/guis/GuiThemeDownloader.cpp"
THEMES = "themes/"  # each theme in the source, a folder of its own
SYSTEMS = "resources/systems/android/es_systems.xml"
FIND_RULES = "resources/systems/android/es_find_rules.xml"
CFG = "es_settings.xml"
GAMELIST = "gamelist.xml"

# The macros an Android build defines, and every macro the #ifs of the files read line by line may name; any other is a scanner problem.
# USE_OPENGLES is inferred: CMake links OpenGL ES 3 only when GLES is on and ANDROID, so the closed Gradle build passes it. So is
# APPLICATION_UPDATER: CMake's default, which it takes back for the builds it names, and _build checks that Android's isn't one.
ANDROID_MACROS = frozenset({"__ANDROID__", "__linux__", "__unix__", "USE_OPENGLES", "APPLICATION_UPDATER"})
KNOWN_MACROS = ANDROID_MACROS | {"__IOS__", "__APPLE__", "_WIN64", "__FreeBSD__", "STEAM_DECK", "RETRODECK", "VIDEO_HW_DECODING", "APPIMAGE_BUILD",
                                 "__HAIKU__", "IS_PRERELEASE", "DEINIT_ON_LAUNCH", "GETTEXT_DUMMY_ENTRIES"}

_TYPES = {"Bool": "bool", "Int": "int", "Float": "float", "String": "string"}
_MAP = re.compile(r'^\s*m(Bool|Int|Float|String)Map\["([^"]+)"\]\s*=\s*\{(.*)$')
_ANY_MAP = re.compile(r"^\s*m\w*Map\[")  # a key definition, which _MAP must read
_DEFINED = re.compile(r"defined\s*\(\s*(\w+)\s*\)")
_QUOTED = re.compile(r'"([^"]*)"')
_STRING_DEFAULT = re.compile(r'^"((?:[^"\\]|\\.)*)"\s*,')
_NUMBER = re.compile(r"^-?\d+(\.\d+)?f?$")
_ARITHMETIC = re.compile(r"^(?!.*\*\*)[\d\s()*+\-]+$")  # digits and + - *, never **
_PACKAGE = re.compile(r'ANDROID_APPLICATION_ID="([^"]+)"')
_UPDATER_ON = 'option(APPLICATION_UPDATER "Set to OFF to build without the application updater" ON)'
_UPDATER_OFF_IF = "if(AUR_BUILD OR FLATPAK_BUILD OR RETRODECK OR HAIKU OR IOS OR CMAKE_SYSTEM_NAME MATCHES FreeBSD)"
_VERSION = re.compile(r'#define PROGRAM_VERSION_STRING\s+"([^"]+)"')
_EMULATOR = re.compile(r"%EMULATOR_([^%]+)%")  # ES-DE's own rule names: PLAY!, M64PLUS-FZ, MAME4DROID-2024
_CORE = re.compile(r"/cores/([^/\s]+?)(?:_libretro_android|_libretro)\.so")  # mesen-s, bsnes-jg: a core may hold a hyphen
_ROMPATH = "%ROMPATH%/"
# What main.cpp calls into the closed configurator, and the sentences of ANDROID.md the two picks are read from.
_CONFIGURATOR = (
    "Android::checkConfigurationNeeded()",
    "Android::startConfigurator()",
    "Android::setDataDirectories()",
    "Android::setROMDirectory()",
    "Android::getCreateSystemDirectories()",
)
_DATA_PHRASES = ("define an application data directory", "placed in the _ES-DE_ directory in the root of your device's internal storage")
_ROMS_PHRASES = ("select a ROMs directory", "named _ROMs_", "located in the root of you device's internal storage", "Android file selector GUI")  # the doc's "you"
_REOFFER = "rename either the ES-DE or ROMs directory as this will also trigger the configurator"
_SAVE_TOKENS = (
    '"/settings/es_settings.xml"',
    '(doc, mBoolMap, "bool")',
    '(doc, mIntMap, "int")',
    '(doc, mFloatMap, "float")',
    'doc.append_child("string")',
    'append_attribute("name")',
    'append_attribute("value")',
    "settingsSkipSaving.cbegin()",
)
# The themes folders an Android build looks in, in the order in which a later one's theme replaces an earlier one's.
_THEME_PATHS = (
    'userThemeDirectory {Utils::FileSystem::getInternalAppDataDirectory() + "/themes"};',
    'themePaths {Utils::FileSystem::getProgramDataPath() + "/themes", Utils::FileSystem::getAppDataDirectory() + "/themes", userThemeDirectory};',
    "for (auto path : themePaths) {",
    "sThemes[theme.getName()] = theme;",
)
_PASSED_OVER = re.compile(
    r'if \(themeDirName == "([^"]+)" \|\| \(themeDirName\.length\(\) >= (\d+) && '
    r'Utils::String::toLower\(themeDirName\.substr\(themeDirName\.length\(\) - \2, \2\)\) == "([^"]+)"\)\) continue;'
)
_ENTRY = re.compile(r'^\s*\{"([^"]+)"(?:, "[^"]*")?\}(?:,|(\};))\s*$')
_FALLBACK = re.compile(r'theme = sThemes\.find\("([^"]+)"\);')
_LIST_URL = re.compile(r'const std::string repositoryName \{"themes-list"\}; const std::string url \{"(https://[^"]+)"\};')
# What the downloader reads of that list and how it names a theme's folder, which reap.themelist goes by too.
_LIST_READ = (
    'const std::string themesFile {mThemeDirectory + "themes-list/themes.json"};',
    '#if defined(__ANDROID__) const std::vector<std::string> themeKeys {"themes", "themesAndroid"};',
    'themeEntry.reponame = theme["reponame"].GetString();', 'themeEntry.url = theme["url"].GetString();',
    "const std::string path {mThemeDirectory + repositoryName};", "git_clone(&repository, &url[0], &path[0], &cloneOptions);",
)
# What parseThemeCapabilities reads of a theme's file, which reap.appdata's read_capabilities reads too.
_CAPABILITIES = (
    '"/capabilities.xml"', 'doc.child("themeCapabilities")', 'themeCapabilities.child("aspectRatio")', 'themeCapabilities.child("fontSize")',
    'themeCapabilities.child("variant")', 'name == "all"', 'variant.child("selectable")', 'themeCapabilities.child("colorScheme")',
    'themeCapabilities.child("transitions")', 'transitions.child("selectable")', "bool selectable {true};", "if (!readTransitions.empty()) {",
    'themeCapabilities.child("suppressTransitionProfiles")', 'suppressTransitionProfiles.child("entry")',
)


def newest(cache: GitCache) -> Release:
    """The highest vN.N.N tag on GitLab; v1.0.0-alpha doesn't fit the pattern."""
    return highest_tag(cache, SOURCE, r"v(\d+)\.(\d+)\.(\d+)")


def is_secret(name: str) -> bool:
    """The scraper's user name and password, and the kiosk-mode passkey."""
    return "Password" in name or "Username" in name or name == "UIMode_passkey"


def scan(tree: Tree) -> Scan:
    read = tree.read
    settings = read(SETTINGS).splitlines()
    where: dict[str, str] = {}
    keys: list[Key] = []
    _keys(settings, _skip_saving(settings), keys, where)
    main = read(MAIN).splitlines()
    filedata = read(FILEDATA).splitlines()
    systemdata = read(SYSTEMDATA).splitlines()
    places: dict[str, Place] = {}
    _data_and_roms(main, read(ANDROID_DOC).splitlines(), filedata, places, where)
    _settings_file(settings, places, where)
    _gamelists(systemdata, read(GAMELIST_PARSER).splitlines(), places, keys, where)
    _folders(filedata, systemdata, {key.key[0] for key in keys if key.file == CFG}, places, where)
    _menus(tree, keys, where)
    systems = _systems(read(SYSTEMS), read(FIND_RULES), where)
    build, where["build"] = _build(read(CMAKE).splitlines())
    version, where["version"] = _version(read(VERSION).splitlines())
    input, where["input"] = _input(read(INPUT_MANAGER).splitlines())
    themes = _themes(tree, places, where)
    return Scan(Facts(build, version, places, input, tuple(keys), systems, themes=themes), where)


# --- reading the source ------------------------------------------------------------------------------


def _condition(expression: str, number: int, file: str = SETTINGS) -> bool:
    """Whether an Android build takes a #if. A macro the scanner doesn't know is a scanner problem."""

    def defined(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in KNOWN_MACROS:
            raise ScanError(f"{file}:{number}: #if names {name}, which this scanner doesn't know")
        return " True " if name in ANDROID_MACROS else " False "

    text = _DEFINED.sub(defined, expression).replace("!", " not ").replace("&&", " and ").replace("||", " or ")
    tokens = text.replace("(", " ( ").replace(")", " ) ").split()
    if not tokens or any(token not in ("True", "False", "not", "and", "or", "(", ")") for token in tokens):
        raise ScanError(f"{file}:{number}: can't read #if {expression.strip()}")
    try:
        return bool(eval(" ".join(tokens), {"__builtins__": {}}))  # only True, False, not, and, or and parentheses remain
    except SyntaxError as exc:
        raise ScanError(f"{file}:{number}: can't read #if {expression.strip()}") from exc


# --- keys --------------------------------------------------------------------------------------------


def _skip_saving(settings: list[str]) -> set[str]:
    """The keys ES-DE reads but never writes back: settingsSkipSaving."""
    start = find(settings, "settingsSkipSaving {", SETTINGS, "the never-saved keys list")
    names: set[str] = set()
    for line in settings[start:]:
        text = strip_comment(line)
        if "};" in text:
            return names
        names.update(_QUOTED.findall(text))
    raise ScanError(f"{SETTINGS}: settingsSkipSaving never ends")


def _default(kind: str, inner: str, number: int) -> str | None:
    """The first of the `{default, current}` pair, as ES-DE writes it to the file. An enum constant, which the
    file never holds, has no default."""
    inner = inner.strip()
    if kind == "string":
        match = _STRING_DEFAULT.match(inner)
        if match is None:
            raise ScanError(f"{SETTINGS}:{number}: can't read the string default {inner!r}")
        return match.group(1)
    first = inner.split(",")[0].strip()
    if kind == "bool":
        if first not in ("true", "false"):
            raise ScanError(f"{SETTINGS}:{number}: can't read the bool default {first!r}")
        return first
    if "::" in first:
        return None
    if _NUMBER.match(first):
        return first.rstrip("f")
    if _ARITHMETIC.match(first):
        try:
            return str(eval(first, {"__builtins__": {}}))  # digits, spaces, parentheses, * + - only
        except SyntaxError as exc:
            raise ScanError(f"{SETTINGS}:{number}: can't read the {kind} default {first!r}") from exc
    raise ScanError(f"{SETTINGS}:{number}: can't read the {kind} default {first!r}")


def _keys(settings: list[str], skip: set[str], keys: list[Key], where: dict[str, str]) -> None:
    """Every key setDefaults defines in an Android build, with its type and default."""
    start, end = method(settings, "void Settings::setDefaults()", SETTINGS)
    found: dict[str, int] = {}
    pending: tuple[int, str, str, str] | None = None  # (line, kind, name, the text after `{`) across lines
    for number, raw in compiled_lines(settings, start, end, _condition, SETTINGS):
        line = strip_comment(raw)
        if pending is None:
            match = _MAP.match(line)
            if match is None:
                if _ANY_MAP.match(line):
                    raise ScanError(f"{SETTINGS}:{number}: can't read this key definition")
                continue
            pending = (number, match.group(1), match.group(2), match.group(3))
        else:
            pending = (pending[0], pending[1], pending[2], pending[3] + " " + line.strip())
        first, kind, name, text = pending
        if "}" not in text:
            continue
        pending = None
        if name in found:
            raise ScanError(f"{SETTINGS}:{first}: {name} is defined twice in an Android build")
        found[name] = first
        keys.append(Key(CFG, (name,), _TYPES[kind], _default(_TYPES[kind], text[: text.index("}")], first), secret=is_secret(name), saved=name not in skip))
        where[key_item(CFG, (name,))] = f"{SETTINGS}:{first}"
    if pending is not None:
        raise ScanError(f"{SETTINGS}:{pending[0]}: the definition of {pending[2]} never closes")
    if not found:
        raise ScanError(f"{SETTINGS}: no keys found in setDefaults")


def _menus(tree: Tree, keys: list[Key], where: dict[str, str]) -> None:
    """Each key a menu sets, with what the menu says of it. One with a list of choices becomes an enum, held as the type it has."""
    shown = esdemenus.read(tree, _condition, {key.key[0]: key for key in keys})
    for index, key in enumerate(keys):
        if (menu := shown.get(key.key[0])) is None:
            continue
        keys[index] = replace(key, label=menu.label, menu_path=menu.menu_path, scale=menu.scale)
        if menu.values is not None:
            keys[index] = replace(keys[index], type="enum", values=menu.values, held_as="int" if key.type == "int" else None)
        where[key_item(CFG, key.key)] += f", {menu.where}"


# --- places ------------------------------------------------------------------------------------------


def _data_and_roms(main: list[str], doc: list[str], filedata: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """The two folders the closed configurator has you pick: the code's calls into it and the files it writes
    into them are checked in main.cpp, the defaults and the picker in ANDROID.md's sentences."""
    for token in _CONFIGURATOR:
        find(main, token, MAIN, "the start-up")
    find(main, '"/settings/es_settings.xml"', MAIN, "the start-up")
    find(main, 'getROMDirectory() + ".nomedia"', MAIN, "the start-up")
    find(filedata, "return AndroidVariables::sROMDirectory;", FILEDATA, "getROMDirectory")
    context = "the configurator's description"
    data_line = min(find(doc, phrase, ANDROID_DOC, context) for phrase in _DATA_PHRASES)
    roms_line = min(find(doc, phrase, ANDROID_DOC, context) for phrase in _ROMS_PHRASES)
    find(doc, _REOFFER, ANDROID_DOC, context)
    picker = (Mover("picker", kept="grant"),)
    places["data"] = Place("folder", purpose="data", at=(Alternative("shared", "ES-DE"),), moved_by=picker, marker="settings/es_settings.xml")
    where[place_item("data")] = f"{ANDROID_DOC}:{data_line}"
    places["roms"] = Place("folder", purpose="roms", at=(Alternative("shared", "ROMs"),), moved_by=picker, marker=".nomedia")
    where[place_item("roms")] = f"{ANDROID_DOC}:{roms_line}"


def _settings_file(settings: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """es_settings.xml, as saveFile writes it: one element per key named after its type, with name and value.
    saveFile writes the strings itself and the bools, ints and floats through saveMap; both skip
    settingsSkipSaving."""
    start, end = method(settings, "void Settings::saveFile()", SETTINGS)
    body = settings[start : end + 1]
    for token in _SAVE_TOKENS:
        find(body, token, SETTINGS, "saveFile")
    map_start = find(settings, "void saveMap(", SETTINGS, "the settings writer") - 1
    indent = settings[map_start][: len(settings[map_start]) - len(settings[map_start].lstrip())]
    map_end = next((index for index in range(map_start + 1, len(settings)) if settings[index].rstrip() == indent + "}"), None)
    if map_end is None:
        raise ScanError(f"{SETTINGS}: saveMap never ends")
    find(settings[map_start : map_end + 1], "settingsSkipSaving.cbegin()", SETTINGS, "saveMap")
    places[CFG] = Place("file", format="es_settings_xml", keys_from="own", at=(Alternative("data", "settings/es_settings.xml"),))
    where[place_item(CFG)] = f"{SETTINGS}:{start + find(body, _SAVE_TOKENS[0], SETTINGS, 'saveFile')}"


def _gamelists(systemdata: list[str], parser: list[str], places: dict[str, Place], keys: list[Key], where: dict[str, str]) -> None:
    """One gamelist.xml per system under the data folder, holding the system's alternativeEmulator label."""
    line = find(systemdata, '"/gamelists/"', SYSTEMDATA, "getGamelistPath")
    find(systemdata, '"/gamelist.xml"', SYSTEMDATA, "getGamelistPath")
    key_line = find(parser, 'doc.child("alternativeEmulator")', GAMELIST_PARSER, "the gamelist parser")
    for token in ('child("label")', 'doc.prepend_child("alternativeEmulator")'):
        find(parser, token, GAMELIST_PARSER, "the gamelist parser")
    places[GAMELIST] = Place(
        "file", format="es_gamelist_xml", keys_from="own", scope="system", layering="first", at=(Alternative("data", "gamelists/{system}/gamelist.xml"),)
    )
    where[place_item(GAMELIST)] = f"{SYSTEMDATA}:{line}"
    key = ("alternativeEmulator", "label")
    keys.append(Key(GAMELIST, key, "enum", values_from="systems"))
    where[key_item(GAMELIST, key)] = f"{GAMELIST_PARSER}:{key_line}"


def _folders(filedata: list[str], systemdata: list[str], cfg_keys: set[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """The media folder, moved by the key MediaDirectory, and the custom_systems folder, both under data."""
    if "MediaDirectory" not in cfg_keys:
        raise ScanError(f"{SETTINGS}: no MediaDirectory key, which moves the media folder")
    line = find(filedata, 'getString("MediaDirectory")', FILEDATA, "getMediaDirectory")
    find(filedata, '"/downloaded_media/"', FILEDATA, "getMediaDirectory")
    places["downloaded_media"] = Place("folder", at=(Alternative("data", "downloaded_media"),), moved_by=(Mover("key", CFG, ("MediaDirectory",)),))
    where[place_item("downloaded_media")] = f"{FILEDATA}:{line}"
    line = find(systemdata, '"/custom_systems"', SYSTEMDATA, "the custom systems folder")
    places["custom_systems"] = Place("folder", at=(Alternative("data", "custom_systems"),))
    where[place_item("custom_systems")] = f"{SYSTEMDATA}:{line}"


# --- systems -----------------------------------------------------------------------------------------


def _xml(text: str, file: str) -> ET.Element:
    try:
        return ET.fromstring(text)
    except ET.ParseError as exc:
        raise ScanError(f"{file}: not well-formed XML ({exc})") from exc


def _rules(text: str) -> dict[str, tuple[str, ...]]:
    """Each find rule's name and its Android packages, in ES-DE's order of preference."""
    root = _xml(text, FIND_RULES)
    if root.tag != "ruleList":
        raise ScanError(f"{FIND_RULES}: the root is {root.tag}, not ruleList")
    rules: dict[str, tuple[str, ...]] = {}
    for emulator in root.findall("emulator"):
        name = emulator.get("name")
        if not name:
            raise ScanError(f"{FIND_RULES}: an emulator has no name")
        packages: list[str] = []
        for rule in emulator.findall("rule"):
            if rule.get("type") != "androidpackage":
                continue
            for entry in rule.findall("entry"):
                package = (entry.text or "").strip().split("/")[0]
                if package and package not in packages:
                    packages.append(package)
        rules[name] = tuple(packages)
    if not rules:
        raise ScanError(f"{FIND_RULES}: no emulators")
    return rules


def _systems(systems_text: str, rules_text: str, where: dict[str, str]) -> dict[str, System]:
    """Every system in es_systems.xml: its folder under the ROM folder and its labelled commands. A PLACEHOLDER
    command has no label and is left out, so a system ES-DE lists but can't launch has no commands. Any other
    command without a label is a scanner problem."""
    root = _xml(systems_text, SYSTEMS)
    if root.tag != "systemList":
        raise ScanError(f"{SYSTEMS}: the root is {root.tag}, not systemList")
    rules = _rules(rules_text)
    lines = systems_text.splitlines()
    systems: dict[str, System] = {}
    for element in root.findall("system"):
        name = (element.findtext("name") or "").strip()
        path = (element.findtext("path") or "").strip()
        if not name:
            raise ScanError(f"{SYSTEMS}: a system has no name")
        if not path.startswith(_ROMPATH):
            raise ScanError(f"{SYSTEMS}: {name}'s path {path!r} isn't under %ROMPATH%")
        if name in systems:
            raise ScanError(f"{SYSTEMS}: {name} is listed twice")
        commands: list[Command] = []
        for command in element.findall("command"):
            label = command.get("label")
            text = command.text or ""
            if label is None:
                if text.strip().startswith("PLACEHOLDER"):
                    continue
                raise ScanError(f"{SYSTEMS}: {name} has an unlabelled command that isn't a PLACEHOLDER")
            emulator = match.group(1) if (match := _EMULATOR.search(text)) else None
            if emulator is not None and emulator not in rules:
                raise ScanError(f"{SYSTEMS}: {name}'s command {label!r} uses %EMULATOR_{emulator}%, which {FIND_RULES} has no rule for")
            if emulator is not None and rules[emulator] == ():
                raise ScanError(f"{SYSTEMS}: {name}'s command {label!r} uses %EMULATOR_{emulator}%, whose rule in {FIND_RULES} has no Android package")
            core = _CORE.search(text)
            if emulator == "RETROARCH" and core is None:
                raise ScanError(f"{SYSTEMS}: {name}'s command {label!r} launches RetroArch with no /cores/<core>_libretro… .so")
            commands.append(Command(label, emulator, rules.get(emulator, ()) if emulator else (), core.group(1) if core else None))
        systems[name] = System(path[len(_ROMPATH) :], tuple(commands))
        where[system_item(name)] = f"{SYSTEMS}:{find(lines, f'<name>{name}</name>', SYSTEMS, 'the system list')}"
    if not systems:
        raise ScanError(f"{SYSTEMS}: no systems")
    return systems


# --- themes ------------------------------------------------------------------------------------------


def _compiled(lines: list[str], signature: str, file: str) -> str:
    """A method's text as an Android build compiles it, without comments, each run of white space one space."""
    start, end = method(lines, signature, file)
    body = compiled_lines(lines, start, end, lambda expression, number: _condition(expression, number, file), file)
    return " ".join(" ".join(strip_comment(line) for _number, line in body).split())


def _holds(text: str, token: str, file: str, context: str) -> None:
    if token not in text:
        raise ScanError(f"{file}: {context} no longer has {token!r}")


def _one(pattern: re.Pattern[str], text: str, file: str, what: str) -> re.Match[str]:
    found = pattern.search(text)
    if found is None:
        raise ScanError(f"{file}: can't find {what}")
    return found


def _listed(lines: list[str], name: str) -> tuple[str, ...]:
    """One of ThemeData.cpp's lists of names, an entry to a line: each entry's first text, which is the name in a theme's file."""
    start = f"ThemeData::{name} {{"
    names: list[str] = []
    for number, line in enumerate(lines[find(lines, start, THEME_DATA, "the source") :], find(lines, start, THEME_DATA, "the source") + 1):
        entry = _ENTRY.match(strip_comment(line))
        if entry is None:
            raise ScanError(f"{THEME_DATA}:{number}: can't read this entry of {name}")
        names.append(entry[1])
        if entry[2]:
            return tuple(names)
    raise ScanError(f"{THEME_DATA}: {name} never ends")


def _themes(tree: Tree, places: dict[str, Place], where: dict[str, str]) -> Themes:
    """Where ES-DE keeps themes, and what its source says of them. Of the three folders, the one inside the app is no place,
    since adb can't list it. `downloaded_themes` is the app's external files folder by ES-DE's own name for it; that Android's
    getExternalFilesDir is behind that name is in the closed Android code, and was seen on a device."""
    data, downloader = tree.read(THEME_DATA).splitlines(), tree.read(DOWNLOADER).splitlines()
    populate = _compiled(data, "void ThemeData::populateThemes()", THEME_DATA)
    for token in _THEME_PATHS:
        _holds(populate, token, THEME_DATA, "populateThemes")
    own_name = find(tree.read(FILE_SYSTEM).splitlines(), "std::string getInternalAppDataDirectory()", FILE_SYSTEM, "the folders")
    after = tree.read(FILE_SYSTEM).splitlines()[own_name : own_name + 4]
    find(after, "return AndroidVariables::sExternalDataDirectory;", FILE_SYSTEM, "getInternalAppDataDirectory")
    downloading = " ".join(" ".join(strip_comment(line) for line in downloader).split())
    _holds(downloading, '#if defined(__ANDROID__) mThemeDirectory = Utils::FileSystem::getInternalAppDataDirectory() + "/themes";', DOWNLOADER, "the downloader")
    places["themes"] = Place("folder", at=(Alternative("data", "themes"),))
    places["downloaded_themes"] = Place("folder", at=(Alternative("app_external", "themes"),))
    found = find(data, "themePaths {Utils::FileSystem::getProgramDataPath()", THEME_DATA, "populateThemes")
    where[place_item("themes")] = where["themes"] = f"{THEME_DATA}:{found}"
    found = find(downloader, 'getInternalAppDataDirectory() + "/themes"', DOWNLOADER, "the downloader")
    where[place_item("downloaded_themes")] = f"{DOWNLOADER}:{found}"
    passed = _one(_PASSED_OVER, populate, THEME_DATA, "the folder names populateThemes passes over")
    if int(passed[2]) != len(passed[3]):
        raise ScanError(f"{THEME_DATA}: populateThemes compares the last {passed[2]} characters of a name with {passed[3]!r}")
    missing = _compiled(data, "const std::string ThemeData::getSystemThemeFile(const std::string& system)", THEME_DATA)
    fallback = _one(_FALLBACK, missing, THEME_DATA, "the theme getSystemThemeFile falls back to")[1]
    _holds(missing, 'Settings::getInstance()->setString("Theme", theme->first);', THEME_DATA, "getSystemThemeFile")
    for token in ('transitionsSetting == "automatic"', 'sSelectedAspectRatio == "automatic"'):
        find(data, token, THEME_DATA, "the theme's choices")
    reading = _compiled(data, "ThemeData::ThemeCapability ThemeData::parseThemeCapabilities(const std::string& path)", THEME_DATA)
    for token in _CAPABILITIES:
        _holds(reading, token, THEME_DATA, "parseThemeCapabilities")
    header = " ".join(" ".join(strip_comment(line) for line in tree.read(THEME_HEADER).splitlines()).split())
    _holds(header, "ThemeVariant() : selectable {false}", THEME_HEADER, "what a variant starts as")
    ratios = _listed(data, "sSupportedAspectRatios")
    if "automatic" not in ratios:
        raise ScanError(f"{THEME_DATA}: sSupportedAspectRatios no longer has automatic")
    words = ThemeWords(
        _listed(data, "sSupportedTransitionAnimations"), _listed(data, "sSupportedTransitions"), _listed(data, "sSupportedFontSizes"),
        tuple(ratio for ratio in ratios if ratio != "automatic"),
    )
    bundled: dict[str, Theme] = {}
    for path in tree.paths(THEMES):
        name, _, rest = path.removeprefix(THEMES).partition("/")
        if rest != "capabilities.xml":
            continue
        try:
            bundled[name] = read_capabilities(tree.read(path), words)
        except UnreadableTheme as exc:
            raise ScanError(f"{path}: {exc}") from exc
        where[theme_item(name)] = path
    if fallback not in bundled:
        raise ScanError(f"{THEMES}{fallback}/capabilities.xml isn't in the source, and ES-DE falls back to that theme")
    for token in _LIST_READ:
        _holds(downloading, token, DOWNLOADER, "the downloader")
    address = _one(_LIST_URL, downloading, DOWNLOADER, "the theme list's address")[1]
    return Themes(fallback, (passed[1], f"*{passed[3]}"), words, address, bundled)


# --- build, version, input ---------------------------------------------------------------------


def _build(cmake: list[str]) -> tuple[Build, str]:
    """The package CMake compiles in. ES-DE's Android build files are closed, so there is no flavor and no
    target SDK to read; the APK carries them. It builds with the updater, whose menu row ANDROID_MACROS counts on."""
    find(cmake, _UPDATER_ON, CMAKE, "the updater's option")
    for off in [number for number, line in enumerate(cmake, 1) if re.match(r"\s*(?:set|unset|option)\s*\(\s*APPLICATION_UPDATER\b", line) and _UPDATER_ON not in line]:
        if cmake[off - 2].strip() != _UPDATER_OFF_IF:
            raise ScanError(f"{CMAKE}:{off}: the updater is off in a build this scanner doesn't know, Android's perhaps")
    for number, line in enumerate(cmake, 1):
        match = _PACKAGE.search(line)
        if match:
            return Build(match.group(1), None, None), f"{CMAKE}:{number}"
    raise ScanError(f"{CMAKE}: no ANDROID_APPLICATION_ID")


def _version(header: list[str]) -> tuple[str, str]:
    for number, line in enumerate(header, 1):
        match = _VERSION.search(line)
        if match:
            return match.group(1), f"{VERSION}:{number}"
    raise ScanError(f"{VERSION}: no PROGRAM_VERSION_STRING")


def _input(input_manager: list[str]) -> tuple[Input, str]:
    """ES-DE matches a pad by its SDL GUID, with SDL's mapping database. It has no hotkey modifier."""
    line = find(input_manager, 'find_child_by_attribute("inputConfig", "deviceGUID"', INPUT_MANAGER, "loadInputConfig")
    find(input_manager, '"/settings/es_input.xml"', INPUT_MANAGER, "getConfigPath")
    return Input("by_guid", None), f"{INPUT_MANAGER}:{line}"
