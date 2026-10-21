# impl-08, the settings step

## Status: In progress
Started: 2026-10-20 20:52 CDT · Updated: 2026-10-20 22:26 CDT
Executing on branch `impl-08-settings-step` (worktree), subagent-driven, Opus 5.5 throughout; the pre-flight subagent is running. Handoff: `tasks/2026-10-20-impl-08-handoff.md`.

## Goal
Phase 5.1 of `plans/2026-10-13-app-configuration.md`: `reap plan`/`apply` write the settings the five mapped apps can
take (13 file routes, 11 by-hand routes, two whole-app by-hand mappings), set the controller mode, and point the apps
at the purpose folders where their places allow it. The design view goes to the user first
(`plans/2026-10-20-impl-08-design.md`), then the plan (`plans/2026-10-20-impl-08-settings-step.md`).

## Decisions
- 2026-10-20: the user accepted design decisions 1–4, 6–8, 10–13 as recommended. 5 was a question (does melonDS
  take a modifier or chord? neither, at 2.0.1; WatermelonDS rc3 does chords). 9 reframed by the user: "system files"
  is the umbrella (bios, firmware, disk images); multiple places per app must be supported (Dolphin's region boot
  files, the Xbox emulators' disk image). The user then deferred the whole system-files design (copy-library copies
  system files; central `system_files/<system>/`; point or copy): impl-08 writes no bios/firmware place, notes only;
  `folders.bios` keeps its name. Backlog line added.
- The design view asks only what spec 14, writing.md and the plan's Feature 3 leave open; it takes the rest as
  settled (the handoff's step 2, after the user's "i thought it was defined already").

## Progress
- 2026-10-20 20:52 CDT — read the handoff's "Read first" set end to end: spec, writing.md, settings.md, scanning.md
  (Places, mapping, probe), install.md, architecture.md, the plan's Feature 3 and Phases, the five mappings and
  stored scans (places, input, build), the Nova's facts, the phase-3 design views, run.py, pipeline.py, state.py,
  cores/step.py, install/step.py, grants.py, obtainium/step.py, adb.py, facts.py, apk/inspect.py and axml.py's
  fields, effective(), appdata's mapping schema, the fakes, test_pipeline and test_adding_a_setting, the backlog.
  Findings that shape the design: `--move-files` is in cli.md but not parsed; the APK reader has no target SDK or
  permissions; `package_info` has no target SDK; `DeviceLike` has no exec-out read; grants are hard-coded by app key;
  writing.md's "an app that detects the pad gets no binds" can't be run literally without contradicting the
  RetroArch design (RetroPad is Nintendo-shaped, so `xbox` needs the four face binds on every model); `folders.bios`
  is one path but melonDS has two bios places with the same file names.

- 2026-10-20 20:58 CDT — design view written: case set from the data, 10 pieces, the step's flow, the `state.json`
  and originals schemas, a `reap plan` sample, 13 decisions with recommendations, enforced-vs-convention, cost (7 tasks).
  Handed over; stopped, as the handoff says.

- 2026-10-20 21:54 CDT — the plan written with superpowers:writing-plans: 7 tasks (formats; encoders, wanted, mode; access and
  grants from the APK; places and the device reads; the step; --move-files, skippable; ES-DE in the catalog and the docs),
  a Running-this-plan section, Global Constraints, Review Focus, self-review. Two fixes on my read-through (RetroArch's key
  count 13 not 11; a muddled access test rewritten). The user answered the melonDS question twice over (what makes it
  unique: the one app with hotkey actions and no way to hold a modifier).

- 2026-10-20 22:24 CDT — the user: "start it". The design, plan and task files committed on main (`59ce5bb`); worktree and
  branch `impl-08-settings-step` from it; SDD workspace under `.superpowers/sdd/impl-08-settings-step/` (ledger with the
  conflict-scan table, seven briefs, the constraints); the pre-flight subagent (Opus 5.5) dispatched against a scratch copy.

- 2026-10-20 22:58 CDT — pre-flight back (31 min, 4 Critical, 15 Important, 18 Minor, all with a fix). Every finding ruled
  on in the ledger; 47 plan edits applied by script, both copies. The four Criticals were tests the plan's file lists
  missed (Task 3 breaks five; adding the step to the pipeline breaks 21 CLI tests; the catalog count) and a Problem
  placed where the extras' packages aren't known yet. Two design-relevant Importants: `adb exec-out` carries no exit
  status (so `read` checks `[ -f ]` first), and the grant table's line shape is recorded nowhere (parse any tree URI;
  capture it on the Nova in the device step).

## Open / blocked
- Tasks 1–7. Merging and worktree removal wait on the user. Device step after the merge: the two read-only captures,
  then plan/apply/plan on the Nova.
