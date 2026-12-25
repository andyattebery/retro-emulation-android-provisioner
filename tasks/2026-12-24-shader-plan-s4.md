# Shader plan S4: a look of several presets, and the two Game Boy stacks

## Status: Done
Started: 2026-12-24 13:06 CST · Updated: 2026-12-25 17:45 CST
Built, reviewed and in `main` (`f5bcc46`). No device saw the two looks, so the two systems' defaults aren't in. A
Nova is connected since 2026-12-25: it was read, and the steps for the look are with the orchestration session.

## Goal

Build shader plan S4 (`plans/2026-12-24-display-shaders-design.md`, "The preset for several (S4, design B)", its
validation list for a name of several presets and its Cost line for S4) on `claude/shader-s4-stacks-7aaf41`: a look
whose `presets` has more than one entry, the composed file, the checks of a chain when the config loads, the compare,
the two built-in looks with their systems' defaults and the Nova's four numbers, the docs. No approval stop: the design
is approved and the user asked for no more of them. One ask of the user, for the two games on the RP5. A fresh Opus
reviewer reads the branch. The orchestration session merges; nothing is merged, pushed or rebased here.

The plan: `plans/2026-12-24-shader-s4-stacks.md`.

## Decisions

- **The chain is checked by walking it as RetroArch's Vulkan driver does,** not by the design's four sentences taken
  one at a time. `init_alias` (`shader_vulkan.cpp:1209-1262`) puts each named pass in as `name` and `nameFeedback`,
  and each texture as its id, and fails on the first key that is there already; so a pass named `XFeedback` beside one
  named `X` fails too, which "two passes with one name" doesn't say. The parameter limit is tested before RetroArch
  looks whether the id is known (`:2924-2928`), so 1,024 distinct ids and one more declaration of any of them fails.
  Both fall out of the walk; neither is a rule of reap's own.
- **Two textures with one id are refused when their file or their lines differ,** where the design says "different
  files". Append keeps the first texture whole, so a second preset whose texture has another filter would be shown
  with the first's, without a word: the design's own test, "silently drop part of it".
- **A look of one preset keeps the `#reference` form.** Only a look of several is composed.
- **The chain is checked again when a preset is decided,** in the settings step, for every look, built-in ones too.
  The config checks only looks your tiers touch (S3's decision); a built-in look the facts stop agreeing with would
  otherwise be written. It costs a walk of a few passes.
- **`textures`' 1,024-character line isn't checked.** RetroArch reads the `textures` line into a buffer of that size
  (`video_shader_parse.c:784`); 64 long ids could pass it. No preset of the pack comes near, and two looks' worth
  can't without first passing 64 textures.

- **No device, by the user's situation.** The RP5 was connected and the dry run was ready; the user had been asked
  for "ready" once. At about 13:21 the orchestration session passed on that the user was out of time and the RP5 was
  leaving as a gift: nothing more is written to it and nothing is asked. So the task's own fallback applies: the looks
  ship usable by name, the two systems' defaults stay out, and the look is a backlog line for the user.
- **A preset that samples a pass by number isn't refused; settings.md says the limit.** The review found it: such a
  shader means a pass of its own preset, and behind another preset the number is another pass (38 of the 1,343 usable
  presets, recounted from the APK; none in a built-in look). RetroArch's Append does the same, so the design's list
  doesn't cover it. A check needs the shader facts to hold what each pass file samples, and a fact about the pack is
  the scanner's to write, never typed by hand; that is a scanner change and a re-accept of the pack, not S4's. It is a
  backlog line, with the evidence.

## What the reading found

- **Append** (`video_shader_parse.c:2093-2175`, read at `69a4f0e`): passes concatenated; a texture of the second
  preset is taken only when its id isn't there yet, and only its id and path are copied; each parameter takes the
  first preset's value if it has the id, then the second's if it has it. So across several presets the value is the
  last preset's that declares the id.
- **The Vulkan chain** (`shader_vulkan.cpp:2924-2949`): a second declaration of an id must match in text, default,
  lowest, highest and step, or the whole chain fails. `:2977-2983`: a pass's name is its shader's `#pragma name`, and
  the preset's `alias` over it. `:3015-3018`: a pass with no scale line is `source` at 1, and `viewport` only when it
  is the last. So a preset's last pass that relied on being last runs at the game's size once another preset follows
  it, under Append and in reap's file alike.
- **The limits** (`video_shader_parse.h:29-39`): 64 passes, 64 textures, 1,024 parameters. A full preset with more
  passes is cut to 64 (`video_shader_parse.c:1915`), its textures to 64 (`:793`).
- **What RetroArch saves over a composed file:** a full preset (`:1612-1619`: a preset in the config folder with no
  reference can't be referenced, "Saving full preset"). Each pass's path is written relative to the file
  (`:1161-1166`), from the path as the preset gave it, not a resolved one, so it leads back to
  `/data/user/0/<package>/…`; every pass gets `alias`, `wrap_mode`, `mipmap_input`, `float_framebuffer` and
  `srgb_framebuffer`, a filter line only where one was given, the scale as `scale_type_x`/`_y` and `scale_x`/`_y`;
  parameters only where they differ from the shader's default; a texture's path by
  `fill_pathname_abbreviated_or_relative`, the shorter of a relative path and one that starts with `:` or `~`.
  `loaded_text` reads all of that already (S3 built both forms); an abbreviated texture path is one it can't follow,
  so that file is left with why.
- **The three presets,** from the stored facts: `gba-color` is two passes and two textures (`SamplerLUT1`,
  `SamplerLUT2`, both `linear = true`), ids `LUT_selector_param`, `darken_gamma`, `mode`, `darken_screen`; `pixel_aa`
  is two passes, four `PIX_AA_*` ids; `lcd3x` is one pass, `brighten_scanlines` and `brighten_lcd`. No id is shared,
  no pass has a name, no preset sets a value of its own. So `game-boy-advance` is five passes and `game-boy-color`
  three, and the composed files hold no parameter line on a device without a profile.
- **S3's harness is still there:** `/private/tmp/claude-501/s/243942834587/scratchpad/tools/sf.py` and its copied
  workspace `sf/`, whose `state.json` has the record of the RP5's three presets.

## Progress

- ~2026-12-24 13:10 CST: read `CLAUDE.md`, the design (whole), S3's record, the backlog's two S4 lines,
  `appdata/presets.py`, `appdata/shaders.py`, `settings/shaders.py`, `config/validate.py` (`_check_shaders`,
  `shader_problems`), `scan/shaderpack.py` (`Use`, `compare_shaders`), `scan/cli.py` (`_uses`), the tests S3 left, and
  the RetroArch lines above at `69a4f0e`. `adb devices`: the RP5 (`2d469d9a`) is connected. Plan written.

- 2026-12-24 13:20 CST: **built.** `991a1b7`: `chain_problems`, `loaded_look` and `look_text` in
  `appdata/presets.py`; `_check_shaders` and `shader_problems` take a list; the settings step hands the list on and
  walks the chain of each look it writes; the scanner's `Use` is a look's whole list and a broken chain is Broken;
  `game-boy-advance` and `game-boy-color` in `defaults.yaml`, the Nova's four numbers in `profiles.yaml`. Tests with
  it: 22 new, each named for its case. `b265ffa`: settings.md, configuration.md, defaults.md, writing.md, scanning.md,
  spec.md. Both suites: 2480 passed, 1 skipped, on 3.14 and on 3.11.
- 2026-12-24 13:20 CST: **the case set, run:** of the pack's 1,822 presets 1,343 are usable, and none of the 1,343
  has a chain problem by itself (now a test, which closes S2's backlog line). One id is a texture's in 8 usable
  presets and a parameter's in 4 others: `MASK`. Stacked, a preset file would have one `MASK` line for the two, and
  RetroArch would read the parameter as the number the texture's path starts with, 0. So `chain_problems` refuses a
  texture id that is a parameter id too; it is the file's limit, not the driver's.
- 2026-12-24 13:20 CST: **the RP5, read only.** S3's harness and its workspace copied into this session's scratchpad
  (`tools/sf.py`, `sf4/`), the config given `game-boy-advance` for the GBA and `game-boy-color` for the GBC, the
  harness narrowed to those two systems' four files. Its dry run from this branch lists five lines: the switch in
  `mGBA/gba.cfg` and `Gambatte/gbc.cfg`, the two presets, and `video_scale_integer` true in `Gambatte/gbc.cfg` (7x is
  93.3% of the screen). The last is `main`'s whole-number scaling, which the RP5 hasn't had applied yet; `apply` writes
  every change of a file it is handed, so it goes with the switch. The RP5 still has S3's three looks and nothing in
  `mGBA/` or `Gambatte/` for these two. Asked the user for "ready", in one message with what to look at.
- 2026-12-24 13:20 CST: a fresh Opus reviewer started on `6b4a226..b265ffa`, with the requirements, the files, where
  RetroArch's source is, and none of my conclusions.

- 2026-12-24 13:21 CST: the orchestration session's message: no device, no question to the user. Told it where S4
  stood. `2f3565b`: the look at the two stacks and the two defaults are in the backlog under "Waits on the user";
  defaults.md and devices.md say nobody has seen the two looks; S3's and S2's lines for S4 left the backlog.
- 2026-12-24 13:36 CST: **the review,** by a fresh Opus reviewer that read `6b4a226..b265ffa` against the
  requirements and RetroArch's source and ran its own cases on the shipped facts: 116,063 lists of two or three
  usable presets, 105,011 of them clean; for every clean one, what reap writes loads as the look, the values match its
  own model of Append, and a full preset written by `video_shader_write_root_preset`'s rules compares equal;
  `chain_problems` was never laxer than its model of the driver's walk. It found no wrong value and no rewrite loop.
  Each finding was checked against the source or the code, and taken:
  1. A preset whose shader samples a pass by number reads the wrong pass behind another. Confirmed:
     `crt/shaders/geom-deluxe/phosphor_apply.slang` line 20 samples `PassFeedback1`, and 38 usable presets have such a
     file. Not built (see Decisions): a bullet in settings.md and a backlog line.
  2. writing.md said a file saved unchanged over a look of several is still the config's look. With a texture whose
     path RetroArch abbreviates it is one reap can't follow. The sentence says so now; the test's saved file has the
     texture's path absolute, which is what `fill_pathname_abbreviated_or_relative` gives from the config folder, and
     also covers the relative and the abbreviated form.
  3. Ten one-line faults no test caught, each now caught: a `#reference` preset in a stack bringing no passes; a
     texture path a chain replaces; a texture's `mipmap` and `wrap_mode` lines and a pass's other lines dropped; a
     declaration's lowest and highest not compared; `#pragma name`, `shader_problems` and the settings step each
     skipping a look of one preset; the scanner's `_uses` keeping a look's first preset only; a default finer than
     six places rounded. One more test composes six real stacks from the shipped facts, `game-boy-advance` among them.
  Both suites: 2487 passed, 1 skipped, on 3.14 and on 3.11.

- 2026-12-25 17:45 CST: **a Nova is connected; read only.** The orchestration session passed on the user's words, "the
  nova is connected now. tell the threads if they are waiting on answers from reading it", with the rule that threads
  only read and send it the steps for anything more. What the reads show (serial `6624e18`, QCS8550, 960x1280, modes
  at 60 and 120 Hz): RetroArch 1.22.2, versionCode 1763607214, the build the shader facts describe; `dataDir` and
  `bundle_assets_dst_path` both `/data/user/0/com.retroarch.aarch64`; `bundle_assets_extract_last_version` 1763607214;
  `auto_shaders_enable` and `auto_overrides_enable` true; `video_driver` `gl`, `video_shader_enable` false; no preset
  file of either kind anywhere under `RetroArch/` or its `Android/data` folder; `RetroArch/config` holds
  `Snes9x/Snes9x.cfg`, `mGBA/mGBA.opt` and `remaps/`; 989 GBA and 450 GBC games on the card. Not readable: which cores
  are installed.
- 2026-12-25 17:45 CST: **neither open question is answered by a read.** The look needs Vulkan, a written preset and
  the user's eyes; what RetroArch saves over a stack needs a save, and the Nova holds no saved preset to read instead.
  What the reads do settle is that the check can run there as it stands: S3's harness, pointed at the Nova with a
  config that gives the two systems their looks, lists five lines and no more in its dry run, from this branch and
  from `main` at `18cc083`: `video_driver` to `vulkan`, the switch in `mGBA/gba.cfg` and `Gambatte/gbc.cfg`, and the
  two presets with the Nova's numbers, `(brighten_lcd 6, darken_screen 0.4, mode 2)` and `(brighten_lcd 5)`. So on the
  Nova the check also shows the four numbers of decision 6 that no device has shown. The harness, its config and the
  steps are in the shared notes folder, `s4-nova-check/`; the steps went to the orchestration session, which runs
  every thread's device steps in one sitting.

## Summary of the final read

- **Naming:** a look "of several presets" in the docs, the messages and the code; `loaded_look` and `look_text` beside
  S3's `loaded_pack` and `preset_text`, which they call for a look of one; "chain" is the passes RetroArch loads as
  one, in `chain_problems`, `_Chain` and configuration.md. The scanner's `Use.presets` is the look's list.
- **Structure:** what a look loads, the text for it and the chain's checks are in `reap.appdata.presets`, pure, from
  the facts; the config, the settings step and the scanner each call `chain_problems` and word their own line.
  Nothing new names RetroArch outside its docstrings' source references.
- **Leftovers:** in `tasks/backlog.md`: the look and the two defaults (the user); a save over a composed file on a
  device; the numbered-pass check (the scanner); the `textures` line's length.
- **Goal:** `presets: [a, b, c]` gives a look whose file lists every pass, refused as the config loads where RetroArch
  wouldn't load it whole, and compared by what loads. `game-boy-advance` and `game-boy-color` exist, with the Nova's
  numbers. Not met: the two systems don't have them by default, since no device showed them.

## Open / blocked

- The device look waits for the orchestration session's sitting with the Nova and the user (`tasks/backlog.md`,
  "Waits on the user"; the steps are in the shared notes folder, `s4-nova-check/README.md`). When it has run: the two
  systems' defaults if both look right, and what RetroArch saved over `mGBA/gba.slangp` against `loaded_text`. The scratchpad's `tools/sf.py` and `sf4/` (S3's harness, narrowed to the two systems) go with the next
  reboot; nothing was written with them.
