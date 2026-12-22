# Dolphin: scanner, mapping and three settings-step changes, a design view

Written 2026-12-22 from `tasks/2026-12-22-dolphin-research.md` (Dolphin `2609b`, commit `3a5b374`), as R2 of
`plans/2026-12-22-gc-ps2-rp5.md`. For the user to decide on; no code is written. Nothing here has been seen on a
device: what depends on one is in [Device checks](#device-checks).

## What you get

On a wiped Retroid Pocket 5 with `nintendo_gamecube` enabled:

- **Controls:** `reap apply` maps the whole GameCube pad. A fresh Dolphin on Android maps nothing.
- **ROM folder:** reap creates `ROMs/gc` and lists one pick for you to make in Dolphin. Android gives reap no other way.
- **Hotkeys:** none. Dolphin on Android has no hotkeys, in its files or in its menus. In a game, Android's Back opens
  the menu (save, load, exit) and a long press on Back exits.
- **BIOS:** none needed. GameCube games start without one by default.
- **Saves and states:** they stay in Dolphin's own folder, and `plan` says where.

## What the source changed from what we thought

| we thought | the source says | so |
|---|---|---|
| the ROM folder is a list key reap adds to | each entry is a pick's `content://` address, and Dolphin deletes entries it can't open | reap reads the list to see that you picked; it never writes it |
| Dolphin never creates some files reap writes | the first launch makes all nine of its settings files, `GCPadNew.ini` empty | reap creates no file; it waits longer for the first launch |
| `binds.device` is the pad's name | it is `Android/<number>/<name>`, and all three must match or the pad is dead | a new encoder writes that form |
| picking `ROMs` is enough | ES-DE's guide says to pick the system's own folder, `ROMs/gc` | one pick for each system, for every app that picks ([decision 1](#decisions-for-you)) |

## Pieces

```
maintainer                                       on a device
──────────                                       ───────────
reap.scan.apps.dolphin (new)                     reap.settings
  named source files ──► dolphin.scan.json         encoders   dolphin_expression, dolphin_device (new)
                             dolphin.yaml ───────► wanted     A  the device key; a slot with two keys
reap.scan.release                                  places     B  reads a list of picked folders
  highest_tag takes a letter                       step       B  one ROM pick for each system
                                                              C  waits for the first run's files
```

| piece | owns |
|---|---|
| `reap.scan.apps.dolphin` | Dolphin's facts, read from named files at a tag |
| `dolphin.scan.json` | every key and place, generated |
| `dolphin.yaml` | the 22 binds, the device key, and the first-run fact |
| **A. the device key** | tying the binds to this model's pad |
| **B. ROM folders in a list** | seeing which folders you picked, and asking for the missing ones |
| **C. the first run's files** | waiting until Dolphin has made its files |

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
           sweeps: every C++ file for a Config::Info, every Kotlin file for SharedPreferences
4 compare  against the stored scan, or counts only
```

| if the next release… | the scan reports |
|---|---|
| adds, drops or renames a key | New, Gone, or Broken when the mapping writes it |
| writes a declaration in a shape the reader doesn't know, or adds a file that declares settings | a scanner problem naming the file and line |
| renames `Button A`, or changes how `Axis 17+` or `Android/1/…` is built | a scanner problem, before reap writes a name Dolphin no longer knows |
| adds a Kotlin file that uses SharedPreferences | a scanner problem naming it |

**What it leaves alone, and says so:** the Wiimote's binds, `GCKeyNew.ini`, `GBA.ini`, `FreeLookController.ini`,
`Hotkeys.ini` (nothing reads it on Android), profiles, the binary `SYSCONF`, the per-game files, and four Kotlin files
whose preferences hold only the theme, the on-screen buttons' positions and bookkeeping.

## The stored scan

Abridged, and assembled by hand from the source to show the shapes. The real file comes from the scanner. reap's
own loader and place rules accept this excerpt as it stands.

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
    "saves_gc": {"kind": "folder", "purpose": "saves", "at": [{"base": "data", "path": "GC", "when": "always"}], "moved_by": [{"by": "key", "file": "Dolphin.ini", "key": ["Core", "GCIFolderAPath"]}]},
    "saves_wii": {"kind": "folder", "purpose": "saves", "at": [{"base": "data", "path": "Wii", "when": "always"}], "moved_by": [{"by": "key", "file": "Dolphin.ini", "key": ["General", "NANDRootPath"]}]},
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
- **About 905 keys expected:** 533 from C++, 84 from Kotlin only, 288 for the pad (72 for each of 4 ports). The pad's
  72 were counted by hand.
- **Also in the file:** the other six files' places, and `bios_eur` and `bios_jap`, like `bios_usa`.
- **The two `key` movers never apply on our devices.** Dolphin can't reach your `Save Files` folder by path there, so
  reap's rule passes over them and `plan` says where the saves stay.

## The mapping

```yaml
# dolphin's mapping (docs/topics/scanning.md#the-two-files-for-each-app).
reviewed: {"release": "2609b", "commit": "3a5b3743b18da3e8f04cbc44f20dc50fbd3a9ef3", "version": "2609b"}
first_run: {asks: nothing, checked_on: "2609b"}
binds:
  file: GCPadNew.ini
  encoder: dolphin_expression
  device: {key: [GCPad1, Device], encoder: dolphin_device}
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
  binds.device  dolphin_device      -> Device             = Android/1/Xbox Wireless Controller
  each slot     dolphin_expression  -> Buttons/A          = `Button A`
                                       Triggers/L         = `Axis 17+`
                                       Triggers/L-Analog  = `Axis 17+`
  compare with GCPadNew.ini, list what differs, write
```

- **The mode comes first,** as it does today: the pad has another name in `retro`, so the right name follows the mode.
- **If the device key can't be written** (a model with no controller facts), no bind is. Binds without it do nothing.
- **The number is always written as 1.** Android numbers controllers from 1, and reap's probe of the Nova shows 1 in
  both arrangements. The RP5 is check D2.
- **A slot can name two keys.** A GameCube trigger has a light press and a full press, each with its own key.
- **Where a trigger sends both a key and an axis** (the Nova and the Pocket DMG), the axis is written, because a key
  can't be pressed halfway.

## B. ROM folders in a list

```
plan, dolphin, with nintendo_gamecube enabled
  folders wanted   for each enabled system the app runs: folders.roms / the system's folder  -> ROMs/gc
  read             ISOPaths = 0                     -> not picked
  instruction      pick /storage/emulated/0/ROMs/gc as dolphin's roms folder
apply              creates ROMs/gc, lists the pick, exits 2
you                Dolphin > add folder > ROMs/gc   -> Dolphin writes ISOPath0 = content://…ROMs%2Fgc
the next plan      ISOPath0 is ROMs/gc              -> nothing to do
```

- **Every entry of the list counts,** in any order. Folders you added yourself are left alone.
- **Adding a folder leaves nothing behind,** so there is no warning about files left in an old folder, and
  `--move-files` never touches your ROMs.
- **Still not built:** writing a folder into a list for an app that takes plain paths. Dolphin can't use it.

## C. Files the first run makes

```
apply, dolphin just installed
  launch once -> look every second for the missing files, for up to 30 s -> close gently -> read -> write
```

- **Today reap waits a fixed 3 seconds.** Dolphin's first launch copies 2,642 files before it writes any settings, so 3
  seconds may not be enough.
- **Why not create the file instead:** check 13 found that an app can't save over a file adb made in its
  `Android/data` folder. Dolphin might be an exception, because it replaces its files instead of writing into them, but
  if it makes them itself the question doesn't come up.
- **If the files still aren't there,** the outcome is today's: open Dolphin once and leave it, then run again.
- **If check D1 shows that Dolphin doesn't make `GCPadNew.ini`,** reap would create it the way it creates RetroArch's
  per-core files, after a check that Dolphin can still save. That isn't built unless D1 fails.

## Decisions for you

1. **Which ROM folder you pick: `ROMs/gc`, or `ROMs`?** ES-DE's guide says to give an emulator the system's own folder,
   and ES-DE starts Dolphin with a document address, which opens only for a folder Dolphin was given. I read that in
   its guide and its commands, not in the code that builds the address, so D4 tests it.
   **Recommended: one pick for each enabled system.** This would apply to every app that picks its ROM folder, so WatermelonDS's instruction changes from `ROMs` to
   `ROMs/nds`, and you'd pick it again. The alternative is to do it for Dolphin only.
2. **Face buttons.** reap's rule puts the console's A on the south button, B east, X west, Y north. Dolphin's own
   gamepad profile does the same, with Z on the right shoulder. The GameCube pad itself has B on the left and X on the
   right. **Recommended: reap's rule.**
3. **The pad's number: always 1, or read from the device each run?** **Recommended: always 1.** Reading it costs one
   more command in every plan, and it only matters if another controller took number 1 first.
4. **Rumble and stick calibration.** Once reap writes the pad's section, Dolphin's default rumble no longer applies, so
   rumble is off. The sticks reach full tilt at about 79% of their travel, as they do when you map them in the app.
   Writing both would undo any calibration you make yourself, on every run. **Recommended: leave both out;** you can set
   them as raw keys or in Dolphin.
5. **Analytics.** Dolphin asks Yes or No on its first start. reap could answer it in the file. **Recommended: leave the
   answer to you.**
6. **Secrets,** never printed: the achievements user name and token, the NetPlay nickname and index password, and the
   analytics ID. **Recommended: these five.**
7. **Wii.** This maps the GameCube pad only. Wii games that need a Wiimote stay unmapped, and Wii isn't in this goal.
   **Recommended: leave it for later.**

## Shared changes

For the cross-check. Everything outside `dolphin.py`, its tests, `dolphin.scan.json` and `dolphin.yaml`:

**Schemas**

| what | change | `format` bump |
|---|---|---|
| stored scan | none; every shape above exists in format 5 | **no** |
| mapping, `binds.slots` | a slot takes one key path, or a list of key paths | no; mappings have no version |
| mapping, `ENCODERS` | `dolphin_expression`, `dolphin_device` | no |

**`reap.appdata`:** `ENCODERS`, `Binds` (its slots), `Mapping.uses` and `check_mapping` (every key of a slot).

**`src/reap/settings/`**

| function | change |
|---|---|
| `encoders.HANDLERS` | two handlers. `dolphin_expression` holds Dolphin's names for the gamepad keycodes |
| `wanted._binds` | writes `binds.device`; one change for each key of a slot; no binds when the device key can't be written |
| `places._read` | for a pick kept in a list key, reads every entry and finds your folder among them |
| `step.SettingsStep._moves` | for a `roms` place moved by the picker, one wanted folder for each enabled system the app runs (`_runs`, the folder table), each recorded as `folders.roms.<system>`. An app that runs no system, such as ES-DE, keeps the root |
| `step.SettingsStep._write_files` | the first run waits for its missing files, up to 30 s, in place of `LAUNCH_WAIT` |

**No new format handler:** the `ini` handler reads and writes Dolphin's files as it is.

**`reap.scan`**

| where | change |
|---|---|
| `release.highest_tag` | a letter group in the pattern, ordered after no letter: `2609` < `2609a` < `2609b` |
| `apps/cpp.py` | a reader for a C++ enum's numbers and names |
| `apps/android.py`, `sweep` | takes its lists and a root folder as arguments, not the melonDS family's `Spec`; Dolphin's Gradle files are under `Source/Android/`. If P2 already does this, nothing is left |
| `apps/__init__.py` | `SCANNERS` gains `dolphin` |

**Docs**

| doc | change |
|---|---|
| `spec.md` | Status: Dolphin, `binds.device`; feature 14's line on picks |
| `scanning.md` | release-rules row for web pages; the `binds` row; the encoder list; the Starting facts row; the Dolphin case under Places |
| `writing.md` | Controller binds; Where a place is now (lists); Moving a place (a pick for each system); Files that don't exist yet |
| `settings.md` | Folders: which folder an app that picks is asked for |
| `architecture.md` | the module rows for `scan/apps/`, `settings/encoders.py`, `wanted.py`, `places.py`, `step.py` |
| `devices.md` | the checks below; the numbers are the orchestrator's to give |

**For the other threads**

- **Every app that picks:** the ROM-folder change reaches melonDS and WatermelonDS today, and ARMSX2, Flycast and hakuX
  if their designs use the picker. Details are in the shared notes, `r2-dolphin-rom-folder-picks.md`.
- **System files (S1):** Dolphin needs none. It looks for an optional `IPL.bin` in `GC/USA`, `GC/EUR` and `GC/JAP` under
  its data folder. The stored scan has no way to say a file is optional.

## Enforced by code, or convention

| | |
|---|---|
| every key the mapping writes exists, and a release that drops one is Broken | **enforced:** `check_mapping`, `Mapping.uses` |
| the control names reap writes are the ones Dolphin uses | **enforced per release:** the scanner checks them in source; a test checks that the encoder's table and the scanner's agree |
| no new file declares a setting unseen | **enforced:** the two sweeps |
| no binds without the device key | **enforced:** `_binds` |
| a ROM pick never moves files | **enforced:** no folder move is made for it |
| the pad is number 1 | **convention** until D2 |
| the first launch makes `GCPadNew.ini` | **convention** until D1. If it's wrong, `apply` says the file isn't there and writes nothing |
| the slots are the right ones | **convention:** decision 2 |

## Device checks

On the RP5, in the end-to-end run:

| # | check | if it fails |
|---|---|---|
| D1 | One launch with no tap makes `Config/Dolphin.ini` and `Config/GCPadNew.ini`; note how long it takes, and their owner and mode | reap creates `GCPadNew.ini` (C) |
| D2 | `dumpsys input` gives the pad `ControllerNumber: 1` in both arrangements | reap reads the number each run (decision 3) |
| D3 | In a GameCube game every control works, a light and a full trigger press included | the encoder's names or the slots are wrong |
| D4 | With `ROMs/gc` picked, a game starts from ES-DE. Then try with only `ROMs` picked | if `ROMs` alone works, decision 1 can go back to one pick |
| D5 | After the pick, the next `plan` lists nothing for the ROM folder | how reap reads the list is wrong |
| D6 | Change a setting in Dolphin, close it, then run `plan` and `apply` again: reap's keys are still there, and a write succeeds | the file route can't own Dolphin's files |

## Tasks

Sizes are relative: S is a function or two with tests, M is a module, L is the scanner.

| # | task | size | thread | after |
|---|---|---|---|---|
| 0 | Piece A: slots with two keys, the two encoders and the device key, with their docs | M | either, first | P2 |
| 1 | `highest_tag` with a letter; the enum reader; `sweep` without the `Spec` | S | scanner | P2 |
| 2 | The scanner: C++ and Kotlin keys, the pad's keys, places, sweeps, on a made-up tree | L | scanner | 1 |
| 3 | Run it at `2609b`, compare with the research, accept; the mapping; docs | M | scanner | 0, 2 |
| 4 | Piece B: reading the list, and one pick for each system | M | step | P2 |
| 5 | Piece C: waiting for the first run's files | S | step | P2 |
| 6 | Dolphin's shipped mapping planned and applied on a fake RP5 | S | whichever merges second | 3, 4, 5 |

Task 0 is separate because the mapping can't load without it, and the step thread doesn't need it. It changes
`reap.appdata`, `encoders.py` and `wanted.py`; after it, the scanner thread stays in `src/reap/scan/` and
`src/reap/data/`, and the step thread in `places.py` and `step.py`. For the docs, the scanner thread takes `scanning.md`
and the step thread `writing.md` and `settings.md`.
