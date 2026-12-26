# Core options, piece 5: frame sizes that know their options

## Status: In progress
Started: ~2026-12-26 13:35 CST · Updated: 2026-12-26 13:52 CST
Docs written, the change drafted and run in a scratch copy, the plan written; its pre-flight is running.

## Goal
Piece 5 of `plans/2026-12-25-core-options-design.md` and only that: the section "A frame size that depends on an option". A stored frame lists the
options it was read at; where a system's value in effect is another, whole-number scaling has no size to go by. Piece 6 (an option's value
mapped to a frame) stays unbuilt: until then a changed option always means no size. No handheld. The orchestration session merges.

## Decisions
- **The value in effect is what the options file a system's games use holds once the run is done,** worked out by piece 4's own code. The design says "the one
  reap wants, else the one the file on the device holds, else the default"; the two differ only where reap leaves a value changed on the device, or writes no
  options at all (`global_core_options`). There the game draws at the device's value, so the device's counts.
- **The options are on the `Frame` (`at`), not among a number's lines:** one list for the whole frame, each held to the options the same scan read. A size reads
  the same way for all 18 cores, whatever form the core's source has.
- **The Saturn's entry lists its option too,** though it has no size: with its 720p option it has one, which reap doesn't know.
- **The N64's size is stated, 640x480 at `640x480`,** no longer read from the option's default: a new default stops the scan and asks for the size to be read again.
- **An option gone, or with another default, is a scanner problem,** as an app's `FRAME_AT` is: `accept` stores nothing until the `Spec` is fixed.

## Progress
- 2026-12-26 13:42 CST: read the design, the earlier pieces' records, `spec.md`, `architecture.md`, the frames' reader and `Spec`s, the settings step. The suite before any change: 3382 passed,
  1 skipped. A scan of the 24 cores: no change in 22, and two branches moved with nothing changed (fbneo, stella).
- 2026-12-26 13:52 CST: docs committed (`e13ea5c`). The whole change drafted in a scratch copy: 3409 passed, 1 skipped, on 3.13 and 3.11. The options the new lists hold are the ones the old patterns
  named, compared by a script: 18 cores, 58 options, 36 frames. In the copy a scan of the 24 cores listed the new `at` of those 18 and nothing else, no size changed, and
  after `accept` a second scan said no change 24 times.
- The command line on the simulated RP5 (made-up pack, APK and buildbot; a Game Gear, which seven whole steps fill to 93.3%), from the draft: with `genesis_plus_gx_overscan: full` in the
  config, `plan` puts whole steps off for the Game Gear beside the option it writes, with the note, and a second `plan` has the note alone. With the option only in the device's
  file, the same, and nothing of the option itself. Turned off again there, whole steps come back.
- The plan written: `plans/2026-12-26-core-options-5-frame-sizes.md`.

## Open / blocked
