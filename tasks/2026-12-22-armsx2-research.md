# ARMSX2 source research and design view, for the scanner plan

## Status: In progress
Started: 2026-12-22 12:58 CST · Updated: 2026-12-22 13:59 CST
The design is approved and the implementation plan is written and pre-flighted (`plans/2026-12-22-armsx2-scanner.md`). It
waits for the orchestrator's read, and for the user's word to merge `main` into this branch. Nothing is built here yet.

- **Repository:** `https://github.com/ARMSX2/ARMSX2.git` (GPL-3.0, a PCSX2 fork)
- **Tag:** `3.0.5`, lightweight, commit `c1bd6b2a6f3f5d1f204aa04a06629ce9177d1fe1` (committed 2026-12-22 08:42:51 -0800).
  GitHub release "ARMSX2 3.0.5", marked Latest, published 2026-12-22T16:53:39Z.
- **Read from:** a shallow, blob-less clone in the session scratchpad. Nothing built or run, no APK downloaded, no device.

Paths: `K/` is `platforms/android/app/src/main/java/com/armsx2/`, `N` is
`platforms/android/app/src/main/cpp/native-lib.cpp`; others are from ARMSX2's root. `reap:` is this repository.
"Inferred" marks a conclusion the source doesn't state. "Device check" marks what only a device can show.

## Goal

Read ARMSX2's source once, at its newest release, into the facts the design view and then the implementation plan are
built from. No code in this stage.

## The finding that decides the design

**`PCSX2-Android.ini` is not where ARMSX2 keeps your settings any more.** The Starting facts row (scanned 2026-09) says
"`PCSX2-Android.ini` in `Android/data`, plus private preferences; split". At `3.0.5`:

- the settings are one JSON string, `config.global`, in the private SharedPreferences file `ARMSX2`
  (`K/config/ConfigStore.kt:26-27`, `K/runtime/MainActivityRuntime.kt:2869`);
- at every game start the app resolves them and pushes them into the INI (`resolved.applyTo()`,
  `K/runtime/MainActivityRuntime.kt:1145`; `K/config/Settings.kt:979`, `:1789`). ARMSX2's own comment: the INI "holds
  whatever the last game ran with, not global choices" (`ConfigStore.kt:317-324`);
- hotkeys and controller binds were never in the INI: they are private integers in the same preferences file.

So a value adb writes into the INI is undone at the next game start for every key the app pushes, and none of reap's
settings has a key there. For reap's settings, ARMSX2 is private, like melonDS.

## A. Release and build

- **Tags:** `git ls-remote --tags` lists 6,580 lines. ARMSX2's releases are `N.N` or `N.N.N`, highest `3.0.5`. The rest
  are upstream PCSX2's `v…` tags, `nightly-YYYYMMDD` prereleases, `iOSv…` releases, and a few four-part `2.3.5.1` shapes.
- **A tag can lead its release.** The release workflow creates the tag before anything builds and leaves a draft for a
  maintainer to publish (`.github/workflows/release.yml:3-17`), so the highest tag may be a release nobody can install yet.
- **Version:** the tree names no release. Gradle's default `versionName` is a stale `2.6.1` and `versionCode` `1088`
  (`platforms/android/app/build.gradle.kts:151-152`); the build passes `-Parmsx2.versionName=<tag>`
  (`platforms/android/tools/build-release-apk.sh:86-91`). So the installed version name is the tag, `3.0.5` (inferred from
  the workflow; the APK wasn't read).
- **Build:** `:app:assembleGithubRelease`, flavor `github`, `com.armsx2` (`build.gradle.kts:42`, `:286`), target SDK 37
  (`:150`). Four APKs per release, one per minimum SDK (26, 30, 33, 35), same flavor and target.
- **Storage access:** the `github` flavor asks for `MANAGE_EXTERNAL_STORAGE` (`app/src/github/AndroidManifest.xml:19`);
  `WRITE_EXTERNAL_STORAGE` stops at SDK 28 (`app/src/main/AndroidManifest.xml:27-28`). The `play` flavor has no all-files access.

## B. Where settings live

| store | where | holds | who writes it |
|---|---|---|---|
| `shared_prefs/ARMSX2.xml` | private | `config.global` (268 fields in one JSON string), `config.game.<key>` (a game's overrides), 48 hotkeys, 25 pad binds per player, `systemDir`, `romsDirs`, `bios`, UI state | every setting changed in the app |
| `PCSX2-Android.ini` | data folder | the core's base layer | pushed from the preferences at each game start and each change; saved by `commitSettings` (`N:2595`) |
| `armsx2-settings.json` | data folder | a copy of `config.global` and the per-game sets | rewritten at each save (`ConfigStore.kt:634`); read back only when `config.global` is missing (`:648-664`) |
| `gamesettings/<serial>_<CRC>.ini` | data folder | a game's keys, over the INI (`pcsx2/VMManager.cpp:1633-1637`) | staged from the preferences before a game loads (`N:502`) |
| `achievements.ini` | data folder | the RetroAchievements sign-in token (`N:550-566`): **secret** | the sign-in |
| `armsx2_bugreport`, `hidapi`, `retroachievements_host_override`, `remoteplay` | private | bug reports, HID, a host override, remote play | their features |

- **The INI's keys, counted by script** (`scratchpad/counts.py`): `Settings.kt` pushes 252 literal section/key pairs;
  `pcsx2/Pcsx2Config.cpp` declares about 415, of which 214 are pushed. The roughly 200 left are mostly debug, dump and
  trace switches, with a few real settings (`EmuCore/SavestateCompressionType`, `Framerate/TurboScalar`).
- **The INI's writer keeps other lines' keys:** `INISettingsInterface` loads the whole file into SimpleIni and saves all
  of it (`pcsx2/INISettingsInterface.cpp:78-148`).
- **The INI is read once as input:** an install with no settings and no `armsx2-settings.json` takes its settings from the
  data folder's INI (`ConfigStore.kt:666-673`). Hotkeys and binds aren't in it.
- **First run:** the INI is created when the core starts, after setup is finished, and seeded only while empty
  (`N:568-660`). `[Folders] Bios` is overwritten at every start (`N:666-667`).
- **No key list can be complete.** Many keys are built from parts (a player prefix, a game's serial). The hotkeys and the
  pad actions are the exception: two lists of literals.
- **A sweep for new files works, with ARMSX2's accessor as a mark.** The app's source is 341 Kotlin and Java files
  (`main` and `github`). Three lower-case texts catch 80 of them: `sharedpreferences` 17, `mainactivityruntime.prefs` 69,
  `recentgamesaccess.prefs` 1, some with two. A search for any use of a `prefs` variable found no file outside the 80.
  The other source sets are not in the release (`play`, `test`, `testGithub`, `androidTest`).
  - **Corrected 2026-12-22 by the first real run:** the release's source sets hold 503 such files, since `main` also holds
    162 under `cpp/3rdparty/`, which the scratch checkout left out. One of those is marked too, SDL's sample Android
    project, so the sweep catches 81.
  - Files newly marked, by the first two texts: 10 from `2.9.7` to `3.0`, 3 from `3.0` to `3.0.4`, 0 from `3.0.4` to `3.0.5`.
  - The commit's files are 408 MB in 13,737 files (GitHub's tree listing); the 341 are 6.6 MB. `GitCache.fetch_files`
    fetches the whole commit. `git fetch --stdin` with the 341 blob ids brought exactly those in 0.8 s, 2.5 MB on disk.

## C. Hotkeys

- **Declared** in `enum class SysHotkey(prefKey, label)`, 48 entries of one shape, `MENU("pad.menu.keycode", "Menu /
  Pause")` (`K/input/ControllerMappings.kt:1104`).
- **Stored** as an Android keycode, an `int`; `0` (`KEYCODE_UNKNOWN`) is unbound, and all are unbound by default (`:1358`).
- **Chords, no shared modifier:** each hotkey has a second key, `<prefKey>.mod`, for the button held with it (`:1227`,
  `:1375`). Two buttons match in either order (`:1465-1477`). A match consumes the second button; the first has already
  reached the game (inferred from the dispatch, `MainActivityRuntime.kt:4270` on), so Select acts in the game too.
- **Capture:** hold the first button, press the second (`MainActivityRuntime.kt:3807-3842`). A trigger that sends only an
  axis is captured as L2 or R2 (`:5816-5823`), so R2 works on the RP5, whose triggers send no key.
- **In the app:** Settings > Hotkeys (`K/ui/settingshub/SettingsScreen.kt:450`), and the same list in the in-game menu.

| reap's setting | ARMSX2's hotkey | note |
|---|---|---|
| `hotkeys.menu` | Menu / Pause | |
| `hotkeys.save_state`, `hotkeys.load_state` | Quick Save State, Quick Load State | the selected slot |
| `hotkeys.fast_forward` | Fast Forward (toggle) | Fast Forward (hold) is separate |
| `hotkeys.exit` | one of four | Close Game and Close Game & Quit ask first; each has a "(no confirm)" twin |
| `hotkeys.show_fps` | Cycle Perf Stats (OSD) | steps through Full, Min, Custom, Off (`K/ui/InGameOverlay.kt:27`), not a plain on/off |

## D. Controller binds

- **Declared** in `val actions`, 25 entries (`ControllerMappings.kt:20`): 16 buttons bound by default, the Analog button
  and 8 stick directions unbound. **Stored** as `pad.map.<id>`, a keycode; player 2 under `p2.`, a game under `game.<serial>.`.
- **Default:** Cross on `BUTTON_A`, Circle `BUTTON_B`, Square `BUTTON_X`, Triangle `BUTTON_Y`. Any pad works by keycode; no
  modifier key, no face-swap setting.
- **Against reap's models** (`reap:src/reap/data/models/`): in the `xbox` arrangement the RP5 and the Nova send
  `BUTTON_A` from south, so the default is already `controls.layout: xbox`. The Thor and the Pocket DMG send `BUTTON_B` from
  south, so Cross lands east there.
- **In the app:** Settings > Controls > Button Mapping (`K/ui/settings/PadTab.kt:463`).

## E. Places

- **Data folder.** Default `getExternalFilesDir(null)`, `Android/data/com.armsx2/files` (`MainActivityRuntime.kt:2264`).
  Setup offers Internal, SD Card (that folder on the card) and Custom folder, which asks for all-files access, then opens
  Android's folder picker and takes a persistable read and write grant (`K/ui/onboarding/OnboardingScreen.kt:85-125`). The
  choice is the private key `systemDir`, a plain path (`OnboardingViewModel.kt:434`). Setup can be reopened from the drawer
  (`K/navigation/NavigationDrawer.kt:216`), and offers to copy the data across itself. The INI is a fixed file in it.
- **Memory cards (saves):** `<data>/memcards`, `mcd001.ps2` and `mcd002.ps2` by default. **Save states:** `<data>/sstates`.
- **`[Folders]` would move both, but only for the core.** `EmuFolders::LoadConfig` reads `MemoryCards` and `Savestates`
  from the INI (`pcsx2/Pcsx2Config.cpp:2668`) and nothing pushes over them. The app's own screens don't: the card manager
  reads `<data>/memcards` (`K/ui/memorycards/MemoryCardViewModel.kt:484`), the save manager `<data>/sstates`
  (`K/ui/saves/SaveCatalog.kt:102-112`), and so do the backup and the data-folder copy.
- **BIOS:** always `Android/data/com.armsx2/files/bios`, wherever the data folder is (`MainActivityRuntime.kt:370`).
  - The file used is the private key `bios`, pushed to `[Filenames] BIOS` at each start and each game (`:1093-1106`,
    `:2612-2635`). With none, the core takes the first console BIOS it finds there.
  - A BIOS is known by its contents, not its name: any file of 4 to 8 MiB that parses as one (`pcsx2/ps2/BiosTools.cpp:18-19`,
    `:450-483`). `.nvm` and `.mec` files of the same name go with it.
  - Setup's BIOS page takes a folder in the picker and **copies** every BIOS out of it (`OnboardingViewModel.kt:236`).
  - The BIOS manager lists whatever is in the folder (`K/ui/bios/BiosManagerViewModel.kt:62-88`). Whether the app reads a
    file adb put there is a device check.
- **ROM folders:** a set, each picked in Android's picker with a persistable grant, listed in the private key `romsDirs`
  (`OnboardingViewModel.kt:351`, `MainActivityRuntime.kt:217`). Subfolders are scanned. The library takes any `.iso`,
  `.chd`, `.bin`, `.gz` and so on, and calls a disc it can't identify PS2 (`K/data/library/GameLibraryRepository.kt:29`,
  `:347`), so picking the whole ROM folder would list other systems' discs.
- **Setup can't finish without a BIOS and at least one ROM folder** (`OnboardingViewModel.kt:381-386`), but it can be
  skipped: when a valid PS2 BIOS is already in the BIOS folder and the app is started with a game, `adoptPreparedSetup`
  (`MainActivityRuntime.kt:2111-2134`) marks it as set up. It is meant for a launcher that prepares the install. Whether
  the app can read a BIOS adb put there is device check 23.

## F. Ways in, other than by hand

- **Restore app data** (Settings > App) unpacks a `.zip` over the data folder and over `shared_prefs/`, whole files, then
  restarts (`K/BackupManager.kt:119`). It could carry hotkeys and binds. It replaces the whole preferences file, so reap
  would have to edit a fresh "Back up app data" zip: two trips through Android's file picker, and the zip holds
  everything private, the RetroAchievements token included.
- **Mapping profiles:** the app lists any `<data>/inputprofiles/<name>.pad.json` it finds (`ControllerMappings.kt:854`), so
  reap could write one and you would tap it once. It holds the 25 binds and stick modes, not hotkeys.
- **`armsx2-settings.json`** is read back only by an install with no settings, and holds no hotkeys or binds.
- **No intent sets a setting.** The launch extras cover PINE and the GPU driver, for one launch (`K/LaunchExtras.kt`).

## Decisions

- **Read at the tag, not `master`:** the pack installs releases.
- **Key counts by script, not by eye.** They are for sizing; no design fact rests on the approximate ones.
- **The sweep stays, with two more marks** (cross-check, 2026-12-22). The first draft dropped it, because the usual mark
  is in only 17 files. ARMSX2's one accessor makes a mark that catches the rest, and `android.Spec.markers` already takes a
  list. Every swept file is listed as unread with its reason, `ControllerMappings.kt` included, since only its two lists
  are read.
- **The ROM folder rule belongs to Dolphin's step thread** (cross-check, 2026-12-22): one pick for each enabled system.
- **The design's choices, with their reasons,** are in the design view.

## Progress

- 2026-12-22 12:58 CST: started; read the rules, the topic docs and the pattern files.
- ~2026-12-22 13:00 CST: cloned `3.0.5`; found that the INI is no longer the settings' home.
- ~2026-12-22 13:07 CST: resumed after the app was quit part way through. Nothing was lost.
- 2026-12-22 13:09 CST: research finished: hotkeys, binds, places, storage access, import routes, and each fact checked
  against reap's own schema and settings step.
- 2026-12-22 13:10 CST: a scratch prototype built the proposed stored scan from the `3.0.5` source (6 places, 124 keys)
  and ran it and the proposed mapping through `reap.appdata`: it loads at `format` 5, round-trips, and `check_mapping`
  finds no problem. The settings step wasn't run on them.
- 2026-12-22 13:11 CST: design view written; a note for the sibling threads left in the session group's notes folder, which is
  outside the repo; everything in it is in the design view too.
- 2026-12-22 13:30 CST: revised after the cross-check: the sweep stays (measured, above), the ROM folder rule goes to
  Dolphin's step thread, device checks take 19 to 24, shared-doc sentences listed below.
- 2026-12-22 13:40 CST: the user approved the design ("Approve as recommended", relayed by the orchestrator). The merge of
  `main` into this branch is left for the user's own word, as the repo's rules ask; the plan was written and run against
  an exported copy of `main` at `77bbbd1` instead.
- 2026-12-22 13:47 CST: the plan's code written and run in that copy: both suites 1236 passed, 1 skipped (1209 at the
  base) before the last test was added; `accept` stored 124 keys in 6 places, byte for byte the design's excerpt;
  `--reviewed` reproduces ARMSX2, melonDS and WatermelonDS from empty caches. Pre-flight subagent dispatched.
- 2026-12-22 13:59 CST: the pre-flight's findings fixed, and the plan replayed from its own text on a fresh export of `main`
  (`879818f`): 1213, 1248 and 1251 passed after Tasks 1, 2 and 3, 1 skipped, both Pythons at the end; ARMSX2, melonDS and
  WatermelonDS reproduce, and the stored scan is unchanged.

### The pre-flight's findings

Nothing Critical, 3 Important, 10 Minor. Tasks 1 to 3 applied and ran as written.

| # | finding | what became of it |
|---|---|---|
| 1 | The pin on the push into the INI passed with the call commented out or moved to another function | fixed: each token is looked for inside the function that pushes, and `//` comments never count; three tests |
| 2 | Setup's SD card choice wasn't mentioned | recorded in `beyond`, the Starting facts row, the design and the backlog. No second mover: `first_run` would not let reap see the choice, and would change the approved scan for nothing |
| 3 | 7 of 18 file reasons read were wrong or too narrow | fixed. The other 63 were then checked against the preference keys each file names, and 4 more widened |
| 4 | Three other spellings of the accessor passed the sweep; none is in use | two marks added; `beyond` says the rest |
| 5 | A repeated key blamed the scanner, with no line | fixed: names both lines |
| 6 | "Caught by accepting" was wrong for a renamed hotkey | the plan says what happens: Changed, stored, then the suite fails |
| 7 | The script between the workflow and the build wasn't read | read and pinned |
| 8 | Escapes in labels, a second `targetSdk`, an id suffix, a call after the bind list | each is a scanner problem now, with a test |
| 9, 10 | Shared docs that contradict ARMSX2's rows; three wordings | the sentences are below for the orchestrator; the wordings are fixed |
| 11 | Error messages that read badly | reworded |
| 12 | False alarms on harmless shapes | a trailing comment is accepted; the rest stay loud |
| 13 | Five things no test covered | five tests: the release pick, the one-go fetch, two picker pins, and the stored scan's shape |

## Open / blocked

- Waits on the orchestrator's read of the plan, and on the user's word for `git merge main` on this branch: Task 1's code
  is written against the refactored files.
- Device checks: listed in the design view.
- `docs/topics/scanning.md`'s Starting facts row for ARMSX2 is wrong at `3.0.5`; the implementation corrects it.
- Sentences for the orchestrator to write at the merge (the shared docs this thread doesn't edit):
  - `spec.md` Status: ARMSX2's scanner, stored scan and mapping are built, every setting by hand. Maintenance: no change.
  - `scanning.md`, the count above Starting facts: ARMSX2 moves from split to private (one fewer split, one more private).
  - `scanning.md`, "The cases behind it": "ARMSX2's data folder moves by Android's folder picker, kept in the grant table,
    marked by `PCSX2-Android.ini`; its BIOS folder stays in `Android/data` wherever the data folder is".
  - `writing.md`: ARMSX2 leaves the `ini` handler's list; it joins the apps with no binds file reap can write, and the apps
    whose hotkeys are by hand (Hotkeys: "ARMSX2's are private preferences, each taking one button or two").
  - `settings.md`, "An app's data folder": ARMSX2's setup offers internal storage, an SD card or a folder picked in
    Android's picker, and can be reopened.
  - `architecture.md`: `armsx2` joins the `scan/apps/` row and the sweep's users, and `tests/test_scan_armsx2.py` the "app
    source" row of the testing seams.
  - `scanning.md`, the triage table's "New or Changed" row: a label that changed may be named in a by-hand line's `where`,
    which has to follow it.
- `docs/topics/settings.md` and `scanning.md` say ARMSX1–3's data folder moves by a first-run pick. For ARMSX2 it is the
  folder picker, with a grant, and setup can be reopened. ARMSX1 and ARMSX3 weren't read.
