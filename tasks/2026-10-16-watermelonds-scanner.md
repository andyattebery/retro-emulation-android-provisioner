# WatermelonDS's scanner (phase 3, the pack's apps beyond the three)

## Status: Done
Started: 2026-10-16 09:16 CDT · Updated: 2026-10-16 17:44 CDT
Run on branch `watermelonds-scanner` on 2026-10-16 (four tasks, each reviewed; final review With fixes, fixed); merge
waits on the user. Record: `tasks/2026-10-16-watermelonds-scanner-run.md`.

## Goal

A scanner, stored scan and mapping for WatermelonDS (`me.magnum.melondualds`, `SapphireRhodonite/WatermelonDS`, a
fork of melonDS-android with its own releases), the default DS emulator on every model since `fb38fff`. Same mode as
PPSSPP and melonDS: research by a subagent into a report (`tasks/2026-10-16-watermelonds-research.md`), a design view
for the user (`plans/2026-10-16-watermelonds-scanner-design.md`), a plan with superpowers:writing-plans, run by
subagents on a branch with a pre-flight. The schema is at `format` 5 (melonDS merged as `d6143b9`); phase 3 said the
schema reproduces on ES-DE, PPSSPP and melonDS, so from here a `format` bump is the user's decision.

## Decisions

- **Continue after the melonDS merge** (the user, 2026-10-16: "move the branch and worktree. then continue with
  watermelonds").
- **WatermelonDS is a separate fork, not a flavor of melonDS** (melonDS research, 2026-10-15, A/B): its own
  repository, versions (`0.8.0.rc2` on 2026-10-15) and about 71 keys beyond melonDS's; the user decided it gets its own
  scanner ("eventually i want coverage for most of the apps in the pack even if they aren't the defaults").
- **Read app source only through planned passes** (memory `planned-source-scanners`): the research subagent reads
  named files into a report; nothing goes into reap's data except through the scanner.
- **The earlier project has no WatermelonDS file** (`discovered/apps/` holds `melonds.json` only; its data treated
  WatermelonDS as a build of melonDS), so the starting facts are melonDS's scanner and stored scan, and the comparison
  in the plan's last task is against melonDS's 60 keys.

## Progress

- 2026-10-16 09:16 CDT: task file created. melonDS merged as `d6143b9`; its worktree and branch removed on the user's
  word. The melonDS research scratch area (brief, scripts, clones) still exists in the earlier session's scratchpad.

- 2026-10-16 09:16 CDT: research brief written (this session's scratchpad, `watermelonds/research-brief.md`): the melonDS
  brief's sections A–I, recentred on the fork — the upstream commit last merged and the file diff against melonDS
  `2.0.1`; the keys against melonDS's 60 (same, changed, gone, added); the exported `ReleaseStateCommandReceiver`
  as a possible automation route (section F, in place of the backup); and, as the decisive measurement for G,
  reap's melonDS scanner run offline on the WatermelonDS clone to list which of its reads hold and which break,
  so the design view can decide one shared module or two. Report to `tasks/2026-10-16-watermelonds-research.md`.
  Subagent (Opus) dispatched.

- 2026-10-16 09:53 CDT: research back (`tasks/2026-10-16-watermelonds-research.md`, 744 lines): `0.8.0.rc2` (`6f716d78`),
  the commit the pack installs because GitHub marks it a release (the five `0.7.0.rcN` were prereleases), so no tag
  pattern reproduces the pack's pick; the fork last merged upstream at `6ae15023` and squashed later work up to about
  `ae8790bd`. 129 keys in four private preference files (121 default; 2 github; 1 and 5 in two new files) plus a
  free-keyed fifth: against melonDS's 60, 55 same, 4 changed, 1 gone, 70 added. Places as melonDS's, with `roms` a
  set of folders and saves possibly `.srm`. melonDS's scanner run offline on the fork: 49 of 56 file reads hold, 7
  break (three screen shapes, a `getEnumPreference` helper, two files in one class, two tokens). An exported
  broadcast receiver writes 12 keys behind a `setprop` gate; a settings mirror file `melonDualDS.opts` could be an
  import route. 4 schema gaps, 11 open questions.
- 2026-10-16 09:54 CDT: design view written: `plans/2026-10-16-watermelonds-scanner-design.md`: no schema change
  proposed (four gaps as doc rules or deferrals); a shared `reap.scan.apps.android` module lifted from melonDS's
  scanner, recommended; the pack's GitHub pick as the release rule, recommended; 11 decisions; three findings beyond
  the plan (the git-only release-rule claim; the hand-uploaded asset; the fork lagging upstream). Stopping for the
  user.

- 2026-10-16 10:01 CDT: the user: "your recommendations for all of them are fine" (all 11; recorded in the design
  view's last section). No `format` bump. Plan next, with superpowers:writing-plans.

- **Planned source reads for the plan's parser (2026-10-16 12:03–12:40 CDT):** to write the scanner's code and the
  fork-shaped fixtures verbatim into the plan, I read bounded excerpts of the `0.8.0.rc2` clone in the research
  subagent's scratch area: the three new preference classes; `SharedPreferencesSettingsRepository.kt`'s companion
  constants, `getEnumPreference` and its 14 callers, `getTreeDocument`, the saves and states functions, the
  first-start writes, the BIOS file names, the dotted shader-library constant and the dual-screen getters and
  setters; `GitHubProdUpdatesRepository.kt`, `GitHubProdModule.kt`, `GitHubConstants.kt`, `AppModule.kt`;
  `SramProvider.kt`, `FileSystemRomsRepository.kt`'s ROM-scan lines; `AndroidRAUserProfileStore.kt`,
  `RetroAchievementsEndpointProvider.kt`'s storage object and calls, `RetroArchShaderLibraryManager.kt`'s constants,
  `SettingsBackupManager.kt`'s constants, functions and calls, `DebugCommandStateStore.kt`,
  `HardcoreOfflineLossTracker.kt`, `ShaderCompileTimeStore.kt`; the enum classes; `pref_main`, `pref_video`,
  `pref_input`, `pref_retroachievements`, `pref_system`, `pref_save_files`, `pref_roms` and the gitHub
  `pref_general_updates`; `release.yaml`, `build.gradle.kts`, `AppConfig.kt`; the receiver's constants and calls
  (not read by the scanner). Shapes only; every fact enters reap's data through the scanner.
- 2026-10-16 12:46 CDT: plan written: `plans/2026-10-16-watermelonds-scanner.md` (3423 lines; four tasks: Task 1 the
  lift of melonDS's readers into `reap.scan.apps.android` with melonDS byte-identical and the made-up tree moved to
  `tests/melonds_tree.py`; Task 2 the fork's shapes in the shared readers with 16 unit tests and `pack_release`
  with 5; Task 3 `watermelonds.py` and 18 tests on melonDS's tree overlaid with the fork's files; Task 4 the real
  scan, 128 keys in 9 places expected, the comparison with melonDS's 60 keys, accept, docs). Self-review: fences
  balanced in every part, every whole-file Python block compiles, no placeholders, the Review Focus tests exist in
  their tasks. Design change found while writing: the fork's two custom row classes extend `Preference` with no
  persist call, which melonDS's reader treats as a scanner problem; the plan adds `Spec.row_classes` with a guard
  that a listed row persists nothing. Same run mode as melonDS (subagent-driven, a pre-flight on both clones
  first); waiting on the user's review.

- 2026-10-16 13:25 CDT: the user: "ok the plan is fine. get the task file ready for a new thread to execute it"; then
  "and commit". Handoff written below; the research, design view, plan and this file committed on `main` with the
  melonDS run notes' post-merge status. This session stops here.

- 2026-10-16 17:44 CDT: run on branch `watermelonds-scanner` on 2026-10-16 (four tasks, each reviewed; final review
  With fixes, fixed); merge waits on the user. Record: `tasks/2026-10-16-watermelonds-scanner-run.md`.

## Handoff

For a fresh session, to **run `plans/2026-10-16-watermelonds-scanner.md`** (approved 2026-10-16 13:25 CDT).

1. **Read first:** `docs/spec.md` (Terms), `docs/architecture.md`, `docs/topics/scanning.md`, then the plan's header,
   Global Constraints and Review Focus (plan lines 1–131; Task 1 at 132, Task 2 at 1038, Task 3 at 1923, Task 4 at
   3219, After the run at 3411). The decisions are in `plans/2026-10-16-watermelonds-scanner-design.md` (its last
   section records the user's answers); the source facts in `tasks/2026-10-16-watermelonds-research.md`. The run
   record of the melonDS plan, whose mode this one copies, is `tasks/2026-10-16-melonds-scanner-run.md` (its Setup
   rulings and its appended SDD ledger hold the worktree mechanics; the memory note `plan-execution-mode` too:
   EnterWorktree names the branch `worktree-<name>`, rename with `git branch -m`; the worktree guard refuses the
   SDD scripts, `awk`, `git -C`, compound commands and any command whose text contains the word "git", heredoc
   prose included, so make the SDD workspace by hand, cut briefs with `sed -n` by line range, write files with the
   Write and Edit tools, add task files by name, never `tasks/`; `cp` into the main checkout works; leave the
   worktree with ExitWorktree (keep) before any git aimed at `main`).
2. **Run as the plan's header says:** superpowers:subagent-driven-development, branch `watermelonds-scanner` from
   `main` in a worktree, one fresh Opus subagent per task and per review (memory `subagent-models`), a read-only
   Opus pre-flight that applies Tasks 1–3 verbatim in a scratch copy before Task 1, runs melonDS's offline
   byte-identical check (Task 1 Step 7) and WatermelonDS's offline scan (Task 3 Step 5) on the two clones the plan
   header names, and measures Task 4's expected counts and comparison groups. Tasks 1 and 4 need the network. Each
   implementer commits on the branch under the user's standing words quoted in the plan's Global Constraints.
   Merging needs the user's word; "merge" means the merge only.
3. **The plan's baseline count B** is 664 passed, 1 skipped on `main` at `3f10a07` (both Pythons; `armsx-catalog`
   merged 2026-10-16 as `3f10a07` after a rebase, on the user's word).
4. **Before the worktree is removed,** copy its uncommitted `tasks/` and `plans/` files to the main checkout, then
   ask.
5. **From before:** no worktree or branch is pending. `armsx-catalog` merged as `3f10a07` and its worktree and
   branch were removed on the user's word (2026-10-16 13:36 CDT); the melonDS worktree and branch were removed the
   same day. The melonDS run's deferred minors and parked items are in `tasks/2026-10-16-melonds-scanner-run.md`;
   the ARMSX change's record is `tasks/2026-10-15-armsx-catalog.md`.
6. **Then,** per the user: coverage of the other pack apps over time (the `android` module this plan builds is the
   base for the other `preferences` apps: Azahar, Flycast, Xemu, ARMSX1); impl-06 and impl-07; phase 3's gate,
   where WatermelonDS's receiver and settings mirror are weighed as routes. Device checks waiting for the Thor:
   check 8 with the defaults; the receiver's `setprop` gate and a write with the app closed; the mirror's restore
   dialog; `dumpsys activity permissions` with several ROM-folder grants. Parked: the DI-wiring pins for melonDS
   and WatermelonDS; labels for PPSSPP's keys; `keeps_foreign` for ES-DE's and RetroArch's files; `accept
   --reviewed`; the binds files and per-ROM config; the BIOS "in use" condition; a picker mover's `adds` flag.

## Open / blocked

- Merge waits on the user.
- The user's decisions pending from the run: whether the release receiver becomes a code file, adding
  `video_vulkan_fastpath_enabled`; the writing.md rule's "you say which are ROM folders" wording; the two parked
  reader rules (a typed non-persistent element, a list with no arrays).
