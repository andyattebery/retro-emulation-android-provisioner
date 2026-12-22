# S1: the system-files design view (worker thread of the gc-ps2-rp5 goal)

## Status: Blocked
Started: ~2026-12-22 12:58 CST · Updated: 2026-12-22 13:14 CST
The case set and the design view are written. Waits on the orchestrator's cross-check and the user's decisions. No code.

## Goal

From the orchestrator's brief (S1 in `plans/2026-12-22-gc-ps2-rp5.md`): the case set of system files for reap's 41 systems
(`tasks/2026-12-22-system-files-research.md`), then the design view for the user
(`plans/2026-12-22-system-files-design.md`), with a "Shared changes" section to compare with the ARMSX2, Dolphin, Flycast
and hakuX designs. Implementation starts only when the orchestrator says the design is approved.

## Decisions

- **"Needs" comes from each core's source, not from libretro's docs or info files.** The first version of the case set used
  docs and info, and had Saturn as optional. YabaSanshiro's source aborts without a BIOS. After that every row where a wrong
  answer means a game that won't start was read in source.
- **Name and size, not hash.** libretro's `System.dat` was the first idea, and it joins to all 104 info entries. Dropped: a
  BIOS revision libretro's own docs list isn't in it, several cores say any revision works, and a zip's hash is about the
  archive. A mismatch would flag good files.
- **No import of the core info files.** Also planned at first, with a bump of the cores' `format`. Dropped: the files miss
  names the cores accept (six found), so reap can't refuse a file they don't list; and only four cores need a subfolder,
  which the mapping can say.
- **RetroArch is copied into, never pointed.** One system folder serves every core. A `system_directory` in the per-folder
  override was considered and dropped: RetroArch doesn't apply that override to a game in a subfolder.
- **The mapping holds the new facts, not the stored scan,** so nothing is re-accepted and no `format` is bumped.
- **R1's branch wasn't read.** ARMSX2's research was committed (`6894bfa`) while this was being written. The brief has each
  design written on its own and compared afterwards, so its questions stay open here.

## Progress

- ~2026-12-22 13:03 CST: the docs, the backlog's lines, the stored scans and the settings code read. The app quit once
  during this; nothing was lost.
- ~2026-12-22 13:08 CST: first case set, from info and docs.
- ~2026-12-22 13:12 CST: corrected against 12 cores' source.
- 2026-12-22 13:14 CST: design view written and read through against the code and the case set; three backlog lines added.

## Review

- **Naming:** `folders.system_files`, the mapping block `system_files` and the module `system_files.py` share the user's
  term. The places keep the purpose `bios`; renaming that would re-accept every stored scan.
- **Structure:** the research file has the facts, the design has the choices, and neither repeats the other's tables.
- **Leftovers:** in `tasks/backlog.md`, dated 2026-12-22. The `string_set` question stays on its own line there.
- **Goal:** every part of the brief has a section. Where the four apps look is left as questions, as it asked.

## Open / blocked

- The user's seven decisions, in the design.
- The questions for R1 to R4, in the design's "What waits on the app designs".
