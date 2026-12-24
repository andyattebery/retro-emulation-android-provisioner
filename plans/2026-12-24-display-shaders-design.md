# Display, the shader piece: a design view

What this is: the design of reap's shader piece, for the user to approve. Written on 2026-12-24 from the research
(`tasks/2026-12-22-display-shaders-core-options-research.md`, "the research"), the first display design
(`plans/2026-12-22-display-first-pieces-design.md` at `762baee`, "the first design"), RetroArch's source at `v1.22.2`
and the shader pack inside the APK reap installs. Reviewed by a thread that saw none of the conversation behind it
(`tasks/2026-12-24-display-shaders-design-review.md`, "the review", 26 findings) and revised here to what it found.
Its ten decisions were settled on 2026-12-24: five answered by the user on cards, one by a rule of theirs, and four
small ones here, as they asked ("The decisions"). **The user approved it on 2026-12-24 00:52 CST.** Nothing is built. No device was used.

What is settled and not reopened: the user's answers to the research (its section 7, answers 2, 3, 5, 6, 8 and 12, and
section 8's designs A, B, C and F), and the first design's rulings R5, R6, R11 and R12. What this view takes from plan
4, which isn't written yet: the `bool` and `number` types, a setting with no built-in default being unmanaged,
`display.backend`, the two chipset profiles, and yours-before-built-in (R5).

Four plans. "S" keeps them apart from the first design's plans 1 to 4.

| plan | what | touches the settings code | needs a device | can start |
|---|---|---|---|---|
| S1 | RetroArch's scanner: the preset places, the bundled shaders' place, defaults that sit under `#if` | no | no | once this is approved |
| S2 | the shader pack's facts, read from the APK by a new part of `reap-scan` | no | no | the same |
| S3 | `display.shader`, the table of names, the preset file for one pack preset, the switch | yes | the RP5, for its checks | after S1, S2 and plan 4 are in `main` |
| S4 | a name made of several presets, and the two defaults that are stacks (Game Boy Advance, Game Boy Color) | yes | the RP5, to look at each | after S3 |

Each ends in something usable: S3 alone puts the CRT look on ten systems, the grid on two and the Game Boy's on one.

## The case set

Measured for this view. Each row says where from.

| | |
|---|---|
| systems on RetroArch | 33 of reap's 49, on 24 cores (`src/reap/data/defaults.yaml`) |
| systems the decided defaults give a shader | 15: `nintendo_nes`, `nintendo_snes`, `sega_genesis`, `sega_cd`, `sega_32x`, `nec_turbografx_16`, `nec_turbografx_cd`, `snk_neo_geo_cd`, `arcade_finalburnneo`, `arcade_mame2003plus` (the CRT look); `nintendo_game_boy_advance`, `nintendo_game_boy_color`, `nintendo_game_boy` (the video's); `sega_game_gear`, `snk_neo_geo_pocket_color` (the grid) |
| the other 18 | three are 3D (`nintendo_64`, `sega_saturn`, `atari_jaguar`). Fifteen are 2D and get none, among them the Famicom Disk System (the NES's core), the Neo Geo (the arcade core), the Master System and the SuperGrafx |
| the shader pack in the APK | `RetroArch_aarch64.apk`, 183,956,821 bytes, sha256 `7bd5d208…20ad213`, versionCode 1763607214, reap's own cached copy. Under `assets/shaders/shaders_slang/`: 3,939 files, 58,149,178 bytes, 1,822 `.slangp` |
| what those presets are | 1,155 list their passes. 667 are `#reference` lines: 296 of them name two or more files, one of which is always a `.params` file of values, and chains run up to 7 deep. 15 hold a `$…$` wildcard. 9 name a pass file the pack doesn't hold |
| presets reap couldn't use as written | the review's count: 42 directly (the 9 and the 15, 16 that reference a missing preset, 2 a missing texture), 146 with those whose chain reaches one |
| shader files and parameters | 1,101 files are named by a pass and 1,089 of them exist; 3,578 distinct parameter ids. The review's counts: 546 ids declared in more than one way, and 33 files that give their pass a name with `#pragma name` |
| presets the defaults name | 6: `crt/crt-gdv-mini-ultra-trinitron`, `handheld/lcd-grid-v2`, `handheld/color-mod/gba-color`, `pixel-art-scaling/pixel_aa`, `handheld/lcd3x`, `handheld/simpletex_lcd`. All six list their passes. The video's Game Boy stack names a seventh, `pixel-art-scaling/sharp-shimmerless` (decision 7) |
| parameter ids the defaults set | 2 built in (`warpY`, `sat`); 8 more for the Nova (`mode`, `darken_screen`, `brighten_lcd`, and four of `simpletex_lcd`). Each is declared in the APK's pack, and each value is inside its range |
| RetroArch's stored scan | 17 places: overrides, remaps and core options at three scopes each, and none for a preset. `video_shader_enable` is a `bool` with no default, `video_driver` a `string` with none, `auto_shaders_enable` defaults to `true`; `bundle_assets_dst_path` and `bundle_assets_extract_last_version` are there (`src/reap/data/apps/retroarch.scan.json`) |
| seen on a device | by reap, nothing about shaders. By the earlier project, on a Nova: presets load only with `video_shader_enable` true, and what RetroArch saves for an appended preset (`old: tests/fixtures/shaders/nova-snes-2026-09-20.slangp`). There the pack had been moved to shared storage, so nobody has seen a preset name the bundled copy |
| the devices | the RP5 is at hand: Snapdragon 865, one 60 Hz mode. The Nova, the Thor and the Pocket DMG are on the 8 Gen 2. Plan 4 gives a chipset Vulkan only once the first design's check A has passed on a device of that chipset |

## Pieces

```
 RetroArch's source ── reap-scan apps ─────► data/apps/retroarch.scan.json   four preset places, where the bundled
                                                                             shaders are, three keys' defaults
 RetroArch's APK ───── reap-scan shaders ──► data/shaders/retroarch.json     every preset and every parameter, generated
 a maintainer ───────────────────────────► data/apps/retroarch.yaml        shader: the switch
                                                    │
 data/settings.json   display.shader: a name, or none ───┐
 data/defaults.yaml   shaders: the table of names;       ├─► waterfall ─► validate: every preset and parameter id
                      a name for each of 15 systems      │                against data/shaders/retroarch.json
 data/profiles.yaml   rp-nova: its parameter values      ┘                          │
                                                                                    ▼
                          reap.settings: for each enabled system on RetroArch, the look in effect;
                          which file carries it; the preset's text; the switch in that level's file
                                                                                    │
                                      <config>/<library_name>/<folder>.slangp and .cfg, by the file route
```

Nothing a person types states a fact about RetroArch or the pack: the places and defaults come from the app scanner,
the presets and parameters from the APK.

## 1. What RetroArch does with a preset

Read at `69a4f0ea1e8aaf442ae4858f2e7f2b31a1776576`. The research's line ranges were re-read; two were a few lines off
and point at the right code. The review re-read these again.

- **One file is loaded, the first found.** In each of three folders in turn (the config folder, the folder
  `retroarch.cfg` is in, `<video_shader_dir>/presets`) it tries the game's, the content folder's, the core's, then
  `global` (`gfx/video_shader_parse.c:2843-2927`). The folder loop is the outer one (`:2885-2924`), so any preset in
  the config folder beats any beside `retroarch.cfg`.
- **Only the running driver's kind is tried:** `.slangp` under Vulkan, `.glslp` under OpenGL ES (`:2782-2795`;
  `gfx/drivers_context/android_vk_ctx.c:240-248`, `android_ctx.c:264-272`). A `.slangp` on the `gl` driver is never
  opened.
- **Nothing loads while `video_shader_enable` is false,** which it is on Android (`:3089-3090`; `config.def.h:496-502`),
  nor while `auto_shaders_enable` is false (`:3119`).
- **A preset is a list of passes, or `#reference` lines.** The first reference leads, through any chain, to a preset
  that lists passes. Every other must be a file of values only (`:2278-2311`): the pack's are `.params` files. The
  values are laid over the passes in this order: each referenced file's, in the order written, then the file's own
  (`:449-480`, `:2324-2340`). A path that isn't absolute is taken from the file it is written in (`:109-119`).
- **A parameter line whose id no pass declares is never read,** and a value is read with no check against the id's
  range: RetroArch walks the shader's own parameters and looks each up in the file (`:1017-1036`, `:2022-2046`). A
  shader's parameters are its `#pragma parameter` lines and those of the files it includes (`:903-913`).
- **What fails a whole chain under Vulkan:** one id declared by two passes with a different text, default, range or
  step (`gfx/drivers_shader/shader_vulkan.cpp:2936-2949`); two passes, or a pass and a texture, with one name, a
  pass's name being its preset's `alias` or else its shader's `#pragma name`
  (`:2977-2983`, `:1354`, `slang_reflection.hpp:82-92`).
- **A pass that isn't the last and has no scale line runs at the size it was given** (`shader_vulkan.cpp:3015-3018`).
- **Appending one preset to another** concatenates the passes; keeps the first of two textures with one id, and of a
  texture only its id and file, not its filter or wrap lines; and for a parameter both have takes the second
  preset's value, which is its shader's default where the preset sets none (`gfx/video_shader_parse.c:2093-2175`).
- **A full preset RetroArch saves** has each path relative to itself, spells out each pass's wrap and mipmap lines,
  and holds only the parameters that differ from the shader's own (`:1161-1204`).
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
"global_preset":         {"…": "the same, with global.slangp, no scope and no layering"},
```

| what is new | holds | same point of view as |
|---|---|---|
| `format: shader_preset` | RetroArch's preset syntax: `#reference` lines, then `key = "value"` lines | the other formats: a file's syntax |
| `keys_from: shaders` | its keys are the parameters in the app's shader facts (section 3) | `cores`: keys listed in other stored facts |
| `layering: first` | as the remaps and core options: only the most specific file is read | already a word |

- **Read from `video_shader_load_auto_shader_preset`,** as the override places are read from `config_load_override`:
  the scanner finds the function, checks the tokens it relies on and fails when they have moved. The three conditions
  come from the two lines that return early and from the Vulkan context's flags.
- **A condition names a key of `retroarch.cfg`, and an override can set that key for one core or folder.** So the
  step judges it by the value in effect at the level the file is for: the one reap is about to write there, else what
  that level's override holds, the core's, then `retroarch.cfg`, then the stored default. Today it reads
  `retroarch.cfg` alone (`settings/places.py:320-335`), which is right for the two conditions it meets and wrong
  here: the switch is set in a system's override, and `display.backend` may be set for one core.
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
`bundle_assets_dst_path`. `dataDir` is used, and not that key, because it is there before RetroArch first starts and
it is every app's, not one app's key. Where `retroarch.cfg` holds `bundle_assets_dst_path` and it differs from
`dataDir`, that is a problem line for RetroArch and no preset is written.

### Defaults that sit under `#if`

The scanner keeps a `DEFAULT_*` macro only where it is defined once (`scan/apps/retroarch.py:153-163`), so
`video_shader_enable` and `video_smooth` have no stored default. That matters twice here:

- the first design spells true and false from a key's stored default and refuses to route a `bool` key without one
  (R4), so `video_shader_enable` couldn't be written;
- reap can't judge a condition on a key the file doesn't hold when the key has no default.

So the scanner follows `#if` with the Android build's own defines, read from `pkg/android/phoenix-common/jni/Android.mk`
(`RARCH_MOBILE`, `HAVE_OPENGLES`, and no `RARCH_CONSOLE`). reap has a reader for that already, `compiled_lines`, which
four scanners use. It gives:

| key | default | from |
|---|---|---|
| `video_shader_enable` | `false` | `config.def.h:496-502` |
| `video_smooth` | `false` | `config.def.h:476-481` |
| `video_driver` | `gl` | the `#if` chain that picks `VIDEO_GL` (`configuration.c:418-440`), and the function that names it (`:1080-1081`) |

Every key whose default changes shows in the scan's report. This is general, not the shader's: plan 4's
`display.filter` line gains a default the same way.

## 3. The shader pack's facts (plan S2)

**Decision 1, answered: stored whole.** The APK holds every preset and every shader's parameters. Either `reap-scan`
stores them, or reap reads the APK at each run.

| | stored whole | names and parameter ids stored; passes read from the APK | read from the APK at each run |
|---|---|---|---|
| a misspelt preset or parameter in a config | refused when the config loads, with no network and no cache, as a raw key is | the same | refused at `plan`, once the APK is downloaded |
| a RetroArch release that renames an id a built-in name uses | a maintainer's report says Broken before a user meets it | the same | each user's `plan` fails on it first |
| a test that the built-in table is right | yes, composing included | names and ids only | no: the APK is 184 MB and isn't in the repository |
| writing a name of several presets | from the stored facts | needs the APK at `plan`, and two readers of one thing | from the APK |
| cost | about 5.3 MB of generated JSON, ten times the largest stored scan, loaded by every `reap` command since names are checked as the config loads; a new part of `reap-scan` that reads an APK; an `accept` at each RetroArch release | about 2 MB, and the rest of the left column | reap reads the pack out of the APK at every run, where today it opens an APK for its manifest and signers only; no report of what a release changed |

Stored whole is how reap knows every other fact about an app, and the renamed id is not hypothetical: the pack in the APK calls the GBA shader's colour profile `mode`, and the pack the earlier project read
ten months later calls it `profile`.

### `reap-scan shaders`

```
reap-scan shaders scan [--apk <file>]
  1 the APK      the one reap would install: resolved by the pack's rules and downloaded, kept under var/sources/apks/;
                 or the file given
  2 identity     package, versionCode, versionName and sha256, from the APK
  3 presets      every assets/shaders/shaders_slang/**/*.slangp, and every .params file one references: its
                 #reference lines, or its passes with each pass's lines, its textures, and the values it sets
  4 shaders      every file a pass names: its #pragma name, and each #pragma parameter in it and in the files it
                 includes, as declared: text, default, lowest, highest, step
  5 resolve      each preset through its references; one that can't be is stored with why
  6 compare      against data/shaders/retroarch.json: New, Gone, Changed; Broken where a name in the
                 built-in table uses what is gone
reap-scan shaders accept
```

- **The pack isn't in RetroArch's git tree:** the buildbot bundles `libretro/slang-shaders` as it stood on the build's
  day, and nothing in the tree says at which commit. The APK is the only exact source, so this part of `reap-scan`
  reads an APK where the others read git.
- **It downloads the APK itself,** through `reap.pack`'s resolver and `reap.net`, into its own cache under
  `var/sources/`. reap's APK cache is the apps step's, a layer above `reap.scan`, which may not import it
  (`docs/architecture.md`, Layers).

### The file (`src/reap/data/shaders/retroarch.json`, generated)

Abridged; one preset, one values file and one shader file to a line, sorted.

```json
{
  "format": 1,
  "app": "retroarch",
  "build": {"package": "com.retroarch.aarch64", "version_code": 1763607214, "version_name": "1.22.2_GIT", "sha256": "7bd5d208…20ad213"},
  "root": "assets/shaders/shaders_slang",
  "presets": {
    "crt/crt-gdv-mini-ultra-trinitron": {"passes": [{"shader": "crt/shaders/crt-gdv-mini-ultra.slang", "wrap_mode": "clamp_to_border", "mipmap_input": "false", "alias": "", "float_framebuffer": "false", "srgb_framebuffer": "false", "scale_type_x": "viewport", "scale_x": "1.000000", "scale_type_y": "viewport", "scale_y": "1.000000"}]},
    "crt/crt-effects/glow_trails": {"passes": ["…"], "unusable": "a pass names a file the pack doesn't hold: stock.slang"},
    "handheld/simpletex_lcd": {"passes": [{"shader": "handheld/shaders/simpletex_lcd/simpletex_lcd.slang", "filter_linear": "true", "wrap_mode": "clamp_to_border", "mipmap_input": "false", "alias": "", "float_framebuffer": "false", "srgb_framebuffer": "false", "scale_type": "viewport"}], "textures": {"BACKGROUND": {"path": "handheld/shaders/simpletex_lcd/png/2k/textured_paper.png", "linear": "false"}}, "values": {"BACKGROUND_INTENSITY": "1.0", "DARKEN_COLOUR": "0.05", "DARKEN_GRID": "0.0", "GRID_BIAS": "0.6", "GRID_INTENSITY": "0.65", "GRID_WIDTH": "0.65"}},
    "hdr/crt-sony-megatron-sony-pvm-2730-sdr": {"reference": ["hdr/shaders/crt-sony-megatron-sdr.slangp"], "values": {"hcrt_brightness": "0.150000", "…": "…"}}
  },
  "values": {
    "bezel/Mega_Bezel/resource/param_values/base/auto-settings.params": {"…": "…"}
  },
  "shaders": {
    "crt/shaders/crt-gdv-mini-ultra.slang": {"parameters": {"sat": {"text": "  Saturation adjustment", "default": 1.2, "min": 0.0, "max": 2.0, "step": 0.05}, "warpY": {"text": "CurvatureY (default 0.04)", "default": 0.05, "min": 0.0, "max": 0.25, "step": 0.01}, "…": {}}}
  }
}
```

| field | holds |
|---|---|
| `build` | the APK the facts were read from. `version_code` is what a device's `dumpsys package` and RetroArch's own record are compared with |
| `presets.<path>` | a preset by its path under `root`, without `.slangp` |
| `passes` | for a preset that lists them: each pass's shader file, a path under `root`, and every other line the preset gives that pass, as written |
| `textures`, `values` | the textures it names, each with its file and lines, and the parameter values the file itself sets |
| `reference` | for a preset of `#reference` lines: the files it names, each a path under `root` with its extension, in the order written |
| `unusable` | why reap can't use it, worked out on the preset as resolved: a pass file, a referenced file or a texture the pack doesn't hold, anywhere in its chain; or a `$…$` wildcard, which RetroArch fills in as it runs |
| `values.<path>` | a referenced file that holds values only |
| `shaders.<file>` | `name`, where the file has `#pragma name`; and each id the file and its includes declare, with the whole declaration |

- **A preset's own values count.** `handheld/simpletex_lcd.slangp` sets six parameters and `handheld/lcd-grid-v2.slangp`
  fourteen, over what the shader declares. "The pack's own value" below is what loading the preset alone gives.
- **One function resolves a preset** to its passes, textures and values, following references in RetroArch's order
  (section 1), for validation and for writing. It lives in `reap.appdata`, beside the loader.
- **Generated only,** as a stored scan is: a file not in the form `accept` writes is refused.

## 4. The setting and the table (plan S3)

### `settings.json`, one line

```json
  "display.shader": {"type": "shader"}
```

`shader` (new type): a name in the device's table of shader names, or `none`. `none` is a value, as a button's is: no
shader at that level.

### The table of names

**Decision 2, answered: in the waterfall, names only.** Where the table lives, and how a tier changes one number.

A top-level key of the config, `shaders:`, built in through `defaults.yaml` and merged through the waterfall. Then a tier overrides one parameter by naming it, `reap config show` says which tier each number came
from, and a name of your own is an entry in your config.

```yaml
# defaults.yaml (built-in defaults)
shaders:
  crt:              {presets: [crt/crt-gdv-mini-ultra-trinitron], parameters: {warpY: 0.0, sat: 1.0}}
  lcd-grid:         {presets: [handheld/lcd-grid-v2]}
  game-boy-advance: {presets: [handheld/color-mod/gba-color, pixel-art-scaling/pixel_aa, handheld/lcd3x]}
  game-boy-color:   {presets: [pixel-art-scaling/pixel_aa, handheld/lcd3x]}
  game-boy:         {presets: [handheld/simpletex_lcd]}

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
| `presets` | one or more pack presets, in the order their passes run: the first is nearest the game | each is in the shader facts and not `unusable` |
| `parameters` | a value for a parameter, by its id. One map for the name, since RetroArch has one set of ids for all the passes it loads | each id is declared by a pass of the name's presets |

- **One parameter without restating the name** is the map merge: the Nova's profile above holds numbers only.
- **A tier that sets `presets` starts the name afresh:** the parameters of the tiers below it are dropped. Otherwise
  `crt: {presets: [crt/crt-royale]}` in your config would keep the built-in `warpY` and `sat`, which that preset
  doesn't declare, and the config wouldn't load. It is one rule beside the waterfall's, for this key, as `controller`
  and `screen` are replaced whole.
- **A value goes back to the pack's own** by writing that number. The waterfall has no unset.
- **A value outside the id's declared range is written as given.** RetroArch doesn't check it, and 81 of the pack's
  own presets set one.
- **`display.shader` takes names only.** A pack preset is used by giving it a name, which is one line. Not chosen:
  taking a pack path as a value too, which saves that line and makes two kinds of value in one field.
- **One name with other numbers on one system** is a second name. Nothing here lets one name extend another.
- **Named looks (design F)** aren't in this piece. A look would be a set of `display.shader` values chosen as a whole;
  the table above is what it would choose from.

Also not chosen: the table as a built-in data file of its own, with parameters overridden by a setting. It needs a
new kind of setting whose value is a map keyed by name and id, and a second place to look for why a number is what it
is.

### Validation (design C)

On each device's merged table, when the config loads and before anything reaches a device. Each is an error naming the
name, with the closest known spelling:

- a preset the shader facts don't hold, or hold as `unusable`, with the reason;
- a parameter id none of the name's passes declares. This is the error the id `profile` would get;
- a `display.shader` that is neither `none` nor a name in the table;
- for a name of several presets (S4), what would fail the chain in RetroArch or silently drop part of it: one id
  declared by two passes with a different text, default, range or step; two passes, or a pass and a texture, with one
  name; two textures with one id and different files; more than 64 passes, 64 textures or 1,024 parameters
  (`gfx/video_shader_parse.h:29-39`).

A name nothing uses is checked too.

### The defaults, by tier

| | value | tier |
|---|---|---|
| `shaders.crt` | `crt/crt-gdv-mini-ultra-trinitron`, `warpY` 0, `sat` 1.0 | built-in defaults (research 3) |
| `shaders.crt.parameters.sat` | 1.10 | the Nova's profile (research 3) |
| `shaders.lcd-grid` | `handheld/lcd-grid-v2`, the pack's own values | built-in defaults |
| the three Game Boy names | the video's presets, less the Game Boy's first, and the pack's own values | built-in defaults; decisions 6, 7 and 8 |
| their eight values from the video | as in the Nova's profile above | the Nova's profile; decision 6 |
| `display.shader` under `settings:`, an app or a core | none set, so not managed (the first design, D6) | decision 3 |
| `display.shader` for the ten | `crt` | built-in defaults, each under `systems.<system>.settings` |
| for the three Game Boys | `game-boy-advance`, `game-boy-color`, `game-boy` | the same |
| for `sega_game_gear`, `snk_neo_geo_pocket_color` | `lcd-grid` | the same |
| RetroArch's driver | `vulkan` | plan 4's chipset profiles, each once check A has passed on that chipset |

- **The shader's own saturation is 1.2 and its curvature 0.05.** The user chose 1.0 and 0; both are written.
- **reap manages a system's shader only where a look is set for it:** the fifteen, and any you add. Everywhere else it
  leaves RetroArch's switch and presets as they are, so a shader you set up in RetroArch's menu for another system
  keeps working. A `none` you write under `settings:` beats the fifteen built-in names (R5) and turns every one off.
- **An app with no `shader` block meets `none` already,** so `none` is never noted for it and a by-hand app isn't told
  it. A name is another matter: for one your config set, R11's note prints. This narrows R11's wording, which speaks
  of any value your config set.

**Decision 6, settled by the user's own rule.** By the saturation answer, a number set on a Nova belongs to the Nova.
So the built-in names carry the pack's own values, and the video's eight sit in the Nova's profile. One is about the
panel outright: the colour profile, DCI, chosen for the Nova's screen. That value is `mode: 2.0`, not `profile`:
`gba-color.slang` in the APK's pack declares `mode` (line 25). The eight and the Nova's `sat` ship without reap having
seen them on a Nova, and a Nova gets no shader at all until Vulkan is its chipset's default.

**Decision 7, the Game Boy, settled here: `simpletex_lcd` alone.** The video's stack, by the earlier project's record
(`old: config/looks.yaml:85-91`; not checked against the video here), is `sharp-shimmerless` then `simpletex_lcd`.
That project put `pixel_aa` in the first's place on the strength of a pack fix merged on 2026-09-14; the APK's pack is
from 2025-11-20 and doesn't have it. Read from the files, the first pass does nothing where it stands:
`sharp-shimmerless.slangp` has no scale line, so as a pass that isn't last it runs at the game's own size, and at that
size its arithmetic returns each pixel unchanged (`pack: pixel-art-scaling/shaders/sharp-shimmerless.slang`). Not seen
on a device.

| | |
|---|---|
| `simpletex_lcd` alone (taken) | the same picture by that reading, as one preset: it ships in S3 and needs no composing. Cost: the entry isn't literally the video's two |
| the two, as the video made it | faithful to the video. Cost: it waits for S4, and carries a pass that does nothing |

Check S-f looks at it on the RP5. A name of your own puts the two back: `presets:
[pixel-art-scaling/sharp-shimmerless, handheld/simpletex_lcd]`.

**Decision 8, the Game Boy Color, settled here: the stack the user was shown.** The earlier project's look carries
`pixel_aa` then `lcd3x`, "the stack it actually builds and keeps working". Its record also says the video ended that
chapter on `handheld/authentic_gbc` as the content folder's preset, a choice "entangled with Gambatte's own
colour-correction core option" (`old: config/looks.yaml:70-74`, `docs/nova-shaders.md`, "Game Boy Color"). The
research's summary, which the user chose from, said "a stack each" and no more.

| | |
|---|---|
| `pixel_aa` then `lcd3x` (taken) | what the user was shown and chose; it doesn't lean on a core option reap can't set yet. Cost: not where the video ended |
| `handheld/authentic_gbc` | where the video ended; one preset, so S3. Cost: its look depends on Gambatte's colour correction, which waits for the core-options piece |

The beam simulator's two values are the Nova's too, and go with the 120 Hz recipe (section 7).

## 5. The files reap writes (plans S3 and S4)

### The mapping, one block (`retroarch.yaml`)

```yaml
shader:
  setting: display.shader
  switch: {file: retroarch.cfg, key: [video_shader_enable]}
  shaders: bundled_shaders
```

`check_mapping` holds it to the stored scan: the setting is of type `shader`; the switch is a `bool` key with a stored
default; `shaders` is a folder place; and the scan has `shader_preset` places, which the step takes by their scope.

### The switch

**Decision 3, answered: at each level, with no built-in `none`.** `video_shader_enable` is a key, and an override can
hold it for one core or one folder.

| | the switch follows the look at each level; `none` built in for every other system | the same, with no built-in `none` (chosen) | on for the whole app |
|---|---|---|---|
| what is written | true in the override of a level whose look is a name, false where it is `none`. `retroarch.cfg` holds false | the same for the fifteen and any you add; nothing anywhere else | true in `retroarch.cfg` when any system has a look |
| `none` you write for a system | false in its override wherever true would otherwise apply | the same | false in its override |
| a look you remove from your config | goes back to the built-in one, or to `none` | one of the fifteen goes back to its built-in look. Any other stays on: nothing is wanted there any more, so reap leaves the file and the switch. Write `none` to turn it off | goes back to the built-in one, or nothing |
| a shader you set up in RetroArch's menu for a system reap gives none | switched off at the next `apply` | left alone | loads |

- **The switch is an ordinary managed key, for a level that has a look.** True for a name, false for `none`. It is
  added to that level's override where it differs from what applies without it, and rewritten wherever the override
  already holds it (writing.md, "RetroArch's per-core and per-system files"). So a `none` you later remove from one
  of the fifteen doesn't leave it switched off.
- **What applies without it, where the level below has no look,** is what the device holds there: the core's
  override, then `retroarch.cfg`, then the key's default. So a `none` for one system does switch it off on a device
  where you turned shaders on for everything in RetroArch's menu.
- **A level with no look is left alone,** its switch and its preset both. `retroarch.cfg` isn't touched by a
  near-empty config.
- **It rests on check S-b.**

### Which file

For each enabled system on RetroArch, the look in effect is a name, `none`, or nothing, by the order plan 4 builds:
yours before a built-in one, then system, core, app, `settings:` (R5). The same gives a look for its core, and for the app.
RetroArch loads one file and nothing stacks, so a level's file carries the whole look and hides the one below. R6
applies to the look as it applies to a key:

| the level's look | a preset of its own there | the preset |
|---|---|---|
| a name, and not the look of the level below | either | written, whole |
| a name, the same as below | no | none: the file below serves |
| a name, the same as below | yes | rewritten to it, since it hides the one below |
| `none` | either | not written. One that is there stays, and the switch keeps it from loading |
| nothing set at any level | either | not written, and one that is there is left |

"A preset of its own there" means one reap wrote, or one put back to that. A preset changed on the device is left,
whatever the row says ("A preset changed on the device", below).

- **The levels are RetroArch's three:** a system's is its content folder's (`Snes9x/snes.slangp`), a core's is
  `<library_name>/<library_name>.slangp`, the app's is `global.slangp`. The built-in looks are all at the system's
  level, so a near-empty config writes only systems' files.
- **`none` writes no preset,** because no preset means "no shader": a file with no passes fails to load
  (`gfx/video_shader_parse.c:1907-1910`). The switch does it, and reap never deletes the file.
- **Your look for a core beats the built-in ones for its systems (R5).** `cores.genesis_plus_gx.settings.display.shader`
  then goes into the core's file, and a system's preset left from before is rewritten to it.
- **R12:** a system whose folder is its core's name but for case (Pokémon Mini, the only one of the 33) has one preset
  and one override, the core's.
- **Two systems on one core** get a file each. The Game Gear's grid and the Genesis's CRT both sit in
  `Genesis Plus GX/`, and the Master System, with no look, has nothing there.
- **A system you move to another core or emulator** takes its look there: a file under the new core's name, or, on an
  app with no `shader` block, nothing, and a note only if the look is yours (R11). The files under the old core stay;
  nothing loads them once no game runs on it.
- **A game in a subfolder of the system's folder** takes neither the system's override nor its preset: RetroArch goes
  by the folder the game is in, as for an override today.
- **Other presets in the core's folder** are read, never changed, as other overrides are. One for a game, or for a
  folder that isn't an enabled system's, gets `retroarch: <path> is the shader for the games it covers; reap leaves it`.
- **The notes that name systems count a look only where your config set it:** `no facts for core <core>`, and
  `auto_overrides_enable is false, so the settings for … won't take effect`. With overrides off, reap writes no
  override, so no switch and no preset.

### The preset for one pack preset (S3)

```
#reference "/data/user/0/com.retroarch.aarch64/shaders/shaders_slang/crt/crt-gdv-mini-ultra-trinitron.slangp"
sat = "1.000000"
warpY = "0.000000"
```

The form RetroArch saves. The path is absolute: the pack is in private storage and the config folder in shared
storage, so no relative path is short or stable. A parameter line is written only where the value differs from the
pack's own. A name whose one preset is itself `#reference` lines is written the same way: RetroArch follows the chain.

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
  gave it, with every path made absolute from where the pack is.
- **Parameters as RetroArch's Append leaves them:** for an id two presets share, the later preset's value, which is
  its shader's default where it sets none; then the name's own from the table.
- **Two things differ from what Append writes, on purpose.** A texture keeps its filter, wrap and mipmap lines, which
  Append drops: `simpletex_lcd` sets its background to nearest, and after Append it is unset. And `feedback_pass` is
  left out: Append writes it, and only the OpenGL drivers read it (`gl2.c`, `gl3.c`, and the Cg and GLSL backends are
  the files under `gfx/` that do). So a composed file is each preset as its own file states it, in order; check S-f
  compares it with the presets loaded alone, not with a file Append made.

### A preset changed on the device

**Decision 4, answered in the user's words:** "leave it. but this needs a follow up later to be able to adopt settings
that were set in retroarch directly. since testing settings on device is the way to find out what the reap settings
should be". I had recommended writing it back to the config's.

A preset isn't a file of independent keys: a parameter line left over from another look changes this one. So when reap
writes a preset it writes the whole file. When it writes one is the rule:

| the preset at a path reap writes | reap |
|---|---|
| isn't there | creates it |
| is what reap last wrote | rewrites it when the config's look has changed, so a number you change in `shaders:` reaches the device |
| is anything else: changed in RetroArch's menu, or there before reap ever wrote one | leaves it, and `plan` says so on every run, with what differs: `note  retroarch: Snes9x/snes.slangp was changed on the device (sat 0.95; your config gives 1); reap leaves it` |
| is what the config now says | nothing to write; it is reap's again from then on |

- **reap records what it wrote,** for each device: `presets` in `state.json`, by app and path. It is dropped with the
  app's other records when the app is reinstalled.
- **To hand a preset back to reap,** remove it in RetroArch (Shaders > Remove) or copy the numbers `plan` lists into
  `shaders:`.
- **The switch is a key and follows reap's rule for keys:** `plan` shows the change and `apply` makes it.
- **Adopting what was set on the device** is the follow-up the user asked for, and not in this piece: reading a
  look, or any setting, back from RetroArch into the config. The note above is the part of it this piece has.

`plan` compares the file with the wanted one, and with the one it last wrote, by what RetroArch would load: the
references or the passes with their paths resolved; a line a pass doesn't have as RetroArch's default for it; each
value as a number, and an id the file doesn't set as the value loading gives it. So `sat = "1.0"` and `sat =
"1.000000"` are the same, and so is a full preset RetroArch saved with relative paths and every pass's lines spelt
out. A game started and left must not count as a change (check S-e).

### The driver

**Decision 5, settled here: one note.** The built-in names are Slang presets and load only under Vulkan. The driver stays `gl` on a device
with no known chipset, on one whose owner set `display.backend: opengl`, and on every model of a chipset whose Vulkan
line is still waiting for check A. Today that last group is the Nova, the Thor and the Pocket DMG: the RP5 is the
only device at hand and the only Snapdragon 865.

The preset places carry the condition, so the step's rule for a place that isn't in use applies: none of those files
is written, and the switch isn't set. What `plan` says is the choice:

| | on such a device |
|---|---|
| one note (taken) | `note  retroarch: a shader needs its Vulkan driver and video_driver is gl here, so none is written; apps.retroarch.settings.display.backend: vulkan turns them on`. Once, however many systems; it names the systems where a core's own driver leaves only some out. Cost: it prints on every `plan` until the driver changes or the looks are `none`, on three of the four target models for now; and it is a note about built-in values, which R11 otherwise keeps silent |
| the shader defaults move into the two chipset profiles, each beside its Vulkan line | nothing is wanted where Vulkan isn't the default, so nothing is said. Cost: the fifteen lines live in two profiles and a third chipset repeats them; the look is tied to the chip when only its driver is |
| silent | R11 as written. Cost: a device that gets no shaders and no word why |

- **The shader defaults therefore wait on two things for the 8 Gen 2 models:** this piece, and check A on one of them.
- **The N64 and Saturn cores need OpenGL ES,** and RetroArch switches driver for them. They have no look. A shader
  you set for one would be written and never load; reap can't see the switch.
- **`auto_shaders_enable` false** is the same case with its own note, as for overrides: `retroarch:
  auto_shaders_enable is false, so the shaders for … won't take effect`, for looks your config set.

### The pack on the device

The user decided: the bundled copy, named in place, with `plan` saying its presence is unverified. reap can say what
RetroArch's own record says, from the file it already reads:

| `bundle_assets_extract_last_version` in `retroarch.cfg` | `plan` |
|---|---|
| the installed versionCode, which is the shader facts' | `note  retroarch: its shaders are in its own storage, where reap can't look; its record says it unpacked build 1763607214's` |
| anything else (0, 1, an older build's) | `apply` opens RetroArch once and waits for the record, as it waits for a first run's files, then closes it; `plan` says it will. Still not there: the outcome is pending, `open RetroArch and leave it until "Extracting" is gone` |
| the installed versionCode, which isn't the shader facts' | `note  retroarch: build <n> is installed and reap's shader facts describe 1763607214; written anyway`, as for a newer app than its mapping |

**Decision 9, settled here: with a change.** The user's answer to the research was that `plan` says so. Literally,
that is every `plan` while RetroArch has a preset from reap.

| | |
|---|---|
| on a `plan` that creates or changes a preset (taken) | said when it bears on a change you are about to approve; a settled device prints nothing. Cost: after that the doubt isn't restated, though the updater may replace the pack at any time |
| on every `plan` | as first answered. Cost: one more standing line on every run |

- **The record means the unpacking ran to its end,** not that every file landed: RetroArch sets it after an error too.
- **A fresh install always meets the second row.** The cores step launches RetroArch for three seconds and
  force-stops it (`cores/sideload.py:19-23`), which makes `retroarch.cfg` and cuts the unpacking short, so the
  settings step finds its file and would launch nothing. Hence the wait above, tied to the record and not to a first
  run. How long 9,848 assets take to unpack isn't measured; check S-c times it and sets the wait.
- **If you run RetroArch's shader updater, the pack is no longer the build's,** and nothing tells reap.

### If check S-a fails

Check S-a is the research's check 1: a preset in the config folder that names the bundled copy loads. If it doesn't,
the user's fallback applies: the pack unpacked from the APK and pushed. Designed here, built only then:

- **Where:** `shaders/shaders_slang` under RetroArch's data folder, in shared storage: 3,939 files, 58 MB, pushed once
  and again when the shader facts' build changes. reap can list it there, so its presence is verified, and the table
  above and the `dataDir` check no longer apply.
- **`bundled_shaders` gains a second place to be,** and the presets' paths start there. If the data folder moves, every
  preset is rewritten.
- **`video_shader_dir` is set to that `shaders` folder,** a line in `retroarch.cfg`, so RetroArch's menu browses the
  copy reap's presets name and its updater updates that one.
- **It needs the APK at `apply`.** reap has it: the apps step downloads it to compare versions.

## 6. One `plan`, start to finish

An RP5 with every system enabled, a near-empty config, RetroArch's shaders unpacked, plans 1 to 4 and S1 to S4 built,
and the first design's check A passed on it. Worked through by hand, not output. Plan 4's own lines (the driver,
whole-number scaling) are left out.

```
retroarch
  Mesen/nes.cfg                   (new)  video_shader_enable   false -> true
  Mesen/nes.slangp                (new)  shader                (absent) -> crt   (warpY 0, sat 1)
  Snes9x/snes.cfg                 (new)  video_shader_enable   false -> true
  Snes9x/snes.slangp              (new)  shader                (absent) -> crt   (warpY 0, sat 1)
  …                                      the same pair for genesis, segacd, sega32x, tg16, tg-cd, neogeocd, fbneo, arcade
  Gambatte/gb.cfg                        video_shader_enable   false -> true
  Gambatte/gb.slangp              (new)  shader                (absent) -> game-boy
  Gambatte/gbc.cfg                       video_shader_enable   false -> true
  Gambatte/gbc.slangp             (new)  shader                (absent) -> game-boy-color
  mGBA/gba.cfg                    (new)  video_shader_enable   false -> true
  mGBA/gba.slangp                 (new)  shader                (absent) -> game-boy-advance
  Genesis Plus GX/gamegear.cfg           video_shader_enable   false -> true
  Genesis Plus GX/gamegear.slangp (new)  shader                (absent) -> lcd-grid
  Beetle NeoPop/ngpc.cfg                 video_shader_enable   false -> true
  Beetle NeoPop/ngpc.slangp       (new)  shader                (absent) -> lcd-grid
note  retroarch: its shaders are in its own storage, where reap can't look; its record says it unpacked build 1763607214's
```

- **Thirty lines for fifteen systems.** Fifteen presets are new. Of the fifteen overrides, plan 4 creates four on
  this screen for whole-number scaling (`gb`, `gbc`, `gamegear`, `ngpc`), which gain a line.
- **Nothing in `retroarch.cfg`,** and nothing for the other eighteen systems: no look is set for the app or for them.
- **A second `plan` lists nothing,** if checks S-b and S-e hold.
- **After you change `sat` in RetroArch's menu and save the content folder's preset:**
  `note  retroarch: Snes9x/snes.slangp was changed on the device (sat 0.95; your config gives 1); reap leaves it`.
- **After you then write `sat: 0.95` under `shaders.crt.parameters`:** that note goes, and the nine other CRT presets
  each list `sat   1 -> 0.95`.
- **On a Nova,** once its chipset has Vulkan: each `crt` line reads `(warpY 0, sat 1.1)` and the Game Boys' carry
  their numbers. Before that: the one note of decision 5, and none of these lines.
- **`reap config show`** has `shaders.crt.parameters.sat  1.1  built-in model profile rp-nova`, and
  `systems.nintendo_snes.settings.display.shader  crt  built-in defaults`.

## 7. 120 Hz

**Decision 10, answered: later, with a Nova.** The user's earlier answer: the beam-simulator recipe offered and off; 120 Hz as a default is a follow-up, in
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
| a piece of its own, after S4 and before the follow-up (chosen) | its design is written once a Nova can show check 4. This piece ships no 120 Hz name: selected on a 60 Hz panel it would only dim and flicker. Cost: an answer the user gave, "offered, off by default", is postponed by one more design |
| the last plan of this piece | the same work under this approval, designed before check 4 is seen |
| folded into the follow-up | "offered" and "on by default" arrive together |

What this piece leaves open for both: the panel's rate as something a model's profile or yours sets for the whole
handheld; what a system does with the extra frames (nothing, RetroArch's black frames, a sub-frame shader) as its own
setting beside `display.shader`; and the beam simulator's two values, anti-retention and scan direction, in the
profiles of the models whose panel they suit.

## Device checks

None is run. Each needs RetroArch installed, started once and on Vulkan; the RP5 is the device at hand. They join the
first design's A to E.

Three block a default:

| | check | what waits on it | if it fails |
|---|---|---|---|
| S-a | a three-line preset in the config folder, `#reference "<dataDir>/shaders/shaders_slang/crt/crt-gdv-mini-ultra-trinitron.slangp"` with `sat` and `warpY`, loads with the switch on; `dumpsys package` prints `dataDir`, and `retroarch.cfg`'s `bundle_assets_dst_path` is the same (the research's checks 1 and 2) | every default | the pack is pushed ("If check S-a fails") |
| S-b | the switch works by level: `video_shader_enable = "true"` in a content folder's override, with `retroarch.cfg` at false, shows the shader for that folder's games and no others; `"false"` in one stops a core's preset | the switch as the user chose it | decision 3's last column: the switch on in `retroarch.cfg` while any system has a look. A `none` under a core's look then can't be honoured, and `plan` warns of each |
| S-f | each built-in look, on a game of each of its systems: it loads and looks right. For a name of several, that it shows what its presets show loaded one after another in RetroArch's menu | that look's default | the name is corrected, or that system's default waits |

Four shape what reap says or how it compares:

| | check | shapes | if it isn't as read |
|---|---|---|---|
| S-c | `bundle_assets_extract_last_version` is 0 or 1 before the unpacking ends and the versionCode after; how long the unpacking takes on a fresh install; and what a game started from ES-DE shows when the unpacking hasn't run | the note, the wait and its length | `plan` says only that reap can't look, and `apply` asks you to open RetroArch once |
| S-d | RetroArch saves over a preset reap created (the research's check 3): Save > Content Directory Preset changes reap's file, as a `#reference` with the changed numbers; over a composed one, as a full preset with relative paths | the note for a preset changed on the device, and the compare | where it can't write, RetroArch saves beside `retroarch.cfg`, where reap's file still wins: `plan` says a preset reap made can't be changed from the menu, and how to remove it |
| S-e | a game started and left with a preset loaded leaves the preset and the override as reap wrote them | "a second `plan` lists nothing", and that playing a game doesn't make a preset look changed | the compare learns what RetroArch rewrote |
| S-g | with `video_driver = "gl"`, a `.slangp` in place does nothing and shows no error | the driver note's wording | the note says what it does |

Not covered by any check on the RP5: the Nova's nine numbers (decision 6), which wait for a Nova.

## The decisions

Answered on 2026-12-24. The first four were put to the user on cards, one at a time. At the fifth they asked for
questions to be short and plain and for small ones to be decided without asking, so 5 to 9 were settled here and 10
was asked plainly.

| | decision | answer | whose | its cost |
|---|---|---|---|---|
| 1 | the pack's presets and parameters: stored whole by `reap-scan`; names and ids stored; or read from the APK at each run | stored whole | the user's | 5.3 MB of generated data that every command loads, a new part of `reap-scan`, an `accept` each RetroArch release |
| 2 | the table of names: a `shaders:` key in the waterfall with names only; the same and a pack path as a value too; or a built-in file | in the waterfall, names only | the user's | a pack preset needs a one-line name before a system can use it; one merge rule of its own |
| 3 | the switch: at each level with `none` built in for every other system; the same with no built-in `none`; or on for the whole app | at each level, no built-in `none`. I had recommended the first | the user's | a look you remove from your config, other than one of the fifteen, stays on until you write `none`; fifteen override files; it rests on check S-b |
| 4 | a preset on the device that isn't what the config says | "leave it", with a follow-up to adopt what was set in RetroArch. I had recommended writing it back | the user's | a record of what reap wrote, for each device; a note on every `plan` while a preset differs |
| 5 | a Slang look where the driver is still OpenGL | one note | settled here | it prints on every `plan` there, which for now is three of the four target models |
| 6 | the video's numbers | the Nova's, with the pack's own built in | the user's rule | the other three models show those looks at the pack's values until someone looks; the Nova's ship unseen by reap |
| 7 | the Game Boy | `simpletex_lcd` alone | settled here | the entry isn't literally the video's two presets |
| 8 | the Game Boy Color | `pixel_aa` then `lcd3x`, as the user was shown | settled here | not where the video ended, which was `authentic_gbc` |
| 9 | when `plan` says reap can't see the shaders | on a `plan` that changes a preset | settled here | the doubt isn't restated on later runs |
| 10 | the 120 Hz recipe, offered | its own design, when a Nova is connected | the user's | "offered, off by default" waits for it |

## The review's findings, and what became of each

Each was checked against the source it cites before it was taken. None is rejected. Five of its counts weren't run
again here and are quoted on its word: the 42 and the 146 presets reap couldn't use, the 33 files with `#pragma name`,
the 546 ids declared in more than one way, and the 81 presets that set a value outside its range.

| finding | what it said | what became of it |
|---|---|---|
| 1 | 296 presets reference a `.params` file of values, which the facts had no place for; the order of several references unstated | section 1 states the order; the facts gain `values`; step 3 of the scan reads them |
| 2 | RetroArch compares a parameter's text and step too, which weren't stored | read at `shader_vulkan.cpp:2936-2949`, and so. The facts hold the whole declaration |
| 3 | the places' conditions name `retroarch.cfg`, and the switch is set in an override, so by today's rule nothing would be written | section 2: a condition is judged by the value in effect at the level; overrides off means no switch and no preset; `auto_shaders_enable` has its note |
| 4 | "fail to load" cited to a function whose result is ignored | section 1 cites `shader_vulkan.cpp` |
| 5 | decision 1 hid the 2 MB middle option and that every command loads the file; "reads an app's insides nowhere else" overstated | the card has three columns and both costs; the claim is narrowed to what is true |
| 6 | `reap-scan shaders` used the apps step's cache, a layer above it | it downloads through `reap.pack` and `reap.net` into `var/sources/` |
| 7 | `unusable` missed presets with a missing reference or texture, and those whose chain reaches one | worked out on the resolved preset |
| 8 | a config that points a built-in name at another preset keeps the built-in parameters and won't load | a tier that sets `presets` starts the name afresh; it is in decision 2's cost |
| 9 | the Game Boy's first pass does nothing; the video's Game Boy Color chapter ended elsewhere | the first read here from the shader and `shader_vulkan.cpp:3015-3018`, and so; decisions 7 and 8 |
| 10 | a range error is stricter than RetroArch, and 81 pack presets break it | no range check |
| 11 | the file-and-switch table broke for a `none` later removed, a `none` over something reap doesn't manage, and a look removed from the config | the switch is an ordinary key, judged against what the device holds where nothing below is managed, and the table is the preset's alone. The third case went to the user as decision 3's columns; they chose the one in which a removed look stays on |
| 12 | on a fresh install the wait for the unpacking never happens: the cores step has already made `retroarch.cfg` | read at `cores/sideload.py:19-23`, and so. The wait is tied to the record; S-c times it |
| 13 | composing isn't Append for a texture's lines or a shared parameter | parameters now as Append; texture lines kept, stated as reap's; S-f compares with the presets, not with Append |
| 14 | two passes with one name do fail, by `#pragma name` too; the 1,024-parameter limit | read at `slang_reflection.hpp:82-92` and `shader_vulkan.cpp:2977-2983`, and so. The facts hold `name`; the three checks are in |
| 15 | another folder's preset isn't "the game it covers" | "the games it covers" |
| 16 | decision 5 undercounted: the 8 Gen 2 models have no Vulkan until check A passes there; the note is about built-in values | both on the card and in section 5 |
| 17 | `settings.display.shader: none` would be noted for every other app and listed for a by-hand one | `none` is met by an app with no shader block; said to narrow R11's wording |
| 18 | printing "can't look" only with a change narrows the user's answer | decision 9 |
| 19 | "nothing else changes" was wrong for the fallback | the fallback says what stops applying and what it writes |
| 20 | the JSON's reference example was wrong, and `alias` was missing | corrected from the file |
| 21 | 58 MB, 9 presets, 1,089 files | corrected; 66 MB was disk blocks |
| 22 | "two" files against four | four, and each marked |
| 23 | no check covers the Nova's numbers | said under the checks and in decision 6 |
| 24 | checks that gate a default mixed with checks that word a message; S-b had no designed failure | two tables; S-b's failure is decision 3's last column |
| 25 | the compare rule too short | lines a pass lacks compare as RetroArch's defaults, an unset id as the loaded value |
| 26 | `video_driver`'s default left open | S1 reads it: `configuration.c:418-440` and `:1080-1081` |
| not covered | a look on a core with no facts, and notes naming systems the user never touched; the first game after an update; decision 10 postpones an answer | notes count a look only where the config set it; S-c; said on the card |

## Enforced by code, or convention

| | |
|---|---|
| the preset places, where the bundled shaders are, the three defaults | code: the scanner reads them and fails when its tokens move |
| every preset a name uses is in the pack and usable, and every parameter id is declared | code: validation against the shader facts, when the config loads |
| a name of several presets is one RetroArch would load | code, for the four things read from its source; check S-f for the rest |
| the built-in table is right for the stored facts | code: a test over `defaults.yaml`, `profiles.yaml` and `data/shaders/retroarch.json` |
| the shader facts are what the APK holds | code: generated only, and compared at every `reap-scan shaders scan` |
| the pack on the device is the one the facts describe | partly: the installed versionCode and RetroArch's own record. Nothing after the updater has run, and reap never lists the folder |
| a preset is rewritten only when it is the one reap last wrote and what would load differs | code: the record and the compare, with tests on both forms and on the file RetroArch saved on a Nova |
| a look is right for a screen | nothing: taste. A value tuned on one model sits in that model's profile |
| the Nova's numbers are what the video set | a person's reading of the earlier project's record of the video |
| the switch reaches a system through its override | check S-b, once |

## Not in this piece

- GLSL presets, and any shader on the `gl` driver.
- Named looks (design F), and one name extending another.
- A shader for a standalone app. WatermelonDS can load a Slang preset, by hand.
- 120 Hz in any form (section 7).
- A look for the fifteen 2D systems outside the decided fifteen. `systems.<system>.settings.display.shader` gives one.
- Adopting into the config a look, or any setting, that was set in RetroArch directly. The user asked for it as a
  follow-up (decision 4).
- A way to hand one of the fifteen systems' shaders back to RetroArch's menu altogether: `none` switches it off, and
  no value means "leave it" (the first design's D6). A preset you change there is left, which covers most of it.
- A game's own preset, and the two folders RetroArch searches after the config folder.

## Cost

- **S1:** the scanner's `#if` reading with the Android defines; four places and `bundled_shaders`; `shader_preset` and
  `keys_from: shaders` in `reap.appdata`; the stored scan accepted again, every changed default reviewed.
- **S2:** `reap-scan shaders`: its download and cache, the APK read, the preset and values readers, the parameter
  reader with includes, resolving, compare and accept; `data/shaders/retroarch.json`, about 5 MB; its loader; the test
  seam (a small made-up APK from `tests/apkbuild.py`).
- **S3:** the `shader` type; `shaders:` through `config/validate.py`, `merge.py` (its one rule) and `show.py`;
  validation against the facts; the mapping's `shader` block and its checks; the `shader_preset` format handler,
  written whole and compared by meaning; `first`-layered files in `settings/scoped.py`; a condition judged at the
  file's level; `dataDir` in `reap.device`; the wait for RetroArch's record; the record of what reap wrote, in `state.json`;
  the notes; the thirteen systems' defaults that are one preset; the Nova's `sat` and its four Game Boy values. Checks S-a to S-e
  and S-g, and those looks, on the RP5.
- **S4:** composing and its checks; the two names that are stacks, with their systems' defaults and the Nova's four
  values for them. Those looks on the RP5.
- **Docs:** settings.md, defaults.md, configuration.md, scanning.md, writing.md, devices.md, retroarch.md, spec.md,
  architecture.md.
- **Not costed:** the pushed pack, built only if S-a fails; the 120 Hz recipe.
