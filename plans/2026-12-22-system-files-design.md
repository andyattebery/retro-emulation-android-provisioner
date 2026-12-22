# System files: design view before the plan

Written 2026-12-22 from the case set in `tasks/2026-12-22-system-files-research.md` (41 systems; "#n" below is its row
n). System files are the BIOS, firmware and disk images an emulator needs and reap never downloads. ARMSX2, Dolphin,
Flycast and hakuX are being researched in parallel as R1 to R4; what depends on them says so. No code until this is
approved.

## The design in short

1. You put each system's files in one folder on the device: `BIOS/<system's folder>/`, such as `BIOS/ps2/`, next to
   `ROMs/ps2/`. copy-library can fill it, or you copy them over USB.
2. For each enabled system, reap gets those files to the emulator in the first of these ways that works:
   - **point** the app at your folder, by writing a key;
   - **pick**: list the folder for you to pick in the app;
   - **copy** the files into the folder the app fixes.
3. `plan` warns when a system can't work without a file and none is there, or when a file has a size the emulator
   refuses.

It needs one new block in the mappings and one new module. It needs no change to the stored-scan format, no new
scanner and no new data file.

**Which systems this is for:** 10 of the 41 don't start a game without a system file:

| emulator | systems |
|---|---|
| RetroArch | ColecoVision, TurboGrafx-CD, Famicom Disk System, Sega CD, Saturn, Neo Geo |
| ARMSX2 | PS2 |
| hakuX | Xbox |
| Flycast | NAOMI |
| DuckStation | PS1 |

The RetroArch six are read from each core's source or, for Neo Geo, FinalBurn Neo's docs. The other four are how the
desktop emulators behave; R1, R3 and R4 confirm three of them, and nothing public can confirm DuckStation's.

The other 31 start without one: 17 use a file if it's there, 13 use none, and in FinalBurn Neo it depends on the game.

## What you supply, and where

| | where you put the files | for | against |
|---|---|---|---|
| **A. On the device (recommended)** | `<device.storage>/BIOS/<system's folder>/` | an app can be pointed at it, so there's one copy; it's where copy-library would put them; reap only reads it | the files have to be there before `apply`; until then `plan` warns |
| B. On the computer | `system-files/<system's folder>/` in reap's workspace, pushed by `apply` | a wiped device needs only `reap apply` | reap becomes a second tool that copies your library; an app can only be pointed at a folder on the device, so A's folder is needed anyway |

B can be added on top of A later without changing anything here: it would only fill A's folder.

Inside a system's folder, the files keep the names the emulator looks for (the research file lists them). Subfolders
are kept, so `BIOS/colecovision/Machines/…` stays a tree. The one extra folder is `BIOS/nds/dsi/`, because the DS and
DSi sets use the same file names.

## What reap does for each app

A place is **pointed** or **picked** when one system feeds it. It's **copied** into when several do, or when the app
fixes it.

| app | systems | how | why |
|---|---|---|---|
| RetroArch | 33 | copy into its system folder, wherever `system_directory` says that is now | it has one system folder for every core, so it can't be pointed at one system's folder. A per-folder override could name one per system, but RetroArch ignores that override for a game in a subfolder, where multi-disc games often are |
| WatermelonDS, melonDS | DS | pick, for the DS set and the DSi set | both take the folder only through Android's picker |
| DuckStation | PS1 | an instruction, as for all its settings | no public source; reap already lists `folders.bios` for it by hand, and would name `BIOS/psx` instead of `BIOS` |
| PPSSPP | PSP | nothing | needs none |
| ARMSX2 | PS2 | **waits on R1**: point, if its BIOS folder is a key reap can write; pick, if it's a picker; copy, if it's fixed | |
| Flycast | Dreamcast, NAOMI | **waits on R3**: expected copy, as both systems share one folder | |
| Dolphin | GameCube | **waits on R2**: expected copy, keeping `USA/`, `EUR/` and `JAP/`. Optional, so nothing happens unless you supply it | |
| hakuX | Xbox | **waits on R4**: expected pick, one instruction per file | |

Rules for all of them:

- **Only enabled systems, and only what you supplied.** An empty or missing system folder changes nothing, so an app is
  never pointed away from a BIOS it already has.
- **Optional files are silent when absent.** `plan` doesn't ask for a Game Boy BIOS.
- **Files the app already has count.** If RetroArch's own downloader put blueMSX's folders in place, or `neogeo.zip` is
  beside the games in `ROMs/neogeo/`, there's no warning.
- **melonDS's "Use custom BIOS" switch is private,** so reap can't read it. The pick is listed only when you supplied DS
  files, and its text says to turn the switch on.
- **WatermelonDS's several DSi profiles:** reap lists one pick, for `BIOS/nds/dsi/`. Other profiles stay yours.

## Config

```yaml
settings:
  folders: {roms: ROMs, system_files: BIOS, saves: Save Files, states: Save States}
```

- `folders.bios` becomes `folders.system_files`; its default stays `BIOS`. Validation refuses the old name and says what
  it's called now.
- The subfolders are the names in reap's folder table (`ps2`, `segacd`, `psx`), the same as under `ROMs`.
- `apps.<app>.settings.folders.system_files` keeps working, as for every folder.

## What `plan` shows

```
  set              armsx2         PCSX2-Android.ini        Folders/Bios      'bios' -> '/storage/emulated/0/BIOS/ps2'
  copy             retroarch      3 files /storage/emulated/0/BIOS/segacd -> /storage/emulated/0/RetroArch/system
  pick             watermelonds   pick /storage/emulated/0/BIOS/nds as watermelonds's DS BIOS folder; turn on Use custom BIOS in the app
  warning          retroarch      sega_saturn needs saturn_bios.bin, sega_101.bin or mpr-17933.bin: none in /storage/emulated/0/BIOS/saturn or /storage/emulated/0/RetroArch/system
  warning          retroarch      /storage/emulated/0/BIOS/fds/disksys.rom is 8208 bytes, not 8192: not copied
  note             retroarch: /storage/emulated/0/RetroArch/system/bios_CD_U.bin differs from yours in BIOS/segacd; reap leaves it. Delete it to have yours copied
```

The ARMSX2 line is an example; its file and key are R1's to confirm.

- **`copy`** is a new action, and counts as a change. The others exist today.
- **A missing or wrong file is a warning, not a failure.** The other systems carry on and the exit code doesn't change. A
  second `plan` can say "nothing to do" under a warning: reap has nothing left to do, and you do.
- **The note `<app> expects its system files in …`** stays only for a place no mapping covers yet.

## Checking a file

**Name and size, not hash.**

- **Size:** a wrong size is a real fault. Mesen refuses a Famicom Disk System BIOS that isn't 8 KiB (#16), and melonDS's
  accepted sizes are already in its stored scan. A file with a wrong size isn't copied, because reap never overwrites: the
  bad copy would then block the good one.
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
- **Never moves by itself:** when a key changes an app's BIOS folder, the files in the old one get the same warning and
  the same `--move-files` as saves.
- **Never downloads** system files.
- **One rule changes:** writing.md says reap "never writes a `bios` or `firmware` place". It becomes: "adds files to a
  `bios` place, never over one already there; never writes a `firmware` place".

## Schemas

**`settings.json`** (one line renamed):

```json
  "folders.system_files": {"type": "path"},
```

**A mapping's new `system_files` block.** Keyed by a place in the app's stored scan, then by system. For RetroArch there's
a core in between, because what a system needs depends on the core.

```yaml
# armsx2.yaml (place name, file name and size: R1's to confirm)
system_files:
  bios:
    systems:
      sony_playstation_2: {needs: [[{name: "*.bin", sizes: [4194304]}]], source: "<file:line at commit>"}

# watermelonds.yaml: names and sizes are already in the stored scan's `holds`
system_files:
  bios_ds:  {systems: {nintendo_ds: {}}, also: turn on Use custom BIOS in the app}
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
| `also` | a place | text added to its pick | nothing added |
| `needs` | a system | a list of lists; at least one file of each inner list must be there. Each is a `name`, which may be a pattern, and optional `sizes` in bytes: the shape `holds` has | the system starts without any |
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
+ list       your folder and the app's folder: names and sizes, one adb command each
+ decide     nothing supplied -> only check `needs`
             one system, and a key or picker works here -> the KeyChange or Instruction places.move gives today
             otherwise -> a Copy for each file that isn't there and has an accepted size
  write      keys, as today
+ copy       plan-listed files only: mkdir -p, cp to .reap-tmp, mv onto a name that isn't there, check the size
  list       instructions, as today
```

The new parts are one module, `src/reap/settings/system_files.py`. `step.py` calls it at two points, planning and
applying.

## Decisions for you

1. **Where you put the files.** Recommended: **A, on the device**, for the reasons in the table above.
2. **The setting's name and default.** Recommended: **`folders.system_files`, default `BIOS`**. The setting takes your
   umbrella term; the folder keeps the name reap uses today, so nothing on a device moves. The alternative default is
   `System Files`, which matches `Save Files` and `Save States`.
3. **What the subfolders are called: does copy-library use `ps2` or `sony_playstation_2`?** A note from October says it
   stages BIOS under `BIOS/{system}`; I haven't checked which name that is. Recommended: **ES-DE's names (`ps2`)**, so
   `BIOS` and `ROMs` match. If copy-library uses the other, reap should follow it; it's a one-line difference.
4. **RetroArch: copy, or point it at a folder?** You framed it as "point where it's supported, copy where it isn't".
   RetroArch supports one folder for everything, not one per system. Recommended: **copy**. It costs a second copy of small
   files; the largest set, blueMSX's, is 9 MB.
5. **How a file is checked.** Recommended: **name and size, no hash.** Hashes would flag good files.
6. **A hand-kept `needs` list.** Recommended: **yes, 11 systems (RetroArch's 7, PS2, Xbox, NAOMI, PS1), each with
   its source line.** Without it `plan` can't say why a Saturn game won't start. The cost: a release can make an entry
   wrong, and nothing would notice. PS1's can't be read in source, since DuckStation's Android app has none.
7. **ColecoVision's files.** blueMSX needs its `Machines` and `Databases` folders (302 files), which RetroArch's own Core
   System Files Downloader installs. In the core's repository they include the ColecoVision BIOS, so reap doesn't fetch
   them. Recommended: **`plan` says to use that downloader**, or to put
   the folders in `BIOS/colecovision/`.

## Shared changes

**Stored-scan schema: no change and no `format` bump.** This holds if R1 to R4 describe their places with what exists: a
folder with purpose `bios`, or a picked `file` place with no format. If one of them needs `holds` or a purpose on a file
place, that's their bump, not this design's.

**Mapping schema:** the optional `system_files` block above. Mappings have no `format`, so nothing is re-accepted. In
`appdata.py` (which P2 is splitting into a package):

| what | change |
|---|---|
| `_MAPPING_BLOCKS`, `load_mapping`, `Mapping` | the new block, with two new dataclasses |
| `check_mapping` | the place exists and is a `bios` folder or a picked file; `source` comes with `needs`; `from` and `into` stay inside their folder; a `by_hand` mapping may have the block |
| `BiosFile` | reused for `needs`; unchanged |

**`src/reap/data/`:** `settings.json` and `defaults.yaml`, one line each; `system_files` blocks in `retroarch.yaml`,
`melonds.yaml`, `watermelonds.yaml`, `duckstation.yaml` and `nethersx2.yaml`, then in the four new apps' mappings.

**`src/reap/settings/`**, against today's code:

| function | change | could meet |
|---|---|---|
| `places.move` | the early return for system files goes; the caller passes the system's own folder | **Dolphin's list-key folders**, which change `_by`, the next function up |
| `places._by` | the pick's wording takes a place's own name (two BIOS folders, or a file) and the `also` text | **the same function.** Mine is the `picker` branch, Dolphin's is the `key` branch |
| `places.system_files`, `SYSTEM_PURPOSES` | kept, for places no mapping covers | |
| `SettingsStep._moves` | skips `bios` places a mapping covers; the new module handles them | Dolphin's list-key folders, if they change this loop |
| `SettingsStep._reads` | the folder named `system_files` no longer matches a purpose by name | |
| `SettingsStep._work`, `plan`, `_lines`, `AppWork` | carry, count and print copies and missing files | **Dolphin's created files**, if they add to `AppWork` or `_lines`. P2 is moving parts of this file |
| `SettingsStep._apply_app` | copies after the files are written, before the instructions | **Dolphin's created files**: same function, a different point in it |
| `wanted._by_hand` | the system-files line names each enabled system's folder | |
| `system_files.py` | new | |
| `files.py`, `formats.py`, `encoders.py`, `controller.py` | none | nothing. `binds.device` doesn't meet this design |

So the order in the goal's plan holds: Dolphin's step changes first, then this.

**`src/reap/config/validate.py`:** the message for the old `folders.bios`.

**Docs:**

| doc | change |
|---|---|
| `spec.md` | Status; Terms (System files); feature 10's safety list; feature 12's folders; feature 14; "System files" leaves Planned |
| `settings.md` | the shape, the settings table, Folders |
| `writing.md` | the step's order, the plan lines, Moving a place, a new System files section, Safety |
| `scanning.md` | the mapping's new block; the two "a later revision" remarks under Places |
| `configuration.md`, `defaults.md` | the key and its default |
| `devices.md` | the checks below |
| `architecture.md` | the new module's row, and the changed ones |

**Tests that change:** the "expects its system files" assertions in `test_settings_places.py` and `test_settings_step.py`,
and the settings list in `test_appdata.py`. `FakeDevice` learns the listing and compare commands.

## What waits on the app designs

| from | the question | it decides |
|---|---|---|
| R1 ARMSX2 | Is the BIOS folder a key in a file adb can write, a pick, or fixed? | point, pick or copy, and so Task 1 |
| R1 | Does it choose a BIOS by itself when the folder holds one, or must a key name the file? | if a key must, the block gains a field for it |
| R1 | Does it write beside the BIOS (upstream keeps `.nvm` files there)? Which sizes does it accept? | whether pointing it at `BIOS/ps2` is right; `sizes` |
| R2 Dolphin | Where does it look for each region's `IPL.bin`? | the copy's target |
| R3 Flycast | Which folder, and which NAOMI and Dreamcast names? Does it look beside the ROM? | `needs` and `beside_rom` |
| R4 hakuX | Is each file picked, and where is the pick kept? Does it use the disk image in place? | pick or copy. If it runs the image in place, saves would be written into your `BIOS/xbox` file |

## Enforced by code, or convention

| | |
|---|---|
| never over a file already there | **enforced**: checked before the copy and by a rename onto a free name; `FakeDevice` refuses anything else |
| never deletes from your folder | **enforced**: `FakeDevice` allows removing only `.reap-tmp` |
| only what `plan` listed is copied | **enforced**, as for files and moves |
| a second `plan` lists no copies | **enforced**: it reads the device |
| `needs` names a source | **enforced**: the mapping doesn't load without one. DuckStation's says "not read: no public source" |
| `needs` is right | **convention**: a person read the source once |
| you did a pick reap listed | **convention**, except where Android's grant table shows it (WatermelonDS, melonDS) |

## Device checks this adds

1. `find`, `stat` and `cmp` work over adb on the RP5 (Android's own tools). If not: list with `ls -l`, and compare sizes
   only.
2. A core reads a file reap copied: a Sega CD game and a Saturn game start.
3. ARMSX2 starts a game with its BIOS from `BIOS/ps2`.
4. WatermelonDS takes `BIOS/nds` in the picker and starts a game with the custom BIOS on.
5. Where DuckStation's BIOS setting is, and whether it takes a folder. That gives its instruction its exact words.
6. hakuX and Flycast each start a game, once R3 and R4 have settled how.

Check 13's results already show that an app can read a file adb created in its `Android/data` folder.

## Tasks

Sizes are lines of code without tests: S is under 80, M is 80 to 200.

| # | task | size | gives |
|---|---|---|---|
| 1 | The setting's rename; the mapping block; point and pick for a place one system feeds; ARMSX2's block | M | **PS2 on ARMSX2 starts**; WatermelonDS's picks |
| 2 | Copy into a folder the app fixes; RetroArch's block without `needs` | M | the 6 RetroArch systems start when you supply their files |
| 3 | `needs` and sizes: the missing and wrong-size warnings; RetroArch's `needs` | S | `plan` says what's missing |
| 4 | Flycast's and Dolphin's blocks | S | NAOMI, Dreamcast, GameCube |
| 5 | Picked files, for hakuX; DuckStation's and NetherSX2's instruction | S | Xbox; PS1's instruction |
| 6 | The device checks, on the RP5 | | |

If R1 finds ARMSX2's BIOS folder is fixed, the copy half of Task 2 moves into Task 1. Task 1 needs ARMSX2's stored scan
and mapping merged first. Each task updates its docs first.

## Not in this design

- **Importing the core info files or `System.dat`.** Both can be read deterministically (the research file says how).
  Neither says what a system needs, and the info files miss names the cores accept. They'd be worth adding if `plan`
  should list every optional file a core knows.
- **Writing a `string_set` value,** the open question on the backlog. Nothing here writes one, so it stays there.
- **Firmware an app installs itself** (Switch, PS3). None of the 41 systems has any.
- **The 8 systems outside the goal.**
