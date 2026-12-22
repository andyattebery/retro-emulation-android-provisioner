"""hakuX's scanner: its keys and places, read from hakuX's source with the generic Android readers
(reap.scan.apps.android).

hakuX is a fork of X1 BOX, xemu's Android port, that replaced xemu's core at v1.0.0. It keeps every setting in private
storage, its screens are Compose, not preference XML, and it needs no BIOS, so nothing known of Xemu's storage holds for
it. At the release's commit this reads the settings class and the core's activity for the keys, the setup screen and the
storage helper for the picked games folder, the hard disk and savestate classes for saves and states, the controllers'
default binds, and the Gradle file for the build and the version. The lines below are the facts the places rest on: one
that has gone or changed is a ScanError (docs/topics/scanning.md#building-or-fixing-a-scanner).
"""

from __future__ import annotations

import re
from pathlib import Path

from reap.appdata import Alternative, Build, Facts, Input, Key, Mover, Place, Scan, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.scan.apps import android
from reap.scan.apps.android import CodeFile, Layout, Spec, Unread
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, pack_release
from reap.scan.tree import Tree

SOURCE = "https://github.com/rfandango/hakuX.git"
PACK_ID = "com.rfandango.haku_x"

APP = "android/app/"
GRADLE = APP + "build.gradle.kts"
JAVA = APP + "src/main/java/"
PKG = JAVA + "com/rfandango/haku_x/"
PREFS = PKG + "data/AppPrefs.kt"
CORE = PKG + "NativeCoreActivity.kt"
SETUP = PKG + "ui/setup/SetupScreen.kt"
STORAGE = PKG + "data/Storage.kt"
HDD_STORE = PKG + "data/hdd/HddStore.kt"
XBOX_HDD = PKG + "data/hdd/XboxHdd.kt"
STATES = PKG + "data/SaveStateStore.kt"
CONTROLLERS = PKG + "data/Controllers.kt"

LAYOUT = Layout(settings="android/settings.gradle.kts")
SPEC = Spec(
    code_files=(CodeFile(PREFS), CodeFile(CORE)),
    constants_from=((CORE, "NativeCoreActivity"),),
    secrets=frozenset(),
    built=("main",),
    unbuilt=("debug", "test"),
    markers=("sharedpreferences", "datastore"),  # the two ways an Android app keeps preferences
    unread=(
        Unread(PKG + "data/GameSettings.kt", "per_game_settings: one game's overrides, each key built from the game's ID"),
        Unread(PKG + "data/PreviousVersion.kt", "reads the paths the xemu-based 0.3.x kept in x1box_prefs, to find the disk it left"),
        Unread(PKG + "data/Mods.kt", "reads the old per_game_mods file whole, until mod_choices.json exists"),
        Unread(JAVA + "org/libsdl/app/HIDDeviceManager.java", "hidapi: SDL's own counter of device IDs, keyed by device"),
    ),
    beyond=(
        "controllers.json, the button map of each controller and who plays as whom",
        "overlay_layout.json, the on-screen controls",
        "mod_choices.json, each game's mods and cheats",
        "per_game_settings, one game's overrides",
        "gpu_driver/, the GPU driver in use, unpacked, with its package's name",
    ),
)
BEYOND = SPEC.beyond

# Each place's facts: (file, line, what it shows). Each is a whole line of the source, not a part of one, so a line that
# gains a condition or a fallback (`folder ?: File(filesDir, …)`) is a scanner problem. A place's `where` is its first.
ROMS_LINES = (
    (SETUP, "val pickFolder = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri: Uri? ->", "the games folder's picker"),
    (SETUP, "Storage.persistPermission(context, uri)", "the games folder's grant"),
    (STORAGE, "context.contentResolver.takePersistableUriPermission(uri, flags)", "the persisted grant"),
)
SAVES_LINES = (
    (HDD_STORE, 'val udata = child(XboxHdd.folder(root, 1), "UDATA") ?: return emptyList()', "the saves folder"),
    (HDD_STORE, 'val native = File(context.filesDir, "native")', "the native core's folder"),
    (HDD_STORE, 'val root = File(native, "hdd")', "the hard disk's folder"),
    (XBOX_HDD, 'fun folder(root: File, part: Int) = File(root, "Partition$part")', "a partition's folder"),
    (CORE, 'private fun hddDir() = File(filesDir, "native/hdd")', "the hard disk the core runs on"),
)
STATES_LINES = ((STATES, 'private val root = File(context.filesDir, "native/states")', "the savestates' folder"),)
INPUT_LINES = ((CONTROLLERS, "XInput.A to key(KeyEvent.KEYCODE_BUTTON_A),", "the default binds"),)

_APP_ID = re.compile(r'^\s*applicationId = "([^"]+)"\s*$')
_TARGET = re.compile(r"^\s*targetSdk = (\d+)\s*$")
_VERSION = re.compile(r'^\s*versionName = "([^"]+)"\s*$')
_SUFFIX = re.compile(r'^\s*applicationIdSuffix = "\.debug"\s*$')
_OPENED = re.compile(r"\bgetSharedPreferences\(\s*([^,]+?)\s*,")
# A call that opens or reaches preferences some other way, or any use of a DataStore; not an import, a comment, or the
# type alone (`private val sp: SharedPreferences = …`).
_OTHER_WAY = re.compile(r"^(?!\s*(?:import\b|//|/?\*)).*?(?:(\w*sharedpreferences\w*|\bgetPreferences)(?:\.\w+)*\s*\(|(\w*datastore\w*))", re.IGNORECASE | re.MULTILINE)


def newest(cache: GitCache, http: Http | None = None, pack_dir: Path | None = None) -> Release:
    """The release the pack installs for com.rfandango.haku_x, as Obtainium picks it, at its tag's commit. The pack is
    cached under var/cache/packs beside the source caches, where `reap pack` keeps it."""
    return pack_release(cache, SOURCE, PACK_ID, http or Http(), pack_dir or cache.root.parent / "cache" / "packs")


def scan(tree: Tree) -> Scan:
    """The sweep goes first: it checks the build, and it fetches in one go files that the rest then reads."""
    android.sweep(tree, SPEC, {code.path for code in SPEC.code_files}, set(), layout=LAYOUT)
    read = tree.read
    where: dict[str, str] = {}
    build_, version, where["build"], where["version"] = build(read(GRADLE).splitlines())
    places: dict[str, Place] = {}
    prefs = android.named_preferences_file(read, PREFS, places, where)
    for path in (PREFS, CORE):
        only_file(read(path), prefs, path, read)
    keys: list[Key] = []
    android.code_keys(read, SPEC, {"default": prefs}, [], {}, keys, where)
    places["roms"] = Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
    places["saves"] = Place("folder", purpose="saves", at=(Alternative("private", "files/native/hdd/Partition1/UDATA"),))
    places["states"] = Place("folder", purpose="states", at=(Alternative("private", "files/native/states"),))
    for name, lines in (("roms", ROMS_LINES), ("saves", SAVES_LINES), ("states", STATES_LINES)):
        where[place_item(name)] = shown(read, lines)
    where["input"] = shown(read, INPUT_LINES)
    return Scan(Facts(build_, version, places, Input("by_keycode", None), tuple(keys)), where)


def shown(read: android.Reader, lines: tuple[tuple[str, str, str], ...]) -> str:
    """Where a fact's first line is, once every one of its lines is there, whole."""
    found: list[str] = []
    for path, line, what in lines:
        number = next((number for number, text in enumerate(read(path).splitlines(), 1) if text.strip() == line), None)
        if number is None:
            raise ScanError(f"{path}: {what} no longer has the line {line!r}")
        found.append(f"{path}:{number}")
    return found[0]


def only_file(text: str, prefs: str, path: str, read: android.Reader) -> None:
    """A code file opens `prefs` and no other preferences file, and by getSharedPreferences alone: code_keys gives each of
    its keys to that one file, so another file's keys, however it is opened, would land in the wrong place."""
    names = {**android.constants(text), **{f"AppPrefs.{name}": value for name, value in android.constants(read(PREFS)).items()}}
    other = _OTHER_WAY.search(_OPENED.sub(lambda match: "\n" * match[0].count("\n"), text))
    if other:
        number = other.string.count("\n", 0, other.start(other.lastindex)) + 1
        raise ScanError(f"{path}:{number}: {other[other.lastindex]} opens preferences in a way this scanner doesn't read")
    for match in _OPENED.finditer(text):  # over the whole text: a call may run over several lines
        name = match[1]
        opened = name.strip('"') if name.startswith('"') else names.get(name)
        if f"{opened}.xml" != prefs:
            number = text.count("\n", 0, match.start()) + 1
            raise ScanError(f"{path}:{number}: opens the preferences file {name}, not {prefs}, and this scanner reads every key here as {prefs}'s")


def build(gradle: list[str]) -> tuple[Build, str, str, str]:
    """The build, the version name, and where each is: literals of the app's one Gradle file. hakuX has no product
    flavor, and only the debug build adds to the package, so a flavor or another suffix is a scanner problem: the
    released package or its source sets would no longer be the ones read here."""
    for number, line in enumerate(gradle, 1):
        if "productFlavors" in line:
            raise ScanError(f"{GRADLE}:{number}: product flavors, which this scanner doesn't read")
        if "applicationIdSuffix" in line and not _SUFFIX.match(line):
            raise ScanError(f"{GRADLE}:{number}: an applicationIdSuffix other than the debug build's")
        if "versionNameSuffix" in line:
            raise ScanError(f"{GRADLE}:{number}: a versionNameSuffix, so versionName isn't the version the app shows")
    package, package_line = one(gradle, _APP_ID, "applicationId")
    target, _ = one(gradle, _TARGET, "targetSdk")
    version, version_line = one(gradle, _VERSION, "versionName")
    return Build(package, None, int(target)), version, f"{GRADLE}:{package_line}", f"{GRADLE}:{version_line}"


def one(gradle: list[str], pattern: re.Pattern[str], what: str) -> tuple[str, int]:
    """The one line that sets `what` to a literal: its value and its number."""
    found = [(match[1], number) for number, line in enumerate(gradle, 1) if (match := pattern.match(line))]
    if len(found) != 1:
        raise ScanError(f"{GRADLE}: {len(found)} lines set {what} to a literal, not one")
    return found[0]
