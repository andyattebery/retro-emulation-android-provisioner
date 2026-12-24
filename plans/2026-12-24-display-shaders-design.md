# Display, the shader piece: a design view

What this is: the design of reap's shader piece, for the user to approve. Written on 2026-12-24 from the research
(`tasks/2026-12-22-display-shaders-core-options-research.md`, "the research"), the first display design
(`plans/2026-12-22-display-first-pieces-design.md` at `762baee`, "the first design"), RetroArch's source at `v1.22.2`
and the shader pack inside the APK reap installs. **Not approved. Nothing is built.** No device was used.

What is settled and not reopened: the user's answers to the research (its section 7, answers 2, 3, 5, 6, 8 and 12, and
section 8's designs A, B, C and F), and the first design's rulings R5, R6, R11 and R12. What this view takes from plan
4, which isn't written yet: the `bool` and `number` types, a setting with no built-in default being unmanaged,
`display.backend`, the two chipset profiles, and yours-before-built-in (R5). Seven decisions are open, under "Decisions
for the user".

Four plans. "S" keeps them apart from the first design's plans 1 to 4.

| plan | what | touches the settings code | needs a device | can start |
|---|---|---|---|---|
| S1 | RetroArch's scanner: the preset places, the bundled shaders' place, defaults that sit under `#if` | no | no | once this is approved |
| S2 | the shader pack's facts, read from the APK by a new part of `reap-scan` | no | no | the same |
| S3 | `display.shader`, the table of names, the preset file for one pack preset, the switch | yes | the RP5, for five checks | after S1, S2 and plan 4 are in `main` |
| S4 | a name made of several presets, and the three Game Boy defaults | yes | the RP5, to look at each | after S3 |

Each ends in something usable: S3 alone puts the CRT look on ten systems and the grid on two.

## The case set

Measured for this view. Each row says where from.

| | |
|---|---|
| systems on RetroArch | 33 of reap's 49, on 24 cores (`src/reap/data/defaults.yaml`) |
| systems the decided defaults give a shader | 15: `nintendo_nes`, `nintendo_snes`, `sega_genesis`, `sega_cd`, `sega_32x`, `nec_turbografx_16`, `nec_turbografx_cd`, `snk_neo_geo_cd`, `arcade_finalburnneo`, `arcade_mame2003plus` (the CRT look); `nintendo_game_boy_advance`, `nintendo_game_boy_color`, `nintendo_game_boy` (a stack each); `sega_game_gear`, `snk_neo_geo_pocket_color` (the grid) |
| the other 18 | three are 3D (`nintendo_64`, `sega_saturn`, `atari_jaguar`). Fifteen are 2D and get none, among them the Famicom Disk System (the NES's core), the Neo Geo (the arcade core), the Master System and the SuperGrafx |
| the shader pack in the APK | `RetroArch_aarch64.apk`, 183,956,821 bytes, sha256 `7bd5d208…20ad213`, versionCode 1763607214, reap's own cached copy. Under `assets/shaders/shaders_slang/`: 3,939 files, 66 MB unpacked, 1,822 `.slangp` |
| what those presets are | 1,155 list their passes. 667 are a `#reference` to another, 296 of them with two or more `#reference` lines, in chains up to 7 deep. 15 hold a `$…$` wildcard. 8 name a pass file the pack doesn't hold. 133 set `feedback_pass` |
| shader files and parameters | 1,101 files are named by a pass; 3,578 distinct parameter ids |
| presets the defaults name | 7: `crt/crt-gdv-mini-ultra-trinitron`, `handheld/lcd-grid-v2`, `handheld/color-mod/gba-color`, `pixel-art-scaling/pixel_aa`, `handheld/lcd3x`, `pixel-art-scaling/sharp-shimmerless`, `handheld/simpletex_lcd`. All seven list their passes; none is a `#reference` |
| parameter ids the defaults set | 2 built in (`warpY`, `sat`); 8 more for the Nova (`mode`, `darken_screen`, `brighten_lcd`, and four of `simpletex_lcd`). Each is declared in the APK's pack |
| RetroArch's stored scan | 17 places: overrides, remaps and core options at three scopes each, and none for a preset. `video_shader_enable` is a `bool` with no default, `video_driver` a `string` with none, `auto_shaders_enable` defaults to `true`; `bundle_assets_dst_path` and `bundle_assets_extract_last_version` are there (`src/reap/data/apps/retroarch.scan.json`) |
| seen on a device | by reap, nothing about shaders. By the earlier project, on a Nova: presets load only with `video_shader_enable` true, and what RetroArch saves for an appended preset (`old: tests/fixtures/shaders/nova-snes-2026-09-20.slangp`). There the pack had been moved to shared storage, so nobody has seen a preset name the bundled copy |
| the device at hand | the RP5: Snapdragon 865, one 60 Hz mode. It gets Vulkan from plan 4's chipset profile once the first design's check A passes |

## Pieces

```
 RetroArch's source ── reap-scan apps ─────► data/apps/retroarch.scan.json   four preset places, where the bundled
                                                                             shaders are, video_shader_enable's default
 RetroArch's APK ───── reap-scan shaders ──► data/shaders/retroarch.json     every preset and every parameter, generated
 a maintainer ───────────────────────────► data/apps/retroarch.yaml        shader: the switch
                                                    │
 data/settings.json   display.shader: a name, or none ───┐
 data/defaults.yaml   shaders: the table of names;       ├─► waterfall ─► validate: every preset and parameter id
                      a name for each of 15 systems      │                against data/shaders/retroarch.json
 data/profiles.yaml   rp-nova: its parameter values      ┘                          │
                                                                                    ▼
                          reap.settings: for each enabled system on RetroArch, the look in effect;
                          which file carries it; the preset's text; the switch in that level's override
                                                                                    │
                                      <config>/<library_name>/<folder>.slangp and .cfg, by the file route
```

Nothing a person types states a fact about RetroArch or the pack: the places and defaults come from the app scanner,
the presets and parameters from the APK.

## 1. What RetroArch does with a preset

Read at `69a4f0ea1e8aaf442ae4858f2e7f2b31a1776576`. The research's line ranges were re-read; two were a few lines off
and point at the right code.

- **One file is loaded, the first found.** In each of three folders in turn (the config folder, the folder
  `retroarch.cfg` is in, `<video_shader_dir>/presets`) it tries the game's, the content folder's, the core's, then
  `global` (`gfx/video_shader_parse.c:2843-2927`). The folder loop is the outer one (`:2885-2924`), so any preset in
  the config folder beats any beside `retroarch.cfg`.
- **Only the running driver's kind is tried:** `.slangp` under Vulkan, `.glslp` under OpenGL ES (`:2782-2795`;
  `gfx/drivers_context/android_vk_ctx.c:240-248`, `android_ctx.c:264-272`). A `.slangp` on the `gl` driver is never
  opened.
- **Nothing loads while `video_shader_enable` is false,** which it is on Android (`:3089-3090`; `config.def.h:496-502`),
  nor while `auto_shaders_enable` is false (`:3119`).
- **A preset is either a list of passes or one `#reference` line** naming another preset, followed by parameter and
  texture lines that override it (`:2228-2352`). A path that isn't absolute is taken from the preset's own folder
  (`:109-119`).
- **A parameter line whose id no pass declares is never read:** RetroArch walks the shader's own parameters and looks
  each up in the file (`:1017-1036`, `:2022-2046`). A shader's parameters are its `#pragma parameter` lines and those
  of the files it includes (`:903-913`).
- **Appending one preset to another** concatenates the passes, keeps the first of two textures with one id, and lets
  the second preset's value win for a parameter both have (`:2093-2175`). Two shaders that declare one id with
  different text, default or range fail to load (`gfx/drivers_shader/slang_process.cpp:355-375`).
- **A full preset RetroArch saves** has each path relative to itself and only the parameters that differ from the
  shader's own (`:1161-1166`, `:1200-1204`).
- **Saving from the menu** tries the config folder, then the folder `retroarch.cfg` is in
  (`menu/menu_driver.c:3106-3108`, `:2973-2999`). Saved over a preset in the config folder that is a `#reference`, it
  keeps that reference and writes the changed parameters under it (`gfx/video_shader_parse.c:1563-1621`).
- **The bundled pack goes to the app's private data folder.** Android's launcher writes `bundle_assets_dst_path`, the
  package's `dataDir`, and `bundle_assets_extract_version_current`, the versionCode, into `retroarch.cfg`
  (`UserPreferences.java:119-151`). RetroArch unpacks `assets/` there with the prefix dropped
  (`tasks/task_decompress.c:37-54`), sets `bundle_assets_extract_last_version` to 1 as it starts and to the versionCode
  when it ends, with an error or without (`menu/menu_driver.c:3722-3749`, `:3799-3821`). A `video_shader_dir` you set
  doesn't move it (`frontend/drivers/platform_unix.c:1630-1637`).
- **Online Updater > Update Slang Shaders overwrites that copy in place** (the research, section 2). Nothing reap can
  read records that it ran.

## 2. RetroArch's scanner (plan S1)

Three additions to what `reap-scan apps` reads for RetroArch. The stored scan is accepted again; no `format` is bumped.

### The preset places

```json
"content_folder_preset": {"kind": "file", "format": "shader_preset", "keys_from": "shaders", "takes": "all", "scope": "content_folder", "layering": "first", "at": [{"base": "config", "path": "{library_name}/{content_folder}.slangp", "when": "key", "if": [{"file": "retroarch.cfg", "key": ["video_shader_enable"], "is": "true"}, {"file": "retroarch.cfg", "key": ["auto_shaders_enable"], "is": "true"}, {"file": "retroarch.cfg", "key": ["video_driver"], "is": "vulkan"}]}], "moved_by": []},
"core_preset":           {"…": "the same, with {library_name}/{library_name}.slangp and scope core"},
"game_preset":           {"…": "the same, with {library_name}/{game}.slangp and scope game"},
"global_preset":         {"…": "the same, with global.slangp and no scope"},
```

| what is new | holds | same point of view as |
|---|---|---|
| `format: shader_preset` | RetroArch's preset syntax: `#reference` lines, then `key = "value"` lines | the other formats: a file's syntax |
| `keys_from: shaders` | its keys are the parameters in the app's shader facts (section 3) | `cores`: keys listed in other stored facts |
| `layering: first` | as the remaps and core options: only the most specific file is read | already a word |

- **Read from `video_shader_load_auto_shader_preset`,** as the override places are read from `config_load_override`:
  the scanner finds the function, checks the tokens it relies on and fails when they have moved. The three conditions
  come from the two lines that return early and from the Vulkan context's flags.
- **The folder beside `retroarch.cfg` and `<video_shader_dir>/presets` aren't places.** reap writes into the config
  folder, which is searched first. The scanner's list of what it doesn't read says so, and that it records no `.glslp`.
- **A game's preset is recorded and never written,** as a game's override is.

### Where the bundled shaders are

```json
"bundled_shaders": {"kind": "folder", "at": [{"base": "private", "path": "shaders/shaders_slang", "when": "always"}], "moved_by": []},
```

Read from the line that joins the app's folder and `shaders` (`platform_unix.c:1636-1637`), which the scanner already
reads its neighbours of. `moved_by` is empty: the extraction ignores the folders you set.

reap has never needed the path of a `private` base, since it reads nothing there. Here it needs the text of one, to
write into a file. It is the package's `dataDir`, which `dumpsys package` prints and `reap.device` would read beside
the uid. On the RP5 that should be `/data/user/0/com.retroarch.aarch64`; the earlier project's Nova had that value in
`bundle_assets_dst_path`. Where `retroarch.cfg` holds `bundle_assets_dst_path` and it differs from `dataDir`, that is a
problem line for RetroArch and no preset is written.

### Defaults that sit under `#if`

The scanner keeps a `DEFAULT_*` macro only where it is defined once (`scan/apps/retroarch.py:153-163`), so
`video_shader_enable` and `video_smooth` have no stored default. That matters twice here:

- the first design spells true and false from a key's stored default and refuses to route a `bool` key without one
  (R4), so `video_shader_enable` couldn't be written;
- reap can't tell whether a place is switched off by a key the file doesn't hold when the key has no default
  (`settings/places.py:320-335`).

So the scanner follows `#if` with the Android build's own defines, read from `pkg/android/phoenix-common/jni/Android.mk`
(`RARCH_MOBILE` and no `RARCH_CONSOLE`). reap has a reader for that already, `compiled_lines`, which four scanners use.
It gives `video_shader_enable` `false` and `video_smooth` `false`. `video_driver`'s default is a C enum turned into a
name by a function (`configuration.c:436-440`), not a macro's value; S1 reads it if that can be done by the same pinned
tokens, and otherwise it stays without one. Every key whose default changes shows in the scan's report.

This is general, not the shader's: plan 4's `display.filter` line gains a default the same way.

## 3. The shader pack's facts (plan S2)

**Decision 1.** The cached APK holds every preset and every shader's parameters. Either `reap-scan` stores them, or
reap reads the APK at each run.

| | stored by `reap-scan shaders` | read from the APK at each run |
|---|---|---|
| a misspelt preset or parameter in a config | refused when the config loads, with no network and no cache, as a raw key is | refused at `plan`, once the APK is downloaded |
| a RetroArch release that renames an id a built-in name uses | a maintainer's report says Broken before a user meets it | each user's `plan` fails on it first |
| a test that the built-in table is right | yes: the facts are in the repository | no: the APK is 184 MB and isn't |
| checked against | the build the facts describe; the installed build's versionCode says whether that is the one on the device | the build reap is installing |
| cost | about 5 MB of generated JSON in the package, ten times the largest stored scan; a new part of `reap-scan` that reads an APK; an `accept` at each RetroArch release | reap itself reads an app's insides at run time, which it does nowhere else; no report of what a release changed |

**Recommended: stored.** It is how reap knows every other fact about an app, and the renamed id is not hypothetical:
the pack in the APK calls the GBA shader's colour profile `mode`, and the pack the earlier project read ten months
later calls it `profile`.

### `reap-scan shaders`

```
reap-scan shaders scan [--apk <file>]
  1 the APK      the one reap would install: resolved and downloaded as the apps step does, into var/cache/apks/;
                 or the file given
  2 identity     package, versionCode, versionName and sha256, from the APK
  3 presets      every assets/shaders/shaders_slang/**/*.slangp: its #reference lines, or its passes with each
                 pass's lines, its textures, and the values it sets
  4 shaders      every file a pass names: each #pragma parameter in it and in the files it includes,
                 with its default, lowest and highest value
  5 compare      against data/shaders/retroarch.json: New, Gone, Changed; Broken where a name in the
                 built-in table uses what is gone
reap-scan shaders accept
```

The pack isn't in RetroArch's git tree: the buildbot bundles `libretro/slang-shaders` as it stood on the build's day,
and nothing in the tree says at which commit. The APK is the only exact source, so this part of `reap-scan` reads an
APK where the others read git.

### The file (`src/reap/data/shaders/retroarch.json`, generated)

Abridged; one preset and one shader file to a line, sorted.

```json
{
  "format": 1,
  "app": "retroarch",
  "build": {"package": "com.retroarch.aarch64", "version_code": 1763607214, "version_name": "1.22.2_GIT", "sha256": "7bd5d208…20ad213"},
  "root": "assets/shaders/shaders_slang",
  "presets": {
    "crt/crt-gdv-mini-ultra-trinitron": {"passes": [{"shader": "crt/shaders/crt-gdv-mini-ultra.slang", "wrap_mode": "clamp_to_border", "mipmap_input": "false", "float_framebuffer": "false", "srgb_framebuffer": "false", "scale_type_x": "viewport", "scale_x": "1.000000", "scale_type_y": "viewport", "scale_y": "1.000000"}]},
    "handheld/simpletex_lcd": {"passes": [{"shader": "handheld/shaders/simpletex_lcd/simpletex_lcd.slang", "filter_linear": "true", "wrap_mode": "clamp_to_border", "mipmap_input": "false", "float_framebuffer": "false", "srgb_framebuffer": "false", "scale_type": "viewport"}], "textures": {"BACKGROUND": {"path": "handheld/shaders/simpletex_lcd/png/2k/textured_paper.png", "linear": "false"}}, "values": {"BACKGROUND_INTENSITY": "1.0", "DARKEN_COLOUR": "0.05", "DARKEN_GRID": "0.0", "GRID_BIAS": "0.6", "GRID_INTENSITY": "0.65", "GRID_WIDTH": "0.65"}},
    "hdr/crt-sony-megatron-sony-pvm-2730-sdr": {"reference": ["hdr/crt-sony-megatron.slangp"], "values": {"…": "…"}},
    "crt/crt-effects/glow_trails": {"unusable": "names a file the pack doesn't hold: stock.slang"}
  },
  "shaders": {
    "crt/shaders/crt-gdv-mini-ultra.slang": {"parameters": {"sat": {"default": 1.2, "min": 0.0, "max": 2.0}, "warpY": {"default": 0.05, "min": 0.0, "max": 0.25}, "…": {}}}
  }
}
```

| field | holds |
|---|---|
| `build` | the APK the facts were read from. `version_code` is what a device's `dumpsys package` and RetroArch's own record are compared with |
| `presets.<path>` | a preset by its path under `root`, without `.slangp` |
| `passes` | for a preset that lists them: each pass's shader file, a path under `root`, and its other lines as written |
| `textures`, `values` | the textures it names, each with its file, and the parameter values the preset itself sets |
| `reference` | for a preset that is a `#reference`: the presets it names, the first being its chain |
| `unusable` | why reap can't use it as written: a pass file the pack doesn't hold (8 presets), or a `$…$` wildcard, which RetroArch fills in as it runs (15) |
| `shaders.<file>.parameters` | each id the file and its includes declare, with its default and range |

- **A preset's own values count.** `handheld/simpletex_lcd.slangp` sets six parameters and `handheld/lcd-grid-v2.slangp`
  fourteen, over what the shader declares. "The pack's own value" below means the preset's, then the shader's.
- **One function resolves a preset** to its passes, textures and values, following `#reference` as RetroArch does
  (section 1), for validation and for writing. It lives in `reap.appdata`, beside the loader.
- **Generated only,** as a stored scan is: a file not in the form `accept` writes is refused.

## 4. The setting and the table (plan S3)

### `settings.json`, one line

```json
  "display.shader": {"type": "shader"}
```

`shader` (new type): a name in the device's table of shader names, or `none`. `none` turns the shader off at that
level, as the user decided; it is a value, as a button's `none` is.

### The table of names

**Decision 2.** Where the table lives, and how a tier changes one number.

Recommended: a top-level key of the config, `shaders:`, built in through `defaults.yaml` and merged through the
waterfall like every other map. Then a tier overrides one parameter by naming it, `reap config show` says which tier
each number came from, and a name of your own is an entry in your config. None of that needs code beyond validation.

```yaml
# defaults.yaml (built-in defaults)
shaders:
  crt:              {presets: [crt/crt-gdv-mini-ultra-trinitron], parameters: {warpY: 0.0, sat: 1.0}}
  lcd-grid:         {presets: [handheld/lcd-grid-v2]}
  game-boy-advance: {presets: [handheld/color-mod/gba-color, pixel-art-scaling/pixel_aa, handheld/lcd3x]}
  game-boy-color:   {presets: [pixel-art-scaling/pixel_aa, handheld/lcd3x]}
  game-boy:         {presets: [pixel-art-scaling/sharp-shimmerless, handheld/simpletex_lcd]}

# profiles.yaml, the Nova's profile
  - name: rp-nova
    shaders:
      crt:              {parameters: {sat: 1.10}}
      game-boy-advance: {parameters: {mode: 2.0, darken_screen: 0.4, brighten_lcd: 6.0}}
      game-boy-color:   {parameters: {brighten_lcd: 5.0}}
      game-boy:         {parameters: {GRID_INTENSITY: 0.9, DARKEN_GRID: 0.15, BACKGROUND_INTENSITY: 0.8, DARKEN_COLOUR: 0.25}}

# your config.yaml
shaders:
  crt:    {parameters: {sat: 0.95}}                    # one number of a built-in name, on every device
  royale: {presets: [crt/crt-royale]}                  # a name of your own
systems:
  sega_master_system: {settings: {display: {shader: crt}}}
  nintendo_snes:      {settings: {display: {shader: none}}}
```

| field | holds | checked |
|---|---|---|
| `shaders.<name>` | a look. The name is reap's or yours: lower-case words joined by `-`, never `none` | text |
| `presets` | one or more pack presets, in the order their passes run: the first is nearest the game | each is in the shader facts and usable; a list replaces a lower tier's whole, as every list does |
| `parameters` | a value for a parameter, by its id. One map for the name, since RetroArch has one set of ids for all the passes it loads | each id is declared by a pass of the name's presets; each value is inside the id's range; the map merges id by id |

- **One parameter without restating the name** is the map merge: the Nova's profile above holds numbers only.
- **A value goes back to the pack's own** by writing that number. The waterfall has no unset.
- **`display.shader` takes names only.** A pack preset is used by giving it a name, which is one line. The
  alternative, taking a pack path as a value too, saves that line and makes two kinds of value in one field.
- **A name every system shares with other numbers on one system** is a second name. Nothing here lets one name
  extend another.
- **Named looks (design F)** aren't in this piece. A look would be a set of `display.shader` values chosen as a whole;
  the table above is what it would choose from.

The other shape, for comparison: the table as a built-in data file of its own, with parameters overridden by a
setting. It needs a new kind of setting whose value is a map keyed by name and id, and a second place to look for why
a number is what it is.

### Validation (design C)

On each device's merged table, when the config loads and before anything reaches a device. Each is an error naming the
name, with the closest known spelling:

- a preset the shader facts don't hold, or hold as `unusable`;
- a parameter id none of the name's passes declares. This is the error the id `profile` would get;
- a value outside the id's range;
- a `display.shader` that is neither `none` nor a name in the table;
- for a name of several presets (S4): two passes that declare one id differently, which RetroArch refuses; two
  textures with one id and different files, of which RetroArch would silently keep the first; two passes with one
  alias (reap's caution: what RetroArch does there wasn't read); more than 64 passes or 64 textures
  (`gfx/video_shader_parse.h:29-35`).

A name nothing uses is checked too.

### The defaults, by tier

| | value | tier |
|---|---|---|
| `shaders.crt` | `crt/crt-gdv-mini-ultra-trinitron`, `warpY` 0, `sat` 1.0 | built-in defaults (research 3) |
| `shaders.crt.parameters.sat` | 1.10 | the Nova's profile (research 3) |
| `shaders.lcd-grid` | `handheld/lcd-grid-v2`, the pack's own values | built-in defaults |
| the three Game Boy names | the video's presets in its order, the pack's own values | built-in defaults; decision 6 |
| their eight values from the video | as in the Nova's profile above | the Nova's profile; decision 6 |
| `display.shader` for the ten | `crt` | built-in defaults, each under `systems.<system>.settings` |
| for the three Game Boys | `game-boy-advance`, `game-boy-color`, `game-boy` | the same |
| for `sega_game_gear`, `snk_neo_geo_pocket_color` | `lcd-grid` | the same |
| `display.shader` under `settings:`, an app or a core | none set, so not managed (the first design, D6) | |
| RetroArch's driver | `vulkan` | plan 4's chipset profiles |

- **No tier sets `display.shader` for all systems.** reap then leaves RetroArch's own switch and its `global` preset
  alone, and a shader you loaded in RetroArch for a system reap gives none keeps working. A `none` you write under
  `settings:` beats the fifteen built-in names (R5) and turns every one off.
- **The shader's own saturation is 1.2 and its curvature 0.05.** The user chose 1.0 and 0; both are written.

**Decision 6, to confirm.** By the saturation answer, a number set on a Nova belongs to the Nova:

- **The built-in stacks carry the pack's own values,** and the video's eight sit in the Nova's profile. One of them is
  about the panel outright: the colour profile, DCI, chosen for the Nova's screen.
- **That value is `mode: 2.0`, not `profile`.** `gba-color.slang` in the APK's pack declares `mode` (line 25).
- **The Game Boy's stack is `sharp-shimmerless` then `simpletex_lcd`,** as the video made it by the earlier project's
  record (`old: config/looks.yaml:85-91`; not checked against the video here). That project put `pixel_aa` in its
  place on the strength of a pack fix merged on 2026-09-14. The APK's pack is the one from 2025-11-20 and doesn't have
  it.
- **Not from the video and unchanged:** the beam simulator's two values are the Nova's too, and go with the 120 Hz
  recipe (section 7).

## 5. The files reap writes (plans S3 and S4)

### The mapping, one block (`retroarch.yaml`)

```yaml
shader:
  setting: display.shader
  switch: {file: retroarch.cfg, key: [video_shader_enable]}
  shaders: bundled_shaders
```

`check_mapping` holds it to the stored scan: the setting is of type `shader`; the switch is a `bool` key with a stored
default; `shaders` is a folder place; and the scan has `shader_preset` places, which the step takes by their scope. An
app with no `shader` block can't take the setting, and R11 decides whether `plan` says so.

### Which file, and the switch

For each enabled system on RetroArch, the look in effect is one name, `none`, or nothing, by the order plan 4 builds:
yours before a built-in one, then system, core, app, `settings:` (R5). The same gives a look for its core, and for the
app. RetroArch loads one file and nothing stacks, so a level's file carries the whole look and hides the one below.
R6 applies to the look as it applies to a key:

| the level's look | a preset of its own there | reap writes |
|---|---|---|
| a name, and not the look of the level below | either | the preset, whole; `video_shader_enable = "true"` in that level's override |
| a name, the same as below | no | nothing: the file below serves |
| a name, the same as below | yes | the preset, rewritten to it, since it hides the one below |
| `none`, with a look below or a preset of its own there | either | `video_shader_enable = "false"` in that level's override. The preset stays and never loads |
| `none`, with nothing below and no preset there | | nothing |
| nothing set at any level | either | nothing. Not managed: reap leaves the files and the switch as they are |

- **The levels are RetroArch's three:** a system's is its content folder's (`Snes9x/snes.slangp`), a core's is
  `<library_name>/<library_name>.slangp`, the app's is `global.slangp`. The built-in defaults are all at the system's
  level, so a near-empty config writes only systems' files.
- **The switch is a key, so it goes where every key of a level goes,** into that level's override, added only where
  it differs from what applies without it (writing.md, the file route, step 4). Where the level below isn't managed,
  that is what the device holds. `retroarch.cfg` isn't touched while the app's own look isn't set.
- **`none` writes no preset,** because no preset means "no shader": a file with no passes fails to load
  (`gfx/video_shader_parse.c:1907-1910`). The switch does it, and reap never deletes the file.
- **R12:** a system whose folder is its core's name but for case (Pokémon Mini) has one preset and one override, the
  core's.
- **Two systems on one core** get a file each. The Game Gear's grid, the Genesis's CRT and the Master System's
  nothing all sit in `Genesis Plus GX/`.
- **A game in a subfolder of the system's folder** takes neither the system's override nor its preset: RetroArch goes
  by the folder the game is in, as for an override today.
- **A game's preset in the core's folder** beats reap's for that game. reap reads the folder as it does for overrides
  and notes it: `retroarch: <path> is the shader for the game it covers; reap leaves it`.

### The preset for one pack preset (S3)

```
#reference "/data/user/0/com.retroarch.aarch64/shaders/shaders_slang/crt/crt-gdv-mini-ultra-trinitron.slangp"
sat = "1.000000"
warpY = "0.000000"
```

The form RetroArch saves. The path is absolute: the pack is in private storage and the config folder in shared
storage, so no relative path is short or stable. A parameter line is written only where the value differs from the
pack's own.

### The preset for several (S4, design B)

`game-boy-color` on a Nova:

```
shaders = "3"
shader0 = "/data/user/0/com.retroarch.aarch64/shaders/shaders_slang/pixel-art-scaling/shaders/pixel_aa/to_lin.slang"
filter_linear0 = "false"
scale_type0 = "source"
float_framebuffer0 = "true"
shader1 = "/data/user/0/com.retroarch.aarch64/shaders/shaders_slang/pixel-art-scaling/shaders/pixel_aa/pixel_aa.slang"
filter_linear1 = "true"
scale_type1 = "viewport"
shader2 = "/data/user/0/com.retroarch.aarch64/shaders/shaders_slang/handheld/shaders/lcd3x.slang"
filter_linear2 = "false"
scale_type2 = "viewport"
brighten_lcd = "5.000000"
```

- **Each preset is resolved to its passes, and the passes are numbered through,** each keeping the lines its preset
  gave it. That is what RetroArch's Append does.
- **Every path is made absolute** from where the pack is: shader files and textures.
- **Textures are listed once,** each with its lines.
- **Parameters:** the values the presets themselves set, the later preset's winning as in RetroArch, then the name's
  own from the table.
- **`feedback_pass` is left out.** RetroArch's own Append writes it; only the OpenGL drivers read it (`gl2.c`, `gl3.c`
  and the Cg and GLSL backends are the files under `gfx/` that do).
- **A name of one preset that is itself a `#reference` chain** is written in the one-line form: RetroArch follows the
  chain.

### Written whole, and compared by what would load

A preset isn't a file of independent keys: a parameter line left over from another look changes this one. So reap
writes the whole file, where for every other file it changes only its own keys. That is **decision 4**:

| | reap writes the file to what the config says | reap leaves a preset it didn't make |
|---|---|---|
| a preset you saved from RetroArch's menu at a system's or a core's level | `plan` lists what it would change, each number old → new, and `apply` puts it back. The first copy reap replaces is kept under `var/devices/<serial>/originals/` | kept, with a note. reap must record every preset it made, and one it made and you then changed in the menu is its own again only by that record |
| how you keep a look you tuned in the menu | copy the numbers `plan` lists into `shaders:` | nothing to do |
| a second `plan` | lists nothing | lists nothing |

**Recommended: the first,** which is what reap does with a key you change in an app. Its cost: a look tuned in the
menu and saved where reap writes is undone by the next `apply` unless its numbers go into the config. A preset saved
for one game is never touched.

`plan` compares the file with the wanted one by what RetroArch would load: the reference or the passes with their
paths resolved, and each value as a number. So `sat = "1.0"` and `sat = "1.000000"` are the same, and so is a full
preset RetroArch saved with relative paths.

### The driver

**Decision 5.** The built-in names are Slang presets and load only under Vulkan. A device with no known chipset keeps
RetroArch's driver, `gl`, and so does one whose owner set `display.backend: opengl`.

The preset places carry the condition (`video_driver` is `vulkan`), so the step's own rule for a switched-off place
applies: reap writes none of those files. What `plan` says is the choice:

| | on such a device |
|---|---|
| one note for the device (recommended) | `note  retroarch: a shader needs its Vulkan driver and video_driver is gl here, so none is written; apps.retroarch.settings.display.backend: vulkan turns them on`. Once, however many systems. Cost: it prints on every `plan` for a device with no known chipset until its owner sets the driver or `display.shader: none` |
| the shader defaults move into the two chipset profiles | nothing is wanted on an unknown chipset, so nothing is said. Cost: the fifteen lines live in two profiles and a third chipset repeats them; the look is tied to the chip when only its driver is |
| silent | by R11 a built-in value an app can't take isn't noted. Cost: a device that gets no shaders and no word why |

- **A condition is judged by the value reap is about to write** where it writes that key (the switch, and
  `video_driver` where `display.backend` is managed), and by the file otherwise. Today's rule reads the file only.
- **Where `retroarch.cfg` holds no `video_driver` and the scan has no default for it,** reap can't tell, treats it as
  not Vulkan, and the note says `video_driver isn't set`.
- **The N64 and Saturn cores need OpenGL ES,** and RetroArch switches driver for them. They have no default shader. A
  shader you set for one would be written and never load; reap can't see the switch.

### The pack on the device

The user decided: the bundled copy, named in place, with `plan` saying its presence is unverified. reap can say a
little more than that, from the file it already reads:

| `bundle_assets_extract_last_version` in `retroarch.cfg` | `plan` |
|---|---|
| the installed versionCode, which is the shader facts' | on a `plan` that creates or changes a preset: `note  retroarch: its shaders are in its own storage, where reap can't look; its record says it unpacked build 1763607214's` |
| anything else (0, 1, an older build's) | every run until it changes: `warning  retroarch: it hasn't finished unpacking build 1763607214's shaders (its record says 1); open RetroArch and leave it until "Extracting" is gone`. The presets are written all the same: nothing loads one until RetroArch next starts, and it unpacks then |
| the installed versionCode, which isn't the shader facts' | `note  retroarch: build <n> is installed and reap's shader facts describe 1763607214; written anyway`, as for a newer app than its mapping |

- **The record means the unpacking ran to its end,** not that every file landed: RetroArch sets it after an error too.
- **reap's own first-run launch may cut the unpacking short:** it waits up to 30 seconds and force-stops. RetroArch
  starts it again at its next start. Where the step launched RetroArch for its first run, it waits for the record as
  it waits for a file.
- **If you run RetroArch's shader updater, the pack is no longer the build's,** and nothing tells reap.

### If device check 1 fails

Check S-a below is the research's check 1: a preset in the config folder that names the bundled copy loads. If it
doesn't, the user's fallback applies: the pack unpacked from the cached APK and pushed. Designed here, built only then:

- **Where:** `shaders/shaders_slang` under RetroArch's data folder, in shared storage, 3,939 files and 66 MB, pushed
  once and again when the shader facts' build changes. reap can list it there, so its presence is verified.
- **`bundled_shaders` gains a second place to be,** and the step uses the one a device check says works; the presets'
  paths start there instead. Nothing else in sections 4 and 5 changes.
- **`video_shader_dir` is set to that `shaders` folder,** so RetroArch's menu browses the copy reap's presets name and
  its updater updates that one.
- **It needs the APK at `apply`.** reap has it: the apps step downloads it to compare versions.

## 6. One `plan`, start to finish

An RP5 with every system enabled, a near-empty config, RetroArch started once, plans 1 to 4 and S1 to S4 built, the
first design's check A passed. Worked through by hand, not output. Plan 4's own lines (the driver, whole-number
scaling) are left out, but for the two files it already creates.

```
retroarch
  Mesen/nes.cfg                   (new)  video_shader_enable   false -> true
  Mesen/nes.slangp                (new)  shader                (absent) -> crt   (warpY 0, sat 1)
  Snes9x/snes.cfg                 (new)  video_shader_enable   false -> true
  Snes9x/snes.slangp              (new)  shader                (absent) -> crt   (warpY 0, sat 1)
  …                                      the same pair for genesis, segacd, sega32x, tg16, tg-cd, neogeocd, fbneo, arcade
  Gambatte/gb.cfg                 (new)  video_shader_enable   false -> true     (beside plan 4's video_scale_integer)
  Gambatte/gb.slangp              (new)  shader                (absent) -> game-boy
  Gambatte/gbc.cfg                (new)  video_shader_enable   false -> true
  Gambatte/gbc.slangp             (new)  shader                (absent) -> game-boy-color
  mGBA/gba.cfg                    (new)  video_shader_enable   false -> true
  mGBA/gba.slangp                 (new)  shader                (absent) -> game-boy-advance
  Genesis Plus GX/gamegear.cfg    (new)  video_shader_enable   false -> true
  Genesis Plus GX/gamegear.slangp (new)  shader                (absent) -> lcd-grid
  Beetle NeoPop/ngpc.cfg          (new)  video_shader_enable   false -> true
  Beetle NeoPop/ngpc.slangp       (new)  shader                (absent) -> lcd-grid
note  retroarch: its shaders are in its own storage, where reap can't look; its record says it unpacked build 1763607214's
```

- **Thirty lines for fifteen systems,** in fifteen new presets and fifteen overrides, four of which plan 4 creates
  anyway on this screen.
- **Nothing in `retroarch.cfg`:** the app's look isn't set.
- **Nothing for the other eighteen systems.**
- **A second `plan` lists nothing,** if checks S-b and S-e hold.
- **After you change `sat` in RetroArch's menu and save the content folder's preset:**
  `Snes9x/snes.slangp   sat   0.95 -> 1`.
- **On a Nova,** each `crt` line reads `(warpY 0, sat 1.1)` and the Game Boys' carry their numbers.
- **`reap config show`** has `shaders.crt.parameters.sat  1.1  built-in model profile rp-nova`, and
  `systems.nintendo_snes.settings.display.shader  crt  built-in defaults`.

## 7. 120 Hz

**Decision 7.** The user's answer: the beam-simulator recipe offered and off; 120 Hz as a default is a follow-up, in
which the handheld systems get RetroArch's own `video_black_frame_insertion` and no shader.

What "offered" needs beyond a shader:

- **a name of two presets,** `subframe-bfi/crt-beam-simulator` then the CRT preset, which S4 makes sayable;
- **the panel held at 120:** Android's `peak_refresh_rate` and `min_refresh_rate`, a system setting reap would write
  and read back, and at each run a read of whether it holds (the first design left that read to this recipe);
- **`video_refresh_rate` at 120 in `retroarch.cfg`:** Android's contexts can't report the rate, and RetroArch divides
  the rate by the sub-frames as it does by inserted frames (`retroarch.c:1329`);
- **`video_shader_subframes` at 2** for the systems on that name.

None of it can be seen on the RP5, which has one mode. The research's check 4, what RetroArch does on a 120 Hz panel
at its defaults, is still open and shapes the middle two.

| | |
|---|---|
| a piece of its own, after S4 and before the follow-up (recommended) | its design is written once a Nova can show check 4. This piece ships no 120 Hz name: selected on a 60 Hz panel it would only dim and flicker. Cost: 120 Hz on the Nova waits for one more design |
| the last plan of this piece | the same work under this approval, designed before check 4 is seen |
| folded into the follow-up | "offered" and "on by default" arrive together |

What this piece leaves open for both: the panel's rate as something a model's profile or yours sets for the whole
handheld; what a system does with the extra frames (nothing, RetroArch's black frames, a sub-frame shader) as its own
setting beside `display.shader`; and the beam simulator's two values, anti-retention and scan direction, in the
profiles of the models whose panel they suit.

## Device checks before a default ships

None is run. Each needs RetroArch installed, started once and on Vulkan; the RP5 is the device at hand. They join the
first design's A to E.

| | check | what waits on it | if it fails |
|---|---|---|---|
| S-a | a three-line preset in the config folder, `#reference "<dataDir>/shaders/shaders_slang/crt/crt-gdv-mini-ultra-trinitron.slangp"` with `sat` and `warpY`, loads with the switch on; `dumpsys package` prints `dataDir`, and `retroarch.cfg`'s `bundle_assets_dst_path` is the same (the research's checks 1 and 2) | every default | the pack is pushed ("If device check 1 fails") |
| S-b | the switch works by level: `video_shader_enable = "true"` in a content folder's override, with `retroarch.cfg` at false, shows the shader for that folder's games and no others; `"false"` in one stops a core's preset | the switch per level | the switch goes on for the whole app in `retroarch.cfg`, and `none` over a look below can't be honoured: put to the user |
| S-c | `bundle_assets_extract_last_version` is the versionCode once RetroArch has shown its menu, and 0 or 1 before | the note and the warning about the pack | `plan` says only that reap can't look |
| S-d | RetroArch saves over a preset reap created (the research's check 3): Save > Content Directory Preset changes reap's file, as a `#reference` with the changed numbers; over a composed one, as a full preset with relative paths | what `plan` shows after a save, and the compare | where it can't write, RetroArch saves beside `retroarch.cfg`, where reap's file still wins: `plan` says a preset reap made can't be changed from the menu |
| S-e | a game started and left with a preset loaded leaves the preset and the override as reap wrote them | "a second `plan` lists nothing" | the compare learns what RetroArch rewrote |
| S-f | each built-in look, on a game of each of its systems: it loads and looks right. For the three stacks, that the composed file gives what RetroArch's own Append gives | that look's default | the name is corrected, or that system's default waits |
| S-g | with `video_driver = "gl"`, a `.slangp` in place does nothing and shows no error | the driver note's wording | the note says what it does |

S-a to S-e gate S3's defaults; S-f gates each look, the stacks in S4.

## Decisions for the user

Each is put on a card, one at a time, with these previews.

| | decision | recommended | its cost |
|---|---|---|---|
| 1 | the pack's presets and parameters: stored by `reap-scan`, or read from the APK at each run | stored | 5 MB of generated data, a new part of `reap-scan`, an `accept` each RetroArch release |
| 2 | the table of names: a `shaders:` key in the waterfall with names only; the same and a pack path as a value too; or a built-in file with parameters set by a setting | in the waterfall, names only | a pack preset needs a one-line name before a system can use it |
| 3 | the switch: `video_shader_enable` at each level's own override, `retroarch.cfg` left alone; or on for the whole app whenever a system has a look | per level | a line in fifteen override files; it rests on check S-b |
| 4 | a preset at a path reap writes: written to the config's, or left when reap didn't make it | written | a look tuned in RetroArch's menu is undone by the next `apply` unless its numbers go into the config |
| 5 | a Slang look on a device still on OpenGL: one note; the defaults in the chipset profiles; or silent | one note | it prints on every `plan` for a device with no known chipset |
| 6 | the video's stack values: the Nova's, with the pack's own built in; the Game Boy's stack as the video made it | yes to both | the other three models show the stacks at the pack's values until someone looks |
| 7 | the 120 Hz recipe, offered: its own piece after this one; this piece's last plan; or with the follow-up | its own piece | the Nova waits one more design |

Decision 3's other side, for the card: with the switch on for the whole app, RetroArch also loads any preset already
on the device for a core reap gives no look, and a `none` you write has to switch off per system anyway.

## Enforced by code, or convention

| | |
|---|---|
| the preset places, and where the bundled shaders are | code: the scanner reads them and fails when its tokens move |
| every preset a name uses is in the pack, and every parameter id is declared | code: validation against the shader facts, when the config loads |
| the built-in table is right for the stored facts | code: a test over `defaults.yaml`, `profiles.yaml` and `data/shaders/retroarch.json` |
| the shader facts are what the APK holds | code: generated only, and compared at every `reap-scan shaders scan` |
| the pack on the device is the one the facts describe | partly: the installed versionCode and RetroArch's own record. Nothing after the updater has run, and reap never lists the folder |
| a composed file is what RetroArch's Append would write | a test on what RetroArch saved on a Nova (the earlier project's file), and check S-f |
| a preset is rewritten only when what would load differs | code: the compare, with tests on both forms |
| a look is right for a screen | nothing: taste. A value tuned on one model sits in that model's profile |
| the Nova's numbers are what the video set | a person's reading of the earlier project's record of the video |
| the switch reaches a system through its override | check S-b, once |

## Not in this piece

- GLSL presets, and any shader on the `gl` driver.
- Named looks (design F), and one name extending another.
- A shader for a standalone app. WatermelonDS can load a Slang preset, by hand.
- 120 Hz in any form (section 7).
- The fifteen 2D systems outside the decided fifteen. They get no look; `systems.<system>.settings.display.shader`
  gives one.
- A way to hand a system's shader back to RetroArch's menu: `none` switches it off, and no value means "leave it".
  That is the first design's D6, more visible here because shaders are on by default.
- A game's own preset, and the two folders RetroArch searches after the config folder.

## Cost

- **S1:** the scanner's `#if` reading with the Android defines; four places and `bundled_shaders`; `shader_preset` and
  `keys_from: shaders` in `reap.appdata`; the stored scan accepted again, every changed default reviewed.
- **S2:** `reap-scan shaders`: the APK read, the preset reader, the parameter reader with includes, compare and
  accept; `data/shaders/retroarch.json`, about 5 MB; its loader and the function that resolves a preset; the test seam
  (a small made-up APK from `tests/apkbuild.py`).
- **S3:** the `shader` type; `shaders:` through `config/validate.py`, `merge.py` and `show.py`; validation against the
  facts; the mapping's `shader` block and its checks; the `shader_preset` format handler, written whole and compared
  by meaning; `first`-layered files in `settings/scoped.py`; a condition judged by the value about to be written;
  `dataDir` in `reap.device`; the notes; twelve systems' defaults; `sat` in the Nova's profile. Checks S-a to S-e and
  two looks on the RP5.
- **S4:** composing; its four refusals; three names and three systems' defaults; the Nova's eight values. Three looks
  on the RP5.
- **Docs:** settings.md, defaults.md, configuration.md, scanning.md, writing.md, devices.md, retroarch.md, spec.md,
  architecture.md.
- **Not costed:** the pushed pack, built only if S-a fails; the 120 Hz recipe.
