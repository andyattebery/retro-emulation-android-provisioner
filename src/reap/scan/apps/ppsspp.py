"""PPSSPP's scanner: its keys and places, read from PPSSPP's source.

At the release's commit it reads:
- Core/Config.cpp: every ppsspp.ini key, from the ConfigSetting tables under the #ifs an Android `normal` arm64
  build takes, with g_sectionMeta for each table's section(s); the never-saved and per-game flags; the file
  names; that a save loads the file first (foreign lines stay); the numbered [Recent], [PinnedPaths],
  [PostShaderList] and [Shortcuts] keys, and that it opens no section this scanner doesn't know; the
  GraphicsBackend translator, and the plain functions that write an int setting; the names 2.0's tables give;
  that a block which resets itself reads its keys with no per-setting default, and the members its reset sets apart for a .Portrait block, which have no default
  there; that the per-game file saves and loads the whole control map;
- assets/lang/en_US.ini: the text PPSSPP shows for those names, where it isn't the one in the code;
- Core/ConfigSettings.h and .cpp: the flag values, the never-saved check, the Label setter, and that a touch
  position takes its line's X and Y whenever its section is missing;
- UI/GamepadEmu.cpp: that InitPadLayout computes a touch position's scale from the screen, so its Scale key has
  no default;
- Core/Config.h: each member's C++ type, which is the key's type, and the initializers the three block structs
  reset to, which are their keys' defaults;
- Core/ConfigValues.h, Core/HLE/sceUtility.h and Common/Log.h: the named constants defaults use, and the members of
  the two structs one setting line writes as several keys;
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
- GPU/Common/PresentationCommon.cpp: the 1x size, and the aspect it's shown at;
- android/build.gradle.kts and README.md: the build, and the version. The tree holds no version string; the
  README's "What's new in" heading names the release, and the APK's versionName keeps the tag's v.

PPSSPP 2.0 reshaped the tables: they are constexpr, SETTING gives an offset, and each entry chains setters (Label,
Choices, Range …) that say what the settings screen shows. The scanner reads both shapes. It takes the names from Label
and leaves the rest: Choices and Range bound what the screen offers, not what the file may hold.

Facts the code states are checked by their tokens, and a token that has gone is a ScanError naming the file
(docs/topics/scanning.md#building-or-fixing-a-scanner).
"""

from __future__ import annotations

import re
from typing import Callable, NamedTuple

from reap.appdata import Alternative, Build, Facts, Input, Key, ListRule, Mover, Place, Scan, key_item, place_item
from reap.errors import ScanError
from reap.scan.apps.cpp import compiled_lines, find, strip_comment
from reap.scan.apps.native import Frame, Read, read_natives
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, highest_tag
from reap.scan.tree import Tree

SOURCE = "https://github.com/hrydgard/ppsspp.git"
BEYOND = (
    "the per-game config and controls files' contents: they take ppsspp.ini's and controls.ini's keys",
    "ppsspp.ini's free-keyed sections [PostShaderSetting], [HostAliases] and [PlayTime]",
    "two private preferences files, from 2.0 on: shortcuts' addresses until the next start, and the achievements server override",
)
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
ENGLISH = "assets/lang/en_US.ini"
PRESENTATION = "GPU/Common/PresentationCommon.cpp"
INI = "ppsspp.ini"
CONTROLS = "controls.ini"
GAME_CONFIG = "game_config"
GAME_CONTROLS = "game_controls"
FLAVOR = "normal"
SECRETS = frozenset({"AchievementsToken", "AchievementsUserName", "InfrastructureUsername", "NickName", "XmbLockPassword"})
_SECRET_LIKE = re.compile(r"password|token|user_?name|secret", re.IGNORECASE)

# The sections Config.cpp opens beside the tables' own: read below, or free-keyed (BEYOND). "" is the comment at the top.
OTHER_SECTIONS = frozenset({"", "Recent", "PinnedPaths", "PostShaderList", "Shortcuts", "PostShaderSetting", "HostAliases", "PlayTime"})

# What an Android `normal` arm64 build defines: which PPSSPP_PLATFORM(), PPSSPP_ARCH() and defined() names hold.
# A name outside the known sets is a scanner problem.
ANDROID_PLATFORMS = frozenset({"ANDROID"})
KNOWN_PLATFORMS = ANDROID_PLATFORMS | {"IOS", "IOS_APP_STORE", "WINDOWS", "SWITCH", "MAC", "UWP", "LINUX"}
ANDROID_ARCHES = frozenset({"ARM64", "64BIT"})
KNOWN_ARCHES = ANDROID_ARCHES | {"ARM", "X86", "AMD64", "32BIT"}
ANDROID_DEFINED = frozenset({"MOBILE_DEVICE"})
KNOWN_DEFINED = ANDROID_DEFINED | {"USING_WIN_UI", "USING_QT_UI", "SDL", "_WIN32", "GOLD", "OPENXR", "ANDROID_LEGACY"}

_MACRO = re.compile(r"PPSSPP_(PLATFORM|ARCH)\s*\(\s*(\w+)\s*\)|defined\s*\(\s*(\w+)\s*\)")
# SETTING and SETTING_IDX: 1.20's pointers, and 2.0's offsets.
_SETTING_DEFINES = (
    ("#define SETTING(a, x) &a, &a.x", "#define SETTING_IDX(a, x, i) &a, &a.x[i]"),
    (
        "#define SETTING(a, x) ConfigSettingOffset<decltype(CONFIG_BLOCK_TYPE(a)::x)>{ (uint32_t)offsetof(CONFIG_BLOCK_TYPE(a), x) }",
        "#define SETTING_IDX(a, x, i) ConfigSettingOffset<std::remove_extent_t<decltype(CONFIG_BLOCK_TYPE(a)::x)>>{ (uint32_t)(offsetof(CONFIG_BLOCK_TYPE(a), x) + (i) * sizeof(std::remove_extent_t<decltype(CONFIG_BLOCK_TYPE(a)::x)>)) }",
    ),
)
_TABLE = re.compile(r"^static (?:const|constexpr) ConfigSetting (\w+)\[\] = \{\s*$")
_META_START = "static const ConfigSectionMeta g_sectionMeta[] = {"
_META_ROW = re.compile(r'^\s*\{\s*&g_Config(?:\.\w+(?:\[\d+\])?)?,\s*(\w+),\s*ARRAY_SIZE\((\w+)\),\s*"([^"]+)"')
_CALL = re.compile(r"(\w+)\(")
_SETTERS = frozenset({"Label", "Choices", "Range", "Units", "OnChanged", "ZeroLabel", "NegativeLabel"})  # what the settings screen shows
_LABEL_SETTER = "constexpr ConfigSetting Label(I18NCat cat, const char *label, const char *labelDefault = nullptr) const {"
_CATEGORY = re.compile(r"^I18NCat::(\w+)$")
_LITERAL = re.compile(r'^"([^"\\]*)"$')
_SECTION_CALL = re.compile(r'\biniFile\.(?:GetOrCreate|Get|Has|Delete)Section\("([^"]*)"\)')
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
_TEXT_CONSTANT = re.compile(r'^\s*static constexpr const char \*(\w+) = ("[^"\\]*");')
_CONSTEXPR = re.compile(r"^constexpr int (\w+) = (-?\d+);")
_DEFINE = re.compile(r"^#define\s+(\w+)\s+(-?\d+)\b")
_ENUM = re.compile(r"^enum( class)?(?: (\w+))?(?:\s*:\s*\w+)?\s*\{(.*)$")
_ENUMERATOR = re.compile(r"^\s*(\w+)(?:\s*=\s*(.+?))?\s*,?\s*$")
_SHIFT = re.compile(r"^(?:\d+\s*<<\s*\d+|\(\s*\d+\s*<<\s*\d+\s*\))$")
_CAST = re.compile(r"^\((?:int|bool|float|uint32_t|uint64_t)\)\s*")
_INT = re.compile(r"^-?\d+$")
_FLOAT = re.compile(r"^-?\d+\.\d+f?$")
_TOUCH_DEFAULT = re.compile(r"^static (?:const|constexpr) ConfigTouchPos (\w+) = \{\s*([^,]+?),\s*([^,]+?),\s*([^,]+?),\s*(?:true|false)\s*\};")
_TRANSLATOR = re.compile(r"^typedef ConfigTranslator<(\w+), \w+, \w+> (\w+);")
_WRITTEN_AS_TOKEN = 'return StringFromInt(v) + " (" + FTo(T(v)) + ")";'
_WRITTEN_AS = "{value} ({label})"
# How a plain function writes an int setting: the body of its ...ToString, and the form that gives.
_TRANSLATING = {"return StringFromInt(value);": "int", 'return value == 1 ? "True" : "False";': "bool"}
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
_SPLIT_STRUCTS = {"ConfigTouchPos": _TOUCH_FORMS, "ConfigCustomButton": _BUTTON_FORMS}


class _Member(NamedTuple):
    ctype: str
    init: str | None


class _Constants(NamedTuple):
    values: dict[str, int]
    cut: set[str]  # the enums the reader stopped inside


FRAME = Frame(  # the PSP's screen, which InternalResolution multiplies
    Read(PRESENTATION, r"^\s*\*width = (\d+) \* zoom;\s*\*height = \d+ \* zoom;\s*\}\s*\*scaleFactor = zoom;"),
    Read(PRESENTATION, r"^\s*\*height = (\d+) \* zoom;\s*\}\s*\*scaleFactor = zoom;"),
    Read(PRESENTATION, r"^\s*CalculateDisplayOutputRect\(config, &rc_, ([\d.]+)f, ([\d.]+)f, frame, uvRotation, output\.orientation\);"),
)


def newest(cache: GitCache) -> Release:
    """The highest vN.N or vN.N.N tag on GitHub; git-describe shapes such as v1.5.4-1041-ga16a7f0 don't fit."""
    return highest_tag(cache, SOURCE, r"v(\d+)\.(\d+)(?:\.(\d+))?")


def is_secret(name: str) -> bool:
    """The RetroAchievements token and user name, the infrastructure user name, the PSP nickname other players see,
    and the XMB's lock password."""
    return name in SECRETS


def scan(tree: Tree) -> Scan:
    read = tree.read
    config = read(CONFIG).splitlines()
    where: dict[str, str] = {}
    values_h = read(VALUES_H).splitlines()
    constants = _constants(values_h, read(UTILITY_H).splitlines(), read(LOG_H).splitlines())
    _split_structs(values_h)
    structs, resets = _structs(read(CONFIG_H).splitlines())
    settings_cpp = read(SETTINGS_CPP).splitlines()
    settings_h = read(SETTINGS_H).splitlines()
    _flags_and_writer(settings_h, settings_cpp)
    _default_rules(config, settings_cpp, read(GAMEPAD_EMU).splitlines())
    keys: list[Key] = []
    _table_keys(config, settings_h, _english(read(ENGLISH).splitlines()), constants, structs, resets, keys, where)
    _log_keys(read(LOG_MANAGER).splitlines(), config, constants.values, keys, where)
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
    native = read_natives(tree, {"native": FRAME})["native"]
    where["native"] = native.where
    return Scan(Facts(build, version, places, input, tuple(keys), native=native.native), where)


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


def _constants(*files: list[str]) -> _Constants:
    """Every `constexpr int`, integer `#define` and enumerator in the headers: a plain enum's by name and by
    `Enum::NAME`, an enum class's by `Enum::NAME` alone, as C++ has it. An enumerator the reader can't value (a macro inside the enum, an expression it doesn't
    read, a line it can't read, such as two enumerators on one line or one on the enum's own) stops that enum
    there, so a default naming a later one is a scanner problem rather than a guess."""
    values: dict[str, int] = {}
    cut: set[str] = set()
    for lines in files:
        enum: str | None = None
        scoped = False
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
                    name, rest = match.group(2) or "", match.group(3).strip()
                    if rest:
                        cut.add(name)
                    if "}" not in rest:
                        enum, scoped, next_value, broken = name, match.group(1) is not None, 0, bool(rest)
                continue
            if line.strip() == "};":
                enum = None
                continue
            if not line.strip() or broken:
                continue
            match = None if line.lstrip().startswith("#") else _ENUMERATOR.match(line)
            value: int | None = next_value
            if match is not None and match.group(2) is not None:
                expression = match.group(2).strip()
                value = _integer(expression, values)
                if value is None:
                    value = values.get(f"{enum}::{expression}")
            if match is None or value is None:
                broken = True
                cut.add(enum)
                continue
            name, next_value = match.group(1), value
            if not scoped:
                values[name] = next_value
            if enum:
                values[f"{enum}::{name}"] = next_value
            next_value += 1
    return _Constants(values, cut)


def _split_structs(values_h: list[str]) -> None:
    """The members of the two structs a setting line writes as several keys, in order: their types are those keys'."""
    for struct, forms in _SPLIT_STRUCTS.items():
        start = find(values_h, f"struct {struct} {{", VALUES_H, "the setting structs")
        found: list[str | None] = []
        for raw in values_h[start:]:
            line = strip_comment(raw)
            if line.startswith("};"):
                break
            if line.strip():
                match = _MEMBER.match(line)
                found.append(_FORMS.get(match.group(1)) if match else None)
        if tuple(found) != forms:
            raise ScanError(f"{VALUES_H}: {struct}'s members are no longer {', '.join(forms)}")


def _english(lines: list[str]) -> dict[tuple[str, str], str]:
    """The text en_US.ini gives each name, by its category in capitals, as I18NCat spells it, and its key."""
    texts: dict[tuple[str, str], str] = {}
    category = ""
    for line in lines:
        line = line.strip().removeprefix("\ufeff")
        if line.startswith("[") and line.endswith("]"):
            category = line[1:-1].upper()
        elif line and not line.startswith("#") and " = " in line:
            key, text = line.split(" = ", 1)
            texts[category, key.strip()] = text.strip()
    return texts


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
        text = _TEXT_CONSTANT.match(line)
        if text:
            structs[current][text.group(1)] = _Member("const char *", text.group(2))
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
    for index, char in enumerate(text):
        if char == '"' and text[index - 1 : index] != "\\":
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


def _entries(config: list[str], start: int, end: int, condition: Callable[[str, int], bool]) -> list[tuple[int, str]]:
    """Each entry of a table, with the line it starts on: a ConfigSetting(…), then any setters chained to it on
    lines of their own, each starting with a dot, up to the comma that ends it. Any other line is a scanner problem."""
    entries: list[tuple[int, str]] = []
    first, text = 0, ""
    for number, raw in compiled_lines(config, start, end, condition, CONFIG):
        line = strip_comment(raw).strip()
        if not line:
            continue
        if not line.startswith("." if text else "ConfigSetting("):
            raise ScanError(f"{CONFIG}:{number}: can't read this setting line")
        first, text = first if text else number, text + line
        if text.endswith(","):
            entries.append((first, text[:-1]))
            text = ""
    if text:
        raise ScanError(f"{CONFIG}:{first}: can't read this setting line")
    return entries


def _calls(text: str, number: int) -> list[tuple[str, str]]:
    """An entry as its calls, each a name and its arguments: ConfigSetting(…), then each .Setter(…)."""
    calls: list[tuple[str, str]] = []
    index = 0
    while index < len(text):
        if calls and text[index] == ".":
            index += 1
        elif calls:
            break
        match = _CALL.match(text, index)
        if match is None:
            break
        depth, quoted, end = 1, False, match.end()
        while end < len(text) and depth:
            char = text[end]
            if char == '"' and text[end - 1] != "\\":
                quoted = not quoted
            elif not quoted:
                depth += (char == "(") - (char == ")")
            end += 1
        if depth:
            break
        calls.append((match.group(1), text[match.end() : end - 1]))
        index = end
    if index < len(text) or not calls:
        raise ScanError(f"{CONFIG}:{number}: can't read this setting line")
    return calls


def _label(setters: list[tuple[str, str]], name: str, settings_h: list[str], english: dict[tuple[str, str], str], number: int) -> str | None:
    """The name PPSSPP shows for a setting: en_US.ini's text for its Label, else the text in the code. The other
    setters are what the settings screen offers; one the scanner doesn't know is a scanner problem."""
    label = None
    for setter, text in setters:
        if setter not in _SETTERS:
            raise ScanError(f"{CONFIG}:{number}: {name} has a setter this scanner doesn't know: {setter}")
        if setter != "Label":
            continue
        find(settings_h, _LABEL_SETTER, SETTINGS_H, "the Label setter")
        args = _args(text, number)
        category = _CATEGORY.match(args[0])
        texts = [_LITERAL.match(arg) for arg in args[1:]]
        if label is not None or category is None or len(texts) not in (1, 2) or None in texts:
            raise ScanError(f"{CONFIG}:{number}: can't read this setting line")
        key, code = texts[0].group(1), texts[-1].group(1)  # type: ignore[union-attr]
        label = english.get((category.group(1), key), code)
    return label


def _translated(config: list[str], function: str, name: str, number: int) -> str:
    """The form a plain translating function writes an int setting in, from its one-line body."""
    signature = f"static std::string {function}(int value) {{"
    start = next((i for i, line in enumerate(config) if line.rstrip() == signature), None)
    form = None
    if start is not None and config[start + 2 : start + 3] == ["}"]:
        form = _TRANSLATING.get(config[start + 1].strip())
    if form is None:
        raise ScanError(f"{CONFIG}:{number}: {name} is written by {function}, which this scanner can't read")
    return form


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


def _known_sections(config: list[str], sections: dict[str, list[str]]) -> None:
    """Every section Config.cpp opens by name is a table's or in OTHER_SECTIONS, so a release's new section is a
    scanner problem rather than keys nobody sees."""
    known = OTHER_SECTIONS | {section for names in sections.values() for section in names}
    for number, raw in enumerate(config, 1):
        for section in _SECTION_CALL.findall(strip_comment(raw)):
            if section not in known:
                raise ScanError(f"{CONFIG}:{number}: the section [{section}], which this scanner doesn't know")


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
        if not _LITERAL.match(text):
            raise ScanError(f"{CONFIG}:{number}: can't read the string default {text!r}")
        return text[1:-1]
    if text in ("true", "false"):
        return _written(form, text == "true", number)
    if _INT.match(text):
        return _written(form, int(text), number)
    if _FLOAT.match(text):
        return _written(form, float(text.rstrip("f")), number)
    if text.startswith(("g_Config.", "Config::")):
        member = structs["Config"].get(text.removeprefix("g_Config.").removeprefix("Config::"))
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


def _table_keys(
    config: list[str],
    settings_h: list[str],
    english: dict[tuple[str, str], str],
    known: _Constants,
    structs: dict[str, dict[str, _Member]],
    resets: set[str],
    keys: list[Key],
    where: dict[str, str],
) -> None:
    """Every key the ConfigSetting tables define in an Android build, with its section(s), type, default, flags and
    name. A line the parser can't read, a type it doesn't map, a flag, setter or constant it doesn't know, or a
    table without a section, is a scanner problem."""
    constants = known.values
    defines = {line.rstrip() for line in config if line.startswith("#define SETTING")}
    if defines not in [set(pair) for pair in _SETTING_DEFINES]:
        raise ScanError(f"{CONFIG}: the tables' SETTING and SETTING_IDX aren't a pair this scanner knows")
    find(config, "static const std::vector<std::string_view> emptyList;", CONFIG, "the tables")
    translators = _translators(config)
    touch_defaults = _touch_defaults(config)
    portrait = _portrait_reset(config, structs)
    tables = _tables(config)
    sections = _sections(config, tables)
    _known_sections(config, sections)
    condition = _condition_in(CONFIG)
    found: dict[tuple[str, str], int] = {}

    def add(section: str, name: str, form: str, default: str | None, flags: set[str], number: int, values: tuple[tuple[str, str | None], ...] | None = None, written_as: str | None = None, label: str | None = None) -> None:
        if _SECRET_LIKE.search(name) and not is_secret(name):
            raise ScanError(f"{CONFIG}:{number}: {name} looks like a secret, and SECRETS doesn't have it")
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
                label=label,
                secret=is_secret(name),
                saved="DONT_SAVE" not in flags,
                per_game="PER_GAME" in flags,
            )
        )
        where[key_item(INI, (section, name))] = f"{CONFIG}:{number}"

    for table, (start, end) in tables.items():
        for number, entry in _entries(config, start + 1, end - 1, condition):
            (_, setting_args), *setters = _calls(entry, number)
            args = _args(setting_args, number)
            index = next((i for i, arg in enumerate(args) if arg.startswith("SETTING")), None)
            if index is None or index == 0 or index == len(args) - 1:
                raise ScanError(f"{CONFIG}:{number}: can't read this setting line")
            names, setting, after = args[:index], args[index], args[index + 1 :]
            if not all(name == "nullptr" or (name.startswith('"') and name.endswith('"')) for name in names):
                raise ScanError(f"{CONFIG}:{number}: can't read this setting line")
            names = [name.strip('"') for name in names]
            flags = _flags(after[-1], names[0], number)
            label = _label(setters, names[0], settings_h, english, number)
            if label is not None and len(names) != 1:  # one name for several keys
                raise ScanError(f"{CONFIG}:{number}: can't read this setting line")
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
                    if len(names) != 5 or "nullptr" in names or len(middle) != 1 or not (middle[0].startswith("{") and middle[0].endswith("}")):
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
                    translator, _, method = middle[1].lstrip("&").partition("::") if len(middle) == 3 else ("", "", "")
                    if translator and not method and form == "int":
                        form = _translated(config, translator, names[0], number)
                    elif translator:
                        if form != "int" or translator not in translators:
                            raise ScanError(f"{CONFIG}:{number}: {names[0]} uses a translator this scanner doesn't know: {translator}")
                        if translators[translator] in known.cut:
                            raise ScanError(f"{CONFIG}:{number}: {names[0]}'s enum {translators[translator]} can't be read whole in {VALUES_H}")
                        prefix = translators[translator] + "::"
                        values = tuple((str(value), full[len(prefix) :]) for full, value in sorted(constants.items(), key=lambda item: item[1]) if full.startswith(prefix))
                        if not values:
                            raise ScanError(f"{CONFIG}:{number}: {names[0]}'s enum {translators[translator]} has no values in {VALUES_H}")
                        written_as = _WRITTEN_AS
                    if section.endswith(".Portrait") and member_name in portrait.get(struct, ()):
                        default = None  # the .Portrait reset overrides the struct's initializer
                    elif not middle or struct in resets:  # a resetting struct ignores the line's literal
                        if member.init is not None:
                            default = _resolve(member.init, form, constants, structs, number)
                        else:
                            default = "" if form == "string" else None  # a std::string starts empty; the rest start undefined
                    elif form == "bool" and member.ctype == "int":  # -1, a key the file lacks, is never written
                        default = {"0": "False", "1": "True"}.get(_resolve(middle[0], "int", constants, structs, number) or "")
                    else:
                        default = _resolve(middle[0], form, constants, structs, number)
                    add(section, names[0], form, default, flags, number, values, written_as, label)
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
    end = next((i for i in range(start, len(log_manager)) if "};" in strip_comment(log_manager[i])), None)
    if end is None:
        raise ScanError(f"{LOG_MANAGER}: g_logTypeNames never ends")
    lines = compiled_lines(log_manager, start, end - 1, _condition_in(LOG_MANAGER), LOG_MANAGER)
    names = [(name, number) for number, raw in lines for name in _QUOTED.findall(strip_comment(raw))]
    if not names:
        raise ScanError(f"{LOG_MANAGER}: no log type names")
    count = constants.get("Log::NUMBER_OF_LOGS")
    if len(names) != count:
        raise ScanError(f"{LOG_MANAGER}: g_logTypeNames has {len(names)} names, and the Log enum {count}")
    for name, number in names:
        for suffix, form, default in (("Enabled", "bool", "True"), ("Level", "int", str(level))):
            keys.append(Key(INI, ("Log", name + suffix), form, default))
            where[key_item(INI, ("Log", name + suffix))] = f"{LOG_MANAGER}:{number}"


def _numbered_keys(config: list[str], recent: list[str], keys: list[Key], where: dict[str, str]) -> None:
    """[Recent] MaxRecent and FileName{n}, [PinnedPaths] Path{n}, [PostShaderList] PostShader{n}, and, from 2.0 on,
    [Shortcuts] Uri{n}, the games the home screen's shortcuts open."""
    find(config, 'GetOrCreateSection("Recent")', CONFIG, "the recent list")
    find(config, "iMaxRecent = 60;", CONFIG, "the recent list")
    max_line = find(config, 'recent->Get("MaxRecent", &iMaxRecent);', CONFIG, "the recent list")
    file_line = find(recent, '"FileName%d"', RECENT, "the recent files")
    path_line = find(config, '"Path%d"', CONFIG, "the pinned paths")
    shader_line = find(config, '"PostShader%d"', CONFIG, "the post-shader chain")
    find(config, "(int)i+1", CONFIG, "the post-shader chain")
    shortcuts: tuple[tuple[Key, str, int], ...] = ()
    if any('Section("Shortcuts")' in line for line in config):
        uri_line = find(config, '"Uri%d"', CONFIG, "the home screen shortcuts")
        shortcuts = ((Key(INI, ("Shortcuts", "Uri{n}"), "string", list_=ListRule(0, None)), CONFIG, uri_line),)
    for key, file, line in (
        (Key(INI, ("Recent", "MaxRecent"), "int", "60"), CONFIG, max_line),
        (Key(INI, ("Recent", "FileName{n}"), "string", list_=ListRule(0, ("Recent", "MaxRecent"))), RECENT, file_line),
        (Key(INI, ("PinnedPaths", "Path{n}"), "string", list_=ListRule(0, None)), CONFIG, path_line),
        (Key(INI, ("PostShaderList", "PostShader{n}"), "string", per_game=True, list_=ListRule(1, None)), CONFIG, shader_line),
        *shortcuts,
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
    end = next((i for i in range(case, len(app_android)) if app_android[i].lstrip().startswith("case ")), len(app_android))
    window = app_android[case:end]
    threshold = next((int(match.group(1)) for raw in window if (match := _THRESHOLD.search(raw))), None)
    if threshold is None:
        raise ScanError(f"{APP_ANDROID}: the storage mode no longer tests androidVersion")
    find(window, "return !Android_IsExternalStoragePreservedLegacy();", APP_ANDROID, "the storage mode")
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
