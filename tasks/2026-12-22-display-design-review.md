# Review: the display design view, first pieces

Reviewed: `plans/2026-12-22-display-first-pieces-design.md` at commit `bce53cc` (479 lines), by a thread that saw none of
the conversation behind it. "L120" below is a line of that file. The research is
`tasks/2026-12-22-display-shaders-core-options-research.md`. Nothing in the design, the research, `docs/` or `src/` was
changed. The run's record is `tasks/2026-12-22-display-design-review-run.md`.

Grades: **wrong** (a fact, a number or a claim about reap that isn't so), **gap** (something a plan needs that the design
doesn't say, or leaves to the plan), **risk** (it may be right, and nothing shown says so), **minor**. Each finding ends
with the smallest change to the design that would settle it. The user's recorded answers aren't re-argued; where one
isn't carried out, conflicts with another, or rests on something that isn't so, the finding says which and it goes to
"For the user to decide".

## The case set

Established before the design was opened, from the sources named.

| | count | from |
|---|---|---|
| target models, built-in profiles | 4 model profiles (`thor`, `rp5`, `rp-nova`, `pocket-dmg`), none with a setting; 0 chipset profiles | `src/reap/data/profiles.yaml` |
| chipset families | 2: `snapdragon_865` (RP5), `snapdragon_8_gen_2` (Nova, Thor, Pocket DMG) | `defaults.yaml:26-32` |
| waterfall tiers | 7; `effective` then picks system, core, app, `settings`, in that order, from the merged result | `docs/topics/configuration.md:13-23`; `src/reap/config/settings.py:23-44` |
| screens reap's data holds | 0. The four models files hold `format`, `profile`, `probed`, `labels`, `switch`, `arrangements` | `src/reap/data/models/*.json` |
| screens in device output | 4 of 5: the RP5's, read by me today; the Nova's 1 and the Thor's 2 in the earlier project's captures; the Pocket DMG's none | `adb shell dumpsys display`; `retro-emulation-scripts/tests/fixtures/{nova,thor}/dumpsys-display.txt` |
| the RP5, read 2026-12-22 | `wm size` 1080x1920; `wm density` 360; one `DisplayDeviceInfo`, one mode, `fps=60.000004`; `mOverrideDisplayInfo … real 1920 x 1080 … rotation 1 … app 1920 x 972`; `installOrientation 0` | the connected device, model `Retroid Pocket 5` |
| the Nova's and the Thor's captures | Nova: 960x1280, modes 60 and 120, `installOrientation 3`. Thor: "Built-in Screen" 1080x1920 and "Screen-2" 1080x1240, each with modes 60 and 120, "Screen-2" with `FLAG_PRESENTATION`. Neither capture has an `mOverrideDisplayInfo` line | the fixtures above |
| systems | 49; 33 on RetroArch, on 24 cores; 16 on 14 standalone apps | `defaults.yaml:34-83`, counted by script |
| native sizes the earlier project recorded, for reap's 33 system and core pairs | 22 cited to the core's source; 2 to Wikipedia (`nintendo_64`, `sega_game_gear`); 4 it calls a choice (the two arcade systems, `snk_neo_geo`, and `atari_2600`'s height); 5 not recorded (`nintendo_nes`, `nintendo_famicom_disk_system`, `nintendo_super_game_boy`, `nec_turbografx_cd`, `sega_saturn`) | `retro-emulation-scripts/discovered/cores/<core>.json`, `natives`, by script |
| apps in the catalog | 22; 9 with a stored scan; 11 with a mapping (those 9, and DuckStation and NetherSX2, whose mapping is one `by_hand` block) | `defaults.yaml:85-119`; `src/reap/data/apps/` |
| stored scans' keys | RetroArch 5,541 (4,718 in `retroarch.cfg`); PPSSPP 958; Dolphin 904; ES-DE 204; Flycast 192; WatermelonDS 151; ARMSX2 124; melonDS 60; hakuX 35 | each `<app>.scan.json` |
| apps whose display keys adb can reach | 4: RetroArch (`retroarch.cfg`), Dolphin (`GFX.ini`, `Dolphin.ini`), PPSSPP (`ppsspp.ini`), Flycast (`emu.cfg`) | the scans' places |
| display keys in the private apps' scans | melonDS 3 (`video_filtering`, `video_internal_resolution`, `video_renderer`, each with a label); WatermelonDS those 3 and `dual_screen_integer_scale`; hakuX 3 (`aspect_ratio`, `render_scale`, `upscale_filter`, none with a label or values); **ARMSX2 none** (121 of its 124 keys are buttons) | the scans, by script |
| settings | 14, of 4 types (`button`, `enum`, `path`, `absolute_path`); every one has a built-in default, and validation requires one | `settings.json`; `appdata/settings.py:13`; `config/validate.py:397-403` |
| mapping lines today | 37 `settings` lines in 8 mappings, every one a hotkey or `controls.layout`; no built-in tier sets any `apps.<app>.settings` | `src/reap/data/apps/*.yaml`, `profiles.yaml` |
| tests | 1,780 passed, 1 skipped, on Python 3.13 and on 3.11 (`uv run --isolated --python 3.11 pytest -q`), on this branch as cut | run today |

## Findings, section by section

### The opening and "The case set" (L1-31)

Checked and right: L20 (4 models); L21-23 (the screens, against the RP5 and both captures: sizes, modes,
`installOrientation` 0, 3, 0, 0, `FLAG_PRESENTATION`, and that only the RP5's size as held was seen); L24 (`merge.py:14`,
`builtin.py:31-41`); L25 (33 on 24); L27 (14 settings, 4 types; `wanted.py:116`, `:293` and `:297` each read
`effective[name][0]` for any setting); L30; L31 (`mapping.py:526-527`).

- **0.1 minor (a count).** L26 says the earlier project recorded 25 sizes, 23 of them cited to source, and calls 3
  "a choice and not a fact". By its own records it is 22 cited, 2 Wikipedia and 4 choices: `stella.json` says of the
  Atari 2600's height "each title's frame sets [it] … so 240 is a choice for the rule". The design's table then uses
  that 240 as a fact (L268). *Change:* count `atari_2600` with the per-game systems, or say in section 2 that its 240 is
  the tallest frame and not what a game draws.
- **0.2 minor.** L3-5 and L478 make one design view and one plan of three pieces. The research's answer 12 records
  "Each piece gets its own design view and plan" (research L727-730). The pieces do depend on each other, so this may be
  what the user wants; it isn't said. *Change:* one sentence saying the three are one plan, and that the user agreed.

### Pieces (L33-60)

- **P.1 minor.** L60 lists seven docs. `docs/architecture.md` is an eighth: its modules table lists every module and
  data file (`architecture.md:81-86`, `:108-116`), `:51-52` lists what `reap.data` holds, and `CLAUDE.md` makes it the
  first thing read before code. *Change:* add it.

### 1. Screen facts (L62-134)

Checked and right: the two line shapes at L70-71 match all three device outputs; the fields at L111-122 can be filled
from them; `format` stays 1 (L113), which is the user's answer 1.

- **1.1 gap.** L113 and L470 say the four stored files are "rewritten by `accept`". `accept` copies a probe session from
  `var/probes/` and refuses a profile that has none (`src/reap/scan/cli.py:356-379`), and three of the four models
  aren't at hand. The loader refuses any file that isn't in the form `accept` writes
  (`docs/topics/scanning.md:698-699`), so all four must change shape in the same commit as the loader. *Change:* say the
  plan rewrites the stored files once with the new dump function, `screen: null` for the three, and that `accept` does
  it only for the RP5.
- **1.2 gap.** L131 with L294: a device with no `screen:` gets a note "for that app or system" for each derived value.
  `display.integer_scale` is `true` by default, so on every model without a profile, and on the Nova, the Thor and the
  Pocket DMG until each is probed, every `plan` prints one note per enabled RetroArch system and one per app. The
  controller's equivalent is one line for the device (`wanted.py:87`). *Change:* one note for the device.
- **1.3 risk.** L83-84: the size as held is "whatever the device is showing". On the RP5 `mOverrideDisplayInfo` also
  gives `app 1920 x 972`, the area inside the system bars. The rules take `real` (1920x1080) as what a picture can use.
  Whether RetroArch's picture gets the whole 1080 lines on these models was not seen on a device. *Change:* an open
  check in `devices.md`: with whole-number scaling on, the multiple RetroArch shows is the one the rule named.
- **1.4 minor.** L70: `supportedModes [...]` holds `alternativeRefreshRates=[…]` inside it in all three outputs, and
  the RP5's `displayId 0"` carries a stray quote, so the two patterns at L70-71 can't be read as written. L121 says
  rates are "rounded to two places" and the example at L104 holds whole numbers. *Change:* say the parser's test runs
  on the three real outputs, and what a rate of 60.000004 is stored as.

### 2. Native sizes (L136-177)

Checked and right: PokeMini's "3 times, not 13" on the Nova (L139-140); Flycast's 480 at
`core/ui/settings_video.cpp:157-164` at `v2.7` (L172, L176).

- **2.1 wrong (the design against itself).** L154 defines `size` as what "the core reports … at its default options",
  and L138 as "what RetroArch scales in whole steps". RetroArch scales the frame the core hands it, falling back to the
  reported base size (`gfx/video_driver.c:2432-2444` at `v1.22.2`). The table at L268 puts the N64 at 240 lines, which
  is the earlier project's Wikipedia figure for the console; its own note says "the core's 640x480 … is its render
  target, not the console's output". By L154 the N64's entry is 640x480, which is what the core reports
  (`libretro/libretro.c:145-149` at its stored commit). On and off don't change for it at 0.93; the multiples do (2x,
  2x, 1x). "Reports" is also two things: five cores report one size when a game loads and another while it runs (the
  appendix), Genesis Plus GX 256x192 at load and 320x224 running. *Change:* say the file holds what the core reports
  while a game runs at its default options, and make the table follow.
- **2.2 wrong.** L155 gives `shape` no source of its own: one `at` covers the size. The table's shapes are the
  research's assumption, "4:3 for a system that ran on a television, square pixels for a handheld" (research
  L120-121). Read from each core's source at its stored commit (the appendix), 13 of the 25 systems the design has a
  size for report another size or shape, and with `display.aspect: core` the reported shape is the one RetroArch uses. Game Gear
  reports 4:3, not 10:9 (`libretro/libretro.c:1251-1252`, Genesis Plus GX). Master System and SG-1000 report 1.524.
  PicoDrive reports square pixels for the 32X, 1.429. The PC Engine core draws 240 lines at 1.215, not 243 at 4:3. Six
  cells of the table at L259-269 then change (4.0). *Change:* `shape` cites its own line; Cost counts 30 shapes to read
  beside the 30 sizes; the table is rebuilt from what is read.
- **2.3 gap.** L156 and L165-166: `at` is a line "at the commit in the core's stored facts", and the YAML file holds
  no commit. `reap-scan cores accept` moves the stored commit (`docs/topics/scanning.md:478-482`), after which the line
  number points into a commit nothing records. The design names the gap and leaves it. The mapping's other hand-written
  facts say what they were checked on: `first_run` and `chords` carry `checked_on` (`scanning.md:347-348`). *Change:* the
  file carries the commit its lines were read at, and `reap-scan cores scan` says when the stored commit has moved past
  it.
- **2.4 for the user (two of their decisions meet here).** Answer 2 puts native sizes in a hand-written file. Three
  standing statements point the other way: `scanning.md:567-568` ("What goes into reap's data comes from the scanner,
  never from notes about the source, so it can be run again on the next release"), spec feature 13's why
  (`spec.md:258-261`), and the reason the user gave on 2026-10-13 for scanners over reading source by hand, "not
  repeatable". The
  alternative was put to them as "a scanner per core, which is 24 readers for one fact each" (L372-374). reap's core
  scanner is one reader with a `Spec` per core, and a `Spec` already takes a file and a regex for a value the code
  doesn't spell out (`src/reap/scan/cores.py:32-43`; mGBA's, FBNeo's). L163 also calls this "what a mapping is for";
  `scanning.md:27-28` and `:322-325` say a mapping holds what a maintainer decides and what a scanner can't read
  reliably. Not re-argued here: see question Q1.
- **2.5 gap.** L167, L294 and L453 disagree about a system that has no size by design. L167: scaling "stays off".
  L294: "the note says which is missing". L453: the three per-game systems are "listed in" a test. The settings step
  can't read a test, so an enabled arcade system prints a missing-size note on every `plan`. *Change:* say where the
  step learns a system has none on purpose, and that it then prints nothing.
- **2.6 minor.** L153 checks that "the system's `core` in `defaults.yaml` is this core". A config may put a system on
  another of reap's cores at any tier (`spec.md:107-109`): the Game Boy on mGBA then gets no scaling, and the check
  forbids the entry that would give it. *Change:* check that the system is one of reap's.
- **2.7 gap (deferred to the plan).** L176-177: PPSSPP's 272 and Dolphin's 528 are "to be cited in the plan". L175 says
  every app "with a `display.resolution_scale` or `display.integer_scale` line" has a `native_height`; RetroArch has
  such a line (L307) and none, and the six by-hand apps get such a line (L357-359) and none is named for them: see 5.4.

### 3. The settings (L179-240)

Checked and right: an enum may mix `auto` with numbers, since values are compared as text (`appdata/settings.py:32-34`,
`:55-57`) and a mapping's `values` takes number keys (`mapping.py:35-42`); `effective` leaves out a setting with no
value (`config/settings.py:21-22`, L221); the two profiles at L226-240 are in the shape `resolve.py:54-60` loads; the
numbers at L217-218 are the user's (answers 5 and 9, research answer 9).

- **3.1 gap.** L186 and L190-191 add three numbers that are a rule's inputs, not something an app holds. No app has a
  route for them, and the step notes every setting an app has no route for: `<app> <setting>: no key for it`
  (`wanted.py:175-202`; `docs/topics/writing.md:648-651`). On a device of a known chipset that is 3 notes for each of
  the 9 apps with routes, 27 a `plan`, before the 6 or more that the settings themselves add (RetroArch's
  `display.resolution_scale`, Dolphin's `display.integer_scale`, Flycast's `display.aspect`, and three for ES-DE, a
  frontend). A whole-mapping `by_hand` app lists every setting (`wanted.py:107-121`), so L358-359 as written prints
  `display.integer_scale_share = 0.93, in DuckStation's settings`. L220-222 covers only a setting with no value.
  *Change:* the settings list says which settings are a rule's inputs (the `derived` entry can name them), the step
  routes and notes none of them, and section 5 says what a frontend gets.
- **3.2 for the user (answer 6 against the waterfall).** L216 says a device with no known chipset "keeps each app's
  own". On a known chipset the built-in profile sets `display.resolution_scale: auto` and RetroArch's
  `display.backend: vulkan` (L229-238), and the waterfall has no unset (`configuration.md:84-86`; a YAML `null` is
  refused as a value, `appdata/settings.py:55-59`). So a user there can choose another value and can never get back to
  "not managed". Answer 6 turned down a `leave` value. The design's own task file knows the trap ("a tier that turned
  it on could never hand it back", on another setting). See question Q2.
- **3.3 for the user (new behaviour, not named).** L230-233 and L237-239 are the first built-in values under
  `apps.<app>.settings`. An app's setting beats `settings:` whatever tier each came from (`config/settings.py:23-44`;
  `docs/topics/settings.md:202-203`). So `settings: {display: {resolution_scale_max: 3}}` at the top of a user's config
  leaves Dolphin and ARMSX2 at the built-in 1, and `settings: {display: {backend: opengl}}` leaves RetroArch on
  Vulkan. `reap config show` names both rows; nothing warns. It reads as a built-in value beating the user's, against
  `spec.md:88-89`. See question Q3.
- **3.4 gap.** L217-218 give `display.resolution_target` and `display.resolution_scale_max` no built-in default. A user
  on an unknown chipset who writes `display: {resolution_scale: auto}` gives the rule nothing to work from, and the
  design doesn't say what `plan` does. The user's saturation answer was that shape: a neutral built-in value, and the
  device's own in its profile (research L670-677). *Change:* a neutral built-in default for both (1.0, and
  the top of the range), or the note `plan` prints.
- **3.5 gap.** L250 applies the ceiling inside the rule, so only to `auto`. Whether `display.resolution_scale: 4` with a
  ceiling of 2 is written as 4, capped, or refused isn't said, and the name reads as a limit on both. *Change:* one
  sentence.
- **3.6 minor (drift from the research).** L214 gives `display.filter` no default. The research's "The defaults"
  (L805), which L7-8 calls settled, has "aspect, filter: core, nearest … built-in defaults". The design's reason is
  sound (PPSSPP's and Flycast's own default is linear: their stored defaults are `1` and `yes`), and the change wasn't
  among the nine decisions. See question Q5.
- **3.7 minor.** `display.aspect`'s value `core` (L184) is RetroArch's word for who decides. For Dolphin it writes
  `0` ("Auto"), and a `by_hand` app would be told `display.aspect = core`. Answer 8 on names didn't cover it. See
  question Q7.
- **3.8 minor.** L189 makes the scale an enum of 1 to 8 so it can hold `auto`, and L191 makes its ceiling a whole
  number. Each file line then spells eight pairs (L315, L324) where Dolphin and PPSSPP write the number itself, since
  an enum's file route must give every value (`mapping.py:515-516`). Dolphin takes 1 to 12 and PPSSPP 1 to 10 (L340-341,
  both checked). *Change:* none needed; a "number, or a derived word" type would say it once.

### 4. The rules (L242-295)

Recomputed, every cell: the 27 on and off cells at L259-269 and the 9 resolution cells at L276-280 are right
arithmetic for the sizes and shapes the design assumed, and the rule's multiple equals the one RetroArch's own code
picks at its defaults
(`video_scale_integer_axis` 0 and `video_scale_integer_scaling` 0: `gfx/video_driver.c:2458`, `:2557-2559`) in all 27.
The table covers 21 of the 25 systems with a recorded size. Left out: `sega_cd` (as the Genesis), `cbs_colecovision`
(272x240: off, on, off), `nec_supergrafx` (off on all three), and `atari_7800`, whose 223 lines give 92.9% on the Nova,
so it is off where the "224 lines" row is on.

- **4.0 wrong.** With the sizes and shapes the cores report (2.1, 2.2, the appendix), six of the table's answers differ:

  | system | screen | the design | by what the core reports |
  |---|---|---|---|
  | Game Gear | 1240x1080 | 7x, 93.3%: on | 6x, 92.9%: off |
  | Master System, SG-1000 | 1280x960 | 5x, 100%: on | 4x, 91.4%: off |
  | Master System, SG-1000 | 1240x1080 | 4x, 82.6%: off | 4x, 94.4%: on |
  | 32X | 1240x1080 | 4x, 96.3%: on | 3x, 77.4%: off |
  | PC Engine | 1280x960 | off | 4x, 100%: on |
  | PC Engine | 1240x1080 | off | 4x, 94.1%: on |

  Three rows also group systems that differ: Game Gear with the Game Boy; the 32X, the Genesis (1.306) and Neo Geo CD
  (304 wide, 1.357) with the SNES; the 2600 (228 lines at 1.203) with the N64. The rule is unaffected; the table is
  what the user saw when choosing 0.93 over 0.94. *Change:* rebuild the table once the sizes and shapes are read.
- **4.1 wrong.** `integer_fit` (L247-248) models an app's whole steps as multiples of its 1x size. Neither app with
  such a line (L321, L329) does that:
  - Flycast steps in multiples of the *rendered* size, `rend.Resolution`, and when not even one fits, divides it by a
    whole number (`core/rend/transform_matrix.cpp:369-390` at `v2.7`). At the design's own defaults on the Nova,
    `resolution_fit` writes 1440 (L280) and `integer_fit` says "2x is 100%" and writes `rend.IntegerScale = yes`.
    Flycast then finds 1920x1440 doesn't fit 1280x960, halves it, and shows 960x720: 75% of the screen, where either
    setting alone would fill it.
  - PPSSPP steps in multiples of 480 times `InternalResolution`, by width (`GPU/Common/PresentationCommon.cpp:190-211`
    at `v2.0.2`). Were the switch true on the Nova at the design's 4x, the picture would be 1920 wide on a 1280
    screen. The rule gives false for PPSSPP on all four models at 0.93 (75.6%, 75.0%, 77.4%), so nothing is written
    wrong until someone lowers the share.

  The table at L259-269 has no row for either app, though both have the line. *Change:* drop PPSSPP's and Flycast's
  `display.integer_scale` lines from this plan (they then say `no key for it`), or give an app's rule the rendered
  size. Dropping them also removes the need for an app's shape (2.7). See question Q9.
- **4.2 gap.** L287-289 says a system's file is written "by the mechanism that writes `systems.<system>.settings`
  today". That mechanism writes a system's file only when the config sets that system's own settings, or the file is
  already there (`src/reap/settings/scoped.py:233`; a core's at `:218`; `docs/topics/writing.md:539-541`). A value a
  rule gives a system is neither, so nothing would be written. The note for overrides switched off names only cores
  and systems "whose own settings the config sets" (`scoped.py:102-110`, `:193-196`). *Change:* say the file is also
  managed where a rule's value for the system differs from the level below, and add `scoped.py` to Cost.
- **4.3 gap (two sentences disagree).** L287: RetroArch "has no native size, so `true` gives false in `retroarch.cfg`".
  L294: without a native size "the setting isn't written for that app". L175 would give RetroArch a `native_height`.
  A core's level isn't mentioned at all: `cores.<core>.settings.display.integer_scale: true` goes to the core's file
  (`scoped.py:213-219`), and a core has one size per system. The step names no app (`writing.md:482-483`), so the plan
  needs the general sentence. *Change:* "an app whose systems carry the sizes takes false at its own level and at a
  core's; any other app with no size gets the note".
- **4.4 risk.** With `display.integer_scale` true by default, a near-empty config makes reap create override files
  for the first time without the user asking: on the RP5, `Gambatte/gb.cfg`, `Gambatte/gbc.cfg`, and one each for the
  Game Gear, both Neo Geo Pockets, the Lynx and Pokémon Mini, when enabled. Today those files are created only when a
  config sets a core's or a system's settings. The two device checks under that mechanism are open: that RetroArch
  reads an override where reap puts it (17) and can save over one reap created (16)
  (`docs/topics/devices.md:137-138`, `:157-158`). *Change:* name checks 16 and 17 as coming before this default, on the
  RP5.
- **4.5 risk.** L290-291 prints "one note for each value a rule gave", on every `plan`, changed or not. With every
  system enabled that is 33 for RetroArch's systems and 5 for the three apps, and `plan` prints its notes above "nothing to do"
  (`src/reap/pipeline.py:106-111`). L292-293 keeps the result out of `reap config show`, so the notes are the only
  place it shows. *Change:* print the sentence beside a key that changes, and give `reap config show` the result for
  an app (resolution scale doesn't depend on the system).
- **4.6 risk (for the user).** `resolution_fit` (L249-250) measures against the screen's height. On a screen narrower
  than the picture, the Pocket DMG's and the Thor's second (1240x1080), a 4:3 picture is shown 930 lines tall and
  PPSSPP's 703. For Dolphin and Flycast the rule gives 4 (L279-280) where 1.5 times what is shown is 3. Research
  answer 9 says "covers the panel", so the rule is as decided; the DMG gets one step more than the stated 1.5, under
  ceilings nobody measured. See question Q4.
- **4.7 wrong (minor).** L271-272: "Two sit on the line … A share of 0.94 turns both off." It turns off a third: the
  GBA on the Nova, 93.75%. Decision 9 was put with two.
- **4.8 gap.** `integer_fit` uses "the native shape" (L247). With `display.aspect` at `4:3`, `16:9` or `stretch` the
  picture isn't that shape, and the rule takes "the other settings in effect" (L244-245) without saying it reads this
  one. *Change:* one sentence: which shape the rule uses when the aspect is forced.

### 5. The mapping lines (L297-361)

Checked and right, against the stored scans by script: all 16 keys are there (L344); exactly six have no stored default
(L344-346); 365 of RetroArch's bool keys have a default and one is `1`, `quick_menu_show_game_ai` (L349-350); the
default of each key a `bool` route writes is one of the app's two words (`false`, `False`, `no`); Dolphin's
`OutputResampling` has no nearest and its scan has no whole-number key (L355); Flycast's `pvr.rend` takes 0, 3, 4, 5.
Against source, at each mapping's reviewed commit: Dolphin's `VideoConfig.h:20-31`, both `CONFIG_NAME`s,
`GraphicsSettings.cpp:91-92` and `StringUtil.cpp:269-281`; PPSSPP's `ConfigValues.h:137-140`, `Config.cpp:610-619` and
`:939`, `Parsers.cpp:159-168`; Flycast's `settings_video.cpp:157-164` and `ini.cpp:57-68`. All as cited. RetroArch's
aspect indexes were not re-read (they are the research's).

- **5.1 gap (research answer 4 half carried out).** L347-349 makes `booleans` "present exactly when the mapping has
  such a route". Research answer 4 made it one fact for each app, which "would cover" a raw bool key too (research
  L679-684). By the presence rule Dolphin, with 412 bool keys written `True` and `False` and no bool route, may not
  state it. *Change:* allow `booleans` in any mapping with a stored scan, checked against its bool keys' defaults.
- **5.2 minor.** L323 and L341 write PPSSPP's backend whole, `3 (VULKAN)`, because the step applies no `written_as`.
  `scanning.md:83-85` says the encoder writes the template and "`values` keep the number". The line then repeats a
  label the scan holds, and a release that renames it changes the scan and not the line. *Change:* have the `text`
  encoder apply `written_as` in this plan (it is on the backlog), and keep `{opengl: "0", vulkan: "3"}`.
- **5.3 for the user.** `unsupported` (L351-353, answer 7) is an absence typed into a mapping by hand. The user, the
  same day, on typed reasons in mappings: "for apps that you can scan, that should write what isn't supported". Here
  the list is checked for completeness and nothing re-checks it on a release. See question Q6.
- **5.4 gap (deferred to the plan, and thin).** L357-359 gives the four private apps "a `by_hand` line for each
  setting the app has", wording "read from each app's own labels in the plan". What a plan can't work out from this:
  - which settings each has. ARMSX2's scan holds no display key at all, and a line is written only when "the key's
    name or label names the setting" (`scanning.md:423-424`). hakuX's three keys have no label and no values;
  - what a derived value becomes. `auto` needs a `native_height`, and none is named for ARMSX2, hakuX, melonDS,
    WatermelonDS, DuckStation or NetherSX2 (L176 names three apps; Cost names two more to cite). The chipset profiles
    give ARMSX2 its own ceiling (L218, L233, L239) that no rule can then use;
  - what a `bool` reads as in a by-hand line.

  *Change:* a table of the four apps, each setting, the key or label behind it, and its 1x; or say they get no display
  line in this plan and drop ARMSX2's ceilings until it has one.

### "Enforced by code, or convention", "Not in this plan", "Cost" (L446-479)

- **6.1 gap.** No device check is named anywhere but the probe (L471-472). The backlog gives this plan six
  (`tasks/backlog.md:314-318`, "the display plan, before its shader piece"), and research answer 5 ties RetroArch's
  Vulkan default to one of them: that mupen64plus_next and yabasanshiro, which need OpenGL ES, start with
  `video_driver = "vulkan"` (research L686-689, check 6). L231 and L238 ship that default on both chipsets. With 1.3 and
  4.4 that is four checks this plan's defaults rest on. *Change:* list them in Cost and in `devices.md`, and say what
  the chipset profiles hold if check 6 fails.
- **6.2 minor.** Cost's code list (L476-477) leaves out `settings/scoped.py` (4.2), the `text` encoder taking
  `booleans` (`encoders.py:72-76`), `config/validate.py`, `merge.py`, `builtin.py` and `show.py` for `screen:`, numbers
  and settings with no default, and a loader for `data/cores/<core>.yaml`. L474-475 counts "two apps' `native_height`";
  by 5.4 it is up to eight.

## What the design doesn't cover that its scope implies

- A `plan` on a near-empty config, start to finish, for one device: which keys, which files, which notes. Findings
  1.2, 3.1, 4.4 and 4.5 all come from there being no such example.
- A core's level (4.3), a forced aspect (4.8), a plain scale above the ceiling (3.5), `auto` with no chipset (3.4).
- The private and by-hand apps (5.4).
- Device checks (6.1).
- RetroArch's two other whole-number keys, `video_scale_integer_axis` and `video_scale_integer_scaling`. The rule is
  right only at their defaults, and reap manages neither.

## Findings that should stop a plan until they are settled

1. **4.1:** the whole-number rule is wrong for PPSSPP and Flycast, and wrong on the Nova at the design's own defaults.
2. **4.2 and 4.3:** how a rule's value reaches a system's file, and what the app's and a core's level take.
3. **3.1:** the three numbers and the "no key for it" notes; what a frontend and a `by_hand` app print.
4. **5.4 with 2.7:** the private apps' lines, their 1x, and ARMSX2's unused ceilings.
5. **2.1, 2.2 and 4.0:** what a native size and a shape are (what the core reports while a game runs, or the
   console's), where each is read from, and the table rebuilt: six of its cells are wrong.
6. **1.1:** how three stored models files change shape with no device.
7. **6.1:** which device checks come before the defaults ship, the Vulkan one above all.

## For the user to decide

- **Q1 (2.3, 2.4). Native sizes: hand-written, or read by the core scanner?** Hand-written is decided. It was weighed
  against "24 readers"; the scanner is one reader with a `Spec` per core, and `scanning.md` says reap's data comes from
  the scanner. Hand-written costs: nothing re-reads a size when a core changes, and the first wrong one shows
  only as a picture scaled oddly. A `Spec` entry per core costs a file and a pattern for each of 24 cores, more for the
  ones that compute their size, and it re-checks on every `reap-scan cores scan`. Either way: should each entry carry
  the commit it was read at?
- **Q2 (3.2). Can a setting a built-in profile sets be handed back to the app?** As designed, no: on a known chipset
  resolution scale and RetroArch's driver are always managed. Allowing `null` to mean "not managed" changes the
  waterfall's "no unset" for these settings. A value such as `leave` was turned down in answer 6. Leaving it costs a
  sentence in `settings.md` and a user who can't opt out.
- **Q3 (3.3). May a built-in per-app value beat your general one?** As designed, `settings.display.backend: opengl`
  in a config doesn't reach RetroArch on a known chipset. Options: accept it and have `plan` say so; or move the
  per-app built-ins to a form that a user's general value beats, which changes `effective`'s order for built-in tiers.
- **Q4 (4.6). Resolution on a screen narrower than the picture:** by the screen's height (decided; the Pocket DMG
  renders Dolphin and Flycast at 4x for a 930-line picture) or by the height the picture is shown at (3x; it needs each
  app's shape).
- **Q5 (3.6). `display.filter` with no built-in default,** where the research's table had `nearest`: confirm.
- **Q6 (5.3). `unsupported` on a mapping line** is an absence typed by hand, where you said the same day that a
  scanner should write what an app doesn't support. Keep it as the checked exception, or have each scanner write which values a key takes and derive it.
- **Q7 (3.7). The name `core`** for "the shape the system gives".
- **Q8 (0.2). One plan for the three pieces,** or one each as answer 12 has it.
- **Q9 (4.1). PPSSPP's and Flycast's whole-number lines:** drop them from this plan (whole-number scaling is then
  RetroArch's only, where the 2D systems are), or model each app's own stepping, which ties the switch to the
  resolution scale reap also sets.

## What I could not check, and why

- **Anything on a device beyond the RP5's display queries.** The RP5 is wiped, so no RetroArch viewport, no override
  file, no driver switch. The Nova, the Thor and the Pocket DMG aren't connected: their sizes as held are the earlier
  probe's.
- **Any core running.** The appendix is one subagent's reading of each core's source at its stored commit. I read
  the deciding lines myself for three (Genesis Plus GX's aspect function, PCE Fast's running aspect, PicoDrive's
  `retro_get_system_av_info`); the other 21 are its report. It could not settle VICE's first reported size (384x272 or
  384x288), nor which video modes particular Genesis, Saturn and Jaguar games use.
- **RetroArch's aspect indexes** (L306) and Android defaults: taken from the research, not re-read.
- **Dolphin's 528 and PPSSPP's 272** as each app's 1x: the design cites neither, and I looked for neither.
- **PPSSPP's `DisplayCropTo16x9` default,** which decides whether its picture on a 1920x1080 screen is 1906 or 1920
  wide before whole steps: not read.
- **The private apps' screens:** which setting each label is, in ARMSX2, hakuX, melonDS and WatermelonDS.
- **Whether Android localises a display's name** ("Built-in Screen"), which would make the stored `name` differ
  between two units of one model: I believe it is a resource string, and did not read AOSP.
- **The system-files branch,** which changes `src/reap/settings/` before this plan: every line number above is this
  branch's.

## Appendix: what each core reports

Read from each core's source at the commit in `src/reap/data/cores/<core>.scan.json`, every option at its default, by a
subagent given the cores, the commits and the design's two definitions (L154-155), and not the design's numbers. "Load"
is `retro_get_system_av_info` after the game loads; "running" is what the core sends or draws afterwards. The aspect is
what the core reports, which RetroArch uses under `aspect_ratio_index` 22.

| system (core) | size | aspect reported | differs from the design's assumption |
|---|---|---|---|
| Game Boy, GBC (gambatte) | 160x144 | 1.111 | |
| Game Gear (genesis_plus_gx) | 160x144 | 1.333, `(6.0 / 5.0) * (vwidth / vheight)` | the shape: 4:3, not 10:9 |
| Master System, SG-1000 (genesis_plus_gx) | 256x192 | 1.524 NTSC | the shape |
| Genesis, Sega CD (genesis_plus_gx) | 256x192 at load; 320x224 or 256x224 running | 1.306 NTSC running | the shape; load and running differ |
| Neo Geo Pocket, Color (mednafen_ngp) | 160x152 | 1.053 | |
| Lynx (handy) | 160x102; 102x160 for a cartridge that asks for rotation | 1.569 | |
| GBA (mgba) | 240x160 | 1.5 | |
| Pokémon Mini (pokemini) | 384x256 | 1.5 | |
| SNES (snes9x) | 256x224 | 1.333 | |
| 32X (picodrive) | 320x240 at load; 320x224 running | 1.429 running | the shape |
| Neo Geo CD (neocd) | 304x224 | 1.357 | the width and the shape |
| 5200 (a5200) | 320x224 | 1.333 | |
| 7800 (prosystem) | 320x223 NTSC, 320x272 PAL | 1.333 | not in the design's table |
| N64 (mupen64plus_next) | 640x480 | 1.333 | the size: the table has 240 lines |
| Jaguar (virtualjaguar) | 320x240; 640x480 for 15 titles in its database | 1.333 | per title |
| 2600 (stella) | 320x228 NTSC, 320x274 PAL | 1.203 NTSC | the height and the shape |
| TurboGrafx-16, CD (mednafen_pce_fast) | 256x243 at load; 256, 352 or 512 by 240 running | 1.2 at load; 1.215 running | the height and the shape |
| SuperGrafx (mednafen_supergrafx) | 352x240; 256 or 512 wide by video mode | 1.257 (1.219 at 256 and 512) | the height and the shape; not in the table |
| Virtual Boy (mednafen_vb) | 384x224 | 1.714 | |
| C64 (vice_x64sc) | 384x272 PAL, the default model; 384x247 NTSC | 1.322 PAL | the height (the table has 288) |
| Colecovision (bluemsx) | 272x240 | 0, so 1.133 | not in the table |
| NES, Famicom Disk System (mesen) | 256x240 | 1.219 NTSC | not recorded before |
| Super Game Boy (mesen-s) | 256x239 in SGB mode; 160x144 without the SGB BIOS | 1.224 | not recorded before |
| Saturn (yabasanshiro) | 320x240 until a frame is drawn, then the game's mode | 1.333 | per game |
| Neo Geo (fbneo) | 304x224 or 320x224, per game | 1.333; 0.75 for 6 vertical games | per game |
| arcade (fbneo, mame2003_plus) | per game | per game | per game |

