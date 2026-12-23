# What the earlier project holds that could help reap

## Status: Done; the user has decided the concepts, and the order of app scans waits
Started: ~2026-12-22 17:16 CST · Updated: 2026-12-22 18:26 CST
A survey of `~/Projects/retro-emulation-scripts` ("the earlier project"). Nothing in it has been adopted: no code
copied, no design carried over, no doc or source of reap changed, and the old repository is as it was.

## How to read this

**Paths.** The old repository's paths are shortened: `S/` is `src/handheld/`, `J/` is `discovered/apps/`, `T/` is
`tasks/`, `P/` is `plans/`, `D/` is `docs/`, `F/` is `tests/fixtures/`, and `old:` marks any other path in it. They
are as on disk on 2026-12-22 (commit `0fddabf`; `tasks/` and `plans/` are git-ignored there). A path with none of
these marks is reap's.

**How a fact was established there:**
- **seen**: on a device, with the model and date. "Nova" is one Retroid Pocket Nova on Android 13;
- **source**: read in the app's source at a pinned commit, usually 2026-09-16 to 09-25;
- **asserted**: neither.

Every "seen" fact is about an app version of September 2026, and several apps have moved on since. So each one is
evidence and a method for reap's own check, not a pass. Facts I checked myself against the raw file are marked ✓.

## The ten most useful findings

| # | finding | what it does for reap | section |
|---|---|---|---|
| 1 | The RP5's and the Thor's L2 and R2 send a key as well as the axis, the key first ✓ | on the RP5 today reap can't write RetroArch's fast-forward, and writes Flycast's in the form that wouldn't fire on the Nova. One short probe on each model fixes both | [2.1](#21-facts-that-settle-or-contradict-something-in-reap-now) |
| 2 | Eden's and Vita3K's files, bind formats and traps are worked out and were kept by both apps on a Nova | replaces the search phase for two default apps reap has no scan for, and avoids a trap that would break "a second plan lists nothing" | [2.2](#22-apps-reap-has-no-scan-for) |
| 3 | `chmod 666` on a file adb created lets the app save over it | a tested way out of the "RetroArch can't save over it" problem in checks 13 and 16 | [2.1](#21-facts-that-settle-or-contradict-something-in-reap-now) |
| 4 | RetroArch's buildbot build made folders on the SD card by path | contradicts `install.md` and check 14, and one reason saves stay on internal storage | [2.1](#21-facts-that-settle-or-contradict-something-in-reap-now) |
| 5 | Eight of reap's open checks were answered on the Nova, and seven more in part | the RP5 run knows what to expect, and what to look at twice | [2.3](#23-reaps-open-checks-what-the-old-project-already-saw) |
| 6 | Azahar, Cemu, Xendroid, aPS3e, DuckStation and Pico8: what is private, what isn't, and each scanner's traps | the same for the other six default apps with no scan | [2.2](#22-apps-reap-has-no-scan-for) |
| 7 | RetroArch puts saves in a folder per core unless told not to, and you chose "by ROM folder only" in September | `folders.saves` gives `Save Files/Snes9x/` today, which reap's docs don't say | [2.1](#21-facts-that-settle-or-contradict-something-in-reap-now) |
| 8 | A sleeping or locked screen makes RetroArch start and do nothing; and its own log names every file it reads | the first explains a failure reap can't tell apart; the second runs several checks with no taps | [2.5](#25-android-and-adb) |
| 9 | The groundwork for the Display revision: core options and shaders seen loading, 40 native sizes, RetroArch's menu names | most of what that revision needs to know, with its traps | [2.7](#27-cores-and-systems), [3](#3-capabilities) |
| 10 | Which settings the old project tried to share across apps and gave up on, aspect ratio among them | background for the display work, where aspect ratio is now in, with four values | [4](#4-concepts-for-review), concept 7 |

## 1. The case set

### What is there

| part | files | lines | what it is |
|---|---|---|---|
| `src/handheld/` | 84 | 24,736 | the provisioner: core modules (12 files, 9,258 lines), `provisioning/` (26, 5,803), `discovery/` (42, 8,818), `cli/` (4, 857) |
| `src/emulation/` | 5 | 623 | the system list and the download code |
| `tests/*.py` | 45 | 18,196 | the suite |
| `tests/fixtures/` | 468 | 251,699 | 337 files of apps' own source at pinned commits, and 131 others: pad captures and files the apps wrote |
| `discovered/apps/` | 31 | 77,108 | one JSON document per app: 10,382 keys, plus places, binds and notes |
| `discovered/cores/`, `cores.json`, `device_specs.yaml` | 95 | 46,568 | 93 cores with 2,454 options, an index of 335 cores, and 7 handheld models |
| `config/` | 5 | 628 | what each class of device gets: base, performance, display, shaders, looks |
| `docs/` | 15 | 7,988 | guides. Two of the 15 are design specs deleted from the working tree and still in git; the lines are the other 13's |
| `tasks/` | 509 | 233,349 | 130 entries at the top level, 103 of them notes (19,697 lines); the rest is saved output |
| `plans/` | 84 | 24,792 | 83 entries |

758 files are tracked. The code is about 25,400 lines, and `tests/*.py` about 18,200.

**History:** 424 commits from 2025-02-05 to 2026-10-11. It began as a script that copies ROMs and BIOS files to MinUI,
muOS and ES-DE cards. Most of it is September 2026, when the Android side was written: 357 commits, 87 of them on the
18th. October moved the copying into its own repository (`copy-library`). The old index says the project was then left
as "the parts bin", to be rebuilt spec first as reap (`T/_where-things-stand.md:10`).

### What was read

Four readers (forks of this session, on Opus) and I split it. Counts are of files.

| part | read whole | read in part | not opened |
|---|---|---|---|
| core modules, `provisioning/`, `cli/`, `src/emulation/` (47) | 40 | 6 | 1 (`hosts.py`) |
| `discovery/` shared modules (10) | 4 | 6 | – |
| `discovery/apps/` scanners (32) | 6 | 6 | 20 |
| `discovered/apps/` (31) | every block except the key lists, which a script counted | – | – |
| `discovered/cores/` (93) | – | shape by script, 3 opened | the rest |
| `config/` (5) | 3 | 2 (`looks`, `shaders`: structure only) | – |
| `docs/` (15, and the root `README.md` and `CLAUDE.md`) | 10 | 6 | 1 (a video's transcript) |
| `tasks/` (130 entries) | 34 | 31, and 23 by their first lines | 17, and 25 that belong to copy-library |
| `plans/` (83 entries) | – | 4, and 44 by their first lines | 22, and 13 that belong to copy-library |
| `tests/*.py` (45) | 2 | 43 by their first lines | – |
| `tests/fixtures/` (131 that aren't app source) | about 20 | the rest listed | the 337 source files |

**Skipped on purpose:** `var/backups/` and `var/captures/` (copies of your own app files, which can hold account
details), `.claude/settings.local.json`, and `var/cache/` (downloaded APKs and cores, listed only). `.superpowers/`
(49 working files from one task) was listed only. The plans were mostly skipped because each has a task file of the
same name that says what really happened.

### Where several files say the same thing

| group | latest or most complete |
|---|---|
| `T/<name>.md` and `P/<name>.md`, 69 pairs | the task file: it has the results and the corrections |
| `old:README.md`, `D/read-first/provisioning.md`, `D/keybindings.md`, `D/discover-app-config.md` | the last three. The README is stale on RetroArch and the SD card (`old:README.md:539-544`) and on Flycast's pad file (`old:README.md:802-806`) |
| `D/emulator-coverage.md`, the `coverage` report, `J/*.json` | `J/*.json`. The document is frozen at 2026-09-16 and says so (`D/emulator-coverage.md:6`) |
| `D/read-first/architecture.md`, `D/architecture-history.md`, five `T/architecture-*` and `T/*-architecture*` notes, two deleted specs | the first for the design, the second for why |
| BIOS: `T/android-bios-staging.md`, `bios-docs`, `bios-in-the-copy-store`, `bios-only-copy-switch`, `bios-seeding-layout`, `one-rule-for-bios-roms-saves` | `T/one-rule-for-bios-roms-saves.md`, and `T/bios-seeding-layout.md` for what was copied where |
| Hotkeys and binds: `T/keybindings-and-hotkeys.md`, `T/finish-keybindings.md`, `D/keybindings.md` | `D/keybindings.md`; the first two hold the device evidence |
| Yuzu-family readers: `S/discovery/apps/eden.py`, `citron_neo.py` | `eden.py`; the other calls it |
| RPCS3-family readers: `aps3e.py`, `armsx3.py`, `rpcsx.py` in `S/discovery/apps/` | `aps3e.py`; the others reuse it |
| Nova pad captures: loose files in `F/`, and `F/nova/` | `F/nova/` (2026-09-20) |
| Reports over the same data: `probe`, `roots`, `picks`, `intents`, `coverage`, `audit`, `settings` | `intents` for a person, `coverage` for a maintainer |
| Older generations, only in git: `configure_android_device.py`, `emulator.py`, `adapters.py`, `discover_emulator_config.py`, `upstream.py`, `emulators.yaml`, `apps.yaml` | `src/handheld/` and `J/*.json` |

## 2. Information

Ranked by how much reap work each would save: 2.1 first, because it changes what happens on the devices now, then 2.2,
and so on. 2.9 lists what not to use.

### 2.1 Facts that settle or contradict something in reap now

**a. The RP5's and the Thor's triggers send a key, then the axis.** ✓
- **Says:** each pull of L2 or R2 sends its key (104 or 105) first and then moves the axis, in both controller
  arrangements: `F/rp5/xbox/getevent-motion.txt:1199-1233`, `F/rp5/retro/getevent-motion.txt:1103-1143`,
  `F/thor/xbox/getevent-motion.txt:785-831`, `F/thor/retro/getevent-motion.txt:993-1045`. On the Pocket DMG both
  arrive together, the key first (`F/dmg/getevent-presses.txt:27-28`).
- **How:** seen, 2026-09-19, in the old probe's raw captures; one pull for each trigger and arrangement. That probe's
  own summary kept only the axis (`old:discovered/device_specs.yaml:184`), and the summary is what reap imported.
- **reap today:** `docs/topics/devices.md:123-126` says no recorded press sent the keys. I ran reap's own encoders on
  its stored facts: on the RP5 and the Thor, RetroArch's `hotkeys.fast_forward: r2` can't be written at all, and
  Flycast's Select+R2 is `109,18+`, where the Nova gets `109,105`. reap moved the Nova to that form on 2026-12-22
  because the key arrives first (`tasks/2026-12-22-gc-ps2-rp5.md:109-114`), and the same reason holds here.
- **Re-establish:** `reap-scan models probe --slots l2,r2` on each model, before check 34 is run on the RP5.

**b. An app can save over a file adb created, after `chmod 666`.**
- **Says:** a file adb creates belongs to the adb user, so the app can read it and not write it. `chmod 666` on the
  file, and `777` on each folder adb made, fixes that (`S/adb.py:265-289`, `S/adb.py:323-352`). On a file the app
  already owns, `chmod` is refused and isn't needed (`T/finish-keybindings.md:96-101`).
- **How:** seen, Nova, 2026-09-13: RetroArch logged "Failed to save config file" at every launch, and after the change
  at none (`T/per-system-config.md:207-223`). That was in `Android/data`. On the SD card ownership works differently
  and nothing is needed (`T/retroarch-saves-and-show-all.md:61-63`). A file created in internal shared storage was
  never measured.
- **reap today:** it copies into the app's own file, which works (check 13). For a file it creates,
  `docs/topics/writing.md:165` says RetroArch can't save over it, and check 16 asks the same about shared storage.
- **Re-establish:** in check 16, create an override, `chmod 666` it, then save it from RetroArch's menu.

**c. RetroArch can write the SD card by path.**
- **Says:** with its saves and states folders set to two folders on the card, RetroArch itself created `snes/Snes9x`
  inside both and logged that saves would go there (`T/retroarch-saves-and-show-all.md:72-83`, again at `:127-129`).
- **How:** seen, Nova, 2026-09-25, RetroArch 1.22.2. Making a folder is all that was seen: no save file was written.
  Every earlier "it can't" in that project had been inferred from a manifest, and from the wrong build (`:26-30`).
- **reap today:** its docs disagree. `docs/topics/install.md:211-217` and check 14 say it can only read the card;
  `docs/topics/retroarch.md:15-16` says it can read and write any folder by path. The system-files design on its
  branch keeps saves on internal storage "where RetroArch can write them".
- **Re-establish:** check 14, with one save made in a game.

**d. RetroArch keeps saves in a folder per core.** ✓ (the keys and their defaults are in reap's own scan)
- **Says:** `sort_savefiles_enable` and `sort_savestates_enable` are on by default, so saves land in
  `<saves>/Snes9x/`. With the two "by content" keys on instead, they land in `<saves>/snes/`, matching the ROM folders
  (`T/retroarch-saves-and-show-all.md:31-34`).
- **How:** source at v1.22.2, and seen both ways on the Nova, 2026-09-25.
- **reap today:** no doc or mapping mentions the four keys. On 2026-09-24 you chose "By ROM folder only" for the old
  project (same lines).
- **For you to decide:** whether reap should do the same. It matters before saves pile up in the first layout.

**e. The grant table's exact text exists, and shows a small gap.** ✓
- **Says:** `F/nova/dumpsys-activity-permissions.txt` holds 17 grants for 8 apps, seen on the Nova on 2026-09-22. Each
  grant takes three lines: its address, then its app, then `mode=… persisted=…`.
- **reap today:** the backlog and `docs/topics/devices.md:265-269` say no record holds this shape. reap's reader finds
  every folder in it. But it skips a grant marked `persisted=0x0` only when that is on the address's own line
  (`src/reap/device/facts.py:180`), and it is two lines below. So a grant that isn't kept would be read as a pick. No
  such grant is in the capture, so this is from reading, not a failure seen.
- **Re-establish:** the capture the backlog already plans for the Nova. The old file holds the card's id, so it must
  be cleaned before any use.

**f. PPSSPP gives the Nova its generic button map, not the Retroid one.** ✓
- **Says:** the `controls.ini` PPSSPP wrote has Cross on 96 and Circle on 97 (`F/controls.ini:6-7`), seen on the Nova,
  committed 2026-09-15.
- **reap today:** `plans/2026-10-18-phase-3-ppsspp-design.md:84-88` expects the Retroid map on the Nova and the RP5,
  and gives that as the reason for writing the binds. PPSSPP picks that map for a maker named `Retroid`
  (`tasks/2026-10-15-ppsspp-research.md:473-475`), and both devices call themselves `Moorechip`
  (`docs/topics/devices.md:86`). Writing the binds is still right for the Thor and the DMG.
- **Re-establish:** read `controls.ini` on the RP5 before the first `apply`. That closes two backlog lines.

### 2.2 Apps reap has no scan for

23 of the old project's 31 apps have no stored scan in reap. Eight are reap's defaults, four are in its catalog, and
eleven aren't in reap. The old notes replace the search in a new scanner's work (which files, which traps, what values
look like). They don't replace reap's scanner, its tests or its review.

**What each default app allows,** for the settings reap has today. "Private" means adb can't write it.

| app (system) | hotkeys | button layout | data folder | saves | file format |
|---|---|---|---|---|---|
| Vita3K (Vita) | none for a pad | **file** | **file**, a plain path | in the data folder | YAML, new to reap |
| Eden (Switch) | none | **file** | fixed | **file** | INI |
| Azahar (3DS) | private | private | first-run pick | in the data folder | INI, for display settings only |
| Cemu (Wii U) | private: menu and exit only | **file**, after one step in the app | fixed | in the data folder; one key moves them (`J/cemu.json:18`) | XML, new to reap |
| Xendroid (Xbox 360) | none | private | fixed | must stay where they are | TOML, display settings only |
| aPS3e (PS3) | none | private | fixed | not known | YAML, display settings only |
| DuckStation (PS1) | private | private | fixed | in the data folder | none reachable |
| Pico8 (PICO-8) | none | none | fixed, `Documents/pico8` | not known | none reachable |

`docs/topics/scanning.md:764` lists Azahar as "file". Everything reap sets today is private there, so "split" fits
better.

**Vita3K: the cheapest to add.**
- One table in one source file holds every key with its type and default. The first pass explained all 154 keys of a
  file the app had written (`T/discovery-vita3k.md:24-48`). Trap: defaults written as `1.0f` (`:52-56`).
- `config.yml` sits beside the `vita` folder, not inside it as the source suggests
  (`S/provisioning/apps/vita3k.py:19-22`; seen, Nova). One launch creates it.
- `controller-binds` is a list of 15 numbers, one for each SDL button. On the RP5 and the Nova in the Xbox arrangement
  nothing needs writing. The Thor and the DMG send the printed letter, so they need the face swap, `[1, 0, 3, 2, …]`
  (`S/provisioning/apps/vita3k.py:32-49`). Seen, Nova, 2026-09-19: Vita3K rewrote the list in its own style and kept
  the values (`T/finish-keybindings.md:93-95`). Nobody pressed a button in a game.
- `pref-path` moves the whole data folder and takes a plain path (`J/vita3k.json:16`). Written on the Nova, 2026-09-24
  (`T/_where-things-stand.md:70`). Whether games and firmware then worked there wasn't recorded.
- **The file must be edited line by line.** Loading and saving it with a YAML library changed 68 of its 181 lines, and
  turned the user folder `00` into `0` (`S/config_formats.py:648-674`).
- **reap would:** write a scanner on `cpp.py`, add a YAML handler (aPS3e and ARMSX3 need one too), and check a swapped
  list in a game.

**Eden: the most to gain.**
- **A value needs a partner line.** Each setting is a pair, the key and a `key\default` line (list entries have none).
  Eden ignores the value when that is `true` or missing (`T/per-system-config.md:173-178`; seen, Nova, 2026-09-13).
  When the value equals Eden's own default, Eden writes the partner back to `true` (`T/finish-keybindings.md:106-108`;
  `T/audit-work.md:99-103`, seen on its sister app Citron). So a tool that always writes `false` lists a change on
  every run. The old project never fixed that. reap stores each key's default, so it could write what Eden writes.
- **The bind form is complete:** buttons, d-pad and sticks, each naming the pad by its USB ids
  (`S/provisioning/apps/eden.py:42-85`). reap already stores every input it needs. Eden maps the pad itself only while
  no bind is set, so a tool that writes one has to write all 18 (`S/provisioning/apps/eden.py:61-66`). Kept by Eden
  after a relaunch (`T/audit-work.md:75-81`), never tried in a game: the device had no Switch keys.
- **Saves:** two keys look right, and only `[UI] Paths\save_directory` counts (`T/deferred-mappings.md:163-171`;
  source).
- **ROM folders** are picks. Eden deletes an entry it can't open and saves its file
  (`T/one-rule-for-bios-roms-saves.md:391-402`; source).
- **Scanner:** seven files joined, with three traps that would each give wrong keys (`T/discovery-eden.md:19-49`). It
  explained 602 of 603 keys.

**Azahar.**
- Hotkeys are private, and the names of the save and load keys are crossed in its own source: `hotkey_quickload` saves
  (`T/azahar-aps3e-binds.md:59-66`). It has a held modifier, and no menu or show-FPS action (`:95-97`). reap's by-hand
  lines name labels, so they should come from the app's screen, not from the key names.
- Its own template puts about 30 layout keys in a section it never reads (`T/discovery-azahar.md:46-64`), so a file
  from a device can't tell a scanner where a key goes.

**Cemu.**
- **Read again before using:** the old scan is of `SSimco/Cemu` 0.5, and the pack now installs the dual-screen fork
  (`docs/topics/pack.md`).
- The pad file exists only after you make a controller profile in the app once. Its form is known and was kept after a
  relaunch (`S/provisioning/apps/cemu.py:25-63`; `T/finish-keybindings.md:113-133`; Nova, 2026-09-19).
- Cemu ties that profile to the pad's Android descriptor, which can differ between two units in the retro arrangement
  ([2.4](#24-devices-and-models)).
- Read the code that writes the file, not the header: twelve keys once came out under the wrong element
  (`T/discovery-cemu.md:23-66`).

**Xendroid.**
- It has two TOML files, and one is a template it overwrites at every start. The one that counts is
  `xenia-canary.config.toml` (`T/audit-work.md:28-31`). `docs/topics/scanning.md:767` says only "TOML files".
- Its games folder is a plain path, so a correct pick never shows in Android's grant table
  (`T/check-picks-against-grants.md:32-37`).
- Moving its content folder would split saves from the profiles the app keeps (`T/small-discovery.md:34-48`).

**aPS3e.** Its binds are private, one number for each control (`T/azahar-aps3e-binds.md:32-39`). One reader serves
aPS3e, ARMSX3 and RPCSX. Sixteen of the values ARMSX3 wrote by itself differ from the defaults in its source
(`T/close-out-apps.md:71`). It was never set up on a device.

**DuckStation.** No public source, but with its debug logging on, one launch printed 279 settings with types and
values (`T/_where-things-stand.md:1150-1156`; Nova, 2026-09-17). 75 were logging's own. That is a ready method for
reap's device probe that wasn't run (`plans/2026-10-19-impl-06-model-probe.md`, Task 5). The settings still can't be
written.

**Pico8.** Nothing runs without your own `pico-8*raspi.zip`, in `Documents/pico8` (`J/pico8.json:3-12`; source).
reap's `plan` should say so.

**In reap's catalog, not defaults:** ARMSX1 and ARMSX3 share ARMSX2's setup and control names, so `armsx2.py` is the
place to start (`T/paths-from-source.md:344`, `D/keybindings.md:107`). ARMSX3 also needs the PS3 firmware installed in
its setup (`T/close-out-apps.md:70`; Nova, 2026-09-18). NetherSX2 and Xemu add nothing worth acting on.

**Not in reap:** Citron comes almost free with Eden, sharing its layout and its bind form. Redream's one-line pad
format is known from a file it wrote (`S/provisioning/apps/redream.py:27-45`). The other nine have nothing adb can
reach, or run systems reap doesn't have.

**My order for adding them:** Vita3K, Eden, Azahar, ARMSX1 with ARMSX3, Xendroid, Cemu (once its fork is read), aPS3e,
then Pico8 and DuckStation.

### 2.3 reap's open checks: what the old project already saw

All on the Nova unless the row says otherwise. "Answered" means it was seen to hold, on the app version of that week.

| check | what was seen | verdict | where |
|---|---|---|---|
| 10, storage access | RetroArch shows its two permissions granted and `LEGACY_STORAGE: allow`; a capped permission is missing from the list (seen on Eden) | answered | `T/retroarch-saves-and-show-all.md:20-25`, `:109-112` |
| 12, adb writes the SD card | folders made and files copied there, and used by apps | answered | `T/retroarch-saves-and-show-all.md:61-66`, `T/bios-seeding-layout.md:24` |
| 14, SD card by path | RetroArch made folders there ([2.1c](#21-facts-that-settle-or-contradict-something-in-reap-now)); the all-files half isn't separated from a pick | half, against reap's expectation | `T/retroarch-saves-and-show-all.md:72-83` |
| 16, an app saves over a file adb made | no trap on the card; internal shared storage not measured | half | `T/retroarch-saves-and-show-all.md:61-63` |
| 17, `library_name` folders | RetroArch's log named a shader preset in `config/Snes9x/` and an options file in `config/Mupen64Plus-Next/`; no `.cfg` override was logged | the folder rule holds for two cores | `T/retroarch-saves-and-show-all.md:81-83`, `T/install-libretro-cores.md:56-62` |
| 21, ARMSX2's picks in the grant table | ROM folder, data folder and BIOS source folder all listed | answered (2.6.9) | `T/one-rule-for-bios-roms-saves.md:583-592` |
| 22, ARMSX2 takes a data folder | its INI appeared in the picked folder | answered (2.6.x) | `T/per-system-config.md:380-386` |
| 25, Dolphin's first launch makes its files | yes, with no tap, within 20 seconds; **`GCPadNew.ini` is an empty file** until a pad is set | answered | `T/keybindings-and-hotkeys.md:361-365` |
| 26, the pad is controller 1 | the pad is number 1 and everything else 0, in every arrangement, on all four models ✓ | answered | `F/rp5/xbox/dumpsys-input.txt`, `F/thor/`, `F/nova/`, `F/dmg/` |
| 27 and 30, Dolphin and binds | a pad file Dolphin wrote itself, to compare reap's form with; written values kept after a relaunch | in part | `F/dolphin-GCPadNew.ini:1-28`, `T/finish-keybindings.md:132-134` |
| 32, Flycast's first launch | an empty `emu.cfg`, no `mappings` | answered | `T/keybindings-and-hotkeys.md:367-370` |
| 33, Flycast's pad file | made by one press, even a simulated one | answered for the Nova | `T/finish-keybindings.md:101-104` |
| 35, Flycast and reap both write it | values kept after a relaunch | in part | `T/finish-keybindings.md:97-105` |
| 39, trigger order | the DMG half: key first, in the same report ✓ | in part | `F/dmg/getevent-presses.txt:27-28` |

Check 11 (Cemu after Home) wasn't tried; launching alone made no `settings.xml` (`T/per-system-config.md:290-294`).
There is nothing for checks 8, 18 to 20, 23, 24, 28, 29, 34, 36 to 38 and 40 to 45.

### 2.4 Devices and models

reap already has the identities and pads. New:

| fact | how, when | where | use |
|---|---|---|---|
| The Nova's M1 and M2 send ordinary keys, 98 and 101, in both arrangements. The RP5 and the Thor have no back buttons | seen, 2026-09-20; one unit | `old:discovered/device_specs.yaml:101-102`, `T/discover-retroid-pocket-5.md:30`, `T/discover-ayn-thor.md:23` | the backlog's "do M1/M2 become slots" |
| The DMG's extra buttons (LC, RC, "=") reach no app: its layout file drops them | seen, 2026-09-19 | `T/discover-ayaneo-pocket-dmg.md:96-104` | don't offer them |
| The DMG turns its pad off with the screen, and Wi-Fi two minutes later | seen in its log, 2026-09-19 | `T/discover-ayaneo-pocket-dmg.md:52-64` | wireless adb will drop |
| A Retroid pad's descriptor isn't stable in the retro arrangement: it shares an id with a virtual mouse, and which gets which varies. The Nova's and RP5's are swapped | seen, plus Android's source | `D/keybindings.md:186-190` | matters for apps that name a pad by it (Cemu, Redream) |
| Changing the controller style creates three settings that weren't there before, and an absent one means `0` | seen, by comparing 283 settings | `T/keybindings-and-hotkeys.md:159-167`, `:202-210` | reap has this; it confirms it |
| The Thor's bottom screen lists 120 Hz and 60 Hz modes ✓ | seen, 2026-09-19; the unit was pinned to 60 | `F/thor/dumpsys-display.txt:2` | answers a question in the display research |
| The DMG's chip may not have the same GPU as the Nova's: Mesa lists it separately | source, 2026-09-19 | `D/gpu-drivers.md:124`, `:254` | `docs/topics/defaults.md:226` calls the family Adreno 740; check on a DMG |
| Retroid Pocket 6 and Odin 2 are the same chip family as the Nova; Odin 3 unknown | asserted, from published specs | `old:discovered/device_specs.yaml:202-230` | a hint for new models |

Screens belong to the display research thread, which has them. The GPU driver guide (`D/gpu-drivers.md`) is by its own
account out of date within weeks, and nothing in it was measured.

### 2.5 Android and adb

| fact | how, when | where | reap today |
|---|---|---|---|
| **With the screen asleep or locked, RetroArch's process starts and its game side never does:** no log, a black screenshot | seen twice, Nova, 2026-09-17 and 09-25 | `T/keybindings-and-hotkeys.md:611-613`, `T/retroarch-saves-and-show-all.md:66-70` | launches RetroArch and first-run apps and doesn't look. It could ask you to wake the device first |
| **RetroArch's log names every file it uses** (config, options, remap, shader, save path) when started with `CONFIGFILE` and verbose logging; without `CONFIGFILE` it stops after four lines | seen, 2026-09-17 | `T/keybindings-and-hotkeys.md:603-616` | a way to run check 17, and later display checks, with no taps |
| **`sendevent` as the adb user makes a real button press** | seen, 2026-09-19 | `D/keybindings.md:163-164`, `T/finish-keybindings.md:101-104` | reap asks you to press a button for Flycast's pad file. This is automation, so it's your call |
| `dumpsys package` says `notLaunched=true` until an app's first start | seen, 2026-09-14 | `S/adb.py:571-585` | would tell "never run" from "keeps nothing here", which the backlog finds hard |
| `monkey` reports success and starts nothing for an app that is also a home screen | seen with Daijishō | `S/adb.py:516-534`, `:594-600` | reap launches with `monkey` (`src/reap/settings/step.py:484`). ES-DE is a home screen too, though reap doesn't launch it today |
| All-files access doesn't mean a path works: Eden holds it and still takes only a picked folder | source, 2026-09 | `T/one-rule-for-bios-roms-saves.md:366-381` | Eden's scan has to hold both facts |
| RetroArch's folder settings open its own browser, never Android's picker, and a picked address would reach the cores as raw text | seen and source, 2026-09-22 | `T/one-rule-for-bios-roms-saves.md:616-632` | don't plan on a pick for RetroArch |
| A folder adb makes as an app's own `Android/data/<app>/files` stops the app writing at all | seen, 2026-09-13 | `T/per-system-config.md:215-219` | the system-files design already refuses this |
| Copies from a Mac carry hidden `._` files: 118 of 233 "BIOS files" on one device were these | seen, 2026-09-18 | `S/adb.py:374-380` | the system-files design already skips them |
| adb commands need a time limit: 30 seconds, or 600 for copies | after a hang | `S/adb.py:132-137` | the backlog has "no adb timeout" |

### 2.6 Apps reap has already scanned

The old key lists add nothing: reap's scans are as new or newer, and fuller. The device facts are in 2.1 and 2.3. What
is left:

- **How each app writes true and false,** for the raw keys reap doesn't write yet: Flycast `yes`/`no`; Dolphin and
  PPSSPP `True`/`False`; RetroArch, ES-DE, Eden, Vita3K, Cemu, Azahar and Xendroid `true`/`false`. Mostly from files
  the apps wrote (`T/canonical-settings.md:86-99`, `:121-137`). reap would have each scanner read it.
- **PPSSPP's Fast-forward has three bindings by default,** and writing one drops the two for the analog trigger
  (`T/keybindings-and-hotkeys.md:390-393`; seen, 2026-09-14). The fault is small, but `plan` could say so.
- **RetroArch recognises neither name of the Retroid pad** and falls back to its built-in map, by position
  (`T/finish-keybindings.md:49-60`; seen, Nova, 2026-09-19). That supports the face binds reap writes.
- **Your wish for GameCube:** when you bound a pad in Dolphin yourself, you asked for the buttons by letter, not by
  position. On the Nova that puts A on the right (`T/finish-keybindings.md:115-119`, 2026-09-19). reap's default puts
  A at the bottom. `apps.dolphin.settings.controls.layout: nintendo` would give the other.
- **ES-DE's artwork** goes in `<its data folder>/downloaded_media/` when nothing is set (`T/discovery-esde.md:76-92`;
  source and seen). Useful if reap ever copies a library.

### 2.7 Cores and systems

- **Core options:** 93 cores, 2,454 options, each with its default and allowed values (`old:discovered/cores/`). 17 of
  reap's 24 cores have them. Five declare theirs another way, and two were never read. The display research has
  already compared the counts, so what is left to use is the traps: decoy header files, two versions in one file, and
  keys built from a prefix kept elsewhere (`T/retroarch-cores.md:34-61`).
- **Options written by a tool were seen to work:** RetroArch's log named the file and rendered at the size it set
  (`T/install-libretro-cores.md:56-67`; Nova, 2026-09-17).
- **Native sizes:** 40 rows, over 24 cores and 6 apps, each with its source (`natives` in those documents). They cover
  the systems of 21 of reap's 24 cores.
- **A class for each of the 49 systems:** television, handheld or 3D (`old:src/emulation/systems.py:58-117`), which a
  default shader needs.
- **Which systems a core says it runs,** from libretro's own files (`old:src/emulation/systems.py:130-175`). The old
  project refused a core that didn't run its system. reap checks that a core is one it knows, not that it runs that
  system.
- **RetroArch's menu names:** 591 keys with the name its menu shows, and 28 lists of value names, with how to read
  them (`T/ui-name-in-the-store.md:46-64`). reap's RetroArch scan has no names. They would let a by-hand line or a
  guide say what you see.

### 2.8 System files

For the system-files thread, which is well past this. The old project never built a table of names, sizes or
checksums.

- **DuckStation's BIOS folder** is `Android/data/com.github.stenzek.duckstation/files/bios`, made at its first start
  and named in its log (`J/duckstation.json:3-13`; seen, Nova, 2026-09-14). The system-files research calls it
  unknown. adb copied files into it; whether DuckStation then listed them wasn't checked. If it does, PS1 needs no
  step from you.
- **Cemu writes a placeholder `keys.txt`** when it finds none (`S/provisioning/apps/cemu.py:68-91`; source). "Never
  over a file already there" would then keep the placeholder and leave yours out. See concept 11.
- **Where the apps to come look:** Eden in `keys/` and `nand/system/Contents/registered/`, Azahar in `sysdata/` in its
  picked folder, Cemu at the top of its folder, and all of these took a copy by adb (`T/bios-seeding-layout.md:24`;
  Nova, 2026-09-18). No game was started from them.
- **Not a copy:** PS3 and Vita firmware is installed inside the app (`J/vita3k.json:3-14`).

### 2.9 What not to use

- Anything in the old README about RetroArch and the SD card, or Flycast's older pad file format.
- Its hakuX facts, from before that app's rewrite at 1.0, and its ARMSX2 INI settings, which ARMSX2 now overwrites.
- `F/Dolphin.ini`, edited by hand; its first line says so.
- The resolution limits for each chip: "a declared label, not a measurement" (`old:config/performance.yaml:13-16`).
- "Verified" beside a bind. It means the app kept what was written. No bind was ever recorded as tried in a game.

## 3. Capabilities

What the old project does for a person that reap can't yet. "Works" is judged from the code, its tests and any
recorded result.

| # | what you'd notice | how, in outline | does it work | in reap |
|---|---|---|---|---|
| 1 | **Core options set for each system** | a file for each core and ROM folder, checked against the core's own list (`S/provisioning/apps/retroarch.py:458-481`) | yes: seen, Nova, 2026-09-17 | Status, core options; the display thread |
| 2 | **Shaders for each system,** with their settings and stacked presets | installs the shader pack, writes a preset for each ROM folder, checks each setting's name (`S/provisioning/apps/retroarch.py:37-124`, `S/provisioning/shaders.py:95-193`) | plain presets seen, 2026-09-17. A stacked preset was found by RetroArch on 2026-09-25, not judged by eye | Planned, Display |
| 3 | **Your BIOS files copied into each app** | from a folder for each system, never over a file (`S/provisioning/configure.py:56-163`) | copied, Nova, 2026-09-18; no game started | Planned, System files |
| 4 | **"You picked the wrong folder"** | compares each folder you were told to pick with what the app holds (`S/provisioning/readiness.py:930-1019`) | yes: it found ARMSX2 on the PS1 folder, 2026-09-22 | half there; concept 1 |
| 5 | **One list of everything set for you and everything left to you,** with the reason, no device needed | worked out from the stored facts (`S/provisioning/readiness.py:532-927`) | yes, well tested | no match; concept 2 |
| 6 | **Buttons mapped in Eden, Citron, Vita3K, Cemu and Redream** | each app's own form ([2.2](#22-apps-reap-has-no-scan-for)) | kept by the apps; never pressed in a game | features 12 to 14, once each has a scan |
| 7 | **One number for resolution in every app** | the screen size times your number, in each app's own unit (`S/provisioning/apps/base.py:72-196`) | the sums are tested; seen for N64 only | Planned, Display; concept 5 |
| 8 | **Whole-number scaling where it fits** | on when at most a tenth of the height is lost (`S/config_layers.py:286-300`) | tests only | Planned, Display; concept 6 |
| 9 | **Vulkan or OpenGL, one choice for every app** | each app's own word for it (`old:config/base.yaml:16-23`) | seen for RetroArch and PPSSPP, 2026-09-17 | no match; would sit with Display |
| 10 | **An app's own keys, written** | checked, put in the right file, spelled its way (`S/provisioning/apps/base.py:665-720`) | yes | feature 12; the backlog says raw keys are never written |
| 11 | **Android settings,** such as the refresh rate and screen timeout | written and read back (`S/provisioning/android_settings.py:6-34`) | yes, simple | no match |
| 12 | **"Which key did that change?"** | takes a copy, you change one setting, it shows what moved (`S/discovery/capture.py:136-264`) | yes: how Dolphin's and Cemu's forms were learned | the device probe, not run (backlog, impl-06 Task 5) |
| 13 | **A config written from the connected device** | reads the model, storage and ROM folders and suggests a profile (`S/provisioning/adopt.py:15-114`) | tested | no match |
| 14 | **Groups of systems, and a list of every pack app** | `level-3` and the like; a catalogue to copy ids from (`S/provisioning/catalog.py`) | tested | no match; you list systems in reap |
| 15 | **Controls changed for one system in RetroArch** | remap files (`S/provisioning/apps/retroarch.py:381-414`) | loaded, 2026-09-17 | done another way (override files, impl-09) |
| 16 | **Performance limits for each chip family** | a file of limits (`old:config/performance.yaml`) | guesses, by its own note | the tier exists (feature 2); the values would be new |
| 17 | **Clear an app so it asks for its folder again** | `reset` (`S/provisioning/launch.py:118-149`) | yes | against feature 10; see "leave" below |

**Expected, and not there:**
- **Taps driven over adb: none.** `S/automation.py` only decides whether a setting can be written. The one time an
  agent tapped through an app, to check that a value had been written, you stopped it: "The taps are not sustainable",
  because the point is "to be repeatable" (`T/audit-work.md:148-153`, 2026-09-23). That was about checking, not about
  a feature. It still bears on reap's planned automation route (`impl-10`), and the old project has nothing to offer
  there.
- **GPU drivers:** a guide to read, no code.
- **Putting a changed file back:** it keeps copies, and has no command to restore one. reap is the same.
- **Your other devices:** MinUI, muOS, Batocera and the rest are only in the copying half, which is copy-library now.

## 4. Concepts for review

Each is an idea, not code. "Fits" is tested against the feature or rule named. None is adopted by this report.

### What you decided

On 2026-12-22, after this report: on cards, and before that in the display thread. Nothing is built yet.

| concept | your answer | when |
|---|---|---|
| 1, folder picks | keep listing a pick until the app holds the right folder, and name a wrong one | before the RP5 run, once system files has merged: both change `settings/moving.py`, `places.py` and `step.py` |
| 2, why by hand | one line for each reason, under the list | the next change to the settings step |
| 3, seen working | in each app's mapping: which settings, on what app version, device and date. The scan says when the app has moved on | before the RP5 run, which gives the first entries |
| 4, expected output in the tests | no | – |
| 5, 6 and 9: resolution, whole-number scaling, true and false | decided in the display thread, as its decisions 9, 7 and 4 | the display work |
| 7, which settings are shared | aspect ratio is in, with four values (the display thread). The old project's list of 17 is background for that design | the display work |
| 8, scans against the apps' own files | once, on the RP5, for the five apps whose files adb can read. Something is built only if a name is missing | the RP5 run |
| 10, what an app can't do | track it, but nobody types it: a scanner writes it for an app reap can scan, and for the others it comes from someone using the app | the display work, before its settings are added |
| 11, Cemu's placeholder | nothing to add: the approved system-files design already says that the file differs, and to delete it to have yours copied | when Cemu is added |
| 12, closed apps | waits until one matters | – |

### Worth your review

**1. Tell you when you picked the wrong folder.**
- **What:** `plan` keeps a pick in its list until the app holds the right folder, and names a wrong one:
  `pick …/ROMs/ps2 as armsx2's roms folder (it has ROMs/psx)`.
- **Solves:** after the first `apply`, `plan` says nothing about a pick, whether you made it right, wrong or not at
  all. I ran all three for ARMSX2 on the tests' simulated device on 2026-12-22. A wrong pick happened in the old
  project (`T/check-picks-against-grants.md:62`). The RP5 run's goal is a second plan that says "nothing to do", so it
  could pass with a pick missing.
- **Fit:** features 1 and 11. reap lists an instruction once because it usually can't check it. Here it can: all eight
  scanned apps that have a pick keep it in Android's grant table or in a key reap reads.
- **To change:** a pick reap can read is no longer recorded as listed. A folder you keep elsewhere on purpose stays in
  the list until your config says so.

**2. Say why each by-hand step is by hand.**
- **What:** each instruction carries its reason: the setting is private, only the app's picker can grant the folder,
  or the app has no such key.
- **Solves:** "why can't reap do this?", and whether a step is a limit of the app or work reap hasn't done.
- **Fit:** features 11 and 13. The stored scan already knows the reason, so it is worked out and never typed.
- **To change:** one line for each reason, printed under the list when it has such steps. Every app's steps share the
  same two reasons today: the app keeps the setting where adb can't write, or only you can give it a folder.

**3. Record that a setting was seen working.**
- **What:** for each app and setting, the app version, device and date someone saw it take effect in the app.
- **Solves:** reading a file back proves the bytes landed, not that the app uses them. Shaders were "applied" for four
  days with none ever loading (`T/graphics-backend.md:63-66`). You asked for this on 2026-09-23: "some state that
  keeps track that a setting actually gets set on a device" (`T/verify-writes.md:26-41`). It was never built.
- **Fit:** feature 11 exactly. reap's open checks do this by hand, by check rather than by setting.
- **To change:** a block in each app's mapping, beside `reviewed`. Code can check that the settings it names exist,
  and say when the app is newer than what was seen. That someone really looked is on trust.

**4. Keep what `plan` would write, for each target model, as a file in the tests.** You said no: it's the first row
under "Leave it", below.

**5. One number for resolution, in every app.** For the Display revision.
- **What:** you say how sharp, and reap works out each app's value from the screen and the app's native size.
- **Solves:** the apps use six different units for it (`old:README.md:373-378`).
- **Fit:** feature 12, settings in reap's own terms. The part that limits it for a slow chip breaks feature 11 unless
  marked unverified, since nobody measured it.
- **To change:** the screen becomes a stored fact for each model, and the limits are measured or left out.

**6. Whole-number scaling only where it fits.** For the Display revision.
- **What:** turned on for a system when the picture fills at least nine tenths of the height.
- **Solves:** the right answer differs for each system and screen.
- **Fit:** features 2 and 12, if it sets a default you can override, and `config show` can say where the value came
  from.
- **To change:** a default that is worked out is new for reap: its tiers hold values, not rules.

**7. A rule for which settings are shared across apps.** For the Display revision.
- **What:** a setting joins reap's list only if most apps have it and mean the same thing by it.
- **Solves:** settings that look shared and aren't. The old project weighed 17 candidates. It took three: vsync,
  whole-number scaling and show FPS. It refused aspect ratio, because each app has its own list, along with frame
  skip, filtering, rumble and fast-forward speed (`T/canonical-settings.md:64-84`).
- **Fit:** your own rule that a new value must share its field's point of view. `docs/spec.md`'s Planned section names
  aspect ratio as one of the Display settings.
- **To change:** a line in `docs/topics/settings.md`, "Adding a setting". Aspect ratio may still work with two or
  three values every app can take.

**8. Check each scan against a file the app itself wrote.**
- **What:** every key in a real `ppsspp.ini` or `emu.cfg` from a device must be in the stored scan.
- **Solves:** a scanner and its test share one author's mistake. 27 of 111 Flycast keys were invented, and 16 tests
  passed. A file from the app caught it on the first run (`D/architecture-history.md:464-494`).
- **Fit:** feature 13. reap's sweep catches files it doesn't read, not keys it reads wrongly.
- **To change:** nothing in reap yet: one throwaway comparison on the RP5, of key names only. Private files can't be
  read this way. If it finds a missing name, the same check is worth having for each new app's first scan.

**9. Spell raw keys the app's way.**
- **What:** the scan records how a file writes true and false, and reap uses it when you set an app's own key.
- **Solves:** you write `true`, Flycast saves `yes`, and every `plan` after that lists a change.
- **Fit:** feature 1. The backlog already names this for the plan that writes raw keys; the facts are in
  [2.6](#26-apps-reap-has-already-scanned).
- **To change:** a fact for each file in the stored scan, so a format change.

**10. Track what an app can't do.**
- **What:** for each shared setting an app has no way to do, reap knows that it was looked for, and where. A setting
  nobody has looked at yet shows as that.
- **Solves:** a gap nobody checked reads the same as a gap in the app. Seven apps' mappings have 23 of these today,
  and the display work adds six settings.
- **Who writes it:** your answer, and the part the old project got wrong. For an app reap can scan, the scanner. For
  the others, someone using the app, with its version, the device and the date, as in concept 3. I had proposed a
  reason typed into each mapping, which is what filled the old store with prose nothing checked
  (`T/audit-work.md:153-155`).
- **Fit:** features 11 and 13, and reap's rule that its data comes from the scanner. One scanner does this already:
  Dolphin's stops if the Android app ever names hotkeys (`src/reap/scan/apps/dolphin.py:682-683`). RetroArch's,
  PPSSPP's, Flycast's and ARMSX2's scans hold every action the app can bind, so what is missing from them can be
  worked out.
- **To change:** its design belongs with the display work. One limit: a scanner can list everything an app has, but
  not know that ARMSX2's "Cycle Perf Stats (OSD)" is reap's show FPS. Someone still matches the names once, in the
  mapping, as now.

**11. Replace an app's own placeholder file.** For the system-files design.
- **What:** if Cemu's `keys.txt` is exactly the example Cemu writes, your file may replace it.
- **Solves:** otherwise "never over a file already there" leaves your Wii U keys out for good.
- **Fit:** it breaks feature 10 as written. It would need a named exception, matched on the exact content.
- **To change:** the alternative is a by-hand line: "delete Cemu's `keys.txt`, then run reap again". I'd start with
  that.

**12. Find a closed app's keys by watching what changes.**
- **What:** reap takes a copy, you change one setting in the app, and it shows the key. For DuckStation, its own log
  lists them.
- **Solves:** apps with no public source.
- **Fit:** feature 13's device probe, which only reads.
- **To change:** nothing until a closed app matters enough. DuckStation's keys can't be written anyway.

### Leave it

| idea | why not |
|---|---|
| **A committed list of what reap would write to each device** (`old:tests/test_golden.py`) | I recommended it, and you turned it down: it's the old project's "golden" test, and that project "built up a huge amount of tests that tested nothing". Six deliberate breaks once left all 514 of its tests green (`T/_where-things-stand.md:1249-1250`) |
| **Acting unless you say `--dry-run`** | breaks feature 1: you see every change before it happens |
| **`reset`, clearing an app's data to undo a wrong pick** | breaks feature 10: reap never clears an app's data. An instruction naming Android's own "Clear storage" would do |
| **Extra levels for refresh rate and screen size** (`old:config/display.yaml`) | breaks feature 2's seven tiers. A screen is a fact about a model, so the model profiles hold it |
| **Named looks and light or heavy shader pairs** (`S/config_layers.py:215-237`) | an eighth level under another name, and a second way to say "chipset profile". A look could be offered as ordinary config to copy |
| **A Python class for each app** (`S/provisioning/apps/`) | breaks the rule that the settings code names no app. Good to read for each app's format only |
| **One file for each app with both scanned and hand-typed facts** (`J/`) | reap splits them: the scan is generated, the mapping is written. The old project's hand-typed half filled with prose nothing checked (`T/prose-citations.md`) |
| **Copying a whole mixed BIOS folder when it can't tell what is whose** (`S/provisioning/configure.py:17-22`) | put 110 MB of other systems' files into DuckStation (`T/android-bios-staging.md:77-79`). A folder for each system is the answer |
| **A page grading how well each fact is known** (`D/emulator-coverage.md`) | nothing read it, and it blocked correct changes three times in a day (`D/architecture-history.md:397-405`) |
| **Keeping copies of apps' source in the repository** (337 files) | reap's git cache does the same job without them |
| **Backups beside each file on the device** | they pile up. reap keeps the original on the computer |
| **Writing a config from the device** (`adopt`) | reap never writes your config. Printing a suggestion would fit, but a near-empty config already works |

## 5. The old project's own lessons

| what went wrong there | evidence | does reap guard against it |
|---|---|---|
| **"Applied" meant "written", not "working".** Shaders for four days; Flycast's hotkeys in a form its file ignored; eight settings that claimed a value and wrote none | `T/graphics-backend.md:63-66`, `T/finish-keybindings.md:84`, `T/mappings-that-write-nothing.md:9-12` | **Partly.** Open checks and read-back. Nothing says which settings were seen working (concept 3) |
| **A fact copied from a summary lost something.** The trigger keys were in the raw captures, and only the axis was carried over | [2.1a](#21-facts-that-settle-or-contradict-something-in-reap-now) | **Not then:** reap imported the summary. Its own probe keeps the raw output beside the facts |
| **An inference repeated until it read as measured.** "RetroArch can't write the card" stood in four places, from the wrong build's manifest | `T/retroarch-saves-and-show-all.md:26-30` | **Partly.** reap reads access from the APK. But `docs/topics/install.md` "By volume" carries the same claim, marked unchecked, while `docs/topics/retroarch.md` says the opposite |
| **The machinery outgrew its purpose.** 1,121 known settings, 42 written; seven ways to grade a fact | `D/architecture-history.md:18-39` | **Partly.** Scans store every key and mappings use few. That is by design, but nothing counts it |
| **One file held everything, then moved three times in a week.** 8,069 lines on 2026-09-16, split into others of 3,553 and 2,620 lines, each gone within days | git history of `configure_android_device.py`, `emulator.py`, `adapters.py` | **Yes** for direction (`tests/test_architecture.py`). No limit on size |
| **One field answered two questions.** "Can adb reach it" was asked of an app's settings and its folders together, so DuckStation got a setting written to a file it never reads | `D/architecture-history.md:157-200` | **Yes.** Each place has its own facts, and each setting its own route |
| **A default stated a fact nobody had checked.** 11 of 17 apps claimed a fixed folder | `D/architecture-history.md:209-218` | **Mostly.** Facts can be `null`, and `plan` says "unverified". Worth watching when a schema field gets a default |
| **The same fact in many places drifted.** The list of commands in five; the by-hand list said 6 apps when the tool said 21 | `D/architecture-history.md:71-88`, `T/spec-automation-and-manual.md:33-37` | **Partly.** "One fact, one topic doc" is a rule, not a test. The backlog already lists breaks |
| **Line numbers in docs rotted.** 19 of 73 were wrong at one check | `T/_where-things-stand.md:479-483` | **Partly.** reap's docs hold few. Its backlog and plans hold many, stale since `refactor-split` |
| **The index of everything became its own project.** 1,321 lines, and it couldn't say what was next | `T/_where-things-stand.md:39` | **Watch it.** `tasks/backlog.md` is 579 lines and only grows until someone closes lines |
| **Tests checked the author's own idea of the input.** Six deliberate breaks left 514 tests green | `D/architecture-history.md:471-494`, `T/_where-things-stand.md:1249-1250` | **Partly.** A real file from an app would help (concept 8). reap has 1,327 test functions to that project's 905. Single changes were checked by breaking the code; the whole suite never has been |
| **An agent's guess was written down as your decision** | `T/core-systems.md:22-28` | **Yes,** as a memory rule. Task files still mix both under "Decisions" |
| **Side work took over.** The library-layout scan was tried four times before you stopped it | `T/_where-things-stand.md:14` | **Yes.** Copying is outside reap |

## 6. What this survey can't tell you

- **Nothing here was re-checked upstream.** Facts are the old project's, and the apps have moved since September.
  Dolphin, PPSSPP, ARMSX2 and hakuX already have.
- **Only the Nova was ever set up.** The RP5, the Thor and the DMG were probed for their controllers and no more.
- **Not read:** 20 of its 32 scanners, most of its plans, and its copies of app source, as counted in [section
  1](#what-was-read). If you want an app added, its scanner there is worth reading first, for the traps.
- **Its rules and instructions** were read as history. None is proposed for reap.
