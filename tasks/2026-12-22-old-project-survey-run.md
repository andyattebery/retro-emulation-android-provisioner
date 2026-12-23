# Survey of the earlier project: the run

## Status: Done
Started: ~2026-12-22 17:16 CST · Updated: 2026-12-23 11:57 CST
The report is `tasks/2026-12-22-old-project-survey.md`. The user has decided its concepts (section 4, "What you decided"); the
folder check is built and in `main`; the rest wait.

## Goal
Read `retro-emulation-scripts` whole for facts, capabilities and concepts that could speed up reap, and report them for
the user's review. Nothing is adopted: no code copied, no design carried into reap's docs or source, the old repository
unchanged. This file is the worker's log; the report is the deliverable.

## Decisions
- The report and this log are two files, because the user reviews the first and nobody needs the second to do it.
- Files not opened, because they can hold credentials or a person's settings: `var/backups/`, `var/captures/`,
  `.claude/settings.local.json`. `var/cache/` is downloaded APKs and cores, so it is listed only.
- The reading was split over four forks of this session, so each knew reap's spec and backlog: the code; the apps with no scan
  in reap; the apps reap has scanned, plus cores and system files; the devices, Android and the task history. This thread
  then re-opened the cited lines of what reached the report, and read the largest files a fork had covered only in part.
- The plans were mostly skipped. 69 of the 83 have a task file of the same name, which holds the results and the corrections.
- `config/shaders.yaml`, the performance and display layers and `docs/nova-shaders.md` are pointed to, not studied: the
  display research thread has them.
- What contradicts reap's docs is reported and put in the backlog, not fixed here: the task was to report.
- Four facts that bear on work in flight went into the shared notes folder at 17:27, ahead of the report, because the RP5 run
  may start first.

## Progress
- ~2026-12-22 17:20 CST: reap's spec, architecture, backlog and the siblings' notes read. Old repository mapped: 758 tracked
  files, 424 commits from 2025-02 to 2026-10 (357 of them in 2026-09).
- ~2026-12-22 17:25 CST: all four readers back.
- 2026-12-22 17:27 CST: checked against the raw files: the RP5's and Thor's trigger events (eight pulls, the key first in all),
  the DMG's, the controller numbers on all four models, the grant table's text, PPSSPP's `controls.ini`, the Thor's screen
  modes, the core and option counts. reap's own encoders run on its stored facts, in a throwaway environment, to see what it
  writes for R2 on each model.
- 2026-12-22 17:32 CST: report written. A script checked that all 212 file citations exist and are long enough, and the start of each cited
  passage was read. Searched both files for serials, addresses, card ids, host names and account names: none.
- ~2026-12-22 18:11 CST: went through the concepts with the user. Six of the twelve were already settled or needed nothing. Checked
  what a second plan says after a missed, wrong and right folder pick, on the tests' simulated device: the same in all three.
- 2026-12-22 18:26 CST: the user answered the other six on cards. Three as recommended (folder picks, seen working, one check against the apps'
  files) and one in a better form than first proposed (one line per reason). Two of my recommendations were wrong: a committed list
  of expected output is the old project's "golden" test, which the user doesn't want; and a typed reason for each missing setting is
  what filled the old store with prose nobody checked. The report, the backlog and the shared notes are updated.
- 2026-12-22 18:33 CST: wrote the two short designs the user asked for, `plans/2026-12-22-folder-check-design.md` and
  `plans/2026-12-22-seen-working-design.md`. All eight apps' picks were run on the simulated device from the system-files branch.
- 2026-12-23 07:27 CST: the user dropped "seen working": manual, and reap would do nothing differently with the record. The folder check still
  waits on approval.
- 2026-12-23 11:57 CST: the folder check is built and in `main` as `c49d6c4` (built by its own session, checked here, merged by the orchestration
  thread on the user's word). The `--move-files` refusal under `folders.roms: none` was decided here from the spec, not by the user.

## Open / blocked
- The user: the order of the next app scans (2.2), and whether RetroArch's saves go in a folder per ROM folder (2.1d).
- Six facts and three decided concepts wait on a device or a plan. They are in `tasks/backlog.md`, dated 2026-12-22,
  `old-project-survey`.
- Not read: 20 of the 32 old scanners, most of the plans, the old copies of app source. Counted in the report, section 1.
