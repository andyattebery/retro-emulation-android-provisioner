"""RetroArch's scanner: its places and their keys, read from RetroArch's source.

At the release's commit it reads:
- configuration.c: every retroarch.cfg key (SETTING_* lines), every bind (input_config_bind_map) in each
  form, its labels included, the per-player keys, the keys read or written by name; the override and remap
  places; the remap files' keys;
- config.def.h: defaults, where the Android build compiles exactly one plain definition of a DEFAULT_* macro;
- Android.mk, Application.mk and build.gradle: the names the arm64 build passes with -D, which decide each #if;
- UserPreferences.java: where retroarch.cfg lives, and where the launcher has the APK's assets unpacked;
- platform_unix.c: the data folder and the folders under it, the launcher's extras, and the bundled shaders' folder;
- runloop.c: the core option places;
- gfx/video_shader_parse.c: the shader preset places and the two keys that switch them; android_vk_ctx.c and
  android_ctx.c: which of Android's two video contexts takes the Slang presets those places are;
- AndroidManifest.xml and build.gradle: the build and the version.

Places are facts the code states in one spot each. The scanner finds that spot, checks the tokens it relies
on, and raises ScanError when they've moved, so a reshaped release is a scanner problem and never a silent
change (docs/topics/scanning.md#building-or-fixing-a-scanner). The key families are checked the same way: no
binds, a bind label its reader no longer builds, no defaults, a SETTING_ line it can't read, or key strings of
another count is a ScanError, not a set of keys gone.

A default the source sets under #if is the Android arm64 build's, and of a key's two SETTING_ lines the one that
build compiles gives the default. A name is defined when Android.mk passes it in a
branch that build takes, or when it is one of TOOLCHAIN, what the NDK's compiler defines. Any other name isn't, but
one that starts with an underscore, a compiler's or a system's own, has to be one the scanner knows (ELSEWHERE, or a
name Android.mk passes for another ABI): no build file says what a compiler defines, so it's never guessed. A macro
another of RetroArch's files defines isn't followed and reads as not defined; one the file sets itself, above the #if
that asks for it, is a scanner problem.
"""

from __future__ import annotations

import re
from typing import Callable, NamedTuple

from reap.appdata import Alternative, Build, Mover, Condition, Input, Facts, Place, Scan, Key, place_item, key_item
from reap.errors import ScanError
from reap.scan.apps.cpp import compiled_lines, directive, if_holds, without_comments
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, highest_tag
from reap.scan.tree import Tree

SOURCE = "https://github.com/libretro/RetroArch.git"
BEYOND = (
    "the keys inside core option files: each core's, from the cores' stored scans",
    "files RetroArch writes under its data folder that hold no retroarch.cfg key: playlists, input autoconfig profiles, cheats",
    "the parameters inside a shader preset: the shaders' own, which this scanner doesn't read",
    "the two other folders RetroArch looks for a preset in, after its config folder: the one retroarch.cfg is in, and presets under the folder video_shader_dir holds",
    "GLSL presets (.glslp), which only its OpenGL driver loads",
    "the Android frontend's private SharedPreferences: the scanner names only global_config_enable there, as what moves retroarch.cfg",
)
CONFIG = "configuration.c"
DEFAULTS = "config.def.h"
PREFERENCES = "pkg/android/phoenix-common/src/com/retroarch/browser/preferences/util/UserPreferences.java"
PLATFORM = "frontend/drivers/platform_unix.c"
RUNLOOP = "runloop.c"
SHADERS = "gfx/video_shader_parse.c"
VULKAN_CONTEXT = "gfx/drivers_context/android_vk_ctx.c"
EGL_CONTEXT = "gfx/drivers_context/android_ctx.c"
MANIFEST = "pkg/android/phoenix/AndroidManifest.xml"
GRADLE = "pkg/android/phoenix/build.gradle"
ANDROID_MK = "pkg/android/phoenix-common/jni/Android.mk"
APPLICATION_MK = "pkg/android/phoenix-common/jni/Application.mk"  # ndk-build reads it before Android.mk
FLAVOR = "aarch64"  # the build reap installs (docs/topics/retroarch.md#which-retroarch)
ABI = "arm64-v8a"  # of the flavor's ABIs, the one reap's devices run
MAKE_GIVEN = {"TARGET_ARCH_ABI": ABI, "TARGET_ARCH": "arm64"}  # what ndk-build sets for that ABI
# What the NDK's compiler defines for arm64, of the names RetroArch's #ifs ask for, each with its value; and linux
# and unix, which it defines in the GNU modes Android.mk compiles in: with no underscore, they'd pass for undefined.
TOOLCHAIN = {"__ANDROID__": "1", "__aarch64__": "1", "__linux__": "1", "__linux": "1", "__ARM_ARCH": "8", "linux": "1", "unix": "1"}
# The compilers' and systems' own names of other targets, which an arm64 Android build doesn't define; and
# __CONFIG_DEF_H, config.def.h's include guard.
ELSEWHERE = frozenset({
    "_3DS", "_MSC_VER", "_M_ARM", "_M_ARM64", "_M_IA64", "_M_IX86", "_M_X64", "_WIN32", "_XBOX", "_XBOX1", "_XBOX360",
    "__APPLE__", "__ARM_PCS_VFP", "__HAIKU__", "__MACH__", "__POWERPC__", "__PPC64__", "__PS3__", "__PSL1GHT__", "__QNX__",
    "__WINRT__", "__arm__", "__i386__", "__i486__", "__i686__", "__powerpc64__", "__powerpc__", "__ppc64__", "__ppc__",
    "__x86_64__", "__CONFIG_DEF_H",
})  # fmt: skip
CFG = "retroarch.cfg"
REMAP = "core_remap"
PLAYERS = 16  # MAX_USERS
FIRST_CUSTOM_BIND = 16  # RARCH_FIRST_CUSTOM_BIND: the digital binds before the analog ones
FMT = "retroarch_cfg"
PRESET = "shader_preset"

_TYPES = {"BOOL": "bool", "FLOAT": "float", "INT": "int", "UINT": "int", "SIZE": "int", "PATH": "path", "ARRAY": "string"}
_SETTING = re.compile(r'^\s*SETTING_(BOOL|FLOAT|INT|UINT|SIZE|PATH|ARRAY)\(\s*"([^"]+)"\s*,([^;]*)\)\s*;')
_ANY_SETTING = re.compile(r'^\s*SETTING_\w+\(\s*"')  # a SETTING_ line naming a key, which _SETTING must read
_BIND = re.compile(r"^\s*DECLARE_BIND\(\s*(\w+)\s*,")
_META_BIND = re.compile(r"^\s*DECLARE_META_BIND\(\s*\d+\s*,\s*(\w+)\s*,")
_BIND_FORMS = {"": "keyboard_key", "_btn": "button", "_axis": "axis", "_mbtn": "mouse_button"}
# The label forms, and the function that reads each. Loading retroarch.cfg reads every bind through them
# (config_read_keybinds_conf, in input/input_driver.c), and nothing writes them.
_LABEL_FORMS = {"input_config_parse_joy_button": "btn_label", "input_config_parse_joy_axis": "axis_label"}
_SUFFIX = re.compile(r'strlcpy\(\w+\s*\+\s*_len\s*,\s*"_([a-z0-9_]+)"')
_FAMILY = re.compile(r'strlcpy\(\w+\s*,\s*"([a-z0-9_]+_p)"')
_NOT_PLAYER_KEYS = {"btn", "axis", "mbtn", "key", "stk"}  # binds, and the remap files' keys
_DIRECT = re.compile(r'config_(get|set)_([a-z0-9_]+)\(\s*\w+\s*,\s*"([a-z0-9_]+)"')
_CALL_TYPES = {"bool": "bool", "int": "int", "uint": "int", "uint64": "int", "float": "float", "hex": "hex", "path": "path"}
_OTHER_FILES = ("remap", "autoconf", "salamander")  # code that reads or writes a file other than retroarch.cfg
_KIND = re.compile(r"(?:config_(?:set|get)_|CONFIG_GET_|SETTING_)(int|uint|uint64|bool|float|string|path|array)", re.IGNORECASE)
_FUNCTION = re.compile(r"^[A-Za-z_][\w \t\*]*?\b(\w+)\s*\([^;]*$")
_DEFINE = re.compile(r"^\s*#\s*define\s+(DEFAULT_\w+)\s+(.+?)\s*$")
_LITERAL = re.compile(r'^(true|false|-?\d+(?:\.\d+)?f?|"[^"]*")$')
_SECRET = re.compile(r"_(password|token|stream_key|stream_url|username)$")
_MAKE_SET = re.compile(r"^(?:(?:export|override)\s+)*(\w+)\s*(:=|\+=|\?=|=)\s*(.*)$")
_MAKE_COMMENT = re.compile(r"(?<!\\)#.*$")
_MAKE_IF = re.compile(r"^(ifeq|ifneq)\s*\(\s*\$\((\w+)\)\s*,([^,()$]*)\)$")
_MAKE_CONDITIONAL = re.compile(r"^(ifeq|ifneq|ifdef|ifndef|else|endif)\b")
_PASSED = re.compile(r"(?<![\w-])-D(\w+)(?:=(\S+))?")
_TAKEN_AWAY = re.compile(r"(?<![\w-])-(?:U\s*\w*|D(?!\w)\s*\w*)")  # -UNAME, and the two with a space, which _PASSED doesn't read
_MAKE_CALL = re.compile(r"\$[({][\w-]+\s[^\n]*")  # a make function: `$(filter-out …)`, where `$(NAME)` is a variable
# Those Android.mk has, none of which adds a name or takes one away.
_MAKE_CALLS = ("$(call my-dir)", "$(shell git rev-parse --short HEAD 2>/dev/null)", "$(subst -O3,-O2,$(LOCAL_CFLAGS))")
_MAKE_INCLUDE = re.compile(r"^[-s]?include\b")
_CLEAR = "include $(CLEAR_VARS)"  # which empties every LOCAL_ variable, as a second module would
_MAKE_VARIABLE = re.compile(r"\$[({](\w+)[)}]")
_ABIS = re.compile(r"^\s*abiFilters\b(.*)$")
_NDK_BUILD = re.compile(r"^ndkBuild\s*\{$")
_NDK_PATH = re.compile(r"^path\s+'[^']*phoenix-common/jni/Android\.mk'$")
_DRIVER = re.compile(r"\bVIDEO_DEFAULT_DRIVER\s*=\s*(VIDEO_\w+)\s*;")
_TRY = re.compile(
    r'video_shader_load_shader_preset_internal\(\s*shader_path,\s*sizeof\(shader_path\),\s*dirs\[i\],\s*(\w+),\s*("?\w+"?)\)\)'
    r"\s*return strlcpy\(s, shader_path, len\);"
)
# a preset's four names, in the order RetroArch tries them, returning at the first found: the core-name argument, then
# the name
_TRIES = [("core_name", "game_name"), ("core_name", "content_dir_name"), ("core_name", "core_name"), ("NULL", '"global"')]
_SHADER_FOLDER = re.compile(r'fill_pathname_join\(g_defaults\.dirs\[DEFAULT_DIR_SHADER\],\s*app_dir,\s*"([^"]+)"')
_SLANG = "GFX_CTX_FLAGS_SHADERS_SLANG"
_TARGET = re.compile(r"^\s*targetSdkVersion\s+(\d+)")
_SUFFIX_ID = re.compile(r"^\s*applicationIdSuffix\s+'([^']+)'")
_VERSION = re.compile(r'android:versionName="([^"]+)"')
_PACKAGE = re.compile(r'\bpackage="([^"]+)"')
_KEY_STRINGS = re.compile(r"key_strings\[RARCH_FIRST_CUSTOM_BIND\s*\+\s*(\d+)\]")
_REMAP_SUFFIX = re.compile(r'strlcpy\((s\d)\s*\+\s*_len\s*,\s*"_([a-z]+)"')
_FOLDER = re.compile(
    r'fill_pathname_join\(g_defaults\.dirs\[(DEFAULT_DIR_\w+)\],\s*(parent_path|g_defaults\.dirs\[DEFAULT_DIR_MENU_CONFIG\]),\s*"([^"]+)"'
)
# the folders under the data folder: their macro, reap's name, their purpose, and the key that moves them
_FOLDERS = {
    "DEFAULT_DIR_SRAM": ("saves", "saves", "savefile_directory"),
    "DEFAULT_DIR_SAVESTATE": ("states", "states", "savestate_directory"),
    "DEFAULT_DIR_SYSTEM": ("bios", "bios", "system_directory"),
    "DEFAULT_DIR_MENU_CONFIG": ("config", None, "rgui_config_directory"),
    "DEFAULT_DIR_REMAP": ("remaps", None, "input_remapping_directory"),
}
_BASES = {"parent_path": "data", "g_defaults.dirs[DEFAULT_DIR_MENU_CONFIG]": "config"}

Found = dict[str, tuple[str, str | None, str]]  # key -> (type, default, where)


def newest(cache: GitCache) -> Release:
    """The highest vN.N.N tag: the buildbot's stable folder builds each tagged release."""
    return highest_tag(cache, SOURCE, r"v(\d+)\.(\d+)\.(\d+)")


def is_secret(key: str) -> bool:
    """A password, token, stream key or user name, matched by whole suffix: netplay_show_passworded isn't one. So is the address of a stream:
    RetroArch makes it from the service's own and the stream key, and saves it (recording_driver_update_streaming_url)."""
    return _SECRET.search(key) is not None


def scan(tree: Tree) -> Scan:
    read = tree.read
    config = read(CONFIG).splitlines()
    gradle = read(GRADLE).splitlines()
    defines = _build_defines(read(ANDROID_MK).splitlines(), read(APPLICATION_MK).splitlines(), gradle)
    cfg: Found = {}
    _key_lines(config, _defaults(read(DEFAULTS).splitlines(), _condition_in(DEFAULTS, defines)), cfg, _condition_in(CONFIG, defines))
    binds, meta = _binds(config, cfg)
    _other_keys(config, cfg)
    if not cfg:
        raise ScanError(f"{CONFIG}: no keys found")
    if not binds:
        raise ScanError(f"{CONFIG}: no DECLARE_BIND lines, which the player binds are read from")
    _video_driver(config, _condition_in(CONFIG, defines), cfg)
    remap: Found = {}
    _remap_keys(config, remap)
    where: dict[str, str] = {}
    keys = []
    for file, found in ((CFG, cfg), (REMAP, remap)):
        for key, (kind, default, line) in found.items():
            keys.append(Key(file, (key,), kind, default, secret=is_secret(key)))
            where[key_item(file, (key,))] = line
    platform = read(PLATFORM).splitlines()
    manifest = read(MANIFEST).splitlines()
    places: dict[str, Place] = {}
    _data_folder(platform, places, where)
    preferences = read(PREFERENCES).splitlines()
    _config_file(preferences, platform, places, where)
    _folders(platform, cfg, places, where)
    _overrides(config, cfg, places, where)
    _remaps(config, cfg, places, where)
    _core_options(read(RUNLOOP).splitlines(), cfg, places, where)
    _presets(tree, config, cfg, defines, places, where)
    _bundled_shaders(platform, preferences, places, where)
    build, build_where = _build(manifest, gradle)
    where["build"] = build_where
    version, where["version"] = _version(manifest)
    input, where["input"] = _input(cfg, meta)
    return Scan(Facts(build, version, places, input, tuple(keys)), where)


# --- keys --------------------------------------------------------------------------------------------


def _first(lines: list[str], text: str) -> int | None:
    return next((number for number, line in enumerate(lines, 1) if text in line), None)


def _plain(literal: str) -> str:
    """A C literal as a stored default: "abc" -> abc, 1.5f -> 1.5."""
    if literal.startswith('"'):
        return literal[1:-1]
    if literal.endswith("f") and literal not in ("true", "false"):
        return literal[:-1]
    return literal


class Defines(NamedTuple):
    """What the Android arm64 build passes with -D: each name `passed` with its value ("1" where -D gives none), the
    names passed only under a condition the reader can't follow (`maybe`), and every name Android.mk has a -D for,
    in a branch the build takes or not (`named`)."""

    passed: dict[str, str]
    maybe: frozenset[str]
    named: frozenset[str]


def _build_defines(mk: list[str], application: list[str], gradle: list[str]) -> Defines:
    """Android.mk's -D names for the ABI reap's devices run, following its ifeq and ifneq on a variable ndk-build
    sets (MAKE_GIVEN) or the file itself does. A variable nothing sets is empty, as make has it, so nothing else may
    set one the conditionals read or pass a name of its own: not build.gradle's ndkBuild blocks, nor Application.mk.
    Where a variable's value can't be known (one set from a shell command), the names in both branches are `maybe`.
    A conditional of another shape, and anything else the reader can't follow, is a scanner problem: a name taken away
    (-U), a variable that holds names set again without them, a make function not in _MAKE_CALLS, another makefile, a
    second module, and any other line that isn't an assignment. In a branch the build doesn't take, none is."""
    abis = [m.group(1) for _number, line in _flavor(gradle) if (m := _ABIS.match(line))]
    if not any(f"'{ABI}'" in listed for listed in abis):
        raise ScanError(f"{GRADLE}: the {FLAVOR} flavor no longer builds {ABI}")
    _ndk_build(gradle)
    variables: dict[str, str | None] = {}  # None: set, to a value the reader can't know
    taken: list[list[bool | None]] = []  # per open conditional: [whether its branch is taken, None where that isn't known; whether its else has passed]
    read: set[str] = set()  # the variables the conditionals read
    passed: dict[str, str] = {}
    maybe: set[str] = set()
    named: set[str] = set()
    holds: set[str] = set()  # the variables that hold a name passed, their own or another variable's
    for number, line in _joined(mk):
        where = f"{ANDROID_MK}:{number}"
        if _MAKE_CONDITIONAL.match(line):
            if line in ("else", "endif"):
                if not taken:
                    raise ScanError(f"{ANDROID_MK}:{number}: {line} with no conditional open")
                if line == "endif":
                    taken.pop()
                    continue
                if taken[-1][1]:
                    raise ScanError(f"{ANDROID_MK}:{number}: a second else in one conditional")
                taken[-1] = [None if taken[-1][0] is None else not taken[-1][0], True]
                continue
            condition = _MAKE_IF.match(line)
            if condition is None:
                raise ScanError(f"{ANDROID_MK}:{number}: can't follow {line}")
            word, variable, wanted = condition.groups()
            read.add(variable)
            value = MAKE_GIVEN[variable] if variable in MAKE_GIVEN else variables.get(variable, "")
            taken.append([None if value is None else (value == wanted.strip()) == (word == "ifeq"), False])
            continue
        names = _PASSED.findall(line)
        named.update(name for name, _value in names)
        if any(branch is False for branch, _else in taken):
            continue
        known = all(branch is True for branch, _else in taken)
        _no_name_taken(line, where)
        rest = line
        for call in _MAKE_CALLS:
            rest = rest.replace(call, "")
        if call := _MAKE_CALL.search(rest):
            raise ScanError(f"{where}: can't follow {call[0]}")
        assignment = _MAKE_SET.match(line)
        if assignment:
            variable, how, value = assignment.groups()
            uses = set(_MAKE_VARIABLE.findall(value))
            if variable in holds and how in (":=", "=") and variable not in uses:
                raise ScanError(f"{where}: {variable} is set again, after names were passed in it")
            if names or uses & holds:
                holds.add(variable)
            plain = how in (":=", "=") and "$(" not in value and known
            variables[variable] = value.strip() if plain else None
        elif line == _CLEAR:
            if any(variable.startswith("LOCAL_") for variable in holds):
                raise ScanError(f"{where}: a second module, whose names the scanner would take for the first's")
        elif line != "include $(BUILD_SHARED_LIBRARY)":
            raise ScanError(f"{where}: can't follow {line}")
        for name, value in names:
            if known:
                passed[name] = value or "1"
            else:
                maybe.add(name)
    if taken:
        raise ScanError(f"{ANDROID_MK}: a conditional never ends")
    if "ANDROID" not in passed:
        raise ScanError(f"{ANDROID_MK}: no -DANDROID, so this isn't how the Android build is compiled any more")
    for number, line in _joined(application):
        assignment = _MAKE_SET.match(line)
        if assignment and assignment.group(1) in read | MAKE_GIVEN.keys():
            raise ScanError(f"{APPLICATION_MK}:{number}: sets {assignment.group(1)}, which {ANDROID_MK}'s conditionals read")
        if name := _PASSED.search(line):
            raise ScanError(f"{APPLICATION_MK}:{number}: passes -D{name.group(1)}, which the scanner doesn't follow")
        _no_name_taken(line, f"{APPLICATION_MK}:{number}")
        if _MAKE_INCLUDE.match(line):
            raise ScanError(f"{APPLICATION_MK}:{number}: can't follow {line}")
    return Defines(passed, frozenset(maybe - passed.keys()), frozenset(named))


def _no_name_taken(line: str, where: str) -> None:
    if flag := _TAKEN_AWAY.search(line):
        raise ScanError(f"{where}: {flag[0]} takes a name away, or passes one in a way the scanner doesn't read")


def _ndk_build(gradle: list[str]) -> None:
    """build.gradle's ndkBuild blocks hold only the path of Android.mk and arguments that set no variable: anything
    else (a variable, a flag, another makefile) could change what the build defines, and is a scanner problem."""
    depth, builds = 0, False
    for number, line in enumerate(gradle, 1):
        text = line.strip()
        if not depth:
            depth = 1 if _NDK_BUILD.match(text) else 0
            continue
        depth += text.count("{") - text.count("}")
        if depth <= 0:
            depth = 0
        elif _NDK_PATH.match(text):
            builds = True
        elif text and not (text.startswith("arguments ") and "=" not in text and not text.endswith(",")):
            raise ScanError(f"{GRADLE}:{number}: ndk-build is given {text}, which the scanner doesn't follow")
    if not builds:
        raise ScanError(f"{GRADLE}: ndk-build no longer builds from {ANDROID_MK}")


def _joined(lines: list[str]) -> list[tuple[int, str]]:
    """A makefile's lines that hold anything, without their comments, each one that ends in a backslash joined with
    the next: (1-based first line, text)."""
    out: list[tuple[int, str]] = []
    held, first = "", 0
    for number, line in enumerate(lines, 1):
        first = first or number
        line = _MAKE_COMMENT.sub("", line).rstrip()
        if line.endswith("\\"):
            held += line[:-1] + " "
            continue
        if (held + line).strip():
            out.append((first, (held + line).strip()))
        held, first = "", 0
    if held.strip():
        out.append((first, held.strip()))
    return out


def _condition_in(file: str, defines: Defines) -> Callable[[str, int], bool]:
    """Whether the Android arm64 build takes a #if in `file` (the module docstring has the rule)."""

    def condition(expression: str, number: int) -> bool:
        def value(name: str) -> str | None:
            if name in defines.maybe:
                raise ScanError(f"{file}:{number}: #if names {name}, which {ANDROID_MK} passes only under a condition this scanner can't follow")
            if name in defines.passed:
                return defines.passed[name]
            if name in TOOLCHAIN:
                return TOOLCHAIN[name]
            if name.startswith("_") and name not in defines.named and name not in ELSEWHERE:
                raise ScanError(f"{file}:{number}: #if names {name}, a compiler's or a system's macro this scanner doesn't know")
            return None

        return if_holds(expression, value, f"{file}:{number}")

    return condition


def _defaults(lines: list[str], condition: Callable[[str, int], bool]) -> dict[str, str]:
    """DEFAULT_* macros the Android build compiles exactly one definition of, a plain literal."""
    seen: dict[str, list[str]] = {}
    for _number, line in compiled_lines(lines, 0, len(lines) - 1, condition, DEFAULTS):
        match = _DEFINE.match(line)
        if match:
            seen.setdefault(match.group(1), []).append(match.group(2))
    defaults = {name: _plain(values[0]) for name, values in seen.items() if len(values) == 1 and _LITERAL.match(values[0])}
    if not defaults:
        raise ScanError(f"{DEFAULTS}: no DEFAULT_* macro defined once as a plain value")
    return defaults


def _outermost_if(lines: list[str], index: int, file: str) -> tuple[int, int]:
    """0-based (start, end) of the outermost #if around a line, to its #endif; the line itself where none is."""
    bare = without_comments(lines, file)

    def conditional(at: int) -> str | None:
        found = directive(lines[at], bare[at], f"{file}:{at + 1}")
        return found[1] if found and found[1] not in ("elif", "else") else None

    opened: list[int] = []
    for at in range(index):
        word = conditional(at)
        if word is None:
            continue
        if word != "endif":
            opened.append(at)
        elif not opened:
            raise ScanError(f"{file}:{at + 1}: #endif without #if")
        else:
            opened.pop()
    if not opened:
        return index, index
    depth = len(opened)
    for at in range(index, len(lines)):
        word = conditional(at)
        if word is not None:
            depth += -1 if word == "endif" else 1
            if depth == 0:
                return opened[0], at
    raise ScanError(f"{file}: a #if never ends")


def _returned(lines: list[str], function: str, case: str, file: str) -> str:
    """The text a function returns under `case <case>:`, such as the name config_get_default_video gives a video
    driver's enum value, which is what video_driver holds."""
    _line, body = _body(lines, function, file)
    text = re.search(rf'case {case}:\s*return "([^"]+)";', "\n".join(body))
    if text is None:
        raise ScanError(f"{file}: {function} no longer names {case}")
    return text.group(1)


def _video_driver(lines: list[str], condition: Callable[[str, int], bool], found: Found) -> None:
    """video_driver's default: its SETTING_ line has none, and config_set_defaults gives it
    config_get_default_video(), the name of the VIDEO_DEFAULT_DRIVER the build compiles, picked by a chain of #ifs."""
    first = next((index for index, line in enumerate(lines) if _DRIVER.search(line)), None)
    if first is None:
        raise ScanError(f"{CONFIG}: no VIDEO_DEFAULT_DRIVER, which video_driver's default is read from")
    start, end = _outermost_if(lines, first, CONFIG)
    chosen = [(number, m.group(1)) for number, line in compiled_lines(lines, start, end, condition, CONFIG) if (m := _DRIVER.search(line))]
    if len(chosen) != 1:
        raise ScanError(f"{CONFIG}: the build compiles {len(chosen)} VIDEO_DEFAULT_DRIVER lines, not one")
    number, driver = chosen[0]
    name = _returned(lines, "config_get_default_video", driver, CONFIG)
    text = "\n".join(lines)
    takes = r"\bdef_video\s*=\s*config_get_default_video\(\);", r"settings->arrays\.video_driver,\s*def_video\)"
    if not all(re.search(pattern, text) for pattern in takes):
        raise ScanError(f"{CONFIG}: video_driver no longer takes config_get_default_video")
    _require(found, "video_driver")
    found["video_driver"] = (found["video_driver"][0], name, f"{CONFIG}:{number}")


def _compiled(lines: list[str], number: int, condition: Callable[[str, int], bool]) -> bool:
    """Whether the Android build compiles a line of configuration.c, by the #ifs around it."""
    start, end = _outermost_if(lines, number - 1, CONFIG)
    return any(compiled == number for compiled, _line in compiled_lines(lines, start, end, condition, CONFIG))


def _key_lines(lines: list[str], defaults: dict[str, str], found: Found, condition: Callable[[str, int], bool]) -> None:
    """Every SETTING_ line's key, with its type and its default. A key the source has two lines for, under different
    #ifs, takes the one the Android build compiles; the first, where it compiles both or neither."""
    first: dict[str, int] = {}
    bare = without_comments(lines, CONFIG)
    for number, line in enumerate(lines, 1):
        match = _SETTING.match(line)
        if _ANY_SETTING.match(line) and not _ANY_SETTING.match(bare[number - 1]):
            raise ScanError(f"{CONFIG}:{number}: a SETTING_ line in a block comment, which this scanner would read as a key")
        if not match:
            if _ANY_SETTING.match(line):
                raise ScanError(f"{CONFIG}:{number}: can't read this SETTING_ line (a type it doesn't know, or wrapped over lines)")
            continue
        kind, key, rest = match.groups()
        if key in found and (_compiled(lines, first[key], condition) or not _compiled(lines, number, condition)):
            continue
        first.setdefault(key, number)
        args = [arg.strip() for arg in rest.split(",")]
        default = None
        if len(args) >= 3:
            if _LITERAL.match(args[2]):
                default = _plain(args[2])
            elif args[2] in defaults:
                default = defaults[args[2]]
        found[key] = (_TYPES[kind], default, f"{CONFIG}:{number}")


def _binds(lines: list[str], found: Found) -> tuple[dict[str, int], dict[str, int]]:
    """Every player bind, for players 1-16, and every hotkey (player 1 only, prefix "input"), in each form. Returns
    each one's base and line: the player binds, then the hotkeys."""
    binds: dict[str, int] = {}
    meta: dict[str, int] = {}
    for number, line in enumerate(lines, 1):
        if match := _BIND.match(line):
            binds.setdefault(match.group(1), number)
        elif match := _META_BIND.match(line):
            meta.setdefault(match.group(1), number)
    if not binds:
        return binds, meta  # scan() reports it, once it has checked for any keys at all
    forms = {**_BIND_FORMS, **_label_forms(lines)}
    for base, number in binds.items():
        for player in range(1, PLAYERS + 1):
            for form, kind in forms.items():
                found.setdefault(f"input_player{player}_{base}{form}", (kind, None, f"{CONFIG}:{number}"))
    for base, number in meta.items():
        for form, kind in forms.items():
            found.setdefault(f"input_{base}{form}", (kind, None, f"{CONFIG}:{number}"))
    return binds, meta


def _label_forms(lines: list[str]) -> dict[str, str]:
    """A bind's label forms, which hold text: each is read by its own function, checked here."""
    forms = {}
    for function, form in _LABEL_FORMS.items():
        _line, body = _body(lines, function, CONFIG)
        if f'"{form}"' not in "\n".join(body):
            raise ScanError(f"{CONFIG}: {function} no longer reads the {form} form")
        forms[f"_{form}"] = "string"
    return forms


def _kind(lines: list[str], index: int) -> str:
    """The type of the config read or write within the next six lines."""
    for line in lines[index + 1 : index + 7]:
        match = _KIND.search(line)
        if match:
            kind = match.group(1).lower()
            if kind in ("int", "uint", "uint64"):
                return "int"
            return kind if kind in ("bool", "float") else "string"
    return "string"


def _functions(lines: list[str]) -> list[tuple[str, int]]:
    """(name, index) of every top-level function definition, in order."""
    out = []
    for index, line in enumerate(lines):
        if line[:1].isalpha() or line[:1] == "_":
            match = _FUNCTION.match(line)
            if match:
                out.append((match.group(1), index))
    return out


def _body(lines: list[str], name: str, file: str) -> tuple[int, list[str]]:
    """The 1-based line of a top-level function's definition, and its lines up to the next function."""
    functions = _functions(lines)
    for position, (found, index) in enumerate(functions):
        if found == name:
            end = functions[position + 1][1] if position + 1 < len(functions) else len(lines)
            return index + 1, lines[index:end]
    raise ScanError(f"{file}: no function {name}, which the scanner reads")


def _other_keys(lines: list[str], found: Found) -> None:
    """Keys that aren't SETTING_* lines:
    - ones a loop builds for each player (input_player<N>_<suffix>) or port (<name>_p<N>);
    - ones read or written by name in direct config_get_*/config_set_* calls.
    A read call's type wins, because a write stores a boolean as a string. Code for other files (remaps,
    autoconfig profiles, the salamander config) is left out."""
    function = ""
    direct: dict[str, list[tuple[str, str, int]]] = {}
    for index, line in enumerate(lines):
        if line[:1].isalpha() or line[:1] == "_":
            match = _FUNCTION.match(line)
            if match:
                function = match.group(1)
        if any(word in function for word in _OTHER_FILES):
            continue
        where = f"{CONFIG}:{index + 1}"
        for suffix in _SUFFIX.findall(line):
            if suffix not in _NOT_PLAYER_KEYS:
                kind = _kind(lines, index)
                for player in range(1, PLAYERS + 1):
                    found.setdefault(f"input_player{player}_{suffix}", (kind, None, where))
        for family in _FAMILY.findall(line):
            kind = _kind(lines, index)
            for port in range(1, PLAYERS + 1):
                found.setdefault(f"{family}{port}", (kind, None, where))
        for verb, kind, key in _DIRECT.findall(line):
            direct.setdefault(key, []).append((verb, kind, index + 1))
    for key, calls in direct.items():
        _verb, kind, number = next((call for call in calls if call[0] == "get"), calls[0])
        found.setdefault(key, (_CALL_TYPES.get(kind, "string"), None, f"{CONFIG}:{number}"))


def _remap_keys(lines: list[str], found: Found) -> None:
    """The keys of a remap file, from input_remapping_save_file: per player, the digital key strings with _btn
    and _key, the analog ones with _stk and _key, the device, the analog d-pad mode and the port; then the
    turbo keys, written once."""
    start, body = _body(lines, "input_remapping_save_file", CONFIG)
    strings_at = next((i for i, line in enumerate(body) if "key_strings[" in line), None)
    if strings_at is None:
        raise ScanError(f"{CONFIG}: input_remapping_save_file has no key_strings")
    declared = _KEY_STRINGS.search(body[strings_at])
    if declared is None:
        raise ScanError(f"{CONFIG}: input_remapping_save_file's key_strings isn't declared as [RARCH_FIRST_CUSTOM_BIND + N]")
    end = next((i for i in range(strings_at, len(body)) if "};" in body[i]), None)
    if end is None:
        raise ScanError(f"{CONFIG}: input_remapping_save_file's key_strings never closes")
    strings = re.findall(r'"([^"]+)"', "\n".join(body[strings_at : end + 1]))
    suffixes = {var: suffix for var, suffix in _REMAP_SUFFIX.findall("\n".join(body))}
    if sorted(suffixes.values()) != ["btn", "key", "stk"]:
        raise ScanError(f"{CONFIG}: the remap key suffixes changed shape in input_remapping_save_file")
    analog = int(declared.group(1))
    if len(strings) != FIRST_CUSTOM_BIND + analog:
        raise ScanError(
            f"{CONFIG}: input_remapping_save_file's key_strings has {len(strings)} strings, "
            f"not RARCH_FIRST_CUSTOM_BIND ({FIRST_CUSTOM_BIND}) + {analog}"
        )
    where = f"{CONFIG}:{start + strings_at}"
    singles = {}
    for literal, template in (
        ('"input_libretro_device_p"', "input_libretro_device_p{n}"),
        ('"_analog_dpad_mode"', "input_player{n}_analog_dpad_mode"),
        ('"input_remap_port_p"', "input_remap_port_p{n}"),
    ):
        at = next((i for i, line in enumerate(body) if literal in line), None)
        if at is None:
            raise ScanError(f"{CONFIG}: input_remapping_save_file no longer writes {literal}")
        singles[template] = f"{CONFIG}:{start + at}"
    for player in range(1, PLAYERS + 1):
        for string in strings[:FIRST_CUSTOM_BIND]:
            for suffix in ("btn", "key"):
                found[f"input_player{player}_{suffix}_{string}"] = ("int", None, where)
        for string in strings[FIRST_CUSTOM_BIND:]:
            for suffix in ("stk", "key"):
                found[f"input_player{player}_{suffix}_{string}"] = ("int", None, where)
        for template, line in singles.items():
            found[template.format(n=player)] = ("int", None, line)
    for offset, line in enumerate(body):
        for verb, kind, key in _DIRECT.findall(line):
            if verb == "set":
                literal_bool = '? "true" : "false"' in line
                found.setdefault(key, ("bool" if literal_bool else _CALL_TYPES.get(kind, "string"), None, f"{CONFIG}:{start + offset}"))


# --- places ------------------------------------------------------------------------------------------


def _require(cfg: Found, key: str) -> tuple[str, ...]:
    if key not in cfg:
        raise ScanError(f"{CONFIG}: {key} isn't a key, and a place's mover or condition needs it")
    return (key,)


def _on(cfg: Found, key: str, value: str) -> Condition:
    return Condition(CFG, _require(cfg, key), value)


def _data_folder(platform: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """<storage>/RetroArch when shared storage is writable by path, the app's own external folder when only
    that is, and the private app folder as a fallback. Its launcher passes the first two as extras."""
    switch = _first(platform, "switch (storage_permissions)")
    if switch is None:
        raise ScanError(f"{PLATFORM}: can't find RetroArch's data folder (no switch (storage_permissions))")
    block = "\n".join(platform[switch : switch + 24])
    for token in ("INTERNAL_STORAGE_APPDIR_WRITABLE", "INTERNAL_STORAGE_NOT_WRITABLE", "INTERNAL_STORAGE_WRITABLE", '"RetroArch"'):
        if token not in block:
            raise ScanError(f"{PLATFORM}: the storage switch no longer has {token}")
    moved_by = []
    for extra in ("SDCARD", "EXTERNAL"):
        if _first(platform, f'"{extra}"') is None:
            raise ScanError(f"{PLATFORM}: the launcher extra {extra} is gone")
        moved_by.append(Mover("launcher", name=extra))
    places["data"] = Place(
        "folder",
        purpose="data",
        at=(Alternative("shared", "RetroArch", "path_access"), Alternative("app_external"), Alternative("private", when="fallback")),
        moved_by=tuple(moved_by),
    )
    where[place_item("data")] = f"{PLATFORM}:{switch}"


def _config_file(preferences: list[str], platform: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """RetroArch uses the config file its launcher passes as CONFIGFILE. Its own launcher passes
    getExternalFilesDir(null)/retroarch.cfg (getFilesDir() when that's missing), or a per-core file when the
    private preference global_config_enable is off."""
    external = _first(preferences, "getExternalFilesDir(null)")
    name = _first(preferences, f'"{CFG}"')
    if external is None or name is None or _first(preferences, "getFilesDir()") is None:
        raise ScanError(f"{PREFERENCES}: can't find where {CFG} lives")
    if _first(platform, '"CONFIGFILE"') is None:
        raise ScanError(f"{PLATFORM}: the launcher extra CONFIGFILE is gone")
    if _first(preferences, '"global_config_enable"') is None:
        raise ScanError(f"{PREFERENCES}: the preference global_config_enable is gone")
    places[CFG] = Place(
        "file",
        format=FMT,
        keys_from="own",
        at=(Alternative("app_external", CFG), Alternative("private", CFG, "fallback")),
        moved_by=(Mover("launcher", name="CONFIGFILE"), Mover("preference", name="global_config_enable")),
    )
    where[place_item(CFG)] = f"{PREFERENCES}:{name}"


def _folders(platform: list[str], cfg: Found, places: dict[str, Place], where: dict[str, str]) -> None:
    """saves, states, system and config under the data folder, and remaps under config, each moved by its own
    key in retroarch.cfg."""
    text = "\n".join(platform)
    seen = set()
    for match in _FOLDER.finditer(text):
        macro, base, path = match.groups()
        if macro not in _FOLDERS:
            continue
        name, purpose, key = _FOLDERS[macro]
        places[name] = Place("folder", purpose=purpose, at=(Alternative(_BASES[base], path),), moved_by=(Mover("key", CFG, _require(cfg, key)),))
        where[place_item(name)] = f"{PLATFORM}:{text.count(chr(10), 0, match.start()) + 1}"
        seen.add(macro)
    for macro, (name, _purpose, _key) in _FOLDERS.items():
        if macro not in seen:
            raise ScanError(f"{PLATFORM}: can't find the {name} folder ({macro})")


def _scoped(name: str, scope: str, keys_from: str, layering: str, alternatives: tuple[Alternative, ...], format: str = FMT) -> Place:
    """A file per core, content folder or game. One that takes its keys from elsewhere takes all of them: an
    override any retroarch.cfg key, a remap any of the core's remap keys, an options file any core option, a preset
    any parameter of its shaders."""
    return Place("file", format=format, keys_from=keys_from, takes=None if keys_from == "own" else "all", scope=scope, layering=layering, at=alternatives)


def _overrides(config: list[str], cfg: Found, places: dict[str, Place], where: dict[str, str]) -> None:
    """config_load_override: the core's, the content folder's and the game's .cfg under the config folder, each
    appended over the last, while auto_overrides_enable is on."""
    line, body = _body(config, "config_load_override", CONFIG)
    text = "\n".join(body)
    for token in ("APPLICATION_SPECIAL_DIRECTORY_CONFIG", '".cfg"', "content_dir_name", "game_name"):
        if token not in text:
            raise ScanError(f"{CONFIG}: config_load_override no longer uses {token}")
    on = (_on(cfg, "auto_overrides_enable", "true"),)
    for scope, stem in (("core", "{library_name}"), ("content_folder", "{content_folder}"), ("game", "{game}")):
        name = f"{scope}_override"
        places[name] = _scoped(name, scope, CFG, "stack", (Alternative("config", f"{{library_name}}/{stem}.cfg", "key", if_=on),))
        where[place_item(name)] = f"{CONFIG}:{line}"


def _remaps(config: list[str], cfg: Found, places: dict[str, Place], where: dict[str, str]) -> None:
    """config_load_remap: the same three names with .rmp under the remap folder, only the most specific one
    read, while auto_remaps_enable is on; in a per-controller folder when sorting by controller is on."""
    line, body = _body(config, "config_load_remap", CONFIG)
    text = "\n".join(body)
    for token in ("FILE_PATH_REMAP_EXTENSION", "goto success", "sort_remaps_by_controller"):
        if token not in text:
            raise ScanError(f"{CONFIG}: config_load_remap no longer uses {token}")
    on = _on(cfg, "auto_remaps_enable", "true")
    by_controller = _on(cfg, "input_remap_sort_by_controller_enable", "true")
    for scope, stem in (("core", "{library_name}"), ("content_folder", "{content_folder}"), ("game", "{game}")):
        name = REMAP if scope == "core" else f"{scope}_remap"
        places[name] = _scoped(
            name,
            scope,
            "own" if name == REMAP else REMAP,
            "first",
            (
                Alternative("remaps", f"{{library_name}}/{{controller}}/{stem}.rmp", "key", if_=(on, by_controller)),
                Alternative("remaps", f"{{library_name}}/{stem}.rmp", "key", if_=(on,)),
            ),
        )
        where[place_item(name)] = f"{CONFIG}:{line}"


def _core_options(runloop: list[str], cfg: Found, places: dict[str, Place], where: dict[str, str]) -> None:
    """runloop_init_core_options_path: the game's .opt, else the folder's, both while game_specific_options is on;
    else the core's .opt while global_core_options is off, or the global file beside retroarch.cfg."""
    line, body = _body(runloop, "runloop_init_core_options_path", RUNLOOP)
    text = "\n".join(body)
    for token in ("game_specific_options", "validate_folder_options", "FILE_PATH_CORE_OPTIONS_CONFIG"):
        if token not in text:
            raise ScanError(f"{RUNLOOP}: runloop_init_core_options_path no longer uses {token}")
    if '".opt"' not in "\n".join(_body(runloop, "validate_per_core_options", RUNLOOP)[1]):
        raise ScanError(f"{RUNLOOP}: validate_per_core_options no longer builds .opt files")
    per_game = (_on(cfg, "game_specific_options", "true"),)
    for scope, stem in (("content_folder", "{content_folder}"), ("game", "{game}")):
        name = f"{scope}_options"
        places[name] = _scoped(name, scope, "cores", "first", (Alternative("config", f"{{library_name}}/{stem}.opt", "key", if_=per_game),))
        where[place_item(name)] = f"{RUNLOOP}:{line}"
    places["core_options"] = _scoped(
        "core_options", "core", "cores", "first",
        (Alternative("config", "{library_name}/{library_name}.opt", "key", if_=(_on(cfg, "global_core_options", "false"),)),),
    )
    where[place_item("core_options")] = f"{RUNLOOP}:{line}"
    places["global_options"] = Place(
        "file",
        format=FMT,
        keys_from="cores",
        takes="all",
        at=(
            Alternative("app_external", "retroarch-core-options.cfg", "key", if_=(_on(cfg, "global_core_options", "true"),)),
            Alternative("private", "retroarch-core-options.cfg", "fallback"),
        ),
        moved_by=(Mover("key", CFG, _require(cfg, "core_options_path")),),
    )
    where[place_item("global_options")] = f"{RUNLOOP}:{line}"


def _pinned(lines: list[str], function: str, file: str, pins: tuple[tuple[str, str], ...]) -> int:
    """The 1-based line of a function whose body matches every pin, a pattern and what it shows the function does;
    one that no longer matches is a scanner problem saying so."""
    line, body = _body(lines, function, file)
    text = "\n".join(body)
    for pattern, does in pins:
        if re.search(pattern, text, re.DOTALL) is None:
            raise ScanError(f"{file}: {function} no longer {does}")
    return line


def _takes_slang(tree: Tree, file: str, function: str, defines: Defines) -> bool:
    """Whether a video context's flags, as the Android build compiles them, say it loads Slang shaders."""
    lines = tree.read(file).splitlines()
    line, body = _body(lines, function, file)
    compiled = compiled_lines(lines, line - 1, line + len(body) - 2, _condition_in(file, defines), file)
    return any(_SLANG in text for _number, text in compiled)


def _presets(tree: Tree, config: list[str], cfg: Found, defines: Defines, places: dict[str, Place], where: dict[str, str]) -> None:
    """video_shader_load_auto_shader_preset: one preset is loaded, the first found of the game's, the content
    folder's and the core's, in the core's folder under the config folder, then `global` in the config folder
    itself. video_shader_get_current_shader_preset calls it only while video_shader_enable and auto_shaders_enable
    are on, and video_shader_load_shader_preset_internal tries only the kinds the video context's flags name: on
    Android the Vulkan context's is Slang, and the OpenGL ES one's isn't."""
    shaders = tree.read(SHADERS).splitlines()
    loader = "video_shader_load_auto_shader_preset"
    line = _pinned(
        shaders,
        loader,
        SHADERS,
        (
            (r"const char \*video_shader_directory,\s*const char \*menu_config_directory,", "looks in the menu config folder first"),
            (r"dirs\[0\]\s*=\s*menu_config_directory;", "looks in the menu config folder first"),
            (
                r"fill_pathname_parent_dir_name\(content_dir_name,\s*rarch_path_basename,.*game_name\s*=\s*path_basename\(rarch_path_basename\);",
                "names a preset after the game's file or its folder",
            ),
        ),
    )
    if _TRY.findall("\n".join(_body(shaders, loader, SHADERS)[1])) != _TRIES:
        raise ScanError(f"{SHADERS}: {loader} no longer tries the game's, the content folder's, the core's, then global, returning at the first found")
    built = "builds a preset's path from the folder, the core's name, the name and the extension"
    _pinned(
        shaders,
        "video_shader_load_shader_preset_internal",
        SHADERS,
        (
            (r"types\[\]\s*=\s*\{[^}]*\bRARCH_SHADER_SLANG\b", "tries Slang presets"),
            (r"if \(!BIT32_GET\(flags\.flags, video_shader_type_to_flag\(types\[i\]\)\)\)\s*continue;", "goes by the video context's flags"),
            (r"fill_pathname_join_special_ext\(s,\s*shader_directory, core_name,\s*special_name,\s*video_shader_get_preset_extension\(types\[i\]\),", built),
            (r"fill_pathname_join\(s, shader_directory, special_name, len\);\s*strlcpy\(s \+ _len, video_shader_get_preset_extension\(types\[i\]\),", built),
        ),
    )
    switched = "returns nothing while video_shader_enable is off"
    _pinned(
        shaders,
        "video_shader_get_current_shader_preset",
        SHADERS,
        (
            (r"\bvideo_shader_enable\s*=\s*settings->bools\.video_shader_enable;", switched),
            (r"if \(!video_shader_enable\)\s*return NULL;", switched),
            (
                r"\bauto_shaders_enable\s*=\s*settings->bools\.auto_shaders_enable;.*"
                rf"if \(auto_shaders_enable\)(?:\s|/\*[^*]*\*/|\{{)*if \({loader}\(\s*settings->paths\.directory_video_shader,\s*settings->paths\.directory_menu_config,",
                "looks for a preset only while auto_shaders_enable is on, in the folders the scanner takes it to",
            ),
        ),
    )
    extension = _returned(shaders, "video_shader_get_preset_extension", "RARCH_SHADER_SLANG", SHADERS)
    if not _takes_slang(tree, VULKAN_CONTEXT, "android_gfx_ctx_vk_get_flags", defines):
        raise ScanError(f"{VULKAN_CONTEXT}: the Vulkan context no longer takes Slang presets")
    if _takes_slang(tree, EGL_CONTEXT, "android_gfx_ctx_get_flags", defines):
        raise ScanError(f"{EGL_CONTEXT}: the OpenGL ES context takes Slang presets now, so video_driver needn't be Vulkan's for one to load")
    vulkan = _returned(config, "config_get_default_video", "VIDEO_VULKAN", CONFIG)
    on = (_on(cfg, "video_shader_enable", "true"), _on(cfg, "auto_shaders_enable", "true"), _on(cfg, "video_driver", vulkan))
    for scope, stem in (("game", "{game}"), ("content_folder", "{content_folder}"), ("core", "{library_name}")):
        name = f"{scope}_preset"
        places[name] = _scoped(name, scope, "shaders", "first", (Alternative("config", f"{{library_name}}/{stem}{extension}", "key", if_=on),), PRESET)
        where[place_item(name)] = f"{SHADERS}:{line}"
    places["global_preset"] = Place("file", format=PRESET, keys_from="shaders", takes="all", at=(Alternative("config", f"global{extension}", "key", if_=on),))
    where[place_item("global_preset")] = f"{SHADERS}:{line}"


def _bundled_shaders(platform: list[str], preferences: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """Where the shaders the APK brings are. The launcher has RetroArch unpack its assets into the app's own folder
    (bundle_assets_dst_path, the package's dataDir), whatever folders you set. RetroArch's default for its shader
    folder is a folder under app_dir, the launcher's DATADIR extra, which this scanner takes for that same private
    folder, as it does for the data folder's fallback: that folder is the place. Which folders the APK has below it
    is the APK's to say, not this source's."""
    text = "\n".join(platform)
    folder = _SHADER_FOLDER.search(text)
    if folder is None or _first(platform, '"DATADIR"') is None:
        raise ScanError(f"{PLATFORM}: can't find the bundled shaders' folder (DEFAULT_DIR_SHADER under app_dir, the DATADIR extra)")
    if _first(preferences, '"bundle_assets_dst_path"') is None or _first(preferences, "getApplicationInfo().dataDir") is None:
        raise ScanError(f"{PREFERENCES}: the launcher no longer sets bundle_assets_dst_path to the app's own folder")
    places["bundled_shaders"] = Place("folder", at=(Alternative("private", folder.group(1)),))
    where[place_item("bundled_shaders")] = f"{PLATFORM}:{text.count(chr(10), 0, folder.start()) + 1}"


# --- build, version, input ---------------------------------------------------------------------


Lines = list[tuple[int, str]]  # (1-based line, text)


def _gradle_block(lines: Lines, name: str, within: str) -> Lines:
    """The block `name { ... }` that sits directly in `lines`, from its opening line to its closing brace, found by
    counting braces. A block of that name nested deeper, such as sourceSets' aarch64, isn't it."""
    depth = 0
    for position, (_number, line) in enumerate(lines):
        if depth == 0 and re.match(rf"{name}\s*\{{", line.strip()):
            inner = 0
            for end in range(position, len(lines)):
                inner += lines[end][1].count("{") - lines[end][1].count("}")
                if inner <= 0:
                    return lines[position : end + 1]
            raise ScanError(f"{GRADLE}: the {name} block {within} never closes")
        depth += line.count("{") - line.count("}")
    raise ScanError(f"{GRADLE}: no {name} block {within}")


def _target(block: Lines) -> tuple[int, int] | None:
    return next(((int(m.group(1)), n) for n, line in block if (m := _TARGET.match(line))), None)


def _android(gradle: list[str]) -> Lines:
    return _gradle_block(list(enumerate(gradle, 1)), "android", "at the top level")[1:-1]


def _flavor(gradle: list[str]) -> Lines:
    """android { productFlavors { FLAVOR } }, the build reap installs."""
    return _gradle_block(_gradle_block(_android(gradle), "productFlavors", "in android")[1:-1], FLAVOR, "in productFlavors")


def _build(manifest: list[str], gradle: list[str]) -> tuple[Build, str]:
    """The manifest's package plus the flavor's suffix, and that flavor's target SDK, or else
    android { defaultConfig }'s."""
    package = next(((m.group(1), n) for n, line in enumerate(manifest, 1) if (m := _PACKAGE.search(line))), None)
    if package is None:
        raise ScanError(f"{MANIFEST}: no package")
    android = _android(gradle)
    flavor = _flavor(gradle)
    suffix = next((m.group(1) for _n, line in flavor if (m := _SUFFIX_ID.match(line))), "")
    target = _target(flavor) or _target(_gradle_block(android, "defaultConfig", "in android"))
    if target is None:
        raise ScanError(f"{GRADLE}: no targetSdkVersion in the {FLAVOR} flavor or defaultConfig")
    return Build(package[0] + suffix, FLAVOR, target[0]), f"{MANIFEST}:{package[1]}, {GRADLE}:{target[1]}"


def _version(manifest: list[str]) -> tuple[str, str]:
    for number, line in enumerate(manifest, 1):
        match = _VERSION.search(line)
        if match:
            return match.group(1), f"{MANIFEST}:{number}"
    raise ScanError(f"{MANIFEST}: no versionName")


def _input(cfg: Found, meta: dict[str, int]) -> tuple[Input, str]:
    """RetroArch maps a pad by its name, from its autoconfig profiles, and has a hotkey-enable button."""
    if "enable_hotkey" not in meta:
        raise ScanError(f"{CONFIG}: no enable_hotkey bind")
    if "input_autodetect_enable" not in cfg:
        raise ScanError(f"{CONFIG}: no input_autodetect_enable key, the switch for detecting a pad by name")
    return Input("by_name", "input_enable_hotkey"), f"{CONFIG}:{meta['enable_hotkey']}"
