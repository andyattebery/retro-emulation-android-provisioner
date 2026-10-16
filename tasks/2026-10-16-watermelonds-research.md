# WatermelonDS source research, for the scanner plan

## Status: Done
Started: 2026-10-16 09:18 CDT · Updated: 2026-10-16 09:53 CDT
Source read once at the release the pack resolves; facts below are for the design view and WatermelonDS's scanner plan.

- **Repository:** `https://github.com/SapphireRhodonite/WatermelonDS.git` (GitHub fork of `rafaelvcaetano/melonDS-android`).
- **Tag:** `0.8.0.rc2` (lightweight; `git ls-remote` peels nothing). Published 2026-09-25 09:25 UTC, not 2026-10-15.
- **Commit:** `6f716d78527490623ea773356f074bb6a51a853d` ("added DRS and frameskip; improve audio, achievements, library
  and settings …", 2026-09-23 14:43:20 -0600). The same commit the melonDS research cloned; the trees are identical.
- **Native library:** submodule `melonDS-android-lib` from `SapphireRhodonite/melonDS-android-lib` (`wm:.gitmodules`), pinned
  at `8111a2dd…`; not fetched.
- **Cloned:** 2026-10-16 09:20 CDT, `--depth 1`, then fork and upstream history fetched with `--filter=blob:none`. Nothing
  built or run.
- **APK checked:** the release asset `WatermelonDS-0.8.0.rc2.apk` (27,358,441 bytes, sha256 `24a6e8d0…7c54`, equal to the
  digest GitHub lists), read with reap's own `reap.apk.axml`.

Paths with `wm:` are WatermelonDS's at `0.8.0.rc2`; without a prefix, melonDS-android's at `2.0.1`. `reap:` is this
repository. In `wm:` paths, Kotlin paths that start `impl/`, `ui/`, `di/`, `common/`, `domain/`, `migrations/` or `debug/`
are under `app/src/main/java/me/magnum/melonds/`, and `res/` is `app/src/main/res/`. "Inferred" marks a conclusion the
source doesn't state; "Android's rule" marks platform behaviour, not app code. No label of mine is a fact; a shape I
propose says "proposal".

## Goal

Read WatermelonDS's Android source once, at the release reap's pack resolves, into a factual report that a design
view and then an implementation plan for WatermelonDS's scanner are built from. No scanner is written here.

## Decisions

- **Which release:** the one the pack's `WatermelonDS` entry resolves to today, from pack `v8.0.1` (latest, fetched
  2026-10-16; byte-identical to the melonDS research's copy) and the GitHub releases listing, with reap's GitHub rule
  (reap:docs/topics/pack.md:95-117).
- **What was read, in full or in the named ranges:** `buildSrc/src/main/kotlin/AppConfig.kt`, `app/build.gradle.kts`
  (1-140), `.github/workflows/release.yaml`, the manifests of `main`, `gitHub`, `release`, `debug`, every `pref_*.xml` in
  `main` and `gitHub`, `res/values/feature_switches.xml`, the custom preference classes, `ReleaseStateCommandReceiver.kt`
  (all 1518 lines), `debug/*.kt` (all four), `RetroAchievementsHostOverrideReceiver.kt`, `impl/SettingsBackupManager.kt`
  (all), `impl/SharedPreferencesSettingsRepository.kt` (1-700, 826-900, 1295-1780), `impl/FileSystemRomsRepository.kt`
  (180-215, 420-540, 640-730, 1095-1110), `impl/emulator/SramProvider.kt`, `impl/emulator/DldiFolderSyncManager.kt`
  (1-140), `impl/AppLogFileRecorder.kt` (29-116), `impl/ShaderCompileTimeStore.kt`, the settings fragments where cited,
  `ui/settings/PreferenceFragmentHelper.kt` (95-215), the input model, `migrations/Migrator.kt`, `Migration40to41.kt`,
  `di/MigrationModule.kt`, the gitHubProd update code; diffs against melonDS `2.0.1` for the files melonDS's scanner reads.
  Targeted greps elsewhere, cited where used.
- **Counting by script, not by eye.** Scripts in this session's scratch area
  (`/private/tmp/claude-501/-Users-andy-Projects-retro-emulation-android-provisioner/c8f1a7df-622a-499d-aa26-24af8723b12d/scratchpad/watermelonds/scripts/`),
  outputs in `out/` beside it. Adapted from the melonDS research's scripts where named:
  - `pack_entries.py` (adapted: prints every setting), `resolve_github.py` (adapted: takes `includePrereleases`),
    `tags.py`: the pack entry, the resolution, the tag shapes and candidate tag rules;
  - `tree_diff.py`: file lists of melonDS `2.0.1` and the fork, and the class of each file melonDS's scanner reads;
  - `apk_manifest.py` (adapted: `--all` prints every element): the APK manifest through `reap.apk.axml`;
  - `wm_keys.py` (from `melonds_keys.py`): every screen key and every `get`/`put` call in the variant's Kotlin
    (`main`, `gitHub`, `gitHubProd`, `release`), routed to its preferences file; custom classes typed from their source;
    `getEnumPreference` calls counted. Counts in C are its output;
  - `compare_stored.py`, `group_added.py`: reap's `melonds.scan.json` against that table (H, C);
  - `input_labels.py` (adapted: no `eval` on clone text): the configurable inputs;
  - `receiver_actions.py`: the release receiver's actions, gate and writes (F);
  - run with `uv run` from the reap checkout, importing `reap.scan.apps.melonds` unchanged:
    `run_melonds_scanner.py` (the scan, first ScanError, every path read), `probe_melonds_parts.py` (each part of the
    scan on its own), `probe_screens.py` (the screen reader per screen and per custom class), `probe_code_calls.py`
    (every getter/setter call through the scanner's own regexes), `token_check.py` (every literal token, taken from
    `melonds.py` by its AST; melonDS `2.0.1` as the control).
- **Continuing past the first ScanError** was done by reading the source and by calling the scanner's own functions
  on their own (with empty inputs where a part depends on the one that failed), never by changing reap's scanner.
- **Abandoned:** `git cherry` patch-equivalence between upstream `2.0.1` and the fork (the remote refuses a promisor
  object the fork's history names). The upstream relation in A rests on ancestry and commit messages instead.

## A. Release rule and version

- **The pack entry** (pack `v8.0.1`, id `me.magnum.melondualds`, name `WatermelonDS`, `pack_entries.py`):
  `overrideSource: GitHub`, `url: https://github.com/SapphireRhodonite/WatermelonDS`, `sortMethodChoice: date`,
  `includePrereleases: false`, `fallbackToOlderReleases: true`, `autoApkFilterByArch: true`, no `apkFilterRegEx`, no
  title or notes filters, `preferredApkIndex: 0`, `versionExtractionRegEx: v?(.+)` (display only), `verifyLatestTag:
  false`, `allowIdChange: true`. Nothing reap refuses (reap:docs/topics/pack.md:178-198).
- **What it resolves to (2026-10-16, `resolve_github.py`):** 31 releases, no drafts, 7 prereleases (`0.7.0.rc1`–`rc5`,
  `0.7.0.rc3.fix`, `0.7.0.rc3.fix2`). Newest by `published_at` is `0.8.0.rc2`, and GitHub marks it **not** a
  prerelease, so `includePrereleases: false` doesn't skip it. One APK asset, `WatermelonDS-0.8.0.rc2.apk`, so the CPU
  filter and index have nothing to choose. **Tag `0.8.0.rc2`, commit `6f716d78…`.**
- **Tags (`tags.py`):** 31, all lightweight, every one with a release and every release with a tag. Shapes: 23 `N.N.N`
  (`0.0.1` … `0.7.0`, all releases), 6 `N.N.N.rcN` (`0.7.0.rc1`–`rc5` prereleases, `0.8.0.rc2` a release; there is no
  `0.8.0.rc1`), `0.7.0.rc3.fix` and `0.7.0.rc3.fix2` (prereleases on one commit). So the tag name doesn't say whether a
  release counts: the same `.rcN` shape is a prerelease five times and a release once.
- **Candidate git-only rules, under `reap.scan.release.highest_tag`'s ordering** (reap:src/reap/scan/release.py:19-32: a
  missing group counts 0):
  - highest `(\d+)\.(\d+)\.(\d+)` matches 23 and picks **`0.7.0`**, not what the pack installs;
  - optional `.rcN` matches 29 and picks `0.8.0.rc2` today, but orders `0.7.0.rc5` (0,7,0,5) above `0.7.0` (0,7,0,0),
    so once a final `0.8.0` ships it would keep `0.8.0.rc2`; with `.fix[N]` it matches all 31, same flaw;
  - so no tag pattern alone reproduces the pack's pick (open question 2).
- **Version string:** `const val versionName = "0.8.0.rc2"`, `versionCode = 40` (`wm:buildSrc/src/main/kotlin/AppConfig.kt:7-8`),
  read by `wm:app/build.gradle.kts:40-41`. No flavor adds a `versionNameSuffix` (grep: 0; melonDS's `gitHub` adds
  `" GH"`, `app/build.gradle.kts:69`). The APK says versionName `0.8.0.rc2`, versionCode 40, so reap's check that the
  installed name starts with the reviewed version (reap:docs/topics/writing.md:294-299) holds directly.
- **Which variant the asset is:**
  - the release workflow builds `:app:assembleGitHubProdRelease` (`wm:.github/workflows/release.yaml:39`) and would publish
    `app/build/outputs/apk/gitHubProd/release/app-gitHub-prod-release.apk` under a release named the versionName (`:63-66`);
  - the `0.8.0.rc2` release isn't that: it is named "WatermelonDS 0.8.0.rc2: Vulkan, Audio and Library Stability
    Update!", and its asset `WatermelonDS-0.8.0.rc2.apk` was uploaded by the user account `SapphireRhodonite` on
    2026-09-24 23:52 UTC (releases API `uploader`), a day after the tag commit. Inferred: built and uploaded by hand;
  - the APK manifest still matches `gitHubProdRelease` (B): no `applicationIdSuffix` (so `prod` and `release`), the
    `gitHub` flavor's `REQUEST_INSTALL_PACKAGES` and `UpdateContentProvider`, and the `release` source set's receiver
    and `profileable`.
- **The fork's relation to upstream:**
  - GitHub reports `fork: true`, parent `rafaelvcaetano/melonDS-android`, default branch `Develop`, created 2025-06-10;
  - **last git merge of upstream:** upstream commit `6ae15023594e272f80790c6f94bb9054f0e32c92` (2026-03-02, "Fix emulator
    messages being sent in quick succession …", upstream versionName then `Beta 1.10.0`, versionCode 37), merged by fork
    commit `10e10e5d` "merge upstream" (2026-03-03) onto the fork's `0.6.0`. Upstream `1.0.0`, `2.0.0` and `2.0.1` are
    not ancestors of the tag; 61 upstream commits between the merge base and `2.0.1`, 92 to upstream `master` (`c42995ca`,
    2026-09-12);
  - **later upstream work came in as squashed, single-parent commits:** "Merged upstream branch rafaelvcaetano"
    (`0d5111c3`, `1ac44564`, 2026-04-26), a cherry-pick of upstream's "Release 2.0.1" authored by Rafael Caetano
    (`b0745218`, committed 2026-05-11), "merge upstream" (`8d0fda65`, 2026-05-11), and "Integrate upstream updates"
    naming upstream `f80cd250`, `cc6c3ba3`, `ae8790bd` (`4fad4249`, 2026-05-31). The last of those is upstream `master`'s
    `ae8790bd` (2026-05-18), after `2.0.1`. Inferred from the messages: the fork carries upstream up to about
    `ae8790bd`; the 18 upstream commits after it (front-buffer rendering, Compose ROM list, Motion Pak, …) are not named;
  - **files under `app/src` against melonDS `2.0.1` (`tree_diff.py`):** melonDS 773 files, the fork 1118; **350 added,
    5 removed (the launcher-foreground PNGs), 277 changed, 491 the same.** Of the 56 files melonDS's scanner reads
    (all present in the fork), **40 changed, 16 the same**; each is named in G.
- **The in-app updater** checks `SapphireRhodonite/melonDS-android` (`wm:app/src/gitHub/java/me/magnum/melonds/github/GitHubConstants.kt:8`),
  with the channel `github_update_channel`, default `stable_and_prerelease` (`wm:app/src/gitHub/res/xml/pref_general_updates.xml:13-21`).

## B. The Android build

- **One app module:** `namespace = "me.magnum.melonds"` (`wm:app/build.gradle.kts:33`); `defaultConfig`
  `applicationId = "me.magnum.melondualds"` (`:37`), `minSdk = AppConfig.minSdkVersion` = 24, `targetSdk =
  AppConfig.targetSdkVersion` (`:38-39`) = `compileSdkVersion` = 36 (`AppConfig.kt:2-4`). ABIs `armeabi-v7a`,
  `arm64-v8a`, `x86_64` (`:45`).
- **Flavors and build types** (`:59-111`):

  | dimension | flavor or type | applicationId suffix | other |
  |---|---|---|---|
  | `version` | `playStore` (`:83`) | — | `adrenotools_enabled` false |
  | `version` | `gitHub` (`:92`, default `:94`) | — | `adrenotools_enabled` true |
  | `build` | `prod` (`:103`, default `:105`) | — | — |
  | `build` | `nightly` (`:107`) | `.nightly` (`:109`) | — |
  | type | `release` (`:60`) | — | minified, signed |
  | type | `debug` (`:70`) | `.dev` (`:71`) | — |

  The pack's `WatermelonDS` is `gitHubProdRelease` = `me.magnum.melondualds` (A). melonDS's scanner reads this
  file unchanged and gets `Build(package='me.magnum.melondualds', flavor='gitHubProd', target_sdk=36)` (G).
- **Source sets of the released variant:** `main`, `gitHub` (manifest, `java/`, `res/xml/pref_general_updates.xml`,
  `provider_paths.xml`), `gitHubProd` (two Kotlin files), `release` (manifest and the receiver). `prod` and
  `gitHubProdRelease` don't exist. `debug`, `nightly`, `gitHubNightly`, `playStore` aren't in it.
- **Manifests:**
  - `wm:app/src/main/AndroidManifest.xml`: permissions `POST_NOTIFICATIONS`, `RECORD_AUDIO`, `INTERNET`, Wi-Fi/network
    state, `NEARBY_WIFI_DEVICES`, `VIBRATE`, `CAMERA`, `FOREGROUND_SERVICE_DATA_SYNC` (`:6-15`); `<queries>` for
    `OPEN_DOCUMENT_TREE`, `OPEN_DOCUMENT` and the documents UI packages (`:19-28`); **`allowBackup="false"`,
    `fullBackupContent="false"`** (`:32-33`; melonDS: `true`); exported `RomListActivity` (`:47-56`), `EmulatorActivity`
    with `${applicationId}.LAUNCH_ROM` / `.LAUNCH_FIRMWARE` (`:62-73`), three `CREATE_SHORTCUT` activities (`:95-123`);
    `SettingsActivity` without `exported` or a filter (`:80-88`); an exported receiver
    `me.magnum.melondualds.RetroAchievementsHostOverrideReceiver` with no filter (`:151-153`);
  - `wm:app/src/gitHub/AndroidManifest.xml`: `REQUEST_INSTALL_PACKAGES` (`:4`), `UpdateContentProvider` (`:7-15`);
  - `wm:app/src/release/AndroidManifest.xml`: `<profileable android:shell="true"/>` (`:6`); **the exported receiver
    `.debug.ReleaseStateCommandReceiver`**, `enabled` and `exported` true, no `permission`, 29 actions
    `${applicationId}.<NAME>` (`:8-43`); the startup initializer `debug.DebugCommandInitializer` (`:45-53`);
  - `wm:app/src/debug/AndroidManifest.xml` (not released): a `DebugCommandReceiver` with 10 actions (`:6-22`);
  - **no storage permission in any manifest:** no `READ_`/`WRITE_EXTERNAL_STORAGE`, no `MANAGE_EXTERNAL_STORAGE`, no
    `requestLegacyExternalStorage` (as melonDS).
- **The APK's merged manifest** (`apk_manifest.py --all`): package `me.magnum.melondualds`, versionCode 40, versionName
  `0.8.0.rc2`, minSdk 24, targetSdk 36, ABIs the same three; the permissions above plus `REQUEST_INSTALL_PACKAGES` and
  library ones (`WAKE_LOCK`, `ACCESS_NETWORK_STATE`, `RECEIVE_BOOT_COMPLETED`, `FOREGROUND_SERVICE`, the dynamic-receiver
  permission); no storage permission; `allowBackup=false`, `fullBackupContent=false`, `extractNativeLibs=true`,
  `profileable shell=true`, no `debuggable`; **`me.magnum.melonds.debug.ReleaseStateCommandReceiver` exported with the
  29 actions `me.magnum.melondualds.SET_RENDERER` …, no permission**; `RetroAchievementsHostOverrideReceiver` exported,
  no filter.
- **Consequence for `build`:** `{"package": "me.magnum.melondualds", "flavor": "gitHubProd", "target_sdk": 36}`.

## C. Keys and defaults

### Where they live (case set: every `getSharedPreferences` / `getDefaultSharedPreferences` in the variant, `wm_keys.py`)
- **Default file** `me.magnum.melondualds_preferences.xml`: `PreferenceManager.getDefaultSharedPreferences(context)`
  (`wm:di/AppModule.kt:43-44`), injected as `SharedPreferences` everywhere (the RA stores, `wm:di/RAModule.kt:53-60`; the
  receiver's entry point, `wm:debug/DebugCommandEntryPoint.kt:16`). Name by Android's rule.
- **`preferences-github.xml`:** `wm:app/src/gitHubProd/java/me/magnum/melonds/di/GitHubProdModule.kt:26`, passed as
  `statePreferences` beside the default file as `settingsPreferences` (`:24`, `:27`).
- **`debug_command_state.xml`:** `wm:debug/DebugCommandStateStore.kt:17-18`, `:32-34`, `:44-45` (`last_rom_uri`).
- **`hardcore_offline_loss_tracker.xml`:** `wm:impl/retroachievements/offline/HardcoreOfflineLossTracker.kt:12`, `:94-99`.
- **`shader_compile_times.xml`:** free-keyed, `"${backend.name}|$presetPath"` → a long (`wm:impl/ShaderCompileTimeStore.kt:14-15`,
  `:21`, `:28`, `:35`, `:38`). No fixed keys.
- **No DataStore, no encrypted preferences** (grep: 0). No fragment sets another preferences name.
- **JSON and other private files** (not preferences): `controller_config.json` (E), `layouts.json`, `rom_data.json`,
  `backgrounds.json`, `rom_metadata_mirror.json`, `melonDualDS.opts` (the settings mirror, F), `dldi/dldi_sd.img` and
  `dldi/sync/` (D), `retroarch-shaders/` (`wm:impl/RetroArchShaderLibraryManager.kt:73`), `shader-compatibility.log`.

### Screens and classes
- **14 screens**, the same set as melonDS (`pref_main` → 9 fragments; `gitHub`'s `pref_general_updates.xml` replacing
  `main`'s empty one). melonDS's own screen walk finds all 14 on the fork (G). 122 keyed elements, of which 89 store a
  key and 33 don't (23 plain rows, 2 `InGameLockedPreference`, `RetroAchievementsProfilePreference`, 4
  `android:persistent="false"` elements: 3 rows and a nested `PreferenceScreen`, and 3 keyed `PreferenceCategory`).
- **Classes of the 89:** `SwitchPreference` 40 and `MasterSwitchPreference` 1 (bool); `ListPreference` 23,
  `InGameLockedListPreference` 3, `SoftwareInputBehaviourPreference` 1 (string; 26 with values, `video_retroarch_shader_preset`
  without: its entries are set in code, `wm:res/xml/pref_video.xml:46-50`); `SeekBarPreference` 8 (int); `EditTextPreference`
  3 (string); `StoragePickerPreference` 5 and `BiosDirectoryPickerPreference` 2 (string set); `FirmwareColourPickerPreference`
  (int), `FirmwareBirthdayPreference`, `MacAddressPreference` (string).
- **Custom classes, and what each persists** (`wm:ui/settings/preferences/`):
  - same as melonDS (byte-identical): `BiosDirectoryPickerPreference`, `FirmwareBirthdayPreference`,
    `FirmwareColourPickerPreference`, `MacAddressPreference`, `SoftwareInputBehaviourPreference`;
  - `StoragePickerPreference` (changed): still `persistStringSet` (`:61`), but a pick on a `multiSelection` element now
    **adds** to the set instead of replacing it (`:42-56`);
  - **new:** `InGameLockedListPreference` extends `ListPreference` through an `@JvmOverloads constructor(context, attrs,
    defStyleAttr)` (`:9-13`): a string; `InGameLockedPreference` extends `Preference` (`:9-12`): stores nothing;
    `RetroAchievementsProfilePreference` extends `Preference` (`:48`): stores nothing; `InGameLockedSwitchPreference`
    exists but no screen names it.

### Counts (case set: every key `wm_keys.py` found, by file)

| file | total | bool | enum | int (int + long) | string | picker_uri |
|---|---|---|---|---|---|---|
| `me.magnum.melondualds_preferences.xml` | **121** | 50 | 26 | 15 (9 + 6) | 23 | 7 |
| `preferences-github.xml` | **2** | 0 | 0 | 1 (0 + 1) | 1 | 0 |
| `debug_command_state.xml` | **1** | 0 | 0 | 0 | 1 | 0 |
| `hardcore_offline_loss_tracker.xml` | **5** | 0 | 0 | 2 (2 + 0) | 3 | 0 |
| **total** | **129** | 50 | 26 | 18 | 28 | 7 |

- Types as melonDS's scanner assigns them (`compare_stored.py`): a list with values is `enum`, a string set
  `picker_uri`, a long `int`. 0 type conflicts between screen and code, or between two code sites.
- **89 declared on a screen, 40 only in code:** the 9 dual-screen/external-display keys other than `external_display_mode`, `input_layout_id`,
  `input_show_soft` (legacy), `last_version`, `ra_token`, `ra_username`, `ra_hash_library_last_updated`,
  `ra_endpoint_generation`, `ra_offline_proxy_client_host`, `ra_offline_proxy_external_active`,
  `ra_proxy_hardcore_restore_pending` (`wm:common/retroachievements/RetroAchievementsEndpointProvider.kt:125-132`),
  `ra_profile_username`, `ra_profile_score`, `ra_profile_softcore_score` (`wm:common/retroachievements/AndroidRAUserProfileStore.kt:20-22`),
  `rom_sorting_mode`, `rom_sorting_order`, `settings_mirror_fallback_uri` (`wm:impl/SettingsBackupManager.kt:43`),
  `video_retroarch_shader_source`, `video_retroarch_shader_library_version` (`wm:impl/RetroArchShaderLibraryManager.kt:31`),
  five `video_vulkan_*` driver keys, and the files above (`last_rom_uri`, the 5 tracker keys, the 2 github state keys).
- **Unresolved call sites: 33, all with a variable as the key:** 28 in `SettingsBackupManager.kt` (its restore's puts,
  `:271-296`, `:347-372`; four of the 28 are JSON and cursor reads, not preferences: `:285`, `:361`, `:414`, `:416`), 3 in `PreferenceFragmentHelper.kt:89-91`, 1 in
  `GeneralPreferencesFragment.kt:107`, and `SharedPreferencesSettingsRepository.kt:123`, the helper
  `getEnumPreference(key, default)` (`:122-127`). Its 14 callers pass literals (`:384`, `:479`, `:519`, `:661`, `:1302`,
  `:1306`, `:1314`, `:1334`, `:1420`, `:1453`, `:1457`, `:1461`, `:1465`, `:1531`); the script reads them as string
  getters with default `<Default>.name.lowercase()`. 13 are screen keys; `dual_screen_preset` is code-only.
- **Two keys the call pattern can't see:** `ShaderCompileTimeStore.kt:21`, `:28` (`key(presetPath, backend)`, the
  free-keyed file) and `GitHubProdUpdatesRepository.kt:52-53` (`getString(` with the key on the next line; a screen key).
- **One name in two files no longer:** `github_check_for_updates` and `github_update_channel` are read from the default
  file (`GitHubProdUpdatesRepository.kt:52-53`, `:89`, through `settingsPreferences`), where the `gitHub` screen writes
  them; `preferences-github` keeps only `github_updates_skip_version` and `github_updates_last_check` (`:28-29`, `:49`,
  `:80-81`, `:90`, `:97-98`). melonDS's dead switch (melonDS research C) is fixed here.

### Enums (26, values and labels from `res/values/arrays.xml` and `strings.xml`, `wm_keys.py`; value count = label count for all but `theme`)
- As melonDS, same values and labels: `audio_bitrate`, `audio_interpolation`, `audio_latency` (default changed, below),
  `console_type`, `dsi_camera_source`, `fast_forward_speed_multiplier`, `firmware_settings_language`,
  `fps_counter_position`, `mic_source`, `rom_icon_filtering`, `save_state_location`, `soft_input_behaviour`, `theme`
  (Light, Dark, plus "System default" from `values-v29`).
- Grown: `video_renderer` + `vulkan` "Vulkan", `compute` "Compute"; `video_internal_resolution` + `12` "12x native
  (3072x2304)", `16` "16x native (4096x3072)"; `video_filtering` + `scanlines` "Scanlines", `retroarch` "RetroArch (.slangp)".
- New: `external_display_mode` mirror "Mirror" / `melon_dual_ds` "WatermelonDS"; `frame_limit_speed_multiplier` `1`,
  `0.75`, `0.5`, `0.25`; `frameskip_mode` off/manual/auto; `frameskip_manual_value` `0`–`4`; `github_update_channel`
  stable / stable_and_prerelease; `ra_offline_backend` built_in / ra_offline_proxy; `rendered_ir_position` (the 7 FPS
  positions); `rom_view_mode` grid/list; `system_dldi_sd_card_image_size` `0` Auto, `1`–`5` 256 MB … 4 GB;
  `video_vulkan_driver_mode` system/custom.
- Code-only keys with enum-like values but no screen: `dual_screen_preset` off / internal_top_external_bottom /
  internal_bottom_external_top (lowercased `DualScreenPreset`, `wm:domain/model/DualScreenPreset.kt:3-7`; written
  `:1742-1746`); `dual_screen_*_vertical_alignment` top/center/bottom or unset (`ScreenAlignment`, read `:1393-1411`);
  `video_retroarch_shader_source` internal/folder (`wm:domain/model/RetroArchShaderSource.kt:6-10`); `rom_sorting_*` as melonDS.

### Defaults (case set: the 129)
- XML defaults agree with the code's wherever both exist (the `getEnumPreference` defaults are the lowercased constant
  names, each equal to the XML value: checked for the 13 screen keys; `frameskip_mode` and `ra_offline_backend` through
  their enums' `preferenceValue`, `wm:domain/model/FrameskipConfiguration.kt:4-6`,
  `wm:domain/model/retroachievements/RetroAchievementsOfflineBackend.kt:4-5`), except:
  - `enable_jit`: XML `true` (`wm:res/xml/pref_system.xml:23`), code `Build.SUPPORTED_64_BIT_ABIS.isNotEmpty()`
    (`wm:impl/SharedPreferencesSettingsRepository.kt:609-612`), as melonDS;
  - `theme`: XML `light`, first start writes `system` on SDK ≥ 29 (`:295-303`), as melonDS.
- **Changed from melonDS:** `audio_latency` default `low` (`wm:res/xml/pref_audio.xml:59`; melonDS `medium`), and it is now
  visible and used: `settings_audio_latency_enabled` is `true` (`wm:res/values/feature_switches.xml:4`; melonDS `false`)
  and `getAudioLatency()` feeds the emulator configuration (`:355`, `:1460-1462`); melonDS hard-coded `LOW`.
- Computed or code-only defaults: `dual_screen_preset` `off` (`DualScreenPreset.OFF`, `:1333-1335`);
  `external_display_keep_ratio` true (`:1323-1325`); `rom_sorting_order` follows the mode (`:1480-1488`);
  `internal_mac_address` random on first start (`:305-314`).
- **Written on first start** (Inferred order as melonDS): migrations from `last_version` 6 (`wm:migrations/Migrator.kt:45-48`):
  `Migration6to7`, `Migration34to35` as melonDS; `Migration40to41` (trims `ra_username`, `wm:migrations/Migration40to41.kt:11-19`)
  is registered (`wm:di/MigrationModule.kt:59`) but never runs at versionCode 40 (`Migrator.kt:40-42` takes `to <= 40`;
  Inferred). Then `theme` and `internal_mac_address` as above, and the settings mirror if its switch is on (F).

### Secrets (case set: the 129, names matching `token|password|secret|user|name|mac|host|key|id$`: 14 keys)
- `ra_token`, `ra_username` (`wm:common/retroachievements/AndroidRAUserAuthStore.kt:17-18`), `ra_profile_username`
  (`AndroidRAUserProfileStore.kt:20`): a token and two copies of the RA user name.
- `firmware_settings_nickname` (default `Player`), as melonDS.
- `hardcore_offline_loss_tracker` `user_id` (an RA user id, `HardcoreOfflineLossTracker.kt:39`, `:65`) and
  `ra_offline_proxy_client_host` (a proxy host): open question 8.
- The rest match by name only (`*_mac_address` switches and the random MAC, driver names and ids, `input_layout_id`,
  `content_id`).

### Against melonDS's 60 stored keys (by script; detail in H)
- **55 unchanged** (same file role, type, default, values, label); **4 changed** (`audio_latency` default; values added
  to `video_filtering`, `video_internal_resolution`, `video_renderer`); **1 gone** (`preferences-github.xml`'s
  `github_check_for_updates`, now only in the default file); **70 added** (69 if `input_show_soft` is dropped, as
  melonDS's stored scan does). The 70 by what they do (`group_added.py`):

  | group | n | keys |
  |---|---|---|
  | dual screen, external display | 10 | `external_display_mode`, `external_display_keep_ratio`, `dual_screen_preset`, `dual_screen_integer_scale`, `dual_screen_{internal,external}_fill_{height,width}`, `dual_screen_{internal,external}_vertical_alignment` |
  | video: Vulkan and drivers | 8 | `video_vulkan_drs`, `rendered_ir_position`, `video_vulkan_driver_mode`, `video_vulkan_custom_drivers`, `video_vulkan_selected_driver_id`, `video_vulkan_custom_driver_{dir,name,display_name}` |
  | video: RetroArch shaders | 6 | `video_retroarch_shader_{source,preset,root,parameters,clear_history,library_version}` |
  | video: coverage hacks, 3D debug | 6 | `video_conservative_coverage_{enabled,px,apply_repeat,apply_clamp,depth_bias}`, `video_debug_3d_clear_magenta` |
  | video: renderer debug tools | 3 | `video_renderer_debug_{tools,bgobj,latch_trace}_enabled` |
  | speed, frameskip | 3 | `frame_limit_speed_multiplier`, `frameskip_mode`, `frameskip_manual_value` |
  | audio | 1 | `audio_mute_on_fast_forward` |
  | saves, states | 3 | `save_file_use_srm_extension`, `auto_save_state_on_exit`, `auto_load_state_on_launch` |
  | settings mirror | 2 | `save_internal_config_as_file`, `settings_mirror_fallback_uri` |
  | system: DLDI SD card | 3 | `system_dldi_sd_card_{enabled,dir,image_size}` |
  | system: other | 3 | `system_app_log_file_enabled`, `system_disable_touch_gestures_on_touch_screen_area`, `system_ignore_display_cutout_in_layouts` |
  | ROM list | 2 | `rom_view_mode`, `rom_ra_covers_enabled` |
  | updates | 1 | `github_update_channel` |
  | RetroAchievements (default file) | 12 | `ra_enabled`, `ra_encore_enabled`, `ra_unofficial_enabled`, `ra_offline_backend`, `ra_offline_softcore_enabled`, `ra_offline_proxy_{client_host,external_active}`, `ra_endpoint_generation`, `ra_proxy_hardcore_restore_pending`, `ra_profile_{username,score,softcore_score}` |
  | RetroAchievements (tracker file) | 5 | `user_id`, `content_id`, `game_title`, `achievement_count`, `leaderboard_count` |
  | debug command state file | 1 | `last_rom_uri` |
  | legacy | 1 | `input_show_soft` |

### Labels
- Every screen key has a title (89 of 89); none of the 40 code-only keys has one. The dual-screen keys are set in a
  dialog (`wm:ui/settings/fragments/VideoPreferencesFragment.kt:1532-1645`, also an in-game overlay), whose labels are
  layout strings, not key titles.

## D. Places

### No data folder (holds unchanged)
- As melonDS: no single data folder. `Android/data/me.magnum.melondualds/files` holds the fallbacks `saves/` and
  `savestates/` (below), and, from the release receiver only, `renderer-debug-captures/` and `audio-pcm-captures/`
  (`ReleaseStateCommandReceiver.kt:623`, `:344`, `:1446`).

### How every folder is picked, and where the pick is kept (holds, with one change)
- The picker and its grant are the files melonDS's scanner checks, unchanged or with the same tokens:
  `wm:common/contracts/DirectoryPickerContract.kt:20`, `:23` and `wm:common/UriPermissionManager.kt:10` (byte-identical to
  melonDS), `wm:ui/settings/PreferenceFragmentHelper.kt:141-148` (every `persistPermissions` picker persists its grant,
  `:144`), `wm:ui/romlist/RomListViewModel.kt:311-319`. File picks persist a read grant (`:159-166`). Still no
  `releasePersistableUriPermission` (grep: 0).
- **Change:** a `multiSelection` picker keeps a set that grows (`StoragePickerPreference.kt:42-56`); for those the helper
  opens a "Manage ROM directories" dialog to add or remove (`PreferenceFragmentHelper.kt:129-139`, `:178-215`).

### ROM folder (`roms`): **one or more folders now**
- Default none; the ROM list shows the "no ROM directory" prompt while the set is empty (`wm:ui/romlist/RomListActivity.kt:122-126`,
  `:342-346`; `RomListViewModel.kt:148`). Picked in Settings › ROMs (`wm:res/xml/pref_roms.xml:6-13`, `app:selection="multi"`
  `:10`) or from the prompt; **each pick adds a folder** (`StoragePickerPreference.kt:42-56`;
  `SharedPreferencesSettingsRepository.kt:1694-1700`); all are scanned (`:467-470`; `FileSystemRomsRepository.kt:640-646`).
- Fit: `{base: none}`, `{by: picker, kept: grant}` as melonDS; that the place is several folders is gap 1 (G).
- Files WatermelonDS may write there: `melonDualLog.log` in the **first** ROM folder while `system_app_log_file_enabled`
  is on (`wm:impl/AppLogFileRecorder.kt:38-44`, `:61-62`, `:116`); `melonDualDS.opts` while the mirror is on and no
  saves folder is picked (F); `<rom>.opts` beside a ROM whose per-ROM config differs from default (below).

### Saves (`saves`): holds, with a second extension
- Same rule (`wm:impl/SharedPreferencesSettingsRepository.kt:1506-1528`): picked `sram_dir` when `use_rom_dir` is off, else
  beside a scanned ROM, else `Android/data/<pkg>/files/saves` (`:1519-1520`). A ROM opened by URI that isn't in the
  library still has no parent (`FileSystemRomsRepository.kt:204-205`).
- The mover is unchanged: `sram_dir` depends on `use_rom_dir` with `disableDependentsState` (`wm:res/xml/pref_save_files.xml:11`,
  `:16`), grant persisted.
- **New:** the file is `<rom name>.srm` instead of `.sav` while `save_file_use_srm_extension` is on (default off,
  `wm:impl/emulator/SramProvider.kt:22-23`; `pref_save_files.xml:22-27`).
- Fit: as melonDS's stored scan: `at: [{beside_rom, when: in_roms}, {app_external, saves}]`, picker with `needs
  use_rom_dir false`.

### Save states (`states`): holds
- `save_state_location` save_dir / rom_dir / internal_dir (`:1530-1548`), now read through `getEnumPreference` (`:1531`).
  Files `<rom>.ml0`–`.ml8` (`wm:impl/FileSystemSaveStatesRepository.kt:28`, `:55`, `:94`). New switches
  `auto_save_state_on_exit` / `auto_load_state_on_launch` (`pref_save_files.xml:38-50`; used `ui/emulator/EmulatorViewModel.kt:2352`, `:2441`)
  don't move anything.

### DS and DSi BIOS folders (`bios_ds`, `bios_dsi`): hold
- Same pickers (`pref_custom_firmware.xml` byte-identical; `BiosDirectoryPickerPreference.kt` byte-identical), same
  getters (`:572-580`), same need (custom BIOS on, or DSi).
- Same files and sizes (`wm:impl/FileSystemConfigurationDirectoryVerifier.kt:56`, `:60`, `:63-75`, `:79`, `:83`, `:86-96`,
  table `:128-138`): DS `bios7.bin` 0x4000, `bios9.bin` 0x1000, `firmware.bin` 0x20000/0x40000/0x80000; DSi `bios7.bin`
  and `bios9.bin` 0x10000, `firmware.bin` 0x20000, `nand.bin` any size, now required to open read-write (`:99-111`).
  The emulator gets `bios7.bin`, `bios9.bin`, `firmware.bin` (and `nand.bin`) by exact name (`SharedPreferencesSettingsRepository.kt:326-338`).

### New places (not in melonDS)
- **DLDI SD card folder:** `system_dldi_sd_card_dir`, a single-folder picker with a read-write grant
  (`wm:res/xml/pref_system.xml:63-71`), used only while `system_dldi_sd_card_enabled` is on. Before a launch the app
  reconciles it two-way with private `files/dldi/sync/` and runs from `files/dldi/dldi_sd.img`, syncing back afterwards
  (`wm:impl/emulator/DldiFolderSyncManager.kt:18-20`, `:55-58`, `:60-119`, `:121-…`). Not a reap purpose.
- **RetroArch shader root:** `video_retroarch_shader_root`, a read-only folder pick (`wm:res/xml/pref_video.xml:74-81`),
  used when `video_retroarch_shader_source` is `folder`; `internal` uses private `files/retroarch-shaders`
  (`SharedPreferencesSettingsRepository.kt:860-872`).
- **Per-ROM options file `<rom name>.opts`:** written in the ROM's saves folder (`getSaveFileDirectory(rom)`: beside the
  ROM by default) whenever that ROM's config differs from the default, deleted when it returns to default
  (`wm:impl/FileSystemRomsRepository.kt:426-441`, `:469-496`, `:513-526`); read back over the cached config
  (`:373-374`, `:443-458`). Gson JSON `{"version": 1, "a": {RomConfigDto}}` (`:1102-1105`) with `runtimeConsoleType`,
  `runtimeMicSource`, `layoutId`, `gbaSlotConfig`, `customName`, `useHgEngineFix`, `inputMode`,
  `customControllerConfiguration`, `videoRenderer`, `threadedRendering`, `internalResolutionScaling`, `videoFiltering`,
  `retroArchShaderPresetPath`, `retroArchShaderParameters`, `retroAchievementsEnabled`, `iconSource`
  (`wm:impl/dtos/rom/RomConfigDto.kt:14-47`). The only config file of the app in a folder adb can reach (Inferred).
- **Settings mirror `melonDualDS.opts`:** F.
- **Private preference files:** the default file (named after the new package), `preferences-github.xml` and, new,
  `debug_command_state.xml`, `hardcore_offline_loss_tracker.xml`, `shader_compile_times.xml` (C). adb can't read or
  write them: no root; `profileable` isn't `debuggable` (Android's rule: `run-as` needs a debuggable app).
- **DSi camera image** (`dsi_camera_static_image`, a file pick with a read grant): as melonDS.

### Markers
- As melonDS, none fixed: saves (`.sav`/`.srm`), states (`.ml0`–`.ml8`) and per-ROM `.opts` follow ROM names;
  `nand.bin` is the only BIOS file unique to the DSi folder. `melonDualDS.opts` (saves or ROM folder) and
  `melonDualLog.log` (first ROM folder) appear only while their switches are on (gap 4).

## E. Input

- **Stored in `files/controller_config.json`**, private, written whole on change (`SharedPreferencesSettingsRepository.kt:1702-1716`,
  which now also asks for a mirror write), read once (`:149-162`).
- **Shape:** as melonDS (`{"inputMapper": [{"input", "assignment", "altAssignment"}]}`), with two changes: the assignment
  has an explicit serializer writing `"type"` `none`/`key`/`axis` (`wm:impl/dtos/input/InputConfigDto.kt:31`, `:57-…`),
  and the root gains `"slot2AnalogMapping"` (device id, axis codes, inversion, dead zone; `wm:impl/dtos/input/ControllerConfigurationDto.kt:11`, `:32-…`).
- **22 configurable inputs** (`input_labels.py`; `wm:domain/model/ControllerConfiguration.kt:8-…`): the 13 DS inputs as
  melonDS, and **9 frontend actions**: melonDS's 8 plus **`HOLD_FAST_FORWARD` "Fast Forward (Hold)"**
  (`wm:domain/model/Input.kt:36`; label `wm:res/values/strings.xml:584`). `DEBUG`, `TOUCHSCREEN`, `TOGGLE_SOFT_INPUT`
  not configurable.
- **Default map unchanged** (`impl/input/DefaultControllerConfigurationFactory.kt` byte-identical): positional, Pause
  on `KEYCODE_BUTTON_MODE`.
- **Matching unchanged:** a key maps by keycode from any device (`wm:ui/emulator/input/InputProcessor.kt:59`;
  `ControllerConfiguration.kt:52-60`); an axis bind with no device id matches any device (`:84`). New: a GBA-slot analog
  path and a "from controller" flag for the slot's digital fallback (`:60-65`).
- **No modifier, no chords** (grep for chord/combo/modifier/hotkey in `ui/emulator`: none in input code).
- **New: per-ROM binds.** A ROM's config has `inputMode` GLOBAL/CUSTOM and `customControllerConfiguration`
  (`wm:domain/model/rom/config/RomConfig.kt:15-16`, `:28-29`), kept in `rom_data.json` and the per-ROM `.opts` (D).

## F. The broadcast receiver as an automation route; backup, restore and the settings mirror

### `ReleaseStateCommandReceiver` (`wm:app/src/release/java/me/magnum/melonds/debug/ReleaseStateCommandReceiver.kt`)
- **Declared** in the `release` source set, exported, no permission, 29 filter actions (`wm:app/src/release/AndroidManifest.xml:8-43`);
  in the APK as `me.magnum.melonds.debug.ReleaseStateCommandReceiver` with actions `me.magnum.melondualds.<NAME>` (B).
- **Gate** (`:49-59`): the handler does nothing unless the system property **`debug.melonds.release_state_commands`**
  reads `1`/`true`/`on`/`yes`/`enabled` (`:52`, `:1112-1127`, `:1339-1340`, read by running `/system/bin/getprop`), and,
  for six actions (`TOUCH_SCREEN`, `PRESS_INPUT`, `SET_INPUT_HELD`, `SAVE_STATE`, `LOAD_STATE`, `DUMP_ROM_SEARCH_STATE`),
  also `video_renderer_debug_tools_enabled` is true; the other 26 are "configuration actions" (`:1490-1517`). Android's
  rule: `debug.*` properties can be set by the shell user (`adb shell setprop`) and are lost on reboot. Not checked on a
  device.
- **Actions** (`receiver_actions.py`; 32 dispatch arms, `:61-95`; extras resolved by `:1138-1197`, which accept a typed
  extra or a string):

  | action | extras | writes (default file, `commit = true`) | also |
  |---|---|---|---|
  | `SET_RENDERER` | `renderer` or `value`: software/soft, opengl/gl, vulkan/vk, compute (`:1056-1064`) | `video_renderer` = lowercased name (`:111-113`) | asks a running emulator to refresh (`:114`) |
  | `SET_IR` | `scale`/`ir`/`value`: 1–8, 12, 16 (`:142`) | `video_internal_resolution` = the number as text (`:143-145`) | refresh |
  | `SET_JIT` | `enabled`/`value` | `enable_jit` (`:213-215`) | refresh |
  | `SET_FRAMESKIP` | `mode`/`value`: off/manual/auto; `manual_value` an **int** extra 0–4 (`:221-230`) | `frameskip_mode`; `frameskip_manual_value` as text | — |
  | `SET_FRAME_LIMIT_SPEED` | `multiplier`/`speed`/`value`: 0.25–1.0 (`:201`) | `frame_limit_speed_multiplier` = `Float.toString()` (`:202-204`), so `1.0` where the screen's value is `1` (Inferred from Kotlin's formatting) | sets it in the native core |
  | `SET_RETROACHIEVEMENTS`* | `ra_enabled`/`enabled`, `ra_hardcore_enabled`/`hardcore_enabled`/`hardcore` | `ra_enabled`, `ra_hardcore_enabled` (`:156-159`) | refresh |
  | `SET_MUTE_ON_FAST_FORWARD`* | `enabled`/`value` | `audio_mute_on_fast_forward` (`:237-239`) | — |
  | `SET_RENDERER_DEBUG_TOOLS` | `enabled`/`value`, `latch_trace_enabled` | `video_renderer_debug_tools_enabled`, `video_renderer_debug_latch_trace_enabled` (`:126-131`) | refresh |
  | `SET_BGOBJ_LOG` | `enabled`/`value` | `video_renderer_debug_bgobj_enabled` (`:386-388`) | refresh |
  | `DUMP_RENDERER_CAPTURE` | many | `video_renderer_debug_tools_enabled` = true unless `refresh` false (`:577-585`) | renderer capture files |
  | `SET_ROM_RUNTIME_CONSOLE`* | ROM `data`/`rom_uri`/`uri`/`path`; `runtime_console`/`console`/`value`: default/ds/dsi | — | the ROM's config `runtimeConsoleType` (`:167-189`) |
  | `SET_FAST_FORWARD` | `enabled`/`value` | — | native only (`:191-196`) |
  | `LAUNCH_ROM` | ROM `data`/`rom_uri`/`uri`/`path`, wait/pause options | — | starts `EmulatorActivity` through a `PendingIntent` allowed to start from the background (`:763-827`) |
  | `SAVE_STATE`, `LOAD_STATE` | `slot` 0–8 (with `rom_uri` or the last ROM) or `path`/`uri` | — | native save/load (`:898-988`) |
  | `TOUCH_SCREEN`, `PRESS_INPUT`, `SET_INPUT_HELD` | coordinates; inputs A, B, X, Y, L, R, START, SELECT, d-pad (`:1075-1100`) | — | native input |
  | `GET_FPS`, `WAIT_ROM_READY`, `SET_DEBUG_PAUSE`, `STEP_FRAME(S)`, audio capture ×3, renderer 2D/3D debug, live guide ×3, `DUMP_ROM_SEARCH_STATE` | — | — | diagnostics; logged with `Log.w` |

  \* Handled but **not in the manifest filter**: reachable only by an explicit component (Android's rule: an explicit
  intent to an exported receiver bypasses its filter).
- **Distinct preference keys it writes: 12**, all in the default file: `video_renderer`, `video_internal_resolution`,
  `enable_jit`, `frameskip_mode`, `frameskip_manual_value`, `frame_limit_speed_multiplier`, `ra_enabled`,
  `ra_hardcore_enabled`, `audio_mute_on_fast_forward`, and three renderer-debug switches.
- **App state needed:** for the 12 keys, none: a manifest receiver starts the process (Android's rule), the handler gets
  the default preferences through Hilt (`wm:debug/DebugCommandEntryPoint.kt:13-29`) and writes with `commit = true`;
  "refresh" only reaches an `EmulatorActivity` that exists (`wm:debug/DebugCommandStateStore.kt:50-57`). Native actions
  need a running ROM. `onReceive` calls `goAsync()` and then `finish()` right after launching the coroutine (`:36-46`),
  so the broadcast is over before the write runs (Inferred: a process started only for it may be cached before the
  write; not checked on a device).
- **Delivery (Android's rule):** apps targeting SDK 26+ get no implicit broadcasts in manifest receivers, so the command
  must name the package or component; a force-stopped app (reap's gentle close ends with a force-stop,
  reap:docs/topics/writing.md:138-145) gets broadcasts only with `--include-stopped-packages`. An adb command would be:

  ```
  adb shell setprop debug.melonds.release_state_commands 1
  adb shell am broadcast --include-stopped-packages \
    -n me.magnum.melondualds/me.magnum.melonds.debug.ReleaseStateCommandReceiver \
    -a me.magnum.melondualds.SET_IR --ei scale 4
  ```

  (Inferred from the source and Android's rules; not run.)
- **What a settings route through it could set:** renderer, internal resolution, JIT, frameskip mode and manual value,
  emulation-speed limit, RetroAchievements on and hardcore, mute on fast-forward; per ROM, the runtime console. **What
  it can't:** every other key: folders (ROMs, saves, BIOS, DLDI), BIOS switch, filtering and shaders, FPS counter,
  dual-screen preset and external display mode, theme, the other audio settings, firmware, Vulkan driver, the settings mirror; binds and
  hotkeys (`controller_config.json`); layouts. It also has no read-back: results go to logcat only.
- **`RetroAchievementsHostOverrideReceiver`** (exported, no filter, `wm:app/src/main/AndroidManifest.xml:151-153`): with an
  explicit component, `me.magnum.melondualds.action.SET_RETROACHIEVEMENTS_HOST_OVERRIDE` + `host`, or `…CLEAR…`, sets or
  clears the RAOfflineProxy host keys (`wm:app/src/main/java/me/magnum/melondualds/RetroAchievementsHostOverrideReceiver.kt:10-38`).
  No gate.

### In-app backup and restore: switched off, as melonDS
- `backup_settings`, `restore_settings` (`wm:res/xml/pref_general.xml:56-66`) and the internal-layout pair
  (`pref_system.xml:95-110`) are `isPreferenceVisible="@bool/settings_backup_restore_enabled"`, `false`
  (`feature_switches.xml:3`). The **external-layout** backup and restore rows have no visibility switch, so they show
  (`pref_system.xml:101-104`, `:112-115`): they copy `layouts.json` to and from a picked folder as `external_layout.json`
  (`SettingsBackupManager.kt:478-513`).
- The hidden backup would now write `melonDualDS.opts` (`:102-111`); the hidden restore reads it, or melonDS's
  `settings.json` set (`:251-329`).

### New: the settings mirror (`save_internal_config_as_file`, "Save internal config as a file", default off)
- While on, every preference change (and app start, `wm:MelonDSApplication.kt:58`) rewrites `melonDualDS.opts` in private
  `files/` and in the **mirror folder** (`SettingsBackupManager.kt:71-100`, `:147-155`, `:467-472`): the picked saves
  folder if `use_rom_dir` is off and `sram_dir` is set, else `settings_mirror_fallback_uri` (the last ROM folder picked
  while the mirror was on), else the first ROM folder (`:157-163`; the summary says so, `wm:res/values/strings.xml:321`).
  Copies in other candidate folders are deleted (`:179-191`).
- **Content** (`:193-219`): `{"version": 1, "settings": {every default-file key except ra_token, rom_search_dirs, bios_dir,
  dsi_bios_dir, settings_mirror_fallback_uri}, "controllerConfig", "layouts", "backgrounds", "roms" (without URIs),
  "cheats" (the four cheat tables)}`. Unlike melonDS's backup it keeps `ra_username` and `sram_dir`.
- **Restore** happens only from a dialog, "A melonDualDS.opts file was found in this directory. Restore settings from
  the previous installation?" (`strings.xml:339`), shown when the mirror is on and you pick a ROM folder
  (`wm:ui/settings/fragments/RomsPreferencesFragment.kt:47-49`, `:82-111`) or a saves folder
  (`SaveFilesPreferencesFragment.kt:29-31`, `:36-62`), or when you turn the switch on and the mirror folder already has
  one (`SystemPreferencesFragment.kt:147-157`, `:196-218`). Restore merges the settings (`SettingsBackupManager.kt:341-378`;
  numbers typed as melonDS's restore, `LONG_PREF_KEYS` `:59-65`), overwrites the JSON files, and, if `cheats` is present,
  **deletes and replaces all cheats** (`:428-465`). The ROM list's first-run prompt doesn't offer it (grep).
- **For reap (Inferred):** a file reap writes into the ROM or saves folder, plus a tap, is an app-import path for every
  default-file key but the five excluded; and while the switch is on, the mirror is a readable copy of the private
  settings in a folder adb can reach. Neither checked on a device (open question 4).

## G. A deterministic, release-checked scanner

### The decisive measurement: melonDS's scanner, offline, on the fork
- `uv run python run_melonds_scanner.py <clone>` from the reap checkout: **first ScanError:**
  `app/src/main/res/xml/pref_video.xml: me.magnum.melonds.ui.settings.preferences.InGameLockedListPreference
  (…/InGameLockedListPreference.kt) persists nothing this scanner knows`. 52 paths read before it (13 of them the
  `gitHub` screen probes, absent as on melonDS). Control: on melonDS `2.0.1` the same script gives no ScanError, 60 keys,
  7 places, 69 distinct paths (56 files plus the 13 probes).
- Why: `_PARENT` (`reap:src/reap/scan/apps/melonds.py:84`) expects `class X(context: Context, attrs: AttributeSet?) :
  Parent(context, attrs)`; the new class has an `@JvmOverloads` three-argument constructor (`wm:…/InGameLockedListPreference.kt:9-13`),
  so no parent is found and `:286-287` raises.
- **Each part on its own** (`probe_melonds_parts.py`): `_build` → `me.magnum.melondualds`, `gitHubProd`, 36; `_version`
  → `0.8.0.rc2`; `_preference_files`, `_Resources`, `_screens` (14 screens, editor `SoftInputBehaviourPreferencesFragment.kt`)
  and `_input` hold; `_screen_keys` stops as above; `_code_keys` stops at `SharedPreferencesSettingsRepository.kt:123`;
  `_saves_and_states` stops at the states token; `_roms` needs the screen elements first (its grant and getter tokens are
  all found by `token_check.py`); `_bios` reads both verifier tables and both getters, then needs the screen elements.
- **Every place the screen pass stops** (`probe_screens.py`): `pref_video.xml` (`InGameLockedListPreference` ×3, `:6`,
  `:15`, `:31`; and then `video_retroarch_shader_preset` with no `@array`, `:46-50`, which `melonds.py:203-204` rejects:
  from reading); `pref_input.xml` (`InGameLockedPreference`, `:6`, `:12`); `pref_retroachievements.xml`
  (`RetroAchievementsProfilePreference`, `:5`). The other 10 screens read whole (51 keys); `pref_main` declares none.
- **Every code call** (`probe_code_calls.py`, the scanner's own regexes): `SharedPreferencesSettingsRepository.kt` 124
  read, 2 not (`:123` variable key; `:846` dotted constant `RetroArchShaderLibraryManager.KEY_LIBRARY_VERSION`);
  `GitHubProdUpdatesRepository.kt` 5 read, 1 not (`:52`, key on the next line); the other three files and the editor
  read whole.
- **Literal tokens** (`token_check.py`, 28 from `melonds.py`'s AST): **25 found at the same path, 3 not found**; on
  melonDS all 28 are found.

### Every file melonDS's scanner reads, on the fork (56; `tree_diff.py` for same/changed)

| file (`wm:`) | vs melonDS | the scanner's read on the fork |
|---|---|---|
| `buildSrc/src/main/kotlin/AppConfig.kt` | changed | same: `0.8.0.rc2` (`:8`), target 36 (`:2-3`) |
| `app/build.gradle.kts` | changed | same: `me.magnum.melondualds` (`:37`), `gitHub`/`prod` (`:92`, `:103`), no suffix on released blocks |
| `.github/workflows/release.yaml` | changed | tokens same (`:39`, `:66`); but the 0.8.0.rc2 asset isn't this workflow's (A) |
| `di/AppModule.kt` | changed | same (`:44`) |
| `app/src/gitHubProd/…/di/GitHubProdModule.kt` | changed | same (`:26`) |
| `res/values/arrays.xml`, `res/values/strings.xml` | changed | same (parse; new arrays and strings) |
| `res/values/strings_theme.xml`, `res/values-v29/strings_theme.xml` | same | same |
| `res/xml/pref_main.xml` | changed | same (rows now keyed; still 9 fragments) |
| `res/xml/pref_general.xml`, `app/src/gitHub/res/xml/pref_general_updates.xml`, `pref_roms.xml`, `pref_save_files.xml`, `pref_system.xml`, `pref_audio.xml` | changed | same shapes (new keys read) |
| `res/xml/pref_video.xml` | changed | **shape changed:** `InGameLockedListPreference`; a list without entries |
| `res/xml/pref_input.xml` | changed | **shape changed:** `InGameLockedPreference` (a row class extending `Preference`) |
| `res/xml/pref_retroachievements.xml` | changed | **shape changed:** `RetroAchievementsProfilePreference` (row class) |
| `pref_cheats.xml`, `pref_rewind.xml`, `pref_internal_firmware_settings.xml`, `pref_custom_firmware.xml` | same | same |
| 12 fragments under `ui/settings/fragments/` (General, Roms, SaveFiles, System, Video, Audio, Input, RetroAchievements, Firmware, CustomFirmware changed; Cheats, Rewind same) | 10 changed | same: each names its `R.xml` screen |
| `ui/settings/fragments/SoftInputBehaviourPreferencesFragment.kt` | changed | same (editor, 2 calls) |
| `ui/settings/preferences/StoragePickerPreference.kt` | changed | same token (`:61`); a pick now adds to a multi set |
| `…/SoftwareInputBehaviourPreference.kt`, `FirmwareColourPickerPreference.kt`, `FirmwareBirthdayPreference.kt`, `MacAddressPreference.kt`, `BiosDirectoryPickerPreference.kt` | same | same |
| `app/src/gitHub/…/github/GitHubConstants.kt` | changed | same (+`PREF_KEY_GITHUB_UPDATE_CHANNEL`, `:6`) |
| `impl/SharedPreferencesSettingsRepository.kt` | changed | **token changed and shape changed:** states `getString("save_state_location", "save_dir")!!` → `getEnumPreference("save_state_location", SaveStateLocation.SAVE_DIR)` (`:1531`); 14 keys read through `getEnumPreference` (`:122-127`); a dotted constant (`:846`); the six saves tokens and the three getters same |
| `common/retroachievements/AndroidRAUserAuthStore.kt`, `impl/AndroidRetroAchievementsRepository.kt` | changed | same |
| `migrations/Migrator.kt` | same | same |
| `app/src/gitHubProd/…/GitHubProdUpdatesRepository.kt` | changed | **shape changed:** two preference files in one class, routed by receiver (`settingsPreferences` default, `statePreferences` github); a getter split over two lines (`:52-53`). `melonds.py:108` routes the whole file to `preferences-github` |
| `common/contracts/DirectoryPickerContract.kt`, `common/UriPermissionManager.kt` | same | same |
| `ui/settings/PreferenceFragmentHelper.kt`, `ui/romlist/RomListViewModel.kt` | changed | same (`:144`; `:311`, `:315`) |
| `impl/FileSystemRomsRepository.kt` | changed | **token changed:** `getRomFromUri(file.uri, directory.uri)` → `fileRomProcessor.getRomFromUri(fileState.uri, fileState.parentUri)` (`:712`, parent `:812`); `getRomFromUri(uri, null)` same (`:205`) |
| `impl/emulator/SramProvider.kt` | changed | **token changed:** `replaceAfterLast('.', "sav"` → `replaceAfterLast('.', saveExtension, …)`, `saveExtension` `srm` or `sav` (`:22-23`) |
| `impl/FileSystemConfigurationDirectoryVerifier.kt` | changed | same tables and sizes (`:128-138`) |
| `ui/emulator/input/InputProcessor.kt` | changed | same (`:59`) |

- **Count:** of the 56, **49 hold** (16 byte-identical, 33 changed but read the same) and **7 don't**: three screens
  (shape), `SharedPreferencesSettingsRepository.kt` (token and shape), `GitHubProdUpdatesRepository.kt` (shape),
  `FileSystemRomsRepository.kt` and `SramProvider.kt` (token). None moved or gone.

### Files WatermelonDS's facts need that melonDS's scanner doesn't read
- New custom classes: `InGameLockedListPreference.kt`, `InGameLockedPreference.kt`, `RetroAchievementsProfilePreference.kt`.
- Code keys and files: `common/retroachievements/AndroidRAUserProfileStore.kt`, `common/retroachievements/RetroAchievementsEndpointProvider.kt`,
  `impl/RetroArchShaderLibraryManager.kt`, `impl/SettingsBackupManager.kt`, `debug/DebugCommandStateStore.kt`,
  `impl/retroachievements/offline/HardcoreOfflineLossTracker.kt`, `impl/ShaderCompileTimeStore.kt` (to know it is free-keyed),
  `app/src/release/java/…/ReleaseStateCommandReceiver.kt` (writes 12 keys).
- Enum values for code-only keys: `domain/model/DualScreenPreset.kt`, `domain/model/ScreenAlignment.kt`, `domain/model/RetroArchShaderSource.kt`.
- Visibility: `res/values/feature_switches.xml` (also in melonDS's research table, not read by the scanner).
- If routes use them: `app/src/release/AndroidManifest.xml` and the receiver (F); `impl/SettingsBackupManager.kt` (mirror);
  `impl/FileSystemRomsRepository.kt` `.opts` and `impl/dtos/rom/RomConfigDto.kt`; `impl/emulator/DldiFolderSyncManager.kt`;
  `impl/AppLogFileRecorder.kt`.

### Shapes a WatermelonDS scanner must parse that melonDS's doesn't
1. A custom class with a multi-line or `@JvmOverloads` constructor, and custom row classes that extend `Preference`
   (store nothing, not a problem).
2. A `ListPreference` whose entries are set in code: a `string` with no values.
3. Keys read through a helper, `getEnumPreference("<key>", <Enum>.<CONST>)`: string, default the lowercased constant;
   for a code-only one (`dual_screen_preset`), values from the enum class or none.
4. A constant named through another class (`X.KEY_…`), and a getter whose key is on the next line.
5. One class holding two preference files, told apart by the receiver variable.
6. Three more private preference files, one free-keyed.
7. The saves extension token (`sav`/`srm`), the states token through the helper, the ROM-scan token.
8. Release rule: no tag pattern reproduces the pack (A); the workflow's asset name isn't the release's.

### One module or two
- **What is shared:** the package layout (namespace `me.magnum.melonds`, the same paths), the screen walk, resources,
  BIOS verifier, grant tokens, input, build reader: the parts that hold above.
- **What differs:** `SOURCE`, the release rule, 7 of 56 files' shapes or tokens, ~12 more files, three more preference
  files, routing by receiver.
- **Upstream doesn't share the fork's shapes:** at upstream `master` (`c42995ca`, 2026-09-12) the repository has no
  `getEnumPreference` (0 hits), still reads `save_state_location` with `getString(…, "save_dir")!!`
  (upstream `master:…/impl/SharedPreferencesSettingsRepository.kt:419`), has the same six custom classes and the `"sav"`
  token (upstream `master:…/impl/emulator/SramProvider.kt:21`). So melonDS's next release won't push melonDS's
  scanner toward these shapes (Inferred from `master`, not a release).
- Options for the design view: (a) one module with parameters (package, source, tag rule, token variants, extra
  files); (b) `watermelonds.py` importing melonDS's helpers; (c) a shared helper module both use (open question 1).

### Shapes the schema lacks (against reap:docs/topics/scanning.md, `format` 5)

| # | what WatermelonDS has | why `format` 5 can't say it | proposal |
|---|---|---|---|
| 1 | the ROM folder is a **set** of picked folders, each pick adding one (D) | a place is one folder; `list` is for keys only (scanning.md:90-93), and the picker mover's instruction is "pick your folder" | a picker mover flag `adds: true` (the instruction says "add your folder"; reap reads every grant as a candidate) |
| 2 | the settings mirror `melonDualDS.opts`: the default file's keys nested under `settings`, minus five, in a folder chosen by `use_rom_dir` off **and** `sram_dir` set, else a private key, else the first ROM folder; present only while a switch is on; restored by a dialog (F) | `keys_from`/`takes` (scanning.md:209-214) can't nest another file's keys under a member or exclude some; `when: key` can't say "is set" or read a private fallback | a file place `{kind: file, format: json, keys_from: <prefs>, takes: all, under: ["settings"], except: [...]}`, `at` alternatives on `saves` (`when: key` with `use_rom_dir` false and a new `is: set` for `sram_dir`) and on `roms`; or keep it out of the stored scan and describe the import in the mapping |
| 3 | 12 keys settable by an exported broadcast, behind a `debug.*` property and an explicit component (F) | the stored scan records no way to set a key; routes live in the mapping, and the automation route's actions are `input` and `uiautomator` (writing.md:66, :112-114) | a top-level `commands` list: `{action, component, gate: {property, is}, extras: [...], writes: [{file, key, from}]}`, so a release that drops an action is Gone; the mapping's automation route names one |
| 4 | markers present only while a switch is on (`melonDualDS.opts`, `melonDualLog.log`) | `marker` is unconditional (scanning.md:193-194) | `marker` with `if` (`file`, `key`, `is`); or no marker, as melonDS |

- Not gaps: the 70 new keys (bool, int, string, enum with or without values, `picker_uri`; longs as `int`); the per-ROM
  `.opts` file (`scope: game`, `at: [{base: saves, path: "{game}.opts"}]`, `format: json`, nested key paths), except its
  `customControllerConfiguration` sub-tree, a keyed list like melonDS's `controller_config.json` (melonDS research G
  row 3, not taken); the free-keyed `shader_compile_times.xml` (left out, like PPSSPP's free-keyed sections, scanning.md:248-250).

### Proposed stored scan (proposal, expressible in `format` 5 as it stands)

```json
{
  "format": 5,
  "app": "watermelonds",
  "build": {"package": "me.magnum.melondualds", "flavor": "gitHubProd", "target_sdk": 36},
  "source": {"repository": "https://github.com/SapphireRhodonite/WatermelonDS.git", "release": "0.8.0.rc2", "commit": "6f716d78527490623ea773356f074bb6a51a853d"},
  "version": "0.8.0.rc2",
  "places": {
    "bios_ds": "as melonds.scan.json",
    "bios_dsi": "as melonds.scan.json",
    "debug_command_state.xml": {"kind": "file", "format": "preferences", "keys_from": "own", "at": [{"base": "private", "path": "shared_prefs/debug_command_state.xml", "when": "always"}], "moved_by": []},
    "hardcore_offline_loss_tracker.xml": {"kind": "file", "format": "preferences", "keys_from": "own", "at": [{"base": "private", "path": "shared_prefs/hardcore_offline_loss_tracker.xml", "when": "always"}], "moved_by": []},
    "me.magnum.melondualds_preferences.xml": {"kind": "file", "format": "preferences", "keys_from": "own", "at": [{"base": "private", "path": "shared_prefs/me.magnum.melondualds_preferences.xml", "when": "always"}], "moved_by": []},
    "preferences-github.xml": "as melonds.scan.json",
    "roms": "as melonds.scan.json (gap 1 for the set)",
    "saves": "as melonds.scan.json, with needs on me.magnum.melondualds_preferences.xml",
    "states": "as melonds.scan.json"
  },
  "input": {"autodetect": "by_keycode", "modifier": null},
  "systems": null,
  "keys": "the 129 of C (128 without input_show_soft)"
}
```

- Candidates the design view decides (open questions 4, 9): a `game_options` place for `<rom>.opts`; the mirror (gap 2);
  `commands` (gap 3). Lossy as written: `roms` says one folder (gap 1).

## H. Against melonDS's stored scan (`reap:src/reap/data/apps/melonds.scan.json`, 60 keys, 7 places)

`compare_stored.py`, files matched by role (melonDS's default file ↔ WatermelonDS's), output in `out/compare_stored.txt`.

- **Keys:** same **55**; changed **4**: `audio_latency` default `medium` → `low`; `video_filtering` + `scanlines`,
  `retroarch`; `video_internal_resolution` + `12`, `16`; `video_renderer` + `vulkan`, `compute`; gone **1**:
  `preferences-github.xml` `github_check_for_updates` (read from the default file now, C); added **70** (C, table), of
  which 64 in the default file, 5 in the tracker file, 1 in `debug_command_state.xml`; one of the 64 is the legacy
  `input_show_soft` melonDS's stored scan leaves out.
- **Places, one by one:**
  - `bios_ds`: same (picker, grant, `holds` 16 KiB / 4 KiB / 128-256-512 KiB, D);
  - `bios_dsi`: same (`holds`, marker `nand.bin`); `nand.bin` must now open read-write, still any size;
  - `me.magnum.melonds_preferences.xml` → `me.magnum.melondualds_preferences.xml`: same shape, the name follows the package;
  - `preferences-github.xml`: same place, 2 keys instead of 3;
  - `roms`: same fit, but a set of folders (gap 1);
  - `saves`: same `at` and mover; files may be `.srm`;
  - `states`: same;
  - new: `debug_command_state.xml`, `hardcore_offline_loss_tracker.xml` (and the left-out `shader_compile_times.xml`);
    candidates `<rom>.opts`, `melonDualDS.opts`, the DLDI and shader folders (D).
- **Build, version, input:** package and version differ; flavor and target SDK the same; input the same
  (`by_keycode`, no modifier) with one more bindable action.

## I. Open questions for the user

1. **One scanner module or two.** Recommendation: a separate `watermelonds.py` that imports melonDS's unchanged helpers
   (resources, screen walk, BIOS verifier, grants, input, build), with its own release rule, token variants, the new
   class and helper shapes and the extra files: 49 of 56 reads are shared; of the 7 that differ, the shapes checked on
   upstream `master` (the helper, the states and saves tokens, the custom classes) are fork-only; and a parameter set
   would carry two token sets per fact.
2. **Whether `.rcN` tags are releases reap should take.** The pack takes `0.8.0.rc2` because GitHub marks it a release;
   it skipped `0.7.0.rc1`–`rc5`. No tag pattern tells them apart (A). Recommendation: the release rule is the pack's
   GitHub release (scanning.md:385's default row), so the scan reads what reap installs; reap-scan then needs the
   releases API for this app (scanning.md:495-496 says it reads tags with git only). Alternative: a git rule that
   orders `.rcN` below its final, accepting that it may pick a prerelease the pack skips.
3. **The broadcast receiver as a route, and the gate's automation question.** It can set 12 keys (9 a user would
   change: renderer, internal resolution, JIT, frameskip ×2, speed limit, RA ×2, mute on fast-forward; 3 debug), nothing
   about folders, binds, hotkeys or dual screens, and has no read-back. It needs `setprop debug.melonds.release_state_commands 1`
   after each boot, an explicit-component broadcast, and `--include-stopped-packages` after reap's close; it's a
   debug facility of a fork, so any release may drop it. Recommendation: record it (gap 3) and treat it as the
   automation route for those keys only if phase 3's gate builds automation at all; check on a device that the
   property can be set from the shell and that a write lands with the app closed. Without it, those keys go by hand.
4. **The settings mirror as an app-import route and a read-back.** It covers every default-file key but five, needs the
   switch on and a "Restore" tap, and overwrites cheats if the file has them (F). Recommendation: a candidate route
   for the private settings that would otherwise go by hand, decided in the design view after a device check; not a
   stored place until a mapping uses it (gap 2).
5. **Whether the extra keys need a new schema shape.** Recommendation: no for the keys (format 5 covers them); yes,
   but only if taken, for the places and routes in gaps 1–3; gap 4 not now.
6. **Whether the Thor's dual-screen needs are settings in these keys.** The relevant keys are `external_display_mode`
   (default `melon_dual_ds`: the emulator drives a secondary display when one exists, `wm:ui/emulator/EmulatorActivity.kt:1526-1532`)
   and the dual-screen preset group (default `off`, "Disabled (manual layout)", `strings.xml:627`), plus the private
   `layouts.json`. All private; the receiver sets none of them. Recommendation: answer open check 8
   (reap:docs/topics/devices.md:122) on the Thor first; if a change is needed, it goes by hand (or through the mirror).
7. **Which keys to store.** Recommendation: the 128 (drop `input_show_soft`, as melonDS), including the debug and RA
   bookkeeping keys and the two small private files, as "every key the app has"; leave out `shader_compile_times.xml`.
8. **Secrets.** Recommendation: `ra_token`, `ra_username`, `ra_profile_username`, `firmware_settings_nickname` (the
   schema's "a token … or a user name", and melonDS's choice); ask: the tracker's `user_id` and `ra_offline_proxy_client_host`.
9. **The per-ROM `.opts` file.** It's the one config file in a folder adb can reach, holding per-game renderer,
   resolution, filtering, shader, RA and binds. Recommendation: record it as a `game` place only when a reap setting is
   per-game; not now.
10. **The ROM folder as a set (gap 1).** Recommendation: keep melonDS's `roms` shape now and have "where it is now" take
    every grant as a candidate; add `adds` if the design view wants the instruction to say "add".
11. **`build.flavor` when the asset isn't the workflow's.** Recommendation: keep `gitHubProd` (the APK manifest agrees,
    B), and have the scanner check the workflow's variant as melonDS's does, but not claim the asset name.

## Progress

- 2026-10-16 09:18 CDT: read the brief, the melonDS report (A–I), spec (feature 13, Terms), scanning.md (whole),
  writing.md (routes, places, hotkeys), pack.md (GitHub), melonDS's scanner, its stored scan and its test tree.
- 2026-10-16 09:20 CDT: pack v8.0.1 (same sha256 as the melonDS research's copy) and the WatermelonDS releases
  listing fetched; resolved by script to `0.8.0.rc2` (GitHub marks it not a prerelease); cloned shallow at the tag
  (`6f716d78`), tree identical to the melonDS research's clone.
- ~2026-10-16 09:25 CDT: fork and upstream history fetched without blobs; last git merge of upstream is `6ae15023`
  (2026-03-02); later upstream work came in as squashed commits through upstream `ae8790bd` (2026-05-18). `git cherry`
  patch-equivalence was tried and abandoned (a promisor object the remote refuses).
- 2026-10-16 09:26 CDT: APK downloaded (sha256 matches the release's digest), manifest read through `reap.apk.axml`.
- ~2026-10-16 09:28 CDT: melonDS's scanner run offline on the fork (first ScanError at `pref_video.xml`), each part
  probed, and its 28 literal tokens checked by script (25 same path, 3 not found).
- ~2026-10-16 09:35 CDT: key script `wm_keys.py` run; receiver, settings mirror, per-ROM `.opts`, DLDI, log file read.
- ~2026-10-16 09:42 CDT: key table compared with melonDS's stored scan (55/4/1/70), added keys grouped, tag rules
  tested, receiver actions tabulated, screen and code-call probes run, upstream `master` checked for the fork's shapes.
- 2026-10-16 09:46 CDT: report drafted.
- 2026-10-16 09:53 CDT: report read end to end against the clone and the script outputs; corrected the not-stored
  breakdown (23 rows; the nested screen is one of the 4 non-persistent elements), the code-only dual-screen count (9),
  the screens the probe read whole (10, 51 keys), the code files read whole (3 plus the editor), the receiver's
  user-facing keys (9 of 12), two verifier line ranges, and the mirror's proposed `at` (on `saves` and `roms`, not
  `in_roms`).

## Open / blocked

- The eleven questions above, for the user. Nothing blocked on source.
- Not checked on a device: setting `debug.melonds.release_state_commands` from the shell; a receiver write landing
  with the app closed or force-stopped; the settings mirror's restore dialog; what `dumpsys activity permissions`
  shows for several ROM-folder grants; whether the Thor's second screen is a secondary display to the app (check 8).
- Not checked in the APK: `settings_backup_restore_enabled` and `settings_audio_latency_enabled` in `resources.arsc`;
  the asset was built by hand (A), so the tag's source is the only evidence for them.
- The upstream relation after `ae8790bd` rests on commit messages, not patch equivalence.
