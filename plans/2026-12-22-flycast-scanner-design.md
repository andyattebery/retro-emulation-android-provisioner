# Flycast's scanner and mapping: design view before the plan

Written 2026-12-22, from `tasks/2026-12-22-flycast-research.md` (Flycast `v2.7`, commit `5aa091fd`), for
`plans/2026-12-22-gc-ps2-rp5.md`. Flycast runs `sega_dreamcast` and `sega_naomi`. Revised the same day after the
cross-check with the other designs: the game folders ([decision 3](#decisions-for-you)), the order of stage 2, and the
[BIOS facts](#for-the-system-files-design).

**Approved 2026-12-22,** every decision as recommended. Stage 1's plan is `plans/2026-12-22-flycast-scanner.md`; its last
section lists what it changed from this view, and the lines below are corrected to match.

## What you should know first

1. **`emu.cfg` holds none of the hotkeys or binds.** They are in a second file, one per pad name:
   `mappings/Android_<pad name>.cfg`. adb can reach both.
2. **On the RP5 in the `xbox` arrangement, the face buttons are already right** with Flycast's own default map. They
   are swapped on the Thor, the Pocket DMG and in every `retro` arrangement.
3. **The home folder can't be moved.** Two of reap's docs say it can. v2.7 has a private preference for it and nothing
   in the app that changes it.
4. **Flycast creates the pad file at the first button press,** not at launch, so reap can't make it appear by starting
   the app.
5. **A game started from ES-DE opens only if Flycast was given a folder that covers it.** Flycast uses ES-DE's link as it
   comes. By ES-DE's guide, that folder must be the system's own, so you'd pick two: `ROMs/dreamcast` and `ROMs/naomi`.

## The proposal in short

Two stages, each mergeable alone:

- **Stage 1:** the scanner, the stored scan and a mapping whose hotkeys and layout are by hand. The only shared
  code it touches is one line in the list of scanners.
- **Stage 2:** reap writes the hotkeys and the four face binds into the pad file. It needs one format handler, one
  encoder and two small general changes to the settings step.

You see the difference on a fresh RP5:

| | by hand, stage 1 | by hand, stage 2 |
|---|---|---|
| hotkeys | 5 chords, each captured in Flycast's mapping screen | press one button once, then run `reap apply` again |
| face buttons | nothing on the RP5 in `xbox`; 4 binds on the Thor and the DMG | nothing |
| game folders | pick `ROMs/dreamcast` and `ROMs/naomi` | the same |

## Pieces

| piece | owns | stage |
|---|---|---|
| `reap.scan.apps.flycast` and `flycastoptions` (new) | Flycast's facts, from 25 named files; every other native file is only searched for a new option or a new home folder | 1, extended in 2 |
| `flycast.scan.json`, `flycast.yaml` (new) | the stored scan and the mapping | 1, extended in 2 |
| `android.sweep` (exists, from P2) | that no other file touches SharedPreferences. Flycast gives it a `Layout` whose Gradle settings file is in a subfolder | 1 |
| `reap.settings.formats` | `flycast_mapping`: the pad file, read and written by action | 2 |
| `reap.settings.encoders` | `flycast_binding`: a button or a chord in Flycast's form | 2 |
| `reap.settings.places` | fills `{controller}` in a file's path with the pad's name | 2 |
| `reap.settings.step` | gives `places` that name, and asks for a button press where the binds file is missing | 2 |

## A scan, step by step

```
reap-scan apps scan flycast
1 newest(cache)   the release the pack resolves                        -> v2.7 (5aa091fd)   (decision 6)
2 fetch           shallow, blob-less, then the files the scan reads, in one go
3 scan(tree)      core/cfg/option.cpp, option.h              -> 145 emu.cfg keys under Android's #ifs
                  core/types.h, hw/maple/maple_cfg.h, debug/gdb_server.h -> the two enums, one default
                  core/cfg/cfg.cpp, ini.h, ini.cpp           -> the file's name, yes/no, foreign entries kept
                  core/oslib/oslib.cpp, stdclass.cpp         -> BIOS, saves, states: where, and which key moves each
                  core/hw/flashrom/nvmem.cpp, emulator.cpp,
                    hw/naomi/naomi_roms.cpp, naomi_cart.cpp  -> the BIOS files' names and size
                  core/ui/settings_general.cpp, AndroidStorage.java -> the two picked folders, the kept grant
                  Android.cpp, BaseGLActivity.java, Config.java, Emulator.java -> the home folder and its preference
                  core/input/mapping.cpp, gamepad_device.cpp, android_gamepad.h -> by_keycode, no modifier;
                                                                                    stage 2: the pad file and its 46 actions
                  flycast/build.gradle.kts                   -> com.flycast.emulator, no flavor, 35
                  the release's tag                          -> version v2.7: no file of the source says it
                  every built .java file                     -> no other file touches SharedPreferences
4 compare         against the stored scan, or counts only
```

What happens when a release reshapes something:

| fact | if it changes |
|---|---|
| a key added, renamed or given another default | New, Gone or Changed |
| an `Option<…>` line that doesn't parse, an unknown C++ type, an `#if` on an unknown macro | **scanner problem** |
| a third option class like `RendererOption` | **scanner problem** |
| the home folder gains a mover: anything new that sets it, or its preference, in any native or Java file | **scanner problem** |
| a BIOS lookup, the picker, the pad file's name | **scanner problem**; a new BIOS name is Changed |
| a new file using SharedPreferences | **scanner problem** (the sweep) |

## File formats

Both samples were loaded through reap's own code (`save_stored`, `load_stored`, `load_mapping`, `check_mapping`).
Stage 1's passes unchanged; stage 2's passes once the two new names are in the vocabularies. The counts come from the
research; the real output comes from the pre-flight.

**`flycast.scan.json`**, abridged; stage 2's lines marked ⟵:

```json
{
  "format": 5,
  "app": "flycast",
  "build": {"package": "com.flycast.emulator", "flavor": null, "target_sdk": 35},
  "source": {"repository": "https://github.com/flyinghead/flycast.git", "release": "v2.7", "commit": "5aa091fde632fb332c8d8c34e280d62dc951954c"},
  "version": "v2.7",
  "places": {
    "arcade_saves": {"kind": "folder", "purpose": "saves", "at": [{"base": "data", "path": "data", "when": "always"}], "moved_by": [{"by": "key", "file": "emu.cfg", "key": ["config", "Dreamcast.SavePath"]}]},
    "bios": {"kind": "folder", "purpose": "bios", "at": [{"base": "data", "path": "data", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}], "holds": [{"name": "dc_boot.bin", "sizes": [2097152]}, {"name": "naomi.zip"}, {"name": "hod2bios.zip"}]},
    "com.flycast.emulator_preferences.xml": {"kind": "file", "format": "preferences", "keys_from": "own", "at": [{"base": "private", "path": "shared_prefs/com.flycast.emulator_preferences.xml", "when": "always"}], "moved_by": []},
    "data": {"kind": "folder", "purpose": "data", "at": [{"base": "app_external", "when": "always"}, {"base": "private", "when": "fallback"}], "moved_by": []},
    "emu.cfg": {"kind": "file", "format": "ini", "keys_from": "own", "keeps_foreign": true, "at": [{"base": "data", "path": "emu.cfg", "when": "always"}], "moved_by": []},
    "pad_map": {"kind": "file", "format": "flycast_mapping", "keys_from": "own", "keeps_foreign": false, "at": [{"base": "data", "path": "mappings/Android_{controller}.cfg", "when": "always"}], "moved_by": []},   ⟵
    "roms": {"kind": "folder", "purpose": "roms", "at": [{"base": "none", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}]},
    "states": {"kind": "folder", "purpose": "states", "at": [{"base": "data", "path": "data", "when": "always"}], "moved_by": []},
    "vmus": {"kind": "folder", "purpose": "saves", "at": [{"base": "data", "path": "data", "when": "always"}], "moved_by": [{"by": "key", "file": "emu.cfg", "key": ["config", "Dreamcast.VMUPath"]}]}
  },
  "input": {"autodetect": "by_keycode", "modifier": null},
  "systems": null,
  "keys": [
    {"file": "com.flycast.emulator_preferences.xml", "key": ["home_directory"], "type": "path"},
    {"file": "emu.cfg", "key": ["achievements", "Token"], "type": "string", "default": "", "secret": true},
    {"file": "emu.cfg", "key": ["config", "Dreamcast.VMUPath"], "type": "path", "default": ""},
    {"file": "emu.cfg", "key": ["config", "pvr.rend"], "type": "enum", "default": "0", "values": [{"value": "0", "label": "OpenGL"}, {"value": "3", "label": "OpenGL_OIT"}, {"value": "4", "label": "Vulkan"}, {"value": "5", "label": "Vulkan_OIT"}]},
    {"file": "emu.cfg", "key": ["config", "rend.ShowFPS"], "type": "bool", "default": "no"},
    {"file": "pad_map", "key": ["btn_menu"], "type": "binding"}   ⟵
  ]
}
```

Expected: 146 keys in stage 1 (145 in `emu.cfg`, 1 preference), 192 in stage 2; 8 places, then 9.

**The pad file**, as Flycast writes it, and the keys reap would see:

```ini
[combo]                              btn_menu = 109,99      (Select, then X)
bind0 = 109,99:btn_menu:1
[digital]                            btn_a    = 96
bind0 = 96:btn_a
```

Flycast's keys are counters (`bind0`), so a key path can't name an action. The handler reads the file by action
instead, and puts each value in the section its form belongs to, renumbering so there are no gaps. It refuses a file
whose `version` isn't 4.

## The mapping

**`flycast.yaml`, stage 2:**

```yaml
# flycast's mapping (docs/topics/scanning.md#the-two-files-for-each-app).
reviewed: {"release": "v2.7", "commit": "5aa091fde632fb332c8d8c34e280d62dc951954c", "version": "v2.7"}
first_run: {asks: tap, checked_on: "v2.7"}
chords: {takes: true, checked_on: "v2.7"}
unbound: ""
binds:
  file: pad_map
  encoder: flycast_binding
  slots: {south: [btn_a], east: [btn_b], west: [btn_x], north: [btn_y]}
settings:
  hotkeys.menu:         {route: file, file: pad_map, key: [btn_menu], encoder: flycast_binding}
  hotkeys.save_state:   {route: file, file: pad_map, key: [btn_quick_save], encoder: flycast_binding}
  hotkeys.load_state:   {route: file, file: pad_map, key: [btn_jump_state], encoder: flycast_binding}
  hotkeys.fast_forward: {route: file, file: pad_map, key: [btn_fforward], encoder: flycast_binding}
  hotkeys.exit:         {route: file, file: pad_map, key: [btn_escape], encoder: flycast_binding}
```

**In stage 1** the five hotkeys and `controls.layout` are `by_hand` lines instead, worded as melonDS's are: `Settings >
Controls > your controller's Map (press a button on it if it isn't listed), Dreamcast Controls: Menu`. There is no `binds` or `unbound`, and `first_run.asks` is `nothing`.

Every setting in `settings.json`:

| setting | stage 1 | stage 2 | why |
|---|---|---|---|
| `device.controller_mode`, `device.storage` | not an app's | the same | |
| `hotkeys.menu` | by hand | `btn_menu` | Flycast calls it "Menu". Its default is Select alone, which the chord replaces |
| `hotkeys.save_state` | by hand | `btn_quick_save` | "Save State", the current slot |
| `hotkeys.load_state` | by hand | `btn_jump_state` | "Load State" |
| `hotkeys.fast_forward` | by hand | `btn_fforward` | "Fast-forward", a toggle, as the setting says |
| `hotkeys.exit` | by hand | `btn_escape` | "Exit": quits at once, as RetroArch's does |
| `hotkeys.show_fps` | no line, a note | the same | no action for it. `rend.ShowFPS` is a switch, not a hotkey |
| `hotkeys.modifier` | no line | no line | no modifier key; Flycast takes chords, so each hotkey holds it |
| `controls.layout` | by hand | through `binds` | no swap key; the four face slots carry it |
| `folders.roms` | your picks, one for each enabled system | the same | scoped storage: only Android's picker gives access |
| `folders.bios` | a note | a note | placing them is the [system-files design's](#for-the-system-files-design) |
| `folders.saves`, `folders.states` | a note | a note | they stay in Flycast's own folder (decision 4) |

**By-hand reasons:** stage 1's are temporary (the file is reachable, the code isn't there). The ROM picks are permanent.

**What `plan` would print on the RP5 in stage 2,** once the pad file is there:

```
  set              flycast        pad_map                  btn_menu                       '109' -> '109,99'
  set              flycast        pad_map                  btn_fforward                   (absent) -> '109,18+'
  pick             flycast        pick /storage/emulated/0/ROMs/dreamcast as flycast's roms folder
  pick             flycast        pick /storage/emulated/0/ROMs/naomi as flycast's roms folder
  note             flycast hotkeys.show_fps: no key for it
  note             flycast keeps its saves in /storage/emulated/0/Android/data/com.flycast.emulator/files/data
```

## Dreamcast and NAOMI

| | Dreamcast | NAOMI | in the design |
|---|---|---|---|
| ROM folder | `ROMs/dreamcast` | `ROMs/naomi` | one `roms` place, a pick for each system |
| BIOS | `dc_boot.bin`, optional for most games | `naomi.zip`, **required** unless the game's own set holds it; some games need another archive | one `bios` place, one folder ([below](#for-the-system-files-design)) |
| saves | one VMU file per game | `.nvmem` per ROM | two places, `vmus` and `arcade_saves` |
| pad file | the one above | `…_arcade.cfg`, else a copy of Dreamcast's | reap writes Dreamcast's; NAOMI follows it until you map arcade controls in Flycast |
| `systems.<system>.settings` | can't apply | can't apply | `plan` notes that Flycast has no file per folder |

## Decisions for you

1. **Who writes the hotkeys and binds: reap, or you by hand?** **Recommended:** reap, in stage 2, after Dolphin's step
   changes merge. The file is within reach, by hand is five captures on every device, and the Thor and the Pocket DMG
   have the face buttons the wrong way round. By hand only is the fallback if you want no more step changes for this goal.
2. **Flycast stops taking `data_folder`.** **Recommended:** yes. Nothing in v2.7 can carry it out, so reap would list an
   instruction you can't follow. `settings.md` then counts 7 apps, not 8.
3. **Game folders: a pick for each system, or one pick of `ROMs`?** Dolphin's, hakuX's and ARMSX2's designs propose one
   rule for every app that picks: one pick for each enabled system it runs. **Recommended: the rule, with no exception
   for Flycast.**

   | | `ROMs/dreamcast` and `ROMs/naomi` | `ROMs` |
   |---|---|---|
   | picks to make | 2 | 1 |
   | games started from ES-DE | open, by ES-DE's guide | don't open, by the same guide |
   | Flycast's own game list | its own games | also every PS1, Saturn and Sega CD disc image, and a scan of the whole library |

   What Flycast's source says:
   - **Several folders are normal.** Its game folder setting is a list, and it scans each one with its subfolders.
   - **The link is used as it comes.** Flycast doesn't look the game up in its own folders. If no picked folder covers
     it, Flycast can't read the file and the game doesn't start. By ES-DE's guide this kind of link passes no access of
     its own, so a pick is needed even if you never open Flycast's own list.
   - **One file isn't enough either.** A `.gdi` or `.cue` game's tracks, a NAOMI game's parent set and a GD-ROM game's
     `.chd` are opened next to it.

   An app could be an exception if it found the linked game again through its own pick. Flycast doesn't. What builds
   ES-DE's link isn't in its public source, so check 37 tests the guide's claim.

   Without the rule, an app that runs one system can still be pointed at its folder with
   `apps.<app>.settings.folders.roms`. Flycast runs two, and that setting names one.
4. **Saves and states stay in `Android/data/com.flycast.emulator/files/data`.** Flycast has keys for them, but they
   must be paths, and Android gives it no path into shared storage. **Recommended:** record the two single-folder keys
   as movers, so the facts are true where a device allows it; leave states fixed, since that key is a list, which reap can't
   read or add to. Uninstalling Flycast deletes these saves.
5. **Which keys to store.** **Recommended:** the 145 declared options. Left out and named in the scanner: the per-game
   sections (`[<game id>]` in the same file), cheats, log switches, window and on-screen pad keys. A raw key there is
   refused. Secrets: the RetroAchievements token and user name, and `ISPUsername`, since reap's rule covers user names.
6. **Release rule.** **Recommended:** the release the pack picks, as for WatermelonDS. The highest tag would once have
   been wrong: `v2.3.2` was released with no APK.

Not decisions: bools are stored as `yes`/`no`, the way Flycast writes them, because an absent key is compared with its
default as text.

## Shared changes

**Stored-scan and mapping schema:** no `format` bump, so no stored app is re-accepted.

| | change | stage |
|---|---|---|
| stage 1 | **none** | 1 |
| `FORMATS` | adds `flycast_mapping` | 2 |
| `ENCODERS` | adds `flycast_binding` | 2 |
| `{controller}` | allowed in the path of a file place with no `scope`. `Place` already accepts it; only the docs change | 2 |

Adding a vocabulary value didn't bump `format` last time (`es_gamelist_xml`, `cbab628`).

**Generic scanner helpers:** no change.

| | use |
|---|---|
| `android.sweep`, with `android.Layout` and `android.Spec` | as P2 left them (`tasks/2026-12-22-refactor-split.md`). A Gradle settings file in a subfolder is supported but has no test; Flycast or Dolphin adds it, whichever builds first |
| `cpp.compiled_lines`, `find`, `strip_comment`; `release.pack_release` | as they are |
| `Tree.release`, `Tree.fetch`, `DictTree(files, release)` | from the ARMSX2 thread's Task 1 |

**`src/reap/settings/`:**

| where | change | who else is there |
|---|---|---|
| `formats._HANDLERS` | the `flycast_mapping` handler | no one |
| `encoders.HANDLERS` | `flycast_binding`: a keycode as `99`, an axis as `18+`, a chord as `109,99` | Dolphin's two encoders |
| `places.AppContext`, `places._path` | `{controller}` in a path becomes the pad's name | Dolphin's piece B changes `places._read` |
| `SettingsStep._reads`, which builds `AppContext` | passes `arrangement.pad.name`, for the wanted arrangement | `dolphin_device` reads the same fact |
| `SettingsStep._write_files`, the "doesn't exist yet" outcome | for the mapping's `binds.file`: "open it once, press any button on the pad, and leave it" | **Dolphin's piece C, in the same function:** its wait of up to 30 s for a first run's files |

All of this is stage 2, and **stage 2 starts from Dolphin's merged step changes.** The two edits to `_write_files` don't
overlap in meaning: Flycast's first run needs you, so reap never launches it and never waits. Stage 1 needs one thing
from Dolphin's step work: the rule in decision 3. Until it merges, `plan` names `ROMs`, the wrong folder for ES-DE.

`Scoped.fill` keeps refusing `{controller}`, so RetroArch's files don't change.

**Rules shared with Dolphin:**
- **The pad's name** is `arrangement.pad.name`, read there by both.
- **A trigger that sends a key and an axis is written as the axis.** The rule is stated once, where the Dolphin thread
  puts it, and `flycast_binding` follows it. Flycast's own reason: the axis can arrive first, which breaks a chord on the key.
  *Changed by the build's reviews:* the Nova's recorded pulls send the key first, which breaks a chord on the axis, so a
  trigger pressed after a modifier is written as its key (`plans/2026-12-22-flycast-pad-file.md`, "Changed by the reviews of the build").
- **`flycast_binding` stays its own encoder.** It turns the hat axes 15 and 16 into the d-pad keycodes Flycast expects.

**Shared doc rows:**

| doc | change | stage |
|---|---|---|
| `scanning.md` | Flycast's starting-facts row; the "Flycast's by a preference" case; its release rule | 1 |
| `scanning.md` | `flycast_mapping`, `flycast_binding`, `{controller}` | 2 |
| `settings.md` | Flycast's line leaves the `data_folder` list | 1 |
| `writing.md` | the format, the controller-binds case, "Files that don't exist yet" | 2 |
| `architecture.md` | the `scan/apps/`, `formats.py`, `encoders.py`, `places.py` rows; the testing seam | 1, 2 |
| `devices.md` | checks 31 to 39, below | 1 |

`spec.md`'s Status and the counts ("8 of the 20 apps" in `settings.md`) are the orchestrator's; the sentences for them
are in `tasks/2026-12-22-flycast-research.md`.

## For the system-files design

**The folder.** Both systems share one: `Android/data/com.flycast.emulator/files/data/`. Flycast creates it at its first
start. Nothing in v2.7 moves it.

**The files:**

| system | file | size | required? |
|---|---|---|---|
| Dreamcast | `dc_boot.bin`, else `dc_bios.bin` | 2,097,152 bytes; a shorter file is refused | no: Flycast has a built-in replacement. Eight games and every MIL-CD disc ask for a real one, and Flycast says so on screen |
| NAOMI | `naomi.zip`, else `naomi.7z` | any | **yes**, unless the game's own set, or its parent's, holds the BIOS files |
| NAOMI | `hod2bios`, `f355bios`, `f355dlx`, `airlbios`, each `.zip`, else `.7z` | any | only by the few games that name them: 4, 3, 1 and 2 entries in Flycast's list |

- Inside an archive, files are matched by checksum, then by name. That `naomi.zip` holds the right ones can't be told
  from its name.
- **Not looked for:** `dc_flash.bin`. Flycast writes its own `dc_nvmem.bin` in the folder; leave it alone.
- **Not for reap's systems:** `naomi2`, `awbios`, `segasp`. `naomigd` is in Flycast's table, but no game names it.

**Beside the ROM: yes.** The order is: the picked BIOS folders, `files/data/`, `files/`, **the game's own folder**, then
the top of each picked game folder. So `ROMs/naomi/naomi.zip` works, given the pick of `ROMs/naomi`.

**What the `bios` place's picker mover does.** Flycast's settings have a list of BIOS folders. Each is picked in
Android's picker, read only, and searched first, at its top level only. The mover records that. In reap today:

- it never asks you for this pick, since it never moves a system-files place;
- with no pick, `plan` names `files/data/`;
- **if you picked your `BIOS` folder yourself, reap takes the place to be there.** Flycast would then look in `BIOS/`,
  not in `BIOS/dreamcast/`.

**Recommended for that design:**

- **Copy into `files/data/`, and never list the pick,** even when only one of the two systems is enabled. A copy costs
  you no taps.
- **Copy to that fixed folder, not to wherever the mover says the place is,** because of the last point above.
- **Copy only once Flycast has started once.** It makes the folder itself; one that adb made first might not be writable
  for it. Not checked.
- **That Flycast can read adb's file is likely, not checked.** RetroArch could read one in its own `Android/data` folder,
  though not write to it (check 13), and Flycast only reads these.

In that design's terms, for its block to be checked against:

```yaml
system_files:
  bios:
    systems:
      sega_dreamcast: {}
      sega_naomi: {needs: [[{name: naomi.zip}, {name: naomi.7z}]], beside_rom: true, source: "core/hw/naomi/naomi_cart.cpp:76-78, core/oslib/oslib.cpp:169-196 at 5aa091fd"}
```

`needs` would warn wrongly for a library whose NAOMI sets each hold the BIOS. So the warning should say "may not start".

## Enforced by code, or convention

| | |
|---|---|
| **Enforced** | every option line parses or the scan stops; `#if`s name only known macros; every file touching SharedPreferences is accounted for; each key, slot and encoder the mapping names exists; a release that drops one is Broken; a pad file of another version is refused; only managed actions change, and the file is read back |
| **Convention** | that `USE_LUA` is off on Android; that the ad hoc and per-game keys are left out; the by-hand wording; the matches of `btn_*` names to reap's hotkeys (checked against Flycast's own labels); `checked_on` |

## Known limits of stage 2

- A pad's file is found by name, so a real Xbox pad paired with the RP5 shares the built-in pad's file.
- Per-game and `_arcade` pad files win for their games. reap doesn't look at them.
- With `hotkeys.modifier: none`, a hotkey and a face button can want the same button. Flycast keeps one of the two, so
  `plan` could list the other again. Settled in `plans/2026-12-22-flycast-pad-file.md`: reap leaves the face button out,
  with a note.
- After you switch the arrangement, the pad has a new name and needs one press again.

## Device checks

Numbered for `docs/topics/devices.md`.

| # | check | decides |
|---|---|---|
| 31 | **answered 2026-12-22:** the APK's version name is `v2.7-1-g44e4c7b50`, one empty commit after the tag. It starts with `v2.7`, so no plan says "newer than its mapping" | nothing left |
| 32 | the first launch asks nothing and leaves an empty `emu.cfg` | `first_run` in stage 1 |
| 33 | after one press, `mappings/Android_Xbox Wireless Controller.cfg` exists, with `triggers = 17,18` | stage 2's file name |
| 34 | after `apply`: Select+X opens the menu, Select alone doesn't, X still works in a game; Select+R2 fast-forwards | chords, an axis in a chord |
| 35 | after `apply`, a bind changed in Flycast's own screen is saved | the file keeps its owner (check 13, for another app) |
| 36 | picking `ROMs/dreamcast` and `ROMs/naomi` shows both in Android's grant table, and Flycast lists both systems' games | the `roms` place |
| 37 | a Dreamcast and a NAOMI game start from ES-DE with those two picks. With only `ROMs` picked, they don't | decision 3. If `ROMs` alone works, one pick is enough |
| 38 | a NAOMI game uses the Dreamcast pad file | NAOMI's binds |
| 39 | on the Nova: Select+R2, where R2 sends a key and an axis | the shared trigger rule |

Checks 33-35, 38 and 39 are for stage 2. Check 37 no longer asks whether a pick is
needed at all: Flycast's source and ES-DE's guide together say it is.

## Tasks

| # | task | size |
|---|---|---|
| 1 | the scanner's `emu.cfg` keys and build, on a made-up tree | L, about 350 lines and as many of tests |
| 2 | the places, the preference, the sweep, and a test for a Gradle project in a subfolder if Dolphin hasn't added it | M, about 200 lines |
| 3 | accept v2.7, the by-hand mapping, the docs | S |
| | **stage 1 ready to merge** | |
| 4 | the `flycast_mapping` handler | M, about 150 lines |
| 5 | the encoder, `{controller}`, the button-press wording | M, about 100 lines over four files |
| 6 | the 46 actions, the file routes, the docs | S |
| | **stage 2 ready to merge; the device checks** | |

Stage 1 needs P2 and ARMSX2's `Tree.release`, `Tree.fetch` and `DictTree(files, release)` merged, and should reach the RP5 together with the rule in decision 3. Stage 2 needs Dolphin's step
changes merged.
