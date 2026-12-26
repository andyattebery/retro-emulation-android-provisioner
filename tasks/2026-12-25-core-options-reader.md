# Core options, piece 1: the reader for 21 cores

## Status: Done
Started: 2026-12-25 19:01 CST · Updated: 2026-12-25 19:53 CST
Built, reviewed and fixed on `claude/core-options-reader-507db4`; the orchestration session checks and merges it.

## Goal
Piece 1 of `plans/2026-12-25-core-options-design.md` (approved 2026-12-25) and only that: `reap-scan cores scan` reads
the options of 21 RetroArch cores from source, `accept` stores them in `data/cores/<core>.scan.json`, a second scan
reproduces them, a changed source shows in the comparison, and nothing a user of `reap plan` sees changes. FinalBurn Neo,
MAME 2003-Plus and NeoCD (piece 7) are reported as unread. No device. Brief: `tasks/2026-12-25-builds-to-start.md`.

## Decisions
- **The code was drafted and run in a scratch copy before the plan was written,** so the plan's blocks are what ran. Why:
  the reader had to be tried on 21 real sources to know what it needs.
- **Checked against a compiler, once, and not kept as a test:** each core's list was compiled with clang under the same
  flags and printed. All 687 options, their labels, choices and defaults were the same as the reader's. It checks the
  reading, not the flags: those rest on the build files, and on piece 2's check of the built core.
- **The refusal of `cores.<core>.options` keeps its words** ("core options aren't read yet (the core's stored facts hold
  none)…"), which stop being true for 21 cores. The brief says nothing a user sees changes; piece 3 replaces the message.
- The other small decisions are in the plan, "Decided here, each small".

## Progress
- 2026-12-25 19:02 CST: read the design, its review, the earlier read, spec, architecture, the Cores part of scanning.md
  and the code it builds on (`scan/cores.py`, `corespecs.py`, `apps/cpp.py`, `appdata/cores.py`, `scan/cli.py`).

- 2026-12-25 19:07 CST: fetched all 21 cores at today's branch heads (about 230 MB of C, 53 s from nothing, six repositories at a time) and
  listed every call that sends options, every `#if` name and every macro inside each list, and the build lines behind them.
  Told I1 once what changes in `cpp.py`, `native.py` and the cores' stored shape.
- 2026-12-25 19:16 CST: drafted the whole change in a scratch copy. All 21 cores read in 2 s from the cache; accept and a second scan
  of each gave "No change."; the suite passes there on 3.13 and 3.11 (2755 and 1 skipped each, before one more test). 32
  deliberate breakages: two survived, one harmless and one a missing test, whose writing found a bug (a name the file
  `#undef`s still took the build's text in a row). Both fixed.
- 2026-12-25 19:33 CST: the pre-flight (a fresh Opus agent, its own copy) applied the plan with no reject and found no wrong value and no wrong
  build judgement today, but eight Important holes in what would stop a later change. All eight are fixed in the plan, with
  every Minor that could go wrong silently; the plan's Status lists them. 26 plausible upstream edits replayed on the real
  sources each stop the scan (one slipped at first and its line was changed). 49 deliberate breakages of the code: 47 caught, 2
  change nothing. The draft's suite: 2766 passed, 1 skipped, on 3.13 and 3.11.
- Tasks 1 to 7 built by two Opus agents, one commit each (`236312f` to `30c1192`), every block as written. The first found that
  this worktree's `.venv` is Python 3.14, so every count above said to be 3.13 was 3.14; from here on both are true.
- An independent review by an agent that had seen none of it: no wrong stored value and no wrong build judgement (it ran
  nine cores' real `Android.mk` through `make`). One Important finding, a PicoDrive edit that slipped, and six Minor; all
  fixed. Escapes no core uses were taken out of the reader: such a text stops the scan. A changed list of choices now names
  what is new, gone or relabelled, where the report gave both lists whole.
- 2026-12-25 19:53 CST, on the final code: 2767 passed, 1 skipped, on 3.13 and 3.11. `cores scan` of all 24 over the network: No change for
  each, exit 0. 32 replayed upstream edits stop the scan. 51 of 53 deliberate breakages are caught; the other two change
  nothing. All 687 options still match what clang gives, but for the choices of the 42 the core fills as it runs.

## Findings
- Today's `reap-scan cores scan` reads 20 of the 21 at their heads. **a5200 has moved** (`5ebcb90`): the line its frame size
  rests on, `video_cb(video_buffer, …)`, is now `video_cb(dst, …)` (`libretro/libretro.c:1341`), same width and height macros.
  It can't be accepted until its `Frame` names the new line, so this piece fixes that.
- Beside the 21 declaring files, calls that send options are in: `libretro-common/samples/` (mupen64plus_next, vice_x64sc,
  yabasanshiro), Virtual Jaguar's `test/` and `app/`, and its `libretro.c`, which re-sends the same list with amended help.
- The only condition around any of the lists is the header's own include guard.

## Open / blocked
- Not verified: any built core (piece 2), and `reap plan` run on a real config before and after. That nothing a user sees
  changed rests on a search (nothing outside `reap-scan` reads a core's `options`) and on the suite.
- Leftovers are in `tasks/backlog.md`, "From core options piece 1, the reader".
