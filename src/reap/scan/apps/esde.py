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
- es-core/src/InputManager.cpp: pads matched by SDL GUID;
- resources/systems/android/es_systems.xml and es_find_rules.xml: every system, its folder, its commands and
  their emulators' packages.

Facts the code states are checked by their tokens, and a token that has gone is a ScanError naming the file
(docs/topics/scanning.md#building-or-fixing-a-scanner).
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Callable

from reap.appdata import Alternative, Build, Command, Facts, Input, Key, Mover, Place, Scan, System, key_item, place_item, system_item
from reap.errors import ScanError
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, highest_tag

SOURCE = "https://gitlab.com/es-de/emulationstation-de.git"
SETTINGS = "es-core/src/Settings.cpp"
VERSION = "es-core/src/ApplicationVersion.h"
CMAKE = "CMakeLists.txt"
MAIN = "es-app/src/main.cpp"
ANDROID_DOC = "ANDROID.md"
FILEDATA = "es-app/src/FileData.cpp"
SYSTEMDATA = "es-app/src/SystemData.cpp"
GAMELIST_PARSER = "es-app/src/GamelistFileParser.cpp"
INPUT_MANAGER = "es-core/src/InputManager.cpp"
SYSTEMS = "resources/systems/android/es_systems.xml"
FIND_RULES = "resources/systems/android/es_find_rules.xml"
CFG = "es_settings.xml"
GAMELIST = "gamelist.xml"

# The macros an Android build defines, and every macro Settings.cpp's #ifs may name; any other is a scanner problem.
# USE_OPENGLES is inferred: CMake links OpenGL ES 3 only when GLES is on and ANDROID, so the closed Gradle build passes it.
ANDROID_MACROS = frozenset({"__ANDROID__", "__linux__", "__unix__", "USE_OPENGLES"})
KNOWN_MACROS = ANDROID_MACROS | {"__IOS__", "__APPLE__", "_WIN64", "__FreeBSD__", "STEAM_DECK", "RETRODECK", "VIDEO_HW_DECODING"}

_TYPES = {"Bool": "bool", "Int": "int", "Float": "float", "String": "string"}
_MAP = re.compile(r'^\s*m(Bool|Int|Float|String)Map\["([^"]+)"\]\s*=\s*\{(.*)$')
_ANY_MAP = re.compile(r"^\s*m\w*Map\[")  # a key definition, which _MAP must read
_DIRECTIVE = re.compile(r"^\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)$")
_DEFINED = re.compile(r"defined\s*\(\s*(\w+)\s*\)")
_QUOTED = re.compile(r'"([^"]*)"')
_STRING_DEFAULT = re.compile(r'^"((?:[^"\\]|\\.)*)"\s*,')
_NUMBER = re.compile(r"^-?\d+(\.\d+)?f?$")
_ARITHMETIC = re.compile(r"^(?!.*\*\*)[\d\s()*+\-]+$")  # digits and + - *, never **
_PACKAGE = re.compile(r'ANDROID_APPLICATION_ID="([^"]+)"')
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


def newest(cache: GitCache) -> Release:
    """The highest vN.N.N tag on GitLab; v1.0.0-alpha doesn't fit the pattern."""
    return highest_tag(cache, SOURCE, r"v(\d+)\.(\d+)\.(\d+)")


def is_secret(name: str) -> bool:
    """The scraper's user name and password, and the kiosk-mode passkey."""
    return "Password" in name or "Username" in name or name == "UIMode_passkey"


def scan(read: Callable[[str], str]) -> Scan:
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
    systems = _systems(read(SYSTEMS), read(FIND_RULES), where)
    build, where["build"] = _build(read(CMAKE).splitlines())
    version, where["version"] = _version(read(VERSION).splitlines())
    input, where["input"] = _input(read(INPUT_MANAGER).splitlines())
    return Scan(Facts(build, version, places, input, tuple(keys), systems), where)


# --- reading the source ------------------------------------------------------------------------------


def _find(lines: list[str], token: str, file: str, context: str) -> int:
    """The 1-based line of the first line holding `token`; its absence is a scanner problem."""
    for number, line in enumerate(lines, 1):
        if token in line:
            return number
    raise ScanError(f"{file}: {context} no longer has {token!r}")


def _method(lines: list[str], signature: str, file: str) -> tuple[int, int]:
    """0-based (start, end) of a method: its signature line to the next line that is a lone `}`."""
    for index, line in enumerate(lines):
        if line.strip() == signature:
            for end in range(index + 1, len(lines)):
                if lines[end].rstrip() == "}":
                    return index, end
            raise ScanError(f"{file}: {signature} never ends")
    raise ScanError(f"{file}: no {signature}")


def _strip_comment(line: str) -> str:
    """The line without a trailing // comment, leaving // inside a string alone."""
    quoted = False
    for index, char in enumerate(line):
        if char == '"' and (index == 0 or line[index - 1] != "\\"):
            quoted = not quoted
        elif not quoted and line.startswith("//", index):
            return line[:index]
    return line


def _condition(expression: str, number: int) -> bool:
    """Whether an Android build takes a #if. A macro the scanner doesn't know is a scanner problem."""

    def defined(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in KNOWN_MACROS:
            raise ScanError(f"{SETTINGS}:{number}: #if names {name}, which this scanner doesn't know")
        return " True " if name in ANDROID_MACROS else " False "

    text = _DEFINED.sub(defined, expression).replace("!", " not ").replace("&&", " and ").replace("||", " or ")
    tokens = text.replace("(", " ( ").replace(")", " ) ").split()
    if not tokens or any(token not in ("True", "False", "not", "and", "or", "(", ")") for token in tokens):
        raise ScanError(f"{SETTINGS}:{number}: can't read #if {expression.strip()}")
    try:
        return bool(eval(" ".join(tokens), {"__builtins__": {}}))  # only True, False, not, and, or and parentheses remain
    except SyntaxError as exc:
        raise ScanError(f"{SETTINGS}:{number}: can't read #if {expression.strip()}") from exc


def _android_lines(lines: list[str], start: int, end: int) -> list[tuple[int, str]]:
    """(1-based line, text) of the lines an Android build compiles between two 0-based indices, following
    #if, #ifdef, #ifndef, #elif, #else and #endif."""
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
            holds = _condition(rest, number)
            stack.append([enclosing, holds, enclosing and holds])
        elif not stack:
            raise ScanError(f"{SETTINGS}:{number}: #{word} without #if")
        elif word == "elif":
            enclosing, taken, _ = stack[-1]
            holds = _condition(rest, number) and not taken
            stack[-1] = [enclosing, taken or holds, enclosing and holds]
        elif word == "else":
            enclosing, taken, _ = stack[-1]
            stack[-1] = [enclosing, True, enclosing and not taken]
        else:
            stack.pop()
    if stack:
        raise ScanError(f"{SETTINGS}: a #if in setDefaults never ends")
    return out


# --- keys --------------------------------------------------------------------------------------------


def _skip_saving(settings: list[str]) -> set[str]:
    """The keys ES-DE reads but never writes back: settingsSkipSaving."""
    start = _find(settings, "settingsSkipSaving {", SETTINGS, "the never-saved keys list")
    names: set[str] = set()
    for line in settings[start:]:
        text = _strip_comment(line)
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
    start, end = _method(settings, "void Settings::setDefaults()", SETTINGS)
    found: dict[str, int] = {}
    pending: tuple[int, str, str, str] | None = None  # (line, kind, name, the text after `{`) across lines
    for number, raw in _android_lines(settings, start, end):
        line = _strip_comment(raw)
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


# --- places ------------------------------------------------------------------------------------------


def _data_and_roms(main: list[str], doc: list[str], filedata: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """The two folders the closed configurator has you pick: the code's calls into it and the files it writes
    into them are checked in main.cpp, the defaults and the picker in ANDROID.md's sentences."""
    for token in _CONFIGURATOR:
        _find(main, token, MAIN, "the start-up")
    _find(main, '"/settings/es_settings.xml"', MAIN, "the start-up")
    _find(main, 'getROMDirectory() + ".nomedia"', MAIN, "the start-up")
    _find(filedata, "return AndroidVariables::sROMDirectory;", FILEDATA, "getROMDirectory")
    context = "the configurator's description"
    data_line = min(_find(doc, phrase, ANDROID_DOC, context) for phrase in _DATA_PHRASES)
    roms_line = min(_find(doc, phrase, ANDROID_DOC, context) for phrase in _ROMS_PHRASES)
    _find(doc, _REOFFER, ANDROID_DOC, context)
    picker = (Mover("picker", kept="grant"),)
    places["data"] = Place("folder", purpose="data", at=(Alternative("shared", "ES-DE"),), moved_by=picker, marker="settings/es_settings.xml")
    where[place_item("data")] = f"{ANDROID_DOC}:{data_line}"
    places["roms"] = Place("folder", purpose="roms", at=(Alternative("shared", "ROMs"),), moved_by=picker, marker=".nomedia")
    where[place_item("roms")] = f"{ANDROID_DOC}:{roms_line}"


def _settings_file(settings: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """es_settings.xml, as saveFile writes it: one element per key named after its type, with name and value.
    saveFile writes the strings itself and the bools, ints and floats through saveMap; both skip
    settingsSkipSaving."""
    start, end = _method(settings, "void Settings::saveFile()", SETTINGS)
    body = settings[start : end + 1]
    for token in _SAVE_TOKENS:
        _find(body, token, SETTINGS, "saveFile")
    map_start = _find(settings, "void saveMap(", SETTINGS, "the settings writer") - 1
    indent = settings[map_start][: len(settings[map_start]) - len(settings[map_start].lstrip())]
    map_end = next((index for index in range(map_start + 1, len(settings)) if settings[index].rstrip() == indent + "}"), None)
    if map_end is None:
        raise ScanError(f"{SETTINGS}: saveMap never ends")
    _find(settings[map_start : map_end + 1], "settingsSkipSaving.cbegin()", SETTINGS, "saveMap")
    places[CFG] = Place("file", format="es_settings_xml", keys_from="own", at=(Alternative("data", "settings/es_settings.xml"),))
    where[place_item(CFG)] = f"{SETTINGS}:{start + _find(body, _SAVE_TOKENS[0], SETTINGS, 'saveFile')}"


def _gamelists(systemdata: list[str], parser: list[str], places: dict[str, Place], keys: list[Key], where: dict[str, str]) -> None:
    """One gamelist.xml per system under the data folder, holding the system's alternativeEmulator label."""
    line = _find(systemdata, '"/gamelists/"', SYSTEMDATA, "getGamelistPath")
    _find(systemdata, '"/gamelist.xml"', SYSTEMDATA, "getGamelistPath")
    key_line = _find(parser, 'doc.child("alternativeEmulator")', GAMELIST_PARSER, "the gamelist parser")
    for token in ('child("label")', 'doc.prepend_child("alternativeEmulator")'):
        _find(parser, token, GAMELIST_PARSER, "the gamelist parser")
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
    line = _find(filedata, 'getString("MediaDirectory")', FILEDATA, "getMediaDirectory")
    _find(filedata, '"/downloaded_media/"', FILEDATA, "getMediaDirectory")
    places["downloaded_media"] = Place("folder", at=(Alternative("data", "downloaded_media"),), moved_by=(Mover("key", CFG, ("MediaDirectory",)),))
    where[place_item("downloaded_media")] = f"{FILEDATA}:{line}"
    line = _find(systemdata, '"/custom_systems"', SYSTEMDATA, "the custom systems folder")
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
        where[system_item(name)] = f"{SYSTEMS}:{_find(lines, f'<name>{name}</name>', SYSTEMS, 'the system list')}"
    if not systems:
        raise ScanError(f"{SYSTEMS}: no systems")
    return systems


# --- build, version, input ---------------------------------------------------------------------


def _build(cmake: list[str]) -> tuple[Build, str]:
    """The package CMake compiles in. ES-DE's Android build files are closed, so there is no flavor and no
    target SDK to read; the APK carries them."""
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
    line = _find(input_manager, 'find_child_by_attribute("inputConfig", "deviceGUID"', INPUT_MANAGER, "loadInputConfig")
    _find(input_manager, '"/settings/es_input.xml"', INPUT_MANAGER, "getConfigPath")
    return Input("by_guid", None), f"{INPUT_MANAGER}:{line}"
