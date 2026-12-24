# Display, the first pieces: a design view

What this is: the design of the first display work, for the user to approve. It was written on 2026-12-22, reviewed by
a thread that saw none of the conversation behind it (`tasks/2026-12-22-display-design-review.md` on branch
`claude/display-design-review-d615d1`, "the review"), and revised here to the review's findings and the user's answers
to them. **The user approved this revision on 2026-12-23 07:52 CST.** The four plans are written from it. Nothing is built.

What is settled and not reopened: the user's twelve answers to the research
(`tasks/2026-12-22-display-shaders-core-options-research.md`, "the research", section 7 and section 10), their nine
answers to this view's first form, and their thirteen after the review. The twenty-two given here are listed under "The user's
decisions", with the ones a later answer changed marked.

One design view, four plans, each on its own branch (the user, R10):

| plan | what | touches the settings code | can start |
|---|---|---|---|
| 1 | screen facts for each model | no | once this design is approved |
| 2 | native sizes, read by the core scanner and three app scanners | no | the same |
| 3 | ARMSX2's and hakuX's scanners extended to their display settings | no | the same, after a read of each app's source |
| 4 | the settings, the rules, the mapping lines, the chipset profiles, the change to which value wins | yes | after plans 1 to 3 and the system-files merge |

## The case set

Measured, not remembered. Each row says where from.

| | |
|---|---|
| target models | 4: `rp5`, `rp-nova`, `thor`, `pocket-dmg` (`src/reap/data/profiles.yaml`) |
| screens seen in device output | 4 of 5. RP5: 1, read 2026-12-22. Nova: 1, and Thor: 2, in the earlier project's captures of `dumpsys display` (2026-09-20 and 2026-09-19, the `DisplayDeviceInfo` lines only). Pocket DMG: none |
| what those 4 show | every one `type INTERNAL`; panel sizes 1080x1920, 960x1280, 1080x1920, 1080x1240; modes 60 only (RP5), 60 and 120 (the other three); the Thor's second is named "Screen-2" and carries `FLAG_PRESENTATION`; `installOrientation` 0, 3, 0, 0 |
| the size as held | seen for the RP5 only: `mOverrideDisplayInfo … real 1920 x 1080 … rotation 1 … app 1920 x 972`. The captures of the Nova and the Thor don't hold that line |
| the models file today | `format` 1: `profile`, `probed`, `labels`, `switch`, `arrangements`, all the controller's (`src/reap/appdata/controller.py`); attached to its profile as one `controller:` block, merged whole (`config/builtin.py:31-41`, `merge.py:14`). `accept` copies a probe session and refuses a profile with none (`scan/cli.py:356-379`) |
| RetroArch systems and cores | 33 systems on 24 cores (`src/reap/data/defaults.yaml`) |
| what each core reports, by the review's reading of each core's source at its stored commit | a size and a shape for 27 of the 33 systems; the Saturn, Neo Geo and the two arcade systems per game; the Jaguar 320x240 but for 15 titles. 13 of the 25 the earlier project had a size for report another size or shape than this view first assumed (the review, appendix). I checked five of its rows against source (the Game Gear, the Master System, the Genesis, the PC Engine, the N64) and they hold |
| what RetroArch scales in whole steps | the frame the core hands it, the reported base size only when there is none; the width is the height times the aspect, rounded (`gfx/video_driver.c:2432-2457` at `v1.22.2`) |
| how the standalone apps step | Flycast in multiples of `rend.Resolution`, dividing when none fits (`core/rend/transform_matrix.cpp:369-390` at `v2.7`); PPSSPP in multiples of 480 times `InternalResolution`, by width (`GPU/Common/PresentationCommon.cpp:190-211` at `v2.0.2`). Neither steps in multiples of the console's 1x |
| settings | 14, of 4 types: `button`, `enum`, `path`, `absolute_path` (`data/settings.json`, `appdata/settings.py:13`). Every one has a built-in default, and built-in data without one is refused (`config/validate.py:397-403`) |
| which value wins today | system, then core, then app, then `settings:`, picked from the merged result whatever tier each came from (`config/settings.py:23-44`). No built-in tier sets an `apps.<app>.settings` value today |
| when a core's or a system's file is managed today | when the config sets that core's or system's own settings, or the file is there (`settings/scoped.py:218`, `:232-233`; impl-09's decision 4) |
| a setting an app has no route for | one note each on every `plan`, `<app> <setting>: no key for it`; an app that routes no hotkey gets one note for all of them (`settings/wanted.py:175-202`) |
| apps that could take a display setting by file | 4: RetroArch, Dolphin, PPSSPP, Flycast |
| display keys in the by-hand apps' stored scans | melonDS 3 and WatermelonDS 4, each with a label and values; hakuX 3 with no label and no values; ARMSX2 none |
| chipset families, and built-in chipset profiles | 2 families (`snapdragon_865`, `snapdragon_8_gen_2`); 0 profiles |

## Pieces

```
 a device you hold ── reap-scan models probe --screen ──► data/models/<profile>.json     screen: the model's screens
 a core's source ──── reap-scan cores ──────────────────► data/cores/<core>.scan.json    native: what it draws each system at
 an app's source ──── reap-scan apps ───────────────────► data/apps/<app>.scan.json      native: its 1x size
 a maintainer ────────────────────────────────────────► data/apps/<app>.yaml           a route per display setting
                                                                 │
 data/settings.json   display.* settings; bool, number; derived values; rule inputs ─┐
 data/defaults.yaml   their defaults                                                 ├─► waterfall ─► the settings in effect:
 data/profiles.yaml   two chipset profiles (new), four model profiles                ┘    yours before a built-in one
                                                                                          │
                                    reap.settings: a rule turns a derived value into a plain one,
                                    for one app or one system, from the screen and the native size
                                                                                          │
                                              the route and encoder write it, as for any setting
```

Nothing a person types into a data file states a fact about an app or a core: sizes come from scanners, and what an
app can't take and how it spells true and false are worked out from its stored scan (the user, R1 and R4).

## 1. Screen facts (plan 1)

### What the probe does

```
reap-scan models probe --screen
  1 identity   as today: getprop, the profile whose match fits
  2 screens    adb shell dumpsys display
               each DisplayDeviceInfo line: its name, its panel size, every mode's rate, its type and flags
               each logical display's mOverrideDisplayInfo: its name, its displayId, real <W> x <H>, rotation
               joined by name; in displayId order
  3 write      var/probes/<profile>-<date>/facts.json and raw/dumpsys-display.txt
  4 compare    against data/models/<profile>.json: New, Gone, Changed
reap-scan models accept <profile>     as today
```

- **`--screen` presses nothing,** as `--slots l2,r2` presses two: the controller facts come from the stored file. A
  full `probe` reads the screens as well.
- **The parser is tested on the three real outputs:** the RP5's whole dump and the earlier project's two captures, kept
  as test data. The lines aren't regular enough to describe by a pattern here: a mode list holds another list inside
  it, and the RP5 writes `displayId 0"` with a stray quote.
- **Refused, not guessed:** a display whose modes differ in size, a logical display with no device of its name, or a
  line that doesn't parse, stops the probe with the raw output kept. None of the four screens seen does any of these.
- **A rate is stored rounded to two places,** and as a whole number where that is one: `60.000004` is `60`,
  `120.00001` is `120`, `59.94` stays.
- **The size as held is whatever the device is showing when it's read.** The probe prints it and `accept` is the
  review.

### The models file, proposed (`data/models/thor.json`)

Built from the Thor's capture. The two `held` sizes are the earlier probe's and unconfirmed: no capture holds them.

```json
{
  "format": 1,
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
| `format` | `1`, as today. No format number is bumped before reap's first release (the user, D1) | exact |
| `controller` | today's four fields, unchanged, or `null` | as today |
| `screen` | `null` until a device has been read | |
| `screen.probed` | as the controller's: model, build fingerprint, Android version, date | as today |
| `screen.screens` | one entry for each display, in Android's display order; the first is the one apps open on | at least one |
| `name` | Android's name for it | text |
| `held` | width and height as the handheld is held | two whole numbers |
| `panel` | width and height of the panel's modes | two whole numbers; the same two as `held`, in either order |
| `rates` | each mode's rate, ascending | at least one |
| `presentation` | `true` where Android flags the display for presentations, as the Thor's second; left out otherwise | |

- **The four stored files change shape in the commit that changes the loader,** written once by the plan with the new
  dump function: the RP5's with its screen, from a probe session; the Nova's, the Thor's and the Pocket DMG's with
  `"screen": null`, since `accept` needs a session and those three aren't at hand. Each gets its screen when its
  device is next connected.
- **Not stored:** density and dpi (the RP5's dpi gives a 6.9" panel for a 5.5" one), HDR types, brightness, Android's
  `uniqueId`.

### In a config

A model profile carries `screen:` as it carries `controller:`: attached from the models file, merged whole, one row in
`reap config show`. A profile of your own may hold one, for a model reap has no file for.

**A device with no `screen:` gets one note,** as one with no controller facts does: `no screen facts for this model:
nothing that depends on the screen is worked out`. Not one for each system.

**Read at each run: nothing, in these plans.** The read of whether the rate is pinned belongs to the 120 Hz recipe.

## 2. Native sizes (plan 2)

A native size is what a core hands RetroArch while a game runs, with every option at its default: the frame's width
and height, and the aspect the core reports with it. That is what RetroArch scales in whole steps. It is the core's,
not the console's: the PokeMini core draws 384x256, the console's 96x64 four times; the N64 core 640x480.

### A core's stored facts, proposed (`data/cores/genesis_plus_gx.scan.json`, generated)

```json
{
  "format": 1,
  "core": "genesis_plus_gx",
  "source": {"repository": "https://github.com/libretro/Genesis-Plus-GX.git", "branch": "master", "commit": "f27655b592ef43f317272d79883bcaa10d3ac8ad"},
  "library_name": "Genesis Plus GX",
  "native": {
    "sega_cd": {"size": [320, 224], "aspect": 1.306},
    "sega_game_gear": {"size": [160, 144], "aspect": 1.333},
    "sega_genesis": {"size": [320, 224], "aspect": 1.306},
    "sega_master_system": {"size": [256, 192], "aspect": 1.524},
    "sega_sg_1000": {"size": [256, 192], "aspect": 1.524}
  },
  "options": null
}
```

| field | holds |
|---|---|
| `native.<system>` | one entry for each of reap's systems the core's `Spec` names, whichever core a config runs the system on |
| `size` | the frame's width and height while a game runs |
| `aspect` | the aspect the core reports with it, to three places |
| `native.<system>: null` | the core gives this system no one size: each game has its own (the arcade systems, Neo Geo, the Saturn) |

- **Read by `reap-scan cores`,** which is one reader for every core, driven by each core's `Spec`
  (`src/reap/scan/cores.py`). A `Spec` gains, for each system, how its numbers are found:
  - a file and a pattern, where the core spells the number out (`#define MEDNAFEN_CORE_GEOMETRY_BASE_W 256`);
  - or the value itself with the lines it rests on, each a file and a pattern that must still match, where the core
    works it out as it runs. Genesis Plus GX's aspects come from a formula over the dot clock
    (`libretro/libretro.c:1244-1269`): the `Spec` states 1.306 and pins the formula's line and the clock's.
- **A scan reports it as it reports `library_name`:** a number that reads differently is Changed, with the file and
  line; a pinned line that no longer matches is a scanner problem naming it. So a core that changes its geometry is
  seen at the next `reap-scan cores scan`, which nothing hand-written would give.
- **What stays a person's judgement is in the `Spec`, which is code under review,** not in a data file: which of two
  sizes is the running one (five cores report one size at load and another while a game runs), and the stated values
  for the cores that compute.
- **`null` is how the settings step learns a system has no size on purpose:** it then turns whole-number scaling off
  for that system and says nothing.

### An app's stored scan gains the same (`flycast.scan.json`)

```json
  "native": {"size": [640, 480], "aspect": 1.333},
```

Read by the app's own scanner from a named file. Flycast's sizes are multiples of 480
(`core/ui/settings_video.cpp:155-162` at `v2.7`). PPSSPP's 480x272 and Dolphin's 640x528 are read and cited in plan
2; neither is cited here. An app with no one size (a DS app draws two screens, laid out as you choose) has `null`.

## 3. ARMSX2's and hakuX's scanners (plan 3)

The user chose to extend both now (R7), so that every app with a stored scan gets its display lines and ARMSX2 its
ceilings from the start. What plan 4 needs from each, and what is known today:

| app | what its scan holds today | what plan 4 needs |
|---|---|---|
| ARMSX2 3.0.5 | no display key. Its settings are one JSON value, `config.global`, in private preferences; `Settings.kt` pushes 252 section and key pairs from it into the INI at each game start (`tasks/2026-12-22-armsx2-research.md:26-34`, `:62-64`) | each display setting's name, its label and screen in the app, its values; and the app's 1x size, or `null` if a PS2 game has no one size |
| hakuX 1.3.0 | `aspect_ratio`, `render_scale`, `upscale_filter`, with no label and no values. "Labels: none a reader can tie to a key": its settings screen is Compose code binding string resources to preferences (`tasks/2026-12-22-hakux-research.md:119-122`) | each of the three's label and screen, its values; the app's 1x size |

This view doesn't design those two readers. Each follows reap's scanner process: a read of the source at the reviewed
release first, then the reader. Until plan 3 lands, plan 4's lines for the two apps can't be written.

## 4. The settings (plan 4)

### `settings.json`, the lines added

```json
  "display.aspect": {"type": "enum", "values": ["original", "4:3", "16:9", "stretch"]},
  "display.integer_scale": {"type": "bool", "derived": {"true": "integer_fit"}},
  "display.integer_scale_share": {"type": "number", "min": 0, "max": 1, "input": "integer_fit"},
  "display.filter": {"type": "enum", "values": ["nearest", "bilinear"]},
  "display.backend": {"type": "enum", "values": ["opengl", "vulkan"]},
  "display.resolution_scale": {"type": "number", "min": 1, "max": 8, "whole": true, "derived": {"auto": "resolution_fit"}},
  "display.resolution_target": {"type": "number", "min": 0.5, "max": 2, "input": "resolution_fit"},
  "display.resolution_scale_max": {"type": "number", "min": 1, "max": 8, "whole": true, "input": "resolution_fit"}
```

`display.shader` comes with the shader piece.

- **`display.aspect: original`** is the shape the system gave its picture. It was `core`, RetroArch's word (R9).
- **`display.integer_scale` is a switch.** True: whole steps wherever a whole multiple reaches
  `display.integer_scale_share` of the picture that fills the screen. False: fill the screen. A share of 0 gives
  whole steps always. It reaches RetroArch only (R2).
- **`bool`** (new type): true or false, as YAML reads them.
- **`number`** (new type): a number between `min` and `max`, whole where `whole` is true.
- **`derived`** (new): a value a named rule works out for one app or one system on one device, giving one of the
  setting's plain values. `true` for whole-number scaling gives true or false. `auto` for resolution scale gives a
  number: the setting takes a number or that one word. The rules are a closed list in code with one handler each, as
  encoders are.
- **`input`** (new): the setting is a number a rule reads, not something an app holds. No mapping may route it, no
  `plan` notes it, and no by-hand app is told to set it.

### Their defaults

| setting | built-in default | chipset profiles | from |
|---|---|---|---|
| `display.aspect` | `original` | | RetroArch's and Dolphin's own |
| `display.integer_scale` | `true` | | research 7; D9 |
| `display.integer_scale_share` | `0.93` | | D9; a model profile may change it |
| `display.filter` | none | | R8 |
| `display.backend` | none | `apps.retroarch`: `vulkan` on both, once device check A passes | research 5 |
| `display.resolution_scale` | none | `auto` on both | research 9 |
| `display.resolution_target` | `1.0` | 865: `0.95`. 8 Gen 2: `1.5` | D5, D9; unmeasured |
| `display.resolution_scale_max` | `8` | 865: `2`, with `apps.dolphin`, `apps.armsx2` and `apps.hakux` at `1`. 8 Gen 2: `4`, with `apps.armsx2` and `apps.hakux` at `2` | research 9; R13; unmeasured |

- **A setting with no default isn't managed** until some tier gives it a value (D6): no key is written, no instruction
  is listed, no note is printed. `effective` already leaves such a setting out. What changes: built-in data may leave
  a setting without a default (`config/validate.py:397-403` refuses that today, and settings.md says every setting
  needs one), and the three places in `settings/wanted.py` that read any setting's value without checking
  (lines 116, 293, 297).
- **Once a tier sets it, no tier can hand it back** to the app: the waterfall has no unset. On a known chipset
  resolution scale and RetroArch's driver are managed, and a user can choose another value, not none. The user chose
  this over a `leave` value with that said (D6).
- **The two inputs have neutral defaults,** so `display.resolution_scale: auto` in a config works on a device with no
  known chipset: reach the picture's own height, and no ceiling below the setting's own.
- **The ceiling bounds `auto` only.** A number you write is written as you wrote it.

### Which value wins (the user, R5)

Today the most specific level wins whatever tier wrote it, so a built-in `apps.retroarch.settings.display.backend`
would beat `settings: {display: {backend: opengl}}` in your config. The chipset profiles below are the first built-in
values at an app's level, so the order is settled now:

1. among the values **your** tiers wrote for a setting, the most specific: system, core, app, `settings:`;
2. only where you wrote none, among the **built-in** ones, the most specific.

That is what spec.md feature 2 says ("Any of your tiers beats any built-in tier"). `reap.config.settings.effective`
needs each value's tier, which the resolved config already records for every path. It changes no value in effect
today, since no built-in tier sets a value below `settings:`.

### The two chipset profiles (`profiles.yaml`, added)

```yaml
  - name: snapdragon-865
    match: {chipset: snapdragon_865}
    settings: {display: {resolution_scale: auto, resolution_target: 0.95, resolution_scale_max: 2}}
    apps:
      retroarch: {settings: {display: {backend: vulkan}}}
      dolphin: {settings: {display: {resolution_scale_max: 1}}}
      armsx2: {settings: {display: {resolution_scale_max: 1}}}
      hakux: {settings: {display: {resolution_scale_max: 1}}}
  - name: snapdragon-8-gen-2
    match: {chipset: snapdragon_8_gen_2}
    settings: {display: {resolution_scale: auto, resolution_target: 1.5, resolution_scale_max: 4}}
    apps:
      retroarch: {settings: {display: {backend: vulkan}}}
      armsx2: {settings: {display: {resolution_scale_max: 2}}}
      hakux: {settings: {display: {resolution_scale_max: 2}}}
```

## 5. The rules (plan 4)

A rule takes the derived value, the device's first screen, a native size, and the settings named as its inputs. It
gives one of the setting's plain values and a sentence saying why.

- **`integer_fit`,** for one system on RetroArch. The shape is the core's reported aspect under `display.aspect:
  original`, the ratio itself under `4:3` or `16:9`, and under `stretch` the answer is false. The picture's width is
  its height times the shape, rounded. If that doesn't fit the screen once, false. Else with `n` the largest whole
  multiple that fits and `f` the multiple that would fill the screen: true when `n / f` is at least
  `display.integer_scale_share`. It is RetroArch's own arithmetic at its defaults (`gfx/video_driver.c:2432-2459`,
  `:2557-2559`).
- **`resolution_fit`,** for one app. The height the app's picture is shown at is the screen's height, or the screen's
  width over the app's shape where that is less (R3). The scale is the smallest whole `n` whose `n` times the app's 1x
  height is at least `display.resolution_target` times that, then the smaller of `n` and
  `display.resolution_scale_max`.

The share is a matter of the panel, so a model profile tunes it. The target and the ceiling are a matter of the
chip, so the chipset profiles carry them (D5).

### What they give

Whole-number scaling at a share of 0.93, from what each core reports. The sizes and aspects are the review's reading
of each core's source (its appendix), not yet a scanner's.

| system (core) | frame | aspect | 1920x1080 (RP5, Thor top) | 1280x960 (Nova) | 1240x1080 (Pocket DMG) |
|---|---|---|---|---|---|
| Game Boy, Game Boy Color (gambatte) | 160x144 | 1.111 | 7x, 93.3%: on | 6x, 90.0%: off | 7x, 93.3%: on |
| Game Gear (genesis_plus_gx) | 160x144 | 1.333 | 7x, 93.3%: on | 6x, 90.0%: off | 6x, 92.9%: off |
| Master System, SG-1000 (genesis_plus_gx) | 256x192 | 1.524 | 5x, 88.9%: off | 4x, 91.6%: off | 4x, 94.5%: on |
| Genesis, Sega CD (genesis_plus_gx) | 320x224 | 1.306 | 4x, 83.0%: off | 4x, 93.3%: on | 4x, 94.5%: on |
| Neo Geo Pocket, Color (mednafen_ngp) | 160x152 | 1.053 | 7x, 98.5%: on | 6x, 95.0%: on | 7x, 98.5%: on |
| Lynx (handy) | 160x102 | 1.569 | 10x, 94.4%: on | 8x, 100%: on | 7x, 90.3%: off |
| Game Boy Advance (mgba) | 240x160 | 1.500 | 6x, 88.9%: off | 5x, 93.8%: on | 5x, 96.8%: on |
| Pokémon Mini (pokemini) | 384x256 | 1.500 | 4x, 94.8%: on | 3x, 90.0%: off | 3x, 92.9%: off |
| SNES (snes9x) | 256x224 | 1.333 | 4x, 83.0%: off | 4x, 93.4%: on | 4x, 96.5%: on |
| 32X (picodrive) | 320x224 | 1.429 | 4x, 83.0%: off | 4x, 100%: on | 3x, 77.4%: off |
| Neo Geo CD (neocd) | 304x224 | 1.357 | 4x, 83.0%: off | 4x, 95.0%: on | 4x, 98.1%: on |
| Atari 5200 (a5200) | 320x224 | 1.333 | 4x, 83.0%: off | 4x, 93.4%: on | 4x, 96.5%: on |
| Atari 7800 (prosystem) | 320x223 | 1.333 | 4x, 82.6%: off | 4x, 92.9%: off | 4x, 95.8%: on |
| N64 (mupen64plus_next) | 640x480 | 1.333 | 2x, 88.9%: off | 2x, 100%: on | 1x, 51.6%: off |
| Jaguar (virtualjaguar) | 320x240 | 1.333 | 4x, 88.9%: off | 4x, 100%: on | 3x, 77.4%: off |
| Atari 2600 (stella) | 320x228 | 1.203 | 4x, 84.4%: off | 4x, 95.0%: on | 4x, 88.4%: off |
| TurboGrafx-16, CD (mednafen_pce_fast) | 256x240 | 1.215 | 4x, 88.9%: off | 4x, 100%: on | 4x, 94.2%: on |
| SuperGrafx (mednafen_supergrafx) | 352x240 | 1.257 | 4x, 88.9%: off | 4x, 100%: on | 4x, 97.4%: on |
| Virtual Boy (mednafen_vb) | 384x224 | 1.714 | 4x, 83.0%: off | 3x, 90.0%: off | 3x, 92.9%: off |
| Commodore 64 (vice_x64sc) | 384x272 | 1.322 | 3x, 75.6%: off | 3x, 85.0%: off | 3x, 87.1%: off |
| Colecovision (bluemsx) | 272x240 | 1.133 | 4x, 88.9%: off | 4x, 100%: on | 4x, 88.9%: off |
| NES, Famicom Disk System (mesen) | 256x240 | 1.219 | 4x, 88.9%: off | 4x, 100%: on | 4x, 94.5%: on |
| Super Game Boy (mesen-s) | 256x239 | 1.224 | 4x, 88.5%: off | 4x, 99.6%: on | 4x, 94.5%: on |
| Saturn, Neo Geo, arcade | per game | | off | off | off |

- **On for 5 rows on a 16:9 panel, 16 on the Nova, 13 on the Pocket DMG.**
- **The 0.93 line is crowded.** At 93.3% or 93.4%, so on: the Game Boys and the Game Gear on 1080 lines; the
  Genesis, the SNES and the 5200 on the Nova. At 92.9%, so off: the 7800 on the Nova; the Game Gear, Pokémon Mini and
  the Virtual Boy on the Pocket DMG. When the share was put to the user (D9) it was with two cases on the line; there
  are six just over it and four just under. A share of 0.94 turns the six off, and the GBA on the Nova with them.
- **Six cells differ from this view's first table,** which used shapes I had assumed: the Game Gear on the Pocket DMG
  (off, was on), the Master System on the Nova (off, was on) and on the Pocket DMG (on, was off), the 32X on the
  Pocket DMG (off, was on), the PC Engine on the Nova and on the Pocket DMG (on, was off).

Resolution scale, at the two chipset profiles' numbers. The 1x sizes are PPSSPP 480x272, Dolphin 640x528 shown at
4:3, Flycast 640x480; the first two are still to be read from source in plan 2.

| app | RP5: 0.95, ceiling 2 | Nova: 1.5, ceiling 4 | Thor top: 1.5, ceiling 4 | Pocket DMG: 1.5, ceiling 4 |
|---|---|---|---|---|
| picture shown at, 16:9 app / 4:3 app | 1080 / 1080 lines | 725 / 960 | 1080 / 1080 | 703 / 930 |
| PPSSPP | 4 reaches it; ceiling 2 | 4 | 6 reaches it; ceiling 4 | 4 |
| Dolphin | 2 reaches it; its ceiling 1 | 3 | 4 | 3 |
| Flycast | 3 reaches it; ceiling 2 | 3 | 4 | 3 |

### Where a rule runs, and what you see

- **In `reap.settings`,** before the routes: each app's values in effect are worked out as today, then each derived
  value among them is replaced by its plain one.
- **Only a system has a native size in RetroArch.** So `display.integer_scale: true` gives false in `retroarch.cfg`
  and in a core's file, and each enabled system the rule turns on gets `video_scale_integer = "true"` in its own
  override file (`Gambatte/gb.cfg`). A system whose core gives it `null` gets false and no note. Set false for a
  system, it fills the screen.
- **A core's or a system's file is managed when any value reap wants there differs from the level below, or the
  file is there** (R6). That is impl-09's decision 4 stated by its purpose: every case it covered comes out the same,
  and a rule's value now counts, which "the config sets the system's own settings" didn't. The note for overrides
  switched off (`auto_overrides_enable`) names those cores and systems too.
- **So a near-empty config creates override files,** which it doesn't today: on the RP5, with every system enabled,
  one each for the Game Boy, the Game Boy Color, the Game Gear, the two Neo Geo Pockets, the Lynx and Pokémon Mini.
- **`plan` prints a rule's sentence beside a key it changes,** and nothing for a value that is already there:
  `video_scale_integer  false -> true   (4x is 93.4% of the screen)`.
- **`reap config show`** shows the switch, the share, the target and the ceiling with their tiers, and beside an
  app's `auto` what it gives: `auto (3)`. Not what whole-number scaling gives each system: that is 33 rows.
- **The rule is right only at RetroArch's own defaults** for its two other whole-number keys,
  `video_scale_integer_axis` and `video_scale_integer_scaling` (both 0). reap doesn't manage them.

## 6. The mapping lines (plan 4)

All 14 keys are in the stored scans. Each app value is from the app's source at the commit its mapping was reviewed
at, or from the research.

```yaml
# retroarch.yaml
settings:
  display.aspect:        {route: file, file: retroarch.cfg, key: aspect_ratio_index, encoder: text, values: {original: "22", "4:3": "0", "16:9": "1", stretch: "24"}}
  display.integer_scale: {route: file, file: retroarch.cfg, key: video_scale_integer, encoder: text}
  display.filter:        {route: file, file: retroarch.cfg, key: video_smooth, encoder: text, values: {nearest: "false", bilinear: "true"}}
  display.backend:       {route: file, file: retroarch.cfg, key: video_driver, encoder: text, values: {opengl: gl, vulkan: vulkan}}

# dolphin.yaml
settings:
  display.aspect:           {route: file, file: GFX.ini, key: [Settings, AspectRatio], encoder: text, values: {original: "0", "4:3": "2", "16:9": "1", stretch: "3"}}
  display.backend:          {route: file, file: Dolphin.ini, key: [Core, GFXBackend], encoder: text, values: {opengl: OGL, vulkan: Vulkan}}
  display.resolution_scale: {route: file, file: GFX.ini, key: [Settings, InternalResolution], encoder: text}

# ppsspp.yaml
settings:
  display.aspect:           {route: file, file: ppsspp.ini, key: [DisplayLayout.Landscape, DisplayStretch], encoder: text, values: {original: "False", stretch: "True"}}
  display.filter:           {route: file, file: ppsspp.ini, key: [DisplayLayout.Landscape, BufferFiltering], encoder: text, values: {bilinear: "1", nearest: "2"}}
  display.backend:          {route: file, file: ppsspp.ini, key: [Graphics, GraphicsBackend], encoder: text, values: {opengl: "0", vulkan: "3"}}
  display.resolution_scale: {route: file, file: ppsspp.ini, key: [Graphics, InternalResolution], encoder: text}

# flycast.yaml
settings:
  display.filter:           {route: file, file: emu.cfg, key: [config, rend.LinearInterpolation], encoder: text, values: {nearest: "no", bilinear: "yes"}}
  display.backend:          {route: file, file: emu.cfg, key: [config, pvr.rend], encoder: text, values: {opengl: "0", vulkan: "4"}}
  display.resolution_scale: {route: file, file: emu.cfg, key: [config, rend.Resolution], encoder: text, values: {1: "480", 2: "960", 3: "1440", 4: "1920", 5: "2400", 6: "2880", 7: "3360", 8: "3840"}}
```

| app | values | source |
|---|---|---|
| RetroArch | the aspect indexes, the driver names | the research, section 2 |
| Dolphin | `AspectRatio` 0 to 3; `OGL`, `Vulkan`; `InternalResolution` 1 to 12, with 0 its own "fit the window" | `Source/Core/VideoCommon/VideoConfig.h:20-31`; `VideoBackends/OGL/VideoBackend.h:24`, `Vulkan/VideoBackend.h:22`; `Core/Config/GraphicsSettings.cpp:91-92`, at `2609b` |
| PPSSPP | `BufferFiltering` 1 linear, 2 nearest; `InternalResolution` 0 "Auto (1:1)", 1 to 10; on Android its own default is 2 when the screen's long side is 1000 or more | `Core/ConfigValues.h:137-140`; `Core/Config.cpp:939`, `:610-619`, at `v2.0.2` |
| Flycast | `rend.Resolution` is 480 times one of 0.5, 1, 1.5, 2, 2.5, 3, 4, 4.5, 5, 6, 7, 8, 9 | `core/ui/settings_video.cpp:155-162`, at `v2.7` |

What the lines rely on, each worked out from the stored scan and typed nowhere (R4):

- **A number setting is written as the number,** unless the line gives `values` (Flycast's heights).
- **True and false are spelled as the key's stored default is.** reap holds the pairs apps use (`true`/`false`,
  `True`/`False`, `yes`/`no`, `on`/`off`, `1`/`0`); the key's default says which. `video_scale_integer`'s is `false`.
  A raw bool key is spelled the same way, where today it is lower-case for every app. A `bool` key with no stored
  default can't be routed, and `check_mapping` says so.
- **A value missing from an enum's line** is accepted only where the scan shows the app's key has no value left for
  it: `DisplayStretch` is a `bool`, and both its words are taken, so `4:3` and `16:9` have nowhere to go. For one of
  those `plan` notes `ppsspp display.aspect: it has no 4:3` and writes nothing. Anywhere else a missing value is the
  error it is today.
- **A key's `written_as` is applied by the `text` encoder,** which it isn't today, so PPSSPP's backend line gives
  `3` and the file gets `3 (VULKAN)`.
- **6 of the 14 keys have no stored default** (`aspect_ratio_index`, `video_smooth`, `video_driver`, Dolphin's
  `GFXBackend`, PPSSPP's `GraphicsBackend` and `InternalResolution`), so where a file doesn't hold one yet, `plan`
  lists it as a change once.

What gets no line, and what `plan` says:

- **No line:** `display.integer_scale` for PPSSPP, Flycast and Dolphin (R2; Dolphin has no such key); `display.filter`
  for Dolphin (its resampling has no nearest, and other values of its key are free, so nothing shows it can't);
  `display.aspect` for Flycast (its widescreen keys are hacks, not a shape); `display.resolution_scale` for RetroArch
  (a core's option: the core-options piece).
- **The note `<app> <setting>: no key for it` prints only for a value your config set** (R11), at any level: then
  something you asked for didn't reach the app. A built-in default an app can't take is silent, so a near-empty
  config prints none of these. `effective` knows each value's tier after R5. It also silences today's notes for a
  default hotkey an app lacks (`ppsspp hotkeys.show_fps`), and `esde: no hotkey keys`.

By hand, from each key's label in the stored scan:

| app | setting | key and its label in the scan | values the app has |
|---|---|---|---|
| melonDS | `display.filter` | `video_filtering`, "Filter" | None, Linear, and five more |
| melonDS | `display.resolution_scale` | `video_internal_resolution`, "Internal resolution" | 1 to 8 |
| melonDS | `display.backend` | `video_renderer`, "Renderer" | Software, OpenGL |
| WatermelonDS | the same three | `video_filtering` "Image filter", `video_internal_resolution`, `video_renderer` | 1 to 8 and 12; Software, OpenGL, Vulkan, Compute |
| ARMSX2, hakuX | from plan 3 | | |
| DuckStation, NetherSX2 | every managed setting, once, as today | no scan | |

- **A DS app has no one size,** so its scan's `native` is `null` and `auto` gives it nothing, silently: its
  resolution line is listed only for a number you set.
- **DuckStation and NetherSX2 have no scan.** Their 1x comes from someone using the app, with the version and the
  date (the user's rule for an app reap can't scan); until then `auto` gives them nothing and one note says why.
- **PPSSPP's portrait layout** has the same keys under `DisplayLayout.Portrait`. Not written.

## 7. One `plan`, start to finish

What this design implies for an RP5 (Snapdragon 865, 1920x1080) with every system enabled, a near-empty config,
every app installed and started once, and plans 1 to 4 built. Worked through by hand, not output.

```
retroarch
  retroarch.cfg                       video_driver           gl -> vulkan
  Gambatte/gb.cfg              (new)  video_scale_integer    false -> true   (7x is 93.3% of the screen)
  Gambatte/gbc.cfg             (new)  video_scale_integer    false -> true   (7x is 93.3% of the screen)
  Genesis Plus GX/gamegear.cfg (new)  video_scale_integer    false -> true   (7x is 93.3% of the screen)
  Beetle NeoPop/ngp.cfg        (new)  video_scale_integer    false -> true   (7x is 98.5% of the screen)
  Beetle NeoPop/ngpc.cfg       (new)  video_scale_integer    false -> true   (7x is 98.5% of the screen)
  Handy/atarilynx.cfg          (new)  video_scale_integer    false -> true   (10x is 94.4% of the screen)
  PokeMini/PokeMini.cfg        (new)  video_scale_integer    false -> true   (4x is 94.8% of the screen)
flycast
  emu.cfg                             rend.Resolution        480 -> 960      (3 reaches 0.95 of 1080 lines; ceiling 2)
```

- **Nothing for** `aspect_ratio_index` and `video_scale_integer` in `retroarch.cfg` (22 and false are RetroArch's
  own), Dolphin's aspect (0 is its own) and scale (1 is its own), or PPSSPP's scale (2 is its own on this screen)
  and stretch.
- **Nothing for** `display.filter`, or `display.backend` outside RetroArch: no tier sets them.
- **No notes:** Dolphin, PPSSPP and Flycast have no whole-number line, Flycast no aspect line, RetroArch no
  resolution line, and ES-DE none at all; every one of those values is a built-in default, so none is noted (R11).
- **A second `plan` lists nothing,** if device checks B and C hold.
- **On a Nova before its screen is read:** the one note about screen facts, no override files, and the apps' scales
  left alone.

The file names are each system's folder in `data/folders.json`.

**One of those files was a clash, now ruled on (R12).** Pokémon Mini's folder, `pokemini`, is its core's name,
`PokeMini`, but for case. On storage that ignores case, `PokeMini/pokemini.cfg` is the core's own file,
`PokeMini/PokeMini.cfg`, and reap would want true in it for the system and false for the core, so `plan` would never
settle. The user's ruling: where a system's folder name equals its core's name apart from case, reap writes one file,
the core's, holding the system's values. It holds whether or not the storage ignores case, since that core runs only
that system, and reap can tell from its own data. So the example's last RetroArch line is `PokeMini/PokeMini.cfg`.
This also answers the backlog's 2026-11-09 line.

## Device checks before a default ships

None is run. Each needs RetroArch installed and started once; the RP5 is the device at hand.

| | check | what waits on it | if it fails |
|---|---|---|---|
| A | mupen64plus_next and yabasanshiro, which need OpenGL ES, start with `video_driver = "vulkan"` (the research's check 6) | the `backend: vulkan` line in each chipset profile, which isn't merged until A passes on a device of that chipset | put to the user: the driver written per core for those two, which they turned down once (research 5), or no Vulkan default |
| B | RetroArch reads an override where reap puts it (devices.md, check 17) | `display.integer_scale: true` as the built-in default | the default is false |
| C | RetroArch can save over an override reap created (devices.md, check 16) | the same | `plan` says an override reap made can't be changed from RetroArch's menu |
| E | whether shared storage ignores case, so that `PokeMini/pokemini.cfg` and `PokeMini/PokeMini.cfg` are one file | nothing now: R12's rule holds either way. Worth knowing for other files | |
| D | with whole steps on, the multiple RetroArch shows is the one the rule named. The RP5 reports `app 1920 x 972` inside its system bars and the rule uses `real 1920 x 1080` | trusting the rule's table | the rule takes the size RetroArch is given, and the probe stores that |

## The user's decisions

In the order given. "Research n" is answer n in the research file; "D n" this view's first nine; "R n" the thirteen after
the review.

| | decision | answer | still stands |
|---|---|---|---|
| D1 | the models file | two blocks, `controller` and `screen`; and no format number is bumped before reap's first release | yes |
| D2 | where a native size lives | hand-written per core and app | no: R1 |
| D3 | the `bool` type | with its first switch | yes, and D9 made that switch this work's. Each app's spelling in its mapping: no, R4 |
| D4 | derived values | a field of the settings list, naming a rule | yes |
| D5 | one share for both rules | no: resolution has its own target, a factor of the picture's height, set by chipset; it may be above 1 | yes |
| D6 | a setting with no default | not managed until a tier sets it | yes |
| D7 | a route that takes some values | `unsupported` on the line | no: R4 |
| D8 | the names | `auto` for a worked-out value; `display.integer_scale_share`, `display.resolution_target`, `display.resolution_scale_max` | yes; D9 took `auto` from whole-number scaling |
| D9 | the numbers | `display.integer_scale` is a `bool` (the user: "there should just be a "integer scale" bool setting that uses 0.93 for this when true. and with integer scale off, it should fill the screen"); the share a setting, default 0.93; the target 0.95 on the 865 and 1.5 on the 8 Gen 2 | yes |
| R1 | native sizes | from the scanners | |
| R2 | whole-number scaling in PPSSPP and Flycast | RetroArch only | |
| R3 | what the resolution rule measures against | the height the picture is shown at | |
| R4 | typed facts in a mapping | none: what an app can't take, and how it spells true and false, are worked out from the stored scan | |
| R5 | a built-in per-app value against your general one | yours wins, at any level | |
| R6 | when a core's or a system's file is managed | when a value wanted there differs from the level below, or the file is there | |
| R7 | the by-hand apps | extend ARMSX2's and hakuX's scanners in this work. I had recommended lines only where today's scans have them | |
| R8 | `display.filter` | no built-in default | |
| R9 | the name of the aspect's default value | `original` | |
| R10 | how the work is planned | one design view, four plans | |
| R11 | when `<app> <setting>: no key for it` prints | only for a value your config set | |
| R12 | a system's folder file and its core's file that differ only by case (Pokémon Mini) | one file, the core's, holding the system's values (2026-12-23 23:48 CST) | |
| R13 | hakuX's resolution ceiling | as ARMSX2's: 1 on the Snapdragon 865, 2 on the 8 Gen 2; unmeasured (2026-12-23 23:48 CST) | |

Two of mine the user corrected by asking: at D1, whether format changes need tracking at all; at D9, a plain switch
where I had proposed a three-way policy. Three I had put to them wrongly, which the review showed: D2 against "24
readers", when the core scanner is one reader; D7 and D3's mapping half from options that offered nothing worked
out from the scan.

## The review's findings, and what became of each

Every finding was checked against the source it cites. None is rejected: where I read the source, it says what the
review says. Three are accepted in part, and say so.

| finding | what it said | what became of it |
|---|---|---|
| 0.1 | the count of recorded sizes; the 2600's 240 lines is a choice | the case set now counts what cores report; the 2600 is 320x228, from the core |
| 0.2 | one design and one plan, where research 12 said one each | asked (R10): one design, four plans |
| P.1 | `docs/architecture.md` is an eighth doc | added to Cost |
| 1.1 | three stored files can't be "rewritten by `accept`" | section 1: the plan rewrites all four with the new dump, three with `screen: null` |
| 1.2 | a note for each system on a device with no screen | section 1: one note for the device |
| 1.3 | `real` 1080 lines against `app 972` | device check D |
| 1.4 | the two line patterns can't be read as written; how a rate is stored | section 1: tested on the three real outputs; the rounding stated |
| 2.1 | "what the core reports" is two things, and the table's N64 was the console's | section 2: the frame while a game runs, at default options; the table rebuilt |
| 2.2 | the shapes were assumed, and wrong for 13 systems | section 2: the aspect is read from the core; the table rebuilt |
| 2.3 | `at` cites a line at a commit nothing records | moot: the scanner reads it, and the stored facts carry the commit (R1) |
| 2.4 | hand-written sizes against "reap's data comes from the scanner" | asked (R1): the scanners. impl-09's decision 2 made `library_name` a scanner's for the same reason; this view's D2 had gone against it |
| 2.5 | a system with no size by design printed a note every `plan` | section 2: `null` in the core's facts; the step is silent |
| 2.6 | the check tied a size to the system's default core | section 2: each system the `Spec` names, whichever core runs it |
| 2.7 | PPSSPP's and Dolphin's 1x uncited; apps with a line and no 1x | in part. Section 2: read by each app's scanner in plan 2; `null` for an app with no one size. The two are still uncited here |
| 3.1 | three numbers with no route print 27 notes; a by-hand app is told to set a share | section 4: `input` marks them, and nothing routes, notes or lists them. Working the example through showed the rest: about ten notes on every `plan` for built-in display defaults an app can't take. Asked (R11): the note prints only for a value the user's config set. That changes impl-07's rule (a setting with no line is skipped with a note), on the user's word |
| 3.2 | a value a built-in profile sets can't be handed back | not asked again: the user chose this at D6 with the caveat in the option's text. Section 4 says it. What my question left out, that built-in data must give every setting a default today, is now there too |
| 3.3 | a built-in per-app value beats the user's general one | asked (R5): the user's wins at any level. This reopens impl-07's order, on the user's word; no value in effect today changes |
| 3.4 | `auto` on an unknown chipset has nothing to work from | section 4: neutral defaults for the target and the ceiling |
| 3.5 | whether the ceiling bounds a plain number | section 4: `auto` only |
| 3.6 | `display.filter` lost its default without being asked | asked (R8): no default |
| 3.7 | `core` is RetroArch's word | asked (R9): `original` |
| 3.8 | eight pairs a line where the app writes the number | accepted, further than the review asked: the scale is a number that also takes `auto`, and a line gives `values` only where the app writes something else |
| 4.0 | six cells of the table wrong | the table rebuilt from what cores report; the six listed under it |
| 4.1 | the rule is wrong for PPSSPP and Flycast | checked in both apps' source, and so. Asked (R2): their lines are dropped |
| 4.2 | a rule's value can't reach a system's file by today's gate | asked (R6): the gate restated by its purpose. impl-09's decision 4 isn't overturned: its cases come out the same |
| 4.3 | the app's level and a core's are unclear | section 5: both take false; only a system has a size |
| 4.4 | a near-empty config creates override files, with two device checks open | section 5 says so; checks B and C come before the default |
| 4.5 | a note for every value a rule gave, every `plan` | in part. Section 5: the sentence beside a key that changes, and nothing otherwise; `reap config show` gives an app's `auto`, not each system's whole-number answer |
| 4.6 | resolution by the screen's height overshoots on a narrow screen | asked (R3): by the height the picture is shown at |
| 4.7 | a share of 0.94 turns off three, not two | section 5: with real shapes, six sit just over the line and four just under, which is more than the user was shown at D9 |
| 4.8 | which shape the rule uses when the aspect is forced | section 5: the shape in effect; false under `stretch` |
| 5.1 | `booleans` only where a bool route exists | moot: no `booleans`; every bool key, raw ones too, is spelled from its stored default (R4) |
| 5.2 | PPSSPP's backend written whole in the line | section 6: the `text` encoder applies `written_as`; the line gives `3` |
| 5.3 | `unsupported` is an absence typed by hand | asked (R4): worked out from the scan |
| 5.4 | the by-hand apps' lines, their 1x, ARMSX2's inert ceilings | in part. Asked (R7): both scanners extended, as plan 3. Section 6 tables melonDS and WatermelonDS; section 3 says what plan 3 must give and doesn't design it |
| 6.1 | no device check named before the defaults | "Device checks before a default ships": four, with what waits on each |
| 6.2 | Cost's code list is short | Cost |
| not covered | one `plan` start to finish; a core's level; a forced aspect; a number above the ceiling; `auto` with no chipset; RetroArch's two other whole-number keys | section 7; section 5; section 5; section 4; section 4; section 5 names the limit and reap doesn't manage the two keys |

## Enforced by code, or convention

| | |
|---|---|
| a models file's shape, and a profile's `screen:` block | code: loaded and validated as `controller:` is |
| a `screen:` matches the device in hand | nothing: no run reads the screen. Device check D is the one look |
| a native size is what the core's source says | code: the scanner reads it or checks the lines it rests on, at every scan |
| a native size is what the core does on a device | nothing but device check D |
| which of a core's sizes is the running one | a person, in the `Spec`, under review |
| a mapping covers every value of an enum, or the scan shows the app has no room | code: `check_mapping` |
| true and false are spelled as the app spells them | code: from the key's stored default; refused where there is none |
| a rule's name, and an input's rule, exist | code: a test that each name has one handler, as for encoders |
| your value beats a built-in one | code: `effective`, with a test at each level |
| a note for a setting an app has no key for | code: only where the value's tier is the user's |
| adding a setting needs no code | code: the existing structural test. A new rule or type is code, as a new encoder is |
| the targets and ceilings suit each chipset | nothing: unmeasured. defaults.md says so |

## Not in these plans

- Shaders, core options, `systems.<system>.options`, and the per-core mapping of a setting to a core's option.
- The Thor's second screen: the rules use the first.
- A device with a screen attached to its video output.
- Reading the screen at a run. 120 Hz.
- RetroArch's `video_scale_integer_axis` and `video_scale_integer_scaling`.
- A way to hand a managed setting back to the app.

## Cost

- **Plan 1:** the probe's display parser and `--screen`; the models schema and its dump; `screen:` through
  `config/builtin.py`, `validate.py`, `merge.py` and `show.py`; four stored files rewritten. Device time: seconds on
  the RP5 now, and on each of the other three when it is at hand.
- **Plan 2:** the core `Spec` and reader for a size and an aspect, with pinned lines; 24 `Spec`s filled, which is
  the long part: 27 systems to read at each core's stored commit, the review's appendix as the starting point, and
  the cores that compute needing a person's reading; three app scanners reading a 1x size; `native` in both stored
  shapes.
- **Plan 3:** two scanner changes, each after a read of its app's source. Not sized here.
- **Plan 4:** `bool`, `number`, `derived` and `input` in the settings list; settings with no default, in
  `validate.py` and `wanted.py`; `effective` by tier, and the no-key note by tier; the rules module; the gate in `scoped.py`; numbers,
  `written_as`, boolean spelling and the missing-value check in `appdata/mapping.py` and `settings/encoders.py`;
  14 mapping lines and the by-hand ones; two chipset profiles; `reap config show`. It waits for the system-files
  merge.
- **Device checks:** A to E, on the RP5, before the defaults they gate.
- **Docs:** eight files: settings.md, defaults.md, devices.md, scanning.md, writing.md, configuration.md, spec.md,
  architecture.md.
