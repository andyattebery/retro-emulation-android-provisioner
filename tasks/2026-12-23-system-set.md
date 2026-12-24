# A built-in set of the GameCube/PS2-era systems

## Status: In progress
Started: 2026-12-23 23:44 CST · Updated: 2026-12-23 23:55 CST
The design is approved and the plan is written (`plans/2026-12-23-system-set.md`). Next: its pre-flight, then the build.

## Goal
On a device such as the Retroid Pocket 5, a near-empty `config.yaml` enables the 41 GameCube/PS2-era systems and none of the
eight newer ones. Part of `tasks/2026-12-22-gc-ps2-rp5.md`. Design: `plans/2026-12-23-system-set-design.md`.

## Decisions
- The user, ~2026-12-23 23:49 CST, on cards: a named set picked by the built-in chipset profile; the same set for the 8 Gen 2 models; named
  `up-to-sixth-gen` (their own name, not copy-library's). The rejected options and why are in the design's section 2.
- The sets live in their own file, not in `defaults.yaml` as the design first drew: a set isn't a config key, so a config that writes
  `system_sets:` gets the unknown-key error by itself.
- Tests' default fake device gets a chip in no family. The other way, `system_set: none` in each test's config, is 105 edits.

## Progress
- 2026-12-23 23:44 CST — read the spec, the architecture, the config code, the display design and copy-library's facts. Counted from
  `defaults.yaml`: 49 systems, 41 in the era, on 8 emulators and 24 cores; "nine apps" is those 8 and Obtainium.
- 2026-12-23 23:44 CST — the design view written.
- 2026-12-23 23:55 CST — a throwaway spike in a scratch copy: a fake RP5 with no config plans the eight emulators and Obtainium. 105 tests failed with the
  fake device on an 8 Gen 2 chip, 6 with it on an unlisted one.

## Open / blocked
- Nothing.
