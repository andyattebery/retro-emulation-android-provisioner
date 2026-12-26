# Core options, piece 6: a mapping per core

## Status: In progress
Started: ~2026-12-26 14:36 CST · Updated: 2026-12-26 15:28 CST
The plan is pre-flighted; its code is being built on the branch.

## Goal
Piece 6 of `plans/2026-12-25-core-options-design.md`, the last: `data/cores/<core>.yaml` says which option of a core one of reap's settings sets.
`display.resolution_scale` reaches the N64, Jaguar and Saturn cores. Sections 4 and 5, and Broken in "A new release". No handheld. The orchestration session merges.

## Decisions
- **The stored options are the design's listing:** 13 sizes for the N64 core, 2 for the Jaguar's, 6 for the Saturn's, each with the default the design gives. Nothing differs.
- **A number you set counts as typed at any level,** `settings:` included; what `auto` comes to never does, though you typed `auto`. The design's second table is for "a value nobody typed".
- **A value nobody typed goes on record as such.** The record didn't say which values were typed, so naming an option in the config, after reap had worked the same value out and you had changed
  it on the device, would have been left with "was changed on the device". The design and `writing.md` both promise it is written.
- **`auto` at an option's default makes no record,** so the N64 core has no line in an RP5's plan. A record of a default nobody typed decides nothing.
- **A setting that comes to nothing** (a scale the core hasn't got, `auto` with no size) leaves an option you named less specifically in effect.
- **A core's one size** is the frame all its stored systems share. A mapped core whose systems differed would get nothing from `auto`; none does today.

## Progress
- 2026-12-26 14:45 CST: read the design, pieces 1 to 5's records, the code and the docs. The suite before any change: 3419 passed, 1 skipped, on 3.13 and 3.11.
- 2026-12-26 14:56 CST: docs committed (`b07c257`). The whole change drafted in a scratch copy: 3478 passed, 1 skipped, on 3.13 and 3.11. From the draft: a scan of the 24 cores says no change 24 times;
  on a simulated RP5 with no config the second `apply` writes `virtualjaguar_internal_resolution` at `2x` and nothing else of the kind, and a simulated Thor gets nothing. The plan is written, and its
  pre-flight is running (a fresh Opus agent, its own copy).
- 2026-12-26 15:28 CST: the pre-flight: nothing Critical, one Important (a worked-out value for one system went over a size put back to the default in the core's file), four Minor; fixed in the draft and the docs, with tests.
  3487 passed, 1 skipped, on both.

## Open / blocked
