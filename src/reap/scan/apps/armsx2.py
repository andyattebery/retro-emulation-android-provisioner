"""ARMSX2's scanner: its hotkeys, controller binds and places, read from ARMSX2/ARMSX2's Kotlin, C++ and build files.

ARMSX2 (a PCSX2 fork) keeps its settings as one JSON string, `config.global`, in the private preferences file ARMSX2.xml,
and pushes them into PCSX2-Android.ini at every game start (Settings.applyTo). So the INI is not a place: a value written
there is undone, for every key the app pushes, which is every setting it shows. The scanner pins that push, call by call,
because an ARMSX2 that stops doing it could take its settings by file.

Files read:

- input/ControllerMappings.kt: the 48 hotkeys (enum SysHotkey: a preferences key and a label, plus the ".mod" key for
  the button held with it) and the 25 controller binds (the actions list: an id under "pad.map.", a label and a default
  keycode). Every line of the two lists must be read, or the scan is a scanner problem;
- runtime/MainActivityRuntime.kt: the preferences file's name, the three folder keys, the default data folder, the fixed
  BIOS folder, and the push at a game start; config/Settings.kt and native-lib.cpp: where the push goes; NativeApp.java:
  that the core is given the fixed BIOS folder;
- ui/onboarding/: the data and ROM folder picks, each with its persistable grant;
- ui/memorycards/, ui/saves/ and pcsx2/Pcsx2Config.cpp: the memory card and save state folders. The core would take
  others from [Folders] in the INI, but the app's own screens read the folders under the data folder, so nothing moves
  these places but the data folder;
- app/build.gradle.kts, the two release scripts under tools/ and .github/workflows/release.yml: the build. The source
  names no current version: the workflow passes the release's tag through both scripts as the version name, so the version is the
  release's name.

The release is the one the pack installs: ARMSX2's workflow tags a commit before it builds, and leaves a draft.

The sweep marks a file by the type's name, by MainActivityRuntime.prefs, the one accessor the app shares, or by
RecentGamesAccess.prefs. Every marked file is listed as unread with its reason, ControllerMappings.kt too, since only
its two lists are read.

A comment never counts (`//` in Kotlin, Java and C++, a `#` line in the scripts and the workflow): a token or an entry
that is commented out has gone.
"""

from __future__ import annotations

import re
from pathlib import Path

from reap.appdata import Alternative, Build, Facts, Input, Key, Mover, Place, Scan, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.scan.apps import android
from reap.scan.apps.android import Layout, Spec, Unread
from reap.scan.apps.cpp import find, strip_comment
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
CONFIG = PKG + "config/Settings.kt"
SETUP = PKG + "ui/onboarding/OnboardingScreen.kt"
SETUP_MODEL = PKG + "ui/onboarding/OnboardingViewModel.kt"
CARDS = PKG + "ui/memorycards/MemoryCardViewModel.kt"
STATES = PKG + "ui/saves/SaveCatalog.kt"
NATIVE = ROOT + "app/src/main/cpp/native-lib.cpp"
NATIVE_APP = MAIN + "kr/co/iefriends/pcsx2/NativeApp.java"
CORE = "pcsx2/Pcsx2Config.cpp"
GRADLE = ROOT + "app/build.gradle.kts"
RELEASE_APK = ROOT + "tools/build-release-apk.sh"
RELEASE_TARGETS = ROOT + "tools/build-release-targets.sh"
WORKFLOW = ".github/workflows/release.yml"
FILES = (MAPPINGS, RUNTIME, CONFIG, SETUP, SETUP_MODEL, CARDS, STATES, NATIVE, NATIVE_APP, CORE, GRADLE, RELEASE_APK, RELEASE_TARGETS, WORKFLOW)
PREFS = "ARMSX2.xml"
INI = "PCSX2-Android.ini"

# A label with an escape or a template isn't read: it isn't the text the app shows.
_HOTKEY = re.compile(r'^\w+\("(?P<key>[\w.]+)", "(?P<label>[^"\\$]+)"\),?$')
_ACTION = re.compile(r'^Action\("(?P<id>\w+)", "(?P<label>[^"\\$]+)", [\w.]+, KeyEvent\.KEYCODE_(?P<code>\w+)\),?$')
_APP_ID = re.compile(r'gradleProperty\("armsx2\.applicationId"\)\.orElse\("([\w.]+)"\)')
_TARGET = re.compile(r"^\s*targetSdk = (\d+)$")

# The sweep reads only `settings`: ARMSX2 has no preference screens.
LAYOUT = Layout(java=MAIN, main_screen="", screen_dirs=(), arrays="", strings="", values=(), settings=ROOT + "settings.gradle.kts")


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
        ("config/ConfigStore.kt", "config.global, the settings in one JSON string; config.game.<serial>, a game's own; and what is left of older versions' keys"),
        ("data/library/GameLibraryRepository.kt", "the game library's cache and recent games"),
        ("data/library/RecentGamesAccess.kt", "which apps may read the recent games"),
        ("data/library/RecentGamesAccessActivity.kt", "asks whether an app may read the recent games"),
        ("data/library/RecentGamesContentProvider.kt", "shares the recent games with other apps"),
        ("i18n/I18n.kt", "the app's language"),
        ("input/AxisMapping.kt", "an axis map per controller, keyed by its descriptor"),
        ("input/ControllerMappings.kt", "read for its two lists; also holds stick, trigger, gyro, rumble and turbo keys, mapping profiles, and player 2's and per-game binds"),
        ("input/Lightgun.kt", "the light gun"),
        ("input/PadRouter.kt", "which controller plays which player"),
        ("input/UsbDevices.kt", "the emulated USB devices"),
        ("input/UsbRumble.kt", "taking a USB pad over for rumble"),
        ("memcard/MemcardCovers.kt", "memory card icons as covers"),
        ("memcard/OnlineIcons.kt", "the online icons' cache tags"),
        ("remoteplay/RemotePlayTouchPad.kt", "remote play's options, in the remoteplay preferences file"),
        ("runtime/AynClocks.kt", "underclocking on AYN and Retroid handhelds"),
        ("runtime/MainActivityRuntime.kt", "read for the file's name and the folder keys; also holds the setup state, which ROM folders are scanned without their subfolders, per-game memory cards, and switches for autosave, fast-forward speed, performance, Back, exit and messages"),
        ("runtime/TvMode.kt", "TV mode"),
        ("ui/InGameOverlay.kt", "the on-screen display's mode"),
        ("ui/QuickMenuSide.kt", "the quick menu's side"),
        ("ui/ScreenPinning.kt", "blocking the Home button"),
        ("ui/UiScale.kt", "the interface's scale"),
        ("ui/achievements/AchievementsViewModel.kt", "the achievement sound"),
        ("ui/bios/BiosManagerViewModel.kt", "writes bios, a key the scanner lists"),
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
        "ARMSX2.xml's other keys, among them config.global, the app's settings in one JSON string, and Discord and RetroAchievements sign-in data",
        "a new key in a file the sweep lists, and a file that reaches the preferences with none of the sweep's marks on one line: by another helper, or by the accessor written some other way",
        "setup's SD card choice, which moves the data folder to the card's own Android/data/com.armsx2/files with no picker and no grant, in systemDir alone",
        "a data folder moved back to Internal: the app keeps its grant on the folder picked before, and leaves its files there",
        f"{INI}'s keys: the app writes its settings over most of them at every game start, and reads them once, in an install that has no settings",
        "gamesettings/<serial>_<CRC>.ini, a game's settings, written from the preferences",
        "armsx2-settings.json, a copy of the settings, read only by an install that has none",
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
    where["input"] = f"{MAPPINGS}:{find(lines[MAPPINGS], 'put(physical, action.targetKeyCode)', MAPPINGS, 'the bind lookup')}"
    _pins(lines)
    android.sweep(tree, SPEC, set(), set(), layout=LAYOUT)
    return Scan(Facts(build, version, places, Input("by_keycode", None), tuple(keys)), where)


def _lines(text: str, path: str) -> list[str]:
    """The file's lines, without its comments, so nothing commented out is read."""
    lines = text.splitlines()
    if path.endswith((".sh", ".yml")):
        return ["" if line.lstrip().startswith("#") else line for line in lines]
    return [strip_comment(line).rstrip() if "//" in line else line.rstrip() for line in lines]


# --- keys --------------------------------------------------------------------------------------------


def _entries(lines: list[str], opening: str, closing: str, pattern: re.Pattern[str], what: str) -> list[tuple[int, re.Match[str]]]:
    """Each entry of a list in ControllerMappings.kt, with its 1-based line: every line from `opening` to `closing` but
    the blank ones must match `pattern`, so a new shape of entry is a scanner problem, and so is a call on the list that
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
        if not text:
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
        "val hotkeys = SysHotkey.values().map { action ->",  # the hotkeys a game answers to are this list and no other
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
    _within(lines, "private fun buildRuntimeBindings(serial: String?): RuntimeBindings {", ("actions.forEach { action ->",), MAPPINGS, what, whole=True)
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
    return [
        _key(where, f"{RUNTIME}:{find(runtime, f'prefs.getString({chr(34)}{name}{chr(34)}, null)', RUNTIME, what)}", name, kind)
        for name, kind, what in (("systemDir", "path", "the data folder's key"), ("bios", "path", "the BIOS file's key"), ("romsDirs", "string", "the ROM folders' key"))
    ]


# --- places ------------------------------------------------------------------------------------------


def _within(lines: list[str], opening: str, tokens: tuple[str, ...], path: str, context: str, whole: bool = False) -> int:
    """The 1-based line of `opening`, a declaration whose body (to the line closing it at its own indent) holds every
    token; `whole`: as a line of its own, so a call made only under a condition is not the call."""
    start = find(lines, opening, path, context)
    first = lines[start - 1]
    indent = first[: len(first) - len(first.lstrip())]
    end = next((index for index in range(start, len(lines)) if lines[index].rstrip() == indent + "}"), None)
    if end is None:
        raise ScanError(f"{path}:{start}: {context} never ends")
    body = [line.strip() for line in lines[start:end]]
    for token in tokens:
        if whole and token not in body:
            raise ScanError(f"{path}: {context} no longer has the line {token!r}")
        find(body, token, path, context)
    return start


def _places(lines: dict[str, list[str]], where: dict[str, str]) -> dict[str, Place]:
    runtime = lines[RUNTIME]
    grant = "contentResolver.takePersistableUriPermission("
    places: dict[str, Place] = {}

    def place(name: str, path: str, line: int, value: Place) -> None:
        places[name] = value
        where[place_item(name)] = f"{path}:{line}"

    place(PREFS, RUNTIME, find(runtime, 'getSharedPreferences("ARMSX2", MODE_PRIVATE)', RUNTIME, "the preferences file"),
          Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{PREFS}"),)))
    place("bios", RUNTIME, find(runtime, 'File(context.getExternalFilesDir(null) ?: context.dataDir, "bios")', RUNTIME, "the BIOS folder"),
          Place("folder", purpose="bios", at=(Alternative("app_external", "bios"),)))
    # A BIOS kept elsewhere is moved there at every start, and the core is given it.
    find(runtime, "val target = File(internalBiosDir(applicationContext).apply { mkdirs() }, src.name)", RUNTIME, "the BIOS folder")
    find(lines[NATIVE_APP], 'biosFolder = externalFilesDir.getAbsolutePath() + java.io.File.separator + "bios";', NATIVE_APP, "the BIOS folder")
    # The default data folder, unless setup's "Custom folder" picked one: the picker, its grant, and systemDir.
    default = find(runtime, "context.getExternalFilesDir(null)?.absolutePath ?: context.dataDir.absolutePath", RUNTIME, "the default data folder")
    find(runtime, "val chosen = systemDirPosix() ?: return internalDataRoot(context)", RUNTIME, "the data folder")
    if "EmuFolders::DataRoot = _szPath;" not in [line.strip() for line in lines[NATIVE]]:
        raise ScanError(f"{NATIVE}: the core's data folder is no longer the one the app gives it")
    _within(lines[SETUP], "val customFolderPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree())",
            (grant, "?.let(viewModel::selectCustomStorage)"), SETUP, "the data folder's picker")
    find(lines[SETUP_MODEL], 'putString("systemDir", selected)', SETUP_MODEL, "the data folder's pick")
    place("data", RUNTIME, default, Place("folder", purpose="data", at=(Alternative("app_external"),), moved_by=(Mover("picker", kept="grant"),), marker=INI))
    _within(lines[SETUP], "val folderPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree())",
            ("uri?.let(viewModel::addGameFolder)",), SETUP, "the ROM folders' picker")
    picked = _within(lines[SETUP_MODEL], "fun addGameFolder(uri: Uri) {", (grant, "MainActivityRuntime.setRomsDirs(updated)"), SETUP_MODEL, "a ROM folder's pick")
    place("roms", SETUP_MODEL, picked, Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),)))
    # The core writes to its default folders, and the app's own screens look there (the save screen in a few more).
    find(lines[CORE], 'LoadPathFromSettings(si, DataRoot, "MemoryCards", "memcards")', CORE, "the memory card folder")
    cards = find(lines[CARDS], 'File(MainActivityRuntime.assetCopyRoot(getApplication()), "memcards")', CARDS, "the memory card folder")
    place("saves", CARDS, cards, Place("folder", purpose="saves", at=(Alternative("data", "memcards"),)))
    find(lines[CORE], 'LoadPathFromSettings(si, DataRoot, "Savestates", "sstates")', CORE, "the save state folder")
    states = find(lines[STATES], 'listOf("sstates", "savestates").map { File(base, it) }', STATES, "the save state folder")
    place("states", STATES, states, Place("folder", purpose="states", at=(Alternative("data", "sstates"),)))
    return places


def _pins(lines: dict[str, list[str]]) -> None:
    """What makes PCSX2-Android.ini an output, not a place: a game start pushes the settings into it. Each step is looked
    for in the function that takes it, from the start of a game to the INI, so a step that moves or goes is noticed. The
    settings pushed aren't counted: one stands for them."""
    context = "the push of the settings into the INI at a game start"
    _within(lines[RUNTIME], "fun start() {", ("applyRendererPrefs()",), RUNTIME, context, whole=True)
    _within(lines[RUNTIME], "private fun applyRendererPrefs() {", ("resolved.applyTo()",), RUNTIME, context, whole=True)
    _within(lines[CONFIG], "fun applyTo() {", ('put("EmuCore/Speedhacks", "EECycleRate", "int", cpu.eeCycleRate.toString())',), CONFIG, context, whole=True)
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
        (RELEASE_APK, "armsx2.applicationId", 0), (RELEASE_TARGETS, "armsx2.applicationId", 0),
    ):
        if sum(token in line for line in lines[path]) != count:
            raise ScanError(f"{path}: {token.removesuffix(' = ')} is set somewhere this scanner doesn't read")
    return Build(app_id, FLAVOR, target[1]), f"{GRADLE}:{target[0]}"


def _version(release: str | None, lines: dict[str, list[str]]) -> tuple[str, str]:
    """The release's name: the workflow tags the version it is given, and the build takes it as the version name."""
    if release is None:
        raise ScanError("ARMSX2's source names no version, and the scan wasn't told its release")
    context = "the version name's way from the tag to the build"
    for path, token in (
        (WORKFLOW, 'ref="refs/tags/$VN"'),
        (WORKFLOW, 'tools/build-release-targets.sh "${{ matrix.target }}"'),
        (RELEASE_TARGETS, 'VC="$VC" VN="$VN" "$HERE/build-release-apk.sh" "$out"'),
        (GRADLE, 'versionName = providers.gradleProperty("armsx2.versionName").orNull'),
    ):
        find(lines[path], token, path, context)
    if {line.strip() for line in lines[WORKFLOW] if line.strip().startswith("VN:")} != {"VN: ${{ inputs.version }}"}:
        raise ScanError(f"{WORKFLOW}: a job's version isn't the one the workflow is given, which it tags")
    for token, count in (("versionName = ", 1), ("versionNameSuffix", 0)):
        if sum(token in line for line in lines[GRADLE]) != count:
            raise ScanError(f"{GRADLE}: {token.removesuffix(' = ')} is set somewhere this scanner doesn't read")
    return release, f"{RELEASE_APK}:{find(lines[RELEASE_APK], '-Parmsx2.versionName=' + chr(34) + '$VN' + chr(34), RELEASE_APK, context)}"
