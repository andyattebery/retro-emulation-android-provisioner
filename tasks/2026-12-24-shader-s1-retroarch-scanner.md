# Shader plan S1, RetroArch's scanner: the plan and the run

## Status: In progress
Started: 2026-12-24 00:59 CST · Updated: 2026-12-24 01:19 CST
The plan is approved and being built on this branch; Tasks 1 to 4 of 6 are done.

## Goal

Write the implementation plan for shader plan S1 (section 2 of `plans/2026-12-24-display-shaders-design.md`, on branch
`claude/display-shaders-design-8180d0` at `14b26f2`, approved by the user on 2026-12-24), get the user's approval, then
build it on this branch (`claude/epic-bassi-2923b5`):

1. four preset places in RetroArch's stored scan (`game_preset`, `content_folder_preset`, `core_preset`,
   `global_preset`), read from `gfx/video_shader_parse.c`;
2. a place `bundled_shaders`, read from `frontend/drivers/platform_unix.c`;
3. defaults that sit under `#if`, followed with the Android build's defines from
   `pkg/android/phoenix-common/jni/Android.mk`;
4. the vocabulary (`shader_preset`, `keys_from: shaders`) in `reap.appdata` and `docs/topics/scanning.md`;
5. the stored scan accepted again, no `format` bump.

Done: the plan in `plans/`, approved; the scanner, tests, stored scan and docs committed; the suite passing on both
Pythons; an independent Opus review with its findings checked and applied; leftovers in `tasks/backlog.md`. No merge,
push or rebase: the orchestration session merges. No device is used.

## Decisions

- **The user's answers, 2026-12-24, on a card:** the bundled shaders' place stores `shaders` ("`shaders` (Recommended)"), and the
  plan is approved ("Build it").
- **The bundled shaders' path, as it was put.** The design's `shaders/shaders_slang` can't be read from the line it
  names. Recommended: store `shaders`, as `platform_unix.c` has it, and let S3 add the rest from S2's `root`. Not
  recommended: read `shaders_slang` from the updater's line (a line about another folder standing in for this one), or
  type it (a hand-typed fact about the APK).
- **Which names a `#if` counts as defined:** what `Android.mk` passes in a branch the arm64 build takes; five names
  the NDK's compiler defines, stated in the scanner; nothing else. A name that starts with `_` must be one the scanner
  knows, or the scan fails. Why not the other scanners' rule (every name known, or fail): `config.def.h` names 109
  macros, 83 of them other platforms', and `Android.mk` already says which of the ordinary ones the build passes. Why
  not "anything unknown is undefined": no build file says what a compiler defines, so a new `__X__` would be guessed.
- **The `#if` reader is a real reader of C's rules, shared, in `cpp.py`.** The three older ones turn `defined(X)` into
  `True` or `False` and `eval` the rest; `config.def.h` has 15 conditions they can't read (`_MSC_VER >= 1910`,
  `TARGET_OS_TV`, `#if 0`, `WINAPI_FAMILY == WINAPI_FAMILY_PHONE_APP`).
- **`#if` is followed for defaults only, not for which keys exist.** Tried in the scratchpad: 88 of 796 `SETTING_`
  lines aren't compiled by the Android build under these defines, `network_cmd_enable` among them, which hangs on
  `HAVE_COMMAND`. `Android.mk` doesn't pass that name; whether one of RetroArch's headers defines it wasn't read.
  So following `#if` there may need the headers' own defines, which nothing here reads. Left for the backlog.
- **Only `video_driver` of the driver keys gets its default.** Fourteen more are set the same way
  (`configuration.c:2816` on, at `v1.22.2`); none is needed yet.
- **The Vulkan condition rests on both Android contexts,** so a release that gives the OpenGL ES one Slang support
  fails the scan.
- **`accept`, not a script, rewrites the stored scan:** the newest tag is still `v1.22.2` (checked 2026-12-24), so
  `accept` brings the scanner's changes and nothing else.

## Progress

- 2026-12-24 00:59 CST: read the design whole, `docs/spec.md`, `docs/architecture.md`, `docs/topics/scanning.md`, the
  scanner, its tests, `reap.appdata.scan`, `scan/apps/cpp.py`, both copies of `tasks/backlog.md`, and the example plan
  and task file (`2026-12-23-display-2-native-sizes`). The shared notes folder is empty.
- 2026-12-24 00:59 CST: every RetroArch line the plan leans on re-read at `v1.22.2`
  (`69a4f0ea1e8aaf442ae4858f2e7f2b31a1776576`) in the main checkout's cache. All as the design cites them:
  - `gfx/video_shader_parse.c:2843-2927`, `video_shader_load_auto_shader_preset`: `dirs[0]` is the menu config
    folder; in each folder the game's, the content folder's, the core's, then `"global"`, each returning at the
    first found. `:2773-2819`, `video_shader_load_shader_preset_internal`: only the types the context's flags allow,
    by `video_shader_get_preset_extension` (`:2397-2413`, `".slangp"` for `RARCH_SHADER_SLANG`).
  - `:3077-3134`, `video_shader_get_current_shader_preset`: `if (!video_shader_enable) return NULL;` (`:3089-3090`)
    and `if (auto_shaders_enable)` (`:3119`) around the call (`:3121`).
  - `gfx/drivers_context/android_vk_ctx.c:239-248`: the Vulkan context sets `GFX_CTX_FLAGS_SHADERS_SLANG`, under
    `HAVE_SLANG` and `HAVE_SPIRV_CROSS`, both of which `Android.mk` passes with `HAVE_VULKAN`.
    `android_ctx.c:264-273`: the EGL context sets `GFX_CTX_FLAGS_SHADERS_GLSL` only.
  - `config.def.h:476-481` (`DEFAULT_VIDEO_SMOOTH`), `:497-502` (`DEFAULT_SHADER_ENABLE`, under `RARCH_CONSOLE`),
    `:915` (`DEFAULT_AUTO_SHADERS_ENABLE true`, defined once).
  - `configuration.c:417-497`, the `VIDEO_DEFAULT_DRIVER` chain (`VIDEO_GL` at `:439-440`); `:1074-1081`,
    `config_get_default_video` (`case VIDEO_GL: return "gl";`); `:2816` and `:2922-2925`, where `video_driver` takes
    it. The key's own line (`:1561`) has `NULL` for a default.
  - `frontend/drivers/platform_unix.c:1636-1637`: `app_dir` joined with `"shaders"`; `app_dir` is the launcher's
    `DATADIR` extra (`:1590-1600`).
  - `pkg/android/phoenix-common/jni/Android.mk`: 106 `-D` names, some under `ifeq` (`TARGET_ARCH_ABI`, `GLES`,
    `HAVE_VULKAN := 1`, `GIT_VERSION`). `Application.mk` and `build.gradle` set no `GLES`; the `aarch64` flavor's
    `abiFilters` are `arm64-v8a` and `x86_64`.
- 2026-12-24 00:59 CST: **one thing isn't as the design has it.** `platform_unix.c:1636-1637` says `shaders`, not
  `shaders/shaders_slang`. The file names `shaders_slang` nowhere. In the tree it is the Online Updater's folder name
  (`menu/cbs/menu_cbs_ok.c:5296`, joined to the folder `video_shader_dir` holds, `:5302`), and in the APK it is the
  asset path, which is plan S2's `root`. So the scanner can't read `shaders/shaders_slang` from the file the design
  names without typing half of it.
- 2026-12-24 00:59 CST: measured in `config.def.h`: 712 `DEFAULT_` defines of 583 names, 75 of them defined more than
  once; 182 `#if` lines naming 109 macros (26 that `Android.mk` passes somewhere, 35 that start with `_`, 48 others);
  15 conditions hold a comparison or a bare name (`_MSC_VER >= 1910`, `TARGET_OS_TV`, `#if 0`).
- 2026-12-24 00:59 CST: the settings step doesn't read a place its mapping doesn't write (`settings/step.py`,
  `settings/scoped.py:_stacked` takes `stack` places only), so the five new places change nothing it does.

- 2026-12-24 01:09 CST: the two readers that aren't obvious tried in the scratchpad on the real files (no repo
  change): the `Android.mk` reader gives 92 names passed, `GIT_VERSION` and `HAVE_GIT_VERSION` unknowable; the `#if`
  reader takes all 182 conditions of `config.def.h`. With them `video_shader_enable` and `video_smooth` read `false`
  and the driver chain gives `VIDEO_GL`, `gl`. 103 other keys' defaults change: 59 gain one, 44 lose one, and all 44
  are keys whose own `SETTING_` line the build doesn't compile. Every compiled `SETTING_` line that names a `DEFAULT_`
  macro finds it defined, which a wrong set of defines would break. None of the 7 keys the mapping writes changes.
- 2026-12-24 01:09 CST: `reap-scan apps scan retroarch` with the scanner as it is: `v1.22.2`, no change; `--reviewed`
  reproduces the stored scan.
- 2026-12-24 01:09 CST: the plan written and checked against the design's section 2.
- 2026-12-24 01:11 CST: the user approved the plan and chose `shaders` for the bundled shaders' place. The build follows the plan
  inline; this file is its ledger (no `.superpowers` workspace: the task-file rule covers it).
- 2026-12-24 01:11 CST: **Task 1 done.** `shader_preset` and `shaders` are in `reap.appdata` and in scanning.md's Places. The new
  test failed first (`format must be one of`), then passed; the suite passes on 3.14 and 3.11 (1,940 passed, 1 skipped).
- 2026-12-24 01:13 CST: **Task 2 done.** `cpp.if_holds` reads a `#if` by C's rules with a tokenizer and a small reader, no `eval`;
  the module docstring names each reader's users (the backlog's stale-docstring line). Its tests failed first (no
  `if_holds` to import), then passed. Added to the plan's cases: `!!defined(X)`, `!0 == 1`, two operands with no
  operator, `defined(1)`, and an octal `010`, which is refused, not read.
- 2026-12-24 01:16 CST: **Task 3 done.** `_build_defines` (Android.mk and the flavor's ABIs), `_condition_in`, `_defaults` over
  the compiled lines and `_video_driver` are in the scanner. The tests failed first (no `ANDROID_MK`), then passed. Run
  on the real files from the scratchpad: 92 names passed, 488 macros with a default, `video_shader_enable` `false`,
  `video_smooth` `false`, `video_driver` `gl` at `configuration.c:440`.
  - Ruling: four cases added to the plan's "can't follow" test (a `_` name Android.mk passes for another ABI is known,
    not refused; an `ifeq` on a function call; an `endif` with nothing open; `video_driver` no longer a key) — each is
    a rule the plan states and gave no test — nothing if wrong, they only pin stated behaviour.
  - Ruling: `_video_driver` runs only when the file has keys — otherwise a `configuration.c` with nothing in it would
    report "no VIDEO_DEFAULT_DRIVER" in place of "no keys found", the message its test and scanning.md promise — none.
  - Ruling: three older tests' `GRADLE` edits follow the fixture's new `ndk` block; the plan's `arguments` line number
    was 6 and is 7 — the plan's count was off — none.
- 2026-12-24 01:19 CST: **Task 4 done.** `_presets` and `_bundled_shaders` are in the scanner, and `BEYOND` names the parameters,
  the two other folders and `.glslp`. The tests failed first (no `SHADERS`), then passed.
  - Ruling: the extension's error says "no longer names RARCH_SHADER_SLANG", without the plan's "'s" — one reader,
    `_returned`, serves the extension and both driver names, with one message — none.
  - Ruling: four cases added to the plan's "moved" test (the `"global"` try, the internal function renamed, the Vulkan
    driver's name gone, the `DATADIR` extra gone) — tokens the plan lists and gave no test — none.

## Open / blocked

- Tasks 5 and 6.
