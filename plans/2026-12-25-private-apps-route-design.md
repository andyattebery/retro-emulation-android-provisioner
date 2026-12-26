# Setting the apps reap can only list by hand: a design view

What this is: a design for the user to approve, with no code. Written on 2026-12-25 from the research in
`tasks/2026-12-25-private-apps-route-research.md` ("the research"), which read ARMSX2 3.0.5, WatermelonDS 0.8.1, melonDS 2.0.1
and hakuX v1.3.0 at the commits reap's stored scans name, DuckStation's public core at the commit its installed build is
numbered after, and what adb may do on Android 13. Reviewed by a subagent that saw none of the conversation behind it (27
findings, 4 of them critical) and revised to what it found; `tasks/2026-12-25-private-apps-route.md` lists each finding and
what became of it. No device was used. Its three decisions were settled by the user on cards on 2026-12-25 ("The
decisions"). **The user approved it on 2026-12-25 17:42 CST ("Approve"). Nothing is built.**

Words used here: a **copy** is a file adb can reach that holds an app's private keys. The app may **read** it (take in what
it holds), **write** it (from its own settings, whenever they change), or both.

## What was found

| app | what gets a setting in, other than tapping through its screens | what reap could read back |
|---|---|---|
| **WatermelonDS** | a settings file in its ROM folder, read on four taps: it holds the hotkeys, the button map, the on-screen controls and the display settings | the same file, which the app writes from then on |
| **ARMSX2** | a settings file in its data folder, read with no tap by an install that hasn't finished setup: the display settings, not the hotkeys or the button map. A button-map file, read on four taps. Nothing but its screens reaches the hotkeys, short of a restore that replaces everything it keeps privately | the settings file, which it writes at every save: the display settings |
| **melonDS** | nothing: its restore is switched off in this release | nothing |
| **hakuX** | nothing that lasts: one debug property overrides the filter until the next reboot | nothing adb can read; its settings rows show their values |
| **DuckStation** | nothing for all games at the installed build. Its project is replacing the Android app with one that keeps an INI file | nothing |

So one route can't serve all five. Three things do the work, as separate pieces:

1. **Knowing what an app starts with.** Two of the RP5's 24 lines asked for what the app already had.
2. **Copies:** reading one back, and having the app read one. This is the route for WatermelonDS, and for ARMSX2's display
   settings and button map.
3. **Scripted taps,** the only thing that reaches melonDS, hakuX and ARMSX2's hotkeys. It rests on five things nobody has
   seen on a device (checks 9 to 13).

DuckStation's installed app can't be reached. Its rewritten app, in beta, is tried on one handheld (decision 3), and
becomes an ordinary file route if its settings file is where adb can write.

## Counted against the RP5's 24 lines

The RP5's first `reap apply` listed 24 by-hand lines (the research, "Where the 24 by-hand lines went"). Folder picks are a
separate count and stay as they are.

| app | listed | after pieces 1 to 4 (no taps) | after piece 5 (taps) | what is left |
|---|---|---|---|---|
| DuckStation | 10 | 10 | 10 | all ten at the installed build. The rewritten app is tried on one handheld (check 16); if its settings file is where adb can write, a scanner takes most of the ten on that app |
| ARMSX2 | 7 | 6 | 0 | the six hotkeys, until taps |
| WatermelonDS | 6 | 1 | 0 | one line of four taps and a close, in place of five two-button hotkeys and four buttons |
| hakuX | 1 | 0 | 0 | |
| **all** | **24** | **17** | **10** | |

- **A display setting** adds a line for each of these apps today. With pieces 2 and 3, WatermelonDS's ride in its one line,
  and ARMSX2's go in with no tap where its data folder is one you set; hakuX's and melonDS's stay a line each until taps.
- **Where the south button sends `BUTTON_B`** (a Thor or a Pocket DMG, and an RP5 or a Nova in the retro arrangement), ARMSX2
  and hakuX don't start with `controls.layout: xbox`: ARMSX2's is four taps through its button-map file (piece 4), hakuX's
  one by-hand line until piece 5.
- **By hand whatever is built:** DuckStation at its installed build; unlocking the handheld; the folder picks.

## Piece 1: what an app starts with

**Today** a `controls.layout` line for a private app is text (`where` and `values`), with no key behind it, so reap can't tell
that ARMSX2 and hakuX already have Cross and A on the RP5's south button. Both were listed.

**The change:** the mapping's `binds` block, which today means "a file reap writes", takes a `route`, as a setting's line does.
Each slot names a key of the app, private or not, and the scan gives that key's default. An app with a `binds` block of any
route has no `controls.layout` line of that kind: the block is what decides whether anything is listed.

```yaml
# armsx2.yaml, in place of its controls.layout line
binds:
  route: by_hand
  file: ARMSX2.xml
  encoder: keycode
  where: "Settings > Controls > Button Mapping"
  slots: {south: [pad.map.cross], east: [pad.map.circle], west: [pad.map.square], north: [pad.map.triangle]}

# hakux.yaml, in place of its controls.layout line
binds:
  route: by_hand
  file: controllers.json
  encoder: keycode
  where: "Settings > Physical controllers > your controller > Swap A/B and X/Y"
  slots: {south: [A], east: [B], west: [X], north: [Y]}
```

- **`plan`** works each slot out as it does for a file: the keycode that position sends on this model, in this arrangement,
  swapped for `controls.layout: nintendo`. A slot whose wanted value is the key's stored default isn't listed, by the rule
  by-hand lines already follow: a value the app starts with is listed only to undo one listed before. The slots that differ
  make one line, from the block's `where` and each key's label: `controls.layout: Settings > Controls > Button Mapping: Cross =
  the east button, Circle = south, Square = north, Triangle = west`.
- **What a scanner reads:** each bind's key, label and default. ARMSX2's scan has them (`pad.map.cross`, default `96`). hakuX's
  and the melonDS family's scanners gain their binds file as a place, read from the function that builds the default map.
  - **The binds file gets a format of its own,** as Flycast's did: its keys are the app's names for its inputs (`A`,
    `QUICK_SAVE`), whatever the file sorts them under (WatermelonDS a list, hakuX a pad's name), and each value is a
    `binding` in the encoder's own text form, which holds two binds where an input has two. WatermelonDS's d-pad starts
    with two each.
- **Removes, of the 24:** ARMSX2's and hakuX's layout lines. Under `controls.layout: nintendo`, WatermelonDS's too, which was
  listed again on 2026-12-24 though the app starts that way.

## Piece 2: copies, and reading one back

**A copy is a place** in the stored scan, like any file, with four more facts. The scanner writes all four. The names are
ones the schema doesn't use yet.

| fact | says | values |
|---|---|---|
| `carries` | which private file's keys are in it, and what reading it replaces | a list of `{file, from, only, under, without, replaces}`: the private file; the path there whose keys are carried, or `only` the names given, `*` standing for any run of characters; the path they sit under in the copy; the keys left out; `replaces` is `keys` (only the keys in the copy change) or `file` (the private file is replaced whole, so a key the copy lacks is lost) |
| `in` | the places whose folder the copy may be in, in the app's order | a list of the app's places: `[data]`, or `[saves, roms]` |
| `read` | when the app reads it | `{when: unset}`: once, by itself, while it holds none of those settings. `{when: asked, steps: […]}`: when you ask, with the labels to tap in order. Absent: never |
| `written` | when the app writes it from its own settings | `{when: always}`, or `{when: key, if: […]}` with the conditions a place's `at` already uses. Absent: never |

One more fact, on a key: **`stored_as`**, `number` or `string`, for a key whose type doesn't say how the app holds it. All
four of ARMSX2's display keys are `enum`s in the scan, and so is WatermelonDS's `video_internal_resolution`; ARMSX2 holds three
of its four as numbers, and WatermelonDS holds that one as a string. ARMSX2's scanner reads it from the settings class's
fields, the melonDS family's from the kind of row the key has on its screen.

The three copies this design uses, as the scanners would write them:

```json
"armsx2-settings.json": {"kind": "file", "format": "json", "in": ["data"],
  "carries": [{"file": "ARMSX2.xml", "from": ["config.global"], "under": ["global"], "replaces": "keys"}],
  "read": {"when": "unset"},
  "written": {"when": "always"}}

"pad_profile": {"kind": "file", "format": "json", "in": ["inputprofiles"], "path": "{name}.pad.json",
  "carries": [{"file": "ARMSX2.xml", "only": ["pad.map.*", "pad.lstick*", "pad.rstick*"], "under": ["values"], "replaces": "keys"}],
  "read": {"when": "asked", "steps": ["Open navigation", "Controls", "Mapping Profiles", "{name}"]}}

"melonDualDS.opts": {"kind": "file", "format": "json", "in": ["saves", "roms"],
  "carries": [{"file": "me.magnum.melondualds_preferences.xml", "under": ["settings"], "without": ["bios_dir", "dsi_bios_dir", "dsi_profiles", "ra_token", "rom_search_dirs", "settings_mirror_fallback_uri"], "replaces": "keys"},
              {"file": "controller_config.json", "under": ["controllerConfig"], "replaces": "file"}],
  "read": {"when": "asked", "steps": ["Settings", "System", "Save internal config as a file", "Restore"]},
  "written": {"when": "key", "if": [{"file": "me.magnum.melondualds_preferences.xml", "key": ["save_internal_config_as_file"], "is": "true"}]}}
```

### Where a copy is

A copy doesn't use `at`. WatermelonDS looks for its file in a saves folder or a ROM folder by two private keys, and a place's
`at` stops at a condition reap can't read. So a copy has its own rule, with `in`:

- **To write one,** reap takes every folder of those places that it asks the app for or sees the app hold by a grant, and
  writes the file in each. A folder in shared storage is there before the app picks it, so the file can be there first.
- **To read one back,** it looks in the same folders for a file that is this install's own (below). One such file is the
  copy. Two are reported, and neither is read.

### Which file is this install's own

A file in shared storage outlives the app: a reinstall, or a card moved to another handheld, leaves a copy that says
nothing about the app on this one. So reap reads a file as the app's settings only when all of these hold:

1. it isn't byte for byte the file reap last wrote there (`state.json`, below);
2. it was last written after this app was installed (`stat` against `firstInstallTime`);
3. where the app writes its copy only while a switch is on, and reap can't read the switch (WatermelonDS): reap has a
   record for this install, of a file it wrote there or of the note below, and the file was written after that record.
   WatermelonDS writes its copy at every start while the switch is on, so a later time means the switch was on then. A
   switch you turned on yourself, with nothing from reap on record, isn't known to reap, and those lines stay by-hand
   lines, listed once.

A file that fails 2 or 3 is somebody else's: reap doesn't read it as settings and never writes over it. `plan` says `an older
melonDualDS.opts is in <folder>; reap leaves it`, and the app's lines go by hand.

### Reading back

No mapping change. A by-hand line already names its private key (`file: ARMSX2.xml, key: [config.global, aspectRatio]`).
Where a copy the app writes carries that key and is this install's own, reap reads it over adb:

| the copy shows | `plan` |
|---|---|
| the wanted value | lists nothing, recorded or not |
| another value | lists the line on every run until it shows the wanted one, with the value it has: `by hand  armsx2  display.aspect: Settings > Renderer > Display & Resolution: Display Mode = 4:3 (it has Auto)` |
| nothing for that key | the key's stored default, as the file route reads a key a file doesn't hold. ARMSX2's copy holds only what was saved, until a change in the app saves them all |
| no copy that is this install's own | as today: listed once for each text, and recorded |

- **This is the rule folder picks already follow:** what reap can read back is listed until it is done, and what it can't is
  listed once.
- **A copy can go stale** when WatermelonDS's switch is turned off again: the file stays and the app stops writing it. reap
  can't tell. `plan` says when the copy was last written.
- **What a scanner reads to vouch for a copy:** the file's name; the function that builds it, pinned to the parts it puts
  in, so a part added or dropped is a scanner problem; each call that writes it; the keys it leaves out; the folders it
  is looked for in; `stored_as` for each key the type doesn't settle.
- **Needs:** a `json` format handler, which the schema names and nothing has built.

## Piece 3: the import route

`import` is one of the four routes the spec names, with a provisional shape in the mapping (`file`, and `start: tap` or an
intent). This design replaces that shape: how an import starts is the copy's `read` fact, from the scanner, and a line looks
like a by-hand line that names its key.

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

- **A line names the app's own key,** and `through` names the copy that carries it. `check_mapping` holds the line to the scan:
  the copy is one the app reads, and it carries that key.
- **A line that can't go through its copy on this run is a by-hand line,** with the label, the values and the screen the scan
  gives, or the line's `where`. So one line serves the import, the fallback and the reading back.

### What `plan` and `apply` do

reap works out the copy it wants: each managed key at its wanted value, written as the key's `stored_as` says. Then it looks
at the device.

| on the device | `plan` | `apply` |
|---|---|---|
| **no file, and the app reads one by itself** (ARMSX2 before its setup is finished) | `import  armsx2  armsx2-settings.json  global/aspectRatio  (absent) -> 2`, and a note: read when ARMSX2's setup is finished | writes the file, and records it |
| **no file, the app reads one when asked, and the app isn't set up** (WatermelonDS with no ROM folder yet) | the same lines for each key, and one instruction after the folder pick: `import  watermelonds  Settings > System > Save internal config as a file, then Restore, then close WatermelonDS` | writes the file; the instruction is pending, so the run exits 2 |
| **reap's own file, untouched, and the config unchanged** | the instruction again, or the note. For a copy the app never writes (ARMSX2's button-map file), the instruction is listed once for each text, as a by-hand line is | nothing more |
| **reap's own file, untouched, and the config changed since** | the lines again, old -> new against reap's file | writes it again |
| **this install's own copy, every managed key as wanted** | nothing | nothing |
| **this install's own copy, some keys different** | each of those as a by-hand line with the value it has (piece 2) | lists them |
| **the app is already set up and has no copy reap may read** | as below | |

**An app that is already set up** is one reap sees holding its ROM folder before reap has written it a file. Its settings may
have been made by hand, so reap replaces nothing in it:

- **Lines on record as listed stay as they are.** The RP5's WatermelonDS hotkeys were listed on 2026-12-24 and set by hand;
  a route that became `import` doesn't list them again.
- **Lines not on record** are by-hand lines, as today.
- **To have reap read it,** the note says: `turn on Settings > System > Save internal config as a file and reap can see
  WatermelonDS's settings`. With no file there the app writes its own, with no dialog, and reap reads it back from the
  next run: the note is on record, and the app's file is newer than it.

So a whole-file replacement only ever happens to an app that hasn't been set up, where there is nothing to lose.

- **Why changes after the first import go by hand:** an app that writes its copy writes over reap's file before it would
  read it. WatermelonDS rewrites it at every start once its switch is on. Reading a file again means turning the switch
  off, running reap, turning it on and choosing Restore: more than setting one hotkey by hand, which reap can now see done.
- **A part read whole.** WatermelonDS's Restore replaces its whole button and hotkey map, and an input missing from the file
  ends up unbound. So for an app not yet set up reap writes every bind: the managed ones as wanted, the rest at the app's
  own defaults, from the scan.
- **Why "then close WatermelonDS":** it reads its button map once for each time it runs, and Restore changes only the file.
  If Key mapping or a game was opened first, the old map stays in use until the app is closed, and a bind changed in
  between writes the old map back.
- **A chord WatermelonDS can't hold.** Its two-button hotkeys are two keys from one pad, so a trigger that sends only an
  axis, as the Thor's do, can't be half of one. The encoder says so in a note, as Flycast's does, and that hotkey isn't
  written.
- **What reap records:** `imports` in `state.json`, by app and file: the text it wrote, where, when, and the app's
  `firstInstallTime`, as `presets` does. Records under another `firstInstallTime` count for nothing.
- **reap never deletes a copy.** One the app took over is the app's. Its own untouched file it may write over.
- **WatermelonDS's switch stays on** after the import, as the app leaves it. The copy in the ROM folder then holds every
  setting and the RetroAchievements user name, not the token.

### ARMSX2's two copies

- **`armsx2-settings.json`:** an install that hasn't finished setup reads it when setup finishes, and nothing in setup can
  write over it first. On an install already set up, the file is ARMSX2's own, and a display setting that differs is a
  by-hand line read back from it.
  - **Only where its data folder is one you set** (`apps.armsx2.data_folder`, as the RP5's `Emulators/ARMSX2` was). reap makes
    that folder already, so the file is there before setup's Custom folder picks it. ARMSX2's default folder,
    `Android/data/com.armsx2/files`, doesn't exist until ARMSX2 is first opened, only the app makes folders in its own
    storage, and reap doesn't open an app whose first run asks for a pick. With no `data_folder`, the display settings are
    by-hand lines, read back. Check 6 says whether the default folder can follow.
  - **A file ARMSX2 can't use is harmful:** a value of the wrong type, or a file it can't read, makes it refuse every
    settings save until the file is fixed or gone. So each key is written as its `stored_as` says, and there is a way
    out: when ARMSX2 holds its ROM folder and reap's file is still untouched, setup has finished without it. `plan` says
    so, `apply` writes `{"games": {}}` over reap's own file, which ARMSX2 reads as nothing to take in, and the lines go
    by hand.
  - **It turns off one of ARMSX2's own first-run choices:** on a device without Vulkan 1.1 a fresh ARMSX2 picks the Auto
    renderer, and it doesn't once settings are there. reap's four target models have Vulkan 1.1; on any other, set
    `display.backend` for ARMSX2.
- **`inputprofiles/reap.pad.json`** (piece 4; the scan's `pad_profile`, under a name reap gives it): read when asked, each key on its own, and never written by ARMSX2, so its
  instruction is listed once. reap uses it for the button map where ARMSX2's default isn't the layout wanted. Saving or
  deleting any profile inside ARMSX2 rewrites that folder, and a file reap finds gone is written again, with its line.

### When the app's next release changes it

- **The scan catches it first.** A copy's name, parts, labels to tap and conditions are pinned by its scanner. A release
  that moves one is a scanner problem or a Changed place, and a copy a mapping uses that is Gone is Broken, so `accept`
  refuses until the mapping is put right.
- **On a device that is ahead of reap's data,** the file route writes anyway, with a note. A key renamed there is a setting
  that doesn't stick. A copy the newer app reads differently can block its saves or drop its binds. Decision 2 is which
  rule imports follow, and it bites on a fresh handheld too: reap installs the pack's newest release, so any app that
  released since a maintainer last accepted it is ahead on the very run the import is for.

## A fresh handheld, start to finish, with pieces 1 to 4

1. **`reap apply`,** as today: the apps, the grants, the cores, the files reap can write, and the lines for you. New in it:
   - it writes `armsx2-settings.json` into the data folder you set for ARMSX2, when you've set a display setting;
   - it writes `melonDualDS.opts` into the ROM folder it asks you to pick in WatermelonDS, and lists one line after that
     pick: Settings > System > Save internal config as a file, then Restore, then close WatermelonDS;
   - it lists no layout line for ARMSX2 or hakuX on a handheld whose south button is A.
2. **You open each app and pick its folders,** as today. In WatermelonDS you add the four taps and close it. ARMSX2 reads
   its display settings as its setup finishes, and its six hotkeys are still its six lines.
3. **`reap plan`** reads both copies back. It lists nothing for WatermelonDS, nothing for ARMSX2's display settings, and
   nothing for DuckStation, whose ten lines were listed once, as today.

## Piece 5: scripted taps, in outline

The spec's fourth route, `automation`, has a provisional shape of typed adb steps. The outline here replaces that: a line
names the key, and reap derives the taps from what the scan holds for it. **This piece gets a design round of its own once
checks 9 to 13 are answered;** what follows is what that round starts from.

```yaml
# hakux.yaml
settings:
  display.aspect: {route: automation, file: x1box_prefs.xml, key: aspect_ratio, values: {original: auto, "4:3": "4:3", "16:9": "16:9", stretch: stretch}}
```

- **From the scan:** the screens above the key (`menu_path`), its label, each value's label, how the row is worked, and how
  the app's settings open from its first screen. The last two are new facts for a scanner to read.
- **One action:** read the screen (`uiautomator dump`), find the one row with that label, tap the middle of it, read the
  screen again and see the change. Zero rows or two, an unexpected screen, or no change: stop that app's taps and list
  what is left by hand. No stored coordinate, ever.
- **Checking the result:** from a copy where there is one; else from the row's own text on a second read; else it is
  reported as unverified, as the spec says.
- **A hotkey or a button** is a key sent over adb to a row that is waiting for one. What the sources show it takes:
  - a single button is `input gamepad keyevent`; none of ARMSX2, WatermelonDS and melonDS checks where a key came from;
  - ARMSX2's two-button hotkeys need the first held 40 ms before the second, which only a pad made up with `uinput` can
    send; WatermelonDS's go through a "Combo" button on the row, not the row;
  - in WatermelonDS and melonDS a row already bound takes a new key as a second bind and keeps the first, so the row's
    Clear comes first;
  - ARMSX2's capture has no cancel and binds Back like any key, so a tap on the wrong row can't be backed out of.
- **Before it starts:** the screen is on and unlocked, which reap can't do for you; the app shows English, since the
  labels in the scan are its English ones (Android 13 can set one app's language from adb; ARMSX2 has a language setting
  of its own that wins over it); the app is past its setup.
- **Scanner work it needs first:** `menu_path` exists today for ARMSX2's display keys and hakuX's only. melonDS's and
  WatermelonDS's keys, ARMSX2's hotkeys and its on-screen controls have none, and the last has no key in the scan at all.
- **What it could reach:** all of melonDS and hakuX; ARMSX2's hotkeys, on-screen controls and display settings; the four
  taps of WatermelonDS's import. Not DuckStation: no scanner can read its labels, so a release could move one unseen.

## DuckStation

- **At the installed build (0.1-8969) nothing reaches every game.** Its settings are private; a `settings.ini` put in its
  folder was ignored on the Nova. The core does read a file for each game, named by the disc's serial, and that file can
  name a button-and-hotkey profile. That is one file per game, for some 265 files in the RP5's PS1 folder, and the words an
  Android pad's buttons are written with aren't in public source.
- **The app is being replaced.** The project's beta page says the Android app "has been completely rewritten", and its entry
  of 2026/12/21 adds "migration of stable version settings to new settings.ini". The public core now opens that file from the
  app's data folder (`src/core/core.cpp:266-268` at `c9c53b00`), and the new app's own texts, which are public, point at the
  folder adb can write: "Additional GLSL, ReShade, and Slang shaders can be added in
  [storage]/Android/data/com.github.stenzek.duckstation/files/shaders" (`src/core/android_strings.h:759`). They also say
  "Your settings, controller bindings, game folders and achievements login have been carried over from the previous
  version" (`:965`), and that each kind of data can be given a folder of its own.
- **Decided: the beta is tried on one handheld now** (decision 3, check 16). If `settings.ini` is in that folder and the app
  reads a change adb made to it, DuckStation gets a scanner over the public core and a mapping, as Dolphin did, and
  its hotkeys, buttons and display settings go by the file route.
- **What that scanner's design has to settle,** since the pack still installs 0.1-8969: two builds under one package. A
  `settings.ini` written for the old build is a file it ignores, which is the silent failure the earlier project had. So
  the old build keeps its `by_hand` block, and the file route applies only from the rewritten app's first version on.
- **The by-hand block can learn from use** meanwhile: the user found no exit hotkey and none for the frame rate on the RP5,
  which the public core agrees with. That takes a new field in the block, the settings the app has nothing for, with the
  version it was seen on, written once the whole hotkey list has been read off a device (check 14). It is worth doing only
  if the pack keeps installing the old build for long.

## What has to be seen on a device

No piece ships before its checks. Each says what to do and what to look for. `W` is WatermelonDS's ROM folder, `D` is the
data folder set for ARMSX2.

| # | for | do | it passes when |
|---|---|---|---|
| 1 | piece 3a | On a WatermelonDS that has its ROM folder and nothing else set, with "Save internal config as a file" off, `adb push` a `melonDualDS.opts` to `W` holding `{"settings": {"video_internal_resolution": "2"}, "controllerConfig": {"inputMapper": […every default bind, and QUICK_SAVE as a chord of Select and R1…]}}`. In the app: Settings > System > Save internal config as a file. | "Previous settings detected" shows. After Restore and closing the app: Key mapping shows Quick Save on Select + R1, the DS buttons and d-pad still work in a game, the chord saves a state, and Internal resolution is 2x. |
| 2 | pieces 2, 3a | After 1, `adb shell stat -c '%Y %n' W/melonDualDS.opts` and `adb shell cat` it. Change one hotkey in the app and do both again. | The file is the app's own: every setting, `save_internal_config_as_file` true, the changed hotkey, and a later time. |
| 3 | piece 3a | As 1, but open Key mapping before Restore and don't close the app after. | Says whether the close is needed: the map shown is the old one until the app is closed. |
| 4 | piece 3a | On an app with two ROM folders and the switch off, push the file to both and turn the switch on. | The dialog shows; afterwards one folder holds the file and the other doesn't. |
| 5 | piece 3b | On a handheld where ARMSX2 has never been opened, with `D` made by reap and all-files access granted, `adb push` `{"global": {"aspectRatio": 2, "upscaleFloat": 2}}` to `D/armsx2-settings.json`; do ARMSX2's setup with `D` as its Custom folder. | Settings > Renderer shows Display Mode 4:3 and Upscale 2x. `adb shell cat` shows the file changed by ARMSX2: both values as they were, and `autoTune` added. Change one setting in the app: the file then holds every key. |
| 6 | piece 3b, the default folder | On another ARMSX2 never opened: open it, leave setup unfinished, `adb push` the same file to `Android/data/com.armsx2/files/`, finish setup with the Internal folder. | The same as 5. It passes only if ARMSX2 can read, and write over, a file adb made in its own folder. |
| 7 | piece 2 | On an ARMSX2 already set up, change Display Mode in the app and `adb shell cat` its `armsx2-settings.json`. | `aspectRatio` has the new number. |
| 8 | piece 4 | `adb push` `{"name": "reap", "values": {"pad.map.cross": 97, "pad.map.circle": 96}}` to `<data folder>/inputprofiles/reap.pad.json`; in the app: `☰` > Controls > Mapping Profiles. | "reap" is listed; after a tap on it, Button Mapping shows Cross on B and Circle on A. |
| 9 | piece 5 | With each app's settings open (hakuX's Settings; ARMSX2's Settings > Hotkeys; WatermelonDS's Key mapping; melonDS's Settings), `adb exec-out uiautomator dump /dev/tty`. | The XML holds each row's label as text, with bounds. Note the seconds it takes, and whether rows scrolled off the screen are in it. |
| 10 | piece 5 | In ARMSX2's Settings > Hotkeys tap Quick Save State, then `adb shell input gamepad keyevent 103`. The same on a cleared WatermelonDS and melonDS Key mapping row. | The row shows R1. |
| 11 | piece 5 | `adb shell uinput -` with a `register` of a pad that has Select, R2 and the two trigger axes; `adb shell dumpsys input` in a second shell. | The pad is listed as a gamepad, and the handheld's own pad is still player 1 in each app. |
| 12 | piece 5 | With 11's pad, tap ARMSX2's Fast Forward (toggle) row and inject Select down, 100 ms, R2 down, both up. Then start a game and press Select + R2 on the handheld. The same through WatermelonDS's Combo. | The row shows both buttons, and the handheld's own buttons toggle fast forward. |
| 13 | piece 5 | With the handheld's language set to another, `adb shell cmd locale set-app-locales <package> --locales en-US` for hakuX, WatermelonDS, melonDS and ARMSX2, and open each one's settings. Clear it after, with no `--locales`. | The labels are English. For ARMSX2, with its own language setting on a third language: says which wins. |
| 14 | DuckStation | Read every name in its hotkey list off the screen; `adb shell dumpsys package com.github.stenzek.duckstation` for its target SDK; `adb exec-out uiautomator dump /dev/tty` on its settings; `adb shell ls` its `files` folder. | Recorded, whatever they are: they decide what its by-hand block may say. |
| 15 | piece 1 | reap's open check 42: hakuX's Test screen shows A for the RP5's south button. | As written there. |
| 16 | DuckStation's rewritten app | On one handheld of your choosing: (a) in DuckStation, back its data up with its own Transfer Data; (b) note `adb shell dumpsys package com.github.stenzek.duckstation` (version, target SDK) and `adb shell ls -R` of its `Android/data/…/files`; (c) put the newest APK from the project's beta page in `extra-apks/` and run `reap apply`, which installs it over the old one if the signer is the same and says why if not; (d) open it once and go through what it shows; (e) `adb shell ls -R` the same folder and `cat` its `settings.ini`; (f) with the app closed, change `[Display] ShowFPS` in that file over adb, start a game, leave it, and `cat` the file again; (g) bind one hotkey to two buttons in the app and `cat` the file. | (e) `settings.ini` is in that folder and holds what the old app had (the render scale, the hotkeys). (f) The frame rate shows, and the file still holds the line after the app closed. (g) The `[Hotkeys]` line shows how a button and a chord are written. If (e) fails, where the file is decides: a folder adb can't read means DuckStation stays by hand on the new app too. |

Check 16 replaces DuckStation on that handheld with the beta; the page says saves, memory cards and BIOS are kept, and says
two things about whether settings carry over. Checks 5 and 6 need an ARMSX2 that has never been opened, so they wait for the next handheld that is set up, or for one
whose ARMSX2 the user chooses to reinstall. reap never clears an app's data.

## The pieces, in build order

| # | piece | what it touches | size | device checks | removes |
|---|---|---|---|---|---|
| 1 | binds by any route, and what an app starts with | the mapping's `binds`; the step's by-hand lines; hakuX's and the melonDS family's scanners, with a format for their binds files | small: four tasks | 15 | 2 of the 24 |
| 2 | copies, and reading one back | the scan's schema (a copy's four facts, `stored_as`); ARMSX2's scanner; a `json` handler that reads; whose file a file is; the step's by-hand lines | medium: six tasks | 7 | no line, but a display line done by hand stops being asked for, and one not done keeps being |
| 3a | the import route, and WatermelonDS's | the mapping's `import` shape; the `json` handler writing; `state.json`; the step; WatermelonDS's scanner (its copy, the screens its keys are on) and a bind encoder | large: eight tasks | 1 to 4 | 5 of the 24, and WatermelonDS's display lines |
| 3b | ARMSX2's settings file | ARMSX2's mapping; the step's way out for an unused file | small: two or three tasks, after 3a | 5, and 6 for the default folder | ARMSX2's display lines on a fresh install |
| 4 | ARMSX2's button-map file | ARMSX2's scanner and mapping | small: two tasks, after 3a | 8 | a line where south sends `BUTTON_B` |
| 5 | scripted taps | a screen reader and a tapper in the step; a made-up pad; each app's scanner (how each row is worked, how its settings open, the screens above every key) | the largest: its own design round, then about as much as 2 and 3a together | 9 to 13 | 7 more of the 24 |
| 6 | DuckStation's scanner, for the rewritten app | a new scanner over its public core, a mapping, a bind encoder, and telling the old build from the new; its own design first | medium, as Dolphin's was | 16, before anything | most of its 10, on a handheld that runs the new app |
| — | DuckStation's by-hand block, from use | the `by_hand` block's schema; its mapping | small: two tasks; only if the old build stays the pack's for long | 14 | 2 of its 10 |

- Pieces 1 and 2 are independent of each other; 3a needs 2. Each ends in something usable.
- **Each piece changes `docs/spec.md` first,** then its topic docs. What goes stale: the route table and the `import` and
  `automation` rows in `scanning.md` and `writing.md`, "An app with no binds file reap can write has no `binds`", and where a
  place is, which gains the rule for a copy.

## The decisions

The user's, settled on cards on 2026-12-25. Each was put with a recommendation; the answer is in their words.

| # | decision | the answer | what follows |
|---|---|---|---|
| 1 | **Scripted taps:** build them once checks 9 to 13 pass, build them now, or leave them out | "After its checks (Recommended)" | pieces 1 to 4 start once the design is approved; the checks run on the next handheld in hand; taps then get their own design round. ARMSX2's six hotkeys stay by hand until then, and so does everything in melonDS and hakuX |
| 2 | **An app newer than the release reap read:** hold an import back, or write it anyway as the file route does | "Hold it back (Recommended)" | the lines go by hand, with a note naming both versions. Any app that released since reap's data was last accepted gets by-hand lines, on a fresh handheld too, so `reap-scan` is run for these apps before a handheld is set up; the nightly run that would do it isn't built |
| 3 | **DuckStation:** wait for the rewritten app, try its beta on one handheld now, or build per-game files for the installed build | "Try the beta now" (the recommendation was to wait) | check 16, on a handheld the user chooses; then piece 6 if it passes. Nothing is built for the installed build |

On the approval card the user asked: "Well won't my answers to the previous questions change it?" The first two were the
design's own recommendations and changed nothing; the third changed the DuckStation section, check 16 and piece 6, which
are as above. Asked again with that folded in, they answered "Approve" (2026-12-25 17:42 CST).

Decided here, as small things; say so if one should go another way:

- **WatermelonDS's switch stays on** after the import. Turning it off would take a fifth tap and lose the reading back.
- **reap replaces a whole file only in an app that isn't set up yet.** An app already set up is asked for nothing it didn't
  ask for before, and gets one note on how to let reap read it.
- **Changes after the first import go by hand,** read back from the copy.
- **ARMSX2's settings file goes only into a data folder you set,** until check 6 says its default folder works.
- **No new format number:** the stored scans gain fields and are reshaped in the same change, as before reap's first release.

## Considered, and not proposed

- **ARMSX2's "Restore app data" with a zip reap builds.** It is the one file that reaches the hotkeys. Restore writes the
  zip's preferences file over ARMSX2's whole one, so reap would author every private key ARMSX2 has, setup state included,
  and lose the ones it doesn't know. reap writes only the keys it manages.
- **ARMSX2's "Import game settings".** It lays a file's display settings over those of an install already set up, for a
  walk through Android's file picker and a confirmation. Up to four display settings by hand are about as many taps, and
  reap can read those back; the picker's steps it can't name.
- **ARMSX2's setup without its wizard.** The source shows a start with a game, and a BIOS already in its folder, marks setup
  as done. That is about setup, not settings; it is a backlog line.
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
| an import line names a key its copy carries | enforced: `check_mapping` |
| a carried key is written the way the app holds it | enforced once `stored_as` is in the scan: the handler refuses a key without it where the type doesn't say |
| the labels of a copy's `steps`, and of a tap, are the app's | enforced: read by the scanner |
| reap's file is told from the app's own, and from another install's | enforced: the bytes on record, the file's time against the install's, and the record of the hand-over |
| a copy that went stale after a switch was turned off is noticed | not enforced: `plan` shows its date and no more |
| a whole file is replaced only in an app not set up | enforced: by whether the app held its ROM folder before reap's first file |
| a tap landed where it was meant to | enforced only as far as the second screen read shows it |
