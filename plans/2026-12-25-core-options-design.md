# Core options: a design view

What this is: the design of core options in reap, for the user to approve. How a config sets a RetroArch core's own
options, how reap knows each core's options and their values, and how it writes them. Written on 2026-12-25 from the
research (`tasks/2026-12-22-core-options-read.md`, "the read", and section 3 of
`tasks/2026-12-22-display-shaders-core-options-research.md`, "the research"), reviewed by a subagent that saw none of
the conversation behind it (`tasks/2026-12-25-core-options-design-review.md`, "the review"), and revised here to its 43
findings. The user answered its three decisions on 2026-12-25 18:45 CST ("The decisions that are yours"), each as
recommended. **The user approved the design as a whole on 2026-12-25 18:51 CST** ("Yes", to "Approve the core options design
so its seven pieces can be planned?"). Nothing is built; each piece gets a plan of its own.

What is settled and not reopened, from the user's answers to the research (2026-12-22):

- **Answer 10:** a system takes options too, `systems.<system>.options`, written as its core's with the system's laid
  over them.
- **Answer 11:** a mapping per core says which of a core's options one of reap's settings sets, starting with the
  resolution of the N64, Saturn and Jaguar cores, so they follow answer 9's rule.
- **Answer 9:** resolution fits the screen under a ceiling per chipset; the ceilings are unmeasured and corrected as
  each is tried.

What it gives you that you can't do today:

- name any option of a core in your config, for the core or for one system on it, and have it checked before anything
  reaches a device and written with every other setting;
- see each core's options, their choices and their defaults from reap, without opening RetroArch;
- have the N64 and Jaguar cores' resolution follow the screen, as the standalone 3D apps' does. That needs the
  model's screen to have been read, which today is true of the RP5 alone.

## The case set

Measured, not remembered. Each row says where from.

| | |
|---|---|
| cores, and the systems on them | 24 cores, 33 systems. 18 cores run one system; 6 run more: genesis_plus_gx 5, and fbneo, gambatte, mednafen_ngp, mednafen_pce_fast and mesen 2 each (`src/reap/data/defaults.yaml`, counted 2026-12-25) |
| options | 778, with handy counted as 6, at the commits the read names. 16 of the 24 cores' stored commits have moved since (all but a5200, handy, mednafen_ngp, mednafen_supergrafx, mesen-s, neocd, pokemini and prosystem), so every count and line number here is the read's, and a scan today may differ |
| the three forms | v2 (20 cores), v1 only (mednafen_vb, pokemini), `retro_variable` only (mesen-s, yabasanshiro) (the read, "Tally of forms") |
| where they are declared | 17 cores in a file named `libretro_core_options.h`; 7 elsewhere: fbneo, mame2003_plus, mesen-s, neocd, stella, vice_x64sc, yabasanshiro |
| two lists in one file | bluemsx, mednafen_ngp, prosystem (a v2 list and a hand-written v1 one), stella, neocd. They can disagree: bluemsx's v1 list has an option its v2 lacks; neocd's two give one option different defaults |
| an `#if` decides a row, a value, a default or a key | 12 cores: fbneo, gambatte, genesis_plus_gx, handy, mame2003_plus, mednafen_vb, mgba, mupen64plus_next, picodrive, pokemini, vice_x64sc, yabasanshiro. Each needs to know what the Android arm64 build defines. The read's answers are judgements from build files; no built core was looked at |
| text from another file | key prefixes (mame2003_plus, mupen64plus_next), whole lists of values (fbneo, vice_x64sc), C++ constants for keys and values (mesen-s, neocd), a gate worked out in a header the options file doesn't include (mednafen_vb) |
| no list to read | fbneo and mame2003_plus keep one struct per option and choose which to send in code; neocd builds each by a function call |
| options sent only under a condition | fbneo: 23 of its 37, some by the game and two by what the frontend supports; mame2003_plus: 30 of its 51 slots, by the game |
| keys made when the core runs | five families of fbneo's (DIP switches, cheats, IPS patches, RomData, PGM2 cards) and eight clock-scale slots of mame2003_plus, seven of them among its 30 |
| choices made when the core runs | `neocd_bios` and `vice_cartridge` (files on the device), `virtualjaguar_netlink_host` (other players on the network), six kinds of fbneo option (worded in RetroArch's language, defaults too), 39 `vice_mapper_*` and `mgba_gb_colors` (filled from a table in the source) |
| declarations that aren't well formed | a default left out (14 of mupen64plus_next's, `vice_cartridge`) or not among the choices (`genesis_plus_gx_overclock`, `picodrive_fmchip`, `bluemsx_additional_cart`). RetroArch then starts at the first choice (`core_option_manager.c:991-1029` at `v1.22.2`) |
| words for yes and no among the choices | `enabled`/`disabled`, `Enabled`/`Disabled`, `ON`/`OFF`, `On`/`Off`, `on`/`off`, `True`/`False`; some options have such a pair and a third choice (`bluemsx_overscan`, `stella_phosphor`), and one has `off` with no `on` (`picodrive_ggghost`) (the read) |
| RetroArch's options files | four places in its stored scan (`src/reap/data/apps/retroarch.scan.json`): one per core, one per content folder, one per game, and one for every core. It reads one: the game's, else the folder's, else the core's (`runloop.c:1156-1231`). An option the file doesn't hold takes the core's default, not the value in a file further down (`core_option_manager.c:1031-1053`) |
| what turns them on | the folder's and the game's only while `game_specific_options` is true (its default); the core's only while `global_core_options` is false (its default) |
| what RetroArch writes | when a core closes, the file it read, with every option the core declared, keeping any other line (`runloop.c:1033-1081`). "Save content directory options" in its menu makes a folder's file the same way: every option at its current value (`runloop.c:4979-5045`). A core's first file is started from the one file for every core, with that core's options only (`runloop.c:1211-1231`, `core_option_manager.c:1114-1124`) |
| builds | 23 cores have one build; mupen64plus_next has two, for OpenGL ES 3 and 2. Every target model gets the first |
| what reap does today | refuses every `cores.<core>.options` (`config/validate.py`, `_check_options`); every core's stored facts hold `"options": null`; the settings step writes no options file, since it writes a per-core file only where the files stack (`settings/scoped.py:35-44`) |
| screens reap has read | the RP5's. The Nova's, the Thor's and the Pocket DMG's models files hold `"screen": null` |
| seen on a device | on a Nova, RetroArch's own `mGBA/mGBA.opt` holds 17 options, one line each, the read's count for that core; `global_core_options` is false and `game_specific_options` true there (`tasks/2026-12-25-nova-display-reads.md`). The earlier project wrote options files, and RetroArch's log named one in `config/Mupen64Plus-Next/` and drew at the size it set (Nova, 2026-09-17; `tasks/2026-12-22-old-project-survey.md:283`, `:354`) |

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

Who writes what. The options come from the scanner. What a person judges about a core's build (which flags are set,
which line fills a list at run time) is in the core's `Spec`, tied to the lines of source it rests on, so a release
that changes them stops the scan. A core's mapping is a person's judgement too, as an app's is: code checks that the
option and each choice it names exist, not that `2x` means twice.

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
- **Checked when the config loads,** against the stored options: an unknown option gets the closest name, a value that
  isn't one of the option's choices gets the list.
- **A system's option is checked against the core that system runs on,** once the tiers have merged. One that belongs
  to another of reap's cores, or a system that isn't on RetroArch, is not an error: it is unused, `reap config show`
  marks it, and `plan` notes it where the value is yours. Only a name no core has is refused. The waterfall has no
  unset, so an error here would make every switch of a system's core fail on a line a profile set, which is why a
  leftover `core` is ignored today (`docs/topics/configuration.md:151-154`).
- **A value is matched as you'd expect to write it.** Text as it is. A number to the choice that reads as that number
  (`60`, `1.0`). `false`, and YAML's other words for it (`off`, `No`), to the option's one choice that is a word for no,
  whatever else the option offers; `true` the same. An option with no such choice, or two, takes neither.
- **A number that is no choice is refused with a hint to quote it,** since YAML turns `4:3` into one before reap sees
  it.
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

1. **The lines the build compiles, within the list being read and the definitions it takes text from.** `#if`,
   `#ifdef`, `#elif` and `#else` are followed by C's rules. A directive is always a line of its own, so this works
   where it cuts a row, one choice, a default, or the middle of a text. Directives elsewhere in the file aren't the
   reader's business, so a name such as `HAVE_NO_LANGEXTRA`, which only chooses the call that sends the list, needs
   no ruling. The shared reader (`scan/apps/cpp.py`) refuses a name the file itself defines
   (`compiled_lines`, `:90-92`); it is extended to follow such a definition, which genesis_plus_gx needs.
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

Each name such a directive asks about has to be settled, one of four ways:

- **Set by this core's build:** in its `Spec`, with the line of the build file that sets it (a file and a pattern that
  must match one place, as the frame sizes' lines are tied today).
- **Not set by this core's build:** in its `Spec`, with the build files that must not hold it. Another platform's
  name (`PS2`, `_3DS`, `__IOS__`) goes this way too, for each core that asks about it: no shared list of them.
- **Worked out from other names,** in the file or in a header the `Spec` names: read as the compiler would, from the
  names already settled. genesis_plus_gx does it in the options file; mednafen_vb in a header that file doesn't
  include.
- **Android's own:** `ANDROID` and `__ANDROID__`, which the toolchain sets for every Android build. This short list is
  the one thing here that is typed and held to no line.

A name none of these settles stops the scan. So does a tie that no longer matches. That is the difference from the
read's prototype, which had the flags typed in with nothing holding them to the build files.

### What the reader stops on

Each is a scanner problem naming the file and line; nothing is guessed, and the core keeps its stored options.

- a name in a directive that nothing settles;
- a name in a row that has no text: an undefined one, a macro that takes arguments, an expression. The prototype's one
  silent error was a list of choices read as empty for this reason;
- a list of choices that is empty or has one choice, unless the `Spec` says how the core fills it (below);
- two lists of the type the frontend gets, in one file;
- a row with the wrong number of fields for its layout, or a key twice;
- **another file that sends options.** A core hands its options to RetroArch through five named calls
  (`RETRO_ENVIRONMENT_SET_CORE_OPTIONS`, `_INTL`, `_V2`, `_V2_INTL`, and `SET_VARIABLES`). The scan reads every C and
  C++ file in the core's tree and stops on one that makes such a call and isn't the file it reads or one the `Spec`
  lists as passed over, with why. A line that only defines one of those names (each core carries its own
  `libretro.h`) isn't a call, and the two calls that show and hide options aren't among the five.

The sweep takes the whole tree, so "no other file sends options" isn't left to a person's choice of folders. Its cost
is fetching each tree's source once, the largest three (fbneo, mame2003_plus, vice_x64sc) included; the cache keeps
what it fetched, so a later scan fetches what changed. A folder a `Spec` leaves out is listed there with why, like a
file passed over.

What that doesn't catch, said plainly: a core that starts changing a list of choices while it runs, in a way no line
the `Spec` is tied to shows. reap would then refuse a value the core takes, or accept one it has dropped.

### Choices the core makes when it runs

The `Spec` says so for each such option, tied to the line that does it:

- **From a table in the source** (`mgba_gb_colors`, from `_colorPresets`): the `Spec` names the table, and the choices
  are read from it.
- **From anything the source can't say** (files on the device, the network, RetroArch's language; and the 39
  `vice_mapper_*` options, whose list is filtered in code): the option is stored as **open**. reap writes a value for
  it as you typed it, and `plan` says it can't check that value.

### The three cores with a reader of their own

| core | its reader takes | and |
|---|---|---|
| fbneo | each `var_fbneo_*` struct, in the v2 layout, that `set_environment()` sends, under a condition or not | follows the lines that overwrite a text from the language table, with the table's English row; the options so overwritten are open |
| mame2003_plus | each `option_def_*` struct with a key of its own, through the `APPNAME` macro, and the slot it's put in | |
| neocd | each `fillBasicOption(…)` call, with the constants it names | `neocd_bios` is open |

- **An option sent only under a condition is stored like any other, and written.** RetroArch keeps a line the running
  core didn't declare (`runloop.c:1033-1081`), so the value waits in the file for a game that has the option. reap
  doesn't record which options these are: nothing would act on it.
- **A key the core makes when it runs is refused, by its family, with why:** fbneo's five families and mame2003_plus's
  clock scales. Each belongs to one game or one set of files, and reap writes no file for one game. The `Spec` lists
  the families as not read, each tied to the line that builds its keys, and the refusal comes from that list.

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

| field | holds | who uses it |
|---|---|---|
| `options` | every option the Android arm64 build declares, by its key, one per line, sorted; `null` for a core whose options aren't read | the config's check; the settings step |
| `label` | the option's plain name in RetroArch's menu, not the shorter one it shows under a category | `reap config options`; error messages |
| `values` | its choices in the core's order, each with the menu's own word for it where the core gives one. The same pairs a stored scan's key has | the check of a value; the list |
| `default` | the choice RetroArch starts at | what a key a file lacks compares as; what counts as nobody's choice (section 3) |
| `open` | `true` where the core makes its choices when it runs, so `values` isn't the whole of them; left out otherwise | the check lets any text through; `plan`'s note |

- **`open` is a new field, not a new value of an old one.** It says something the core does with the option, seen
  from the core, which is the point of view `label`, `values` and `default` share.
- **No `format` change:** the file is reshaped without a bump, as agreed until reap's first release.
- **Handy has six here, or seven.** `handy_gfx_colors` sits behind `FRONTEND_SUPPORTS_XRGB8888`, which the Android
  build file doesn't set and the desktop one does. The sample takes the read's judgement; the check below is what
  would settle it.
- **mupen64plus_next's options are read for the build every target model gets,** the first in its `builds`. A device
  that gets the other is checked against the same list; a line its core doesn't know does no harm.

### The check against the built core (decision 2)

Every `#if` judgement above rests on build files. The file reap actually installs can check them: an option's key is a
piece of text in the built core.

- `reap-scan cores` downloads the arm64 core from the libretro buildbot, where the cores step gets it, into a cache of
  its own, and looks for each key as a whole text (`handy_frameskip` is also the start of another key).
- **A key the reader kept that isn't in the built core stops the scan.** Either reap thinks the build has an option it
  hasn't, or the source moved after the nightly build, which clears at the next one. Every key missing at once is a
  wrong prefix, and the report says that apart.
- **A key the reader dropped that is in the built core is reported for a person:** a core can read an option by name
  that this build never declares (mupen64plus_next does, for two). The `Spec` then lists it with the line that reads
  it.
- It says nothing of an `#if` around a choice or a default: those words (`enabled`, `16bit`) are everywhere.

So it is strong evidence, not proof, in both directions. One thing isn't known and is looked at first: that a key is
plain text in the built file. It should be, since each is a C text literal. The piece starts by looking for
`handy_gfx_colors` in Handy's, which also answers six or seven. If keys aren't findable, the piece is dropped and the
build files stand alone.

### A new release

Cores have no releases: the newest source is the head of the branch the buildbot builds.

- **`reap-scan cores scan`** reads the options there and compares them with the stored ones: an option is New or Gone;
  a label, a choice, a default or `open` that differs is Changed, with the file and line.
- **Broken,** which a core's report never was: an option or a choice that has gone and that reap's own data uses, in a
  core's mapping (section 4), as a built-in value, or as an option a frame size was read at. `accept` refuses while
  anything is Broken.
- **Until a scan is accepted, reap goes by the stored options.** Your own config is checked against them on every
  `plan`.
- **The stored commit and the installed core drift apart:** the buildbot builds nightly, and nothing tells reap which
  commit a built core came from. An option the installed core has dropped sits unused in its file. A choice it has
  dropped is put back to the default by RetroArch when the core closes (`core_option_manager.c:1036-1053`,
  `:1890-1903`), which the next `plan` sees and says (section 3).

## 3. How an option is written

RetroArch's options files are places in its stored scan already, with `keys_from: cores`. The settings step doesn't
write them today, because it writes a per-core file only where the files stack. These don't: RetroArch reads one. So
the rule is the one a shader preset has: **a level's file carries everything wanted at that level and below it.**

| file | holds | a key it lacks compares as | created when |
|---|---|---|---|
| the core's, `<library_name>/<library_name>.opt` | the options in effect for the core | what RetroArch would start it at: the value in its one file for every core where that has one, else the core's stored default | a wanted value isn't that |
| a system's, `<library_name>/<folder>.opt` | the options in effect for the system, the core's among them | before it exists: what the core's file gives. Once it exists: the default, since RetroArch no longer looks below | a value wanted for the system isn't what the core's file gives |

- **reap changes only the options in effect, and leaves every other line.** After a game, RetroArch has rewritten the
  file with every option the core has; the ones nobody named stay as RetroArch and you left them.
- **A system gets no file of its own while it wants what its core wants.** 18 cores run one system, so
  `cores.<core>.options` and the core's file serve them.
- **A new system's file starts as the core's file on the device, line for line, with the system's values laid over.**
  That is what RetroArch's own "Save content directory options" writes. Without it, creating the file would put every
  option you had changed for the core in RetroArch's menu back to its default for that system, unseen. `plan` says
  where the file starts from.
- **From then on the system's file is on its own.** An option you change in RetroArch's menu while playing a Genesis
  game goes into the core's file and no longer reaches the Game Gear. That is how RetroArch treats a folder's file,
  and it follows from answer 10. `cores.<core>.options` in your config still reaches both.
- **A new core's file starts from RetroArch's one file for every core,** where a device has one: that core's options
  from it, by the stored list, as RetroArch itself starts it.
- **A system's file that was on the device before reap** is managed, since it hides the core's. What is written into
  it is decision 1's matter.
- **Written with RetroArch closed,** as every file is, then read back. RetroArch holds a running core's options in
  memory and writes them over the file when the core closes.
- **A game's file, and a folder's that isn't an enabled system's,** are read by name and never changed. Where reap
  wants options for that core: `retroarch: <path> is the options file for the games it covers; reap leaves it`.
- **A game in a subfolder of its system's folder takes the core's file,** as it takes the core's override. For the
  Famicom Disk System that is the usual case: copy-library puts its games in category folders
  (`tasks/2026-12-22-copy-library-facts.md:101`), and it shares Mesen with the NES. The `plan` line that creates a
  system's file says it covers the games directly in that folder.
- **Pokémon Mini,** whose folder is its core's name but for case, has one file, the core's, with the system's values:
  the ruling for its override, applied here. It is the only such system of the 33.
- **With `game_specific_options` false,** a system's file isn't read. reap writes none, and notes the systems whose
  options then can't differ from their core's.
- **With `global_core_options` true,** a core's own file isn't read: its options are in the one file for every core.
  RetroArch would still read a folder's file then. The first pieces write no options at all on such a device, and
  `plan` says which cores and systems that leaves out.
- **An open option, on the `plan` that writes it:** `…: reap can't check this value; the core makes its list when it
  runs`.

### When the device and the config disagree (decision 1)

You try values in RetroArch's menu while a game runs, and RetroArch saves them when the core closes. Proposed: reap
keeps, for each device, file and option, the value it last wrote there or found there already as wanted. The record
goes when RetroArch is reinstalled, as a shader preset's does (`src/reap/state.py:106-113`).

**A value you named** for that core, in the core's file, or for that system, in the system's:

| the file holds | reap |
|---|---|
| the wanted value | nothing; records it |
| anything else, and reap has no record for this option here | writes the wanted one; `plan` shows old → new first |
| anything else, and your config's value isn't the one on record: you changed the config | writes the new one |
| anything else, and your config's value is the one on record | leaves it, with a note on every run |

**A value nobody typed for that file:** one a rule worked out, a built-in one, or a core's option carried into a
system's file that was on the device before reap.

| the file holds | reap |
|---|---|
| the wanted value | nothing; records it |
| no line for it, or the option's default, and reap has no record | writes |
| the value on record, and the wanted one differs now (a ceiling was corrected, the screen was read) | writes |
| anything else | leaves it, with a note on every run |

The notes say what reap sees:

```
retroarch: Gambatte/Gambatte.opt gambatte_gb_internal_palette was changed on the device ('GB - Light'; your config gives 'GB - Pocket'); reap leaves it
retroarch: Mupen64Plus-Next/Mupen64Plus-Next.opt mupen64plus-43screensize is '960x720' on the device (reap works out '1280x960'); reap leaves it
retroarch: Gambatte/Gambatte.opt gambatte_gb_internal_palette is back at its default ('GB - DMG'; reap wrote 'GB - Pocket'): set on the device, or the installed core doesn't take 'GB - Pocket'; reap leaves it
```

- **So reap never writes the same value twice over a change made on the device,** and never writes a value nobody
  typed over one somebody chose. To keep what you found on the device, write it in the config and the note goes. To
  have reap write a worked-out value over yours, name the option in the config.
- **The third note is how a run sees a core that has dropped a choice:** RetroArch puts the option back to its
  default when the core closes.
- **This changes answer 10's "each run"** for an option changed on the device, on the strength of the later ruling
  for shader presets ("leave it", 2026-12-24).
- **The other way** is what reap does with every other key in a file today: the config's value, typed or worked out,
  goes back at the next `apply`, shown by `plan` first, and nothing is recorded.

## 4. Options beside the settings reap has

### Which wins

One option, for one system, can be set four ways. Most specific first, and yours before any built-in one at every
step (the rule every setting follows):

1. `systems.<system>.options`
2. a setting reap maps to the option, set under `systems.<system>.settings`
3. `cores.<core>.options`
4. that setting, set for the core, for RetroArch, or under `settings:`

So **the option named directly wins at its own level, and a more specific level wins over a less specific one.** This
is the rule an app's own key has against a setting that writes the same key (`docs/topics/settings.md:397-398`). Where
an option you named beats a setting you also set, `plan` names both, as it does there.

### A core's mapping

A new file for a core that needs one, `data/cores/<core>.yaml`, beside its stored facts. A maintainer writes it, as
an app's mapping; three cores get one in these pieces.

```yaml
# mupen64plus_next.yaml
settings:
  display.resolution_scale:
    option: mupen64plus-43screensize
    values: {1: 320x240, 2: 640x480, 3: 960x720, 4: 1280x960, 5: 1600x1200, 6: 1920x1440, 7: 2240x1680, 8: 2560x1920}
    others: [1440x1080, 2880x2160, 3200x2400, 3520x2640, 3840x2880]

# virtualjaguar.yaml
settings:
  display.resolution_scale: {option: virtualjaguar_internal_resolution, values: {1: 1x, 2: 2x}}

# yabasanshiro.yaml
settings:
  display.resolution_scale: {option: yabasanshiro_resolution_mode, values: {1: original, 2: 2x, 4: 4x}, others: [720p, 1080p, 4k]}
```

- **`values` gives the option's choice for a scale; `others` lists its choices that are no scale from 1 to 8.** Every
  choice of the option has to be in one or the other, so a choice a release adds stops as Broken until someone says
  which it is. An app's mapping needs no `others`: its rule is that a number setting's line covers every number, or
  uses up every choice (`src/reap/appdata/mapping.py:680-703`), and a core's option can do neither.
- **Checked against the stored options** when reap's data loads and at every scan: the option is there, each value
  named is one of its choices, and the option's default is among `values`.
- **A scale the line doesn't give** (3 for the Saturn, 3 to 8 for the Jaguar) is one the core hasn't got: for a number
  you set, `plan` notes `… display.resolution_scale: it has no 3` and writes nothing.
- **The N64 sizes are from its header at its stored commit** (`libretro/libretro_core_options.h:87-109` at
  `8623e490`): 13 of them. `1440x1080` is four and a half times; name it directly to have it.
- **`auto` is worked out by the rule the apps use** (`resolution_fit`), with what a core adds, in this order:
  1. the core's 1x height is the stored frame's height over the scale the option's default maps to. The N64 core's
     frame is 640x480 at a default of `640x480`, which the line gives as 2, so 1x is 240 lines;
  2. the scale wanted is the smallest whose multiple of that reaches the target, as for an app;
  3. of the scales the line gives that are no higher than the ceiling, the lowest that is at least the one wanted,
     else the highest;
  4. a core with no one size gets nothing from `auto`. That is the Saturn's, which answer 11 named: its stored frame is
     `null`, since each game has its own. A number you set is written as its line gives it.
- **The frame at a mapped scale is the 1x frame times the scale,** which is what the line says of the option. So
  whole-number scaling goes on working when the resolution changes: the N64 core at `1280x960` on the Nova's 1280x960
  screen fits once and fills it.
- **The ceilings are the settings you have:** `display.resolution_scale_max`, for one core under
  `cores.<core>.settings`.
- **One option per setting.** The N64 core has a second size for a 16:9 picture and other ways to scale; someone who
  switches its aspect names those options directly.
- **A core with no line** takes nothing from the setting, and says so only for a value you set for that core or one
  of its systems, as for an app.
- **The mapping is general:** any setting, any option. Resolution is the only use these pieces make of it.

### A frame size that depends on an option

A core's stored frame is the one it draws with every option at its default, and whole-number scaling goes by it. Once
you can set options, that can be wrong: Genesis Plus GX with its overscan on draws a larger frame. 18 of the 24
`Spec`s already tie a size to the option defaults it rests on, as patterns over the options file. Those become plain
facts: a size's entry lists the options it was read at, checked against the options the same scan read.

Each such option is judged by the value in effect for the system: the one reap wants, else the one the file on the
device holds, else the default. Where it isn't the value the size was read at, and no mapping gives the frame (above),
the rule has no size to go by: whole steps are off there, with the note it gives today for a size it doesn't know,
naming the option. So overscan turned on in RetroArch's menu counts too.

## 5. Built-in values

- **No option gets a built-in value of its own.** The neutral default is the core's. A value someone tuned on one
  device belongs in that model's profile, and reap has seen none. The profiles can hold `cores.<core>.options` from
  the day this is built, which is where one goes when there is one.
- **The resolution mapping is the one thing that acts by default,** as answers 9 and 11 settled, since both chipset
  profiles set `display.resolution_scale: auto` already:

  | core | Snapdragon 865 (ceiling 2) | Snapdragon 8 Gen 2 (ceiling 4) |
  |---|---|---|
  | mupen64plus_next | `640x480`, its own default: nothing written | `1280x960` on a 960-line picture (the Nova) |
  | virtualjaguar | `2x` | `2x`, the most it has |
  | yabasanshiro | nothing: no one size | the same |

- **All of it unmeasured,** as the apps' ceilings are. What `2x` does in the Jaguar core is the least sure: its games
  set their own size and it doubles a few already (`docs/topics/scanning.md:609-611`). A ceiling for one core is one
  line in a profile when someone has tried.
- **It acts only where the model's screen has been read,** which today is the RP5: there the Jaguar core goes to `2x`
  and the N64 core stays. The Nova, the Thor and the Pocket DMG get nothing from it until each is probed
  (`reap-scan models probe --screen`, in the backlog).
- **It never replaces a size chosen on the device** (section 3, the second table).

## 6. One `plan`, start to finish

An RP5 (Snapdragon 865, 1920x1080) with every system enabled, RetroArch started and a Genesis game played once, and
this config. Worked through by hand, not output; the Jaguar option is the read's, from before its stored commit moved.

```yaml
cores:
  gambatte: {options: {gambatte_gb_colorization: internal, gambatte_gb_internal_palette: GB - Pocket}}
  mupen64plus_next: {settings: {display: {resolution_scale: 3}}}
systems:
  sega_game_gear: {options: {genesis_plus_gx_lcd_filter: enabled}}
```

```
retroarch
  Gambatte/Gambatte.opt (new)                  gambatte_gb_colorization            (absent) -> 'internal'
  Gambatte/Gambatte.opt (new)                  gambatte_gb_internal_palette        (absent) -> 'GB - Pocket'
  Genesis Plus GX/gamegear.opt (new, starts as Genesis Plus GX.opt; for the games directly in ROMs/gamegear)
                                               genesis_plus_gx_lcd_filter          'disabled' -> 'enabled'
  Mupen64Plus-Next/Mupen64Plus-Next.opt (new)  mupen64plus-43screensize            (absent) -> '960x720'
  Virtual Jaguar/Virtual Jaguar.opt (new)      virtualjaguar_internal_resolution   (absent) -> '2x'   (5 reaches 0.95 of 1080 lines; ceiling 2)
```

- **No file for the Game Boy or the Game Boy Color:** both want what Gambatte wants.
- **No file for the Genesis or the other three systems on Genesis Plus GX:** the core's file is left as RetroArch wrote
  it.
- **Without the N64 line,** nothing is written for the N64 core here: the rule gives 2, which is its default.
- **Whole-number scaling for the N64 goes by 960x720,** three times its 1x: one step is 66.7% of the screen, so it
  stays off, as it was at 640x480.
- **A second `plan` lists nothing.** After a Game Boy game, `Gambatte.opt` holds every option Gambatte has, and a
  third `plan` still lists nothing.

## Device checks

None is proposed. RetroArch reading an options file a tool wrote was seen (the case set's last row). RetroArch saving
over a file adb made was seen for a shader preset in the same config folder (the RP5, check 58 in
`docs/topics/devices.md`), not for an options file, which the Nova read still lists as open
(`tasks/2026-12-25-nova-display-reads.md:97-98`). I reason from the preset: same folder, same app writing, and
RetroArch itself wrote `mGBA.opt` there. If it were otherwise, an option changed in the menu wouldn't be saved for a
core whose file reap made, and `plan` would have to say so; the first `apply` on a device shows it either way.

## The decisions that are yours

| | decision | recommended | its cost | the other way |
|---|---|---|---|---|
| 1 | the device and the config disagree about an option | reap leaves what was set on the device and says what differs: it writes a value you typed the first time and whenever you change it, and a value nobody typed only over the default or its own last write | a record of each option written, per device; options then behave unlike every other key in a file, until the follow-up that adopts settings from a device; a value you typed still replaces the device's the first time | the config's value, typed or worked out, goes back at every `apply`, as for any key |
| 2 | checking each core's options against the built core | yes | the maintainer's scan downloads 24 core files; a scan can stop on a day the source and the nightly build differ; it is evidence, not proof | the build files alone, each flag tied to its line; or the options files RetroArch wrote on a device in use, which are the build really installed but only for cores someone has played |
| 3 | the arcade cores and Neo Geo CD (fbneo, mame2003_plus, neocd) | a reader each, as a piece of its own; keys made for one game refused | three more readers to keep working as those cores change | those three cores stay refused, with why |

**The user's answers** (2026-12-25 18:45 CST), each the option they chose on its card, in the card's words:

1. "Leave the device's": reap keeps what was set in RetroArch and says what differs; it writes a value typed in the
   config the first time and whenever it changes there; a value reap worked out never replaces one chosen on the
   device. Section 3's two tables stand.
2. "Check built cores": each scan downloads the 24 core files and looks for every option's name in them. Piece 2 is
   built.
3. "A reader each": fbneo, mame2003_plus and neocd each get a reader; keys a core makes for one game stay refused.
   Piece 7 is built.

Follows from what you decided, and may surprise:

- **Answers 9 and 11:** on the RP5 the Jaguar core goes to `2x` the first time, with nobody having tried it; the
  N64 core goes to `1280x960` on the three 8 Gen 2 models once their screens are read. The Saturn core gets nothing
  from `auto`.
- **Answer 10:** a system's options file, once made, no longer follows what you change for its core in RetroArch's
  menu.

Decided here without asking, each small; say if you'd have one otherwise:

- a command that lists a core's options, `reap config options <core>`;
- `true` and `false` matched to an option's own word for yes or no;
- a new system's file starts as its core's file on the device;
- a system's option for a core it no longer runs on is unused, not an error;
- which options only some games have isn't recorded;
- `global_core_options: true` isn't written to in the first pieces, and says so.

## Enforced by code, or convention

| | |
|---|---|
| an option and its value in your config exist | code: checked against the stored options when the config loads |
| a stored option is what the source declares at the stored commit | code: the reader, at every scan |
| a build flag is set, or isn't | a person, in the `Spec`; code holds each to its build files, and (decision 2) each key to the built core |
| `ANDROID` and `__ANDROID__` are set | typed, held to nothing |
| the list read is the one RetroArch gets | code: chosen by type; two of a type stops the scan |
| no other file sends options | code: the sweep of the whole tree, less the folders a `Spec` lists with why |
| a list of choices isn't changed at run time | a person, in the `Spec`, tied to a line. Nothing finds a new case but an empty or one-choice list |
| the installed core has the stored options | nothing at a scan. At a run, a dropped choice shows as an option back at its default |
| a mapping's option and values exist, and every choice is placed | code: checked against the stored options; Broken at a scan |
| which option a setting should set, and which choice is which scale | a person, in the mapping, under review |
| a system's file carries its core's options too | code: one function gives the options in effect for a level |
| a value set on the device is left (decision 1) | code: the record in `state.json` |
| a frame size is right for the options in effect | code: the options each size was read at, against the value in effect |
| the ceilings suit each chip | nothing: unmeasured, as the apps' are |

## Not in these pieces

- A file for one game, and so any key the core makes for one game.
- RetroArch's one file for every core as a place to write (`global_core_options`).
- Which options the menu hides, and which only some games have.
- The N64 core's second size, its other renderers' scales, and any setting but resolution reaching an option.
- A frame size for an option's value where no mapping gives it: with such an option changed, the size is unknown.
- Reading back what you set on the device into the config: the follow-up already in the backlog.
- Leaving other files' keys when changed on the device: decision 1 covers options only.
- The nightly scan (spec.md, Maintenance), which is what would keep the stored options close to the installed cores.

## The pieces, in build order

Each gets a plan of its own. Sizes are against reap's earlier plans: small is one like the screen facts, large is one
like the display settings.

| | piece | size | needs | after it |
|---|---|---|---|---|
| 1 | the reader, with the shared `#if` reader extended; the `Spec`s' options part for 21 cores; the sweep; the stored options; the report | large: the reader is one, but 10 of the 21 have flags, each found and tied to its build files, and 4 declare theirs in a main source file (mesen-s, stella, vice_x64sc, yabasanshiro) | | reap's data holds 21 cores' options; nothing changes for a user |
| 2 | the check against the built core (if decision 2 is yes) | small to medium | 1 | the flags are checked against what reap installs; handy is six or seven |
| 3 | the config: both `options` maps, their checks, `reap config show`, `reap config options` | medium | 1 | a config naming options loads and is checked; `plan` says they aren't written yet |
| 4 | writing: the two files, what a new one starts as, the record and its two tables (decision 1), the notes | medium to large | 3 | **usable:** options for 21 cores and their systems |
| 5 | frame sizes that know their options | small to medium: the ties exist as patterns in 18 `Spec`s, not all in one form | 1, 4 | whole-number scaling can't go by a size an option has changed |
| 6 | the mapping per core, the rule's additions, the three mappings, Broken in the report | medium | 4, 5 | the N64 and Jaguar cores' resolution follows the screen, on a model whose screen is read |
| 7 | the readers for fbneo, mame2003_plus and neocd (if decision 3 is yes) | medium each for the first two, small for neocd | 1 | all 24 cores |

7 depends only on 1, so it can run beside 3 to 6.

Docs each piece changes, when it's built: `spec.md` (the status, features 12 to 14, Planned), `settings.md`,
`scanning.md` (Cores), `writing.md`, `configuration.md`, `cli.md`, `defaults.md`, `architecture.md`.

## What this design leaves open

- Whether a key is findable in a built core: piece 2 looks first, and is dropped if not.
- Which of the six kinds of fbneo option the language table overwrites, by key: piece 7's reader lists them.
- Whether the Jaguar option is still there at its core's stored commit, which has moved since the read: piece 1's
  first scan says.
- Whether plain keys in other files should also be left when changed on the device.

## The review's findings, and what became of each

All 43 were checked against the source each cites. Finding 1 (16 commits, not three), 9 (`cpp.py:90-92`) and 21's
reinstall row (`state.py:106-113`) I re-ran or re-read myself; the rest I took on the citation. None is rejected.
Two are accepted another way than the review proposed, and say so.

| finding | what it said | what became of it |
|---|---|---|
| 1 | 16 cores' stored commits have moved, not three | the case set; the example no longer counts Gambatte's options |
| 2 | fbneo has five run-time families, one with no game's name in it | section 2: refused by family, from the `Spec`'s list |
| 3, 40 | the Nova's `mGBA.opt` is evidence, and a second way to check a build | the case set; decision 2's other way |
| 4 | what the old project's log showed | the case set's last row, reworded to the survey's lines |
| 5 | a mapping is a typed fact about a core | "Who writes what", under Pieces |
| 6 | an option for a system whose core changed must not be an error | section 1: unused, marked, noted where yours |
| 7 | which options take `true` and `false` | section 1: one rule, by the option's one word for yes or no; the case set lists the spellings |
| 8 | reap can't know YAML changed a value | section 1: a number that is no choice, with a hint |
| 9 | the shared `#if` reader refuses a name the file defines | section 2 and piece 1: it is extended |
| 10 | a gate worked out in another header fits none of the ways | the third way now takes a header the `Spec` names; the count of ways is right |
| 11 | names outside the list would need settling too | the reader follows only the directives in the list and the definitions it uses |
| 12 | the list of other platforms' names is typed and unchecked | no shared list: each goes as "not set by this core's build" |
| 13 | five calls send options, and definitions must be passed over | section 2 |
| 14 | `some_games` is wrong for several options, and only marks a list | the field is dropped: nothing acts on it. The review offered renaming it instead |
| 15 | fbneo overwrites defaults too, from a language table | its reader follows the overwrite with the English row |
| 16 | which of an option's two names is stored | the plain one |
| 17 | the built-core check is certain neither way; whole-text match | section 2: evidence, not proof; every key missing reported apart |
| 18 | a note for a device that gets the N64 core's other build | no note: one sentence |
| 19 | a run does see a dropped choice, and would misreport it | section 3's third note, and "A new release" |
| 20, 35, 39 | reap would overwrite a folder file you made, and a size you chose, on its first write | decision 1's second table: a value nobody typed is written only over the default or reap's own |
| 21 | the record's rule has holes | section 3: two tables; found-right is recorded; reinstall drops the record; per file and option; a worked-out value that changes isn't "your change" |
| 22 | decision 1 changes answer 10's "each run" | said in section 3 |
| 23, 24 | a new core's file against the one file for every core | section 3's table and its bullet: that core's options, by the stored list |
| 25 | Famicom Disk System games sit in subfolders | section 3, and on the `plan` line that creates a system's file |
| 26 | with `global_core_options` true a folder's file is still read | section 3 says so; the first pieces still write nothing there |
| 27 | the default N64 size would turn whole-number scaling off | section 4: the frame at a mapped scale is the 1x frame times the scale. The review offered this or naming the cost |
| 28 | frame sizes went by the config only | section 4: by the value in effect, the device's file included |
| 29 | the Saturn's line breaks the mapping convention it copies | section 4: `others`, and the core mapping's own rule |
| 30 | `reviewed` has no consumer | dropped |
| 31 | the rule's steps had no order; a default not in the line | section 4: ordered; the check requires the default among `values` |
| 32 | the mapping acts on no device but the RP5 today | "What it gives you", section 5, piece 6 |
| 33 | holding the Jaguar reopened answer 11, the cheaper way | the decision is gone: both follow the rule, as answered, with what is unsure about `2x` said |
| 34 | the Saturn gets nothing from `auto`, unlisted | section 4, and "Follows from what you decided" |
| 36 | "a second `plan` lists nothing" against a note that returns | the note is gone with 27 |
| 37 | the RP5 check was a preset, not an options file | "Device checks" says what it reasons from |
| 38 | decisions buried in the text | decision 1 covers the first two; 27 removes the third; the fourth is under "Follows from what you decided" |
| 41, 42 | piece 1's and piece 5's counts | 10 and 4; 18 |
| 43 | the sweep's folders were left to piece 1 | the whole tree, with its cost |
