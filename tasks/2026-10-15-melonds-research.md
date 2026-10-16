# melonDS source research, for the scanner plan

## Status: Done
Started: 2026-10-15 19:19 CDT · Updated: 2026-10-15 20:07 CDT
Source read once at the release the pack resolves; facts below are for the design view and melonDS's scanner plan.

- **Repository:** `https://github.com/rafaelvcaetano/melonDS-android.git`
- **Tag:** `2.0.1` (lightweight; `git ls-remote` peels nothing), the same tag the earlier project read.
- **Commit:** `5ec3648d68382dea9c17d6fbf02544e5c2c0afed` ("Release 2.0.1", 2026-05-06 00:45:57 +0100). The same commit the
  earlier project scanned, so every difference in H is method, not a release.
- **Native library:** submodule `melonDS-android-lib` at `654270ec019d7311366c5efc09bb1359e8c6223e` (the commit the
  tag pins), fetched shallow only to read where internal firmware is kept.
- **Cloned:** 2026-10-15 19:21 CDT, `--depth 1`, nothing built or run.
- **APK checked:** the release asset `app-gitHub-prod-release.apk` (21,061,910 bytes), downloaded to the scratch area;
  its binary manifest was read with reap's own `reap.apk.axml` (no melonDS code run).
- **WatermelonDS** (`me.magnum.melondualds`) was read only far enough to settle what it is (A, B): its pack entry, its
  repository metadata, its build files, its manifest and APK manifest, and one run of the key script for a set
  difference.

Paths without a prefix are melonDS-android's, at `2.0.1`. `lib:` is `melonDS-android-lib` at `654270e`. `wm:` is
`SapphireRhodonite/WatermelonDS` at `0.8.0.rc2`. `reap:` is this repository. `earlier:` is `retro-emulation-scripts`.
Kotlin paths that start `impl/`, `ui/`, `di/`, `common/`, `domain/` or `migrations/` are under
`app/src/main/java/me/magnum/melonds/`, and `res/` is `app/src/main/res/`. A bare file name is one cited with its
full path earlier in the same section, or the only file of that name in the tree.
"Inferred" marks a conclusion the source doesn't state; "Android's rule" marks platform behaviour, not melonDS code.

## Goal

Read melonDS's Android source once, at the release reap's pack resolves, into a factual report that the design view
and then the implementation plan for melonDS's scanner are built from. No scanner is written here.

## Decisions

- **Which release:** the one the pack's `MelonDS` entry resolves to today, worked out from the pack's latest release
  (`v8.0.1`, fetched 2026-10-15) and the GitHub releases listing, with reap's GitHub rule (reap:docs/topics/pack.md:94-117).
  `reap pack --resolve` wasn't used: it needs a device and config, and it would fail on the dual-screen variant (A).
- **What was read, in full or in the named ranges:** `buildSrc/src/main/kotlin/AppConfig.kt`, `app/build.gradle.kts`,
  `.github/workflows/release.yaml`, `app/src/main/AndroidManifest.xml`, `app/src/gitHub/AndroidManifest.xml`, every
  `res/xml/pref_*.xml` in `main` and `gitHub`, `res/values/{arrays,strings,strings_theme,feature_switches,attrs_preferences}.xml`,
  `res/values-v29/strings_theme.xml`, `impl/SharedPreferencesSettingsRepository.kt` (all 599 lines),
  `impl/SettingsBackupManager.kt` (all), `di/AppModule.kt`, `ui/settings/PreferenceFragmentHelper.kt`, the six classes
  in `ui/settings/preferences/`, the settings fragments (keys and listeners), `common/UriPermissionManager.kt`,
  `common/contracts/DirectoryPickerContract.kt`, `common/DirectoryAccessValidator.kt`, `ui/romlist/{RomListActivity,RomListViewModel,NoRomSearchDirectoriesFragment}.kt`,
  `impl/FileSystemRomsRepository.kt`, `impl/emulator/SramProvider.kt`, `impl/FileSystemSaveStatesRepository.kt`,
  `impl/FileSystemConfigurationDirectoryVerifier.kt`, `domain/services/{ConfigurationDirectoryVerifier,EmulatorLaunchPreconditionChecker}.kt`,
  the input model (`domain/model/{Input,InputConfig,ControllerConfiguration}.kt`, `impl/dtos/input/*.kt`,
  `impl/input/DefaultControllerConfigurationFactory.kt`, `ui/emulator/input/InputProcessor.kt`,
  `ui/inputsetup/InputSetupViewModel.kt`, `ui/inputsetup/ui/InputSetupScreen.kt` labels), `common/retroachievements/AndroidRAUserAuthStore.kt`
  (key names only), `migrations/{Migrator,Migration6to7,Migration34to35}.kt`, `di/MigrationModule.kt`, the `gitHub`,
  `gitHubProd` flavor sources, `app/src/main/cpp/MelonDSAndroidConfiguration.cpp`, `lib:src/android/{MelonInstance,PlatformAndroid}.cpp`
  (named ranges), `README.md`; targeted greps elsewhere (cited where used).
- **Counting by script, not by eye.** Scripts in `scratchpad/melonds/scripts/` of this session
  (`/private/tmp/claude-501/-Users-andy-Projects-retro-emulation-android-provisioner/f8ade4b3-5759-4f57-8289-30cce31a0062/scratchpad/melonds/scripts/`),
  each run with `python3 -I`, paths as arguments:
  - `pack_entries.py`: the three pack files' melon entries, decoded;
  - `resolve_github.py`: reap's GitHub rule over the releases listing;
  - `melonds_keys.py`: every preference screen (with `gitHub` replacing `main`), every `get`/`put`/`remove` on a
    SharedPreferences in the `main`, `gitHub`, `gitHubProd` Kotlin, values and labels from the resources. It found 0
    unknown preference tags and 16 unresolved call sites, all dynamic (`SettingsBackupManager` restore and
    `PreferenceFragmentHelper` summaries, which take the key from a variable). Counts in C are its output;
  - `input_labels.py`: the configurable inputs, labels, default binds;
  - `apk_manifest.py`: both APK manifests through `reap.apk.axml`'s parser and string-pool helpers;
  - `compare_keys.py`: melonDS against WatermelonDS key sets;
  - `earlier_shape.py`, `earlier_section.py`, `earlier_diff.py`: the earlier project's file.
- **The earlier project's file** was read only through those scripts (counts, field names, one example per shape,
  set differences). Nothing from it is copied into reap.
- **No label of mine is a fact.** Where I propose a stored-scan shape (G) it says "proposal".

## A. Release rule and version

- **Where the APK comes from** (pack `v8.0.1`, entry `me.magnum.melonds`, name `MelonDS`): `overrideSource: GitHub`,
  `url: https://github.com/rafaelvcaetano/melonDS-android`, `sortMethodChoice: date`, `fallbackToOlderReleases: true`,
  `includePrereleases: false`, `autoApkFilterByArch: true`, no `apkFilterRegEx`, no `preferredApkIndex` (so 0),
  `versionExtractionRegEx: v?(.+)` (display only). Identical in `v7.19.0` standard and dual-screen.
- **What it resolves to (2026-10-15):** 29 releases listed, none a draft, 9 prereleases (`nightly-release`, the alphas,
  `beta-1.0.0`, `beta-1.1.0`). Newest non-prerelease by `published_at` is `2.0.1` (2026-05-06), with one APK asset,
  `app-gitHub-prod-release.apk`, so the CPU filter has nothing to choose. **Tag `2.0.1`, commit `5ec3648d…`**, the
  same as the earlier project's.
- **Tags (`git ls-remote --tags`):** 30. Shapes: 20 `beta-N.N[.N]`, 6 `alpha-N.N[.N]`, 3 plain `N.N.N` (`1.0.0`,
  `2.0.0`, `2.0.1`), 1 `nightly-release` (the only annotated tag; a moving tag). `1.0.0` has no release. No `v` prefix.
- **A git-only rule would agree today:** highest `(\d+)\.(\d+)\.(\d+)` tag is `2.0.1`. It would skip `beta-*` releases
  (`beta-1.10.0` was a full release in 2025) and would count `1.0.0`, which has no release (open question 9).
- **Version string in source:** `const val versionName = "2.0.1"`, `versionCode = 40` (`buildSrc/src/main/kotlin/AppConfig.kt:7-8`),
  read by `app/build.gradle.kts:31-32`. The `gitHub` flavor appends `versionNameSuffix = " GH"` (`app/build.gradle.kts:69`),
  so the installed name is `2.0.1 GH`. reap's check that the installed name starts with the reviewed version
  (reap:docs/topics/writing.md:290-292) holds for `2.0.1` (Inferred).
- **The APK confirms it:** package `me.magnum.melonds`, versionCode 40, versionName **`2.0.1 GH`**, minSdk 24, targetSdk 36,
  ABIs `arm64-v8a`, `armeabi-v7a`, `x86_64`.
- **Which flavor the release asset is:** `.github/workflows/release.yaml:39` runs `:app:assembleGitHubProdRelease` and
  publishes `app/build/outputs/apk/gitHubProd/release/app-gitHub-prod-release.apk` (`:55`).
- **WatermelonDS is a separate repository, not a flavor:**
  - its pack entry is `me.magnum.melondualds`, `url: https://github.com/SapphireRhodonite/WatermelonDS`, GitHub source,
    `allowIdChange: true`; `v8.0.1` describes it as "Nintendo DS emulator (melonDS fork)";
  - the GitHub repository API reports `fork: true`, parent `rafaelvcaetano/melonDS-android`, default branch `Develop`;
  - its own versions: it resolves to release `0.8.0.rc2` (tag commit `6f716d78527490623ea773356f074bb6a51a853d`,
    released 2026-09-25), APK `WatermelonDS-0.8.0.rc2.apk`; 31 tags `0.0.1` … `0.8.0.rc2`; `wm:buildSrc/src/main/kotlin/AppConfig.kt:7-8`
    has `versionCode = 40`, `versionName = "0.8.0.rc2"`;
  - its `applicationId = "me.magnum.melondualds"` is in its own build file (`wm:app/build.gradle.kts:37`), with
    namespace `me.magnum.melonds` (`:33`) and the same flavor names (`:83-111`). melonDS's build file has no
    `melondualds` anywhere (its only suffixes are `.nightly` and `.dev`, `app/build.gradle.kts:55`, `:78`);
  - its native library is its own fork, `SapphireRhodonite/melonDS-android-lib` (`wm:.gitmodules`).
  - So the earlier project's belief (reap:docs/topics/scanning.md:439) is **refuted**: one melonDS scan can't cover it
    by flavor.
- **melonDS itself now does dual screens:** the `2.0.0` release notes say "Add support dual-screen devices (thanks to
  @SapphireRhodonite for the initial implementation …)". In `2.0.1` that is a layouts feature (secondary-display layout
  variants, `impl/layout/UILayoutProvider.kt:160-172`), not a preference.
- **The pack changed today, which reaches beyond melonDS:** `v8.0.0` (2026-10-15 16:32 UTC) and `v8.0.1` ship **one**
  file, `obtainium-emulation-pack-<tag>.json`; their notes say "The dual-screen file is gone" and "Azahar and MelonDS
  absorbed their dual-screen forks". reap expects two assets and errors for a device whose variant asset is missing
  (reap:docs/topics/pack.md:16-19). The Thor's built-in profile picks `dual-screen` (reap:docs/topics/pack.md:30), so
  with `pack.version: latest` the Thor now gets an error (Inferred from those two lines; not run). WatermelonDS is still
  an entry in `v8.0.1` (69 entries, no duplicate ids).

## B. The Android build

- **One app module:** `namespace = "me.magnum.melonds"` (`app/build.gradle.kts:24`); `defaultConfig`
  `applicationId = "me.magnum.melonds"` (`:28`), `minSdk = AppConfig.minSdkVersion` = 24, `targetSdk = AppConfig.targetSdkVersion`
  (`:29-30`) = `compileSdkVersion` = 36 (`AppConfig.kt:2-4`). ABIs `armeabi-v7a`, `arm64-v8a`, `x86_64` (`:35`).
- **Flavors** (two dimensions, `:59-81`):

  | dimension | flavor | applicationId | versionName suffix |
  |---|---|---|---|
  | `version` | `playStore` (`:62`) | — | ` PS` (`:64`) |
  | `version` | `gitHub` (`:66`, default `:68`) | — | ` GH` (`:69`) |
  | `build` | `prod` (`:72`, default `:74`) | — | — |
  | `build` | `nightly` (`:76`) | `.nightly` (`:78`) | ` (NIGHTLY)` (`:79`) |

  The `debug` build type adds `.dev` (`:54-55`). The pack's `MelonDS` is **`gitHubProd`** = `me.magnum.melonds`; the
  pack's `MelonDS Nightly` (`me.magnum.melonds.nightly`) is `gitHubNightly`, which reap refuses
  (`useLatestAssetDateAsReleaseDate`, reap:docs/topics/pack.md:209-210).
- **What differs between flavors for config:** the `gitHub` source set adds `res/xml/pref_general_updates.xml` (one
  switch, replacing `main`'s empty file of the same name) and an update provider; `gitHubProd` adds
  `preferences-github` (A, C). No flavor changes a key, a default or a place.
- **Manifest** (`app/src/main/AndroidManifest.xml`, plus `app/src/gitHub/AndroidManifest.xml`):
  - permissions: `POST_NOTIFICATIONS`, `RECORD_AUDIO`, `INTERNET`, Wi-Fi/network state, `NEARBY_WIFI_DEVICES`,
    `VIBRATE`, `CAMERA`, `FOREGROUND_SERVICE_DATA_SYNC` (`:6-15`); `REQUEST_INSTALL_PACKAGES` in the `gitHub` manifest (`:4`);
  - **no storage permission at all:** no `READ_`/`WRITE_EXTERNAL_STORAGE`, no `MANAGE_EXTERNAL_STORAGE`, no
    `requestLegacyExternalStorage`. Every folder is reached through the system picker (`<queries>` for
    `OPEN_DOCUMENT_TREE` and `OPEN_DOCUMENT`, `:19-28`);
  - `android:allowBackup="true"` (`:32`); no `debuggable`, no `profileable`;
  - exported: `RomListActivity` (launcher, `:46-55`), `EmulatorActivity` with actions `${applicationId}.LAUNCH_ROM`
    and `.LAUNCH_FIRMWARE` (`:61-72`), three `CREATE_SHORTCUT` activities (`:94-122`). `SettingsActivity` has no
    `exported` and no intent filter (`:79-87`), so it isn't exported (Android's rule).
- **The APK's merged manifest agrees:** the same permissions plus library ones (`WAKE_LOCK`, `ACCESS_NETWORK_STATE`,
  `RECEIVE_BOOT_COMPLETED`, `FOREGROUND_SERVICE`, the dynamic-receiver permission); no storage permission;
  `allowBackup=true`; `extractNativeLibs=false`; no app receiver (only `androidx.work`/`profileinstaller` ones).
- **Consequence for `build`:** `{"package": "me.magnum.melonds", "flavor": "gitHubProd", "target_sdk": 36}`; the flavor
  name is the Gradle variant the release workflow assembles (`release.yaml:39`).
- **Storage access in practice (B → D):** with no storage permission, melonDS reads and writes only through SAF
  grants it takes for each picked folder or file (D), plus its own `Android/data/<pkg>` folders and private storage.
- **WatermelonDS's APK** (`0.8.0.rc2`): `me.magnum.melondualds`, versionCode 40, min 24, target 36, same three ABIs, no
  storage permission, `allowBackup=false`, and an **exported** `me.magnum.melonds.debug.ReleaseStateCommandReceiver`
  (from its `release` source set, `wm:app/src/release/AndroidManifest.xml:8-…`, with `profileable shell`) taking adb
  broadcasts such as `me.magnum.melondualds.SET_RENDERER`, `SET_IR`, `SET_JIT`, `SET_FAST_FORWARD`, `LAUNCH_ROM`,
  `SAVE_STATE`; its handler writes preferences (`wm:app/src/release/java/me/magnum/melonds/debug/ReleaseStateCommandReceiver.kt:112`,
  `:144`, `:214`). melonDS has nothing like it.

## C. Keys and defaults

### Where they live
- **Default SharedPreferences:** `PreferenceManager.getDefaultSharedPreferences(context)` (`di/AppModule.kt:39-40`),
  injected everywhere else as `SharedPreferences`. Its file is `shared_prefs/<package>_preferences.xml`, so
  `me.magnum.melonds_preferences.xml` (Android's rule for the default name; the source names no file).
  Preference screens write to the same file: no fragment sets another name (grep for `sharedPreferencesName` and
  `PreferenceDataStore`: 0).
- **`preferences-github`:** `context.getSharedPreferences("preferences-github", MODE_PRIVATE)`
  (`app/src/gitHubProd/java/me/magnum/melonds/di/GitHubProdModule.kt:21`), so `shared_prefs/preferences-github.xml`.
- **No DataStore** (grep `DataStore`: 0). **No encrypted preferences.**
- **JSON files in private `files/`** (not preferences, but settings):
  - `controller_config.json`: the controller binds (`impl/SharedPreferencesSettingsRepository.kt:72`, read `:76-88`,
    written `:537-550`) (E);
  - `layouts.json` (`impl/InternalLayoutsRepository.kt:31`), `rom_data.json` (the ROM list and each ROM's config,
    `impl/FileSystemRomsRepository.kt:48`), `backgrounds.json` (`impl/InternalBackgroundsRepository.kt:27`);
  - `wfcsettings.bin`: the internal firmware's Wi-Fi settings (`lib:src/android/MelonInstance.cpp:58-63`, under
    `internalDirectory = context.filesDir`, `impl/SharedPreferencesSettingsRepository.kt:155`).
  - A Room database `melon-database` holds cheats (`di/DatabaseModule.kt:35`).

### Counts (case set: every key the script found, by preference file)

| file | total | string | bool | int | long | string set |
|---|---|---|---|---|---|---|
| `me.magnum.melonds_preferences.xml` | **58** | 25 | 19 | 7 | 2 | 5 |
| `preferences-github.xml` | **3** | 1 | 1 | 0 | 1 | 0 |
| **total** | **61** | 26 | 20 | 7 | 3 | 5 |

- 50 of the 58 are declared on a preference screen (14 screens read, `gitHub`'s `pref_general_updates.xml` replacing
  `main`'s empty one); 8 appear only in code: `input_layout_id`, `rom_sorting_mode`, `rom_sorting_order`
  (`SharedPreferencesSettingsRepository.kt:554-567`), `ra_username`, `ra_token` (`common/retroachievements/AndroidRAUserAuthStore.kt:11-12`),
  `ra_hash_library_last_updated` (`impl/AndroidRetroAchievementsRepository.kt:62`, `:257`), `last_version`
  (`migrations/Migrator.kt:28`, `:47`), `input_show_soft` (legacy, read and removed by `migrations/Migration34to35.kt:15-16`).
- The 3 in `preferences-github`: `github_check_for_updates`, `github_updates_last_check`, `github_updates_skip_version`
  (`GitHubProdUpdatesRepository.kt:24-25`, `:72`; `app/src/gitHub/java/me/magnum/melonds/github/GitHubConstants.kt:5`).
- **One name in both files, and the two don't meet:** the `gitHub` screen's switch `github_check_for_updates`
  (`app/src/gitHub/res/xml/pref_general_updates.xml:7`, added by `GeneralPreferencesFragment.kt:79`) writes the
  default file; the update check reads the same name from `preferences-github` (`GitHubProdUpdatesRepository.kt:72`),
  where nothing writes it. And when that read is false the check returns true (`:73-75`). So the switch has no effect.
- **13 screen keys store nothing** (plain `Preference` rows that open a screen or run an action): `cheats_import`,
  `backup_settings`, `restore_settings`, `input_key_mapping`, `input_layouts`, `ra_login`, `rewind_info`,
  `rom_cache_clear`, `internal_firmware_settings`, `backup_internal_layout`, `backup_external_layout`,
  `restore_internal_layout`, `restore_external_layout`. Not keys.
- No two keys collide; no key is read with two different types (script: 0 type conflicts).

### Types, as a scanner would assign them
Read from the preference class on the screen, cross-checked against every `get`/`put` (script):

| class (screen) | stored as | keys |
|---|---|---|
| `SwitchPreference`, `MasterSwitchPreference` | boolean | 18 |
| `ListPreference`, `SoftwareInputBehaviourPreference` (extends `ListPreference`, `ui/settings/preferences/SoftwareInputBehaviourPreference.kt:7`) | **string**, even for numbers (`video_internal_resolution` is read `getString(…, "1")` then `toIntOrNull()`, `SharedPreferencesSettingsRepository.kt:290-291`) | 16 |
| `SeekBarPreference` | int | 6 |
| `EditTextPreference` | string | 2 |
| `StoragePickerPreference`, `BiosDirectoryPickerPreference` | **string set** of one URI (`StoragePickerPreference.kt:42-51`, `persistStringSet`) | 5 |
| `FirmwareColourPickerPreference` | int 0–15 (`FirmwareColour` index, `FirmwareColourPickerPreference.kt:62`, `:70`) | 1 |
| `FirmwareBirthdayPreference` | string `DD/MM` (`FirmwareBirthdayPreference.kt:44-47`; read day/month at `SharedPreferencesSettingsRepository.kt:219-227`) | 1 |
| `MacAddressPreference` | string | 1 |

- **Longs (3):** `last_version`, `ra_hash_library_last_updated`, `github_updates_last_check`. reap's types have no
  separate long (G).
- **String sets (5):** `rom_search_dirs`, `sram_dir`, `bios_dir`, `dsi_bios_dir` (folder tree URIs) and
  `dsi_camera_static_image` (a picked file's URI). Each holds one element: a pick replaces the set
  (`StoragePickerPreference.kt:43-44`, "TODO: properly add support for multi directory selection";
  `SharedPreferencesSettingsRepository.kt:519-535`); readers take `firstOrNull()` (`:263`, `:268`, `:319`, `:377`).
  `rom_search_dirs` is declared `app:selection="multi"` (`res/xml/pref_roms.xml:10`), but `multiSelection` is read and
  never used (grep: only `StoragePickerPreference.kt:16`, `:34`, `:62`).
- **Enums (16), values from `res/values/arrays.xml`, labels from `res/values/strings.xml:468-620`** (script; value count
  = label count for all but `theme`):
  - `theme` light/dark/system; labels Light, Dark (`values/strings_theme.xml:3-6`), plus "System default" only on
    SDK ≥ 29 (`values-v29/strings_theme.xml:3-7`);
  - `fast_forward_speed_multiplier` `-1` Unlimited, `1.5`, `2`, `3`, `4`, `8` (×); read with `toFloat()` (`SharedPreferencesSettingsRepository.kt:179-180`);
  - `rom_icon_filtering` none/linear; `console_type` ds/dsi ("DSi (Experimental)"); `firmware_settings_language`
    `1` English … `5` Spanish, `0` Japanese; `fps_counter_position` 7 positions incl. hidden; `video_renderer`
    software/opengl; `video_internal_resolution` `1`–`8` ("1x native (256x192)" …); `video_filtering` none, linear,
    xbr2, hq2x, hq4x, quilez, lcd; `dsi_camera_source` 3; `audio_interpolation` 4; `audio_bitrate` 3;
    `audio_latency` 3; `mic_source` 3; `soft_input_behaviour` 4; `save_state_location` save_dir/rom_dir/internal_dir.
- Code-only strings with enum-like values but no screen: `rom_sorting_mode` (`alphabetically`, `recently_played`,
  lowercased `SortingMode`, `domain/model/SortingMode.kt:3-6`), `rom_sorting_order` (`ascending`, `descending`).

### Defaults (case set: the 61)
- 43 keys have an XML `android:defaultValue`; where the code also reads the key with a default, the two agree, except
  for two (script):
  - `enable_jit`: XML `true` (`res/xml/pref_system.xml:23`); code default `Build.SUPPORTED_64_BIT_ABIS.isNotEmpty()`
    (`SharedPreferencesSettingsRepository.kt:276-279`), true on arm64; the switch is disabled on 32-bit devices
    (`SystemPreferencesFragment.kt:120-124`);
  - `theme`: XML `light` (`res/xml/pref_general.xml:13`), but on first start the repository writes `system` on SDK ≥ 29
    and `light` below (`SharedPreferencesSettingsRepository.kt:107-115`). On reap's devices the effective default is
    `system` (Inferred: they are SDK ≥ 29).
- 8 more have a code literal only: `firmware_settings_colour` 0 (`FirmwareColourPickerPreference.kt:81`,
  `SharedPreferencesSettingsRepository.kt:250`), `rom_search_dirs` empty set (`:192`), `rom_sorting_mode`
  `alphabetically` (`:360`), `last_version` 6 (`Migrator.kt:47`), `ra_hash_library_last_updated` 0, `input_show_soft`
  true, and in `preferences-github` `github_check_for_updates` true, `github_updates_last_check` -1.
- 10 have none: `bios_dir`, `dsi_bios_dir`, `sram_dir`, `dsi_camera_static_image`, `input_layout_id` (falls back to
  `LayoutConfiguration.DEFAULT_ID`, `:435-438`), `internal_mac_address`, `ra_username`, `ra_token`, `rom_sorting_order`
  (follows the mode, `:364-370`), `github_updates_skip_version`.
- **Written on first start, not by the user** (Inferred order: migrations run in `MelonDSApplication.onCreate`,
  `MelonDSApplication.kt:39`, and the settings repository's `init` runs when first injected):
  - all migrations run on a fresh install, because `last_version` defaults to 6 (`Migrator.kt:20-30`, `:45-48`;
    registered `di/MigrationModule.kt:44-58`): `Migration6to7` writes empty sets to `bios_dir`, `rom_search_dirs`,
    `sram_dir` (`migrations/Migration6to7.kt:14-18`); `Migration34to35` removes `input_show_soft` and writes
    `soft_input_behaviour` (`migrations/Migration34to35.kt:14-24`); then `last_version` = the versionCode (40);
  - `theme` (above) and a random `internal_mac_address` (`SharedPreferencesSettingsRepository.kt:117-126`).
- **Hidden and unused:** `audio_latency` is hidden (`app:isPreferenceVisible="@bool/settings_audio_latency_enabled"`,
  `res/xml/pref_audio.xml:48`; `false` at `res/values/feature_switches.xml:4`) and nothing calls `getAudioLatency()`
  (grep: 0 callers); the emulator gets `AudioLatency.LOW` hard-coded (`SharedPreferencesSettingsRepository.kt:166`).

### Secrets (case set: the 61, names matching `token|password|user|name|mac`, case-insensitive: `ra_token`, `ra_username`, `firmware_settings_nickname`, `internal_mac_address`, `custom_randomize_mac_address`, `internal_randomize_mac_address`)
- `ra_token` (a RetroAchievements login token) and `ra_username` (`AndroidRAUserAuthStore.kt:11-12`, `:15-20`). Values
  not read.
- `firmware_settings_nickname` (default `Player`, `res/xml/pref_internal_firmware_settings.xml:7-12`): the DS
  nickname other players see (open question 8).
- `internal_mac_address` is random per install (above); the two `randomize` switches are booleans. Not secrets.
- No password key exists.

### Labels
- Every screen key has a title (50 of 50, resolved from `@string`); none of the 11 code-only keys has one.

### What the app writes, and when
- SharedPreferences write the whole in-memory map, so a key the app doesn't know survives an app write once it was in
  the file when loaded (Android's rule; not melonDS code). Moot for reap: the files are private (D).

## D. Places

### No data folder
- melonDS has no single folder it keeps its data in. Its configuration is private (C); what it writes in shared or
  app-external storage is per place below. No preference or launcher extra moves "the data".
- `Android/data/me.magnum.melonds/files` (`getExternalFilesDir(null)`) holds only two fallbacks: `saves/` and
  `savestates/` (below). `Android/data/<pkg>/cache` holds caches: `extracted_roms` (`impl/NdsRomCache.kt:20`),
  `rom_icons` (`impl/RomIconProvider.kt:24`), `background_thumbnails` (`impl/BackgroundThumbnailProvider.kt:13`),
  `updates` (`app/src/gitHub/java/me/magnum/melonds/github/services/GitHubUpdateInstallManager.kt:52`).

### How every folder is picked, and where the pick is kept
- **The picker:** `Intent.ACTION_OPEN_DOCUMENT_TREE` with `FLAG_GRANT_PERSISTABLE_URI_PERMISSION | FLAG_GRANT_PREFIX_URI_PERMISSION`
  and the read/write flags (`common/contracts/DirectoryPickerContract.kt:19-31`). The result is checked
  (`common/DirectoryAccessValidator.kt:34-59`: a tree that is a file, or named `.zip`/`.7z`/`.rar`/`.tar`, is refused
  for write).
- **Kept twice:**
  - in a private preference, as a one-element string set holding the tree URI (`StoragePickerPreference.kt:42-51`;
    `SharedPreferencesSettingsRepository.kt:519-535`);
  - in Android's grant table: `contentResolver.takePersistableUriPermission(uri, flags)` (`common/UriPermissionManager.kt:8-11`),
    called on every pick from a screen (`ui/settings/PreferenceFragmentHelper.kt:117-124`) and from the ROM-list prompt
    (`ui/romlist/RomListViewModel.kt:129-134`).
  - melonDS never releases a grant (grep `releasePersistableUriPermission`: 0), so old picks stay listed.
  - Other grants the same app takes: the DSi camera image (read, `PreferenceFragmentHelper.kt:135-141`), a ROM's GBA-slot
    ROM and save files (`ui/romdetails/RomDetailsViewModel.kt:98-99`), background images (`ui/backgrounds/BackgroundsViewModel.kt:49`).
- **For reap:** the private key can't be read (no root, not debuggable); the grant can, through `dumpsys activity
  permissions` (reap:docs/topics/writing.md:166-171). So these pickers fit `{by: picker, kept: grant}`, with reap
  telling the grants apart by marker, which is weak here (Markers, below).

### ROM folder (`roms`)
- **Default:** none. While `rom_search_dirs` is empty, the ROM list shows a "Set ROM directory" button that opens the
  picker (`ui/romlist/RomListActivity.kt:106-116`, `ui/romlist/NoRomSearchDirectoriesFragment.kt:67-80`); it is also
  in Settings › ROMs (`res/xml/pref_roms.xml:6-13`, `RomsPreferencesFragment.kt:42`). It isn't forced: the app runs
  without it. It asks again only when the set is empty, not when the folder is gone (Inferred from `RomListActivity.kt:108-113`,
  which tests emptiness only).
- **One folder in effect** (C, string sets). Scanned recursively; each ROM records the folder it sits in as its parent
  (`impl/FileSystemRomsRepository.kt:261-272`).
- **Fit:** `{base: none}`, moved by `{by: picker, kept: grant}`. No marker melonDS writes.
- **Frontends:** README: "you will need to have the ROMs you want to launch already scanned by melonDS" (`README.md:21`).
  `EmulatorActivity` takes the ROM as intent data, or the deprecated `uri` / `PATH` extras (`README.md:25-28`;
  `ui/emulator/EmulatorActivity.kt:111-113`, `:136-139`).

### Saves (`saves`)
- **Where** (`impl/SharedPreferencesSettingsRepository.kt:381-398`, `impl/emulator/SramProvider.kt:14-35`), file
  `<rom name>.sav` (extension replaced, `SramProvider.kt:21`):
  1. if `use_rom_dir` is false **and** `sram_dir` is set: the picked folder;
  2. else, if the ROM has a parent folder (it was found by scanning the ROM folder): **beside the ROM**;
  3. else: `Android/data/me.magnum.melonds/files/saves` (`:388-396`). A ROM launched by URI that isn't in the library
     is built with no parent (`impl/FileSystemRomsRepository.kt:124-125`), which is the frontend case README describes
     (`README.md:34-37`).
- **Default:** `use_rom_dir` true (`res/xml/pref_save_files.xml:6-11`), so beside the ROM.
- **What moves it:** the picker on `sram_dir` (`res/xml/pref_save_files.xml:13-20`), which the screen enables only once
  "Save next to ROM file" is off (`android:dependency="use_rom_dir"` with `disableDependentsState="true"`). Both are
  private.
- **Fit:** `beside_rom` first; the `app_external` fallback and the switch-then-pick mover don't fit `format` 4 (G rows
  4–6). No marker (save names follow ROM names).

### Save states (`states`)
- `save_state_location` (`res/xml/pref_save_files.xml:22-29`, default `save_dir`) picks one of three
  (`SharedPreferencesSettingsRepository.kt:400-419`):
  - `save_dir` → wherever saves go (above);
  - `rom_dir` → beside the ROM (throws if the ROM has no parent, `:421-425`);
  - `internal_dir` → `Android/data/me.magnum.melonds/files/savestates` (`:411-417`).
- Files `<rom name>.ml0` … `.ml8`, slot 0 the quick slot (`impl/FileSystemSaveStatesRepository.kt:25-28`, `:55`, `:94`).
  Their screenshots are private: `files/ss_screenshots` (`impl/SaveStateScreenshotProvider.kt:18`, `:58`).
- **Fit:** `at: [{base: saves}]` by default; moved by `{by: preference, name: save_state_location}`; the other two
  alternatives need `when: key` on a private key (G row 5).

### DS BIOS folder and DSi BIOS folder (`bios`, two places)
- **Picked separately**, each by its own `BiosDirectoryPickerPreference` (`res/xml/pref_custom_firmware.xml:29-39`,
  `app:consoleType` ds / dsi), kept in `bios_dir` / `dsi_bios_dir` and the grant table
  (`ui/settings/preferences/BiosDirectoryPickerPreference.kt:27-32`, `CustomFirmwarePreferencesFragment.kt:35-36`).
  No first-run ask; a launch that needs them shows a dialog that opens Settings at the custom-firmware screen
  (`ui/common/rom/EmulatorLaunchValidatorDelegate.kt:72-100`).
- **Default:** none. Neither is needed unless `use_custom_bios` is on (DS) or the console is DSi: with custom BIOS off
  and the ROM's console left at default, melonDS uses its internal BIOS and firmware
  (`domain/services/EmulatorLaunchPreconditionChecker.kt:73-79`; native `userInternalFirmwareAndBios = !useCustomBios`,
  `app/src/main/cpp/MelonDSAndroidConfiguration.cpp:67`). DSi needs **both** folders valid
  (`domain/services/ConfigurationDirectoryVerifier.kt:13-21`; `SharedPreferencesSettingsRepository.kt:134-136`).
- **Files each must hold** (`impl/FileSystemConfigurationDirectoryVerifier.kt:47-98`, `:115-128`; looked up by exact
  name, `SharedPreferencesSettingsRepository.kt:148-154`):

  | folder | file | size the check accepts |
  |---|---|---|
  | DS | `bios7.bin` | 0x4000 (16 KiB) |
  | DS | `bios9.bin` | 0x1000 (4 KiB) |
  | DS | `firmware.bin` | 0x20000, 0x40000 or 0x80000 (128/256/512 KiB) |
  | DSi | `bios7.bin` | 0x10000 (64 KiB) |
  | DSi | `bios9.bin` | 0x10000 (64 KiB) |
  | DSi | `firmware.bin` | 0x20000 (128 KiB) |
  | DSi | `nand.bin` | any (must be a file) |

  The same three names in both folders with different sizes, so one folder can't serve both (Inferred from the table).
- **melonDS writes into them:** with custom BIOS on, the firmware's user settings are saved back to the picked
  `firmware.bin` (`lib:src/android/MelonInstance.cpp:64-73`); the DSiWare manager opens `nand.bin` read-write and
  imports titles into it (`app/src/main/cpp/MelonDSNandJNI.cpp:52`, `:92-130`).
- **Fit:** `{kind: folder, purpose: bios, at: [{base: none}], moved_by: [{by: picker, kept: grant}]}` each. Markers:
  `nand.bin` tells the DSi folder; nothing but sizes tells the DS one (G row 9).

### DSi NAND, firmware, SD card
- **NAND:** `nand.bin` inside the DSi BIOS folder (above), not a separate place.
- **Firmware:** `firmware.bin` inside each BIOS folder; with internal firmware, its Wi-Fi settings go to private
  `files/wfcsettings.bin` (`lib:src/android/MelonInstance.cpp:58-63`). The firmware's user settings otherwise come from
  the `firmware_settings_*` keys (`SharedPreferencesSettingsRepository.kt:218-256`). Nothing fits `purpose: firmware`
  ("firmware the app installs itself").
- **SD-card images:** none. The DSi SD card and DLDI are hard-coded off (`app/src/main/cpp/MelonDSAndroidConfiguration.cpp:93-94`;
  README "Missing Features: DSi SD card support", `README.md:12`).

### Cheats, screenshots
- **Cheats:** imported from a picked XML file (`ui/settings/fragments/CheatsPreferencesFragment.kt:52`, MIME `text/xml`)
  into the private Room database; no cheats folder.
- **Screenshots:** no screenshot feature; only save-state thumbnails, private (above).

### The private files, as places
- `me.magnum.melonds_preferences.xml`: `kind: file, format: preferences, keys_from: own`, `at: [{base: private,
  path: shared_prefs/me.magnum.melonds_preferences.xml}]` (the name is Android's rule, C). adb can't read or write it
  (no root; release build not debuggable, B).
- `preferences-github.xml`: the same, `shared_prefs/preferences-github.xml`.
- `controller_config.json`: `kind: file, format: json`, `at: [{base: private, path: files/controller_config.json}]` (E).
- `layouts.json`, `rom_data.json`, `backgrounds.json`, `wfcsettings.bin`, `databases/melon-database`: private, nothing
  in reap's settings reaches them; not proposed as places (G).
- `allowBackup="true"` (B) doesn't open them: `adb backup` of an app targeting SDK 31+ carries no app data (Android's
  rule; Inferred, not checked on a device).

### Markers
- None of melonDS's own: it writes no fixed file into the ROM, saves or states folders. Saves (`*.sav`) and states
  (`*.ml0`–`*.ml8`) follow ROM names. In the BIOS folders, `nand.bin` is unique to the DSi folder; `bios7.bin`,
  `bios9.bin`, `firmware.bin` are in both (G row 9).

### Which of reap's bases and movers fit

| place | base | mover | where `format` 4 can't say it |
|---|---|---|---|
| `roms` | `none` | `picker`, `kept: grant` | no marker; one folder though declared multi |
| `saves` | `beside_rom` | `picker`, `kept: grant` | fallback for unscanned ROMs; mover needs `use_rom_dir` off first; condition keys are private (G 4–6) |
| `states` | `saves` | `preference` (`save_state_location`) | the other two alternatives are `when: key` on a private key (G 5) |
| `bios_ds` | `none` | `picker`, `kept: grant` | required files; marker shared with DSi; used only when custom BIOS or DSi (G 7–9) |
| `bios_dsi` | `none` | `picker`, `kept: grant` | required files (G 8) |
| `me.magnum.melonds_preferences.xml` | `private` | none | `string_set`, long (G 1–2) |
| `preferences-github.xml` | `private` | none | — |
| `controller_config.json` | `private` | none | keys inside a list (G 3) |
| `data` | — | — | no such folder (open question 3) |

## E. Input

- **Stored in `files/controller_config.json`**, private (C). Written whole on every change (`SharedPreferencesSettingsRepository.kt:537-550`),
  read once per process (`:75-88`, a `lazy`); a missing or unreadable file means the default map (`:83-85`).
- **Shape** (`impl/dtos/input/ControllerConfigurationDto.kt:7-10`, `InputConfigDto.kt:8-39`): `{"inputMapper": [{"input":
  <Input name>, "assignment": <a>, "altAssignment": <a>}, …]}`, each `<a>` one of `none`, `key` (`deviceId`, `keyCode`),
  `axis` (`deviceId`, `axisCode`, `direction` `POSITIVE`/`NEGATIVE`). Serialized by kotlinx with
  `ignoreUnknownKeys = true`, `explicitNulls = false` (`di/AppModule.kt:53-57`). Inferred from kotlinx's defaults (not
  in the tree): the subtype is a `"type"` field (`"key"`, `"axis"`, `"none"`), a null `deviceId` is left out, and a
  `none` `altAssignment` (its default, `InputConfigDto.kt:12`) is left out.
- **21 configurable inputs, two binds each** (`domain/model/ControllerConfiguration.kt:5-27`; labels from
  `ui/inputsetup/ui/InputSetupScreen.kt:243-263`, script):
  - 13 DS inputs: A, B, X, Y, Left, Right, Up, Down, L, R, Start, Select, and `HINGE` ("Toggle Lid");
  - **8 frontend actions (the hotkeys):** `PAUSE` "Pause", `FAST_FORWARD` "Fast Forward (Toggle)", `MICROPHONE`
    "Toggle Microphone", `RESET` "Reset", `SWAP_SCREENS` "Swap Screens", `QUICK_SAVE` "Quick Save", `QUICK_LOAD`
    "Quick Load", `REWIND` "Rewind" (`domain/model/Input.kt:27-35`, code -1 = not a DS input).
  - `DEBUG`, `TOUCHSCREEN`, `TOGGLE_SOFT_INPUT` are in the enum but not configurable.
- **Default map** (`impl/input/DefaultControllerConfigurationFactory.kt:11-28`), positional on Android's keycodes:
  DS A ← `KEYCODE_BUTTON_B`, B ← `BUTTON_A`, X ← `BUTTON_Y`, Y ← `BUTTON_X`; d-pad ← `AXIS_HAT_X/Y` with the left stick
  `AXIS_X/Y` as the second bind; L/R ← `BUTTON_L1/R1`; Start, Select; **Pause ← `KEYCODE_BUTTON_MODE`**. The other 7
  actions and the lid are unbound.
- **No pad detection for binds:** a key event maps by keycode alone, from any device (`ControllerConfiguration.kt:48-56`,
  `ui/emulator/input/InputProcessor.kt:26-27`); an axis bind with no `deviceId` matches any device (`:56`); the mapping
  screen always records `deviceId` null (`ui/inputsetup/InputSetupViewModel.kt:38`, `:45`). Connected pads are tracked
  only to hide on-screen buttons (`ui/emulator/input/ConnectedControllerManager.kt:136`).
- **No hotkey modifier, no chords:** each keycode maps to one input; nothing checks two inputs together
  (`InputProcessor.kt:26-52`).
- **How a bind is encoded:** an Android keycode (`keyCode`) or an axis code plus direction, with an optional device id;
  up to two per input.

## F. Backup and restore

- **It exists in code and is hidden in this build.** `backup_settings` and `restore_settings`
  (`res/xml/pref_general.xml:46-56`) and the internal-layout pair (`res/xml/pref_system.xml:25-41`) are
  `app:isPreferenceVisible="@bool/settings_backup_restore_enabled"`, and that is `false`
  (`res/values/feature_switches.xml:3`). No flavor overrides it (the `gitHub` res set holds only `xml/`). The external-layout
  pair is `isPreferenceVisible="false"` outright (`res/xml/pref_system.xml:31-35`, `:43-47`). WatermelonDS hides it the same way
  (`wm:app/src/main/res/values/feature_switches.xml:3`).
- **How it would start:** only from those rows: a tap opens `ActivityResultContracts.OpenDocumentTree()` and the user
  picks a folder (`ui/settings/fragments/GeneralPreferencesFragment.kt:35-75`, `:87-94`). No grant is persisted for that
  folder. No exported component and no intent reaches it: `SettingsActivity` isn't exported (B), and the manifest has
  no receiver of melonDS's own (B). **So adb can't start it, and in `2.0.1` you can't either.**
- **What it would export, into the picked folder** (`impl/SettingsBackupManager.kt:43-94`):
  - `settings.json`: one flat JSON object of every entry in the default preferences file (`preferences.all`), booleans,
    numbers and strings as themselves, string sets as arrays (`:50-61`), **except** `ra_username`, `ra_token`,
    `sram_dir`, `rom_search_dirs`, `bios_dir`, `dsi_bios_dir` (`:26-33`). So the folder picks are not exported;
    `dsi_camera_static_image` (a file URI) is. `preferences-github` isn't read;
  - `controller_config.json`, `layouts.json`, `rom_data.json`, copied byte for byte from private `files/` when they
    exist (`:65-93`).
- **What restore would do** (`:96-172`): reads `settings.json` from the picked folder; for each key not excluded,
  `putBoolean` / `putInt` (or `putLong` for the 5 names in `LONG_PREF_KEYS`, `:34-40`) / `putLong` / `putFloat` (for a
  JSON double) / `putString` / `putStringSet` (for an array); a merge, not a replace (no `clear()`). Then overwrites the
  three JSON files in `files/`. Inferred: the controller binds take effect only after the process restarts, because
  they are read once (E); a restored `last_version` older than the app re-runs migrations on the next start
  (`Migrator.kt:20-30`).
- **What a file reap wrote would have to be:** a folder holding `settings.json` in that shape, with each value's JSON
  type matching the key's stored type (an int as a JSON integer; a list value as a JSON string, `"1"`), and optionally
  the three JSON files. It would still need the hidden row, a tap and a folder pick. **Not an app-import route for
  `2.0.1`** (open question 4).

## G. A deterministic, release-checked scanner

Named files (at `2.0.1`), what each is read for, and the tokens whose absence should be a scanner problem. Kotlin
paths are under `app/src/main/java/me/magnum/melonds/` unless they say otherwise.

| file | read for | tokens to require |
|---|---|---|
| `buildSrc/src/main/kotlin/AppConfig.kt` | `version`, target SDK | `const val versionName = "<v>"`; `const val compileSdkVersion = <n>`; `const val targetSdkVersion = compileSdkVersion` (or a number) |
| `app/build.gradle.kts` | `build` | in `defaultConfig`: `applicationId = "me.magnum.melonds"`, `targetSdk = AppConfig.targetSdkVersion`; `create("gitHub")` with `dimension = "version"`, `create("prod")` with `dimension = "build"` and no `applicationIdSuffix` |
| `.github/workflows/release.yaml` | which variant the release asset is | `assembleGitHubProdRelease`; `app-gitHub-prod-release.apk` |
| `app/src/main/res/xml/pref_*.xml`, `app/src/gitHub/res/xml/pref_*.xml` | every screen key: class, default, entries, title, dependency, visibility | every element with `android:key` must have a class in the known set (C, Types; 12 classes incl. plain `Preference`); an unknown class is a problem, as RetroArch's scanner does for an unparsed `SETTING_`; `gitHub` replaces a same-named `main` file |
| `app/src/main/res/values/arrays.xml`, `strings.xml`, `strings_theme.xml`, `values-v29/strings_theme.xml` | enum values, labels, titles | every `@array/…` and `@string/…` a screen names resolves |
| `app/src/main/res/values/feature_switches.xml` | hidden keys (`audio_latency`) and the backup rows | `<bool name="settings_backup_restore_enabled">`, `<bool name="settings_audio_latency_enabled">` |
| `ui/settings/preferences/StoragePickerPreference.kt`, `BiosDirectoryPickerPreference.kt`, `FirmwareColourPickerPreference.kt`, `FirmwareBirthdayPreference.kt`, `MacAddressPreference.kt`, `SoftwareInputBehaviourPreference.kt` | class → stored type | `persistStringSet(dirs)`; `persistInt(`; `persistString(`; `: ListPreference(` |
| `impl/SharedPreferencesSettingsRepository.kt` | code keys and defaults; saves and states logic; BIOS file names | every `preferences.get<T>("<key>", <default>)` and `put<T>("<key>"`; `preferences.getBoolean("use_rom_dir", true)`; `File(externalFilesDir, "saves")`; `File(context.getExternalFilesDir(null), "savestates")`; `CONTROLLER_CONFIG_FILE = "controller_config.json"`; `findFile("bios7.bin")`, `"bios9.bin"`, `"firmware.bin"`, `"nand.bin"`; `putString("theme", defaultTheme)` |
| `di/AppModule.kt` | the default file | `PreferenceManager.getDefaultSharedPreferences(context)` |
| `common/retroachievements/AndroidRAUserAuthStore.kt` | two secret keys | `USERNAME_KEY = "ra_username"`, `TOKEN_KEY = "ra_token"` |
| `impl/AndroidRetroAchievementsRepository.kt` | one code key | `RA_HASH_LIBRARY_LAST_UPDATED = "` |
| `migrations/Migrator.kt` (+ `Migration6to7.kt`, `Migration34to35.kt` if legacy keys are kept) | `last_version`; first-start writes | `putLong("last_version"`, `getLong("last_version", 6)` |
| `app/src/gitHubProd/java/me/magnum/melonds/di/GitHubProdModule.kt`, `…/github/repositories/GitHubProdUpdatesRepository.kt`, `app/src/gitHub/java/me/magnum/melonds/github/GitHubConstants.kt` | `preferences-github` and its keys | `getSharedPreferences("preferences-github"`; `KEY_SKIP_VERSION = "`, `KEY_LAST_UPDATE_CHECK = "`; `PREF_KEY_GITHUB_CHECK_FOR_UPDATES = "` |
| `ui/settings/fragments/SoftInputBehaviourPreferencesFragment.kt` | a second writer of `soft_input_behaviour` | `putString("soft_input_behaviour"` |
| `common/contracts/DirectoryPickerContract.kt`, `common/UriPermissionManager.kt`, `ui/settings/PreferenceFragmentHelper.kt`, `ui/romlist/RomListViewModel.kt` | `kept: grant` | `Intent.ACTION_OPEN_DOCUMENT_TREE`; `takePersistableUriPermission(`; `persistDirectoryPermissions(` in both callers |
| `impl/FileSystemConfigurationDirectoryVerifier.kt` | BIOS files and sizes (if G row 8 is taken) | the `ConsoleType.DS -> mapOf(` and `ConsoleType.DSi -> mapOf(` blocks; each `getBiosFileStatus(configurationDir, "<name>", <size>)` |
| `impl/emulator/SramProvider.kt`, `impl/FileSystemRomsRepository.kt` | saves beside the ROM; unscanned-ROM fallback | `replaceAfterLast('.', "sav"`; `getRomFromUri(uri, null)` |
| `domain/model/ControllerConfiguration.kt`, `domain/model/Input.kt`, `impl/dtos/input/InputConfigDto.kt`, `ui/inputsetup/ui/InputSetupScreen.kt` | the 21 bind keys and labels (if G row 3 is taken); `input` | `configurableInput = listOf(`; `@SerialName("inputMapper")`, `@SerialName("assignment")`, `@SerialName("altAssignment")`; `Input.<X> -> R.string.<y>` per input |
| `ui/emulator/input/InputProcessor.kt` | `autodetect: by_keycode`, no chords | `controllerConfiguration.keyToInput(keyEvent.keyCode)` |
| `impl/SettingsBackupManager.kt` (optional) | backup shape, should it ever be a route | `SETTINGS_FILE = "settings.json"`, `EXCLUDED_PREF_KEYS`, `LONG_PREF_KEYS` |

- **Release rule:** A (the pack's GitHub release; or a git-only highest `N.N.N` tag, open question 9).
- **`version`:** `AppConfig.versionName` (`2.0.1`), not the APK's `2.0.1 GH`.
- **What a reshaped source does:**
  - a new preference class on a screen, or a `get`/`put` whose key isn't a literal or a resolvable constant: a scanner
    problem, never a key gone (today 16 dynamic sites, all in `SettingsBackupManager.kt` and
    `PreferenceFragmentHelper.kt`; proposal: the scanner skips those two files' dynamic calls by name);
  - a key renamed: Gone + New;
  - the settings repository split or renamed (the `SharedPreferencesSettingsRepository.kt` tokens vanish): a problem;
  - the `gitHub` flavor gaining another screen file: read, since the scanner merges `gitHub` over `main`;
  - `feature_switches.xml` flipping `settings_backup_restore_enabled` to true: a Changed fact worth a look (the
    backup becomes a candidate route again);
  - the picker no longer persisting grants (`takePersistableUriPermission` gone): a problem (`kept: grant` would be
    false).
- **Test tree:** about 20 files (the table), each cut to a few lines.

### Shapes the schema lacks

Against reap:docs/topics/scanning.md (`format` 4) and `reap.appdata` (`FORMAT = 4`, reap:src/reap/appdata.py:25-41).
Rows 1–3 bear on recording the keys; 4–9 on places; 10 is small.

| # | what melonDS has | why `format` 4 can't say it | proposal |
|---|---|---|---|
| 1 | 5 keys stored as a SharedPreferences **string set** of one picker URI (`rom_search_dirs`, `sram_dir`, `bios_dir`, `dsi_bios_dir`; `dsi_camera_static_image` a file) | `TYPES` has no set; `picker_uri` is "a folder you pick" (scanning.md:69), not a set, and not a file | type them `picker_uri`, define it as "a folder or file you pick", and let the `preferences` encoder own the one-element `<set>`; or a type `string_set` |
| 2 | the `preferences` format stores typed elements: list values as `<string>` even when numeric, plus 3 `long` keys | `enum` with values `"1"`…`"8"` doesn't say string vs int; no `long` type | state that the `preferences` encoder writes `enum`/`string` as `<string>`, `int` as `<int>`; type the 3 longs `int` with the encoder owning `<long>`, or add `long` |
| 3 | the 21 binds live in a JSON **list of objects keyed by a member** (`inputMapper[*].input`) | key paths are nested names (scanning.md:56-57); a list element picked by a member value isn't a name | key `["inputMapper", "<INPUT>"]` meaning "the element whose `input` is `<INPUT>`", type `binding` (assignment + altAssignment, each a keycode or axis direction), the encoder owning the shape |
| 4 | saves go beside the ROM only for a ROM melonDS has scanned; a frontend launching an unscanned ROM saves to `Android/data/<pkg>/files/saves` (D) | `when` is `always`/`path_access`/`key`/`fallback`; none says "the game is in the app's ROM folder"; `fallback` means "a working device never gets there" (scanning.md:173), which is false here | an `at` alternative `when: rom_in_place` (naming the `roms` place) for `beside_rom`, then `{base: app_external, path: saves, when: always}` |
| 5 | `when: key` on keys reap can't read: saves (`use_rom_dir`), states' three alternatives (`save_state_location`) | `when: key` exists, but writing.md's "Where a place is now" has no rule for a condition in a private file | allow it, and define an unreadable condition as "can't tell": reap falls back to markers or an instruction |
| 6 | the saves picker only takes effect once a switch is off (`sram_dir` depends on `use_rom_dir` false) | a mover has no precondition; `moved_by` is "the first that works" | a mover field `needs` (a list of `{file, key, is}`), so the instruction says "turn off Save next to ROM file, then pick" |
| 7 | the BIOS folders matter only when `use_custom_bios` is on **or** the console is DSi (global or per ROM) | `if` conditions are ANDed; and the per-ROM console lives in `rom_data.json` | leave it to the mapping (a maintainer note), or an `in_use_if` with OR; not needed until BIOS placement |
| 8 | each BIOS folder must hold named files of given sizes (D, table) | nothing says what a `bios` place must hold; BIOS placement (reap:docs/spec.md:267-268) will need it | a `holds` field on a `bios` place: `[{name, sizes}]` |
| 9 | markers: `nand.bin` tells the DSi folder; the DS folder shares all its names with the DSi one; ROM and saves folders have no fixed file | `marker` is one file name | a marker with a size (`bios7.bin` 16 KiB), or `marker` plus `not_marker`; for roms/saves, no marker, so reap can't tell those grants apart and falls back to an instruction |
| 10 | per-game config inside one shared file (`rom_data.json`: each ROM's console, mic, layout, GBA slot) | `scope: game` assumes a file per game (scanning.md:190-209) | none needed: private, and no reap setting reaches it; leave it out |

- Not a gap: the private file's name holds the package (`<package>_preferences.xml`). A `{package}` placeholder would
  be needed only if one scan covered two packages, which A rules out.
- Not a gap: hotkeys without a modifier (`input.modifier: null`), and `kept: grant` for every picker (the grant is the
  readable copy of the pick).

**Expressible as it stands** (proposal, for the design view):

```json
{
  "format": 4,
  "app": "melonds",
  "build": {"package": "me.magnum.melonds", "flavor": "gitHubProd", "target_sdk": 36},
  "source": {"repository": "https://github.com/rafaelvcaetano/melonDS-android.git", "release": "2.0.1", "commit": "5ec3648d68382dea9c17d6fbf02544e5c2c0afed"},
  "version": "2.0.1",
  "places": {
    "bios_ds": {"kind": "folder", "purpose": "bios", "at": [{"base": "none", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}]},
    "bios_dsi": {"kind": "folder", "purpose": "bios", "at": [{"base": "none", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}], "marker": "nand.bin"},
    "me.magnum.melonds_preferences.xml": {"kind": "file", "format": "preferences", "keys_from": "own", "at": [{"base": "private", "path": "shared_prefs/me.magnum.melonds_preferences.xml", "when": "always"}], "moved_by": []},
    "preferences-github.xml": {"kind": "file", "format": "preferences", "keys_from": "own", "at": [{"base": "private", "path": "shared_prefs/preferences-github.xml", "when": "always"}], "moved_by": []},
    "roms": {"kind": "folder", "purpose": "roms", "at": [{"base": "none", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}]},
    "saves": {"kind": "folder", "purpose": "saves", "at": [{"base": "beside_rom", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}]},
    "states": {"kind": "folder", "purpose": "states", "at": [{"base": "saves", "when": "always"}], "moved_by": [{"by": "preference", "name": "save_state_location"}]}
  },
  "input": {"autodetect": "by_keycode", "modifier": null},
  "systems": null,
  "keys": [
    {"file": "me.magnum.melonds_preferences.xml", "key": ["ra_token"], "type": "string", "secret": true},
    {"file": "me.magnum.melonds_preferences.xml", "key": ["use_rom_dir"], "type": "bool", "default": "true", "label": "Save next to ROM file"},
    {"file": "me.magnum.melonds_preferences.xml", "key": ["video_renderer"], "type": "enum", "default": "software", "values": [{"value": "software", "label": "Software"}, {"value": "opengl", "label": "OpenGL"}], "label": "Renderer"}
  ]
}
```

- Lossy as written: `saves` omits the unscanned-ROM fallback and the `use_rom_dir` precondition (rows 4–6); `states`
  omits `rom_dir`/`internal_dir` (row 5); `bios_ds` has no marker (row 9); the 5 string-set keys need row 1, the 3
  longs row 2, and `controller_config.json` and its 21 keys row 3 before they can be stored.
- Keys: the 61 (58 + 3), or 60 if the legacy `input_show_soft` is left out (open question 7); +21 binds with row 3.
- `input`: `by_keycode`, because a standard pad works through the default keycode map with no binds (E). The default
  map is positional (DS A on `BUTTON_B`), which matters for reap's binds on models whose keycodes follow the printed
  letter (reap:docs/topics/writing.md:237-239).

## H. The earlier project's file (`earlier: discovered/apps/melonds.json`)

Read only through `earlier_shape.py`, `earlier_section.py`, `earlier_diff.py`.

- **Top level:** `answers` (11), `enums` (16), `files` (empty list), `format` (2), `identity`, `kind` (`app`),
  `no_config_file`, `settings` (52), `shared_access` (3 packages), `source`, `surface` (`melonds`).
- **`source`:** `repo` `rafaelvcaetano/melonDS-android`, `ref` `2.0.1`, `commit` `5ec3648d…`, `scanned` 2026-09-25,
  `searched` the 9 files the task file lists.
- **`settings`:** a dict of 52 by bare key name. Fields: `at` (52), `from` (52, always `source`), `type` (45),
  `default` (43), `domain` (16). None has a `file`. Types: 22 string, 17 bool, 6 int, 7 none.

**Against the source at `2.0.1`** (same commit, so no release change):
- **52 vs 61:** all 52 are in mine. Mine adds 8 names (9 entries, `github_check_for_updates` being in both files):
  `ra_username`, `ra_token`, `ra_hash_library_last_updated`, `last_version`, `input_show_soft`,
  `github_check_for_updates`, `github_updates_last_check`, `github_updates_skip_version`. Why: the earlier `searched`
  list has no `AndroidRAUserAuthStore.kt`, `AndroidRetroAchievementsRepository.kt`, migrations, or anything under
  `app/src/gitHub*`.
- **Types (7 differ, all earlier untyped):** the 5 string sets, `firmware_settings_colour` (int), `internal_mac_address`
  (string). Every typed earlier key agrees with mine.
- **Defaults:** equal wherever the earlier file has one (43 = the 43 XML defaults; `rom_sorting_mode` differs only in
  quoting). It has none for `firmware_settings_colour` (code 0) and `rom_search_dirs` (code empty set). It records
  `theme` `light` and `enable_jit` `true`, the XML values; it doesn't note that `theme` becomes `system` on first start
  on SDK ≥ 29, or that `enable_jit`'s code default depends on the CPU (C).
- **`enums`:** the same 16 lists with the same values as mine; each maps value → itself, so no labels.
- **`at`:** for screen keys, the line of `android:key` (same as mine); for code keys, the read site.
- **`answers` (11), each checked:**
  - `bios (app)`: keys `bios_dir`/`dsi_bios_dir`, "directory pickers" at `pref_custom_firmware.xml:29-39`: **agrees**
    (D). It has no required files.
  - `data_root`: root `app_external`, "saves land in saves/ when the ROM's folder is unknown and savestates in
    savestates/": **agrees on the two fallbacks** (`SharedPreferencesSettingsRepository.kt:389-390`, `:412`); melonDS
    has no data root (D).
  - `game binds`: "pref_input.xml:18-47 … no binds": **refuted.** Binds live in `files/controller_config.json`, set in
    the Key mapping screen (E).
  - `hotkeys`: "no hotkeys": **refuted.** 8 frontend actions are bindable (E). reap:docs/topics/writing.md:225-227
    lists melonDS among apps with no hotkey keys, from this answer.
  - `graphics_backend` (`video_renderer` opengl/software), `resolution` (`video_internal_resolution`, base 256×192, up
    to 8), `show_fps` (`fps_counter_position`): **agree.**
  - `integer_scale`, `vsync`: "no key": **agree** (grep `vsync` in settings: 0; frame pacing only,
    `ui/emulator/render/ChoreographerVSyncFrameRenderer.kt`).
  - `roms (app)`: `rom_search_dirs`, "a multi-directory picker": **half right**: declared multi, one folder in effect (C).
  - `saves`: `sram_dir`, `use_rom_dir` default true: **agrees**; it misses the unscanned-ROM fallback (D).
- **`shared_access`:** for `me.magnum.melonds` and `.nightly`: build `gitHubProd`/`gitHubNightly`, permissions `{}`,
  target 36, `tree_picker` true: **agree** (B). For `me.magnum.melondualds` it cites a `WatermelonDS/` tree under its own
  test fixtures (`build.gradle.kts:80-111`, a `release/AndroidManifest.xml`), target 36: target agrees
  (`wm:buildSrc/src/main/kotlin/AppConfig.kt:2-3`); it is that separate repository's build, not a flavor of this one (A).
- **`no_config_file`:** `AppModule.kt:39-40` `<package>_preferences.xml`, root `app_private`: **agrees**, but misses
  `preferences-github.xml` and the private JSON config (`controller_config.json` and others, C).
- **`identity`:** `coexist: true` (distinct packages: agrees); packages and products from pack `v7.16.1`: melonds
  (default), melonds.nightly, melondualds. The note "SharedPreferences; use the in-app settings backup/restore":
  **refuted for `2.0.1`**: hidden (F).

## I. Open questions for the user

1. **Which package, flavor and app key one scanner covers:** `me.magnum.melonds`, flavor `gitHubProd`, app key
   `melonds`. WatermelonDS is a separate repository with its own versions and ~71 more keys (script, approximate: it
   uses preference classes the melonDS script doesn't know), so it needs its own scanner, or none. Recommendation:
   melonDS only; leave `watermelonds` out of this plan, and ask separately whether the Thor still needs WatermelonDS
   now that melonDS `2.0.0` supports dual screens (A; reap:docs/topics/devices.md:122, check 8).
2. **A pick kept in a private key and the grant table:** `kept: key` claims a key reap can read (scanning.md:179-181),
   which these aren't; `kept: private` throws away the readable grant. Recommendation: `kept: grant`, and list the
   private keys in `keys` as usual.
3. **What `data` means for an app with no data folder:** Recommendation: no `data` place; melonDS takes no
   `data_folder` (scanning.md:211-214 needs a `data` place); private files are file places with `base: private`.
4. **The backup file as a `file` place, and the app-import route:** the backup is hidden in `2.0.1`, has no adb
   trigger, and is picked per use (F). Recommendation: not a place; no app-import route for melonDS now; private
   settings go by hand. Correct reap:docs/topics/scanning.md:438 ("in-app settings backup and restore, a candidate").
5. **String sets and longs (G 1–2):** Recommendation: `picker_uri` widened to "a folder or file you pick" for the 5
   sets; `int` for the 3 longs, with the `preferences` encoder owning `<set>`/`<long>`. reap never writes this file, so
   no encoder is built now.
6. **Binds (G 3):** store `controller_config.json` and its 21 `binding` keys now (needs the keyed-list rule), or leave
   the file out until a route exists? Recommendation: leave it out of `format` 5 unless the design view wants hotkeys
   listed; record `input: {autodetect: by_keycode, modifier: null}` either way, and correct writing.md:225-227
   (melonDS has 8 bindable actions, no modifier).
7. **Which keys to store:** the 61; or drop `input_show_soft` (migration-only, removed on every first start) and keep
   the dead `github_check_for_updates` pair as the source has them? Recommendation: drop `input_show_soft`, keep the
   rest (60).
8. **Secrets:** `ra_token` and `ra_username` secret by name; `firmware_settings_nickname` too? Recommendation: yes to
   all three, as PPSSPP's `NickName` (reap:src/reap/data/apps/ppsspp.scan.json:619).
9. **Release rule:** the pack's GitHub release (an API call through reap's resolver), or git-only highest
   `(\d+)\.(\d+)\.(\d+)` tag (reap-scan's way, scanning.md:477-478)? Both give `2.0.1` today; the tag rule counts
   `1.0.0` (no release) and skips any future `beta-` release. Recommendation: git-only highest `N.N.N`, as RetroArch
   and PPSSPP do; a release the rule skips shows up as an installed version name that doesn't start with the
   reviewed one, which reap already notes (writing.md:290-292).
10. **Defaults set on first start:** store the XML `light` for `theme` and `true` for `enable_jit`, or leave them out?
    Recommendation: store the declared XML defaults (scanning.md:73, "where the source gives one"); the effective
    `system` theme is a mapping note.
11. **Saves and states (G 4–6):** take the schema rows now (`format` 5: `when: rom_in_place`, unreadable-condition
    rule, mover `needs`), or store the lossy shape in G and let the mapping explain? Recommendation: take rows 4 and 6
    (they change what `plan` tells the user about where saves are); row 5's rule falls out of them.
12. **BIOS facts (G 7–9):** record `holds` and size-aware markers now, or when BIOS placement is specified?
    Recommendation: later; now only `bios_dsi`'s `nand.bin` marker.
13. **The pack's single file (A):** reap's `dual-screen` variant breaks on `latest` from `v8.0.0`. Outside melonDS's
    scanner, but it decides whether `watermelonds` stays in reap's catalog and the Thor profile. Recommendation: raise it
    with the user before the melonDS plan is accepted.

## Progress

- 2026-10-15 19:19 CDT: read the brief, the PPSSPP report, spec (feature 13, Terms), scanning.md, writing.md, pack.md,
  the PPSSPP and ES-DE stored scans.
- 2026-10-15 19:20 CDT: pack `v8.0.1` (and `v7.19.0` both variants) fetched; the melon entries decoded by script; the
  pack now ships one file. Releases resolved by script: melonDS `2.0.1`, WatermelonDS `0.8.0.rc2`.
- 2026-10-15 19:21 CDT: cloned melonDS-android shallow at `2.0.1` (`5ec3648d`); earlier project's file summarised by
  script.
- ~2026-10-15 19:40 CDT: read the build, manifests, preference screens, settings repository, backup manager, pickers,
  saves/states/BIOS code, input model; native library fetched at `654270e` for firmware paths. Key table by
  `melonds_keys.py`: 61 keys.
- 2026-10-15 19:51 CDT: both APKs downloaded; manifests read through `reap.apk.axml`. WatermelonDS cloned shallow at
  `0.8.0.rc2`; key sets compared by script.
- ~2026-10-15 19:58 CDT: earlier file diffed by script; tags counted; input labels by script.
- 2026-10-15 20:06 CDT: report written, then read end to end against the clone and script outputs; eight citations
  and two counts corrected (bool screen keys 18, keys with no default).

## Open / blocked

- The thirteen questions above, for the user. Nothing blocked on source: every fact here was readable at the tag.
- Not checked on a device: what `dumpsys activity permissions` shows for melonDS's grants; the first-start writes (C)
  as they land in the prefs file; that `adb backup` carries no data for melonDS.
- Not checked in the APK: `settings_backup_restore_enabled` in `resources.arsc` (source says `false`; the APK was built
  from this tag by the release workflow).
- WatermelonDS's key count (132 total, 71 beyond melonDS's) is approximate: `melonds_keys.py` reports unknown
  preference classes and 34 unresolved call sites on that tree.
