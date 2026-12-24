# A built-in set of the GameCube/PS2-era systems

## Status: In progress
Started: 2026-12-23 23:44 CST · Updated: 2026-12-23 23:44 CST
The design view is written; its three decisions wait on the user. No code yet.

## Goal
On a device such as the Retroid Pocket 5, a near-empty `config.yaml` enables the 41 GameCube/PS2-era systems and none of the
eight newer ones. Part of `tasks/2026-12-22-gc-ps2-rp5.md`. Design: `plans/2026-12-23-system-set-design.md`.

## Decisions
- Recommended, not yet decided: a named set (`system_set`), picked by the built-in chipset profile. The rejected options and
  why are in the design's section 2.

## Progress
- 2026-12-23 23:44 CST — read the spec, the architecture, the config code, the display design and copy-library's facts. Counted from
  `defaults.yaml`: 49 systems, 41 in the era, on 8 emulators and 24 cores; "nine apps" is those 8 and Obtainium.
- 2026-12-23 23:44 CST — the design view written.

## Open / blocked
- The user's three decisions.
