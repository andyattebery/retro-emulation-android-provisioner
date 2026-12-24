# Shader Plan S3, the Setting, the Table and the Preset: Implementation Plan

> **For agentic workers:** this plan is built in the session that wrote it (superpowers:executing-plans), task by task,
> each task its tests first. One fresh Opus reviewer reads the whole branch at the end. Steps use checkbox (`- [ ]`)
> syntax. A subagent, if one is used, runs on Opus.

**Goal:** `display.shader: <name>` in a config, or a built-in default, puts a look from RetroArch's own shader pack on
a system: reap writes the system's preset file and turns shaders on for that system alone, and leaves a preset you
changed on the device.

**Architecture:** A look is a name in a `shaders:` table that merges through the waterfall. The settings step works
out the look in effect at each of RetroArch's three levels (a system's folder, a core, the app), writes one whole
preset file where the level's look isn't the level below's, and sets the switch, `video_shader_enable`, as an ordinary
key of that level's override. What a preset file "is" is what RetroArch would load from it, worked out from the stored
shader facts, so a file is compared by meaning and never by its text.

**Tech Stack:** Python ≥ 3.11, PyYAML, pytest, adb.

**Spec:** `plans/2026-12-24-display-shaders-design.md`, sections 4 and 5 and its Cost line for S3, approved by the user
on 2026-12-24 00:52 CST; its review, `tasks/2026-12-24-display-shaders-design-review.md`. "The design" below.

**Not in this plan:** a name of several presets, and the Game Boy Advance and Game Boy Color defaults (S4); 120 Hz;
adopting into the config what was set on the device; pushing the pack, which is planned only if check S-a fails; GLSL.

**Status: approved by the user on 2026-12-24 ("Approve, checks first").** The record is
`tasks/2026-12-24-shader-plan-s3.md`.

**Run 2026-12-24.** The by-hand checks came first and passed (S-a, S-d, S-e, S-g, and S-b's first half), so the design
stands as written. Tasks 2 to 7 were then built, code before the docs, so that S-f could run while the RP5 was
connected; the docs (Task 1) followed. What the build did differently from the tasks below:

- **No `quiet` on a level.** The switch is added only past the point where overrides are known to be on, so the notes
  that name systems never see a built-in look's switch; the overrides-off note asks the looks which levels have a look
  of yours (`scoped._own_look`).
- **`_sets` counts only a value of yours,** for every setting: nothing built in was set for a system or a core before.
- **The format handler never fails a parse.** A preset reap can't follow is one it leaves, with why, not a file it
  can't read.
- **A look's number counts as the six places the file keeps of it,** or a finer one would be rewritten on every run.
- **`Looks.level` is one call for a level,** giving the switch and the name the level carries, in place of the plan's
  separate `switch` and `preset`; `Looks.for_app` is the app's own level.
- **A preset that is the config's look already is listed,** `record … reap takes it as its own`, and counts as a
  change: `reap apply` does nothing for a plan with no change, so the record was never made (the review, finding 1).
- **Every task is done.** S-f passed on the RP5 for one system of each look (the SNES, the Game Gear, the Game Boy),
  so Task 9's thirteen defaults are in; the other ten systems' looks are unseen on a device.
- **S-f doesn't go through a full `reap apply`:** the RP5 was set up from another thread's branch, and a full apply from
  this one would undo that thread's settings. A harness hands `SettingsStep.apply` only RetroArch's shader lines.

## Decided by the user, in the design

| | |
|---|---|
| the facts | stored whole (`src/reap/data/shaders/retroarch.json`, 4.1 MB, S2) |
| the table of names | a top-level `shaders:` key merged through the waterfall; `display.shader` takes a name or `none`, never a pack path |
| what reap manages | a system's shader only where a look is set for it. No built-in `none`, so a shader you set up in RetroArch's menu for another system keeps working |
| a preset changed on the device | "leave it", and `plan` says what differs. reap records what it wrote |
| a number from a guide | belongs to the device it was tuned on: the pack's own values built in, the Nova's in its profile |
| 120 Hz | not in this piece |

## Decided here

Small things, each with what it costs. None changes an answer above.

1. **The config loads the shader facts only when one of your tiers sets something under `shaders:`.** The built-in
   table is the same on every run: a test checks it against the facts, and `reap-scan shaders scan` says Broken when a
   release takes away what it uses. `plan` and `apply` load the facts when an app has a look to write. Cost: a
   built-in table that is wrong would fail at `plan`, not at load; the test stands in the way.
2. **Both forms of a preset are compared,** a `#reference` file and one that lists its passes. S3 writes only the
   first. Cost: about 150 lines, and RetroArch's defaults for a pass read from `video_shader_parse_pass`
   (`gfx/video_shader_parse.c:549-760`).
3. **The mapping's `shader:` block has five lines, not the design's three.** The step names no app, so the two
   RetroArch keys the design's text reads (`bundle_assets_extract_last_version`, `bundle_assets_dst_path`) are named
   there. Cost: two lines a maintainer keeps; `uses()` lists them, so a scan says Broken when one goes.
4. **While RetroArch's record isn't the installed build's, a preset is held, not written.** `apply` opens RetroArch,
   waits for the record, and writes when it comes. Cost: on a device where the unpacking never finishes, no shader
   until it does; the outcome says what to do.
5. **A look of several presets is refused when the config loads,** `a look of several presets isn't built yet`, until
   S4. Cost: none that S4 doesn't remove.
6. **The switch isn't set for a name whose preset can't load** (the driver isn't Vulkan there, or
   `auto_shaders_enable` is off), as the design says. For `none` it is always set to false: that is a key and has
   nothing to do with Slang. Cost: none.
7. **"The level below has this look" counts only where that level's preset can load.** With the app's look `crt` on
   `gl` and one core on Vulkan through `cores.<core>.settings.display.backend`, the core's file is written, since no
   `global.slangp` is. Cost: none.
8. **A by-hand app is never asked for a shader.** A name of yours that reaches one gets `<app> display.shader: no key
   for it`, as any app without a `shader` block does. Cost: none.
9. **Two wordings for a preset reap leaves:** `was changed on the device` where reap wrote that path before, `isn't
   one reap wrote` where it never did. Cost: none.
10. **The notes that are generic sentences** name the key and the value, not "its Vulkan driver": `a shader needs
    video_driver vulkan and it is gl here`. The step reads the place's conditions from the stored scan and can't know
    what a key means. Cost: a plainer sentence than the design's.

## What S1 and S2 left, and how S3 takes it

- **`bundled_shaders` is `shaders` at the `private` base.** The folder on the device is the package's `dataDir`, then
  the shader facts' `root` less `assets/`: `/data/user/0/com.retroarch.aarch64/shaders/shaders_slang`. S3 checks that
  the `root` less `assets/` starts with the place's path and a `/`; otherwise it is the app's problem line and no
  preset is written.
- **The facts' shape is S2's:** `ShaderFacts.declared(shader)` gives a pass file's parameters, and
  `resolve_preset(facts, preset)` a preset as RetroArch loads it alone. S3 builds on both and changes neither.
- **479 of 1,822 presets are unusable,** 468 of them Mega Bezel's. A name that uses one is refused with the stored
  reason.
- **`scan/cli.py`'s `_uses`** is filled from the built-in table (Task 7).
- **`parse_lines` moves** from `reap.scan.shaderpack` to `reap.appdata`, since `reap` never imports `reap.scan`
  (architecture.md) and the step has to read a preset on a device by RetroArch's rules.

## The pieces

```
 data/settings.json   display.shader: {type: shader} ─┐
 data/defaults.yaml   shaders: crt, lcd-grid, game-boy│  config/merge.py     a tier that sets presets starts the name afresh
                      systems.<13>.settings (Task 9)  ├► config/validate.py  the table's shape; display.shader is none or a name;
 data/profiles.yaml   rp-nova: its five numbers       │                      a name of yours against the shader facts
 config.yaml          shaders:, display.shader ───────┘
                                                             │ Resolved
 data/apps/retroarch.yaml  shader: the switch, where the     ▼
                           pack is, the unpacking's record   settings/shaders.py   for the app, each core and each system:
 data/apps/retroarch.scan.json  four preset places, their      the look in effect ─► is its preset's place in use there?
                           three conditions, bundled_shaders     ─► the switch, into that level's override (scoped.py)
 data/shaders/retroarch.json    every preset and parameter       ─► the preset: absent, reap's, the config's, or yours
                                                                    (appdata/presets.py: what a file loads)
 var/devices/<serial>/state.json   presets: what reap wrote  ◄──┘        │
                                                                         ▼
                                    <config>/<library_name>/<folder>.slangp, written whole; <folder>.cfg, one key
```

| file | what S3 does to it |
|---|---|
| `src/reap/appdata/settings.py` | the `shader` type: a name's form, or `none` |
| `src/reap/appdata/apps.py` | `Apps.shader_pack()`, the one app's shader facts, loaded once, on first use |
| `src/reap/appdata/mapping.py` | the `shader` block (`Shader`, `KeyRef`), its checks in `check_mapping`, its keys in `uses()` |
| `src/reap/appdata/presets.py` (new) | a preset file by meaning: `parse_lines` (moved), `Loaded`, `loaded_pack`, `loaded_text`, `preset_text`, `differences` |
| `src/reap/appdata/shaders.py` | nothing but an import: `parse_lines`' number reader is shared |
| `src/reap/scan/shaderpack.py`, `scan/cli.py` | `parse_lines` imported from `reap.appdata`; `_uses` filled |
| `src/reap/config/validate.py`, `merge.py`, `resolve.py` | `shaders:` checked, merged with its one rule, and a name of yours checked against the facts |
| `src/reap/device/facts.py` | `PackageInfo.data_dir` |
| `src/reap/state.py` | `presets`: what reap wrote, by app and path |
| `src/reap/settings/formats.py` | the `shader_preset` handler: read by RetroArch's line rules, never edited in place |
| `src/reap/settings/places.py` | a `when: key` condition judged by values given for the file's level (`given`) |
| `src/reap/settings/shaders.py` (new) | the look at each level, the switch, which file, what `plan` says |
| `src/reap/settings/scoped.py`, `wanted.py`, `files.py`, `step.py` | the hooks: a level's look, a file written whole, the wait for the unpacking, the record |
| `src/reap/data/…` | `settings.json`, `apps/retroarch.yaml`, `defaults.yaml`, `profiles.yaml` |
| `docs/` | spec.md, architecture.md, and topics settings, defaults, configuration, scanning, writing, devices, retroarch |

`config/show.py` needs no change: it already walks any map, so `shaders.crt.parameters.sat  1.1  built-in model
profile "rp-nova"` comes out of the merge's sources. A test says so.

## The schemas

### `settings.json`, one line

```json
  "display.shader": {"type": "shader"}
```

| type | a value is |
|---|---|
| `shader` | `none`, or text in a name's form: lower-case letters and digits in words joined by `-`. Whether the name is in the device's table is checked on the merged config |

### `shaders:`, in any tier

```yaml
shaders:
  crt:    {presets: [crt/crt-gdv-mini-ultra-trinitron], parameters: {warpY: 0.0, sat: 1.0}}
  royale: {presets: [crt/crt-royale]}
```

| field | holds | checked, and when |
|---|---|---|
| `shaders.<name>` | a look | each tier: the name's form, and that it isn't `none`; only `presets` and `parameters` inside |
| `presets` | one pack preset, by its path under the pack without `.slangp` | each tier: a list of one text. The merged table, for a name one of your tiers touches: the facts hold it, and not as `unusable` |
| `parameters` | a number for a parameter id | each tier: a map of text to a number, never true or false. The merged table, the same names: the preset's passes declare the id |

- **The merge:** maps merge key by key, so a tier gives one number without restating the name. **A tier whose entry
  has `presets` starts that name afresh:** everything the tiers below it gave the name is dropped, sources included.
- **A merged name needs `presets`:** one with `parameters` alone, built in nowhere, is an error naming it.
- **Errors,** each with the closest known spelling where there is one:
  `shaders.royale.presets: crt/crt-royal isn't a preset of retroarch's shader pack (did you mean crt/crt-royale?)`;
  `shaders.x.presets: crt/crt-effects/glow_trails can't be used: a pass names a file the pack doesn't hold: crt/stock.slang`;
  `shaders.gba.parameters: profile isn't a parameter of handheld/color-mod/gba-color (did you mean mode?)`;
  `systems.nintendo_snes.settings.display.shader: crtt isn't a shader name (did you mean crt?)`.
- **No range check:** a value outside the id's declared range is written as given (the design, finding 10).

### The mapping's block (`retroarch.yaml`)

```yaml
shader:
  setting: display.shader
  switch: {file: retroarch.cfg, key: [video_shader_enable]}
  shaders: bundled_shaders
  unpacked: {file: retroarch.cfg, key: [bundle_assets_extract_last_version]}
  unpacked_to: {file: retroarch.cfg, key: [bundle_assets_dst_path]}
```

| field | holds | `check_mapping` holds it to |
|---|---|---|
| `setting` | the setting that names the look | a setting of type `shader`, with no route of its own in `settings:` |
| `switch` | the key that turns the app's shaders on | a key of an unscoped file with its own keys; a `bool` with a stored default |
| `shaders` | the place the pack is in | a folder place whose every `at` is at the `private` base |
| `unpacked` | the key that holds the build whose bundle the app last unpacked | an `int` key of such a file |
| `unpacked_to` | the key that holds where | a `path` key of such a file |
| (the places) | | the stored scan has a `shader_preset` place with no scope, one of scope `core` and one of scope `content_folder`, each with `keys_from: shaders` |

A `by_hand` mapping takes no `shader` block.

### `presets` in `state.json`

```json
"presets": {"retroarch": {"first_install_time": "2026-12-24 00:00:17",
            "written": {"/storage/emulated/0/RetroArch/config/Snes9x/snes.slangp": {"text": "#reference \"…\"\nsat = \"1.000000\"\n…", "at": "2026-12-24T16:20:00+00:00"}}}}
```

What reap wrote at each path, as text. Records made under another `firstInstallTime` read as none: the app was
reinstalled. What reap does differently because of it: it rewrites a preset only when the file still loads as this
text does.

### The preset reap writes

```
#reference "/data/user/0/com.retroarch.aarch64/shaders/shaders_slang/crt/crt-gdv-mini-ultra-trinitron.slangp"
sat = "1.000000"
warpY = "0.000000"
```

The reference, then a line for each parameter of the name whose value isn't what the pack preset gives alone, sorted
by id, each as RetroArch writes a number (`%f`). LF endings, a last newline, nothing else.

### What a preset file loads (`reap.appdata.presets.Loaded`)

| part | from a `#reference` file | from a file that lists passes |
|---|---|---|
| passes | the pack preset's, through `resolve_preset` | each `shader<n>`, its path taken from the file's folder and found under the pack's folder on the device |
| a pass's lines | each of the thirteen as RetroArch reads it, a missing one as its default: filter unset, `clamp_to_border`, no mipmap, no sRGB or float buffer, no alias, frame count 0, and no scale at all unless a scale type is given | the same |
| textures | the pack preset's, a path the file replaces | each id in `textures`, with its three lines |
| values | every parameter the passes declare: the pack preset's value, then the file's own line, as a 32-bit float | the shader's default, then the file's own line |

Two files are the same when all three parts are equal. `feedback_pass` isn't compared: no Vulkan code reads it.
A file reap can't follow is `Unfollowed`, with why: more than one `#reference`; a reference or a pass outside the
pack's folder, or abbreviated with `:` or `~`; a pack preset that is gone or unusable; lines RetroArch's parser
refuses. Such a file is never the wanted one and never reap's, so it is left.

## The rules

### The look at each level

For an app whose mapping has a `shader` block. A level is the app, a core of an enabled system the app runs, or such
a system. Its look is `effective(…)[display.shader]` at that level: yours before built-in, then system, core, app,
`settings:` (plan 4's R5). So a level inherits, and "no look" means no tier gives one anywhere below it.

| level | its override | its preset | the level below |
|---|---|---|---|
| the app | `retroarch.cfg` itself | `global.slangp` | none |
| a core | `<library_name>/<library_name>.cfg` | `<library_name>/<library_name>.slangp` | the app |
| a system | `<library_name>/<folder>.cfg` | `<library_name>/<folder>.slangp` | its core |

R12 as built: a system whose folder is its core's name but for case has no level of its own; the core's level takes
that system's look, as it takes its settings.

### Whether a level's preset can load

The preset place's conditions come from the stored scan (three keys of `retroarch.cfg`). Each is judged by the value
in effect at the level: what reap wants in that level's file (so the switch it is about to write, and a
`display.backend` in effect there), else what that level's override holds on the device, the core's, `retroarch.cfg`,
then the key's stored default.

| the level's look | every condition holds | reap |
|---|---|---|
| a name | yes | sets the switch to true there, and decides the preset (below) |
| a name | no | writes neither. One note for the app, by the key that fails (below) |
| `none` | either | sets the switch to false there; never writes or removes a preset |
| no look | either | touches nothing at that level |

The switch is an ordinary key from there on: added to the level's override where it differs from what applies
without it, rewritten wherever the override already holds it (writing.md, "RetroArch's per-core and per-system
files"). While `auto_overrides_enable` is off, a core's and a system's switch can't be written, so neither is their
preset; the app's own level isn't affected.

### The preset at a level whose look is a name that can load

`W` is what the config's look loads. `D` is what the device's file loads. `R` is what the text reap last wrote there
loads.

| the file | the level's look is the level below's | reap |
|---|---|---|
| isn't there | no | creates it |
| isn't there | yes | nothing: the file below serves |
| `D` is `W` | either | nothing; records it as written where the record says otherwise, so it is reap's from then on |
| `D` is `R`, not `W` | either | rewrites it, whole |
| anything else | either | leaves it, with a note on every run |

"The level below has the look" only where that level's own preset can load (decision 7).

### What `plan` prints

```
  set              retroarch      Snes9x/snes.cfg          video_shader_enable            (absent) -> 'true'
  set              retroarch      Snes9x/snes.slangp       shader                         (absent) -> 'crt'   (sat 1, warpY 0)
  set              retroarch      Snes9x/snes.slangp       sat                            '1' -> '0.95'
  set              retroarch      Snes9x/snes.slangp       shader                         'handheld/lcd-grid-v2' -> 'crt'   (sat 1, warpY 0)
```

- **A new file** is one line: the name, and after it the name's own numbers, sorted by id.
- **A file reap rewrites** lists each parameter whose value differs, old and new as the shortest number; or, where it
  loads another preset, one `shader` line from the pack preset it loads now.
- **The file's name** is the last two parts of its path, or `global.slangp`.

Notes, each once for the app:

| when | the note |
|---|---|
| a name can't load anywhere, for a key a setting writes | `retroarch: a shader needs video_driver vulkan and it is gl here, so none is written; apps.retroarch.settings.display.backend: vulkan turns them on`. Printed for built-in looks too (the design's decision 5) |
| the same, for some levels only | `retroarch: a shader needs video_driver vulkan and it is gl for nintendo_64 and sega_saturn, so none is written for them` |
| a name can't load, for a key no setting writes; only for looks your config set | `retroarch: auto_shaders_enable is false, so the shaders for nintendo_snes won't take effect` |
| a preset reap leaves | `retroarch: Snes9x/snes.slangp was changed on the device (sat 0.95; your config gives 1); reap leaves it`. Several numbers: `(sat 0.95, warpY 0.02; your config gives sat 1, warpY 0)`, the first three and `and 2 more`. Another preset: `(it loads crt/crt-royale; your config gives crt)`. One it can't follow: `(reap can't follow it: <why>)`. A path reap never wrote starts `isn't one reap wrote` |
| another preset in a core's folder, where a level of that core has a name that loads | `retroarch: <path> is the shader for the games it covers; reap leaves it` |
| a preset is created or rewritten, and the record is the installed build's, which is the facts' | `retroarch: its shaders are in its own storage, where reap can't look; its record says it unpacked build 1763607214's` |
| the same, and the installed build isn't the facts' | `retroarch: build <n> is installed and reap's shader facts describe 1763607214; written anyway` |
| the same, and the record isn't the installed build's | `retroarch: it hasn't unpacked its shaders yet; apply opens it once and waits` |
| a name of yours reaches an app with no `shader` block | `<app> display.shader: no key for it`. `none` says nothing there |

Problems, each the app's, and then no preset and no switch for a name:

- `retroarch: reap has no shader facts for it, so no shader is written`;
- `retroarch: dumpsys package gives no dataDir for it, so reap can't say where its shaders are`;
- `retroarch: bundle_assets_dst_path is <value>, not its own folder <dataDir>, so reap can't say where its shaders are`;
- `retroarch: its shader facts' root, <root>, isn't under <place's path>`.

The notes that name systems (`no facts for core`, `auto_overrides_enable is false, so the settings for …`, `has no
file per folder`) count a look only where your config set it: a built-in look alone names nothing.

### `apply`

1. As for every file: the app's work is worked out again from the device, kept to the files the plan listed.
2. Where a preset is to be written and the record isn't the installed build's: RetroArch is opened once, reap reads
   `retroarch.cfg` once a second until the record is the build's, for up to `UNPACK_WAIT` seconds (180 until check
   S-c times it), then closes it the gentle way. Still not the build's: one pending outcome, `retroarch: its shaders
   aren't unpacked yet, so <n> shader files weren't written; open retroarch once and leave it until it has finished
   unpacking, then run again`, and its other files are written as usual.
3. A preset is written whole: read again once the app is closed, and written only if its bytes are the ones the
   decision was made on (else `changed since it was read; run plan again`); pushed beside it as `.reap-tmp`, copied
   in, read back. An original is kept as for any file reap changes.
4. Each preset written, and each one found to be the config's already, is recorded in `state.json`.

## Enforced by code, or convention

| | |
|---|---|
| a name of yours uses a preset the pack holds, and ids its passes declare | code: validation against the facts when the config loads |
| the built-in table is right for the stored facts | code: a test over `defaults.yaml`, `profiles.yaml` and the facts; `reap-scan shaders scan` says Broken |
| a preset is rewritten only when it loads as the text reap last wrote | code: the record and `Loaded`, tested on both forms |
| a name's switch is set only where its preset can load | code: the place's stored conditions, judged at the level |
| the mapping's five lines name real keys and places | code: `check_mapping`; a scan says Broken when one goes |
| the pack on the device is the one the facts describe | partly: the installed versionCode and RetroArch's own record. reap never lists the folder |
| the preset reap writes loads, and the switch works from an override | checks S-a and S-b, once |
| a look is right for a screen | nothing: taste |

## Device checks

None has run. The RP5 is connected (2026-12-24 09:55 CST) with RetroArch 1.22.2 installed today, games on its card
and nothing in RetroArch's config folder but `remaps`. Its driver is `gl`: plan 4's check for Vulkan (`devices.md`
check 52) hasn't run on any device, so no profile sets Vulkan, and S3's checks set it themselves. Read from the RP5
already, changing nothing: `dataDir` is `/data/user/0/com.retroarch.aarch64`, `bundle_assets_dst_path` is the same,
and `bundle_assets_extract_last_version` is the installed versionCode.

Each check below writes to the device or needs the user to look, so each waits for their "ready".

| | check | by hand, before the code | what waits on it | if it fails |
|---|---|---|---|---|
| S-g | with `gl`, a `.slangp` in place and the switch on does nothing and shows no error | yes | the driver note's wording | the note says what it does |
| S-a | a three-line preset in the config folder that names the bundled pack loads under Vulkan | yes | every default (Task 9) | the pack is pushed instead: its own plan, the design's "If check S-a fails". S3's code ships without defaults |
| S-b | the switch works from a content folder's override while `retroarch.cfg` has it off: that folder's games show the shader, another's don't; `false` in one stops a core's preset | yes | the switch as the user chose it | the design's decision 3, last column: the switch in `retroarch.cfg` while any system has a look. Its own change, put to the user |
| S-d | Save > Content Directory Preset over a preset reap made: does the file change, and what is its `#reference` line then | yes, on the file from S-a | the compare, and the note for a changed preset | where RetroArch can't write it, `plan` says a preset reap made can't be changed from the menu |
| S-e | a game started and left with a preset loaded leaves the preset and the override byte for byte | yes | "a second `plan` lists nothing" | the compare learns what RetroArch rewrote |
| S-f | each of the three looks on a game of each of its systems, through `reap apply` | no: needs the code | that look's default (Task 9) | the name is corrected, or that system's default waits |
| S-c | how long the unpacking takes on a fresh install, what the record is before it ends, and what a game started from ES-DE shows meanwhile | no: needs a fresh install | `UNPACK_WAIT`, the wait note | the wait stays 180 s, unmeasured |

**The by-hand five take one sitting,** about ten minutes of the user's, and decide whether the design stands, so they
come before Task 1 if the user says "ready". What reap would write is put in place with adb; the user starts games and
says what they see. The steps are in "Before Task 1".

**Which default waits on what:**

| default | ships when |
|---|---|
| the `shader` type, the table, the three names, the Nova's five numbers, all the code | with this plan: nothing is wanted until a system names a look |
| `display.shader: crt` for the ten, `lcd-grid` for the two, `game-boy` for the Game Boy | S-a and S-b have passed, and S-f for that look (Task 9) |
| any shader with an empty config | also plan 4's Vulkan default for the chipset (check 52): until then the driver note prints and nothing is written |
| the Nova's `sat` 1.10 and its four Game Boy numbers | with this plan, unseen by reap (the design, decision 6) |

## Global Constraints

- Both suites pass before a task is called done: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`.
- `docs/` holds current facts only. A feature changes in `docs/spec.md` first, then its topic doc.
- `tests/test_architecture.py` holds the layer table: `reap.appdata` (1) imports nothing of `reap.config` (2),
  `reap.scan` (3) or `reap.settings` (5). `reap.settings` never imports `reap.scan`.
- No `format` number is bumped. `retroarch.scan.json` and `shaders/retroarch.json` aren't touched.
- The step names no app: every RetroArch fact comes from the stored scan, the mapping or the shader facts.
- No golden or expected-output files; a test states what it checks in its name.
- Commits: `git add` and `git commit` on this branch, a subject line only. No merge, push or rebase.
- Nothing is written to a device, and nothing the user must watch is started, before their "ready".

## Review Focus

Inputs the design doesn't spell out and a person will meet. Each has its test in the task named.

1. **A preset on the device with CRLF endings, a byte order mark, or bytes that aren't UTF-8:** read as RetroArch
   reads it where it can be, else `Unfollowed`; never a crash, never rewritten. (Task 4)
2. **`shaders:` with a number written as text, or as true:** refused when the config loads, naming the id. (Task 2)
3. **RetroArch installed in this run, or never opened:** no shader line; the one note that its per-core and
   per-system files follow on a later run. (Task 6)
4. **A preset that is there and can't be read:** that file's problem; the other systems go on. (Task 6)
5. **A name redefined to another preset while reap's old file is there:** rewritten, with a `shader` line from the
   old preset to the name. (Task 6)

## Before Task 1

- [ ] `git log --oneline -1` is `0d8a0e7` or a descendant; `uv run pytest -q` passes.
- [ ] **The by-hand checks, on the user's "ready".** With RetroArch closed (`am force-stop`), by adb:
  1. Copy `retroarch.cfg` to the scratchpad. Push `RetroArch/config/Snes9x/snes.slangp`, the three lines under "The
     preset reap writes", and `Snes9x/snes.cfg` holding `video_shader_enable = "true"`.
  2. **S-g.** The user starts an SNES game and says what the picture is and whether a message showed.
  3. Set `video_driver = "vulkan"` in `retroarch.cfg`, the file's other lines untouched.
  4. **S-a, S-b.** The user starts the same SNES game (scan lines and a mask: the preset loaded), then an NES game
     (plain: the switch reached one folder only).
  5. **S-e.** `cmp` the two files with what was pushed.
  6. **S-d.** In the SNES game: Quick Menu > Shaders > change Saturation > Save > Save Content Directory Preset. Read
     `snes.slangp` back: its `#reference` line and its numbers.
  7. **S-b, the second half.** Push `Snes9x/Snes9x.slangp` (the same three lines) and `Snes9x/Snes9x.cfg` with the
     switch true; move `snes.slangp` aside and set `snes.cfg` to `"false"`. The user starts the SNES game: plain.
  8. Put `retroarch.cfg`'s `video_driver` back, and remove the four files this check made, unless the user wants
     them kept.
  Each result goes into the task file and `docs/topics/devices.md` (Task 8 writes the rows).

---

### Task 1: The docs

**Files:** `docs/spec.md`, `docs/architecture.md`, `docs/topics/settings.md`, `defaults.md`, `configuration.md`,
`scanning.md`, `writing.md`, `devices.md`, `retroarch.md`.

Written to this plan's "The schemas" and "The rules", as current facts, before the code. A later task that finds the
code must differ changes the doc sentence in the same commit.

- [ ] **spec.md:** Status (shaders for one pack preset built; core options and stacks planned); feature 12 (a look is
  a name in `shaders:`; reap leaves a preset changed on the device); feature 13 (the shader facts are used); feature 14
  (a preset is written whole; the switch in the level's override); Planned keeps stacks, 120 Hz and core options.
- [ ] **settings.md:** `display.shader` in the table and in Display; a new section "Shaders" (the table of names, the
  three built-in ones, a name of your own, `none`, one number in one tier, no unset, no range check); the `shader`
  type's row; the count of settings, 23.
- [ ] **configuration.md:** Merging (the `presets` rule); Validation (`shaders:` and a `display.shader` value); the
  key reference (`shaders.<name>.presets`, `.parameters`, `settings.display.shader`); `reap config show`'s rows.
- [ ] **defaults.md:** a "Shaders" section: the three names with their presets and numbers, the Nova's numbers and
  why they are the Nova's, and that no system has a look until Task 9.
- [ ] **scanning.md:** the mapping's `shader` block and its checks; "The shader pack" loses "nothing uses them yet"
  and gains what Broken reads; `parse_lines`' home.
- [ ] **writing.md:** a section "RetroArch's shader presets" after "RetroArch's per-core and per-system files": the
  levels, whether a preset can load, the preset's table, `plan`'s lines and notes, the wait; `shader_preset` under
  Encoders and formats; `presets` under What reap records; Safety (a preset is written whole, and only one reap wrote).
- [ ] **devices.md:** rows 55 to 61 for S-a to S-g, with how and "if it fails"; the opening paragraph's sentence on
  which checks wait on what.
- [ ] **retroarch.md:** the first paragraph: shaders are written, where the pack is, RetroArch's record.
- [ ] **architecture.md:** the Modules rows (`appdata/presets.py`, `settings/shaders.py`, and each changed row);
  `state.json`'s sections in the table of units; the diagram's `presets` line.
- [ ] `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py` passes. Commit: `shader plan S3: the docs`.

### Task 2: The setting's type, and the table through the config

**Files:**
- Modify: `src/reap/data/settings.json`, `src/reap/appdata/settings.py`, `src/reap/appdata/apps.py`,
  `src/reap/appdata/__init__.py`, `src/reap/config/validate.py`, `src/reap/config/merge.py`,
  `src/reap/config/resolve.py`
- Test: `tests/test_config_shaders.py` (new), `tests/test_appdata.py`, `tests/test_config_show.py`

**Interfaces, produced:**
- `reap.appdata`: `NO_SHADER = "none"`; `shader_name(value: Any) -> bool`, text in a name's form, `none` included;
  `"shader"` in `SETTING_TYPES`.
- `Apps.shader_pack() -> ShaderFacts | None`: the facts in the one file under `<apps_dir>/../shaders/`, loaded once;
  None with no file; a ConfigError with two.
- `reap.config.validate`: `"shaders"` in `TOP_KEYS`; `shader_problems(name: str, entry: dict, facts: ShaderFacts) ->
  list[str]`; `validate_resolved(values, where, settings=None, *, pack: Callable[[], ShaderFacts | None] | None =
  None, names: Collection[str] = ())`, which checks every `display.shader` value against the merged table, and the
  names in `names` against `pack()`.
- `reap.config.merge`: a tier's entry at `("shaders", <name>)` that holds `presets` replaces the name.
- `reap.config.resolve.resolve`: gives `validate_resolved` the names your tiers touch, and `builtin.apps.shader_pack`.

- [ ] **Tests first** (`tests/test_config_shaders.py`), each on a config of a few lines and made-up `ShaderFacts`
  with two presets, one unusable:
  - `test_a_shader_value_is_none_or_a_name`: `Setting("display.shader", "shader").check` passes `none`, `crt`,
    `game-boy-2`; refuses `CRT`, `crt/royale`, `true`, `3`, `""`, each with `expected a shader name`.
  - `test_a_tier_takes_presets_and_parameters_and_nothing_else`: `validate_layer` refuses `shaders: {crt: {preset:
    […]}}` (unknown key, `did you mean`), `{none: {…}}`, `{Crt: {…}}`, `presets: crt/x` (not a list), `presets: []`,
    `parameters: {sat: "1.0"}` and `{sat: true}` (Review Focus 2), each naming its path.
  - `test_two_presets_are_refused_until_stacks_are_built`: the message holds `a look of several presets isn't built yet`.
  - `test_one_number_merges_into_a_name`: two layers; the merged `crt` has the lower tier's `presets` and both
    tiers' parameters, and `sources[("shaders","crt","parameters","sat")]` is the upper tier's label.
  - `test_a_tier_that_sets_presets_starts_the_name_afresh`: the lower tier's `warpY` is gone from `values` and from
    `sources`; a third tier above still merges into the new one.
  - `test_a_shader_value_must_be_a_name_in_the_merged_table`: `systems.nintendo_snes.settings.display.shader: crtt`
    raises with `did you mean`; the same at `settings`, `apps.<app>.settings` and `cores.<core>.settings`; `none` passes.
  - `test_a_name_of_yours_is_checked_against_the_facts`: an unknown preset (hint), an unusable one (its reason), an
    undeclared id (hint), each one error naming the name; a name with `parameters` and no `presets`.
  - `test_the_facts_are_not_loaded_for_a_config_that_names_no_look_of_its_own`: `resolve` with a counting `pack`
    never calls it for `systems.x.settings.display.shader: crt` alone, and calls it once for `shaders: {crt:
    {parameters: {sat: 0.9}}}`.
  - `test_config_show_names_the_tier_of_a_number` (`tests/test_config_show.py`): `render` has a row
    `shaders.crt.parameters.sat` with the upper tier's label, and `shaders.crt.presets` as a list.
- [ ] Run them: each fails for want of the type or the key.
- [ ] Implement, in the order of the interfaces above. `_check_shaders` sits beside `_check_settings`;
  `shader_problems` uses `resolve_preset(facts, preset).parameters` for the ids and `difflib` for the hints.
- [ ] Both suites pass. Commit: `display.shader and the table of shader names in the config`.

### Task 3: The mapping's block, and `dataDir`

**Files:**
- Modify: `src/reap/appdata/mapping.py`, `src/reap/appdata/__init__.py`, `src/reap/device/facts.py`,
  `src/reap/data/apps/retroarch.yaml`, `src/reap/settings/wanted.py`
- Test: `tests/test_appdata.py` (or the file that holds `check_mapping`'s tests), the device facts' test file,
  `tests/test_settings_wanted.py`, `tests/test_builtin_data.py`

**Interfaces, produced:**
- `KeyRef(file: str, key: tuple[str, ...])`; `Shader(setting: str, switch: KeyRef, shaders: str, unpacked: KeyRef,
  unpacked_to: KeyRef)`; `Mapping.shader: Shader | None`; `"shader"` in `_MAPPING_BLOCKS`; `Mapping.uses()` holds the
  three keys.
- `PackageInfo.data_dir: str | None`, the first `dataDir=` line of `dumpsys package`.
- `wanted._unrouted` passes over the block's setting; `_no_key_notes` and `_by_hand` pass over a setting of type
  `shader` whose value is `none`, and `_by_hand` gives a name the no-key note in place of an instruction.

- [ ] **Tests first:**
  - `test_a_shader_block_names_its_setting_switch_and_places`: a made-up scan with the three preset places and a
    `private` folder place loads and checks clean; `uses()` holds the switch and the two record keys.
  - `test_a_shader_block_is_held_to_the_stored_scan`, one case each: a setting that isn't of type `shader`; the
    setting also routed in `settings:`; a switch that isn't a `bool` with a default; a switch in a per-core file;
    `shaders` naming a file place, or a folder at `shared`; `unpacked` a `string` key; `unpacked_to` a `bool` key; a
    scan with no core preset place; a `by_hand` mapping with a block.
  - `test_dumpsys_package_gives_the_data_dir`: `parse_dumpsys_package` on text holding `dataDir=/data/user/0/x.y`
    gives it; None where the line is missing.
  - `test_none_is_never_noted_and_a_name_of_yours_is`: `app_wanted` for a mapping with no block, `display.shader`
    in effect as yours: `none` gives nothing, `crt` gives `<app> display.shader: no key for it`; a built-in `crt`
    gives nothing; a `by_hand` mapping lists neither as an instruction.
  - `test_retroarchs_mapping_has_its_shader_block` (`tests/test_builtin_data.py`): the shipped mapping loads with
    the five lines, checked against the shipped scan.
- [ ] Run them; they fail. Implement; add the block to `retroarch.yaml`.
- [ ] Both suites pass. Commit: `retroarch's shader block, and dataDir from dumpsys`.

### Task 4: What a preset file loads

**Files:**
- Create: `src/reap/appdata/presets.py`
- Modify: `src/reap/appdata/__init__.py`, `src/reap/appdata/shaders.py` (`_number` becomes `number`),
  `src/reap/scan/shaderpack.py`, `src/reap/settings/formats.py`, `src/reap/appdata/scan.py` (`_LINE_FORMATS`)
- Test: `tests/test_appdata_presets.py` (new), `tests/test_settings_formats.py`, `tests/test_scan_shaderpack.py`

**Interfaces, produced** (`reap.appdata`):
- `parse_lines(text: str) -> tuple[list[str], dict[str, str]]`, moved as it is, but for the `#include` refusal, now
  a `ValueError` that `shaderpack` turns into its `ScanError`.
- `Loaded(passes: tuple[LoadedPass, ...], textures: tuple[tuple[str, LoadedTexture], ...], values: tuple[tuple[str,
  float], ...], preset: str | None)`, frozen; `preset` is the pack preset a `#reference` file names, kept out of
  equality.
- `Unfollowed(ValueError)`.
- `loaded_pack(facts: ShaderFacts, preset: str, parameters: Mapping[str, float] = {}) -> Loaded`: the pack preset
  alone, with a name's numbers laid over. `UnusablePreset` and `KeyError` as `resolve_preset` raises them.
- `loaded_text(facts: ShaderFacts, text: str, at: str, root: str) -> Loaded`: the file with this text at the device
  path `at`, the pack being under `root` on the device. `Unfollowed` otherwise.
- `preset_text(facts: ShaderFacts, root: str, preset: str, parameters: Mapping[str, float]) -> str`.
- `differences(device: Loaded, wanted: Loaded) -> list[tuple[str, float, float]]`: each id whose value differs, with
  both values, sorted; raises nothing. Only for two with the same passes and textures.
- `number_text(value: float) -> str`: the shortest decimal, `1` for 1.0.
- `reap.settings.formats`: `"shader_preset"` in `FORMATS_HANDLED`; its Document gives `text` (the file decoded,
  with `surrogateescape`), `get` and `keys` over `parse_lines`' entries, `render` the bytes as read; `set` raises
  `FormatError`, `a preset is written whole`.

- [ ] **Tests first** (`tests/test_appdata_presets.py`), on made-up `ShaderFacts`: one preset of one pass with two
  parameters and a value of its own, one preset that references it and a values file, one with a texture:
  - `test_the_text_reap_writes_is_the_reference_and_the_numbers_that_differ`: `preset_text` is exactly the three
    lines for `{sat: 1.0, warpY: 0.0}`; a number equal to the pack's own value has no line; one equal to the shader's
    default but not to the preset's own value has one.
  - `test_what_reap_writes_loads_as_the_look`: `loaded_text(preset_text(…))` equals `loaded_pack(…, parameters)`.
  - `test_a_number_is_the_same_however_it_is_written`: `sat = "1.0"`, `sat = 1`, `sat = "1.000000"` load the same;
    a line for an id no pass declares changes nothing.
  - `test_a_relative_reference_is_followed_from_the_files_folder`: `../../../../../data/user/0/p/shaders/shaders_slang/a/b.slangp`
    at a config path loads as the absolute one does.
  - `test_a_full_preset_retroarch_saved_loads_as_the_reference_does`: the pass listed with a relative `shader0`,
    `wrap_mode0`, `mipmap_input0`, `alias0`, `scale_type_x0` and `_y0` for the pack's one `scale_type`, and only the
    parameters that differ from the shader's defaults, equals `loaded_pack` of the same look.
  - `test_a_pass_line_that_differs_is_a_difference`: `filter_linear0 = "true"` where the pack has none isn't equal.
  - `test_a_file_reap_cannot_follow_says_why`, one case each: two `#reference` lines; a reference under another
    folder; one starting `:` or `~`; a pack preset the facts hold as unusable; a pass file the pack doesn't hold;
    `shaders = "0"`; a file with neither a reference nor passes; text that isn't UTF-8, a byte order mark, CRLF
    endings (the last two load: RetroArch reads them) (Review Focus 1).
  - `test_differences_lists_each_number_that_differs`.
  - `test_number_text_is_the_shortest`: 1.0 → `1`, 0.95 → `0.95`, float32 of 1.1 → `1.1`.
  - `tests/test_settings_formats.py`: `parse("shader_preset", …)` reads entries and the text, renders the same
    bytes, and refuses `set`.
- [ ] Run them; they fail. Implement. A pass's normal form follows `video_shader_parse_pass` line by line: `true`
  and `1`, `false` and `0` for a bool, anything else unset; `scale_type` over `_x` and `_y`; an absolute scale read
  as a whole number, any other as a float, `scale` before `scale_x`.
- [ ] `tests/test_scan_shaderpack.py` still passes with `parse_lines` imported from `reap.appdata`.
- [ ] Both suites pass. Commit: `a shader preset by what RetroArch would load from it`.

### Task 5: A condition at the file's level, and the record

**Files:**
- Modify: `src/reap/settings/places.py`, `src/reap/settings/files.py` (`Reads.located`), `src/reap/state.py`
- Test: `tests/test_settings_places.py`, `tests/test_state.py`

**Interfaces, produced:**
- `Given = Mapping[tuple[str, tuple[str, ...]], str]`: a value for a key, by file and key, that stands in for what
  the file holds. `locate(ctx, name, _seen=…, scoped=None, given: Given = {})`, `switched_off(ctx, name, given:
  Given = {})`, and `conditions(ctx, name) -> tuple[Condition, ...]`, the first `when: key` alternative's.
- `Reads.located(name, scoped=None, given: Given = {})`, cached by all three.
- `DeviceState.presets_written(app: str, first_install_time: str | None) -> dict[str, str]`, path to text, empty
  where the records are another install's; `record_preset(app, path, text, first_install_time)`, which drops the
  app's other records first when the install differs; `"presets": {}` in `EMPTY`.

- [ ] **Tests first:**
  - `test_a_condition_is_judged_by_the_value_given_for_its_level`: RetroArch's shipped scan, `retroarch.cfg`
    holding the switch false and `video_driver` gl: `locate` of `content_folder_preset` is unknown and
    `switched_off` names `video_shader_enable`; with the three given, its path is
    `<config>/Snes9x/snes.slangp` and `switched_off` is None; with the switch alone given, `switched_off` names
    `video_driver` and `gl`.
  - `test_given_values_change_nothing_for_a_place_without_them`: the override places locate as before.
  - `test_a_preset_reap_wrote_is_on_record_until_the_app_is_reinstalled` (`tests/test_state.py`).
- [ ] Run them; they fail. Implement: `given` is read first in `places._value`, and threaded through `_holds`,
  `_holding`, `_candidates` and `_locate`.
- [ ] Both suites pass. Commit: `a place's condition judged at the file's level, and a record of presets written`.

### Task 6: The step

**Files:**
- Create: `src/reap/settings/shaders.py`
- Modify: `src/reap/settings/scoped.py`, `src/reap/settings/files.py`, `src/reap/settings/step.py`
- Test: `tests/test_settings_shaders.py` (new), with `tests/fakes.py` and the helpers of `tests/test_settings_step.py`

**Interfaces, consumed:** Tasks 2 to 5.

**Interfaces, produced:**
- `files.FileWork.whole: bytes | None = None` and `was: bytes | None = None` (the bytes the decision was made on;
  None for a file that wasn't there); `FileWork.created`, true for a scoped or a whole file that isn't there;
  `shown` gives a whole, unscoped file its name. `rewrite` writes `whole` as it is, after the `was` check.
- `files.AppWork.adopt: dict[str, str]`, a path to the text to record without writing; `AppWork.unpack: KeyRef |
  None`, set when a preset waits on the app's record; `AppWork.build: int | None`, the installed versionCode.
- `scoped._Level.look: InEffect | None`, and `quiet`, the keys of a built-in look's switch, which `differs` leaves
  out for the notes that name systems.
- `settings/shaders.py`:
  - `Looks`: one app's run: the mapping's block, the table, the facts (loaded on first need), the folder the pack is
    in, what reap wrote, and what it gathers: `files`, `adopt`, `notes`, `problems`.
  - `begin(apps, run, reads, work, info) -> Looks | None`, None for a mapping with no block.
  - `Looks.switch(look, wanted, held) -> KeyChange | None`: the level's switch, by "Whether a level's preset can
    load"; `wanted` is the level's changes, `held(file, key)` what the device holds below reap's own.
  - `Looks.preset(level_name, look, below, place, scoped, given) -> None`: the level's preset, by the table; it adds
    to `files`, `adopt` and `notes`.
  - `Looks.others(folder_paths, ours) -> None`; `Looks.close() -> list[FileWork | Note]`, the pack's notes included.
- `step.UNPACK_WAIT = 180`; `_wait_unpacked(dev, read, seconds)`.

- [ ] **Tests first** (`tests/test_settings_shaders.py`): a `FakeDevice` as an RP5 with RetroArch installed, a
  `dumpsys` that prints `dataDir`, `retroarch.cfg` with `video_driver = "vulkan"` and the record at the installed
  versionCode, the shipped scan, mapping and shader facts, and a config that enables two systems on two cores.
  Planning goes through `SettingsStep.plan`, writing through `apply`.
  - `test_a_look_for_a_system_writes_its_preset_and_its_switch`: the plan has the two `set` lines; after `apply`
    the device holds the three-line preset and the override's one key; the record holds the text; a second plan
    lists nothing.
  - `test_a_near_empty_config_touches_nothing` (no look anywhere): no line, no note, the facts never loaded.
  - `test_none_sets_the_switch_false_and_writes_no_preset`, with `retroarch.cfg` at `true`.
  - `test_the_same_look_as_the_core_needs_no_file_of_its_own`, and `…_rewrites_one_reap_left_there`.
  - `test_a_look_for_the_app_writes_global_slangp_and_the_switch_in_retroarch_cfg`.
  - `test_a_look_of_yours_for_a_core_beats_the_built_in_ones_for_its_systems`.
  - `test_under_gl_nothing_is_written_and_one_note_says_how`; `…_for_one_core_names_its_systems`;
    `test_auto_shaders_off_is_noted_for_your_looks_only`; `test_overrides_off_writes_no_switch_and_no_preset`, whose
    note names a system with a look of yours and not one with a built-in look.
  - `test_a_number_changed_in_the_config_rewrites_what_reap_wrote`: the line is `sat  '1' -> '0.95'`.
  - `test_a_preset_changed_on_the_device_is_left_and_the_note_says_what_differs`: nothing is written at `apply`;
    then the config takes the device's number, and the note goes and the file is recorded.
  - `test_a_preset_reap_never_wrote_is_left`; `test_a_preset_reap_cannot_follow_is_left_with_why`.
  - `test_a_full_preset_of_the_same_look_counts_as_the_configs`.
  - `test_a_name_redefined_to_another_preset_rewrites_reaps_file` (Review Focus 5).
  - `test_another_preset_in_the_cores_folder_is_noted`.
  - `test_a_preset_that_cannot_be_read_is_that_files_problem` (Review Focus 4).
  - `test_retroarch_installed_this_run_gets_the_one_later_run_note` (Review Focus 3).
  - `test_a_system_whose_folder_is_its_cores_name_has_one_preset`, on PokeMini.
  - `test_the_pack_note_is_only_on_a_plan_that_writes_a_preset`; `test_another_build_than_the_facts_is_written_anyway`.
  - `test_a_record_that_is_not_the_builds_opens_the_app_and_waits`: `apply` launches, the fake writes the record
    on the third read, the preset is written; `…_and_holds_the_presets_when_it_never_comes`: one pending outcome,
    no preset on the device, the override written.
  - `test_no_data_dir_is_the_apps_problem`; `test_a_bundle_path_that_is_not_the_data_dir_is_the_apps_problem`.
  - `test_a_preset_changed_between_the_read_and_the_write_fails_that_file`.
  - `test_a_preset_the_plan_did_not_list_is_not_written`.
- [ ] Run them; they fail.
- [ ] Implement. The hooks:
  - `step._work`: after `_system_files`, `looks = shaders.begin(…)`; the app's switch is appended to `wanted` before
    `_scoped`; `_scoped` takes `looks`; after `_files`, `work.files += looks.files`, and its notes, problems, adopt
    and unpack go into `work`.
  - `scoped._levels`: each level carries its `look`. `scoped._layered`: past the overrides-off `continue`, for the
    core's levels in order, `looks.switch` appended to the level's changes and put into the `below` of the levels
    above it, then `_core_files`, then `looks.preset` for each level and `looks.others` for the folder.
  - `scoped._scoped`: while the app's own files aren't there, a preset to write counts as a change for the one note.
  - `step._apply_app`: the wait, before `_write_files`; the presets held when the record doesn't come; the record
    after each write; `adopt` recorded. `_closes`, `_to_make` and `_write_files` go by `FileWork.created`.
- [ ] Both suites pass. Commit: `the settings step writes a system's shader preset and its switch`.

### Task 7: The three names, the Nova's numbers, and what a scan calls Broken

**Files:**
- Modify: `src/reap/data/defaults.yaml`, `src/reap/data/profiles.yaml`, `src/reap/scan/cli.py`
- Test: `tests/test_builtin_data.py`, `tests/test_scan_cli.py`

```yaml
# defaults.yaml
shaders:
  crt:      {presets: [crt/crt-gdv-mini-ultra-trinitron], parameters: {warpY: 0.0, sat: 1.0}}
  lcd-grid: {presets: [handheld/lcd-grid-v2]}
  game-boy: {presets: [handheld/simpletex_lcd]}
# profiles.yaml, rp-nova
    shaders:
      crt:      {parameters: {sat: 1.10}}
      game-boy: {parameters: {GRID_INTENSITY: 0.9, DARKEN_GRID: 0.15, BACKGROUND_INTENSITY: 0.8, DARKEN_COLOUR: 0.25}}
```

- [ ] **Tests first:**
  - `test_every_built_in_shader_name_is_right_for_the_stored_facts`: for the defaults alone and with each built-in
    profile laid over them, `shader_problems` of every name is empty.
  - `test_a_nova_gets_its_own_numbers`: `resolve` for a Nova's facts gives `crt` `sat` 1.1 from the model profile
    and `warpY` 0.0 from the defaults; an RP5 gives `sat` 1.0.
  - `test_the_shader_scan_calls_a_built_in_name_broken` (`tests/test_scan_cli.py`): a made-up APK whose pack lacks
    `sat` reports `Broken` with `shaders.crt`, and exits 1.
- [ ] Run them; they fail. Implement: `_uses(data_dir)` reads `defaults.yaml` and `profiles.yaml` and gives one
  `Use("shaders.<name>", preset, ids)` for each name, the ids those any tier sets.
- [ ] `uv run reap-scan shaders scan --apk <reap's cached APK>` reports nothing Broken against the stored facts.
- [ ] Both suites pass. Commit: `three built-in shader names, the Nova's numbers, and Broken for a name the pack no longer gives`.

### Task 8: The device checks, with the user

- [ ] Whatever of "Before Task 1" hasn't run, on the user's "ready".
- [ ] **S-f,** on the user's "ready": a config for the RP5 with `apps.retroarch.settings.display.backend: vulkan` and
  `display.shader` for one system of each look (`nintendo_snes: crt`, `sega_game_gear: lcd-grid`,
  `nintendo_game_boy: game-boy`). `reap plan`, read by both; `reap apply`; the user starts a game of each and says
  what they see; then `reap plan` again lists nothing. Then the other eight CRT systems and the Neo Geo Pocket Color,
  as many as the user wants to look at.
- [ ] Each result into `docs/topics/devices.md` (Results) and the task file. What S-d shows of the `#reference`
  line decides whether `loaded_text` follows one more form; that change has its test first.
- [ ] Commit: `shader checks on the RP5: what each showed`.

### Task 9: The thirteen defaults (after S-a, S-b, and S-f for the look)

**Files:** `src/reap/data/defaults.yaml`, `docs/topics/defaults.md`, `docs/topics/settings.md`,
`tests/test_builtin_data.py`

- [ ] `settings: {display: {shader: crt}}` on `nintendo_nes`, `nintendo_snes`, `sega_genesis`, `sega_cd`,
  `sega_32x`, `nec_turbografx_16`, `nec_turbografx_cd`, `snk_neo_geo_cd`, `arcade_finalburnneo`,
  `arcade_mame2003plus`; `lcd-grid` on `sega_game_gear` and `snk_neo_geo_pocket_color`; `game-boy` on
  `nintendo_game_boy`. Only the looks whose check passed.
- [ ] Test: `test_the_systems_with_a_built_in_look`, the thirteen by name and no other; and a plan on the fake RP5
  with an empty config and Vulkan lists thirteen presets and thirteen switches, on `gl` the one note.
- [ ] defaults.md's table of which system has which look. Both suites. Commit: `a built-in look for thirteen systems`.
- [ ] If a check hasn't passed when the rest is done: the task stays open, with a backlog line naming the check.

### Task 10: The review, and closing

- [ ] A fresh Opus subagent reads the branch against this plan and the design, with the diff and no conclusions of
  mine. Each finding is checked against the code before it is taken; fixes have their tests first.
- [ ] Read every changed file end to end; the task file gets the summary: naming, structure, leftovers, goal.
- [ ] `tasks/backlog.md`: the lines S3 closes go; one line for each thing left (a check that waits, the adopt
  follow-up's hook, S4's entry points).
- [ ] Both suites pass. Commit. Tell the orchestration session the branch and the commit, and stop.
