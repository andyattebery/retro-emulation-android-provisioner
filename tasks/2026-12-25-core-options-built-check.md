# Core options, piece 2: the check against the built cores

## Status: In progress
Started: ~2026-12-25 19:59 CST · Updated: 2026-12-25 20:12 CST
The plan is written (`plans/2026-12-25-core-options-2-built-check.md`) and in pre-flight.

## Goal
Piece 2 of `plans/2026-12-25-core-options-design.md` and only that: `reap-scan cores` downloads each arm64 core reap installs
and looks for each stored option's key in it. Piece 1: `plans/2026-12-25-core-options-1-reader.md`,
`tasks/2026-12-25-core-options-reader.md`. No device. The orchestration session merges.

## Findings
- **Keys are plain text in a built core.** Handy's (`handy`, CRC `d805eea9`, 2026-12-25) holds its six stored keys and not
  `handy_gfx_colors`: Handy has six options, as piece 1 judged.
- **All 687 stored keys of the 21 cores are in their built cores,** each ending at a NUL.
- **A key needn't follow a NUL:** Mesen-S's `mesen-s_gbmodel` follows a table of numbers. Asking for a NUL on both sides would
  have called it missing.
- **Most built cores hold their own commit:** 18 of the 24 contain the first seven characters of the branch's head, which their
  makefiles put in the version text. Mesen, Mesen-S, PokeMini, Stella, Virtual Jaguar and MAME 2003-Plus don't. The design
  says nothing tells which commit a built core came from; for those 18 this does.
- The buildbot's index gives each core's build date, a day.
- **An option's label is there too, and says more than its key.** All 687 stored labels are in the built cores. Of the two
  N64 options the reader drops and the core holds by name (`mupen64plus-EnableN64DepthCompare`, `-EnableShadersStorage`), neither label is: the core
  asks for them (`libretro/libretro.c:1125`, `:1339`) and doesn't declare them.

## Decisions
- **Drafted and run in a scratch copy before the plan was written,** as piece 1 was, so the plan's blocks are what ran.
- **The check goes by key, as the design has it,** though a label would also catch an option that is judged declared, isn't, and is
  still asked for by name. That is a change to the approved check, so it's a backlog line and not built.
- **The buildbot's index and download move to `reap.buildbot`, layer 2:** `reap.scan` may not import `reap.cores`. Raising
  `reap.scan` instead was rejected (the plan, "Decided here").
- The other small decisions are in the plan.

## Progress
- 2026-12-25 20:02 CST: probed the 24 built cores (list above), and scanned all 24 at today's heads: No change for each.
- 2026-12-25 20:12 CST: drafted the whole change in a scratch copy. The scan of all 24 cores ends clean; 2787 passed, 1 skipped, on 3.13 and 3.11. Each name
  the `Spec`s settle was settled the other way against the real built cores: every one that decides a key is caught.

## Open / blocked
