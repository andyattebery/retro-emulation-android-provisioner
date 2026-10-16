# melonds-scanner task 3: melonDS's stored scan

## Status: Done
Started: 2026-10-16 01:15 CDT · Updated: 2026-10-16 01:35 CDT
melonDS `2.0.1` (`5ec3648`) accepted with no scanner change: 60 keys in 7 places. Every difference from the
earlier data is explained and matches the rulings' measured groups; `--reviewed` reproduces, a rescan says No
change, the other three stored scans still reproduce; docs done; suite 656 passed, 1 skipped on 3.13 and 3.11;
committed on `melonds-scanner` with this file (`3e58841`), then the review fix round (the WatermelonDS row's
source mark, the Hotkeys note, the settled Release rules reason).

## Goal

Task 3 of the melonds-scanner plan (`plans/2026-10-15-melonds-scanner.md`, Task 3), run as a subagent on
branch `melonds-scanner`: the melonDS scanner's first real run. Scan melonDS-android's source from GitHub,
compare the result with the earlier project's `discovered/apps/melonds.json` (read-only, through a script),
`accept`, check that the scan is deterministic, record the facts in `docs/topics/scanning.md`, `docs/spec.md`
and `docs/topics/writing.md`, and commit `src/reap/data/apps/melonds.scan.json` and `melonds.yaml`. Brief:
`.superpowers/sdd/2026-10-15-melonds-scanner/task-3-brief.md`, with the controller's rulings in
`task-3-rulings.md` (Step 2's measured groups, three scanning.md additions, two records for the user).

## Decisions

- **Accept before comparing.** The brief allows it ("simplest is to run the script after Step 3"): a scanner
  miss would have meant a fix and a re-accept, which replaces both files. None was needed.
- **No scanner change.** Step 1 raised no scanner problem, and no Step 2 group shows a real key missing; every
  group matches the rulings' measured numbers. So the commit holds no scanner or test file.
- **The brief's Step 2 estimates, corrected by measurement** (the rulings had already corrected the first two):
  types differ on 16 (`string` → `enum`) plus 7 untyped, not "7"; `rom_sorting_mode`'s default is identical on
  both sides, not "differing only in quoting"; and the earlier data's 43 defaults are not "the 43 XML defaults"
  but 42 of them plus `rom_sorting_mode`'s code literal (Comparison, Defaults).
- **The Release rules clause gives a different reason from the rulings'.** The rulings say melonDS's rule is the
  highest `N.N.N` tag "because melonDS's pack entry is the fork WatermelonDS's, not this repository's". That
  doesn't hold: reap's `melonds` is `pack_id: me.magnum.melonds` (`src/reap/data/defaults.yaml:86`), whose pack
  entry is `overrideSource: GitHub`, `url: https://github.com/rafaelvcaetano/melonDS-android` (research A), this
  repository; WatermelonDS is its own entry, `me.magnum.melondualds`. The design view's decision 9 gives the
  actual reason: a git-only rule, as RetroArch's and PPSSPP's, which agrees with the pack's release today. The
  clause written: "melonDS's rule takes the highest `N.N.N` tag instead, which `git` reads without the GitHub
  API; its `beta-`, `alpha-` and `nightly-release` tags don't fit" (the tag shapes from `newest`'s docstring).
  Settled in review: the controller corrected its ruling to this reason (melonDS's pack entry is its own
  repository; the clause gives design decision 9's reason), and the clause stands.
- **Review fix round (controller's rulings).** The WatermelonDS Starting-facts row ends with "From melonDS's
  research, 2026-10-15": the table's rows are the earlier project's "unless marked otherwise", and this row's
  facts come from `tasks/2026-10-15-melonds-research.md`, against the earlier data, which listed it as a build
  from melonDS's repository. The Hotkeys note in `writing.md` names melonDS again among the earlier project's apps with no
  hotkey keys, which the earlier data did list, and states the outcome: melonDS still gets that one note (no
  hotkey key in the stored scan, `"modifier": null`), its eight actions being in a private binds file reap
  doesn't store.

## Progress

- 2026-10-16 01:15 CDT: read the brief, the rulings, the plan's Global Constraints, `docs/topics/scanning.md`,
  `docs/spec.md`'s Status, `docs/topics/writing.md`'s Hotkeys, and the two model task files.
- 2026-10-16 01:16 CDT: Step 1, `uv run python -m reap.scan apps scan melonds`: `melonds 2.0.1 (5ec3648)
  against no stored scan` / `No stored scan yet: 60 keys in 7 places. Accept to store them.`, exit 0. melonDS
  has tagged nothing newer than `2.0.1`. No scanner problem on the real source.
- 2026-10-16 01:16 CDT: Step 3 before Step 2 (the brief's "simplest"), `uv run python -m reap.scan apps accept
  melonds`: `melonds: accepted 2.0.1 (5ec3648): 60 keys in 7 places`, exit 0. `melonds.yaml` is the header
  comment, `reviewed: {"release": "2.0.1", "commit": "5ec3648d68382dea9c17d6fbf02544e5c2c0afed", "version":
  "2.0.1"}` and `settings: {}`.
- ~2026-10-16 01:18 CDT: Step 2 compared (section below) with a `python3 -I` script in the session's scratch
  folder; every group matches the rulings' measured groups. The route notes and the default sources checked in
  the `2.0.1` source, read from reap's cache. Nothing shows the scanner missing a real key, so no scanner change
  and no re-accept.
- ~2026-10-16 01:18 CDT: Step 3's checks by eye, printed by a second `python3 -I` script over the stored scan;
  every item found (list below).
- 2026-10-16 01:19 CDT: Step 4. `scan melonds --reviewed`: `melonds 2.0.1: reproduces the stored scan`, exit 0.
  `scan melonds`: `melonds 2.0.1 (5ec3648) against the stored scan (2.0.1)` / `No change.`, exit 0. `scan
  retroarch --reviewed`: `retroarch v1.22.2: reproduces the stored scan`; `scan esde --reviewed`: `esde v3.5.0:
  reproduces the stored scan`; `scan ppsspp --reviewed`: `ppsspp v1.20.4: reproduces the stored scan`; each
  exit 0.
- 2026-10-16 01:23 CDT: Step 5. `scanning.md`: melonDS's and WatermelonDS's Starting facts rows as the brief
  gives them (`Scanned 2026-10-16`, the date `accept` ran, `date +%F`); the rulings' three additions: the
  `first_run` bullet reworded ("`to` names that folder's base: PPSSPP's "Skip for now" puts the memstick in
  `app_external`. A `first_run` mover may carry `needs` as a `picker` may;"), item 4 styled `**`holds`:**` with
  "for a `bios` folder, the files…", and a clause in the Release rules table's first row naming melonDS's rule
  (see Decisions for its wording). `spec.md`: Status names "RetroArch's, ES-DE's, PPSSPP's and melonDS's
  scanners and stored scans", re-wrapped, Updated 2026-10-16. `writing.md`: the Hotkeys note as the brief gives
  it, re-wrapped. `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`: 4 passed.
- 2026-10-16 01:24 CDT: Step 6. `uv run pytest -q` (3.13.16): 656 passed, 1 skipped; `uv run --isolated
  --python 3.11 pytest -q` (3.11.17): 656 passed, 1 skipped. Task 2's count; no test added.
  `test_every_shipped_stored_scan_and_mapping_loads` globs `src/reap/data/apps/*.scan.json`, now four apps.
- 2026-10-16 01:24 CDT: self-review. The docs diff is exactly the brief's two rows, Status sentence and Hotkeys
  note plus the rulings' three additions; each new text is in its doc once and each replaced one gone; no
  re-wrapped prose line passes the files' width; no committed file holds a home or scratch path. The counts this
  file states were re-checked against the script outputs and the `2.0.1` screens (63 `android:key`s, 43
  `android:defaultValue`s). Step 7: the two data files, the three docs and this file, added by name and
  committed. No scanner or test file changed. Committed as `3e58841`.
- 2026-10-16 01:35 CDT: review fix round (one Important, two minors). `scanning.md`: the WatermelonDS row's
  notes end "From melonDS's research, 2026-10-15". `writing.md`: the Hotkeys note reads "In the earlier project
  those were Dolphin, Eden, Vita3K, aPS3e, Xendroid, melonDS, Xemu and Pico8. melonDS still gets that one note:
  its eight bindable actions live in a private binds file reap doesn't store, and it has no modifier." This
  file: the Release rules decision records the controller's corrected ruling; its open item and the WatermelonDS
  one closed. `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`: 4 passed; `uv run pytest
  -q`: 656 passed, 1 skipped; `uv run --isolated --python 3.11 pytest -q`: 656 passed, 1 skipped. Committed
  with the two docs.

## Step 3's checks by eye

Printed by the script, each item compared with the brief's text; all found:
- LF only, final LF, 80 lines; top level in the order `format`, `app`, `build`, `source`, `version`, `places`,
  `input`, `systems`, `keys`;
- `format` 5; `build` `{"package": "me.magnum.melonds", "flavor": "gitHubProd", "target_sdk": 36}`; `version`
  `2.0.1`; `input` `{"autodetect": "by_keycode", "modifier": null}`; `systems` `null`;
- the 7 places `bios_ds`, `bios_dsi`, `me.magnum.melonds_preferences.xml`, `preferences-github.xml`, `roms`,
  `saves`, `states`;
- `saves`: `at` `[{"base": "beside_rom", "when": "in_roms"}, {"base": "app_external", "path": "saves", "when":
  "always"}]`, one mover `{"by": "picker", "kept": "grant", "needs": [{"file":
  "me.magnum.melonds_preferences.xml", "key": ["use_rom_dir"], "is": "false"}]}`;
- `states`: `at` `[{"base": "saves", "when": "always"}]`, moved by `{"by": "preference", "name":
  "save_state_location"}`;
- `bios_ds` holds `bios7.bin` `[16384]`, `bios9.bin` `[4096]`, `firmware.bin` `[131072, 262144, 524288]`, no
  marker; `bios_dsi` holds `bios7.bin` `[65536]`, `bios9.bin` `[65536]`, `firmware.bin` `[131072]`, `nand.bin`
  with no sizes, `"marker": "nand.bin"`; both, and `roms`, at `none` and moved by `{"by": "picker", "kept":
  "grant"}`;
- both preference files `kind: file`, `format: preferences`, at `private` `shared_prefs/<name>`, `moved_by` `[]`;
- exactly three keys carry `"secret": true`: `firmware_settings_nickname`, `ra_token`, `ra_username`;
- `theme`: `values` `light` `Light`, `dark` `Dark`, `system` `System default`; `"default": "light"`;
- `bios_dir`, `dsi_bios_dir`, `sram_dir`, `rom_search_dirs`, `dsi_camera_static_image`: `picker_uri`, no default,
  and no other key is `picker_uri`;
- `last_version`, `ra_hash_library_last_updated`, `github_updates_last_check`: `int`;
- 50 keys have a `label`, all in the default file. They are exactly the 50 storing keys of the screens: the 63
  `android:key`s of `app/src/main/res/xml/` and `app/src/gitHub/res/xml/` (a `git grep` of the cache at
  `5ec3648`) less the 13 plain rows (`cheats_import`, `backup_settings`, `restore_settings`,
  `input_key_mapping`, `input_layouts`, `ra_login`, `rewind_info`, `rom_cache_clear`,
  `internal_firmware_settings` and the four layout backup/restore rows);
- no key has `per_game`, `saved` or `list`.

## Comparison with the earlier data (Step 2)

`retro-emulation-scripts`' `discovered/apps/melonds.json`: 52 `settings`, keyed by bare name, each with `at` and
`from` (`source` on all 52); 45 typed (22 `string`, 17 `bool`, 6 `int`), 7 untyped; 43 with a `default`, all
strings; 16 with a `domain`; none with a `file`.

The scan: 60 entries, 59 names. `me.magnum.melonds_preferences.xml` 57 (18 bool, 16 enum, 9 int, 5 `picker_uri`,
9 string: 50 screen keys and 7 code-only); `preferences-github.xml` 3 (1 bool, 1 int, 1 string).
`github_check_for_updates` is in both files, `bool` with default `true` in each.

Compared by name with `python3 -I` (`compare.py` in the session's scratch folder, both paths as arguments).
Measured against the rulings' expected groups: **every group matches.**

| group | measured | expected (rulings) | names |
|---|---|---|---|
| only in the scan | 7 names, 8 entries | 7 names, 8 entries | `github_check_for_updates` (both files), `github_updates_last_check`, `github_updates_skip_version`, `last_version`, `ra_hash_library_last_updated`, `ra_token`, `ra_username` |
| only in the earlier data | 0 | none | |
| in both | 52 | | 29 the same type |
| type differs, both typed | 16, all `string` → `enum` | 16 | `audio_bitrate`, `audio_interpolation`, `audio_latency`, `console_type`, `dsi_camera_source`, `fast_forward_speed_multiplier`, `firmware_settings_language`, `fps_counter_position`, `mic_source`, `rom_icon_filtering`, `save_state_location`, `soft_input_behaviour`, `theme`, `video_filtering`, `video_internal_resolution`, `video_renderer` |
| untyped in the earlier data | 7 | 7 | `bios_dir`, `dsi_bios_dir`, `dsi_camera_static_image`, `rom_search_dirs`, `sram_dir` (`picker_uri`), `firmware_settings_colour` (`int`), `internal_mac_address` (`string`) |
| default differs, both have one | 0 (43 identical text) | none | |
| default only in the scan | 1 | 1 | `firmware_settings_colour` `0` |
| default only in the earlier data | 0 | | |
| default on neither side | 8 | | the 5 `picker_uri`, `input_layout_id`, `internal_mac_address`, `rom_sorting_order` |

52 = 59 − 7.

**Why:**
- **Only in the scan.** The earlier project read none of the RetroAchievements classes (`ra_username`,
  `ra_token` in `AndroidRAUserAuthStore.kt`; `ra_hash_library_last_updated` in
  `AndroidRetroAchievementsRepository.kt`), the migrator (`last_version`, `Migrator.kt`), nor the `gitHub` and
  `gitHubProd` source sets (the `gitHub` screen's `github_check_for_updates` and the three `preferences-github`
  keys). Their defaults in the scan, all code literals but the screen switch's: `last_version` `6`,
  `ra_hash_library_last_updated` `0`, `github_check_for_updates` `true` in both files (the default file's from
  `app/src/gitHub/res/xml/pref_general_updates.xml:11`), `github_updates_last_check` `-1`; `ra_token`,
  `ra_username`, `github_updates_skip_version` none.
- **Only in the earlier data: none.** `input_show_soft`, a legacy key `Migration34to35` reads and removes, is in
  neither: the scanner reads no migration but `Migrator.kt`.
- **`string` → `enum` (16).** The earlier project recorded the stored element, a string; reap records the screen's
  choice list (every `ListPreference`, and `SoftwareInputBehaviourPreference`, which extends it). The stored value
  is still a string, which the `preferences` encoder writes.
- **Untyped → typed (7).** The earlier project didn't type the custom preference classes; the scanner reads each
  one's `persist…` call: a string set for the 5 pickers, `persistInt` for the colour picker, `persistString` for
  `MacAddressPreference`.
- **Defaults.** All 43 the earlier data has are identical text in the scan; `rom_sorting_mode`'s is
  `alphabetically` on both sides, so the brief's "differs only in quoting" doesn't hold (the rulings correct it).
  The brief's "its 43 are the 43 XML defaults" doesn't hold either: the earlier 43 are 42 XML defaults and
  `rom_sorting_mode`'s code literal; the 43rd XML default is `github_check_for_updates`'s, which the earlier data
  lacks. Counted from the `2.0.1` screens: 43 `android:defaultValue`s, 42 in `main/res/xml/` and 1 in
  `gitHub/res/xml/`. The scan's 60 keys: 43 with an XML default, 6 with a code literal (`firmware_settings_colour`
  and the 5 code-only keys `rom_sorting_mode`, `last_version`, `ra_hash_library_last_updated`,
  `github_check_for_updates` in `preferences-github.xml`, `github_updates_last_check`), 11 with none. Bools are
  `true`/`false`, as SharedPreferences writes them.

## For the melonDS route and impl-07

Checked in the `2.0.1` source, read from reap's cache (`git grep` at `5ec3648`):
- **Two stored defaults that the first start or the device overrides.** `theme` declares `light`
  (`app/src/main/res/xml/pref_general.xml:13`), but the repository's first start writes `system` on SDK 29 and
  later (`SharedPreferencesSettingsRepository.kt:108-113`: `if (Build.VERSION.SDK_INT >=
  Build.VERSION_CODES.Q) "system" else "light"`). `enable_jit` declares `true` (`pref_system.xml:23`), but the code
  default is "a 64-bit ABI is available" (`SharedPreferencesSettingsRepository.kt:277-278`,
  `Build.SUPPORTED_64_BIT_ABIS.isNotEmpty()`). The stored defaults are the declared ones, by the Global
  Constraints (a computed default is not a default); recorded here for the mapping's routes.
- **`audio_latency` is hidden and read by nothing.** `app:isPreferenceVisible="@bool/settings_audio_latency_enabled"`
  (`pref_audio.xml:48`), `false` in `res/values/feature_switches.xml`; the emulator gets `AudioLatency.LOW`
  hard-coded (`SharedPreferencesSettingsRepository.kt:166`), and `getAudioLatency()` (`:349-350`) has no caller
  (the research's grep, `tasks/2026-10-15-melonds-research.md`; not re-run here, since a whole-tree grep would
  fetch every blob).
- **`github_check_for_updates` doesn't meet itself.** Its screen (`gitHub/res/xml/pref_general_updates.xml:7`)
  writes it to the default file; the update check reads it from `preferences-github`
  (`GitHubProdUpdatesRepository.kt:72`, `preferences.getBoolean(PREF_KEY_GITHUB_CHECK_FOR_UPDATES, true)`, that
  file opened at `GitHubProdModule.kt:21`), where nothing writes it. Both entries are in the stored scan, as the
  source has them.
- **Every key is private,** in the two SharedPreferences files under `shared_prefs/`, so melonDS's settings reach
  it by hand.
- **The in-app backup is not an import route.** Its rows are `app:isPreferenceVisible="@bool/settings_backup_restore_enabled"`
  (`pref_general.xml:49`, `:55`), `false` in `feature_switches.xml`; it has no adb trigger (the research, F).

## For the user

- The design view `plans/2026-10-15-melonds-scanner-design.md:171` counts defaults as 43 XML + 8 code literals +
  10 none = 61. The scan has 60: 43 XML defaults, 6 code literals (`firmware_settings_colour` and 5 code-only
  keys), 11 none. The design view counted the research's 61 names, which hold `input_show_soft` (a code literal)
  and `rom_search_dirs`' empty-set literal (`emptySet()`, which the scan stores as no default). A plan document,
  not `docs/`; not edited this run.
- The receiver-less getter gap: a `getString(` with no `.` before it isn't seen by the scanner, by design, so
  `Context.getString(R.string.x)` stays out. In the five code files at `2.0.1` there is none: a `git grep` for a
  getter call not preceded by `.` or a name character finds 0 lines, against 61 getter lines in all (54
  `SharedPreferencesSettingsRepository.kt`, 3 `GitHubProdUpdatesRepository.kt`, 2 `AndroidRAUserAuthStore.kt`, 1
  `AndroidRetroAchievementsRepository.kt`, 1 `Migrator.kt`).

## Open / blocked

- melonDS's routes (every one by hand) are later work, with the user; the mapping holds `settings: {}`.
