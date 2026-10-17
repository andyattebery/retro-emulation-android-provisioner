# WatermelonDS Scanner Implementation Plan

> **How to run this plan:** use superpowers:subagent-driven-development, with one fresh Opus subagent per
> task, on branch `watermelonds-scanner` created from `main` in a worktree (superpowers:using-git-worktrees),
> with a read-only pre-flight subagent applying Tasks 1–3's code in a scratch copy before Task 1, as the melonDS
> plan was run (`tasks/2026-10-16-melonds-scanner-run.md` has the mechanics a worktree session needs: the SDD
> workspace and briefs made by hand, one plain command per call, task files added by name). Steps use checkbox
> (`- [ ]`) syntax for tracking.
>
> - **Tasks 1 and 4 need the network:** Task 1 checks that melonDS still reproduces with `reap-scan apps scan
>   melonds --reviewed` (a fetch into the worktree's own cache), and Task 4 resolves the pack's pick and scans
>   WatermelonDS's source from GitHub. Tasks 2 and 3 run on made-up trees only.
> - **The pre-flight's offline runs** use two clones the research left in scratch areas, both read-only: melonDS
>   `2.0.1` at `…/f8ade4b3-5759-4f57-8289-30cce31a0062/scratchpad/melonds/src/melonDS-android/` and WatermelonDS
>   `0.8.0.rc2` at `…/c8f1a7df-622a-499d-aa26-24af8723b12d/scratchpad/watermelonds/src/WatermelonDS/` (both under
>   `/private/tmp/claude-501/-Users-andy-Projects-retro-emulation-android-provisioner/`; if either is gone, clone
>   shallow at the tag: `https://github.com/rafaelvcaetano/melonDS-android.git` at `2.0.1`,
>   `https://github.com/SapphireRhodonite/WatermelonDS.git` at `0.8.0.rc2`).
> - **Before the worktree is removed,** copy every file in its `tasks/` and `plans/` that isn't committed on the
>   branch to the main checkout, then ask the user before removing it.
> - **Each implementer adds its own task file** (`tasks/2026-10-16-watermelonds-scanner-task-<N>-<slug>.md`) to its
>   commit by name, never `tasks/` as a whole (the controller's untracked run notes live there).
>
> Run 2026-10-16 on branch `watermelonds-scanner`; the readers' code differs from the blocks below where the reviews
> hardened them (the `_FUN` pattern, `_body_end`, `_route`, `_PREFS_NAME`, the row-class guard, the skipped-body and
> helper checks): the record is `tasks/2026-10-16-watermelonds-scanner-run.md` and the task files.

**Decided:** 2026-10-16, from `plans/2026-10-16-watermelonds-scanner-design.md` (the user: "your recommendations
for all of them are fine": a shared `reap.scan.apps.android` module lifted from melonDS's scanner; the release rule
is the pack's GitHub pick; the receiver and the mirror are recorded, not stored; 128 keys; five secrets; no per-ROM,
DLDI or shader place; `roms` keeps melonDS's shape plus a writing.md rule; `gitHubProd`; check 8 first), after the
research in `tasks/2026-10-16-watermelonds-research.md` (WatermelonDS `0.8.0.rc2`, commit `6f716d78`).

**Goal:** Store WatermelonDS's facts: its 128 keys in four private SharedPreferences files and its nine places (the
picked ROM folders, saves beside scanned ROMs with the `Android/data` fallback and the switch-then-pick mover, save
states following saves, the two picked BIOS folders with the files each must hold, and the four preference files),
read by a deterministic scanner that shares its readers with melonDS's, at the release the pack installs.

**Architecture:**
- **`reap.scan.apps.android` (layer 3, new):** the Kotlin and Android-XML readers melonDS's scanner wrote, lifted
  out and generic over a `Spec` (the app's source, flavor, named preference files, code files, tokens, BIOS places,
  secrets): screen discovery, resources, element typing with custom classes, code keys read per call, the default
  and named preference files, the ROM, saves, states and BIOS places, build, version, input. Task 1 moves the code
  with melonDS reproducing byte for byte; Task 2 teaches it the fork's shapes (a multi-line constructor, a list
  whose entries are set in code, `android:persistent="false"`, a Kotlin `L` suffix, a getter split over lines, a
  constant named through a class, a class holding two preference files routed by receiver, functions whose keys
  come from data, a key helper read at its call sites, a preference file named by a constant), each quiet on
  melonDS.
- **`reap.scan.release.pack_release`:** the release the pack's entry resolves to, as Obtainium would pick it
  (`reap.pack.fetch.fetch_pack` for the pack, `reap.pack.github.resolve_github` for the pick), at its tag's commit.
- **`reap.scan.apps.melonds` (shrinks):** its constants and `Spec`; `reap.scan.apps.watermelonds` (new): the fork's
  constants, token variants, extra files and `Spec`, its `newest` through `pack_release`.
- **WatermelonDS's stored scan and mapping,** from the real source, compared with melonDS's 60 keys in the task file.
- **No schema change:** `format` stays 5; nothing is re-accepted.

**Tech Stack:** Python ≥3.11, PyYAML, the `git` executable (maintainers only), pytest.

**Spec:**
- `docs/spec.md` feature 13;
- the mechanism: `docs/topics/scanning.md` ("The stored scan", "Places", "Release rules", "Building or fixing a
  scanner");
- what the facts serve: `docs/topics/writing.md` ("Where a place is now", "Moving a place to your folder", "Hotkeys");
- the decisions: `plans/2026-10-16-watermelonds-scanner-design.md`; `plans/2026-10-13-app-configuration.md`, phase 3.

**Prerequisite:** `main` at or after `d6143b9` (melonDS merged; stored scans at `format` 5; suite 663 passed, 1
skipped on 3.13 and 3.11). Call that count **B** below. (`armsx-catalog` is still unmerged; if it merges first, B is
664.)

**Not in this plan:**
- a `format` bump: the four gaps in the design view are doc rules or deferred (the ROM set, the mirror, the
  receiver's commands, conditional markers);
- the receiver and the mirror as routes (recorded in Task 4's task file for phase 3's gate; device checks later);
- the per-ROM `<rom>.opts`, the DLDI SD folder, the shader root, `shader_compile_times.xml`;
- the DI-wiring pins deferred from the melonDS run (`MelonModule.kt`, `RAModule.kt`, `MigrationModule.kt`);
- devices.md check 8 (the Thor's second screen): a device step for the user.

## Global Constraints

- **Docs first** (project CLAUDE.md): every task keeps `docs/architecture.md` true for the code it adds; the
  release-rule change lands in `docs/topics/scanning.md` in the same commit as `reap.scan.release`. `docs/` states
  current facts only (memory `docs-reflect-current-state`): a superseded sentence is replaced, never annotated.
- **Layers** (`docs/architecture.md#layers`, enforced by `tests/test_architecture.py`): `reap.scan` is layer 3 and
  may import `reap.pack` (2), `reap.net`, `reap.appdata` (1) and `reap.errors` (0); modules inside `reap.scan.apps`
  may import each other; no unit imports `reap.scan`.
- **melonDS reproduces byte for byte** after every task: `uv run python -m reap.scan apps scan melonds --reviewed`
  prints `melonds 2.0.1: reproduces the stored scan`, and `tests/test_scan_melonds.py`'s 48 tests pass unchanged in
  substance (Task 1 changes only where its fixtures live). A lift that changes one byte of `melonds.scan.json` is a
  scanner bug, never a reason to re-accept.
- **Closed schema, `format` 5:** nothing in `reap.appdata` changes. A key's type is one of `bool`, `int`, `string`,
  `enum`, `picker_uri` here; a Java `long` is `int`; a list value is a string even when numeric; a picked folder or
  file is `picker_uri` with no default; a code-only key is `string` even where the code reads it into an enum.
- **A key's default** is the screen's `android:defaultValue` where the screen gives one, else the code's literal
  where the code gives one (a `getEnumPreference("key", Enum.CONST)` call's default is `const` lower-cased, what the
  helper passes to `getString`), else none. A computed default (`Build.SUPPORTED_64_BIT_ABIS…`, a first-start write)
  is not a default.
- **Never a key missed silently** (the melonDS plan's Review Focus 3, kept): every getter or setter call the
  scanner sees is read or is a scanner problem; a function whose keys come from data is skipped only by name, and a
  named function that doesn't exist is a scanner problem; a key helper is read at its call sites only if the scanner
  knows its shape.
- **Determinism:** the same commit gives byte-identical stored-scan text; lines end in LF on every OS.
- **No line numbers in the stored scan;** `where` is for the report only, with an entry for `build`, `version`,
  `input`, every place and every key.
- **No network in tests.** Scanner tests run on made-up trees; `pack_release`'s tests use `tests/fakenet.FakeWeb`
  and a tags fake; the GitHub releases API is reached only by Task 4's real run.
- **Python:** run the whole suite on both supported versions: `uv run pytest -q` and
  `uv run --isolated --python 3.11 pytest -q`.
- **Git:** work on branch `watermelonds-scanner`, not `main`. Each implementer subagent (Opus) commits its own work
  on that branch without asking. The user's standing words for this repo: "sub agents should commit on their own in
  this repo and don't prompt me". Quote them in each implementer's brief. Short messages, no trailers. Merging into
  `main`, pushing, or opening a PR needs the user's word, and "merge" means the merge only.

## Review Focus

1. **The lift changes a melonDS fact.** A shared reader that drifts by one default, label or token changes
   `melonds.scan.json` without anyone meaning to. Pinned by Task 1's Step 7 (the offline scan of the `2.0.1` clone
   is byte-identical to the stored scan) and Step 8 (`scan melonds --reviewed` reproduces), and by every later
   task's `--reviewed` run.
2. **A skipped function hides a real key.** `skip` names functions whose keys come from data; a release that adds a
   literal-keyed write inside one would be missed. Tests in Task 2: `test_a_skipped_function_must_exist` (a name that
   isn't a function is a scanner problem) and `test_calls_outside_a_skipped_function_are_still_read`; Task 3's
   `test_the_mirrors_restore_is_skipped_by_name` checks the three names exist on the made-up tree.
3. **A key helper the scanner doesn't know.** A function taking `key: String` whose body reads a preference, other
   than `getEnumPreference`, means keys are read by names the scanner can't see. Test in Task 2:
   `test_an_unknown_key_helper_is_a_scanner_problem`; the known one's call sites in
   `test_an_enum_helper_call_is_read_with_its_lowercased_default`.
4. **The pack's pick changes shape.** The entry goes, or the pick isn't a tag in the repository: each must be a
   scanner problem naming the cause, never a scan of some other commit. The newest release having no APK, or GitHub
   marking it a prerelease, is a scanner problem only when the entry has no fallback: with `fallbackToOlderReleases`
   on (the real entry), the older release is the pack's pick and is scanned. Tests in Task 2:
   `test_pack_release_takes_the_entrys_github_pick`, `test_a_missing_pack_entry_is_a_scanner_problem`,
   `test_a_pick_that_isnt_a_tag_is_a_scanner_problem`.
5. **A two-file class routed wrong.** A getter or setter on a receiver the routing doesn't name would land a key in
   the wrong file, or a setter inside an `edit` block would take the wrong receiver. Tests in Task 2:
   `test_a_class_holding_two_preference_files_is_routed_by_receiver` and
   `test_an_unrouted_receiver_is_a_scanner_problem`; in Task 3, `test_the_github_state_file_holds_two_keys`.

---
### Task 1: Lift the shared readers into `reap.scan.apps.android`; melonDS reproduces byte for byte

**Files:**
- Create: `src/reap/scan/apps/android.py`
- Modify: `src/reap/scan/apps/melonds.py` (shrinks to its constants, `Spec`, `newest`, `is_secret`, `scan`)
- Create: `tests/melonds_tree.py` (the made-up melonDS tree, moved out of the test file so Task 3 can overlay it)
- Modify: `tests/test_scan_melonds.py` (imports the tree; tests unchanged)
- Modify: `docs/architecture.md` (the `scan/apps/` Modules row; the Testing seams `app source` row)
- Create: `tasks/2026-10-16-watermelonds-scanner-task-1-android-lift.md`

**Interfaces:**
- Produces, in `reap.scan.apps.android`:
  - the path constants both apps share: `JAVA`, `PKG`, `APP_CONFIG`, `GRADLE`, `WORKFLOW`, `MAIN_SCREEN`,
    `SCREEN_DIRS`, `ARRAYS`, `STRINGS`, `THEME_STRINGS`, `THEME_STRINGS_V29`, `REPOSITORY`, `APP_MODULE`,
    `GITHUB_MODULE`, `UPDATES`, `GITHUB_CONSTANTS`, `RA_AUTH`, `RA_REPOSITORY`, `MIGRATOR`, `PICKER_CONTRACT`,
    `PERMISSIONS`, `PREFERENCE_HELPER`, `ROM_LIST`, `ROMS_REPOSITORY`, `SRAM`, `VERIFIER`, `BIOS_PICKER`,
    `INPUT_PROCESSOR`, `ANDROID`, `APP`;
  - `CodeFile(path, role="default")`: a Kotlin file whose getter and setter calls name keys, and the role of the
    preferences file they write (`"default"`, or a role from `Spec.named_files`);
  - `Spec(source, flavor, named_files, code_files, constants_from, saves_tokens, rom_branch, states_tokens,
    rom_tokens, sram_tokens, grant_tokens, bios_places, secrets, row_classes=())` (fields below; `row_classes`
    names custom classes that show a row and store nothing, which Task 2 checks for a persist call);
  - `scan(spec, read) -> Scan`; the readers `Resources`, `screens`, `kind`, `custom_kind`, `screen_keys`,
    `constants`, `argument`, `literal`, `code_keys`, `default_preferences_file`, `named_preferences_file`, `roms`,
    `saves_and_states`, `bios`, `build`, `version`, `input_mode`, each with the signature in Step 3.
- Produces, in `reap.scan.apps.melonds`: the same module attributes the tests use (`SOURCE`, the path constants
  re-exported from `android`, `FLAVOR`, `SECRETS`, `SPEC`, `newest`, `is_secret`, `scan`).
- Produces, in `tests/melonds_tree.py`: `PREFS`, `GITHUB`, `XML`, `GITHUB_XML`, `FRAGMENTS`, `PREFERENCES`, every
  fixture text (`APP_CONFIG_KT` … `INPUT_PROCESSOR_KT`), `fragment()`, `FILES`, `SCREEN_KEYS`, `CODE_KEYS`,
  `GITHUB_KEYS`, exactly as they are in `tests/test_scan_melonds.py` today.
- Consumed by Task 2 (extends `android` and `CodeFile`), Task 3 (`watermelonds.py` builds a `Spec`; its tests overlay
  `tests/melonds_tree.FILES`) and Task 4 (unchanged CLI).

- [x] **Step 1: Move the made-up tree into `tests/melonds_tree.py`**

Create `tests/melonds_tree.py` with this head:

```python
"""The made-up melonDS-android tree the scanner tests read: every file melonDS's scanner names, in the shape of
the real source at 2.0.1. WatermelonDS's tests overlay it with the fork's files."""

from reap.scan.apps import melonds

```

then move, unchanged and in order, everything in `tests/test_scan_melonds.py` from the line `PREFS = "me.magnum.melonds_preferences.xml"`
through the line `GITHUB_KEYS = {"github_check_for_updates", "github_updates_last_check", "github_updates_skip_version"}`
(the six path constants, every fixture text, `fragment()`, `REWIND_FRAGMENT_KT`, `FILES`, `SCREEN_KEYS`,
`CODE_KEYS`, `GITHUB_KEYS`) into the new file after that head. Nothing in the moved text changes.

In `tests/test_scan_melonds.py`, replace the moved block with one import, placed after the existing imports:

```python
from tests.melonds_tree import (
    CODE_KEYS,
    FILES,
    FRAGMENTS,
    GITHUB,
    GITHUB_KEYS,
    GITHUB_XML,
    PREFERENCES,
    PREFS,
    SCREEN_KEYS,
    XML,
    fragment,
)
```

(`tests/` is a package; `tests/test_pack_fetch.py` already imports `from tests.fakenet import FakeWeb`.) The
helpers `tree`, `edit`, `without`, `key`, `names`, `Tags` and every test stay in the test file. If a test refers to
a fixture text by name (grep `_KT\b|_XML\b|^WORKFLOW|HEAD` in the tests; `NO_SCREEN_FRAGMENT_KT` and `mac_editor`
are defined among the tests and stay), add that name to the import list.

- [x] **Step 2: Run the melonDS tests to verify the move alone is clean**

Run: `uv run pytest -q tests/test_scan_melonds.py`
Expected: 48 passed. (This step moves fixtures only; the scanner is untouched so far.)

- [x] **Step 3: Write `src/reap/scan/apps/android.py`**

The code is `melonds.py`'s, made generic over a `Spec`. Every message a melonDS test matches is kept word for word.

```python
"""Readers for an Android app's preference screens and Kotlin settings code, shared by the scanners of
melonDS-android and its forks (docs/topics/scanning.md#building-or-fixing-a-scanner).

A scanner describes its app in a Spec (source, flavor, named preference files, code files, the tokens its places
rest on, its BIOS places, its secrets) and calls scan(spec, read). The readers find the preference screens from
pref_main.xml through the R.xml reference of each fragment an element opens (android:fragment or app:fragment) and
each ms_includedPrefScreen, a gitHub-flavor file replacing main's of the same name; type each element from its class
(Android's own, the master-switch library's, or a custom class read for its persist call or for the class it
extends); read the keys the code names, per getter or setter call, with their literal defaults; and read the
places from the tokens the Spec names: the ROM folder, saves and save states, the BIOS folders and what each must
hold, the preference files. A fragment that names no screen, opened from an element that stores its own key, is
that key's editor and is read as a code file if it makes a getter or setter call.

A token that has gone, an element the readers don't know, or a call they can't read is a ScanError naming the file:
nothing is guessed and nothing is dropped silently. Line numbers go to `where`, for the report only.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Callable

from reap.appdata import Alternative, BiosFile, Build, Condition, Facts, Input, Key, Mover, Place, Scan, key_item, place_item
from reap.errors import ScanError
from reap.scan.apps.cpp import find

Reader = Callable[[str], str]

# The tree melonDS-android and its forks share: the namespace stays me.magnum.melonds in both.
JAVA = "app/src/main/java/"
PKG = JAVA + "me/magnum/melonds/"
APP_CONFIG = "buildSrc/src/main/kotlin/AppConfig.kt"
GRADLE = "app/build.gradle.kts"
WORKFLOW = ".github/workflows/release.yaml"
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

ANDROID = "{http://schemas.android.com/apk/res/android}"
APP = "{http://schemas.android.com/apk/res-auto}"

# Android's own preference elements and what each stores; a custom class (a dotted tag) is read for its persist call.
_BUILT_IN = {"SwitchPreference": "bool", "ListPreference": "enum", "SeekBarPreference": "int", "EditTextPreference": "string"}
# A library switch, vendored under masterswitch/ (outside app/src/main/java, where custom classes are read).
_LIBRARY = {"com.smp.masterswitchpreference.MasterSwitchPreference": "bool"}
_ROW = "Preference"  # opens a screen or runs an action; stores nothing
_CONTAINERS = frozenset({"PreferenceScreen", "PreferenceCategory"})
_PERSISTS = (("persistStringSet(", "picker_uri"), ("persistInt(", "int"), ("persistString(", "string"), ("persistBoolean(", "bool"))
_PARENT = re.compile(r"^(?:open )?class \w+\(context: Context, attrs: AttributeSet\?\) : (\w+)\(context, attrs\)", re.MULTILINE)
_SCREEN_REF = re.compile(r"\bR\.xml\.(\w+)")
_GETTER = re.compile(r"\.get(String|Boolean|Int|Long|StringSet)\(\s*(?:\"(\w+)\"|([A-Za-z_]\w*))\s*,\s*(.*)$")
_SETTER = re.compile(r"\bput(String|Boolean|Int|Long|StringSet)\(\s*(?:\"(\w+)\"|([A-Za-z_]\w*))\s*,")
_CALL = re.compile(r"(?:\.get|\bput)(String|Boolean|Int|Long|StringSet|Float)\(")  # every getter or setter call
_STRING_CONST = re.compile(r'\bconst val (\w+) = "([^"]*)"')
_INT_CONST = re.compile(r"\bconst val (\w+) = (\w+)\s*$", re.MULTILINE)
_LITERAL = re.compile(r'^(?:"((?:[^"\\]|\\.)*)"|(true|false)|(-?\d+)|null|emptySet\(\))\s*\)')
_KINDS = {"String": "string", "Boolean": "bool", "Int": "int", "Long": "int", "StringSet": "picker_uri"}
_APP_ID = re.compile(r'^\s*applicationId = "([^"]+)"\s*$')
_TARGET = re.compile(r"^\s*targetSdk = (?:AppConfig\.(\w+)|(\d+))\s*$")
_VERSION = re.compile(r'\bconst val versionName = "([^"]+)"')
_ASSEMBLE = re.compile(r":app:assemble(\w+)Release\b")
_RELEASED_BLOCK = re.compile(r'^\s*(?:create\("(?:gitHub|prod)"\)|getByName\("release"\)|release)\s*\{')  # gitHubProd's flavors and release type
_PREFS_NAME = re.compile(r'getSharedPreferences\("([^"]+)", Context\.MODE_PRIVATE\)')
_BIOS_BLOCK = re.compile(r"^\s*ConsoleType\.(\w+) -> mapOf\(\s*$")
_BIOS_ENTRY = re.compile(r'^\s*"([^"]+)" to this::(\w+),?\s*$')
_BIOS_FUNCTION = re.compile(r"^\s*(?:\w+ )*fun (\w+)\(")  # any function: a table function's body ends at the next one
_HEX_SIZE = re.compile(r"\b0x([0-9A-Fa-f]+)\.toLong\(\)")
_BIN_NAME = re.compile(r'"([\w.-]+\.bin)"')
_INT = re.compile(r"^-?\d+$")


@dataclass(frozen=True)
class CodeFile:
    """A Kotlin file whose getter and setter calls name keys, and the role of the preferences file they write:
    "default" (the file named after the package) or a role from Spec.named_files."""

    path: str
    role: str = "default"


@dataclass(frozen=True)
class Spec:
    """What one app's scanner tells the shared readers."""

    source: str  # the repository's clone URL
    flavor: str  # the Gradle variant the release workflow assembles
    named_files: tuple[tuple[str, str], ...]  # (Kotlin file, role): each holds one getSharedPreferences("<name>", Context.MODE_PRIVATE)
    code_files: tuple[CodeFile, ...]  # the files whose calls name keys; each key's editor fragment is read too
    constants_from: tuple[tuple[str, str | None], ...]  # (file, qualifier): const vals every code file may name a key by; a qualifier prefixes them "Qualifier."
    saves_tokens: tuple[str, ...]  # every token getSaveFileDirectory(rom) and its helpers rest on, in REPOSITORY
    rom_branch: str  # the saves token after which the next line must return the ROM's own folder
    states_tokens: tuple[str, ...]  # the save-state rule's tokens in REPOSITORY; the first reads save_state_location
    rom_tokens: tuple[tuple[str, str], ...]  # (token, context) in ROMS_REPOSITORY: a ROM opened by URI, a scanned ROM
    sram_tokens: tuple[tuple[str, str], ...]  # (token, context) in SRAM: the save file's name
    grant_tokens: tuple[tuple[str, str, str], ...]  # (file, token, context): every pick persists its grant
    bios_places: tuple[tuple[str, str, str], ...]  # (console as the verifier names it, place name, the picked folder's key)
    secrets: frozenset[str]
    row_classes: tuple[str, ...] = ()  # custom classes (fully qualified) that show a row and store nothing; each is checked for a persist call


def scan(spec: Spec, read: Reader) -> Scan:
    where: dict[str, str] = {}
    app_config = read(APP_CONFIG).splitlines()
    build_, where["build"] = build(read(GRADLE).splitlines(), app_config, read(WORKFLOW).splitlines(), spec.flavor)
    version_, where["version"] = version(app_config)
    prefs = f"{build_.package}_preferences.xml"
    places: dict[str, Place] = {}
    files = {"default": prefs}
    default_preferences_file(read, prefs, places, where)
    for module, role in spec.named_files:
        files[role] = named_preferences_file(read, module, places, where)
    resources = Resources(read)
    keys: list[Key] = []
    found, editors = screens(read, spec.row_classes)
    elements = screen_keys(read, found, resources, prefs, keys, where, spec.secrets, spec.row_classes)
    code_keys(read, spec, files, editors, {key.key[0]: key.type for key in keys}, keys, where)
    roms(read, spec, elements, prefs, places, where)
    saves_and_states(read, spec, elements, prefs, keys, places, where)
    bios(read, spec, elements, places, where)
    input_, where["input"] = input_mode(read(INPUT_PROCESSOR).splitlines())
    return Scan(Facts(build_, version_, places, input_, tuple(keys)), where)


# --- reading the source ------------------------------------------------------------------------------


def xml(text: str, file: str) -> ET.Element:
    try:
        return ET.fromstring(text)
    except ET.ParseError as exc:
        raise ScanError(f"{file}: not well-formed XML ({exc})") from exc


def resource_text(value: str | None) -> str:
    """A resource string as Android shows it: the XML text with its escaped quotes unescaped."""
    return (value or "").strip().replace("\\'", "'").replace('\\"', '"')


class Resources:
    """The strings and string arrays the screens refer to. A later file's array replaces an earlier one's of
    the same name, so values-v29's three theme labels win over values' two."""

    def __init__(self, read: Reader) -> None:
        self.strings: dict[str, str] = {}
        self.arrays: dict[str, list[str]] = {}
        for path in (ARRAYS, STRINGS, THEME_STRINGS, THEME_STRINGS_V29):
            root = xml(read(path), path)
            for element in root.findall("string"):
                self.strings[element.get("name", "")] = resource_text(element.text)
            for element in root.findall("string-array"):
                self.arrays[element.get("name", "")] = [resource_text(item.text) for item in element.findall("item")]

    def string(self, ref: str, file: str) -> str:
        if not ref.startswith("@string/"):
            raise ScanError(f"{file}: {ref!r} isn't a @string reference")
        name = ref[len("@string/") :]
        if name not in self.strings:
            raise ScanError(f"{STRINGS}: no string {name}, which {file} refers to")
        return self.strings[name]

    def array(self, ref: str | None, file: str, key: str) -> list[str]:
        if ref is None or not ref.startswith("@array/"):
            raise ScanError(f"{file}: {key} has no @array reference for its entries")
        name = ref[len("@array/") :]
        if name not in self.arrays:
            raise ScanError(f"{ARRAYS}: no array {name}, which {file} refers to for {key}")
        return [self.string(item, file) if item.startswith("@string/") else item for item in self.arrays[name]]


# --- screens -----------------------------------------------------------------------------------------


def read_screen(read: Reader, name: str) -> tuple[str, str]:
    for folder in SCREEN_DIRS:
        path = f"{folder}{name}.xml"
        try:
            return path, read(path)
        except ScanError:
            continue
    raise ScanError(f"{SCREEN_DIRS[-1]}{name}.xml: no such screen")


def screens(read: Reader, rows: tuple[str, ...] = ()) -> tuple[dict[str, tuple[str, str]], list[str]]:
    """Every preference screen, from pref_main.xml through each fragment an element opens (android:fragment or
    app:fragment) and its R.xml reference, and each included screen: name -> (path, text). And the editors: a
    fragment that names no screen, opened from an element that stores its own key, is that key's editor, read as
    a code file, if it makes at least one getter or setter call. Any other fragment that names no screen is a
    scanner problem, unless the element that names it also includes a screen (a master switch's fragment shows
    the included screen)."""
    found: dict[str, tuple[str, str]] = {}
    editors: list[str] = []
    pending = [MAIN_SCREEN]
    while pending:
        name = pending.pop(0)
        if name in found:
            continue
        path, text = read_screen(read, name)
        found[name] = (path, text)
        for element in xml(text, path).iter():
            included = element.get(APP + "ms_includedPrefScreen")
            if included is not None:
                if not included.startswith("xml/"):
                    raise ScanError(f"{path}: ms_includedPrefScreen {included!r} isn't xml/<screen>")
                pending.append(included[len("xml/") :])
            fragment = element.get(ANDROID + "fragment") or element.get(APP + "fragment")
            if fragment:
                fragment_path = JAVA + fragment.replace(".", "/") + ".kt"
                fragment_text = read(fragment_path)
                refs = _SCREEN_REF.findall(fragment_text)
                if not refs and included is None:
                    if not element.get(ANDROID + "key") or kind(element.tag, read, {}, path, rows) is None or not _CALL.search(fragment_text):
                        raise ScanError(f"{fragment_path}: {fragment} names no R.xml screen")
                    if fragment_path not in editors:
                        editors.append(fragment_path)
                pending.extend(refs)
    return found, editors


def kind(tag: str, read: Reader, custom: dict[str, str], file: str, rows: tuple[str, ...] = ()) -> str | None:
    """What a preference element stores: None for a plain row, a container, or a custom class the Spec lists as a
    row. Any other custom class is read for its persist call, or for the class it extends."""
    if tag in _CONTAINERS or tag == _ROW or tag in rows:
        return None
    if tag in _BUILT_IN:
        return _BUILT_IN[tag]
    if tag in _LIBRARY:
        return _LIBRARY[tag]
    if "." not in tag:
        raise ScanError(f"{file}: a {tag} element, which this scanner doesn't know")
    if tag not in custom:
        custom[tag] = custom_kind(tag, read, set(), file)
    return custom[tag]


def custom_kind(class_name: str, read: Reader, seen: set[str], screen: str) -> str:
    path = JAVA + class_name.replace(".", "/") + ".kt"
    text = read(path)
    for token, stored in _PERSISTS:
        if token in text:
            return stored
    match = _PARENT.search(text)
    parent = match.group(1) if match else None
    if parent in _BUILT_IN:
        return _BUILT_IN[parent]
    if parent is None or parent == _ROW or parent in seen:
        raise ScanError(f"{screen}: {class_name} ({path}) persists nothing this scanner knows")
    seen.add(parent)
    return custom_kind(class_name.rsplit(".", 1)[0] + "." + parent, read, seen, screen)


def screen_keys(
    read: Reader, found: dict[str, tuple[str, str]], resources: Resources, prefs: str, keys: list[Key], where: dict[str, str], secrets: frozenset[str], rows: tuple[str, ...] = ()
) -> dict[str, tuple[str, ET.Element]]:
    """Every key a screen declares, with its type, default, values, labels and title. Returns each key's file
    and element, for the places that read a screen's attributes."""
    elements: dict[str, tuple[str, ET.Element]] = {}
    custom: dict[str, str] = {}
    for path, text in found.values():
        lines = text.splitlines()
        for element in xml(text, path).iter():
            key = element.get(ANDROID + "key")
            stored = kind(element.tag, read, custom, path, rows)
            if stored is None:
                if element.tag == _ROW and element.get(ANDROID + "defaultValue") is not None:
                    raise ScanError(f"{path}: {key} is a plain Preference with a default, which this scanner can't type")
                continue
            if not key:
                raise ScanError(f"{path}: a {element.tag} has no android:key")
            if key in elements:
                raise ScanError(f"{path}: {key} is declared on two screens")
            number = find(lines, f'android:key="{key}"', path, "the screen")
            default = element.get(ANDROID + "defaultValue")
            title = element.get(ANDROID + "title")
            values = None
            if stored == "enum":
                entry_values = resources.array(element.get(ANDROID + "entryValues"), path, key)
                entries = resources.array(element.get(ANDROID + "entries"), path, key)
                if len(entry_values) != len(entries):
                    raise ScanError(f"{path}: {key} has {len(entry_values)} values and {len(entries)} labels")
                if default is not None and default not in entry_values:
                    raise ScanError(f"{path}: {key}'s default {default!r} isn't one of its values")
                values = tuple(zip(entry_values, entries))
            elif stored == "bool" and default not in (None, "true", "false"):
                raise ScanError(f"{path}: {key}'s default {default!r} isn't true or false")
            elif stored == "int" and default is not None and not _INT.match(default):
                raise ScanError(f"{path}: {key}'s default {default!r} isn't a whole number")
            elif stored == "picker_uri" and default is not None:
                raise ScanError(f"{path}: {key} is a pick, which has no default")
            label = resources.string(title, path) if title else None
            keys.append(Key(prefs, (key,), stored, default, values=values, label=label, secret=key in secrets))
            where[key_item(prefs, (key,))] = f"{path}:{number}"
            elements[key] = (path, element)
    if not elements:
        raise ScanError(f"{SCREEN_DIRS[-1]}: no screen declares a key")
    return elements


# --- keys the code names -------------------------------------------------------------------------------


def constants(text: str) -> dict[str, str]:
    return dict(_STRING_CONST.findall(text))


def argument(line: str, start: int) -> str:
    """A call's first argument: the text from its ( to the first top-level comma, or the rest of the line."""
    depth = 0
    for index in range(start, len(line)):
        char = line[index]
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        elif char == "," and depth == 0:
            return line[start:index].strip()
    return line[start:].strip()


def literal(rest: str) -> str | None:
    """A getter's default where it is a literal; None for null, an empty set, or a computed value. `rest` runs
    from the default to the end of the line, but only a literal closed by the call's own ) counts, so a later
    call on the line never becomes this one's default."""
    match = _LITERAL.match(rest.strip())
    if match is None:
        return None
    if match.group(1) is not None:
        return match.group(1).replace('\\"', '"')
    return match.group(2) or match.group(3)


def compatible(screen: str, code: str) -> bool:
    return screen == code or (screen == "enum" and code == "string")


def code_keys(read: Reader, spec: Spec, files: dict[str, str], editors: list[str], screen_kinds: dict[str, str], keys: list[Key], where: dict[str, str]) -> None:
    """The keys the code reads or writes by name, in the Spec's code files and each key's editor fragment (which
    writes the default file). Those no screen declares join the keys, with their type from the getter or setter
    and their first literal default; those a screen declares must agree with it in type. A screen key's default
    comes from the screen, or from the code's literal where the screen gives none. Every getter or setter call on
    a line is read on its own; one whose key isn't a string literal or a constant, or one for a Float, is a
    scanner problem."""
    prefs = files["default"]
    shared: dict[str, str] = {}
    for path, qualifier in spec.constants_from:
        for name, value in constants(read(path)).items():
            shared[f"{qualifier}.{name}" if qualifier else name] = value
    found: dict[tuple[str, str], list] = {}  # (file, key) -> [kind, default, where]
    sources = tuple((code.path, code.role) for code in spec.code_files) + tuple((editor, "default") for editor in editors)
    for path, role in sources:
        file = files[role]
        text = read(path)
        names = {**shared, **constants(text)}
        for number, line in enumerate(text.splitlines(), 1):
            for call in _CALL.finditer(line):
                if call.group(1) == "Float":
                    name = call.group(0).lstrip(".").rstrip("(")
                    raise ScanError(f"{path}:{number}: {name} names {argument(line, call.end())}, a Float key, which this scanner doesn't type")
                match = _GETTER.match(line, call.start()) or _SETTER.match(line, call.start())
                if match is None:
                    raise ScanError(f"{path}:{number}: the key is {argument(line, call.end())}, which isn't a string literal or constant this scanner reads")
                stored = _KINDS[match.group(1)]
                key = match.group(2) or names.get(match.group(3) or "")
                if key is None:
                    raise ScanError(f"{path}:{number}: the key is {match.group(3)}, which isn't a string literal or constant this scanner reads")
                default = literal(match.group(4)) if match.re is _GETTER else None
                if file == prefs and key in screen_kinds:
                    if not compatible(screen_kinds[key], stored):
                        raise ScanError(f"{path}:{number}: {key} is read as {stored}, but its screen stores {screen_kinds[key]}")
                    if default is not None:
                        fill_default(keys, prefs, key, default)
                    continue
                entry = found.setdefault((file, key), [stored, None, f"{path}:{number}"])
                if entry[0] != stored:
                    raise ScanError(f"{path}:{number}: {key} is read as {stored} and elsewhere as {entry[0]}")
                if entry[1] is None and default is not None:
                    entry[1] = default
    for (file, key), (stored, default, at) in found.items():
        keys.append(Key(file, (key,), stored, default, secret=key in spec.secrets))
        where[key_item(file, (key,))] = at


def fill_default(keys: list[Key], prefs: str, name: str, default: str) -> None:
    """A screen key with no android:defaultValue takes the code's literal (firmware_settings_colour's 0)."""
    for index, key in enumerate(keys):
        if key.file == prefs and key.key == (name,) and key.default is None and key.type != "picker_uri":
            keys[index] = Key(key.file, key.key, key.type, default, values=key.values, label=key.label, secret=key.secret)
            return


# --- places ------------------------------------------------------------------------------------------


def default_preferences_file(read: Reader, prefs: str, places: dict[str, Place], where: dict[str, str]) -> None:
    """The default SharedPreferences file, named after the package. Private: adb can't read or write it."""
    module = read(APP_MODULE).splitlines()
    line = find(module, "PreferenceManager.getDefaultSharedPreferences(context)", APP_MODULE, "the preferences provider")
    places[prefs] = Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{prefs}"),))
    where[place_item(prefs)] = f"{APP_MODULE}:{line}"


def named_preferences_file(read: Reader, module_path: str, places: dict[str, Place], where: dict[str, str]) -> str:
    """A second SharedPreferences file, named where a module opens it with getSharedPreferences. Returns its name."""
    for number, text in enumerate(read(module_path).splitlines(), 1):
        match = _PREFS_NAME.search(text)
        if match:
            name = f"{match.group(1)}.xml"
            places[name] = Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{name}"),))
            where[place_item(name)] = f"{module_path}:{number}"
            return name
    raise ScanError(f'{module_path}: no getSharedPreferences("…", Context.MODE_PRIVATE)')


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
    folder holds is that folder's marker."""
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
    consoles = [console for console, _place, _key in spec.bios_places]
    if set(tables) != set(consoles):
        raise ScanError(f"{VERIFIER}: BIOS tables for {sorted(tables) or 'no console'}, not {' and '.join(consoles)}")
    holds = {console: tuple(BiosFile(name, sizes(verifier, function, name)) for name, function in table.items()) for console, table in tables.items()}
    pickers = {element.get(APP + "consoleType"): path for path, element in elements.values() if element.get(APP + "consoleType")}
    repository = read(REPOSITORY).splitlines()
    for console, _place, key in spec.bios_places:  # at: none
        find(repository, f'preferences.getStringSet("{key}", null)', REPOSITORY, f"the {console} BIOS folder's getter")
    for console, place, _key in spec.bios_places:
        if console.lower() not in pickers:
            raise ScanError(f"{SCREEN_DIRS[-1]}: no screen picks the {console} BIOS folder (app:consoleType)")
        elsewhere = {entry.name for other, entries in holds.items() if other != console for entry in entries}
        unique = [entry.name for entry in holds[console] if entry.name not in elsewhere]
        places[place] = Place(
            "folder", purpose="bios", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),), marker=unique[0] if len(unique) == 1 else None, holds=holds[console]
        )
        where[place_item(place)] = f"{VERIFIER}:{rows[console]}"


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


# --- build, version, input ---------------------------------------------------------------------


def int_constant(app_config: list[str], name: str) -> int:
    found = dict(_INT_CONST.findall("\n".join(app_config)))
    seen: set[str] = set()
    while name in found and name not in seen:
        seen.add(name)
        name = found[name]
    if _INT.match(name):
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
```

- [x] **Step 4: Rewrite `src/reap/scan/apps/melonds.py`**

Replace the whole file with:

```python
"""melonDS's scanner: its keys and places, read from melonDS-android's source with the readers in
reap.scan.apps.android, which melonDS-android and its forks share.

At the release's commit it reads the preference screens from pref_main.xml; the settings repository, the
RetroAchievements store and repository, the migrator and the gitHubProd update repository for the keys no screen
declares; the saves, save-state and ROM-scan rules; the BIOS verifier; the picker and its persisted grant; the
input processor; and the build files. The tokens below are the facts the places rest on: one that has gone is a
ScanError (docs/topics/scanning.md#building-or-fixing-a-scanner). The private binds file controller_config.json
and the per-ROM rom_data.json are not places: no reap setting reaches them.
"""

from __future__ import annotations

from typing import Callable

from reap.appdata import Scan
from reap.scan.apps import android
from reap.scan.apps.android import (  # the tree melonDS shares with its forks; the tests name these through this module
    APP_CONFIG,
    APP_MODULE,
    ARRAYS,
    BIOS_PICKER,
    GITHUB_CONSTANTS,
    GITHUB_MODULE,
    GRADLE,
    INPUT_PROCESSOR,
    MIGRATOR,
    PERMISSIONS,
    PICKER_CONTRACT,
    PREFERENCE_HELPER,
    RA_AUTH,
    RA_REPOSITORY,
    REPOSITORY,
    ROM_LIST,
    ROMS_REPOSITORY,
    SRAM,
    STRINGS,
    THEME_STRINGS,
    THEME_STRINGS_V29,
    UPDATES,
    VERIFIER,
    WORKFLOW,
    CodeFile,
    Spec,
)
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, highest_tag

__all__ = [
    "APP_CONFIG", "APP_MODULE", "ARRAYS", "BIOS_PICKER", "GITHUB_CONSTANTS", "GITHUB_MODULE", "GRADLE", "INPUT_PROCESSOR",
    "MIGRATOR", "PERMISSIONS", "PICKER_CONTRACT", "PREFERENCE_HELPER", "RA_AUTH", "RA_REPOSITORY", "REPOSITORY", "ROM_LIST",
    "ROMS_REPOSITORY", "SRAM", "STRINGS", "THEME_STRINGS", "THEME_STRINGS_V29", "UPDATES", "VERIFIER", "WORKFLOW",
    "SOURCE", "FLAVOR", "SECRETS", "SPEC", "newest", "is_secret", "scan",
]

SOURCE = "https://github.com/rafaelvcaetano/melonDS-android.git"
FLAVOR = "gitHubProd"
SECRETS = frozenset({"ra_token", "ra_username", "firmware_settings_nickname"})

SPEC = Spec(
    source=SOURCE,
    flavor=FLAVOR,
    named_files=((GITHUB_MODULE, "github"),),
    code_files=(CodeFile(REPOSITORY), CodeFile(RA_AUTH), CodeFile(RA_REPOSITORY), CodeFile(MIGRATOR), CodeFile(UPDATES, "github")),
    constants_from=((GITHUB_CONSTANTS, None),),
    # The tokens the saves and states places rest on (docs/topics/scanning.md, melonDS's cases).
    saves_tokens=(
        'preferences.getBoolean("use_rom_dir", true)',
        'preferences.getStringSet("sram_dir", null)',
        "if (!saveNextToRomFile() && getSaveFileDirectory() != null) {",
        "if (rom.parentTreeUri != null) {",
        'File(externalFilesDir, "saves")',
        "uriHandler.getUriTreeDocument(rom.parentTreeUri)",  # getRomParentDirectory: the ROM's own folder
    ),
    rom_branch="if (rom.parentTreeUri != null) {",  # the next line must be the ROM branch's getRomParentDirectory(rom)
    states_tokens=(
        'preferences.getString("save_state_location", "save_dir")!!',
        "SaveStateLocation.SAVE_DIR -> getSaveFileDirectory(rom)",
        'File(context.getExternalFilesDir(null), "savestates")',
    ),
    rom_tokens=(("getRomFromUri(uri, null)", "a ROM opened by URI"), ("getRomFromUri(file.uri, directory.uri)", "a scanned ROM")),
    sram_tokens=(("replaceAfterLast('.', \"sav\"", "the save file's name"),),
    # Every pick goes through the picker and persists its grant: the readable copy of the pick (kept: grant).
    grant_tokens=(
        (PICKER_CONTRACT, "Intent.ACTION_OPEN_DOCUMENT_TREE", "the folder picker"),
        (PICKER_CONTRACT, "Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION", "the folder picker"),
        (PERMISSIONS, "takePersistableUriPermission(", "the grant"),
        (PREFERENCE_HELPER, "persistDirectoryPermissions(", "a screen's pick"),
        (ROM_LIST, "persistDirectoryPermissions(", "the ROM list's pick"),
        (ROM_LIST, "addRomSearchDirectory(", "the ROM list's pick"),
        (BIOS_PICKER, "persistPermissions = true", "the BIOS picker"),
    ),
    bios_places=(("DS", "bios_ds", "bios_dir"), ("DSi", "bios_dsi", "dsi_bios_dir")),
    secrets=SECRETS,
)


def newest(cache: GitCache) -> Release:
    """The highest N.N.N tag on GitHub; beta-N.N.N, alpha-N.N and nightly-release don't fit."""
    return highest_tag(cache, SOURCE, r"(\d+)\.(\d+)\.(\d+)")


def is_secret(name: str) -> bool:
    """The RetroAchievements token and user name, and the DS nickname other players see."""
    return name in SECRETS


def scan(read: Callable[[str], str]) -> Scan:
    return android.scan(SPEC, read)
```

`src/reap/scan/apps/__init__.py` doesn't change: `android` is a helper module like `cpp`, not a scanner, and
`SCANNERS` stays `{"retroarch": retroarch, "esde": esde, "ppsspp": ppsspp, "melonds": melonds}`.

- [x] **Step 5: Run the melonDS tests**

Run: `uv run pytest -q tests/test_scan_melonds.py tests/test_architecture.py`
Expected: 49 passed (48 + the architecture test: `android` is a module inside the `reap.scan` unit and imports only
`reap.appdata`, `reap.errors` and `reap.scan.apps.cpp`).

If a melonDS test fails, the lift changed a message or a fact: fix `android.py` to say what `melonds.py` said,
never the test.

- [x] **Step 6: Update `docs/architecture.md`**

The `scan/apps/` Modules row becomes:

``| `scan/apps/` | one scanner per app (`retroarch`, `esde`, `ppsspp`, `melonds`), registered in `SCANNERS`; `cpp` holds source-reading helpers: `find`, which `esde`, `ppsspp` and `android` use, and the C++ readers `esde` and `ppsspp` use; `android` holds the Kotlin and Android-XML readers melonDS-android and its forks share (preference screens, custom classes, code keys, the picked places, the BIOS verifier, the build), driven by each app's `Spec` | [scanning.md](topics/scanning.md#building-or-fixing-a-scanner) |``

In the Testing seams table, the `app source` row's last cell becomes:

``` `tests/test_scan_retroarch.py`, `tests/test_scan_esde.py`, `tests/test_scan_ppsspp.py` and `tests/test_scan_melonds.py`: `read` over a made-up source tree; melonDS's tree lives in `tests/melonds_tree.py`, which a fork's tests overlay ```

Run: `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`
Expected: pass.

- [x] **Step 7: Check that melonDS reproduces byte for byte, offline**

Write a script in your scratch folder (not in the repo), `melonds_offline.py`:

```python
"""Scan the melonDS 2.0.1 clone offline and compare the stored-scan text with the committed file."""

import sys
from pathlib import Path

from reap.appdata import Source, StoredScan, dump_stored
from reap.errors import ScanError
from reap.scan.apps import melonds

clone = Path(sys.argv[1])
stored = Path(sys.argv[2])


def read(path: str) -> str:
    file = clone / path
    if not file.is_file():
        raise ScanError(f"{path}: no such file")
    return file.read_text(encoding="utf-8")


scan = melonds.scan(read)
text = dump_stored(StoredScan("melonds", Source(melonds.SOURCE, "2.0.1", "5ec3648d68382dea9c17d6fbf02544e5c2c0afed"), scan.facts))
expected = stored.read_text(encoding="utf-8")
print(f"{len(scan.facts.keys)} keys in {len(scan.facts.places)} places; {'byte-identical' if text == expected else 'DIFFERENT'} ({len(text)} vs {len(expected)} bytes)")
sys.exit(0 if text == expected else 1)
```

Run, from the worktree root: `uv run python <scratch>/melonds_offline.py <melonDS 2.0.1 clone> src/reap/data/apps/melonds.scan.json`
(the clone is named in the plan header; the stored scan's `source.commit` is the full `5ec3648d68382dea9c17d6fbf02544e5c2c0afed`,
which the script passes so the `source` block matches too).
Expected: `60 keys in 7 places; byte-identical (13664 vs 13664 bytes)`, exit 0. Any difference is a lift bug: find
the reader that drifted and make it say what melonDS's did.

- [x] **Step 8: Check that melonDS reproduces through the CLI (network)**

Run: `uv run python -m reap.scan apps scan melonds --reviewed`
Expected: `melonds 2.0.1: reproduces the stored scan`, exit 0 (the first run fetches melonDS's commit into the
worktree's `var/sources/`).

- [x] **Step 9: Write your task file and run the whole suite on both Pythons**

Write `tasks/2026-10-16-watermelonds-scanner-task-1-android-lift.md` in the repo's task-file shape (see
`tasks/2026-10-15-melonds-scanner-task-2-scanner.md`; stamps from `date "+%Y-%m-%d %H:%M %Z"`), with Steps 7 and 8's
output lines.

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass; B passed, 1 skipped (no test added or removed).

- [x] **Step 10: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/scan/apps/android.py src/reap/scan/apps/melonds.py tests/melonds_tree.py tests/test_scan_melonds.py docs/architecture.md tasks/2026-10-16-watermelonds-scanner-task-1-android-lift.md
git commit -m "refactor: the Kotlin and Android-XML readers lifted out of melonDS's scanner into reap.scan.apps.android, driven by a Spec; melonDS reproduces byte for byte"
```
### Task 2: Teach the shared readers the fork's shapes, and add the pack's pick as a release rule

**Files:**
- Modify: `src/reap/scan/apps/android.py` (`CodeFile` gains `receivers` and `skip`; `_PARENT`, `_GETTER`,
  `_SETTER`, `_LITERAL`, `_PREFS_NAME`; `screen_keys`, `code_keys`, `named_preferences_file`; new `_FUN`,
  `_HELPER_CALL`, `KNOWN_HELPERS`)
- Modify: `src/reap/scan/release.py` (`pack_release`)
- Create: `tests/test_scan_android.py`
- Modify: `tests/test_scan_release.py` (the `pack_release` tests)
- Modify: `docs/topics/scanning.md` (the Release rules table's first row; the git-only sentence), `docs/architecture.md`
  (the `scan/gitcache.py, scan/release.py` row)
- Create: `tasks/2026-10-16-watermelonds-scanner-task-2-reader-shapes.md`

**Interfaces:**
- Consumes: Task 1's `android` module and `Spec`.
- Produces, in `reap.scan.apps.android`:
  - `CodeFile(path, role="default", receivers=None, skip=())`: `receivers` is a tuple of `(kotlin variable, role)`
    pairs for a class holding two preference files (a getter's receiver is the name before `.get…`; a setter's is
    the name before the nearest preceding `.edit`); `skip` names functions whose bodies take their keys from data
    and are not read;
  - `KNOWN_HELPERS = ("getEnumPreference",)`: a function taking `key: String` whose body reads a preference must be
    one of these; its calls `getEnumPreference("key", Enum.CONST)` are read as a `string` with default `const`
    lower-cased;
  - a custom class with a multi-line or `@JvmOverloads` constructor is typed from the class it extends; a custom
    class the Spec lists in `row_classes` stores nothing and must have no persist call; an element with
    `android:persistent="false"` stores nothing; a `ListPreference` with neither `entries` nor `entryValues`
    is a `string` with no values; a `-1L` literal is `-1`; a getter whose arguments continue on the next lines is
    read as one call; a key named `Class.CONST` resolves through `Spec.constants_from`'s qualifier; a preferences
    file named by a `const val` resolves.
  - Every extension is quiet on melonDS: `melonds.scan.json` stays byte-identical (Step 9).
- Produces, in `reap.scan.release`: `pack_release(cache, url, entry_id, http, pack_dir) -> Release`.
- Consumed by Task 3 (`watermelonds.py`'s `Spec` and `newest`).

- [x] **Step 1: Write the failing tests for the readers**

Create `tests/test_scan_android.py`:

```python
import pytest

from reap.appdata import Key, key_item, place_item
from reap.errors import ScanError
from reap.scan.apps import android
from reap.scan.apps.android import CodeFile, Spec

PREFS = "me.magnum.example_preferences.xml"
STATE = "preferences-github.xml"
PKG = android.PKG
SCREEN = "app/src/main/res/xml/pref_one.xml"
HEAD = """\
<?xml version="1.0" encoding="utf-8"?>
<PreferenceScreen
        xmlns:android="http://schemas.android.com/apk/res/android"
        xmlns:app="http://schemas.android.com/apk/res-auto">
"""
RESOURCES = {
    android.ARRAYS: '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <string-array name="mode_values">\n        <item>off</item>\n        <item>auto</item>\n    </string-array>\n</resources>\n',
    android.STRINGS: '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <string name="preset">Shader preset</string>\n    <string name="flag">Flag</string>\n    <string name="mode">Mode</string>\n    <string-array name="mode_options">\n        <item>Off</item>\n        <item>Auto</item>\n    </string-array>\n</resources>\n',
    android.THEME_STRINGS: '<?xml version="1.0" encoding="utf-8"?>\n<resources />\n',
    android.THEME_STRINGS_V29: '<?xml version="1.0" encoding="utf-8"?>\n<resources />\n',
}


def tree(files):
    def read(path):
        if path not in files:
            raise ScanError(f"{path}: no such file")
        return files[path]

    return read


def spec(code_files=(), constants_from=(), secrets=frozenset(), row_classes=()):
    """A Spec with only what code_keys reads; the place tokens are empty because these tests never reach them."""
    return Spec(
        source="https://example.invalid/app.git",
        flavor="gitHubProd",
        named_files=(),
        code_files=tuple(code_files),
        constants_from=tuple(constants_from),
        saves_tokens=(),
        rom_branch="",
        states_tokens=(),
        rom_tokens=(),
        sram_tokens=(),
        grant_tokens=(),
        bios_places=(),
        secrets=secrets,
        row_classes=tuple(row_classes),
    )


def code_keys(files, code_files, constants_from=(), screen_kinds=None, editors=()):
    keys, where = [], {}
    android.code_keys(tree(files), spec(code_files, constants_from), {"default": PREFS, "github": STATE}, list(editors), screen_kinds or {}, keys, where)
    return keys, where


def screen_keys(screen_text, extra_files=None, rows=()):
    files = {SCREEN: HEAD + screen_text, **RESOURCES, **(extra_files or {})}
    read = tree(files)
    keys, where = [], {}
    elements = android.screen_keys(read, {"pref_one": (SCREEN, files[SCREEN])}, android.Resources(read), PREFS, keys, where, frozenset(), tuple(rows))
    return keys, elements


# --- custom classes and screens -------------------------------------------------------------------------


def test_a_custom_class_with_a_multiline_constructor_is_read_for_its_parent():
    locked = PKG + "ui/settings/preferences/InGameLockedListPreference.kt"
    files = {
        locked: """\
package me.magnum.melonds.ui.settings.preferences

class InGameLockedListPreference @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null,
    defStyleAttr: Int = androidx.preference.R.attr.dialogPreferenceStyle,
) : ListPreference(context, attrs, defStyleAttr) {
    var isInGameLocked: Boolean = false
}
""",
    }
    assert android.custom_kind("me.magnum.melonds.ui.settings.preferences.InGameLockedListPreference", tree(files), set(), SCREEN) == "enum"
    files[locked] = files[locked].replace(") : ListPreference(context, attrs, defStyleAttr) {", ") : Preference(context, attrs) {")
    with pytest.raises(ScanError, match=r"pref_one\.xml: .*InGameLockedListPreference .*persists nothing this scanner knows"):
        android.custom_kind("me.magnum.melonds.ui.settings.preferences.InGameLockedListPreference", tree(files), set(), SCREEN)


LOCKED_ROW = PKG + "ui/settings/preferences/InGameLockedPreference.kt"
LOCKED_ROW_KT = """\
package me.magnum.melonds.ui.settings.preferences

class InGameLockedPreference @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null,
) : Preference(context, attrs) {
    var isInGameLocked: Boolean = false
}
"""
LOCKED_ROW_SCREEN = """\
    <me.magnum.melonds.ui.settings.preferences.InGameLockedPreference
            android:key="input_key_mapping"
            android:title="@string/flag" />
    <SwitchPreference
            android:key="kept"
            android:title="@string/flag"
            android:defaultValue="true" />
</PreferenceScreen>
"""


def test_a_listed_row_class_stores_nothing_unless_it_persists():
    keys, elements = screen_keys(LOCKED_ROW_SCREEN, {LOCKED_ROW: LOCKED_ROW_KT}, rows=("me.magnum.melonds.ui.settings.preferences.InGameLockedPreference",))
    assert [key.key for key in keys] == [("kept",)] and "input_key_mapping" not in elements
    with pytest.raises(ScanError, match=r"pref_one\.xml: .*InGameLockedPreference .*persists nothing this scanner knows"):
        screen_keys(LOCKED_ROW_SCREEN, {LOCKED_ROW: LOCKED_ROW_KT})
    persisting = LOCKED_ROW_KT.replace("    var isInGameLocked: Boolean = false\n", "    override fun onClick() {\n        persistBoolean(true)\n    }\n")
    with pytest.raises(ScanError, match=r"pref_one\.xml: .*InGameLockedPreference is listed as a row that stores nothing, but it persists a value"):
        screen_keys(LOCKED_ROW_SCREEN, {LOCKED_ROW: persisting}, rows=("me.magnum.melonds.ui.settings.preferences.InGameLockedPreference",))


def test_a_non_persistent_element_stores_nothing():
    keys, elements = screen_keys("""\
    <SwitchPreference
            android:key="flag"
            android:title="@string/flag"
            android:persistent="false" />
    <SwitchPreference
            android:key="kept"
            android:title="@string/flag"
            android:defaultValue="true" />
</PreferenceScreen>
""")
    assert [key.key for key in keys] == [("kept",)] and "flag" not in elements
    with pytest.raises(ScanError, match=r"pref_one\.xml: flag isn't persistent but has a default"):
        screen_keys("""\
    <SwitchPreference
            android:key="flag"
            android:title="@string/flag"
            android:persistent="false"
            android:defaultValue="true" />
</PreferenceScreen>
""")


def test_a_list_whose_entries_are_set_in_code_is_a_string():
    keys, _elements = screen_keys("""\
    <ListPreference
            android:key="preset"
            android:title="@string/preset" />
    <ListPreference
            android:key="mode"
            android:title="@string/mode"
            android:entries="@array/mode_options"
            android:entryValues="@array/mode_values"
            android:defaultValue="auto" />
</PreferenceScreen>
""")
    assert keys[0] == Key(PREFS, ("preset",), "string", label="Shader preset")
    assert keys[1].type == "enum" and keys[1].values == (("off", "Off"), ("auto", "Auto"))
    with pytest.raises(ScanError, match="preset has no @array reference for its entries"):
        screen_keys("""\
    <ListPreference
            android:key="preset"
            android:title="@string/preset"
            android:entryValues="@array/mode_values" />
</PreferenceScreen>
""")


# --- code keys -------------------------------------------------------------------------------------------


def test_a_long_literal_drops_its_suffix():
    assert android.literal("0L)") == "0"
    assert android.literal("-1L),") == "-1"
    assert android.literal("7)") == "7"
    assert android.literal('"x")') == "x"
    assert android.literal("System.currentTimeMillis())") is None


LIB = PKG + "impl/ShaderLibrary.kt"
LIB_KT = """\
package me.magnum.melonds.impl

class ShaderLibrary(private val preferences: SharedPreferences) {
    companion object {
        const val KEY_LIBRARY_VERSION = "video_shader_library_version"
    }

    private fun record() {
        preferences.edit().putLong(KEY_LIBRARY_VERSION, System.currentTimeMillis()).apply()
    }
}
"""
REPO = PKG + "impl/Repository.kt"


def test_a_constant_named_through_a_class_resolves():
    files = {
        LIB: LIB_KT,
        REPO: """\
package me.magnum.melonds.impl

class Repository(private val preferences: SharedPreferences) {
    private fun libraryVersion(): Long {
        return preferences.getLong(ShaderLibrary.KEY_LIBRARY_VERSION, 0L)
    }
}
""",
    }
    keys, where = code_keys(files, (CodeFile(REPO), CodeFile(LIB)), constants_from=((LIB, "ShaderLibrary"),))
    assert keys == [Key(PREFS, ("video_shader_library_version",), "int", "0")]
    assert where[key_item(PREFS, ("video_shader_library_version",))] == f"{REPO}:5"
    with pytest.raises(ScanError, match=r"Repository\.kt:5: the key is ShaderLibrary\.KEY_LIBRARY_VERSION, which isn't a string literal or constant"):
        code_keys(files, (CodeFile(REPO),))


def test_a_call_split_over_lines_is_read_as_one_call():
    files = {
        REPO: """\
package me.magnum.melonds.impl

class Repository(private val preferences: SharedPreferences) {
    fun channel(): String {
        return preferences.getString(
            KEY_CHANNEL,
            Channel.STABLE.preferenceValue,
        )!!
    }

    companion object {
        private const val KEY_CHANNEL = "github_update_channel"
    }
}
""",
    }
    keys, where = code_keys(files, (CodeFile(REPO),))
    assert keys == [Key(PREFS, ("github_update_channel",), "string")]
    assert where[key_item(PREFS, ("github_update_channel",))] == f"{REPO}:5"


UPDATES = "app/src/gitHubProd/java/me/magnum/melonds/github/repositories/Updates.kt"
UPDATES_KT = """\
package me.magnum.melonds.github.repositories

class Updates(private val settingsPreferences: SharedPreferences, private val statePreferences: SharedPreferences) {
    companion object {
        private const val KEY_SKIP_VERSION = "github_updates_skip_version"
        private const val KEY_LAST_UPDATE_CHECK = "github_updates_last_check"
    }

    fun skip(version: String) {
        statePreferences.edit {
            putString(KEY_SKIP_VERSION, version)
        }
    }

    fun shouldCheck(): Boolean {
        val enabled = settingsPreferences.getBoolean("github_check_for_updates", true)
        val last = statePreferences.getLong(KEY_LAST_UPDATE_CHECK, -1L)
        return enabled && last < 0
    }
}
"""
ROUTED = CodeFile(UPDATES, receivers=(("settingsPreferences", "default"), ("statePreferences", "github")))


def test_a_class_holding_two_preference_files_is_routed_by_receiver():
    keys, where = code_keys({UPDATES: UPDATES_KT}, (ROUTED,))
    assert sorted(keys, key=lambda key: (key.file, key.key)) == [
        Key(PREFS, ("github_check_for_updates",), "bool", "true"),
        Key(STATE, ("github_updates_last_check",), "int", "-1"),
        Key(STATE, ("github_updates_skip_version",), "string"),
    ]
    assert where[key_item(STATE, ("github_updates_skip_version",))] == f"{UPDATES}:11"


def test_an_unrouted_receiver_is_a_scanner_problem():
    files = {UPDATES: UPDATES_KT.replace('settingsPreferences.getBoolean("github_check_for_updates", true)', 'otherPreferences.getBoolean("github_check_for_updates", true)')}
    with pytest.raises(ScanError, match=r"Updates\.kt:16: a preference read on otherPreferences, which this scanner doesn't route to a file"):
        code_keys(files, (ROUTED,))
    files = {UPDATES: UPDATES_KT.replace("        statePreferences.edit {\n            putString(KEY_SKIP_VERSION, version)\n        }", "        putString(KEY_SKIP_VERSION, version)")}
    with pytest.raises(ScanError, match=r"Updates\.kt:10: a preference write with no \.edit before it, which this scanner can't route to a file"):
        code_keys(files, (ROUTED,))


BACKUP = PKG + "impl/SettingsBackupManager.kt"
BACKUP_KT = """\
package me.magnum.melonds.impl

class SettingsBackupManager(private val preferences: SharedPreferences) {
    companion object {
        private const val SETTINGS_MIRROR_FALLBACK_URI = "settings_mirror_fallback_uri"
    }

    fun rememberMirrorFallback(treeUri: Uri) {
        preferences.edit().putString(SETTINGS_MIRROR_FALLBACK_URI, treeUri.toString()).apply()
    }

    private fun restoreSettingsJson(json: JSONObject) {
        val editor = preferences.edit()
        for (key in json.keys()) {
            when (val value = json.get(key)) {
                is Boolean -> editor.putBoolean(key, value)
                is Double -> editor.putFloat(key, value.toFloat())
                is String -> editor.putString(key, value)
            }
        }
        editor.apply()
    }

    private fun createCheatsJson(): JSONObject {
        cursor.use {
            row.put(column, it.getLong(columnIndex))
        }
    }
}
"""


def test_a_skipped_function_is_not_read():
    keys, _where = code_keys({BACKUP: BACKUP_KT}, (CodeFile(BACKUP, skip=("restoreSettingsJson", "createCheatsJson")),))
    assert keys == [Key(PREFS, ("settings_mirror_fallback_uri",), "string")]


def test_calls_outside_a_skipped_function_are_still_read():
    with pytest.raises(ScanError, match=r"SettingsBackupManager\.kt:16: the key is key, which isn't a string literal or constant"):
        code_keys({BACKUP: BACKUP_KT}, (CodeFile(BACKUP, skip=("createCheatsJson",)),))


def test_a_skipped_function_must_exist():
    with pytest.raises(ScanError, match=r"SettingsBackupManager\.kt: no function restoreAll to skip"):
        code_keys({BACKUP: BACKUP_KT}, (CodeFile(BACKUP, skip=("restoreAll", "restoreSettingsJson", "createCheatsJson")),))


HELPER_KT = """\
package me.magnum.melonds.impl

class Repository(private val preferences: SharedPreferences) {
    companion object {
        private const val KEY_PRESET = "dual_screen_preset"
    }

    private inline fun <reified T> getEnumPreference(key: String, default: T): T where T : Enum<T> {
        val value = preferences.getString(key, default.name.lowercase()) ?: return default
        return runCatching { enumValueOfIgnoreCase<T>(value) }.getOrDefault(default)
    }

    private fun getTreeDocument(uri: Uri?, key: String): DocumentFile? {
        return runCatching { DocumentFile.fromTreeUri(context, uri) }.onFailure { Log.w(TAG, "bad $key") }.getOrNull()
    }

    fun mode(): FrameskipMode {
        return getEnumPreference("frameskip_mode", FrameskipMode.AUTO)
    }

    fun preset(): DualScreenPreset {
        return getEnumPreference(KEY_PRESET, DualScreenPreset.OFF)
    }
}
"""


def test_an_enum_helper_call_is_read_with_its_lowercased_default():
    keys, where = code_keys({REPO: HELPER_KT}, (CodeFile(REPO),), screen_kinds={"frameskip_mode": "enum"})
    assert keys == [Key(PREFS, ("dual_screen_preset",), "string", "off")]
    assert where[key_item(PREFS, ("dual_screen_preset",))] == f"{REPO}:22"
    keys, _where = code_keys({REPO: HELPER_KT}, (CodeFile(REPO),))
    assert keys[0] == Key(PREFS, ("frameskip_mode",), "string", "auto")


def test_an_unreadable_enum_helper_call_is_a_scanner_problem():
    files = {REPO: HELPER_KT.replace('getEnumPreference("frameskip_mode", FrameskipMode.AUTO)', "getEnumPreference(modeKey(), FrameskipMode.AUTO)")}
    with pytest.raises(ScanError, match=r"Repository\.kt:18: the key is modeKey\(\), which isn't a string literal or constant"):
        code_keys(files, (CodeFile(REPO),))


def test_an_unknown_key_helper_is_a_scanner_problem():
    files = {REPO: HELPER_KT.replace("getEnumPreference(key: String, default: T): T where T : Enum<T>", "readEnum(key: String, default: T): T where T : Enum<T>")}
    with pytest.raises(ScanError, match=r"Repository\.kt:8: readEnum takes a key and reads a preference with it, a key helper this scanner can't read"):
        code_keys(files, (CodeFile(REPO),))


DEBUG_STATE = PKG + "debug/DebugCommandStateStore.kt"
DEBUG_STATE_KT = """\
package me.magnum.melonds.debug

internal object DebugCommandStateStore {
    private const val PREFERENCES_NAME = "debug_command_state"
    private const val KEY_LAST_ROM_URI = "last_rom_uri"

    fun getLastRomUri(context: Context): Uri? {
        val uri = context.getSharedPreferences(PREFERENCES_NAME, Context.MODE_PRIVATE)
            .getString(KEY_LAST_ROM_URI, null)
            ?: return null
        return Uri.parse(uri)
    }
}
"""


def test_a_preferences_file_named_by_a_constant():
    places, where = {}, {}
    assert android.named_preferences_file(tree({DEBUG_STATE: DEBUG_STATE_KT}), DEBUG_STATE, places, where) == "debug_command_state.xml"
    assert list(places) == ["debug_command_state.xml"] and where[place_item("debug_command_state.xml")] == f"{DEBUG_STATE}:8"
    files = {DEBUG_STATE: DEBUG_STATE_KT.replace('private const val PREFERENCES_NAME = "debug_command_state"\n', "")}
    with pytest.raises(ScanError, match=r"DebugCommandStateStore\.kt:8: the preferences file is named by PREFERENCES_NAME, which isn't a string constant"):
        android.named_preferences_file(tree(files), DEBUG_STATE, {}, {})
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/test_scan_android.py`
Expected: failures: `CodeFile` takes no `receivers`/`skip` (the module-level `ROUTED` fails at import, so the whole
file errors at collection); once those two fields exist, each test fails on its own shape.

- [x] **Step 3: Extend `src/reap/scan/apps/android.py`**

Replace `CodeFile` with:

```python
@dataclass(frozen=True)
class CodeFile:
    """A Kotlin file whose getter and setter calls name keys, and the role of the preferences file they write:
    "default" (the file named after the package) or a role from Spec.named_files. A class that holds two
    preference files names them in `receivers`: (Kotlin variable, role) pairs; a getter's receiver is the name
    before `.get…`, a setter's the name before the nearest preceding `.edit`. `skip` names functions whose bodies
    take their keys from data (a restore loop over a backup file), not from the source: they aren't read, and
    each must exist."""

    path: str
    role: str = "default"
    receivers: tuple[tuple[str, str], ...] | None = None
    skip: tuple[str, ...] = ()
```

Replace these five patterns (same names, same places in the module):

```python
_PARENT = re.compile(r"^(?:open |abstract )?class \w+[^{]*?\)\s*:\s*(\w+)\(", re.MULTILINE | re.DOTALL)  # the class header's parent, over one line or several
_GETTER = re.compile(r"\.get(String|Boolean|Int|Long|StringSet)\(\s*(?:\"(\w+)\"|([A-Za-z_][\w.]*))\s*,\s*(.*)$")
_SETTER = re.compile(r"\bput(String|Boolean|Int|Long|StringSet)\(\s*(?:\"(\w+)\"|([A-Za-z_][\w.]*))\s*,")
_LITERAL = re.compile(r'^(?:"((?:[^"\\]|\\.)*)"|(true|false)|(-?\d+)L?|null|emptySet\(\))\s*\)')  # a Kotlin long's L is not part of the number
_PREFS_NAME = re.compile(r'getSharedPreferences\((?:"([^"]+)"|([A-Za-z_]\w*)), Context\.MODE_PRIVATE\)')
```

Add, after `_CALL`:

```python
KNOWN_HELPERS = ("getEnumPreference",)  # functions taking a key that the readers know how to read at their call sites
_FUN = re.compile(r"^\s*(?:[\w<>, ]+\s)*fun\s+(?:<[^>]*>\s+)?(\w+)\(([^)]*)\)")  # a function's name and parameters
_KEY_PARAMETER = re.compile(r"\bkey: String\b")
_HELPER_CALL = re.compile(r"\bgetEnumPreference\(\s*(?:\"(\w+)\"|([A-Za-z_][\w.]*))\s*,\s*\w+\.(\w+)\s*\)")  # a string read with Enum.CONST's lower-cased name as the default
_ANY_HELPER_CALL = re.compile(r"\b(" + "|".join(KNOWN_HELPERS) + r")\(")
_EDIT_RECEIVER = re.compile(r"(\w+)\.edit\b")
```

In `kind`, replace the first two statements

```python
    if tag in _CONTAINERS or tag == _ROW or tag in rows:
        return None
```

with

```python
    if tag in _CONTAINERS or tag == _ROW:
        return None
    if tag in rows:  # a custom class the Spec lists as a row: shown, not stored, and checked to persist nothing
        text = read(JAVA + tag.replace(".", "/") + ".kt")
        if any(token in text for token, _stored in _PERSISTS):
            raise ScanError(f"{file}: {tag} is listed as a row that stores nothing, but it persists a value")
        return None
```

In `screen_keys`, replace the two lines

```python
            key = element.get(ANDROID + "key")
            stored = kind(element.tag, read, custom, path, rows)
```

with

```python
            key = element.get(ANDROID + "key")
            if element.get(ANDROID + "persistent") == "false":  # shown, not stored
                if element.get(ANDROID + "defaultValue") is not None:
                    raise ScanError(f"{path}: {key} isn't persistent but has a default, which this scanner can't place")
                continue
            stored = kind(element.tag, read, custom, path, rows)
            if stored == "enum" and element.get(ANDROID + "entries") is None and element.get(ANDROID + "entryValues") is None:
                stored = "string"  # a list whose entries are set in code: a string with no values
```

Replace `code_keys` with:

```python
def code_keys(read: Reader, spec: Spec, files: dict[str, str], editors: list[str], screen_kinds: dict[str, str], keys: list[Key], where: dict[str, str]) -> None:
    """The keys the code reads or writes by name, in the Spec's code files and each key's editor fragment (which
    writes the default file). Those no screen declares join the keys, with their type from the getter or setter
    and their first literal default; those a screen declares must agree with it in type. A screen key's default
    comes from the screen, or from the code's literal where the screen gives none. Every getter or setter call is
    read on its own, its arguments joined when they run over several lines; one whose key isn't a string literal
    or a constant, or one for a Float, is a scanner problem. A function whose parameters take a key and whose body
    reads a preference is a key helper: known ones are read at their call sites (getEnumPreference's default is its
    constant's lower-cased name), any other is a scanner problem. A CodeFile's `skip` functions aren't read, and a
    CodeFile with `receivers` routes each call to a preferences file by the variable it is called on."""
    prefs = files["default"]
    shared: dict[str, str] = {}
    for path, qualifier in spec.constants_from:
        for name, value in constants(read(path)).items():
            shared[f"{qualifier}.{name}" if qualifier else name] = value
    found: dict[tuple[str, str], list] = {}  # (file, key) -> [kind, default, where]
    sources = tuple(spec.code_files) + tuple(CodeFile(editor) for editor in editors)
    for code in sources:
        text = read(code.path)
        names = {**shared, **constants(text)}
        lines = text.splitlines()
        skipped: set[str] = set()
        index = 0
        while index < len(lines):
            line = lines[index]
            number = index + 1
            function = _FUN.match(line)
            if function:
                name, parameters = function.group(1), function.group(2)
                end = _body_end(lines, index)
                body = "\n".join(lines[index + 1 : end])
                if name in code.skip:
                    skipped.add(name)
                    index = end
                    continue
                if _KEY_PARAMETER.search(parameters) and _CALL.search(body):
                    if name not in KNOWN_HELPERS:
                        raise ScanError(f"{code.path}:{number}: {name} takes a key and reads a preference with it, a key helper this scanner can't read")
                    index = end
                    continue
            if _CALL.search(line) or _ANY_HELPER_CALL.search(line):
                line, consumed = _whole_call(lines, index, code.path)
            else:
                consumed = 1
            for call in _CALL.finditer(line):
                if call.group(1) == "Float":
                    name = call.group(0).lstrip(".").rstrip("(")
                    raise ScanError(f"{code.path}:{number}: {name} names {argument(line, call.end())}, a Float key, which this scanner doesn't type")
                match = _GETTER.match(line, call.start()) or _SETTER.match(line, call.start())
                if match is None:
                    raise ScanError(f"{code.path}:{number}: the key is {argument(line, call.end())}, which isn't a string literal or constant this scanner reads")
                file = _route(code, files, lines, index, line, call.start(), call.group(0).startswith("."))
                key = _resolve(names, match.group(2), match.group(3), code.path, number)
                _record(found, keys, prefs, screen_kinds, code.path, number, file, _KINDS[match.group(1)], key, literal(match.group(4)) if match.re is _GETTER else None)
            for call in _ANY_HELPER_CALL.finditer(line):
                match = _HELPER_CALL.match(line, call.start())
                if match is None:
                    raise ScanError(f"{code.path}:{number}: the key is {argument(line, call.end())}, which isn't a string literal or constant this scanner reads")
                file = _route(code, files, lines, index, line, call.start(), True)
                key = _resolve(names, match.group(1), match.group(2), code.path, number)
                _record(found, keys, prefs, screen_kinds, code.path, number, file, "string", key, match.group(3).lower())
            index += consumed
        for name in code.skip:
            if name not in skipped:
                raise ScanError(f"{code.path}: no function {name} to skip")
    for (file, key), (stored, default, at) in found.items():
        keys.append(Key(file, (key,), stored, default, secret=key in spec.secrets))
        where[key_item(file, (key,))] = at


def _body_end(lines: list[str], start: int) -> int:
    """The index after a function's body: braces counted from its signature line. A function with no brace on
    its signature line (an expression body) is that line alone."""
    depth = 0
    for index in range(start, len(lines)):
        depth += lines[index].count("{") - lines[index].count("}")
        if index == start and depth == 0:
            return start + 1
        if depth <= 0:
            return index + 1
    return len(lines)


def _whole_call(lines: list[str], start: int, path: str) -> tuple[str, int]:
    """The line at `start` with the following lines joined on, while a call's parentheses are still open: a
    getter whose arguments continue on the next lines reads as one call. Returns the text and the lines used."""
    text = lines[start]
    used = 1
    while text.count("(") > text.count(")"):
        if start + used >= len(lines) or used > 12:
            raise ScanError(f"{path}:{start + 1}: a call that never closes")
        text = text + " " + lines[start + used].strip()
        used += 1
    return text, used


def _resolve(names: dict[str, str], quoted: str | None, identifier: str | None, path: str, number: int) -> str:
    """A call's key: the quoted literal, or the constant the identifier names (a bare name, or Class.NAME through
    a qualifier in Spec.constants_from)."""
    key = quoted or names.get(identifier or "")
    if key is None:
        raise ScanError(f"{path}:{number}: the key is {identifier}, which isn't a string literal or constant this scanner reads")
    return key


def _route(code: CodeFile, files: dict[str, str], lines: list[str], index: int, line: str, start: int, getter: bool) -> str:
    """The preferences file a call writes: the CodeFile's role, or, where it names receivers, the role of the
    variable the call is on (a getter's receiver precedes it; a setter's is the nearest preceding .edit)."""
    if code.receivers is None:
        return files[code.role]
    roles = dict(code.receivers)
    if getter:
        before = re.search(r"(\w+)\s*$", line[:start])
        receiver = before.group(1) if before else None
        if receiver not in roles:
            raise ScanError(f"{code.path}:{index + 1}: a preference read on {receiver}, which this scanner doesn't route to a file")
        return files[roles[receiver]]
    for text in [line[:start], *reversed(lines[:index])]:
        edits = _EDIT_RECEIVER.findall(text)
        if edits:
            receiver = edits[-1]
            if receiver not in roles:
                raise ScanError(f"{code.path}:{index + 1}: a preference write through {receiver}.edit, which this scanner doesn't route to a file")
            return files[roles[receiver]]
    raise ScanError(f"{code.path}:{index + 1}: a preference write with no .edit before it, which this scanner can't route to a file")


def _record(found: dict, keys: list[Key], prefs: str, screen_kinds: dict[str, str], path: str, number: int, file: str, stored: str, key: str, default: str | None) -> None:
    """One call's key: a screen key's type is checked and its default filled; any other key joins `found`."""
    if file == prefs and key in screen_kinds:
        if not compatible(screen_kinds[key], stored):
            raise ScanError(f"{path}:{number}: {key} is read as {stored}, but its screen stores {screen_kinds[key]}")
        if default is not None:
            fill_default(keys, prefs, key, default)
        return
    entry = found.setdefault((file, key), [stored, None, f"{path}:{number}"])
    if entry[0] != stored:
        raise ScanError(f"{path}:{number}: {key} is read as {stored} and elsewhere as {entry[0]}")
    if entry[1] is None and default is not None:
        entry[1] = default
```

(`_GETTER`'s and `_SETTER`'s groups: 1 the kind, 2 the quoted key, 3 the identifier, 4 the getter's rest;
`_HELPER_CALL`'s: 1 quoted, 2 identifier, 3 the enum constant.)

Replace `named_preferences_file` with:

```python
def named_preferences_file(read: Reader, module_path: str, places: dict[str, Place], where: dict[str, str]) -> str:
    """A second SharedPreferences file, named where a module opens it with getSharedPreferences, by a string or
    by a constant of that file. Returns its name."""
    text = read(module_path)
    names = constants(text)
    for number, line in enumerate(text.splitlines(), 1):
        match = _PREFS_NAME.search(line)
        if match:
            name = match.group(1) or names.get(match.group(2) or "")
            if name is None:
                raise ScanError(f"{module_path}:{number}: the preferences file is named by {match.group(2)}, which isn't a string constant this scanner reads")
            name = f"{name}.xml"
            places[name] = Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{name}"),))
            where[place_item(name)] = f"{module_path}:{number}"
            return name
    raise ScanError(f'{module_path}: no getSharedPreferences("…", Context.MODE_PRIVATE)')
```

- [x] **Step 4: Run the reader tests and melonDS's tests**

Run: `uv run pytest -q tests/test_scan_android.py tests/test_scan_melonds.py`
Expected: 16 + 48 passed. A melonDS failure means an extension isn't quiet on melonDS: narrow it (the extension
must fire only on the fork's shape), never change a melonDS test.

- [x] **Step 5: Write the failing tests for the release rule**

Append to `tests/test_scan_release.py`:

```python
import json

from reap.errors import ScanError
from reap.net import Http
from reap.pack.fetch import PACK_API
from reap.scan.release import pack_release
from tests.fakenet import FakeWeb

FORK = "https://github.com/SapphireRhodonite/WatermelonDS.git"
RELEASES = "https://api.github.com/repos/SapphireRhodonite/WatermelonDS/releases?per_page=100"
PACK_FILE = "https://example.invalid/obtainium-emulation-pack-v8.0.1.json"


def release(tag, date, prerelease=False, asset=True):
    assets = [{"name": f"WatermelonDS-{tag}.apk", "browser_download_url": f"https://example.invalid/{tag}.apk"}] if asset else []
    return {"tag_name": tag, "name": tag, "published_at": date, "prerelease": prerelease, "draft": False, "assets": assets}


def pack(*entries):
    return json.dumps({"apps": list(entries)})


ENTRY = {
    "id": "me.magnum.melondualds",
    "name": "WatermelonDS",
    "url": "https://github.com/SapphireRhodonite/WatermelonDS",
    "overrideSource": "GitHub",
    "additionalSettings": json.dumps({"includePrereleases": False, "fallbackToOlderReleases": True, "sortMethodChoice": "date"}),
    "allowIdChange": True,
}
LATEST = json.dumps({"tag_name": "v8.0.1", "assets": [{"name": "obtainium-emulation-pack-v8.0.1.json", "browser_download_url": PACK_FILE}]})


def web(releases, entries=(ENTRY,)):
    return Http(transport=FakeWeb({f"{PACK_API}/releases/latest": LATEST, PACK_FILE: pack(*entries), RELEASES: json.dumps(releases)}))


def test_pack_release_takes_the_entrys_github_pick(tmp_path):
    releases = [release("0.7.0", "2026-06-01T00:00:00Z"), release("0.8.0.rc2", "2026-09-25T09:25:00Z"), release("0.7.0.rc5", "2026-05-01T00:00:00Z", prerelease=True)]
    found = pack_release(Tags(["0.7.0", "0.7.0.rc5", "0.8.0.rc2"]), FORK, "me.magnum.melondualds", web(releases), tmp_path)
    assert (found.name, found.ref, found.commit) == ("0.8.0.rc2", "refs/tags/0.8.0.rc2", "0.8.0.rc2-commit")


def test_a_missing_pack_entry_is_a_scanner_problem(tmp_path):
    with pytest.raises(ScanError, match="me.magnum.melondualds: not in pack v8.0.1"):
        pack_release(Tags(["0.8.0.rc2"]), FORK, "me.magnum.melondualds", web([release("0.8.0.rc2", "2026-09-25T09:25:00Z")], entries=()), tmp_path)


def test_a_pick_that_isnt_a_tag_is_a_scanner_problem(tmp_path):
    with pytest.raises(ScanError, match="no tag 0.9.0"):
        pack_release(Tags(["0.8.0.rc2"]), FORK, "me.magnum.melondualds", web([release("0.9.0", "2026-10-01T00:00:00Z")]), tmp_path)


def test_a_release_without_an_apk_is_a_scanner_problem(tmp_path):
    entry = {**ENTRY, "additionalSettings": json.dumps({"includePrereleases": False, "fallbackToOlderReleases": False})}
    with pytest.raises(ScanError, match="me.magnum.melondualds: .*no release with a matching APK"):
        pack_release(Tags(["0.8.0.rc2"]), FORK, "me.magnum.melondualds", web([release("0.8.0.rc2", "2026-09-25T09:25:00Z", asset=False)], entries=(entry,)), tmp_path)


def test_an_entry_pointing_elsewhere_is_a_scanner_problem(tmp_path):
    entry = {**ENTRY, "url": "https://github.com/rafaelvcaetano/melonDS-android"}
    with pytest.raises(ScanError, match="points at https://github.com/rafaelvcaetano/melonDS-android, not"):
        pack_release(Tags(["0.8.0.rc2"]), FORK, "me.magnum.melondualds", web([release("0.8.0.rc2", "2026-09-25T09:25:00Z")], entries=(entry,)), tmp_path)
```

(`pytest` and `Tags` are already in that file.)

- [x] **Step 6: Run them to verify they fail**

Run: `uv run pytest -q tests/test_scan_release.py`
Expected: an ImportError at collection (`pack_release` doesn't exist).

- [x] **Step 7: Write `pack_release` in `src/reap/scan/release.py`**

Add to the imports:

```python
from pathlib import Path
from urllib.parse import urlparse

from reap.errors import ReapError, ScanError
from reap.net import Http
from reap.pack.fetch import fetch_pack
from reap.pack.github import resolve_github
```

(replacing the existing `from reap.errors import ScanError`), and append:

```python
def pack_release(cache: GitCache, url: str, entry_id: str, http: Http, pack_dir: Path) -> Release:
    """The release the pack installs for `entry_id`, picked as Obtainium picks it (the pack's latest release, the
    entry's GitHub settings: prereleases skipped unless included, newest by date), at its tag's commit. For an app
    whose tag names can't tell a release from a prerelease. Needs the GitHub API, which `pack_dir` caches the pack
    from as `reap pack` does."""
    try:
        pack = fetch_pack(http, pack_dir, "latest")
    except ReapError as exc:
        raise ScanError(f"{entry_id}: the pack can't be read: {exc}") from exc
    entry = pack.by_id(entry_id)
    if entry is None:
        raise ScanError(f"{entry_id}: not in pack {pack.tag}")
    if entry.problem:
        raise ScanError(f"{entry_id}: {entry.problem}")
    if _repository(entry.url) != _repository(url):
        raise ScanError(f"{entry_id}: the pack's entry points at {entry.url}, not {url}")
    if entry.source != "GitHub":
        raise ScanError(f"{entry_id}: the pack's entry is a {entry.source or 'plain'} source, not a GitHub release")
    try:
        found = resolve_github(entry, http)
    except ReapError as exc:
        raise ScanError(f"{entry_id}: {exc}") from exc
    return tag_release(cache, url, found.version)


def _repository(url: str) -> str:
    """owner/repo of a GitHub URL, lower-cased, without .git."""
    parts = [part for part in urlparse(url).path.split("/") if part]
    return "/".join(parts[:2]).removesuffix(".git").lower()
```

Check first that `ResolveError`, `CacheError` and `NetError` extend `ReapError` (`grep -n "class .*Error" src/reap/errors.py`);
if one doesn't, catch it by name too.

- [x] **Step 8: Run the release tests**

Run: `uv run pytest -q tests/test_scan_release.py tests/test_architecture.py`
Expected: all pass (`reap.scan` importing `reap.pack` and `reap.net` is layer 3 importing 2 and 1).

- [x] **Step 9: Check that melonDS still reproduces byte for byte**

Run Task 1's offline script again (it needs no change): `uv run python <scratch>/melonds_offline.py <melonDS 2.0.1 clone> src/reap/data/apps/melonds.scan.json`
Expected: `60 keys in 7 places; byte-identical (13664 vs 13664 bytes)`.

Run: `uv run python -m reap.scan apps scan melonds --reviewed`
Expected: `melonds 2.0.1: reproduces the stored scan`.

- [x] **Step 10: Update the docs**

In `docs/topics/scanning.md`, the Release rules table's first row becomes:

``| a GitHub release in the app's own source repository (most apps) | the release the pack resolver picks ([pack.md](pack.md#resolving-an-entry-to-one-apk)), at its tag's commit: WatermelonDS's rule, since GitHub's prerelease flag, not the tag's name, tells its `0.8.0.rc2` release from its `0.7.0.rcN` prereleases. melonDS's rule takes the highest `N.N.N` tag instead, which `git` reads without the GitHub API; its `beta-`, `alpha-` and `nightly-release` tags don't fit |``

and the sentence ``reap-scan` needs `git` (`reap` itself doesn't) and, for `models`, `adb`. It reads tags and files with `git`, so the GitHub API's limit doesn't apply to it.`` becomes:

``reap-scan` needs `git` (`reap` itself doesn't) and, for `models`, `adb`. It reads tags and files with `git`; only an app whose release rule is the pack's pick (WatermelonDS) reaches the GitHub API, through the same client and token as `reap pack`.``

In `docs/architecture.md`, the `scan/gitcache.py`, `scan/release.py` row's second cell becomes:
``the bare, blob-less git caches under `var/sources/`; release rules: the highest tag of a pattern, a named tag, and the pack's GitHub pick through `reap.pack` ``.

Run: `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`
Expected: pass.

- [x] **Step 11: Write your task file and run the whole suite on both Pythons**

Write `tasks/2026-10-16-watermelonds-scanner-task-2-reader-shapes.md` (model: Task 1's file on this branch; stamps
from `date "+%Y-%m-%d %H:%M %Z"`), with Step 9's two lines.

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass; B + 21 passed, 1 skipped (16 reader tests, 5 release tests).

- [x] **Step 12: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/scan/apps/android.py src/reap/scan/release.py tests/test_scan_android.py tests/test_scan_release.py docs/topics/scanning.md docs/architecture.md tasks/2026-10-16-watermelonds-scanner-task-2-reader-shapes.md
git commit -m "feat: the shared readers learn a fork's shapes (multi-line constructors, code-set lists, non-persistent elements, split calls, qualified constants, two-file routing, skipped and helper functions); the pack's pick as a release rule"
```
### Task 3: WatermelonDS's scanner

**Files:**
- Create: `src/reap/scan/apps/watermelonds.py`
- Modify: `src/reap/scan/apps/__init__.py` (register `watermelonds`)
- Create: `tests/test_scan_watermelonds.py`
- Modify: `docs/architecture.md` (the `scan/apps/` Modules row; the Testing seams `app source` row)
- Create: `tasks/2026-10-16-watermelonds-scanner-task-3-scanner.md`

**Interfaces:**
- Consumes: `reap.scan.apps.android` after Task 2 (`Spec`, `CodeFile` with `receivers` and `skip`, `row_classes`,
  the extended readers), `reap.scan.release.pack_release`, `tests/melonds_tree` (Task 1).
- Produces: `reap.scan.apps.watermelonds` with `SOURCE`, `PACK_ID`, `FLAVOR`, the fork-only path constants
  (`RA_PROFILE`, `RA_ENDPOINT`, `SHADER_LIBRARY`, `BACKUP_MANAGER`, `DEBUG_STATE`, `TRACKER`), `SECRETS`, `SPEC`,
  `newest(cache, http=None, pack_dir=None) -> Release`, `is_secret(name)`, `scan(read) -> Scan`; and
  `SCANNERS["watermelonds"]`.
- **How it differs from melonDS:** its `Spec` names three preference files besides the default one (`github`,
  `debug`, `tracker`), eleven code files (six more than melonDS: the RetroAchievements profile store and endpoint
  storage, the shader library, the settings mirror's manager with its three data-driven functions skipped, the two
  small stores), the fork's states token (through `getEnumPreference`), its scanned-ROM and save-extension
  tokens, two row classes, five secrets; its `newest` is the pack's pick.
- Consumed by Task 4 (the CLI, unchanged, runs it on the real source).

- [x] **Step 1: Write the failing tests**

Create `tests/test_scan_watermelonds.py`:

```python
import json

import pytest

from reap.appdata import Alternative, BiosFile, Condition, Input, Key, Mover, Place, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.pack.fetch import PACK_API
from reap.scan.apps import SCANNERS, melonds, watermelonds
from tests import melonds_tree as base
from tests.fakenet import FakeWeb

PREFS = "me.magnum.melondualds_preferences.xml"
GITHUB = "preferences-github.xml"
DEBUG = "debug_command_state.xml"
TRACKER = "hardcore_offline_loss_tracker.xml"
XML = base.XML
GITHUB_XML = base.GITHUB_XML
FRAGMENTS = base.FRAGMENTS
PREFERENCES = base.PREFERENCES

# The fork's tree is melonDS's with these files replaced or added.

APP_CONFIG_KT = base.APP_CONFIG_KT.replace('versionName = "2.0.1"', 'versionName = "0.8.0.rc2"')
GRADLE_KTS = base.GRADLE_KTS.replace('applicationId = "me.magnum.melonds"', 'applicationId = "me.magnum.melondualds"')
WORKFLOW = base.WORKFLOW.replace("./gradlew :app:assembleGitHubProdRelease", "./gradlew :app:regenerateVulkanSpirv :app:assembleGitHubProdRelease")

PREF_MAIN = base.PREF_MAIN.replace(
    "</PreferenceScreen>\n",
    """\
    <Preference
            android:key="settings_home_video"
            android:title="@string/category_video"
            android:layout="@layout/preference_main_card"
            android:fragment="me.magnum.melonds.ui.settings.fragments.VideoPreferencesFragment" />
    <Preference
            android:key="settings_home_input"
            android:title="@string/input"
            android:layout="@layout/preference_main_card"
            android:fragment="me.magnum.melonds.ui.settings.fragments.InputPreferencesFragment" />
    <Preference
            android:key="settings_home_retroachievements"
            android:title="@string/retroachievements"
            android:layout="@layout/preference_main_card"
            android:fragment="me.magnum.melonds.ui.settings.fragments.RetroAchievementsPreferencesFragment" />
</PreferenceScreen>
""",
)

PREF_VIDEO = base.HEAD + """\
    <me.magnum.melonds.ui.settings.preferences.InGameLockedListPreference
            android:key="video_renderer"
            android:title="@string/renderer"
            android:summary="%s"
            app:iconSpaceReserved="false"
            android:entries="@array/video_renderer_options"
            android:entryValues="@array/video_renderer_values"
            android:defaultValue="software"/>

    <SwitchPreference
            android:key="enable_threaded_rendering"
            android:title="@string/threaded_rendering"
            app:iconSpaceReserved="false"
            android:defaultValue="true" />

    <Preference
            android:key="video_retroarch_shader_source"
            android:title="@string/video_retroarch_shader_source_title"
            app:iconSpaceReserved="false"
            android:persistent="false" />

    <ListPreference
            android:key="video_retroarch_shader_preset"
            android:title="@string/video_retroarch_shader_preset_title"
            app:iconSpaceReserved="false" />

    <me.magnum.melonds.ui.settings.preferences.StoragePickerPreference
            android:key="video_retroarch_shader_root"
            android:title="@string/video_retroarch_shader_root_title"
            app:iconSpaceReserved="false"
            app:selection="single"
            app:type="directory"
            app:permissions="read"
            app:persistPermissions="true" />
</PreferenceScreen>
"""

PREF_INPUT = base.HEAD + """\
    <me.magnum.melonds.ui.settings.preferences.InGameLockedPreference
            android:key="input_key_mapping"
            android:title="@string/key_mapping"
            app:iconSpaceReserved="false" />
</PreferenceScreen>
"""

PREF_RETROACHIEVEMENTS = base.HEAD + """\
    <me.magnum.melonds.ui.settings.preferences.RetroAchievementsProfilePreference
        android:key="ra_profile"
        app:iconSpaceReserved="false" />

    <SwitchPreference
        android:key="ra_enabled"
        android:title="@string/ra_enabled"
        app:iconSpaceReserved="false"
        android:defaultValue="false" />

    <SwitchPreference
        android:key="ra_hardcore_enabled"
        android:title="@string/ra_hardcore"
        app:iconSpaceReserved="false"
        android:defaultValue="false" />
</PreferenceScreen>
"""

PREF_SYSTEM = base.PREF_SYSTEM.replace(
    "</PreferenceScreen>\n",
    """\

    <SwitchPreference
            android:key="system_dldi_sd_card_enabled"
            android:title="@string/system_dldi_sd_card_enabled"
            app:iconSpaceReserved="false"
            android:defaultValue="false" />

    <me.magnum.melonds.ui.settings.preferences.StoragePickerPreference
            android:key="system_dldi_sd_card_dir"
            android:title="@string/system_dldi_sd_card_dir"
            app:iconSpaceReserved="false"
            app:selection="single"
            app:type="directory"
            app:permissions="read_write"
            app:persistPermissions="true" />

    <SwitchPreference
            android:key="save_internal_config_as_file"
            android:title="@string/save_internal_config_as_file"
            app:iconSpaceReserved="false"
            android:defaultValue="false" />
</PreferenceScreen>
""",
)

PREF_SAVE_FILES = base.PREF_SAVE_FILES.replace(
    "</PreferenceScreen>\n",
    """\

    <SwitchPreference
            android:key="save_file_use_srm_extension"
            android:title="@string/save_file_use_srm_extension"
            android:defaultValue="false"
            app:iconSpaceReserved="false" />
</PreferenceScreen>
""",
)

PREF_UPDATES_GITHUB = base.PREF_UPDATES_GITHUB.replace(
    "</PreferenceScreen>\n",
    """\

    <ListPreference
        android:key="github_update_channel"
        android:title="@string/update_channel_title"
        android:summary="%s"
        android:entries="@array/update_channel_options"
        android:entryValues="@array/update_channel_values"
        android:defaultValue="stable_and_prerelease"
        app:iconSpaceReserved="false"
        app:dependency="github_check_for_updates" />
</PreferenceScreen>
""",
)

ARRAYS_XML = base.ARRAYS_XML.replace(
    "</resources>\n",
    """\
    <string-array name="video_renderer_values">
        <item>software</item>
        <item>opengl</item>
        <item>vulkan</item>
        <item>compute</item>
    </string-array>
    <string-array name="update_channel_values">
        <item>stable</item>
        <item>stable_and_prerelease</item>
    </string-array>
</resources>
""",
)

STRINGS_XML = base.STRINGS_XML.replace(
    "</resources>\n",
    """\
    <string name="category_video">Video</string>
    <string name="input">Input</string>
    <string name="retroachievements">RetroAchievements</string>
    <string name="renderer">Renderer</string>
    <string name="threaded_rendering">Threaded rendering</string>
    <string name="video_retroarch_shader_source_title">Shader source</string>
    <string name="video_retroarch_shader_preset_title">Shader preset</string>
    <string name="video_retroarch_shader_root_title">Shader folder</string>
    <string name="key_mapping">Key mapping</string>
    <string name="ra_enabled">Enable RetroAchievements</string>
    <string name="ra_hardcore">Hardcore mode</string>
    <string name="system_dldi_sd_card_enabled">DLDI SD card</string>
    <string name="system_dldi_sd_card_dir">DLDI SD card folder</string>
    <string name="save_internal_config_as_file">Save internal config as a file</string>
    <string name="save_file_use_srm_extension">Use .srm extension</string>
    <string name="update_channel_title">Update channel</string>
    <string-array name="video_renderer_options">
        <item>Software</item>
        <item>OpenGL</item>
        <item>Vulkan</item>
        <item>Compute</item>
    </string-array>
    <string-array name="update_channel_options">
        <item>Stable</item>
        <item>Stable and pre-release</item>
    </string-array>
</resources>
""",
)

LOCKED_LIST_KT = """\
package me.magnum.melonds.ui.settings.preferences

class InGameLockedListPreference @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null,
    defStyleAttr: Int = androidx.preference.R.attr.dialogPreferenceStyle,
) : ListPreference(context, attrs, defStyleAttr) {
    var isInGameLocked: Boolean = false
}
"""

LOCKED_ROW_KT = """\
package me.magnum.melonds.ui.settings.preferences

class InGameLockedPreference @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null,
) : Preference(context, attrs) {
    var isInGameLocked: Boolean = false
}
"""

RA_PROFILE_PREFERENCE_KT = """\
package me.magnum.melonds.ui.settings.preferences

class RetroAchievementsProfilePreference(context: Context, attrs: AttributeSet?) : Preference(context, attrs) {
    init {
        isSelectable = false
        isVisible = false
    }
}
"""

REPOSITORY_KT = """\
package me.magnum.melonds.impl

class SharedPreferencesSettingsRepository(
    private val context: Context,
    private val preferences: SharedPreferences,
) : SettingsRepository {

    companion object {
        private const val CONTROLLER_CONFIG_FILE = "controller_config.json"
        private const val KEY_DUAL_SCREEN_PRESET = "dual_screen_preset"
    }

    private inline fun <reified T> getEnumPreference(key: String, default: T): T where T : Enum<T> {
        val value = preferences.getString(key, default.name.lowercase()) ?: return default
        return runCatching { enumValueOfIgnoreCase<T>(value) }.getOrDefault(default)
    }

    private fun getTreeDocument(uri: Uri?, key: String): DocumentFile? {
        if (uri == null) {
            return null
        }
        return runCatching { DocumentFile.fromTreeUri(context, uri) }.onFailure { Log.w(TAG, "Could not access $key=$uri", it) }.getOrNull()
    }

    private fun setDefaultThemeIfRequired() {
        if (preferences.getString("theme", null) != null)
            return

        val defaultTheme = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) "system" else "light"
        preferences.edit {
            putString("theme", defaultTheme)
        }
    }

    override fun getTheme(): Theme {
        return getEnumPreference("theme", Theme.LIGHT)
    }

    override fun getRomSearchDirectories(): Array<Uri> {
        val dirPreference = preferences.getStringSet("rom_search_dirs", emptySet())
        return dirPreference?.map { it.toUri() }?.toTypedArray() ?: emptyArray()
    }

    override fun getRomCacheMaxSize(): SizeUnit {
        val cacheSizeStepPreference = preferences.getInt("rom_cache_max_size", 3)
        return SizeUnit.MB(128) * 2.0.pow(cacheSizeStepPreference)
    }

    override fun getFirmwareConfiguration(): FirmwareConfiguration {
        return FirmwareConfiguration(
                preferences.getString("firmware_settings_nickname", "Player")!!,
                preferences.getString("firmware_settings_language", "1")!!.toInt(),
                preferences.getInt("firmware_settings_colour", 0),
                preferences.getString("internal_mac_address", null),
        )
    }

    override fun useCustomBios(): Boolean {
        return preferences.getBoolean("use_custom_bios", false)
    }

    override fun getDsBiosDirectory(): Uri? {
        val dirPreference = preferences.getStringSet("bios_dir", null)?.firstOrNull()
        return dirPreference?.toUri()
    }

    override fun getDsiBiosDirectory(): Uri? {
        val dirPreference = preferences.getStringSet("dsi_bios_dir", null)?.firstOrNull()
        return dirPreference?.toUri()
    }

    override fun isJitEnabled(): Boolean {
        val defaultJitEnabled = Build.SUPPORTED_64_BIT_ABIS.isNotEmpty()
        return preferences.getBoolean("enable_jit", defaultJitEnabled)
    }

    override fun getCurrentVideoRenderer(): VideoRenderer {
        val videoRendererPreference = preferences.getString("video_renderer", "software")!!
        return VideoRenderer.valueOf(videoRendererPreference.uppercase())
    }

    override fun getRomSortingMode(): SortingMode {
        val sortingMode = preferences.getString("rom_sorting_mode", "alphabetically")!!
        return SortingMode.valueOf(sortingMode.uppercase())
    }

    override fun getRomSortingOrder(): SortingOrder {
        val sortingOrder = preferences.getString("rom_sorting_order", null)
        return if (sortingOrder == null) getRomSortingMode().defaultOrder else SortingOrder.valueOf(sortingOrder.uppercase())
    }

    override fun saveNextToRomFile(): Boolean {
        return preferences.getBoolean("use_rom_dir", true)
    }

    override fun useSrmExtensionForSaveFiles(): Boolean {
        return preferences.getBoolean("save_file_use_srm_extension", false)
    }

    override fun getSaveFileDirectory(): Uri? {
        val dirPreference = preferences.getStringSet("sram_dir", null)?.firstOrNull()
        return dirPreference?.toUri()
    }

    override fun getSaveFileDirectory(rom: Rom): Uri {
        return if (!saveNextToRomFile() && getSaveFileDirectory() != null) {
            getSaveFileDirectory()!!
        } else {
            if (rom.parentTreeUri != null) {
                getRomParentDirectory(rom)
            } else {
                val externalFilesDir = context.getExternalFilesDir(null)
                val saveFileDirectory = File(externalFilesDir, "saves")
                Uri.fromFile(saveFileDirectory)
            }
        }
    }

    override fun getSaveStateLocation(rom: Rom): SaveStateLocation {
        return getEnumPreference("save_state_location", SaveStateLocation.SAVE_DIR)
    }

    override fun getSaveStateDirectory(rom: Rom): Uri? {
        return when (getSaveStateLocation(rom)) {
            SaveStateLocation.SAVE_DIR -> getSaveFileDirectory(rom)
            SaveStateLocation.ROM_DIR -> getRomParentDirectory(rom)
            SaveStateLocation.INTERNAL_DIR -> {
                val saveStateDir = File(context.getExternalFilesDir(null), "savestates")
                DocumentFile.fromFile(saveStateDir).uri
            }
        }
    }

    override fun getSelectedLayoutId(): UUID {
        val id = preferences.getString("input_layout_id", null)
        return id?.let { UUID.fromString(it) } ?: LayoutConfiguration.DEFAULT_ID
    }

    override fun getDualScreenPreset(): DualScreenPreset {
        return getEnumPreference(KEY_DUAL_SCREEN_PRESET, DualScreenPreset.OFF)
    }

    private fun observeRetroArchShaderLibraryVersion(): Flow<Long> {
        return getOrCreatePreferenceSharedFlow(RetroArchShaderLibraryManager.KEY_LIBRARY_VERSION) {
            preferences.getLong(RetroArchShaderLibraryManager.KEY_LIBRARY_VERSION, 0L)
        }
    }

    override fun setDsBiosDirectory(directoryUri: Uri) {
        preferences.edit {
            putStringSet("bios_dir", setOf(directoryUri.toString()))
        }
    }

    override fun setRomSortingMode(sortingMode: SortingMode) {
        preferences.edit {
            putString("rom_sorting_mode", sortingMode.toString().lowercase())
        }
    }

    override fun setSelectedLayoutId(layoutId: UUID) {
        preferences.edit {
            putString("input_layout_id", layoutId.toString())
        }
    }

    override fun setDualScreenPreset(preset: DualScreenPreset) {
        preferences.edit {
            putString(KEY_DUAL_SCREEN_PRESET, preset.name.lowercase())
        }
    }

    private fun getRomParentDirectory(rom: Rom): Uri {
        return rom.parentTreeUri?.let {
            uriHandler.getUriTreeDocument(rom.parentTreeUri)?.uri
        } ?: throw Exception("Could not determine ROMs parent document")
    }
}
"""

GITHUB_MODULE_KT = """\
package me.magnum.melonds.di

object GitHubProdModule {
    @Provides
    @Singleton
    fun provideUpdatesRepository(
        @ApplicationContext context: Context,
        gitHubApi: GitHubApi,
        sharedPreferences: SharedPreferences,
    ): UpdatesRepository {
        val statePreferences = context.getSharedPreferences("preferences-github", Context.MODE_PRIVATE)
        return GitHubProdUpdatesRepository(context, gitHubApi, sharedPreferences, statePreferences)
    }
}
"""

UPDATES_KT = """\
package me.magnum.melonds.github.repositories

import me.magnum.melonds.github.PREF_KEY_GITHUB_CHECK_FOR_UPDATES
import me.magnum.melonds.github.PREF_KEY_GITHUB_UPDATE_CHANNEL

class GitHubProdUpdatesRepository(
    private val context: Context,
    private val api: GitHubApi,
    private val settingsPreferences: SharedPreferences,
    private val statePreferences: SharedPreferences,
) : UpdatesRepository {
    companion object {
        private const val KEY_SKIP_VERSION = "github_updates_skip_version"
        private const val KEY_LAST_UPDATE_CHECK = "github_updates_last_check"
    }

    override suspend fun checkNewUpdate(): Result<AppUpdate?> {
        val skippedVersion = Version.parseOrNull(
            statePreferences.getString(KEY_SKIP_VERSION, null),
        )
        val channel = GitHubUpdateChannel.fromPreference(
            settingsPreferences.getString(
                PREF_KEY_GITHUB_UPDATE_CHANNEL,
                GitHubUpdateChannel.STABLE_AND_PRERELEASE.preferenceValue,
            ),
        )
        return select(skippedVersion, channel)
    }

    override fun skipUpdate(update: AppUpdate) {
        statePreferences.edit {
            putString(KEY_SKIP_VERSION, update.newVersion.toString())
        }
    }

    private fun shouldCheckUpdates(): Boolean {
        return GitHubUpdateCheckPolicy.shouldCheckProduction(
            enabled = settingsPreferences.getBoolean(PREF_KEY_GITHUB_CHECK_FOR_UPDATES, true),
            lastCheckMillis = statePreferences.getLong(KEY_LAST_UPDATE_CHECK, -1L),
        )
    }

    private fun updateLastUpdateCheckTime() {
        statePreferences.edit {
            putLong(KEY_LAST_UPDATE_CHECK, nowMillis())
        }
    }
}
"""

GITHUB_CONSTANTS_KT = base.GITHUB_CONSTANTS_KT + 'const val PREF_KEY_GITHUB_UPDATE_CHANNEL = "github_update_channel"\n'

SRAM_KT = """\
package me.magnum.melonds.impl.emulator

class SramProvider(private val settingsRepository: SettingsRepository) {
    fun getSramForRom(rom: Rom): Uri {
        val romFileName = romDocument?.name ?: throw SramLoadException("Cannot determine SRAM file name")
        val saveExtension = if (settingsRepository.useSrmExtensionForSaveFiles()) "srm" else "sav"
        val sramFileName = romFileName.replaceAfterLast('.', saveExtension, "$romFileName.$saveExtension")
        return rootDocument.findFile(sramFileName)?.uri ?: throw SramLoadException("no save")
    }
}
"""

ROMS_REPOSITORY_KT = """\
package me.magnum.melonds.impl

class FileSystemRomsRepository : RomsRepository {
    override fun getRomAtUri(uri: Uri): Rom? {
        return romFileProcessorFactory.getFileRomProcessorForDocument(uri)?.getRomFromUri(uri, null)
    }

    private fun addUpdatedRoms(updatedFiles: List<DirectoryFileState>) {
        for (fileState in updatedFiles) {
            val fileRomProcessor = romFileProcessorFactory.getFileRomProcessorForFileName(fileState.name) ?: continue
            val rom = fileRomProcessor.getRomFromUri(fileState.uri, fileState.parentUri) ?: continue
            roms.add(rom)
        }
    }

    private fun collectFiles(currentDirectoryUri: Uri, accumulator: MutableList<DirectoryFileState>) {
        accumulator.add(
            DirectoryFileState(
                uri = fileUri,
                parentUri = currentDirectoryUri,
                name = name,
            )
        )
    }
}
"""

RA_PROFILE_KT = """\
package me.magnum.melonds.common.retroachievements

class AndroidRAUserProfileStore(private val sharedPreferences: SharedPreferences) : RAUserProfileStore {

    private companion object {
        const val USERNAME_KEY = "ra_profile_username"
        const val SCORE_KEY = "ra_profile_score"
        const val SOFTCORE_SCORE_KEY = "ra_profile_softcore_score"
    }

    private fun writeProfile(profile: RAUserProfile) {
        sharedPreferences.edit {
            putString(USERNAME_KEY, profile.username)
            putLong(SCORE_KEY, profile.score)
            putLong(SOFTCORE_SCORE_KEY, profile.softcoreScore)
        }
    }

    private fun readProfile(): RAUserProfile? {
        val username = sharedPreferences.getString(USERNAME_KEY, null) ?: return null
        return RAUserProfile(
            username = username,
            score = sharedPreferences.getLong(SCORE_KEY, 0),
            softcoreScore = sharedPreferences.getLong(SOFTCORE_SCORE_KEY, 0),
        )
    }
}
"""

RA_ENDPOINT_KT = """\
package me.magnum.melonds.common.retroachievements

object RetroAchievementsEndpointStorage {
    const val OFFICIAL_CLIENT_HOST = "https://retroachievements.org"

    const val KEY_BACKEND = "ra_offline_backend"
    const val KEY_EXTERNAL_ACTIVE = "ra_offline_proxy_external_active"
    const val KEY_PROXY_CLIENT_HOST = "ra_offline_proxy_client_host"
    const val KEY_GENERATION = "ra_endpoint_generation"
    const val KEY_HARDCORE = "ra_hardcore_enabled"
    const val KEY_OFFLINE_SOFTCORE_ENABLED = "ra_offline_softcore_enabled"

    private const val KEY_HARDCORE_RESTORE_PENDING = "ra_proxy_hardcore_restore_pending"

    fun migrate(preferences: SharedPreferences) {
        if (!preferences.contains(KEY_BACKEND)) {
            preferences.edit()
                .putString(KEY_BACKEND, RetroAchievementsOfflineBackend.BUILT_IN.preferenceValue)
                .commit()
        }
    }

    fun snapshot(preferences: SharedPreferences): Snapshot {
        val backend = preferences.getString(KEY_BACKEND, RetroAchievementsOfflineBackend.BUILT_IN.preferenceValue)
        val externalActive = preferences.getBoolean(KEY_EXTERNAL_ACTIVE, false)
        val proxyHost = preferences.getString(KEY_PROXY_CLIENT_HOST, null)
        val builtInEnabled = preferences.getBoolean(KEY_OFFLINE_SOFTCORE_ENABLED, true)
        return Snapshot(backend, externalActive, proxyHost, builtInEnabled, preferences.getLong(KEY_GENERATION, 0L))
    }

    fun activate(preferences: SharedPreferences, host: Host) {
        val editor = preferences.edit()
            .putBoolean(KEY_EXTERNAL_ACTIVE, true)
            .putString(KEY_PROXY_CLIENT_HOST, host.clientHost)
            .putLong(KEY_GENERATION, nextGeneration(preferences))
        if (preferences.getBoolean(KEY_HARDCORE, false)) {
            editor
                .putBoolean(KEY_HARDCORE_RESTORE_PENDING, true)
                .putBoolean(KEY_HARDCORE, false)
        }
        editor.apply()
    }

    private fun nextGeneration(preferences: SharedPreferences): Long {
        return preferences.getLong(KEY_GENERATION, 0L) + 1
    }
}
"""

SHADER_LIBRARY_KT = """\
package me.magnum.melonds.impl

class RetroArchShaderLibraryManager(private val context: Context, private val preferences: SharedPreferences) {
    companion object {
        const val KEY_LIBRARY_VERSION = "video_retroarch_shader_library_version"
    }

    private fun recordInstall() {
        preferences.edit()
            .putLong(KEY_LIBRARY_VERSION, System.currentTimeMillis())
            .apply()
    }
}
"""

BACKUP_MANAGER_KT = """\
package me.magnum.melonds.impl

class SettingsBackupManager(private val context: Context, private val preferences: SharedPreferences) {
    companion object {
        private const val SETTINGS_MIRROR_FALLBACK_URI = "settings_mirror_fallback_uri"
        private const val SETTINGS_MIRROR_ENABLED = "save_internal_config_as_file"
    }

    fun isMirrorEnabled(): Boolean {
        return preferences.getBoolean(SETTINGS_MIRROR_ENABLED, false)
    }

    fun rememberMirrorFallback(treeUri: Uri) {
        preferences.edit().putString(SETTINGS_MIRROR_FALLBACK_URI, treeUri.toString()).apply()
    }

    private fun getConfiguredMirrorDirectory(): Uri? {
        if (!preferences.getBoolean("use_rom_dir", true)) {
            preferences.getStringSet("sram_dir", null)?.firstOrNull()?.let { return it.toUri() }
        }
        preferences.getString(SETTINGS_MIRROR_FALLBACK_URI, null)?.let { return it.toUri() }
        return preferences.getStringSet("rom_search_dirs", null)?.firstOrNull()?.toUri()
    }

    fun restore(treeUri: Uri) {
        val root = DocumentFile.fromTreeUri(context, treeUri) ?: return
        val settingsDoc = root.findFile("settings.json") ?: return
        val json = JSONObject(settingsDoc.readText())
        val editor = preferences.edit()
        for (key in json.keys()) {
            when (val value = json.get(key)) {
                is Boolean -> editor.putBoolean(key, value)
                is String -> editor.putString(key, value)
            }
        }
        editor.apply()
    }

    private fun restoreSettingsJson(json: JSONObject) {
        val editor = preferences.edit()
        for (key in json.keys()) {
            when (val value = json.get(key)) {
                is Boolean -> editor.putBoolean(key, value)
                is Double -> editor.putFloat(key, value.toFloat())
                is String -> editor.putString(key, value)
            }
        }
        editor.apply()
    }

    private fun createCheatsJson(): JSONObject {
        cursor.use {
            row.put(column, it.getLong(columnIndex))
        }
    }
}
"""

DEBUG_STATE_KT = """\
package me.magnum.melonds.debug

internal object DebugCommandStateStore {
    private const val PREFERENCES_NAME = "debug_command_state"
    private const val KEY_LAST_ROM_URI = "last_rom_uri"

    fun onEmulatorActivitySeen(context: Context, activity: EmulatorActivity) {
        val romUri = activity.intent?.data ?: return
        context.getSharedPreferences(PREFERENCES_NAME, Context.MODE_PRIVATE).edit(commit = true) {
            putString(KEY_LAST_ROM_URI, romUri.toString())
        }
    }

    fun getLastRomUri(context: Context): Uri? {
        val uri = context.getSharedPreferences(PREFERENCES_NAME, Context.MODE_PRIVATE)
            .getString(KEY_LAST_ROM_URI, null)
            ?: return null
        return Uri.parse(uri)
    }
}
"""

TRACKER_KT = """\
package me.magnum.melonds.impl.retroachievements.offline

class HardcoreOfflineLossTracker @Inject constructor(@ApplicationContext context: Context) {
    private val sharedPreferences = context.getSharedPreferences(PREFERENCES_NAME, Context.MODE_PRIVATE)

    fun markPendingSubmissions(userId: String, contentId: String, gameTitle: String, achievementCount: Int, leaderboardCount: Int) {
        sharedPreferences.edit()
            .putString(KEY_USER_ID, userId)
            .putString(KEY_CONTENT_ID, contentId)
            .putString(KEY_GAME_TITLE, gameTitle)
            .putInt(KEY_ACHIEVEMENT_COUNT, achievementCount)
            .putInt(KEY_LEADERBOARD_COUNT, leaderboardCount)
            .commit()
    }

    private fun peekPendingUnlocks(): PendingHardcoreUnlockLoss? {
        val userId = sharedPreferences.getString(KEY_USER_ID, null) ?: return null
        val contentId = sharedPreferences.getString(KEY_CONTENT_ID, null) ?: return null
        val gameTitle = sharedPreferences.getString(KEY_GAME_TITLE, null).orEmpty().ifBlank { contentId }
        return PendingHardcoreUnlockLoss(
            userId = userId,
            contentId = contentId,
            gameTitle = gameTitle,
            achievementCount = sharedPreferences.getInt(KEY_ACHIEVEMENT_COUNT, 0),
            leaderboardCount = sharedPreferences.getInt(KEY_LEADERBOARD_COUNT, 0),
        )
    }

    private companion object {
        private const val PREFERENCES_NAME = "hardcore_offline_loss_tracker"
        private const val KEY_USER_ID = "user_id"
        private const val KEY_CONTENT_ID = "content_id"
        private const val KEY_GAME_TITLE = "game_title"
        private const val KEY_ACHIEVEMENT_COUNT = "achievement_count"
        private const val KEY_LEADERBOARD_COUNT = "leaderboard_count"
    }
}
"""

FILES = {
    **base.FILES,
    melonds.APP_CONFIG: APP_CONFIG_KT,
    melonds.GRADLE: GRADLE_KTS,
    melonds.WORKFLOW: WORKFLOW,
    XML + "pref_main.xml": PREF_MAIN,
    XML + "pref_video.xml": PREF_VIDEO,
    XML + "pref_input.xml": PREF_INPUT,
    XML + "pref_retroachievements.xml": PREF_RETROACHIEVEMENTS,
    XML + "pref_system.xml": PREF_SYSTEM,
    XML + "pref_save_files.xml": PREF_SAVE_FILES,
    GITHUB_XML + "pref_general_updates.xml": PREF_UPDATES_GITHUB,
    FRAGMENTS + "VideoPreferencesFragment.kt": base.fragment("VideoPreferencesFragment", "pref_video"),
    FRAGMENTS + "InputPreferencesFragment.kt": base.fragment("InputPreferencesFragment", "pref_input"),
    FRAGMENTS + "RetroAchievementsPreferencesFragment.kt": base.fragment("RetroAchievementsPreferencesFragment", "pref_retroachievements"),
    melonds.ARRAYS: ARRAYS_XML,
    melonds.STRINGS: STRINGS_XML,
    PREFERENCES + "InGameLockedListPreference.kt": LOCKED_LIST_KT,
    PREFERENCES + "InGameLockedPreference.kt": LOCKED_ROW_KT,
    PREFERENCES + "RetroAchievementsProfilePreference.kt": RA_PROFILE_PREFERENCE_KT,
    melonds.REPOSITORY: REPOSITORY_KT,
    melonds.GITHUB_MODULE: GITHUB_MODULE_KT,
    melonds.UPDATES: UPDATES_KT,
    melonds.GITHUB_CONSTANTS: GITHUB_CONSTANTS_KT,
    melonds.SRAM: SRAM_KT,
    melonds.ROMS_REPOSITORY: ROMS_REPOSITORY_KT,
    watermelonds.RA_PROFILE: RA_PROFILE_KT,
    watermelonds.RA_ENDPOINT: RA_ENDPOINT_KT,
    watermelonds.SHADER_LIBRARY: SHADER_LIBRARY_KT,
    watermelonds.BACKUP_MANAGER: BACKUP_MANAGER_KT,
    watermelonds.DEBUG_STATE: DEBUG_STATE_KT,
    watermelonds.TRACKER: TRACKER_KT,
}

SCREEN_KEYS = base.SCREEN_KEYS | {
    "video_renderer", "enable_threaded_rendering", "video_retroarch_shader_preset", "video_retroarch_shader_root",
    "ra_enabled", "ra_hardcore_enabled", "system_dldi_sd_card_enabled", "system_dldi_sd_card_dir",
    "save_internal_config_as_file", "save_file_use_srm_extension", "github_update_channel",
}
CODE_KEYS = base.CODE_KEYS | {
    "dual_screen_preset", "video_retroarch_shader_library_version", "ra_profile_username", "ra_profile_score",
    "ra_profile_softcore_score", "ra_offline_backend", "ra_offline_proxy_external_active", "ra_offline_proxy_client_host",
    "ra_endpoint_generation", "ra_offline_softcore_enabled", "ra_proxy_hardcore_restore_pending", "settings_mirror_fallback_uri",
}
GITHUB_KEYS = {"github_updates_last_check", "github_updates_skip_version"}
DEBUG_KEYS = {"last_rom_uri"}
TRACKER_KEYS = {"user_id", "content_id", "game_title", "achievement_count", "leaderboard_count"}


def tree(files=None):
    files = FILES if files is None else files

    def read(path):
        if path not in files:
            raise ScanError(f"{path}: no such file")
        return files[path]

    return read


def edit(path, old, new):
    files = dict(FILES)
    assert files[path].count(old) == 1, (path, old)
    files[path] = files[path].replace(old, new)
    return files


def key(scan, name, file=PREFS):
    return next(k for k in scan.facts.keys if k.file == file and k.key == (name,))


def names(scan, file=PREFS):
    return {k.key[0] for k in scan.facts.keys if k.file == file}


class Tags:
    def __init__(self, names):
        self.names = names

    def tags(self, url):
        return {name: f"{name}-commit" for name in self.names}


# --- the release rule ----------------------------------------------------------------------------------

RELEASES_URL = "https://api.github.com/repos/SapphireRhodonite/WatermelonDS/releases?per_page=100"
PACK_FILE = "https://example.invalid/obtainium-emulation-pack-v8.0.1.json"
ENTRY = {
    "id": "me.magnum.melondualds",
    "name": "WatermelonDS",
    "url": "https://github.com/SapphireRhodonite/WatermelonDS",
    "overrideSource": "GitHub",
    "additionalSettings": json.dumps({"includePrereleases": False, "fallbackToOlderReleases": True, "sortMethodChoice": "date"}),
    "allowIdChange": True,
}


def github_release(tag, date, prerelease=False):
    return {"tag_name": tag, "name": tag, "published_at": date, "prerelease": prerelease, "draft": False, "assets": [{"name": f"WatermelonDS-{tag}.apk", "browser_download_url": f"https://example.invalid/{tag}.apk"}]}


def web(releases):
    pages = {
        f"{PACK_API}/releases/latest": json.dumps({"tag_name": "v8.0.1", "assets": [{"name": "obtainium-emulation-pack-v8.0.1.json", "browser_download_url": PACK_FILE}]}),
        PACK_FILE: json.dumps({"apps": [ENTRY]}),
        RELEASES_URL: json.dumps(releases),
    }
    return Http(transport=FakeWeb(pages))


def test_the_scanner_is_registered():
    assert SCANNERS["watermelonds"] is watermelonds
    assert watermelonds.SOURCE == "https://github.com/SapphireRhodonite/WatermelonDS.git"
    assert watermelonds.PACK_ID == "me.magnum.melondualds"


def test_newest_is_the_packs_github_pick(tmp_path):
    releases = [github_release("0.7.0", "2026-06-01T00:00:00Z"), github_release("0.8.0.rc2", "2026-09-25T09:25:00Z"), github_release("0.7.0.rc5", "2026-05-01T00:00:00Z", prerelease=True)]
    release = watermelonds.newest(Tags(["0.7.0", "0.7.0.rc5", "0.8.0.rc2"]), web(releases), tmp_path)
    assert (release.name, release.ref, release.commit) == ("0.8.0.rc2", "refs/tags/0.8.0.rc2", "0.8.0.rc2-commit")


# --- the scan on the made-up tree ----------------------------------------------------------------------


def test_the_places_are_exactly_nine_and_there_is_no_data_place():
    scan = watermelonds.scan(tree())
    assert set(scan.facts.places) == {"bios_ds", "bios_dsi", PREFS, GITHUB, DEBUG, TRACKER, "roms", "saves", "states"}
    assert scan.facts.systems is None


def test_the_four_preference_files_are_private_places():
    scan = watermelonds.scan(tree())
    for name, module in ((PREFS, melonds.APP_MODULE), (GITHUB, melonds.GITHUB_MODULE), (DEBUG, watermelonds.DEBUG_STATE), (TRACKER, watermelonds.TRACKER)):
        assert scan.facts.places[name] == Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{name}"),))
        assert scan.where[place_item(name)].startswith(f"{module}:")
    assert scan.where[place_item(DEBUG)] == f"{watermelonds.DEBUG_STATE}:9"
    assert scan.where[place_item(TRACKER)] == f"{watermelonds.TRACKER}:4"


def test_screen_and_code_keys_land_in_their_files():
    scan = watermelonds.scan(tree())
    assert names(scan) == SCREEN_KEYS | CODE_KEYS
    assert names(scan, GITHUB) == GITHUB_KEYS
    assert names(scan, DEBUG) == DEBUG_KEYS
    assert names(scan, TRACKER) == TRACKER_KEYS
    assert len(scan.facts.keys) == 55 and len(scan.facts.places) == 9


def test_the_github_state_file_holds_two_keys():
    scan = watermelonds.scan(tree())
    assert key(scan, "github_updates_last_check", GITHUB) == Key(GITHUB, ("github_updates_last_check",), "int", "-1")
    assert key(scan, "github_updates_skip_version", GITHUB) == Key(GITHUB, ("github_updates_skip_version",), "string")
    assert key(scan, "github_check_for_updates") == Key(PREFS, ("github_check_for_updates",), "bool", "true", label="Check for updates")
    assert key(scan, "github_update_channel").values == (("stable", "Stable"), ("stable_and_prerelease", "Stable and pre-release"))
    assert "github_check_for_updates" not in names(scan, GITHUB) and "github_update_channel" not in names(scan, GITHUB)


def test_the_forks_screen_shapes_are_typed():
    scan = watermelonds.scan(tree())
    renderer = key(scan, "video_renderer")
    assert (renderer.type, renderer.default, renderer.label) == ("enum", "software", "Renderer")
    assert renderer.values == (("software", "Software"), ("opengl", "OpenGL"), ("vulkan", "Vulkan"), ("compute", "Compute"))
    assert key(scan, "video_retroarch_shader_preset") == Key(PREFS, ("video_retroarch_shader_preset",), "string", label="Shader preset")
    assert key(scan, "video_retroarch_shader_root") == Key(PREFS, ("video_retroarch_shader_root",), "picker_uri", label="Shader folder")
    for row in ("video_retroarch_shader_source", "input_key_mapping", "ra_profile", "settings_home_video"):
        assert row not in names(scan)


def test_a_row_class_that_starts_persisting_is_a_scanner_problem():
    files = edit(PREFERENCES + "InGameLockedPreference.kt", "    var isInGameLocked: Boolean = false\n", "    override fun onClick() {\n        persistBoolean(true)\n    }\n")
    with pytest.raises(ScanError, match="InGameLockedPreference is listed as a row that stores nothing, but it persists a value"):
        watermelonds.scan(tree(files))


def test_the_enum_helper_gives_code_defaults():
    scan = watermelonds.scan(tree())
    assert key(scan, "theme").default == "light"  # the screen's; the helper's Theme.LIGHT agrees
    assert key(scan, "save_state_location").default == "save_dir"
    assert key(scan, "dual_screen_preset") == Key(PREFS, ("dual_screen_preset",), "string", "off")
    files = edit(melonds.REPOSITORY, 'getEnumPreference("theme", Theme.LIGHT)', "getEnumPreference(themeKey(), Theme.LIGHT)")
    with pytest.raises(ScanError, match=r"SharedPreferencesSettingsRepository\.kt:\d+: the key is themeKey\(\)"):
        watermelonds.scan(tree(files))


def test_a_constant_named_through_the_shader_library_resolves():
    scan = watermelonds.scan(tree())
    assert key(scan, "video_retroarch_shader_library_version") == Key(PREFS, ("video_retroarch_shader_library_version",), "int", "0")
    assert scan.where[key_item(PREFS, ("video_retroarch_shader_library_version",))].startswith(f"{melonds.REPOSITORY}:")


def test_the_retroachievements_stores_keys():
    scan = watermelonds.scan(tree())
    assert key(scan, "ra_profile_username") == Key(PREFS, ("ra_profile_username",), "string", secret=True)
    assert key(scan, "ra_profile_score") == Key(PREFS, ("ra_profile_score",), "int", "0")
    assert key(scan, "ra_offline_backend") == Key(PREFS, ("ra_offline_backend",), "string")  # a computed default is none
    assert key(scan, "ra_offline_proxy_external_active") == Key(PREFS, ("ra_offline_proxy_external_active",), "bool", "false")
    assert key(scan, "ra_offline_softcore_enabled") == Key(PREFS, ("ra_offline_softcore_enabled",), "bool", "true")
    assert key(scan, "ra_endpoint_generation") == Key(PREFS, ("ra_endpoint_generation",), "int", "0")
    assert key(scan, "ra_hardcore_enabled") == Key(PREFS, ("ra_hardcore_enabled",), "bool", "false", label="Hardcore mode")
    assert key(scan, "user_id", TRACKER) == Key(TRACKER, ("user_id",), "string", secret=True)
    assert key(scan, "achievement_count", TRACKER) == Key(TRACKER, ("achievement_count",), "int", "0")
    assert key(scan, "last_rom_uri", DEBUG) == Key(DEBUG, ("last_rom_uri",), "string")


def test_the_mirrors_restore_is_skipped_by_name():
    scan = watermelonds.scan(tree())
    assert key(scan, "settings_mirror_fallback_uri") == Key(PREFS, ("settings_mirror_fallback_uri",), "string")
    files = edit(watermelonds.BACKUP_MANAGER, "    private fun restoreSettingsJson(json: JSONObject) {", "    private fun restoreSettings(json: JSONObject) {")
    with pytest.raises(ScanError, match="the key is key, which isn't a string literal or constant"):
        watermelonds.scan(tree(files))
    files = edit(watermelonds.BACKUP_MANAGER, "    private fun createCheatsJson(): JSONObject {\n        cursor.use {\n            row.put(column, it.getLong(columnIndex))\n        }\n    }\n", "")
    with pytest.raises(ScanError, match=r"SettingsBackupManager\.kt: no function createCheatsJson to skip"):
        watermelonds.scan(tree(files))


def test_secrets():
    scan = watermelonds.scan(tree())
    assert {(k.file, k.key[0]) for k in scan.facts.keys if k.secret} == {(PREFS, "ra_token"), (PREFS, "ra_username"), (PREFS, "ra_profile_username"), (PREFS, "firmware_settings_nickname"), (TRACKER, "user_id")}
    assert watermelonds.is_secret("user_id") and not watermelonds.is_secret("content_id")


def test_the_rom_saves_and_states_places_are_melonds_shapes():
    scan = watermelonds.scan(tree())
    assert scan.facts.places["roms"] == Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
    assert scan.facts.places["saves"] == Place(
        "folder",
        purpose="saves",
        at=(Alternative("beside_rom", when="in_roms"), Alternative("app_external", "saves")),
        moved_by=(Mover("picker", kept="grant", needs=(Condition(PREFS, ("use_rom_dir",), "false"),)),),
    )
    assert scan.facts.places["states"] == Place("folder", purpose="states", at=(Alternative("saves"),), moved_by=(Mover("preference", name="save_state_location"),))


def test_the_forks_save_tokens_are_pinned():
    files = edit(melonds.SRAM, 'val saveExtension = if (settingsRepository.useSrmExtensionForSaveFiles()) "srm" else "sav"', 'val saveExtension = settingsRepository.saveExtension()')
    with pytest.raises(ScanError, match="the save file's extension no longer has"):
        watermelonds.scan(tree(files))
    files = edit(melonds.ROMS_REPOSITORY, "fileRomProcessor.getRomFromUri(fileState.uri, fileState.parentUri)", "fileRomProcessor.getRomFromUri(fileState.uri, directory.uri)")
    with pytest.raises(ScanError, match="a scanned ROM no longer has"):
        watermelonds.scan(tree(files))
    files = edit(melonds.REPOSITORY, 'getEnumPreference("save_state_location", SaveStateLocation.SAVE_DIR)', 'getEnumPreference("save_state_location", SaveStateLocation.ROM_DIR)')
    with pytest.raises(ScanError, match="the states rule no longer has"):
        watermelonds.scan(tree(files))


def test_the_two_bios_folders_are_melonds():
    scan = watermelonds.scan(tree())
    picker = (Mover("picker", kept="grant"),)
    assert scan.facts.places["bios_ds"] == Place(
        "folder", purpose="bios", at=(Alternative("none"),), moved_by=picker,
        holds=(BiosFile("bios7.bin", (0x4000,)), BiosFile("bios9.bin", (0x1000,)), BiosFile("firmware.bin", (0x20000, 0x40000, 0x80000))),
    )
    assert scan.facts.places["bios_dsi"].marker == "nand.bin"


def test_build_version_and_input():
    scan = watermelonds.scan(tree())
    assert (scan.facts.build.package, scan.facts.build.flavor, scan.facts.build.target_sdk) == ("me.magnum.melondualds", "gitHubProd", 36)
    assert scan.facts.version == "0.8.0.rc2"
    assert scan.facts.input == Input("by_keycode", None)


def test_where_covers_every_fact():
    scan = watermelonds.scan(tree())
    expected = {"build", "version", "input"} | {place_item(name) for name in scan.facts.places} | {key_item(k.file, k.key) for k in scan.facts.keys}
    assert set(scan.where) == expected
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/test_scan_watermelonds.py`
Expected: an import error (`reap.scan.apps` has no `watermelonds`), so every test fails.

- [x] **Step 3: Write the implementation**

Create `src/reap/scan/apps/watermelonds.py`:

```python
"""WatermelonDS's scanner: its keys and places, read from SapphireRhodonite/WatermelonDS's source with the readers
in reap.scan.apps.android, which melonDS-android and this fork share.

WatermelonDS is melonDS's fork for dual-screen handhelds, with its own releases. Besides melonDS's files it reads
the RetroAchievements profile store and endpoint storage, the RetroArch shader library, the settings mirror's
manager (its restore functions take their keys from the mirror file and are skipped by name), the debug command
state store and the hardcore offline loss tracker, each of the last two a small private preferences file. Its
save-state rule goes through a getEnumPreference helper, its save file may be .srm, its ROM scan names a file
state's parent. Its release is the one the pack installs: GitHub's prerelease flag, not the tag's name, tells
0.8.0.rc2 (a release) from 0.7.0.rcN (prereleases), so the rule is the pack's pick through the GitHub API. The
release receiver (debug.ReleaseStateCommandReceiver), the mirror file melonDualDS.opts, the per-ROM .opts, the DLDI
SD folder, the shader root and the free-keyed shader_compile_times.xml are not places: recorded in the task file
and the design view, not here.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from reap.appdata import Scan
from reap.net import Http
from reap.scan.apps import android
from reap.scan.apps.android import (
    BIOS_PICKER,
    GITHUB_CONSTANTS,
    GITHUB_MODULE,
    MIGRATOR,
    PERMISSIONS,
    PICKER_CONTRACT,
    PKG,
    PREFERENCE_HELPER,
    RA_AUTH,
    RA_REPOSITORY,
    REPOSITORY,
    ROM_LIST,
    UPDATES,
    CodeFile,
    Spec,
)
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, pack_release

SOURCE = "https://github.com/SapphireRhodonite/WatermelonDS.git"
PACK_ID = "me.magnum.melondualds"
FLAVOR = "gitHubProd"
RA_PROFILE = PKG + "common/retroachievements/AndroidRAUserProfileStore.kt"
RA_ENDPOINT = PKG + "common/retroachievements/RetroAchievementsEndpointProvider.kt"
SHADER_LIBRARY = PKG + "impl/RetroArchShaderLibraryManager.kt"
BACKUP_MANAGER = PKG + "impl/SettingsBackupManager.kt"
DEBUG_STATE = PKG + "debug/DebugCommandStateStore.kt"
TRACKER = PKG + "impl/retroachievements/offline/HardcoreOfflineLossTracker.kt"
SECRETS = frozenset({"ra_token", "ra_username", "ra_profile_username", "firmware_settings_nickname", "user_id"})

SPEC = Spec(
    source=SOURCE,
    flavor=FLAVOR,
    named_files=((GITHUB_MODULE, "github"), (DEBUG_STATE, "debug"), (TRACKER, "tracker")),
    code_files=(
        CodeFile(REPOSITORY),
        CodeFile(RA_AUTH),
        CodeFile(RA_PROFILE),
        CodeFile(RA_REPOSITORY),
        CodeFile(RA_ENDPOINT),
        CodeFile(MIGRATOR),
        CodeFile(SHADER_LIBRARY),
        # restore and restoreSettingsJson write whatever keys the mirror or backup file holds; createCheatsJson reads a database cursor.
        CodeFile(BACKUP_MANAGER, skip=("restore", "restoreSettingsJson", "createCheatsJson")),
        CodeFile(DEBUG_STATE, "debug"),
        CodeFile(TRACKER, "tracker"),
        CodeFile(UPDATES, receivers=(("settingsPreferences", "default"), ("statePreferences", "github"))),
    ),
    constants_from=((GITHUB_CONSTANTS, None), (SHADER_LIBRARY, "RetroArchShaderLibraryManager")),
    # The tokens the saves and states places rest on (docs/topics/scanning.md, melonDS's cases, kept by the fork).
    saves_tokens=(
        'preferences.getBoolean("use_rom_dir", true)',
        'preferences.getStringSet("sram_dir", null)',
        "if (!saveNextToRomFile() && getSaveFileDirectory() != null) {",
        "if (rom.parentTreeUri != null) {",
        'File(externalFilesDir, "saves")',
        "uriHandler.getUriTreeDocument(rom.parentTreeUri)",  # getRomParentDirectory: the ROM's own folder
    ),
    rom_branch="if (rom.parentTreeUri != null) {",  # the next line must be the ROM branch's getRomParentDirectory(rom)
    states_tokens=(
        'getEnumPreference("save_state_location", SaveStateLocation.SAVE_DIR)',  # the fork reads it through its enum helper
        "SaveStateLocation.SAVE_DIR -> getSaveFileDirectory(rom)",
        'File(context.getExternalFilesDir(null), "savestates")',
    ),
    rom_tokens=(
        ("getRomFromUri(uri, null)", "a ROM opened by URI"),
        ("fileRomProcessor.getRomFromUri(fileState.uri, fileState.parentUri)", "a scanned ROM"),
        ("parentUri = currentDirectoryUri", "a scanned ROM's folder"),
    ),
    sram_tokens=(
        ('val saveExtension = if (settingsRepository.useSrmExtensionForSaveFiles()) "srm" else "sav"', "the save file's extension"),
        ("replaceAfterLast('.', saveExtension, \"$romFileName.$saveExtension\")", "the save file's name"),
    ),
    # Every pick goes through the picker and persists its grant: the readable copy of the pick (kept: grant).
    grant_tokens=(
        (PICKER_CONTRACT, "Intent.ACTION_OPEN_DOCUMENT_TREE", "the folder picker"),
        (PICKER_CONTRACT, "Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION", "the folder picker"),
        (PERMISSIONS, "takePersistableUriPermission(", "the grant"),
        (PREFERENCE_HELPER, "persistDirectoryPermissions(", "a screen's pick"),
        (ROM_LIST, "persistDirectoryPermissions(", "the ROM list's pick"),
        (ROM_LIST, "addRomSearchDirectory(", "the ROM list's pick"),
        (BIOS_PICKER, "persistPermissions = true", "the BIOS picker"),
    ),
    bios_places=(("DS", "bios_ds", "bios_dir"), ("DSi", "bios_dsi", "dsi_bios_dir")),
    secrets=SECRETS,
    # Rows the fork draws with its own classes: a locked settings row and the RetroAchievements profile card.
    row_classes=(
        "me.magnum.melonds.ui.settings.preferences.InGameLockedPreference",
        "me.magnum.melonds.ui.settings.preferences.RetroAchievementsProfilePreference",
    ),
)


def newest(cache: GitCache, http: Http | None = None, pack_dir: Path | None = None) -> Release:
    """The release the pack installs for me.magnum.melondualds, as Obtainium picks it, at its tag's commit. The
    pack is cached under var/cache/packs beside the source caches, where `reap pack` keeps it."""
    return pack_release(cache, SOURCE, PACK_ID, http or Http(), pack_dir or cache.root.parent / "cache" / "packs")


def is_secret(name: str) -> bool:
    """The RetroAchievements token, user name, profile name and account id, and the DS nickname other players see."""
    return name in SECRETS


def scan(read: Callable[[str], str]) -> Scan:
    return android.scan(SPEC, read)
```

In `src/reap/scan/apps/__init__.py`, change the import to
`from reap.scan.apps import esde, melonds, ppsspp, retroarch, watermelonds` and `SCANNERS` to
`{"retroarch": retroarch, "esde": esde, "ppsspp": ppsspp, "melonds": melonds, "watermelonds": watermelonds}`.

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/test_scan_watermelonds.py tests/test_scan_melonds.py tests/test_scan_android.py`
Expected: 18 + 48 + 16 passed. The two `where` line numbers asserted (`DebugCommandStateStore.kt:9`,
`HardcoreOfflineLossTracker.kt:4`) are the lines holding `getSharedPreferences(PREFERENCES_NAME` in the fixtures as
written here; if a fixture is reflowed, correct the number to the line the token is on, never the scanner.

- [x] **Step 5: Run the scanner offline on the fork's clone**

Write `watermelonds_offline.py` in your scratch folder (not in the repo):

```python
"""Scan the WatermelonDS 0.8.0.rc2 clone offline and print what Task 4 will store."""

import sys
from collections import Counter
from pathlib import Path

from reap.errors import ScanError
from reap.scan.apps import watermelonds

clone = Path(sys.argv[1])


def read(path: str) -> str:
    file = clone / path
    if not file.is_file():
        raise ScanError(f"{path}: no such file")
    return file.read_text(encoding="utf-8")


scan = watermelonds.scan(read)
print(f"{len(scan.facts.keys)} keys in {len(scan.facts.places)} places: {sorted(scan.facts.places)}")
for file in sorted({key.file for key in scan.facts.keys}):
    kinds = Counter(key.type for key in scan.facts.keys if key.file == file)
    print(f"  {file}: {sum(kinds.values())} ({', '.join(f'{kind} {count}' for kind, count in sorted(kinds.items()))})")
print(scan.facts.build, scan.facts.version, scan.facts.input)
```

Run, from the worktree root: `uv run python <scratch>/watermelonds_offline.py <WatermelonDS 0.8.0.rc2 clone>`
Expected (the research's count, section C, less the legacy `input_show_soft` the scanner's files don't name):

```text
128 keys in 9 places: ['bios_ds', 'bios_dsi', 'debug_command_state.xml', 'hardcore_offline_loss_tracker.xml', 'me.magnum.melondualds_preferences.xml', 'preferences-github.xml', 'roms', 'saves', 'states']
  debug_command_state.xml: 1 (string 1)
  hardcore_offline_loss_tracker.xml: 5 (int 2, string 3)
  me.magnum.melondualds_preferences.xml: 120 (bool 49, enum 26, int 15, picker_uri 7, string 23)
  preferences-github.xml: 2 (int 1, string 1)
Build(package='me.magnum.melondualds', flavor='gitHubProd', target_sdk=36) 0.8.0.rc2 Input(autodetect='by_keycode', modifier=None)
```

A ScanError here is a scanner problem with the real source: a shape this plan didn't foresee. Fix the reader (in
`android.py` if the shape is general, in the `Spec` if it is a token) and add the shape to a made-up tree, then
rerun; `tests/test_scan_melonds.py` and the melonDS offline check (Task 1 Step 7) must still pass. If one round
of fixing doesn't settle it, stop and report what's unknown. A count other than 128 is also a finding: list the
keys on each side (the research's table is `tasks/2026-10-16-watermelonds-research.md` C) and explain or fix.

Run Task 1's melonDS offline check again: `uv run python <scratch>/melonds_offline.py <melonDS 2.0.1 clone> src/reap/data/apps/melonds.scan.json`
Expected: `60 keys in 7 places; byte-identical (13664 vs 13664 bytes)`.

- [x] **Step 6: Update `docs/architecture.md`**

The `scan/apps/` Modules row becomes:

``| `scan/apps/` | one scanner per app (`retroarch`, `esde`, `ppsspp`, `melonds`, `watermelonds`), registered in `SCANNERS`; `cpp` holds source-reading helpers: `find`, which `esde`, `ppsspp` and `android` use, and the C++ readers `esde` and `ppsspp` use; `android` holds the Kotlin and Android-XML readers melonDS-android and its forks share (preference screens, custom classes, code keys, the picked places, the BIOS verifier, the build), driven by each app's `Spec` (`melonds`, `watermelonds`) | [scanning.md](topics/scanning.md#building-or-fixing-a-scanner) |``

In the Testing seams table, the `app source` row's last cell becomes:

``` `tests/test_scan_retroarch.py`, `tests/test_scan_esde.py`, `tests/test_scan_ppsspp.py`, `tests/test_scan_melonds.py` and `tests/test_scan_watermelonds.py`: `read` over a made-up source tree; melonDS's tree lives in `tests/melonds_tree.py`, and WatermelonDS's tests overlay it with the fork's files ```

Run: `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`
Expected: pass.

- [x] **Step 7: Write your task file and run the whole suite on both Pythons**

Write `tasks/2026-10-16-watermelonds-scanner-task-3-scanner.md` (model: Task 2's file on this branch; stamps from
`date "+%Y-%m-%d %H:%M %Z"`), with Step 5's output.

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass; Task 2's count + 18 passed, 1 skipped.

- [x] **Step 8: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/scan/apps/watermelonds.py src/reap/scan/apps/__init__.py tests/test_scan_watermelonds.py docs/architecture.md tasks/2026-10-16-watermelonds-scanner-task-3-scanner.md
git commit -m "feat: WatermelonDS's scanner: melonDS's readers with the fork's files, tokens and row classes; its release is the pack's pick"
```
### Task 4: Store WatermelonDS's scan

This is the scanner's first real run. It resolves the pack's pick through the GitHub API and fetches WatermelonDS's
source from GitHub, so it needs the network.

**Files:**
- Create (generated by `accept`): `src/reap/data/apps/watermelonds.scan.json`, `src/reap/data/apps/watermelonds.yaml`
- Modify: `docs/topics/scanning.md` (the Starting facts row for WatermelonDS), `docs/topics/writing.md` (the
  grant-table bullet: a place that is a set of folders; the Hotkeys note), `docs/spec.md` (the Status paragraph),
  `docs/topics/devices.md` (check 8's row), `docs/topics/defaults.md` (the DS paragraph's sentence on two screens)
- Create: `tasks/2026-10-16-watermelonds-scanner-task-4-stored-scan.md` (the comparison with melonDS's stored scan;
  the records for the gate)

**Interfaces:**
- Consumes: everything from Tasks 1–3.
- Produces: WatermelonDS's stored scan (128 keys in 9 places, no systems, at `0.8.0.rc2`) and mapping, which impl-07
  (raw-key validation, the mapping's schema) and the phase-3 gate (every WatermelonDS route is by hand unless the
  receiver or the mirror is taken) build on. The mapping holds `reviewed` and `settings: {}` only.

- [x] **Step 1: Scan WatermelonDS**

Run, from the worktree root: `uv run python -m reap.scan apps scan watermelonds`
Expected, for `0.8.0.rc2`:

```text
watermelonds 0.8.0.rc2 (6f716d7) against no stored scan
  No stored scan yet: 128 keys in 9 places. Accept to store them.
```

That adds up as 89 screen keys and 31 code-only keys in `me.magnum.melondualds_preferences.xml` (120: 49 bool, 26
enum, 15 int (9 ints and 6 longs), 7 `picker_uri`, 23 string), 2 keys in `preferences-github.xml`
(`github_updates_last_check` int, `github_updates_skip_version` string), 1 in `debug_command_state.xml`
(`last_rom_uri` string) and 5 in `hardcore_offline_loss_tracker.xml` (`user_id`, `content_id`, `game_title` string;
`achievement_count`, `leaderboard_count` int); the places `bios_ds`, `bios_dsi`, `debug_command_state.xml`,
`hardcore_offline_loss_tracker.xml`, `me.magnum.melondualds_preferences.xml`, `preferences-github.xml`, `roms`,
`saves`, `states`. If the pack has moved to a newer WatermelonDS release since, the release and numbers differ:
record what you got in the task file.

A failure here is a scanner problem with the real source (the pre-flight ran Task 3's scanner offline on the
`0.8.0.rc2` clone, so one would mean the pack's pick moved). Fix the reader or the `Spec` and its test on a made-up
tree in the new shape, then rerun; melonDS must still reproduce (Task 1 Step 7). If one round of fixing doesn't
settle it, stop and report what's unknown.

- [x] **Step 2: Compare with melonDS's stored scan**

The earlier project has no WatermelonDS file (it took the app for a build of melonDS), so the starting facts are
melonDS's: `src/reap/data/apps/melonds.scan.json`, 60 keys in 7 places. Compare with a short script in your scratch
folder, run with `uv run python <script> src/reap/data/apps/melonds.scan.json src/reap/data/apps/watermelonds.scan.json`
after Step 3, matching the two default files by role (melonDS's `me.magnum.melonds_preferences.xml` against
WatermelonDS's `me.magnum.melondualds_preferences.xml`) and the other files by name. Write in the task file how many
keys each side has, which are the same (file role, type, default, values, label), changed, gone and added, and why.
These are the expected groups, to check rather than assume (the research measured them at the same commit,
`tasks/2026-10-16-watermelonds-research.md` H):

- **same: 55.**
- **changed: 4.** `audio_latency` default `medium` → `low` (the fork shows and uses the setting melonDS hid);
  `video_filtering` gains `scanlines` and `retroarch`; `video_internal_resolution` gains `12` and `16`;
  `video_renderer` gains `vulkan` and `compute`.
- **gone: 1.** `preferences-github.xml`'s `github_check_for_updates`: the fork reads it from the default file, where
  its screen writes it, so melonDS's dead second copy is gone.
- **added: 69** (the research's 70 less the legacy `input_show_soft`, which neither scanner's files name): 63 in the
  default file, 5 in the tracker file, 1 in the debug file; by what they do: dual screen and external display 10,
  Vulkan and drivers 8, RetroArch shaders 6, coverage hacks and 3D debug 6, renderer debug tools 3, speed and
  frameskip 3, audio 1, saves and states 3, the settings mirror 2, DLDI 3, other system 3, ROM list 2, updates 1,
  RetroAchievements 12 in the default file and 5 in the tracker file, the debug state 1.
- **places:** `bios_ds` and `bios_dsi` identical (`holds`, marker); the default file renamed after the package;
  `preferences-github.xml` with 2 keys instead of 3; `roms`, `saves`, `states` identical in shape (the `needs`
  condition names the fork's default file); two new small private files.
- **build, version, input:** package and version differ; flavor and target SDK the same; input the same.

Record in the task file, for the WatermelonDS route, impl-07 and phase 3's gate:

- **Defaults:** `theme` declares `light` but the first start writes `system` on SDK 29 and later; `enable_jit`
  declares `true` but the code default is "a 64-bit ABI is available"; `internal_mac_address` is random on first
  start; `dual_screen_preset` is stored as `string` with default `off` (the helper's constant), `external_display_mode`
  as `enum` with default `melon_dual_ds`. The stored defaults are the declared ones.
- **The ROM folder is a set:** each pick adds a folder; the stored shape says one picked folder, and writing.md's
  rule (Step 5) has `plan` take every folder grant that is no other place's as a candidate.
- **The release receiver** (`me.magnum.melonds.debug.ReleaseStateCommandReceiver`, exported, no permission): it does
  nothing unless `adb shell setprop debug.melonds.release_state_commands 1` has been run since boot; it is reached by
  explicit component (`-n me.magnum.melondualds/me.magnum.melonds.debug.ReleaseStateCommandReceiver`), with
  `--include-stopped-packages` after reap's close; it writes 12 default-file keys (`video_renderer`,
  `video_internal_resolution`, `enable_jit`, `frameskip_mode`, `frameskip_manual_value`,
  `frame_limit_speed_multiplier`, `ra_enabled`, `ra_hardcore_enabled`, `audio_mute_on_fast_forward`,
  `video_renderer_debug_tools_enabled`, `video_renderer_debug_bgobj_enabled`,
  `video_renderer_debug_latch_trace_enabled`) with `commit = true`, reads two keys (`video_vulkan_fastpath_enabled`,
  which nothing writes, and `video_renderer_debug_tools_enabled`), and gives reap no read-back: its results go to
  logcat only; it can't set folders, binds, hotkeys or the dual-screen keys. A candidate automation route for those
  12 keys only, a debug facility a release may drop, not checked on a device (the research's F has the actions and
  extras).
- **The settings mirror** (`save_internal_config_as_file`, default off): while on, every default-file key but
  `ra_token`, `rom_search_dirs`, `bios_dir`, `dsi_bios_dir` and `settings_mirror_fallback_uri` is written as JSON
  under `settings` in `melonDualDS.opts`, in the picked saves folder when `use_rom_dir` is off and `sram_dir` is set,
  else the folder `settings_mirror_fallback_uri` names, else the first ROM folder; a dialog offers to restore it when
  a ROM or saves folder is picked; restoring overwrites cheats if the file has them. A candidate app-import route and
  read-back for the private settings, not checked on a device.
- **Every key is private,** so WatermelonDS's settings reach it by hand unless the gate takes one of the two.
- **The in-app backup** is switched off at `0.8.0.rc2`, as melonDS's.
- **The release asset** `WatermelonDS-0.8.0.rc2.apk` was uploaded by hand a day after the tag; its manifest matches
  `gitHubProdRelease`; nothing but that manifest ties the asset to the tag's source.

If a group differs in a way that shows the scanner missing real keys, fix the scanner before accepting.

- [x] **Step 3: Accept**

Run: `uv run python -m reap.scan apps accept watermelonds`
Expected: `watermelonds: accepted 0.8.0.rc2 (6f716d7): 128 keys in 9 places`.
`src/reap/data/apps/watermelonds.scan.json` and `watermelonds.yaml` now exist. The mapping holds the `reviewed` line
and `settings: {}`; its routes are later work, with the user.

Check the stored scan by eye: `format` is 5; `build` is `{"package": "me.magnum.melondualds", "flavor": "gitHubProd",
"target_sdk": 36}`; `source.repository` is `https://github.com/SapphireRhodonite/WatermelonDS.git`, `source.release`
`0.8.0.rc2`, `source.commit` `6f716d78527490623ea773356f074bb6a51a853d`; `version` is `0.8.0.rc2`; `input` is
`{"autodetect": "by_keycode", "modifier": null}`; `systems` is `null`; `saves` has `"at": [{"base": "beside_rom",
"when": "in_roms"}, {"base": "app_external", "path": "saves", "when": "always"}]` and one `picker` mover with
`"needs": [{"file": "me.magnum.melondualds_preferences.xml", "key": ["use_rom_dir"], "is": "false"}]`; `states` is at
`saves`, moved by the preference `save_state_location`; `bios_ds` holds `bios7.bin` `[16384]`, `bios9.bin` `[4096]`,
`firmware.bin` `[131072, 262144, 524288]` and has no marker; `bios_dsi` holds `bios7.bin` `[65536]`, `bios9.bin`
`[65536]`, `firmware.bin` `[131072]`, `nand.bin` with no sizes, and `"marker": "nand.bin"`; `roms` is at `none`, moved
by the picker kept in the grant table; the four preference files are `private` under `shared_prefs/`; the five
secrets (`firmware_settings_nickname`, `ra_profile_username`, `ra_token`, `ra_username` in the default file, `user_id`
in the tracker file) carry `"secret": true`; `theme` has three values labelled `Light`, `Dark`, `System default` and
`"default": "light"`; `video_renderer` has four values and `audio_latency` has `"default": "low"`; the seven
`picker_uri` keys (`bios_dir`, `dsi_bios_dir`, `sram_dir`, `rom_search_dirs`, `dsi_camera_static_image`,
`system_dldi_sd_card_dir`, `video_retroarch_shader_root`) have no default; `dual_screen_preset` is `string` with
`"default": "off"`; `github_check_for_updates` and `github_update_channel` are in the default file only; every
screen key has a `label` and no code-only key has one; no key has `per_game`, `saved: false` or `list`.

- [x] **Step 4: Check that the scan is deterministic**

Run: `uv run python -m reap.scan apps scan watermelonds --reviewed`
Expected: `watermelonds 0.8.0.rc2: reproduces the stored scan`.

Run: `uv run python -m reap.scan apps scan watermelonds`
Expected: the report ends with `No change.`

Run: `uv run python -m reap.scan apps scan melonds --reviewed`, `… scan retroarch --reviewed`, `… scan esde --reviewed`
and `… scan ppsspp --reviewed`
Expected: each prints `<app> <release>: reproduces the stored scan`.

- [x] **Step 5: Record the facts in the docs**

In `docs/topics/scanning.md`, "Starting facts", replace WatermelonDS's row (the one ending ``From melonDS's
research, 2026-10-15 |``) with:

``| WatermelonDS | four private SharedPreferences files (`me.magnum.melondualds_preferences.xml`, `preferences-github.xml`, `debug_command_state.xml`, `hardcore_offline_loss_tracker.xml`); the ROM folders (each pick adds one), the saves, DS BIOS and DSi BIOS folders are each picked in Android's folder picker, kept in the grant table and in a key | private | melonDS's fork for dual-screen handhelds (`SapphireRhodonite/WatermelonDS`), with its own releases; no storage permission; saves beside a scanned ROM, else `Android/data`, as `.sav` or `.srm`; the in-app backup is switched off; its settings mirror file and its exported broadcast receiver are route candidates, not places; 9 hotkey actions in a private binds file, no modifier. Scanned 2026-10-16 |``

(Use the date `accept` ran, from `date +%F`.)

In `docs/topics/writing.md`, "Where a place is now", the bullet ``**Moved by the picker, with the pick in Android's
grant table**`` gains, after its sentence on `marker`: ``Where the place is a set of folders, each pick adding one
(WatermelonDS's ROM folders), every folder grant that is no other place's is a candidate, and `plan` lists them all;
the list may include a picked folder reap doesn't track (WatermelonDS's DLDI SD card and shader folders), and you
say which are ROM folders.`` In "Hotkeys", the sentence ``melonDS still gets that one note: its eight hotkey actions
live in a private binds file reap doesn't store, and it has no modifier.`` becomes ``melonDS and WatermelonDS still
get that one note: their hotkey actions (eight, and nine with WatermelonDS's "Fast Forward (Hold)") live in a
private binds file reap doesn't store, and neither has a modifier.``

In `docs/spec.md`, the Status paragraph's sentence naming the built scanners gains WatermelonDS: ``RetroArch's,
ES-DE's, PPSSPP's, melonDS's and WatermelonDS's scanners and stored scans are built``, and its `Updated` date becomes
the day you commit.

In `docs/topics/devices.md`, open check 8's row (``| 8 | WatermelonDS uses both Thor screens | Launch a DS game on
the Thor. | If it needs a setting changed, that setting goes into the settings revision. |``) becomes:

``| 8 | WatermelonDS uses both Thor screens with its settings at their defaults (`external_display_mode` is `melon_dual_ds`, which drives a secondary display when the system offers one; the dual-screen preset is off) | Launch a DS game on the Thor. | If it needs a setting changed, that setting goes into the settings revision; every WatermelonDS key is private, so by hand or through its settings mirror. |``

In `docs/topics/defaults.md`, the DS paragraph's sentences ``WatermelonDS is reported, from use on these devices, to
support two screens. Neither its pack entry ("Nintendo DS emulator") nor its repository description says so.`` become
``WatermelonDS's source at `0.8.0.rc2` drives a secondary display by default (its `external_display_mode` setting,
`melon_dual_ds`), which its pack entry ("Nintendo DS emulator") doesn't say.`` Keep the sentence that follows.

Run: `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`
Expected: pass.

- [x] **Step 6: Run the whole suite on both Pythons**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass; Task 3's count, 1 skipped. The data files change no test except
`test_every_shipped_stored_scan_and_mapping_loads`, which now loads five apps.

- [x] **Step 7: Commit on the branch (authorized in Global Constraints, Git)**

Write `tasks/2026-10-16-watermelonds-scanner-task-4-stored-scan.md` first (the Step 1 and 3 output lines, the Step 2
comparison and records, the Step 4 lines; model: `tasks/2026-10-15-melonds-scanner-task-3-stored-scan.md`).

```bash
git add src/reap/data/apps/watermelonds.scan.json src/reap/data/apps/watermelonds.yaml docs/topics/scanning.md docs/topics/writing.md docs/spec.md docs/topics/devices.md docs/topics/defaults.md tasks/2026-10-16-watermelonds-scanner-task-4-stored-scan.md
git commit -m "feat: WatermelonDS's stored scan, from 0.8.0.rc2"
```

If Step 1 or 2 changed the readers, the `Spec` or a test, add `src/reap/scan/apps/android.py`,
`src/reap/scan/apps/watermelonds.py`, `tests/test_scan_android.py` and `tests/test_scan_watermelonds.py` as changed
to the same commit (scanning.md: an accepted scan and any change to its scanner belong in one commit).

## After the run

- Copy the uncommitted `tasks/` and `plans/` files to the main checkout, and ask the user before removing the
  worktree. Merging needs the user's word.
- `format` stayed 5: the first scanner since RetroArch's that bumped nothing. A later bump is the user's decision.
- Device checks this plan adds, for when the user next holds the Thor (`devices.md`): check 8 with the defaults; a
  `setprop debug.melonds.release_state_commands 1` from the shell and one `SET_IR` broadcast landing in the
  preferences file with the app closed; the mirror's restore dialog after a folder pick; `dumpsys activity
  permissions` with several ROM-folder grants.
- Next, per the user (2026-10-15): coverage of the other pack apps over time (the `android` module is the base for
  the other `preferences` apps: Azahar, Flycast, Xemu, ARMSX1); impl-06 and impl-07; phase 3's gate, where the
  receiver and the mirror are weighed. Parked: the DI-wiring pins for melonDS and WatermelonDS (which preferences
  file each code class is wired to); labels for PPSSPP's keys; `keeps_foreign` for ES-DE's and RetroArch's files;
  `accept --reviewed`; melonDS's and WatermelonDS's binds files and per-ROM config; the BIOS "in use" condition; a
  picker mover's `adds` flag for a place that is a set of folders.
