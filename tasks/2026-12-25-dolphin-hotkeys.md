# Dolphin's hotkeys, written by reap

## Status: Done
Started: 2026-12-25 23:20 CST · Updated: 2026-12-25 23:30 CST
Built on branch `claude/charming-bhaskara-5f9372`, not merged. Both suites pass. No device has run it: open check 66.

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

- 2026-12-25 23:30 CST: built, each part with a test that failed first: the chord in `dolphin_expression`, the mapping's `pad` block in place of
  `binds.device` (and the encoder `device_name` with it), `made: on_save` in the scan's schema, the step making such a file only in a
  folder the app made. Dolphin accepted again at 2612: the one change is `Hotkeys.ini`'s `made`. With the folder guard or the
  first-run test taken out on a copy, the matching test fails. 3049 passed, 1 skipped, on 3.13 and on 3.11.

## Review before done
- Naming: `pad`/`PadName`, `made`/`on_save`, `made_in` are used alike in the schema, the step and the docs. "Device key" and
  `device_name` are gone from `src/`, `tests/` and `docs/`.
- Structure: `pad` is checked and counted in `uses()` as `binds` is; a file reap makes goes through the same `rewrite` as a core's.
- Leftovers: the backlog line is gone, and two others that named what this replaced are corrected.
- Goal: a fresh install and a set-up one both get the four hotkeys, and the next plan lists none
  (`tests/test_settings_dolphin.py`).

## Open / blocked
- Open check 66: Dolphin reads a `Hotkeys.ini` adb made in its own folder. In the backlog, for whoever next sets up Dolphin.
