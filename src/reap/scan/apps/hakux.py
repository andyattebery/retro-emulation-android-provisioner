"""hakuX's scanner: its keys and places, read from hakuX's source with the generic Android readers
(reap.scan.apps.android), and what its settings screen shows of the keys, with the Kotlin ones (reap.scan.apps.kotlin).

hakuX is a fork of X1 BOX, xemu's Android port, that replaced xemu's core at v1.0.0. It keeps every setting in private
storage, its screens are Compose, not preference XML, and it needs no BIOS, so nothing known of Xemu's storage holds for
it. At the release's commit this reads the settings class and the core's activity for the keys, the settings screen and
the app's texts for their labels, values and headings, the setup screen and the storage helper for the picked games
folder, the hard disk and savestate classes for saves and states, the controllers' class for the binds file and the binds a
pad starts with, the controller screen for what it calls each input, the core for a game's 1x size, and the Gradle file for
the build and the version. The lines below are the facts the places rest on: one that
has gone or changed is a ScanError (docs/topics/scanning.md#building-or-fixing-a-scanner).
"""

from __future__ import annotations

import re
from pathlib import Path

from reap.appdata import Alternative, Build, Facts, Input, Key, Mover, Place, Scan, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.scan.apps import android, kotlin
from reap.scan.apps.android import CodeFile, Layout, Resources, Spec, Unread
from reap.scan.apps.kotlin import Row
from reap.scan.apps.native import Frame, Read, Stated, at_defaults, read_native
from reap.scan.gitcache import GitCache
from reap.scan.models import KEYCODES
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
MAPPING_SCREEN = PKG + "ui/controllers/ControllerMappingScreen.kt"
SCREEN = PKG + "ui/settings/SettingsScreen.kt"
TEXTS = APP + "src/main/res/values/strings.xml"
DISPLAY = "hw/xbox/hle/pb/pbdraw.c"
DEVICE = "hw/xbox/hle/vk/back.c"
PRESENT = "native/app/present.c"

LAYOUT = Layout(settings="android/settings.gradle.kts", strings=TEXTS, values=(TEXTS,))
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
        "the rest of controllers.json: each controller's saved map, dead zones and press threshold, and who plays as whom",
        "overlay_layout.json, the on-screen controls",
        "mod_choices.json, each game's mods and cheats",
        "per_game_settings, one game's overrides",
        "gpu_driver/, the GPU driver in use, unpacked, with its package's name",
    ),
)
BEYOND = SPEC.beyond

# What the settings screen has that this doesn't read, each with why: a choice by the name of its title; a property of
# AppPrefs the screen sets some other way; a part of the screen in a file of its own, by its function.
LEFT = {
    "settings_clock": "the console's clock, a time you pick",
    "settings_theme": "set through AppTheme, not AppPrefs",
    "clockOffset": "the clock again, as an offset from the phone's time",
    "gamesFolders": "the folders you pick",
    "NetworkSettings": "the network's mode and addresses",
}
# A choice whose values this doesn't read, by the name of its title, each with why. Its key has the label.
NO_VALUES = {"settings_language": "each language is in its own words, from a map, and one is built as the app runs"}
# What the screen's list is made of: the parts this reads, and those that show no setting. Another stops the scan: it might
# show one, or be a heading for the rows after it. One with a lower-case name does so only where it is straight in the list,
# since inside another part it may be any function's call.
PARTS = frozenset({"ActionItem", "Column", "DeleteButton", "Hint", "ListItem", "Section", "SwitchItem", "Text"})
# What the screen gives a switch and a choice. Another might hide a value, or the row.
ARGUMENTS = frozenset({"checked", "current", "onChange", "onDismiss", "onPick", "options", "summary", "title"})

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
BINDS = "controllers.json"
BINDS_LINES = (
    (CONTROLLERS, f'private const val FILE = "{BINDS}"', "the binds file's name"),
    (CONTROLLERS, "val f = File(context.filesDir, FILE)", "the binds file's folder"),
    (CONTROLLERS, "for ((input, list) in bind) put(input.name, JSONArray(list.map { it.encode() }))", "an input's name in the binds file"),
    (CONTROLLERS, "if (!f.exists()) return Config()", "what the app has with no binds file"),
    (CONTROLLERS, "profiles[unitKey(d)] ?: profiles[modelKey(d)] ?: defaults(d)", "the binds of a pad with no saved map"),
    (CONTROLLERS, "fun key(vararg codes: Int) = codes.map { Binding.Key(it) }", "a bind to a key alone"),
    (MAPPING_SCREEN, "headlineContent = { Text(stringResource(INPUT_NAMES.getValue(input))) },", "the inputs' names on the screen"),
)

# A game's picture, which the resolution scale multiplies: 480 lines, 640 wide, in its own shape. With 720p or 1080i on, some
# games draw those; some draw 720 wide, and a 50 Hz game may draw 576 lines.
_HEIGHT = (DISPLAY, r"^            \*h = k_w\[i\] == 1920 \? 1080 : k_w\[i\] == 1280 \? 720 : sd_height\(cur, hz\);$")
_KEPT = (DISPLAY, r"^    if \(cur == 480 \|\| cur == 576\) \{\n        return cur;$")  # a game that draws either; any other gets one
_SCALED = (DEVICE, r"^    hle_disp_init\(c->disp_w \* scale, c->disp_h \* scale\);$")
FRAME = Frame(
    Read(DISPLAY, r"^    static const uint32_t k_w\[\] = \{ (\d+), 720, 1280, 1920 \};$", ((DISPLAY, r"^            \*w = k_w\[i\];$"), _SCALED)),
    Read(DISPLAY, r"^    return hz == 50 \? 576 : (\d+);$", (_KEPT, _HEIGHT, _SCALED)),
    Stated(640 / 480, (
        (PRESENT, r"^    float fa = \(float\)fw / \(float\)fh;$"),
        (PRESENT, r"^        if \(g_widescreen && fa < 1\.6f\) \{$"),
        (DISPLAY, r"^    static const uint32_t k_w\[\] = \{ 640, "),
        (DISPLAY, r"^    return hz == 50 \? 576 : 480;$"),
    )),
)
FRAME_AT = {("aspect_ratio",): "auto", ("video_screen_format",): "normal", ("video_720p",): "false", ("video_1080i",): "false"}

# The inputs' enum, an entry of it, the function with a pad's default map, and an entry of that map and of the one of names.
_INPUTS = re.compile(r"\benum class XInput\b[^{\n]*\{")
_INPUT = re.compile(r"(\w+)(?:\(\w+\))?")
_DEFAULTS = re.compile(r"\bfun defaults\([^()]*\): PadProfile \{")
_FOR_INPUT = re.compile(r"XInput\.(\w+) to (.+)", re.DOTALL)
_KEYCODE = re.compile(r"KeyEvent\.KEYCODE_(\w+)")
_TEXT_NAME = re.compile(r"R\.string\.(\w+)")

# A property of AppPrefs whose getter and setter name one key, and give and take what the file holds as it is. All the
# getter may add is its default again, for a text (`?: LANG_AUTO`), on a line of its own or not.
_PROPERTY = re.compile(
    r"^  var (?P<name>\w+): [\w<>?]+\n    get\(\) = sp\.get\w+\((?P<key>[\w.]+), (?P<default>[^(),\n]+)\)(?:\s+\?: (?P=default))?\n"
    r"    set\(value\) = sp\.edit \{ put\w+\((?P=key), value\) \}$",
    re.MULTILINE,
)
_TITLE = re.compile(r"stringResource\(R\.string\.(\w+)\)")
# An escape, a quote, another text's name, a place for a value, or a line break or a run of spaces: Android shows none of
# them as it is written.
_NOT_PLAIN = re.compile(r'\\|"|^@|%(?:\d+\$)?[sd]|\s\s|[^\S ]')
_HEADLINE = re.compile(r"\{ Text\(stringResource\(R\.string\.(\w+)\)\) \}")
_SWITCHED = re.compile(r"\{ \w+ = it; prefs\.(\w+) = it \}")
_PICKED = re.compile(r"\{ \w+ = it; prefs\.(\w+) = it; (\w+) = false \}")  # and the dialog it closes
_OURS = "val prefs = remember { AppPrefs(context) }"  # how the screen gets the settings
_MENTIONED = re.compile(r"\bprefs\b(?:\.(\w+))?|\bAppPrefs\(")
_RETURN = re.compile(r"\breturn\b")
_DEBUG = re.compile(r"\bBuildConfig\.DEBUG\b")
_DEBUG_ONLY = re.compile(r"\bif \((BuildConfig\.DEBUG)\) \{")
_OPTIONS = re.compile(r"([A-Z_]+)\.map \{ it to (?:stringResource\((\w+)\(it\)\)|(\w+)\(it\)) \}")
_RANGE = re.compile(r"\((\d+)\.\.(\d+)\)\.toList\(\)")
_BRANCH = re.compile(r'([\w.]+|"[^"\\$]*") -> R\.string\.(\w+)')
_NUMBERED = r'if \(value == (\d+)\) stringResource\(R\.string\.(\w+)\) else "\$\{value\}(\w*)"$'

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
    """The sweep goes first: it checks the build, and it fetches in one go most of the files a scan reads."""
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
    rows = _Screen(read).rows()
    for index, key in enumerate(keys):
        if row := rows.get(key.key[0]):
            keys[index] = row.describe(key)
            where[key_item(key.file, key.key)] += f", {row.at}"
    places["roms"] = Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
    places["saves"] = Place("folder", purpose="saves", at=(Alternative("private", "files/native/hdd/Partition1/UDATA"),))
    places["states"] = Place("folder", purpose="states", at=(Alternative("private", "files/native/states"),))
    places[BINDS] = Place("file", format="hakux_binds", keys_from="own", at=(Alternative("private", f"files/{BINDS}"),))
    for name, lines in (("roms", ROMS_LINES), ("saves", SAVES_LINES), ("states", STATES_LINES), (BINDS, BINDS_LINES)):
        where[place_item(name)] = shown(read, lines)
    where["input"] = shown(read, INPUT_LINES)
    keys += binds(read, where)
    at_defaults(keys, FRAME_AT, where)
    native, where["native"] = read_native(tree, FRAME)
    return Scan(Facts(build_, version, places, Input("by_keycode", None), tuple(keys), native=native), where)


# --- the settings screen --------------------------------------------------------------------------------


class _Screen:
    """hakuX's settings screen, for what it shows of each key: its label, the titles above it, and a choice's values.

    It is one list, in order, so what is above a row is the screen's title and the last heading before it. A switch and a
    choice each set a property of AppPrefs, whose getter and setter name the key. A choice is a dialog, and its place in
    the list is that of the row that opens it. What only a debug build shows is passed over. A row that isn't straight in
    the list, or that comes after a `return`, is a scanner problem, and so is a part of the list that isn't in PARTS, and any
    property of AppPrefs this file so much as mentions that no row read here sets, unless LEFT names it. Three things go by
    without one: a row that has left the screen, a setting in a class of its own, as the theme is, and one that only a dialog
    in another file sets. Their keys have no label."""

    def __init__(self, read: android.Reader) -> None:
        self.text = kotlin.code(read(SCREEN), SCREEN)
        self.xml, self.texts = read(TEXTS), Resources(read, layout=LAYOUT)
        self.prefs = prefs = read(PREFS)
        self.constants = {f"AppPrefs.{name}": value for name, value in android.constant_values(prefs).items()}
        self.constants |= {f"NativeCoreActivity.{name}": value for name, value in android.constant_values(read(CORE)).items()}
        code = kotlin.code(prefs, PREFS)
        named = {found["name"]: found["key"] for found in _PROPERTY.finditer(code) if len(re.findall(rf"\bva[lr] {found['name']}\b", code)) == 1}
        self.keys = {name: self.constants.get(key if "." in key else f"AppPrefs.{key}") for name, key in named.items()}
        screens = kotlin.calls(self.text, "SubScreen", SCREEN)
        if len(screens) != 1 or screens[0].block is None:
            raise ScanError(f"{SCREEN}: not one screen with a list")
        self.title, self.list = self._title(screens[0]), screens[0].block
        self.debug = self._debug_only()
        self.headings: list[tuple[int, str | None]] = []  # None: a part in another file, which may have headings of its own
        parts = [call for call in kotlin.calls(self.text, r"\w+", SCREEN, *self.list) if not _inside(call.start, self.debug)]
        # Where the headings and the rows stand; another part may be beside their list, or round it.
        listed = [call for call in parts if call.name in {"Section", "SwitchItem", "ListItem"}]
        self.margin = min((kotlin.column(self.text, call.start) for call in listed), default=0)
        in_rows = [(call.start + 1, call.end) for call in parts if call.name in PARTS - {"Column", "Text"}]
        for call in parts:
            straight = kotlin.column(self.text, call.start) == self.margin
            loose = call.name == "Text" and not _inside(call.start, in_rows)
            idle = call.name == "ListItem" and "clickable" not in call.named.get("modifier", "")
            if call.name == "Section" and not straight or loose or idle:
                # A heading in an `if` is there for some rows and not others. A Text in no row, or a ListItem that isn't
                # `clickable`, could be a heading.
                raise ScanError(f"{self._at(call.start)}: {call.name} where this can't tell which rows it is a heading for")
            if call.name == "Section" and (others := call.others(frozenset({"title"}), 1)):
                raise ScanError(f"{self._at(call.start)}: a heading is given {others}, which this scanner doesn't read")
            if call.name == "Section" or call.name in LEFT:
                self.headings.append((call.start, self._title(call) if call.name == "Section" else None))
            elif call.name not in PARTS and (straight or call.name[0].isupper()):
                raise ScanError(f"{self._at(call.start)}: the list has {call.name}, which this scanner doesn't read")
        self.left = [(call.start, call.end) for call in kotlin.calls(self.text, "|".join(LEFT), SCREEN)]

    def rows(self) -> dict[str, Row]:
        """The row of each key the screen shows."""
        rows: dict[str, Row] = {}
        known = {*LEFT}
        for call in kotlin.calls(self.text, "SwitchItem|ChoiceDialog", SCREEN):
            choice = call.name == "ChoiceDialog"
            sets = _PICKED.fullmatch(call.named.get("onPick", "")) if choice else _SWITCHED.fullmatch(call.named.get("onChange", ""))
            if sets:
                known.add(sets[1])
            if _inside(call.start, self.debug):
                continue
            at, title = self._at(call.start), self._name(call.argument("title", 0), call.start)
            if title in LEFT:
                continue
            if others := call.others(ARGUMENTS):
                raise ScanError(f"{at}: {title} is given {others}, which this scanner doesn't read")
            key = self.keys.get(sets[1]) if sets else None
            odd = [*re.finditer(rf"^  var {sets[1]}\b", self.prefs, re.MULTILINE)] if sets and sets[1] not in self.keys else []
            if len(odd) == 1:
                raise ScanError(f"{PREFS}:{kotlin.line(self.prefs, odd[0].start())}: {sets[1]}, which {title} sets, isn't one key read and written as it is")
            if sets is None or key is None:
                raise ScanError(f"{at}: {title} doesn't set a property of AppPrefs in a way this scanner reads")
            start = self._opener(sets[2], title, at) if choice else call.start
            if _inside(start, self.debug):  # a choice whose row is in such a block, and its dialog outside it
                continue
            if not _inside(start, [self.list]):
                raise ScanError(f"{self._at(start)}: {title}'s row isn't in the screen's list, so what is above it isn't known")
            if kotlin.column(self.text, start) != self.margin:
                raise ScanError(f"{self._at(start)}: {title}'s row isn't straight in the list, so it may only be there on some condition")
            if left := _RETURN.search(self.text, self.list[0], start):
                raise ScanError(f"{self._at(start)}: {title}'s row may not be there: the return of line {kotlin.line(self.text, left.start())} may come before it")
            if key in rows:
                raise ScanError(f"{self._at(start)}: {title} is the second row for {key}, after {rows[key].at}")
            above = [heading for index, heading in self.headings if index < start]
            if above[-1:] == [None]:
                raise ScanError(f"{self._at(start)}: {title}'s row comes after a part in another file, so what is above it isn't known")
            values = self._values(call, at) if choice and title not in NO_VALUES else None
            rows[key] = Row(self._text(title), (self.title, *above[-1:]), values, self._at(start))
        for found in _MENTIONED.finditer(self.text.replace(_OURS, " " * len(_OURS))):
            if found[1] not in known and not _inside(found.start(), self.left + self.debug):
                what = f"{found[1]} is a setting this scanner finds no row for" if found[1] else "the settings are handed to something this scanner doesn't read"
                raise ScanError(f"{self._at(found.start())}: {what}")
        if not rows:
            raise ScanError(f"{SCREEN}: no setting this scanner reads")
        return rows

    def _at(self, index: int) -> str:
        return f"{SCREEN}:{kotlin.line(self.text, index)}"

    def _name(self, expression: str, index: int) -> str:
        """The name of the app's text a title is."""
        title = _TITLE.fullmatch(expression)
        if title is None:
            raise ScanError(f"{self._at(index)}: a title that isn't one of the app's texts: {expression or 'none'}")
        return title[1]

    def _text(self, name: str) -> str:
        return shown_text(self.texts, self.xml, name, SCREEN)

    def _title(self, call: kotlin.Call) -> str:
        return self._text(self._name(call.argument("title", 0), call.start))

    def _debug_only(self) -> list[tuple[int, int]]:
        """Where each block only a debug build shows starts and ends."""
        blocks = {found.start(1): found.end() - 1 for found in _DEBUG_ONLY.finditer(self.text)}
        for found in _DEBUG.finditer(self.text):
            if found.start() not in blocks:
                raise ScanError(f"{self._at(found.start())}: what a debug build shows, told apart in a way this scanner doesn't read")
        return [(start, kotlin.close(self.text, start, SCREEN)) for start in blocks.values()]

    def _opener(self, dialog: str, title: str, at: str) -> int:
        """Where the row that opens a choice's dialog is. It has the dialog's title, which is the label to look for."""
        rows = [call for call in kotlin.calls(self.text, "ListItem", SCREEN) if call.named.get("modifier") == f"Modifier.clickable {{ {dialog} = true }}"]
        headline = _HEADLINE.fullmatch(rows[0].named.get("headlineContent", "")) if len(rows) == 1 else None
        if headline is None or headline[1] != title:
            raise ScanError(f"{at}: {title}'s dialog isn't opened by one row with its title")
        return rows[0].start

    def _values(self, call: kotlin.Call, at: str) -> tuple[tuple[str, str], ...]:
        """A choice's values, as the app stores them, each with its label: a list of the file, and the function of the file
        that gives a value its label."""
        options = _OPTIONS.fullmatch(call.named.get("options", ""))
        if options is None:
            raise ScanError(f"{at}: options this scanner doesn't read: {call.named.get('options', 'none')}")
        stored = self._stored(options[1], at)
        if options[3]:
            number, label, suffix = self._numbered(options[3], at)
            return tuple((value, label if value == number else value + suffix) for value in stored)
        labels, other = self._labels(options[2], at)
        unnamed = [value for value in stored if value not in labels]
        if len(unnamed) > 1:
            raise ScanError(f"{at}: {options[2]} gives {' and '.join(unnamed)} one label")
        return tuple((value, labels.get(value, other)) for value in stored)

    def _stored(self, name: str, at: str) -> list[str]:
        """The values of a list the file declares: texts and constants, or a range of numbers."""
        expression = kotlin.declared(self.text, name, SCREEN)
        if numbers := _RANGE.fullmatch(expression):
            return [str(number) for number in range(int(numbers[1]), int(numbers[2]) + 1)]
        values = [self._value(item) for item in kotlin.items(expression, SCREEN) or [""]]
        if None in values:
            raise ScanError(f"{at}: {name} isn't a list this scanner reads")
        return values

    def _value(self, expression: str) -> str | None:
        return kotlin.string(expression) if expression.startswith('"') else self.constants.get(expression)

    def _labels(self, function: str, at: str) -> tuple[dict[str, str], str]:
        """The label a `when` gives each value it names, and the one it gives any other."""
        when = re.search(rf"\bfun {function}\(value: String\) = when \(value\) \{{", self.text)
        body = self.text[when.end() : kotlin.close(self.text, when.end() - 1, SCREEN) - 1] if when and self._once(function) else ""
        labels: dict[str, str] = {}
        for branch in filter(None, (line.strip() for line in body.splitlines())):
            given = _BRANCH.fullmatch(branch)
            value = None if given is None else "else" if given[1] == "else" else self._value(given[1])
            if given is None or value is None or value in labels:
                raise ScanError(f"{at}: {function} gives a label in a way this scanner doesn't read: {branch}")
            labels[value] = self._text(given[2])
        if "else" not in labels:
            raise ScanError(f"{at}: {function} isn't a function this scanner reads")
        other = labels.pop("else")
        return labels, other

    def _once(self, function: str) -> bool:
        """Whether the file has one function of the name, so that this reads the one that is called."""
        return len(re.findall(rf"\bfun {function}\b", self.text)) == 1

    def _numbered(self, function: str, at: str) -> tuple[str, str, str]:
        """The number a function has a text for, that text, and what it puts after any other number."""
        found = re.search(rf"\bfun {function}\(value: Int\) = {_NUMBERED}", self.text, re.MULTILINE)
        if found is None or not self._once(function):
            raise ScanError(f"{at}: {function} isn't a function this scanner reads")
        return found[1], self._text(found[2]), found[3]


def _inside(index: int, spans: list[tuple[int, int]]) -> bool:
    return any(start <= index < end for start, end in spans)


def shown_text(texts: Resources, xml: str, name: str, path: str) -> str:
    """The app's text `name`, which the file at `path` shows, where the app shows it as it is written."""
    text = texts.string(f"@string/{name}", path)
    written = re.search(rf'<string [^<>]*\bname="{name}"[^<>]*>([^<]*</string>)?', xml)
    if _NOT_PLAIN.search(text) or written is None or written[1] is None:
        at = f"{TEXTS}:{kotlin.line(xml, written.start())}" if written else TEXTS
        raise ScanError(f"{at}: {name} is a text this scanner doesn't read: {text}")
    return text


# --- the binds ------------------------------------------------------------------------------------------


def binds(read: android.Reader, where: dict[str, str]) -> list[Key]:
    """A key for each of the Xbox controller's inputs, under the name the controller screen gives it. Its default is the
    keycode's number where the app's default map gives it one button whatever the pad. One that has more than a button, or
    that the app works out from the pad's axes and keys, has none."""
    code, screen = kotlin.code(read(CONTROLLERS), CONTROLLERS), kotlin.code(read(MAPPING_SCREEN), MAPPING_SCREEN)
    inputs = _inputs(code)
    defaults = _by_input(*_default_map(code), CONTROLLERS, code, inputs, "the default map")
    named = kotlin.declared(screen, "INPUT_NAMES", MAPPING_SCREEN)
    names = _by_input(named, screen.find(named), MAPPING_SCREEN, screen, inputs, "INPUT_NAMES")
    xml, texts = read(TEXTS), Resources(read, layout=LAYOUT)
    keys = []
    for name in inputs:
        (bound, bound_at), (label, label_at) = defaults[name], names[name]
        text = _TEXT_NAME.fullmatch(label)
        if text is None:
            raise ScanError(f"{label_at}: {name}'s label isn't one of the app's texts: {label}")
        default, codes = None, kotlin.items(bound, CONTROLLERS, "key")
        if codes and len(codes) == 1:
            keycode = _KEYCODE.fullmatch(codes[0])
            if keycode is None or keycode[1] not in KEYCODES:
                raise ScanError(f"{bound_at}: {name}'s default is {codes[0]}, whose number this scanner doesn't know")
            default = str(KEYCODES[keycode[1]])
        keys.append(Key(BINDS, (name,), "binding", default, label=shown_text(texts, xml, text[1], MAPPING_SCREEN)))
        where[key_item(BINDS, (name,))] = f"{bound_at}, {label_at}"
    return keys


def _inputs(code: str) -> list[str]:
    """The entries of `enum class XInput`."""
    found = [*_INPUTS.finditer(code)]
    body = code[found[0].end() : kotlin.close(code, found[0].end() - 1, CONTROLLERS) - 1] if len(found) == 1 else ""
    entries = [_INPUT.fullmatch(entry) for entry in kotlin.split(body, CONTROLLERS)]
    if not entries or None in entries:
        raise ScanError(f"{CONTROLLERS}: XInput isn't one list of inputs this scanner reads")
    return [entry[1] for entry in entries]


def _default_map(code: str) -> tuple[str, int]:
    """The map `defaults` gives a pad with no saved one, and where it starts. The function has to return it as it is, and
    nothing else: a second `return`, or something added to the map, may give a pad other binds."""
    found = [*_DEFAULTS.finditer(code)]
    if len(found) == 1:
        start = found[0].end()
        end = kotlin.close(code, start - 1, CONTROLLERS) - 1
        returns = [*_RETURN.finditer(code, start, end)]
        given = kotlin.calls(code, "PadProfile", CONTROLLERS, returns[0].end(), end) if len(returns) == 1 else []
        if given and not code[returns[0].end() : given[0].start].strip() and not code[given[0].end : end].strip():
            bind = given[0].argument("bind", 0)
            if kotlin.items(bind, CONTROLLERS, "mapOf") is not None:
                return bind, code.index(bind, given[0].start)
    raise ScanError(f"{CONTROLLERS}: defaults doesn't return one map of binds this scanner reads")


def _by_input(expression: str, start: int, path: str, code: str, inputs: list[str], what: str) -> dict[str, tuple[str, str]]:
    """What a `mapOf(XInput.A to …, …)`, which starts at `start`, gives each input, with its `path:line`. It has to give
    each one thing."""
    items = kotlin.items(expression, path, "mapOf")
    if items is None:
        raise ScanError(f"{path}: {what} isn't a map this scanner reads")
    given: dict[str, tuple[str, str]] = {}
    for item in items:
        start = code.index(item, start)
        at, entry = f"{path}:{kotlin.line(code, start)}", _FOR_INPUT.fullmatch(item)
        start += len(item)
        if entry is None or entry[1] not in inputs:
            raise ScanError(f"{at}: {what} has an entry this scanner doesn't read: {item}")
        if entry[1] in given:
            raise ScanError(f"{at}: {what} has {entry[1]} twice")
        given[entry[1]] = (entry[2], at)
    if missing := [name for name in inputs if name not in given]:
        raise ScanError(f"{path}: {what} has nothing for {', '.join(missing)}")
    return given


# --- places, build and version ---------------------------------------------------------------------------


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
