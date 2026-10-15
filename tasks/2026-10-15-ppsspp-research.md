# PPSSPP source research, for the scanner plan

## Status: Done
Started: 2026-10-15 09:31 CDT · Updated: 2026-10-15 10:14 CDT
Source read once at the tag the pack's download page offers; facts below are for the design view and the PPSSPP scanner plan.

- **Repository:** `https://github.com/hrydgard/ppsspp.git`
- **Tag:** `v1.20.4` (annotated, tag object `3a31057b7e44270b4d5cef8c31b6559d51802a3b`, tagged 2026-05-16)
- **Commit:** `fa50bb1976065c4f8b1b47af227d367fe9771555` ("v1.20.4", 2026-05-16 14:31:51 +0200). The same commit the earlier
  project scanned, so nothing changed between its scan and this one; every difference below is method.
- **Cloned:** 2026-10-15 09:50 CDT, `--depth 1`, no submodules, nothing built or run.
- **APK checked:** the official `https://www.ppsspp.org/files/1_20_4/ppsspp.apk` (45,448,397 bytes), downloaded to the
  scratch area; its binary manifest was read with reap's own `reap.apk.axml` (no PPSSPP code run).

Paths without a prefix are PPSSPP's, at `v1.20.4`. `reap:` is this repository. `earlier:` is `retro-emulation-scripts`.
"Inferred" marks a conclusion the source doesn't state.

## Goal

Read PPSSPP's source once, at the release reap's pack resolves, into a factual report that the design view and then
the implementation plan for PPSSPP's scanner are built from. No scanner is written here.

## Decisions

- **Which tag:** the one the pack's PPSSPP entry resolves to, not the highest tag by assumption. The pack (v7.19.0,
  `RJNY/Obtainium-Emulation-Pack`, fetched 2026-10-15) and the live download page were read (A).
- **What was read, in full or in the named ranges:** `Core/Config.cpp` (all 2124 lines), `Core/Config.h`,
  `Core/ConfigSettings.h`/`.cpp`, `Core/ConfigValues.h`, `Common/Data/Format/IniFile.h`/`.cpp` (Set/Get/Load/Save),
  `Common/Data/Text/Parsers.*` (TryParse), `Core/KeyMap.cpp` (names, load/save, defaults), `Core/KeyMapDefaults.cpp`
  (Android maps), `Common/Input/InputState.*`, `Core/ControlMapper.cpp` (combos), `Core/Util/PathUtil.cpp`,
  `Core/Util/MemStick.cpp`, `UI/MemStickScreen.cpp`, `UI/NativeApp.cpp` (NativeInit, shutdown, secrets),
  `android/jni/app-android.cpp` (system properties, init), `android/src/org/ppsspp/ppsspp/PpssppActivity.java`,
  `DocumentResultProxyActivity.java`, `InputDeviceState.java`, `ContentUri.java` (legacy check),
  `android/build.gradle.kts`, `android/AndroidManifest.xml`, `CMakeLists.txt` (Android macros),
  `Common/Log/LogManager.cpp`, `Core/Util/RecentFiles.cpp`; targeted greps elsewhere (cited where used).
- **Counting by script, not by eye:** `scratchpad/scripts/ppsspp_keys.py`, run with `python3 -I` against the clone,
  parses every `ConfigSetting(` line in the 16 tables, evaluates the `#if`s an Android arm64 build of the `normal`
  flavor takes, and maps each table to its sections through `g_sectionMeta`. It found no unparsed line. Counts below
  are its output.
- **The earlier project's file** was read only through `scratchpad/scripts/earlier_*.py` (counts, field names, one
  example per shape, set differences). Nothing from it is copied into reap.
- **No label of mine is a fact.** Where I propose a stored-scan shape (G) it says "proposal".

## A. Release rule and version

- **Where the APK comes from** (pack v7.19.0, entry `org.ppsspp.ppsspp`, both variants identical):
  `overrideSource: HTML`, `url: https://www.ppsspp.org/download/`, no intermediate links,
  `customLinkFilterRegex: \/[0-9]+(?:_[0-9]+){1,2}\/ppsspp\.apk$`, default sort, last link wins
  (reap:docs/topics/pack.md, "HTML").
- **What the page offers (2026-10-15):** 89 distinct links match the filter (90 with `1_20_4` listed twice), `0_1` …
  `1_20_4`; sorted with Obtainium's digit-aware compare, the last is `https://www.ppsspp.org/files/1_20_4/ppsspp.apk`.
  The filter excludes `ppsspp_vr.apk` and four-part versions such as `0_9_9_1`.
- **Page version → tag:** `X_Y[_Z]` → `vX.Y[.Z]`. `1_20_4` → **`v1.20.4`**. The pack's `versionExtractionRegEx` and
  `matchGroupToUse: $1$3.$2$4$6$5` build `1.20.4` from the same URL (display only, per pack.md).
- **Tags (`git ls-remote --tags`, 2026-10-15):** 131 distinct tags; 100 annotated (each has a `^{}` peeled entry), 31
  lightweight.
  - 96 fit `v(\d+)\.(\d+)(?:\.(\d+))?`: 69 three-part (`v1.20.4`) and 27 two-part (`v1.20`, `v1.19`, `v1.18` …). The page
    names two-part releases two-part too (`1_19/ppsspp.apk`, `1_18`, `1_17`); it has no `1_20` link although tag
    `v1.20` exists.
  - The other 35: four-part (`v0.9.7.1`, `v0.9.7.2`, `v0.9.9.1`, `v1.7.3.1`), suffixed (`v1.12.3+`, `v1.13.1b`), and 29
    `git describe` shapes (`v1.5.4-1041-ga16a7f0` …). All 31 lightweight tags are among these 35.
  - Highest fitting tag, with a missing third number read as 0: `v1.20.4` (`fa50bb1`). Today the highest tag and the
    page agree.
- **A release rule from `git ls-remote --tags` alone (proposal):** highest `v(\d+)\.(\d+)(?:\.(\d+))?`, missing part = 0,
  peeled commit. Two consequences:
  - reap's `highest_tag` does `int(group)` for every group (reap:src/reap/scan/release.py:24-25); an optional third
    group is `None` there, so the helper needs a small change, or the pattern must stay three-part, which would skip a
    future two-part release such as `v1.21` while the page offers `1_21`.
  - "Highest tag" and "the version the page offers" can differ for the hours between a tag and the site update. Only
    reading the page would close that; see open question 6.
- **Version string in source:** none.
  - The native version is `PPSSPP_GIT_VERSION`, generated at build time from `git describe --always`
    (`git-version.cmake:7-10`, `:36-39`); it is not in the tree.
  - The Android `versionName` is the tag itself when the commit is the tag: `gitTag` = `git describe --tags --match v*
    --abbrev=0` (`android/build.gradle.kts:27-28`), and `versionName = gitTag` when `commitsSinceTag == 0` (`:49`,
    `:126`). So it keeps the `v`.
  - `versionCode = major*100_000_000 + minor*1_000_000 + patch*10_000 + commitsSinceTag` (`:58-62`, `:127`), so for a
    tag it is computable from the tag: `v1.20.4` → 120040000.
  - Both can be overridden by Gradle properties `ANDROID_VERSION_CODE`/`ANDROID_VERSION_NAME` (`:136-139`).
  - Docs only: `README.md:30` "What's new in 1.20.4".
- **The official APK confirms it:** package `org.ppsspp.ppsspp`, versionCode `120040000`, versionName **`v1.20.4`**,
  minSdk 21, targetSdk 36, ABIs `arm64-v8a`, `armeabi-v7a`, `x86_64` (the `normal` flavor's set, B).
- **Consequence for reap (inferred):** the stored scan's `version` and the mapping's `reviewed.version` must be
  `v1.20.4`, not `1.20.4`, or reap's "installed version name starts with the reviewed version" check
  (reap:docs/topics/writing.md, "When the app is newer than its mapping") fails on every run.

## B. The Android build

- **One Gradle module,** `android/build.gradle.kts`; namespace `org.ppsspp.ppsspp` (`:91`); `compileSdk = 36` (`:109`).
- **defaultConfig** (`:121-140`): `applicationId = "org.ppsspp.ppsspp"` (`:122`), `minSdk = 21` (`:134`),
  **`targetSdk = 36`** (`:135`).
- **Flavors** (dimension `variant`, `:192-275`); variants enabled at `:281-292`:

  | flavor | applicationId | targetSdk | native flags | ABIs |
  |---|---|---|---|---|
  | `normal` | `org.ppsspp.ppsspp` (`:194`) | 36 (default) | — | armeabi-v7a, arm64-v8a, x86_64 (`:209`) |
  | `gold` | `org.ppsspp.ppssppgold` (`:214`) | 36 (default) | `-DGOLD=TRUE` (`:224`) | same (`:229`) |
  | `legacy` | `org.ppsspp.ppsspplegacy` (`:234`) | **29** (`:236`, "to avoid scoped storage") | `-DANDROID_LEGACY=TRUE` (`:245`) | armeabi-v7a, arm64-v8a (`:250`) |
  | `vr` | `org.ppsspp.ppssppvr` (`:255`) | **29** (`:257`) | `-DOPENXR=TRUE`, `-DANDROID_LEGACY=TRUE` (`:266-267`) | arm64-v8a (`:272`) |

  - The catalog's `pack_id` `org.ppsspp.ppsspp` is the **`normal`** flavor. The website APK is that flavor (A).
  - `gold`'s flag reaches the Android C++ only as `SYSPROP_APP_GOLD` (`android/jni/app-android.cpp:492-497`; the
    design note is `Common/System/System.h:197`), plus its own icons (`build.gradle.kts:181-183`); the config code has no `GOLD` branch,
    so it reads and writes the same files. `vr` uses `ppssppvr.ini`/`controlsvr.ini` (`Core/Config.cpp:1245`, `:1249`;
    `IsVREnabled()` is `#ifdef OPENXR`, `Common/VR/PPSSPPVR.cpp:129-137`).
- **Manifest** (`android/AndroidManifest.xml`, shared by all but `vr`):
  - `WRITE_EXTERNAL_STORAGE`, `READ_EXTERNAL_STORAGE` with no `maxSdkVersion` (`:24-25`; the comment at `:21-22` says
    why).
  - `android:requestLegacyExternalStorage="true"` (`:50`) and `android:preserveLegacyExternalStorage="true"` (`:51`).
  - **No `MANAGE_EXTERNAL_STORAGE`** in either manifest, and no all-files request in `android/src` (grep: 0).
  - `android:allowBackup="true"` (`:44`); `<profileable android:shell="true">` (`:119`); not debuggable (release build).
  - One launcher activity `.PpssppActivity` (`:53-101`), with VIEW intent filters for `file` and `content` URIs of
    ISO/CSO/CHD/ELF/PBP (`:66-100`).
- **Consequence for `build`:** `{"package": "org.ppsspp.ppsspp", "flavor": "normal", "target_sdk": 36}`, read from the
  `create("normal")` block's `applicationId` and `defaultConfig`'s `targetSdk` (the flavor doesn't override it).
- **Storage access in practice (B → D):** with target 36, `requestLegacyExternalStorage` is honoured only on SDK 29
  (Android's rule, not PPSSPP's source); PPSSPP itself treats SDK ≥ 30 as scoped unless Android reports the install kept legacy storage
  (`app-android.cpp:505-523`, `ContentUri.java:426-434`). The legacy and vr flavors target 29.

## C. Keys and defaults

### Where, and the forms
- **Tables:** 16 `static const ConfigSetting <name>[] = {…};` arrays in `Core/Config.cpp` (`generalSettings` `:230-364`
  … `vrSettings` `:1141-1159`). Each entry is one line, `ConfigSetting("Key", SETTING(block, member), default,
  CfgFlag::…),` with `#define SETTING(a, x) &a, &a.x` (`:226`) and `SETTING_IDX` (`:227`).
- **Sections:** `g_sectionMeta[]` (`:1162-1182`) maps each table to a section, some tables to two:
  - `displayLayoutSettings` → `DisplayLayout.Landscape` (fallback read from `[Graphics]`) and `DisplayLayout.Portrait`
    (`:1176-1177`);
  - `touchControlSettings` → `TouchControls.Landscape` (fallback `[Control]`) and `TouchControls.Portrait`
    (`:1178-1179`);
  - `gestureControlSettings` → `GestureControls.Left` and `.Right`, both falling back to `[General]` (`:1180-1181`).
  - The fallback section is read only when the new section is absent (`:1287-1293`).
- **Types come from the member's C++ type**, through the constructor overloads (`Core/ConfigSettings.h:73-189`):
  `bool`, `int`, `uint32_t`, `uint64_t`, `float`, `std::string`, `std::vector<std::string>`, `Path`, and two structs:
  - `ConfigTouchPos` (`Core/ConfigValues.h:61-67`): **one setting, four keys** (X, Y, Scale, Show), e.g.
    `ConfigSetting("DPadX", "DPadY", "DPadScale", "ShowTouchDpad", …)` (`Config.cpp:948`); `ActionButtonCenter` has no
    Show key (`nullptr`, `:947`).
  - `ConfigCustomButton` (`ConfigValues.h:69-75`): **one setting, five keys** (`Custom0Mapping`, `…Image`, `…Shape`,
    `…Toggle`, `…Repeat`, `:976-995`).
  - The `b`/`i` prefix is not the type: `int bHighQualityDepth` (`Core/Config.h:332`), default `true` → int 1
    (`Config.cpp:730`).
- **Flags** (`ConfigSettings.h:12-17`): `DEFAULT=0`, `DONT_SAVE=1`, `PER_GAME=2`, `REPORT=4`. `REPORT` only sends
  values in bug reports (`ConfigSettings.cpp:397-420`).
- **Other keys in `ppsspp.ini`, outside the tables** (read/written in `Config::Load`/`Save`):
  - `[Log]`: `<NAME>Enabled` (bool, default true) and `<NAME>Level` (int, default 2 = `ERROR_LEVEL`) for 41 log types
    (`Common/Log/LogManager.cpp:72-114`, `:214-231`; `Common/Log.h:26`). 82 keys, fixed names. Section name is `Log`
    in release builds, `LogDebug` under `_DEBUG` (`Config.cpp:69-73`).
  - `[Recent]`: `MaxRecent` (int, default 60, `Config.cpp:1347-1354`, `:1489`) and `FileName0` … `FileName<MaxRecent-1>`
    (`Core/Util/RecentFiles.cpp:87-125`).
  - `[PinnedPaths]`: `Path0` … `Path<n-1>`, n = number pinned, no count key (`Config.cpp:1373-1381`, `:1492-1498`).
  - `[PostShaderList]`: `PostShader1` … (`:1508-1514`). `[PostShaderSetting]`: floats named per shader, e.g.
    `ColorCorrectionSettingCurrentValue1` (`:1386-1399`, `:1389`, `:1503-1507`). `[HostAliases]`: host → alias (`:1401-1403`, `:1518-1522`). `[PlayTime]`:
    `<game id> = <seconds>,<unix time>` (`:2053-2073`).
  - Save deletes `[Control] DPadRadius` (`:1524-1525`).

### Counts (case set: every `ConfigSetting(` line in the 16 tables, expanded to keys and sections)

| set | lines | keys |
|---|---|---|
| all platforms (every `#if` branch) | 426 | 748 |
| **Android, `normal` flavor, arm64** (`ANDROID`, `MOBILE_DEVICE`, `ARM64`; not `OPENXR`, `GOLD`, `ANDROID_LEGACY`) | **409** | **731** |
| Android on armeabi-v7a or x86_64 (no `CustomDriver`) | 408 | 730 |

Android arm64, `ppsspp.ini`, by section and type (script output):

| section | total | bool | int | float | string | path | string list | uint32 (hex) | uint64 (hex) | per-game | never saved |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `General` | 92 | 50 | 26 | 7 | 8 | 1 |  |  |  | 31 | 6 |
| `Achievements` | 19 | 8 | 6 |  | 5 |  |  |  |  | 10 | 1 |
| `CPU` | 9 | 5 | 3 |  |  |  |  | 1 |  | 7 |  |
| `DisplayLayout.Landscape` | 15 | 6 | 5 | 4 |  |  |  |  |  | 15 |  |
| `DisplayLayout.Portrait` | 15 | 6 | 5 | 4 |  |  |  |  |  | 15 |  |
| `GestureControls.Left` | 10 | 2 | 5 | 3 |  |  |  |  |  | 10 |  |
| `GestureControls.Right` | 10 | 2 | 5 | 3 |  |  |  |  |  | 10 |  |
| `Graphics` | 61 | 33 | 22 |  | 6 |  |  |  |  | 43 | 3 |
| `Sound` | 19 | 7 | 11 |  | 1 |  |  |  |  | 8 | 3 |
| `TouchControls.Landscape` | 128 | 34 |  | 94 |  |  |  |  |  | 128 |  |
| `TouchControls.Portrait` | 128 | 34 |  | 94 |  |  |  |  |  | 128 |  |
| `Control` | 138 | 57 | 49 | 12 |  |  |  |  | 20 | 131 |  |
| `Network` | 28 | 12 | 5 |  | 9 |  | 2 |  |  | 23 | 2 |
| `SystemParam` | 16 | 4 | 10 |  | 2 |  |  |  |  | 15 |  |
| `Debugger` | 21 | 5 | 12 |  | 1 |  |  | 3 |  | 0 |  |
| `JIT` | 1 | 1 |  |  |  |  |  |  |  | 0 | 1 |
| `Upgrade` | 3 |  |  |  | 3 |  |  |  |  | 0 |  |
| `Theme` | 1 |  |  |  | 1 |  |  |  |  | 0 |  |
| `VR` | 17 | 9 |  | 8 |  |  |  |  |  | 14 |  |
| **total** | **731** | 275 | 164 | 229 | 36 | 1 | 2 | 4 | 20 | 588 | 16 |

Plus, outside the tables: `[Log]` 82 fixed keys; `[Recent]` 1 key + a numbered list; `[PinnedPaths]`,
`[PostShaderList]` numbered lists; `[PostShaderSetting]`, `[HostAliases]`, `[PlayTime]` free-keyed. `controls.ini`:
68 keys on Android (below). No two keys collide case-insensitively within a section (script check).

### Platform `#if`s in the tables
- **Macros named** (the whole set; a scanner can refuse any other): `PPSSPP_PLATFORM(ANDROID|IOS|WINDOWS|SWITCH)`,
  `PPSSPP_ARCH(ARM64)`, `defined(MOBILE_DEVICE|USING_WIN_UI|USING_QT_UI|SDL|_WIN32)`. Android defines `MOBILE_DEVICE`
  (`CMakeLists.txt:269-271`, `:372-373`); `GOLD`, `OPENXR`, `ANDROID_LEGACY` come from the flavor (`:134-141`,
  `:360-361`).
- **Android-only or Android-included (3 keys):** `General.ScreenRotation` (`ANDROID || IOS`, `Config.cpp:311-313`),
  `Graphics.CustomDriver` (`ANDROID && ARM64`, `:706-708`), `SystemParam.BypassOSKWithKeyboard`
  (`WIN_UI || QT || ANDROID || SWITCH`, `:1095-1097`).
- **Compiled out on Android (17 keys):** `TopMost` (`:325-327`); `PauseOnLostFocus` (`:329-331`); `WindowX`,
  `WindowY`, `WindowWidth`, `WindowHeight`, `WindowSizeState`, `ShrinkIfWindowSmall` (`!MOBILE_DEVICE`, `:333-340`);
  `D3D11Device` (`_WIN32`, `:711-713`); `RestartRequired` (`:738-740`); `FullScreen`, `FullScreenMulti`
  (`!MOBILE_DEVICE`, `:749-752`); `AppSwitchMode` (`IOS`, `:754-756`); `IgnoreWindowsKey` (`:969-971`);
  `AllowHIDInput`, `AllowXInput`, `AllowDInput` (`WINDOWS`, `:1042-1046`).
- **Commented out (not keys):** `SettingsCurrentTab`, `DeveloperSettingsCurrentTab` (`:322-323`), `KeyMapping`
  (`:975`).

### Never saved, and saved only in some modes
- **`DONT_SAVE`: 16 keys on Android.** `WriteToIniSection` returns before writing (`ConfigSettings.cpp:179-181`), but
  they are still read (`ReadFromIniSection` has no such check). They are `General.ShowImDebugger`, `DisableHTTPS`,
  `DebugOverlay`, `PauseExitsEmulator`, `PauseMenuExitsEmulator`, `FullscreenOnDoubleclick` (`:239`, `:246`, `:255`,
  `:343-344`, `:348`); `Achievements.AchievementsToken` (`:383`); `Graphics.VendorBugChecksEnabled`, `VertexDecJit`,
  `GfxDebugOutput` (`:717`, `:747`, `:783`); `Sound.GlobalVolume`, `ReverbVolume`, `AchievementSoundVolume` (legacy
  volumes, also `PER_GAME`, "In 1.21 or so, let's get rid of these", `:836-841`); `Network.AllowSavestateWhileConnected`,
  `DontDownloadInfraJson` (`:1065`, `:1067`); `JIT.DiscardRegsOnJRRA` (`:1128`).
- **Unlike ES-DE, a never-saved key written into the file stays there.** `Config::Save` first loads the existing file
  (`Config.cpp:1462-1463`) and only `Set`s the keys it saves; `IniFile` keeps every other line, comments and unknown
  keys included (`IniFile.cpp:251-259`, `:518-542`). So a value reap writes to a `DONT_SAVE` key lasts; what's lost is
  only an in-app change to it. Same for any foreign key.
- **Per-game mode:** while a game config is active, the main file skips every `PER_GAME` key (`Config.cpp:1475-1478`),
  and the game file gets only `PER_GAME` keys (`:1856`). 588 keys are `PER_GAME` on Android; 585 of them are written
  (the three legacy volumes are also `DONT_SAVE`).
- **Runtime don't-save list** (`DoNotSaveSetting`, `Config.h:751-753`): used only for `FullScreen` (desktop args) and a
  `_DEBUG` language hack (`UI/NativeApp.cpp:579`, `:586`, `:1326`). None on an Android release.
- **When the files are written:** on `NativeShutdown` (`UI/NativeApp.cpp:1493`) and on leaving settings screens
  (18 `g_Config.Save(` call sites in UI/ and Core/, e.g. `UI/GameSettingsScreen.cpp:1732`). A write while PPSSPP runs is
  overwritten for every saved key (inferred from the shutdown save).

### Defaults (case set: the 731 Android keys)

| how the default is given | keys | example |
|---|---|---|
| plain literal on the line | 273 | `ConfigSetting("AutoRun", …, true, …)` `:235` |
| named constant, cast or expression | 30 | `IOTIMING_FAST` `:403`; `(int)ScreenEdgePosition::TOP_LEFT` `:392`; `PSP_SYSTEMPARAM_BUTTON_CROSS` `:1092` (`Core/HLE/sceUtility.h:78`); `g_Config.iDisplayRefreshRate` `:797` (60 from `Config.h:276`) |
| a function, run on the device | 22 | `&DefaultGPUBackend` `:705`; `&DefaultLangRegion` `:241`; `&DefaultInternalResolution` `:728` |
| custom-button brace initializer | 100 | `{0, 0, 0, false, false}` `:976` (key, image, shape, toggle, repeat) |
| block reset to its struct; touch position parts | 238 | `defaultTouchPosShow` = `{-1, -1, 1.15, true}` (`:867-869`) |
| block reset to its struct; line literal ignored | 32 | `SwipeSmoothing` line `0.3f` (`:696`) vs struct `0.5f` (`Config.h:157`) |
| block reset to its struct; no default on the line | 36 | `BufferFiltering` (`:665`), struct `SCALE_LINEAR` = 1 (`Config.h:78`) |

- **Block reset:** `DisplayLayoutConfig`, `TouchControlConfig` and `GestureControlConfig` return `true` from
  `CanResetToDefault` (`Config.h:97`, `:144`, `:162`). `ReadAllSettings` then resets the whole block to its struct
  initializers and reads keys with `applyDefaultIfMissing = false` (`Config.cpp:1295-1302`). So for those 306 keys the
  effective default is the struct's (`Config.h:77-165`), with three exceptions:
  - touch positions: when the *section* is missing (a fresh file), X, Y and Scale take the line default (scale
    1.15) because the `!section ||` test sets them regardless (`ConfigSettings.cpp:117-125`); Show keeps the struct's;
  - `DisplayLayout.Portrait` gets `DisplayOffsetY` 0.25 and `ImmersiveMode` false (`Config.cpp:652-657`);
  - `TouchControls.*` `ShowTouchPause` is true on mobile and desktop, false on TV and VR (`:903-912`).
- **The one real disagreement:** `GestureControls.{Left,Right}.SwipeSmoothing` reads `0.3f` on its line but is 0.5 in
  effect. A scanner that takes line literals for block tables records 0.3.
- **Function defaults the source fixes for Android anyway** (still functions, so a scanner can't evaluate them):
  `ScreenRotation` = `ROTATION_LOCKED_HORIZONTAL` (1) on Android (`:218-224`); `EnableStateUndo` false on Android
  (`:190-196`); `UIScaleFactor` 0 (`:210-216`); `DepthRasterMode` 1 on ARM64 Android (`:128-150`).

### Types, as a scanner would assign them
- From the member type: bool 275, int 164, float 229, string 36, path 1, string list 2, uint32 4, uint64 20.
- **`hex`:** the 4 `uint32` keys (`CPU.JitDisableFlags`, `Debugger.GEWindowTabsBL/BR/TR`) are written `0x%08x`, the 20
  `uint64` custom-button keys `0x%016…` (`IniFile.cpp:220-230`); read with `strtoul(…, 0)`, so decimal also parses
  (`Parsers.cpp:83-150`). reap's `hex` is "hexadecimal digits" (reap:docs/topics/scanning.md:66); PPSSPP's form has `0x`.
- **`path`:** only `General.CurrentDirectory` has C++ type `Path` (`Config.h:681`, `Config.cpp:237`). It is the Games
  tab's current folder, updated as you browse (`UI/GameBrowser.cpp:549-553`, `UI/MainScreen.cpp:362`). On scoped
  storage it holds a SAF `content://` URI (inferred: the folder comes from the picker, `UI/GameBrowser.cpp:579-584`).
- **Folder- or file-valued strings a name rule could call `path`:** `General.RemoteISOSharedDir` (folder chooser,
  `UI/RemoteISOScreen.cpp:367`), `Achievements.AchievementsUnlockAudioFile`, `AchievementsLeaderboardSubmitAudioFile`
  (file choosers, `UI/RetroAchievementScreens.cpp:443-444`, built on `FileChooserChoice` at `:44`),
  `Network.AdhocServerListUrl` ("Can be set to a local path too", `Config.cpp:1070`).
- **String lists:** `Network.proAdhocServerList`, `RelayAdhocServerList`, comma-joined (`IniFile.cpp:301-322`).
- **Enum-like ints:** the values and labels are in the UI, as `static const char *x[] = {…}` plus
  `new PopupMultiChoice(&g_Config.<member>, cat->T("Label"), x, minValue, ARRAY_SIZE(x), …)`; e.g. `iGPUBackend`
  (`UI/GameSettingsScreen.cpp:308-309`) and `iInternalResolution` (`:339-340`). 51 members are bound that way.
- **One enum written with its label:** `Graphics.GraphicsBackend` uses a translator that writes `"3 (VULKAN)"`
  (`Config.cpp:614-629`, `:705`; `ConfigSettings.cpp:189-194`). Reading takes the leading integer
  (`Parsers.h:63-73` via `istringstream`), so `3` alone reads the same. Values: 0 `OPENGL`, 2 `DIRECT3D11`, 3 `VULKAN`
  (`ConfigValues.h:131-135`); out-of-range values are reset at load (`Config.cpp:1573-1577`).

### The file as PPSSPP writes it (for the INI encoder)
- `key = value` (`IniFile.cpp:184`); sections and keys matched **case-insensitively** (`:204-218`, `:409`, `:416`).
- bool written `True`/`False` (`IniFile.h:82-84`), read as `1`/`0`/`true`/`false` in any case (`Parsers.cpp:152-161`).
- float written `%f`, six decimals, e.g. `1.150000` (`IniFile.cpp:232-237`); int `%d` (`:245-249`).
- `#` starts a comment; `\#` is a literal `#` in keys and values; a value wrapped in `"` keeps its `#` (`:30-92`,
  `:122-130`).
- A UTF-8 BOM is written at the top (`:525-527`); CRLF is accepted on read (`:485-490`).
- `controls.ini` uses `Set(key, value, "")`, which **deletes** a key whose value is empty (`IniFile.cpp:261-266`,
  `KeyMap.cpp:870`).

### Secrets (case set: the 8 Android keys whose name matches `token|password|user|name|mac`, case-insensitive:
`AchievementsToken`, `AchievementsUserName`, `InfrastructureUsername`, `NickName`, `MacAddress`, `ThemeName`,
`IgnoreBadMemAccess`, `IgnoreTextureFilenames`; the last three aren't secrets)
- `Achievements.AchievementsToken` (`:383`, `DONT_SAVE`; "login token … stored separately", `:380-382`). The token
  itself is kept in `PSP/SYSTEM/ppsspp_retroachievements.dat` (`UI/NativeApp.cpp:1528-1530`,
  `Core/RetroAchievements.cpp:147`), a file reap should never print or copy.
- `Achievements.AchievementsUserName` (`:384`) and `Network.InfrastructureUsername` (`:1063`): user names.
- `SystemParam.NickName` (`:1085`, default `PPSSPP`): the PSP's nickname, shown to other players. Open question 4.
- No password key exists ("password is NOT stored", `:380`). `SystemParam.MacAddress` is random per install
  (`Config.cpp:152-170`, `:1585-1586`).

### Labels
- A same-line pattern, `&g_Config.<member>` followed by `<cat>->T("Label")`, finds a label for **228 of the 367**
  distinct members behind the Android keys, across `UI/*.cpp` (116 `CheckBox`, 51 `PopupMultiChoice[Dynamic]`, 43
  slider choices, others). Example: `bEnableSound` → "Enable Sound" (`UI/GameSettingsScreen.cpp:686`).
- The text the app shows is the `T()` key looked up in `assets/lang/en_US.ini` under the category's section, e.g.
  `[Graphics] Rendering Resolution = Rendering resolution` (`assets/lang/en_US.ini:777`).

### `controls.ini`
- **Path:** `PSP/SYSTEM/controls.ini` (`Config.cpp:1249-1250`, search path `PSP/SYSTEM`, D).
- **One section, `[ControlMapping]`;** key names are `psp_button_names[]` (`Core/KeyMap.cpp:460-551`): 72 names, **68 on
  Android** (`!MOBILE_DEVICE` drops "Audio/Video Recording" and "Toggle Fullscreen", `:496-498`, `:504-506`; no
  `OPENXR` drops "VR camera adjust"/"VR camera reset" and keeps the four "Display …" keys, `:518-526`). Of the 68:
  - 24 PSP buttons (`CTRL_*`): `Up`, `Down`, `Left`, `Right`, `Circle`, `Cross`, `Square`, `Triangle`, `Start`,
    `Select`, `L`, `R`, and `Home`, `Hold`, `Wlan`, `Remote hold`, `Vol +`, `Vol -`, `Screen`, `Note`,
    `Dev-kit L2/L3/R2/R3`;
  - 8 stick directions: `An.Up/Down/Left/Right`, `RightAn.Up/Down/Left/Right`;
  - **36 actions (the hotkeys):** `Rotate Analog (CW)`, `Rotate Analog (CCW)`, `Analog limiter`, `RapidFire`,
    `Axis swap (hold)`, `Axis swap (toggle)`, `Fast-forward`, `Pause`, `Pause (no menu)`, `SpeedToggle`,
    `Alt speed 1`, `Alt speed 2`, `Analog speed`, `Reset`, `Frame Advance`, `Rewind`, `Save State`, `Load State`,
    `Previous Slot`, `Next Slot`, `Toggle Debugger`, `Toggle tilt control`, `OpenChat`, `DevMenu`, `Texture Dumping`,
    `Texture Replacement`, `Screenshot`, `Mute toggle`, `Display Portrait`, `Display Portrait Reversed`,
    `Display Landscape`, `Display Landscape Reversed`, `Toggle WLAN`, `Exit App`, `Toggle mouse input`,
    `Toggle touch controls`.
- **Encoding of a value** (`KeyMap.cpp:836-844`, `:863-870`, `:1026-1043`; `Common/Input/InputState.cpp:91-107`):
  - alternatives separated by `,`;
  - each alternative a chord of one or more inputs joined by `:`;
  - each input `<device id>-<code>`, both decimal;
  - device ids: 0 default, 1 keyboard, 2 mouse, **10 = first pad** … 19 (`Common/Input/InputState.h:17-39`);
  - code: an Android keycode (`Common/Input/KeyCodes.h:3`, "These mostly match Android keycodes"), or an axis
    direction as `4000 + axis*2 + (negative ? 1 : 0)` (`InputState.h:56-71`).
  - Example (inferred from the Android default map): `Cross = 10-96` for `NKCODE_BUTTON_A` (`KeyCodes.h:107`);
    `Left = 10-4031,10-21` for hat X (axis 15, `KeyCodes.h:270`) negative, then d-pad left.
- **What's written:** on save, every name with a mapping, the defaults included (`KeyMap.cpp:854-872`; saved when not in
  game mode, `Config.cpp:1540-1552`). A name with no mapping has no line.
- **What's read:** `LoadFromIni` restores the defaults first, returns if there's no `[ControlMapping]`, and otherwise
  replaces each name's mapping with the file's, an empty one included (`KeyMap.cpp:818-852`).

## D. Places

### The memstick (PPSSPP's data folder)
- **What it is:** `g_Config.memStickDirectory`. Everything else hangs off it through `GetSysDirectory`
  (`Core/Util/PathUtil.cpp:45-103`): `<memstick>/PSP/...`, except `PAUTH` and `EXDATA` at the memstick root (`:68-71`).
- **Default, per SDK range** (decided in `NativeInit`, `UI/NativeApp.cpp:400-441`):

  | device | scoped? (`SYSPROP_ANDROID_SCOPED_STORAGE`, `app-android.cpp:505-523`) | memstick at start |
  |---|---|---|
  | SDK 21–29 | no (`androidVersion >= 30` is false) | **the root of primary storage**, `Environment.getExternalStorageDirectory()` (`PpssppActivity.java:450`, passed as `external_dir`, `app-android.cpp:763`, `NativeApp.cpp:407`), so data is in `/storage/emulated/0/PSP` |
  | SDK ≥ 30, install kept legacy storage (`Environment.isExternalStorageLegacy()`, `ContentUri.java:426-434`) | no | the same root |
  | **SDK ≥ 30, fresh install** | **yes** | **none**: `memStickDirectory` stays empty (`NativeApp.cpp:403-405`), and the first screen is the memstick setup (`:716-718`) |

  - So the switch is **SDK 30 (Android 11)**, not 31: `if (androidVersion >= 30) return !Android_IsExternalStoragePreservedLegacy();`
    (`app-android.cpp:516-520`). The comments say "Android 30+ (11)" (`:506`) and, elsewhere, "Android 12"
    (`NativeApp.cpp:400`); the code is 30. reap's docs say 31 and "Android 12+" (reap:docs/topics/scanning.md:210,
    `:397`).
  - On SDK 23–29 PPSSPP asks for the storage permission at start (`NativeApp.cpp:687-691`; `SYSPROP_SUPPORTS_PERMISSIONS`
    is false when scoped, `app-android.cpp:455-464`). Until it's granted the config fails to load (comment,
    `NativeApp.cpp:507-508`), and the grant handler creates the folders and reloads (`:1215-1222`).
  - On SDK 21–22 there are no runtime permissions (`app-android.cpp:456-458`).
  - Inferred: "the install kept legacy storage" happens only when PPSSPP was updated in place from a version that had
    legacy storage; a fresh install by reap on SDK ≥ 30 always lands in the third row.
- **The first-run pick** (SDK ≥ 30, or later from Settings):
  - `LogoScreen(MEMSTICK_SCREEN_INITIAL_SETUP)` → `MemStickScreen(true)` (`UI/MiscScreens.cpp:370-371`), preselecting
    "Create or Choose a PSP folder" when scoped (`UI/MemStickScreen.cpp:78-81`).
  - Choices on the screen (`MemStickScreen.cpp:199-242`):
    - "Use PSP folder at root of storage": only when not scoped (`:200-205`); memstick = the storage root (`:397-416`);
    - **"Create or Choose a PSP folder": Android's folder picker**, offered on SDK ≥ 29 (`:72`, `:208-209`);
    - "Manually specify PSP folder": a typed path, only below SDK 29 or in the `legacy` flavor (`:214-223`, `:306-368`);
    - **"Skip for now (Use App Private Data)"** on first run, "Use App Private Data" later (`:233-241`): memstick =
      `getExternalFilesDir(null)` = `Android/data/org.ppsspp.ppsspp/files` (`:370-395`; `g_extFilesDir`,
      `PpssppActivity.java:451-452`). Its explanation: "Data will be lost when you uninstall" (`:137-147`).
  - The picker path: `System_BrowseForFolder` (`:418-449`) → `browse_folder` (`app-android.cpp:1166-1167`) →
    `Intent.ACTION_OPEN_DOCUMENT_TREE` with `EXTRA_LOCAL_ONLY` (`PpssppActivity.java:1587-1600`) through
    `DocumentResultProxyActivity`, which calls **`takePersistableUriPermission(uri, READ | WRITE)`** and returns the
    tree's document URI as a string (`DocumentResultProxyActivity.java:46-64`).
  - Then `ConfirmMemstickMoveScreen` (`MemStickScreen.cpp:431`) → `FinishFolderMove` → `SwitchMemstickFolderTo`, then
    `Load`, `PostLoadConfig` (which creates the folders) and `Save` (`:642-683`). So `PSP/SYSTEM/ppsspp.ini` exists
    as soon as the pick is confirmed.
- **Re-asks when the pick is missing:** on scoped storage, a `memstick_dir.txt` naming a folder that no longer exists
  (inferred: or whose grant was revoked) clears the memstick, and the setup screen comes back (`NativeApp.cpp:422-431`, `:716-718`). On
  non-scoped storage it only logs and keeps the root (`:425-426`).

### Where the pick is kept, and whether adb can read it
- **Kept privately:** `SwitchMemstickFolderTo` writes the folder's string form (a path, or the `content://` URI) to
  `<internalDataDirectory>/memstick_dir.txt` (`Core/Util/MemStick.cpp:47-57`). `internalDataDirectory` is the
  `savegame_dir` argument (`NativeApp.cpp:389`), which is `getFilesDir()` (`PpssppActivity.java:481-486`), i.e.
  `/data/user/0/org.ppsspp.ppsspp/files/memstick_dir.txt`. **adb can't read it** (private storage; release builds
  aren't debuggable, `profileable` doesn't allow `run-as`). Inferred: `allowBackup="true"` doesn't help on current
  Android, where `adb backup` of a target-31+ app carries no data.
- **And in Android's grant table:** a picked folder also has a persisted URI grant (`DocumentResultProxyActivity.java:52`).
  PPSSPP never releases one (no `releasePersistableUriPermission` in `android/`), so older picks stay listed.
  - Other persisted grants the same app can hold: game folders picked in the Games tab (`UI/GameBrowser.cpp:579-584`,
    same proxy, read+write), the Remote ISO share folder (`UI/RemoteISOScreen.cpp:367`), and read grants for single
    files (`DocumentResultProxyActivity.java:59`).
  - So `kept: grant` holds, with reap telling the memstick grant apart by the marker inside it, as for ES-DE
    (reap:docs/topics/writing.md, "Where a place is now").
- **Nothing readable records the other choices:** the storage root and "App Private Data" leave no grant; only the
  private `memstick_dir.txt` says which was chosen. reap finds them by the marker (D, Marker).
- **Not in `ppsspp.ini`:** no key holds the memstick (C). `General.CurrentDirectory` may happen to point into it.

### Marker
- `PSP/SYSTEM/ppsspp.ini` in the memstick, written right after the pick (above) and on every shutdown
  (`NativeApp.cpp:1493`).
- **Unless the memstick folder is itself named `PSP`** (any case): then the PSP folder *is* the memstick, and the files
  sit at `<memstick>/SYSTEM/ppsspp.ini` (`PathUtil.cpp:48-53`, "to easily allow choosing a root directory named "PSP"
  on Android"). Emulated `ms0:` then strips `/PSP` (`Core/HLE/sceIo.cpp:660-665`). So a `data_folder` such as
  `Emulators/PSP` changes every path below it (G, row 3).
- Also present after setup: `.nomedia` in each created subfolder on Android (`PathUtil.cpp:105-141`, `:136-139`).
- PPSSPP's own "is this folder in use" test is `PSP/SAVEDATA` or `SAVEDATA` existing (`MemStick.cpp:19-27`).

### Folders under the memstick (all fixed; none has a key)

| folder | path (memstick not named `PSP`) | created at setup | evidence |
|---|---|---|---|
| system (config) | `PSP/SYSTEM` | yes | `PathUtil.cpp:66-67`, `:122-131` |
| **saves** | `PSP/SAVEDATA` | yes | `:62-63` |
| **states** | `PSP/PPSSPP_STATE` | yes | `:74-75` |
| cheats | `PSP/Cheats` | yes | `:58-59` |
| homebrew/games | `PSP/GAME` | yes | `:60-61` |
| textures | `PSP/TEXTURES` | yes | `:78-79` |
| plugins | `PSP/PLUGINS` | yes | `:80-81` |
| cache | `PSP/SYSTEM/CACHE` | yes | `:76-77` |
| screenshots | `PSP/SCREENSHOT` | no | `:64-65` |
| dumps | `PSP/SYSTEM/DUMP` | no | `:72-73` |
| video, audio | `PSP/VIDEO`, `PSP/AUDIO` | no | `:87-90` |
| shaders, themes | `PSP/shaders`, `PSP/themes` | no | `:91-94` |
| PAUTH, EXDATA | `PAUTH`, `EXDATA` at the memstick root | no | `:68-71` |

- No `Config.cpp` key names any of these folders (grep for `SAVEDATA`, `PPSSPP_STATE` in `Core/Config.cpp`: 0). They
  move only with the memstick.

### The config files
- `ppsspp.ini` and `controls.ini` are found in the search path `GetSysDirectory(DIRECTORY_SYSTEM)` = `PSP/SYSTEM`
  (`NativeApp.cpp:505`, `MemStick.cpp:65-66`; `Config.cpp:1243-1251`; `PathUtil.cpp:13-43`). VR builds use
  `ppssppvr.ini`, `controlsvr.ini` (`Config.cpp:1245`, `:1249`).
- No Android launcher option moves them. The launcher's `org.ppsspp.ppsspp.Args` extra (`PpssppActivity.java:169`,
  `:1845-1851`) can pass `--appendconfig=<file>`, an extra INI read over the game config when a game boots and then
  **saved into `ppsspp.ini`** (`NativeApp.cpp:595-596`, `Config.cpp:1253-1274`, `:1938-1943`). Not a mover; noted as
  a possible app-import route.

### Per-game files (scope `game`)
- **Path:** `PSP/SYSTEM/<game id>_ppsspp.ini` (`PathUtil.cpp:144-149`; VR `_ppssppvr.ini`). `{game_id}` is the
  PARAM.SFO `DISC_ID`, e.g. `ULUS10041` (`Core/PSPLoaders.cpp:263`, `:305`, `:422`, `:444`), or a generated ID when a
  homebrew has none (`Core/ELF/ParamSFO.cpp:106-118`).
- **Exists only when created:** "Create Game Config" (`UI/GameScreen.cpp:538-539`, `:627`) makes an empty file
  (`Config.cpp:1796-1810`); with no file, no game config is used (`:1887-1892`).
- **Contents:** a `# Game config for <id> - <title>` comment (`:1844-1847`), every `PER_GAME` key in its usual section
  (`:1851-1860`), `[PostShaderSetting]`, `[PostShaderList]` (`:1862-1874`), and **`[ControlMapping]`**
  (`KeyMap::SaveToIni`, `:1876`).
- **Layering:**
  - settings: the main file is read with defaults, then the game file over it with no defaults (`:1931-1933`), so
    `stack`. `LoadGameConfig` reads *every* table key from the game file, not only `PER_GAME` ones; but a non-per-game
    key read from it is then saved into the main file (`:1475-1484`), so only `PER_GAME` keys belong there (inferred).
  - controls: `KeyMap::LoadFromIni(game file)` restores the defaults and replaces each name's mapping with the game
    file's (`:1936`; `KeyMap.cpp:818-852`), so the game's `[ControlMapping]` replaces `controls.ini`'s outright.
    Leaving the game reloads `controls.ini` (`Config.cpp:1976`, `:1980-1989`).

### BIOS
- None needed: "No BIOS file required to play, PPSSPP is an "HLE" emulator." (`README.md:14`). No `ConfigSetting` names
  a firmware path. On Android `flash0` (system fonts) is mounted from the APK's assets (`Core/HLE/sceIo.cpp:652-657`,
  `assets/flash0/font/`).

### ROM folder
- None fixed. The Games tab opens `General.CurrentDirectory` (`UI/MainScreen.cpp:362`), which changes as you browse
  (`UI/GameBrowser.cpp:549-553`), and `[PinnedPaths]` keeps pins. The default is the storage root when not scoped
  (`NativeApp.cpp:408`) and nothing when scoped (`:405`). `PSP/GAME` is the "Homebrew & Demos" folder.
- On scoped storage PPSSPP reaches ROMs only through picked folders or the `content://` URIs a launcher passes
  (manifest `:66-100`); it has no all-files access (B).

## E. Input

- **No pad detection.** Every Android device whose sources include `SOURCE_GAMEPAD` (or a joystick/d-pad) is sent as
  device 10, `DEVICE_ID_PAD_0`; "We also don't bother supporting multiple gamepads, we send them all to PAD0"
  (`InputDeviceState.java:112-127`). A connected pad's name is only shown and remembered (`app-android.cpp:1465-1468`,
  `KeyMap.cpp:906-921`).
- **The default map is chosen by the device's model, once,** when there's no `controls.ini` (`KeyMap.cpp:779-815`):
  `SYSPROP_NAME` is `Build.MANUFACTURER + ":" + Build.MODEL` (`PpssppActivity.java:490`). `NVIDIA:SHIELD`, Xperia Play,
  `MOQI:I7S` and **any `Retroid:` device** get their own maps (`:880-904`); everything else gets
  `DEFAULT_MAPPING_ANDROID_PAD`.
  - The Retroid map binds `Cross` to `NKCODE_BUTTON_B` and `Circle` to `NKCODE_BUTTON_A`
    (`Core/KeyMapDefaults.cpp:205-230`); the generic Android map binds `Cross` to `BUTTON_A` and `Circle` to
    `BUTTON_B` (`:232-261`). Both bind the hat and d-pad keycodes, L1/R1, Start/Select, the left stick, and
    `Fast-forward`/`Pause` to R2/L2.
  - "Autoconfigure for device" in the mapping screen re-applies a map by pad name (`Xbox`, `Retro Station
    Controller`) on demand only (`KeyMap.cpp:964-1003`, `UI/ControlMappingScreen.cpp:320`).
- **`controls.ini` is not per device.** One file, one `[ControlMapping]`; device ids are inside each binding. Per-game
  files override it (D).
- **No hotkey modifier.** The 36 actions are bound like buttons (C, `controls.ini`).
- **Two-button chords work from the file:** `ControlMapper` checks that every input of a `:` chord is down
  (`Core/ControlMapper.cpp:378-400`). `Control.AllowMappingCombos` (default false, `Config.cpp:1030`) only lets the
  mapping screen record chords (`UI/ControlMappingScreen.cpp:361`, `:434`, `:444`). `Control.StrictComboOrder` makes
  order matter (`ControlMapper.cpp:393`).
- **No face-button swap key.** `SystemParam.ButtonPreference` is the PSP system's confirm button (Cross/Circle,
  default Cross, `Config.cpp:1092`), not a pad swap; the only swap is d-pad ↔ stick (`ControlMapper.cpp:327-340`).

## F. A deterministic, release-checked scanner

Named files (at `v1.20.4`), what each is read for, and the tokens whose absence should be a `ScanError`:

| file | read for | tokens to require |
|---|---|---|
| `Core/Config.cpp` | every table key: name(s), member, default, flags; table → section(s); never-saved; per-game; file names; the other sections | `#define SETTING(a, x) &a, &a.x`, `#define SETTING_IDX(a, x, i) &a, &a.x[i]`; each `static const ConfigSetting <t>[] = {` and its `};`; `static const ConfigSectionMeta g_sectionMeta[] = {` with one `{ &<block>, <table>, ARRAY_SIZE(<table>), "<Section>"[, "<fallback>"] }` per table, every table used, every used table defined; **every line starting `ConfigSetting(` must parse** (one line each today: 426 lines, 0 unparsed), as RetroArch's scanner does for `SETTING_`; `#if` naming only the 10 known macros (C), evaluated for Android `normal` arm64; `CfgFlag::DONT_SAVE`, `CfgFlag::PER_GAME`; `"ppsspp.ini"`, `"controls.ini"` in `UpdateIniLocation`; `iniFile.Load(iniFilename_)` in `Save` (keeps foreign lines); `if (IsGameSpecific() && (meta.settings[j].Flags() & CfgFlag::PER_GAME))`; `if (meta.settings[j].PerGame())` and `KeyMap::SaveToIni(iniFile);` in `SaveGameConfig`; `GetOrCreateSection("Recent")`, `"MaxRecent"`, `"Path%d"`, `"PostShader%d"`; `logSectionName = "Log"` |
| `Core/ConfigSettings.h` | C++ type → kind; flag values | `enum class CfgFlag`, `DONT_SAVE = 1`, `PER_GAME = 2`; the overloads for `bool`, `int`, `uint32_t`, `uint64_t`, `float`, `std::string`, `std::vector<std::string>`, `Path`, `ConfigTouchPos` (4 names), `ConfigCustomButton` (5 names); a constructor of an unknown type is a problem |
| `Core/ConfigSettings.cpp` | never-saved is real | `if (!SaveSetting()) {` at the top of `WriteToIniSection`; `translateTo_` |
| `Core/Config.h` | member types; struct defaults for the three block types | `struct DisplayLayoutConfig`, `struct TouchControlConfig`, `struct GestureControlConfig`, each `CanResetToDefault() const override { return true; }`; each member's declaration `<type> <name>[ = <init>];` |
| `Core/ConfigValues.h` (and `Core/HLE/sceUtility.h` if constants are resolved) | named-constant defaults (30 keys); `ConfigTouchPos` defaults; `GPUBackend` values | `struct ConfigTouchPos`, `enum class GPUBackend`; otherwise leave those defaults out |
| `Common/Log/LogManager.cpp` | `[Log]` keys | `g_logTypeNames[] = {`, `+ "Enabled"`, `+ "Level"` |
| `Core/KeyMap.cpp` | `controls.ini` keys; Android default-map selection | `const KeyMap_IntStrPair psp_button_names[] = {`, entries `{CTRL_…|VIRTKEY_…, "Name"}`, `#if !defined(MOBILE_DEVICE)`, `#ifdef OPENXR`; `GetOrCreateSection("ControlMapping")`; `controls->Set(psp_button_names[i].name, value, "")`; `bool IsRetroid(` |
| `Common/Input/InputState.cpp`, `.h` | binding encoding | `StringFromFormat("%d-%d", (int)deviceId, keyCode)`, `SplitString(str, '-', parts)`; `AXIS_BIND_NKCODE_START = 4000`; `DEVICE_ID_PAD_0 = 10` |
| `android/src/org/ppsspp/ppsspp/InputDeviceState.java` | all pads are one device | `this.deviceId = NativeApp.DEVICE_ID_PAD_0;` under `SOURCE_GAMEPAD` |
| `Core/Util/PathUtil.cpp` | places under the memstick; the `PSP` special case; per-game file | `strcasecmp(memStickDirectory.GetFilename().c_str(), "PSP")`; `pspDirectory / "SYSTEM"`, `"SAVEDATA"`, `"PPSSPP_STATE"`, `"Cheats"`, `"TEXTURES"`, `"SCREENSHOT"`, `"GAME"`; `"_ppsspp.ini"` in `GetGameConfigFilePath` |
| `UI/NativeApp.cpp` | default memstick per storage mode; where the pick is read; search path | `if (System_GetPropertyBool(SYSPROP_ANDROID_SCOPED_STORAGE))` with `g_Config.memStickDirectory = Path(external_dir);` in its `else`; `"memstick_dir.txt"`; `g_Config.SetSearchPath(GetSysDirectory(DIRECTORY_SYSTEM));`; `MEMSTICK_SCREEN_INITIAL_SETUP` |
| `android/jni/app-android.cpp` | the SDK threshold | `case SYSPROP_ANDROID_SCOPED_STORAGE:` followed by `if (androidVersion >= <N>)`; **N is read, not checked**, so a new threshold is a Changed `sdk` range rather than a problem; `Android_IsExternalStoragePreservedLegacy()` |
| `android/src/org/ppsspp/ppsspp/PpssppActivity.java` | which folders become `external_dir` and `savegame_dir`; the picker | `Environment.getExternalStorageDirectory()`, `this.getFilesDir()`, `this.getExternalFilesDir(null)`; `Intent.ACTION_OPEN_DOCUMENT_TREE` under `"browse_folder"` |
| `android/src/org/ppsspp/ppsspp/DocumentResultProxyActivity.java` | `kept: grant` | `takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION \| Intent.FLAG_GRANT_WRITE_URI_PERMISSION)` |
| `Core/Util/MemStick.cpp` | the pick is kept privately | `"memstick_dir.txt"`, `newMemstickFolder.ToString()` |
| `UI/MemStickScreen.cpp` | the first-run choices | `CHOICE_BROWSE_FOLDER`, `CHOICE_PRIVATE_DIRECTORY` with `Path(g_extFilesDir)`, `SYSPROP_SYSTEMVERSION) >= 29` |
| `android/build.gradle.kts` | `build` | `create("normal")` block's `applicationId = "…"`; `defaultConfig`'s `targetSdk = N` (and none in `normal`); the version is not read here |
| (optional) `UI/*.cpp`, `assets/lang/en_US.ini` | labels, enum values | `&g_Config.<member>` with `->T("`; `PopupMultiChoice(&g_Config.` with a `static const char *<x>[] = {` array |

- **Release rule:** A (proposal: highest `v(\d+)\.(\d+)(?:\.(\d+))?`, missing part 0, peeled; `highest_tag` needs the
  optional-group fix).
- **`version`:** the tag name (`v1.20.4`); there's no version string in the tree to read. Optionally check
  `README.md`'s `What's new in <version>` heading equals the tag without `v` (docs, not code).
- **What a reshaped source does:**
  - a `ConfigSetting(` split over two lines, a new constructor type, a new flag or a new `#if` macro: a scanner problem
    (the line can't be read), never a key gone;
  - a table renamed or added without a `g_sectionMeta` row: a scanner problem;
  - a key renamed: Gone + New, which is the release change it is;
  - `GetSysDirectory` reshaped (a folder renamed, the `PSP` test removed): a scanner problem;
  - the scoped threshold changed: a Changed place (`sdk`);
  - the memstick logic moved out of `NativeInit`: the `external_dir`/`SCOPED_STORAGE` tokens vanish, a scanner problem;
  - a flavor renamed or its `applicationId` changed: a scanner problem (the `normal` block is required).
- **Test tree:** a made-up tree needs about 15 files (the table above); the tables can be cut to a few lines each.

## G. Shapes the schema lacks

Against reap:docs/topics/scanning.md (`format` 2) as it stands. Rows 1–5 bear on finding or writing PPSSPP's files;
6–11 are smaller.

| # | what PPSSPP has | why `format` 2 can't say it | proposal |
|---|---|---|---|
| 1 | The per-game file holds the `PER_GAME` subset of `ppsspp.ini`'s keys (585 of 731) **and** `controls.ini`'s `[ControlMapping]`; settings layer `stack`, controls replace outright (D, Per-game files) | `keys_from` names one file place; no key says "per-game"; `layering` is one value per place | a key field `per_game: true` (closed) for the 588 keys, and `keys_from` accepting a list (`["ppsspp.ini", "controls.ini"]`); or two places for the one file (`game_settings` stack, `game_controls` first) with the same path |
| 2 | A `DONT_SAVE` key written into the file stays and is read on every start; PPSSPP keeps all lines it doesn't write (C) | `saved: false` is defined as "lasts until the app next saves" (`scanning.md:79-81`), which is ES-DE's behaviour, not PPSSPP's | define `saved: false` as "the app never writes it back", and add a file-place fact for whether the app keeps lines it doesn't write (`keeps_foreign: true` for PPSSPP, `false` for ES-DE) |
| 3 | A memstick folder named `PSP` holds `SYSTEM/` etc. directly; any other name holds `PSP/SYSTEM/` (`PathUtil.cpp:48-53`) | `at.path` and `marker` are fixed strings under a base | a mapping-side validation that refuses a `data_folder` whose last part is `PSP` for PPSSPP (no schema change), or a place field naming the folder name that collapses the prefix |
| 4 | First run offers the picker **or** a fixed folder, `Android/data/<pkg>/files` ("Skip for now"), kept privately (D) | `at` alternatives are defaults (`when`), and `moved_by` has no "choose this fixed folder" | an `at` alternative `{base: app_external, when: offered}`: a folder the app offers as a choice, where reap looks for the marker but never moves to |
| 5 | `controls.ini` values are lists of alternatives, each a `:` chord of `<device>-<code>`, where a code ≥ 4000 is an axis direction (C) | `button` and `axis` are single inputs | a type `binding` ("the app's binding list, in its own encoding"), the encoder owning lists, chords and axes |
| 6 | `[PinnedPaths] Path{n}` and `[PostShaderList] PostShader{n}` have no count key and no fixed count | `list.count` is a key path or a number | allow `count: null` ("as many as are present, contiguous"). `[Recent] FileName{n}` fits today (`first: 0`, `count: ["Recent", "MaxRecent"]`) |
| 7 | `[PostShaderSetting]`, `[HostAliases]`, `[PlayTime]` have free key names | keys are listed one by one | leave them out of `keys` (reap never writes them; raw keys there are refused), or a section wildcard key |
| 8 | `GraphicsBackend` is written `3 (VULKAN)` and read by its leading number | `values` gives value and label, not the form the app writes back; writing `3` reads fine but the file then differs from what PPSSPP writes, so a value-equality check never settles | `values` entries carry the written form as `value` (`"3 (VULKAN)"`), or a key-level write template |
| 9 | uint32/uint64 keys are written `0x…` (C) | `hex` is "hexadecimal digits"; the prefix isn't said | state that a `hex` value is written in the app's own form (`0x` prefix here), owned by the encoder |
| 10 | No pad detection; the default map depends on the device's model name (`Retroid:` gets its own) (E) | `autodetect` is `by_name`, `by_keycode`, `by_guid` or `none` | use `by_keycode` (any pad's standard keycodes work through the default map) and keep the model-name rule in the mapping; add `by_device_model` only if reap must predict the defaults |
| 11 | `General.CurrentDirectory` is a path on legacy storage and a `content://` URI on scoped storage | `path` and `picker_uri` are separate types | type it `path` (the source's type) and don't map it; only matters if reap ever sets a games folder for PPSSPP |

**Expressible as it stands** (proposal, for the design view):
- `data`: `kind: folder, purpose: data, at: [{base: shared, when: path_access}, {base: none, sdk: [30, null]}]`, the
  first with no path (the volume root, `PSP/` beneath it); `moved_by: [{by: picker, kept: grant}]`; `marker:
  PSP/SYSTEM/ppsspp.ini`. The picker refuses a volume root (reap:docs/topics/settings.md, Folders), which matches: a
  picked memstick is always a subfolder. Whether `sdk: [30, null]` or `path_access` alone should carry the switch is
  open question 3.
- `ppsspp.ini`, `controls.ini`: `kind: file, format: ini, keys_from: own, at: [{base: data, path: PSP/SYSTEM/…}]`,
  no movers.
- `saves` `PSP/SAVEDATA`, `states` `PSP/PPSSPP_STATE`: `base: data`, no movers. No `bios`, no `roms`, no `firmware`.
- `game_config`: `scope: game`, path `PSP/SYSTEM/{game_id}_ppsspp.ini`, `layering: stack` (needs row 1 for its keys).
- `build`: `org.ppsspp.ppsspp`, `normal`, 36. `version`: `v1.20.4`. `input`: `{autodetect: by_keycode, modifier: null}`
  (row 10). `systems: null`.

## The earlier project's file (`earlier: discovered/apps/ppsspp.json`)

Read only through summarising scripts.

- **Top level:** `answers`, `enums`, `files`, `format` (2), `identity`, `kind` (`app`), `natives`, `settings`,
  `shared_access`, `source`, `surface` (`ppsspp`).
- **`source`:** fields `repo`, `ref` (`v1.20.4`), `commit` (`fa50bb1976…`), `scanned` (2026-09-25), `searched` (the 8
  files the task file lists).
- **`settings`:** a dict of 823, named `Section.Key` (e.g. `Achievements.AchievementsEnable`; controls as
  `ControlMapping.<name>`). Fields: `at` (`Core/Config.cpp:374`), `file`, `from` (always `source`), `type`, `default`
  (578 have one), and on a few `domain` (2), `repeated` (2), `writes` (1: `GraphicsBackend` → `"{value} ({label})"`).
  - By file: 751 `ppsspp.ini`, 72 `controls.ini`. By type: 286 bool, 229 float, 196 int, 111 string, 1 none.
- **`files`:** 2 entries, fields `at`, `format`, `name`, `path`, `roots`; e.g. `controls.ini`, path
  `PSP/SYSTEM/controls.ini`, format `ini`, roots `["app_external", "shared"]`, at `android/jni/app-android.cpp:584`.
- **`shared_access`:** keyed by package; fields `build`, `legacy_storage`, `permissions`, `target_sdk`, `tree_picker`,
  each `{at, from, value}`; e.g. `target_sdk` 36 at `build.gradle.kts:135`.
- **`natives`:** keyed by system; fields `at`, `from`, `height`, `width` (480×272).
- **`enums`:** `GPUBackend` (0/2/3) and `IOTimingMethods` (0–3), value → C name.
- **`answers`:** 11 keyed by reap-ish names (`data_root`, `saves`, `roms (app)`, `bios (app)`, `hotkeys`, `game binds`,
  `graphics_backend`, …), each a `place` (`at`, `from`, `placed_by`, optional `dirs`, `seedable`) or a `key` (`at`,
  `file`, `from`, `shape`, plus `name`/`keys`/`values`); e.g. `saves`: `dirs` `PSP/SAVEDATA`, `PSP/PPSSPP_STATE`,
  `placed_by: app`.
- **`identity`:** `coexist` (false), `note`, `packages` (`org.ppsspp.ppsspp` from the pack, `org.ppsspp.ppssppgold` from
  its own `adapters.py`), `products`, `role` (`emulator`), `runs` (`sony_playstation_portable`).

**Against the source at `v1.20.4`** (the same commit, so no key was added, removed or renamed by a release):
- **ppsspp.ini, 751 vs 748 (all platforms) vs 731 (Android):**
  - 3 earlier keys are commented out in source: `General.SettingsCurrentTab`, `General.DeveloperSettingsCurrentTab`
    (`Config.cpp:322-323`), `Control.KeyMapping` (`:975`);
  - 17 more are compiled out on Android (C, `#if` list). The earlier data ignores `#if`, as it did for ES-DE;
  - every source key is in the earlier data.
- **controls.ini, 72 vs 68:** the earlier data keeps the 4 names `#if`'d out on Android (`Audio/Video Recording`,
  `Toggle Fullscreen`, `VR camera adjust`, `VR camera reset`).
- **Types (28 differ):** 20 custom-button keys and 4 debugger/JIT keys are unsigned and written in hex (earlier `int`);
  2 string lists (earlier `string`); `Graphics.HighQualityDepth` is an `int` member (earlier `bool`, from its `b`
  prefix); `General.CurrentDirectory` is a `Path` (earlier no type).
- **Defaults:** the earlier data took the line's literal for the block tables, so it has `SwipeSmoothing` 0.3 where 0.5
  is in effect (2 keys), and it recorded `g_Config.iDisplayRefreshRate` (a C expression) as a default. It has no
  default for the 22 function defaults, nor for 30 of the 32 named-constant ones (all platforms; it has
  `IOTimingMethod` 0 and the expression above).
- **Not in the earlier data:** `[Log]` (82), `[Recent]`, `[PinnedPaths]`, `[PostShader*]`, `[HostAliases]`, `[PlayTime]`;
  the per-game file; `DONT_SAVE` and `PER_GAME`.
- **Places:** it says "Android 12+ has no default memstick"; the code's switch is SDK 30 (D). Its file citation
  `app-android.cpp:584` is crash-history code at this tag. Its `roots` `app_external`/`shared` match the two kinds of
  memstick in source (App Private Data, shared storage). Its answers that PPSSPP has no ROM or BIOS place and fixed
  saves/states agree with the source.

## Open questions for the user

1. **Which build:** scan the `normal` flavor (`org.ppsspp.ppsspp`, the pack's and the website's)? Gold
   (`org.ppsspp.ppssppgold`) shares every file and key, so the same stored scan could serve it, written "anyway, with a
   note" as for other builds. Recommendation: `normal`; gold only via `extra-apks/`, same app key.
2. **The app key:** keep reap's `ppsspp` for both builds, or a separate `ppsspp_gold`? Recommendation: one key,
   `ppsspp`, since the files and keys are identical.
3. **How to state the memstick default:** `{base: shared, when: path_access}` then `{base: none, sdk: [30, null]}`
   (the `sdk` range the plan set out to test), or `path_access` alone, which also covers an in-place upgrade that kept
   legacy storage? Recommendation: keep both, as in G; and correct reap's docs from 31 / "Android 12+" to SDK 30 /
   Android 11.
4. **Secrets:** mark `AchievementsToken`, `AchievementsUserName` and `InfrastructureUsername` secret by name; and
   `NickName`? Recommendation: yes to the three; `NickName` too, since it's the name other players see.
5. **Folder-valued strings:** type `RemoteISOSharedDir`, the two achievement sound files and `AdhocServerListUrl` as
   `path` by a name rule? Recommendation: no; only `CurrentDirectory` is `path` (from its C++ type). On scoped storage
   these hold picker URIs anyway, and no reap setting maps to them.
6. **Release rule:** highest two- or three-part tag (git only, like RetroArch), or the version the download page offers
   (an HTTP fetch through the pack resolver)? Recommendation: the highest tag, with `highest_tag`'s optional-group fix;
   the page lagging a new tag shows up as an installed `versionName` older than the reviewed one, which reap already
   notes.
7. **Which defaults to store:** plain literals only (273), or also the 30 named constants, the 100 custom-button
   initializers and the 306 block-struct defaults? Recommendation: literals plus constants and struct initializers
   read from `ConfigValues.h`/`Config.h`; none for the 22 functions.
8. **Dynamic sections (G 6–7):** store `[Log]` (82 fixed keys) and `[Recent]`, and leave out the free-keyed ones?
   Recommendation: yes.
9. **Never-saved keys (G 2):** keep the 16 `DONT_SAVE` keys with `saved: false` under the redefinition, or leave them
   out? Recommendation: keep them; for PPSSPP a written value lasts.
10. **`input.autodetect`:** `by_keycode` or `none` (G 10)? Recommendation: `by_keycode`, since a standard pad works
    through the default keycode map with no binds; the Retroid face-button map is a mapping fact to check on a device.

## Progress

- 2026-10-15 09:31 CDT: read scanning.md, the ES-DE research report, esde.py, retroarch.py, settings.md
  (folders, data folder), writing.md (places), spec Terms, pack.md and defaults.yaml's `ppsspp` entry.
- 2026-10-15 09:50 CDT: release rule worked out from the pack (v7.19.0) entry and the download page: `1_20_4` →
  tag `v1.20.4` (`fa50bb1`). Cloned shallow at the tag.
- 2026-10-15 10:00 CDT: read the Config, KeyMap, memstick and Android-layer files (Decisions). Key counts by
  `scratchpad/scripts/ppsspp_keys.py`. Official 1.20.4 APK downloaded and its manifest read with reap's
  `reap.apk.axml`: `org.ppsspp.ppsspp`, versionCode 120040000, versionName `v1.20.4`, min 21, target 36.
- 2026-10-15 10:06 CDT: earlier project's file summarised and diffed by script.
- 2026-10-15 10:14 CDT: report written, then read end to end against the clone; citations and two counts corrected.

## Open / blocked

- The ten questions above, for the user. Nothing blocked on source: every fact here was readable at the tag.
- Not checked on a device: what `dumpsys activity permissions` shows for PPSSPP's grant, and the Retroid default map's
  face buttons on reap's models.
