# System files: design view before the plan

Written 2026-12-22 from the case set in `tasks/2026-12-22-system-files-research.md` (41 systems; "#n" below is its row
n), and revised the same day once the ARMSX2, Dolphin, Flycast and hakuX designs were in
([what changed](#what-the-app-designs-changed)). System files are the BIOS, firmware and disk images an emulator needs
and reap never downloads. **Approved by the user on 2026-12-22, every decision as recommended.** Decision 3's fact is
known since: copy-library names the folders by system id, so reap does too, and this view says so. The implementation plan is
`plans/2026-12-22-system-files.md`, which lists what it changes from here.

## The design in short

1. You put each system's files in one folder on the device: `BIOS/<system id>/`, such as `BIOS/sony_playstation_2/`.
   copy-library fills it, or you copy them over USB.
2. For each enabled system, reap gets those files to the emulator in the one way its app allows:
   - **copy** them into the folder the app reads;
   - **pick**: list the folder for you to pick in Android's picker;
   - **ask**: tell you where in the app to bring them in, when only the app can.
3. `plan` warns when a system can't work without a file and none is there, or when a file has a size the emulator
   refuses.

It needs one new block in the mappings and one new module. It needs no change to the stored-scan format, no new
scanner and no new data file.

**Which systems this is for:** 9 of the 41 don't start a game without a system file:

| emulator | systems |
|---|---|
| RetroArch | ColecoVision, TurboGrafx-CD, Famicom Disk System, Sega CD, Saturn, Neo Geo |
| ARMSX2 | PS2 |
| Flycast | NAOMI |
| DuckStation | PS1 |

Each is read from the emulator's source, or for Neo Geo from FinalBurn Neo's docs. DuckStation's Android app has no public
source, so PS1 goes by how the desktop version behaves.

The other 32 start without one: 17 use a file if it's there, 14 use none, and in FinalBurn Neo it depends on the game.
**Xbox is one of the 14:** hakuX needs no BIOS.

## What you supply, and where

| | where you put the files | for | against |
|---|---|---|---|
| **A. On the device (recommended)** | `BIOS/<system id>/` | it's where copy-library would put them; ARMSX2 and WatermelonDS can only take files from a folder on the device; reap only reads it | the files have to be there before `apply`; until then `plan` warns |
| B. On the computer | `system-files/<system id>/` in reap's workspace, pushed by `apply` | a wiped device needs only `reap apply` | reap becomes a second tool that copies your library, and A's folder is needed anyway for the apps you pick in |

B can be added on top of A later without changing anything here: it would only fill A's folder.

**With an SD card,** copy-library puts `BIOS` and `ROMs` on the card, and nothing else. Give reap both full paths and leave
`device.storage` alone, so saves and states stay on internal storage, where RetroArch can write them:
`folders: {roms: /storage/1234-ABCD/ROMs, system_files: /storage/1234-ABCD/BIOS}`. Everything here holds for a card: reap
reads your files there, copies them to the app's folder on internal storage, and names the card's folder where you pick one.

Inside a system's folder, the files keep the names the emulator looks for (the research file lists them). Subfolders
are kept, so `BIOS/cbs_colecovision/Machines/…` stays a tree. Two systems use subfolders of their own: `BIOS/nintendo_ds/dsi/`,
because the DS and DSi sets share file names, and `BIOS/nintendo_gamecube/USA/`, `EUR/` and `JAP/`, because every region's file is
called `IPL.bin`. ARMSX2 looks only at the top of the folder you pick, so PS2's files go directly in `BIOS/sony_playstation_2/`.

## What reap does for each app

| app | systems | way | why |
|---|---|---|---|
| RetroArch | 33 | **copy** into its system folder, wherever `system_directory` says that is now | it has one system folder for every core |
| Flycast | Dreamcast, NAOMI | **copy** into its `data` folder | one folder serves both systems, and adb can write it. Picking instead would take two trips through its menus |
| Dolphin | GameCube | **copy** into `GC/USA`, `GC/EUR` or `GC/JAP` | three fixed folders. Optional, so nothing happens unless you supply a file |
| WatermelonDS, melonDS | DS | **pick**, one folder for the DS set and one for the DSi set | both take the folder only through Android's picker |
| ARMSX2 | PS2 | **ask**: pick `BIOS/sony_playstation_2` on the BIOS page of its setup | setup can't be finished without that pick, and it copies the files in itself. reap copying them too would save you nothing |
| DuckStation | PS1 | **ask**, as for all its settings | no public source. reap already lists `folders.bios` for it by hand; the line would name `BIOS/sony_playstation` instead of `BIOS` |
| hakuX, PPSSPP | Xbox, PSP | nothing | they need none |

Rules for all of them:

- **Only enabled systems, and only what you supplied.** An empty or missing system folder changes nothing.
- **Optional files are silent.** A place with no `needs` in its mapping gives no warning and no note when you supplied
  nothing. So Dolphin, whose scan has three BIOS folders and can't say they're optional, says nothing.
- **Files the app already has count.** If RetroArch's own downloader put blueMSX's folders in place, or `neogeo.zip` or
  `naomi.zip` is beside the games, there's no warning.
- **An app's own folder is made by the app.** Under `Android/data`, reap copies only into a folder that is already there.
  Flycast keeps its saves in the same `data` folder, and one that adb made first might be a folder Flycast can't save in.
  If the app hasn't run yet, reap opens it once when its first run needs no taps, and otherwise asks you to.
- **ARMSX2's line stays until it's done.** reap can see the app's BIOS folder, so it lists the pick on every run until a
  BIOS is there, and then stops.
- **melonDS's "Use custom BIOS" switch is private,** so reap can't read it. The pick is listed only when you supplied DS
  files, and its text says to turn the switch on.
- **WatermelonDS's several DSi profiles:** reap lists one pick, for `BIOS/nintendo_ds/dsi/`. Other profiles stay yours.

## Config

```yaml
settings:
  folders: {roms: ROMs, system_files: BIOS, saves: Save Files, states: Save States}
```

- `folders.bios` becomes `folders.system_files`; its default stays `BIOS`. Validation refuses the old name and says what
  it's called now.
- The subfolders are the system ids in your config (`sony_playstation_2`, `sega_cd`), as copy-library names them. They
  don't match the names under `ROMs`, which are ES-DE's.
- `apps.<app>.settings.folders.system_files` keeps working, as for every folder.

## What `plan` shows

```
  copy             retroarch      3 files /storage/emulated/0/BIOS/sega_cd -> /storage/emulated/0/RetroArch/system
  copy             flycast        1 file /storage/emulated/0/BIOS/sega_naomi -> /storage/emulated/0/Android/data/com.flycast.emulator/files/data
  pick             armsx2         pick /storage/emulated/0/BIOS/sony_playstation_2 on the BIOS page of ARMSX2's setup
  pick             watermelonds   pick /storage/emulated/0/BIOS/nintendo_ds as watermelonds's DS BIOS folder; turn on Use custom BIOS in the app
  by hand          duckstation    folders.system_files = /storage/emulated/0/BIOS/sony_playstation, in DuckStation's settings
  warning          armsx2         sony_playstation_2 needs a file of 4 to 8 MiB: none in /storage/emulated/0/BIOS/sony_playstation_2
  warning          retroarch      sega_saturn needs saturn_bios.bin, sega_101.bin or mpr-17933.bin: none in /storage/emulated/0/BIOS/sega_saturn or /storage/emulated/0/RetroArch/system
  warning          retroarch      /storage/emulated/0/BIOS/nintendo_famicom_disk_system/disksys.rom is 8208 bytes, not 8192: not copied
  note             retroarch: /storage/emulated/0/RetroArch/system/bios_CD_U.bin differs from yours in BIOS/sega_cd; reap leaves it. Delete it to have yours copied
```

A run shows either ARMSX2's pick or its warning, never both: the pick needs a BIOS to point at.

- **`copy`** is a new action, and counts as a change. The others exist today.
- **A missing or wrong file is a warning, not a failure.** The other systems carry on and the exit code doesn't change. A
  second `plan` can say "nothing to do" under a warning: reap has nothing left to do, and you do.
- **The note `<app> expects its system files in …`** stays only for a place no mapping covers yet.

## Checking a file

**Name and size, not hash.**

- **Size:** a wrong size is a real fault. Mesen refuses a Famicom Disk System BIOS that isn't 8 KiB (#16), and melonDS's
  accepted sizes are already in its stored scan. A file with a wrong size isn't copied, because reap never overwrites: the
  bad copy would then block the good one.
- **A size range, for ARMSX2.** It takes any file name and knows a BIOS by its contents, so the block can say "any name, 4
  to 8 MiB". That tells a BIOS from the small `.nvm` and `.mec` files beside it. Any other file of that size would pass,
  and ARMSX2's setup would then say it found no BIOS.
- **Hash:** libretro's `System.dat` has hashes for every file the 24 cores list, and it would still be wrong to use them.
  libretro's docs for Genesis Plus GX list a Sega CD BIOS whose hash isn't in it, and say any revision will do. A
  mismatch would flag files that work.
- **What this misses:** a file with the right name and size and the wrong contents. The game won't start, and `plan` won't
  say why.
- **Already copied?** reap compares the two files on the device byte by byte (`cmp`), so a second `plan` lists nothing.

**Where "needs" comes from:** a maintainer reads it in the emulator's source and records it with the file and line. It
can't be scanned. The core info files mark files optional per core, not per system, and libretro's docs were wrong for
two of the cores checked: Saturn is documented as optional, and the core aborts without it.

## Safety

- **Never overwrites:** a name already in the app's folder is left alone, and noted if it differs.
- **Never deletes:** your folder is only read. A copy goes to `<file>.reap-tmp` first and is then renamed, so a broken
  copy never sits under the real name. That `.reap-tmp` is the only file reap removes, as today.
- **Never moves:** `--move-files` doesn't touch system files.
- **Never downloads** system files.
- **One rule changes:** writing.md says reap "never writes a `bios` or `firmware` place". It becomes: "adds files to a
  `bios` place, never over one already there; never writes a `firmware` place".

## Schemas

**`settings.json`** (one line renamed):

```json
  "folders.system_files": {"type": "path"},
```

**A mapping's new `system_files` block.** Keyed by a place in the app's stored scan, then by system. For RetroArch there's
a core in between, because what a system needs depends on the core. The way isn't written down: `ask` in the block means
ask, a place that has no folder until you pick one means pick, and anything else means copy.

```yaml
# armsx2.yaml
system_files:
  bios:
    ask: on the BIOS page of ARMSX2's setup
    systems:
      sony_playstation_2:
        needs: [[{range: [4194304, 8388608]}]]
        source: OnboardingViewModel.kt:381-386, BiosTools.cpp:18-19 at c1bd6b2

# flycast.yaml
system_files:
  bios:
    systems:
      sega_dreamcast: {}
      sega_naomi:
        needs: [[{name: naomi.zip}, {name: naomi.7z}]]
        beside_rom: true
        source: naomi_cart.cpp:193-210, oslib.cpp:168-196 at 5aa091fd

# dolphin.yaml
system_files:
  bios_usa: {systems: {nintendo_gamecube: {from: USA}}}
  bios_eur: {systems: {nintendo_gamecube: {from: EUR}}}
  bios_jap: {systems: {nintendo_gamecube: {from: JAP}}}

# watermelonds.yaml: names and sizes are already in the stored scan's `holds`
system_files:
  bios_ds:  {also: turn on Use custom BIOS in the app, systems: {nintendo_ds: {}}}
  bios_dsi: {systems: {nintendo_ds: {from: dsi}}}

# retroarch.yaml (4 of its 11 entries)
system_files:
  bios:
    cores:
      mesen:
        nintendo_famicom_disk_system:
          needs: [[{name: disksys.rom, sizes: [8192]}, {name: FdsBios.bin, sizes: [8192]}]]
          source: Core/FdsLoader.cpp:58,156-162 at db07fcfc
      yabasanshiro:
        sega_saturn:
          needs: [[{name: saturn_bios.bin}, {name: sega_101.bin}, {name: mpr-17933.bin}]]
          source: src/libretro/libretro.c:1074-1096 at 848ad362
      fbneo:
        snk_neo_geo: {needs: [[{name: neogeo.zip}]], beside_rom: true, into: fbneo, source: "libretro.cpp:972 at 88e7f4a5"}
      neocd:
        snk_neo_geo_cd: {into: neocd}
```

| field | on | meaning | left out |
|---|---|---|---|
| `systems` or `cores` | a place | the systems that feed it, or each core's systems; exactly one of the two | |
| `ask` | a place | where in the app you bring the files in | reap copies, or lists the pick |
| `also` | a place | text added to its pick | nothing added |
| `needs` | a system | a list of lists; at least one file of each inner list must be there | the system starts without any |
| a file in `needs` | | `name`, which may be a pattern; and `sizes`, exact bytes, or `range`, the smallest and largest | no `name`: any name. No `sizes` or `range`: any size |
| `source` | a system | where `needs` was read; required with `needs` | |
| `from` | a system | the subfolder of your system's folder to use | the folder itself |
| `into` | a system | the subfolder of the place to copy into | the place itself |
| `beside_rom` | a system | the file may also be in the system's ROM folder | `false` |

RetroArch's 11 entries are six with `needs` (ColecoVision, TurboGrafx-CD, Famicom Disk System, Sega CD, Saturn, Neo
Geo), a seventh for Super Game Boy (without `SGB1.sfc` the games run as plain Game Boy games), and four for `into`
alone: FinalBurn Neo, Neo Geo CD, Commodore 64 (`vice`) and Nintendo 64 (`Mupen64plus`). A core or system with no entry
still has its folder copied. Hidden files never are.

**Unchanged:** the stored scans (`format` 5), the cores' facts (`format` 1), `folders.json` and `state.json` (a pick is
recorded as picks are now; a copy needs no record, since the device shows it).

## A run, step by step

```
settings step, for each app              (new parts marked +)
  places     where each place is now
+ feeds      mapping.system_files × the enabled systems -> each place's system folders under folders.system_files
+ list       your folder, the app's folder and, with beside_rom, the ROM folder: names and sizes
+ decide     nothing supplied  -> only check `needs`
             ask               -> an Instruction, unless the app's folder already holds what's needed
             pick              -> the Instruction places.move gives today
             copy              -> a Copy for each file that isn't there and has an accepted size
  write      keys, as today; the app's first run comes before this, and now also when a copy waits for a folder
+ copy       plan-listed files only: cp to .reap-tmp, mv onto a name that isn't there, check the size
  list       instructions, as today
```

The new parts are one module, `src/reap/settings/system_files.py`. The step calls it at two points, planning and
applying.

## Decisions for you

1. **Where you put the files.** Recommended: **A, on the device**, for the reasons in the table above.
2. **The setting's name and default.** Recommended: **`folders.system_files`, default `BIOS`**. The setting takes your
   umbrella term; the folder keeps the name reap uses today, so nothing on a device moves. The alternative default is
   `System Files`, which matches `Save Files` and `Save States`.
3. **What the subfolders are called.** Answered: by **system id**, since that is what copy-library writes
   (`tasks/2026-12-22-copy-library-facts.md` on `claude/copy-library-facts-4eea1a`), and reap follows it.
4. **Copy, for RetroArch, Flycast and Dolphin?** You framed it as "point where it's supported, copy where it isn't". None
   of these apps has a key that can name one system's folder: RetroArch has one folder for 33 systems, Flycast takes only
   picked folders, and Dolphin's are fixed. ARMSX2 has a key, and undoes it at every start. So nothing is pointed.
   Recommended: **copy**. It costs a second copy of the files; the largest set I measured, blueMSX's, is 9 MB. Flycast
   could be picked instead, at two picks for you.
5. **PS2: only tell you what to pick?** ARMSX2's setup asks for a BIOS folder whatever reap does. Recommended: **yes**.
   reap names the folder, warns if no BIOS is in it, and checks afterwards that one arrived.
6. **How a file is checked.** Recommended: **name and size, no hash.** Hashes would flag good files.
7. **A hand-kept `needs` list.** Recommended: **yes, 10 systems (RetroArch's 7, PS2, NAOMI, PS1), each with its source
   line.** Without it `plan` can't say why a Saturn game won't start. The cost: a release can make an entry wrong, and
   nothing would notice. PS1's can't be read in source, since DuckStation's Android app has none.
8. **ColecoVision's files.** blueMSX needs its `Machines` and `Databases` folders (302 files), which RetroArch's own Core
   System Files Downloader installs. In the core's repository they include the ColecoVision BIOS, so reap doesn't fetch
   them. Recommended: **`plan` says to use that downloader**, or to put the folders in `BIOS/cbs_colecovision/`.

## What the app designs changed

| thread | what it found | what changed here |
|---|---|---|
| R4 hakuX | it needs no BIOS; its scan has no `bios` place | Xbox leaves the list (9 systems, not 10), and picking single files leaves the design |
| R1 ARMSX2 | settings are private and `[Folders] Bios` is rewritten at every start; the BIOS folder is fixed; any name, 4 to 8 MiB; setup demands a pick and copies from it | the `set` line in the first version was wrong. PS2 is an instruction, `needs` gains `range`, and Task 1 is cut around it |
| R2 Dolphin | needs none; three `bios_*` places with `holds` | covered by three lines with no `needs`, which stay silent |
| R3 Flycast | one `bios` place at `<data>/data`, shared with saves; also looks beside the game | copy, not pick; `beside_rom` for NAOMI; and the rule that an app's own folder is made by the app |
| all four | no app has a usable key that names one system's folder | **pointing is gone from the design** |

## Shared changes

Names below are P2's new locations (`tasks/2026-12-22-refactor-split.md` on `claude/refactor-split-a694be`).

**Stored-scan schema: no change and no `format` bump.** Checked against the four designs' places: each is a `bios` folder
with what exists today, or absent.

**Mapping schema:** the optional `system_files` block above. Mappings have no `format`, so nothing is re-accepted.

| where | change |
|---|---|
| `appdata/mapping.py`: `_MAPPING_BLOCKS`, `load_mapping`, `Mapping` | the new block, with three new dataclasses (the block, a system's entry, a needed file) |
| `appdata/mapping.py`: `check_mapping` | the place exists and is a `bios` folder; `source` comes with `needs`; `from` and `into` stay inside their folder; a file has `sizes` or `range`, not both; a `by_hand` mapping may have the block, under a place name of its own |
| `appdata/__init__.py` | the new names |
| `appdata/scan.py`: `BiosFile`, `Place.holds` | none. A needed file gets its own class, because `holds` needs a name and takes no range |

**`src/reap/data/`:** `settings.json` and `defaults.yaml`, one line each; `system_files` blocks in `retroarch.yaml`,
`melonds.yaml`, `watermelonds.yaml`, `duckstation.yaml`, `armsx2.yaml`, `flycast.yaml` and `dolphin.yaml`. Those last
three are written by their own threads first; I add only this block, after they merge. `nethersx2.yaml` needs nothing.

**`src/reap/settings/`:**

| where | change | meets |
|---|---|---|
| `system_files.py` | new | |
| `places.AppContext`, `step._reads` | carry each BIOS place's own system folder | **Flycast's stage 2** adds the pad's name in the same two spots |
| `places._wanted` | a BIOS place's folder is its system's, not the setting's root; that's how reap sees a pick was made | **Dolphin's ROM picks**, if they change it for `roms` |
| `places.move` | the early return for system files goes, so a picked place gives its pick | |
| `places._by`, `_label` | the wording for two BIOS folders in one app, the `also` text, and the setting's new name | |
| `places.system_files`, `SYSTEM_PURPOSES` | the note stays, for places no mapping covers; the new module gives it | |
| `moving._moves` | its system-files branch is removed (four lines); BIOS places no longer pass through it | **Dolphin's ROM pick for each system** edits the same loop |
| `files.AppWork` | two fields: copies, and missing or wrong files | |
| `step._work`, `plan`, `_lines` | call the module; count and print copies and warnings; ARMSX2's pick is listed again even when it's recorded | |
| `step._apply_app` | copies after the files are written, before the instructions | |
| `step._write_files` | the first run also happens when a copy waits for the app's folder | **Dolphin's longer first-run wait** and **Flycast's "press a button" text** are both in this function |
| `wanted._by_hand` | the system-files line names each enabled system's folder | **the ROM-folder rule** does the same to the ROM line, in the same loop |

**What I need from the Dolphin step thread,** which merges first:

1. **One function for "this app's enabled systems, each with its folder under a `folders.*` value",** beside
   `scoped._runs`. The ROM-folder rule needs it for `ROMs`, and I'd call it for `BIOS`, in `_by_hand` and in the new
   module. If the user turns the rule down, I add the function.
2. **A first-run wait that takes the paths to wait for,** so I can pass a folder as well as files.

**The order** is the orchestrator's: Dolphin's step changes, then Flycast's stage 2, then this.

**`src/reap/config/validate.py`:** the message for the old `folders.bios`.

**Docs:**

| doc | change |
|---|---|
| `spec.md` | Terms (System files); feature 10's safety list; feature 12's folders; feature 14; "System files" leaves Planned. The Status sentence is in `tasks/2026-12-22-system-files-design.md`, for the orchestrator to place |
| `settings.md` | the shape, the settings table, Folders |
| `writing.md` | the step's order, the plan lines, Moving a place, a new System files section, Safety |
| `scanning.md` | the mapping's new block; the two "a later revision" remarks under Places |
| `configuration.md`, `defaults.md` | the key and its default |
| `devices.md` | checks 46 to 51 |
| `architecture.md` | the new module's row, and the changed ones |

**Tests that change:** the "expects its system files" assertions in `test_settings_places.py` and `test_settings_step.py`,
and the settings list in `test_appdata.py`. `FakeDevice` learns the listing and compare commands.

## Enforced by code, or convention

| | |
|---|---|
| never over a file already there | **enforced**: checked before the copy and by a rename onto a free name; `FakeDevice` refuses anything else |
| never deletes from your folder | **enforced**: `FakeDevice` allows removing only `.reap-tmp` |
| never makes a folder in an app's `Android/data` | **enforced**: without the folder, the copy waits for the app's first run; a test covers it |
| only what `plan` listed is copied | **enforced**, as for files and moves |
| a second `plan` lists no copies | **enforced**: it reads the device |
| `needs` names a source | **enforced**: the mapping doesn't load without one. DuckStation's says "not read: no public source" |
| `needs` is right | **convention**: a person read the source once |
| a file of BIOS size reached ARMSX2 | **enforced**: reap reads its folder |
| you did DuckStation's step | **convention** |

## Device checks

| # | check | if it fails |
|---|---|---|
| 46 | `find`, `stat` and `cmp` work over adb on the RP5 | list with `ls -l`, and compare sizes only |
| 47 | A Sega CD and a Saturn game start with files reap copied into RetroArch's system folder | the copy needs another way in |
| 48 | A NAOMI game starts with the `naomi.zip` reap copied into Flycast's `data` folder, and Flycast still saves there | Flycast's becomes a pick |
| 49 | ARMSX2's setup takes `BIOS/sony_playstation_2`, a BIOS shows up in `Android/data/com.armsx2/files/bios`, the next `plan` stops asking, and a game starts | the instruction is recorded like any other pick |
| 50 | WatermelonDS takes `BIOS/nintendo_ds` in the picker and starts a game with the custom BIOS on | the DS set stays by hand |
| 51 | Where DuckStation's BIOS setting is, and whether it takes a folder | its line names the folder and no more |

Check 13's results already show that an app can read a file adb created in its `Android/data` folder.

## Tasks

The implementation plan cuts these into nine and puts them in another order. Sizes are lines of code without tests: S is under 80, M is 80 to 200.

| # | task | size | gives |
|---|---|---|---|
| 1 | The setting's rename; the block with `systems`, `ask`, `needs` and `source`; listing your folder; the instruction and the warnings; ARMSX2's block | M | **PS2:** `plan` names the folder to pick, says if no BIOS is in it, and sees when it's done |
| 2 | Copying; `cores`, `into` and `beside_rom`; RetroArch's block | M | the 6 RetroArch systems start when you supply their files |
| 3 | Copying into an app's own folder, with its first run; Flycast's and Dolphin's blocks | S | NAOMI; Dreamcast's and GameCube's optional files |
| 4 | Picks, with `from` and `also`; WatermelonDS's and melonDS's blocks; DuckStation's line and block | S | DS's optional files; PS1's line names its folder |
| 5 | Device checks 46 to 51, on the RP5 | | |

Each task updates its docs first. ARMSX2's and Dolphin's stored scans and mappings are in `main`; Flycast's block waits for its
own.

**PS2 doesn't have to wait for this.** By its source, ARMSX2's setup asks for a BIOS folder by itself, so you can pick
`BIOS/sony_playstation_2` there today. Task 1 adds the reminder and the check.

## Not in this design

- **hakuX's three console dumps.** They only bring in saves from another console, and R4's scan leaves them out.
- **Importing the core info files or `System.dat`.** Both can be read deterministically (the research file says how).
  Neither says what a system needs, and the info files miss names the cores accept. They'd be worth adding if `plan`
  should list every optional file a core knows.
- **Writing a `string_set` value,** the open question on the backlog. Nothing here writes one, so it stays there.
- **Firmware an app installs itself** (Switch, PS3). None of the 41 systems has any.
- **The 8 systems outside the goal.**
