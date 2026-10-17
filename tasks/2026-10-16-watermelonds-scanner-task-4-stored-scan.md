# watermelonds-scanner task 4: WatermelonDS's stored scan

## Status: Done
Started: 2026-10-16 16:18 CDT · Updated: 2026-10-16 16:49 CDT
WatermelonDS `0.8.0.rc2` (`6f716d7`) accepted with no scanner change: 128 keys in 9 places. Every Step 2 group
matches the rulings' measured groups; `--reviewed` reproduces, a rescan says No change, the other four stored scans
still reproduce; docs done; suite 708 passed, 1 skipped on 3.13 and 3.11; committed on `watermelonds-scanner` with
this file, then review fix round 1 (the receiver's missing read-back, `writing.md`'s grant rule narrowed to folder
grants, three task-file fixes).

## Goal

Task 4 of the watermelonds-scanner plan (`plans/2026-10-16-watermelonds-scanner.md`, Task 4), run as a subagent on
branch `watermelonds-scanner`: the WatermelonDS scanner's first real run. Resolve the pack's pick through the GitHub
API, scan the fork's source from GitHub, compare the result with melonDS's stored scan (`melonds.scan.json`, through
a script), `accept`, check that the scan is deterministic, record the facts in `docs/topics/scanning.md`,
`writing.md`, `devices.md`, `defaults.md` and `docs/spec.md`, and commit `src/reap/data/apps/watermelonds.scan.json`
and `watermelonds.yaml`. Requirements: the plan's "### Task 4" section ("the brief" below is that section's text, as
handed to this subagent), amended by the controller's six rulings, each recorded under Decisions as it was applied.

## Decisions

- **Accept before comparing.** The brief runs the comparison script "after Step 3". A scanner miss would have meant a
  fix and a re-accept, which replaces both files. None was needed.
- **No scanner change.** Step 1 raised no scanner problem, and no Step 2 group shows a real key missing; every group
  matches the rulings' measured numbers. So the commit holds no reader, `Spec` or test file.
- **Ruling 1, the added keys' split:** measured 63 in the default file, 5 in the tracker file, 1 in the debug file
  (69). The brief's 64 still counted `input_show_soft`; 63 is written below.
- **Ruling 2, the receiver's reads:** the record below says the receiver reads two keys internally; the plan's
  "reads nothing back", which meant no read-back for reap, is kept beside them (review fix round 1). Both reads
  checked in the `0.8.0.rc2` source (`ReleaseStateCommandReceiver.kt:51`, `:107-108`; the constants at `:1323`,
  `:1325`). The ruling's "nothing in `app/src` writes `video_vulkan_fastpath_enabled`, no screen declares it" is its
  own measurement: the screens part re-checked here (no `android:key` of the 14 screens names it), the "nothing
  writes it" part not re-run, since a whole-tree `git grep` would fetch every blob. The receiver is not one of
  the `Spec`'s code files (`watermelonds.py`), and the stored scan has no `fastpath` key. The user's line is under
  For the user.
- **Ruling 3, `devices.md`'s second check-8 row: left as it is.** That row is in `### Results` ("Results says what
  each showed", `devices.md:110`), and reads `| 8 | deferred to the settings revision | the Thor |`. It records that
  check 8 hasn't been run and waits for the settings revision. The first table's edit narrows what check 8 checks
  (both screens with the settings at their defaults) and adds the routes for a needed change; it runs no check. The
  check is still unrun, and still the settings revision's (the plan's "After the run" lists "check 8 with the
  defaults" for when the user next holds the Thor), so the Results row stays true.
- **Ruling 4:** Step 6 measured 708 passed, 1 skipped on both Pythons, Task 3's count.
- **Ruling 5:** no ScanError; the pick is still `0.8.0.rc2`.
- **Ruling 6:** `scan watermelonds` cached pack `v8.0.1` at `var/cache/packs/v8.0.1/pack.json` and the fork's source
  under `var/sources/github.com/SapphireRhodonite/WatermelonDS`. RetroArch's, ES-DE's and PPSSPP's sources weren't
  in this worktree's cache, so Step 4's `--reviewed` runs fetched them. Whether `GITHUB_TOKEN` is set wasn't
  checked; the API calls succeeded.
- **`writing.md`'s new sentence goes after the sentence that tells grants apart by `marker`** ("Where the app holds
  more than one grant, …"), before "Where `dumpsys` doesn't show the grant, …". The bullet has two sentences
  naming `marker`; the plan's "its sentence on `marker`" is read as the first, because the new sentence's
  "every folder grant that is no other place's" builds on telling grants apart, and the `dumpsys` fallback then
  stays last, covering both. The bullet re-wrapped within the file's 110 columns. Its wording is the review's
  (below), not the plan's.
- **Review fix round 1 (the controller's five findings).**
  - The receiver record keeps ruling 2's two reads and says again what the plan's "reads nothing back" meant: the
    receiver gives reap no read-back, its results going to logcat only (the research, F). That is the fact phase 3's
    gate needs: the mirror is a read-back candidate, the receiver isn't. Checked: no `setResult…` call in
    `ReleaseStateCommandReceiver.kt`.
  - `writing.md`'s sentence named every grant as a candidate, which, as the review found, also caught a file pick
    (the DSi camera's static image, a persisted read grant on a file, in both apps; not re-checked here) and folder
    picks that are deliberately not places (WatermelonDS's DLDI SD card folder and RetroArch shader root). The
    controller's ruling: it names folder (tree) grants only, and says the list may include a picked folder reap
    doesn't track, and you say which are ROM folders. Replaced, not annotated.
  - The Goal cites the plan's Task 4 section, not the run's ignored brief and rulings files.
  - The added groups point at the research's table of every group's keys. The review named it H's; the table is in
    the research's C ("Against melonDS's 60 stored keys"), and H points to it, so the pointer names C.
  - The receiver record gains the research F's `SET_FRAME_LIMIT_SPEED` note, checked in the source.
- **Re-wraps.** `spec.md`'s Status paragraph, `writing.md`'s two bullets and `defaults.md`'s DS paragraph were
  re-wrapped around the brief's texts; every new prose line is at most 110 columns. The two table rows are single
  lines, as the tables' other rows.

## Progress

- 2026-10-16 16:18 CDT: read the brief, the rulings, the plan's Global Constraints, `docs/spec.md`,
  `docs/architecture.md`, `docs/topics/scanning.md`, the model task file
  (`tasks/2026-10-15-melonds-scanner-task-3-stored-scan.md`), Task 3's task file and the research's F and H.
- 2026-10-16 16:18 CDT: Step 1, `uv run python -m reap.scan apps scan watermelonds`: `watermelonds 0.8.0.rc2
  (6f716d7) against no stored scan` / `No stored scan yet: 128 keys in 9 places. Accept to store them.`, exit 0.
  The pack's pick is still `0.8.0.rc2` (pack `v8.0.1`, cached under `var/cache/packs/`). No scanner problem on the
  real source.
- 2026-10-16 16:19 CDT: Step 3 before Step 2 (the brief runs the comparison "after Step 3"), `uv run python -m
  reap.scan apps accept watermelonds`: `watermelonds: accepted 0.8.0.rc2 (6f716d7): 128 keys in 9 places`, exit 0.
  `watermelonds.yaml` is the header comment, `reviewed: {"release": "0.8.0.rc2", "commit":
  "6f716d78527490623ea773356f074bb6a51a853d", "version": "0.8.0.rc2"}` and `settings: {}`.
- ~2026-10-16 16:21 CDT: Step 2 compared (section below) with `compare.py` and `group_added.py` in the session's
  scratch folder (`task4/`), each run as `uv run python <script> src/reap/data/apps/melonds.scan.json
  src/reap/data/apps/watermelonds.scan.json`. Every group matches the rulings' measured groups. The records'
  source lines checked in the `0.8.0.rc2` source, read from reap's cache with `git show` of named files only.
  Nothing shows the scanner missing a real key, so no scanner change and no re-accept.
- ~2026-10-16 16:23 CDT: Step 3's checks by eye, printed by `check.py` over the stored scan, and the screens'
  `android:key`s counted by `screen_keys.py` over the variant's 14 preference screens; every item holds (list
  below).
- 2026-10-16 16:24 CDT: Step 4. `scan watermelonds --reviewed`: `watermelonds 0.8.0.rc2: reproduces the stored
  scan`, exit 0. `scan watermelonds`: `watermelonds 0.8.0.rc2 (6f716d7) against the stored scan (0.8.0.rc2)` / `No
  change.`, exit 0. `scan melonds --reviewed`: `melonds 2.0.1: reproduces the stored scan`; `scan retroarch
  --reviewed`: `retroarch v1.22.2: reproduces the stored scan`; `scan esde --reviewed`: `esde v3.5.0: reproduces the
  stored scan`; `scan ppsspp --reviewed`: `ppsspp v1.20.4: reproduces the stored scan`; each exit 0.
- ~2026-10-16 16:27 CDT: Step 5. `scanning.md`: WatermelonDS's Starting facts row replaced by the brief's (taken
  from the brief by line, `Scanned 2026-10-16`, the date `accept` ran, `date +%F`). `writing.md`: the grant-table
  bullet gains the set-of-folders sentence (placement in Decisions); the Hotkeys note as the brief gives it.
  `spec.md`: Status names "RetroArch's, ES-DE's, PPSSPP's, melonDS's and WatermelonDS's scanners and stored scans",
  `Updated 2026-10-16` (the day of the commit). `devices.md`: open check 8's row as the brief gives it (taken from
  the brief by line); the Results row left (ruling 3, Decisions). `defaults.md`: the DS paragraph's two sentences
  replaced, the open-check sentence kept. `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`:
  4 passed.
- 2026-10-16 16:28 CDT: Step 6. `uv run pytest -q` (3.13.16): 708 passed, 1 skipped; `uv run --isolated --python
  3.11 pytest -q` (3.11.17): 708 passed, 1 skipped. `test_every_shipped_stored_scan_and_mapping_loads`
  (`tests/test_appdata.py:419`) globs `src/reap/data/apps/*.scan.json`, now five apps; it passes.
- 2026-10-16 16:34 CDT: self-review (in the report), then Step 7: the two data files, the five docs and this file,
  added by name and committed on `watermelonds-scanner`. No reader, `Spec` or test file changed.
- 2026-10-16 16:49 CDT: review fix round 1 (two Important, three minor; Decisions). `writing.md`: the grant-table
  bullet's set-of-folders sentence replaced by the ruling's wording (folder grants only; the list may include a
  picked folder reap doesn't track; you say which are ROM folders), re-wrapped; read back, the bullet has that one
  rule sentence and the `dumpsys` fallback still last. This file: the receiver record (no read-back, the
  `SET_FRAME_LIMIT_SPEED` formatting, checked at `ReleaseStateCommandReceiver.kt:198-204`), the Goal's citation, the
  added groups' pointer, the ROM-set record. `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`:
  4 passed. Committed with the doc.

## Step 3's checks by eye

Printed by `check.py`, each item compared with the brief's text; every item holds:
- LF only (0 CR), final LF, 150 lines; top level in the order `format`, `app`, `build`, `source`, `version`,
  `places`, `input`, `systems`, `keys`;
- `format` 5; `build` `{"package": "me.magnum.melondualds", "flavor": "gitHubProd", "target_sdk": 36}`;
  `source.repository` `https://github.com/SapphireRhodonite/WatermelonDS.git`, `source.release` `0.8.0.rc2`,
  `source.commit` `6f716d78527490623ea773356f074bb6a51a853d`; `version` `0.8.0.rc2`; `input` `{"autodetect":
  "by_keycode", "modifier": null}`; `systems` `null`;
- the 9 places `bios_ds`, `bios_dsi`, `debug_command_state.xml`, `hardcore_offline_loss_tracker.xml`,
  `me.magnum.melondualds_preferences.xml`, `preferences-github.xml`, `roms`, `saves`, `states`;
- `saves`: `at` `[{"base": "beside_rom", "when": "in_roms"}, {"base": "app_external", "path": "saves", "when":
  "always"}]`, one mover `{"by": "picker", "kept": "grant", "needs": [{"file":
  "me.magnum.melondualds_preferences.xml", "key": ["use_rom_dir"], "is": "false"}]}`;
- `states`: `at` `[{"base": "saves", "when": "always"}]`, moved by `{"by": "preference", "name":
  "save_state_location"}`;
- `bios_ds` holds `bios7.bin` `[16384]`, `bios9.bin` `[4096]`, `firmware.bin` `[131072, 262144, 524288]`, no marker;
  `bios_dsi` holds `bios7.bin` `[65536]`, `bios9.bin` `[65536]`, `firmware.bin` `[131072]`, `nand.bin` with no sizes,
  `"marker": "nand.bin"`;
- `roms` at `[{"base": "none", "when": "always"}]`, moved by `{"by": "picker", "kept": "grant"}`;
- the four preference files `kind: file`, `format: preferences`, `keys_from: own`, at `private`
  `shared_prefs/<name>`, `moved_by` `[]`;
- exactly five keys carry `"secret": true`: `firmware_settings_nickname`, `ra_profile_username`, `ra_token`,
  `ra_username` in the default file, `user_id` in the tracker file;
- `theme`: `values` `light` `Light`, `dark` `Dark`, `system` `System default`; `"default": "light"`;
- `video_renderer`: four values (`software`, `opengl`, `vulkan`, `compute`); `audio_latency` `"default": "low"`;
- the seven `picker_uri` keys are exactly `bios_dir`, `dsi_bios_dir`, `sram_dir`, `rom_search_dirs`,
  `dsi_camera_static_image`, `system_dldi_sd_card_dir`, `video_retroarch_shader_root`, all in the default file,
  none with a default;
- `dual_screen_preset`: `string`, `"default": "off"`; `external_display_mode`: `enum`, `"default": "melon_dual_ds"`,
  values `mirror` `Mirror`, `melon_dual_ds` `WatermelonDS`;
- `github_check_for_updates` and `github_update_channel` are in the default file only; `preferences-github.xml`
  holds `github_updates_last_check` (`int`, `-1`) and `github_updates_skip_version` (`string`);
- 89 keys have a `label`, all in the default file; the other 39 (31 in the default file, 2, 1 and 5 in the small
  files) have none. Against the source (`screen_keys.py` over the 13 `pref_*.xml` screens of `app/src/main/res/xml/`
  and `app/src/gitHub/res/xml/pref_general_updates.xml`, which overrides main's for the variant): 122 distinct
  `android:key`s; the 89 labelled keys are all among them; the other 33 are rows, categories and screen links
  (`backup_settings`, `settings_home_*`, `video_vulkan_category`, …), 32 of them not in the scan, and
  `video_retroarch_shader_source`, a plain `Preference` with `android:persistent="false"` (`pref_video.xml`) whose
  key the video preferences fragment writes (`VideoPreferencesFragment.kt:1079`) and the settings repository reads
  (the scan's `where`, `SharedPreferencesSettingsRepository.kt:840`), so it is stored as a code-only key with no
  label. So every screen key has a label and no code-only key has one;
- no key has `per_game`, `saved` or `list`; the fields used are `file`, `key`, `type`, `default`, `values`, `label`,
  `secret`.

## Comparison with melonDS's stored scan (Step 2)

The earlier project has no WatermelonDS file, so the starting facts are melonDS's stored scan. Files matched by role
(melonDS's `me.magnum.melonds_preferences.xml` against WatermelonDS's `me.magnum.melondualds_preferences.xml`), the
others by name; a key is "same" when its type, default, values, label and `secret` are all equal (`compare.py`).

- **melonDS** (`2.0.1`): 60 keys in 7 places. Default file 57 (bool 18, enum 16, int 9, `picker_uri` 5, string 9;
  50 labelled), `preferences-github.xml` 3 (bool 1, int 1, string 1).
- **WatermelonDS** (`0.8.0.rc2`): 128 keys in 9 places. Default file 120 (bool 49, enum 26, int 15, `picker_uri` 7,
  string 23; 89 labelled screen keys, 31 code-only; the stored scan doesn't tell a `long` from an `int`, the research
  counts 9 + 6), `preferences-github.xml` 2 (int 1, string 1), `debug_command_state.xml` 1 (string 1),
  `hardcore_offline_loss_tracker.xml` 5 (int 2, string 3).

| group | measured | expected (brief, rulings) | names |
|---|---|---|---|
| same | 55 | 55 | 53 in the default file, 2 in `preferences-github.xml` (`github_updates_last_check`, `github_updates_skip_version`) |
| changed | 4 | 4 | `audio_latency` default `medium` → `low`; `video_filtering` + `scanlines` ("Scanlines"), `retroarch` ("RetroArch (.slangp)"); `video_internal_resolution` + `12`, `16`; `video_renderer` + `vulkan`, `compute`. In each of the three, melonDS's values come first, in order, with their labels unchanged |
| gone | 1 | 1 | `preferences-github.xml` `github_check_for_updates` (`bool`, `true`) |
| added | 69 | 69 | 63 in the default file, 5 in the tracker file, 1 in the debug file (ruling 1's split) |

60 = 55 + 4 + 1; 128 = 55 + 4 + 69.

**Added, by what they do** (`group_added.py`: the groups cover the 69 exactly, each name once). Every group's keys
are named in the research's table, `tasks/2026-10-16-watermelonds-research.md`, C, "Against melonDS's 60 stored
keys", the table H's "added 70 (C, table)" points to; the table's 17 rows name 70 keys: these 69 and the legacy
`input_show_soft`.

| file | group | n |
|---|---|---|
| default | dual screen and external display | 10 |
| default | Vulkan and drivers (with `rendered_ir_position`, the research's grouping) | 8 |
| default | RetroArch shaders | 6 |
| default | coverage hacks and 3D debug | 6 |
| default | renderer debug tools | 3 |
| default | speed and frameskip | 3 |
| default | audio (`audio_mute_on_fast_forward`) | 1 |
| default | saves and states | 3 |
| default | the settings mirror | 2 |
| default | DLDI | 3 |
| default | other system | 3 |
| default | ROM list | 2 |
| default | updates (`github_update_channel`) | 1 |
| default | RetroAchievements | 12 |
| tracker | RetroAchievements (`user_id`, `content_id`, `game_title`, `achievement_count`, `leaderboard_count`) | 5 |
| debug | the debug state (`last_rom_uri`) | 1 |

63 in the default file = 10 + 8 + 6 + 6 + 3 + 3 + 1 + 3 + 2 + 3 + 3 + 2 + 1 + 12.

**Places:** `bios_ds`, `bios_dsi` (its `holds` and marker), `preferences-github.xml`, `roms` and `states` identical;
the default file renamed after the package (only its `at` path differs,
`shared_prefs/me.magnum.melondualds_preferences.xml`); `saves` identical in shape, its `needs` naming the fork's
default file; two new small private files, `debug_command_state.xml` and `hardcore_offline_loss_tracker.xml`, each
`preferences` at `private` `shared_prefs/<name>`.

**Build, version, input:** package `me.magnum.melonds` → `me.magnum.melondualds`, version `2.0.1` → `0.8.0.rc2`;
flavor `gitHubProd` and target SDK 36 the same; input `by_keycode` with no modifier the same; `systems` `null` and
`format` 5 on both.

**Why:**
- **Changed.** `audio_latency`: the fork declares `low` (`app/src/main/res/xml/pref_audio.xml:59`) and shows the
  setting (`settings_audio_latency_enabled` is `true`, `res/values/feature_switches.xml:4`), where melonDS hid it and
  declared `medium`; the research found the fork's emulator reads it. The three value lists gain the fork's
  renderers, filters and resolutions.
- **Gone.** The fork's update check reads `github_check_for_updates` from the default file
  (`GitHubProdUpdatesRepository.kt:89`, `settingsPreferences.getBoolean(PREF_KEY_GITHUB_CHECK_FOR_UPDATES, true)`;
  `settingsPreferences` is the injected default preferences, `preferences-github` is `statePreferences`,
  `GitHubProdModule.kt:24-27`), where its screen writes it, so melonDS's dead second copy in `preferences-github.xml`
  is gone.
- **Added.** The fork's own features, by the groups above; `input_show_soft`, the legacy key the research's 70
  counted, is in neither scan.
- Nothing shows the scanner missing a real key: no melonDS key is gone but the one the fork moved, and every added
  key is in one group.

## For the WatermelonDS route, impl-07 and phase 3's gate

Checked in the `0.8.0.rc2` source, read from reap's cache (`git show` of named files at `6f716d7`), unless marked
"the research":
- **Defaults.** `theme` declares `light` (`pref_general.xml:13`) but the first start writes `system` on SDK 29 and
  later (`SharedPreferencesSettingsRepository.kt:295-303`, `if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q)
  "system" else "light"`). `enable_jit` declares `true` (`pref_system.xml:23`) but the code default is "a 64-bit ABI
  is available" (`:609-612`, `Build.SUPPORTED_64_BIT_ABIS.isNotEmpty()`). `internal_mac_address` is random on first
  start (`:305-314`, `MacAddress.randomDsAddress()`). `dual_screen_preset` is stored as `string` with default
  `off` (the helper's constant: `getEnumPreference(KEY_DUAL_SCREEN_PRESET, DualScreenPreset.OFF)`, `:1333-1335`;
  a code-only key is `string`), `external_display_mode` as `enum` with default `melon_dual_ds` (its screen). The
  stored defaults are the declared ones.
- **The ROM folder is a set:** each pick adds a folder (the research, D); the stored shape says one picked folder,
  and `writing.md`'s rule (Step 5) has `plan` take every folder grant that is no other place's as a candidate, a
  list that may include a picked folder reap doesn't track (the DLDI SD card and shader folders), with you saying
  which are ROM folders.
- **The release receiver** (`me.magnum.melonds.debug.ReleaseStateCommandReceiver`, declared in
  `app/src/release/AndroidManifest.xml` with `android:exported="true"` and no permission): it does nothing unless
  `adb shell setprop debug.melonds.release_state_commands 1` has been run since boot
  (`ReleaseStateCommandReceiver.kt:52`, the property at `:1339`); it is reached by explicit component
  (`-n me.magnum.melondualds/me.magnum.melonds.debug.ReleaseStateCommandReceiver`), with `--include-stopped-packages`
  after reap's close (Android's rules, the research); it writes 12 default-file keys (`video_renderer`,
  `video_internal_resolution`, `enable_jit`, `frameskip_mode`, `frameskip_manual_value`,
  `frame_limit_speed_multiplier`, `ra_enabled`, `ra_hardcore_enabled`, `audio_mute_on_fast_forward`,
  `video_renderer_debug_tools_enabled`, `video_renderer_debug_bgobj_enabled`,
  `video_renderer_debug_latch_trace_enabled`) with `commit = true` (13 put calls,
  `video_renderer_debug_tools_enabled` twice, each inside an `edit(commit = true)` on the injected preferences).
  `SET_FRAME_LIMIT_SPEED` writes `frame_limit_speed_multiplier` as `multiplier.toString()` of a `Float` extra
  (`:198-204`), so `1.0` where the stored enum value is `1` (Inferred from Kotlin's formatting, as the research's F
  says; `0.75`, `0.5` and `0.25` come out as stored, Inferred likewise): a fact for impl-07's raw-key validation
  and for this route. It reads two keys internally: `video_vulkan_fastpath_enabled` (a bool, default `false`, read
  as `legacyFastPathPreference` at `:107-108`; nothing in `app/src` writes it and no screen declares it, so it is not
  among the 128, the receiver not being one of the `Spec`'s code files) and `video_renderer_debug_tools_enabled`
  (`:51`, gating its non-configuration actions; among the 128). It gives reap no read-back: it sets no broadcast
  result (no `setResult…` call in the file), and its results go to logcat only (the research, F), so, unlike the
  mirror, it can't show reap what a key holds. It can't set folders, binds, hotkeys or the dual-screen keys. A
  candidate automation route for those 12 keys only, a debug facility a release may drop, not checked on a device
  (the research's F has the actions and extras).
- **The settings mirror** (`save_internal_config_as_file`, default off): while on, every default-file key but
  `ra_token`, `rom_search_dirs`, `bios_dir`, `dsi_bios_dir` and `settings_mirror_fallback_uri`
  (`SettingsBackupManager.kt:45-51`, skipped at `:208`) is written as JSON under `settings` in `melonDualDS.opts`
  (`:34`, `:193-212`), in the picked saves folder when `use_rom_dir` is off and `sram_dir` is set, else the folder
  `settings_mirror_fallback_uri` names, else the first ROM folder (`:157-163`); a dialog offers to restore it when a
  ROM or saves folder is picked; restoring overwrites cheats if the file has them (both the research, F). A candidate
  app-import route and read-back for the private settings, not checked on a device.
- **Every key is private,** in four SharedPreferences files under `shared_prefs/`, so WatermelonDS's settings reach
  it by hand unless the gate takes the receiver or the mirror.
- **The in-app backup** is switched off at `0.8.0.rc2`, as melonDS's: `backup_settings` and `restore_settings` are
  `app:isPreferenceVisible="@bool/settings_backup_restore_enabled"` (`pref_general.xml:59`, `:65`), `false`
  (`feature_switches.xml:3`).
- **The release asset** `WatermelonDS-0.8.0.rc2.apk` was uploaded by hand a day after the tag; its manifest matches
  `gitHubProdRelease`; nothing but that manifest ties the asset to the tag's source (the research, A and B; not
  re-checked here).

## For the user

- Whether the release receiver becomes a code file (which would add `video_vulkan_fastpath_enabled`, 129 keys) is a
  decision for phase 3's gate; this run keeps the design view's 128.

## Open / blocked

- WatermelonDS's routes are later work, with the user; the mapping holds `reviewed` and `settings: {}`.
- Device checks for when the user next holds the Thor are the plan's "After the run" (check 8 with the defaults, the
  receiver's `setprop` and one broadcast, the mirror's restore dialog, several ROM-folder grants in `dumpsys`).
