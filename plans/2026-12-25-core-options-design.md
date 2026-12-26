# Core options: a design view

What this is: the design of core options in reap, for the user to approve. How a config sets a RetroArch core's own
options, how reap knows each core's options and their values, and how it writes them. Written on 2026-12-25 from the
research (`tasks/2026-12-22-core-options-read.md`, "the read", and section 3 of
`tasks/2026-12-22-display-shaders-core-options-research.md`, "the research"). Nothing is built, and nothing is until
this is approved.

What is settled and not reopened: the user's answers 10 and 11 to the research (2026-12-22). A system takes options
too, `systems.<system>.options`, written as its core's with the system's laid over them. A mapping per core says which
of a core's options one of reap's settings sets, starting with the resolution of the N64, Saturn and Jaguar cores.

What it gives you that you can't do today:

- name any option of a core in your config, for the core or for one system on it, and have it checked before anything
  reaches a device and written with every other setting;
- see each core's options, their choices and their defaults from reap, without opening RetroArch;
- have the N64 core's resolution follow the screen, as the standalone 3D apps' already does.

## The case set

Measured, not remembered. Each row says where from.

| | |
|---|---|
| cores, and the systems on them | 24 cores, 33 systems. 18 cores run one system; 6 run more: genesis_plus_gx 5, and fbneo, gambatte, mednafen_ngp, mednafen_pce_fast and mesen 2 each (`src/reap/data/defaults.yaml`, counted 2026-12-25) |
| options | 778, with handy counted as 6, at the commits the read names. Three cores' stored commits have moved since (mupen64plus_next, virtualjaguar, yabasanshiro), so a scan today may count otherwise |
| the three forms | v2 (20 cores), v1 only (mednafen_vb, pokemini), `retro_variable` only (mesen-s, yabasanshiro) (the read, "Tally of forms") |
| where they are declared | 17 cores in a file named `libretro_core_options.h`; 7 elsewhere: fbneo, mame2003_plus, mesen-s, neocd, stella, vice_x64sc, yabasanshiro |
| two lists in one file | bluemsx, mednafen_ngp, prosystem (a v2 list and a hand-written v1 one), stella, neocd. They can disagree: bluemsx's v1 list has an option its v2 lacks; neocd's two give one option different defaults |
| an `#if` decides a row, a value, a default or a key | 12 cores: fbneo, gambatte, genesis_plus_gx, handy, mame2003_plus, mednafen_vb, mgba, mupen64plus_next, picodrive, pokemini, vice_x64sc, yabasanshiro. Each needs to know what the Android arm64 build defines. The read's answers are judgements from build files; no built core was looked at |
| text from another file | key prefixes (mame2003_plus, mupen64plus_next), whole lists of values (fbneo, vice_x64sc), C++ constants for keys and values (mesen-s, neocd) |
| no list to read | fbneo and mame2003_plus keep one struct per option and choose which to send in code; neocd builds each by a function call |
| options only some games have | fbneo: 23 of its 37; mame2003_plus: 30 of its 51. Both also make keys that hold a game's name (fbneo's DIP switches, cheats and patches; eight clock-scale keys of mame2003_plus) |
| choices made when the core runs | `neocd_bios` and `vice_cartridge` (files on the device), `virtualjaguar_netlink_host` (other players on the network), six fbneo options (worded in RetroArch's language), 39 `vice_mapper_*` and `mgba_gb_colors` (filled from a table in the source) |
| declarations that aren't well formed | a default left out (14 of mupen64plus_next's, `vice_cartridge`) or not among the choices (`genesis_plus_gx_overclock`, `picodrive_fmchip`, `bluemsx_additional_cart`). RetroArch then starts at the first choice (`core_option_manager.c:991-1027` at `v1.22.2`) |
| RetroArch's options files | four places in its stored scan (`src/reap/data/apps/retroarch.scan.json`): one per core, one per content folder, one per game, and one for every core. It reads one: the game's, else the folder's, else the core's (`layering: first`). An option the file doesn't hold takes the core's default, not the value in a file further down (`core_option_manager.c:1031-1054`) |
| what turns them on | the folder's and the game's only while `game_specific_options` is true (its default); the core's only while `global_core_options` is false (its default) (the stored scan's `if`) |
| what RetroArch writes | when a core closes, the file it read, with every option the core declared, keeping any other line (`runloop.c:1033-1081`). "Save content directory options" in its menu makes a folder's file the same way: every option at its current value (`runloop.c:4979-5045`, read 2026-12-25 from the scanner's own cache) |
| builds | 23 cores have one build; mupen64plus_next has two, for OpenGL ES 3 and 2 (`defaults.yaml`) |
| what reap does today | refuses every `cores.<core>.options` (`config/validate.py`, `_check_options`); every core's stored facts hold `"options": null`; the settings step writes no options file |
| seen on a device | the earlier project wrote an options file for each core and ROM folder, and RetroArch's log named the file and drew at the size it set (Nova, 2026-09-17; `tasks/2026-12-22-old-project-survey.md`, 2.7) |

## Pieces

```
 a core's source ── reap-scan cores ─► data/cores/<core>.scan.json   options: every option, its choices, its default
 the built core ─── reap-scan cores ─► (a check only: each option's name is in the file reap installs)
 a maintainer ──────────────────────► data/cores/<core>.yaml        which option one of reap's settings sets (3 cores)
                                               │
 config.yaml   cores.<core>.options, systems.<system>.options ─► waterfall ─► checked against the stored options
                                               │
                  reap.settings: the options in effect for each core and each system on it
                  (an option you name, over one a setting reaches; yours over a built-in one)
                                               │
                  RetroArch's options files: the core's, and a system's folder's where it differs
                  listed by `plan` old → new, written by `apply` with the app closed, read back
```

Nothing a person types into a data file states a fact about a core. The options come from the scanner; what a person
judges (which build flags are set, which line fills a list at run time) is in the core's `Spec`, tied to the lines of
source it rests on, so a release that changes them stops the scan.

## 1. What you type, and what `plan` shows

```yaml
cores:
  gambatte:
    options: {gambatte_gb_colorization: internal, gambatte_gb_internal_palette: GB - Pocket}
systems:
  sega_game_gear:
    options: {genesis_plus_gx_lcd_filter: enabled}     # the Game Gear only, not the Genesis on the same core
```

- **An option goes by the core's own name for it, and a value by the core's own word.** `reap config options <core>`
  (new) lists each option of a core: its name, what RetroArch's menu calls it, its choices and its default.
- **Both maps merge through the waterfall** like every other, so a profile sets one option and the rest stand.
- **Checked when the config loads,** against the core's stored options: an unknown option gets the closest name, a
  value that isn't one of the option's choices gets the list. `systems.<system>.options` is checked against the core
  that system runs on once the tiers have merged, and refused for a system that doesn't run on RetroArch.
- **A value is matched as you'd expect to write it.** Text as it is. A number to the choice that reads as that number
  (`60`, `1.0`). `true` or `false`, and YAML's other words for them (`on`, `Off`, `True`), to the option's own pair
  where it has one reap knows (`enabled`/`disabled`, `ON`/`OFF`, `True`/`False`). Anything YAML has changed past
  matching (`4:3`, which it reads as a number) is refused with "quote it".
- **Nothing is ever unset.** To go back to the core's default, write the default. An option you take out of the config
  stays as it is on the device.
- **A core reap has no options for** (the three in piece 7 until it's built, or a core you added yourself) is refused
  as today, with why.

What `plan` lists, in the form it has for every other key:

```
  set   retroarch   Gambatte/Gambatte.opt (new)          gambatte_gb_colorization       (absent) -> 'internal'
  set   retroarch   Gambatte/Gambatte.opt (new)          gambatte_gb_internal_palette   (absent) -> 'GB - Pocket'
  set   retroarch   Genesis Plus GX/gamegear.opt (new)   genesis_plus_gx_lcd_filter     (absent) -> 'enabled'
```

`reap config show` gives each option with the tier behind it, as for any value.

## 2. How reap knows each core's options

`reap-scan cores scan` and `accept`, the commands that read a core's name and frame sizes today, read its options too,
from the same commit. One reader serves 21 cores. Three cores get a reader of their own over the same parts.

### The reader

Driven by the core's `Spec` (`src/reap/scan/corespecs.py`), which gains an options part: the file the declarations are
in, the other files it may take text from, and what the Android arm64 build defines.

1. **The lines the build compiles.** `#if`, `#ifdef`, `#elif` and `#else` are followed by C's rules with the shared
   reader reap has (`scan/apps/cpp.py`, `compiled_lines` and `if_holds`). A directive is always a line of its own, so
   this works where it cuts a row, one choice, a default, or the middle of a text.
2. **C's tokens.** Texts with their escapes, neighbours joined as C joins them; names; braces; `NULL`. Comments of both
   kinds are blanked first.
3. **Names replaced by their text.** A `#define` of plain text or of a whole list, in the file or in a header the
   `Spec` names; a C++ text constant (`static constexpr const char* X = "…"`); a text the build passes with `-D`.
4. **The list the frontend gets, chosen by its type, never its name:** the v2 one where the file has one, else the v1
   one, else the `retro_variable` one. It may be `static`, `const`, `constexpr`, or inside a function.
5. **Each row, by the type's layout.** v2: key, label, the label under a category, help, the help under a category,
   category, the choices each with its own label, the default. v1: key, label, help, choices, default.
   `retro_variable`: key, then `"Label; first|second"`, whose first choice is the default. A list of choices ends at
   its `NULL` pair or at its closing brace.
6. **The default RetroArch starts at:** the declared one where it is one of the choices, else the first choice. The
   scan report says once where a declaration wasn't well formed.

### What the build defines

Each name an `#if` asks about has to be settled, one of three ways:

- **Android's own:** a short list in the reader, the same for every core (`ANDROID`, `__ANDROID__`), and a list of
  other platforms' names that are never set there (`PS2`, `PSP`, `VITA`, `_3DS`, `__APPLE__`, `__IOS__` and the like).
- **Set by this core's build:** in its `Spec`, with the line of the build file that sets it (a file and a pattern that
  must match one place, as the frame sizes' lines are tied today).
- **Not set by this core's build:** in its `Spec`, with the build files that must not hold it.
- **Worked out in the file itself** (genesis_plus_gx defines its own from the build's): read as the compiler would.

A name none of these settles stops the scan. So does a tie that no longer matches. That is the difference from the
read's prototype, which had the flags typed in with nothing holding them to the build files.

### What the reader stops on

Each is a scanner problem naming the file and line; nothing is guessed, and the core keeps its stored options.

- a name in an `#if` that nothing settles;
- a name in a row that has no text: an undefined one, a macro that takes arguments, an expression. The prototype's one
  silent error was a list of choices read as empty for this reason;
- a list of choices that is empty or has one choice, unless the `Spec` says how the core fills it (below);
- two lists of the type the frontend gets, in one file;
- a row with the wrong number of fields for its layout, or a key twice;
- **another file that sends options.** A core hands its options to RetroArch through four named calls
  (`RETRO_ENVIRONMENT_SET_CORE_OPTIONS`, its two later forms, and `SET_VARIABLES`). The scan reads every C and C++ file
  under the folders the `Spec` names as the core's libretro side and stops on one that makes such a call and isn't the
  file it reads or one the `Spec` lists as passed over with why. By path alone, it also stops on a
  `libretro_core_options.h` anywhere else in the tree that isn't listed (the look-alikes under `libretro-common/samples`
  are). This is what tells a maintainer that a core moved its options.

What that doesn't catch, said plainly: a core that starts changing a list of choices while it runs, in a way no line
the `Spec` is tied to shows. reap would then refuse a value the core takes, or accept one it has dropped, and RetroArch
quietly uses the default for a value it doesn't know (`core_option_manager.c:1036-1050`).

### Choices the core makes when it runs

The `Spec` says so for each such option, tied to the line that does it:

- **From a table in the source** (`mgba_gb_colors`, from `_colorPresets`): the `Spec` names the table, and the choices
  are read from it.
- **From anything the source can't say** (files on the device, the network, RetroArch's language; and the 39
  `vice_mapper_*` options, whose list is filtered in code): the option is stored as **open**. reap writes a value for
  it as you typed it, and `plan` says it can't check that value.

### Options only some games have, and the three cores with a reader of their own

| core | its reader takes | what it marks |
|---|---|---|
| fbneo | each `var_fbneo_*` struct, in the v2 layout, and whether `set_environment()` sends it | **only some games** where it's sent under a condition: 23 of the 37 |
| mame2003_plus | each `option_def_*` struct, its key through the `APPNAME` macro, and the slot it's put in | **only some games** for the 30 its `switch` drops by game |
| neocd | each `fillBasicOption(…)` call, with the constants it names | `neocd_bios`: only with BIOS files there, and open |

- **An option only some games have is accepted and written.** RetroArch keeps a line the running game's core didn't
  declare (`runloop.c:1033-1081`), so the value waits in the file for a game that has the option. `reap config options`
  marks it.
- **A key with a game's name in it is refused,** with why: fbneo's DIP switches, cheats and patches, and
  mame2003_plus's clock scales. Each belongs to one game, and reap writes no file for one game. The `Spec` lists these
  families as not read, tied to the lines that build their keys.

### The stored options

`data/cores/<core>.scan.json` keeps its shape, and `options` is filled where it was `null`. Handy's, from its header at
its stored commit (`libretro/libretro_core_options.h` at `bc55d462`):

```json
  "options": {
    "handy_frameskip": {"label": "Frameskip", "default": "disabled", "values": [["disabled", null], ["auto", "Auto"], ["manual", "Manual"]]},
    "handy_frameskip_threshold": {"label": "Frameskip Threshold (%)", "default": "33", "values": [["15", null], ["18", null], …, ["60", null]]},
    "handy_lcd_ghosting": {"label": "LCD Ghosting Filter", "default": "disabled", "values": [["disabled", null], ["2frames", "2 Frames"], ["3frames", "3 Frames"], ["4frames", "4 Frames"]]},
    "handy_overclock": {"label": "CPU Overclock Multiplier", "default": "1", "values": [["1", null], ["2", null], …, ["50", null]]},
    "handy_refresh_rate": {"label": "Video Refresh Rate", "default": "60", "values": [["50", "50Hz"], ["60", "60Hz"], ["75", "75Hz"], ["100", "100Hz"], ["120", "120Hz"]]},
    "handy_rot": {"label": "Display Rotation", "default": "Auto", "values": [["Auto", "Auto"], ["None", "Disabled"], ["270", "Clockwise"], ["180", "Bottom"], ["90", "Anticlockwise"]]}
  }
```

| field | holds |
|---|---|
| `options` | every option the Android arm64 build declares, by its key, one per line, sorted; `null` for a core whose options aren't read |
| `label` | what RetroArch's menu calls the option |
| `values` | its choices in the core's order, each with the menu's own word for it where the core gives one. The same pairs a stored scan's key has |
| `default` | the choice RetroArch starts at |
| `some_games` | `true` where the core sends the option only for some games; left out otherwise |
| `open` | `true` where the core makes its choices when it runs, so `values` isn't the whole of them; left out otherwise |

- **`some_games` and `open` are new fields, not new values of an old one.** Each says something the core does with
  the option, seen from the core, which is the point of view `label`, `values` and `default` share.
- **No `format` change:** the file is reshaped without a bump, as agreed until reap's first release.
- **Handy has six here, or seven.** `handy_gfx_colors` sits behind `FRONTEND_SUPPORTS_XRGB8888`, which the Android
  build file doesn't set and the desktop one does. The sample takes the read's judgement; the check below is what
  would settle it.
- **mupen64plus_next has two builds.** The options are read for the one reap installs on a device with OpenGL ES 3,
  the first in its `builds`. On a device that gets the other, `plan` says the options were read for another build and
  writes them anyway: a line the core doesn't know does no harm.

### The check against the built core (decision 2)

Every `#if` judgement above rests on build files. The file reap actually installs can check them: an option's key is a
piece of text in the built core.

- `reap-scan cores` downloads the arm64 core from the libretro buildbot, where the cores step gets it, into a cache of
  its own.
- **A key the reader kept that isn't in the built core stops the scan.** That is certain: reap thinks the build has an
  option it hasn't, or has a key's prefix wrong (then every key is missing).
- **A key the reader dropped that is in the built core is reported for a person,** not certain: a core can read an
  option by name that this build never declares (mupen64plus_next does, for two). The `Spec` then lists it with the
  line that reads it.
- It says nothing of an `#if` around a choice or a default: those words (`enabled`, `16bit`) are everywhere.
- A scan on a day the source moved after the nightly build can stop for nothing; it clears at the next build.

One thing isn't known and is looked at first: that a key is plain text in the built file. It should be, since each is
a C text literal. The piece starts by looking for `handy_gfx_colors` in Handy's, which also answers six or seven. If
keys aren't findable, the piece is dropped and the build files stand alone.

### A new release

Cores have no releases: the newest source is the head of the branch the buildbot builds.

- **`reap-scan cores scan`** reads the options there and compares them with the stored ones: an option is New or Gone;
  a label, a choice, a default, `some_games` or `open` that differs is Changed, with the file and line.
- **Broken,** which a core's report never was: an option or a choice that has gone and that reap's own data uses, in a
  core's mapping (section 4) or as a built-in value. `accept` refuses while anything is Broken.
- **Until a scan is accepted, reap goes by the stored options.** Your own config is checked against them on every
  `plan`.
- **The stored commit and the installed core drift apart,** every day: the buildbot builds nightly, and nothing tells
  reap which commit a built core came from. An option the installed core has dropped sits unused in its file; a choice
  it has dropped falls back to the default without a word. A scan closes the gap; nothing at a run can see it.

## 3. How an option is written

RetroArch's options files are places in its stored scan already, with `keys_from: cores`. The settings step doesn't
write them today, because it writes a per-core file only where the files stack. These don't: RetroArch reads one. So
the rule is the one a shader preset has: **a level's file carries everything wanted at that level and below it.**

| file | holds | a key it lacks compares as | created when |
|---|---|---|---|
| the core's, `<library_name>/<library_name>.opt` | the options in effect for the core | the core's stored default | a wanted value isn't the default |
| a system's, `<library_name>/<folder>.opt` | the options in effect for the system, the core's among them | before it exists: what the core's file gives. Once it exists: the default, since RetroArch no longer looks below | a value wanted for the system isn't what the core's file gives |

- **reap changes only the options in effect, and leaves every other line.** After a game, RetroArch has rewritten the
  file with every option the core has; the ones nobody named stay as RetroArch and you left them.
- **A system gets no file of its own while it wants what its core wants.** 18 cores run one system, so
  `cores.<core>.options` and the core's file serve them.
- **A system's file that is there already is managed whoever made it,** since it hides the core's: the core's options
  from your config go into it too.
- **A new system's file starts as the core's file on the device, line for line, with the system's values laid over.**
  That is what RetroArch's own "Save content directory options" writes. Without it, creating the file would put every
  option you had changed for the core in RetroArch's menu back to its default for that system, unseen. `plan` says
  where the file starts from.
- **A new core's file starts the same way from RetroArch's one file for every core,** where that holds any of the
  core's options, as RetroArch itself starts it (`runloop.c:1213-1230`).
- **Written with RetroArch closed,** as every file is, then read back. RetroArch holds a running core's options in
  memory and writes them over the file when the core closes.
- **A game's file, and a folder's that isn't an enabled system's,** are read by name and never changed. Where reap
  wants options for that core: `retroarch: <path> is the options file for the games it covers; reap leaves it`.
- **A game in a subfolder of its system's folder** takes the core's file, as it takes the core's override.
- **Pokémon Mini,** whose folder is its core's name but for case, has one file, the core's, with the system's values:
  the ruling for its override, applied here.
- **With `game_specific_options` false,** a system's file isn't read. reap writes none, and notes the systems whose
  options then can't differ from their core's.
- **With `global_core_options` true,** every core's options are in one file. The first pieces don't write it: reap
  notes the cores whose options aren't written, and writes none.
- **An open option, the first time it's written:** `…: reap can't check this value; the core makes its list when it
  runs`.

### An option changed on the device (decision 1)

You try values in RetroArch's menu while a game runs, and RetroArch saves them when the core closes. Proposed: reap
keeps, for each device, the value it last wrote for each option.

| the file holds | reap |
|---|---|
| the wanted value | nothing |
| another value, and reap has never written this option here | writes the wanted one; `plan` shows old → new first |
| another value, and your config's value has changed since reap wrote | writes the new one |
| another value, and your config's value is the one reap wrote | leaves it, with a note on every run: `retroarch: Gambatte/Gambatte.opt gambatte_gb_internal_palette was changed on the device ('GB - Light'; your config gives 'GB - Pocket'); reap leaves it` |

So whichever side changed last stands. To keep what you found on the device, write it in the config and the note
goes. To have the config's value back, set it in RetroArch, or change it in the config. The alternative is what reap
does with every other key in a file today: the config's value goes back at the next `apply`, shown by `plan` first.

## 4. Options beside the settings reap has

### Which wins

One option, for one system, can be named three ways. Most specific first, and yours before any built-in one at every
step (the rule every setting follows):

1. `systems.<system>.options`
2. a setting reap maps to the option, set under `systems.<system>.settings`
3. `cores.<core>.options`
4. that setting, set for the core, for RetroArch, or under `settings:`

So **the option named directly wins at its own level, and a more specific level wins over a less specific one.** This
is the rule an app's own key has against a setting that writes the same key. Where an option you named beats a
setting you also set, `plan` names both, as it does there.

### A core's mapping

A new file for a core that needs one, `data/cores/<core>.yaml`, beside its stored facts. A maintainer writes it, as
an app's mapping; three cores get one in these pieces.

```yaml
# mupen64plus_next.yaml
reviewed: <the commit its options were stored at>
settings:
  display.resolution_scale:
    option: mupen64plus-43screensize
    values: {1: 320x240, 2: 640x480, 3: 960x720, 4: 1280x960, 5: 1600x1200, 6: 1920x1440, 7: 2240x1680, 8: 2560x1920}

# virtualjaguar.yaml
settings:
  display.resolution_scale: {option: virtualjaguar_internal_resolution, values: {1: 1x, 2: 2x}}

# yabasanshiro.yaml
settings:
  display.resolution_scale: {option: yabasanshiro_resolution_mode, values: {1: original, 2: 2x, 4: 4x}}
```

- **Checked against the stored options** when reap's data loads and at every scan: the option is there, and each value
  named is one of its choices. One that goes is Broken.
- **A scale the line doesn't give** (3 for the Saturn, 3 to 8 for the Jaguar) is one the core hasn't got, which the
  stored choices show: for a number you set, `plan` notes `… display.resolution_scale: it has no 3` and writes nothing,
  as it does for an app's setting today.
- **`auto` is worked out by the rule the apps use** (`resolution_fit`), with three things a core adds:
  - its 1x height is the stored frame's height over the scale the option's default maps to. The N64 core's frame is
    640x480 at a default of `640x480`, which the line gives as 2, so 1x is 240 lines;
  - where the answer isn't a scale the core has, the next one up that it has under the ceiling, else the highest
    under it;
  - a core with no one size (the Saturn's) gets nothing from `auto`, and a number is written as its line gives it.
- **The ceilings are the settings you have:** `display.resolution_scale_max`, for one core under
  `cores.<core>.settings`.
- **One option per setting.** The N64 core has a second size for a 16:9 picture and a third way to scale; someone who
  switches its aspect names those options directly. Its list of 13 sizes also has `1440x1080`, four and a half times,
  which no scale gives: name it directly too. The eight values above are from its header at its stored commit
  (`libretro/libretro_core_options.h:87-109` at `8623e490`).
- **A core with no line** takes nothing from the setting, and says so only for a value you set for that core or one
  of its systems, as for an app.
- **The mapping is general:** any setting, any option. Resolution is the only use these pieces make of it.

### A frame size that depends on an option

A core's stored frame is the one it draws with every option at its default, and whole-number scaling goes by it. Once
you can set options, that can be wrong: Genesis Plus GX with its overscan on draws a larger frame. The `Spec`s already
tie each size to the option defaults it rests on, as patterns over the options file. Those become plain facts: a
size's entry lists the options it was read at, checked against the options the same scan read.

Where an option in effect for a system isn't the value its size was read at, the rule has no size to go by: whole
steps are off there, with the note it gives today for a size it doesn't know, naming the option.

## 5. Built-in values (decision 4)

- **No option gets a built-in value of its own.** The neutral default is the core's. A value someone tuned on one
  device belongs in that model's profile, and reap has seen none. The profiles can hold `cores.<core>.options` from
  the day this is built, which is where one goes when there is one.
- **The resolution mapping is the one thing that acts by default,** since both chipset profiles set
  `display.resolution_scale: auto` already:

  | core | Snapdragon 865 (ceiling 2) | Snapdragon 8 Gen 2 (ceiling 4) |
  |---|---|---|
  | mupen64plus_next | `640x480`, its own default: nothing written | `1280x960` on a 960-line picture (the Nova); unmeasured |
  | virtualjaguar | `2x`; unmeasured | `2x`, the most it has; unmeasured |
  | yabasanshiro | nothing: its games have no one size | the same |

  Recommended: let the rule reach the N64 core, as the research's answer 11 asked, and hold the Jaguar core at its own
  `1x` with a built-in ceiling of 1 for it in both chipset profiles until someone has tried `2x`: nothing read here
  says what it costs.

## 6. One `plan`, start to finish

An RP5 (Snapdragon 865, 1920x1080) with every system enabled, RetroArch started and a Genesis game played once, and
this config. Worked through by hand, not output.

```yaml
cores:
  gambatte: {options: {gambatte_gb_colorization: internal, gambatte_gb_internal_palette: GB - Pocket}}
  mupen64plus_next: {settings: {display: {resolution_scale: 3}}}
systems:
  sega_game_gear: {options: {genesis_plus_gx_lcd_filter: enabled}}
```

```
retroarch
  Gambatte/Gambatte.opt (new)                  gambatte_gb_colorization       (absent) -> 'internal'
  Gambatte/Gambatte.opt (new)                  gambatte_gb_internal_palette   (absent) -> 'GB - Pocket'
  Genesis Plus GX/gamegear.opt (new, starts as Genesis Plus GX.opt)
                                               genesis_plus_gx_lcd_filter     'disabled' -> 'enabled'
  Mupen64Plus-Next/Mupen64Plus-Next.opt (new)  mupen64plus-43screensize       (absent) -> '960x720'
retroarch (systems.nintendo_64) display.integer_scale: the size mupen64plus_next draws at isn't known with mupen64plus-43screensize at 960x720
```

- **No file for the Game Boy or the Game Boy Color:** both want what Gambatte wants.
- **No file for the Genesis or the other three systems on Genesis Plus GX:** the core's file is left as RetroArch wrote
  it.
- **Without the N64 line,** nothing is written for the N64 core here: the rule gives 2, which is its default.
- **A second `plan` lists nothing.** After a Game Boy game, `Gambatte.opt` holds all 32 of its options, and a third
  `plan` still lists nothing.

## Device checks

None is proposed. An options file written over adb for a core and for a ROM folder was seen to be read (the case
set's last row), and RetroArch saving over a file adb made was seen on the RP5 (`docs/topics/devices.md`, results).
What a subset file does to the options it lacks is RetroArch's source, cited above.

## The decisions that are yours

| | decision | recommended | its cost | the other way |
|---|---|---|---|---|
| 1 | an option your config names, changed in RetroArch's menu | reap leaves it and says what differs; changing the config's value writes again | a record of each option written, per device; options then behave like shader presets, and unlike every other key, until the follow-up that adopts settings from a device | the config's value goes back at the next `apply`, as for any key |
| 2 | checking each core's options against the built core | yes | the maintainer's scan downloads 24 core files; a scan can stop on a day the source and the nightly build differ; it is certain only one way round | the build files alone, each flag tied to its line |
| 3 | the arcade cores and Neo Geo CD (fbneo, mame2003_plus, neocd) | a reader each, as a piece of its own; options only some games have are written; keys with a game's name in them refused | three more readers to keep working as those cores change, the largest two of the 24 | those three cores stay refused, with why |
| 4 | what the resolution rule does by default | the N64 core follows it; the Jaguar core is held at its own until tried | the N64 core at `1280x960` on the three 8 Gen 2 models with nobody having looked | both follow it; or neither until tried |

Decided here without asking, each small; say if you'd have one otherwise:

- a command that lists a core's options, `reap config options <core>`;
- `true`/`false` accepted for an option whose two choices are a pair reap knows;
- a new system's file starts as its core's file on the device;
- an option only some games have is written without a note;
- `global_core_options: true` isn't written to in the first pieces, and says so.

## Enforced by code, or convention

| | |
|---|---|
| an option and its value in your config exist | code: checked against the stored options when the config loads |
| a stored option is what the source declares at the stored commit | code: the reader, at every scan |
| a build flag is set, or isn't | a person, in the `Spec`; code holds each to its build-file line, and (decision 2) each key to the built core |
| the list read is the one RetroArch gets | code: chosen by type; two of a type stops the scan |
| no other file sends options | code: the sweep, within the folders the `Spec` names. A person names those folders |
| a list of choices isn't changed at run time | a person, in the `Spec`, tied to a line. Nothing finds a new case but an empty or one-choice list |
| the installed core has the stored options | nothing: nightly builds, and no commit in a built core |
| a mapping's option and values exist | code: checked against the stored options; Broken at a scan |
| which option a setting should set, and which value is which scale | a person, in the mapping, under review |
| a system's file carries its core's options too | code: one function gives the options in effect for a level |
| an option changed on the device is left (decision 1) | code: the record in `state.json` |
| the ceilings suit each chip | nothing: unmeasured, as the apps' are |

## Not in these pieces

- A file for one game, and so any key with a game's name in it.
- RetroArch's one file for every core (`global_core_options`).
- An option that shows or hides others: reap knows every option and not which the menu hides.
- The N64 core's second size, its other renderers' scales, and any setting but resolution reaching an option.
- Working out a frame size from an option's value: with the option changed, the size is unknown.
- Reading back what you set on the device into the config: the follow-up already in the backlog.
- The nightly scan (spec.md, Maintenance), which is what would make the drift between stored and installed small.

## The pieces, in build order

Each gets a plan of its own. Sizes are against reap's earlier plans: small is a day's plan like the screen facts,
large is one like the display settings.

| | piece | size | needs | after it |
|---|---|---|---|---|
| 1 | the reader, the `Spec`s' options part for 21 cores, the stored options, the report | large: the reader is one, but 12 cores' flags are each found and tied to their build files, and 7 cores' files are each a shape of their own | | reap's data holds 21 cores' options; nothing changes for a user |
| 2 | the check against the built core (if decision 2 is yes) | small to medium | 1 | the flags are checked against what reap installs; handy is six or seven |
| 3 | the config: both `options` maps, their checks, `reap config show`, `reap config options` | medium | 1 | a config naming options loads and is checked; `plan` says they aren't written yet |
| 4 | writing: the two files, what a new one starts as, the record (decision 1), the notes | medium to large | 3 | **usable:** options for 21 cores and their systems |
| 5 | frame sizes that know their options | small to medium: the ties exist as patterns in 24 `Spec`s | 1, 4 | whole-number scaling can't go by a size an option has changed |
| 6 | the mapping per core, the rule's three additions, the three mappings, Broken in the report | medium | 4, 5 | the N64 core's resolution follows the screen |
| 7 | the readers for fbneo, mame2003_plus and neocd (if decision 3 is yes) | medium each for the first two, small for neocd | 1 | all 24 cores |

7 depends only on 1, so it can run beside 3 to 6.

Docs each piece changes, when it's built: `spec.md` (the status, features 12 to 14, Planned), `settings.md`,
`scanning.md` (Cores), `writing.md`, `configuration.md`, `cli.md`, `defaults.md`, `architecture.md`.

## What this design leaves open

- Whether a key is findable in a built core: piece 2 looks first.
- How much source the sweep for other files has to fetch in the three largest trees (fbneo, mame2003_plus,
  vice_x64sc): piece 1 measures it before choosing the folders.
- The exact conditions fbneo sends each of its 23 under: piece 7 stores only that there is one.
- Whether plain keys in other files should also be left when changed on the device: decision 1 covers options only.
