# PPSSPP's scanner (phase 3, second of three)

## Status: Done
Started: 2026-10-15 09:29 CDT · Updated: 2026-10-15 15:04 CDT
The plan ran (`tasks/2026-10-15-ppsspp-scanner-run.md`): branch `ppsspp-scanner` complete at `e821ca0` (stored scans at `format` 4, the user's decision after the run), awaiting the user's word to merge.

## Goal

Phase 3 of `plans/2026-10-13-app-configuration.md`, second scanner: a scanner, stored scan and mapping for PPSSPP,
which tests the places model's `sdk` range (no default memstick from SDK 30/31) and a `picker` kept privately. The
schema is at `format` 2 (ES-DE merged as `f243cb4`) and stays unstable until PPSSPP and melonDS reproduce; a shape
the schema lacks changes `reap.appdata` and `scanning.md`, bumps `format`, and re-accepts RetroArch and ES-DE in the
same change. Same mode as ES-DE: research by a subagent into a report, a design view for the user, a plan with
superpowers:writing-plans, run by subagents on a branch (`tasks/2026-10-14-esde-scanner-run.md` is the model).

## Decisions

- **Continue in the same session** (the user, 2026-10-15: asked whether a fresh thread was needed; answered no: this
  session holds the format-2 shapes as built and the open items for impl-09).
- **Read app source only through planned passes** (memory `planned-source-scanners`): the research subagent reads
  named files into a report; nothing goes into reap's data except through the scanner.
- **The earlier project's `discovered/apps/ppsspp.json`** (v1.20.4, `fa50bb1`, 823 keys; `source.searched` names
  `Core/Config.cpp`, `Core/ConfigValues.h`, `Core/KeyMap.cpp`, `Core/Util/PathUtil.cpp`, `android/AndroidManifest.xml`,
  `android/build.gradle.kts`, `android/jni/app-android.cpp`, `android/src/org/ppsspp/ppsspp/PpssppActivity.java`) is
  read only by script, facts only (memory `reference-projects-not-patterns`).

## Progress

- 2026-10-15 09:29 CDT: task file created; research subagent dispatched (report to `tasks/2026-10-15-ppsspp-research.md`).
- 2026-10-15 15:04 CDT: a fresh session ran the Handoff. The record is `tasks/2026-10-15-ppsspp-scanner-run.md`: pre-flight,
  three tasks each reviewed, one final fix wave; PPSSPP v1.20.4 stored (885 keys, 7 places) at `format` 3 with
  RetroArch and ES-DE re-accepted; then, on the user's decisions, `format` 4 (`takes` on a place that takes keys from elsewhere), the touch-scale and portrait defaults dropped, and a test over every shipped scan; 606 passed, 2 skipped on both Pythons.

## Handoff

For a fresh session, to **run `plans/2026-10-15-ppsspp-scanner.md`** (the user approved the design on 2026-10-15:
"the rest of your recommendations for the decisions are fine"; the plan is written and self-reviewed; this
session stopped at 26% context, 2026-10-15 12:36 CDT, and the user asked whether a new thread should run it).

1. **Read first:** `docs/spec.md` (Terms), `docs/architecture.md`, `docs/topics/scanning.md`, then the plan's
   header, Global Constraints and Review Focus (plan lines 1–133; the tasks follow). The decisions behind it are in
   `plans/2026-10-15-ppsspp-scanner-design.md`; the source facts in `tasks/2026-10-15-ppsspp-research.md`. The
   run record of the ES-DE plan, whose mode this one copies, is `tasks/2026-10-14-esde-scanner-run.md`: its
   Progress of 2026-10-14 23:05 and the memory note `plan-execution-mode` hold the worktree mechanics (the guard
   refuses the SDD scripts, `awk`, `git -C` and compound commands; make the workspace by hand; cut briefs with
   `sed -n` by line range; add task files by name, never `tasks/`).
2. **Run as the plan's header says:** superpowers:subagent-driven-development, branch `ppsspp-scanner` from
   `main` in a worktree (EnterWorktree names it `worktree-ppsspp-scanner`; rename with a plain `git branch -m`),
   one fresh Opus subagent per task and per review, a read-only Opus pre-flight that applies Tasks 1–2 verbatim
   in a scratch copy before Task 1 and runs the scanner offline on the v1.20.4 clone at
   `/private/tmp/claude-501/-Users-andy-Projects-retro-emulation-android-provisioner/4fe855a0-5539-42bf-883f-d3c9ffb99167/scratchpad/ppsspp-src`
   (read-only; it may be gone if the scratchpad was cleared, in which case the pre-flight clones shallow at
   `v1.20.4`). Tasks 1 and 3 need the network. Each implementer commits on the branch: the user's standing words
   are quoted in the plan's Global Constraints. Merging needs the user's word; "merge" means the merge only.
3. **The plan's two judgment calls the user hasn't ruled on,** both recorded in the plan and worth a line in the
   final report: the two comma-joined server-list keys are typed `string`; `version` comes from the README's
   "What's new in" heading, since the tree holds no version string.
4. **Before the worktree is removed,** copy its uncommitted `tasks/` and `plans/` files to the main checkout,
   then ask.
5. **Uncommitted on `main` right now,** for the user to commit: `plans/2026-10-15-ppsspp-scanner-design.md`,
   `plans/2026-10-15-ppsspp-scanner.md`, `tasks/2026-10-15-ppsspp-research.md`, this file, and the edited
   `tasks/2026-10-14-esde-scanner-run.md` (its Done status and the volume-ID decision). The branch can start
   before they are committed (the ES-DE run did; subagents read the plan by absolute path), but the committed
   task files will cite the plan, which resolves only once it is committed.
6. **Then** melonDS's scanner (`beside_rom`, two `bios` places, private preferences), with a research pass, a
   design view and a plan, as here; the schema stays unstable until it reproduces, and a `format` bump re-accepts
   RetroArch, ES-DE and PPSSPP. After it, impl-06 and impl-07. Parked: labels for PPSSPP's keys; `keeps_foreign`
   for ES-DE's and RetroArch's files; `accept --reviewed`; the ten `SETTING_PATH` keys; the copy-library
   dependency.

## Open / blocked

- A fresh session runs the plan (Handoff).
- 2026-10-15 10:16 CDT: research back (`tasks/2026-10-15-ppsspp-research.md`, v1.20.4 `fa50bb1`): 731 `ppsspp.ini` keys in 16
  tables on Android arm64 plus 82 `[Log]` keys; 68 `controls.ini` keys with no hotkey modifier; the memstick defaults
  to the storage root with path access and to nothing from SDK 30 (not 31 as reap's docs say); the pick is kept in
  the private `memstick_dir.txt` and in Android's grant table; marker `PSP/SYSTEM/ppsspp.ini`; a per-game file
  `PSP/SYSTEM/<DISC_ID>_ppsspp.ini` takes 588 per-game keys and all of `controls.ini`; 11 schema gaps. Design view
  written: `plans/2026-10-15-ppsspp-scanner-design.md`, a `format` 3 proposal (per_game, keeps_foreign, when:
  offered, type binding, count null, written_as) and 12 decisions for the user. Stopping for the user.
- 2026-10-15 10:51 CDT: the user asked what `when: offered` meant and said the `when` values "should have consistency and coherence from a POV and shape what the new value should be". The four `when` values are conditions the app evaluates on its own; a user's choice isn't one. Row 4 of the design view now proposes no new `when`: the App Private Data choice is a `first_run` mover with a new optional `to` base, and the marker search covers every mover's `to`.
- 2026-10-15 10:57 CDT: the user: PPSSPP was next for "the sdk and first run data dir picker"; "the rest of your recommendations for the decisions are fine". So: build `normal`, key `ppsspp`; `at` shared/path_access then none from SDK 30, movers picker (grant) and first_run `to: app_external`; four secrets; no name-based `path`; highest `vN.N[.N]` tag; `version` `v1.20.4`; defaults from literals, constants and struct initializers, none for functions; `[Log]` and `[Recent]` stored, free-keyed sections left out; the 16 never-saved keys kept with `saved: false` redefined and `keeps_foreign`; no labels; `by_keycode`; the `PSP` folder name refused in validation later. Schema rows 1–11 as recommended (`format` 3: `per_game`, two per-game places, `keeps_foreign`, mover `to`, type `binding`, `count: null`, `written_as`; `hex` doc). Plan next.
- **Planned source reads for the plan's parser (2026-10-15 ~10:57–11:30 CDT):** to write the scanner's code verbatim into the plan, I read bounded excerpts of the v1.20.4 clone in the research agent's scratch area (`Core/Config.cpp`'s tables, `g_sectionMeta`, Save and SaveGameConfig; `Core/ConfigSettings.h`; `Core/Config.h`'s structs; `Core/ConfigValues.h`; `Core/HLE/sceUtility.h`; `Common/Log/LogManager.cpp`; `Core/KeyMap.cpp`; `Common/Input/InputState.{h,cpp}`; `Core/Util/{PathUtil,MemStick,RecentFiles}.cpp`; `UI/NativeApp.cpp`; `UI/MemStickScreen.cpp`; `android/jni/app-android.cpp`; the two Java activities; `android/build.gradle.kts`; `README.md`), and classified every `ConfigSetting(` line's argument shape by a `python3 -I` script (426 lines: 322 one-default, 35 string-default, 18 block-form, 1 translator, 30 touch-position, 20 custom-button). Shapes only; every fact still enters reap's data through the scanner.
- 2026-10-15 11:34 CDT: plan written: `plans/2026-10-15-ppsspp-scanner.md` (2781 lines; Task 1 the `format` 3 schema with 10
  tests and the RetroArch and ES-DE re-accepts; Task 2 the shared C++ helper module, the scanner and 39 tests on a
  made-up tree of 22 files; Task 3 the real scan, 885 keys in 7 places expected, the comparison with the earlier
  project's 823 keys, accept, docs). Self-review: fences balanced, the whole-file Python blocks compile (six
  indented insert-fragments don't, by design), no placeholders, two test defects fixed (a `data` base with no data
  place; a per-game key with no game place). The two string-list keys are typed `string` (the file holds one
  comma-joined string), noted in Task 3. Waiting on the user's word to run it (same mode as ES-DE).
