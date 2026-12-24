# Shader plan S2, the shader pack's facts: plan and run

## Status: Done
Started: ~2026-12-24 00:45 CST · Updated: 2026-12-24 01:36 CST
Approved, built, reviewed and committed on `claude/interesting-kalam-4e9696`. Not merged or pushed: the orchestration
session merges.

## Goal

Write `plans/2026-12-24-shader-s2-pack-facts.md` from section 3 of the approved shader design
(`plans/2026-12-24-display-shaders-design.md` on branch `claude/display-shaders-design-8180d0`, commit `14b26f2`), get the
user's approval, then build it on `claude/interesting-kalam-4e9696`: `reap-scan shaders scan` and `accept`, the reader
of the shader pack in RetroArch's APK, `src/reap/data/shaders/retroarch.json` from the real APK, its loader and the
function that resolves a preset, the report, the tests and the docs. Then an independent review by a fresh Opus agent,
its findings checked and applied. The orchestration session merges; nothing here is pushed or merged.

## Decisions

- **RetroArch's parser was read before the reader was written,** at `69a4f0e` (`v1.22.2`), from the bare cache under the
  main checkout's `var/sources/`: `libretro-common/file/config_file.c` (a preset's lines), `gfx/video_shader_parse.c`
  (passes, textures, references, the order values are laid over), `gfx/drivers_shader/glslang_util.c` and
  `glslang_util_cxx.cpp` (includes, `#pragma parameter`, `#pragma name`). The rules the reader follows are in the plan,
  each with its line.
- **The pack was measured with throwaway scripts** in the session's scratchpad, over the APK reap had cached (sha256
  `7bd5d208…20ad213`), unpacked into an empty folder and never executed. The counts are in the plan's case set.
- **The file is 9.3 MB in the design's shape, not 5.3 MB.** The design's estimate predates the review's finding 2, which
  added each declaration's text and step. 49,247 declarations are stored for 6,428 `#pragma parameter` lines, because a
  pass file repeats what its includes declare. Storing each line once, under the file that holds it, gives 4.1 MB and
  the same parameters for every pass file (checked for all 1,089). That changes the approved schema, so it goes to the
  user as the plan's one question.
- **A wildcard in a values file's own `#reference` makes 333 more presets unusable** than the review counted (479, not
  146). `bezel/Mega_Bezel/resource/param_values/base/auto-settings.params` references `$CORE-REQ-ROT$.params`,
  `$VID-DRV$_$CORE$.params` and `$CORE$.params`, which RetroArch fills in from the running core and driver. The design's
  rule ("a `$…$` wildcard, anywhere in its chain") covers it; the review's count didn't follow a `.params` file's own
  references. Not asked: it is the design's rule applied. S3 can revisit it, since the reason is stored.
- **A shape the pack doesn't have today is a scanner problem, not `unusable`.** `unusable` has the four reasons the
  pack shows. A preset with both references and passes, a shader with no `#version`, a `#pragma parameter` line
  RetroArch would refuse and the like stop the scan and name the file, so a person looks. Why: each would be a code path
  with no case behind it.
- **No check of one pack preset against RetroArch's Vulkan limits** (an id two passes declare differently, a name used
  twice, more than 1,024 parameters). No pack preset has one (measured: 0, 0, largest 994). The check belongs with a
  name of several presets, in S4.
- **The user chose "each line once"** (2026-12-24, on a card): each `#pragma parameter` line stored once, under the file
  that holds it, and a pass file listing the files it reads. 4.1 MB against 9.3 MB. Its cost, said on the card: the
  stored shape isn't the one the design showed.
- **Wildcard-named files aren't values files.** The pack holds files literally named `$CORE$.params`, which RetroArch
  falls back to when the filled-in name isn't there. A reference to one is still a wildcard, so nothing can resolve
  through it and storing it would only say the pack has such a file.
- **`//key = "1"` is stored as the key `//key`.** RetroArch's parser knows `#` comments only, so that is what it reads;
  nothing asks for such a key. Filtering it would be reap deciding what a comment is.
- **The loader was trimmed once and left.** 76 ms, of which 35 is writing the file again to compare, the check that
  makes the file generated-only. Dropping that check would save it and lose the refusal of a hand edit.
- **A missing file deep in a chain stays `unusable`,** though RetroArch only warns and loads the preset (the review's
  B2). The design says "anywhere in its chain", and all 104 such presets are unusable for a wildcard as well. The
  docs name it as reap's rule, so S3 can change it knowingly.
- **`ResolvedPreset` carries no `feedback_pass`** (the review's B3). The design leaves the line out of a composed
  preset, since only the OpenGL drivers read it; the stored preset has it.
- **The download is its own small cache,** `var/sources/apks/`, keyed by URL with no conditional request: RetroArch's
  URL holds its version (`/stable/1.22.2/android/RetroArch_aarch64.apk`). Rejected: moving `reap.install`'s `ApkCache` a
  layer down to share it, which changes the apps step for a maintainer command.

## Progress

- 2026-12-24 ~00:50 CST: read the design, its review, the backlog on both branches, `CLAUDE.md`, spec.md,
  architecture.md, scanning.md, install.md, pack.md, `scan/cli.py`, `reap.apk`, `reap.pack`, `reap.net`,
  `tests/apkbuild.py`, the loaders in `reap.appdata`, and plan 2's plan and task file for shape.
- 2026-12-24 ~00:58 CST: RetroArch's six source files read at `69a4f0e`.
- 2026-12-24 01:03 CST: the pack measured. 3,939 files, 1,822 presets: 1,155 list passes, 667 are references, 296 of
  those name a `.params` file too, chains 7 deep, 15 hold a wildcard, 9 name a missing pass file, 2 a missing texture,
  16 a missing reference: 42 directly, as the review counted. 479 unusable in all. 1,101 pass files named, 1,089 held,
  none RetroArch would refuse, 30 with a `#pragma name` (the review's 33 counted files, not pass files: 31 files hold
  the line). 3,578 ids, 546 declared in more than one way. 81 presets set a value outside its range. 22 values files
  are referenced, 3 of which hold `#reference` lines of their own. Every `#pragma` line is UTF-8; 10 shader files
  aren't, in their comments.
- 2026-12-24 01:05 CST: load cost measured on a prototype of the file. Design's shape: 9,305,929 bytes, `json.loads` 57
  ms, the generated-only check 45 ms, typed declarations 36 ms. One line once: about 4,090,000 bytes, `json.loads` 15
  ms, typed declarations 4 ms. A `reap` command takes 0.25 s today.

- 2026-12-24 01:09 CST: the plan and this file committed (`a6b80e2`) and put to the user with one question.
- 2026-12-24 01:10 CST: the user chose "Each line once (Recommended)", which the card said approves the plan.
- 2026-12-24 01:14 CST: Task 1 committed (`ecd5f5a`): `reap.appdata.shaders`, 30 tests.
- 2026-12-24 01:22 CST: Tasks 2 to 4 committed as one (`7b1498f`): `reap.scan.shaderpack`, `reap-scan shaders scan` and
  `accept`, 51 tests. Both suites passed (2,019 on 3.14 and on 3.11). A scan of the real APK gave the case set's counts
  but for 25 values files: three are files named with a wildcard (`$CORE$.params`), which the pack holds. They are no
  longer stored, and the count is 22.
- 2026-12-24 01:24 CST: the real pack accepted into `src/reap/data/shaders/retroarch.json` and committed (`5d00349`):
  4,146,452 bytes; 1,822 presets, 479 unusable (452 a wildcard, 16 a reference, 9 a pass file, 2 a texture), 22 values
  files, 1,089 pass files, 30 of them named, 6,428 declarations in 639 files. `load_shaders` took 96 ms; with one loop
  for a pass's lines and no second check of a pass, 76 ms (18 to parse, 35 to write it again, 23 to build).
- 2026-12-24 01:25 CST: `reap-scan shaders scan` with no `--apk`, in a scratch workspace: it resolved RetroArch through
  the pack (`v9.0.0`), downloaded `https://buildbot.libretro.com/stable/1.22.2/android/RetroArch_aarch64.apk` into
  `var/sources/apks/`, the same sha256 as reap's cached copy, and reported No change.
- 2026-12-24 01:27 CST: docs, the plan's as-built notes and four backlog lines committed (`b4a0a7a`). 2,022 tests pass.
- 2026-12-24 01:28 CST: an independent review started, by a fresh Opus agent given the diff, the design's sections 1
  and 3, RetroArch's six files and the unpacked pack, and none of this file's reasoning.

- 2026-12-24 01:29 CST: the 3.11 suite passed on `b4a0a7a` (2,022).
- 2026-12-24 ~01:34 CST: the review reported. No wrong stored fact and no wrong value: its own port of RetroArch's
  parser agrees with the stored file for every preset, values file and pass file, and with `resolve_preset` for all
  1,343 usable presets. Its findings and what became of each are in the plan ("The independent review"). The one that
  mattered: the `#pragma parameter` pattern could split one number into two, confirmed by running `"t" 0.5 10`
  through it. Fixed, with the smaller ones; the reader then read the real APK again and `accept` left the stored file
  byte for byte the same.
- 2026-12-24 01:36 CST: 2,028 tests pass on 3.14 with the fixes in, and on 3.11.

## Open / blocked

Nothing blocks. What S2 leaves is in `tasks/backlog.md`, four lines dated 2026-12-24 under "Waits on a named plan":
for S3, for S4, for the nightly run, and for whoever merges the design's branch.
