# System files: the case set for reap's 41 systems

## Status: Done
Started: ~2026-12-22 12:58 CST · Updated: 2026-12-22 17:18 CST
Every one of the 41 systems has a row below, each read from a source. Only DuckStation's (#41) rests on how the desktop
emulator behaves, because its Android app has no public source.

## Goal

For each system the gc-ps2-rp5 goal covers (`plans/2026-12-22-gc-ps2-rp5.md`): its app and core, whether it needs
system files to start a game, which files, where the app or core looks for them, and the source of each fact; and
for the 24 RetroArch cores, where the requirement is declared and how reap could read it deterministically. The
design view (`plans/2026-12-22-system-files-design.md`) is built from this.

## Sources

| tag | source | at |
|---|---|---|
| **info** | libretro core info files, `libretro/libretro-core-info`, `<core>_libretro.info`: `firmware_count`, `firmwareN_desc`, `firmwareN_path` (relative to RetroArch's system folder), `firmwareN_opt`, and hashes in `notes` as `(!) <path> (md5\|sha1): <hex>` | `949b1ff9db5ff6790e78c874c6a16dbe5cf3bb21` (2026-12-13) |
| **dat** | libretro-database `dat/System.dat` (clrmamepro): 630 `rom` lines, each `name` (a path relative to the system folder), `size`, `crc`, `md5`, `sha1`, under a `comment` naming the system | `f6732281e42e95caf5020b216f0af47234945901` (2026-12-21) |
| **docs** | libretro docs, `libretro/docs`, `docs/library/<core>.md`, the "BIOS" section's table ("Required" / "Optional" in free text) | `14354bb4086d874861731f47c4b79f00a2a26cb8` (2026-12-20) |
| **source** | the core's own source, at the head of its branch, for every row where a wrong answer means a game that won't start or a file in the wrong place: Handy `bc55d462`, Genesis Plus GX `51348f65`, YabaSanshiro `848ad362`, Mesen `db07fcfc`, Mesen-S `9e4fdeb9`, Beetle PCE Fast `2e08e70f`, FBNeo `88e7f4a5`, blueMSX `75de53a3`, a5200 `40c6f2f1`, ProSystem `8a880142`, PokeMini `132111b7`, MAME 2003-Plus `60b0504c` (where it looks), NeoCD (README) | heads on 2026-12-22 |
| **scan** | reap's stored scans, `src/reap/data/apps/*.scan.json` (format 5) | this branch's base, `9a34a4a` |
| **R1** to **R4** | the four app threads' research, each at the app's release: ARMSX2 `3.0.5` (`c1bd6b2`), `tasks/2026-12-22-armsx2-research.md`; Dolphin `2609b` (`3a5b374`), `…-dolphin-research.md`; Flycast `v2.7` (`5aa091fd`), `…-flycast-research.md`; hakuX `v1.3.0` (`a90f01ee`), `…-hakux-research.md`. ARMSX2's setup and BIOS search, and Flycast's lookup and folder creation, were read again here at the same commits | branches `claude/armsx2-scanner-5d80e4`, `claude/dolphin-scanner-a1c630`, `claude/flycast-scanner-94e975`, `claude/hakux-scanner-6a392e` |
| **upstream** | what the desktop emulator is known to do, where the Android app has no public source (#41 only) | not read here |

All were cloned `--depth 1` (libretro-database and libretro/docs sparse) into the scratchpad;
nothing in them was built or run. The join and the hash comparison below were done by script, run with `python3 -I`.

## The case set: 41 systems

"Needs" is about starting a game: **required** (no game of the system starts without it), **per game** (some games
need a file), **optional** (games start; the emulator uses the file if it's there, sometimes only with a core option
on), **none**. Where the app looks: RetroArch's `system/` is its `bios` place (scan: `{"base": "data", "path":
"system"}`, moved by the key `system_directory`), so `system/fbneo/` means that folder's `fbneo/` subfolder.

| # | system | app / core | needs | files (the names the emulator looks for) | where it looks | source |
|---|---|---|---|---|---|---|
| 1 | `arcade_finalburnneo` | RetroArch / `fbneo` | per game | a BIOS romset for games on a BIOS board (`neogeo.zip`, `pgm.zip`, `skns.zip`, …; 22 zips and `hiscore.dat` in info) | `system/fbneo/patched/` (with patched sets on), the romset's own folder, `system/fbneo/`, `system/` | info, docs (search order) |
| 2 | `arcade_mame2003plus` | RetroArch / `mame2003_plus` | none in a system folder | BIOS romsets sit in the ROM folder unless the set is Full Non-Merged. Optional: artwork, samples and the `.dat` files | ROM sets, BIOS sets among them: only the game's folder. The rest: `system/mame2003-plus/artwork/`, `system/mame2003-plus/samples/`, and `system/mame2003-plus/` for the `.dat` files | info notes, docs; **source**: `src/fileio.c:215-259` |
| 3 | `atari_2600` | RetroArch / `stella` | none | — | — | info (no `firmware_count`), docs (no BIOS section) |
| 4 | `atari_5200` | RetroArch / `a5200` | optional | `5200.rom` (2 KiB) | `system/` | **source**: `libretro.c:417-476` looks for the file by default and falls back to the built-in Altirra OS ("reduced compatibility") |
| 5 | `atari_7800` | RetroArch / `prosystem` | optional | `7800 BIOS (U).rom`; `7800 BIOS (E).rom` for PAL games (not in info) | `system/` | **source**: `core/libretro.c:581-588`, "BIOS is optional" |
| 6 | `atari_jaguar` | RetroArch / `virtualjaguar` | optional (boot ROM and CD BIOS embedded; files override) | `[BIOS] Atari Jaguar CD (World).j64`, `[BIOS] Atari Jaguar Developer CD (World).j64`, `jagboot_m.rom`, `jagboot.rom` | `system/` and its `Atari - Jaguar`, `Atari - Jaguar CD`, `jaguar`, `jaguarcd` subfolders; identified by checksum | info, docs |
| 7 | `atari_lynx` | RetroArch / `handy` | optional | `lynxboot.img` | `system/` | **source**: `libretro.cpp:1231-1258` logs "BIOS file missing" and boots emulated (`useEmu = !bios_found`). docs say "Required"; info says optional |
| 8 | `cbs_colecovision` | RetroArch / `bluemsx` | **required** (`Machines/`) | the `Machines/` folder of a blueMSX install, and optionally `Databases/` (302 files in both, 9 MB in the core's repository); a ColecoVision game uses `Machines/COL - ColecoVision/config.ini` and the `coleco.rom` beside it. Info names two other files as stand-ins for the folders | `system/Machines/`, `system/Databases/` | **source**: `libretro.c:190-191`, `:1190-1197`, and that `config.ini`'s `[Slots]`; `Src/Media/MediaDb.cpp:1098-1121` loads `Databases/*.xml` if there are any and goes on without; info (`opt = "false"`), docs |
| 9 | `commodore_64` | RetroArch / `vice_x64sc` | optional (all ROMs embedded) | `vice/JiffyDOS_C64.bin`, `vice/JiffyDOS_1541-II.bin`, `vice/JiffyDOS_1571_repl310654.bin`, `vice/JiffyDOS_1581.bin` | `system/vice/` | info, docs |
| 10 | `microsoft_xbox` | hakuX | none: "No BIOS, MCPX ROM or hard disk image is needed". Three console dumps can be given to it, only to bring in saves from a real Xbox or from Xemu | (`mcpx.bin`, `bios.bin`, `eeprom.bin`) | (picked one at a time, or adopted from `Android/data/com.rfandango.haku_x/files/x1box/`) | R4. The goal's plan expected Xbox to need a BIOS; that is Xemu, whose core hakuX replaced at v1.0.0 |
| 11 | `nec_supergrafx` | RetroArch / `mednafen_supergrafx` | none (HuCards; the syscards are for CD games) | (`syscard3.pce` etc. for CD games) | `system/` | info, docs |
| 12 | `nec_turbografx_16` | RetroArch / `mednafen_pce_fast` | none (HuCards) | — | — | info, docs |
| 13 | `nec_turbografx_cd` | RetroArch / `mednafen_pce_fast` | **required** | the one the "CD BIOS" core option names, `syscard3.pce` by default; also `syscard1.pce`, `syscard2.pce`, `gexpress.pce`, and `syscard2u.pce`, `syscard3u.pce` (the last two not in info) | `system/` | **source**: `libretro.c:65`, `:1172-1181` ("Firmware not found", the load fails), `:1895-1911`. Info marks them all optional |
| 14 | `nintendo_64` | RetroArch / `mupen64plus_next` | none (the file is for 64DD games) | `Mupen64plus/IPL.n64` | `system/Mupen64plus/` | info |
| 15 | `nintendo_ds` | WatermelonDS | optional: used only while "Use custom BIOS" (`use_custom_bios`) is on, or for a DSi console | DS: `bios7.bin` (16 KiB), `bios9.bin` (4 KiB), `firmware.bin` (128, 256 or 512 KiB). DSi: `bios7.bin`, `bios9.bin` (64 KiB each), `firmware.bin` (128 KiB), `nand.bin` | two folders, each picked in Android's folder picker and kept in the grant table: `bios_ds`, and `bios_dsi` (marked by `nand.bin`; picked from the DSi-profiles dialog, several profiles at rc3) | scan (`watermelonds.scan.json` `bios_ds`, `bios_dsi` with `holds`); backlog (2026-10-15, 2026-10-18) |
| 16 | `nintendo_famicom_disk_system` | RetroArch / `mesen` | **required** | `FdsBios.bin` (not in info), else `disksys.rom`; exactly 8 KiB | `system/` | **source**: `Core/FdsLoader.cpp:58`, `:156-162` (any other size is an error, `BiosMissing`). Info marks it optional |
| 17 | `nintendo_game_boy_advance` | RetroArch / `mgba` | optional (with "Use BIOS file if found" on) | `gba_bios.bin` (also `gb_bios.bin`, `gbc_bios.bin`, `sgb_bios.bin`) | `system/` | info, docs |
| 18 | `nintendo_game_boy_color` | RetroArch / `gambatte` | optional (with "Use official bootloader" on) | `gbc_bios.bin` | `system/` | info, docs |
| 19 | `nintendo_game_boy` | RetroArch / `gambatte` | optional (same option) | `gb_bios.bin` | `system/` | info, docs |
| 20 | `nintendo_gamecube` | Dolphin | optional, and unused by default: only the boot animation needs it, and `SkipIPL` is on | `IPL.bin`, one per region; no size is checked | `GC/USA/`, `GC/EUR/`, `GC/JAP/` under its data folder, three fixed places (`bios_usa`, `bios_eur`, `bios_jap`). Its memory cards are in the same `GC/` tree | R2 |
| 21 | `nintendo_nes` | RetroArch / `mesen` | none | — | — | info, docs |
| 22 | `nintendo_pokemon_mini` | RetroArch / `pokemini` | optional | `bios.min` | `system/` | **source**: `PokeMini.c:505-508` loads its built-in FreeBIOS, then the file if it's there |
| 23 | `nintendo_snes` | RetroArch / `snes9x` | none (the files are for BS-X and Sufami Turbo carts) | `BS-X.bin`, `STBIOS.bin` | `system/` | info, docs |
| 24 | `nintendo_super_game_boy` | RetroArch / `mesen-s` | optional to start; **needed for what the system is for**: without it the game runs as a plain Game Boy game, with no Super Game Boy borders or colours | `SGB1.sfc` (256 KiB), or `SGB2.sfc` (512 KiB) with the SGB2 option; `sgb_boot.bin`, `sgb2_boot.bin` too | `system/` | **source**: `Core/BaseCartridge.cpp:628-639` ("Couldn't load the SGB bios, try again with in GB/GBC mode"), `Core/FirmwareHelper.h:116-137` |
| 25 | `nintendo_virtual_boy` | RetroArch / `mednafen_vb` | none | — | — | info, docs |
| 26 | `sega_32x` | RetroArch / `picodrive` | none (picodrive's three files are Sega CD BIOSes) | — | — | info, docs |
| 27 | `sega_cd` | RetroArch / `genesis_plus_gx` | **required**: the BIOS for the game's region | `bios_CD_U.bin`, `bios_CD_E.bin`, `bios_CD_J.bin` | `system/` | **source**: `core/loadrom.c:393-416` loads the region's file, and `:728-734` fails the CD boot without it. docs agree; info marks all three optional |
| 28 | `sega_dreamcast` | Flycast | optional: it has a built-in replacement | `dc_boot.bin`, else `dc_bios.bin` (2 MiB). `dc_flash.bin`, which guides ask for, isn't a name it looks for | the folders in its BIOS list (each added in Android's picker), then `<home>/data/`, then the game's own folder, then the top of each game folder. **`<home>/data/` also holds its saves and states** | R3; read again: `core/oslib/oslib.cpp:118-161`, `core/stdclass.cpp:103-125` |
| 29 | `sega_game_gear` | RetroArch / `genesis_plus_gx` | optional (with "System bootrom" on) | `bios.gg` | `system/` | info, docs |
| 30 | `sega_genesis` | RetroArch / `genesis_plus_gx` | optional (bootrom, lock-on carts) | `bios_MD.bin`, `sk.bin`, `sk2chip.bin`, `areplay.bin`, `ggenie.bin` | `system/` | info, docs |
| 31 | `sega_master_system` | RetroArch / `genesis_plus_gx` | optional (with "System bootrom" on) | `bios_U.sms`, `bios_E.sms`, `bios_J.sms` | `system/` | info, docs |
| 32 | `sega_naomi` | Flycast | **required**, unless the game's own archive holds it | `naomi.zip`, else `naomi.7z`; some games need another archive (`hod2bios`, `airlbios`, `f355bios`, `f355dlx`, `naomigd`) | as Dreamcast's, so `naomi.zip` beside the games in `ROMs/naomi` already works | R3; read again: `core/hw/naomi/naomi_cart.cpp:193-210`, `oslib.cpp:168-196` |
| 33 | `sega_saturn` | RetroArch / `yabasanshiro` | **required** | `saturn_bios.bin`, else `sega_101.bin`, else `mpr-17933.bin` (the last two not in info) | `system/` | **source**: `src/libretro/libretro.c:1074-1096`: "Real bios is REQUIRED", "We are missing the bios, ABORTING". **The docs say "Optional" and are wrong**; info says not optional |
| 34 | `sega_sg_1000` | RetroArch / `genesis_plus_gx` | none (no SG-1000 file in info) | — | — | info |
| 35 | `snk_neo_geo` | RetroArch / `fbneo` | **required**: every Neo Geo game is on the `neogeo` BIOS romset | `neogeo.zip` | the romset's own folder (so a library with `neogeo.zip` in `ROMs/neogeo` already works), `system/fbneo/`, `system/` | docs (the BIOS romsets' table and the search order); **source** for the last two, `src/burner/libretro/libretro.cpp:972`, `:988` |
| 36 | `snk_neo_geo_cd` | RetroArch / `neocd` | optional (a built-in HLE BIOS; a real one is more compatible) | any one of 10 BIOSes (`neocd_f.rom`, `neocd_z.rom`, `top-sp1.bin`, …), plus the Y-ZOOM ROM (`ng-lo.rom` or `000-lo.lo`); identified by contents, not name | `system/neocd/` and any folder under it, zips included | source (README "BIOS Files"); info |
| 37 | `snk_neo_geo_pocket` | RetroArch / `mednafen_ngp` | none | — | — | info, docs |
| 38 | `snk_neo_geo_pocket_color` | RetroArch / `mednafen_ngp` | none | — | — | info, docs |
| 39 | `sony_playstation_2` | ARMSX2 | **required**: its setup can't be finished without one | any file name; 4 to 8 MiB; recognised by its contents. `.nvm` and `.mec` files of the same name go with it | `Android/data/com.armsx2/files/bios`, fixed, wherever its data folder is. **Setup's BIOS page has you pick a folder and copies every BIOS at the top of it in** (not from subfolders), then selects the first by name | R1; read again: `OnboardingViewModel.kt:236-282`, `:381-386`, `pcsx2/ps2/BiosTools.cpp:18-19`, `:450-477` |
| 40 | `sony_playstation_portable` | PPSSPP | none | — | — | scan (no `bios` place), scanning.md's PPSSPP row ("no BIOS") |
| 41 | `sony_playstation` | DuckStation | **required** (upstream DuckStation boots nothing without a BIOS image) | a PS1 BIOS: 512 KiB, a PS2 image (4 MiB) or the PS3's `ps1_rom.bin` (4,089,584 bytes), as the desktop version takes (`src/core/bios.h:24-26`, `bios.cpp:194` at `a3ebf773`); dat lists 22, `scph5501.bin` etc. | **unknown**: no public Android source and no stored scan (mapping `by_hand`); upstream keeps a `bios/` folder in its user folder and a BIOS-folder setting | upstream; dat |

**Counts:** required 9 (#8, 13, 16, 27, 32, 33, 35, 39, 41), per game 1 (#1), optional 17, none 14; 41 in all. Of the 9
required, 6 are on RetroArch (ColecoVision, TurboGrafx-CD, Famicom Disk System, Sega CD, Saturn, Neo Geo), and the others
are NAOMI, PS2 and PS1.

## Where the 24 cores declare it, and how reap would read it

- **What a core looks for, and where under the system folder: the info file, deterministically.** `firmware_count`
  and `firmwareN_path` are plain `key = "value"` lines (`firmware_count` is unquoted). The info files are what
  RetroArch's own "Update Core Info Files" fetches, and what its "Core Information" screen lists as firmware. A
  reader in `reap-scan cores` would take them from `libretro/libretro-core-info` at its head, as it takes each core's
  `library_name` from the core's branch head today.
- **Coverage, by script:** the 24 info files list 104 firmware entries, 94 distinct paths (20 of the cores list any;
  `mame2003_plus`, `mednafen_ngp`, `mednafen_vb` and `stella` list none). Every one is a `name` in System.dat, so its
  size and hashes join by path. Info's notes give 37 hashes, and all 37 match System.dat's.
- **The info list isn't complete.** Source accepts names info leaves out: `FdsBios.bin` (Mesen), `sega_101.bin` and
  `mpr-17933.bin` (YabaSanshiro), `7800 BIOS (E).rom` (ProSystem), `syscard2u.pce` and `syscard3u.pce` (Beetle PCE Fast);
  NeoCD takes any `.bin`, `.rom` or `.zip` in its folder. blueMSX's two entries stand for 302 files. So "info doesn't
  list it" doesn't mean "the core won't use it", and reap can't refuse a file on that ground.
- **What a system needs: no machine-readable source says it.** `firmwareN_opt` is one flag per core, not per system:
  Genesis Plus GX marks the Sega CD BIOSes optional because its cartridge systems start without them, yet Sega CD fails
  to boot without one. It's also wrong for Beetle PCE Fast's CD games and Mesen's disk games. The docs' "Required" and
  "Optional" is free text, and was wrong twice in the 12 cores read: Handy ("Required", but it boots without) and
  YabaSanshiro ("Optional", but it aborts). So "needs" is a maintainer's reading of source, recorded with its citation.
- **A hash can't say a file is wrong.** Genesis Plus GX's docs give `bios_CD_U.bin` as md5 `854b9150…`; info and
  System.dat give `2efd74e3…`, and System.dat has no `854b9150…` at all. The same docs say the "BIOS choice isn't locked
  to any specific revisions", YabaSanshiro's say "any valid saturn bios should work", and NeoCD's README says "File
  hashes do not matter". A zip's hash (`neogeo.zip`) is about the archive, not what's in it. A hash that matches proves
  a file good; one that doesn't proves nothing.
- **A size can.** Mesen refuses an FDS BIOS that isn't 8 KiB, a5200 falls back unless it reads 2 KiB, Mesen-S asks for
  256 or 512 KiB, and melonDS's sizes are in the stored scan already (`holds`).
- **The dat's paths are RetroArch's layout.** PS2 BIOSes are listed as `pcsx2/bios/<name>` (the RetroArch PCSX2
  core's folder), Xbox files as `xemu/…`, Dreamcast as `dc/…`. For a standalone app the join has to be by content
  (md5) rather than by name: a hash lookup says "this is libretro's `pcsx2/bios/ps2-0230a-20080220.bin` (Sony -
  PlayStation 2)" whatever the file is called. NeoCD and Virtual Jaguar identify their files by content too.
- **System.dat's section names aren't the info files' `database` names** ("Sega - Mega CD - Sega CD" in the dat,
  "Sega - Mega-CD - Sega CD" in info), so a join by section would need a table; by path or by hash it needs none.

## Standalone apps reap already stores

| app | system | `bios`/`firmware` places in its stored scan |
|---|---|---|
| RetroArch | 33 | `bios`: `data/system`, moved by `system_directory` in `retroarch.cfg` (a `path` key). No `holds`: a core's files come from its info file |
| PPSSPP | PSP | none |
| melonDS | (DS, the other choice) | `bios_ds`, `bios_dsi`, as WatermelonDS's |
| WatermelonDS | DS | `bios_ds` (`at: none`, picker kept in the grant table, `holds` the three DS files with sizes); `bios_dsi` (same, marker `nand.bin`, `holds` the four DSi files) |
| ES-DE | frontend | none |

No stored scan has a `firmware` place. DuckStation and NetherSX2 have no stored scan (`by_hand` mappings).

## Two facts that shape the design

- **No app here can be pointed at one system's folder by a key.** RetroArch's key is one folder for 33 systems. ARMSX2
  rewrites its `[Folders] Bios` at every start. Flycast's list holds picked `content://` folders. Dolphin has none.
- **A folder adb creates in an app's `Android/data` may lock the app out of it.** Check 13 found that a *file* adb creates
  there is the shell user's, which the app can read but not write. For a folder nothing has been checked. Flycast makes
  `<home>/data/` on its first launch only if it isn't there (`Android.cpp:151-158`), and then saves games in it, so a
  folder reap made first could stop it saving. An app's own folder has to be made by the app.

## The backlog's three lines for this design

- **2026-10-15 melonds-scanner:** melonDS's BIOS folders are used only while `use_custom_bios` is on, or the console is
  DSi; the user put that "in use" condition with this design. `use_custom_bios` is a private preference, so reap
  can't read it: whatever reap does for `bios_ds` can't depend on it.
- **2026-10-18 watermelonds-rc3:** rc3 keeps several DSi profiles (`DSiProfileSettings.profiles[]`, each a picked folder
  holding `nand.bin`), while the scan has one `bios_dsi` place. The DS and DSi sets share file names, and
  `nintendo_dsi` is no system id (impl-08 decision 9), so one system folder needs a subfolder for the DSi set.
- **2026-10-18, same line:** how a `string_set` value is written stays open (`apps.<app>.raw` validates it as a list of
  text; no file reap writes holds one). The DSi profiles are a JSON string inside a private preference, so placing
  DSi files never writes one: this design doesn't settle it, and it stays on the backlog.

## Facts from elsewhere, marked

- **copy-library's staging:** reap's memory of 2026-10-14 records that copy-library's `android` layout is `esde` "with
  BIOS staged per system under `{dst}/BIOS/{system}`". Not re-read here (no copy-library file was named for this
  brief); whether `{system}` is reap's system id or ES-DE's folder name is a question for the user.
## Progress

- ~2026-12-22 13:04 CST: info and System.dat joined by path.
- ~2026-12-22 13:08 CST: first version of the table, from info and docs.
- 2026-12-22 13:11 CST: every row a wrong answer would break re-checked against the core's source. Saturn went from optional to
  required, Famicom Disk System, TurboGrafx-CD, Sega CD and ColecoVision were confirmed required, and six file names info leaves
  out were found. The first script had counted NeoCD's SHA-1s as agreeing without comparing them, and gave
  40 hashes; the 37 above are each compared.
- 2026-12-22 13:29 CST: the four app threads' results taken in, at the orchestrator's cross-check. Xbox went from required to none; PS2,
  NAOMI, Dreamcast and GameCube now say where the Android app looks.
- 2026-12-22 17:18 CST: rows 2 and 8 corrected from source, after the review of copying (Task 4): MAME 2003-Plus takes every set from the
  game's folder alone, and blueMSX goes on without `Databases/`.

## Open / blocked

- Row 41 (DuckStation): needs the device probe for apps with no public source (backlog, impl-06 Task 5) or the user's
  word on where its BIOS setting is.
- Rows still on info and docs alone, all of them "optional" or "none": 6, 9, 14, 17-19, 23, 26, 29-31 and the four cores
  with no info entry. A wrong one would show as a game that doesn't start in the RP5 run.
