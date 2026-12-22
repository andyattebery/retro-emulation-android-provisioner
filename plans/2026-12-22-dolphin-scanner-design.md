# Dolphin: scanner, mapping and three settings-step changes, a design view

Written 2026-12-22 from `tasks/2026-12-22-dolphin-research.md` (Dolphin `2609b`, commit `3a5b374`), as R2 of
`plans/2026-12-22-gc-ps2-rp5.md`. For the user to decide on; no code is written. Nothing here has been seen on a
device: what depends on one is in [Device checks](#device-checks).

Revised the same day after the orchestrator's cross-check: piece B is now one rule for every app, the device key uses
the encoder reap already has, and functions are named as they are after P2's refactor
(`claude/refactor-split-a694be`). The plan lines quoted below come from a throwaway prototype of pieces A, B and C on
that branch, run on a fake RP5. In it ARMSX2, hakuX and Flycast were stand-ins holding only a ROM folder, since their
scans are on other branches.

## What you get

On a wiped Retroid Pocket 5 with `nintendo_gamecube` enabled:

- **Controls:** `reap apply` maps the whole GameCube pad. A fresh Dolphin on Android maps nothing.
- **ROM folder:** reap creates `ROMs/gc` and lists one pick for you to make in Dolphin. Android gives reap no other
  way.
- **Hotkeys:** none. Dolphin on Android has no hotkeys, in its files or in its menus. In a game, Android's Back opens
  the menu (save, load, exit) and a long press on Back exits.
- **BIOS:** none needed. GameCube games start without one by default.
- **Saves and states:** they stay in Dolphin's own folder, and `plan` says where.

## What the source changed from what we thought

| we thought | the source says | so |
|---|---|---|
| the ROM folder is a list key reap adds to | each entry is a pick's `content://` address, and Dolphin deletes entries it can't open | reap reads the list to see that you picked; it never writes it |
| Dolphin never creates some files reap writes | the first launch makes all nine of its settings files, `GCPadNew.ini` empty | reap creates no file; it waits longer for the first launch |
| `binds.device` is the pad's name | it is `Android/<number>/<name>`, and all three must match or the pad is dead | the mapping spells that form around the name |
| picking `ROMs` is enough | ES-DE's guide says to pick the system's own folder, `ROMs/gc` | one pick for each system, for every app that isn't reached by path ([B](#b-which-rom-folder-an-app-is-asked-for)) |

## Pieces

```
maintainer                                       on a device
──────────                                       ───────────
reap.scan.apps.dolphin (new)                     reap.settings
  named source files ──► dolphin.scan.json         encoders   dolphin_expression (new)
                         dolphin.yaml ───────────► wanted     A  the device key; a slot with two keys
reap.scan.release                                            B  DuckStation's and NetherSX2's by-hand line
  highest_tag takes a letter                       scoped     B  each system's folder, for one app
reap.scan.apps.ppsspp                              moving     B  one ROM pick for each system
  its ROM folder pick, missed until now            places     B  reads a list of picked folders
                                                   step       C  waits for the first run's files
```

| piece | owns |
|---|---|
| `reap.scan.apps.dolphin` | Dolphin's facts, read from named files at a tag |
| `dolphin.scan.json` | every key and place, generated |
| `dolphin.yaml` | the 22 binds, the device key, and the first-run fact |
| **A. the device key** | tying the binds to this model's pad |
| **B. the ROM folder rule** | which folder an app is asked for, for every app; seeing which ones you picked |
| **C. the first run's files** | waiting until an app has made its files, for every app reap opens once |

## A scan, step by step

```
reap-scan apps scan dolphin
1 newest   the highest YYMM[letter] tag on GitHub                              -> 2609b (3a5b374)
2 fetch    the commit's files in one go, about 60 MiB, because step 3 sweeps
3 scan     Core/Config/*.cpp, LogManager.cpp, DualShockUDPClient.cpp -> every Config::Info on Android, with its default
           the headers of about 20 enum types                         -> each enum's numbers and names
           the four Kotlin setting enums, Settings.kt                 -> the 84 keys only the Android app declares
           GCPadEmu.cpp/.h and the control-group classes              -> the pad's keys, for 4 ports
           BaseConfigLoader.cpp, CommonPaths.h, FileUtil.cpp          -> which file each key is in, and the folders
           Android.cpp, CoreDevice.cpp                                -> the control names and the Device form, checked
           MainPresenter.kt, GameFileCache.kt, DirectoryInitialization.kt -> the pick, the list, the data folder
           app/build.gradle.kts                                       -> package and target SDK
           CMake/ScmRevGen.cmake                                      -> the version: 2609 and 2 are 2609b
           sweeps: every C++ file and header for a setting; the app's code for a setting, a hotkey, SharedPreferences
4 compare  against the stored scan, or counts only
```

| if the next release… | the scan reports |
|---|---|
| adds, drops or renames a key | New, Gone, or Broken when the mapping writes it |
| writes a declaration in a shape the reader doesn't know, or adds a file that declares settings | a scanner problem naming the file and line |
| renames `Button A`, or changes how `Axis 17+` or `Android/1/…` is built | a scanner problem, before reap writes a name Dolphin no longer knows |
| adds a Kotlin file that uses SharedPreferences | a scanner problem naming it |
| gives the Android app hotkeys, or a pad default binds | a scanner problem: the mapping says it has neither |

**The version** isn't written as `2609b` anywhere in the source. Its CMake file has `2609` and `2`, and at each of the
last eight releases the second number was the tag's letter (0 none, 1 `a`, 2 `b`). The APK takes its name from the
tag.

**What it leaves alone, and says so:** the Wiimote's binds, `GCKeyNew.ini`, `GBA.ini`, `FreeLookController.ini`,
`Hotkeys.ini` (nothing reads it on Android), profiles, the binary `SYSCONF`, the per-game files, and four Kotlin files
whose preferences hold only the theme, the on-screen buttons' positions and bookkeeping.

## The stored scan

Abridged, and assembled by hand from the source to show the shapes. The real file comes from the scanner. reap's own
loader and place rules accept this excerpt as it stands.

```json
{
  "format": 5,
  "app": "dolphin",
  "build": {"package": "org.dolphinemu.dolphinemu", "flavor": null, "target_sdk": 37},
  "source": {"repository": "https://github.com/dolphin-emu/dolphin.git", "release": "2609b", "commit": "3a5b3743b18da3e8f04cbc44f20dc50fbd3a9ef3"},
  "version": "2609b",
  "places": {
    "Dolphin.ini": {"kind": "file", "format": "ini", "keys_from": "own", "keeps_foreign": true, "at": [{"base": "data", "path": "Config/Dolphin.ini", "when": "always"}], "moved_by": []},
    "GCPadNew.ini": {"kind": "file", "format": "ini", "keys_from": "own", "keeps_foreign": true, "at": [{"base": "data", "path": "Config/GCPadNew.ini", "when": "always"}], "moved_by": []},
    "bios_usa": {"kind": "folder", "purpose": "bios", "at": [{"base": "data", "path": "GC/USA", "when": "always"}], "moved_by": [], "holds": [{"name": "IPL.bin"}]},
    "data": {"kind": "folder", "purpose": "data", "at": [{"base": "shared", "path": "dolphin-emu", "when": "path_access"}, {"base": "app_external", "when": "always"}], "moved_by": []},
    "roms": {"kind": "folder", "purpose": "roms", "at": [{"base": "none", "when": "always"}], "moved_by": [{"by": "picker", "file": "Dolphin.ini", "key": ["General", "ISOPath{n}"], "kept": "key"}]},
    "saves_gc": {"kind": "folder", "purpose": "saves", "at": [{"base": "data", "path": "GC", "when": "always"}], "moved_by": []},
    "saves_wii": {"kind": "folder", "purpose": "saves", "at": [{"base": "data", "path": "Wii", "when": "always"}], "moved_by": []},
    "states": {"kind": "folder", "purpose": "states", "at": [{"base": "data", "path": "StateSaves", "when": "always"}], "moved_by": []}
  },
  "input": {"autodetect": "none", "modifier": null},
  "systems": null,
  "keys": [
    {"file": "Dolphin.ini", "key": ["Core", "SkipIPL"], "type": "bool", "default": "True"},
    {"file": "Dolphin.ini", "key": ["General", "ISOPath{n}"], "type": "picker_uri", "default": "", "list": {"first": 0, "count": ["General", "ISOPaths"]}},
    {"file": "Dolphin.ini", "key": ["General", "RecursiveISOPaths"], "type": "bool", "default": "False"},
    {"file": "GCPadNew.ini", "key": ["GCPad1", "Buttons/A"], "type": "binding", "default": ""},
    {"file": "GCPadNew.ini", "key": ["GCPad1", "Device"], "type": "string", "default": ""}
  ]
}
```

- **Files with keys: eight.** `Dolphin.ini`, `GFX.ini`, `RetroAchievements.ini`, `Logger.ini`, `WiimoteNew.ini` (its
  five `Source` keys), `DSUClient.ini`, `FreeLook.ini` and `GCPadNew.ini`.
- **904 keys:** 532 from C++, 84 from Kotlin only, 288 for the pad (72 for each of 4 ports). The pad's
  72 were counted by hand.
- **Also in the file:** the other six files' places, and `bios_eur` and `bios_jap`, like `bios_usa`.
- **Nothing moves the saves.** Dolphin has a key for slot A's cards and one for the whole Wii NAND, but neither moves
  only the folder that is the place. So neither place has a mover, and `plan` says where the saves stay.

## The mapping

```yaml
# dolphin's mapping (docs/topics/scanning.md#the-two-files-for-each-app).
reviewed: {"release": "2609b", "commit": "3a5b3743b18da3e8f04cbc44f20dc50fbd3a9ef3", "version": "2609b"}
first_run: {asks: nothing, checked_on: "2609b"}
binds:
  file: GCPadNew.ini
  encoder: dolphin_expression
  device: {key: [GCPad1, Device], encoder: device_name, written_as: "Android/1/{name}"}
  slots:
    south: [GCPad1, Buttons/A]
    east: [GCPad1, Buttons/B]
    west: [GCPad1, Buttons/X]
    north: [GCPad1, Buttons/Y]
    r1: [GCPad1, Buttons/Z]
    start: [GCPad1, Buttons/Start]
    l2: [[GCPad1, Triggers/L], [GCPad1, Triggers/L-Analog]]
    r2: [[GCPad1, Triggers/R], [GCPad1, Triggers/R-Analog]]
    up: [GCPad1, D-Pad/Up]
    down: [GCPad1, D-Pad/Down]
    left: [GCPad1, D-Pad/Left]
    right: [GCPad1, D-Pad/Right]
    left_stick_up: [GCPad1, Main Stick/Up]
    left_stick_down: [GCPad1, Main Stick/Down]
    left_stick_left: [GCPad1, Main Stick/Left]
    left_stick_right: [GCPad1, Main Stick/Right]
    right_stick_up: [GCPad1, C-Stick/Up]
    right_stick_down: [GCPad1, C-Stick/Down]
    right_stick_left: [GCPad1, C-Stick/Left]
    right_stick_right: [GCPad1, C-Stick/Right]
settings: {}
```

Every setting in `settings.json`:

| setting | route | why |
|---|---|---|
| `device.controller_mode`, `device.storage` | none | they belong to the handheld, not to an app |
| the seven `hotkeys.*` | no line; one note, `dolphin: no hotkey keys` | nothing on Android reads a hotkey. By hand would ask for something the app can't do |
| `controls.layout` | through `binds` | Dolphin has no swap key; `nintendo` swaps the four face slots |
| `folders.roms` | a pick, from the `roms` place | Android gives access only through its picker |
| `folders.bios` | a note, from the `bios` places | reap doesn't place system files yet, and Dolphin doesn't need these |
| `folders.saves`, `folders.states` | a note saying where they stay | fixed inside Dolphin's own folder |

**No setting goes by hand,** so there are no by-hand routes to give reasons for. The ROM pick is the only thing you do
in the app, apart from answering its Yes/No question about analytics.

## A. Tying the binds to the pad

```
plan / apply, on the RP5, controller mode xbox
  the model's facts: pad "Xbox Wireless Controller"; south sends key 96; l2 sends axis 17, +
  binds.device  device_name, in "Android/1/{name}"  -> Device             = Android/1/Xbox Wireless Controller
  each slot     dolphin_expression                  -> Buttons/A          = `Button A`
                                                       Triggers/L         = `Axis 17+`
                                                       Triggers/L-Analog  = `Axis 17+`
  compare with GCPadNew.ini, list what differs, write: 23 keys
```

- **The mode comes first,** as it does today: the pad has another name in `retro`, so the right name follows the mode.
- **`device_name` stays the encoder.** Today it writes the pad's name on this model and nothing else, such as `Xbox
  Wireless Controller`, and no shipped mapping uses it. Dolphin's file needs `Android/1/` in front of the name. That
  prefix is Dolphin's own spelling, so it goes in Dolphin's mapping, as RetroArch's `nul` does, in a new optional
  field, `written_as`. My first version had a second encoder for it, `dolphin_device`, which would have left
  `device_name` with no user.
- **If the device key can't be written** (a model with no controller facts), no bind is. Binds without it do nothing.
- **The number is always written as 1.** Android numbers controllers from 1, and reap's probe of the Nova shows 1 in
  both arrangements. The RP5 is check 26.
- **A slot can name two keys.** A GameCube trigger has a light press and a full press, each with its own key.

**The rule for a trigger that sends both a key and an axis,** which only the Nova's and the Pocket DMG's do: Dolphin's
and Flycast's encoders write the axis, because a key can't be pressed halfway. `keycode` and PPSSPP's encoder go on
writing the key. It's stated once in code, a helper in `encoders.py` that both encoders call, and once in the docs, in
`scanning.md`'s list of encoders. This design builds it first; Flycast's encoder then uses it.

## B. Which ROM folder an app is asked for

One rule, for every app. This design owns it; hakuX's and ARMSX2's designs reached it too and won't build it.

> An app that gets its ROM folder from Android's picker, or by hand, is asked for one folder for each enabled system
> it runs: `folders.roms`, then the system's folder in the folder table. An app that runs no system keeps
> `folders.roms`, which covers a frontend such as ES-DE. A `folders.roms` you set for one app is used as you wrote it.

**Why:** ES-DE starts these apps with a document address (`%ROMSAF%`), and gives no access with it. Its guide says
that for most emulators the access "has to be for the specific system", `ROMs/n64` and not `ROMs` (`ANDROID.md:49`,
v3.5.0). The command ES-DE has for reap's default app passes such an address for GameCube, Wii, DS, PS1, PS2, PSP,
Xbox, Dreamcast and NAOMI. There is a second reason in three apps: at `ROMs`, ARMSX2 and hakuX list other systems'
discs as their own, and Dolphin, which doesn't look in subfolders, lists nothing.

**What `plan` prints,** with each app's system enabled:

| app | today | with the rule | what it means for you |
|---|---|---|---|
| Dolphin | nothing yet | `pick …/ROMs/gc as dolphin's roms folder`; `…/ROMs/wii` too with Wii on | |
| WatermelonDS | `pick …/ROMs as watermelonds's roms folder` | `pick …/ROMs/nds as …` | **you pick again.** It adds folders, so remove `ROMs` in its Settings > ROMs or games may show twice |
| melonDS | `pick …/ROMs as melonds's roms folder` | `pick …/ROMs/nds as …` | **you pick again,** if you use it. The new pick replaces the old one |
| DuckStation | `by hand … folders.roms = …/ROMs, in DuckStation's settings` | `by hand … folders.roms = …/ROMs/psx, in …` | listed once more, with the new folder |
| NetherSX2, if you choose it for PS2 | the same, with `…/ROMs` | the same, with `…/ROMs/ps2` | listed once more |
| PPSSPP | **nothing** | `pick …/ROMs/psp as ppsspp's roms folder` | a new instruction, below |
| ARMSX2 | nothing yet | `pick …/ROMs/ps2 as armsx2's roms folder` | |
| hakuX | nothing yet | `pick …/ROMs/xbox as hakux's roms folder` | |
| Flycast | nothing yet | two lines: `pick …/ROMs/dreamcast …` and `pick …/ROMs/naomi …` | [decision 8](#decisions-for-you) |
| ES-DE | nothing while `folders.roms` is `ROMs`, its default; else `pick` that folder | the same | |

`…` is `/storage/emulated/0`. An instruction is listed again when its text changes, so anyone who already picked
`ROMs` as told gets the new one without doing anything.

- **PPSSPP: hakuX's design is right.** Its stored scan has no ROM folder, so `plan` says nothing, while ES-DE's guide
  says that without a pick through PPSSPP's Browse button "you will not be able to launch any games"
  (`ANDROID.md:648`). The source agrees: Browse opens Android's folder picker and the app keeps the access
  (`UI/GameBrowser.cpp:579-584`, `DocumentResultProxyActivity.java:51-52`), and it opens a launcher's address as given
  (`PpssppActivity.java:1837-1841`), all at `v1.20.4`. So PPSSPP's scanner gains a `roms` place and PPSSPP is accepted
  again at the same release. `format` stays 5.
- **Flycast, with two systems,** is asked for two folders, where its design recommends one pick of `ROMs`. The cost is
  one more pick. What it buys: ES-DE can start games from both, and Flycast lists only its own discs. One pick of
  `ROMs` would, by ES-DE's guide, start neither.

**How reap knows you picked:**

- **From Android's grant table,** as today, for every app but Dolphin: a grant on exactly that folder.
- **From the list in `Dolphin.ini`** for Dolphin: any `ISOPath{n}` entry that is that folder, in any order. The list
  is what Dolphin scans, and Dolphin removes entries it has no access to, so an entry says more than a grant does.
- **Folders you added yourself are left alone,** and a pick never moves files: there is no "items left in the old
  folder" warning, and `--move-files` never touches your ROMs.

**The backlog's "set of folders" line** (WatermelonDS keeps several ROM folders, reap treats them as one) closes with
this, in a smaller form. The plan was to list every other grant as a possible ROM folder. reap doesn't need that list:
it only asks whether each folder it wants is among the picked ones.

**What settles it is device check 28:** the same game started from ES-DE with `ROMs/gc` picked, then with only `ROMs`
picked. If `ROMs` alone works, a pick of `ROMs` counts as enough, so nobody who made it is asked again, and a fresh
device is still asked for the system's folder, for the second reason above. That is one more condition where the
picked folders are compared.

**Still not built:** writing a folder into a list for an app that takes plain paths. No app in this goal needs it.

## C. Files the first run makes

```
apply, an app just installed whose first run needs no taps
  open it once -> look every second for the files reap will write, for up to 30 s -> close gently -> look again -> write
```

- **It's general.** It applies to every app reap opens once because its mapping says `first_run: {asks: nothing}` and
  one of the files reap writes isn't there. That is RetroArch today, and Dolphin.
- **Today reap waits a fixed 3 seconds.** Dolphin's first launch copies 2,642 files before it writes any settings, so
  3 seconds may not be enough. RetroArch writes `retroarch.cfg` as it starts, so its wait should get shorter.
- **The cost:** an app that writes its files only as it closes makes reap wait the full 30 seconds, once. The files
  are then found by the look after closing.
- **It closes the backlog line on `LAUNCH_WAIT`,** which asked whether 3 seconds is enough.
- **Why not create the file instead:** check 13 found that an app can't save over a file adb made in its
  `Android/data` folder. Dolphin might be an exception, because it replaces its files instead of writing into them,
  but if it makes them itself the question doesn't come up.
- **If the files still aren't there,** the outcome is today's: open the app once and leave it, then run again.
  Flycast's second stage rewords that outcome for a pad file; the two changes are in different places in the function.
- **If check 25 shows that Dolphin doesn't make `GCPadNew.ini`,** reap would create it the way it creates RetroArch's
  per-core files, after a check that Dolphin can still save. That isn't built unless check 25 fails.

## Decisions for you

1. **Is each app asked for its systems' own ROM folders, `ROMs/gc` and so on, instead of `ROMs`?** **Recommended: yes,
   for every app that picks,** as [B](#b-which-rom-folder-an-app-is-asked-for) sets out. You would pick again in
   WatermelonDS, and PPSSPP gets a pick it lacks today. I read the reason in ES-DE's guide and commands, not in the
   code that builds the address, and check 28 tests it. The alternative is one line for each app in your config, such
   as `apps: {hakux: {settings: {folders: {roms: ROMs/xbox}}}}`, which works today.
2. **Face buttons.** reap's rule puts the console's A on the south button, B east, X west, Y north. Dolphin's own
   gamepad profile does the same, with Z on the right shoulder. The GameCube pad itself has B on the left and X on the
   right. **Recommended: reap's rule.**
3. **The pad's number: always 1, or read from the device each run?** **Recommended: always 1.** Reading it costs one
   more command in every plan, and it only matters if another controller took number 1 first. The 1 is in the mapping,
   where you can see it.
4. **Rumble and stick calibration.** Once reap writes the pad's section, Dolphin's default rumble no longer applies,
   so rumble is off. The sticks reach full tilt at about 79% of their travel, as they do when you map them in the app.
   Writing both would undo any calibration you make yourself, on every run. **Recommended: leave both out;** you can
   set them in Dolphin. (Raw keys, which this first said would do too, aren't written for any app yet.)
5. **Analytics.** Dolphin asks Yes or No on its first start. reap could answer it in the file. **Recommended: leave
   the answer to you.**
6. **Secrets,** never printed: the achievements user name and token, the NetPlay nickname and index password, and the
   analytics ID. **Recommended: these five.** (A sixth since the build: the pairing keys of real
   Wii Remotes.)
7. **Wii.** This maps the GameCube pad only. Wii games that need a Wiimote stay unmapped, and Wii isn't in this goal.
   **Recommended: leave it for later.**
8. **Flycast's two systems, if you say yes to 1: two picks, or one pick of `ROMs`?** **Recommended: two,** the same
   rule as everywhere. Flycast's design recommends one, before this rule existed. One pick is quicker, but Flycast
   then lists other systems' discs, and by ES-DE's guide neither system would start from ES-DE.

## Shared changes

For the cross-check. Everything outside `dolphin.py`, its tests, `dolphin.scan.json` and `dolphin.yaml`:

**Schemas**

| what | change | `format` bump |
|---|---|---|
| stored scan | none; every shape above exists in format 5 | **no** |
| PPSSPP's stored scan | a `roms` place, accepted again at `v1.20.4` | no |
| mapping, `binds.slots` | a slot takes one key path, or a list of key paths | no; mappings have no version |
| mapping, `binds.device` | an optional `written_as`, a template over `{name}` | no |
| mapping, `ENCODERS` | `dolphin_expression` | no |

**`src/reap/appdata/mapping.py`:** `ENCODERS`, `DeviceKey`, `Binds` (its slots), `Mapping.uses` and `check_mapping`
(every key of a slot).

**`src/reap/settings/`,** named as after P2:

| function | change | piece |
|---|---|---|
| `encoders.HANDLERS` | `dolphin_expression`, with Dolphin's names for the gamepad keycodes | A |
| `encoders`, a helper beside `_signal` | the axis where a slot sends both. Flycast's encoder calls it too | A |
| `wanted._binds` | writes `binds.device`; one change for each key of a slot; no binds when the device key can't be written | A |
| `scoped`, a new function beside `_runs` | an app's enabled systems, each with its folder under a given root. S1 can call it for `BIOS/<system>` | B |
| `moving._moves` | for a `roms` place the picker moves, one wanted folder for each of those, recorded as `folders.roms.<system>` | B |
| `wanted._by_hand`, `app_wanted` | the `folders.roms` line names those folders | B |
| `places._read` | for a pick kept in a list key, finds your folder among the entries | B |
| `step.SettingsStep._work` | works the folders out once, and passes them to the two above | B |
| `step.SettingsStep._write_files`, `LAUNCH_WAIT` | the wait for the first run's files, up to 30 s | C |

`places.move`, `places._by`, `AppWork` and `_apply_app` are left alone, so S1's changes there don't meet these.

**Order:** these step changes merge first, then Flycast's stage 2 (`_write_files`' outcome, and `{controller}` in
`places._path`), then S1. The pad's name comes from one place for both Dolphin and Flycast, `arrangement.pad.name`.

**No new format handler:** the `ini` handler reads and writes Dolphin's files as it is.

**`reap.scan`**

| where | change |
|---|---|
| `release.highest_tag` | a letter group in the pattern, ordered after no letter: `2609` < `2609a` < `2609b` |
| `apps/cpp.py` | a reader for a C++ enum's numbers and names |
| `apps/ppsspp.py` | the `roms` place, from the Games tab's Browse button |
| `apps/android.py` | **nothing.** P2's `sweep` ran on Dolphin's real source as it is: it found the four files with preferences, and passed with them listed. What's missing is a test of a Gradle project in a subfolder, which Dolphin's tests add unless Flycast's come first |
| `apps/__init__.py` | `SCANNERS` gains `dolphin` |

**Backlog lines this closes when it's built:** `binds.device`, `LAUNCH_WAIT`, and WatermelonDS's set of folders.

**Docs**

| doc | change |
|---|---|
| `spec.md` | feature 14's line on picks. The Status sentence is in the task file, for the orchestrator to write at merge |
| `scanning.md` | release-rules row for web pages; the `binds` row; the encoder list, with the rule for a slot that sends both; the Starting facts rows for Dolphin and PPSSPP; the Dolphin case under Places |
| `writing.md` | Controller binds; Where a place is now (a list, and the "set of folders" paragraph); Moving a place (the ROM folder rule); Files that don't exist yet |
| `settings.md` | Folders: the ROM folder rule |
| `architecture.md` | the module rows for `scan/apps/`, `settings/encoders.py`, `wanted.py`, `places.py`, `scoped.py`, `moving.py`, `step.py` |
| `devices.md` | checks 25 to 30, below |

**For system files (S1)**

- **Dolphin needs none.** It looks for an optional `IPL.bin` in `GC/USA`, `GC/EUR` and `GC/JAP` under its data folder,
  which are the three `bios` places, so they can be a copy's target.
- **Until S1's piece merges,** `plan` says "dolphin expects its system files in …", which overstates it. An entry for
  these places with no `needs` should replace that note. The stored scan has no way to say a file is optional.

## Enforced by code, or convention

| | |
|---|---|
| every key the mapping writes exists, and a release that drops one is Broken | **enforced:** `check_mapping`, `Mapping.uses` |
| the control names reap writes are the ones Dolphin uses | **enforced per release:** the scanner checks them in source; a test checks that the encoder's table and the scanner's agree |
| no new file declares a setting unseen | **enforced:** the two sweeps |
| no binds without the device key | **enforced:** `_binds` |
| a ROM pick never moves files | **enforced:** no folder move is made for it |
| every app that picks follows the ROM folder rule | **enforced:** the rule looks at how the place moves and names no app |
| the system's own folder is the one ES-DE needs | **convention** until check 28 |
| the version is the CMake file's two numbers, read as a letter | **convention,** true at eight tags. A number above 26 is a scanner problem |
| the pad is number 1 | **convention** until check 26 |
| the first launch makes `GCPadNew.ini` | **convention** until check 25. If it's wrong, `apply` says the file isn't there and writes nothing |
| the slots are the right ones | **convention:** decision 2 |

## Device checks

On the RP5, in the end-to-end run. The numbers are their rows in `docs/topics/devices.md`. Check 28 needs ES-DE
installed, so its APK in `extra-apks/`.

| # | check | if it fails |
|---|---|---|
| 25 | One launch with no tap makes `Config/Dolphin.ini` and `Config/GCPadNew.ini`; note how long it takes, and their owner and mode | reap creates `GCPadNew.ini` (C), or the wait gets longer |
| 26 | `dumpsys input` gives the pad `ControllerNumber: 1` in both arrangements | reap reads the number each run (decision 3) |
| 27 | In a GameCube game every control works, a light and a full trigger press included | the encoder's names or the slots are wrong |
| 28 | **The ROM folder rule.** With `ROMs/gc` picked in Dolphin, a game starts from ES-DE. With only `ROMs` picked, it doesn't | a game that doesn't start with `ROMs/gc`: the reason is wrong, and the rule goes back to the user. One that starts with `ROMs` alone: a pick of `ROMs` counts as enough (B) |
| 29 | After the pick, `Dolphin.ini` has `ISOPaths = 1` and an `ISOPath0` that reap reads as `ROMs/gc` | how reap reads the list is wrong |
| 30 | Change a setting in Dolphin, close it, then run `plan` and `apply` again: reap's keys are still there, and a write succeeds | the file route can't own Dolphin's files |

Check 29 looks at the file because `plan` can't show it: reap lists a pick once, so the next `plan` is empty whether
or not you made it. Check 28 is worth trying in WatermelonDS and PPSSPP too while the RP5 is out; hakuX's design has
its own check for it.

## Tasks

Sizes are relative: S is a function or two with tests, M is a module, L is the scanner.

| # | task | size | thread | after |
|---|---|---|---|---|
| 0 | Piece A: slots with two keys, `written_as`, the new encoder and the key-or-axis helper, the device key, with their docs | M | step, first | P2 |
| 1 | Piece B: each system's folder, `_moves`, `_by_hand`, reading the list, with their docs | M | step | 0 |
| 2 | PPSSPP's `roms` place, and accepting it again | S | step | 1 |
| 3 | Piece C: waiting for the first run's files | S | step | P2 |
| 4 | `highest_tag` with a letter; the enum reader | S | scanner | P2 |
| 5 | The scanner: C++ and Kotlin keys, the pad's keys, places, the version, sweeps, on a made-up tree under `Source/Android/` | L | scanner | 4 |
| 6 | Run it at `2609b`, compare with the research, accept; the mapping; docs | M | scanner | 0, 5 |
| 7 | Dolphin's shipped mapping planned and applied on a fake RP5 | S | scanner | 1, 3, 6 |

The step thread merges first. The mapping can't load without task 0, and the scanner thread needs nothing else from it
until the last task. After task 0 the scanner thread stays in `src/reap/scan/` and `src/reap/data/`; the step thread
is in `src/reap/settings/`, apart from task 2, which touches PPSSPP's scanner and stored scan only. For the docs, the
step thread takes `writing.md` and `settings.md`; `scanning.md` is shared, the encoders and PPSSPP's row to the step
thread, the rest to the scanner thread.
