"""The melonDS family's readers: melonDS-android's source tree, which its forks share, its build and flavors, its
places and its binds file, over the generic readers in reap.scan.apps.android
(docs/topics/scanning.md#building-or-fixing-a-scanner).

A scanner describes its app in a Spec (source, flavor, named preference files, code files, the tokens its places
rest on, its BIOS places, its secrets) and calls scan(spec, tree). Besides the screens and keys the generic readers
find, scan reads the places from the tokens the Spec names: the ROM folder, saves and save states, the BIOS folders
and what each must hold, the preference files; the private binds file, with a key for each input, its label and the
binds it starts with; the build the release workflow assembles; and the input mode. The
generic readers that take a layout are bound here to the family's, LAYOUT.

A token that has gone or a line the readers can't read is a ScanError naming the file: nothing is guessed. Line
numbers go to `where`, for the report only.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from functools import partial

from reap.appdata import Alternative, BiosFile, Build, Condition, Facts, Input, Key, Mover, Place, Scan, key_item, place_item
from reap.errors import ScanError
from reap.scan.apps import android, kotlin
from reap.scan.apps.android import ANDROID, APP, Helper, Reader
from reap.scan.apps.cpp import find
from reap.scan.models import AXES, KEYCODES
from reap.scan.tree import Tree

# The tree melonDS-android and its forks share: the namespace stays me.magnum.melonds in both.
JAVA = "app/src/main/java/"
PKG = JAVA + "me/magnum/melonds/"
APP_CONFIG = "buildSrc/src/main/kotlin/AppConfig.kt"
GRADLE = "app/build.gradle.kts"
WORKFLOW = ".github/workflows/release.yaml"
SETTINGS = "settings.gradle.kts"
MAIN_SCREEN = "pref_main"
SCREEN_DIRS = ("app/src/gitHub/res/xml/", "app/src/main/res/xml/")  # a gitHub file replaces main's of the same name
ARRAYS = "app/src/main/res/values/arrays.xml"
STRINGS = "app/src/main/res/values/strings.xml"
THEME_STRINGS = "app/src/main/res/values/strings_theme.xml"
THEME_STRINGS_V29 = "app/src/main/res/values-v29/strings_theme.xml"  # wins: reap's devices are SDK 29 or later
REPOSITORY = PKG + "impl/SharedPreferencesSettingsRepository.kt"
APP_MODULE = PKG + "di/AppModule.kt"
GITHUB_MODULE = "app/src/gitHubProd/java/me/magnum/melonds/di/GitHubProdModule.kt"
UPDATES = "app/src/gitHubProd/java/me/magnum/melonds/github/repositories/GitHubProdUpdatesRepository.kt"
GITHUB_CONSTANTS = "app/src/gitHub/java/me/magnum/melonds/github/GitHubConstants.kt"
RA_AUTH = PKG + "common/retroachievements/AndroidRAUserAuthStore.kt"
RA_REPOSITORY = PKG + "impl/AndroidRetroAchievementsRepository.kt"
MIGRATOR = PKG + "migrations/Migrator.kt"
PICKER_CONTRACT = PKG + "common/contracts/DirectoryPickerContract.kt"
PERMISSIONS = PKG + "common/UriPermissionManager.kt"
PREFERENCE_HELPER = PKG + "ui/settings/PreferenceFragmentHelper.kt"
ROM_LIST = PKG + "ui/romlist/RomListViewModel.kt"
ROMS_REPOSITORY = PKG + "impl/FileSystemRomsRepository.kt"
SRAM = PKG + "impl/emulator/SramProvider.kt"
VERIFIER = PKG + "impl/FileSystemConfigurationDirectoryVerifier.kt"
BIOS_PICKER = PKG + "ui/settings/preferences/BiosDirectoryPickerPreference.kt"
INPUT_PROCESSOR = PKG + "ui/emulator/input/InputProcessor.kt"
BACKUP_MANAGER = PKG + "impl/SettingsBackupManager.kt"
CONTROLLER_CONFIGURATION = PKG + "domain/model/ControllerConfiguration.kt"
INPUT_CONFIG = PKG + "domain/model/InputConfig.kt"
INPUT_CONFIG_DTO = PKG + "impl/dtos/input/InputConfigDto.kt"
DEFAULT_BINDS = PKG + "impl/input/DefaultControllerConfigurationFactory.kt"
MELON_MODULE = PKG + "di/MelonModule.kt"
INPUT_SCREEN = PKG + "ui/inputsetup/ui/InputSetupScreen.kt"

LAYOUT = android.Layout(
    java=JAVA,
    main_screen=MAIN_SCREEN,
    screen_dirs=SCREEN_DIRS,
    arrays=ARRAYS,
    strings=STRINGS,
    values=(ARRAYS, STRINGS, THEME_STRINGS, THEME_STRINGS_V29),
    settings=SETTINGS,
)

# The generic readers that take a layout, bound to the family's: scan reads through these, and the tests call them.
screens = partial(android.screens, layout=LAYOUT)
screen_keys = partial(android.screen_keys, layout=LAYOUT)
custom_kind = partial(android.custom_kind, layout=LAYOUT)
Resources = partial(android.Resources, layout=LAYOUT)
sweep = partial(android.sweep, layout=LAYOUT)

# The key helpers melonDS-android and its forks define (Spec.helpers).
KNOWN_HELPERS = {
    "getEnumPreference": Helper("getString(key, default.name.lowercase())", "string"),
    "readScore": Helper("getLong(key, 0L)", "int", "0"),  # a Long read with an Int fallback the store migrates on read
}

BINDS = "controller_config.json"
BINDS_LINES = (
    (REPOSITORY, f'private const val CONTROLLER_CONFIG_FILE = "{BINDS}"', "the binds file's name"),
    (INPUT_CONFIG_DTO, '@SerialName("input") val input: Input,', "an input's name in the binds file"),
    (MELON_MODULE, "return DefaultControllerConfigurationFactory()", "the class with the default binds"),
    (CONTROLLER_CONFIGURATION, "inputMapper = configurableInput.map { input ->", "the inputs a map has"),
    (CONTROLLER_CONFIGURATION, "configList.firstOrNull { it.input == input } ?: InputConfig(input)", "an input the default binds leave out"),
    (INPUT_CONFIG, "val assignment: Assignment = Assignment.None,", "an input with no bind"),
    (INPUT_CONFIG, "val altAssignment: Assignment = Assignment.None,", "an input with no second bind"),
    (INPUT_SCREEN, 'text = getInputName(config.input) ?: "",', "the inputs' names on the screen"),
)
# How the repository reads the binds file, and what it takes where there is none.
BINDS_READ = (
    "private val controllerConfiguration by lazy {",
    "val initialConfiguration = try {",
    "val configFile = File(context.filesDir, CONTROLLER_CONFIG_FILE)",
    "configFile.inputStream().use {",
    "val loadedConfiguration = json.decodeFromStream<ControllerConfigurationDto>(it)",
    "loadedConfiguration.toControllerConfiguration()",
    "}",
    "} catch (_: Exception) {",
    "controllerConfigurationFactory.buildDefaultControllerConfiguration()",
    "}",
    "MutableStateFlow(initialConfiguration)",
    "}",
)

_INT_CONST = re.compile(r"\bconst val (\w+) = (\w+)\s*$", re.MULTILINE)
_APP_ID = re.compile(r'^\s*applicationId = "([^"]+)"\s*$')
_TARGET = re.compile(r"^\s*targetSdk = (?:AppConfig\.(\w+)|(\d+))\s*$")
_VERSION = re.compile(r'\bconst val versionName = "([^"]+)"')
_ASSEMBLE = re.compile(r":app:assemble(\w+)Release\b")
_RELEASED_BLOCK = re.compile(r'^\s*(?:create\("(?:gitHub|prod)"\)|getByName\("release"\)|release)\s*\{')  # gitHubProd's flavors and release type
_BIOS_BLOCK = re.compile(r"^\s*ConsoleType\.(\w+) -> mapOf\(\s*$")
_BIOS_ENTRY = re.compile(r'^\s*"([^"]+)" to this::(\w+),?\s*$')
_BIOS_FUNCTION = re.compile(r"^\s*(?:\w+ )*fun (\w+)\(")  # any function: a table function's body ends at the next one
_HEX_SIZE = re.compile(r"\b0x([0-9A-Fa-f]+)\.toLong\(\)")
_BIN_NAME = re.compile(r'"([\w.-]+\.bin)"')
_INPUT = re.compile(r"Input\.(\w+)")
_DEFAULTS = re.compile(r"\bfun buildDefaultControllerConfiguration\(\): ControllerConfiguration \{")
_KEY_BIND = re.compile(r"InputConfig\.Assignment\.Key\(null, KeyEvent\.KEYCODE_(\w+)\)")
_AXIS_BIND = re.compile(r"InputConfig\.Assignment\.Axis\(null, MotionEvent\.AXIS_(\w+), InputConfig\.Assignment\.Axis\.Direction\.(POSITIVE|NEGATIVE)\)")
_NAMES = re.compile(r"\bfun getInputName\(input: Input\): String\? \{\s*val resource = when \(input\) (\{)")
_NAME = re.compile(r"Input\.(\w+) -> R\.string\.(\w+)")


@dataclass(frozen=True)
class BiosPick:
    """Where one console's BIOS folder is picked. On a screen: a BiosDirectoryPickerPreference with app:consoleType,
    kept in `key` as a one-element string set the repository reads. Or in code: a picker `profile` (a fragment)
    launches and whose grant it persists, kept as a JSON profile's directoryUri in `profile_key`, which the
    repository reads. A commit is read in whichever shape it has, so a reviewed release still scans while the
    Spec also names the next release's shape."""

    console: str  # as the verifier names it: DS, DSi
    place: str  # bios_ds, bios_dsi
    key: str  # the screen shape's key
    profile: str | None = None  # the code shape's fragment
    profile_key: str | None = None  # the code shape's key

    def __post_init__(self) -> None:
        if (self.profile is None) != (self.profile_key is None):
            raise ValueError(f"{self.place}: a profile pick names its fragment and its key, or neither")


@dataclass(frozen=True, kw_only=True)
class Spec(android.Spec):
    """What one melonDS-family app's scanner tells the readers: the generic Spec, with the family's helpers by
    default, and the build, the named preferences files and the tokens the places rest on."""

    source: str  # the repository's clone URL
    flavor: str  # the Gradle variant the release workflow assembles
    named_files: tuple[tuple[str, str], ...]  # (Kotlin file, role): each holds one getSharedPreferences("<name>" or a const val of it, Context.MODE_PRIVATE); files that share a role open the same one
    saves_tokens: tuple[str, ...]  # every token getSaveFileDirectory(rom) and its helpers rest on, in REPOSITORY
    rom_branch: str  # the saves token after which the next line must return the ROM's own folder
    states_tokens: tuple[str, ...]  # the save-state rule's tokens in REPOSITORY; the first reads save_state_location
    rom_tokens: tuple[tuple[str, str], ...]  # (token, context) in ROMS_REPOSITORY: a ROM opened by URI, a scanned ROM
    sram_tokens: tuple[tuple[str, str], ...]  # (token, context) in SRAM: the save file's name
    grant_tokens: tuple[tuple[str, str, str], ...]  # (file, token, context): every pick persists its grant
    frontend_tokens: tuple[tuple[str, str, str], ...] = ()  # (file, token, context): how a fork finds a ROM a frontend launches, and where that ROM's saves go
    bios_places: tuple[BiosPick, ...]  # each console's BIOS folder: its place and where it is picked, on a screen or in code
    helpers: tuple[tuple[str, Helper], ...] = field(default_factory=lambda: tuple(KNOWN_HELPERS.items()))  # read from KNOWN_HELPERS when the Spec is made


def scan(spec: Spec, tree: Tree) -> Scan:
    if spec.markers:
        tree.fetch(tree.paths())  # the whole commit in one go, before its first read: a few megabytes
    read = tree.read
    where: dict[str, str] = {}
    app_config = read(APP_CONFIG).splitlines()
    build_, where["build"] = build(read(GRADLE).splitlines(), app_config, read(WORKFLOW).splitlines(), spec.flavor)
    version_, where["version"] = version(app_config)
    prefs = f"{build_.package}_preferences.xml"
    places: dict[str, Place] = {}
    files = {"default": prefs}
    android.default_preferences_file(read, APP_MODULE, prefs, places, where)
    for module, role in spec.named_files:
        name = android.named_preferences_file(read, module, places, where)
        if files.setdefault(role, name) != name:
            raise ScanError(f"{module}: opens {name}, not {files[role]}, which this scanner reads its calls for")
    resources = Resources(read)
    keys: list[Key] = []
    found, editors = screens(read, spec.row_classes)
    elements = screen_keys(read, found, resources, prefs, keys, where, spec.secrets, spec.row_classes)
    android.code_keys(read, spec, files, editors, {key.key[0]: key.type for key in keys}, keys, where)
    roms(read, spec, elements, prefs, places, where)
    saves_and_states(read, spec, elements, prefs, keys, places, where)
    bios(read, spec, elements, places, where)
    binds(read, resources, keys, places, where)
    if spec.markers:
        parsed = {code.path for code in spec.code_files} | set(editors)
        opened = ({module for module, _role in spec.named_files} | {APP_MODULE}) - parsed  # read for their opener only
        sweep(tree, spec, parsed, opened)
    input_, where["input"] = input_mode(read(INPUT_PROCESSOR).splitlines())
    return Scan(Facts(build_, version_, places, input_, tuple(keys)), where)


# --- places ------------------------------------------------------------------------------------------


def declared(elements: dict[str, tuple[str, ET.Element]], key: str) -> tuple[str, ET.Element]:
    if key not in elements:
        raise ScanError(f"{SCREEN_DIRS[-1]}: no screen declares {key}")
    return elements[key]


def roms(read: Reader, spec: Spec, elements: dict[str, tuple[str, ET.Element]], prefs: str, places: dict[str, Place], where: dict[str, str]) -> None:
    """The ROM folder: picked on the ROMs screen or from the ROM list, with the grant persisted. No default, no
    marker: the app writes nothing of its own into it."""
    path, element = declared(elements, "rom_search_dirs")
    if element.get(APP + "persistPermissions") != "true" or element.get(APP + "type") != "directory":
        raise ScanError(f"{path}: rom_search_dirs isn't a directory pick with persistPermissions")
    for token_path, token, context in spec.grant_tokens:
        find(read(token_path).splitlines(), token, token_path, context)
    find(read(REPOSITORY).splitlines(), 'preferences.getStringSet("rom_search_dirs", emptySet())', REPOSITORY, "the ROM folder's getter")  # at: none
    places["roms"] = Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
    where[place_item("roms")] = where[key_item(prefs, ("rom_search_dirs",))]


def saves_and_states(
    read: Reader, spec: Spec, elements: dict[str, tuple[str, ET.Element]], prefs: str, keys: list[Key], places: dict[str, Place], where: dict[str, str]
) -> None:
    """Saves go beside a ROM the app found under its ROM folder, else to Android/data/<pkg>/files/saves; a
    picked folder takes effect once use_rom_dir is off. Save states follow the saves folder unless the private
    save_state_location moves them."""
    repository = read(REPOSITORY).splitlines()
    for token in spec.saves_tokens:
        find(repository, token, REPOSITORY, "the saves rule")
    branch = find(repository, spec.rom_branch, REPOSITORY, "the saves rule")
    if branch == len(repository) or repository[branch].strip() != "getRomParentDirectory(rom)":
        raise ScanError(f"{REPOSITORY}:{branch + 1}: the saves rule's ROM branch no longer returns getRomParentDirectory(rom)")
    for token in spec.states_tokens:
        find(repository, token, REPOSITORY, "the states rule")
    roms_repository = read(ROMS_REPOSITORY).splitlines()
    for token, context in spec.rom_tokens:
        find(roms_repository, token, ROMS_REPOSITORY, context)
    for token_path, token, context in spec.frontend_tokens:
        find(read(token_path).splitlines(), token, token_path, context)
    sram = read(SRAM).splitlines()
    for token, context in spec.sram_tokens:
        find(sram, token, SRAM, context)
    path, element = declared(elements, "sram_dir")
    if element.get(APP + "persistPermissions") != "true" or element.get(APP + "type") != "directory":
        raise ScanError(f"{path}: sram_dir isn't a directory pick with persistPermissions")
    if element.get(ANDROID + "dependency") != "use_rom_dir":
        raise ScanError(f"{path}: sram_dir no longer depends on use_rom_dir")
    switch_path, switch = declared(elements, "use_rom_dir")
    if switch.get(ANDROID + "disableDependentsState") != "true":
        raise ScanError(f"{switch_path}: use_rom_dir no longer disables its dependents while on")
    location = next((key for key in keys if key.file == prefs and key.key == ("save_state_location",)), None)
    if location is None or location.default != "save_dir":
        raise ScanError(f"{REPOSITORY}: the states rule defaults to save_dir, but the screen's default is {location.default if location else None!r}")
    needs = (Condition(prefs, ("use_rom_dir",), "false"),)
    places["saves"] = Place(
        "folder",
        purpose="saves",
        at=(Alternative("beside_rom", when="in_roms"), Alternative("app_external", "saves")),
        moved_by=(Mover("picker", kept="grant", needs=needs),),
    )
    where[place_item("saves")] = f"{REPOSITORY}:{branch}"
    places["states"] = Place("folder", purpose="states", at=(Alternative("saves"),), moved_by=(Mover("preference", name="save_state_location"),))
    where[place_item("states")] = f"{REPOSITORY}:{find(repository, spec.states_tokens[0], REPOSITORY, 'the states rule')}"


def bios(read: Reader, spec: Spec, elements: dict[str, tuple[str, ET.Element]], places: dict[str, Place], where: dict[str, str]) -> None:
    """The BIOS folders, each picked, and the files each must hold, from the verifier's table. A file only one
    folder holds is that folder's marker. A folder is picked in one of two shapes (BiosPick): on a screen, a
    picker element with app:consoleType whose key the repository reads as a string set; or in code, a picker the
    profile fragment launches (DirectoryPickerContract) and whose grant it persists, the folder kept in a JSON
    profile string the repository reads. Either way the place is the same, picked and kept in the grant table. A
    pick in neither shape is a scanner problem naming the profile fragment, or the screens where the pick names none."""
    verifier = read(VERIFIER).splitlines()
    tables: dict[str, dict[str, str]] = {}  # console -> file name -> function
    rows: dict[str, int] = {}
    console = None
    for number, line in enumerate(verifier, 1):
        match = _BIOS_BLOCK.match(line)
        if match:
            console = match.group(1)
            tables[console] = {}
            rows[console] = number
            continue
        if console is None:
            continue
        entry = _BIOS_ENTRY.match(line)
        if entry:
            tables[console][entry.group(1)] = entry.group(2)
        elif line.strip() == ")":
            console = None
        elif line.strip():
            raise ScanError(f"{VERIFIER}:{number}: can't read this line of the {console} BIOS table")
    consoles = [pick.console for pick in spec.bios_places]
    if set(tables) != set(consoles):
        raise ScanError(f"{VERIFIER}: BIOS tables for {sorted(tables) or 'no console'}, not {' and '.join(consoles)}")
    holds = {console: tuple(BiosFile(name, sizes(verifier, function, name)) for name, function in table.items()) for console, table in tables.items()}
    pickers = {element.get(APP + "consoleType"): path for path, element in elements.values() if element.get(APP + "consoleType")}
    repository = read(REPOSITORY).splitlines()
    for pick in spec.bios_places:  # at: none
        if pick.console.lower() in pickers:  # the screen shape
            find(repository, f'preferences.getStringSet("{pick.key}", null)', REPOSITORY, f"the {pick.console} BIOS folder's getter")
        elif pick.profile is not None:  # the code shape: a profile's folder
            find(repository, f'preferences.getString("{pick.profile_key}", null)', REPOSITORY, f"the {pick.console} profiles' getter")
            fragment = read(pick.profile).splitlines()
            if not any("DirectoryPickerContract(" in line for line in fragment):
                raise ScanError(f"{pick.profile}: no screen picks the {pick.console} BIOS folder (app:consoleType), and this fragment doesn't launch its picker (DirectoryPickerContract)")
            if not any("persistDirectoryPermissions(uri" in line for line in fragment):
                raise ScanError(f"{pick.profile}: the {pick.console} profile picker doesn't persist its grant")
        else:
            raise ScanError(f"{SCREEN_DIRS[-1]}: no screen picks the {pick.console} BIOS folder (app:consoleType)")
        elsewhere = {entry.name for other, entries in holds.items() if other != pick.console for entry in entries}
        unique = [entry.name for entry in holds[pick.console] if entry.name not in elsewhere]
        places[pick.place] = Place(
            "folder", purpose="bios", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),), marker=unique[0] if len(unique) == 1 else None, holds=holds[pick.console]
        )
        where[place_item(pick.place)] = f"{VERIFIER}:{rows[pick.console]}"


def sizes(verifier: list[str], function: str, name: str) -> tuple[int, ...] | None:
    """The sizes a verifier function accepts for its file, or None where it only checks the file exists."""
    start = find(verifier, f"private fun {function}(configurationDir: DocumentFile)", VERIFIER, "the BIOS table")
    end = next((index for index in range(start, len(verifier)) if _BIOS_FUNCTION.match(verifier[index]) or verifier[index].startswith("}")), len(verifier))
    body = "\n".join(verifier[start:end])
    names = set(_BIN_NAME.findall(body))
    if names != {name}:
        raise ScanError(f"{VERIFIER}:{start}: {function} checks {sorted(names) or 'no file'}, not {name}")
    found = tuple(int(size, 16) for size in _HEX_SIZE.findall(body))
    if found:
        return found
    if "isFile" in body:
        return None
    raise ScanError(f"{VERIFIER}:{start}: {function} has no size rule and no isFile check")


# --- the binds ---------------------------------------------------------------------------------------


def binds(read: Reader, resources: android.Resources, keys: list[Key], places: dict[str, Place], where: dict[str, str]) -> None:
    """The private binds file, and a key for each input the app lets you bind, under the name its key mapping screen gives
    it. A key's default is the binds the input starts with (docs/topics/scanning.md, the `binding` type)."""
    where[place_item(BINDS)] = android.shown(read, BINDS_LINES)
    binds_read(read(REPOSITORY).splitlines())
    places[BINDS] = Place("file", format="melonds_binds", keys_from="own", at=(Alternative("private", f"files/{BINDS}"),))
    inputs = configurable_inputs(kotlin.code(read(CONTROLLER_CONFIGURATION), CONTROLLER_CONFIGURATION))
    defaults = default_binds(kotlin.code(read(DEFAULT_BINDS), DEFAULT_BINDS), inputs)
    names = input_names(kotlin.code(read(INPUT_SCREEN), INPUT_SCREEN), inputs)
    strings = read(STRINGS)
    for name, listed_at in inputs.items():
        default, bound_at = defaults.get(name, ("none", listed_at))
        text, named_at = names[name]
        keys.append(Key(BINDS, (name,), "binding", default, label=input_label(resources, strings, text)))
        where[key_item(BINDS, (name,))] = f"{bound_at}, {named_at}"


def binds_read(repository: list[str]) -> None:
    """The repository reads the binds file from the app's private folder, and takes the default binds where it can't."""
    start = next((index for index, line in enumerate(repository) if line.strip() == BINDS_READ[0]), None)
    if start is None:
        raise ScanError(f"{REPOSITORY}: how the binds are read no longer has the line {BINDS_READ[0]!r}")
    lines = ((number, line.strip()) for number, line in enumerate(repository[start:], start + 1) if line.strip())
    for expected, (number, line) in zip(BINDS_READ, lines):
        if line != expected:
            raise ScanError(f"{REPOSITORY}:{number}: the binds are read another way than this scanner knows: {line!r}, not {expected!r}")


def configurable_inputs(code: str) -> dict[str, str]:
    """Each input the app lets you bind, in its own order, with its `path:line`."""
    expression = kotlin.declared(code, "configurableInput", CONTROLLER_CONFIGURATION)
    items = kotlin.items(expression, CONTROLLER_CONFIGURATION)
    if not items:
        raise ScanError(f"{CONTROLLER_CONFIGURATION}: configurableInput isn't one list of inputs this scanner reads")
    found: dict[str, str] = {}
    for item, at in placed(items, code, code.index(expression), CONTROLLER_CONFIGURATION):
        name = _INPUT.fullmatch(item)
        if name is None:
            raise ScanError(f"{at}: configurableInput has an entry this scanner doesn't read: {item}")
        if name[1] in found:
            raise ScanError(f"{at}: configurableInput has {name[1]} twice")
        found[name[1]] = at
    return found


def default_binds(code: str, inputs: dict[str, str]) -> dict[str, tuple[str, str]]:
    """The binds the factory gives an input, in the stored scan's text, with their `path:line`. The function has to be the
    list and its return: anything more may change a bind."""
    found = [*_DEFAULTS.finditer(code)]
    expression = kotlin.declared(code, "inputList", DEFAULT_BINDS)
    items = kotlin.items(expression, DEFAULT_BINDS)
    if len(found) == 1 and items:
        body = code[found[0].end() : kotlin.close(code, found[0].end() - 1, DEFAULT_BINDS) - 1]
        if body.split() != ["val", "inputList", "=", *expression.split(), "return", "ControllerConfiguration(inputList)"]:
            items = None
    if len(found) != 1 or not items:
        raise ScanError(f"{DEFAULT_BINDS}: buildDefaultControllerConfiguration isn't one list of binds this scanner reads")
    given: dict[str, tuple[str, str]] = {}
    for item, at in placed(items, code, code.index(expression), DEFAULT_BINDS):
        parts = kotlin.items(item, DEFAULT_BINDS, "InputConfig") or []
        name = _INPUT.fullmatch(parts[0]) if len(parts) in (2, 3) else None  # the input, and one bind or two
        if name is None:
            raise ScanError(f"{at}: the default binds have an entry this scanner doesn't read: {item}")
        if name[1] not in inputs:
            raise ScanError(f"{at}: the default binds have {name[1]}, which configurableInput doesn't")
        if name[1] in given:
            raise ScanError(f"{at}: the default binds have {name[1]} twice")
        given[name[1]] = (",".join(bind(part, at, name[1]) for part in parts[1:]), at)
    return given


def bind(expression: str, at: str, name: str) -> str:
    """One bind, from any pad: a keycode's number, `97`, or an axis's with its way, `15-`."""
    if (key := _KEY_BIND.fullmatch(expression)) and key[1] in KEYCODES:
        return str(KEYCODES[key[1]])
    if (axis := _AXIS_BIND.fullmatch(expression)) and axis[1] in AXES:
        return f"{AXES[axis[1]]}{'+' if axis[2] == 'POSITIVE' else '-'}"
    if key or axis:
        raise ScanError(f"{at}: {name}'s default is {(key or axis)[1]}, whose number this scanner doesn't know")
    raise ScanError(f"{at}: {name}'s default is a bind this scanner doesn't read: {expression}")


def input_names(code: str, inputs: dict[str, str]) -> dict[str, tuple[str, str]]:
    """The name of the text the key mapping screen shows for each input, with its `path:line`."""
    found = [*_NAMES.finditer(code)]
    end = kotlin.close(code, found[0].start(1), INPUT_SCREEN) if len(found) == 1 else 0
    if not end or not re.match(r"\s*return stringResource\(resource\)\s*\}", code[end:]):
        raise ScanError(f"{INPUT_SCREEN}: getInputName isn't one list of names this scanner reads")
    names: dict[str, tuple[str, str]] = {}
    first = kotlin.line(code, found[0].start(1))
    for number, line in enumerate(code[found[0].end(1) : end - 1].split("\n"), first):
        line, at = line.strip(), f"{INPUT_SCREEN}:{number}"
        if not line or line == "else -> return null":
            continue
        entry = _NAME.fullmatch(line)
        if entry is None:
            raise ScanError(f"{at}: getInputName has a line this scanner doesn't read: {line}")
        if entry[1] in names:
            raise ScanError(f"{at}: getInputName has {entry[1]} twice")
        names[entry[1]] = (entry[2], at)
    if missing := [name for name in inputs if name not in names]:
        raise ScanError(f"{INPUT_SCREEN}: getInputName has nothing for {', '.join(missing)}")
    return names


def input_label(resources: android.Resources, strings: str, name: str) -> str:
    """The text `name` as the screen shows it. One that is another's name (`@string/reset`) shows that other one."""
    followed = {name}
    while (text := resources.string(f"@string/{name}", INPUT_SCREEN)).startswith("@string/"):
        name = text.removeprefix("@string/")
        if name in followed:
            raise ScanError(f"{STRINGS}: {name} names itself")
        followed.add(name)
    return android.shown_text(resources, strings, name, INPUT_SCREEN)


def placed(items: list[str], code: str, start: int, path: str) -> list[tuple[str, str]]:
    """Each item of a list that starts at `start`, with its `path:line`."""
    found = []
    for item in items:
        start = code.index(item, start)
        found.append((item, f"{path}:{kotlin.line(code, start)}"))
        start += len(item)
    return found


# --- build, version, input ---------------------------------------------------------------------


def int_constant(app_config: list[str], name: str) -> int:
    found = dict(_INT_CONST.findall("\n".join(app_config)))
    seen: set[str] = set()
    while name in found and name not in seen:
        seen.add(name)
        name = found[name]
    if android._INT.match(name):
        return int(name)
    raise ScanError(f"{APP_CONFIG}: can't resolve {name} to a number")


def build(gradle: list[str], app_config: list[str], workflow: list[str], flavor: str) -> tuple[Build, str]:
    """The package and target SDK from defaultConfig, and the variant the release workflow assembles, which
    adds no applicationIdSuffix."""
    start = find(gradle, "defaultConfig {", GRADLE, "the Android build")
    package = target = number = None
    for index in range(start, len(gradle)):
        line = gradle[index]
        if line.startswith("    }"):
            break
        if (match := _APP_ID.match(line)) and package is None:
            package, number = match.group(1), index + 1
        if match := _TARGET.match(line):
            target = int(match.group(2)) if match.group(2) else int_constant(app_config, match.group(1))
    if package is None or target is None:
        raise ScanError(f"{GRADLE}: defaultConfig has no applicationId or no targetSdk")
    variants = [match.group(1)[0].lower() + match.group(1)[1:] for line in workflow if (match := _ASSEMBLE.search(line))]
    if not variants:
        raise ScanError(f"{WORKFLOW}: no :app:assemble<Variant>Release step")
    if flavor not in variants:  # the workflow's Play Store job assembles playStoreProd too
        raise ScanError(f"{WORKFLOW}: the release is built from {', '.join(variants)}, not {flavor}")
    find(workflow, f"apk/{flavor}/release/", WORKFLOW, "the release asset")
    for created in ("gitHub", "prod"):
        find(gradle, f'create("{created}")', GRADLE, "the product flavors")
    for index, line in enumerate(gradle):
        if _RELEASED_BLOCK.match(line):
            no_suffix(gradle, index)
    return Build(package, flavor, target), f"{GRADLE}:{number}"


def no_suffix(gradle: list[str], start: int) -> None:
    """A block of the released variant, from its opening line to the brace that closes it, adds no
    applicationIdSuffix: the package, and the preferences file named after it, are applicationId's."""
    depth = 0
    for index in range(start, len(gradle)):
        if "applicationIdSuffix" in gradle[index]:
            raise ScanError(f"{GRADLE}:{index + 1}: the released variant has an applicationIdSuffix, so the package isn't applicationId")
        depth += gradle[index].count("{") - gradle[index].count("}")
        if depth <= 0:
            return


def version(app_config: list[str]) -> tuple[str, str]:
    for number, line in enumerate(app_config, 1):
        match = _VERSION.search(line)
        if match:
            return match.group(1), f"{APP_CONFIG}:{number}"
    raise ScanError(f"{APP_CONFIG}: no versionName")


def input_mode(processor: list[str]) -> tuple[Input, str]:
    """A bind matches by keycode from any pad; nothing holds a modifier."""
    line = find(processor, "controllerConfiguration.keyToInput(keyEvent.keyCode)", INPUT_PROCESSOR, "the key handler")
    return Input("by_keycode", None), f"{INPUT_PROCESSOR}:{line}"
