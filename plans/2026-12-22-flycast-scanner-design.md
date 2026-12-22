# Flycast's scanner and mapping: design view before the plan

Written 2026-12-22, from `tasks/2026-12-22-flycast-research.md` (Flycast `v2.7`, commit `5aa091fd`), for
`plans/2026-12-22-gc-ps2-rp5.md`. Flycast runs `sega_dreamcast` and `sega_naomi`. The implementation plan follows your
answers.

## What you should know first

1. **`emu.cfg` holds none of the hotkeys or binds.** They are in a second file, one per pad name:
   `mappings/Android_<pad name>.cfg`. adb can reach both.
2. **On the RP5 in the `xbox` arrangement, the face buttons are already right** with Flycast's own default map. They
   are swapped on the Thor, the Pocket DMG and in every `retro` arrangement.
3. **The home folder can't be moved.** Two of reap's docs say it can. v2.7 has a private preference for it and nothing
   in the app that changes it.
4. **Flycast creates the pad file at the first button press,** not at launch, so reap can't make it appear by starting
   the app.

## The proposal in short

Two stages, each mergeable alone:

- **Stage 1:** the scanner, the stored scan and a mapping whose hotkeys and layout are by hand. No schema or
  settings-step change, so it can't collide with the other three apps.
- **Stage 2:** reap writes the hotkeys and the four face binds into the pad file. It needs one format handler, one
  encoder and two small general changes to the settings step.

You see the difference on a fresh RP5:

| | by hand, stage 1 | by hand, stage 2 |
|---|---|---|
| hotkeys | 5 chords, each captured in Flycast's mapping screen | press one button once, then run `reap apply` again |
| face buttons | nothing on the RP5 in `xbox`; 4 binds on the Thor and the DMG | nothing |
| game folder | pick `ROMs` | pick `ROMs` |

## Pieces

| piece | owns | stage |
|---|---|---|
| `reap.scan.apps.flycast` (new) | Flycast's facts, from about 25 named files | 1, extended in 2 |
| `flycast.scan.json`, `flycast.yaml` (new) | the stored scan and the mapping | 1, extended in 2 |
| the generic preferences sweep (from P2's split of `android.py`) | learns a Gradle project that isn't at the repository's root | 1 |
| `reap.settings.formats` | `flycast_mapping`: the pad file, read and written by action | 2 |
| `reap.settings.encoders` | `flycast_binding`: a button or a chord in Flycast's form | 2 |
| `reap.settings.places` | fills `{controller}` in a file's path with the pad's name | 2 |
| `reap.settings.step` | gives `places` that name, and asks for a button press where the binds file is missing | 2 |

## A scan, step by step

```
reap-scan apps scan flycast
1 newest(cache)   the release the pack resolves                        -> v2.7 (5aa091fd)   (decision 6)
2 fetch           shallow, blob-less, then every file in one go, because the scan sweeps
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
                  every built .java file                     -> no other file touches SharedPreferences
4 compare         against the stored scan, or counts only
```

What happens when a release reshapes something:

| fact | if it changes |
|---|---|
| a key added, renamed or given another default | New, Gone or Changed |
| an `Option<…>` line that doesn't parse, an unknown C++ type, an `#if` on an unknown macro | **scanner problem** |
| a third option class like `RendererOption` | **scanner problem** |
| the home folder gains a mover: another caller of `set_user_config_dir` in the files read | **scanner problem** |
| a BIOS name, a lookup order, the picker, the pad file's name or version | **scanner problem** |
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
Controls > Map, Dreamcast Controls: Menu`. There is no `binds` or `unbound`, and `first_run.asks` is `nothing`.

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
| `folders.roms` | your pick | your pick | scoped storage: only Android's picker gives access |
| `folders.bios` | a note | a note | system files are S1's |
| `folders.saves`, `folders.states` | a note | a note | they stay in Flycast's own folder (decision 4) |

**By-hand reasons:** stage 1's are temporary (the file is reachable, the code isn't there). The ROM pick is permanent.

**What `plan` would print on the RP5 in stage 2,** once the pad file is there:

```
  set              flycast        pad_map                  btn_menu                       '109' -> '109,99'
  set              flycast        pad_map                  btn_fforward                   (absent) -> '109,18+'
  pick             flycast        pick /storage/emulated/0/ROMs as flycast's roms folder
  note             flycast hotkeys.show_fps: no key for it
  note             flycast keeps its saves in /storage/emulated/0/Android/data/com.flycast.emulator/files/data
```

## Dreamcast and NAOMI

| | Dreamcast | NAOMI | in the design |
|---|---|---|---|
| ROM folder | `ROMs/dreamcast` | `ROMs/naomi` | one pick of `ROMs`; Flycast scans subfolders |
| BIOS | `dc_boot.bin`, optional | `naomi.zip`, **required**; some games need another archive | one `bios` place, one folder, for S1 |
| saves | one VMU file per game | `.nvmem` per ROM | two places, `vmus` and `arcade_saves` |
| pad file | the one above | `…_arcade.cfg`, else a copy of Dreamcast's | reap writes Dreamcast's; NAOMI follows it until you map arcade controls in Flycast |
| `systems.<system>.settings` | can't apply | can't apply | `plan` notes that Flycast has no file per folder |

## Decisions for you

1. **Who writes the hotkeys and binds: reap, or you by hand?** **Recommended:** reap, in stage 2, after Dolphin's step
   changes merge. The file is within reach, by hand is five captures on every device, and the Thor and the Pocket DMG
   have the face buttons the wrong way round. By hand only is the fallback if you want no more step changes for this goal.
2. **Flycast stops taking `data_folder`.** **Recommended:** yes. Nothing in v2.7 can carry it out, so reap would list an
   instruction you can't follow. `settings.md` then counts 7 apps, not 8.
3. **ROM folder: one pick of `ROMs`,** or `ROMs/dreamcast` and `ROMs/naomi` separately? **Recommended:** one. It's what
   `folders.roms` means and how reap already treats WatermelonDS's list. The cost: Flycast also lists disc images of
   other systems it finds under `ROMs`.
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

**Generic scanner helpers:**

| | change | stage |
|---|---|---|
| `sweep` (`scan/apps/android.py`, moving in P2) | a Gradle root other than the repository's (`shell/android-studio/`), and no dependence on melonDS's `Spec` | 1 |
| `cpp.compiled_lines`, `find`, `strip_comment` | used as they are | 1 |
| `release.pack_release` | used as it is | 1 |

**`src/reap/settings/`:**

| where | change | who else it may touch | stage |
|---|---|---|---|
| `formats._HANDLERS` | the `flycast_mapping` handler | no one | 2 |
| `encoders.HANDLERS` | `flycast_binding`: a keycode as `99`, an axis as `18+`, a chord as `109,99` | any other app with its own bind form | 2 |
| `places.AppContext`, `places._path` | the pad's name (`arrangement.pad.name`), filling `{controller}` | **Dolphin's `binds.device`, the same fact written into a key** | 2 |
| `SettingsStep`, where it builds `AppContext` | passes that name for the wanted arrangement | **Dolphin's step changes** | 2 |
| `SettingsStep._write_files`, the "doesn't exist yet" outcome | for the mapping's `binds.file`: "open it once, press any button on the pad, and leave it" | any app whose binds file waits for the pad | 2 |

`Scoped.fill` keeps refusing `{controller}`, so RetroArch's files don't change.

**For the cross-check:**
- **The encoder.** `flycast_binding` turns the hat axes 15 and 16 into the d-pad keycodes Flycast expects, and takes the
  axis where a trigger sends both a key and an axis, so it's Flycast's own form. If another design wants "a keycode or a
  signed axis, joined by a separator", one encoder with its spelling in the mapping would serve both.
- **The pad's name.** Flycast and Dolphin should read it from one place.

**Shared doc rows:**

| doc | change | stage |
|---|---|---|
| `scanning.md` | Flycast's starting-facts row; the "Flycast's by a preference" case; the release-rule row | 1 |
| `scanning.md` | `flycast_mapping`, `flycast_binding`, `{controller}` | 2 |
| `settings.md` | Flycast leaves the `data_folder` list; 8 becomes 7 | 1 |
| `writing.md` | the format, the controller-binds case, "Files that don't exist yet" | 2 |
| `spec.md` | Status: Flycast's scanner, then its routes | 1, 2 |
| `architecture.md` | the `scan/apps/`, `formats.py`, `encoders.py`, `places.py` rows; the testing seam | 1, 2 |
| `devices.md` | the checks below | 1 |

## Enforced by code, or convention

| | |
|---|---|
| **Enforced** | every option line parses or the scan stops; `#if`s name only known macros; every file touching SharedPreferences is accounted for; each key, slot and encoder the mapping names exists; a release that drops one is Broken; a pad file of another version is refused; only managed actions change, and the file is read back |
| **Convention** | that `USE_LUA` is off on Android; that the ad hoc and per-game keys are left out; the by-hand wording; the matches of `btn_*` names to reap's hotkeys (checked against Flycast's own labels); `checked_on` |

## Known limits of stage 2

- A pad's file is found by name, so a real Xbox pad paired with the RP5 shares the built-in pad's file.
- Per-game and `_arcade` pad files win for their games. reap doesn't look at them.
- With `hotkeys.modifier: none`, a hotkey and a face button can want the same button. Flycast keeps one of the two, so
  `plan` could list the other again. The plan has to settle this.
- After you switch the arrangement, the pad has a new name and needs one press again.

## Device checks

| # | check | decides |
|---|---|---|
| 1 | the installed APK's version name is `v2.7`, not `v2.6-<n>-g…` (`reap plan` reads it from the APK) | whether every plan says "newer than its mapping" |
| 2 | the first launch asks nothing and leaves an empty `emu.cfg` | `first_run` in stage 1 |
| 3 | after one press, `mappings/Android_Xbox Wireless Controller.cfg` exists, with `triggers = 17,18` | stage 2's file name |
| 4 | after `apply`: Select+X opens the menu, Select alone doesn't, X still works in a game; Select+R2 fast-forwards | chords, an axis in a chord |
| 5 | after `apply`, a bind changed in Flycast's own screen is saved | the file keeps its owner (check 13's rule, another app) |
| 6 | picking `ROMs` appears in Android's grant table, and Flycast lists both systems' games | the `roms` place |
| 7 | a Dreamcast and a NAOMI game start from ES-DE, with and without that pick | whether the pick is needed at all |
| 8 | a NAOMI game uses the Dreamcast pad file | NAOMI's binds |
| 9 | on the Nova: Select+R2, where R2 sends a key and an axis | the encoder's choice of the axis |

Checks 3-5, 8 and 9 are for stage 2.

## Tasks

| # | task | size |
|---|---|---|
| 1 | the scanner's `emu.cfg` keys and build, on a made-up tree | L, about 350 lines and as many of tests |
| 2 | the places, the preference and the sweep | M, about 200 lines |
| 3 | accept v2.7, the by-hand mapping, the docs | S |
| | **stage 1 ready to merge** | |
| 4 | the `flycast_mapping` handler | M, about 150 lines |
| 5 | the encoder, `{controller}`, the button-press wording | M, about 100 lines over four files |
| 6 | the 46 actions, the file routes, the docs | S |
| | **stage 2 ready to merge; the device checks** | |

Stage 1 needs P2 merged. Stage 2 needs Dolphin's step changes merged.
