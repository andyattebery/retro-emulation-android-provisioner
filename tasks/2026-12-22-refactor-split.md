# P2 refactor: split `android.py`, `appdata.py`, `step.py`

## Status: Done
Started: 2026-12-22 12:58 CST · Updated: 2026-12-22 13:16 CST
All three modules are split on `claude/refactor-split-a694be`, one commit each; both suites match the baseline. Not
merged: the merge is the orchestrator's.

## Goal
Piece P2 of `plans/2026-12-22-gc-ps2-rp5.md`: three modules split with no change in behaviour, so the four scanner
threads and two settings threads stop editing the same files. The backlog lines it completes: "2026-10-17 impl-07,
updated 2026-10-19 impl-06" (split `reap.appdata`), "2026-10-16 watermelonds-scanner → the next `preferences` app's
scanner" (generic Android readers out of the melonDS-family module), "2026-11-09 impl-09 final review → the next
plan that touches them, as its first commit" (split `step.py` and `appdata.py`, fold the "no folder known" note).

Done: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q` pass with the baseline count;
`tests/test_architecture.py` passes; one commit per module on `claude/refactor-split-a694be`; the old-to-new map
below; the completed backlog lines removed.

## Baseline (main at 9a34a4a)
- Python 3.13: 1208 passed, 1 skipped.
- Python 3.11 (`--isolated`): 1208 passed, 1 skipped.

## Decisions
- **Names moved unchanged, the leading underscore too.** `_check` in `appdata/common.py` or `_moves` in
  `settings/moving.py` is imported by its siblings; the underscore now says private to the package. Renaming would have
  touched every body for nothing, and the old name still finds the function.
- **`android.py` stays the generic module, and the family's part is new (`melondsfamily.py`),** since a new scanner looks
  for the Android readers under that name. The cost is test edits: `android.PKG` is `melondsfamily.PKG`, and so on.
- **A `Layout` and a split `Spec`, not only moved functions.** Seven readers read melonDS's paths as module constants, so
  moving functions alone would have left them tied to its tree. They now take `layout=`, keyword-only.
  `melondsfamily` binds them to its own (`functools.partial`), so its scan and the tests call them as before.
  `android.Spec` holds what the generic readers read; `melondsfamily.Spec` extends it with the places' tokens.
- **The key helpers went into the `Spec`** (`helpers`), as the watermelonds final review ruled (Final Minor 8). Left at
  module level, ARMSX2's and Flycast's threads would both have edited one dict in `android.py`.
- **The sweep looks for modules beside the settings file** (`Layout.settings`). That is the repository's root for
  melonDS, as before, and `platforms/android/` for ARMSX2; without it that field would only have worked at the root.
- **`appdata/__init__.py` has no `__all__`,** one name per line where a list is long: a second list of the same names is
  one more place for two threads to conflict.
- **`folders.py` and `cores.py` are two modules,** as `data/folders.json`, `data/cores/` and `scan/` have them. The
  questions asked of a stored scan's facts (`find_key`, `own_files`, `check_raw_value` and the rest) went to `scan.py`,
  since they take facts and no mapping. Each vocabulary sits with its owner (`FORMATS` in `scan.py`, `ENCODERS` in
  `mapping.py`), so adding a format and adding an encoder touch different files.
- **`AppWork`, `_lost` and `_listing` went to `settings/files.py`:** `scoped`, `moving` and the step all use them, and
  leaving them in `step.py` would have made an import cycle. `AppWork` can still be imported from `reap.settings.step`.
- **`_close`, `_Closing` and `sleep` stay in `step.py`:** the tests replace `reap.settings.step.sleep`.
  `_move_folders` takes the closing as a callable.
- **The methods became functions** that take what they used of `self`: `apps`, `settings`, `move_files`.

## Old-to-new map
Line numbers in older notes and backlog lines are the old files' (`git show 9a34a4a:<path>`).

### `src/reap/scan/apps/android.py`
Stays, generic: `Reader`, `ANDROID`, `APP`, `Helper`, `CodeFile`, `Unread`, `xml`, `resource_text`, `constants`,
`argument`, `literal`, `compatible`, `code_keys`, `fill_default`, `named_preferences_file`, `_no_named_key`, `_body_end`,
`_whole_call`, `_resolve`, `_route`, `_record`, and the patterns they use.

| old | new |
|---|---|
| `Resources(read)`, `read_screen`, `screens`, `kind`, `custom_kind`, `screen_keys`, `sweep` | `android`, each with a required keyword `layout=`; `Resources`, `screens`, `custom_kind`, `screen_keys` and `sweep` bound to melonDS's tree in `melondsfamily` |
| `default_preferences_file(read, prefs, places, where)` | `android.default_preferences_file(read, module_path, prefs, places, where)` |
| `Spec`: `code_files`, `constants_from`, `secrets`, `row_classes`, `built`, `unbuilt`, `markers`, `unread`, `beyond` | `android.Spec` (keyword-only), with a new `helpers` |
| `Spec`: `source`, `flavor`, `named_files`, `saves_tokens`, `rom_branch`, `states_tokens`, `rom_tokens`, `sram_tokens`, `grant_tokens`, `bios_places` | `melondsfamily.Spec(android.Spec)` |
| `KNOWN_HELPERS` | `melondsfamily.KNOWN_HELPERS`, the default of its `Spec.helpers` |
| `_HELPER_CALL`, `_ANY_HELPER_CALL` | `android._helper_calls(names)` |
| every path constant (`JAVA`, `PKG`, `APP_CONFIG` … `BACKUP_MANAGER`), `MAIN_SCREEN`, `SCREEN_DIRS`, `ARRAYS`, `STRINGS`, `THEME_STRINGS`, `THEME_STRINGS_V29`, `SETTINGS` | `melondsfamily`; those the readers need are in `melondsfamily.LAYOUT` |
| `BiosPick`, `scan`, `declared`, `roms`, `saves_and_states`, `bios`, `sizes`, `int_constant`, `build`, `no_suffix`, `version`, `input_mode`, and their patterns (`_INT_CONST`, `_APP_ID`, `_TARGET`, `_VERSION`, `_ASSEMBLE`, `_RELEASED_BLOCK`, `_BIOS_BLOCK`, `_BIOS_ENTRY`, `_BIOS_FUNCTION`, `_HEX_SIZE`, `_BIN_NAME`) | `melondsfamily` |
| (new) | `android.Layout`, `melondsfamily.LAYOUT` |

A new scanner makes an `android.Layout` and an `android.Spec` (or a subclass) and calls the readers; `melondsfamily.scan`
shows the order. What the readers still assume: classes and fragments are Kotlin files (`.kt`) under one source folder;
screens are preference XML with the elements in `_BUILT_IN` (no `SwitchPreferenceCompat`, no `CheckBoxPreference`) or
the master-switch library's; `named_preferences_file` wants `Context.MODE_PRIVATE` spelled out; `include(":module")`
names one module per call in a Kotlin settings file.

### `src/reap/appdata.py` → `src/reap/appdata/`
Import from `reap.appdata` as before; add a new public name to its module and to `__init__.py`.

| module | holds |
|---|---|
| `common.py` | `BUTTONS`, `SLOTS`, `text`, `data_dir`, `_check`, `_path`, `_text_field`, `_record`, `_QUOTE_IT`, `_drop_none`, `_json`, `_lines`, `_write_atomic` |
| `scan.py` | `FORMAT`, `KINDS`, `PURPOSES`, `FORMATS`, `BASES`, `WHENS`, `VOLUMES`, `MOVED_BY`, `KEPT`, `SCOPES`, `LAYERINGS`, `KEYS_FROM`, `TAKES`, `TYPES`, `AUTODETECT`, `VALUES_FROM`, `_PLACEHOLDERS`; `Condition`, `Alternative`, `Mover`, `BiosFile`, `Place`, `ListRule`, `Key`, `Build`, `Source`, `Input`, `Command`, `System`, `Facts`, `Scan`, `StoredScan`; `key_item`, `place_item`, `system_item`; `place_json`, `key_json`, `command_json`, `system_json`, `input_json`, `dump_stored`, `save_stored`, `load_stored` and their `_…_json` and `_…_from` helpers; `own_files`, `raw_files`, `data_folder_moves`, `_numbered`, `find_key`, `_HEX`, `_LINE_FORMATS`, `check_raw_value` |
| `settings.py` | `SETTING_TYPES`, `Setting`, `_refuse_repeats`, `load_settings` |
| `mapping.py` | `ROUTES`, `ENCODERS`, `FIRST_RUN`; `Reviewed`, `Route`, `FirstRun`, `Chords`, `DeviceKey`, `Binds`, `Refusal`, `ByHand`, `Emulator`, `Mapping`; `_values`, `_checked_on`, `_read_mapping`, `_MAPPING_BLOCKS`, `_map`, `_binds_from`, `_unbound`, `_refusals_from`, `_block`, `load_mapping`, `_REVIEWED`, `save_reviewed`, `_hint`, `check_mapping` |
| `controller.py` | `CONTROLLER_FORMAT`, `ARRANGEMENTS`, `LABELS`, `SETTINGS_TABLES`, `SIGNS`, `_number`, `_DATE`, `Signal`, `Pad`, `Switch`, `Probed`, `Arrangement`, `Controller`, `_CONTROLLER_FIELDS`, `_built`, `controller_from`, `_signal_json`, `controller_json`, `dump_controller`, `save_controller`, `load_controller` |
| `folders.py` | `FOLDERS_FORMAT`, `Folders`, `dump_folders`, `save_folders`, `load_folders` |
| `cores.py` | `CORE_FORMAT`, `CoreSource`, `StoredCore`, `dump_core`, `save_core`, `load_core` |
| `apps.py` | `Apps` |

### `src/reap/settings/step.py`
| old | new |
|---|---|
| `AppWork`, `_lost`, `_listing` | `files.py` |
| `_FOUND`, `_key_folders`, `_keeping`, `_count`, `_inside`, `_waits`, `_picked_before`, `_names`, `_move` | `moving.py` |
| `SettingsStep._moves`, `._left` | `moving._moves(…, move_files)`, `moving._left(…, move_files)` |
| `SettingsStep._yours(run)` | `moving._yours(run, settings)` |
| `SettingsStep._refusals`, `._holds` | `moving._refusals(apps, …)`, `moving._holds(apps, …)` |
| `SettingsStep._move_folders` | `moving._move_folders` |
| `_written`, `_stacked`, `_runs`, `_cores`, `_below`, `_sets`, `_no_folder_notes`, `_with_settings`, `_level_notes` | `scoped.py` |
| `SettingsStep._scoped`, `._layered`, `._core_files` | `scoped._scoped(apps, settings, …)`, `._layered(apps, settings, …)`, `._core_files(apps, settings, …)` |
| `SettingsStep._listed`, `._layers` | `scoped._listed`, `scoped._layers` |
| `SettingsStep._frontend(run, …)` | `scoped._frontend(apps, run, …)` |
| the note text written twice | `scoped._no_folder_known(app, system)` |
| the two loops over the enabled systems | `scoped._enabled(values)`, which `_runs` filters by emulator and `_frontend` walks |

Still in `step.py`: `SettingsWork`, `_controller`, `_build_notes`, `_access`, `_close`, `_Closing`, `_folders`, `_closes`,
`_lines`, `sleep`, `CLOSE_WAIT`, `LAUNCH_WAIT`, and `SettingsStep`'s `plan`, `_work`, `_reads`, `_files`, `apply`,
`_apply_app`, `_write_files`, `_write`.

## Progress
- 2026-12-22 13:00 CST — read CLAUDE.md, spec.md, architecture.md, the three backlog lines and the watermelonds
  final-review ruling (Final Minor 8: "split generic readers from melonDS-family places; helpers into the `Spec`").
  Baseline taken on both Pythons.

- 2026-12-22 13:07 CST — `android.py` split, commit 381f0ff. Both suites 1208 passed, 1 skipped. The tests change only in
  which module a name is read from.
- 2026-12-22 ~13:10 CST — `appdata.py` split, commit 5ec8c9f. All 140 top-level definitions are AST-identical to the
  old file's, no comment is lost, and every public name still imports from `reap.appdata`. No row changes in the layer
  table, and `tests/test_architecture.py` passes.
- 2026-12-22 13:15 CST — `step.py` split, commit fe39431. Every changed line was listed against the old file: only
  signatures, `self.` references, imports, docstrings and the two folds differ. Both suites 1208 passed, 1 skipped.
- 2026-12-22 13:16 CST — the old and the new scanners, run on melonDS 2.0.1's and WatermelonDS 0.8.0.rc3's real source at
  the stored commits, give the same facts and the same `where`, and both equal the stored scans (60 and 141 keys). A
  throwaway script ran the generic readers on a made-up app under `platforms/android/` with no helpers: screens,
  code keys and the sweep work, and an unknown helper is a scanner problem.

## Open / blocked
- Nothing blocks. Left over, in `tasks/backlog.md`: no test covers a `Layout` with its settings file in a subfolder or a
  `Spec` with no helpers (this task added no tests); older backlog lines still name `step.py` and `appdata.py` for code
  that moved; `settings/places.py` imports `absolute` and doesn't use it.
