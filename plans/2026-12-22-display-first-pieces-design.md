# Display, the first pieces: a design view

What this is: the design of the first three pieces of the display work, for the user to decide on. The plan follows the
decisions. The pieces are screen facts for each model, each system's native size, and the plain display settings with
the two rules. Shaders and core options are later pieces with their own design views.

What is settled and not reopened here: the user's twelve answers of 2026-12-22
(`tasks/2026-12-22-display-shaders-core-options-research.md`, section 7 "The user's answers" and section 10). The
research file is "the research" below. Nothing here is built.

## The case set

Measured, not remembered. Each row says where from.

| | |
|---|---|
| target models | 4: `rp5`, `rp-nova`, `thor`, `pocket-dmg` (`src/reap/data/profiles.yaml`) |
| screens seen in device output | 4 of 5. RP5: 1, read today. Nova: 1, and Thor: 2, in the earlier project's captures of `dumpsys display` (2026-09-20 and 2026-09-19, the `DisplayDeviceInfo` lines only). Pocket DMG: none |
| what those 4 show | every one `type INTERNAL`; panel sizes 1080x1920, 960x1280, 1080x1920, 1080x1240; modes 60 only (RP5), 60 and 120 (the other three); the Thor's second is named "Screen-2" and carries `FLAG_PRESENTATION`; `installOrientation` 0, 3, 0, 0 |
| the size as held | seen for the RP5 only (`mOverrideDisplayInfo … real 1920 x 1080 … rotation 1`); the captures of the Nova and the Thor don't hold that line |
| the models file today | `format` 1: `profile`, `probed`, `labels`, `switch`, `arrangements`, all the controller's (`src/reap/appdata/controller.py`); attached to its profile as one `controller:` block, merged whole (`src/reap/config/builtin.py`, `merge.py` `ATOMIC`) |
| RetroArch systems and cores | 33 systems on 24 cores (`src/reap/data/defaults.yaml`) |
| native sizes the earlier project recorded | 25 of those 33 systems: 23 cited to the core's source, 2 to Wikipedia (`sega_game_gear`, `nintendo_64`). Not recorded, 5: `nintendo_nes`, `nintendo_famicom_disk_system`, `nintendo_super_game_boy` on Mesen-S, `nec_turbografx_cd`, `sega_saturn`. A choice and not a fact, 3: the two arcade systems and `snk_neo_geo`, where each game has its own (`retro-emulation-scripts/discovered/cores/<core>.json`, `natives`) |
| settings | 14, of 4 types: `button`, `enum`, `path`, `absolute_path` (`src/reap/data/settings.json`, `appdata/settings.py`). Every one has a built-in default, and three places in `settings/wanted.py` read any setting's value without checking it has one (lines 116, 293, 297) |
| apps that could take a display setting by file | 4: RetroArch, Dolphin, PPSSPP, Flycast (the research, section 5) |
| apps that take one by hand | 4 with a route per setting (ARMSX2, hakuX, melonDS, WatermelonDS), 2 whose whole mapping is by hand (DuckStation, NetherSX2) |
| chipset families, and built-in chipset profiles | 2 families (`snapdragon_865`, `snapdragon_8_gen_2`); 0 profiles (`profiles.yaml` holds the four model profiles only) |
| a mapping line for an enum setting | must give the app's value for every value of the setting (`appdata/mapping.py:526-527`) |

## Pieces

```
 a device you hold ── reap-scan models probe --screen ──► data/models/<profile>.json   screen: the model's screens
 a core's source ──── a maintainer, citing the line ────► data/cores/<core>.yaml       native: the size it draws each system at
 an app's source ──── a maintainer, citing the line ────► data/apps/<app>.yaml         native_height, and a route per display setting
                                                                 │
 data/settings.json   display.* settings, a number type, derived values ─┐
 data/defaults.yaml   their defaults                                     ├─► waterfall ─► the settings in effect
 data/profiles.yaml   two chipset profiles (new), four model profiles    ┘        │
                                                                                  ▼
                                    reap.settings: a rule turns a derived value into a plain one,
                                    for one app or one system, from the screen and the native size
                                                                                  │
                                              the route and encoder write it, as for any setting
```

1. **Screen facts** (`reap.scan.models`, `reap.appdata`): the probe reads the screens with no presses; the models
   file takes a second block; a profile carries it as `screen:`.
2. **Native sizes** (`data/cores/<core>.yaml`, new; `data/apps/<app>.yaml`): written by hand, each with the line it
   was read from.
3. **The settings list** (`reap.appdata.settings`): five `display.*` settings; a `number` type; a `derived` field.
4. **The rules** (`reap.settings`, a new module): two named handlers, as encoders are named handlers.
5. **Mappings:** a line per setting in RetroArch's, Dolphin's, PPSSPP's and Flycast's; a by-hand line in the four
   apps that take settings by hand.
6. **Profiles:** the first two built-in chipset profiles.
7. **Docs:** settings.md, defaults.md, devices.md, scanning.md, writing.md, configuration.md, spec.md.

## 1. Screen facts

### What the probe does

```
reap-scan models probe --screen
  1 identity   as today: getprop, the profile whose match fits
  2 screens    adb shell dumpsys display
               each `DisplayDeviceInfo{"<name>": … <W> x <H>, … supportedModes [{… fps=<rate> …}, …] … type <T> …}`
               each logical display's `mOverrideDisplayInfo=DisplayInfo{"<name>", displayId <n> … real <W> x <H> … rotation <r>`
               joined by name; in displayId order
  3 write      var/probes/<profile>-<date>/facts.json and raw/dumpsys-display.txt
  4 compare    against data/models/<profile>.json: New, Gone, Changed
reap-scan models accept <profile>     as today
```

- **`--screen` presses nothing,** as `--slots l2,r2` presses two: the controller facts come from the stored file. A
  full `probe` reads the screens as well.
- **Refused, not guessed:** a display whose modes differ in size, a logical display with no device of its name, or
  a `DisplayDeviceInfo` line that doesn't parse, stops the probe with the raw output kept, as a bad pad does today.
  None of the four screens seen does any of these.
- **The size as held is whatever the device is showing when it's read.** The probe prints it and `accept` is the
  review. A handheld whose launcher runs upright would read upright.

### The models file, proposed (`data/models/thor.json`)

Built from the Thor's capture. The two `held` sizes are the earlier probe's and unconfirmed: no capture holds them.
The controller block is today's file, moved.

```json
{
  "format": 2,
  "profile": "thor",
  "controller": {
    "probed": {"model": "AYN Thor", "fingerprint": "imported", "android": 13, "date": "2026-09-19"},
    "labels": "nintendo",
    "switch": {"table": "system", "key": "flip_button_layout", "values": {"xbox": "1", "retro": "0"}},
    "arrangements": {"xbox": {"…": "…"}, "retro": {"…": "…"}}
  },
  "screen": {
    "probed": {"model": "AYN Thor", "fingerprint": "…", "android": 13, "date": "…"},
    "screens": [
      {"name": "Built-in Screen", "held": [1920, 1080], "panel": [1080, 1920], "rates": [60, 120]},
      {"name": "Screen-2", "held": [1240, 1080], "panel": [1080, 1240], "rates": [60, 120], "presentation": true}
    ]
  }
}
```

| field | holds | checked |
|---|---|---|
| `format` | `2`. A file in format 1 is refused, with a message to accept it again | exact |
| `controller` | today's four fields, unchanged, or `null` | as today |
| `screen` | `null` until a device has been read | |
| `screen.probed` | as the controller's: model, build fingerprint, Android version, date | as today |
| `screen.screens` | one entry for each display, in Android's display order; the first is the one apps open on | at least one |
| `name` | Android's name for it | text |
| `held` | width and height as the handheld is held | two whole numbers |
| `panel` | width and height of the panel's modes | two whole numbers; the same two as `held`, in either order |
| `rates` | each mode's rate, rounded to two places, ascending | at least one |
| `presentation` | `true` where Android flags the display for presentations, as the Thor's second; left out otherwise | |

Not stored: density and dpi (the RP5's dpi gives a 6.9" panel for a 5.5" one), HDR types, brightness, Android's
`uniqueId` (not known to be the same on two units).

### In a config

A model profile carries `screen:` as it carries `controller:`: attached from the models file, merged whole, one row in
`reap config show` (`screen  1920x1080 at 60; 1240x1080 at 60, 120`). A profile of your own may hold one, for a model
reap has no file for. A device with no `screen:` gets no derived value worked out (section 4).

**Read at each run: nothing, in these pieces.** Decision 1's read of whether the rate is pinned belongs to the 120 Hz
recipe, which is the shader piece.

## 2. Native sizes

A native size is the size one core, or one app, draws a system at: what RetroArch scales in whole steps. It is the
core's, not the console's. The PokeMini core draws 384x256 (the console's 96x64 four times), so on the Nova it fits 3
times, not 13.

### `data/cores/<core>.yaml`, new (`gambatte.yaml`)

```yaml
# gambatte's mapping (docs/topics/scanning.md#cores).
native:
  nintendo_game_boy:       {size: [160, 144], shape: "10:9", at: "libgambatte/libretro/libretro.cpp:117,119"}
  nintendo_game_boy_color: {size: [160, 144], shape: "10:9", at: "libgambatte/libretro/libretro.cpp:117,119"}
```

| field | holds | checked |
|---|---|---|
| `native.<system>` | one entry for each system the core runs by default; none for a system whose games each have their own size | the system's `core` in `defaults.yaml` is this core |
| `size` | width and height, in pixels, as the core reports them at its default options | two whole numbers |
| `shape` | the picture's width to its height as shown, `W:H` | two whole numbers |
| `at` | the file and line of the core's source it was read from, at the commit in the core's stored facts | text; required |

The lines in the example are the earlier project's, at an earlier commit of Gambatte; each is read again at the stored
commit when the file is written.

- **Why a hand-written file and not the scanner:** each core computes its geometry its own way (a constant, a macro,
  a product of two). The stored facts are what code reads the same way from every core; this is a maintainer reading
  one line, which is what a mapping is for. The per-core mapping the user chose in decision 11 is this file; it
  arrives here holding `native` only.
- **Nothing re-checks it on a new commit.** A core that changes its geometry changes `at`'s line silently. The same
  gap as the backlog's line on `reap-scan cores` having no `--reviewed`.
- **Arcade and Neo Geo get none,** so the rule has nothing to work from and whole-number scaling stays off for them.

### An app's `native_height` (`data/apps/flycast.yaml`)

```yaml
native_height: {value: 480, at: "core/ui/settings_video.cpp:155-162"}
```

One number for each app with a `display.resolution_scale` or `display.integer_scale` line: what its "1x" is.
PPSSPP 272, Dolphin 528, Flycast 480. Flycast's is read (its sizes are multiples of 480, `core/ui/settings_video.cpp:155-162`
at `v2.7`); PPSSPP's and Dolphin's are to be cited in the plan.

## 3. The settings

### `settings.json`, the lines added

```json
  "display.aspect": {"type": "enum", "values": ["core", "4:3", "16:9", "stretch"]},
  "display.integer_scale": {"type": "enum", "values": ["never", "always", "when_close"], "derived": {"when_close": "integer_fit"}},
  "display.filter": {"type": "enum", "values": ["nearest", "bilinear"]},
  "display.backend": {"type": "enum", "values": ["opengl", "vulkan"]},
  "display.resolution_scale": {"type": "enum", "values": ["fit", 1, 2, 3, 4, 5, 6, 7, 8], "derived": {"fit": "resolution_fit"}},
  "display.resolution_scale_max": {"type": "number", "min": 1, "max": 8, "whole": true},
  "display.fit_share": {"type": "number", "min": 0.5, "max": 1}
```

`display.shader` comes with the shader piece.

- **`derived`** (new): a value of an enum setting that a named rule turns into one of the setting's other values, for
  one app or one system on one device. A mapping line gives no app value for it, since it never reaches an encoder.
  The rules are a closed list in code with one handler each, as encoders are.
- **`number`** (new type): a number between `min` and `max`, whole where `whole` is true.
- **Whole-number scaling is a policy, not a switch:** never, always, or when it costs little. So none of these five
  is a plain switch, and the `bool` type of decision 4 has no setting to serve yet (decision 3 below).

### Their defaults

| setting | built-in default | chipset profiles | why |
|---|---|---|---|
| `display.aspect` | `core` | | RetroArch's and Dolphin's own |
| `display.integer_scale` | `when_close` | | decision 7 |
| `display.fit_share` | `0.93` | | decision 7; a model profile may change it |
| `display.filter` | none | | bilinear is PPSSPP's and Flycast's own for a 3D picture; nearest is RetroArch's. No one value is right for every app |
| `display.backend` | none | `apps.retroarch`: `vulkan` on both | decision 5 |
| `display.resolution_scale` | none | `fit` on both | decision 9: a device with no known chipset keeps each app's own |
| `display.resolution_scale_max` | none | 865: `2`, with `apps.dolphin` and `apps.armsx2` at `1`. 8 Gen 2: `4`, with `apps.armsx2` at `2` | decision 9; unmeasured |

**A setting with no default isn't managed** until some tier gives it a value: no key is written, no instruction is
listed, and no "no key for it" note is printed. `reap.config.settings.effective` already leaves such a setting out;
the three reads in `wanted.py`, and its notes for a setting an app has no route for, are what change.

### The two chipset profiles (`profiles.yaml`, added)

```yaml
  - name: snapdragon-865
    match: {chipset: snapdragon_865}
    settings: {display: {resolution_scale: fit, resolution_scale_max: 2}}
    apps:
      retroarch: {settings: {display: {backend: vulkan}}}
      dolphin: {settings: {display: {resolution_scale_max: 1}}}
      armsx2: {settings: {display: {resolution_scale_max: 1}}}
  - name: snapdragon-8-gen-2
    match: {chipset: snapdragon_8_gen_2}
    settings: {display: {resolution_scale: fit, resolution_scale_max: 4}}
    apps:
      retroarch: {settings: {display: {backend: vulkan}}}
      armsx2: {settings: {display: {resolution_scale_max: 2}}}
```

## 4. The rules

A rule is a function of the setting's derived value, the device's first screen, a native size and the other settings
in effect. It gives one of the setting's plain values and a sentence saying why.

- **`integer_fit`:** the largest picture that fits the screen at the native shape is `f` times the native size. With
  `n` the whole part of `f`: `always` when `n / f` is at least `display.fit_share`, else `never`.
- **`resolution_fit`:** the smallest whole `n` whose `n × native height` is at least `display.fit_share` of the
  screen's height; then the smaller of `n` and `display.resolution_scale_max`.

One number serves both: how much of the screen counts as filling it.

### What they give, at 0.93

Whole-number scaling, by the sizes the earlier project cited:

| system | 1920x1080 (RP5, Thor top) | 1280x960 (Nova) | 1240x1080 (Pocket DMG) |
|---|---|---|---|
| Game Boy, GBC, Game Gear | 7x, 93.3%: on | 6x, 90.0%: off | 7x, 93.3%: on |
| Neo Geo Pocket | 7x, 98.5%: on | 6x, 95.0%: on | 7x, 98.5%: on |
| Lynx | 10x, 94.4%: on | 8x, 100%: on | 7x, 90.3%: off |
| GBA | 6x, 88.9%: off | 5x, 93.8%: on | 5x, 96.8%: on |
| Pokémon Mini (384x256) | 4x, 94.8%: on | 3x, 90.0%: off | 3x, 92.9%: off |
| Master System, SG-1000 | 5x, 88.9%: off | 5x, 100%: on | 4x, 82.6%: off |
| SNES, Genesis, 32X, Neo Geo CD, 5200 (224 lines) | 4x, 83.0%: off | 4x, 93.3%: on | 4x, 96.3%: on |
| N64, Jaguar, 2600 (240 lines) | 4x, 88.9%: off | 4x, 100%: on | 3x, 77.4%: off |
| PC Engine, Virtual Boy, C64 | off | off | off (C64 and Virtual Boy at 92.9%) |

Two sit on the line: the Game Boy on 1080 lines and the 224-line consoles on the Nova, both 93.3%. A share of 0.94
turns both off.

Resolution scale:

| app (its 1x) | RP5, ceiling 2 | Nova, ceiling 4 | Thor and DMG, ceiling 4 |
|---|---|---|---|
| PPSSPP (272) | fit 4, so 2 | 4 | 4 |
| Dolphin (528) | fit 2, ceiling 1, so 1 | 2 | 2 |
| Flycast (480) | fit 3, so 2 | 2 (960 exactly) | 3 |

### Where a rule runs, and what you see

- **In `reap.settings`,** before the routes: each app's values in effect are worked out as today, then each derived
  value among them is replaced by its plain one. For RetroArch that happens once for the app and once for each
  enabled system, with the system's native size from its core's file.
- **RetroArch itself has no native size,** so `when_close` gives `never` in `retroarch.cfg`, and each enabled
  system the rule turns on gets `video_scale_integer = "true"` in its own override file (`Gambatte/gb.cfg`), by the
  mechanism that writes `systems.<system>.settings` today. A system you set yourself is yours.
- **`plan`** lists the key as any other, and one note for each value a rule gave: `retroarch (systems.nintendo_snes)
  display.integer_scale: when_close gives always: 4x is 93.3% of the screen`.
- **`reap config show`** shows the policy, the share and the ceiling with their tiers. It doesn't show what a rule
  gives: that depends on the system.
- **No facts, no rule:** without `screen:` or without a native size, the note says which is missing and the setting
  isn't written for that app or system.

## 5. The mapping lines

Every key is in the stored scans. Each app value below is from the app's source at the commit its mapping was
reviewed at, or from the research.

```yaml
# retroarch.yaml
  display.aspect:        {route: file, file: retroarch.cfg, key: aspect_ratio_index, encoder: text, values: {core: "22", "4:3": "0", "16:9": "1", stretch: "24"}}
  display.integer_scale: {route: file, file: retroarch.cfg, key: video_scale_integer, encoder: text, values: {never: "false", always: "true"}}
  display.filter:        {route: file, file: retroarch.cfg, key: video_smooth, encoder: text, values: {nearest: "false", bilinear: "true"}}
  display.backend:       {route: file, file: retroarch.cfg, key: video_driver, encoder: text, values: {opengl: gl, vulkan: vulkan}}

# dolphin.yaml
  display.aspect:           {route: file, file: GFX.ini, key: [Settings, AspectRatio], encoder: text, values: {core: "0", "4:3": "2", "16:9": "1", stretch: "3"}}
  display.backend:          {route: file, file: Dolphin.ini, key: [Core, GFXBackend], encoder: text, values: {opengl: OGL, vulkan: Vulkan}}
  display.resolution_scale: {route: file, file: GFX.ini, key: [Settings, InternalResolution], encoder: text, values: {1: "1", 2: "2", 3: "3", 4: "4", 5: "5", 6: "6", 7: "7", 8: "8"}}

# ppsspp.yaml
  display.aspect:           {route: file, file: ppsspp.ini, key: [DisplayLayout.Landscape, DisplayStretch], encoder: text, values: {core: "False", stretch: "True"}, unsupported: ["4:3", "16:9"]}
  display.integer_scale:    {route: file, file: ppsspp.ini, key: [DisplayLayout.Landscape, DisplayIntegerScale], encoder: text, values: {never: "False", always: "True"}}
  display.filter:           {route: file, file: ppsspp.ini, key: [DisplayLayout.Landscape, BufferFiltering], encoder: text, values: {bilinear: "1", nearest: "2"}}
  display.backend:          {route: file, file: ppsspp.ini, key: [Graphics, GraphicsBackend], encoder: text, values: {opengl: "0 (OPENGL)", vulkan: "3 (VULKAN)"}}
  display.resolution_scale: {route: file, file: ppsspp.ini, key: [Graphics, InternalResolution], encoder: text, values: {1: "1", 2: "2", 3: "3", 4: "4", 5: "5", 6: "6", 7: "7", 8: "8"}}

# flycast.yaml
  display.integer_scale:    {route: file, file: emu.cfg, key: [config, rend.IntegerScale], encoder: text, values: {never: "no", always: "yes"}}
  display.filter:           {route: file, file: emu.cfg, key: [config, rend.LinearInterpolation], encoder: text, values: {nearest: "no", bilinear: "yes"}}
  display.backend:          {route: file, file: emu.cfg, key: [config, pvr.rend], encoder: text, values: {opengl: "0", vulkan: "4"}}
  display.resolution_scale: {route: file, file: emu.cfg, key: [config, rend.Resolution], encoder: text, values: {1: "480", 2: "960", 3: "1440", 4: "1920", 5: "2400", 6: "2880", 7: "3360", 8: "3840"}}
```

Where each value comes from:

| app | values | source |
|---|---|---|
| RetroArch | the aspect indexes, the driver names | the research, section 2 |
| Dolphin | `AspectRatio` 0 to 3; `OGL`, `Vulkan`; `InternalResolution` 1 to 12, with 0 its own "fit the window" | `Source/Core/VideoCommon/VideoConfig.h:20-31`; `VideoBackends/OGL/VideoBackend.h:24`, `Vulkan/VideoBackend.h:22`; `Core/Config/GraphicsSettings.cpp:91-92`, at `2609b` |
| PPSSPP | `BufferFiltering` 1 linear, 2 nearest; `InternalResolution` 0 "Auto (1:1)", 1 to 10; on Android its own default is 2 when the screen's long side is 1000 or more. It writes its backend as the number and the name, `3 (VULKAN)`: the stored key's `written_as` says so, and the settings step applies no `written_as` today, so the line gives the whole form | `Core/ConfigValues.h:137-140`; `Core/Config.cpp:939`, `:610-619`, at `v2.0.2`; `ppsspp.scan.json`, `Graphics/GraphicsBackend` |
| Flycast | `rend.Resolution` is 480 times one of 0.5, 1, 1.5, 2, 2.5, 3, 4, 4.5, 5, 6, 7, 8, 9; a boolean reads as true for `yes`, `true`, `on` or `1` | `core/ui/settings_video.cpp:155-162`; `core/cfg/ini.cpp:57-66`, at `v2.7` |

- **All 16 keys are in the stored scans** (checked by script against each `<app>.scan.json`). Six have no stored
  default (`aspect_ratio_index`, `video_smooth`, `video_driver`, Dolphin's `GFXBackend`, PPSSPP's `GraphicsBackend` and
  `InternalResolution`), so where a file doesn't hold one yet, `plan` lists it as a change once.
- **`unsupported`** (new, on a route): the setting's values the app can't take. `check_mapping` then wants every
  value to be in `values`, in `unsupported`, or derived, so a forgotten one is still an error. For one of them `plan`
  notes `ppsspp display.aspect: it has no 4:3` and writes nothing.
- **No line:** RetroArch's `display.resolution_scale` (a core's option, the core-options piece); Dolphin's
  `display.integer_scale` and `display.filter` (it has no whole-number key, and its resampling has no nearest);
  Flycast's `display.aspect` (its widescreen keys are hacks, not a shape).
- **By hand:** ARMSX2, hakuX, melonDS and WatermelonDS get a `by_hand` line for each setting the app has, with where
  it is in the app; the wording is read from each app's own labels in the plan. DuckStation and NetherSX2 list every
  managed setting once, as they do today.
- **PPSSPP's portrait layout** has the same keys under `DisplayLayout.Portrait`. Not written: the handhelds are held
  one way.

## Decisions for you

Each with the option I think is the better design, and what it costs.

1. **The models file: two blocks, or one more field?** Proposed above: `controller` and `screen`, each with its own
   `probed`, so the file reads as the profile does. It rewrites the four stored files and the loader. The other way
   adds `screen` beside today's fields and leaves them alone: less change, but the top-level `probed` then describes
   the controller only, with nothing saying so. I recommend the two blocks.
2. **Where a native size lives.** Proposed: with the core or app that draws it, hand-written and cited. The other
   ways: one table by system, which is simpler and wrong for a core that draws its system larger (PokeMini), or a
   scanner per core, which is 24 readers for one fact each. I recommend the per-core file.
3. **The `bool` type: now, or with its first setting?** With whole-number scaling a three-way policy, no setting in
   these pieces is a switch, and each mapping line already carries the app's own word for true and false. I recommend
   building `bool`, and each app's spelling of it, with the first setting that is a switch (the 120 Hz recipe, in the
   shader piece). The raw-key spelling it would also fix stays on the backlog until then.
4. **Derived values as a field of the settings list.** Proposed: `derived` names the rule, and the rules are a closed
   list in code. The other way is two special cases in the settings step. I recommend the field: the shader piece's
   choice of preset by driver is likely a third.
5. **One share for both rules.** Proposed: `display.fit_share`. The other way is a share for scaling and an exact
   cover for resolution, which gives Dolphin 3x on a 1080-line panel for the sake of 24 lines. I recommend one.
6. **A setting with no default.** Proposed: it isn't managed until a tier sets it. The other way is a value such as
   `leave` in each enum. I recommend no default: it is what `effective` already means, and `leave` would be a value
   from another point of view than the setting's others.
7. **A route that takes only some values.** Proposed: `unsupported` on the line. The other way is no line for that
   app, which loses PPSSPP's stretch. I recommend `unsupported`.
8. **The names:** `when_close`, `fit`, `display.fit_share`, `display.resolution_scale_max`, `native`, `native_height`,
   `held`, `panel`. Yours to change.
9. **The share: 0.93, or 0.94?** Two cases sit at 93.3%: the Game Boy on 1080 lines, and the 224-line consoles on the
   Nova. 0.93 turns both on. I can't tell which looks better without a device; 0.93 stands from decision 7 unless you
   say otherwise.

## Enforced by code, or convention

| | |
|---|---|
| a models file's shape, and a profile's `screen:` block | code: loaded and validated as `controller:` is |
| a `screen:` matches the device in hand | nothing: no run reads the screen. A wrong file gives wrong scaling, which `plan` shows as the keys it would write |
| a native size is right | convention: `at` cites the line; nothing re-reads it |
| every system on a core has a native size, or is one the core gives none | code: a test over the shipped cores, with the three per-game systems listed in it |
| a mapping covers every value of an enum | code: `check_mapping`, with `unsupported` and `derived` counted |
| a rule's name in `settings.json` exists | code: a test that each name has one handler, as for encoders |
| adding a setting needs no code | code: the existing structural test. A new rule or type is code, as a new encoder is |
| the ceilings suit each chipset | nothing: unmeasured. defaults.md says so |

## Not in this plan

- Shaders, core options, `systems.<system>.options`, the per-core mapping's lines for a setting, the `bool` type: the
  later pieces.
- The Thor's second screen. The rules use the first screen. What an app does with the second is unread.
- A device with a screen attached to its video output.
- Reading the screen at a run.
- 120 Hz.

## Cost

- **A schema bump:** the models file to format 2, the four stored files rewritten by `accept`.
- **Device time:** `probe --screen` on each of the four models, seconds each. The RP5 is connected; the other three
  wait until each is at hand, and until then their profiles have no `screen:` and no rule runs on them.
- **Hand work:** 30 native sizes with their lines: 25 to carry over and read again at each core's stored commit (2 of
  them, Game Gear and N64, need a source line in place of Wikipedia), and 5 to read for the first time (NES, Famicom
  Disk System, Super Game Boy, TurboGrafx-CD, Saturn). And two apps' `native_height`.
- **Code:** the probe's display parser and `--screen`; the models schema; `number` and `derived` in the settings
  list; the rules module; `unsupported` in the mapping; unmanaged settings in `wanted.py`. `src/reap/settings/` is
  being changed by the system-files thread, so this plan waits for that to merge.
- **Docs:** seven files.
