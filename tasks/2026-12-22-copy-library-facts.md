# copy-library's Android layout: what reap should expect

## Status: Done
Started: 2026-12-22 14:20 CST · Updated: 2026-12-23 23:28 CST
Read and answered. C1, C2, C4 and C6 are made and committed in copy-library, on the user's word. **The RP5 has a 512 GB SD card**
(the user), so R2 applies. The reap changes and C3 wait. Sections 1 to 5 describe copy-library at `f150957`, before those commits.

## Goal
Piece C1 of `plans/2026-12-22-gc-ps2-rp5.md`: what copy-library puts on an Android device today, where, and in what shape, so
reap's ROM-folder rule, its system-files design and its RetroArch per-system files agree with it. Then two lists: what
to change in reap, and what in copy-library.

## Sources
- **copy-library** at `f150957` (2026-10-12, its newest commit, clean tree). Paths below marked `CL:` are in that repo.
- **Its layouts, run:** `open_layout("android", …)` for all 49 systems, compared by script with `folders.json` and
  `defaults.yaml` (Python `-I`, nothing written there).
- **The source library's file names and sizes,** listed read only from the folders `CL:config/source_config.yaml` names.
  A copy is verbatim, so the library decides the shapes. All 42 default ROM sets were listed, and every other set
  except the `complete` ones of 18 cartridge systems. The only files opened were the 48 `.m3u` playlists of the default PS1,
  GameCube, Dreamcast and Saturn sets.
- The `system files` design is `plans/2026-12-22-system-files-design.md` on `claude/system-files-design-9f558c`; its needs
  table is `tasks/2026-12-22-system-files-research.md` there.
- No `adb` command was run and no copy was made.

## 1. The project
- **What it does:** copies BIOS files, ROMs and scraped media from the machine holding them to a card or a device, in the
  target platform's folders (`CL:docs/spec.md:3-6`). `check`, `sizes`, `leftovers`, `clean` and `presets` surround
  `copy` (`:13-22`). It never deletes (`:233-241`), and does not install or configure emulators (`:501`).
- **Built:** all of it, Android over adb included (`f150957`). Its record says a real run on a Nova with a card copied and
  verified ROMs, BIOS and media for one system, and lists what no real run has covered: a device with no card,
  `esde_dir: sd`, media that doesn't fit, wireless debugging (its git-ignored `tasks/2026-10-12-adb-transport.md:134-157`).
- **Planned:** nothing written down. No open item in its docs or task files concerns Android beyond that list.
- **Python** `>=3.12` (`CL:pyproject.toml:10`). **No git remote, not published** (`git remote -v` is empty). Unchanged since
  reap's impl-09 decision 3.
- **Run as** `uv run copy-library copy android / <selector> --adb`, or from a card in a reader as `copy android /Volumes/<card>
  <selector>` (`CL:README.md:50-58,102-112`). `--adb` streams tar through the computer into the device's own tar
  (`CL:src/library/transport.py:412-420`). No MTP.

## 2. The layout
`CL:layouts/android.json:2-5` is ES-DE's layout with one difference, `"default_bios_dir": "{dst}/BIOS/{system}"`.

**The root is the SD card when there is one.** Over adb, ROMs and BIOS go to `/storage/<volume id>`, or to
`/storage/emulated/0` when the device has no card (`CL:docs/spec.md:93-100`, `CL:src/library/storages.py:49-59`,
`transport.py:303-319`). That is fixed: no option puts them on internal storage while a card is in.

| kind | goes to | rule |
|---|---|---|
| ROMs | `<card or internal>/ROMs/<ES-DE folder>/` | `CL:layouts/esde.json:18` |
| BIOS, system files | `<card or internal>/BIOS/<system id>/` | `CL:layouts/android.json:3`; `{system}` is the id (`CL:src/library/layouts.py:87-88`) |
| scraped media | `<internal>/ES-DE/downloaded_media/<ES-DE folder>/`, or the card's with `esde_dir: sd` | `esde.json:5`, `CL:config/android.yaml:8` |
| saves, states, gamelists, configs | nothing | the plan has three phases, bios, roms, media (`CL:src/library/copy_plan.py:19`) |

**ROM folders: no differences.** 49 systems on each side, the same ids, and every folder equals `folders.json`'s. Both come
from ES-DE v3.5.0 at `50e4b60` (`esde.json:14-16`, `folders.json:3`).

**ROMs it has no source for** (`source_config.yaml:259-273`; the three folders it calls empty still are): Xbox, NAOMI,
Pokémon Mini and Virtual Boy, of reap's 41; and Xbox 360, PS3 and Vita. The other 37 of the 41 have a set.

### System files
**Decision 3's answer: by system id.** `BIOS/sony_playstation_2/`, not `BIOS/ps2/`. Its ids are reap's, all 49.

- 25 systems have a BIOS source (`source_config.yaml:43-70`), 19 of them in reap's 41. The rest get no folder.
- Nothing goes inside an emulator's own folder: "each emulator's BIOS has to be copied out of the tree into that
  emulator's own directory" (`CL:docs/layouts.md:113-117`). That is the step reap's design adds.
- It doesn't know files, only folders: each system's source folder is copied whole, subfolders included
  (`copy_plan.py:106-117`). What the folders hold today, against the design's needs:

| system | `BIOS/<id>/` holds | fits reap's design? |
|---|---|---|
| PS2 (required) | two 4 MiB BIOSes and their `.MEC`, at the top | yes |
| PS1 (required) | nine 512 KiB BIOSes | yes |
| Sega CD, Saturn, Famicom Disk System (required) | `bios_CD_{U,E,J}.bin`; `saturn_bios.bin`, `sega_101.bin`, `mpr-17933.bin`; `disksys.rom` (8192 bytes) | yes |
| Neo Geo (required) | `neogeo.zip`, `aes.zip`; `neogeo.zip` is also beside the games | yes |
| **TurboGrafx-CD (required)** | **only `neocd/`, Neo Geo CD files; no `syscard3.pce`** | **no.** The syscards are in `BIOS/nec_turbografx_16/` |
| **ColecoVision (required)** | **no source** | **no.** blueMSX's folders aren't in the library's BIOS tree |
| **NAOMI (required)** | **no source** | **no.** A `naomi.zip` is in `BIOS/sega_dreamcast/dc/`, where Flycast doesn't look. There are no NAOMI games either |
| GameCube | `USA/`, `EUR/`, `JAP/`, each with `IPL.bin` | yes, exactly the design's shape |
| DS | `bios7.bin`, `bios9.bin`, `firmware.bin` | yes |
| DSi | the same folder: `DSI_bios7.bin`, `DSI_bios9.bin`, `DSI_firmware.bin`, `DSI_nand.bin` | **no.** The design wants `dsi/` with unprefixed names. Optional |
| Dreamcast | `dc_boot.bin` at the top; `dc/` with 42 files (43 MB), old memory-card files among them | yes, with junk: the design copies subfolders |
| Super Game Boy, Neo Geo CD, GB, GBC, GBA | the names the cores look for | yes |
| FinalBurn Neo, MAME 2003-Plus | `neogeo.zip`, `aes.zip` | yes for FinalBurn Neo. MAME reads only its ROM folder, but its default set has no Neo Geo game |
| Xbox | dumps and a disk image | not needed by hakuX |

Atari 5200, 7800 and Lynx, Pokémon Mini, Master System, Game Gear and Genesis have optional files in the library's
`retroarch_system` folder, which no entry names (`source_config.yaml:275-276`).

## 3. Game shapes
copy-library has no rule for shapes: the source folder's contents land under `ROMs/<folder>` with their tree unchanged
(`copy_plan.py:119-131`). By the library as it is:

| shape | on the device |
|---|---|
| multi-disc games | **flat in the system's folder:** one `.chd` or `.rvz` a disc, and an `.m3u` beside them naming the discs by bare file name (no playlist holds a `/`). PS1 27 games, GameCube 8, Dreamcast 7, Saturn 5, each with its playlist |
| `.cue`/`.bin`, `.gdi`, `.iso` | none in any set listed; discs are `.chd`, GameCube and Wii `.rvz` |
| arcade | flat zips; `neogeo.zip` is beside the FinalBurn Neo, Neo Geo and Neo Geo CD games. FinalBurn Neo's default set has no other BIOS zip |
| zipped cartridges | DS and Commodore 64 are zips; the others are bare files |
| folder-based games | none among the 41 (Switch, outside them, has a folder a game) |

**39 of the 42 default sets are entirely flat.** The three with subfolders:
- **Famicom Disk System:** 1,050 of 1,051 files, in category folders one or two deep.
- **SuperGrafx:** 17 of 26, in one folder of demos and hacks.
- **Switch:** all of it.

The non-default `complete` sets of Sega CD, Saturn, TurboGrafx-CD, Neo Geo and Neo Geo CD use subfolders throughout, and
their multi-disc games (Sega CD 7, Saturn 11) have no playlist. The 7 in Sega CD's `curated` set and the one in Saturn's
`minimal` are flat, also with no playlist.

**So decision 3 of the brief (RetroArch's content-folder file) is safe for multi-disc games.** It fails for one system:
`systems.nintendo_famicom_disk_system.settings` would reach one file, and `systems.nec_supergrafx.settings` misses the extras.

Beside the apps: Dolphin doesn't look in subfolders, and GameCube's set is flat. Flycast's own game list takes `.chd`, `.gdi`,
`.cdi` and `.cue`, not `.m3u` (R3's research): in it a Dreamcast game shows as its discs. Whether it opens an `.m3u` that
ES-DE hands it is unread.

## 4. Emulators
It assumes none for Android. No layout field names one, and the `android` layout drops ES-DE's per-emulator BIOS folders on
purpose (`layouts.py:175-179`). So hakuX, ARMSX2, Flycast, WatermelonDS and DuckStation contradict nothing. The one implied
choice is a frontend: ES-DE, for the ROM and media folders.

## 5. What it expects to be done elsewhere
- ES-DE's ROM folder set to the card's `ROMs` (`CL:README.md:125-127`). reap lists that pick, from `folders.roms`.
- ES-DE's own folder at the root of the storage `esde_dir` names, called `ES-DE` (`CL:docs/spec.md:464`). reap's stored scan has
  the same default. Setting `apps.esde.data_folder` to anything but a storage's `ES-DE` separates it from its media.
- Something copying each system's files from `BIOS/<id>/` to its emulator: the system-files design.
- On the device: Android 7+, USB debugging, at most one removable volume, and the destination folder already there (`/` is).

## What should change in reap
| # | recommendation | touches |
|---|---|---|
| R1 | **Follow copy-library: `BIOS/<system id>/`.** `BIOS/sony_playstation_2/`, `BIOS/nintendo_ds/dsi/`, `BIOS/nintendo_gamecube/USA/`. The user approved following it if it differed. No other project needs a change, and the names are the ones in the user's config. The cost: `BIOS` and `ROMs` no longer match by name | system-files design :11, :38-50, :58-61, :89, :95-103, decision 3. I5's `_system_folders(values, table, app, root)` serves as planned if S2 passes a table of each id to itself; only the `BIOS/gc` in its test's data reads oddly |
| R2 | **Point the RP5 run at the card, if it has one:** `settings.folders.roms: /storage/<id>/ROMs` and the system-files folder the same way, in its serial profile. **Leave `device.storage` alone:** it would move saves and states to the card too, where RetroArch can't write by path (`install.md`, By volume; Android's rule, unchecked). With no card the defaults match | D0/D1's config; `docs/topics/settings.md:150-151`, which offers `device.storage` for a card and should warn or show the two folders instead |
| R3 | **Copy the library before `reap apply`.** ARMSX2's setup can't finish without a BIOS and a ROM folder to pick, and system files not there yet mean a second `apply` | D1's order in the plan |
| R4 | **Bring an Xbox game for D1.** copy-library supplies none, so hakuX's "one game per app" has nothing to start. Every other app has one | D1 |
| R5 | **Keep the ROM-folder rule as it is.** Every folder agrees | nothing |
| R6 | **Keep the RetroArch content-folder file as it is,** and name Famicom Disk System in the docs as the case that misses: `cores.mesen.settings` reaches it, with NES | `docs/topics/settings.md:203-206`, `writing.md:482-484` |
| R7 | **Keep importing `folders.json`.** A dependency still fails on the same two facts, no remote and Python 3.12 | nothing |

Not a change, but evidence: copy-library's record has the adb shell making folders and files on a Nova's card, which is
`devices.md`'s open check 12. It is that project's result, so the check stays open until reap sees it.

## What could change in copy-library
The user, 2026-12-22: "Make C1, C2 and C4". Made: C1 `8dde03c`, C2 `3be0452`, C4 `450c6b0`. C3 wasn't asked for; C5 is not recommended.
Then "Add it": C6 `aa693e5`. Then "the rp5 has a 512gb sd card": C2's preset takes the minimal PlayStation and GameCube sets,
`acc3376`.

**C1 had a side effect, which C6 undoes.** In five layouts (ES-DE, muOS, RetroDECK, ROCKNIX, Spruce) Neo Geo CD's BIOS went loose
into the shared BIOS folder, and the `neocd/` folder its core reads came only from TurboGrafx-CD's old source. C6 is
`snk_neo_geo_cd: "NEC - PC Engine CD - TurboGrafx-CD"` in `bios_subdirs`: that folder's `neocd/` has every file of the old source by
name and size, and more. Where the files land one level deeper, in `neocd/neocd/` (Batocera, Knulli, Onion, EmuDeck), the core
still finds them: it lists its folder recursively (`libretro/neocd_libretro` `b1e04c7`, `src/libretro_bios.cpp:82`).

**For the system-files plan:** Android's `BIOS/snk_neo_geo_cd/` now holds `neocd/`, not loose files. The design's `{into: neocd}` would
give `system/neocd/neocd/`, which works for the same reason.

**The preset's size, measured 2026-12-23** (the user: "Measure it"; `copy-library sizes up-to-gamecube-ps2 --layout android`, recorded in
copy-library as `6dd7008`): 414.6 GB, of which ROMs 395.2, BIOS 0.4 and artwork 18.9. **Over adb the card takes 395.6 GB** of the
roughly 480 a 512 GB card holds, and the artwork goes to internal storage: 18.9 GB, with 10 more kept free, or none of it is
copied. By the sizes noted in its config, there is room for GameCube's `best` set (about 50 GB more) or PlayStation's `tiny` (about
57), not both. 15 of the 38 systems with games have no artwork in the library.

| # | file | change | why | recommend |
|---|---|---|---|---|
| C1 | `config/source_config.yaml:48` | `nec_turbografx_cd: "NEC - PC Engine - TurboGrafx 16"` (now `"NEC - PC Engine CD - TurboGrafx-CD"`) | the CD system can't start a game without `syscard3.pce`, and gets Neo Geo CD files instead. Checked: the config loads with both systems naming one folder | **yes** |
| C2 | `config/system_presets.yaml` | a preset `up-to-gamecube-ps2`: `extends: level-3`, plus `nintendo_gamecube`, `sony_playstation_2`, `microsoft_xbox`, `sega_naomi`, `nintendo_pokemon_mini`, `nintendo_virtual_boy`, the five Ataris, `cbs_colecovision`, `commodore_64`, `nec_supergrafx`, `nintendo_ds`, `nintendo_famicom_disk_system`, `sega_master_system`, `sega_sg_1000`, `snk_neo_geo`, `snk_neo_geo_pocket` | no preset is reap's 41. 18 of them are in no preset at all, 14 of those with games. `all` adds the 8 outside it, Switch, 3DS and Wii U among them. This one brings PICO-8 along, from `level-3`. Sized for the RP5's card since | **yes** |
| C3 | `config/source_config.yaml`, `bios_subdirs` | seven lines: `atari_5200: "retroarch_system/Atari - 5200"`, and the same for `atari_7800`, `atari_lynx`, `nintendo_pokemon_mini`, `sega_master_system` ("Sega - Master System - Mark III"), `sega_game_gear`, `sega_genesis` ("Sega - Mega Drive - Genesis") | their optional files exist and never reach a card. Checked: a nested folder loads | optional; every one of these systems starts without it |
| C4 | `docs/layouts.md:113-119` | one sentence: reap reads `BIOS/<system>/` and copies from there | the name becomes something two projects rely on, and nothing there says so | **yes**, after R1 |
| C5 | `layouts/android.json:3` | BIOS by ES-DE's folder instead of the id | would match `ROMs`. It needs code too: a BIOS template can't use `{dir}` (`layouts.py:49-50`), and a device already filled would hold both trees | **no**; R1 instead |

**In the library itself,** which neither project owns and only the user can change:
- **DSi:** move the four `DSI_*` files into `dsi/`, named `bios7.bin`, `bios9.bin`, `firmware.bin`, `nand.bin`. Only for DSi games.
- **Dreamcast:** move `dc/` out of the BIOS folder, or reap copies its 43 MB into Flycast's folder, where nothing reads it.
- **ColecoVision:** blueMSX's `Machines` and `Databases` folders, then a `cbs_colecovision:` line in `bios_subdirs`. Or RetroArch's own
  downloader, as the design's decision 8 says.
- **NAOMI, when there are games:** a folder with `naomi.zip`, and a `sega_naomi:` line in both sections.

## Decisions
- The library's names were listed, though the brief names only the repository: a copy is verbatim, so the repository alone
  can't answer question 3. Listed from an already mounted volume, only in folders the config names. **copy-library's
  `CLAUDE.md` says to ask before reading network shares, and I hadn't read that line when I listed them.** Not read again since.
- Hostnames, mount paths and game titles are left out: this file is committed.

## Progress
- 2026-12-22 14:20 CST — read reap's spec, the design and the tracking doc; copy-library's docs, layouts, config and the code that
  picks destinations.
- ~2026-12-22 14:23 CST — the 49 folders and BIOS destinations compared by script: no ROM difference; BIOS by id.
- ~2026-12-22 14:26 CST — BIOS folders and ROM sets listed. A first listing walked every folder in turn and timed out with no output;
  the second ran six at a time and left out the 18 cartridge `complete` sets.
- 2026-12-22 14:27 CST — this file written. copy-library's tree is still clean.
- 2026-12-22 14:33 CST — C1, C2 and C4 made in copy-library: 409 passed; the preset resolves to reap's 41 systems and PICO-8; a dry run
  into an empty folder plans 96 transfers and sends the system cards to `BIOS/nec_turbografx_cd/`. Nothing was copied.
- 2026-12-22 15:26 CST — C6 made, and C2's preset sized for the RP5's 512 GB card: 409 passed after each; the dry run takes both minimal
  sets. NeoCD's recursive lookup read in its source. Nothing was copied.
- 2026-12-23 23:28 CST — the preset measured, in 45 s, read only; nothing was copied.

## Open / blocked
- R2 needs the card's volume id, `/storage/<id>`, read from the RP5 at D1. copy-library then writes ROMs and BIOS to the card.
- C3 waits on the user.
- The copy to the RP5 hasn't been made from this thread. Its artwork needs about 29 GB free on internal storage.
- Flycast and an `.m3u` from ES-DE: unread. For D1, start a multi-disc Dreamcast game.
