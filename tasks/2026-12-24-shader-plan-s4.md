# Shader plan S4: a look of several presets, and the two Game Boy stacks

## Status: In progress
Started: 2026-12-24 13:06 CST · Updated: 2026-12-24 13:20 CST
The reading is done and the plan is written; nothing is built yet. The RP5 is connected.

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

- 2026-12-24 13:20 CST: read `CLAUDE.md`, the design (whole), S3's record, the backlog's two S4 lines,
  `appdata/presets.py`, `appdata/shaders.py`, `settings/shaders.py`, `config/validate.py` (`_check_shaders`,
  `shader_problems`), `scan/shaderpack.py` (`Use`, `compare_shaders`), `scan/cli.py` (`_uses`), the tests S3 left, and
  the RetroArch lines above at `69a4f0e`. `adb devices`: the RP5 (`2d469d9a`) is connected. Plan written.

## Open / blocked

- The device look (check S-f for the two looks) waits for the code, then for the user's "ready".
