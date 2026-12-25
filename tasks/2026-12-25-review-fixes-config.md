# The review's findings in the config code and the device docs

## Status: In progress
Started: 2026-12-25 16:40 CST · Updated: 2026-12-25 16:46 CST
A5 reproduced; tests for the unnoticed faults being written.

## Goal
Fix what `tasks/2026-12-24-review-of-the-deadline-work.md` found in `src/reap/config/`, `docs/topics/configuration.md`,
`docs/topics/devices.md` and three task files: A5, C8, C9, C10, the three stale lines, and the planted faults of section E
that belong here. Other threads own `settings/`, `scan/` and `obtainium/`. No device.

## Decisions

## Progress
- 2026-12-25 16:40 CST: A5 reproduced with the shipped data and a made-up RP5 (SM8250). No config: family
  `snapdragon_865`, 41 systems. With `chipsets: {snapdragon_865: {soc_models: [SM9999]}}`: no family, 0 systems.
- 2026-12-25 16:43 CST: section E names no fault under `src/reap/config/` itself; the nearest is the set-name check on a real
  config, at `src/reap/commands/common.py:45`. So 64 faults of my own were planted in `src/reap/config/`, one at a time,
  against the eleven test files nearest to it: 36 caught, 28 passed.

## Open / blocked
