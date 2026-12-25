# Shader plan S1, RetroArch's scanner: the plan and the run

## Status: Done
Started: 2026-12-24 00:59 CST · Updated: 2026-12-24 01:46 CST
Built, accepted, reviewed and fixed on `claude/epic-bassi-2923b5`; the suite passes on both Pythons. Merged into `main` as `c5e51e4`.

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
- 2026-12-24 01:24 CST: **Task 5 done.** The scan of `v1.22.2` with the new scanner: 5 New (the places), 106 Changed (defaults
  only), nothing Gone or Broken, no scanner problem. The three wanted read `false`, `false` and `gl`. The other 103
  were reviewed (below) and nothing stopped. `accept` stored 5,541 keys in 22 places; `scan --reviewed` reproduces it
  and a fresh `scan` says no change. The mapping's `reviewed` line didn't change. scanning.md has the default rule,
  the presets among the cases and a triage row; architecture.md's `cpp` row has `if_holds`.
  - Ruling: `tests/test_settings_places.py`'s shipped-data test lists every scoped place by name, so it gained the
    three scoped presets (`game_preset` refused for `{game}`, the other two filled) — the plan missed that a test
    outside the scanner's names RetroArch's places — none; nothing under `src/reap/settings/` changed.
  - The plan's "65 names" was the gained keys' alone; with the lost ones' it is 77.
- 2026-12-24 01:35 CST: **Task 6, the read-through.** `retroarch.py`, `cpp.py`, the tests and the doc hunks read end to end. Three
  spots tidied: `_video_driver` runs after the "no keys" check, not behind an `if`; a token helper returned a line
  nothing used; a docstring said `app_dir` and `dataDir` are the same folder, which the scanner takes and doesn't read.
  - Naming: the new readers follow the file's (`_presets` beside `_overrides`, `_remaps`, `_core_options`); the
    constants are upper-case like `CONFIG` and `FMT`.
  - Structure: each place reader finds its function, checks what it rests on, and writes `places` and `where`, as the
    older ones do. The `#if` rule is stated once, in the module docstring.
  - Leftovers: none in the code; the backlog has the rest.
  - Goal: the five places, the three defaults, the two words, the stored scan and the docs are as the plan says, with
    `shaders` for the bundled path.
- 2026-12-24 01:35 CST: **The independent review** (a fresh Opus subagent, given the diff, the plan, the design and the real files,
  not this session's conclusions). It found no wrong fact in the stored scan, and five weaknesses. Each was checked
  against the code and the source before it was taken; all five were real and are fixed, test first:

  | finding | checked | what became of it |
  |---|---|---|
  | 1. six edits to `video_shader_parse.c` left every preset check passing: a try that no longer returns, Slang dropped from the kinds tried, the caller's two folders swapped, the path's parts swapped, the early return gone, the game's name read another way | so: the reader only looked for tokens | `_pinned` holds each function to patterns that say what it does; `_TRY` includes each try's `return`. Twelve new cases, one per edit and more. The real file passes all of them |
  | 2. a variable or flag reaches `ndk-build` through a wrapped `arguments` list, `cFlags` in the `ndkBuild` block, or `Application.mk`, which the scanner didn't read | so, for all three | `_ndk_build` allows an `ndkBuild` block only `Android.mk`'s path and `arguments` with no `=` on one line; `Application.mk` is read, and may neither set a variable `Android.mk`'s conditionals read nor pass a `-D` |
  | 3. `X := 1 # comment` kept the comment in the value; a `-D` in a comment counted; `export X := …` wasn't read; a later `DEFINES :=` kept earlier names; a second `else` flipped back | so; none is in the real file | comments are cut before a line is read; `export` and `override` are read; the last two are scanner problems |
  | 4. ten mutants of the `Android.mk` reader, the toolchain names, `_outermost_if` and `<`/`>` passed every test | so: run again on a scratch copy | a direct test of `_build_defines` on a made-up makefile (taken, skipped, unknowable, nested, `+=`, a value, the arch); the chain in the fixture is nested as the real one is; a default decided by `__ANDROID__`; four comparison cases. Fourteen mutants now fail the tests; the fifteenth, the `export` one, didn't apply as written and is covered by the direct test |
  | 5. a key with two `SETTING_` lines took its default from the first, compiled or not: `video_fullscreen_x` and `_y` had none, and the new doc sentence claimed more than the code did | so (`configuration.c:2509-2515`) | of the two lines the compiled one counts (`_compiled`). The scan was accepted again: both keys gain `0` (`config.def.h:319-320`), and nothing else changes |

  Its smaller points: `linux` and `unix`, which the compiler defines in the GNU modes `Android.mk` uses and which
  have no underscore to make the rule ask, joined `TOOLCHAIN`; the docs' preset sentence gained the two other
  folders; `private` standing for two folders went to S3's backlog line and the shared note; two things the `#if`
  readers refuse loudly went to the backlog, as did the older place readers' loose tokens. Not taken: a guard against
  2,000 nested `!`, which no source has.
  - Ruling: `_build_defines` takes `Application.mk`'s lines too, so its signature is `(mk, application, gradle)`, and
    the scanner reads one more file — the plan had two — none: the file is 42 lines.
  - Ruling: the token helper `_has` became `_pinned`, and three error messages changed with it — the old ones named a
    token, the new ones say what the function no longer does — none.
- 2026-12-24 01:35 CST: after the fixes: `scan` reports 2 Changed and nothing else, `accept`, `scan --reviewed` reproduces the
  stored scan; the suite passes on 3.14 and 3.11 (2,032 passed, 1 skipped). 108 keys' defaults changed in all.
- 2026-12-24 01:35 CST: leftovers are in `tasks/backlog.md` (two lines under "Waits on a named plan", a section at the end), and a
  note for S3 and the merge is in the shared notes folder (`s1-retroarch-scanner-for-s3.md`).
- 2026-12-24 01:46 CST: **merge notes for the session that merges into `main`**, at its request (relayed by the display design
  thread): `s1-merge/` in the top session's shared notes folder, beside `plan-2-merge/`. Made in a scratch clone, no
  branch touched: `main` at `f23ac42`, then plan 3 (`edd6a3b`), the system set, copy-library's follow-up, the two
  design branches, plan 4 (`5ad503e`), then this branch at `965c602`.
  - S1 conflicts in two files, one place each: `docs/architecture.md`'s `scan/apps/` row (plan 3's row, with
    `retroarch` and `if_holds` put into it) and scanning.md's triage table (S1's two rows, then plan 3's two). The
    folder has both files as they should read.
  - The merged result passes on 3.14 and 3.11 (2,262 passed, 1 skipped), and `scan --reviewed` reproduces the stored
    scan there.
  - With plan 4's mapping, the new defaults change one thing: where `video_smooth` or `video_driver` isn't in the
    file and the wanted value is `false` or `gl`, `plan` lists nothing, where it listed `(absent) -> …` before. Run as
    an experiment on the merged tree with and without S1: 33 cases, four lines differ.

## Open / blocked

Nothing here. The orchestration session merges; `tasks/backlog.md` carries what is left.

## The review of the changed defaults (Task 5, step 3)

Made by a throwaway script over the scanner's own `_build_defines` and `_condition_in`, then read line by line. 106
keys change: the three wanted, 59 more that gain a default and 44 that lose one (and two more after the branch's
review, `video_fullscreen_x` and `_y`, in Progress above). No `plan` changes: none is a key the
mapping writes or a place's condition names.

**The 77 names in the conditions that decide them, and how each reads:**

| reads as | names | why that is right for the arm64 Android build |
|---|---|---|
| defined: `Android.mk` passes it (11) | `ANDROID`, `HAVE_DYNAMIC`, `HAVE_GFX_WIDGETS`, `HAVE_IMAGEVIEWER`, `HAVE_MENU`, `HAVE_NETWORKING`, `HAVE_ONLINE_UPDATER`, `HAVE_OPENGLES2`, `HAVE_THREADS`, `HAVE_XMB`, `RARCH_MOBILE` | read from the file. `HAVE_OPENGLES2` hangs on `GLES` being unset, which holds for every file in the tree; it decides `menu_shader_pipeline` alone |
| defined: the compiler's (2) | `__ANDROID__`, `__linux` | stated in the scanner. `__ANDROID__` decides `menu_scale_factor`; `__linux` only sits beside `!defined(ANDROID)` |
| not defined: another console, handheld or OS (22) | `DINGUX`, `DINGUX_BETA`, `EMSCRIPTEN`, `GEKKO`, `HAKCHI`, `HW_RVL`, `IOS`, `MIYOO`, `OSX`, `PS2`, `PSP`, `RARCH_CONSOLE`, `RETROFW`, `RS90`, `SN_TARGET_PSP2`, `VITA`, `WEBOS`, `WIIU`, `XENON`, `HAVE_LIBNX`, `HAVE_ODROIDGO2`, `HAVE_LIBSHAKE` | each is passed by that target's own build. `RARCH_CONSOLE` is the consoles' counterpart of the `RARCH_MOBILE` that `Android.mk` passes; it decides `video_shader_enable`, `load_dummy_on_core_shutdown` and `audio_rate_control`, and the earlier project saw on a Nova that presets load only once `video_shader_enable` is set, which fits `false` |
| not defined: another distribution or store (5) | `HAVE_LAKKA`, `HAVE_LAKKA_SWITCH`, `HAVE_STEAM`, `HAVE_MIST`, `HAVE_WINDOW_OFFSET` | build options of Lakka, Steam and others |
| not defined: a library the Android build has none of (9) | `HAVE_CDROM`, `HAVE_D3D10`, `HAVE_D3D11`, `HAVE_D3D12`, `HAVE_FFMPEG`, `HAVE_MPV`, `HAVE_MICROPHONE`, `HAVE_WASAPI`, `UDEV_TOUCH_SUPPORT` | `Android.mk` passes none of them, and lists every `HAVE_` it does. `HAVE_FFMPEG` and `HAVE_MPV` decide `builtin_mediaplayer_enable` `false`; the rest only decide keys that lose a default |
| not defined: another system's headers (5) | `MAC_OS_X_VERSION_MAX_ALLOWED`, `TARGET_OS_IOS`, `TARGET_OS_IPHONE`, `WINAPI_FAMILY`, `WINAPI_FAMILY_PHONE_APP` | Apple's and Windows' SDKs define them |
| not defined: another compiler's or system's own (23) | `_3DS`, `_M_X64`, `_WIN32`, `_XBOX`, `_XBOX1`, `_XBOX360`, `__APPLE__`, `__MACH__`, `__POWERPC__`, `__PPC64__`, `__PS3__`, `__PSL1GHT__`, `__WINRT__`, `__arm__`, `__i386__`, `__i486__`, `__i686__`, `__powerpc64__`, `__powerpc__`, `__ppc64__`, `__ppc__`, `__x86_64__`, and `__CONFIG_DEF_H` | in the scanner's `ELSEWHERE`. `__arm__` is the 32-bit ARM compiler's, and arm64's defines `__aarch64__` instead; it decides `xmb_shadows_enable` `true`. `__CONFIG_DEF_H` is the file's own guard |

None is a name that could be defined for Android some other way, so nothing stopped the task. What stays unproved is
in the plan's "Enforced by code, or convention": a macro one of RetroArch's headers defines, and `GLES` on the
buildbot's command line.

**The 61 keys that gain a default** (the three wanted less `video_driver`, and 59 more), each with the branch the
build takes:

| key and default | the condition its taken branch sits under |
|---|---|
| `midi_output` OFF | `#if defined(_WIN32) && !defined(_XBOX) && !defined(__WINRT__) > #else` |
| `input_osk_overlay_opacity` 0.7, `input_overlay_opacity` 0.7 | `#ifdef HAKCHI > #else` |
| `input_bind_hold` 1 | `#if defined(ANDROID)` |
| `menu_shader_pipeline` 1 | `#ifdef HAVE_MENU / #if defined(HAVE_OPENGLES2) \|\| (defined(__MACH__)  && defined(MAC_OS_X_VERSION_MAX_ALLOWED) && (MAC_OS_X_VERSION_MAX_ALLOWED < 101200))` |
| `input_max_users` 8 | `#if defined(DINGUX) > #else` |
| `menu_scale_factor` 0.75 | `#if defined(VITA) > #elif defined(__ANDROID__)` |
| `video_aspect_ratio` 1.3333 | `#if defined(XENON) \|\| defined(_XBOX360) \|\| defined(__PSL1GHT__) \|\| defined(__PS3__) > #elif defined(_XBOX1) \|\| defined(GEKKO) \|\| defined(ANDROID)` |
| `autosave_interval` 10 | `#if defined(__i386__) \|\| defined(__i486__) \|\| defined(__i686__) \|\| defined(__x86_64__) \|\| defined(_M_X64) \|\| defined(_WIN32) \|\| defined(OSX) \|\| defined(ANDROID) \|\| defined(IOS) \|\| defined(DINGUX)` |
| `video_windowed_position_height` 720 | `#if defined(WEBOS) > #else` |
| `video_font_size` 32 | `#if defined(DINGUX) > #elif defined(PS2) > #else` |
| `video_windowed_position_width` 1280 | `#if defined(WEBOS) > #else` |
| `xmb_layout` 0 | `#ifdef HAVE_MENU / #ifdef HAVE_XMB / #ifdef HAVE_ODROIDGO2 > #else` |
| `audio_out_rate` 48000, `microphone_rate` 48000 | `#if defined(GEKKO) \|\| defined(MIYOO) > #elif defined(_3DS) \|\| defined(RETROFW) > #elif defined(EMSCRIPTEN) > #else` |
| `input_rumble_gain` 100 | `#if defined(DINGUX) && defined(HAVE_LIBSHAKE) > #else` |
| `rewind_granularity` 1 | `#if defined(RETROFW) \|\| defined(MIYOO) > #else` |
| `input_sensors_enable` false | `#if defined(ANDROID)` |
| `materialui_dual_thumbnail_list_view_enable` false | `#if defined(RARCH_MOBILE)` |
| `keyboard_gamepad_enable` true | `#if TARGET_OS_IPHONE > #else` |
| `notification_show_autoconfig` true | `#if defined(HAVE_LIBNX) && defined(HAVE_GFX_WIDGETS) > #else` |
| `threaded_data_runloop_enable` true | `#if defined(HAVE_THREADS) / #if defined(GEKKO) \|\| defined(PSP) \|\| defined(PS2) > #else` |
| `load_dummy_on_core_shutdown` true | `#if defined(RARCH_CONSOLE) > #else` |
| `savestate_file_compression` true | `#if defined(WINAPI_FAMILY) && WINAPI_FAMILY == WINAPI_FAMILY_PHONE_APP > #else` |
| `notification_show_refresh_rate` true | `#if defined(_3DS) \|\| (defined(DINGUX) && defined(DINGUX_BETA)) > #else` |
| `video_waitable_swapchains` true, `video_windowed_fullscreen` true | `#if defined(__WINRT__) \|\| defined(WINAPI_FAMILY) && WINAPI_FAMILY == WINAPI_FAMILY_PHONE_APP > #else` |
| `menu_show_core_updater` true | `#ifdef HAVE_MENU / #if defined(HAVE_LAKKA) \|\| defined(VITA) > #else` |
| `content_show_netplay` true | `#ifdef HAVE_MENU / #if defined(HAVE_NETWORKING) / #if defined(_3DS) > #else` |
| `menu_timedate_enable` true | `#ifdef HAVE_MENU / #if defined(RS90) \|\| defined(MIYOO) > #else` |
| `xmb_shadows_enable` true | `#ifdef HAVE_MENU / #ifdef HAVE_XMB / #if defined(HAVE_LAKKA) \|\| defined(__arm__) \|\| defined(__PPC64__) \|\| defined(__ppc64__) \|\| defined(__powerpc64__) \|\| defined(__powerpc__) \|\| defined(__ppc__) \|\| defined(__POWERPC__) > #else` |
| `ui_companion_start_on_boot` true | `#ifdef IOS > #else` |
| `video_window_show_decorations` true | `#ifdef WEBOS > #else` |
| `content_runtime_log` true, `playlist_show_sublabels` true | `#ifdef __WINRT__ > #else` |
| `audio_rate_control` true | `#if !defined(RARCH_CONSOLE)` |
| `input_overlay_enable_autopreferred` true, `vibrate_on_keypress` true | `#if defined(ANDROID) \|\| defined(IOS)` |
| `bundle_assets_extract_enable` true | `#if defined(ANDROID) \|\| defined(__APPLE__)` |
| `input_auto_mouse_grab` true | `#if defined(ANDROID)` |
| `builtin_imageviewer_enable` true | `#if defined(HAVE_IMAGEVIEWER)` |
| `core_updater_auto_backup` true | `#if defined(HAVE_ONLINE_UPDATER) && (defined(__i386__) \|\| defined(__i486__) \|\| defined(__i686__) \|\| defined(__x86_64__) \|\| defined(_M_X64) \|\| defined(_WIN32) \|\| defined(OSX) \|\| defined(ANDROID) \|\| defined(IOS))` |
| `menu_pointer_enable` true | `#if defined(RARCH_MOBILE) \|\| defined(HAVE_LIBNX) \|\| defined(__WINRT__) \|\| defined(EMSCRIPTEN) \|\| defined (VITA)` |
| `input_osk_overlay_auto_scale` true, `input_overlay_auto_rotate` true, `input_overlay_auto_scale` true, `input_overlay_pointer_enable` true | `#if defined(RARCH_MOBILE)` |
| `menu_enable_widgets` true | `#ifdef HAVE_GFX_WIDGETS` |
| `menu_savestate_resume` true | `#ifdef HAVE_MENU / #if defined(HAVE_THREADS)` |
| `menu_mouse_enable` false | `#if (defined(_WIN32) && !defined(_XBOX)) \|\| (defined(__linux) && !defined(ANDROID) && !defined(HAVE_LAKKA)) \|\| (defined(__MACH__) && !defined(IOS)) \|\| defined(EMSCRIPTEN) > #else` |
| `builtin_mediaplayer_enable` false | `#if defined(HAVE_FFMPEG) \|\| defined(HAVE_MPV) > #else` |
| `video_threaded` false | `#if defined(HAVE_LIBNX) > #else` |
| `video_fullscreen` false | `#if defined(HAVE_STEAM) \|\| defined(DINGUX) \|\| defined(__WINRT__) \|\| defined(WINAPI_FAMILY) && WINAPI_FAMILY == WINAPI_FAMILY_PHONE_APP > #else` |
| `enable_device_vibration` false | `#if defined(IOS) > #else` |
| `all_users_control_menu` false | `#if defined(WIIU) > #else` |
| `menu_linear_filter` false, `video_smooth` false | `#if defined(_3DS) \|\| defined(GEKKO) \|\| defined(HW_RVL) \|\| defined(PSP) \|\| defined(VITA) \|\| defined(SN_TARGET_PSP2) \|\| defined(PS2) \|\| defined(_XBOX) \|\| defined(DINGUX) > #else` |
| `savestate_thumbnail_enable` false | `#if defined(__x86_64__) > #else` |
| `menu_use_preferred_system_color_theme` false | `#ifdef HAVE_MENU / #ifdef HAVE_LIBNX > #else` |
| `video_shader_enable` false | `#ifdef RARCH_CONSOLE > #else` |
| `video_window_custom_size_enable` false | `#ifdef WEBOS > #else` |

`video_driver` `gl` is the 62nd: `configuration.c:439-440`, `#elif defined(HAVE_OPENGL) || defined(HAVE_OPENGLES) ||
defined(HAVE_PSGL)`, after five branches the build doesn't take.

**The 44 keys that lose one.** Each macro has one definition, under a condition the build doesn't take, and each
key's own `SETTING_` line is under one the build doesn't take either, so none is a key of the Android build:

| keys | the condition their macro is defined under |
|---|---|
| `video_window_offset_x`, `video_window_offset_y` | `#if defined(HAVE_WINDOW_OFFSET)` |
| `video_overscan_correction_bottom`, `video_overscan_correction_top` | `#ifdef GEKKO` |
| `d3d10_gpu_index` | `#ifdef HAVE_D3D10` |
| `d3d11_gpu_index` | `#ifdef HAVE_D3D11` |
| `d3d12_gpu_index` | `#ifdef HAVE_D3D12` |
| `microphone_wasapi_sh_buffer_length` | `#ifdef HAVE_MICROPHONE / #ifdef HAVE_WASAPI` |
| `audio_wasapi_sh_buffer_length` | `#ifdef HAVE_WASAPI` |
| `input_mouse_scale` | `#if defined(GEKKO)` |
| `bottom_font_scale` | `#ifdef _3DS` |
| `bottom_font_color_blue`, `bottom_font_color_green`, `bottom_font_color_opacity`, `bottom_font_color_red` | `#ifdef _3DS` |
| `input_backtouch_enable`, `input_backtouch_toggle` | `#if defined(VITA)` |
| `bluetooth_ertm_disable`, `switch_oc` | `#ifdef HAVE_LAKKA_SWITCH` |
| `menu_show_legacy_thumbnail_updater` | `#ifdef HAVE_MENU / #if 0` |
| `audio_wasapi_exclusive_mode`, `audio_wasapi_float_format`, `microphone_wasapi_exclusive_mode`, `microphone_wasapi_float_format` | `#ifdef HAVE_WASAPI` |
| `input_touch_vmouse_trackball` | `#ifdef UDEV_TOUCH_SUPPORT` |
| `video_wiiu_prefer_drc` | `#ifdef WIIU` |
| `audio_respect_silent_mode` | `#if TARGET_OS_IOS` |
| `video_dingux_ipu_keep_aspect` | `#if defined(DINGUX)` |
| `video_vfilter` | `#ifdef GEKKO` |
| `switch_cec` | `#ifdef HAVE_LAKKA_SWITCH` |
| `content_show_video` | `#ifdef HAVE_MENU / #if defined(HAVE_FFMPEG) \|\| defined(HAVE_MPV)` |
| `menu_show_eject_disc` | `#ifdef HAVE_MENU / #ifdef HAVE_CDROM / #ifdef HAVE_LAKKA` |
| `menu_show_dump_disc`, `menu_show_load_disc` | `#ifdef HAVE_MENU / #ifdef HAVE_CDROM` |
| `menu_show_core_manager_steam` | `#ifdef HAVE_MENU / #ifdef HAVE_MIST` |
| `microphone_enable` | `#ifdef HAVE_MICROPHONE` |
| `input_touch_vmouse_gesture`, `input_touch_vmouse_mouse`, `input_touch_vmouse_pointer`, `input_touch_vmouse_touchpad` | `#ifdef UDEV_TOUCH_SUPPORT` |
| `bottom_font_enable`, `new3ds_speedup_enable`, `video_3ds_lcd_bottom` | `#ifdef _3DS` |
| `always_reload_core_on_run_content` | `#ifndef HAVE_DYNAMIC` |

**Also checked:** `config_set_defaults` overrides a few keys after the `SETTING_` defaults, from what the frontend
sets per device (`configuration.c:2985-3027`, `platform_unix.c:1750-1777`: `video_refresh_rate`, `audio_latency`,
`microphone_latency`, `menu_materialui_color_theme`, `input_overlay_enable`) or for Android (`:3053-3056`,
`accessibility_enable`; `:3257-3268`, the overlay paths). None is among the 106, and the first, second and fifth have
no stored default.
