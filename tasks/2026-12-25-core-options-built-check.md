# Core options, piece 2: the check against the built cores

## Status: In progress
Started: ~2026-12-25 19:59 CST · Updated: 2026-12-25 20:02 CST
Keys are findable; the change is being drafted in a scratch copy before the plan is written.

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

## Decisions

## Progress
- 2026-12-25 20:02 CST: probed the 24 built cores (list above), and scanned all 24 at today's heads: No change for each.

## Open / blocked
