# A built-in set of the GameCube/PS2-era systems

## Status: Done
Started: 2026-12-23 23:44 CST · Updated: 2026-12-24 00:02 CST
Built, documented and tested on `claude/rp5-system-set-24329e`; the merge into `main` is the orchestrator's. Not run on a device.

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
- ~2026-12-24 00:01 CST — the docs committed; the profiles' shape agreed with display plan 4's thread (names, `system_set` straight after
  `match:`, the set's layer at tier 3).
- ~2026-12-24 00:03 CST — the pre-flight back: a subagent built Tasks 2 and 3 from the plan on a scratch copy. Nine findings taken, one
  left to the user (below).
- 2026-12-24 00:02 CST — built. 1953 passed and 1 skipped on Python 3.13, 3.11 and 3.14 (the worktree's own `.venv`), run in shards. `reap config show` on a
  fake device of each target model, no config: 41 on, each from `system set "up-to-sixth-gen"`, and exactly the eight others off. `reap plan` on a
  fake RP5 and a fake Thor installs the eight emulators and Obtainium.

## Closing check
- Naming: `system_set` is the key, `system_sets` the file and the `Builtin` field, "system set" the term in `docs/spec.md`.
- Structure: a data file, one check beside `check_chipsets`, one layer in `resolve`; no new module.
- Leftovers: no doc says a system is off until you turn it on. Commit `b791200` (doctor) comes before the one it tests against, `143edf9`, so
  its new test fails at that commit alone.
- Goal: met on fakes.

## Open / blocked
- The user: whether `plan` gets a note naming the set (`tasks/backlog.md`, "Waits on the user").
- Not verified: a real device, the real pack, and how well an 865 runs the 41.
