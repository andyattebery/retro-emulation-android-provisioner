# Dolphin's hotkeys, written by reap

## Status: In progress
Started: 2026-12-25 23:20 CST · Updated: 2026-12-25 23:22 CST
The design is written and waits for the user's yes. No code yet.

## Goal
reap writes Dolphin's four hotkeys into `Config/Hotkeys.ini`, in place of the by-hand lines in `src/reap/data/apps/dolphin.yaml`,
on a fresh install and on a set-up one, and lists nothing on the next run. From the first line under "From the app releases sweep"
in `tasks/backlog.md`.

## Decisions
- The design, its options and why: `plans/2026-12-25-dolphin-hotkeys-design.md`.
- **The backlog's "only when you leave a screen that maps a control" is too narrow:** `Settings.saveSettings` saves the hotkeys at any
  changed setting and on leaving the settings (`Settings.kt:52`, `SettingsActivityPresenter.kt:114-123` at `66e4618`).
- **Check 13 doesn't stop reap from making the file:** Dolphin's save renames a new file over the old one (`IniFile::Save`), where
  RetroArch opens the old one. That needs the folder to be Dolphin's own, so reap must never make `Config` itself.

## Progress
- ~2026-12-25 23:20 CST: 2612 is merged into `main` with its four by-hand lines. No branch or worktree changes `mapping.py`, `settings/` or
  `dolphin.yaml` against `main`; I1's pieces 1 and 2 are merged. Baseline: 3030 passed, 1 skipped, on 3.13.
- 2026-12-25 23:22 CST: Dolphin's source read in the local cache for the design, and the design written.

## Open / blocked
- The user's yes on the design's two decisions.
