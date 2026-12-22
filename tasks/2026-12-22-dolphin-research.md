# Dolphin source research, for the scanner and the settings-step design

## Status: Done
Started: 2026-12-22 13:00 CST · Updated: 2026-12-22 13:34 CST Source read once at the tag the pack's page offers.
Nothing was run on a device; the device checks are in section M.

- **Repository:** `https://github.com/dolphin-emu/dolphin.git`
- **Tag:** `2609b` (annotated, tag object `847cc451c687f759f788d12f02a82e0c49252038`)
- **Commit:** `3a5b3743b18da3e8f04cbc44f20dc50fbd3a9ef3` ("ScmRevGen: Bump version to 2609b", 2026-11-07 18:39:14
  -0500)
- **Read:** a shallow, blob-less, sparse clone (`Source/Core/`, `Source/Android/`) in the session scratchpad,
  2026-12-22; nothing built or run.

Paths without a prefix are Dolphin's, under `Source/`, at `2609b`. `reap:` is this repository. "Inferred" marks a
conclusion the source doesn't state; "device check" marks what only a running device shows.

## Goal

Read Dolphin's source once, at the release reap's pack resolves, into a factual report that the design view
(`plans/2026-12-22-dolphin-scanner-design.md`) is built from. No scanner is written here.

## Decisions

- **Which tag:** the one the pack's Dolphin entry resolves to (A), not the highest tag by assumption.
- **Two research passes, then a check of what the design rests on:** two subagents (Opus 5.5) read the C++ config
  system and the Android app. I then re-read at their lines the facts marked **[re-read]**; the rest are the
  subagents' citations, not checked a second time.
- **Counting by script, not by eye:** `scan_info.py` parses every `Info<T>{{System::…}}` declaration and
  `section_types.py` counts its rows by file, section and type; `settings_enums.py` parses the Kotlin enums. They are
  in the session scratchpad, not committed. The one count made by hand is marked.

Prefixes below: `C/` is `Source/Core/`, `A/` is `Source/Android/`, `K/` is
`Source/Android/app/src/main/java/org/dolphinemu/dolphinemu/`.

## A. Release rule and version

- **Where the APK comes from** (pack v9.0.0, entry `org.dolphinemu.dolphinemu`): `overrideSource: HTML`, `url:
  https://dolphin-emu.org/download/?ref=btn`, no intermediate links, `customLinkFilterRegex:
  https:\/\/dl.dolphin-emu.org\/releases.+dolphin.+.apk`, `sortByLastLinkSegment: true`, `matchLinksOutsideATags:
  false`, `requestHeader: User-Agent: Obtainium/1.0`, `versionExtractionRegEx: /releases/.+/dolphin-(.+).apk`.
- **What the page offers (2026-12-22 12:59 CST):** with the entry's `User-Agent`, the URL redirects to
  `https://dolphin-emu.org/update/obtainium`, whose whole body is a JSON object of two links: `{"beta":
  "https://dl.dolphin-emu.org/releases/2609b/dolphin-2609b.apk", "dev":
  "https://dl.dolphin-emu.org/builds/dc/19/dolphin-master-2609-404.apk"}`. The filter takes only the `beta` link.
  - The body has no `<a>` tag, and the entry sets `matchLinksOutsideATags: false`. reap's port of Obtainium's HTML
    source reads a page with no anchors as JSON and takes the links in its strings
    (reap:`src/reap/pack/links.py:95-108`, `grab_links`), so it finds this one.
- **Page version → tag:** the link's folder is the tag: `releases/2609b/` → **`2609b`**.
- **Tags (`git ls-remote --tags`, 2026-12-22):** the release tags are `YYMM` with an optional letter for a hotfix
  (`2512`, `2603`, `2603a`, `2606`, `2606a`, `2609`, `2609a`, `2609b`), each annotated. `2609b` peels to `3a5b374`.
  Older releases use `5.0`-style tags, which a `^\d{4}[a-z]?$` pattern leaves out.
- **A release rule from git alone (proposal):** the highest tag matching `^(\d{4})([a-z]?)$`, ordered by the number
  and then the letter (`2609` < `2609a` < `2609b`). Today it agrees with the page. The page's `beta` is what the site
  calls its release channel; a tag the site hasn't published yet would lead the page by hours, as PPSSPP's can. reap's
  `highest_tag` turns every group into a number (reap:`src/reap/scan/release.py`), so the letter needs a small change
  there.
- **Version string:** `versionName` is `git describe --always --long` with the tail cut (`A/app/build.gradle.kts:45`,
  `:177-191`), so `2609b` on the tag (inferred from the regex; not read from the APK). `versionCode` counts commits
  (`:193-217`), so it can't come from a shallow tree.
  - **What the source itself holds** is `DOLPHIN_VERSION_MAJOR "2609"` and `DOLPHIN_VERSION_MINOR "2"`
    (`CMake/ScmRevGen.cmake:36-37` **[re-read]**), used only when there is no git. Read at the last eight release
    tags, the minor number is the tag's letter: 0 at `2512`, `2603`, `2606` and `2609`; 1 at `2603a`, `2606a` and
    `2609a`; 2 at `2609b`. So a scanner can read `2609b` from source, without being told the tag.

## B. The Android build and its storage access

- `applicationId` `org.dolphinemu.dolphinemu`, `minSdk` 24, **`targetSdk` 37** (`A/app/build.gradle.kts:39-41`
  **[re-read]**). No product flavors; build types `release` and `debug` (`:67-88`). One source set, `main`; modules
  `:app` and `:benchmark` (`A/settings.gradle.kts:18-19`).
- Permissions: `READ_EXTERNAL_STORAGE` and `WRITE_EXTERNAL_STORAGE`, neither with a `maxSdkVersion`; **no
  `MANAGE_EXTERNAL_STORAGE`** (`A/app/src/main/AndroidManifest.xml:25-33` **[re-read]**).
  `requestLegacyExternalStorage` and `preserveLegacyExternalStorage` are set (`:39-40` **[re-read]**); Android ignores
  the first for this target on Android 11 and later (reap:`docs/topics/install.md`, "Storage access").
- So on the target models (Android 13) Dolphin has **scoped storage**: its own folder by path, and picked folders.

## C. How settings are declared

**C++.** `const Info<T> NAME{{System::S, "Section", "Key"}, default};`, a location and a default
(`C/Common/Config/ConfigInfo.h:17-42`), in `C/Core/Config/*.cpp` and in two files outside it,
`C/Common/Logging/LogManager.cpp:26-33` and
`C/InputCommon/ControllerInterface/DualShockUDPClient/DualShockUDPClient.cpp:34-38`. 497 declarations, 495 locations
(`scan_info.py`; a grep of `System::` per file agrees):

| shape | count | example |
|---|---|---|
| one line | 299 | `C/Core/Config/MainSettings.cpp:42` |
| over two or three lines | 155 | `:43-44`, `:116-117` |
| an element of a global `std::array` | 29 | `:401-407` |
| an element of a function's `static const std::array` | 12 | `:168-181` (`SIDevice0..3`) |
| the key built with `fmt::format` | 1 | `:350-354` (`ISOPath{}`) |
| the key from a variable | 2, one of them also counted under one line | `C/Common/Logging/LogManager.cpp:170`, `:196` (`[Logs] <type>`, 58 types) |

- Defaults: 290 bool, 83 string and 75 number literals, 31 enum values or qualified constants, 6 named constants, 2
  arithmetic, 1 `static_cast`, and 9 function calls whose value only a running app has (`MAIN_CPU_CORE`, `:43-44`).
- `#if` guards: 24 declarations. On Android only `[DSP] WASAPIDevice` and `[Hacks] NoMipmapping` drop out, and
  `UseGameCovers` takes its Android default (`C/Core/Config/UISettings.cpp:11-15`): **493 locations on Android**.
- Enums are written as their number (`C/Common/StringUtil.h:161-164`), bools as `True`/`False` and read in any case, a
  `u32` as `0x%08x` (`C/Common/StringUtil.cpp:283-321`). About 20 enum types, each in a header, such as
  `EXIDeviceType` (`C/Core/HW/EXI/EXI_Device.h:24-46` **[re-read]**).

**Kotlin.** 292 enum entries in `K/features/settings/model/{Boolean,Int,Float,String}Setting.kt`, each
`NAME(Settings.FILE_X, Settings.SECTION_Y | "Section", "Key", default)`, over one or several lines, with a literal key
in all 292 (`settings_enums.py`). The file and section constants are in
`K/features/settings/model/Settings.kt:100-128`.
- 208 name a location C++ also declares. **84 don't:** 79 are the app's own screen keys (`[Android]` 14,
  `[AndroidOverlayButtons]` 65), 3 more only Kotlin reads, and 2 look like drift: `[DSP] AudioBufferSize`
  (`IntSetting.kt:35`; C++ reads `[Core] AudioBufferSize`, `C/Core/Config/MainSettings.cpp:77`) and `[Settings]
  InternalResolutionFrameDumps` (`BooleanSetting.kt:737-742`). All 84 are saved to the INI files.

## D. The files

Which file a system goes to is `system_to_ini` (`C/Core/ConfigLoaders/BaseConfigLoader.cpp:128-139` **[re-read]**),
nine INI files under `Config/` (`C/Common/CommonPaths.h:104-112`):

| file | locations on Android | what else |
|---|---|---|
| `Dolphin.ini` | 319, plus 83 Kotlin-only | the ROM folder list is here |
| `GFX.ini` | 128, plus 1 Kotlin-only | |
| `RetroAchievements.ini` | 12 | holds `Username` and `ApiToken` |
| `Logger.ini` | 4, plus `[Logs]`, one key for each of 58 types | |
| `WiimoteNew.ini` | 5 (`Source`) | the Wiimote mappings, which the input code writes |
| `DSUClient.ini` | 4 | |
| `FreeLook.ini` | 3 | |
| `GCPadNew.ini` | 0 | the GameCube pad's binds (H) |
| `GCKeyNew.ini` | 0 | keyboard binds |

Not in INI files: `SYSCONF` (11 locations, a binary file in the Wii NAND) and the 6 `Session` keys, never saved. The
input code also writes `Hotkeys.ini`, `GBA.ini` and `FreeLookController.ini`, and profiles under `Config/Profiles/`.
`scanning.md`'s "6 INI files" came from the earlier project; at this tag it is nine plus three.

**What a save keeps** (`BaseConfigLoader.cpp:179-231`, `C/Common/IniFile.cpp:319-353`, both **[re-read]**):
- Dolphin reads each file again, puts its own values over it, and saves all nine. A key or section it doesn't know
  survives; a comment in a section that has keys doesn't.
- It doesn't drop a value equal to the default, except in the input files, whose `Set` takes a default and deletes
  (`C/Common/IniFile.h:37-46` **[re-read]**).
- It writes `<file>.xxx` and renames it over the file (`C/Common/FileUtil.cpp:665-672` **[re-read]**). So a save
  always leaves a file Dolphin made, whoever made the one before it.
- Names match without case; reap's `ini` handler matches them exactly. The files hold the source's spelling, so this
  only matters for a file edited by hand.

## E. A file that isn't there, and the first run

- **Absent file:** the load fails quietly and every setting reads as its default (`IniFile.cpp:246-250`). For
  `GCPadNew.ini`, absent or empty, pad 1 gets `LoadDefaults` and pads 2 to 4 are cleared
  (`C/InputCommon/InputConfig.cpp:70-118` **[re-read]**).
- **The first launch makes all nine files,** with nobody touching the screen. When the first activity starts, the app
  reports to its analytics code (`K/utils/ActivityTracker.kt:26-29`, `K/utils/StartupHandler.kt:105-117`), whose
  constructor finds no `[Analytics] ID`, makes one and calls `Config::Save()`, whether or not analytics is on
  (`C/Core/DolphinAnalytics.cpp:61-118`; all **[re-read]**). `Dolphin.ini` holds the ID; `GCPadNew.ini` is empty. Read
  from code, not seen on a device: check 25.
- **It isn't instant.** That report waits for the first-launch setup, which first copies the app's 2,642 `Data/Sys`
  files to private storage (`K/utils/DirectoryInitialization.kt:134-164` **[re-read]**; `git ls-tree`). reap gives a
  first run 3 seconds (reap:`src/reap/settings/step.py`, `LAUNCH_WAIT`).
- **`Hotkeys.ini`, `GBA.ini` and `FreeLookController.ini`** come only when the input settings are saved
  (`A/jni/Input/MappingCommon.cpp:36-45`): on answering the analytics question, changing a setting, or leaving a game.
  That fits the earlier project's "no hotkeys file after a run (Nova)".
- **What the first run asks:** one Yes/No analytics dialog over the main screen (`K/utils/Analytics.kt:20-36`
  **[re-read]**). It asks for no folder, and the files don't wait for the answer.

## F. What a save on exit does

- **Home from the main screen** saves the nine files if a setting changed (`K/ui/main/MainActivity.kt:106-114`
  **[re-read]**; `C/Common/Config/Layer.cpp:82-89` **[re-read]**).
- **Leaving a game or a settings screen** rewrites all the input files from memory, changed or not
  (`K/activities/EmulationActivity.kt:324-327`, `K/features/settings/model/Settings.kt:52-58`).
- **A force-stop** runs none of it. So reap's gentle close, then a fresh read, then the write is the right order: a
  running Dolphin would write its own values back over reap's.

## G. Places

- **Data folder:** `/sdcard/dolphin-emu` only with legacy storage, write permission, that folder already there and the
  app's own folder empty; otherwise `Android/data/org.dolphinemu.dolphinemu/files`
  (`K/utils/DirectoryInitialization.kt:94-111`, `:299-324` **[re-read]**). On Android 13 it is always the second. No
  setting or picker moves it.
- **ROM folders:** `[General] ISOPaths` is the count and `ISOPath0`, `ISOPath1`, … the folders
  (`C/Core/Config/MainSettings.cpp:345-395` **[re-read]**).
  - On Android each is the `content://` URI of a folder picked in Android's picker, whose read grant the app keeps
    (`K/ui/main/MainPresenter.kt:228-258` **[re-read]**; the picker's launch is at `:122-132`).
  - At each scan the app **deletes entries it can't open** and saves (`K/model/GameFileCache.kt:65-81` **[re-read]**).
    So an entry reap wrote with no pick behind it would not work, and would be removed.
  - A folder is scanned one level deep unless `[General] RecursiveISOPaths` is on; it is off by default
    (`C/Core/Config/UISettings.cpp:17`).
- **GameCube saves:** slot A is a folder of save files by default, `GC/<USA|EUR|JAP>/Card A`; slot B is empty
  (`C/Core/Config/MainSettings.cpp:131-136` **[re-read]**, `:731-759`, `:851-858`). With slot A set to a memory card
  they are in `GC/MemoryCardA.<region>.raw`. `[Core] GCIFolderAPath` and `MemcardAPath` move them, by path only, so to
  nowhere outside Dolphin's own folder on Android 13. This corrects "two memory-card files".
- **Wii saves:** in the NAND, `Wii/title/…`; `[General] NANDRootPath` moves `Wii/`. The SD card image is
  `Load/WiiSD.raw` (`C/Common/CommonPaths.h:150`).
- **Save states:** `StateSaves/`; no key moves it.
- **System files:** none is needed. GameCube games start without a BIOS by default (`[Core] SkipIPL` is true,
  `MainSettings.cpp:42`; `C/Core/BootManager.cpp:188-198`). For the boot animation Dolphin looks for `IPL.bin` in
  `GC/USA`, `GC/EUR` or `GC/JAP` (`MainSettings.cpp:761-768` **[re-read]**); it checks no size and reads at most 2
  MiB. `GC/dsp_rom.bin` (8 KiB) and `GC/dsp_coef.bin` (4 KiB) serve only the low-level sound mode, off by default. A
  GBA linked to a GameCube game looks for `GBA/gba_bios.bin`.
- **Per-game files:** `GameSettings/<game id>.ini` in the user folder, layered over the app's own. They take almost
  any key, but under other section names, such as `[Video_Settings]` for `GFX.ini`'s `[Settings]`
  (`C/Core/ConfigLoaders/GameConfigLoader.cpp:83-152`).

## H. The controller

- **Nothing is mapped on a fresh install.** On Android `GCPad::LoadDefaults` sets only the rumble and an arcade coin
  switch (`C/Core/HW/GCPadEmu.cpp:190-199` **[re-read]**). Dolphin lists the pads it finds by name and maps none.
- **The binds:** `GCPadNew.ini`, sections `[GCPad1]` to `[GCPad4]`, a key for each control named `<group>/<control>`:
  `Buttons/A`, `Main Stick/Up`, `C-Stick/Left`, `D-Pad/Up`, `Triggers/L`, `Triggers/L-Analog` (`GCPadEmu.cpp:40-98`,
  `GCPadEmu.h:57-86` **[re-read]**). 72 possible keys in a section, counted by hand from the constructors.
- **The value** is an expression. A control is named between backticks, `` `Button A` ``; an unset one is empty, and
  its key is then absent from the file (`C/InputCommon/ControllerEmu/ControlGroup/ControlGroup.cpp:58-106`
  **[re-read]**). Dolphin saves an expression as it was given, so reap's text comes back unchanged.
- **Control names on Android** (`C/InputCommon/ControllerInterface/Android/Android.cpp` **[re-read]**): a key by its
  entry in `KEYCODE_NAMES` (`:95-385`): 96 `Button A`, 97 `Button B`, 99 `Button X`, 100 `Button Y`, 102 `Button L1`,
  103 `Button R1`, 104 `Button L2`, 105 `Button R2`, 108 `Start`, 109 `Select`. An axis by its source, number and
  sign, `Axis 17+` for a joystick's (`:392-426`).
- **`Device`** ties the section to one pad: `Android/<number>/<name>`. The name is Android's name for the pad, and the
  number is Android's controller number where it has one (`:656-661`; `ControllerInterface.cpp:250-271`; both
  **[re-read]**). All three must match exactly; if they don't, no bind in the section finds its control and the game
  sees no controller (`CoreDevice.cpp:206-250`, `ExpressionParser.cpp:672-687`, `GCPadEmu.cpp:139-151`, all
  **[re-read]**).
  - **The Nova's number is 1** in both arrangements, and its axes are joystick axes: `dumpsys input` in reap's own
    probe (reap:`var/probes/rp-nova-2026-10-20/raw/03-dumpsys-input.txt`, `11-retro-dumpsys-input.txt`; not
    committed). The other models weren't looked at.
- **A trigger needs two keys.** `Triggers/L` is the full press and `Triggers/L-Analog` the partial one; binding only
  the second never gives the full press (`C/InputCommon/ControllerEmu/ControlGroup/MixedTriggers.cpp:33-65`
  **[re-read]**).
- **Dolphin's own gamepad profile** (`Data/Sys/Profiles/GCPad/SDL Gamepad.ini` **[re-read]**, for desktop pads) has
  the same shape: A, B, X, Y on the pad's A, B, X, Y; Z on the right shoulder; each trigger on both its keys; and a
  round calibration for both sticks, `100.00`.
- **Without a calibration** a stick reaches full tilt at about 79% of its travel (`StickGate.cpp:141-181`, `:305-325`
  **[re-read]**; `C/Core/HW/GCPadEmu.h:54`). That is what a pad mapped in the Android app gets too.
- **What a section reap writes loses:** once `GCPadNew.ini` has a section, the built-in defaults aren't applied, so
  the rumble stays off unless `Rumble/Motor` is written.

## I. Hotkeys

**There are none on Android.** The hotkey code is compiled in and its file saved, but no Android code asks whether a
hotkey is pressed: in the Kotlin and JNI code "hotkey" appears twice, both for the save
(`A/jni/Input/MappingCommon.cpp:16`, `:43` **[re-read]**), and in C++ only the desktop app uses it (grep). The app has
no hotkey screen either. In a game, Android's Back opens the menu (save, load, exit) and a long press on Back exits
(`K/activities/EmulationActivity.kt:353-365`); the menu has no fast-forward and no FPS entry (`:472-527`).

## J. How ES-DE launches it, and which ROM folder has to be picked

All ES-DE facts are at `50e4b60`, `v3.5.0`, the commit reap's stored scan is from. All **[re-read]**.

- **Dolphin gets a document address:** `%EXTRA_AutoStartFile%=%ROMSAF%`
  (`resources/systems/android/es_systems.xml:827`), which ES-DE defines as a Storage Access Framework document URI
  (`INSTALL.md:1906`). Dolphin opens the address it is given (`K/utils/StartupHandler.kt:38-81`).
- **The pick must be the system's own folder.** ES-DE's guide: for most emulators access to the root of the ROM folder
  isn't supported, "it has to be for the specific system", `/storage/emulated/0/ROMs/n64` and not
  `/storage/emulated/0/ROMs` (`ANDROID.md:49`). MAME4droid is the exception it names. So Dolphin needs `ROMs/gc`.
- **Android's rule behind it,** from what I know of Android, not read here: a grant on a picked folder covers
  addresses under that same tree, and `ROMs` and `ROMs/gc` are different trees. I didn't read the code that builds
  ES-DE's address either. Check 28 tests both.
- **It isn't Dolphin's alone.** These standalone commands pass `%ROMSAF%` too: ARMSX2 (`es_systems.xml:1561`), PPSSPP
  (`:1596`), DuckStation (`:1619`), hakuX (`:2249`), melonDS and WatermelonDS (`:1286`, `:1288`), Flycast (eight
  systems).
- **PPSSPP needs a pick reap doesn't ask for.** ES-DE's guide says that without one made with PPSSPP's Browse button
  "you will not be able to launch any games from ES-DE" (`ANDROID.md:648`). In PPSSPP `v1.20.4` (`fa50bb1`), still its
  newest tag, Browse opens the folder picker (`UI/GameBrowser.cpp:579-584`), the app keeps read and write access to
  what was picked (`android/src/org/ppsspp/ppsspp/DocumentResultProxyActivity.java:51-52`), and it opens a launcher's
  address as given (`PpssppActivity.java:1837-1841`). reap's stored scan of PPSSPP has no `roms` place, so `plan` says
  nothing.
- **What the other designs found in their own apps:** hakuX opens the address as given and lists any disc image under
  its folders as an Xbox game (`tasks/2026-12-22-hakux-research.md`); ARMSX2 lists a disc it can't identify as PS2
  (`tasks/2026-12-22-armsx2-research.md`). Each on its own branch, not re-read here.

## K. Private storage

Four files use SharedPreferences, all the default one: `K/utils/DirectoryInitialization.kt`, `K/utils/ThemeHelper.kt`,
`K/utils/StartupHandler.kt`, `K/overlay/InputOverlay.kt`. They hold the `Sys` version, a copy of the theme, the last
session's time and the on-screen buttons' positions. No setting reap writes is there.

## L. Differences from the earlier facts

| earlier | at `2609b` |
|---|---|
| 6 INI files | 9 the config system saves, 3 more the input code saves |
| saves are two memory-card files and a Wii SD image | a folder of save files for slot A, slot B empty; Wii saves in `Wii/` |
| no hotkeys file after a run | true, and hotkeys do nothing on Android |
| a path in the config gets nothing without a pick | true, and the app removes the entry |

## M. Device checks

Numbered as they will be in `docs/topics/devices.md`.

| # | what to look at | why |
|---|---|---|
| 25 | After one launch with no tap, which files are in `Config/`, how long they took, their owner and mode | E: the nine files, and the wait |
| 26 | `ControllerNumber` of the pad in `dumpsys input` on the RP5, in both arrangements; then a game takes input | H: `Device` |
| 27 | Every control in a GameCube game, a light and a full trigger press included | H: the control names |
| 28 | With `ROMs/gc` picked, a game starts from ES-DE; then the same with only `ROMs` picked | J |
| 29 | After the pick, `ISOPaths` and `ISOPath0` in `Dolphin.ini`, and the grant in `dumpsys activity permissions` | G |
| 30 | Change a setting in Dolphin after reap wrote, close it, then `plan` and `apply` again | D: reap's keys survive, and reap can still write a file Dolphin renamed into place |
