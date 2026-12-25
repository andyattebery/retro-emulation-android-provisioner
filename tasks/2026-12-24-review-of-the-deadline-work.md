# Review of the deadline work (`0245749..dade78f` on `main`)

## Status: Done
Started: 2026-12-24 23:29 CST · Updated: 2026-12-25 00:20 CST
Read by eight independent readers and this thread; no code, data or doc changed. No wrong write was found for an empty
config on today's data. Eight things do the wrong thing for a real input, nine defaults or facts rest on nothing anyone
saw, and thirteen doc sentences are untrue. "For the user" at the end has what to decide.

## Goal
Review everything merged into `main` between `0245749` and `dade78f` (59 first-parent commits, 13 of them code merges;
116 files and 14,802 added lines under `src`, `tests` and `docs`). Report what is wrong, what is unproven and what was
decided in a hurry. Review only: this branch (`claude/deadline-work-review-ee4a87`) adds this file and backlog lines.

The reviewer is a thread that built and merged none of it.

## Decisions
- One Opus reader per merged piece (plan 3; plan 4; S1; S2; S3; S4; the system set, the RP5 run's fixes and
  `controls.on_screen` together; the second ring), each with the piece's diff and plan and the user's review rule. Why:
  14,800 lines can't be read slowly in one context, and a piece's reader can't see the seams, so those stayed here: the
  seams, the orchestrator's settlements, the docs against the data, the empty-config plans.
- A reader's finding is a claim until checked here. Each finding says how: **ran here** (a scratch test or script of
  this thread's), **read here** (the cited lines read by this thread), or **reader's run** (the reader ran it; this
  thread read its report and, where said, the lines).
- Scratch copies only, under the session's scratchpad. No device was used.
- Data values that no test pins are reported as fact, not as a defect: the user's standing rule is no golden or
  expected-output tests. What follows from it is said once, under E.

## Progress
- 2026-12-24 23:29 CST: read `CLAUDE.md`, `docs/spec.md`, `docs/architecture.md`, the run record's "Where it stands",
  Pieces table and Progress from 2026-12-23 23:50 CST. Listed the two notes folders.
- 2026-12-24 ~23:30 CST: the case set counted from `src/reap/data` by script.
- 2026-12-24 ~23:32 CST (from the brief file's time): eight Opus readers started.
- 2026-12-24 ~23:39 CST (from the result file's time): baseline in a scratch copy of `dade78f`: 2490 passed, 1 skipped
  on Python 3.13 and on 3.11.
- 2026-12-24 ~23:36 to 23:48 CST: empty-config plans through the settings step on made-up devices; apply and a second
  plan on the RP5; nine configs that cross the new defaults; the three files the `controls.on_screen` merge took whole
  from `main` read against the branch's; every merge's backlog compared with both parents; 25 faults planted.
- 2026-12-24 23:58 CST: seen while checking a reader's note: `main` moved to `e8a5cb1` (three record commits and a
  documents-only merge; `git diff dade78f main -- src tests docs` is empty) and the other worktrees were removed at
  about 23:40, by the orchestration session's own record commit. Not by this review.
- 2026-12-25 00:18 CST: all eight readers in; each one's main claims re-run or read here.
- 2026-12-25 00:20 CST: this file and the backlog lines written.

## Open / blocked
Nothing blocked. Leftovers are in `tasks/backlog.md` (lines dated 2026-12-25, "deadline review").

## The case set
Counted from the data files at `dade78f`, by script.

| what | count | source |
|---|---|---|
| systems | 49 | `data/defaults.yaml` 51-99 |
| systems in `up-to-sixth-gen` | 41 (no duplicate, none unknown) | `data/system_sets.yaml` 5-45 |
| systems outside the set | 8: Xbox 360, 3DS, Switch, Wii, Wii U, PICO-8, PS3, Vita | the difference |
| the set's emulators | RetroArch 33 systems; Flycast 2; hakuX, WatermelonDS, Dolphin, ARMSX2, PPSSPP, DuckStation 1 each | `defaults.yaml` |
| RetroArch cores | 24, all used by the set; 47 core and system pairs, 42 with a stored size | `defaults.yaml` 138-164, `data/cores/` |
| settings | 24: display 9, hotkeys 7, folders 4, controls 2, device 2 | `data/settings.json` |
| apps in the catalog | 22 | `defaults.yaml` 102-135 |
| mappings | 11: armsx2, dolphin, duckstation, esde, flycast, hakux, melonds, nethersx2, ppsspp, retroarch, watermelonds | `data/apps/*.yaml` |
| stored scans | 9 (no DuckStation, no NetherSX2) | `data/apps/*.scan.json` |
| chipset families | 2: `snapdragon_865` (SM8250), `snapdragon_8_gen_2` (SM8550, QCS8550, SG8275) | `defaults.yaml` 40-46 |
| built-in profiles | 6: 2 chipset, 4 model | `data/profiles.yaml` |
| models with screen facts | 1 of 4: the RP5 | `data/models/*.json` |
| built-in looks | 5 names over 6 pack presets | `defaults.yaml` 34-38 |
| systems with a default look | 13: crt 10, lcd-grid 2, game-boy 1; all 13 in the set | `defaults.yaml` 51-94 |
| derived settings | 2: `display.integer_scale: true`, `display.resolution_scale: auto` | `settings.json` 18, 22 |
| the shader pack's stored facts | 1,822 presets, 1,343 usable | `data/shaders/retroarch.json` (S2's reader) |
| the Obtainium pack | 84 entries at `v9.0.0` | the main checkout's `var/cache/packs/v9.0.0/pack.json` |
| tests removed in the second ring | 300 functions from 61 files | `8836352` (the second ring's reader) |

## What an empty config does (question 1)
Ran here: `tests/scratch_empty.py`, `scratch_allapps.py`, `scratch_seams.py` in the scratch copy. Each made-up device has
RetroArch installed on `gl`, overrides on, its bundle unpacked. The apps and cores are from `wanted_keys` and
`wanted_cores`; the rest is the settings step's plan. Not run through `reap plan`'s command, the pack or the cores step.

**A Snapdragon 865 that is an RP5** (SM8250, "Retroid Pocket 5"):
- 41 systems on. Apps: RetroArch, DuckStation, PPSSPP, Dolphin, WatermelonDS, Flycast, hakuX, ARMSX2, Obtainium. 24 cores.
- RetroArch's own file: the hotkeys, four face binds, two folder keys, and `video_driver gl -> vulkan`.
- Seven files with `video_scale_integer = "true"`: `Gambatte/gb.cfg`, `Gambatte/gbc.cfg`, `Genesis Plus GX/gamegear.cfg`,
  `Handy/atarilynx.cfg`, `Beetle NeoPop/ngp.cfg`, `Beetle NeoPop/ngpc.cfg`, `PokeMini/PokeMini.cfg`.
- Thirteen presets (`<core>/<folder>.slangp`), each with `video_shader_enable = "true"` in that folder's `.cfg`: crt for
  ten, lcd-grid for Game Gear and Neo Geo Pocket Color, game-boy for the Game Boy. Three files hold both a look and
  whole-number scaling: gb, gamegear, ngpc.
- Apply makes 30 files under `RetroArch/config`; a second plan lists nothing.
- Dolphin: `InternalResolution 1`, its aspect, its binds. Flycast: `rend.Resolution 960`, its hotkeys and binds. PPSSPP:
  scale 2 (plan 4's reader; this thread's fake had no PPSSPP files). ARMSX2, hakuX, WatermelonDS, DuckStation: by-hand
  lines and folder picks, among them a pick for `ROMs/xbox`.
- All of it is what `docs/topics/defaults.md` says (lines 117, 241-247, 270-281, 304-329), but for the count at line 337.

**An 8 Gen 2 that is a Thor or a Nova** (QCS8550): the same 41 systems, apps and cores. No driver change, no preset, no
whole-number file, no app's scale. Two notes say why: no screen facts for the model, and a shader needs Vulkan. That is
what `defaults.md` 278-281 and 322 promise.

**An 865 with no model profile:** Vulkan and the thirteen looks; nothing that needs the screen.

**A chip in no family:** `system_set: none`, nothing on but Obtainium.

Surprising, each ran here:
1. `apps.retroarch.settings.display.shader: crt` (one look for all of RetroArch) writes `global.slangp` and takes all
   thirteen per-system looks out of the plan: the Game Boy gets crt. It is the documented rule (any value of yours beats
   a built-in one at any level, `src/reap/config/settings.py:47`), and a user who wanted "crt for the rest" won't expect it.
2. DuckStation, on an empty config, gets a new by-hand line `display.aspect = original` and a note that reap can't work
   out `display.integer_scale` and `display.resolution_scale` for it. The user set neither (`src/reap/settings/wanted.py:151-165`).
3. With `backend: opengl` set by the user, every plan's note still says "`apps.retroarch.settings.display.backend:
   vulkan` turns them on" (the driver note of `src/reap/settings/shaders.py`).
4. Setting `backend: opengl` after an apply puts `video_driver` back and leaves the thirteen switches true and the
   thirteen presets in place. By check 61 a Slang preset under `gl` does nothing; that was seen for the SNES only.

## Findings

### A. Wrong: the code does the wrong thing for a real input
Most serious first. None was found to write a wrong value for an empty config on today's data.

**A1. The Obtainium import stops working with the next pack entry.** `src/reap/obtainium/link.py:20`;
`docs/topics/obtainium.md:50-51`.
- Input: pack `v9.0.0`, 84 entries, plus any one more entry. Result: the link passes Android's 131,071 bytes, `am start`
  fails with `Argument list too long`, the import is never recorded and fails again on every apply. Nothing is truncated.
- The link is 130,481 bytes, so 590 are left; the smallest of the 84 entries adds 1,467. All 84 would push it over.
- The doc says "a pack much larger won't fit", and the backlog "a few more pack entries". One is enough. No length check
  exists in the code.
- Ran here: `pack_link` over the cached pack. Cases: all 84 entries. The failure's shape is the reader's run.

**A2. A built-in look takes over from a shader the user set up themselves, without a word.**
`src/reap/settings/shaders.py:258-261`; `src/reap/settings/scoped.py:315`.
- Input: an RP5 on Vulkan whose user saved their own `global.slangp` or `Snes9x/Snes9x.slangp` in RetroArch, then an
  empty config. Result: the plan lists thirteen new `<core>/<folder>.slangp` files and no note. RetroArch loads a
  folder's preset before a core's or the global one (by the stored scan's layering; not seen on a device), so thirteen
  systems change look. The user's file is untouched.
- A user's own folder-level preset is kept, with a note. So is a game's.
- `docs/topics/settings.md:347-349` says a shader you set up in RetroArch's menu keeps working where no look is set;
  since `9c204a5` a look is set for thirteen systems by default.
- Ran here: `tests/scratch_s3.py`, four device states (a global preset, a core preset, a folder preset, a cut-off file).

**A3. Whole-number scaling the user turned on in RetroArch is turned off for the whole app, under a default named
`true`.** `src/reap/settings/rules.py:67-68`.
- Input: `video_scale_integer = "true"` in `retroarch.cfg`, an empty config. Result: `retroarch.cfg video_scale_integer
  'true' -> 'false'`, with no reason beside it. On an RP5 seven systems get it back from their own files and 26 lose it.
- The app's own level has no one size, so the rule answers false. The earlier default (`false`) wrote the same line, so
  the write is not new; that the default is now called `true` is.
- Ran here: `tests/scratch_p4.py`. Found by plan 4's reader.

**A4. Asking for whole steps is dropped silently for four systems.** `src/reap/settings/rules.py:67-68`;
`docs/topics/settings.md:65`.
- Input: `systems.snk_neo_geo.settings.display: {integer_scale: true, integer_scale_share: 0}`. Result: no line, no note.
  The same for the SNES writes `true`.
- The table says "0 uses them always". It is false for a system whose games each have their own size: both arcade
  systems, the Neo Geo and the Saturn. `settings.md:440` says so, so the doc contradicts itself.
- Ran here. Found by plan 4's reader, who counted 29 of 33 systems getting it at share 0.

**A5. Adding a part number to a built-in chipset family removes the family's own.**
`docs/topics/configuration.md:77`; lists replace whole.
- Input: `chipsets: {snapdragon_865: {soc_models: [SM9999]}}`. Result: an RP5 (SM8250) is in no family and has 0 systems
  on, not 41. The paragraph says "add" and doesn't say to repeat the built-in numbers.
- Ran here: `tests/scratch_a4.py`. Found by the small-pieces reader. An old rule with a new cost since the set.

**A6. A false "won't take effect" note.** `src/reap/settings/scoped.py:170-172`, used at `:260`.
- Input: no screen facts, `auto_overrides_enable = "false"`, `integer_scale: false` for the SNES, `retroarch.cfg` already
  false. Result: "the settings for nintendo_snes won't take effect", though nothing differs. No file is written wrongly.
- The same shape as the bug plan 4's own review fixed. Ran here.

**A7. Three failure paths in the shader code, none reachable on today's data without a fault elsewhere.**
- `src/reap/settings/shaders.py:144`: the switch is returned true after `_preset` refused the look, so a look whose
  preset reap won't write still turns shaders on. Read here; the S4 reader ran it with `chain_problems` made to fail.
- `src/reap/settings/step.py:160-162`: if opening RetroArch to unpack its shaders errors, nothing closes it. Read here.
- `src/reap/settings/shaders.py:280-283`: a preset left cut off by a failed write of reap's own has no record, so every
  later run calls it not reap's and leaves it, with the switch already true. Ran here for the device state; the failed
  write is the reader's.

**A8. Four scanners record a fact, where their own docs promise a stop, for source shapes no release has today.**
All reader's run on the real sources; read here in part. No stored fact is affected: the readers reproduced all 385
ARMSX2 keys and 35 hakuX keys from the reviewed commits, 488 RetroArch defaults against a compiler, and the shader facts
byte for byte from the APK.
- `src/reap/scan/apps/armsx2settings.py:351`, `:354`: a choice's values are kept when the row remaps or guards the index
  before saving. Three one-line edits to the real files scanned with no stop.
- `src/reap/scan/apps/hakux.py:128`: anything after a getter's default passes (`.not()` keeps the label).
- `src/reap/scan/apps/retroarch.py:258-274`: `-U` flags, `filter-out` and an `include` in `Android.mk` are missed.
- `src/reap/scan/apps/cpp.py:59-92`: a `#define` or `#undef` in the same file, and directives inside a block comment.

### B. Unproven: what ships on evidence nobody saw (question 3)
In order of what a user would notice.

**B1. Whole-number scaling on by default.** `src/reap/data/defaults.yaml:28`. Reaches RP5 users only today: it needs
screen facts.
- Unseen: whether RetroArch is given all 1,080 lines (check 53). The Game Boy passes at 93.3% against 0.93.
- If wrong: seven systems (both Game Boys, Game Gear, Lynx, both Neo Geo Pockets, Pokémon Mini) drop to the next
  step down, about 80 to 86% of the screen's height with a black border, where they filled it before.
- Also unseen: the Game Boy's and the Game Gear's looks were looked at on the RP5 without it. The device run wrote
  seven lines, none of them the scaling key (`tasks/2026-12-24-shader-plan-s3.md:168-174`), on a branch cut before the
  default. The two now ship together. Read here. Found by S3's reader.

**B2. Ten of the thirteen default looks.** `src/reap/data/defaults.yaml:51-94`. Reaches every 865 user.
- Seen: one system of each look (SNES, Game Gear, Game Boy), "All three look right". Unseen: NES, Genesis, Sega CD,
  32X, both TurboGrafx, Neo Geo CD, both arcade systems, Neo Geo Pocket Color.
- The plan's own gate was "each of the three looks on a game of each of its systems"; the same plan's Task 8 loosened it
  to "as many as the user wants" (S3's reader, `plans/2026-12-24-shader-s3-setting-and-preset.md:373`).
- If wrong: a system looks worse than with no shader, or is slow. `settings: {display: {shader: none}}` turns all off.

**B3. Vulkan as RetroArch's driver on the 865.** `src/reap/data/profiles.yaml:11`. Reaches every 865 user.
- Seen: an N64, a Saturn, an SNES, an NES, a Game Boy and a Game Gear game on one RP5. The other 18 cores never ran
  under it. RetroArch switches driver by itself for an OpenGL core, so check 52 may show that switch and not those cores
  drawing under Vulkan (plan 4's reader, from RetroArch's source; not checked here).
- If wrong: a core shows no picture or crashes on start. `apps.retroarch.settings.display.backend: opengl` undoes it.

**B4. The resolution targets and ceilings.** `src/reap/data/profiles.yaml:5-21`, which says "the user's and unmeasured".
- On an RP5: Dolphin 1x, PPSSPP 2x, Flycast 2x, ARMSX2 and hakuX 1x. On an 8 Gen 2 with a 1080-line screen: 4x for
  Dolphin, PPSSPP and Flycast, 2x for ARMSX2 and hakuX.
- The 8 Gen 2's values reach nobody today: the Nova, Thor and Pocket DMG have no screen facts. They start applying the
  day someone accepts a screen probe for one, with no code change and nothing in `plan` to mark the day.
- If wrong: slow games in that app.

**B5. The 41 systems on every 865 and 8 Gen 2.** `src/reap/data/system_sets.yaml:5-45`. `docs/topics/defaults.md:309`
says how well an 865 runs them hasn't been measured. On the gift RP5 no game was reported started for PS2, DS, PSP,
Dreamcast or GameCube. hakuX is installed and a pick for `ROMs/xbox` is asked of every such user. A config that names
only the SNES still plans nine apps and 24 cores, and `plan` doesn't name the set (the user dropped that note on
2026-12-24).

**B6. The import link's new form.** `src/reap/obtainium/link.py:20`. `:`, `,` and `/` now go unescaped. The Continue tap
on the RP5 was "not confirmed" (`tasks/2026-12-23-rp5-run.md:10`), and check 6's passes used the old form.
`docs/topics/obtainium.md:56` states that Obtainium reads both forms as fact. If wrong: the import dialog shows nothing
or fewer apps.

**B7. `controls.on_screen` outside RetroArch.** `src/reap/data/apps/dolphin.yaml:35`, `ppsspp.yaml:17`, `esde.yaml:7`.
Written on the RP5 for RetroArch alone, with no report that the overlay went. The other three lines were never written
to a device, and no test holds their direction (E). Polarity matches the stored scans for all six lines (the reader).

**B8. The two stacked looks and the Nova's nine numbers.** `src/reap/data/defaults.yaml:37-38`, `profiles.yaml:30-33`.
No system has a stack by default. In both stacks `pixel_aa` ends with `scale_type = "viewport"` and `lcd3x` follows it,
so the grid's pass gets a screen-sized input (`data/shaders/retroarch.json`, read here);
`docs/topics/writing.md:698-700` covers only a last pass with no scale line.

**B9. Two scans' reports miss changes.** `src/reap/scan/shaderpack.py:451-474`: a release that rewrites a look's shader
file or texture and keeps its parameters shows only the build line, and a built-in number that falls outside a
parameter's new range is "Changed", which `accept` stores. Read here; the S2 reader ran both.

### C. Docs that say what the code or data doesn't
All read here against the cited code or data, but C11.

| # | where | says | is |
|---|---|---|---|
| C1 | `docs/topics/defaults.md:337` | the Nova's profile has "five shader numbers" | nine (`profiles.yaml:30-33`; line 349 says nine) |
| C2 | `docs/topics/scanning.md:240-241` | RetroArch's shader presets "aren't written" | reap writes them (line 173 of the same doc) |
| C3 | `docs/topics/obtainium.md:50-51` | "a pack much larger won't fit" | one more entry doesn't fit (A1) |
| C4 | `docs/topics/scanning.md:943`, `:1085-1086` | a look is checked when a config loads | only a look your own tiers touch (`src/reap/config/resolve.py:101-105`) |
| C5 | `docs/topics/settings.md:65` | share 0 "uses them always" | not for four systems (A4) |
| C6 | `docs/topics/settings.md:350-352` | each error names the closest spelling; the list of checks | chain errors name none; the chain checks aren't listed |
| C7 | `docs/topics/defaults.md:243-246` | that RetroArch reads an override reap made is unseen | checks 56 and 60 saw `Snes9x/snes.cfg` read; 53 and 16 are unseen |
| C8 | `docs/topics/configuration.md:77` | you can add part numbers to a family | the list replaces (A5) |
| C9 | `docs/topics/devices.md:269` | check 60 passed as written (`reap apply`) | the settings step was run from a harness, on S3's branch |
| C10 | `docs/topics/devices.md:103-104` | the RP5's other controller facts are as imported | the probe also corrected its retro pad's descriptor (the reader) |
| C11 | `docs/topics/scanning.md:718-720`, `:1197` | an unknown part of a screen is always a scanner problem; listing a secret clears the stop | not for a lower-case call; not where the name isn't saved (plan 3's reader's run) |
| C12 | `docs/topics/settings.md:60` | touch controls "over the game" | ES-DE's are over its menus |
| C13 | `docs/topics/writing.md:698-700` | a middle preset's last pass | leaves out one that says `viewport` (B8) |

Nits: `docs/topics/defaults.md:269-270` lacks a blank line before "Thirteen systems". Three task files carry a stale line
under a closed status (`tasks/2026-12-23-system-set.md:40`, `tasks/2026-12-24-shader-s1-retroarch-scanner.md:5`,
`tasks/2026-12-23-display-3-armsx2-hakux.md:252`). The run record (`tasks/2026-12-22-gc-ps2-rp5.md:867`) says 62
RetroArch keys gained a default; it is 64 (ran here).

No history sentence was added to `docs/` in the range (every added line searched).

### D. Where branches met (question 2)
- **The three files taken whole from `main` for `controls.on_screen`** (`src/reap/settings/wanted.py`,
  `src/reap/config/validate.py`, `tests/test_adding_a_setting.py`): nothing lost. Every change the branch made
  (`git diff aa71006 1a26198`) has its equal in `main`'s: the `name not in effective` guards (`wanted.py:144`, `:276`,
  `:369`), the same `_value` helper (`:184`, used at `:298` and `:361`), the narrower default check in
  `validate_resolved` ("a device setting, a folder and a rule's input"), and the test of a setting with no default
  (`test_adding_a_setting.py:111`). `main`'s is stricter in one place: a note for a setting an app can't take only
  where the value is yours. Read here.
- **The other files that merge settled:** the branch's 16 changed files against the merge's 12; the four missing are the
  three above and `docs/topics/writing.md`, whose one sentence `main` already had (line 1040). Read here.
- **`tasks/backlog.md`:** every merge's result compared with both parents and their base, by script, for entry lines and
  continuation lines. Ten entries left in a merge; each was closed by the piece it was addressed to or rewritten in the
  record's own words. The orchestrator's own commits removed none. No open line was lost. Ran here.
- **The test assertion changed at the seam** (`tests/test_settings_display.py:125`, `:138`): it leaves out notes that
  start "retroarch: a shader needs". It weakens nothing else. Read here.
- **The doc sentences the orchestrator rewrote** (`docs/topics/defaults.md:238-240`, `:278-281`; `docs/spec.md:386`):
  true against the data. Read here.
- **Nothing implemented twice** was found. Two seams left a stale sentence each: C1 (S4 over S3) and C2 (S3 over S1).
- **The three defaults and the set together:** coherent on the fakes (the section above). What the merges never met is
  on a device: B1.

### E. Do the suites notice (question 4)
Both suites: 2490 passed, 1 skipped, on 3.13 and 3.11, in a scratch copy of `dade78f`.

This thread planted 25 faults, one at a time, whole suite each. 20 failed a test. Five passed:
- `integer_scale_share: 0.93 -> 0.90` (`src/reap/data/defaults.yaml:28`);
- `sega_saturn` taken out of the set, and `nintendo_wii` put in (`src/reap/data/system_sets.yaml:37`, `:29`);
- shown and hidden swapped for Dolphin's and for PPSSPP's `controls.on_screen` (`dolphin.yaml:35`, `ppsspp.yaml:17`).

Caught: the 865 losing Vulkan or the 8 Gen 2 gaining it; `integer_scale: false`; a look changed, removed or added for a
system; `crt`'s and the Nova's numbers; a stack's order; each chipset's ceiling and target; the 8 Gen 2 losing its set;
yours-beats-built-in; the set's layer; both rules' arithmetic; the Pokémon Mini rule; RetroArch's `controls.on_screen`.

The readers planted about 80 more. What passed, by their runs (four re-run here, marked):
- **Stored data:** RetroArch's stored `video_driver` default set to `vulkan` (`src/reap/data/apps/retroarch.scan.json:5473`;
  re-run here: on an 865 whose file lacks the key, the driver line vanishes and thirteen presets are still planned);
  `video_smooth`; ARMSX2's labels Smooth and Sharp swapped; hakuX's stored size; the GBA's stored size. Only a
  `reap-scan ... scan --reviewed` catches these, and it is run by hand.
- **Shader code:** an off-by-one at the 64-pass limit (`src/reap/appdata/presets.py:342`) and a chain check of the first
  preset only (`src/reap/settings/shaders.py:233`), both re-run here on eight test files; the report's `textures` field
  dropped (`src/reap/scan/shaderpack.py:464`); a declaration's text stripped (`:138`).
- **The settings step:** opening RetroArch to unpack when no preset is written (`src/reap/settings/step.py:572`); judging
  the unpack by the planned build (`:305`).
- **The RP5 run's fixes:** all four faults in the core copy's give-up path (`src/reap/cores/sideload.py:57-67`), one of
  them reporting an unfinished copy as installed.
- **Elsewhere:** the first screen swapped for the last (`src/reap/settings/rules.py:36`); RetroArch's stretch index
  (`src/reap/data/apps/retroarch.yaml:70`); the set-name check on a real config (`src/reap/commands/common.py:45`); the
  guard that keeps a folder's key out of a core's file (`src/reap/settings/wanted.py:410`, re-run here: 2490 passed).

The gap that matters: **no test takes a target model with its real chip through the settings step.** The fakes' default
chip is in no family (`tests/fakes.py:22`), the one empty-config test on real chips turns every mapping off
(`tests/test_plan_apply_commands.py:33-36`, `:403`), and two tests named for an empty config write `system_set:`
(`tests/test_settings_shaders.py:684`, `:697`). So what the merges produced together, an empty config on an RP5, is
exercised by no test. This thread's scratch run of it found no fault.

### F. The review each piece had (question 5)
From each piece's own task file; "fits" means what the readers found is what that review would have missed.

| piece | merge | review before the merge, by its record | fits |
|---|---|---|---|
| plan 3 | `99ef76d` | a pre-flight, a review after each task, a whole-branch review and a re-review | yes; its last six points went to the backlog because "seven branches were waiting" |
| the system set | `15f17a8` | a subagent's pre-flight of the plan, and a self-check; no reader of the code | yes |
| plan 4, main part | `79457f7` | two fresh reviewers (`tasks/2026-12-24-display-4-settings-run.md:16`) | yes; A6 is the shape they fixed once |
| plan 4, by-hand lines | `e00664f` | one fresh reviewer (`:32`) | yes |
| Vulkan on the 865 | `b2fc592` | none | one data line; correct |
| whole-number scaling on | `9ee4d57` | none; the user's "Turn it on now" | one data line; correct; B1 |
| S1 | `c5e51e4` | a fresh reviewer; five weaknesses, fixed | yes; A8's third item is the kind it closed elsewhere |
| S2 | `8623408` | a fresh reviewer, about six minutes; fixes three minutes later, not looked at again | yes |
| S3, the setting | `e8904ec` | a fresh reviewer; eleven findings, fixed | yes |
| S3, thirteen defaults | `9c204a5` | none recorded for the defaults | A2, B1, B2 |
| S4 | `ebb1e3d` | a fresh reviewer; fixes after it not looked at again; built 13:06 to 13:36 | yes |
| the RP5 run's fixes | `49d7dc2` | none recorded | A1, B6; its four give-up faults pass |
| `controls.on_screen` | `7a926a9` | none; built in about eight minutes | B7 |

No piece's code was read by the session that merged it; its record says so each time.

## The second ring
Display plan 2 (`8ec8798`) and the removal of 300 tests (`8836352`), by one reader; one claim re-run here.

- **The removal holds up.** The reader restored all 300 at `dade78f`: 330 of 343 cases pass, and the 13 that fail do so
  for changes made on purpose since (display settings, chipset profiles, the RP5's triggers, notes only for your values,
  settings with no default). Of 572 script-made faults on lines the removed tests run, the removed tests caught 305 and
  the kept suite caught all 305. Reader's run.
- **One guard lost its only test.** `src/reap/settings/wanted.py:410`, `or change.folder is not None` in `rescope`: with
  it dropped, the removed `test_rescope_moves_route_and_bind_changes_to_the_core_override_and_drops_the_rest` fails and
  the kept suite passes (re-run here: 2490 passed). Nothing reaches it today (`src/reap/settings/scoped.py:414`).
- **The measurement names no kept twin for any test**, so "another test catches it" can't be checked test by test; the
  record admits about 1 in 390 may slip (`tasks/2026-12-22-what-the-tests-catch.md:158-171`).
- **The fourteen tests of unreached code** are still in the suite, and their lines are still run by nothing else.
- **A stored size that was read from source is checked by no test** (`tests/test_builtin_data.py`,
  `test_every_core_s_facts_hold_the_frames_its_spec_reads`, skips them): the GBA changed from 240x160 to 240x144 passes.
- **The five sizes kept as stored** (Jaguar, SuperGrafx, PicoDrive's Master System, C64, Dolphin's shape): none changes
  an answer at 1920x1080, the only screen reap has. The four default systems with no size (both arcade systems, Neo Geo,
  Saturn) get no whole-number scaling, as `docs/topics/settings.md:440` says.
- **Its reviews:** plan 2 had a review per task and a whole-branch review; the removal had script checks and both suites,
  and no fresh reader.
- Not read: the two diffs line by line; plan 2's changes to `cores.py`, `cli.py`, `compare.py` and the app scanners.

## Not read, not checked
- No device. Nothing here says a game starts, a look looks right or a button works.
- RetroArch's, Obtainium's and the apps' own sources, but for what S1's and S2's readers compiled or read from the
  cached RetroArch source. What RetroArch loads first among presets is taken from reap's stored scan.
- `reap plan` as a command, the pack's resolver, the apps and cores steps: question 1 was answered from the settings
  step and the two `wanted` functions.
- By the readers' own lists: `config/validate.py`'s part of plan 4; `appdata/mapping.py` beyond its diff;
  `settings/files.py`, `encoders.py`, `places.py`; `step.py` after line 330 but for the lines cited; the design
  documents; the plans' code blocks; ARMSX2's 261 types and defaults by a second reader; `reap-scan cores scan`.
- Reader findings not re-run here: A8, B9's two runs, C10, C11, and the faults under E not marked as re-run.
- The readers ran Python 3.13 only; this thread ran the unchanged tree on 3.11 too.
- One side effect: S1's reader ran `git show` in the main checkout's RetroArch source cache (`var/sources`), which
  fetched one 9 KB pack from GitHub before it turned that off. Nothing in the repository changed.

## For the user
**Nothing is broken today for a plain run.** On a made-up RP5, Thor and Nova with no config, reap plans what the docs
say, and running it twice changes nothing the second time.

**Three things will bite, in this order:**
1. The link that hands the app list to Obtainium is 590 bytes from Android's limit. The next app added to the pack
   breaks that step on every run until it's fixed. Installs and settings still work.
2. On an RP5, the default shader looks replace a shader someone set up in RetroArch themselves, for thirteen
   systems, and reap doesn't say so. Their file is left; it just stops being used.
3. Whole-number scaling is on for seven small-screen systems on the RP5, and nobody has checked the one thing it rests
   on. If it's wrong, those seven get a smaller picture with a border. Two of the three looks you approved were seen
   without it.

**Yours to decide:**
- Whole-number scaling by default: keep it, or turn it off until someone measures one Game Boy screenshot on an RP5.
- The ten shader looks nobody has looked at: keep them as defaults, or keep only the three you saw.
- Whether a default look should leave alone a device that already has a shader of the user's.

**Fine as it is:** the merges lost nothing; the backlog lost nothing; the 300 removed tests can stay removed; the
scanners' stored facts all reproduce from the apps' real sources; the display arithmetic matches a hand calculation
for every RP5 case.
