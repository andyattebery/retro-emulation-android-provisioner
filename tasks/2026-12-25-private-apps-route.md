# A route for the apps reap can only list by hand

## Status: In progress
Started: 2026-12-25 16:48 CST · Updated: 2026-12-25 17:01 CST
Five subagents are reading the sources; WatermelonDS's restore and ARMSX2's settings file read here too.

## Goal
Research and design how reap could set, without root and with as few taps as possible, the settings of ARMSX2,
WatermelonDS, melonDS, hakuX and DuckStation, which it can only list by hand today. A design view for the user, no code.
The brief is from the orchestration session (`tasks/2026-12-22-gc-ps2-rp5.md` on `main`).

Outputs:
- `tasks/2026-12-25-private-apps-route-research.md`: what each app offers, with file and line.
- `plans/2026-12-25-private-apps-route-design.md`: the design view.

## Decisions
(none yet)

## Progress
- ~2026-12-25 16:55 CST: read `docs/spec.md`, `docs/architecture.md`, `writing.md` (routes, places, hotkeys, binds, records)
  and `scanning.md` (stored scan, places, mapping, apps with no public source). The 24 by-hand lines of the RP5's first
  `apply`, from the RP5's `state.json` (`var/rp5-gift/var/devices/2d469d9a/state.json` in the main checkout, entries stamped
  06:01 UTC): DuckStation 10, ARMSX2 7, WatermelonDS 6, hakuX 1. melonDS wasn't installed (WatermelonDS is the DS default).
  The 11 folder picks listed two minutes later are a separate count.

- 2026-12-25 17:01 CST: sources cloned at the stored scans' commits (ARMSX2 `c1bd6b2a`, WatermelonDS `5545a758`, melonDS
  `5ec3648d`, hakuX `a90f01ee`) and DuckStation's public core at `611bb8fb`, which `git describe --match 0.1` names
  `0.1-8969`, the installed build's number. Five subagents on Opus dispatched: ARMSX2, the melonDS family, hakuX,
  DuckStation, and what adb can do on Android 13. Read here meanwhile: WatermelonDS's `SettingsBackupManager.kt` and its three
  callers (the restore still exists at 0.8.1 and carries the binds file), ARMSX2's `ConfigStore.kt:604-673` (a settings file
  in the data folder that a fresh install adopts and that the app rewrites at each save).

## Open / blocked
(none yet)
