"""PPSSPP's scanner: its keys and places, read from PPSSPP's source.

At the release's commit it reads:
- Core/Config.cpp: every ppsspp.ini key, from the ConfigSetting tables under the #ifs an Android `normal` arm64
  build takes, with g_sectionMeta for each table's section(s); the never-saved and per-game flags; the file
  names; that a save loads the file first (foreign lines stay); the numbered [Recent], [PinnedPaths] and
  [PostShaderList] keys; the GraphicsBackend translator; that a block which resets itself reads its keys with
  no per-setting default, and the members its reset sets apart for a .Portrait block, which have no default
  there; that the per-game file saves and loads the whole control map;
- Core/ConfigSettings.h and .cpp: the flag values, the never-saved check, and that a touch position takes its
  line's X and Y whenever its section is missing;
- UI/GamepadEmu.cpp: that InitPadLayout computes a touch position's scale from the screen, so its Scale key has
  no default;
- Core/Config.h: each member's C++ type, which is the key's type, and the initializers the three block structs
  reset to, which are their keys' defaults;
- Core/ConfigValues.h, Core/HLE/sceUtility.h and Common/Log.h: the named constants defaults use;
- Common/Log/LogManager.cpp: the [Log] keys;
- Core/KeyMap.cpp and Common/Input/InputState.{h,cpp}: controls.ini's names under their #ifs, and the
  binding encoding;
- InputDeviceState.java and Core/KeyMap.cpp: the input: every pad is device 10, and the default map is picked
  by the device's name;
- UI/NativeApp.cpp, android/jni/app-android.cpp, PpssppActivity.java, DocumentResultProxyActivity.java,
  Core/Util/MemStick.cpp and UI/MemStickScreen.cpp: the memstick's default per storage mode, the SDK
  threshold, the picker with its persisted grant, the private memstick_dir.txt, and the "Skip for now" choice;
- UI/GameBrowser.cpp and android/jni/app-android.cpp: the ROM folder, picked with the game browser's Browse button in
  the same folder picker, whose grant the app keeps;
- Core/Util/PathUtil.cpp and Core/Util/RecentFiles.cpp: the folders under the memstick, the PSP folder-name
  rule, the per-game file, the recent-files keys;
- android/build.gradle.kts and README.md: the build, and the version. The tree holds no version string; the
  README's "What's new in" heading names the release, and the APK's versionName keeps the tag's v.

Facts the code states are checked by their tokens, and a token that has gone is a ScanError naming the file
(docs/topics/scanning.md#building-or-fixing-a-scanner).
"""

from __future__ import annotations

import re
from typing import Callable, NamedTuple

from reap.appdata import Alternative, Build, Facts, Input, Key, ListRule, Mover, Place, Scan, key_item, place_item
from reap.errors import ScanError
from reap.scan.apps.cpp import compiled_lines, find, strip_comment
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, highest_tag
from reap.scan.tree import Tree

SOURCE = "https://github.com/hrydgard/ppsspp.git"
BEYOND = ("the per-game config and controls files' contents: they take ppsspp.ini's and controls.ini's keys",)
CONFIG = "Core/Config.cpp"
CONFIG_H = "Core/Config.h"
SETTINGS_H = "Core/ConfigSettings.h"
SETTINGS_CPP = "Core/ConfigSettings.cpp"
GAMEPAD_EMU = "UI/GamepadEmu.cpp"
VALUES_H = "Core/ConfigValues.h"
UTILITY_H = "Core/HLE/sceUtility.h"
LOG_H = "Common/Log.h"
LOG_MANAGER = "Common/Log/LogManager.cpp"
KEYMAP = "Core/KeyMap.cpp"
INPUT_STATE_H = "Common/Input/InputState.h"
INPUT_STATE = "Common/Input/InputState.cpp"
INPUT_DEVICE = "android/src/org/ppsspp/ppsspp/InputDeviceState.java"
PATH_UTIL = "Core/Util/PathUtil.cpp"
RECENT = "Core/Util/RecentFiles.cpp"
NATIVE_APP = "UI/NativeApp.cpp"
APP_ANDROID = "android/jni/app-android.cpp"
ACTIVITY = "android/src/org/ppsspp/ppsspp/PpssppActivity.java"
PROXY = "android/src/org/ppsspp/ppsspp/DocumentResultProxyActivity.java"
MEMSTICK = "Core/Util/MemStick.cpp"
MEMSTICK_SCREEN = "UI/MemStickScreen.cpp"
GAME_BROWSER = "UI/GameBrowser.cpp"
GRADLE = "android/build.gradle.kts"
README = "README.md"
INI = "ppsspp.ini"
CONTROLS = "controls.ini"
GAME_CONFIG = "game_config"
GAME_CONTROLS = "game_controls"
FLAVOR = "normal"
SECRETS = frozenset({"AchievementsToken", "AchievementsUserName", "InfrastructureUsername", "NickName"})

# What an Android `normal` arm64 build defines: which PPSSPP_PLATFORM(), PPSSPP_ARCH() and defined() names hold.
# A name outside the known sets is a scanner problem.
ANDROID_PLATFORMS = frozenset({"ANDROID"})
KNOWN_PLATFORMS = ANDROID_PLATFORMS | {"IOS", "IOS_APP_STORE", "WINDOWS", "SWITCH", "MAC", "UWP", "LINUX"}
ANDROID_ARCHES = frozenset({"ARM64", "64BIT"})
KNOWN_ARCHES = ANDROID_ARCHES | {"ARM", "X86", "AMD64", "32BIT"}
ANDROID_DEFINED = frozenset({"MOBILE_DEVICE"})
KNOWN_DEFINED = ANDROID_DEFINED | {"USING_WIN_UI", "USING_QT_UI", "SDL", "_WIN32", "GOLD", "OPENXR", "ANDROID_LEGACY"}

_MACRO = re.compile(r"PPSSPP_(PLATFORM|ARCH)\s*\(\s*(\w+)\s*\)|defined\s*\(\s*(\w+)\s*\)")
_TABLE = re.compile(r"^static const ConfigSetting (\w+)\[\] = \{\s*$")
_META_START = "static const ConfigSectionMeta g_sectionMeta[] = {"
_META_ROW = re.compile(r'^\s*\{\s*&g_Config(?:\.\w+(?:\[\d+\])?)?,\s*(\w+),\s*ARRAY_SIZE\((\w+)\),\s*"([^"]+)"')
_SETTING = re.compile(r"^\s*ConfigSetting\((.*)\),\s*$")
_SETTING_MACRO = re.compile(r"^SETTING(?:_IDX)?\(\s*(g_Config(?:\.\w+(?:\[\d+\])?)?)\s*,\s*(\w+)(?:\[\d+\])?\s*(?:,\s*\d+\s*)?\)$")
_BLOCK = re.compile(r"^g_Config(?:\.(\w+)(?:\[\d+\])?)?$")
_FLAG = re.compile(r"^CfgFlag::(\w+)$")
_FLAGS = frozenset({"DEFAULT", "DONT_SAVE", "PER_GAME", "REPORT"})
_STRUCT = re.compile(r"^struct (\w+) : public ConfigBlock \{")
_MEMBER = re.compile(r"^\s*((?:std::)?[\w:]+(?:<[\w:<>\s]*>)?)\s+(\w+)(?:\[[^\]]*\])?(?:\s*=\s*([^;]+?))?\s*;")
_RESETS = "bool CanResetToDefault() const override { return true; }"
_RESET_TOKEN = "if (configBlock->ResetToDefault(meta.section)) {"
_NO_LINE_DEFAULTS = "applyDefaultPerSetting = false;"
_TOUCH_READS = tuple(f"!section || (!section->Get({ini}, &touchPos->{member}) && applyDefaultIfMissing)" for ini, member in (("iniKey_", "x"), ("ini2_", "y")))
_PAD_SCALE = "touch->scale = scale * extraScale;"
_PORTRAIT = 'if (endsWith(blockName, ".Portrait")) {'
_RESET_METHOD = re.compile(r"^bool (\w+)::ResetToDefault\(std::string_view blockName\) \{$")
_ASSIGNMENT = re.compile(r"^(\w+) = [^;]+;$")
_CONSTEXPR = re.compile(r"^constexpr int (\w+) = (-?\d+);")
_DEFINE = re.compile(r"^#define\s+(\w+)\s+(-?\d+)\b")
_ENUM = re.compile(r"^enum(?: class)?(?: (\w+))?(?:\s*:\s*\w+)?\s*\{")
_ENUMERATOR = re.compile(r"^\s*(\w+)(?:\s*=\s*(.+?))?\s*,?\s*$")
_SHIFT = re.compile(r"^\(?\s*\d+\s*<<\s*\d+\s*\)?$")
_CAST = re.compile(r"^\((?:int|bool|float|uint32_t|uint64_t)\)\s*")
_INT = re.compile(r"^-?\d+$")
_FLOAT = re.compile(r"^-?\d+\.\d+f?$")
_TOUCH_DEFAULT = re.compile(r"^static const ConfigTouchPos (\w+) = \{\s*([^,]+?),\s*([^,]+?),\s*([^,]+?),\s*(?:true|false)\s*\};")
_TRANSLATOR = re.compile(r"^typedef ConfigTranslator<(\w+), \w+, \w+> (\w+);")
_WRITTEN_AS_TOKEN = 'return StringFromInt(v) + " (" + FTo(T(v)) + ")";'
_WRITTEN_AS = "{value} ({label})"
_LOG_NAMES = "static const char * const g_logTypeNames[] = {"
_QUOTED = re.compile(r'"([^"]*)"')
_BUTTON_NAMES = "const KeyMap_IntStrPair psp_button_names[] = {"
_BUTTON = re.compile(r'^\s*\{\s*\w+,\s*"([^"]+)"\s*\},?\s*$')
_THRESHOLD = re.compile(r"if \(androidVersion >= (\d+)\)")
_APP_ID = re.compile(r'^\s*applicationId = "([^"]+)"')
_TARGET = re.compile(r"^\s*targetSdk = (\d+)")
_VERSION = re.compile(r"^What's new in (\d+\.\d+(?:\.\d+)?)\s*$")

# A key's form from its member's C++ type. hex32 and hex64 are the type `hex` at PPSSPP's two widths.
_FORMS = {
    "bool": "bool",
    "int": "int",
    "float": "float",
    "uint32_t": "hex32",
    "uint64_t": "hex64",
    "std::string": "string",
    "std::vector<std::string>": "string",
    "Path": "path",
}
_TOUCH_FORMS = ("float", "float", "float", "bool")  # X, Y, Scale, Show
_BUTTON_FORMS = ("hex64", "int", "int", "bool", "bool")  # Mapping, Image, Shape, Toggle, Repeat


class _Member(NamedTuple):
    ctype: str
    init: str | None


def newest(cache: GitCache) -> Release:
    """The highest vN.N or vN.N.N tag on GitHub; git-describe shapes such as v1.5.4-1041-ga16a7f0 don't fit."""
    return highest_tag(cache, SOURCE, r"v(\d+)\.(\d+)(?:\.(\d+))?")


def is_secret(name: str) -> bool:
    """The RetroAchievements token and user name, the infrastructure user name, and the PSP nickname other
    players see."""
    return name in SECRETS


def scan(tree: Tree) -> Scan:
    read = tree.read
    config = read(CONFIG).splitlines()
    where: dict[str, str] = {}
    constants = _constants((VALUES_H, read(VALUES_H).splitlines()), (UTILITY_H, read(UTILITY_H).splitlines()), (LOG_H, read(LOG_H).splitlines()))
    structs, resets = _structs(read(CONFIG_H).splitlines())
    settings_cpp = read(SETTINGS_CPP).splitlines()
    _flags_and_writer(read(SETTINGS_H).splitlines(), settings_cpp)
    _default_rules(config, settings_cpp, read(GAMEPAD_EMU).splitlines())
    keys: list[Key] = []
    _table_keys(config, constants, structs, resets, keys, where)
    _log_keys(read(LOG_MANAGER).splitlines(), config, constants, keys, where)
    _numbered_keys(config, read(RECENT).splitlines(), keys, where)
    keymap = read(KEYMAP).splitlines()
    _control_keys(keymap, config, read(INPUT_STATE).splitlines(), read(INPUT_STATE_H).splitlines(), keys, where)
    places: dict[str, Place] = {}
    path_util = read(PATH_UTIL).splitlines()
    _memstick(
        read(NATIVE_APP).splitlines(),
        read(APP_ANDROID).splitlines(),
        read(ACTIVITY).splitlines(),
        read(PROXY).splitlines(),
        read(MEMSTICK).splitlines(),
        read(MEMSTICK_SCREEN).splitlines(),
        path_util,
        places,
        where,
    )
    _roms(read(GAME_BROWSER).splitlines(), read(APP_ANDROID).splitlines(), places, where)
    _files(config, path_util, places, where)
    build, where["build"] = _build(read(GRADLE).splitlines())
    version, where["version"] = _version(read(README).splitlines())
    input, where["input"] = _input(read(INPUT_DEVICE).splitlines(), keymap)
    return Scan(Facts(build, version, places, input, tuple(keys)), where)


# --- the build's #ifs ---------------------------------------------------------------------------------


def _condition_in(file: str) -> Callable[[str, int], bool]:
    """Whether an Android normal arm64 build takes a #if in `file`. A name the scanner doesn't know is a scanner
    problem, so a new platform can't silently keep or drop a key."""

    def condition(expression: str, number: int) -> bool:
        def macro(match: re.Match[str]) -> str:
            family, name, defined = match.group(1), match.group(2), match.group(3)
            if defined is not None:
                known, android, label = KNOWN_DEFINED, ANDROID_DEFINED, defined
            elif family == "PLATFORM":
                known, android, label = KNOWN_PLATFORMS, ANDROID_PLATFORMS, name
            else:
                known, android, label = KNOWN_ARCHES, ANDROID_ARCHES, name
            if label not in known:
                raise ScanError(f"{file}:{number}: #if names {label}, which this scanner doesn't know")
            return " True " if label in android else " False "

        text = _MACRO.sub(macro, expression).replace("!", " not ").replace("&&", " and ").replace("||", " or ")
        tokens = text.replace("(", " ( ").replace(")", " ) ").split()
        if not tokens or any(token not in ("True", "False", "not", "and", "or", "(", ")") for token in tokens):
            raise ScanError(f"{file}:{number}: can't read #if {expression.strip()}")
        try:
            return bool(eval(" ".join(tokens), {"__builtins__": {}}))  # only True, False, not, and, or and parentheses remain
        except SyntaxError as exc:
            raise ScanError(f"{file}:{number}: can't read #if {expression.strip()}") from exc

    return condition


# --- the headers: constants, members, flags -----------------------------------------------------------


def _integer(expression: str, constants: dict[str, int]) -> int | None:
    """An enumerator's value: a number, a shift such as (1 << 3), or a constant already read; else None."""
    if _INT.match(expression):
        return int(expression)
    if _SHIFT.match(expression):
        return int(eval(expression, {"__builtins__": {}}))  # digits, spaces, parentheses and << only
    return constants.get(expression)


def _constants(*files: tuple[str, list[str]]) -> dict[str, int]:
    """Every `constexpr int`, integer `#define` and enumerator in the headers, by name and, for an enum, by
    `Enum::NAME` too. An enumerator the reader can't value (a macro inside the enum, an expression it doesn't
    read, a line it can't read, such as two enumerators on one line) stops that enum there, so a default
    naming a later one is a scanner problem rather than a guess."""
    values: dict[str, int] = {}
    for _file, lines in files:
        enum: str | None = None
        next_value, broken = 0, False
        for raw in lines:
            line = strip_comment(raw)
            if enum is None:
                for pattern in (_CONSTEXPR, _DEFINE):
                    match = pattern.match(line)
                    if match:
                        values[match.group(1)] = int(match.group(2))
                match = _ENUM.match(line)
                if match:
                    enum, next_value, broken = match.group(1) or "", 0, False
                continue
            if line.strip() == "};":
                enum = None
                continue
            if line.lstrip().startswith("#"):
                broken = True
                continue
            if not line.strip() or broken:
                continue
            match = _ENUMERATOR.match(line)
            if match is None:
                broken = True
                continue
            name, expression = match.group(1), match.group(2)
            if expression is not None:
                value = _integer(expression.strip(), values)
                if value is None:
                    broken = True
                    continue
                next_value = value
            values[name] = next_value
            if enum:
                values[f"{enum}::{name}"] = next_value
            next_value += 1
    return values


def _structs(config_h: list[str]) -> tuple[dict[str, dict[str, _Member]], set[str]]:
    """Each ConfigBlock struct's members (C++ type and initializer), and which structs reset to their
    initializers (CanResetToDefault). A CanResetToDefault line in any other form is a scanner problem, so a
    reformat can't silently switch a struct to its line literals."""
    structs: dict[str, dict[str, _Member]] = {}
    resets: set[str] = set()
    current: str | None = None
    for number, raw in enumerate(config_h, 1):
        line = strip_comment(raw)
        if "CanResetToDefault" in line and line.strip() != _RESETS:
            raise ScanError(f"{CONFIG_H}:{number}: can't read this CanResetToDefault line")
        if current is None:
            match = _STRUCT.match(line)
            if match:
                current = match.group(1)
                structs[current] = {}
            continue
        if line.startswith("};"):
            current = None
            continue
        if _RESETS in line:
            resets.add(current)
            continue
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", "enum", "constexpr", "virtual", "static", "public:", "private:")) or "(" in stripped.split("=")[0]:
            continue
        match = _MEMBER.match(line)
        if match:
            structs[current][match.group(2)] = _Member(match.group(1), match.group(3))
    if "Config" not in structs:
        raise ScanError(f"{CONFIG_H}: no struct Config")
    return structs, resets


def _flags_and_writer(settings_h: list[str], settings_cpp: list[str]) -> None:
    """The flag values the tables name, and that a never-saved key is skipped on write."""
    for token in ("enum class CfgFlag", "DONT_SAVE = 1,", "PER_GAME = 2,"):
        find(settings_h, token, SETTINGS_H, "the setting flags")
    find(settings_cpp, "if (!SaveSetting()) {", SETTINGS_CPP, "WriteToIniSection")


def _default_rules(config: list[str], settings_cpp: list[str], gamepad_emu: list[str]) -> None:
    """The facts the stored defaults rest on: a block that resets itself reads its keys with no per-setting
    default, so a resetting struct's keys default to its initializers; a touch position takes its line's X and
    Y whenever its section is missing, whatever applyDefaultIfMissing says, so a fresh file gets the line's;
    and InitPadLayout computes a fresh touch position's scale from the screen, so its Scale has no default.
    The .Portrait reset is read where its keys are, in _portrait_reset."""
    reset = find(config, _RESET_TOKEN, CONFIG, "ReadAllSettings")
    find(config[reset : reset + 1], _NO_LINE_DEFAULTS, CONFIG, "ReadAllSettings")
    for token in _TOUCH_READS:
        find(settings_cpp, token, SETTINGS_CPP, "ReadFromIniSection")
    find(gamepad_emu, _PAD_SCALE, GAMEPAD_EMU, "InitPadLayout")


def _portrait_reset(config: list[str], structs: dict[str, dict[str, _Member]]) -> dict[str, set[str]]:
    """The members each ResetToDefault sets apart for a .Portrait block, by struct, read from every .Portrait
    branch: the reset overrides the struct's initializers there, so their keys in a .Portrait section have no
    default. A branch outside a ResetToDefault, a line in it other than an assignment, or a member its struct
    doesn't declare as a plain member, is a scanner problem."""
    branches = [number for number, raw in enumerate(config, 1) if _PORTRAIT in strip_comment(raw)]
    if not branches:
        raise ScanError(f"{CONFIG}: the portrait reset no longer has {_PORTRAIT!r}")
    resets: dict[str, set[str]] = {}
    for line in branches:
        struct = None
        for raw in reversed(config[: line - 1]):
            if raw.rstrip() == "}":
                break
            match = _RESET_METHOD.match(raw.rstrip())
            if match:
                struct = match.group(1)
                break
        if struct is None:
            raise ScanError(f"{CONFIG}:{line}: the .Portrait branch isn't in a ResetToDefault")
        members = resets.setdefault(struct, set())
        for number, raw in enumerate(config[line:], line + 1):
            text = strip_comment(raw).strip()
            if text == "}":
                break
            if not text:
                continue
            match = _ASSIGNMENT.match(text)
            if match is None:
                raise ScanError(f"{CONFIG}:{number}: can't read this line of the .Portrait reset")
            name = match.group(1)
            member = structs.get(struct, {}).get(name)
            if member is None:
                raise ScanError(f"{CONFIG}:{number}: the .Portrait reset sets {name}, which {struct} doesn't declare in {CONFIG_H}")
            if member.ctype not in _FORMS:
                raise ScanError(f"{CONFIG}:{number}: the .Portrait reset sets {struct}'s {name}, a {member.ctype}, which isn't a plain member")
            members.add(name)
        else:
            raise ScanError(f"{CONFIG}:{line}: the .Portrait branch never ends")
    return resets


# --- the tables ---------------------------------------------------------------------------------------


def _args(text: str, number: int) -> list[str]:
    """A C++ argument list split at its top-level commas, quotes, parentheses and braces respected."""
    args: list[str] = []
    current, depth, quoted = "", 0, False
    for char in text:
        if char == '"':
            quoted = not quoted
        elif not quoted:
            if char in "({[":
                depth += 1
            elif char in ")}]":
                depth -= 1
            elif char == "," and depth == 0:
                args.append(current.strip())
                current = ""
                continue
        current += char
    if quoted or depth != 0:
        raise ScanError(f"{CONFIG}:{number}: can't read this setting line")
    args.append(current.strip())
    return args


def _tables(config: list[str]) -> dict[str, tuple[int, int]]:
    """Each ConfigSetting table: 0-based indices of its `= {` line and its `};` line."""
    tables: dict[str, tuple[int, int]] = {}
    for index, line in enumerate(config):
        match = _TABLE.match(line)
        if match is None:
            continue
        end = next((i for i in range(index + 1, len(config)) if config[i].rstrip() == "};"), None)
        if end is None:
            raise ScanError(f"{CONFIG}:{index + 1}: the table {match.group(1)} never ends")
        tables[match.group(1)] = (index, end)
    if not tables:
        raise ScanError(f"{CONFIG}: no ConfigSetting tables")
    return tables


def _sections(config: list[str], tables: dict[str, tuple[int, int]]) -> dict[str, list[str]]:
    """Each table's section name(s), from g_sectionMeta: a table read into two blocks has two sections."""
    start = find(config, _META_START, CONFIG, "the section table")
    sections: dict[str, list[str]] = {name: [] for name in tables}
    for number, raw in enumerate(config[start:], start + 1):
        line = strip_comment(raw)
        if line.rstrip() == "};":
            break
        if not line.strip():
            continue
        match = _META_ROW.match(line)
        if match is None:
            raise ScanError(f"{CONFIG}:{number}: can't read this g_sectionMeta row")
        table, sized, section = match.groups()
        if table != sized:
            raise ScanError(f"{CONFIG}:{number}: g_sectionMeta sizes {table} by {sized}")
        if table not in tables:
            raise ScanError(f"{CONFIG}:{number}: g_sectionMeta names {table}, which isn't a table")
        sections[table].append(section)
    else:
        raise ScanError(f"{CONFIG}: g_sectionMeta never ends")
    for name, found in sections.items():
        if not found:
            raise ScanError(f"{CONFIG}: the table {name} has no g_sectionMeta row")
    return sections


def _translators(config: list[str]) -> dict[str, str]:
    """Each ConfigTranslator typedef's name and the enum it translates; the written form is checked once."""
    find(config, _WRITTEN_AS_TOKEN, CONFIG, "the enum translator")
    return {match.group(2): match.group(1) for line in config if (match := _TRANSLATOR.match(line))}


def _touch_defaults(config: list[str]) -> dict[str, tuple[float, float]]:
    """Each named ConfigTouchPos default's X and Y. Its scale isn't a default: InitPadLayout computes it."""
    defaults: dict[str, tuple[float, float]] = {}
    for number, line in enumerate(config, 1):
        match = _TOUCH_DEFAULT.match(line)
        if match is None:
            continue
        parts: list[float] = []
        for text in match.groups()[1:3]:
            text = text.strip()
            if not _FLOAT.match(text):
                raise ScanError(f"{CONFIG}:{number}: can't read the touch default {text!r}")
            parts.append(float(text.rstrip("f")))
        defaults[match.group(1)] = (parts[0], parts[1])
    return defaults


def _written(form: str, value: object, number: int) -> str:
    """A value as PPSSPP's IniFile writes it: True/False, %d, %f, 0x%08x or 0x%016x, or the text."""
    if form == "bool":
        return "True" if value else "False"
    if form == "int":
        return str(int(value))  # type: ignore[call-overload]
    if form == "float":
        return f"{float(value):.6f}"  # type: ignore[arg-type]
    if form == "hex32":
        return f"0x{int(value):08x}"  # type: ignore[call-overload]
    if form == "hex64":
        return f"0x{int(value):016x}"  # type: ignore[call-overload]
    if form in ("string", "path"):
        return str(value)
    raise ScanError(f"{CONFIG}:{number}: no written form for {form}")


def _resolve(expression: str, form: str, constants: dict[str, int], structs: dict[str, dict[str, _Member]], number: int) -> str | None:
    """A default as PPSSPP writes it: a literal, a named constant, a g_Config member's initializer, or None
    where the source computes it on the device (a callback or a call)."""
    text = _CAST.sub("", expression.strip())
    if text == "&emptyList":
        return ""
    if text.startswith("&") or text.endswith("()"):
        return None
    if text.startswith('"'):
        if not text.endswith('"') or len(text) < 2:
            raise ScanError(f"{CONFIG}:{number}: can't read the string default {text!r}")
        return text[1:-1]
    if text in ("true", "false"):
        return _written(form, text == "true", number)
    if _INT.match(text):
        return _written(form, int(text), number)
    if _FLOAT.match(text):
        return _written(form, float(text.rstrip("f")), number)
    if text.startswith("g_Config."):
        member = structs["Config"].get(text[len("g_Config.") :])
        if member is None or member.init is None:
            raise ScanError(f"{CONFIG}:{number}: {text} has no initializer in {CONFIG_H}")
        return _resolve(member.init, form, constants, structs, number)
    if text in constants:
        return _written(form, constants[text], number)
    raise ScanError(f"{CONFIG}:{number}: can't resolve the default {text!r}")


def _flags(text: str, name: str, number: int) -> set[str]:
    flags: set[str] = set()
    for part in text.split("|"):
        match = _FLAG.match(part.strip())
        if match is None or match.group(1) not in _FLAGS:
            raise ScanError(f"{CONFIG}:{number}: {name} has a flag this scanner doesn't know: {part.strip().removeprefix('CfgFlag::')}")
        flags.add(match.group(1))
    return flags


def _block(expression: str, structs: dict[str, dict[str, _Member]], number: int) -> str:
    """The struct a SETTING's block expression names: g_Config is Config; g_Config.x[i] is x's type."""
    match = _BLOCK.match(expression)
    if match is None:
        raise ScanError(f"{CONFIG}:{number}: can't read the block {expression!r}")
    if match.group(1) is None:
        return "Config"
    member = structs["Config"].get(match.group(1))
    if member is None or member.ctype not in structs:
        raise ScanError(f"{CONFIG}:{number}: {expression} isn't a config block declared in {CONFIG_H}")
    return member.ctype


def _table_keys(config: list[str], constants: dict[str, int], structs: dict[str, dict[str, _Member]], resets: set[str], keys: list[Key], where: dict[str, str]) -> None:
    """Every key the ConfigSetting tables define in an Android build, with its section(s), type, default and
    flags. A line the parser can't read, a type it doesn't map, a flag or constant it doesn't know, or a
    table without a section, is a scanner problem."""
    for token in ("#define SETTING(a, x) &a, &a.x", "#define SETTING_IDX(a, x, i) &a, &a.x[i]", "static const std::vector<std::string_view> emptyList;"):
        find(config, token, CONFIG, "the tables")
    translators = _translators(config)
    touch_defaults = _touch_defaults(config)
    portrait = _portrait_reset(config, structs)
    tables = _tables(config)
    sections = _sections(config, tables)
    condition = _condition_in(CONFIG)
    found: dict[tuple[str, str], int] = {}

    def add(section: str, name: str, form: str, default: str | None, flags: set[str], number: int, values: tuple[tuple[str, str | None], ...] | None = None, written_as: str | None = None) -> None:
        if (section, name) in found:
            raise ScanError(f"{CONFIG}:{number}: {section}'s {name} is defined twice (first at line {found[section, name]})")
        found[section, name] = number
        keys.append(
            Key(
                INI,
                (section, name),
                "enum" if values is not None else ("hex" if form.startswith("hex") else form),
                default,
                values=values,
                written_as=written_as,
                secret=is_secret(name),
                saved="DONT_SAVE" not in flags,
                per_game="PER_GAME" in flags,
            )
        )
        where[key_item(INI, (section, name))] = f"{CONFIG}:{number}"

    for table, (start, end) in tables.items():
        for number, raw in compiled_lines(config, start + 1, end - 1, condition, CONFIG):
            line = strip_comment(raw).rstrip()
            if not line.strip():
                continue
            match = _SETTING.match(line)
            if match is None:  # the parser joins no lines, so any other line is a form it can't read
                raise ScanError(f"{CONFIG}:{number}: can't read this setting line")
            args = _args(match.group(1), number)
            index = next((i for i, arg in enumerate(args) if arg.startswith("SETTING")), None)
            if index is None or index == 0 or index == len(args) - 1:
                raise ScanError(f"{CONFIG}:{number}: can't read this setting line")
            names, setting, after = args[:index], args[index], args[index + 1 :]
            if not all(name == "nullptr" or (name.startswith('"') and name.endswith('"')) for name in names):
                raise ScanError(f"{CONFIG}:{number}: can't read this setting line")
            names = [name.strip('"') for name in names]
            flags = _flags(after[-1], names[0], number)
            middle = after[:-1]
            macro = _SETTING_MACRO.match(setting)
            if macro is None:
                raise ScanError(f"{CONFIG}:{number}: can't read this setting line")
            struct = _block(macro.group(1), structs, number)
            member_name = macro.group(2)
            member = structs[struct].get(member_name)
            if member is None:
                raise ScanError(f"{CONFIG}:{number}: {names[0]}'s member {member_name} isn't declared in {struct}")
            for section in sections[table]:
                if member.ctype == "ConfigTouchPos":
                    if len(names) != 4 or len(middle) != 1 or middle[0] not in touch_defaults:
                        raise ScanError(f"{CONFIG}:{number}: can't read this touch-position line")
                    for i, (name, form) in enumerate(zip(names, _TOUCH_FORMS)):
                        if name == "nullptr":
                            continue
                        default = _written(form, touch_defaults[middle[0]][i], number) if i < 2 else None  # X and Y; Scale is computed
                        add(section, name, form, default, flags, number)
                elif member.ctype == "ConfigCustomButton":
                    if len(names) != 5 or len(middle) != 1 or not (middle[0].startswith("{") and middle[0].endswith("}")):
                        raise ScanError(f"{CONFIG}:{number}: can't read this custom-button line")
                    parts = [part.strip() for part in middle[0][1:-1].split(",")]
                    if len(parts) != 5:
                        raise ScanError(f"{CONFIG}:{number}: can't read this custom-button line")
                    for name, form, part in zip(names, _BUTTON_FORMS, parts):
                        add(section, name, form, _resolve(part, form, constants, structs, number), flags, number)
                elif member.ctype in _FORMS:
                    form = _FORMS[member.ctype]
                    if len(names) != 1 or len(middle) not in (0, 1, 3):
                        raise ScanError(f"{CONFIG}:{number}: can't read this setting line")
                    values = written_as = None
                    if len(middle) == 3:
                        translator = middle[1].lstrip("&").split("::")[0]
                        if form != "int" or translator not in translators:
                            raise ScanError(f"{CONFIG}:{number}: {names[0]} uses a translator this scanner doesn't know: {translator}")
                        prefix = translators[translator] + "::"
                        values = tuple((str(value), full[len(prefix) :]) for full, value in sorted(constants.items(), key=lambda item: item[1]) if full.startswith(prefix))
                        if not values:
                            raise ScanError(f"{CONFIG}:{number}: {names[0]}'s enum {translators[translator]} has no values in {VALUES_H}")
                        written_as = _WRITTEN_AS
                    if section.endswith(".Portrait") and member_name in portrait.get(struct, ()):
                        default = None  # the .Portrait reset overrides the struct's initializer
                    elif not middle or struct in resets:  # a resetting struct ignores the line's literal
                        default = _resolve(member.init, form, constants, structs, number) if member.init is not None else None
                    else:
                        default = _resolve(middle[0], form, constants, structs, number)
                    add(section, names[0], form, default, flags, number, values, written_as)
                else:
                    raise ScanError(f"{CONFIG}:{number}: {names[0]}'s member {member_name} has the C++ type {member.ctype}, which this scanner doesn't map")
    if not found:
        raise ScanError(f"{CONFIG}: no keys found in the ConfigSetting tables")


# --- the other keys -----------------------------------------------------------------------------------


def _log_keys(log_manager: list[str], config: list[str], constants: dict[str, int], keys: list[Key], where: dict[str, str]) -> None:
    """[Log]: <NAME>Enabled and <NAME>Level for every log type, with the defaults LoadConfig applies."""
    find(config, 'logSectionName = "Log";', CONFIG, "the log section")
    for token in ('+ "Enabled"', '+ "Level"', "bool enabled = true;", "int level = (int)LogLevel::LERROR;"):
        find(log_manager, token, LOG_MANAGER, "the log config")
    level = constants.get("LogLevel::LERROR")
    if level is None:
        raise ScanError(f"{LOG_H}: no LogLevel::LERROR")
    start = find(log_manager, _LOG_NAMES, LOG_MANAGER, "the log type names")
    names: list[tuple[str, int]] = []
    for number, raw in enumerate(log_manager[start:], start + 1):
        line = strip_comment(raw)
        if "};" in line:
            break
        names += [(name, number) for name in _QUOTED.findall(line)]
    else:
        raise ScanError(f"{LOG_MANAGER}: g_logTypeNames never ends")
    if not names:
        raise ScanError(f"{LOG_MANAGER}: no log type names")
    for name, number in names:
        for suffix, form, default in (("Enabled", "bool", "True"), ("Level", "int", str(level))):
            keys.append(Key(INI, ("Log", name + suffix), form, default))
            where[key_item(INI, ("Log", name + suffix))] = f"{LOG_MANAGER}:{number}"


def _numbered_keys(config: list[str], recent: list[str], keys: list[Key], where: dict[str, str]) -> None:
    """[Recent] MaxRecent and FileName{n}, [PinnedPaths] Path{n}, [PostShaderList] PostShader{n}."""
    find(config, 'GetOrCreateSection("Recent")', CONFIG, "the recent list")
    find(config, "iMaxRecent = 60;", CONFIG, "the recent list")
    max_line = find(config, 'recent->Get("MaxRecent", &iMaxRecent);', CONFIG, "the recent list")
    file_line = find(recent, '"FileName%d"', RECENT, "the recent files")
    path_line = find(config, '"Path%d"', CONFIG, "the pinned paths")
    shader_line = find(config, '"PostShader%d"', CONFIG, "the post-shader chain")
    find(config, "(int)i+1", CONFIG, "the post-shader chain")
    for key, file, line in (
        (Key(INI, ("Recent", "MaxRecent"), "int", "60"), CONFIG, max_line),
        (Key(INI, ("Recent", "FileName{n}"), "string", list_=ListRule(0, ("Recent", "MaxRecent"))), RECENT, file_line),
        (Key(INI, ("PinnedPaths", "Path{n}"), "string", list_=ListRule(0, None)), CONFIG, path_line),
        (Key(INI, ("PostShaderList", "PostShader{n}"), "string", per_game=True, list_=ListRule(1, None)), CONFIG, shader_line),
    ):
        keys.append(key)
        where[key_item(INI, key.key)] = f"{file}:{line}"


def _control_keys(keymap: list[str], config: list[str], input_state: list[str], input_state_h: list[str], keys: list[Key], where: dict[str, str]) -> None:
    """controls.ini's [ControlMapping] names, under the #ifs an Android build takes; each value is a binding
    list in PPSSPP's encoding, which the tokens pin."""
    for token in ('GetOrCreateSection("ControlMapping")', 'controls->Set(psp_button_names[i].name, value, "");', "SplitString(value, ',', mappings);", "SplitString(str, ':', parts);"):
        find(keymap, token, KEYMAP, "the control mapping")
    for token in ('StringFromFormat("%d-%d", (int)deviceId, keyCode)', "SplitString(str, '-', parts);"):
        find(input_state, token, INPUT_STATE, "the binding encoding")
    for token in ("AXIS_BIND_NKCODE_START = 4000", "DEVICE_ID_PAD_0 = 10"):
        find(input_state_h, token, INPUT_STATE_H, "the binding encoding")
    find(config, "KeyMap::SaveToIni(controllerIniFile);", CONFIG, "the control file")
    start = find(keymap, _BUTTON_NAMES, KEYMAP, "the control names") - 1
    end = next((i for i in range(start + 1, len(keymap)) if keymap[i].rstrip() == "};"), None)
    if end is None:
        raise ScanError(f"{KEYMAP}: psp_button_names never ends")
    found: set[str] = set()
    for number, raw in compiled_lines(keymap, start + 1, end - 1, _condition_in(KEYMAP), KEYMAP):
        line = strip_comment(raw).strip()
        if not line:
            continue
        match = _BUTTON.match(line)
        if match is None:
            raise ScanError(f"{KEYMAP}:{number}: can't read this control name")
        name = match.group(1)
        if name in found:
            raise ScanError(f"{KEYMAP}:{number}: the control name {name!r} is listed twice")
        found.add(name)
        keys.append(Key(CONTROLS, ("ControlMapping", name), "binding"))
        where[key_item(CONTROLS, ("ControlMapping", name))] = f"{KEYMAP}:{number}"
    if not found:
        raise ScanError(f"{KEYMAP}: no control names")


# --- places -------------------------------------------------------------------------------------------


def _memstick(native_app: list[str], app_android: list[str], activity: list[str], proxy: list[str], memstick: list[str], screen: list[str], path_util: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """The memstick: the storage root with path access, nothing from the scoped-storage threshold on, chosen
    in Android's folder picker (a persisted grant) or by "Skip for now" (the app's own external folder); the
    pick itself is kept in the private memstick_dir.txt. Saves and states sit under it."""
    line = find(native_app, "if (System_GetPropertyBool(SYSPROP_ANDROID_SCOPED_STORAGE)) {", NATIVE_APP, "NativeInit")
    for token in ("g_Config.memStickDirectory = Path(external_dir);", '"memstick_dir.txt"', "g_Config.SetSearchPath(GetSysDirectory(DIRECTORY_SYSTEM));", "MEMSTICK_SCREEN_INITIAL_SETUP"):
        find(native_app, token, NATIVE_APP, "NativeInit")
    case = find(app_android, "case SYSPROP_ANDROID_SCOPED_STORAGE:", APP_ANDROID, "the storage mode")
    window = app_android[case : case + 20]
    threshold = next((int(match.group(1)) for raw in window if (match := _THRESHOLD.search(raw))), None)
    if threshold is None:
        raise ScanError(f"{APP_ANDROID}: the storage mode no longer tests androidVersion")
    find(window, "Android_IsExternalStoragePreservedLegacy()", APP_ANDROID, "the storage mode")
    for token in ("Environment.getExternalStorageDirectory()", "this.getFilesDir()", "this.getExternalFilesDir(null)"):
        find(activity, token, ACTIVITY, "the activity's folders")
    browse = find(activity, '"browse_folder"', ACTIVITY, "the folder picker")
    find(activity[browse - 1 : browse + 8], "Intent.ACTION_OPEN_DOCUMENT_TREE", ACTIVITY, "the folder picker")
    find(proxy, "takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION)", PROXY, "the folder picker")
    for token in ('"memstick_dir.txt"', "newMemstickFolder.ToString()"):
        find(memstick, token, MEMSTICK, "SwitchMemstickFolderTo")
    for token in ("CHOICE_BROWSE_FOLDER", "CHOICE_PRIVATE_DIRECTORY", "Path(g_extFilesDir)"):
        find(screen, token, MEMSTICK_SCREEN, "the memstick screen")
    find(path_util, 'strcasecmp(memStickDirectory.GetFilename().c_str(), "PSP")', PATH_UTIL, "GetSysDirectory")
    find(path_util, 'pspDirectory / "SYSTEM"', PATH_UTIL, "GetSysDirectory")
    saves = find(path_util, 'pspDirectory / "SAVEDATA"', PATH_UTIL, "GetSysDirectory")
    states = find(path_util, 'pspDirectory / "PPSSPP_STATE"', PATH_UTIL, "GetSysDirectory")
    places["data"] = Place(
        "folder",
        purpose="data",
        at=(Alternative("shared", when="path_access"), Alternative("none", sdk=(threshold, None))),
        moved_by=(Mover("picker", kept="grant"), Mover("first_run", to="app_external")),
        marker="PSP/SYSTEM/ppsspp.ini",
    )
    where[place_item("data")] = f"{NATIVE_APP}:{line}"
    places["saves"] = Place("folder", purpose="saves", at=(Alternative("data", "PSP/SAVEDATA"),))
    where[place_item("saves")] = f"{PATH_UTIL}:{saves}"
    places["states"] = Place("folder", purpose="states", at=(Alternative("data", "PSP/PPSSPP_STATE"),))
    where[place_item("states")] = f"{PATH_UTIL}:{states}"


def _android_lines(lines: list[str], file: str) -> list[str]:
    """`lines` as an Android build compiles them, each at its own number: empty where a #if leaves it out, and without
    its comment."""
    kept = dict(compiled_lines(lines, 0, len(lines) - 1, _condition_in(file), file))
    return [strip_comment(kept.get(number, "")) for number in range(1, len(lines) + 1)]


def _roms(source: list[str], app_android: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """The ROM folder: the game browser's Browse button, which Android's build has and shows, asks for a folder and opens
    it, and on Android that request is the `browse_folder` command, the picker whose grant `_memstick` checks the app
    keeps. Nothing is picked at first."""
    browser = _android_lines(source, GAME_BROWSER)  # other platforms have a Browse button of their own
    shown = "if ((browseFlags_ & BrowseFlags::BROWSE) && System_GetPropertyBool(SYSPROP_HAS_FOLDER_BROWSER)) {"
    button = find(browser, shown, GAME_BROWSER, "the Browse button")
    find(browser[button - 1 : button + 5], "&GameBrowser::BrowseClick", GAME_BROWSER, "the Browse button")
    has = find(app_android, "case SYSPROP_HAS_FOLDER_BROWSER:", APP_ANDROID, "the folder browser")
    find(app_android[has : has + 5], "return (androidVersion >= 21)", APP_ANDROID, "the folder browser")
    click = find(browser, "void GameBrowser::BrowseClick(", GAME_BROWSER, "the Browse button")
    line = click - 1 + find(browser[click - 1 : click + 4], "System_BrowseForFolder(", GAME_BROWSER, "BrowseClick")
    find(browser[line - 1 : line + 2], "SetPath(Path(filename));", GAME_BROWSER, "BrowseClick")
    request = find(app_android, "case SystemRequestType::BROWSE_FOR_FOLDER:", APP_ANDROID, "the folder request")
    find(app_android[request - 1 : request + 2], '"browse_folder"', APP_ANDROID, "the folder request")
    places["roms"] = Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
    where[place_item("roms")] = f"{GAME_BROWSER}:{line}"


def _files(config: list[str], path_util: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """ppsspp.ini and controls.ini under PSP/SYSTEM, both loaded before a save (foreign lines stay); the
    per-game file as two places with one path: the per-game subset of ppsspp.ini's keys layered over the main
    file (SaveGameConfig writes only the PerGame settings), and a [ControlMapping] that replaces controls.ini's
    with all of its keys (SaveGameConfig and LoadGameConfig save and load the whole control map)."""
    ini = find(config, '"ppsspp.ini"', CONFIG, "UpdateIniLocation")
    controls = find(config, '"controls.ini"', CONFIG, "UpdateIniLocation")
    for token in ("iniFile.Load(iniFilename_)", "controllerIniFile.Load(controllerIniFilename_)", "if (IsGameSpecific() && (meta.settings[j].Flags() & CfgFlag::PER_GAME))"):
        find(config, token, CONFIG, "Save")
    for token in ("if (meta.settings[j].PerGame())", "KeyMap::SaveToIni(iniFile);"):
        find(config, token, CONFIG, "SaveGameConfig")
    find(config, "KeyMap::LoadFromIni(iniFile);", CONFIG, "LoadGameConfig")
    game = find(path_util, '"_ppsspp.ini"', PATH_UTIL, "GetGameConfigFilePath")
    places[INI] = Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", "PSP/SYSTEM/ppsspp.ini"),))
    where[place_item(INI)] = f"{CONFIG}:{ini}"
    places[CONTROLS] = Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", "PSP/SYSTEM/controls.ini"),))
    where[place_item(CONTROLS)] = f"{CONFIG}:{controls}"
    path = Alternative("data", "PSP/SYSTEM/{game_id}_ppsspp.ini")
    places[GAME_CONFIG] = Place("file", format="ini", keys_from=INI, takes="per_game", scope="game", layering="stack", at=(path,))
    where[place_item(GAME_CONFIG)] = f"{PATH_UTIL}:{game}"
    places[GAME_CONTROLS] = Place("file", format="ini", keys_from=CONTROLS, takes="all", scope="game", layering="first", at=(path,))
    where[place_item(GAME_CONTROLS)] = f"{PATH_UTIL}:{game}"


# --- build, version, input ---------------------------------------------------------------------------


def _gradle_block(gradle: list[str], opener: str, after: int = 0) -> tuple[int, int]:
    """0-based (start, end) of a Kotlin DSL block, from the first line at or after `after` holding `opener` to
    its closing brace."""
    start = after + find(gradle[after:], opener, GRADLE, "the Android build") - 1
    depth = 0
    for index in range(start, len(gradle)):
        depth += gradle[index].count("{") - gradle[index].count("}")
        if depth == 0:
            return start, index
    raise ScanError(f"{GRADLE}: the {opener} block never closes")


def _build(gradle: list[str]) -> tuple[Build, str]:
    """The normal flavor's application id, and the target SDK it or defaultConfig sets."""
    flavors, flavors_end = _gradle_block(gradle, "productFlavors {")
    start, end = _gradle_block(gradle[: flavors_end + 1], f'create("{FLAVOR}") {{', flavors)
    flavor = gradle[start : end + 1]
    package = next(((match.group(1), start + i + 1) for i, line in enumerate(flavor) if (match := _APP_ID.match(line))), None)
    if package is None:
        raise ScanError(f"{GRADLE}: the {FLAVOR} flavor has no applicationId")
    target = next((int(match.group(1)) for line in flavor if (match := _TARGET.match(line))), None)
    if target is None:
        d_start, d_end = _gradle_block(gradle, "defaultConfig {")
        target = next((int(match.group(1)) for line in gradle[d_start : d_end + 1] if (match := _TARGET.match(line))), None)
    if target is None:
        raise ScanError(f"{GRADLE}: no targetSdk in the {FLAVOR} flavor or defaultConfig")
    return Build(package[0], FLAVOR, target), f"{GRADLE}:{package[1]}"


def _version(readme: list[str]) -> tuple[str, str]:
    """The release the README's "What's new in" heading names, with the v the APK's versionName keeps."""
    for number, line in enumerate(readme, 1):
        match = _VERSION.match(line)
        if match:
            return f"v{match.group(1)}", f"{README}:{number}"
    raise ScanError(f"{README}: no \"What's new in <version>\" heading")


def _input(input_device: list[str], keymap: list[str]) -> tuple[Input, str]:
    """Every pad is device 10, mapped by its standard keycodes; the default map is picked once by the device's
    model name (a Retroid gets its own). No hotkey modifier."""
    line = find(input_device, "this.deviceId = NativeApp.DEVICE_ID_PAD_0;", INPUT_DEVICE, "the pad device id")
    find(keymap, "bool IsRetroid(", KEYMAP, "the default map")
    find(keymap, 'startsWith(name, "Retroid:")', KEYMAP, "the default map")
    return Input("by_keycode", None), f"{INPUT_DEVICE}:{line}"
