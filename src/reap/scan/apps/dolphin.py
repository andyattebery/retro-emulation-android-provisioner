"""Dolphin's scanner: its keys and places, read from Dolphin's source.

At the release's commit it reads:
- the files in INFO_FILES: the settings the C++ declares, each a Config::Info with its system, section, key, type and
  default, under the #ifs an Android build takes. A sweep of the C++ an Android build compiles finds any other file
  that declares one, or that opens a settings file by its path instead (two do, and BEYOND names what they read);
- the headers in ENUMS: each enum setting's numbers and names;
- Core/ConfigLoaders/BaseConfigLoader.cpp, Common/FileUtil.cpp and Common/CommonPaths.h: which file each system's
  settings are in, and the folders under the user folder; that a save reads the file first, so foreign keys stay;
- the four Kotlin setting enums and Settings.kt: the keys only the Android app declares. A sweep of the app's code finds
  any other file that reads or writes a setting;
- Core/HW/GCPadEmu.{h,cpp} and InputCommon/ControllerEmu: the keys of one emulated GameCube pad, for its four ports;
- Core/HotkeyManager.{h,cpp} and jni/HotkeyScheduler.cpp: the hotkeys, those Android acts on;
- InputCommon/InputConfig.cpp, Common/IniFile.cpp, jni/Input/MappingCommon.cpp and Settings.kt: that Dolphin starts
  without Hotkeys.ini, makes it as it saves its settings, and replaces the file when it does;
- InputCommon/ControllerInterface: how Android's controls, pads and chords are written, as the mapping's encoder writes them;
- DirectoryInitialization.kt, MainPresenter.kt, GameFileCache.kt and MainSettings.{h,cpp}: the data folder,
  the picked ROM folders, the saves, and where the GameCube's BIOS is looked for;
- VideoCommon/VideoCommon.h, VideoCommon/FramebufferManager.cpp and Core/HW/VideoInterface.cpp: the 1x size, and a full
  TV picture's shape;
- app/build.gradle.kts, CMakeLists.txt and CMake/ScmRevGen.cmake: the build, the features it turns on, and the
  version. The source spells no `2609b`: it holds 2609 and 2, and the second number is the tag's letter.

Facts the code states are checked by their tokens, comments aside, and a token that has gone is a ScanError naming the
file (docs/topics/scanning.md#building-or-fixing-a-scanner). A block comment in a file whose declarations are read is
one too: the readers would take what is inside it for code.
"""

from __future__ import annotations

import re
from bisect import bisect_right
from typing import Callable, NamedTuple

from reap.appdata import Alternative, BiosFile, Build, Facts, Input, Key, ListRule, Mover, Place, Scan, key_item, place_item
from reap.errors import ScanError
from reap.scan.apps import android
from reap.scan.apps.cpp import compiled_lines, enum, method, strip_comment
from reap.scan.apps.native import Frame, Read, read_native
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, highest_tag
from reap.scan.tree import Tree

SOURCE = "https://github.com/dolphin-emu/dolphin.git"
BEYOND = (
    "the Wii Remotes' binds in WiimoteNew.ini, and GCKeyNew.ini, GBA.ini and FreeLookController.ini",
    "Hotkeys.ini's other hotkeys, which Dolphin loads on Android and nothing there acts on",
    "the controller profiles under Config/Profiles/",
    "Dolphin.ini's [USB Keyboard] Layout and its [<shader>-options] sections, which their own code reads from the file",
    "Config/TimePlayed.ini, the hours each game was played",
    "the graphics mods' files under Config/GraphicMods/",
    "SYSCONF, a binary file in the Wii NAND",
    "the per-game files in GameSettings/, which take these keys under other section names",
)

CORE = "Source/Core/"
APP = "Source/Android/"
JAVA = f"{APP}app/src/main/java/"
PKG = f"{JAVA}org/dolphinemu/dolphinemu/"
MODEL = f"{PKG}features/settings/model/"

MAIN_SETTINGS = f"{CORE}Core/Config/MainSettings.cpp"
MAIN_SETTINGS_H = f"{CORE}Core/Config/MainSettings.h"
LOG_MANAGER = f"{CORE}Common/Logging/LogManager.cpp"
INFO_FILES = (
    f"{CORE}Core/Config/AchievementSettings.cpp",
    f"{CORE}Core/Config/FreeLookSettings.cpp",
    f"{CORE}Core/Config/GraphicsSettings.cpp",
    MAIN_SETTINGS,
    f"{CORE}Core/Config/NetplaySettings.cpp",
    f"{CORE}Core/Config/SYSCONFSettings.cpp",
    f"{CORE}Core/Config/SessionSettings.cpp",
    f"{CORE}Core/Config/UISettings.cpp",
    f"{CORE}Core/Config/WiimoteSettings.cpp",
    LOG_MANAGER,
    f"{CORE}InputCommon/ControllerInterface/DualShockUDPClient/DualShockUDPClient.cpp",
)
# The C++ files that name a system and declare no setting: the config system's own tables and loaders.
NAME_SYSTEMS = (
    f"{CORE}Common/Config/Config.cpp",
    f"{CORE}Core/ConfigLoaders/BaseConfigLoader.cpp",
    f"{CORE}Core/ConfigLoaders/GameConfigLoader.cpp",
    f"{CORE}Core/ConfigLoaders/IsSettingSaveable.cpp",
)
# The C++ files that name a settings file's path or the folder those files are in: they build, load or delete one, or keep
# something BEYOND names. BTBase.cpp's is a backup of the Wii's pairings, and UICommon.cpp makes the folder.
NAME_FILES = (
    f"{CORE}Common/CommonPaths.h",
    f"{CORE}Common/FileUtil.cpp",
    f"{CORE}Common/FileUtil.h",
    f"{CORE}Core/ConfigLoaders/BaseConfigLoader.cpp",
    f"{CORE}Core/ConfigLoaders/GameConfigLoader.cpp",
    f"{CORE}Core/ConfigManager.cpp",
    f"{CORE}Core/IOS/USB/Bluetooth/BTBase.cpp",
    f"{CORE}Core/IOS/USB/USB_KBD.cpp",
    f"{CORE}Core/TimePlayed.cpp",
    f"{CORE}InputCommon/InputConfig.cpp",
    f"{CORE}UICommon/UICommon.cpp",
    f"{CORE}VideoCommon/GraphicsModSystem/Config/GraphicsModGroup.cpp",
    f"{CORE}VideoCommon/PostProcessing.cpp",
)
UNBUILT = tuple(f"{CORE}{name}/" for name in ("DolphinQt", "DolphinNoGUI", "DolphinTool", "MacUpdater", "UpdaterCommon", "WinUpdater"))
BASE_LOADER = f"{CORE}Core/ConfigLoaders/BaseConfigLoader.cpp"
FILE_UTIL = f"{CORE}Common/FileUtil.cpp"
COMMON_PATHS = f"{CORE}Common/CommonPaths.h"
MEMMAP = f"{CORE}Core/HW/Memmap.h"
GCPAD = f"{CORE}Core/HW/GCPad.cpp"
GCPAD_EMU = f"{CORE}Core/HW/GCPadEmu.cpp"
GCPAD_EMU_H = f"{CORE}Core/HW/GCPadEmu.h"
HOTKEYS = f"{CORE}Core/HotkeyManager.cpp"
HOTKEYS_H = f"{CORE}Core/HotkeyManager.h"
STATE_H = f"{CORE}Core/State.h"
INPUT_CONFIG = f"{CORE}InputCommon/InputConfig.cpp"
INI_FILE = f"{CORE}Common/IniFile.cpp"
EMU = f"{CORE}InputCommon/ControllerEmu/"
CONTROLLER_EMU = f"{EMU}ControllerEmu.cpp"
CONTROLLER_EMU_H = f"{EMU}ControllerEmu.h"
CONTROL_GROUP = f"{EMU}ControlGroup/ControlGroup.cpp"
ANALOG_STICK = f"{EMU}ControlGroup/AnalogStick.cpp"
MIXED_TRIGGERS = f"{EMU}ControlGroup/MixedTriggers.cpp"
STICK_GATE = f"{EMU}StickGate.cpp"
BUTTONS = f"{EMU}ControlGroup/Buttons.cpp"
ANDROID_INPUT = f"{CORE}InputCommon/ControllerInterface/Android/Android.cpp"
CORE_DEVICE = f"{CORE}InputCommon/ControllerInterface/CoreDevice.cpp"
CONTROLLER_INTERFACE = f"{CORE}InputCommon/ControllerInterface/ControllerInterface.cpp"
MAPPING_COMMON = f"{CORE}InputCommon/ControllerInterface/MappingCommon.cpp"
EXPRESSIONS = f"{CORE}InputCommon/ControlReference/ExpressionParser.cpp"
JNI = f"{APP}jni/"
HOTKEY_SCHEDULER = f"{JNI}HotkeyScheduler.cpp"
MAPPING_JNI = f"{JNI}Input/MappingCommon.cpp"
SETTINGS_KT = f"{MODEL}Settings.kt"
LOG_SWITCH = f"{MODEL}view/LogSwitchSetting.kt"
SETTINGS_PRESENTER = f"{PKG}features/settings/ui/SettingsFragmentPresenter.kt"
DIRECTORIES = f"{PKG}utils/DirectoryInitialization.kt"
PRESENTER = f"{PKG}ui/main/MainPresenter.kt"
GAME_CACHE = f"{PKG}model/GameFileCache.kt"
GRADLE = f"{APP}app/build.gradle.kts"
CMAKE = "CMakeLists.txt"
SCM = "CMake/ScmRevGen.cmake"
REGIONS = "const char* GetDirectoryForRegion(DiscIO::Region region, RegionDirectoryStyle style)"

VIDEO_COMMON_H = f"{CORE}VideoCommon/VideoCommon.h"
FRAMEBUFFER_MANAGER = f"{CORE}VideoCommon/FramebufferManager.cpp"
VIDEO_INTERFACE = f"{CORE}Core/HW/VideoInterface.cpp"

DOLPHIN = "Dolphin.ini"
HOTKEYS_INI = "Hotkeys.ini"
NO_FILE = frozenset({"SYSCONF", "Session", "GameSettingsOnly"})  # settings the config system keeps in no INI file
SECRETS = frozenset({
    ("RetroAchievements.ini", "Achievements", "Username"),
    ("RetroAchievements.ini", "Achievements", "ApiToken"),
    (DOLPHIN, "NetPlay", "Nickname"),
    (DOLPHIN, "NetPlay", "IndexPassword"),
    (DOLPHIN, "Analytics", "ID"),
    (DOLPHIN, "BluetoothPassthrough", "LinkKeys"),
})

# What an Android build defines. A name outside the known set is a scanner problem.
DEFINED = frozenset({"ANDROID", "USE_RETRO_ACHIEVEMENTS", "HAS_LIBMGBA"})
KNOWN_DEFINED = DEFINED | {"_WIN32", "__APPLE__"}
FEATURES = ("USE_RETRO_ACHIEVEMENTS", "USE_MGBA")  # CMake options, on by default; the second defines HAS_LIBMGBA

# Each enum type a setting has, as the settings spell it: the header, and the enumerators that aren't settings.
ENUMS: dict[str, tuple[str, frozenset[str]]] = {
    "AnisotropicFilteringMode": (f"{CORE}VideoCommon/VideoConfig.h", frozenset()),
    "AspectMode": (f"{CORE}VideoCommon/VideoConfig.h", frozenset()),
    "AudioCommon::DPL2Quality": (f"{CORE}AudioCommon/Enums.h", frozenset()),
    "ColorCorrectionRegion": (f"{CORE}VideoCommon/VideoConfig.h", frozenset()),
    "DiscIO::Region": (f"{CORE}DiscIO/Enums.h", frozenset()),
    "ExpansionInterface::EXIDeviceType": (f"{CORE}Core/HW/EXI/EXI_Device.h", frozenset()),
    "FrameDumpResolutionType": (f"{CORE}VideoCommon/VideoConfig.h", frozenset()),
    "FreeLook::ControlType": (f"{CORE}Core/Config/FreeLookSettings.h", frozenset()),
    "HSP::HSPDeviceType": (f"{CORE}Core/HW/HSP/HSP_Device.h", frozenset()),
    "LogLevel": (f"{CORE}Common/Logging/Log.h", frozenset()),
    "OutputResamplingMode": (f"{CORE}VideoCommon/VideoConfig.h", frozenset()),
    "PowerPC::CPUCore": (f"{CORE}Core/PowerPC/PowerPC.h", frozenset()),
    "SerialInterface::SIDevices": (f"{CORE}Core/HW/SI/SI_Device.h", frozenset({"SIDEVICE_COUNT"})),
    "ShaderCompilationMode": (f"{CORE}VideoCommon/VideoConfig.h", frozenset()),
    "ShowCursor": (f"{CORE}Core/Config/MainSettings.h", frozenset()),
    "StereoMode": (f"{CORE}VideoCommon/VideoConfig.h", frozenset()),
    "TextureFilteringMode": (f"{CORE}VideoCommon/VideoConfig.h", frozenset()),
    "TriState": (f"{CORE}VideoCommon/VideoConfig.h", frozenset()),
    "VertexLoaderType": (f"{CORE}VideoCommon/VideoConfig.h", frozenset()),
    "WiimoteSource": (f"{CORE}Core/HW/Wiimote.h", frozenset()),
}
# A plain C++ type: the key's type, and the width of the hexadecimal form Dolphin writes an unsigned one in. A u8 has no form
# of its own (StringUtil.h's ValueToString), so C++ takes the int's.
PLAIN: dict[str, tuple[str, int]] = {
    "bool": ("bool", 0), "int": ("int", 0), "u8": ("int", 0), "s16": ("int", 0), "s32": ("int", 0), "u16": ("hex", 4), "u32": ("hex", 8),
    "u64": ("hex", 16), "float": ("float", 0), "std::string": ("string", 0),
}
KOTLIN_ENUMS = (("BooleanSetting", "bool"), ("IntSetting", "int"), ("FloatSetting", "float"), ("StringSetting", "string"))
# The app's files that read or write a setting: the four enums, and the two classes that take any key with the two files
# that make one of them, for a log type's switch (LogManager.cpp's) and a game's controller profile (a per-game file's).
CONFIG_USERS = frozenset({
    *(f"{MODEL}{name}.kt" for name, _kind in KOTLIN_ENUMS), f"{MODEL}AdHocBooleanSetting.kt", f"{MODEL}AdHocStringSetting.kt",
    LOG_SWITCH, SETTINGS_PRESENTER,
})

KINDS = ("OctagonAnalogStick", "MixedTriggers", "Buttons", "ControlGroup")  # what a pad's groups are made of

# Dolphin's name for each gamepad keycode, which the encoder dolphin_expression writes: checked against KEYCODE_NAMES.
CONTROL_NAMES = {
    19: "Up", 20: "Down", 21: "Left", 22: "Right", 96: "Button A", 97: "Button B", 99: "Button X", 100: "Button Y",
    102: "Button L1", 103: "Button R1", 104: "Button L2", 105: "Button R2", 106: "Button L3", 107: "Button R3",
    108: "Start", 109: "Select",
}

LAYOUT = android.Layout(java=JAVA, main_screen="", screen_dirs=(), arrays="", strings="", values=(), settings=f"{APP}settings.gradle.kts")
SPEC = android.Spec(
    code_files=(),
    constants_from=(),
    secrets=frozenset(),
    built=("main",),
    markers=("sharedpreferences",),
    unread=(
        android.Unread(f"{PKG}overlay/InputOverlay.kt", "the on-screen buttons' positions"),
        android.Unread(DIRECTORIES, "which version of the app's own files was unpacked, and copies of three theme keys in Dolphin.ini"),
        android.Unread(f"{PKG}utils/StartupHandler.kt", "when the last session was"),
        android.Unread(f"{PKG}utils/ThemeHelper.kt", "the copies of the three theme keys"),
    ),
    beyond=BEYOND,
)

_DEFINED = re.compile(r"defined\s*\(\s*(\w+)\s*\)|\b([A-Za-z_]\w*)\b")
_LOCATION = re.compile(r"\{\s*(?:\w*::)*System::(\w+)\s*,")
_DECLARED = re.compile(r"\bSystem::\w+|\bInfo<[^;(){}]*[({]\s*\{")
_INFO = re.compile(r"\bInfo<([\w:]+)>\s*(\w*)\s*\{\s*(?=\{\s*(?:\w*::)*System::)")
_FILE_PATH = re.compile(r"\b(?:F_\w+CONFIG|D_CONFIG)_IDX\b")
_TEXT = re.compile(r'"((?:[^"\\]|\\.)*)"')
_CONSTANT = re.compile(r"\bconstexpr (?:bool|u16|u32) (\w+) = (\w+);")
_DEFINE = re.compile(r'^#define (\w+) ((?:"[^"]*"|DIR_SEP)(?: (?:"[^"]*"|DIR_SEP))*)\s*$')
_WHOLE = re.compile(r"(-?)(0[xX][0-9a-fA-F]+|0|[1-9]\d*)[uUlL]*")
_REAL = re.compile(r"-?(\d+\.\d*|\.\d+)f?")
_ARITHMETIC = re.compile(r"[\d\s.f+*/()-]*[+*/][\d\s.f+*/()-]*")
_CALL = re.compile(r"[\w:]+\(\)(?:\.\w+)?")
_NAME = re.compile(r"[\w:]+")
_USER_PATH = re.compile(r"s_user_paths\[(\w+)\]\s*=\s*s_user_paths\[(\w+)\]\s*\+\s*([^;]+);")
_NEVER_LOADED = re.compile(r"&Config::(\w+)\.GetLocation\(\)")
_CONFIG_USE = re.compile(r"\bNativeConfig\.(?:get|set)[A-Z]\w*\(|\bAdHoc\w+Setting\(|\bSettings\.FILE_\w+")
_AD_HOC = re.compile(r"\bAdHoc\w+Setting\(\s*Settings\.(?:FILE_LOGGER,\s*Settings\.SECTION_LOGGER_LOGS|FILE_GAME_SETTINGS_ONLY),")
_REGION = re.compile(r"\b[A-Z]+_DIR\b")
_LOADED = re.compile(r"\{Config::System::(\w+), (\w+)\},")
_LOG_TYPE = re.compile(r'^\s*m_log\[LogType::\w+\] = \{"([^"]+)", "[^"]+"\};')
_KOTLIN_CONST = re.compile(r'^\s*const val (\w+) = "([^"]*)"\s*$')
_KOTLIN_HEAD = re.compile(r"^\) : Abstract\w+Setting \{\s*$")
_KOTLIN_NAME = re.compile(r"\s*(\w+)\(")
_KOTLIN_COMPUTED = re.compile(r"[A-Z]\w*(?:\.\w+)+(?:\(\))?")
_PAD_NAME = re.compile(r'static constexpr const char\* (\w+) = (?:_trans\()?"([^"]+)"\)?;')
_PAD_RADIUS = re.compile(r"static constexpr ControlState (\w+) = ([\d.]+);")
_DIRECTION = re.compile(r'^constexpr const char\* (DIRECTION_\w+) = _trans\("([^"]+)"\);')
_DIRECTIONS = re.compile(r"named_directions\[\] = \{([^}]+)\};")
_ADDS = re.compile(r"\bAdd\w*\(")
_SETS = re.compile(r"\bSet\(")
_GROUP = re.compile(r"groups\.emplace_back\((\w+) = new ControllerEmu::(\w+)(?=\()")
_PAD_LOOP = re.compile(
    r"for \(const char\* (\w+) : (?:\{([^}]*)\}|(named_directions))\)\s*\{\s*(\w+)->AddInput\(Translatability::\w+, \1\);\s*\}"
)
_PAD_CONTROL = re.compile(
    r'(\w+)->Add(?:Input|Output)\(Translatability::\w+, (?:(?:_trans\()?"([^"]+)"\)?|(\w+))(?:, _trans\("[^"]+"\))?\);'
)
_PAD_SETTING = re.compile(r"(\w+)->AddSetting(?=\()")
_PAD_SETTING_NAME = re.compile(r'\{(?:_trans\()?"([^"]+)"')
_PAD_ADDS = re.compile(r"\bgroups\.|\bAdd\w*\s*[(<]|\bnew\b")
_HOTKEY_LABEL = re.compile(r'_trans\("([^"]+)"\)')
_HOTKEY_GROUP = re.compile(r'\{_trans\("([^"]+)"\), (HK_\w+), (HK_\w+)(?:, true)?\}')
_HOTKEY_LISTS = re.compile(r"std::vector<int> hotkeys(?=\{)|hotkeys\.insert\(hotkeys\.end\(\),\s*(?=\{)")
_HOTKEY_LOOP = re.compile(r"for \(u32 i = 0; i < State::NUM_STATES; \+\+i\)\s*hotkeys\.push_back\((HK_\w+) \+ i\);")
_HOTKEY_REST = "{ static const std::vector<int> supported = [] { return hotkeys; }(); return supported; }"
_STATES = re.compile(r"^static const u32 NUM_STATES = (\d+);", re.MULTILINE)
_APP_ID = re.compile(r'^\s*applicationId = "([^"]+)"')
_TARGET = re.compile(r"^\s*targetSdk = (\d+)")
_MAJOR = re.compile(r'^set\(DOLPHIN_VERSION_MAJOR "(\d{4})"\)')
_MINOR = re.compile(r'^set\(DOLPHIN_VERSION_MINOR "(\d+)"\)')


class _Source(NamedTuple):
    """A file's text with its comments and, for C++, the lines the build leaves out gone, and the line each character
    came from. A declaration may run over several lines, which a pattern over the text follows."""

    file: str
    text: str
    starts: list[int]  # the offset each kept line starts at
    numbers: list[int]  # and its number in the file

    def line(self, offset: int) -> int:
        return self.numbers[bisect_right(self.starts, offset) - 1]

    def lines(self) -> list[tuple[int, str]]:
        return list(zip(self.numbers, self.text.split("\n")))

    def at(self, token: str, context: str) -> int:
        """The line that holds `token`; its absence is a scanner problem, as cpp.find's is."""
        offset = self.text.find(token)
        if offset < 0:
            raise ScanError(f"{self.file}: {context} no longer has {token!r}")
        return self.line(offset)


_SCALED = ((FRAMEBUFFER_MANAGER, r"^\s*u32 new_efb_width = std::max\(EFB_WIDTH \* static_cast<int>\(m_efb_scale\), 1u\);\s*u32 new_efb_height = std::max\(EFB_HEIGHT \* static_cast<int>\(m_efb_scale\), 1u\);"),)
FRAME = Frame(  # the console's framebuffer, which InternalResolution multiplies, at a full TV picture's 4:3. Dolphin shows each
    # game at a shape of its own: near that, by how its video mode fills the picture (1.215 at 640x480), and a third wider
    # for a wide one, as a Wii game is by default
    Read(VIDEO_COMMON_H, r"^constexpr u32 EFB_WIDTH = (\d+)u;", _SCALED),
    Read(VIDEO_COMMON_H, r"^constexpr u32 EFB_HEIGHT = (\d+)u;", _SCALED),
    Read(VIDEO_INTERFACE, r"^\s*return ratio \* \(([\d.]+)f / ([\d.]+)f\);"),
)


def newest(cache: GitCache) -> Release:
    """The highest YYMM tag on GitHub, with the letter of a hotfix after it (2609 < 2609a < 2609b); the 5.0 tags of
    the older releases don't fit."""
    return highest_tag(cache, SOURCE, r"(\d{4})([a-z]?)")


def is_secret(file: str, key: tuple[str, ...]) -> bool:
    """The achievements login, the name other players see, the lobby's password, the ID that names this install, and the
    keys real Wii Remotes paired with."""
    return (file, *key) in SECRETS


def scan(tree: Tree) -> Scan:
    tree.fetch(tree.paths())  # the sweeps read some 1,900 files: fetch the commit's in one go
    read = tree.read
    where: dict[str, str] = {}
    keys: list[Key] = []
    defines = _defines(read)
    folders, folder_lines = _user_paths(read, defines)
    files, never_loaded = _files(read, folders)
    _features(read)
    constants = {name: value for name, value in defines.items() if value.count('"') == 2}
    constants |= {match.group(1): match.group(2) for match in _CONSTANT.finditer(_plain(read, MEMMAP).text)}
    enums = _enums(read)
    for path in INFO_FILES:
        _infos(_cpp(read, path), files, never_loaded, constants, enums, keys, where)
    _log_types(_cpp(read, LOG_MANAGER), files["Logger"], keys, where)
    _sweep_infos(tree)
    _kotlin_keys(read, set(files.values()), keys, where)
    _sweep_app(tree)
    _pad_keys(read, files["GCPad"], keys, where)
    _hotkeys(read, keys, where)
    for file, *key in sorted(SECRETS - {(key.file, *key.key) for key in keys}):
        raise ScanError(f"{file} {'/'.join(key)} is gone, and what replaced it may be a secret")
    _control_names(read)
    places: dict[str, Place] = {}
    _file_places(read, files, folders, folder_lines, keys, places, where)
    _folder_places(read, folders, folder_lines, defines, keys, places, where)
    android.sweep(tree, SPEC, set(), set(), layout=LAYOUT)
    input_, where["input"] = _input(read)
    build, where["build"] = _build(read(GRADLE).splitlines())
    version, where["version"] = _version(read(SCM).splitlines())
    native, where["native"] = read_native(tree, FRAME)
    return Scan(Facts(build, version, places, input_, tuple(keys), native=native), where)


# --- reading the source ------------------------------------------------------------------------------


def _condition_in(file: str) -> Callable[[str, int], bool]:
    """Whether an Android build takes a #if in `file`: every one is a single defined(NAME), or a bare NAME, which may
    be negated. Anything else, or a name the scanner doesn't know, is a scanner problem, so a new condition can't
    silently keep or drop a key."""

    def condition(expression: str, number: int) -> bool:
        text = expression.strip()
        match = _DEFINED.fullmatch(text.removeprefix("!").strip())
        if match is None:
            raise ScanError(f"{file}:{number}: can't read #if {text}")
        name = match.group(1) or match.group(2)
        if name not in KNOWN_DEFINED:
            raise ScanError(f"{file}:{number}: #if names {name}, which this scanner doesn't know")
        return (name in DEFINED) != text.startswith("!")

    return condition


def _joined(file: str, lines: list[tuple[int, str]]) -> _Source:
    starts, numbers, parts, offset = [], [], [], 0
    for number, raw in lines:
        line = strip_comment(raw)
        starts.append(offset)
        numbers.append(number)
        parts.append(line)
        offset += len(line) + 1
    return _Source(file, "\n".join(parts), starts, numbers)


def _plain(read: Callable[[str], str], file: str) -> _Source:
    """A file without its // comments, for the tokens a fact rests on."""
    return _joined(file, list(enumerate(read(file).splitlines(), 1)))


def _cpp(read: Callable[[str], str], file: str, signature: str | None = None) -> _Source:
    """A C++ file, or one function of it, as an Android build compiles it. A block comment is a scanner problem."""
    lines = read(file).splitlines()
    start, end = method(lines, signature, file) if signature is not None else (0, len(lines) - 1)
    source = _joined(file, compiled_lines(lines, start, end, _condition_in(file), file))
    for number, line in source.lines():
        if "/*" in _TEXT.sub("", line):
            raise ScanError(f"{file}:{number}: a block comment, which this scanner would read as code")
    return source


def _closing(source: _Source, start: int) -> int:
    """The offset of the bracket that closes the one at `start`, text in quotes left out."""
    depth, index, text = 0, start, source.text
    while index < len(text):
        char = text[index]
        if char == '"':
            match = _TEXT.match(text, index)
            if match is None:
                break
            index = match.end()
            continue
        if char in "({[":
            depth += 1
        elif char in ")}]":
            depth -= 1
            if depth == 0:
                return index
        index += 1
    raise ScanError(f"{source.file}:{source.line(start)}: the bracket opened here never closes")


def _arguments(source: _Source, start: int, end: int) -> list[str]:
    """What is between the brackets at `start` and `end`, split at its top-level commas. A trailing comma adds none."""
    parts, begin, index = [], start + 1, start + 1
    while index < end:
        char = source.text[index]
        if char == '"':
            match = _TEXT.match(source.text, index)
            index = match.end() if match is not None else index + 1
            continue
        if char in "({[":
            index = _closing(source, index)
        elif char == ",":
            parts.append(source.text[begin:index])
            begin = index + 1
        index += 1
    parts.append(source.text[begin:end])
    cleaned = [" ".join(part.split()) for part in parts]
    return cleaned if cleaned[-1] else cleaned[:-1]


# --- the files and folders ---------------------------------------------------------------------------


def _defines(read: Callable[[str], str]) -> dict[str, str]:
    """CommonPaths.h's names for a folder or a file, each as it is written: text, or text and other names."""
    return {match.group(1): match.group(2) for _number, line in _cpp(read, COMMON_PATHS).lines() if (match := _DEFINE.match(line))}


def _user_paths(read: Callable[[str], str], defines: dict[str, str]) -> tuple[dict[str, str], dict[str, int]]:
    """Each path under the user folder, by its index (`D_GCUSER_IDX` is `GC/`), with the line that sets it: FileUtil
    builds each from another and names CommonPaths.h defines."""

    def text(names: str, number: int) -> str:
        parts = []
        for part in names.split():
            if part.startswith('"'):
                parts.append(part.strip('"'))
            elif part in defines:
                parts.append(text(defines[part], number))
            else:
                raise ScanError(f"{FILE_UTIL}:{number}: {part} isn't defined in {COMMON_PATHS}")
        return "".join(parts)

    source = _cpp(read, FILE_UTIL, "static void RebuildUserDirectories(unsigned int dir_index)")
    paths, lines = {"D_USER_IDX": ""}, {}
    for match in _USER_PATH.finditer(source.text):
        index, base, number = match.group(1), match.group(2), source.line(match.start())
        if base not in paths:
            raise ScanError(f"{FILE_UTIL}:{number}: {index} is under {base}, which isn't set before it")
        path = paths[base] + text(match.group(3), number)
        if paths.setdefault(index, path) != path:  # one is set again when a key moves its base, to the same path
            raise ScanError(f"{FILE_UTIL}:{number}: {index} is set to two paths")
        lines.setdefault(index, number)
    if not lines:
        raise ScanError(f"{FILE_UTIL}: no s_user_paths under the user folder")
    return paths, lines


def _files(read: Callable[[str], str], folders: dict[str, str]) -> tuple[dict[str, str], set[str]]:
    """Each config system's INI file, by the system's name, as system_to_ini pairs them; and the settings, by their C++
    names, that Dolphin never loads from one, so aren't keys of it."""
    source = _cpp(read, BASE_LOADER)
    files: dict[str, str] = {}
    start = source.text.find("system_to_ini = {")
    if start < 0:
        raise ScanError(f"{BASE_LOADER}: the base layer no longer has 'system_to_ini = {{'")
    for match in _LOADED.finditer(source.text, start, _closing(source, source.text.index("{", start))):
        system, index = match.groups()
        if index not in folders:
            raise ScanError(f"{BASE_LOADER}:{source.line(match.start())}: {index} isn't a path {FILE_UTIL} sets")
        files[system] = folders[index].rpartition("/")[2]
    for system in ("Main", "Logger", "GCPad"):
        if system not in files:
            raise ScanError(f"{BASE_LOADER}: system_to_ini has no {system}")
    start = source.text.find("s_setting_disallowed = {")
    if start < 0:
        raise ScanError(f"{BASE_LOADER}: the base layer no longer has 's_setting_disallowed = {{'")
    return files, set(_NEVER_LOADED.findall(source.text, start, _closing(source, source.text.index("{", start))))


def _features(read: Callable[[str], str]) -> None:
    """The CMake options that switch settings on, on by default and not set by the Android build."""
    cmake, gradle = read(CMAKE).splitlines(), read(GRADLE)
    for option in FEATURES:
        line = next((line for line in cmake if line.startswith(f"option({option} ")), None)
        if line is None or not line.rstrip().endswith(" ON)"):
            raise ScanError(f"{CMAKE}: {option} is no longer on by default")
        if option in gradle:
            raise ScanError(f"{GRADLE}: the Android build now sets {option}")


# --- the settings C++ declares -----------------------------------------------------------------------


def _enums(read: Callable[[str], str]) -> dict[str, tuple[tuple[str, str], ...]]:
    """Each enum type's values, as (number, name). Dolphin writes an unsigned one in hex, which none here is."""
    texts: dict[str, list[str]] = {}
    enums = {}
    for ctype, (path, sentinels) in ENUMS.items():
        name = ctype.rpartition("::")[2]
        lines = texts.setdefault(path, read(path).splitlines())
        if any(re.match(rf"\s*enum (?:class )?{name} : (?:u\d|unsigned)", line) for line in lines):
            raise ScanError(f"{path}: {name} is unsigned now, which Dolphin writes in hex")
        enums[ctype] = tuple((str(value), member) for member, value in enum(lines, name, path) if member not in sentinels)
    return enums


def _infos(source: _Source, files: dict[str, str], never_loaded: set[str], constants: dict[str, str], enums: dict, keys: list[Key], where: dict[str, str]) -> None:
    """Every Config::Info in one file. A setting's place in the file is `{System::X, "Section", "Key"}`; each system
    named and each Info built there has to belong to a declaration this read, so a new shape is a scanner problem and
    not a missing key."""
    constants = constants | {match.group(1): match.group(2) for match in _CONSTANT.finditer(source.text)}
    read: list[tuple[int, int]] = []
    for match in _INFO.finditer(source.text):
        ctype, name, open_info, open_location = *match.groups(), source.text.index("{", match.start()), match.end()
        number = source.line(open_location)
        read.append((match.start(), _closing(source, open_location)))
        location = _arguments(source, open_location, _closing(source, open_location))
        declared = _arguments(source, open_info, _closing(source, open_info))
        if len(location) != 3 or len(declared) != 2:
            raise ScanError(f"{source.file}:{number}: can't read this setting")
        system, section, key = location[0].rpartition("::")[2], _TEXT.fullmatch(location[1]), _TEXT.fullmatch(location[2])
        if system in NO_FILE or name in never_loaded:
            continue
        if system not in files:
            raise ScanError(f"{source.file}:{number}: no file for the system {system}")
        if section is None:
            raise ScanError(f"{source.file}:{number}: a setting whose section isn't text")
        if key is None and location[2] == 'fmt::format("ISOPath{}", idx)':
            path = (section.group(1), "ISOPath{n}")
            _add(keys, where, Key(files[system], path, "picker_uri", "", list_=ListRule(0, (path[0], "ISOPaths"))), source.file, number)
            continue
        if key is None and source.file == LOG_MANAGER and location[2] == "container.m_short_name" and declared[1] == "false":
            continue  # [Logs], a key per log type: _log_types
        if key is None:
            raise ScanError(f"{source.file}:{number}: a setting whose key isn't text: {location[2]}")
        path = (section.group(1), key.group(1))
        file = files[system]
        if ctype in PLAIN:
            kind, width = PLAIN[ctype]
            default = _default(declared[1], kind, width, constants, source.file, number)
            _add(keys, where, Key(file, path, kind, default, secret=is_secret(file, path)), source.file, number)
        elif ctype in enums:
            default = _enum_default(declared[1], ctype, enums[ctype], source.file, number)
            _add(keys, where, Key(file, path, "enum", default, enums[ctype]), source.file, number)
        else:
            raise ScanError(f"{source.file}:{number}: {'/'.join(path)} has the C++ type {ctype}, which this scanner doesn't map")
    for match in _DECLARED.finditer(source.text):
        if not any(first <= match.start() < last for first, last in read):
            raise ScanError(f"{source.file}:{source.line(match.start())}: can't read the declaration of this setting")
    if not read:
        raise ScanError(f"{source.file}: no settings")


def _add(keys: list[Key], where: dict[str, str], key: Key, file: str, number: int) -> None:
    item = key_item(key.file, key.key)
    if item in where:
        raise ScanError(f"{file}:{number}: {key.file} {'/'.join(key.key)} is declared twice")
    keys.append(key)
    where[item] = f"{file}:{number}"


def _default(text: str, kind: str, width: int, constants: dict[str, str], file: str, number: int) -> str | None:
    """A default as Dolphin writes it: True or False, a number, 0x and the type's width for an unsigned one. One the
    app works out when it runs (a call), or one written as arithmetic, is None."""
    if _CALL.fullmatch(text) or _ARITHMETIC.fullmatch(text):
        return None
    if _NAME.fullmatch(text):
        text = constants.get(text.rpartition("::")[2], text)
    if kind == "bool" and text in ("true", "false"):
        return text.capitalize()
    if kind == "string" and (match := _TEXT.fullmatch(text)):
        return match.group(1).replace('\\"', '"').replace("\\\\", "\\")
    if kind in ("int", "hex") and (match := _WHOLE.fullmatch(text)):
        value = int(match.group(2), 0)
        return f"0x{value:0{width}x}" if kind == "hex" else f"{match.group(1)}{value}"
    if kind == "float" and (_REAL.fullmatch(text) or _WHOLE.fullmatch(text)):
        return repr(float(text.rstrip("f")))
    raise ScanError(f"{file}:{number}: can't read the default {text}")


def _enum_default(text: str, name: str, values: tuple[tuple[str, str], ...], file: str, number: int) -> str | None:
    if _CALL.fullmatch(text):
        return None
    member = text.rpartition("::")[2]
    for value, label in values:
        if label == member:
            return value
    raise ScanError(f"{file}:{number}: {name} has no {text}")


def _log_types(source: _Source, file: str, keys: list[Key], where: dict[str, str]) -> None:
    """Logger.ini's [Logs]: a switch for each log type, by its short name, off by default."""
    source.at('"Logs", container.m_short_name}, false}', "the log types")
    source.at("m_log[LogType::", "the log types")
    for number, line in source.lines():
        if match := _LOG_TYPE.fullmatch(line.rstrip()):
            _add(keys, where, Key(file, ("Logs", match.group(1)), "bool", "False"), LOG_MANAGER, number)
        elif "m_log[LogType::" in line:
            raise ScanError(f"{LOG_MANAGER}:{number}: can't read this log type")


def _sweep_infos(tree: Tree) -> None:
    """Every C++ file an Android build compiles that names a setting's system, as a declaration does, is one of
    INFO_FILES or one known to declare none; and every one that names a settings file's path or folder, to read or write
    one past the config system, is one of NAME_FILES."""
    declared, opened = [], []
    for path in tree.paths(CORE) + tree.paths(JNI):
        if not path.endswith((".cpp", ".h")) or path.startswith(UNBUILT):
            continue
        text = tree.read(path)
        for pattern, known, found in ((_LOCATION, INFO_FILES + NAME_SYSTEMS, declared), (_FILE_PATH, NAME_FILES, opened)):
            if path not in known and (match := pattern.search(text)):
                found.append(f"{path}:{text.count(chr(10), 0, match.start()) + 1}")
    if declared:
        raise ScanError("a setting is declared in a file this scanner doesn't read: " + ", ".join(declared))
    if opened:
        raise ScanError("a settings file is opened in a file this scanner doesn't know: " + ", ".join(opened))


# --- the settings only the Android app declares ------------------------------------------------------


def _kotlin_keys(read: Callable[[str], str], files: set[str], keys: list[Key], where: dict[str, str]) -> None:
    """The app's four setting enums. Most name a setting C++ declares, whose type and default stand; the rest are
    the app's own, saved to the same files. Dolphin compares sections and keys without case, and so does this."""
    settings = read(SETTINGS_KT).splitlines()
    names = {match.group(1): match.group(2) for line in settings if (match := _KOTLIN_CONST.match(line))}
    known = {(key.file, *(part.lower() for part in key.key)) for key in keys}
    for enum_name, kind in KOTLIN_ENUMS:
        path = f"{MODEL}{enum_name}.kt"
        lines = read(path).splitlines()
        head = next((index for index, line in enumerate(lines) if _KOTLIN_HEAD.match(line)), None)
        if head is None:
            raise ScanError(f"{path}: no setting enum")
        source = _joined(path, list(enumerate(lines, 1))[head + 1 :])
        offset = 0
        while True:
            match = _KOTLIN_NAME.match(source.text, offset)
            if match is None:
                raise ScanError(f"{path}:{source.line(offset)}: can't read this setting")
            number, close = source.line(match.start(1)), _closing(source, match.end() - 1)
            arguments = _arguments(source, match.end() - 1, close)
            if len(arguments) != 4:
                raise ScanError(f"{path}:{number}: {match.group(1)} has {len(arguments)} arguments, not a file, a section, a key and a default")
            _kotlin_key(arguments, kind, names, files, known, keys, where, path, number)
            after = source.text[close + 1 : close + 2]
            if after == ";":
                break
            if after != ",":
                raise ScanError(f"{path}:{source.line(close)}: can't read what follows {match.group(1)}")
            offset = close + 2


def _kotlin_key(arguments: list[str], kind: str, names: dict[str, str], files: set[str], known: set, keys: list[Key], where: dict[str, str], path: str, number: int) -> None:
    given = []
    for argument in arguments[:3]:
        if match := _TEXT.fullmatch(argument):
            given.append(match.group(1))
        elif argument.startswith("Settings.") and argument.removeprefix("Settings.") in names:
            given.append(names[argument.removeprefix("Settings.")])
        else:
            raise ScanError(f"{path}:{number}: {argument} isn't text or a constant of {SETTINGS_KT}")
    if given[0] in NO_FILE:
        return
    file, key = f"{given[0]}.ini", (given[1], given[2])
    if file not in files:
        raise ScanError(f"{path}:{number}: no file named {file}")
    item = (file, *(part.lower() for part in key))
    if item in known:
        return
    known.add(item)
    text = arguments[3]
    default = None if _KOTLIN_COMPUTED.fullmatch(text) else _default(text, kind, 0, {}, path, number)
    _add(keys, where, Key(file, key, kind, default, secret=is_secret(file, key)), path, number)


def _sweep_app(tree: Tree) -> None:
    """The rest of the app's code reads and writes no setting. The two files that make a setting from any key make only a
    log type's switch and a game's controller profile."""
    for path in (LOG_SWITCH, SETTINGS_PRESENTER):
        source = _plain(tree.read, path)
        made = [match.span() for match in _AD_HOC.finditer(source.text)]
        for match in _CONFIG_USE.finditer(source.text):
            if not any(first <= match.start() < last for first, last in made):
                raise ScanError(f"{path}:{source.line(match.start())}: the app makes a setting this scanner doesn't know")
    for path in tree.paths(JAVA) + tree.paths(JNI):
        if not path.endswith((".kt", ".java", ".cpp", ".h")):
            continue
        for number, line in enumerate(tree.read(path).splitlines(), 1):
            if path not in CONFIG_USERS and _CONFIG_USE.search(line):
                raise ScanError(f"{path}:{number}: a setting is read or written in a file this scanner doesn't know")


# --- the GameCube pad --------------------------------------------------------------------------------


def _pad_keys(read: Callable[[str], str], file: str, keys: list[Key], where: dict[str, str]) -> None:
    """GCPadNew.ini: a section for each of four pads, with the pad's Device and, for each control, its expression and
    its Range; and the settings of the sticks, the triggers and the options. A key at its default isn't written, so
    each default here is what an absent key means. Every line of the pad's constructor that adds something has to be
    one this reads, so an addition in another form is a scanner problem and not a missing key."""
    header = _plain(read, GCPAD_EMU_H)
    names = {match.group(1): match.group(2) for match in _PAD_NAME.finditer(header.text)}
    radii = {match.group(1): float(match.group(2)) for match in _PAD_RADIUS.finditer(header.text)}
    directions = _named_directions(_plain(read, CONTROLLER_EMU_H))
    _pad_tokens(read)
    source = _cpp(read, GCPAD_EMU)
    source.at("GCPad::GCPad(const unsigned int index)", "the pad")
    start = source.text.index("{", source.text.index("GCPad::GCPad(const unsigned int index)"))
    end = _closing(source, start)
    device = source.at("std::string GCPad::GetName() const", "the pad")
    entries: list[tuple[str, str, str, int]] = [("Device", "string", "", device)]
    groups: dict[str, str] = {}  # the variable that holds each group, and the group's name
    spans: list[tuple[int, int]] = []

    def named(text: str, number: int) -> str:
        if text not in names:
            raise ScanError(f"{GCPAD_EMU}:{number}: {text} isn't text {GCPAD_EMU_H} names")
        return names[text]

    def group_of(variable: str, number: int) -> str:
        if variable not in groups:
            raise ScanError(f"{GCPAD_EMU}:{number}: {variable} holds no group this scanner read")
        return groups[variable]

    for match in _GROUP.finditer(source.text, start, end):
        variable, kind, number = match.group(1), match.group(2), source.line(match.start())
        close = _closing(source, match.end())
        given = _arguments(source, match.end(), close)
        group = groups[variable] = named(given[0], number)
        if kind not in KINDS:
            raise ScanError(f"{GCPAD_EMU}:{number}: the group {group} is a {kind}, which this scanner doesn't know")
        if len(given) != (3 if kind == "OctagonAnalogStick" else 1):
            raise ScanError(f"{GCPAD_EMU}:{number}: the group {group} is built in a way this scanner doesn't know")
        spans.append((match.start(), close))
        if kind == "OctagonAnalogStick":
            if given[-1] not in radii:
                raise ScanError(f"{GCPAD_EMU}:{number}: the stick {group} has no gate radius")
            settings = [("Dead Zone", "0.0"), ("Virtual Notches", "0.0"), ("Gate Size", repr(round(radii[given[-1]] * 100, 10)))]
            entries += [(f"{group}/{name}", "float", default, number) for name, default in settings]
            entries += [entry for name in directions for entry in _control(group, name, "100.0", number)]
            entries += _control(group, "Modifier", "50.0", number)
            entries += [(f"{group}/Calibration", "string", "", number), (f"{group}/Center", "string", "0.00 0.00", number)]
        elif kind == "MixedTriggers":
            entries += [(f"{group}/Dead Zone", "float", "0.0", number), (f"{group}/Threshold", "float", "90.0", number)]
    if not groups:
        raise ScanError(f"{GCPAD_EMU}: the pad has no groups")
    for match in _PAD_LOOP.finditer(source.text, start, end):
        _variable, listed, _directions, variable = match.groups()
        number = source.line(match.start())
        controls = [named(item.strip(), number) for item in listed.split(",")] if listed is not None else directions
        entries += [entry for control in controls for entry in _control(group_of(variable, number), control, "100.0", number)]
        spans.append(match.span())
    for match in _PAD_CONTROL.finditer(source.text, start, end):
        if not any(first <= match.start() < last for first, last in spans):  # one in a loop was read with it
            variable, text, name = match.groups()
            number = source.line(match.start())
            entries += _control(group_of(variable, number), text if text is not None else named(name, number), "100.0", number)
            spans.append(match.span())
    for match in _PAD_SETTING.finditer(source.text, start, end):
        number, close = source.line(match.start()), _closing(source, match.end())
        given = _arguments(source, match.end(), close)
        name = _PAD_SETTING_NAME.match(given[1]) if len(given) == 3 else None
        if name is None or given[2] not in ("true", "false"):
            raise ScanError(f"{GCPAD_EMU}:{number}: can't read this setting of the pad")
        entries.append((f"{group_of(match.group(1), number)}/{name.group(1)}", "bool", given[2].capitalize(), number))
        spans.append((match.start(), close))
    for match in _PAD_ADDS.finditer(source.text, start, end):
        if not any(first <= match.start() < last for first, last in spans):
            raise ScanError(f"{GCPAD_EMU}:{source.line(match.start())}: can't read what this adds to the pad")
    for group in groups.values():
        if not any(name.startswith(f"{group}/") and kind in ("binding", "bool") for name, kind, _default, _number in entries):
            raise ScanError(f"{GCPAD_EMU}: the group {group} has no controls")
    for port in "1234":
        for name, kind, default, number in entries:
            _add(keys, where, Key(file, (f"GCPad{port}", name), kind, default), GCPAD_EMU, number)


def _control(group: str, name: str, limit: str, number: int) -> list[tuple[str, str, str, int]]:
    return [(f"{group}/{name}", "binding", "", number), (f"{group}/{name}/Range", "float", limit, number)]


def _named_directions(source: _Source) -> list[str]:
    """The four directions a stick and a d-pad share, in order."""
    texts = {match.group(1): match.group(2) for _number, line in source.lines() if (match := _DIRECTION.match(line))}
    match = _DIRECTIONS.search(source.text)
    names = [name.strip() for name in match.group(1).split(",")] if match else []
    if len(names) != 4 or any(name not in texts for name in names):
        raise ScanError(f"{CONTROLLER_EMU_H}: can't read named_directions")
    return [texts[name] for name in names]


def _pad_tokens(read: Callable[[str], str]) -> None:
    """The rules the pad's keys rest on: how a key is named, the settings each kind of group adds, their defaults, how
    many each adds and how many keys each writes, the four pads and their sections."""
    for path, adds, sets, tokens in (
        (CONTROLLER_EMU, None, 1, ('sec->Get("Device", &defdev, "")',)),
        (CONTROL_GROUP, None, 2, (
            'const std::string group(base + name + "/");', 'sec->Set(group + c->name, expression, "");',
            'group + c->name + "/Range", c->control_ref->range * 100.0, 100.0', '_trans("Dead Zone")', '_trans("Virtual Notches")',
            "0, 0, maximum_deadzone);", "0, 0, max_virtual_notch_deg);",
        )),
        (ANALOG_STICK, 4, 0, (
            "for (auto& named_direction : named_directions)", 'AddInput(Translatability::Translate, _trans("Modifier"));',
            "AddVirtualNotchSetting(&m_virtual_notch_setting", '_trans("Gate Size")', "gate_radius * 100, 0.01, 100);",
        )),
        (MIXED_TRIGGERS, 2, 0, ("AddDeadzoneSetting(&m_deadzone_setting", '_trans("Threshold")', "90, 1, 100);")),
        (STICK_GATE, 1, 3, ("AddDeadzoneSetting(&m_deadzone_setting", 'CALIBRATION_CONFIG_NAME = "Calibration";', 'CENTER_CONFIG_NAME = "Center";', 'center_format[] = "{:.2f} {:.2f}";', "50.0);")),
        (BUTTONS, 0, 0, ()),
        (GCPAD, None, 0, ('s_config("GCPadNew"', "i < 4; ++i)")),
        (GCPAD_EMU, None, 0, ("return std::string(\"GCPad\") + char('1' + m_index);",)),
    ):
        source = _plain(read, path)
        for token in tokens:
            source.at(token, "the pad's keys")
        found = len(_ADDS.findall(source.text))
        if adds is not None and found != adds:
            raise ScanError(f"{path}: {found} calls add an input or a setting, and this scanner knows {adds}")
        written = len(_SETS.findall(source.text))
        if written != sets:
            raise ScanError(f"{path}: {written} calls write a key, and this scanner knows {sets}")


# --- the hotkeys -------------------------------------------------------------------------------------


def _hotkeys(read: Callable[[str], str], keys: list[Key], where: dict[str, str]) -> None:
    """Hotkeys.ini: one section, with the pad's Device and, for each hotkey Android acts on, its expression and its Range,
    named as a pad's controls are. None is bound by default there."""
    names = [name for name, _number in enum(_cpp(read, HOTKEYS_H).text.split("\n"), "Hotkey", HOTKEYS_H)][:-1]  # the last counts them
    source = _cpp(read, HOTKEYS)
    context = "the hotkeys"
    device = source.at('s_config("Hotkeys", _trans("Hotkeys"), "Hotkeys", "Hotkeys");', context)
    for token in ('return "Hotkeys";', "new ControllerEmu::Buttons(s_groups_info[group].name)", "AddInput(ControllerEmu::Translatability::Translate, s_hotkey_labels[key]);"):
        source.at(token, context)
    if (bound := source.text.find("SetExpression(")) >= 0:
        raise ScanError(f"{HOTKEYS}:{source.line(bound)}: a hotkey now has a default bind on Android")
    source.at("s_hotkey_labels{{", context)
    start = source.text.index("s_hotkey_labels{{") + len("s_hotkey_labels{")
    end = _closing(source, start)
    labels = []
    for label in _arguments(source, start, end):
        match = _HOTKEY_LABEL.fullmatch(label)
        if match is None:
            raise ScanError(f"{HOTKEYS}:{source.line(source.text.index(label, start))}: can't read this hotkey's label")
        labels.append(match.group(1))
    if len(labels) != len(names):
        raise ScanError(f"{HOTKEYS}: {len(labels)} labels for {len(names)} hotkeys")
    lines = [source.line(match.start()) for match in _HOTKEY_LABEL.finditer(source.text, start, end)]
    source.at("s_groups_info = {", context)
    start = source.text.index("{", source.text.index("s_groups_info = {"))
    groups, held = {}, []
    for match in _HOTKEY_GROUP.finditer(source.text, start, _closing(source, start)):
        group, first, last = match.groups()
        inside = names[names.index(first) : names.index(last) + 1] if first in names and last in names else []
        held += inside
        groups |= dict.fromkeys(inside, group)
    if held != names:
        raise ScanError(f"{HOTKEYS}: the hotkey groups don't hold each hotkey once, in order")
    _add(keys, where, Key(HOTKEYS_INI, ("Hotkeys", "Device"), "string", ""), HOTKEYS, device)
    for name in _acted_on(read, names):
        label, number = labels[names.index(name)], lines[names.index(name)]
        for path, kind, default, _number in _control(groups[name], label, "100.0", number):
            shown = label if kind == "binding" else None
            _add(keys, where, Key(HOTKEYS_INI, ("Hotkeys", path), kind, default, label=shown), HOTKEYS, number)


def _acted_on(read: Callable[[str], str], names: list[str]) -> list[str]:
    """The hotkeys Android's own scheduler acts on, which are those the app's Hotkeys screen lists: some named one by one, some
    a run of one for each save state."""
    states = _STATES.search(_plain(read, STATE_H).text)
    if states is None:
        raise ScanError(f"{STATE_H}: no number of save states")
    signature = "const std::vector<int>& GetSupportedHotkeys()"
    source = _cpp(read, HOTKEY_SCHEDULER, signature)
    listed: list[tuple[str, int, int]] = []  # each hotkey named, the line, and how many it stands for
    rest, done = "", source.text.index(signature) + len(signature)
    for match in sorted([*_HOTKEY_LISTS.finditer(source.text), *_HOTKEY_LOOP.finditer(source.text)], key=re.Match.start):
        end, number = match.end(), source.line(match.end())
        if match.re is _HOTKEY_LOOP:
            listed.append((match.group(1), number, int(states.group(1))))
        else:
            end = _closing(source, match.end())
            for name in _arguments(source, match.end(), end):
                if not re.fullmatch(r"HK_\w+", name):
                    raise ScanError(f"{HOTKEY_SCHEDULER}:{source.line(source.text.index(name, match.end()))}: can't read this hotkey: {name}")
                listed.append((name, source.line(source.text.index(name, match.end())), 1))
            end = source.text.index(";", end) + 1
        rest, done = rest + source.text[done : match.start()], end
    if " ".join((rest + source.text[done:]).split()) != _HOTKEY_REST:
        raise ScanError(f"{HOTKEY_SCHEDULER}:{source.line(source.text.index(signature))}: can't read the list of hotkeys")
    for name, number, _count in listed:
        if name not in names:
            raise ScanError(f"{HOTKEY_SCHEDULER}:{number}: {name} isn't a hotkey of {HOTKEYS_H}")
    acted = set(re.findall(r"\bIsHotkey\((HK_\w+)", _cpp(read, HOTKEY_SCHEDULER).text))
    if odd := acted ^ {name for name, _number, _count in listed}:
        raise ScanError(f"{HOTKEY_SCHEDULER}: the hotkeys listed and those acted on aren't the same: {', '.join(sorted(odd))}")
    return [names[names.index(name) + step] for name, _number, count in listed for step in range(count)]


def _control_names(read: Callable[[str], str]) -> None:
    """What the mapping's encoder writes and its Device template spells: a key by its name in KEYCODE_NAMES, a
    joystick's axis as `Axis 17+`, a control between backticks, a chord as `@(held+pressed)`, and a pad as
    Android/<controller number>/<name>."""
    source = _plain(read, ANDROID_INPUT)
    source.at("KEYCODE_NAMES = {", "the control names")
    start = source.text.index("{", source.text.index("KEYCODE_NAMES = {"))
    names = _TEXT.findall(source.text, start, _closing(source, start))
    for code, expected in CONTROL_NAMES.items():
        found = names[code] if code < len(names) else None
        if found != expected:
            raise ScanError(f"{ANDROID_INPUT}: the key {code} is named {found!r}, and reap writes {expected!r}")
    for token in (
        "return std::string(KEYCODE_NAMES[keycode]);", "AndroidInput(ConstructKeyName(keycode))", 'std::string SOURCE = "Android";', '{AINPUT_SOURCE_JOYSTICK, "Axis"}', 'return fmt::format("{} ", it->second);',
        "const char sign = negative ? '-' : '+';", 'return fmt::format("{}{}{}", ConstructAxisNamePrefix(source), axis, sign);',
        "return m_controller_number != 0 ? std::make_optional(m_controller_number) : std::nullopt;",
    ):
        source.at(token, "the control names")
    source.at("m_name = GetJString(env, j_name);", "a pad's name")
    source.at("std::string GetName() const override { return m_name; }\n\n  std::string GetSource()", "a pad's name")
    device = _plain(read, CORE_DEVICE)
    for token in ('return fmt::format("{}/{}/{}", source, cid, name);', "std::getline(ss, source, '/');", "std::getline(ss, name);"):
        device.at(token, "a pad's name")
    _plain(read, CONTROLLER_INTERFACE).at("device->SetId(*preferred_id);", "a pad's number")
    expressions = _plain(read, EXPRESSIONS)
    expressions.at("case '`':", "a control's name")
    _plain(read, MAPPING_COMMON).at('fmt::format("@({})", fmt::join(alternation, "+"))', "a chord")
    expressions.at("case '@':\n    return Token(TOK_HOTKEY);", "a chord")
    expressions.at("m_final_input = std::move(m_modifiers.back());", "a chord")


# --- places ------------------------------------------------------------------------------------------


def _file_places(read: Callable[[str], str], files: dict[str, str], folders: dict[str, str], lines: dict[str, int], keys: list[Key], places: dict[str, Place], where: dict[str, str]) -> None:
    """Each INI file this scanner has keys for. A save reads the file and puts its own values over it, in the config
    system and in the input code alike, so keys Dolphin doesn't know stay."""
    _plain(read, BASE_LOADER).at("inis[system.first].Load(File::GetUserPath(system.second));", "the save")
    _cpp(read, INPUT_CONFIG, "void InputConfig::SaveConfig()").at("inifile.Load(ini_filename);", "the save")
    held = {key.file for key in keys}
    paths = {path.rpartition("/")[2]: (path, lines[index]) for index, path in folders.items() if index.startswith("F_")}
    for file in files.values():
        if file in held:
            path, number = paths[file]
            places[file] = Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", path),))
            where[place_item(file)] = f"{FILE_UTIL}:{number}"
    # The input code names its file after the config, in the folder the others are in.
    _hotkeys_file(read)
    named = _cpp(read, INPUT_CONFIG, "void InputConfig::SaveConfig()").at('File::GetUserPath(D_CONFIG_IDX) + m_ini_name + ".ini"', "the hotkeys' file")
    places[HOTKEYS_INI] = Place("file", format="ini", keys_from="own", keeps_foreign=True, made="on_save", at=(Alternative("data", folders["D_CONFIG_IDX"] + HOTKEYS_INI),))
    where[place_item(HOTKEYS_INI)] = f"{INPUT_CONFIG}:{named}"


def _hotkeys_file(read: Callable[[str], str]) -> None:
    """What `made: on_save` says of Hotkeys.ini: Dolphin starts without it, makes it only as it saves its settings, and
    saves by renaming a new file over it, so one adb made doesn't stop a save. That nothing else of the app's saves the
    hotkeys isn't swept for: where one did, the file would be there already, which reap takes too."""
    load = _cpp(read, INPUT_CONFIG, "bool InputConfig::LoadConfig()")
    for token in ('if (inifile.Load(File::GetUserPath(D_CONFIG_IDX) + m_ini_name + ".ini") &&', "m_controllers[0]->LoadDefaults(g_controller_interface);"):
        load.at(token, "starting without the hotkeys' file")
    _cpp(read, INPUT_CONFIG, "void InputConfig::SaveConfig()").at("inifile.Save(ini_filename);", "the save")
    save = _cpp(read, INI_FILE, "bool IniFile::Save(const std::string& filename)")
    for token in ("temp = File::GetTempFilenameForAtomicWrite(filename);", "File::OpenFStream(out, temp, std::ios::out);", "return File::RenameSync(temp, filename);"):
        save.at(token, "a save that replaces the file")
    _plain(read, MAPPING_JNI).at("HotkeyManagerEmu::GetConfig()->SaveConfig();", "saving the hotkeys")
    _plain(read, SETTINGS_KT).at("MappingCommon.save()", "saving the hotkeys")
    manager = _plain(read, HOTKEYS)
    if (saved := manager.text.find("SaveConfig(")) >= 0:
        raise ScanError(f"{HOTKEYS}:{manager.line(saved)}: the hotkeys are now saved here too")


def _folder_places(read: Callable[[str], str], folders: dict[str, str], lines: dict[str, int], defines: dict[str, str], keys: list[Key], places: dict[str, Place], where: dict[str, str]) -> None:
    """The data folder, the ROM folders, the saves, the states, and where the GameCube's BIOS is looked for. A key moves
    the GameCube's saves out of GC, and another the whole Wii NAND, but neither moves the folder that is the place, so
    these have no mover. DEV, a fourth BIOS folder, is for Triforce arcade games, which reap has no system for."""
    directories = _plain(read, DIRECTORIES)
    legacy = directories.at('return File(externalPath, "dolphin-emu")', "the data folder")
    for token in ("preferLegacyUserDirectory(context) && PermissionsHandler.hasWriteAccess(context)", "context.getExternalFilesDir(null)"):
        directories.at(token, "the data folder")
    places["data"] = Place("folder", purpose="data", at=(Alternative("shared", "dolphin-emu", when="path_access"), Alternative("app_external")))
    where[place_item("data")] = f"{DIRECTORIES}:{legacy}"

    presenter = _plain(read, PRESENTER)
    picker = presenter.at("Intent(Intent.ACTION_OPEN_DOCUMENT_TREE)", "the ROM folders")
    for token in ("takePersistableUriPermission(uri, takeFlags)", "dirToAdd = uri.toString()"):
        presenter.at(token, "the ROM folders")
    _plain(read, GAME_CACHE).at("setIsoPaths(paths + path)", "the ROM folders")
    listed = next((key for key in keys if key.list_ is not None), None)
    if listed is None or not any((key.file, key.key) == (listed.file, listed.list_.count) for key in keys):
        raise ScanError(f"{MAIN_SETTINGS}: no list of ROM folders with its count")
    places["roms"] = Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", file=listed.file, key=listed.key, kept="key"),))
    where[place_item("roms")] = f"{PRESENTER}:{picker}"

    settings = _plain(read, MAIN_SETTINGS)
    settings.at('{System::Main, "Core", "SlotA"}, ExpansionInterface::EXIDeviceType::MemoryCardFolder};', "the GameCube's saves")
    settings.at('fmt::format("{}{}/Card {}", File::GetUserPath(D_GCUSER_IDX), region_dir,', "the GameCube's saves")
    for name, purpose, index in (("saves_gc", "saves", "D_GCUSER_IDX"), ("saves_wii", "saves", "D_WIIROOT_IDX"), ("states", "states", "D_STATESAVES_IDX")):
        if index not in folders:
            raise ScanError(f"{FILE_UTIL}: no {index}")
        places[name] = Place("folder", purpose=purpose, at=(Alternative("data", folders[index].rstrip("/")),))
        where[place_item(name)] = f"{FILE_UTIL}:{lines[index]}"

    ipl = settings.at("File::GetUserPath(D_GCUSER_IDX) + DIR_SEP + region_directory + DIR_SEP GC_IPL;", "the GameCube's BIOS")
    settings.at("return style == RegionDirectoryStyle::Legacy ? JAP_DIR : JPN_DIR;", "the regions' folders")
    _plain(read, MAIN_SETTINGS_H).at("RegionDirectoryStyle style = RegionDirectoryStyle::Legacy", "the regions' folders")
    named = {name for _number, line in _cpp(read, MAIN_SETTINGS, REGIONS).lines() for name in _REGION.findall(line)}
    if named != {"USA_DIR", "EUR_DIR", "JAP_DIR", "JPN_DIR", "DEV_DIR"}:
        raise ScanError(f"{MAIN_SETTINGS}: the regions' folders are now {', '.join(sorted(named))}")
    for region in ("USA_DIR", "EUR_DIR", "JAP_DIR"):
        if region not in defines or "GC_IPL" not in defines:
            raise ScanError(f"{COMMON_PATHS}: no {region} or no GC_IPL")
        folder, file = defines[region].strip('"'), defines["GC_IPL"].strip('"')
        name = f"bios_{folder.lower()}"
        places[name] = Place("folder", purpose="bios", at=(Alternative("data", f"{folders['D_GCUSER_IDX']}{folder}"),), holds=(BiosFile(file),))
        where[place_item(name)] = f"{MAIN_SETTINGS}:{ipl}"


# --- build, version, input ---------------------------------------------------------------------------


def _build(gradle: list[str]) -> tuple[Build, str]:
    """The application id and the target SDK. The app has no flavors, and one is a scanner problem."""
    if any("productFlavors" in line for line in gradle):
        raise ScanError(f"{GRADLE}: the app has flavors now, and this scanner names none")
    if any("applicationIdSuffix" in line and '".debug"' not in line for line in gradle):
        raise ScanError(f"{GRADLE}: a build other than the debug one has its own application id")
    package = next(((match.group(1), number) for number, line in enumerate(gradle, 1) if (match := _APP_ID.match(line))), None)
    target = next((int(match.group(1)) for line in gradle if (match := _TARGET.match(line))), None)
    if package is None or target is None:
        raise ScanError(f"{GRADLE}: no applicationId or no targetSdk")
    return Build(package[0], None, target), f"{GRADLE}:{package[1]}"


def _version(scm: list[str]) -> tuple[str, str]:
    """The release as its tag spells it, from the two numbers in the build's version script: 2609 and 0 are 2609,
    2609 and 2 are 2609b. The APK's versionName is `git describe`, so the tag."""
    major = next(((match.group(1), number) for number, line in enumerate(scm, 1) if (match := _MAJOR.match(line))), None)
    minor = next((int(match.group(1)) for line in scm if (match := _MINOR.match(line))), None)
    if major is None or minor is None:
        raise ScanError(f"{SCM}: no DOLPHIN_VERSION_MAJOR or no DOLPHIN_VERSION_MINOR")
    if minor > 26:
        raise ScanError(f"{SCM}: DOLPHIN_VERSION_MINOR is {minor}, which isn't a letter")
    return major[0] + (chr(ord("a") + minor - 1) if minor else ""), f"{SCM}:{major[1]}"


def _input(read: Callable[[str], str]) -> tuple[Input, str]:
    """No pad is mapped until you, or reap, map it: on Android a pad's defaults are its rumble and the arcade coin
    switch."""
    source = _cpp(read, GCPAD_EMU, "void GCPad::LoadDefaults(const ControllerInterface& ciface)")
    for number, line in source.lines():
        if "SetControlExpression" in line and not line.strip().startswith(("m_rumble->", "m_triforce->")):
            raise ScanError(f"{GCPAD_EMU}:{number}: a pad now has default binds on Android")
    return Input("none", None), f"{GCPAD_EMU}:{source.numbers[0]}"
