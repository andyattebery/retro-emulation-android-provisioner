# scanner-sweep task 3: melonDS's and WatermelonDS's `Spec`s sweep; the release receiver is a code file

## Status: Done
Started: 2026-10-16 23:56 CDT · Updated: 2026-10-17 00:17 CDT
Both `Spec`s sweep their built source sets; WatermelonDS reads its release receiver as a code file. Offline on the
clones: melonDS `60 keys in 7 places; byte-identical`, WatermelonDS `129 keys in 9 places` with no ScanError and
exactly `video_vulkan_fastpath_enabled` added. Whole suite 735 passed, 1 skipped on 3.13 and 3.11. Committed on
`scanner-sweep` (`c691315`, then the review fix round with this file): the unread reasons now say what each file
does.

## Goal

Task 3 of the scanner-sweep plan, run as a subagent on branch `scanner-sweep`: fill `built`, `unbuilt`, `markers`,
`unread` and `beyond` in melonDS's and WatermelonDS's `Spec`s so both sweep; make WatermelonDS's release receiver
(`app/src/release/.../debug/ReleaseStateCommandReceiver.kt`) a code file, which adds one key,
`video_vulkan_fastpath_enabled`; extend the made-up trees; anchor `_INCLUDE` with `\b`; run both scanners offline on
the two read-only clones. melonDS's scan stays byte-identical (60 keys in 7 places); WatermelonDS's gains exactly
the receiver's key (129 in 9). Brief: SDD workspace `task-3-brief.md`; rulings `task-3-rulings.md` (they win).

## Decisions

- **Step 1's branch: none** (the rulings' P-4, from the pre-flight's M1). melonDS's `SettingsBackupManager.kt` at
  2.0.1 names no key by a literal or a constant outside `restore`'s loop over the backup file's keys, and the backup
  is switched off (`feature_switches.xml:3`). So melonDS's `Spec` lists it as
  `Unread(BACKUP_MANAGER, "the in-app backup, switched off at 2.0.1; its writes take their keys from the backup file")`,
  with `BACKUP_MANAGER = PKG + "impl/SettingsBackupManager.kt"` in `melonds.py` (and in its `__all__`, after
  `FLAVOR`, its place of definition, as Task 2 did for `BEYOND`), and melonDS's stored scan stays byte-identical.
  The entry sits last in melonDS's `unread`, where the brief's placeholder comment was.
- **No `SoftInputBehaviourPreferencesFragment.kt` entry in either `unread` tuple** (P-5): the readers parse it as an
  editor in both apps, so the brief's entry would be dead and its reason false. The offline case set confirms: it
  shows as `editor` in both clones.
- **`MARKED` and `LISTENER` live in `tests/melonds_tree.py`** and the fork's test imports both (R-1): the fork's
  overlay passes `LISTENER` to its Input and Video fragments, so both exist from Step 2 on. An unread path the
  made-up tree already holds keeps its fixture and gains the marker (General fragment: `LISTENER` after its
  `addPreferencesFromResource` line; `HELPER_KT`: a `SharedPreferences` field); only a path the tree lacks gets the
  `MARKED` stub, added by a `FILES.update(...)` after each literal. melonDS's stubs: the three `di/` modules, two
  migrations, `InputPreferencesFragment.kt`, `SettingsBackupManager.kt`; the fork overrides the last two with its
  own fixtures and adds its own four (`DebugCommandEntryPoint.kt`, `ShaderCompileTimeStore.kt`,
  `Migration40to41.kt`, `RetroAchievementsHostOverrideReceiver.kt`).
- **One `class Stub` file per non-app module** (`common`, `masterswitch`, `rcheevos-api`, the real include names of
  both clones, `settings.gradle.kts:19–22` and `:22–25`) in `tests/melonds_tree.py`'s `FILES`, which the fork
  inherits: the sweep needs a source set in every included module.
- **melonDS's made-up `settings.gradle.kts`** is the real file's last six lines (`enableFeaturePreview(...)`, a blank
  line, the four includes). **WatermelonDS's `SETTINGS_KTS` is the brief's verbatim** (with
  `rootProject.name = "WatermelonDS"`; the real file has none, which changes nothing the sweep reads).
- **The receiver's comment is M6's wording**: "its 13 writes on 12 keys and its 2 reads".
- **WatermelonDS's docstring**: the receiver's clause now says it is a code file; the not-places sentence keeps its
  five items and says `beyond` records the ones that are storage (P-3); a new sentence names controller_config.json
  (the private binds file) and rom_data.json (the per-ROM file), which the scanner leaves alone, so `beyond`'s first
  two lines are confirmable (the `beyond` rule). melonDS's docstring already names both (melonds.py:8–9) and is
  unchanged.
- **`beyond`, line by line** (Task 2's rule: every file a line names is named by the module's docstring or by a
  stored place, every folder it names is a place, and nothing contradicts the line). Each was also checked on the
  clone:
  - melonDS 1, "controller_config.json, the binds": docstring "The private binds file controller_config.json"
    (melonds.py:8). Clone: `SharedPreferencesSettingsRepository.kt:72`, `:78` (`File(context.filesDir, …)`).
    Confirmable.
  - melonDS 2, "rom_data.json, the per-ROM settings": docstring "the per-ROM rom_data.json" (melonds.py:9). Clone:
    `FileSystemRomsRepository.kt:48`, `:192`. Confirmable.
  - WatermelonDS 1, "controller_config.json, the binds": docstring's new sentence, "the private binds file
    controller_config.json" (watermelonds.py:14–15). Clone: `SharedPreferencesSettingsRepository.kt:101`, `:152`.
    Confirmable after this change (Task 2 dropped it for want of exactly this).
  - WatermelonDS 2, "rom_data.json and the per-ROM .opts files": docstring "the per-ROM rom_data.json" (:15) and
    "the per-ROM .opts" (:13). Clone: `FileSystemRomsRepository.kt:65`, `:280`; `.opts` at `:525`. Confirmable.
  - WatermelonDS 3, "shader_compile_times.xml, free-keyed": docstring "the free-keyed shader_compile_times.xml"
    (:13–14). Clone: `ShaderCompileTimeStore.kt:38` (`PREFERENCES_NAME = "shader_compile_times"`), `:21`, `:28`
    (keys computed by `key(presetPath, backend)`). Confirmable.
  - WatermelonDS 4, "melonDualDS.opts, the settings mirror, written from the default file while
    save_internal_config_as_file is on": docstring "the settings mirror's manager" (:5–6) and "The mirror file
    melonDualDS.opts" (:12–13); `save_internal_config_as_file` is a stored key. Clone: `SettingsBackupManager.kt:44`
    (`SETTINGS_MIRROR_ENABLED = "save_internal_config_as_file"`), `:83–86` (no write unless it is on), `:147–149`
    (writes `filesDir/melonDualDS.opts`), `:207` (from `preferences.all`), and `di/MelonModule.kt:73–74` hands it the
    default `SharedPreferences`. Confirmable.
- **`_INCLUDE` gains `\b`** (the rulings, from Task 2's re-review): without it `myinclude(":app")` matched as a
  module with no call and cancelled out an include the sweep couldn't read. One assertion beside the include tests
  in `tests/test_scan_android.py` (`include(":common", ":x")\nmyinclude(":app")` with a marked file under `x/src/main/`
  raises "an include the scanner can't read").
- **Review fix round: the unread reasons say what each file does** (the controller's wording, verbatim). The plan's
  reasons were false for some files: the General and Input fragments write nothing, and three of the five migration
  entries rename nothing. A reason is the scanner's only record of what it skips. Each new reason was checked on
  the clones before it was written in:

  | file (app) | reason | clone evidence |
  |---|---|---|
  | `GeneralPreferencesFragment.kt`, `InputPreferencesFragment.kt` (both) | "a screen fragment: it reads by keys its screens declare and writes none" | no setter in any of the four; reads by element key (melonDS General :100, Input :60; fork General :107, Input :66), the fork's General also `getBoolean("ra_hardcore_enabled", false)` :126 |
  | `VideoPreferencesFragment.kt` (fork) | "a screen fragment: it writes video_retroarch_shader_source, a key the repository reads, and keys its screens declare" | `putString("video_retroarch_shader_source", …)` :1079 (the repository reads it at :840; the stored scan holds it); `remove("video_retroarch_shader_preset")` :1017 |
  | `Migration6to7.kt` (both) | "a one-time upgrade step: resets bios_dir, rom_search_dirs and sram_dir to empty sets" | `putStringSet(…, emptySet())` :15–17 in both |
  | `Migration34to35.kt` (both) | "a one-time upgrade step: renames input_show_soft to soft_input_behaviour" | read :15, `remove` :16, `putString("soft_input_behaviour", …)` :23 in both |
  | `Migration40to41.kt` (fork) | "a one-time upgrade step: trims ra_username" | `getString("ra_username", null)` :14, `putString("ra_username", raUsername.trim())` :17 |
  | `PreferenceFragmentHelper.kt` (both) | "persists picker grants and reads or writes picks through the element's key; names no key" | reads by `preference.key` (melonDS :83–85, fork :89–91); the fork writes a picked folder set through the element (`updatePersistedDirectories` :215) |

## Progress

- 2026-10-17 00:00 CDT: Step 2: `tests/melonds_tree.py` gains `MARKED`, `LISTENER`, the helper's marker line, the
  General fragment's `LISTENER` and the three module stubs; `tests/test_scan_watermelonds.py` gains `RECEIVER_KT`,
  `SETTINGS_KTS`, the settings file, the receiver, `LISTENER` on its Input and Video fragments, the unread stubs,
  four `CODE_KEYS`, the total 59 and the brief's four tests. Step 3: `uv run pytest -q tests/test_scan_watermelonds.py`
  stopped at collection, `AttributeError: module 'reap.scan.apps.watermelonds' has no attribute 'RECEIVER'`. With
  `RECEIVER` alone added: `4 failed, 18 passed` (`test_screen_and_code_keys_land_in_their_files`: the four receiver
  keys missing; `test_the_release_receiver_is_read`: `StopIteration`; the new-class and new-set tests: `DID NOT RAISE
  ScanError`; the quiet-sweep test passes vacuously while `unread` is empty). Step 4: the `Spec`'s fields, the
  receiver as a code file, the docstring; `22 passed in 0.21s`.
- 2026-10-17 00:01 CDT: Step 5: melonDS's made-up settings file and unread stubs, then the brief's test:
  `uv run pytest -q tests/test_scan_melonds.py` `1 failed, 48 passed` (`DID NOT RAISE ScanError`). melonDS's `Spec`
  fields and `BACKUP_MANAGER`: melonDS and WatermelonDS files `71 passed`. The `_INCLUDE` assertion first:
  `uv run pytest -q tests/test_scan_android.py` `1 failed, 34 passed` (`DID NOT RAISE ScanError`); with `\b`:
  `35 passed`.
- 2026-10-17 00:02 CDT: Step 6: `uv run pytest -q tests/test_scan_melonds.py tests/test_scan_watermelonds.py
  tests/test_scan_android.py tests/test_scan_apps.py` `107 passed in 0.16s` (49 + 22 + 35 + 1, each file run alone).
- 2026-10-17 00:02 CDT: Step 7: the SDD scratch `task3/offline.py` (a `Tree` over each clone: `read` opens the file
  as UTF-8, `paths` walks with `os.walk` skipping `.git`; the clones only read) printed:
  - `melonds: 60 keys in 7 places; byte-identical`
  - `watermelonds: 129 keys in 9 places`, no ScanError; against the stored scan: `stored 128 keys in 9 places;
    offline 129 in 9`, one added key, `video_vulkan_fastpath_enabled`, bool, default `false`, at
    `app/src/release/java/me/magnum/melonds/debug/ReleaseStateCommandReceiver.kt:108`; nothing removed or changed;
    places equal.
  - The case set, counted apart from `sweep`'s loop (marked `.kt`/`.java` files under a built set of an included
    module): melonDS 17 (5 code files, 2 opened, 1 editor, 9 unread), WatermelonDS 28 (12 code files, 2 of them also
    opened; 2 opened only; 1 editor; 13 unread; the per-file list is in the SDD report); no file covered by none;
    every unread entry matches a marked file in both (9 of 9, 13 of 13). The modules are `app`, `common`,
    `masterswitch`, `rcheevos-api` in both. The pre-flight's 17 and 28 are the same files.
- 2026-10-17 00:03 CDT: Step 8: `uv run pytest -q` `735 passed, 1 skipped in 3.95s`;
  `uv run --isolated --python 3.11 pytest -q` `735 passed, 1 skipped in 4.41s` (730 + 4 fork tests + 1 melonDS
  test). No warnings.
- 2026-10-17 00:17 CDT: review fix round: the new reasons in both `unread` tuples (Decisions);
  `test_the_sweep_is_quiet_and_a_new_class_touching_preferences_is_a_scanner_problem` (melonDS) also asserts
  that every unread fixture holds the marker. A mutation check: with melonDS's `FILES.update(...)` removed, `uv run pytest -q
  tests/test_scan_melonds.py tests/test_scan_watermelonds.py` gave `1 failed, 70 passed` (`KeyError` on
  `di/MelonModule.kt`), and the line was restored. `tests/melonds_tree.py`'s docstring now names the module
  stubs. `uv run pytest -q tests/test_scan_melonds.py tests/test_scan_watermelonds.py tests/test_scan_android.py`
  `106 passed in 0.24s`; Step 7's offline output is identical to the first run, line for line (`melonds: 60 keys in
  7 places; byte-identical`, `watermelonds: 129 keys in 9 places`); `uv run pytest -q` `735 passed, 1 skipped in
  3.97s`; `uv run --isolated --python 3.11 pytest -q` `735 passed, 1 skipped in 4.15s`.

## Open / blocked

- **For Task 4:** WatermelonDS's stored scan is now one key behind the scanner (`video_vulkan_fastpath_enabled`,
  New at `ReleaseStateCommandReceiver.kt:108`), to be re-accepted there. melonDS's needs nothing.
- **For Task 4's docs:** scanning.md's starting-facts row for WatermelonDS (docs/topics/scanning.md:467) says its
  "exported broadcast receiver" is a route candidate, not a place: still true, but it doesn't say the scanner now
  reads the receiver's keys.
