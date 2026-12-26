"""ARMSX2's scanner: its hotkeys, controller binds, settings and places, read from ARMSX2/ARMSX2's Kotlin, C++ and build
files.

ARMSX2 (a PCSX2 fork) keeps its settings as one JSON string, `config.global`, in the private preferences file ARMSX2.xml,
and pushes them into PCSX2-Android.ini at every game start (Settings.applyTo). So the INI is not a place: a value written
there is undone, for every key the app pushes, which is every setting it shows. The scanner pins that push, call by call,
because an ARMSX2 that stops doing it could take its settings by file.

Files read:

- input/ControllerMappings.kt: the hotkeys (enum SysHotkey: a preferences key and a label, plus the ".mod" key for
  the button held with it) and the controller binds (the actions list: an id under "pad.map.", a label and a default
  keycode). Every line of the two lists must be read, or the scan is a scanner problem;
- runtime/MainActivityRuntime.kt: the preferences file's name, the three folder keys, the default data folder, the fixed
  BIOS folder, and the push at a game start; config/Settings.kt and native-lib.cpp: where the push goes; NativeApp.java:
  that the core is given the fixed BIOS folder;
- config/ConfigStore.kt: the settings copy, armsx2-settings.json, which the app writes in the data folder at every save, once
  its setup has settled that folder: its name and folder, what it carries, and that a save writes it;
- the files of reap.scan.apps.armsx2settings, which reads the settings in config.global and what the Renderer tab shows
  of them;
- ui/onboarding/: the data and ROM folder picks, each with its persistable grant;
- ui/memorycards/, ui/saves/ and pcsx2/Pcsx2Config.cpp: the memory card and save state folders. The core would take
  others from [Folders] in the INI, but the app's own screens read the folders under the data folder, so nothing moves
  these places but the data folder;
- pcsx2/GS/: the size of a game's picture at a resolution of 1x, and its shape;
- app/build.gradle.kts and tools/build-release-apk.sh: the build. The source names no current version: the script passes
  one in, which ARMSX2's release workflow takes from the tag, so the version is the release's name.

The release is the one the pack installs: ARMSX2's workflow tags a commit before it builds, and leaves a draft.

The sweep marks a file by the type's name, by MainActivityRuntime.prefs, the one accessor the app shares, or by
RecentGamesAccess.prefs. Every marked file is listed as unread with its reason, those read for one thing too, such as
ControllerMappings.kt for its two lists.

A pin holds what a fact needs (a key's name, a function's, a folder's) and not the variables around it, so that a release
that only tidies its code still scans. A `//` comment, or a `#` line in the script, never counts: what is commented out has
gone. A pin can't tell a call that is made from one that a condition now skips. So the functions that write the settings copy,
which reap reads back on every run, are compared whole, line by line: any change to one is a scanner problem naming it.
"""

from __future__ import annotations

import re
from pathlib import Path

from reap.appdata import Alternative, Build, Carried, Facts, Input, Key, Mover, Place, Scan, Written, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.scan.apps import android, armsx2settings, kotlin
from reap.scan.apps.android import Layout, Spec, Unread
from reap.scan.apps.cpp import find, strip_comment
from reap.scan.apps.native import Frame, Read, Stated, at_defaults, read_native
from reap.scan.gitcache import GitCache
from reap.scan.models import KEYCODES
from reap.scan.release import Release, pack_release
from reap.scan.tree import Tree

SOURCE = "https://github.com/ARMSX2/ARMSX2.git"
PACK_ID = "com.armsx2"
FLAVOR = "github"
ROOT = "platforms/android/"
MAIN = ROOT + "app/src/main/java/"
PKG = MAIN + "com/armsx2/"
MAPPINGS = PKG + "input/ControllerMappings.kt"
RUNTIME = PKG + "runtime/MainActivityRuntime.kt"
CONFIG = armsx2settings.SETTINGS
STORE = armsx2settings.STORE
SETUP = PKG + "ui/onboarding/OnboardingScreen.kt"
SETUP_MODEL = PKG + "ui/onboarding/OnboardingViewModel.kt"
CARDS = PKG + "ui/memorycards/MemoryCardViewModel.kt"
STATES = PKG + "ui/saves/SaveCatalog.kt"
NATIVE = ROOT + "app/src/main/cpp/native-lib.cpp"
NATIVE_APP = MAIN + "kr/co/iefriends/pcsx2/NativeApp.java"
CORE = "pcsx2/Pcsx2Config.cpp"
VIDEO = "pcsx2/GS/GSState.cpp"
MODES = "pcsx2/GS/GS.h"
RENDERER = "pcsx2/GS/Renderers/Common/GSRenderer.cpp"
GRADLE = ROOT + "app/build.gradle.kts"
RELEASE_APK = ROOT + "tools/build-release-apk.sh"
FILES = (MAPPINGS, RUNTIME, SETUP, SETUP_MODEL, CARDS, STATES, NATIVE, NATIVE_APP, CORE, GRADLE, RELEASE_APK, *armsx2settings.FILES)
PREFS = "ARMSX2.xml"
INI = "PCSX2-Android.ini"

# A game's picture in the console's NTSC mode, which the resolution multiplies. The table has a field's lines, and two fields
# make a frame. A PAL game draws up to 512 lines, one in a progressive mode 480 or more, and one that isn't interlaced 224.
_NTSC = r"^static inline constexpr GSVector4i VideoModeOffsets\[6\] = \{\n\tGSVector4i::cxpr\("
_CARRIED = (  # from the table's first row to the picture: the mode it is for, the table overscan off takes, the resolution
    (MODES, r"^enum class GSVideoMode : u8\n\{\n\tUnknown,\n\tNTSC,$"),
    (VIDEO, r"^\tvideomode = static_cast<int>\(videoModeIn\) - 1;$"),
    (VIDEO, r"^\tconst GSVector4i offsets = !GSConfig\.PCRTCOverscan \? VideoModeOffsets\[videomode\] : "),
    (RENDERER, r"^\tconst GSVector2i resolution = PCRTCDisplays\.GetResolution\(\);\n\tfs = GSVector2i\("
     r"static_cast<int>\(static_cast<float>\(resolution\.x\) \* GetUpscaleMultiplier\(\)\),\n"
     r"\t\tstatic_cast<int>\(static_cast<float>\(resolution\.y\) \* GetUpscaleMultiplier\(\)\)\);$"),
)
FRAME = Frame(
    Read(VIDEO, _NTSC + r"(\d+), 224, ", (*_CARRIED, (VIDEO, r"^\tresolution\.x = std::min\(resolution\.x, offsets\.x\);$"))),
    Stated(224 * 2, (
        (VIDEO, _NTSC + r"\d+, 224, "),
        (VIDEO, r"^\tconst bool is_full_height = interlaced \|\| "),
        (VIDEO, r"^\tresolution\.y = std::min\(resolution\.y, is_full_height \? offsets\.y << 1 : offsets\.y\);$"),
        *_CARRIED,
    )),
    Read(RENDERER, r"AspectRatioType::RAuto4_3_3_2\)\n\t\{\n\t\tif \(is_progressive\)\n\t\t\ttargetAr = 3\.0f / 2\.0f;\n"
         r"\t\telse\n\t\t\ttargetAr = ([\d.]+)f / ([\d.]+)f;$"),
)
FRAME_AT = {(armsx2settings.SAVED_AS, name): default for name, default in (
    ("showOverscan", "false"), ("aspectRatio", "1"),  # 1 is Auto
    # A zoom above 100 takes the place of the crops.
    ("stretchY", "100"), ("cropLeft", "0"), ("cropTop", "0"), ("cropRight", "0"), ("cropBottom", "0"), ("displayZoom", "100"),
    ("enableWideScreenPatches", "false"), ("autoProgressiveScan", "false"),  # each for the games that have it
)}

# A label with an escape or a template isn't read: it isn't the text the app shows.
_HOTKEY = re.compile(r'^\w+\("(?P<key>[\w.]+)", "(?P<label>[^"\\$]+)"\),?$')
_ACTION = re.compile(r'^Action\("(?P<id>\w+)", "(?P<label>[^"\\$]+)", [\w.]+, KeyEvent\.KEYCODE_(?P<code>\w+)\),?$')
# What the settings copy holds of the preferences: the one the settings are in, as JSON, and the name it has in the copy.
_COPIED = re.compile(r'\bif \(\w+ == KEY_GLOBAL\) \w+\.put\("(\w+)", forEdit\(')
# The functions of ConfigStore.kt from a save to the settings copy, whole but for comments and blank lines, and the name the
# copy has the settings under, which is read.
UNDER = "<under>"
COPY_WRITTEN = (
    (
        "fun saveGlobal(s: Settings) {",
        "if (!canEdit(KEY_GLOBAL, SettingsScope.Global)) return",  # settings the app can't read are never saved over
        "MainActivityRuntime.prefs.edit { putString(KEY_GLOBAL, s.toGlobalJson().toString()) }",
        "written()",
        "}",
    ),
    (
        "private fun written() {",
        "writes.intValue++",
        "writeBackupMirror()",
        "}",
    ),
    (
        "private fun writeBackupMirror() {",
        "val file = backupFile() ?: return",
        "if (!MainActivityRuntime.prefs.getBoolean(KEY_FOLDER_RECONCILE, false)) return",  # until setup settles the data folder
        "runCatching {",
        "val root = mirrorSnapshot(MainActivityRuntime.prefs.all)",
        "file.parentFile?.mkdirs()",
        "replaceMirror(file) { it.write(root.toString().toByteArray()) }",
        '}.onFailure { println("Settings backup failed: $it") }',
        "}",
    ),
    (
        "internal fun mirrorSnapshot(values: Map<String, *>): JSONObject {",
        "val root = JSONObject()",
        "val games = JSONObject()",
        "for ((key, raw) in values) {",
        f'if (key == KEY_GLOBAL) root.put("{UNDER}", forEdit(raw as String, SettingsScope.Global))',
        'if (key.startsWith("config.game.")) {',
        "val game = forEdit(raw as String, SettingsScope.Game)",
        'if (game != null && game.length() > 0) games.put(key.removePrefix("config.game."), game)',
        "}",
        "}",
        'if (games.length() > 0) root.put("games", games)',
        "return root",
        "}",
    ),
)
# The folder the settings copy goes in is the one the core was given, each a whole line of MainActivityRuntime.kt.
COPY_FOLDER = (
    "fun currentInitDataRoot(): String? = lastInitDataRoot",
    "lastInitDataRoot = lastInitDataRoot ?: resolveDataRoot(applicationContext)",
)
_APP_ID = re.compile(r'gradleProperty\("armsx2\.applicationId"\)\.orElse\("([\w.]+)"\)')
_TARGET = re.compile(r"^\s*targetSdk = (\d+)$")

LAYOUT = Layout(settings=ROOT + "settings.gradle.kts")  # ARMSX2 has no preference screens


def _unread(folder: str, *files: tuple[str, str]) -> tuple[Unread, ...]:
    return tuple(Unread(folder + path, why) for path, why in files)


SPEC = Spec(
    code_files=(),
    constants_from=(),
    secrets=frozenset(),
    built=("main", "github"),
    unbuilt=("androidTest", "play", "test", "testGithub"),
    markers=(
        "sharedpreferences",
        "mainactivityruntime.prefs",
        "mainactivityruntime.companion.prefs",  # an import of the accessor
        "mainactivityruntime.companion.getprefs",  # the same from Java
        "recentgamesaccess.prefs",
    ),
    unread=_unread(
        PKG,
        ("BackupManager.kt", "the backup zip: copies the preferences files whole, and names no key"),
        ("BatteryWatcher.kt", "battery and heat warnings"),
        ("BootIntro.kt", "the custom intro's name"),
        ("BootSplashActivity.kt", "the boot logo switch"),
        ("ControllerSkinStore.kt", "the active controller skin, global and per game"),
        ("CoverRegionIndex.kt", "the cover art's region"),
        ("CustomDriver.kt", "Turnip driver options"),
        ("DiscordPresence.kt", "Discord switches, and its sign-in tokens, which reap must never print"),
        ("DriverUpdateOffer.kt", "the last driver offer answered"),
        ("GameInfo.kt", "the library's layout, cover source, categories, English titles, custom names and hidden games"),
        ("LibraryMusic.kt", "the library's music"),
        ("MemoryCardBackup.kt", "the memory card backup switch"),
        ("MenuSfx.kt", "menu sounds"),
        ("OverlayRepo.kt", "moves two keys older versions used into config.global, and removes them"),
        ("PauseMusic.kt", "the pause menu's music"),
        ("PlayTime.kt", "play times and achievement counts per game"),
        ("RaLibrary.kt", "the RetroAchievements library's cache, user name and web key, which reap must never print"),
        ("RetroAchievementsHostOverrideReceiver.java", "a RetroAchievements host override, in a preferences file of its own"),
        ("SecondScreen.kt", "the second screen's panel"),
        ("SecondScreenTiles.kt", "the second screen's tiles"),
        ("Thermals.kt", "the temperature readout"),
        ("arcade/Arcade.kt", "removes arcadeBios, a key older versions used"),
        ("arcade/ArcadeControls.kt", "arcade binds: one key for every arcade game, and one per game"),
        ("arcade/ArcadeLibrary.kt", "when the arcade files were last read"),
        ("bugreport/BugReport.kt", "opens armsx2_bugreport, the bug reports' own preferences file"),
        ("bugreport/CrashMarker.kt", "the crash marker, in armsx2_bugreport"),
        ("bugreport/ReportCollector.kt", "reads two performance switches into a bug report"),
        ("bugreport/ReportHistory.kt", "the bug reports sent, in armsx2_bugreport"),
        ("config/AutoTuneStore.kt", "what auto-tune changed for each game"),
        ("config/ConfigStore.kt", "read for how config.global is saved, and copied to armsx2-settings.json; also holds config.game.<serial>, a game's own settings, and what is left of older versions' keys"),
        ("config/Settings.kt", "read for the settings; also reads whether each game has a memory card of its own"),
        ("data/library/GameLibraryRepository.kt", "the game library's cache and recent games"),
        ("data/library/RecentGamesAccess.kt", "which apps may read the recent games"),
        ("data/library/RecentGamesAccessActivity.kt", "asks whether an app may read the recent games"),
        ("data/library/RecentGamesContentProvider.kt", "shares the recent games with other apps"),
        ("i18n/I18n.kt", "read for the labels in English; also holds the app's language"),
        ("input/AxisMapping.kt", "an axis map per controller, keyed by its descriptor"),
        ("input/ControllerMappings.kt", "read for its two lists; also holds stick, trigger, gyro, rumble and turbo keys, mapping profiles, and player 2's and per-game binds"),
        ("input/Lightgun.kt", "the light gun"),
        ("input/PadRouter.kt", "which controller plays which player"),
        ("input/UsbDevices.kt", "the emulated USB devices"),
        ("input/UsbRumble.kt", "taking a USB pad over for rumble"),
        ("memcard/MemcardCovers.kt", "memory card icons as covers"),
        ("memcard/OnlineIcons.kt", "the online icons' cache tags"),
        ("remoteplay/RemotePlayTouchPad.kt", "remote play's options, in the remoteplay preferences file"),
        ("runtime/AutoClockLevel.kt", "the clock level found for each game, for the Auto of AynClocks.kt"),
        ("runtime/AynClocks.kt", "underclocking on AYN and Retroid handhelds"),
        ("runtime/MainActivityRuntime.kt", "read for the file's name and the folder keys; also holds the setup state, which ROM folders are scanned without their subfolders, per-game memory cards, and switches for autosave, fast-forward speed, performance, Back, exit and messages"),
        ("runtime/TvMode.kt", "TV mode"),
        ("ui/InGameOverlay.kt", "the on-screen display's mode"),
        ("ui/QuickMenuSide.kt", "the quick menu's side"),
        ("ui/ScreenPinning.kt", "blocking the Home button"),
        ("ui/UiScale.kt", "the interface's scale"),
        ("ui/achievements/AchievementsViewModel.kt", "the achievement sound"),
        ("ui/bios/BiosManagerViewModel.kt", "writes bios, a key the scanner lists"),
        ("ui/emulation/EmulationMenuScreen.kt", "reads the switch that saves the game on exit"),
        ("ui/emulation/SessionOrder.kt", "the in-game menu's order"),
        ("ui/home/HomeViewModel.kt", "the library's layout"),
        ("ui/home/LibraryBackground.kt", "the library's background and which screensaver it shows"),
        ("ui/home/LibraryKeyboard.kt", "which keyboard the library uses"),
        ("ui/home/LibraryScreensaver.kt", "the library's screensaver"),
        ("ui/home/MemcardIconViewer.kt", "the icon viewer's bookmark"),
        ("ui/onboarding/OnboardingViewModel.kt", "writes systemDir and bios, keys the scanner lists, and removes biosDir, a key older versions used"),
        ("ui/ps2/Ps2Clock.kt", "PS2 mode's clock"),
        ("ui/ps2/Ps2Covers.kt", "PS2 mode's browser: its colour, icons or covers, and whether leaving asks first"),
        ("ui/ps2/Ps2Dvd.kt", "PS2 mode's DVD player"),
        ("ui/ps2/Ps2History.kt", "PS2 mode's play history"),
        ("ui/ps2/Ps2InGame.kt", "PS2 mode's in-game menu"),
        ("ui/ps2/Ps2Media.kt", "PS2 mode's media folders"),
        ("ui/ps2/Ps2Mode.kt", "PS2 mode's switch and aspect"),
        ("ui/ps2/Ps2Music.kt", "PS2 mode's music"),
        ("ui/ps2/Ps2Ui.kt", "PS2 mode's settings list"),
        ("ui/saves/SaveManagerViewModel.kt", "a title for each game's saves"),
        ("ui/saves/SaveStatePicker.kt", "the autosave switches"),
        ("ui/settings/AppTab.kt", "the switch that shares recent games"),
        ("ui/settings/HotkeysTab.kt", "two switches beside the hotkeys: Back opens the menu, and Close Game returns to the launcher"),
        ("ui/settings/OverlayTab.kt", "hotkey messages and the start-up notice"),
        ("ui/settings/PerformanceTab.kt", "two performance switches"),
        ("ui/textures/TextureManagerViewModel.kt", "the texture packs' size cache"),
        ("ui/theme/Theme.kt", "the theme, the boot logo, the toolbar, the library's search, recents and opacity, and the launcher's orientation"),
        ("ui/touch/TouchControls.kt", "the on-screen controls, and macros, each of which a controller button can also start (touch.macro.phys.<id>)"),
    )
    + _unread(MAIN, ("org/libsdl/app/HIDDeviceManager.java", "SDL's own file, hidapi: an id per USB or Bluetooth device"))
    + _unread(ROOT + "app/src/github/java/com/armsx2/", ("update/UpdaterEntry.kt", "the in-app updater"))
    + _unread(
        ROOT + "app/src/main/cpp/3rdparty/sdl3/android-project/app/src/main/java/",
        ("org/libsdl/app/HIDDeviceManager.java", "SDL's sample Android project, kept with its source and not built into the app"),
    ),
    beyond=(
        "ARMSX2.xml's other keys, among them config.game.<serial>, a game's own settings, and Discord and RetroAchievements sign-in data",
        "two settings in config.global that hold more than one value, dev9EthHosts and shaderChainParams, and a custom resolution, any whole percentage from 25 to 800",
        "a new key in a file the sweep lists, and a file that reaches the preferences with none of the sweep's marks on one line: by another helper, or by the accessor written some other way",
        "setup's SD card choice, which moves the data folder to the card's own Android/data/com.armsx2/files with no picker and no grant, in systemDir alone",
        "a data folder moved back to Internal, or a ROM folder taken out of the library: the app keeps its grant on it",
        f"{INI}'s keys: the app writes its settings over most of them at every game start, and reads them once, in an install that has no settings",
        "gamesettings/<serial>_<CRC>.ini, a game's settings, written from the preferences",
        "each game's own settings in armsx2-settings.json, under games",
        "achievements.ini, which holds the RetroAchievements token",
        "inputprofiles/<name>.pad.json, saved controller maps",
        "[Folders] in the INI, which moves the core's memory cards and save states but not where the app's own screens look",
        "the BIOS images: any file name, recognised by their contents",
    ),
)
BEYOND = SPEC.beyond


def newest(cache: GitCache, http: Http | None = None, pack_dir: Path | None = None) -> Release:
    """The release the pack installs for com.armsx2, at its tag's commit. The pack is cached where `reap pack` keeps it."""
    return pack_release(cache, SOURCE, PACK_ID, http or Http(), pack_dir or cache.root.parent / "cache" / "packs")


def scan(tree: Tree) -> Scan:
    tree.fetch(FILES)
    lines = {path: _lines(tree.read(path), path) for path in FILES}
    where: dict[str, str] = {}
    build, where["build"] = _build(lines)
    version, where["version"] = _version(tree.release, lines)
    places = _places(lines, where)
    keys = _hotkeys(lines[MAPPINGS], where) + _binds(lines[MAPPINGS], where) + _folder_keys(lines[RUNTIME], where)
    keys += armsx2settings.keys(tree.read, PREFS, where)
    where["input"] = f"{MAPPINGS}:{find(lines[MAPPINGS], 'put(physical, action.targetKeyCode)', MAPPINGS, 'the bind lookup')}"
    _pins(lines)
    at_defaults(keys, FRAME_AT, where)
    native, where["native"] = read_native(tree, FRAME)
    android.sweep(tree, SPEC, set(), set(), layout=LAYOUT)
    return Scan(Facts(build, version, places, Input("by_keycode", None), tuple(keys), native=native), where)


def _lines(text: str, path: str) -> list[str]:
    """The file's lines, without its comments, so nothing commented out is read."""
    lines = text.splitlines()
    if path.endswith(".sh"):
        return ["" if line.lstrip().startswith("#") else line for line in lines]
    return [strip_comment(line).rstrip() if "//" in line else line.rstrip() for line in lines]


# --- keys --------------------------------------------------------------------------------------------


def _entries(lines: list[str], opening: str, closing: str, pattern: re.Pattern[str], what: str) -> list[tuple[int, re.Match[str]]]:
    """Each entry of a list in ControllerMappings.kt, with its 1-based line: every line from `opening` to `closing` but
    the blank ones and a comment's must match `pattern`, so a new shape of entry is a scanner problem, and so is a call on the list that
    follows it, which could add entries."""
    start = find(lines, opening, MAPPINGS, what)
    found = []
    for number, line in enumerate(lines[start:], start + 1):
        text = line.strip()
        if line == closing:
            if not found:
                raise ScanError(f"{MAPPINGS}:{start}: {what} is empty")
            if next((after.strip() for after in lines[number:] if after.strip()), "").startswith("."):
                raise ScanError(f"{MAPPINGS}:{number}: {what} goes on after its last entry, which this scanner doesn't read")
            return found
        if not text or text.startswith(("/*", "*")):
            continue
        match = pattern.match(text)
        if match is None:
            raise ScanError(f"{MAPPINGS}:{number}: not an entry of {what} this scanner reads: {text}")
        found.append((number, match))
    raise ScanError(f"{MAPPINGS}:{start}: {what} never ends")


def _key(where: dict[str, str], line: str, name: str, kind: str, default: str | None = None, label: str | None = None) -> Key:
    item = key_item(PREFS, (name,))
    if item in where:
        raise ScanError(f"{line}: {name} is listed twice, first at {where[item]}")
    where[item] = line
    return Key(PREFS, (name,), kind, default=default, label=label)


def _hotkeys(lines: list[str], where: dict[str, str]) -> list[Key]:
    """Two keys for each hotkey, both unbound (0) by default: its button, and the button held with it."""
    what = "the hotkey list"
    for token in (
        'private const val MOD_SUFFIX = ".mod"',
        "MainActivityRuntime.prefs.getInt(h.prefKey, KeyEvent.KEYCODE_UNKNOWN)",
        "MainActivityRuntime.prefs.getInt(h.prefKey + MOD_SUFFIX, KeyEvent.KEYCODE_UNKNOWN)",
        "val hotkeys = SysHotkey.",  # the hotkeys a game answers to are this list and no other
    ):
        find(lines, token, MAPPINGS, what)
    return [
        _key(where, f"{MAPPINGS}:{number}", match["key"] + suffix, "button", "0", match["label"])
        for number, match in _entries(lines, "enum class SysHotkey(val prefKey: String, val label: String) {", "    }", _HOTKEY, what)
        for suffix in ("", ".mod")
    ]


def _binds(lines: list[str], where: dict[str, str]) -> list[Key]:
    """Player 1's binds, each the Android keycode of the button that sends it; 0 is unbound."""
    what = "the bind list"
    for token in ('private const val KEY_PREFIX = "pad.map."', "resolveInt(playerPrefix(player) + KEY_PREFIX + action.id, action.defaultPhysicalKeyCode)"):
        find(lines, token, MAPPINGS, what)
    _within(lines, "private fun buildRuntimeBindings(serial: String?): RuntimeBindings {", ("actions.forEach {",), MAPPINGS, what)
    keys = []
    for number, match in _entries(lines, "val actions = listOf(", "    )", _ACTION, what):
        code = match["code"]
        if code != "UNKNOWN" and code not in KEYCODES:
            raise ScanError(f"{MAPPINGS}:{number}: {match['id']}'s default is KEYCODE_{code}, whose number this scanner doesn't know")
        default = "0" if code == "UNKNOWN" else str(KEYCODES[code])
        keys.append(_key(where, f"{MAPPINGS}:{number}", "pad.map." + match["id"], "button", default, match["label"]))
    return keys


def _folder_keys(runtime: list[str], where: dict[str, str]) -> list[Key]:
    """The picked data folder and BIOS file, as paths, and the picked ROM folders, a JSON list of picker URIs."""
    keys = []
    for name, kind, what in (("systemDir", "path", "the data folder's key"), ("bios", "path", "the BIOS file's key"), ("romsDirs", "string", "the ROM folders' key")):
        token = f'prefs.getString("{name}", null)'
        keys.append(_key(where, f"{RUNTIME}:{find(runtime, token, RUNTIME, what)}", name, kind))
    return keys


# --- places ------------------------------------------------------------------------------------------


def _within(lines: list[str], opening: str, tokens: tuple[str, ...], path: str, context: str) -> int:
    """The 1-based line of `opening`, a declaration that holds every token between that line and the one closing it at
    its own indent."""
    start = find(lines, opening, path, context)
    body = _body(lines, start, path, context)
    for token in tokens:
        find(body, token, path, context)
    return start


def _body(lines: list[str], start: int, path: str, context: str) -> list[str]:
    """The lines of the declaration at the 1-based line `start`, up to the one closing it at its own indent."""
    first = lines[start - 1]
    indent = first[: len(first) - len(first.lstrip())]
    end = next((index for index in range(start, len(lines)) if lines[index].rstrip() == indent + "}"), None)
    if end is None:
        raise ScanError(f"{path}:{start}: {context} never ends")
    return lines[start - 1 : end]


def _places(lines: dict[str, list[str]], where: dict[str, str]) -> dict[str, Place]:
    runtime = lines[RUNTIME]
    picker, grant = "ActivityResultContracts.OpenDocumentTree()", "contentResolver.takePersistableUriPermission("
    places: dict[str, Place] = {}

    def place(name: str, path: str, line: int, value: Place) -> None:
        places[name] = value
        where[place_item(name)] = f"{path}:{line}"

    place(PREFS, RUNTIME, find(runtime, 'getSharedPreferences("ARMSX2", MODE_PRIVATE)', RUNTIME, "the preferences file"),
          Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{PREFS}"),)))
    place("bios", RUNTIME, find(runtime, 'File(context.getExternalFilesDir(null) ?: context.dataDir, "bios")', RUNTIME, "the BIOS folder"),
          Place("folder", purpose="bios", at=(Alternative("app_external", "bios"),)))
    # A BIOS kept elsewhere is moved there at every start, and the core is given it.
    find(runtime, "File(internalBiosDir(applicationContext).apply { mkdirs() }", RUNTIME, "the BIOS folder")
    find(lines[NATIVE_APP], 'biosFolder = externalFilesDir.getAbsolutePath() + java.io.File.separator + "bios";', NATIVE_APP, "the BIOS folder")
    # The default data folder, unless setup's "Custom folder" picked one: the picker, its grant, and systemDir.
    default = find(runtime, "context.getExternalFilesDir(null)?.absolutePath ?: context.dataDir.absolutePath", RUNTIME, "the default data folder")
    find(runtime, "systemDirPosix() ?: return internalDataRoot(context)", RUNTIME, "the data folder")
    find(lines[NATIVE], "EmuFolders::DataRoot = _szPath;", NATIVE, "the data folder the core is given")
    _within(lines[SETUP], "val customFolderPicker =", (picker, grant, "viewModel::selectCustomStorage"), SETUP, "the data folder's picker")
    find(lines[SETUP_MODEL], 'putString("systemDir",', SETUP_MODEL, "the data folder's pick")
    place("data", RUNTIME, default, Place("folder", purpose="data", at=(Alternative("app_external"),), moved_by=(Mover("picker", kept="grant"),), marker=INI))
    copy, line, value = _settings_copy(lines[STORE], lines[RUNTIME])
    place(copy, STORE, line, value)
    _within(lines[SETUP], "val folderPicker =", (picker, "viewModel::addGameFolder"), SETUP, "the ROM folders' picker")
    picked = _within(lines[SETUP_MODEL], "fun addGameFolder(uri: Uri) {", (grant, "MainActivityRuntime.setRomsDirs("), SETUP_MODEL, "a ROM folder's pick")
    place("roms", SETUP_MODEL, picked, Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),)))
    # The core writes to its default folders, and the app's own screens look there (the save screen in a few more).
    find(lines[CORE], 'LoadPathFromSettings(si, DataRoot, "MemoryCards", "memcards")', CORE, "the memory card folder")
    cards = find(lines[CARDS], 'File(MainActivityRuntime.assetCopyRoot(getApplication()), "memcards")', CARDS, "the memory card folder")
    place("saves", CARDS, cards, Place("folder", purpose="saves", at=(Alternative("data", "memcards"),)))
    find(lines[CORE], 'LoadPathFromSettings(si, DataRoot, "Savestates", "sstates")', CORE, "the save state folder")
    states = find(lines[STATES], 'listOf("sstates", "savestates").map { File(base, it) }', STATES, "the save state folder")
    place("states", STATES, states, Place("folder", purpose="states", at=(Alternative("data", "sstates"),)))
    return places


def _settings_copy(lines: list[str], runtime: list[str]) -> tuple[str, int, Place]:
    """The copy of the settings the app writes in the data folder: its name, the line of the function that says where it
    is, and its place. Each function from a save to the file has to be as COPY_WRITTEN has it."""
    text = kotlin.code("\n".join(lines), STORE)  # a /* */ comment goes too
    lines, constants = text.splitlines(), android.constant_values(text)
    name, saved_as = constants.get("BACKUP_FILENAME"), constants.get("KEY_GLOBAL")
    if name is None:
        raise ScanError(f"{STORE}: the settings copy's name isn't a constant this scanner reads: BACKUP_FILENAME")
    folder = _within(lines, "private fun backupFile(): File? {",
                     ("val root = MainActivityRuntime.currentInitDataRoot()", "return File(root, BACKUP_FILENAME)"), STORE, "the settings copy's folder")
    for line in COPY_FOLDER:
        if line not in (each.strip() for each in runtime):
            raise ScanError(f"{RUNTIME}: the settings copy's folder no longer has the line {line!r}")
    what = "the keys the settings copy carries"
    if saved_as != armsx2settings.SAVED_AS:
        raise ScanError(f"{STORE}: the settings copy carries {saved_as}, not {armsx2settings.SAVED_AS}, which the scanner reads the settings from")
    start = find(lines, "fun mirrorSnapshot(", STORE, what)
    under = _COPIED.search("\n".join(_body(lines, start, STORE, what)))
    if under is None:
        raise ScanError(f"{STORE}:{start}: {what} are put in it in a way this scanner doesn't read")
    for body in COPY_WRITTEN:
        _whole(lines, tuple(line.replace(UNDER, under[1]) for line in body))
    return name, folder, Place("file", format="json", keys_from="carried", at=(Alternative("data", name),),
                               carries=(Carried(PREFS, (under[1],), (saved_as,)),), written=Written("always"))


def _whole(lines: list[str], expected: tuple[str, ...]) -> None:
    """One function of ConfigStore.kt is `expected`, line by line, blank ones aside. Both end with the bracket that closes the
    function, so neither can stop short of the other with every line before that alike."""
    name = expected[0].partition("(")[0].split()[-1]
    what = f"{name}, which writes the settings copy,"
    start = find(lines, expected[0], STORE, what)
    end = start + len(_body(lines, start, STORE, what))  # the line that closes it, which _body leaves out
    body = ((number, line.strip()) for number, line in enumerate(lines[start - 1 : end], start) if line.strip())
    for (number, line), known in zip(body, expected):
        if line != known:
            raise ScanError(f"{STORE}:{number}: {what} isn't as this scanner knows it: {line!r}, not {known!r}")


def _pins(lines: dict[str, list[str]]) -> None:
    """What makes PCSX2-Android.ini an output, not a place: a game start pushes the settings into it. Each step is looked
    for in the function that takes it, from the start of a game to the INI, so a step that moves or goes is noticed. The
    settings pushed aren't counted: one stands for them."""
    context = "the push of the settings into the INI at a game start"
    _within(lines[RUNTIME], "fun start() {", ("applyRendererPrefs()",), RUNTIME, context)
    _within(lines[RUNTIME], "private fun applyRendererPrefs() {", (".applyTo()",), RUNTIME, context)
    find(lines[CONFIG], "fun applyTo() = withOwnCard().pushFields()", CONFIG, context)
    _within(lines[CONFIG], "private fun pushFields() {", ('put("EmuCore/Speedhacks", "EECycleRate",',), CONFIG, context)
    _within(lines[CONFIG], "private fun put(section: String, key: String, type: String, value: String) {",
            ("NativeApp.setSetting(section, key, type, value)",), CONFIG, context)
    _within(lines[NATIVE], "Java_kr_co_iefriends_pcsx2_NativeApp_setSetting(",
            ("Host::SetBaseStringSettingValue(section.c_str(), key.c_str(), value.c_str());",), NATIVE, context)
    find(lines[NATIVE], f'Path::Combine(EmuFolders::DataRoot, "{INI}");', NATIVE, context)


# --- build and version -------------------------------------------------------------------------------


def _build(lines: dict[str, list[str]]) -> tuple[Build, str]:
    gradle = lines[GRADLE]
    find(lines[RELEASE_APK], ":app:assembleGithubRelease", RELEASE_APK, "the release build")
    find(gradle, f'create("{FLAVOR}") {{', GRADLE, "the release's flavor")
    app_id = next((match[1] for line in gradle if (match := _APP_ID.search(line))), None)
    target = next(((number, int(match[1])) for number, line in enumerate(gradle, 1) if (match := _TARGET.match(line))), None)
    if app_id is None or target is None:
        raise ScanError(f"{GRADLE}: no {'application id' if app_id is None else 'targetSdk'} this scanner reads")
    find(gradle, "applicationId = armsx2ApplicationId.get()", GRADLE, "the application id")
    # One place sets each, so no flavor, build type or script changes it.
    for path, token, count in (
        (GRADLE, "applicationId = ", 1), (GRADLE, "applicationIdSuffix", 0), (GRADLE, "targetSdk", 1),
        (GRADLE, "versionName = ", 1), (GRADLE, "versionNameSuffix", 0), (RELEASE_APK, "armsx2.applicationId", 0),
    ):
        if sum(token in line for line in lines[path]) != count:
            raise ScanError(f"{path}: {token.removesuffix(' = ')} is set somewhere this scanner doesn't read")
    return Build(app_id, FLAVOR, target[1]), f"{GRADLE}:{target[0]}"


def _version(release: str | None, lines: dict[str, list[str]]) -> tuple[str, str]:
    """The release's name, which the release script takes as VN and gives the build as its version name."""
    if release is None:
        raise ScanError("ARMSX2's source names no version, and the scan wasn't told its release")
    context = "the version name the release script passes in"
    find(lines[GRADLE], 'versionName = providers.gradleProperty("armsx2.versionName")', GRADLE, context)
    token = '-Parmsx2.versionName="$VN"'
    return release, f"{RELEASE_APK}:{find(lines[RELEASE_APK], token, RELEASE_APK, context)}"
