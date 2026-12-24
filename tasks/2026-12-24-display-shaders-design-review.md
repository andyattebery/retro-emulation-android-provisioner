# Display shaders design: independent review

## Status: Done
Started: 2026-12-24 00:12 CST · Updated: 2026-12-24 00:19 CST

## Goal

Find what is wrong, unsupported, missing or inconsistent in `plans/2026-12-24-display-shaders-design.md` before the user
is asked to approve it. Read from the document and its sources only. No device used, nothing else edited.

"D n" is the design's line n. `RA:` is RetroArch at `69a4f0e`. `pack:` is the unpacked
`assets/shaders/shaders_slang/` from the APK. "First design" is `762baee:plans/2026-12-22-display-first-pieces-design.md`.
Each finding has a rank: **A** changes the design, **B** changes a decision put to the user, **C** corrects a fact or an
example, **D** is wording.

| rank | count | findings |
|---|---|---|
| A | 9 | 1, 2, 3, 6, 7, 11, 12, 13, 14 |
| B | 6 | 5, 8, 9, 16, 17, 18 |
| C | 9 | 4, 10, 15, 19, 20, 21, 22, 23, 24 |
| D | 2 | 25, 26 |

## The case set

Queried before reading the design.

| what | count | from |
|---|---|---|
| systems on RetroArch, and their cores | 33 of 49, on 24 | `src/reap/data/defaults.yaml` |
| of those, with a default look | 15: ten CRT, two grid, three stacks. 18 without: 3 the design calls 3D, 15 2D | the decided list against `defaults.yaml` |
| systems whose folder is their core's name but for case | 1, Pokémon Mini (`PokeMini`, `pokemini`) | `data/folders.json` against 24 `library_name`s |
| places in RetroArch's stored scan | 17; overrides, remaps and core options at three scopes each; no preset | `retroarch.scan.json` |
| settings today | 14, of 5 types: `button`, `enum`, `path`, `folder`, `absolute_path`. No `bool`, no `number`, no setting without a default | `settings.json`, `appdata/settings.py:13` |
| pack files | 3,939; 58,149,178 bytes; 1,822 `.slangp` | the unpacked pack |
| presets by form | 1,155 list passes, 667 are references, 0 both, 0 neither | a parse of all 1,822 |
| references | 296 presets name two or more files. In all 296 one of them is a `.params` file, not a `.slangp` (24 such files); 468 presets reach one through their chain. Deepest chain 7 | the same |
| presets reap couldn't use as written | 9 name a missing pass file, 15 hold a wildcard, 16 name a missing reference, 2 a missing texture: 42 directly, 146 with those whose chain reaches one | the same, checked case-sensitively |
| parameters | 3,578 distinct ids; 546 are declared in more than one way; for 207 of those only the text or the step differs | each pass file and its includes |
| presets that set a value outside the id's own range | 81 of the 1,155 | the same |
| names in the design | 7 presets, and `warpY`, `sat`, `mode`, `darken_screen`, `brighten_lcd`, `GRID_INTENSITY`, `DARKEN_GRID`, `BACKGROUND_INTENSITY`, `DARKEN_COLOUR`: all in the pack, every value in range | each looked up |
| target models by chipset | RP5 on the 865; the other three on the 8 Gen 2 | the first design's resolution table |

## Findings

### The case set and sections 1 and 2

**1. (A) Whatever reads a `#reference` chain as designed can get 468 presets wrong.** D 185 reads "every `**/*.slangp`".
D 226 calls `reference` "the presets it names, the first being its chain". In all 296 presets with more than one
reference, one is a `.params` file, such as `../../resource/param_values/base/auto-settings.params`. Those files hold
values RetroArch applies over the chain (`RA: gfx/video_shader_parse.c:2324-2340`). The stored file has no place for
them, so for the 468 presets that reach one, "the pack's own value" (D 231) is wrong for any id it sets. That value decides which lines reap leaves out (D 405)
and what a composed file carries (D 431). D 79 also says a preset is "one `#reference` line", against D 35's 296 with
several, and section 1 never says in what order several are applied.
*Change:* store the referenced `.params` files' values, and state the order from
`video_shader_gather_reference_path_list` (`:449-480`: each reference in turn, then the file itself).

**2. (A) The stored facts can't support the check for clashing parameters.** D 309 refuses "two passes that declare one id
differently, which RetroArch refuses". RetroArch compares the text, default, lowest, highest and **step**
(`RA: gfx/drivers_shader/shader_vulkan.cpp:2942-2949`). D 188 and D 228 store only the default and the range. 207 ids
differ in text or step alone, and 853 pairs of shader files clash only in that way. Validation would pass a name that
RetroArch then fails to load.
*Change:* store the text and the step, or a hash of the whole declaration.

**3. (A) The preset places' conditions contradict the switch.** D 109 makes each place depend on `video_shader_enable`
being true **in `retroarch.cfg`**. Decision 3 leaves that file alone (D 384), so on a default device the condition is
false for every place. The step's rule, which D 462-463 relies on, then writes nothing (`settings/places.py:320-335`).
D 471's repair, "the value reap is about to write where it writes that key", doesn't reach it: reap writes the key to an
override, and the condition names another file. The same gap covers a driver set for one core
(`cores.<core>.settings.display.backend: opengl`), where D 467's "one note for the device" is also wrong. And a preset
now depends on `auto_overrides_enable`, since its switch lives in an override; no place says so.
*Change:* judge a condition on the value in effect at that system (its override, the core's, then `retroarch.cfg`), add the
dependence on `auto_overrides_enable`, and say what `plan` prints when it or `auto_shaders_enable` is off. The design
gives a note only for the driver.

**4. (C) "Fail to load" is cited to the wrong function.** D 86-87 cites `slang_process.cpp:355-375`. That function returns
false, and `video_shader_resolve_parameters` ignores the result (`RA: gfx/video_shader_parse.c:912`). The load fails in
`shader_vulkan.cpp:2936-2949`. The claim is right; the lines aren't.

### Section 3, the pack's facts

**5. (B) Decision 1 hides a middle option that was measured.** The run's record
(`tasks/2026-12-23-display-shaders-design.md`) has the pack's facts at 5.3 MB whole, 2 MB for names and ids, and 110 KB
for names. The card offers only 5 MB or reading the APK. It also leaves out that every `reap` command would load the file,
because names are checked as the config loads. "Which it does nowhere else" (D 172) is overstated: `reap.apk` opens each
APK at run time for its manifest, ABIs and signers (`src/reap/apk/inspect.py:38-68`), and the design's own fallback unpacks
the APK at `apply` (D 506). I agree with "stored", but the user should see these.

**6. (A) `reap-scan shaders` can't be built where it is put.** D 182 has it fetch the APK "as the apps step does, into
`var/cache/apks/`". That cache is `reap.install.cache`, on layer 4. `reap.scan` is on layer 3, and
`tests/test_architecture.py` fails an import that points up (`docs/architecture.md`, Layers). `CLAUDE.md` also says
`reap-scan`'s caches go under `var/sources/`.
*Change:* name what moves (the cache to a lower layer), or give `reap-scan` its own download, and add it to S2's cost.

**7. (A) `unusable` misses 122 of the 146 presets reap couldn't use as written.** D 227 covers a missing pass file and a wildcard. It
doesn't cover a missing `#reference` target (16 presets, such as
`…/Megatron/STD-SCREEN-ONLY/shaders/crt-sony-megatron-ntsc-hdr.slangp`), a missing texture (`presets/crt-plus-signal/ntsc-phosphorlut` and
`ntsclut-phosphorlut`), or a preset whose chain reaches any of these. A name using one would pass validation.
*Change:* work `unusable` out on the resolved preset.

### Section 4, the setting and the table

**8. (B) A user can't point a built-in name at another shader.** `presets` is replaced whole and `parameters` merges id by id
(D 284-285; `config/merge.py:37-50`). With `shaders: {crt: {presets: [crt/crt-royale]}}` in a config, the built-in `warpY`
and `sat` stay in the merged map. Any id the new preset lacks is an error (D 306), the user can't remove it because "the
waterfall has no unset" (D 288), and a name nothing uses is checked too (D 314). On a Nova the same happens to
`game-boy`: its profile's four values outlive the user's `presets`. Decision 2's card doesn't mention
it, and the obvious way to change the default look is a config that won't load.
*Change:* when a tier sets `presets`, drop the parameters of the tiers below it. Otherwise refuse only ids written in the
same tier or above, and list this as decision 2's cost.

**9. (B) Decision 6 doesn't tell the user two things about the stacks.**
- **The Game Boy's first pass does nothing.** `pixel-art-scaling/sharp-shimmerless.slangp` has no scale line. As a pass that
  isn't last, RetroArch runs it at 1x the source (`RA: shader_vulkan.cpp:3015-3021`), and at 1x its arithmetic returns the
  same pixel (`pack: pixel-art-scaling/shaders/sharp-shimmerless.slang`, `main`). The stack is
  faithful to the video, and is `simpletex_lcd` alone in effect. As one preset it needs no composing and could ship in S3.
- **The Game Boy Color's stack isn't where the video ended.** The earlier project's record says the guide "actually ends the
  chapter on `handheld/authentic_gbc` as its content-directory preset" (`old: docs/nova-shaders.md`, Game Boy Color; also
  `old: config/looks.yaml:70-74`). The user chose "the video's stacks" from a summary without that.

**10. (C) Range as an error is stricter than RetroArch, and isn't labelled so.** D 307 refuses a value outside the range.
RetroArch reads a preset's value with no range check (`RA: gfx/video_shader_parse.c:1017-1036`), and 81 of the pack's own
presets set one outside. It is a choice, not a fact, and `parameters` can't copy what those presets do.
*Change:* say it is reap's rule, or make it a warning.

### Section 5, the files

**11. (A) The "which file, and the switch" table (D 370-377) breaks in three cases.**
- **An earlier `none`, then removed.** With `cores.snes9x` on `crt` and `systems.nintendo_snes` on `none`, reap writes
  `video_shader_enable = "false"` to `Snes9x/snes.cfg` and no preset. Remove the `none`: the look equals the one below and
  there is no preset there, so row 2 says "nothing: the file below serves". The switch in `snes.cfg` is still false, and the
  shader stays off. Row 3 has the same hole. Today's rule for a listed override would rewrite the key
  (writing.md, "RetroArch's per-core and per-system files").
- **`none` over something reap doesn't manage.** A device has `global.slangp`, or a core preset, saved from the menu and
  `video_shader_enable` true. The user writes `none` for one system. No look is set below and that system has no preset,
  so row 6 writes nothing and the shader still shows. That breaks the user's ruling that `none` at any level turns it off,
  and contradicts D 382-384, which compares with what the device holds.
- **A look removed from the config.** Row 7 leaves the preset and the switch, so deleting
  `systems.sega_master_system.settings.display.shader: crt` leaves the CRT look on. For every setting built today, removing
  the line puts the value back (writing.md, the same section). It follows from D6, but D 630-631 mentions only handing a
  system back to the menu.

*Change:* treat the switch as an ordinary key: true for a name, false for `none`, compared with what applies without the
line, and managed wherever the override exists. Use the table for the preset file alone. State the third case plainly.

**12. (A) On a fresh device the wait for the unpacking never happens.** D 490-492 waits "where the step launched RetroArch for
its first run". The steps run apps, grants, cores, settings. The cores step launches RetroArch, waits 3 seconds and
force-stops it (`cores/sideload.py:19-23`), then starts and stops it for each core. That first launch creates
`retroarch.cfg` (`RA: UserPreferences.java:91-110`). `apply` works each app out again before writing
(`settings/step.py:440-456`), finds the file, and launches nothing. So every normal first `apply` ends with the unpacking cut
short and the user told to open RetroArch.
*Change:* wait for the record after the cores step, or open RetroArch once at the end when a preset was written and the
record isn't the build's. How long the unpacking takes is unmeasured; add it to check S-c.

**13. (A) Composing is not "what RetroArch's Append does" for textures or for shared parameters.** D 427-432 says it is, D 616
tests it, and check S-f (D 585) rests on it.
- **Textures:** Append copies only each texture's id and path (`RA: gfx/video_shader_parse.c:2113-2144`). Its filter, wrap
  and mipmap lines are lost, where D 430 keeps "each with its lines". `simpletex_lcd` sets `BACKGROUND_linear = false`; after
  Append it is unset, which Vulkan reads as linear (`shader_vulkan.cpp:753`). reap's file is the more faithful, but S-f as
  worded can fail on it.
- **Shared parameters:** the second preset's *current* value wins even when that is only its shader's default (`:2163-2171`).
  D 431 carries the first preset's value in that case. No built-in stack has one.

*Change:* state both differences as reap's choice, and compare S-f with the presets' own files.

**14. (A) What happens with two passes of one alias is left unread, and it is readable.** D 311 calls the refusal "reap's
caution". RetroArch puts each pass's name, and each texture's, in one map and fails the whole chain when a name is taken
(`slang_reflection.hpp:83-92`, `shader_vulkan.cpp:1209-1260`, `:1354`). The name comes from the preset's `alias` or from `#pragma name` in the shader
(`:2977-2983`), which 33 pack files have and the stored facts don't record. So the check misses those, and a texture whose
id is a pass's name. RetroArch's limit of 1,024 parameters (`video_shader_parse.h:37-39`) isn't in the list either; the
largest pack preset has 994.
*Change:* store `#pragma name`, and check names, textures and the parameter count.

**15. (C) The note about a game's preset will be wrong for some files.** D 393-394 says of any other `.slangp` in the core's folder
that it "is the shader for the game it covers". A folder preset for a system that isn't enabled is also there, such as
`Genesis Plus GX/mastersystem.slangp`. *Change:* "for the games it covers", as the override note says.

**16. (B) Decision 5 undercounts who sees the note.** D 459 and D 467 give its cost as "a device with no known chipset". The
first design doesn't merge a chipset profile's `backend: vulkan` until its check A passes **on a device of that chipset**
(first design, check A). The RP5 is the only device at hand and is the only 865. The Nova, the Thor and the Pocket DMG are 8
Gen 2: until one is checked, all three get no shader and this note on every `plan`. The recommended note is also printed for
built-in values, which R11 says are silent; D 469 mentions R11 only against the option it argues down.
*Change:* put both on the card, and add "the 8 Gen 2 profile has Vulkan" to what the shader defaults wait on.

**17. (B) `settings: {display: {shader: none}}`, the way to turn shaders off, prints a note for every other app.** R11 prints
`<app> display.shader: no key for it` for a value the user set at any level, and D 360-361 leaves it to R11. A by-hand app
(DuckStation, NetherSX2) would list "display.shader = none" as something to do (`settings/wanted.py:125-144`). An app with
no shader already satisfies `none`.
*Change:* say `none` is met by an app with no `shader` block. It narrows R11, so ask.

**18. (B) The user's "`plan` says the pack's presence is unverified" is narrowed without saying so.** D 485 prints it only on a
`plan` that creates or changes a preset. Later runs say nothing, including after the updater has replaced the pack (D 493).
It may be the better rule, but it changes an answer the user gave (research 6). *Change:* put it to them.

**19. (C) "Nothing else in sections 4 and 5 changes" (D 503) is wrong for the fallback.** The table of notes about the pack
(D 483-487) stops applying, the `dataDir` check (D 140-142) no longer matters, and `video_shader_dir` becomes a line in
`retroarch.cfg`, which D 384 and D 536 say isn't touched. The pushed copy is also in a folder the user can move
(`data`), so the paths in every preset follow it.

### Sections 3, 5 and 6: examples and numbers

**20. (C) The JSON's reference example is wrong.** D 211 gives `hdr/crt-sony-megatron-sony-pvm-2730-sdr` the reference
`hdr/crt-sony-megatron.slangp`. The file says `#reference "shaders/crt-sony-megatron-sdr.slangp"`, which itself references
`crt-sony-megatron.slangp` in `hdr/shaders/`. The value also keeps `.slangp`, where D 223 says paths drop it. And D 224's
"its other lines as written" doesn't match D 209-210, which omit `alias0 = ""` that both files have.

**21. (C) Three counts.** The pack is 58 MB (58,149,178 bytes, as the research says); D 34 and D 500's 66 MB is disk blocks
from `du`. Nine presets name a missing pass file, not 8 (D 35, D 227): the two `phosphor-persistence`, `ossc_slot`,
`glow_trails`, `ray_traced_curvature`, `soft-pixel-art` and the three `spline36-fast-fsr`. D 36's 1,101 shader files include 12 the pack doesn't
hold; 1,089 exist.

**22. (C) The worked `plan` disagrees with itself.** D 512 says plan 4 already creates "two" of the files. D 534 says four, which
is right on an RP5: `gb`, `gbc`, `gamegear` and `ngpc`. Only `gb.cfg` is marked (D 521).

### Section 7, the checks and the plans

**23. (C) No check covers the Nova's numbers.** D 588 says S-f gates each look. It runs on the RP5, whose profile has none of the
Nova's nine values (`sat` 1.10 and the eight). They would ship unseen, on a model whose Vulkan default is itself waiting.
*Change:* gate the Nova's values on a look at a Nova, or say in decision 6 that they ship unseen.

**24. (C) S-a to S-e "gate S3's defaults" (D 588), but two have no fallback that keeps a default.** If S-b fails, D 581 says "put
to the user", so S3 has no design for that outcome. If S-c fails, only the note changes, so it gates wording. *Change:*
separate the checks that block a default from those that word a message.

### Wording

**25. (D) D 455's compare rule is too short for what it must do.** RetroArch's saved full preset spells out lines the pack's files
omit: `wrap_mode`, `mipmap_input`, `scale_type_x` and `_y` for one `scale_type`, and it leaves out a parameter equal to
the *shader's* default (`RA: :1168-1204`). "The passes with their paths resolved" should say that omitted lines compare as RetroArch's
defaults.

**26. (D) D 155-157 leaves `video_driver`'s default to S1, "if that can be done".** Decision 5's note has a different text in each
case (D 473-474). Pick one: the lines are `RA: configuration.c:439-440`, and `HAVE_OPENGL` and `HAVE_OPENGLES` are in
`Android.mk`.

## Not covered by the design

- **The brief's twelve.** All are addressed. Not settled: 4 (findings 2, 13, 14), 6 (11), 7 (3, 11), 8 (16).
- **A system moved to a core reap has no stored facts for.** Its built-in look now counts as a system's own setting, so
  `retroarch: no facts for core <core>; its settings aren't written` would print for a value the user didn't set.
- **`systems.<system>.settings` set by built-in data.** Today "the config sets the system's own settings" always means the
  user's. The notes that name systems (`settings/scoped.py:111-134`) would name fifteen the user never touched. Plan 4's R6
  changes which files are managed; nothing says it changes these notes.
- **The first game after an update.** A game launched straight from ES-DE starts the unpacking and loads the preset in the
  same run. Whether it shows an error, or half a pack, isn't in any check.
- **Decision 7 ships nothing of an answer the user gave** ("offered, off by default"). The design says so openly, and check 4
  is a fair reason; the card should say the answer is being postponed.

## What I checked and found right

- **The search order, one file loaded, only the running driver's kind, the two early returns**
  (D 70-78): each cited line read. Vulkan sets Slang only, OpenGL ES sets GLSL only.
- **Saving from the menu** (D 88-92): the two folders, and keeping the reference; read to `:1645`.
- **The bundle's keys** (D 93-98): the launcher's writes, the prefix dropped, 1 at the start, the versionCode after an error too.
- **`feedback_pass`** (D 433): `gl2.c` and `gl3.c` use it; `shader_vulkan.cpp` and `vulkan.c` don't. Append writes it as 0.
- **`video_shader_enable` and `video_smooth` are false on Android** (D 155), from the two `#if`s and `Android.mk`. Four
  scanners use `compiled_lines`.
- **The seven presets and every id**, defaults and ranges included; `mode`, not `profile`, at `gba-color.slang:25`. No
  built-in stack has a clashing parameter, texture id or alias.
- **The composed Game Boy Color file** (D 413-424), line by line against `pixel_aa.slangp` and `lcd3x.slangp`.
- **The Game Boy's stack in the video** is `sharp-shimmerless`, against `old: config/looks.yaml:85-91`.
- **R12** for all 33 systems: only Pokémon Mini. **The worked plan's folder and core names**, and its 15 and 15.
- **A user's core-level look over built-in system ones**: the table gives the user's on every system of that core, and
  rewrites a system's preset left from before.
- **The stored scan's 17 places**, the scanner lines at D 145 and D 151, and the new places against the loader's rules
  (`appdata/scan.py:147-177`): a scope with a layering, and none on `global_preset`.
