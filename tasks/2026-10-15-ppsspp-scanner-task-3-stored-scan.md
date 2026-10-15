# ppsspp-scanner task 3: PPSSPP's stored scan

## Status: Done
Started: 2026-10-15 14:04 CDT · Updated: 2026-10-15 16:05 CDT
PPSSPP v1.20.4 (`fa50bb1`) accepted with no scanner change: 885 keys in 7 places. Every difference from the
earlier data is explained; `--reviewed` reproduces, a rescan says No change; docs done; suite 590 passed, 2
skipped on 3.13 and 3.11; committed on `ppsspp-scanner` with this file. This run stored the touch `Scale`
defaults at `1.150000` by the controller's ruling; since then format 4 (`a77b49b`) stores no default for the
60 touch-position `Scale` keys nor for `DisplayLayout.Portrait`'s `DisplayOffsetY` and `ImmersiveMode`
(`tasks/2026-10-15-ppsspp-scanner-format-4.md`).

## Goal

Task 3 of the ppsspp-scanner plan (`plans/2026-10-15-ppsspp-scanner.md`, Task 3), run as a subagent on
branch `ppsspp-scanner`: the PPSSPP scanner's first real run. Scan PPSSPP's source from GitHub, compare the
result with the earlier project's `discovered/apps/ppsspp.json` (read-only, through a script), `accept`,
check that the scan is deterministic, record the facts in `docs/topics/scanning.md`, `docs/spec.md`,
`docs/topics/devices.md` and `docs/topics/writing.md`, and commit `src/reap/data/apps/ppsspp.scan.json` and
`ppsspp.yaml`.

## Decisions

- **Compare before accepting.** Step 2 ran on a scan accepted into a scratch data folder, so a scanner miss
  would be fixed before anything landed in `src/reap/data/apps/`. The real accept wrote byte-identical files.
- **No scanner change.** Step 1 raised no scanner problem, and no Step 2 group shows a real key missing. So
  the commit holds no scanner or test file.
- **The plan's Task 3 says 23 "only in the earlier data", a sum slip.** Its own list is 3 commented out +
  17 compiled out + 4 `controls.ini` names = 24, and the comparison finds exactly those 24. There is no 24th
  name outside the list; each one's reason was checked in the v1.20.4 source (table below).
- **Judgment call: the two server lists are `string`, default `""`.** `Network.proAdhocServerList` and
  `Network.RelayAdhocServerList` are `std::vector<std::string>` members defaulting to `&emptyList`
  (`Core/Config.cpp:1068-1069`). PPSSPP writes a vector as one line, its items joined with `,` and nothing
  escaped (`Section::Set`, `Common/Data/Format/IniFile.cpp:301-312`). So each is one key holding text, not a
  numbered `list` key; an encoder writing one must join with `,`. The earlier data had them `string` too, with
  a `repeated` flag.
- **Judgment call: `version` is `v1.20.4`.** The tree holds no version string; the scanner reads README.md's
  `What's new in 1.20.4` heading (`README.md:30`) and adds the `v` the APK's versionName keeps (the git tag:
  `android/build.gradle.kts:49`, `:126`). RetroArch's stored `version` is `1.22.2` and ES-DE's `3.5.0`,
  without a `v`, so code comparing `version` across apps can't assume one form.
- **The 60 touch-position `Scale` defaults stay at `1.150000` this run (the controller's ruling).** That is
  what PPSSPP loads on a fresh file: a touch position takes its line's default whenever its section is
  missing, whatever `applyDefaultIfMissing` says (`Core/ConfigSettings.cpp:117-125`), so unlike
  `SwipeSmoothing`'s literal it isn't ignored. The effective value then depends on the screen
  (`InitPadLayout`, Open), so no fixed default exists. Whether to store none instead was the user's decision.
  The final fix wave pins the `!section ||` rule with a token check. Superseded: the user chose none, and
  format 4 (`a77b49b`) stores no default for these keys (`tasks/2026-10-15-ppsspp-scanner-format-4.md`).

## Progress

- 2026-10-15 14:04 CDT: read the brief, the plan's Global Constraints and Review Focus, `docs/spec.md`,
  `docs/architecture.md`, `docs/topics/scanning.md` and Task 2's task file.
- 2026-10-15 14:04 CDT: Step 1, `uv run python -m reap.scan apps scan ppsspp`: `ppsspp v1.20.4 (fa50bb1)
  against no stored scan` / `No stored scan yet: 885 keys in 7 places. Accept to store them.`, exit 0. The
  first fetch of PPSSPP into this worktree's `var/sources` succeeded first time. No scanner problem on the
  real source, so no scanner change: the review-round guards (the flavor inside `productFlavors`, an
  unreadable enum line, an unreadable table line, a resetting struct's member with no initializer) all
  passed v1.20.4.
- 2026-10-15 14:04 CDT: the same scan accepted into a scratch data folder (not the repo), for Step 2 before
  the real accept: `ppsspp: accepted v1.20.4 (fa50bb1): 885 keys in 7 places`.
- ~2026-10-15 14:09 CDT: Step 2 compared, ruling 3 checked, and the route notes checked in the source
  (sections below). Nothing shows the scanner missing a real key.
- 2026-10-15 14:09 CDT: Step 3, `uv run python -m reap.scan apps accept ppsspp`: `ppsspp: accepted v1.20.4
  (fa50bb1): 885 keys in 7 places`, exit 0. Both files byte-identical to the scratch accept. `ppsspp.yaml`
  is the header comment, `reviewed: {"release": "v1.20.4", "commit":
  "fa50bb1976065c4f8b1b47af227d367fe9771555", "version": "v1.20.4"}` and `settings: {}`.
- 2026-10-15 14:10 CDT: Step 3's checks by eye, printed by a `python3 -I` script over the stored scan; every
  item found:
  - LF only, final LF, 905 lines; top level in the order `format`, `app`, `build`, `source`, `version`,
    `places`, `input`, `systems`, `keys`;
  - `format` 3; `build` `{"package": "org.ppsspp.ppsspp", "flavor": "normal", "target_sdk": 36}`;
    `version` `v1.20.4`; `input` `{"autodetect": "by_keycode", "modifier": null}`; `systems` `null`;
  - `data`: `at` `[{"base": "shared", "when": "path_access"}, {"base": "none", "when": "always", "sdk": [30,
    null]}]`, `moved_by` `[{"by": "picker", "kept": "grant"}, {"by": "first_run", "to": "app_external"}]`,
    marker `PSP/SYSTEM/ppsspp.ini`;
  - `ppsspp.ini` and `controls.ini` carry `"keeps_foreign": true`; `game_config` (`keys_from: ppsspp.ini`,
    `stack`) and `game_controls` (`keys_from: controls.ini`, `first`) share `PSP/SYSTEM/{game_id}_ppsspp.ini`,
    both `"scope": "game"`; the 7 places are `controls.ini`, `data`, `game_config`, `game_controls`,
    `ppsspp.ini`, `saves`, `states`;
  - exactly 4 keys carry `"secret": true`: `AchievementsToken`, `AchievementsUserName`,
    `InfrastructureUsername`, `NickName`; exactly 16 carry `"saved": false`;
  - `GraphicsBackend`: `values` 0 `OPENGL`, 2 `DIRECT3D11`, 3 `VULKAN`, `written_as` `{value} ({label})`;
    `GestureControls.Left` `SwipeSmoothing` `"default": "0.500000"`; `Control` `Custom0Mapping`
    `"default": "0x0000000000000000"`; `Recent` `FileName{n}` `"list": {"first": 0, "count": ["Recent",
    "MaxRecent"]}`; `PinnedPaths` `Path{n}` `"count": null`;
  - all 68 `controls.ini` keys are `binding` with `"per_game": true`.
- 2026-10-15 14:10 CDT: Step 4. `scan ppsspp --reviewed`: `ppsspp v1.20.4: reproduces the stored scan`,
  exit 0. `scan ppsspp`: `ppsspp v1.20.4 (fa50bb1) against the stored scan (v1.20.4)` / `No change.`, exit
  0. `scan retroarch --reviewed`: `retroarch v1.22.2: reproduces the stored scan`, exit 0. `scan esde
  --reviewed`: `esde v3.5.0: reproduces the stored scan`, exit 0.
- 2026-10-15 14:11 CDT: Step 5. `scanning.md`: PPSSPP's Starting facts row as the brief gives it. `spec.md`:
  Status names "RetroArch's, ES-DE's and PPSSPP's scanners and stored scans", paragraph re-wrapped, Updated
  2026-10-15 (`date +%F`, unchanged). `devices.md`: check 15's "how to check" cell gains the brief's sentence
  on PPSSPP's persistable grant; it was checked at `DocumentResultProxyActivity.java:52` (a tree pick takes
  `FLAG_GRANT_READ_URI_PERMISSION | FLAG_GRANT_WRITE_URI_PERMISSION`), and the research found no
  `releasePersistableUriPermission` in `android/` (`tasks/2026-10-15-ppsspp-research.md`). `writing.md`:
  "(PPSSPP's App Private Data folder)" is now "(PPSSPP's `Android/data` folder, `app_external`)". Each
  anchor replaced once, by script.
- 2026-10-15 14:11 CDT: Step 6. `uv run pytest -q` (3.13.16): 590 passed, 2 skipped; `uv run --isolated
  --python 3.11 pytest -q` (3.11.17): 590 passed, 2 skipped.
- 2026-10-15 14:14 CDT: self-review. Each new doc text is in its doc once and each old one gone (checked by
  `grep -c`); no committed file holds a scratch or home path; the counts and source lines this file states
  were re-checked by script against the stored scan and the v1.20.4 files (three line ranges corrected).
  Step 7: the two data files, the four docs and this file, added by name and committed. No scanner or test
  file changed.
- 2026-10-15 14:51 CDT: final fix wave (whole-branch review). Decisions record the controller's ruling on
  the touch `Scale` defaults and its reason (`Core/ConfigSettings.cpp:117-125`); Open is now the user's
  decision, its claim that `1.150000` "is neither the reset value nor what lands in the file" corrected, and
  the keys named as the 30 touch-position scales per orientation (the four stick-head scales are
  `1.000000`); the "23" decision cites the plan's Task 3 instead of the brief.
- 2026-10-15 16:05 CDT: format 4's fix round 1. Status, the `Scale` decision, the Portrait handoff and Open
  now say that format 4 (`a77b49b`) stores no default for the 60 touch-position `Scale` keys and for
  `DisplayLayout.Portrait`'s `DisplayOffsetY` and `ImmersiveMode`, and point to
  `tasks/2026-10-15-ppsspp-scanner-format-4.md`. What this run found and stored is kept, in the past tense.

## Comparison with the earlier data (Step 2)

`retro-emulation-scripts`' `discovered/apps/ppsspp.json`, scanned 2026-09-25 at v1.20.4 (`fa50bb1`), the
same commit as the scan: 823 `settings`. `ppsspp.ini` 751 (286 bool, 196 int, 229 float, 39 string, 1 with
no type: `General.CurrentDirectory`); `controls.ini` 72, all `string`.

The scan: 885 keys. `ppsspp.ini` 817: 731 table keys (275 bool, 163 int, 1 enum, 229 float, 38 string of
which 2 are the server lists, 24 hex, 1 path), 82 `[Log]` keys (41 bool `…Enabled`, 41 int `…Level`), and the
4 numbered keys (`Recent.MaxRecent` int; `Recent.FileName{n}`, `PinnedPaths.Path{n}`,
`PostShaderList.PostShader{n}` string). `controls.ini` 68, all `binding`.

Compared by name (`Section.Key`) with a `python3 -I` script in the session's scratch folder. The reasons
were checked in the v1.20.4 source, read from reap's cache.

| group | count | names | why |
|---|---|---|---|
| only earlier | 3 | `General.SettingsCurrentTab`, `General.DeveloperSettingsCurrentTab`, `Control.KeyMapping` | commented out: `// ConfigSetting(...)` at `Core/Config.cpp:322`, `:323`, `:975` |
| only earlier | 17 | `General.TopMost`, `General.PauseOnLostFocus`, `General.WindowX`, `General.WindowY`, `General.WindowWidth`, `General.WindowHeight`, `General.WindowSizeState`, `General.ShrinkIfWindowSmall`, `Graphics.D3D11Device`, `Graphics.RestartRequired`, `Graphics.FullScreen`, `Graphics.FullScreenMulti`, `Graphics.AppSwitchMode`, `Control.IgnoreWindowsKey`, `Control.AllowHIDInput`, `Control.AllowXInput`, `Control.AllowDInput` | compiled out on Android; the earlier project didn't evaluate `#if`. `Core/Config.cpp`: `TopMost` (`:325`), `RestartRequired` (`:738`), `IgnoreWindowsKey` (`:969`) under `defined(USING_WIN_UI)`; `PauseOnLostFocus` under `defined(USING_WIN_UI) \|\| (defined (SDL) && !defined(MOBILE_DEVICE))` (`:329`); the six window keys under `!defined(MOBILE_DEVICE)` (`:333`); `D3D11Device` under `#ifdef _WIN32` (`:711`); `FullScreen`, `FullScreenMulti` under `#ifndef MOBILE_DEVICE` (`:749`); `AppSwitchMode` under `PPSSPP_PLATFORM(IOS)` (`:754`); the three `Allow…Input` under `PPSSPP_PLATFORM(WINDOWS)` (`:1042`) |
| only earlier | 4 | `ControlMapping.Audio/Video Recording`, `ControlMapping.Toggle Fullscreen`, `ControlMapping.VR camera adjust`, `ControlMapping.VR camera reset` | `controls.ini` names compiled out on Android: `Core/KeyMap.cpp` `!defined(MOBILE_DEVICE)` (`:496`, `:504`) and `#ifdef OPENXR` (`:518`), whose `#else` gives the four `Display …` names the scan has |
| only scan | 82 | the `[Log]` keys | the earlier data had no place for them |
| only scan | 4 | `Recent.MaxRecent`, `Recent.FileName{n}`, `PinnedPaths.Path{n}`, `PostShaderList.PostShader{n}` | the numbered keys; the earlier data had no place for them |
| in both | 799 | | 95 differ in type (below) |

823 − 24 = 799 = 885 − 86.

**Types differ on 95** (counted by the script; the controller's pre-flight measured the same):

| earlier → scan | count | keys |
|---|---|---|
| `string` → `binding` | 68 | every `controls.ini` key in both |
| `int` → `hex` | 24 | the 20 `Control.Custom{0..19}Mapping` (`uint64_t`, 16 digits) and `CPU.JitDisableFlags`, `Debugger.GEWindowTabsBL`, `…BR`, `…TR` (`uint32_t`, 8 digits) |
| `bool` → `int` | 1 | `Graphics.HighQualityDepth`: its member is `int bHighQualityDepth` (`Core/Config.h:332`); the earlier data typed it from the `b` prefix |
| none → `path` | 1 | `General.CurrentDirectory` (`Path currentDirectory`, `Core/Config.h:681`) |
| `int` → `enum` | 1 | `Graphics.GraphicsBackend`, with `values` 0, 2, 3 and `written_as` |

The two server lists are `string` on both sides (not a difference): see Decisions.

**Defaults** of the 799 in both:
- 152 the same text; 277 the same value in another form: 196 bools in case (`true` vs `True`), 61 floats in
  form (`0.0` vs `0.000000`), and the 20 `Custom*Mapping` keys, which the earlier data has as `0` and the scan
  as `0x0000000000000000`.
- 89 have none on either side: the 68 `controls.ini` keys (a `binding` has no default) and the 21 keys whose
  default is a function, 20 `&Default…` callbacks and `IsVREnabled()` (`AutoFrameSkip`, `Core/Config.cpp:732`).
  The 20: `Language`, `EnableStateUndo`, `GameGridScale`, `ScreenRotation`, `UISaturation`, `UIScaleFactor`,
  `CPUCore`, `SeparateSASThread`, `GraphicsBackend`, `DepthRasterMode`, `InternalResolution`,
  `AndroidHwScale`, `VertexDecJit`, `GameVolume`, `ReverbRelativeVolume`, `AchievementVolume`,
  `GamePreviewVolume`, `ShowTouchControls`, `proAdhocServer`, `InfrastructureUsername`.
- 58 have one only in the earlier data: the touch-position `Show…` keys (see the notes below).
- 150 have one only in the scan, mostly named constants and struct values the earlier data didn't resolve:
  120 touch-position `X`/`Y` keys (`-1.000000`), the 4 32-bit `hex` keys (`0x00000000`),
  `General.CurrentDirectory` and the two server lists (`""`), and 23 `int`/`bool` keys whose default is a
  named constant (the six `Achievements…Pos`, `NotificationPos`, `RemoteISOShareType`,
  `AdhocServerRelayMode`, `ChatButtonPosition`, `ChatScreenPosition`, four `Sound` keys and eight
  `SystemParam` keys).
- 73 differ in value as text:
  - 32 floats the earlier data kept with the `f` suffix (`8.0f` vs `8.000000`), the same value;
  - 36 block-table lines with no literal, where the earlier data recorded the flag text `CfgFlag::PER_GAME`
    as the default: the 15 `DisplayLayout.*` keys × 2 and `HideStickBackground`, `LeftStickHeadScale`,
    `RightStickHeadScale` × 2. The scan has the struct's initializers;
  - `GestureControls.Left`/`Right` `SwipeSmoothing`: the earlier data took the line's `0.3f`; the scan has
    the struct's `0.5f` (`Core/Config.h:157`), which `GestureControlConfig::ResetToDefault` puts in effect;
  - `Graphics.DisplayRefreshRate`: the earlier data has the expression `g_Config.iDisplayRefreshRate`; the
    scan resolves it to `60` (`int iDisplayRefreshRate = 60;`, `Core/Config.h:276`);
  - `Graphics.HighQualityDepth` (`true` vs `1`) and `Graphics.SkipGPUReadbackMode` (`false` vs `0`): bool
    literals on `int` members, which PPSSPP writes as numbers.

## Enumerators on an `enum … {` line (the controller's ruling 3)

The scanner reads enumerators only from the lines after an enum's opening line. In the four files at
v1.20.4 (`Core/ConfigValues.h`, `Core/HLE/sceUtility.h`, `Common/Log.h`, `Common/Log/LogManager.cpp`, read
from reap's cache) there are 31 enums (27, 1, 3 and 0), and none has an enumerator after the `{` on its
opening line. So no stored default depends on that limitation.

Checked alongside, with the scanner's own `_constants`: one enum stops early. `DebugOverlay`
(`Core/ConfigValues.h:253`) stops at `#ifdef USE_PROFILER` (`:258`), so `FRAME_PROFILE`, `CONTROL`, `Audio`,
`GPU_PROFILE`, `GPU_ALLOCATOR` and `FRAMEBUFFER_LIST` aren't valued. No default names them: `DebugOverlay`'s
line has the literal `0` (`Core/Config.cpp:255`). `LogLevel`'s `= NOTICE_LEVEL` values come from `#define`s,
which the scanner reads.

## For the PPSSPP route and impl-07

- **The `PSP` folder-name rule.** `GetSysDirectory` (`Core/Util/PathUtil.cpp:48-53`) compares the memstick's
  folder name with `PSP`, ignoring case: a memstick named `PSP` holds `SYSTEM/` directly, any other holds
  `PSP/SYSTEM/`. The stored places assume the second. `settings.md` says validation refuses a `data_folder`
  named `PSP`; impl-07 builds that check.
- **Two Portrait keys whose effective default differs from the struct's.** `DisplayLayoutConfig::ResetToDefault`
  (`Core/Config.cpp:649-659`) resets to the struct, then sets `fDisplayOffsetY = 0.25f` and
  `bImmersiveMode = false` for a block whose name ends `.Portrait`, so in effect `DisplayLayout.Portrait`'s
  `DisplayOffsetY` is `0.25` and `ImmersiveMode` `false`. This run's scanner read the struct only and stored
  `0.500000` and `True`; format 4 (`a77b49b`) reads the `.Portrait` branch and stores no default for either
  (`tasks/2026-10-15-ppsspp-scanner-format-4.md`).
- **The touch-position `Show…` keys have no stored default** (58: `ShowTouchDpad`, `ShowComboKey0`, … in
  `TouchControls.Landscape` and `.Portrait`). `TouchControlConfig`'s constructor (`Core/Config.h:103-109`) sets
  `show` per member (the right stick and the 20 custom buttons `false`, the rest `true` from
  `ConfigTouchPos`), and `ResetToDefault` sets the pause key's by device type (`Core/Config.cpp:899-915`).
  The earlier data had the line constants' values. The 8 `ShowTouchCross`/`Circle`/`Square`/`Triangle` keys
  are plain members with initializers and have `True`.
- **The memstick's `path_access` alternative has no `path`.** With path access the memstick is the root of
  shared storage itself, `PSP/` beneath it; so `data`'s first `at` is `{"base": "shared", "when":
  "path_access"}`, and every other place's path under `data` starts with `PSP/`.

## Open / blocked

- Nothing open. **Decided after the run: the touch-position `Scale` keys store no default.** This was the
  user's decision; the user chose none, and format 4 (`a77b49b`) stores no default for the 60 touch-position
  `Scale` keys (`tasks/2026-10-15-ppsspp-scanner-format-4.md`). The facts behind it, as found in this run:
  this run's scanner took `x`, `y` and `scale` from the line's `defaultTouchPosShow`/`defaultTouchPosHide` (`{
  -1.0f, -1.0f, defaultControlScale, … }`, `defaultControlScale = 1.15f`, `Core/Config.cpp:867-869`).
  `TouchControlConfig` resets to its declaration on load (`Core/Config.cpp:900-901`; `applyDefaultPerSetting =
  false`, `:1297`), where `ConfigTouchPos`'s `scale = 1.0f` (`Core/ConfigValues.h:64`). But a touch position
  then takes the line's default whenever its section is missing (`Core/ConfigSettings.cpp:117-125`), so
  `1.150000` is what PPSSPP loads on a fresh file; the struct's `1.0` holds only when the section exists
  without the key. And while `x` or `y` is still `-1`, `InitPadLayout` sets `x`, `y` and `scale` from the
  screen (`UI/GamepadEmu.cpp:831-834`), so the effective value depends on the screen and no fixed default
  exists. The `X`/`Y` defaults (`-1.000000`) agree with the struct, and mean "not laid out yet". This run
  stored `1.150000` by the controller's ruling (Decisions) for the 30 touch-position `…Scale` keys per
  orientation (`DPadScale` … `comboKeyScale{n}`).
