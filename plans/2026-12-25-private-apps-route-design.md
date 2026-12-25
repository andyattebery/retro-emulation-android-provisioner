# Setting the apps reap can only list by hand: a design view

What this is: a design for the user to approve, with no code. Written on 2026-12-25 from the research in
`tasks/2026-12-25-private-apps-route-research.md` ("the research"), which read ARMSX2 3.0.5, WatermelonDS 0.8.1, melonDS 2.0.1
and hakuX v1.3.0 at the commits reap's stored scans name, DuckStation's public core at the commit its installed build is
numbered after, and what adb may do on Android 13. No device was used. **Not approved yet; nothing is built.**

Words used here: a **copy** is a file adb can reach that holds an app's private keys. The app may **take it in** (read it and
store what it holds), **keep it** (write it from its own settings whenever they change), or both.

## What was found

| app | what gets a setting in, other than tapping through its screens | what reap could read back |
|---|---|---|
| **WatermelonDS** | a settings file in its ROM folder, taken in with four taps: it holds the hotkeys, the button map, the on-screen controls and the display settings | the same file, which the app keeps current from then on |
| **ARMSX2** | a settings file in its data folder, taken in with no tap by an install that hasn't finished setup: the display settings, not the hotkeys or the button map. A button-map file, taken in with four taps. Nothing but its screens reaches the hotkeys, short of a restore that replaces everything it keeps privately | the settings file, which it rewrites at every save: the display settings |
| **melonDS** | nothing: its restore is switched off in this release | nothing |
| **hakuX** | nothing that lasts: one debug property overrides the filter until the next reboot | nothing adb can read; its settings rows show their values |
| **DuckStation** | nothing for all games at the installed build. Its project is replacing the Android app with one that keeps an INI file | nothing |

So one design can't serve all five. Three things do the work, and they are separate pieces:

1. **Knowing what an app starts with.** Two of the RP5's 24 lines asked for what the app already had.
2. **Copies:** reading one back, and having the app take one in. This is the route for WatermelonDS, and for ARMSX2's
   display settings and button map.
3. **Scripted taps,** the only thing that reaches melonDS, hakuX, and ARMSX2's hotkeys. It rests on five things nobody has
   seen on a device.

DuckStation waits for its new app, where it becomes an ordinary file route.

## Counted against the RP5's 24 lines

The RP5's first `reap apply` listed 24 by-hand lines (the research, "Where the 24 by-hand lines went"). Folder picks are a
separate count and stay as they are.

| app | listed | after pieces 1 to 4 (no taps) | after piece 5 (taps) | what is left |
|---|---|---|---|---|
| DuckStation | 10 | 10 | 10 | all ten, until the pack installs its rewritten app |
| ARMSX2 | 7 | 6 | 0 | the six hotkeys, until taps |
| WatermelonDS | 6 | 1 | 0 | one line of four taps, in place of five two-button hotkeys and four buttons |
| hakuX | 1 | 0 | 0 | |
| **all** | **24** | **17** | **10** | |

- **A display setting** adds a line for each of these apps today. With pieces 2 and 3, ARMSX2's go in with no tap on a fresh
  install and WatermelonDS's ride in the same four taps; hakuX's and melonDS's stay a line each until taps.
- **On a Thor or a Pocket DMG** the south button sends `BUTTON_B`, so ARMSX2 and hakuX don't start with the layout reap wants:
  ARMSX2's is four taps through its button-map file (piece 4), hakuX's one by-hand line (four taps) until piece 5.
- **By hand whatever is built:** DuckStation at its installed build; unlocking the handheld; the folder picks.

## Piece 1: what an app starts with

**Today** a `controls.layout` line for a private app is text (`where` and `values`), with no key behind it, so reap can't tell
that ARMSX2 and hakuX already have Cross and A on the RP5's south button. Both were listed.

**The change:** the mapping's `binds` block, which today means "a file reap writes", takes a `route`, as a setting's line does.
Each slot names a key of the app, private or not, and the scan gives that key's default.

```yaml
# armsx2.yaml, in place of its controls.layout line
binds:
  route: by_hand
  file: ARMSX2.xml
  encoder: keycode
  where: "Settings > Controls > Button Mapping"
  slots: {south: [pad.map.cross], east: [pad.map.circle], west: [pad.map.square], north: [pad.map.triangle]}
```

- **`plan`** works each slot out as it does for a file: the keycode that position sends on this model, in this arrangement,
  swapped for `controls.layout: nintendo`. A slot whose wanted value is the key's stored default isn't listed, by the rule
  by-hand lines already follow: a value the app starts with is listed only to undo one listed before. The slots that differ
  make one line: `controls.layout: Settings > Controls > Button Mapping: Cross = the east button, Circle = south, …`.
- **What a scanner reads:** each bind's key and default. ARMSX2's scan has them (`pad.map.cross`, default `96`). hakuX's and the
  melonDS family's scanners gain their binds file as a place with its keys and defaults (`controllers.json`,
  `controller_config.json`), read from the function that builds the default map.
- **hakuX's line** keeps its own text, since the app has one switch for it ("Swap A/B and X/Y"), and is listed only where
  the default isn't the layout wanted.
- **Removes, of the 24:** ARMSX2's and hakuX's layout lines. Under `controls.layout: nintendo`, WatermelonDS's too, which was
  listed on 2026-12-24 though the app starts that way.

## Piece 2: copies, and reading one back

**A copy is a place** in the stored scan, like any file, with three more facts. The scanner writes all three.

| fact | says | values |
|---|---|---|
| `holds` | which private file's keys are in it, and what taking it in replaces | a list of `{file, from, under, without, replaces}`: the private file, the path there whose keys are held (all of them when absent), the path they sit under in the copy, the keys left out; `replaces` is `keys` (only the keys in the copy change) or `file` (the private file is replaced whole, so a key the copy lacks is lost) |
| `taken` | when the app takes it in | `{when: unset}`: once, by itself, while it holds none of those settings. `{when: asked, ask: […]}`: when you ask, with the labels to tap in order. Absent: never |
| `kept` | when the app writes it from its own settings | `{when: always}`, or `{when: key, if: […]}` as a place's `at` already says it. Absent: never |

(`holds` and `kept` are words the schema already uses elsewhere, for a BIOS folder's files and for where a pick is kept. The
plan picks names that don't collide; the three facts and their values are what this design fixes.)

ARMSX2's and WatermelonDS's, as the scanner would write them:

```json
"armsx2-settings.json": {"kind": "file", "format": "json",
  "at": [{"base": "data", "path": "armsx2-settings.json", "when": "always"}], "moved_by": [],
  "holds": [{"file": "ARMSX2.xml", "from": ["config.global"], "under": ["global"], "replaces": "keys"}],
  "taken": {"when": "unset"},
  "kept": {"when": "always"}}

"melonDualDS.opts": {"kind": "file", "format": "json",
  "at": [{"base": "saves", "path": "melonDualDS.opts", "when": "key", "if": [{"file": "me.magnum.melondualds_preferences.xml", "key": ["use_rom_dir"], "is": "false"}]},
         {"base": "roms", "path": "melonDualDS.opts", "when": "always"}], "moved_by": [],
  "holds": [{"file": "me.magnum.melondualds_preferences.xml", "under": ["settings"], "without": ["bios_dir", "dsi_bios_dir", "dsi_profiles", "ra_token", "rom_search_dirs", "settings_mirror_fallback_uri"], "replaces": "keys"},
            {"file": "controller_config.json", "under": ["controllerConfig"], "replaces": "file"}],
  "taken": {"when": "asked", "ask": ["Settings", "System", "Save internal config as a file", "Restore"]},
  "kept": {"when": "key", "if": [{"file": "me.magnum.melondualds_preferences.xml", "key": ["save_internal_config_as_file"], "is": "true"}]}}
```

**Reading back needs no mapping change.** A by-hand line already names its private key (`file: ARMSX2.xml, key:
[config.global, aspectRatio]`). Where a kept copy holds that key, reap reads the copy over adb:

| the copy shows | `plan` |
|---|---|
| the wanted value | lists nothing, recorded or not |
| another value | lists the line on every run until it shows the wanted one, with the value it has: `by hand  armsx2  display.aspect: Settings > Renderer > Display & Resolution: Display Mode = 4:3 (it has Auto)` |
| no copy there, or one reap wrote that the app hasn't touched | as today: listed once for each text, and recorded |

- **This is the rule folder picks already follow:** what reap can read back is listed until it is done, and what it can't is
  listed once.
- **A copy can be old.** WatermelonDS stops writing its copy when its switch is turned off, and the file stays. reap reads
  what is there and can't tell. `plan` says when the copy was last written.
- **What a scanner reads to vouch for a copy:** the file's name; the function that builds it, pinned to the parts it puts
  in, so a part added or dropped is a scanner problem; each call that writes it; the keys it leaves out; and how each held
  key is written there (ARMSX2's `aspectRatio` is a JSON number, `renderer` a string).
- **Needs:** a `json` format handler, which the schema names and nothing has built.

## Piece 3: the import route

`import` is one of the four routes the spec names, with a provisional shape in the mapping (`file`, and `start: tap` or an
intent). This design replaces that shape: how an import starts is the copy's `taken` fact, read by the scanner, and a line
looks like a by-hand line that names its key.

```yaml
# watermelonds.yaml
binds:
  route: import
  through: melonDualDS.opts
  file: controller_config.json
  encoder: melonds_binding
  where: "Settings > Input > Key mapping"
  slots: {south: [A], east: [B], west: [X], north: [Y]}
settings:
  hotkeys.save_state: {route: import, through: melonDualDS.opts, file: controller_config.json, key: [QUICK_SAVE], encoder: melonds_binding, where: "Settings > Input > Key mapping"}
  controls.on_screen: {route: import, through: melonDualDS.opts, file: me.magnum.melondualds_preferences.xml, key: soft_input_behaviour, encoder: text, values: {shown: always_visible, hidden: always_invisible}}
  display.filter:     {route: import, through: melonDualDS.opts, file: me.magnum.melondualds_preferences.xml, key: video_filtering, encoder: text, values: {nearest: none, bilinear: linear}}
```

- **A line names the app's own key,** and `through` names the copy that carries it. `check_mapping` holds the copy to the scan:
  it is one the app takes in, and it holds that key.
- **A line that can't go through its copy on this run is a by-hand line,** with the label, the values and the screen the scan
  gives, or the line's `where`. So one line serves the import, the fallback and the reading back.

### What `plan` and `apply` do

reap works out the copy it wants: each managed key at its wanted value. Then it looks at the copy on the device.

| on the device | `plan` | `apply` |
|---|---|---|
| **no copy, and the app takes one in by itself** (ARMSX2 before setup is finished) | `import  armsx2  armsx2-settings.json  global/aspectRatio  (absent) -> 2`, and a note: taken in when ARMSX2's setup is finished | writes the file, and records what it wrote |
| **no copy, and the app takes one in when asked** (WatermelonDS, switch off) | the same lines for each key, and one instruction: `import  watermelonds  Settings > System > Save internal config as a file, then Restore` | writes the file; the instruction is pending, so the run exits 2 |
| **the copy reap wrote, untouched** | the instruction again, or the note | nothing more |
| **the app's own copy, every managed key as wanted** | nothing | nothing |
| **the app's own copy, some keys different** | each of those as a by-hand line with the value it has (piece 2) | lists them |

- **Why changes after the first import go by hand:** an app that keeps its copy writes over reap's file before it would read
  it. WatermelonDS rewrites it at every start once its switch is on. Taking a file in again means turning the switch off,
  running reap, turning it on and choosing Restore: more than setting one hotkey by hand, which reap can now see is done.
- **A part taken in whole.** WatermelonDS's Restore replaces its whole button and hotkey map, and a button missing from the
  file ends up unbound. So reap writes every bind: the managed ones as wanted, the rest at the app's own defaults, from the
  scan. On an app whose ROM folder was already picked before reap's first import, binds set by hand in the app may be
  there, and the instruction says so: `(it replaces every button and hotkey set in WatermelonDS)`. An app with no ROM folder
  yet hasn't been set up, and gets no such warning.
- **Where the file goes.** WatermelonDS looks in its saves folder when one is picked and "Save next to ROM file" is off,
  else in a ROM folder, and with several ROM folders reap can't tell which. reap writes the file to each folder it could be: the ROM
  folders reap asks the app for or the app holds, and a saves folder it holds. A folder adb can write before the app has
  picked it, so the file can be there first. The app deletes the others itself once the switch is on.
- **A chord WatermelonDS can't hold.** Its two-button hotkeys are two keys from one pad, so a trigger that sends only an
  axis, as the Thor's do, can't be half of one. The encoder says so in a note, as Flycast's does, and that hotkey isn't
  written.
- **What reap records:** `imports` in `state.json`, by app and file: the text it wrote, when, and the app's
  `firstInstallTime`, as `presets` does. It is what tells reap's file from the app's own.
- **reap never deletes the file.** One the app took over is the app's, and one it hasn't is still waiting.
- **WatermelonDS's switch stays on** after the import, as the app leaves it. The copy in the ROM folder then holds every
  setting and the RetroAchievements user name, not the token (decided here; see "The decisions").

### ARMSX2's two copies

- **`armsx2-settings.json`:** an install that hasn't finished setup adopts it when setup finishes, and nothing in setup can
  write over it first. Display settings on a fresh handheld then cost no tap. On an install already set up, the file is
  ARMSX2's own, and a display setting that differs is a by-hand line read back from it.
  - **A value of the wrong JSON type is harmful:** ARMSX2 rejects the file whole and refuses every settings save until the
    file is fixed or gone. So the handler writes each key in the type the scan gives it, and reap writes this copy only
    for the app version the scan read (decision 2).
- **`inputprofiles/reap.pad.json`:** taken in when asked (`☰` > Controls > Mapping Profiles > reap), each key on its own; ARMSX2
  doesn't keep it, so it is listed once. reap uses it for the button map where ARMSX2's default isn't the layout wanted: a
  Thor, a Pocket DMG, or `controls.layout: nintendo`. This is piece 4.

### When the app's next release changes it

- **The scan catches it first.** A copy's name, parts, labels to tap and conditions are pinned by its scanner. A release
  that moves one is a scanner problem or a Changed place, and a copy a mapping uses that is Gone is Broken, so `accept`
  refuses until the mapping is put right.
- **On a device that is ahead of reap's data,** the file route writes anyway, with a note. For a copy that is too trusting: a
  key renamed in a file route is a setting that doesn't stick, and a copy the newer app reads differently can block its
  saves or drop its binds. Decision 2 is which rule imports follow.

## A fresh handheld, start to finish, with pieces 1 to 4

1. **`reap apply`,** as today: the apps, the grants, the cores, the files reap can write, and the lines for you. New in it:
   - it writes `armsx2-settings.json` into ARMSX2's data folder, when you've set a display setting;
   - it writes `melonDualDS.opts` into the ROM folder it asks you to pick in WatermelonDS, and lists one line after that
     pick: Settings > System > Save internal config as a file, then Restore;
   - it lists no layout line for ARMSX2 or hakuX on a handheld whose south button is A.
2. **You open each app and pick its folders,** as today. In WatermelonDS you add the four taps. ARMSX2 takes its display
   settings in as its setup finishes, and its six hotkeys are still its six lines.
3. **`reap plan`** reads both copies back. It lists nothing for WatermelonDS, nothing for ARMSX2's display settings, and
   nothing for DuckStation, whose ten lines were listed once, as today.

## Piece 5: scripted taps

The spec's fourth route, `automation`, with a provisional shape of typed adb steps. This design replaces that too: a line
names the key, and reap derives the taps from what the scan holds for it.

```yaml
# hakux.yaml
settings:
  display.aspect: {route: automation, file: x1box_prefs.xml, key: aspect_ratio, values: {original: auto, "4:3": "4:3", "16:9": "16:9", stretch: stretch}}
```

- **From the scan:** the screens above the key (`menu_path`), its label, each value's label, and two new facts: the key's
  `control` (`choice`, a dialog of rows that stores on a tap; `switch`; `capture`, a row that waits for a button; `action`, a
  row that does one thing, such as hakuX's swap), and for the app, how its settings open from its first screen.
- **One action:** read the screen (`uiautomator dump`), find the one row with that label, tap the middle of it, read the
  screen again and see the change. Zero rows or two, an unexpected screen, or no change: stop that app's taps and list
  what is left by hand. No stored coordinate, ever.
- **Checking the result:** from a kept copy where there is one (ARMSX2's display settings); else from the row's own text on
  a second read; else it is reported as unverified, as the spec says.
- **A hotkey or a button** is a tap on its row and then a key sent over adb. A single button is `input gamepad keyevent`. Two
  buttons need a pad made up with `uinput`, which can hold one, wait and press the other: ARMSX2 wants 40 ms between them.
- **Before it starts:** the screen is on and unlocked, which reap can't do for you; the app's language is set to English for
  the run and put back after, since labels in the scan are the app's English ones; the app is past its setup.
- **What it could reach:** all of melonDS and hakuX; ARMSX2's hotkeys, on-screen controls and display settings; and the four
  taps of WatermelonDS's import. Not DuckStation: no scanner can read its labels, so a release could move one unseen.
- **Why it comes last:** each of these has to be seen on a device first (checks 7 to 11): that a screen read shows a Compose
  row's label; that an app takes a key adb sends; that the shell may make a pad; that a bind made from that pad works
  from the handheld's own. ARMSX2's hotkey capture has no cancel and binds Back like any key, so a tap on the wrong row
  can't be backed out of.

## DuckStation

- **At the installed build (0.1-8969) nothing reaches every game.** Its settings are private; a `settings.ini` put in its
  folder was ignored on the Nova. The core does read a file for each game, named by the disc's serial, and that file can
  name a button-and-hotkey profile. That is one file per game, for some 265 files in the RP5's PS1 folder, and the words an Android pad's
  buttons are written with aren't in public source.
- **The app is being replaced.** The project's beta page says the Android app "has been completely rewritten", and its entry
  of 2026/12/21 adds "migration of stable version settings to new settings.ini". The public core now opens that file from the
  app's data folder. If the data folder is still the one adb can write, DuckStation becomes a file route like Dolphin's,
  with a scanner over the public core, and its ten lines go. Where the file is, nobody has said.
- **Until then** its mapping stays `by_hand`. What the user saw on the RP5 can go into it once the whole hotkey list has
  been read off a device (check 12): it has no exit hotkey and none for the frame rate, which the public core agrees with.

## What has to be seen on a device

None of this ships before its checks. Each says what to do and what to look for. `W` is WatermelonDS's ROM folder,
`A` is `Android/data/com.armsx2/files`.

| # | for | do | it passes when |
|---|---|---|---|
| 1 | piece 3, WatermelonDS | With "Save internal config as a file" off, `adb push` a `melonDualDS.opts` to `W` holding `{"settings": {"video_internal_resolution": "2"}, "controllerConfig": {"inputMapper": […every default bind, and QUICK_SAVE as a chord of Select and R1…]}}`. In the app: Settings > System > Save internal config as a file. | "Previous settings detected" shows. After Restore, with the app closed and opened again: Key mapping shows Quick Save on Select + R1, the DS buttons still work in a game, the chord saves a state, and Internal resolution is 2x. |
| 2 | piece 2, WatermelonDS | After 1, `adb shell cat W/melonDualDS.opts`. Change one hotkey in the app and read it again. | The file is the app's own: every setting, `save_internal_config_as_file` true, and the changed hotkey. |
| 3 | piece 3, WatermelonDS | On an app with two ROM folders and the switch off, push the file to both and turn the switch on. | The dialog shows; afterwards one folder holds the file and the other doesn't. |
| 4 | piece 3, ARMSX2 | On a handheld where ARMSX2's setup isn't finished, `adb push` `{"global": {"aspectRatio": 2, "upscaleFloat": 2}}` to `A/armsx2-settings.json`, then do its setup with the Internal data folder. | Settings > Renderer shows Display Mode 4:3 and Upscale 2x, and `adb shell cat` shows the file rewritten by ARMSX2 with every key. |
| 5 | piece 3, ARMSX2 | As 4 on another fresh install, with the file in a folder then picked as setup's Custom folder. | The same. |
| 6 | piece 2, ARMSX2 | On an ARMSX2 already set up, change Display Mode in the app and `adb shell cat` its `armsx2-settings.json`. | `aspectRatio` has the new number. |
| 7 | piece 4, ARMSX2 | `adb push` `{"name": "reap", "values": {"pad.map.cross": 97, "pad.map.circle": 96}}` to `<data folder>/inputprofiles/reap.pad.json`; in the app: `☰` > Controls > Mapping Profiles. | "reap" is listed; after a tap on it, Button Mapping shows Cross on B and Circle on A. |
| 8 | piece 5 | With each app's settings open (hakuX's Settings; ARMSX2's Settings > Hotkeys; WatermelonDS's Key mapping; melonDS's Settings), `adb exec-out uiautomator dump /dev/tty`. | The XML holds each row's label as text, with bounds. Note the seconds it takes, and whether rows scrolled off the screen are in it. |
| 9 | piece 5 | In ARMSX2's Settings > Hotkeys tap Quick Save State, then `adb shell input gamepad keyevent 103`. The same on a WatermelonDS and a melonDS Key mapping row. | The row shows R1. |
| 10 | piece 5 | `adb shell uinput -` with a `register` of a pad that has Select, R2 and the two trigger axes; `adb shell dumpsys input` in a second shell. | The pad is listed as a gamepad, and the handheld's own pad still is player 1 in each app. |
| 11 | piece 5 | With 10's pad, tap ARMSX2's Fast Forward (toggle) row and inject Select down, 100 ms, R2 down, both up. Then start a game and press Select + R2 on the handheld. The same through WatermelonDS's Combo. | The row shows both buttons, and the handheld's own buttons toggle fast forward. |
| 12 | DuckStation | Read every name in its hotkey list off the screen; `adb shell dumpsys package com.github.stenzek.duckstation` for its target SDK; `adb exec-out uiautomator dump /dev/tty` on its settings; `adb shell ls` its `files` folder. | Recorded, whatever they are: they decide what its by-hand block may say. |
| 13 | piece 1 | reap's open check 42: hakuX's Test screen shows A for the RP5's south button. | As written there. |

Checks 4 and 5 need an ARMSX2 that has never finished setup, so they wait for the next handheld that is set up, or for one
whose ARMSX2 the user chooses to reinstall. reap never clears an app's data.

## The pieces, in build order

| # | piece | what it touches | size | device checks | removes |
|---|---|---|---|---|---|
| 1 | binds by any route, and what an app starts with | the mapping's `binds`; the step's by-hand lines; hakuX's and the melonDS family's scanners | small: three or four tasks | 13 | 2 of the 24 |
| 2 | copies, and reading one back | the scan's schema; ARMSX2's scanner; a `json` handler that reads; the step's by-hand lines | medium: five or six tasks | 6 | no line, but a display line done by hand stops being asked for, and one not done keeps being |
| 3 | the import route | the mapping's `import` shape; the `json` handler writing; `state.json`; the step; WatermelonDS's scanner (its copy, its binds, the screens its keys are on) and a bind encoder | large: eight to ten tasks | 1 to 5 | 5 of the 24, and the display lines of both apps |
| 4 | ARMSX2's button-map file | ARMSX2's scanner and mapping | small: two tasks, after 3 | 7 | a line on a Thor or a Pocket DMG |
| 5 | scripted taps | a screen reader and a tapper in the step; a made-up pad; each app's scanner (the control of each key, how its settings open) | the largest: a design round of its own once checks 8 to 11 are in, then about as much as 2 and 3 together | 8 to 11 | 7 more of the 24 |
| — | DuckStation's scanner | a new scanner over its public core, a mapping, a bind encoder | medium, as Dolphin's was | where its `settings.ini` is | 10 of the 24, once the pack installs the new app |

Pieces 1 and 2 are independent of each other; 3 needs 2. Each ends in something usable.

## The decisions

Yours, each with a recommendation:

| # | decision | recommended | its cost |
|---|---|---|---|
| 1 | **Scripted taps:** build them once checks 8 to 11 pass, build them now, or leave them out | once the checks pass: pieces 1 to 4 start now, the checks run on the next handheld in hand, and taps get their own design round with the answers | ARMSX2's six hotkeys stay by hand until then, and so does everything in melonDS and hakuX |
| 2 | **An app newer than the release reap read:** hold an import back, or write it anyway as the file route does | hold it back: the lines go by hand, with a note naming both versions | a handheld whose app updated itself through Obtainium gets by-hand lines until a maintainer accepts the new release |
| 3 | **DuckStation:** wait for the rewritten app, try its beta on one handheld now, or build per-game files for the installed build | wait, and run check 12 meanwhile | its ten lines stay until the pack installs the new app |

Decided here, as small things; say so if one should go another way:

- **WatermelonDS's switch stays on** after the import. Turning it off would take a fifth tap and lose the reading back.
- **An import that replaces a part whole is offered on any install,** with the warning in its line where the app was
  already set up.
- **Changes after the first import go by hand,** read back from the copy.
- **No new format number:** the stored scans gain fields and are reshaped in the same change, as before reap's first release.

## Considered, and not proposed

- **ARMSX2's "Restore app data" with a zip reap builds.** It is the one file that reaches the hotkeys. Restore writes the
  zip's preferences file over ARMSX2's whole one, so reap would author every private key ARMSX2 has, setup state included,
  and lose the ones it doesn't know. reap writes only the keys it manages.
- **A file for each game:** WatermelonDS's `<rom>.opts` and DuckStation's `<serial>.ini`, both read at every start of that
  game with no tap. One file for each of hundreds of games in your ROM folders, each cutting that game loose from the app's
  own settings; WatermelonDS's holds field names its release build may rename.
- **WatermelonDS's broadcast receiver** and **hakuX's debug property:** each reaches a setting or two with no tap, behind a
  debugging switch that is gone at the next reboot and that the app's own screens don't show.
- **Android's backup:** closed for all four apps with public source (each targets SDK 31 or later), and where it is open it
  clears the app's data first.
- **Driving Android's folder picker** with the same taps as piece 5 would take the folder picks too. It isn't in this
  design: it is another app's screens on each maker's build, and the picks are read back already.

## Enforced by code, or convention

| | |
|---|---|
| a copy's facts match the app | enforced: scanner pins, and Broken when a mapping uses a copy a release took away |
| an import line names a key its copy holds | enforced: `check_mapping` |
| a held key is written in the type the app reads | enforced: the handler takes the type from the scan |
| the labels of an `ask`, and of a tap, are the app's | enforced: read by the scanner |
| reap's file is told from the app's own | enforced: the bytes on record |
| a copy that went stale is noticed | not enforced: `plan` shows its date and no more |
| a tap landed where it was meant to | enforced only as far as the second screen read shows it |
| an import is safe on an app set up by hand | convention: the warning in its line |
