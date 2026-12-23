"""Flycast's scanner: its keys and places, read from flyinghead/flycast's source as an Android arm64 build takes it.

The options, emu.cfg's keys, are read by reap.scan.apps.flycastoptions. emu.cfg sits in the home folder,
Android/data/<package>/files, which a private preference holds and nothing in the app moves: anything new that sets
the folder or the preference, or opens the screen where a folder is picked, in any native or Java file the build has, is
a scanner problem. The game and BIOS folders are picked in Android's folder picker, saves follow two keys that hold a
path, and Dreamcast and NAOMI share every place. The BIOS files' names come from the flash loader and the table of
NAOMI BIOS sets. The version is the release's tag: the build names itself with
`git describe`, and no file of the source holds it. Its release is the one the pack installs, since a tag may have no
APK (v2.3.2 had none).
"""

from __future__ import annotations

import re
from pathlib import Path

from reap.appdata import Alternative, BiosFile, Build, Facts, Input, Key, Mover, Place, Scan, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.scan.apps import android
from reap.scan.apps.cpp import find, strip_comment
from reap.scan.apps.flycastoptions import FILES as OPTION_FILES
from reap.scan.apps.flycastoptions import DEFINED, KINDS, KNOWN, OPTION_CPP, OPTION_H, STRING, Option, compiled, read_options
from reap.scan.apps.native import Frame, Read, read_native
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, pack_release
from reap.scan.tree import Tree

SOURCE = "https://github.com/flyinghead/flycast.git"
PACK_ID = "com.flycast.emulator"
CFG = "emu.cfg"
PAD = "pad_map"  # a pad's own file, named after it

CFG_CPP = "core/cfg/cfg.cpp"
INI_H = "core/cfg/ini.h"
INI_CPP = "core/cfg/ini.cpp"
OSLIB = "core/oslib/oslib.cpp"
STDCLASS = "core/stdclass.cpp"
STDCLASS_H = "core/stdclass.h"
NVMEM = "core/hw/flashrom/nvmem.cpp"
EMULATOR_CPP = "core/emulator.cpp"
NAOMI_ROMS = "core/hw/naomi/naomi_roms.cpp"
NAOMI_CART = "core/hw/naomi/naomi_cart.cpp"
SETTINGS_UI = "core/ui/settings_general.cpp"
VIDEO_UI = "core/ui/settings_video.cpp"
TRANSFORM = "core/rend/transform_matrix.cpp"
GUI = "core/ui/gui.cpp"
GUI_H = "core/ui/gui.h"
NULLDC = "core/nullDC.cpp"
GAMEPAD = "core/input/gamepad_device.cpp"
MAPPING_CPP = "core/input/mapping.cpp"
MAPPING_H = "core/input/mapping.h"
STUDIO = "shell/android-studio/"
JAVA = STUDIO + "flycast/src/main/java/com/flycast/emulator/"
NATIVE = STUDIO + "flycast/src/main/jni/src/"
CONFIG_JAVA = JAVA + "config/Config.java"
ACTIVITY = JAVA + "BaseGLActivity.java"
APPLICATION = JAVA + "Emulator.java"
STORAGE = JAVA + "AndroidStorage.java"
ANDROID_CPP = NATIVE + "Android.cpp"
ANDROID_PAD = NATIVE + "android_gamepad.h"
GRADLE = STUDIO + "flycast/build.gradle.kts"
FILES = (
    CFG_CPP, INI_H, INI_CPP, OSLIB, STDCLASS, NVMEM, EMULATOR_CPP, NAOMI_ROMS, NAOMI_CART, SETTINGS_UI, GUI, NULLDC, GAMEPAD, MAPPING_CPP, MAPPING_H,
    CONFIG_JAVA, ACTIVITY, APPLICATION, STORAGE, ANDROID_CPP, ANDROID_PAD, GRADLE,
)

# The names the settings screen's #ifs ask for, which hide some rows on Android.
UI_DEFINED = DEFINED | {"__linux__", "USE_RACHIEVEMENTS"}
UI_KNOWN = UI_DEFINED | KNOWN | {"TARGET_IPHONE", "TARGET_MAC", "USE_DISCORD", "__SWITCH__"}

# How often each native file sets the home folder or the data folder in it, or opens the screen where one is picked (Flycast
# 2.3 had a button for that in its settings). Android.cpp: both on the start, home itself where data/ can't be made, and a
# restored backup's home. gui.cpp: that screen, which opens only while there is no home folder, and what it sets.
# nullDC.cpp: the start with none. The headers declare the functions, and stdclass.cpp defines two. Any other file: never.
SETTERS = {ANDROID_CPP: 4, GUI: 5, GUI_H: 1, NULLDC: 1, STDCLASS: 2, STDCLASS_H: 2}

SECRETS = frozenset({("achievements", "Token"), ("achievements", "UserName"), ("network", "ISPUsername")})
_SECRET_LIKE = re.compile(r"(?i:token|pass|secret|login|auth|credential|cookie|api_?key|stream_?key)|[Uu]ser")

BEYOND = (
    "emu.cfg's per-game sections, [<game id>] with keys <section>.<name>: a game's value beats the global one",
    "emu.cfg's keys outside the options: [cheats], [input] maple_<pad>, [log], [vgamepad], the audio backends' sections, [naomi], [window], [record], HideCdromDrives, DCNetServer, vkPipelineCache",
    "a pad's other files in mappings/: Android_<pad name>-<descriptor>.cfg, _<game id>.cfg and _arcade.cfg, each read in place of the pad's own",
)

PAD_NAME = "std::string GamepadDevice::make_mapping_filename("
_PORT = "if (key[key.size() - 1] >= '1' && key[key.size() - 1] <= '3')"
PAD_LINES = (  # (file, a function's start or None for the whole file, the lines it has to have)
    (GAMEPAD, PAD_NAME, (
        'std::string mapping_file = api_name() + "_" + name();', "if (instance)", "if (perGame && !settings.content.gameId.empty())",
        "if (system != DC_PLATFORM_DREAMCAST)", 'mapping_file += ".cfg";',
    )),
    (ANDROID_PAD, None, ('GamepadDevice(maple_port, "Android")', "_name = name;", "loadMapping();", "save_mapping();")),  # the pad's first press makes the file
    (MAPPING_H, None, ("CURRENT_FILE_VERSION = 4;",)),
    (MAPPING_CPP, "std::shared_ptr<InputMapping> InputMapping::LoadMapping(", ('path = get_readonly_config_path(std::string("mappings/") + name);',)),
    (MAPPING_CPP, "void InputMapping::load(hostfs::File* fp)", (
        "int bindIndex = 0;", 'mf.get("digital", "bind" + std::to_string(bindIndex++), "");', _PORT,
        'mf.get("analog", "bind" + std::to_string(bindIndex++), "");', "bool positive = s[colon - 1] == '+';",
        "if (version >= 4)", "strSplit(codeStr, ',')", 'mf.get("combo", "bind" + std::to_string(bindIndex++), "");',
        "set_button(port, id, ButtonCombo{inputs, sequential});",
    )),
    (MAPPING_CPP, "const char* InputMapping::InputDef::get_suffix() const", ('return "+";', 'return "-";')),
    (MAPPING_CPP, "std::string InputMapping::InputDef::to_str() const", ("return std::to_string(code) + std::string(get_suffix());",)),
    (MAPPING_CPP, "bool InputMapping::set_button(", ("if (combo.intersects(iter->first))",)),  # the later of two binds on an input wins
    (MAPPING_CPP, "bool InputMapping::save(const std::string& name)", (
        'path = get_writable_config_path(std::string("mappings/") + name);', "int bindIndex = 0;", "option = keyName + std::to_string(port);",
        'mf.set("digital", "bind" + std::to_string(bindIndex), pair.first.inputs.begin()->to_str() + ":" + option);',
        'mf.set("analog", "bind" + std::to_string(bindIndex),',
        'std::to_string(pair.first.first) + (pair.first.second ? "+" : "-") + ":" + option);',
        '"combo",', 'codes += ",";', "codes += inputDef.to_str();", 'codes + ":" + option + ":" + std::to_string(pair.first.sequential ? 1 : 0));',
    )),
    (ACTIVITY, None, (  # a hat axis reaches the binds as the d-pad's keycodes (FLYCAST_HATS)
        "if (range.getAxis() == MotionEvent.AXIS_HAT_X) {", "else if (range.getAxis() == MotionEvent.AXIS_HAT_Y) {",
        *(f"rc |= deviceManager.buttonEvent(event.getDeviceId(), KeyEvent.KEYCODE_DPAD_{way}, true);" for way in ("LEFT", "RIGHT", "UP", "DOWN")),
    )),
)
MAPPINGS_PATH = frozenset({OPTION_CPP, OPTION_H, MAPPING_CPP, SETTINGS_UI})  # the files that name it; the last hides it on Android

UNASKED = frozenset({"naomidev", "naomigd"})  # in the BIOS table, and asked for by no game

SPEC = android.Spec(
    code_files=(),
    constants_from=(),
    secrets=frozenset(),
    built=("main",),
    unbuilt=("debug", "androidTest", "test"),
    # The two ways an Android app keeps preferences, and the home folder's own preference and the method that writes it.
    markers=("sharedpreferences", "datastore", "pref_home", "saveandroidsettings"),
    unread=(
        android.Unread(JAVA + "RetroAchievementsHostOverrideReceiver.java", "reads home_directory to find emu.cfg, and writes [achievements] HostUrl there, a key option.cpp declares"),
        android.Unread(JAVA + "emu/NativeGLView.java", "opens the default preferences and reads nothing from them"),
    ),
    beyond=BEYOND,
)
LAYOUT = android.Layout(settings=STUDIO + "settings.gradle.kts")

_ACTION = re.compile(r'^\s*\{ (\w+),\s*"\w*",\s*"(\w+)"')  # a row of button_list or axis_list: its input, a section, its name
_SINGLE_FOLDER = re.compile(r"\bmanageSinglePath\(.*\bconfig::(\w+),")
# A getter or a setter of any receiver, its name on the next line too; a resource (getString(R.string.x)) isn't one.
_PREFERENCE_CALL = re.compile(r"\.(get|put)(?:String|Boolean|Int|Long|Float|StringSet)\(\s*(?!(?:\w+\.)*R\.\w+\.)([^,)]+)")
_NATIVE_SOURCE = (".cpp", ".h")
_NOT_ANDROID = ("core/deps/", "core/windows/", "core/linux-dist/")
_SETS_A_FOLDER = re.compile(r"\bset_user_(?:config|data)_dir\(|\bgui_open_onboarding\(|\bGuiState::Onboarding\b")
_DEFINES_AN_OPTION = re.compile(r"\bOption(?:String|<.+>)\s+\w+\s*[({]")
_OPTION_CLASS = re.compile(r": public (?:config::)?Option<")  # option.h has two, which its reader takes


_SCALED = ((TRANSFORM, r"^\s*if \(!rendCtx\.isRTT\)\s*\{\s*if \(!config::EmulateFramebuffer\)\s*\{\s*float upscaling = config::RenderResolution / 480\.f;\s*float w = width \* upscaling;\s*float h = height \* upscaling;"),)
FRAME = Frame(  # the Dreamcast's picture, which rend.Resolution is a multiple of
    Read(VIDEO_UI, r'^\s*resLabels\[i\] = std::to_string\(\(int\)\(scalings\[i\] \* (\d+)\)\) \+ "x"', _SCALED),
    Read(VIDEO_UI, r"^\s*vres\[i\] = scalings\[i\] \* (\d+);", _SCALED),
    Read(TRANSFORM, r"^\s*aspectRatio = ([\d.]+)f / ([\d.]+)f;\s*\}\s*\}\s*return aspectRatio \* config::ScreenStretching / 100\.f;"),
)


def newest(cache: GitCache, http: Http | None = None, pack_dir: Path | None = None) -> Release:
    """The release the pack installs for com.flycast.emulator, at its tag's commit. The pack is cached under
    var/cache/packs beside the source caches, where `reap pack` keeps it."""
    return pack_release(cache, SOURCE, PACK_ID, http or Http(), pack_dir or cache.root.parent / "cache" / "packs")


def is_secret(section: str, name: str) -> bool:
    """The RetroAchievements token and user name, and the name a Dreamcast game dials in with. A key named like one
    that isn't listed is a scanner problem, so a release can't add an unmasked one."""
    if (section, name) in SECRETS:
        return True
    if _SECRET_LIKE.search(name):
        raise ScanError(f"{OPTION_CPP}: {section}.{name} is named like a secret, and the scanner doesn't say whether it is one")
    return False


def scan(tree: Tree) -> Scan:
    where: dict[str, str] = {}
    native_files = [path for path in (*tree.paths("core/"), *tree.paths(NATIVE)) if path.endswith(_NATIVE_SOURCE) and not path.startswith(_NOT_ANDROID)]
    tree.fetch({*FILES, *OPTION_FILES, *native_files})
    lines = {path: [strip_comment(line) for line in tree.read(path).splitlines()] for path in FILES}
    build, where["build"] = _build(lines[GRADLE])
    version, where["version"] = _version(lines[GRADLE], tree.release)
    options = read_options(tree.read)
    keys = _keys(options, lines[SETTINGS_UI], where)
    places: dict[str, Place] = {}
    keys.append(_home(lines, build.package, places, where))
    _config_file(lines, places, where)
    _picked(lines, places, where)
    _saves_and_states(lines, options, places, where)
    keys += _pad_map(lines, places, where)
    pad = find(lines[ANDROID_PAD], "set_button(DC_BTN_X, AKEYCODE_BUTTON_X);", ANDROID_PAD, "the Dreamcast's default map")
    where["input"] = f"{ANDROID_PAD}:{pad}"
    _native(tree, native_files)
    android.sweep(tree, SPEC, {ACTIVITY, APPLICATION, CONFIG_JAVA}, set(), layout=LAYOUT)
    native, where["native"] = read_native(tree, FRAME)
    return Scan(Facts(build, version, places, Input("by_keycode", None), tuple(keys), native=native), where)


def _keys(options: dict[str, Option], ui: list[str], where: dict[str, str]) -> list[Key]:
    """emu.cfg's keys. A string the settings screen shows as one folder holds a path."""
    folders = {m.group(1) for line in ui if (m := _SINGLE_FOLDER.search(line))}
    keys: list[Key] = []
    for member, option in options.items():
        if not option.name:  # kept in memory only: the load drops an entry with no name
            continue
        path = (option.section, option.name)
        kind = "enum" if option.values else "path" if option.type == STRING and member in folders else KINDS[option.type]
        if key_item(CFG, path) in where:
            raise ScanError(f"{option.at}: {option.section}.{option.name} is declared twice")
        where[key_item(CFG, path)] = option.at
        keys.append(Key(CFG, path, kind, default=option.default, values=option.values, secret=kind in ("string", "path") and is_secret(*path)))
    missing = SECRETS - {key.key for key in keys}
    if missing:
        raise ScanError(f"{OPTION_CPP}: no longer has {', '.join('.'.join(key) for key in sorted(missing))}, which the scanner keeps secret")
    return keys


# --- the build and the version -------------------------------------------------------------------------


def _build(gradle: list[str]) -> tuple[Build, str]:
    """The one build there is: product flavors, or a suffix on the application id, would make more than one."""
    text = "\n".join(gradle)
    for shape in ("productFlavors", "applicationIdSuffix", "versionNameSuffix"):
        if shape in text:
            raise ScanError(f"{GRADLE}: has {shape}, so there is more than one build")
    package = re.search(r'^\s*applicationId = "([\w.]+)"', text, re.MULTILINE)
    target = re.search(r"^\s*targetSdk = (\d+)$", text, re.MULTILINE)
    if package is None or target is None:
        raise ScanError(f"{GRADLE}: no {'applicationId' if package is None else 'targetSdk'}")
    return Build(package.group(1), None, int(target.group(1))), f"{GRADLE}:{text.count(chr(10), 0, package.start(1)) + 1}"


def _version(gradle: list[str], release: str | None) -> tuple[str, str]:
    """The release's tag, which `git describe --tags` gives a build of that commit. The APK's own name starts with it and may
    say more: v2.7's was built from an empty commit after the tag, so it's v2.7-1-g44e4c7b50, from the same source."""
    find(gradle, 'commandLine("git", "describe", "--tags", "--always")', GRADLE, "the version's command")
    line = find(gradle, "versionName = gitVersionName()", GRADLE, "the version name")
    if not release:
        raise ScanError(f"{GRADLE}:{line}: the version is the release's tag, and the scan wasn't told it")
    return release, f"{GRADLE}:{line}"


# --- the places ----------------------------------------------------------------------------------------


def _function(lines: list[str], signature: str, file: str) -> list[str]:
    """A function's lines, from its signature to the next line that is a lone `}`."""
    start = find(lines, signature, file, "a function the places rest on") - 1
    end = next((i for i in range(start, len(lines)) if lines[i].rstrip() == "}"), None)
    if end is None:
        raise ScanError(f"{file}:{start + 1}: {signature} never ends")
    return lines[start : end + 1]


def _need(lines: list[str], tokens: tuple[str, ...], file: str, context: str) -> int:
    """Every token is there; the line of the first."""
    return [find(lines, token, file, context) for token in tokens][0]


def _home(lines: dict[str, list[str]], package: str, places: dict[str, Place], where: dict[str, str]) -> Key:
    """The home folder, fixed since nothing in the app changes the preference that holds it, and that preference."""
    declared = next(((m.group(1), n) for n, line in enumerate(lines[CONFIG_JAVA], 1) if (m := re.search(r'String pref_home = "(\w+)";', line))), None)
    if declared is None:
        raise ScanError(f"{CONFIG_JAVA}: no pref_home")
    for file in (ACTIVITY, APPLICATION):
        text = "\n".join(lines[file])
        calls = [(match.group(1), match.group(2).strip(), match.start(2)) for match in _PREFERENCE_CALL.finditer(text)]
        for _action, name, at in calls:
            if name != "Config.pref_home":
                raise ScanError(f"{file}:{text.count(chr(10), 0, at) + 1}: reads or writes a preference this scanner doesn't know: {name}")
        writes = sum(action == "put" for action, _name, _at in calls)
        if writes != 1:  # the default, set on the first start, and the same folder written back on a save
            raise ScanError(f"{file}: writes the home folder's preference {writes} times, not once, so it may no longer be fixed")
    opened = _need(lines[ACTIVITY], ("prefs = PreferenceManager.getDefaultSharedPreferences(this);", 'prefs.getString(Config.pref_home, "");', "homeDir = getDefaultHomeDir();"), ACTIVITY, "the home folder")
    default = _need(lines[ACTIVITY], ("File dir = getExternalFilesDir(null);", "dir = getFilesDir();"), ACTIVITY, "the default home folder")
    _need(lines[ANDROID_CPP], ("set_user_config_dir(path);", 'std::string data_path = path + "data/";', "set_user_data_dir(data_path);"), ANDROID_CPP, "the home folder")
    saves = sum(line.count("SaveAndroidSettings(") for line in lines[ACTIVITY])
    if saves:  # the method is Emulator.java's, and native code calls it with the folder it was started with
        raise ScanError(f"{ACTIVITY}: names SaveAndroidSettings {saves} times, not 0, so the home folder may no longer be fixed")
    find(lines[NULLDC], "if (!config::open())", NULLDC, "the one case that opens the screen where a home folder is picked")
    places["data"] = Place("folder", purpose="data", at=(Alternative("app_external"), Alternative("private", when="fallback")))
    where[place_item("data")] = f"{ACTIVITY}:{default}"
    prefs = f"{package}_preferences.xml"
    places[prefs] = Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{prefs}"),))
    where[place_item(prefs)] = f"{ACTIVITY}:{opened}"
    where[key_item(prefs, (declared[0],))] = f"{CONFIG_JAVA}:{declared[1]}"
    return Key(prefs, (declared[0],), "path")


def _pad_map(lines: dict[str, list[str]], places: dict[str, Place], where: dict[str, str]) -> list[Key]:
    """The file Flycast keeps for one pad, and its keys: the action names Flycast writes there. It writes an action by the
    first name it finds, in button_list and then in axis_list, so an action's later names aren't keys. PAD_LINES holds
    the lines that say how the file is named, read and written, which reap's flycast_mapping handler and flycast_binding
    encoder rest on."""
    for file, signature, tokens in PAD_LINES:
        context = "the d-pad's keys" if file == ACTIVITY else "a pad's file"
        _need(_function(lines[file], signature, file) if signature else lines[file], tokens, file, context)
    named = _function(lines[GAMEPAD], PAD_NAME, GAMEPAD)
    count = sum(re.search(r"\bmapping_file\b", line) is not None for line in named)
    if count != 15:  # the name, the four parts that may follow it, nine characters replaced, and the return
        raise ScanError(f"{GAMEPAD}: builds a pad's file name in {count} lines, not 15")
    for number, line in enumerate(compiled(lines[SETTINGS_UI], SETTINGS_UI, UI_DEFINED, UI_KNOWN), 1):
        if "config::MappingsPath" in line:
            raise ScanError(f"{SETTINGS_UI}:{number}: shows the folder a pad's file is in, so it may no longer be in the home folder")
    places[PAD] = Place("file", format="flycast_mapping", keys_from="own", keeps_foreign=False, at=(Alternative("data", "mappings/Android_{controller}.cfg"),))
    where[place_item(PAD)] = f"{GAMEPAD}:{find(lines[GAMEPAD], PAD_NAME, GAMEPAD, 'a pad file')}"
    keys: list[Key] = []
    seen: set[str] = set()
    actions = compiled(lines[MAPPING_CPP], MAPPING_CPP, UI_DEFINED, UI_KNOWN)
    for table in ("button_list[] =", "axis_list[] ="):
        start = find(actions, table, MAPPING_CPP, "the actions")
        end = next((n for n in range(start, len(actions)) if actions[n].startswith("};")), start)
        rows = [(match, n) for n, line in enumerate(actions[start:end], start + 1) if (match := _ACTION.match(line))]
        body = "\n".join(actions[start + 1 : end])
        if not rows or len(rows) != body.count("{") or "/*" in body:
            raise ScanError(f"{MAPPING_CPP}:{start}: a row of {table[:-4]} isn't an input, a section and a name, alone on its line")
        for match, number in rows:
            if match[1] not in seen:
                seen.add(match[1])
                keys.append(Key(PAD, (match[2],), "binding"))
                where[key_item(PAD, (match[2],))] = f"{MAPPING_CPP}:{number}"
    return keys


def _native(tree: Tree, native: list[str]) -> None:
    """Every native file sets the home and data folders as often as SETTERS says, and only option.cpp defines an option, as
    far as one line shows either: a declaration split over two, or one through `auto`, isn't seen."""
    for path in native:
        found: list[int] = []
        for number, line in enumerate(tree.read(path).splitlines(), 1):
            if not any(word in line for word in ("set_user_", "Option", "nboarding", "MappingsPath")):
                continue
            text = strip_comment(line)
            if "MappingsPath" in text and path not in MAPPINGS_PATH:
                raise ScanError(f"{path}:{number}: names MappingsPath, so a pad's file may no longer be in the home folder")
            found += [number] * len(_SETS_A_FOLDER.findall(text))
            defines = _DEFINES_AN_OPTION.search(text) or (path != OPTION_H and _OPTION_CLASS.search(text))
            if path != OPTION_CPP and defines:
                raise ScanError(f"{path}:{number}: defines an option, and this scanner reads them in {OPTION_CPP} alone")
        wanted = SETTERS.get(path, 0)
        if len(found) != wanted:
            at = ", ".join(map(str, found)) or "nowhere"
            raise ScanError(f"{path}: sets the home or data folder {len(found)} times ({at}), not {wanted}, counting each opening of the screen that picks one, so it may no longer be fixed")


def _config_file(lines: dict[str, list[str]], places: dict[str, Place], where: dict[str, str]) -> None:
    """emu.cfg in the home folder. A save writes every entry the load read, the ones Flycast doesn't know too."""
    name = find(lines[CFG_CPP], f'const char* filename = "{CFG}";', CFG_CPP, "the config file")
    find(lines[CFG_CPP], "cfgPath = get_writable_config_path(filename);", CFG_CPP, "the config file")
    find(lines[INI_H], 'value ? "yes" : "no"', INI_H, "how a bool is written")
    find(lines[INI_H], "ss.precision(7);", INI_H, "how a number is written")
    _need(_function(lines[INI_CPP], "void IniFile::load(const std::string& data, bool cEscape)", INI_CPP), ("if (entry.empty())", "set(curSection, entry, value);"), INI_CPP, "the load")
    find(_function(lines[INI_CPP], "void IniFile::save(std::string& data) const", INI_CPP), "for (const auto& [name, entry] : section.entries)", INI_CPP, "the save")
    places[CFG] = Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", CFG),))
    where[place_item(CFG)] = f"{CFG_CPP}:{name}"


def _picked(lines: dict[str, list[str]], places: dict[str, Place], where: dict[str, str]) -> None:
    """The game folders and the BIOS folders, each a list Android's folder picker adds to, its grant kept."""
    ui = compiled(lines[SETTINGS_UI], SETTINGS_UI, UI_DEFINED, UI_KNOWN)  # a row hidden on Android can't be picked there
    _need(lines[STORAGE], ("Intent.ACTION_OPEN_DOCUMENT_TREE", "takePersistableUriPermission(uri, storageIntentPerms)", "addStorageCallback(uri.toString());"), STORAGE, "the folder picker")
    picker = (Mover("picker", kept="grant"),)
    games = _need(ui, ("hostfs::addStorage(true, false, title,", "contentPath.push_back(path);"), SETTINGS_UI, "the game folders' pick")
    places["roms"] = Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=picker)
    where[place_item("roms")] = f"{SETTINGS_UI}:{games}"
    _need(ui, ("hostfs::addStorage(true, false, T(popupName),", "g_currentPathList->push_back(selection);", 'managePathList(T("BIOS Folders"), T("Select a BIOS folder"), config::BiosPath.get(),'), SETTINGS_UI, "the BIOS folders' pick")
    for signature in ("std::string findFlash(", "std::string findNaomiBios("):
        _need(_function(lines[OSLIB], signature, OSLIB), ("config::BiosPath.get()", "get_readonly_data_path(name)", "config::ContentPath.get()"), OSLIB, signature)
    line = find(lines[OSLIB], "std::string findNaomiBios(", OSLIB, "the BIOS folder")
    places["bios"] = Place("folder", purpose="bios", at=(Alternative("data", "data"),), moved_by=picker, holds=_bios_files(lines))
    where[place_item("bios")] = f"{OSLIB}:{line}"


def _bios_files(lines: dict[str, list[str]]) -> tuple[BiosFile, ...]:
    """The Dreamcast's boot ROM under either name, then each NAOMI set a game asks for. A set is also looked for as a
    .7z, which isn't listed: one name for each."""
    prefix = re.search(r'case DC_PLATFORM_DREAMCAST:\s*return "(\w+)";', "\n".join(lines[NVMEM]))
    names = next((m.group(1) for line in lines[NVMEM] if (m := re.search(r'sys_rom->Load\(getRomPrefix\(\), "([^"]+)"', line))), None)
    size = re.search(r"case DC_PLATFORM_DREAMCAST:(?:(?!break;).)*?platform\.bios_size = (\d+)_MB;", "\n".join(lines[EMULATOR_CPP]), re.DOTALL)
    if prefix is None or names is None or size is None:
        raise ScanError(f"{NVMEM} and {EMULATOR_CPP} no longer give the Dreamcast BIOS's names and size")
    boot = tuple(BiosFile(name.replace("%", prefix.group(1)), (int(size.group(1)) * 1024 * 1024,)) for name in names.split(";"))
    _need(lines[NAOMI_CART], ('findNaomiBios(arch_name + ".zip")', 'findNaomiBios(arch_name + ".7z")', 'const char *bios = "naomi";'), NAOMI_CART, "a NAOMI BIOS set")
    return boot + tuple(BiosFile(f"{name}.zip") for name in _naomi_sets(lines[NAOMI_ROMS]))


def _naomi_sets(roms: list[str]) -> list[str]:
    """The BIOS sets the game list asks for, by archive: the table's name, or the file name that follows its ROMs."""
    table = find(roms, "const BIOS_t BIOS[] =", NAOMI_ROMS, "the BIOS table")
    games = find(roms, "const Game Games[] =", NAOMI_ROMS, "the game list")
    archives: dict[str, str] = {}
    name, depth = None, 0
    for number in range(table, games - 1):
        text = roms[number].strip()
        if depth == 2 and (match := re.match(r'^"([\w-]+)",?$', text)):
            name = match.group(1) if name is None else name
            archives[name] = match.group(1)  # the second name of an entry is its file's
        depth += text.count("{") - text.count("}")
        if depth == 1:
            name = None
    if "naomi" not in archives:
        raise ScanError(f"{NAOMI_ROMS}: the BIOS table has no naomi")
    asked = {"naomi"} | {m.group(1) for line in roms[games:] if (m := re.match(r'^\s*"([\w-]+)",\s*$', line)) and m.group(1) in archives}
    unasked = set(archives) - asked - UNASKED
    if unasked:
        raise ScanError(f"{NAOMI_ROMS}: no game asks for {', '.join(sorted(unasked))}, or the game list reads differently now")
    return sorted({archives[name] for name in asked})


def _saves_and_states(lines: dict[str, list[str]], options: dict[str, Option], places: dict[str, Place], where: dict[str, str]) -> None:
    """The Dreamcast's memory cards, the NAOMI's saves and the save states, each in the data folder unless its option names
    another. A key reap can write moves one that names a single folder; the states' is a list."""
    find(lines[STDCLASS], "return get_writable_data_path(settings.content.fileName);", STDCLASS, "a game's save prefix")
    for place, purpose, signature, tokens, member in (
        ("vmus", "saves", "std::string getVmuPath(", ("config::VMUPath.get().empty()", "get_writable_data_path(vmuName)"), "VMUPath"),
        ("arcade_saves", "saves", "std::string getArcadeFlashPath()", ('config::SavePath.get() + "/"', "return get_game_save_prefix();"), "SavePath"),
        ("states", "states", "std::string getSavestatePath(", ("config::SavestatePath.get()", "return get_writable_data_path(state_file);"), "SavestatePath"),
    ):
        _need(_function(lines[OSLIB], signature, OSLIB), tokens, OSLIB, signature)
        if member not in options:
            raise ScanError(f"{OPTION_CPP}: no {member} option")
        option = options[member]
        movers = (Mover("key", file=CFG, key=(option.section, option.name)),) if option.type == STRING else ()
        places[place] = Place("folder", purpose=purpose, at=(Alternative("data", "data"),), moved_by=movers)
        where[place_item(place)] = f"{OSLIB}:{find(lines[OSLIB], signature, OSLIB, signature)}"
