# Two approved builds waiting to be started

## Status: In progress
Started: 2026-12-25 18:54 CST · Updated: 2026-12-25 19:01 CST
Core options piece 1 is started (see Progress); the copy-library build is not. The user said "Start" on 2026-12-25. The orchestration session could not start them: over Remote Control, a session that
another session started can't start sessions. Start them from a session the user opened themselves, or in the desktop app.

## Goal
Start two build threads, each on Opus with its own worktree, a plan with full code first, a pre-flight on a scratch copy,
then the build with Opus subagents and a fresh review. Each reports its branch; the orchestration session
(`local_f57eebd2-b1fc-4ebb-9d61-adc8425f7781`) checks and merges. Neither asks the user about merging.

## The two briefs
1. **Core options, piece 1: the reader for 21 cores** (this repository). Design: `plans/2026-12-25-core-options-design.md`
   (approved; review in `tasks/2026-12-25-core-options-design-review.md`). Build piece 1 only: `reap-scan cores scan` stores
   the options of 21 RetroArch cores read from source and reproduces them; a changed source shows in the comparison;
   nothing a user of `reap plan` sees changes. The three cores with their own reader (FinalBurn Neo, MAME 2003-Plus,
   NeoCD) are piece 7 and are reported as unread. The research `tasks/2026-12-22-core-options-read.md` is partly out of
   date; the source wins. Builds on `src/reap/scan/cores.py`, `corespecs.py`, `src/reap/scan/apps/cpp.py`. Thread I1
   (`local_31338a46-740d-48e8-b5ee-75aaae92fb64`) is building in `src/reap/scan/apps/` and `src/reap/settings/`: message it
   once before changing `cpp.py` or shared stored-fact shapes. Tests: `uv run --isolated --python 3.13 pytest -q` and
   `uv run --isolated --python 3.11 pytest -q`. No device.
2. **Library copy, piece 1: five changes to copy-library** (the other repository, `~/Projects/retro-emulation-library-copy`;
   its own rules for tests and commits; never push). Design, read only: `plans/2026-12-25-library-copy-design.md` here.
   The user said yes to all five: a JSON report of what a copy would do, including a refusal told apart from "can't
   reach the library"; several systems in one run; free space to keep and the artwork's storage as options; macOS `._`
   files on a device counted and cleanable; a clean stop on Ctrl-C that leaves a copy resumable. Its report must give
   the JSON's shape and the options exactly, since reap's piece 2 is built from it. No device and no real copy.

## Decisions
- Both designs were approved by the user in their threads on 2026-12-25; the full briefs the orchestration session wrote
  are in its conversation and are summarised above.

## Progress
- 2026-12-25 18:54 CST: written when the two starts were refused.
- 2026-12-25 19:01 CST: core options piece 1 started by the first orchestrator ("Project status") on the user's "Start": session
  `local_2929428a-592b-4d3b-96ed-81c4a92e0ac5`, Opus, branch slug `core-options-reader`. It messages the orchestration
  session with its branch and final commit. The copy-library build was refused there too: over Remote Control the app
  can't start a session in another folder.

## Open / blocked
- The copy-library build (brief 2) waits on the user starting it in the desktop app, in `~/Projects/retro-emulation-library-copy`.
