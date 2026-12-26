# Core options: the design view

## Status: In progress
Started: 2026-12-25 18:15 CST · Updated: 2026-12-25 18:24 CST
Reading done; the design view is being written. Nothing is built, and nothing will be until the user approves.

## Goal

A design view, for the user's approval, of how a config sets a RetroArch core's own options: what the user types and
what `plan` shows, how reap knows each core's options, how it writes them, how they sit beside reap's settings, which get
a built-in value, the pieces in build order, and the decisions that are the user's. It goes in
`plans/2026-12-25-core-options-design.md`. No code.

Started by the orchestration session (`local_f57eebd2-b1fc-4ebb-9d61-adc8425f7781`); the user picked the piece on
2026-12-25 ("Core options (design)"). Branch `claude/core-options-design-ee63d6`, its own worktree. This thread writes
only under `plans/` and `tasks/`, commits there, and never merges, pushes or rebases.

## Decisions

- **Settled before this thread, and not reopened** (the research's answers 10 and 11, 2026-12-22,
  `tasks/2026-12-22-display-shaders-core-options-research.md`, "The user's answers"): a system takes options too,
  `systems.<system>.options`, written as the core's with the system's laid over; and a mapping per core says which of
  a core's options one of reap's settings sets, starting with the resolution of the N64, Saturn and Jaguar cores.
- **The research isn't redone.** The 778-option read (`tasks/2026-12-22-core-options-read.md`) is the case set. Three
  cores' stored commits have moved since it was read (mupen64plus_next, virtualjaguar, yabasanshiro), so its counts
  are of the commits it names, not of today's stored facts.
- **One file of third-party source was read for this design:** Handy's `libretro/libretro_core_options.h` at its
  stored commit (`bc55d462`), so the proposed stored shape is written from a real declaration and not from memory.
- **No core file was downloaded.** The design proposes checking each core's option names against the built core;
  whether a name is plain text in that file is the first thing that piece looks at, and the design says so. No cached
  core is on this computer (`var/cache` holds only the pack).

## Progress

- 2026-12-25 18:15 CST: started. Read `CLAUDE.md`, `docs/spec.md`, `docs/architecture.md`, `docs/topics/settings.md`,
  the cores, native sizes and places sections of `scanning.md`, the per-core files and shader presets sections of
  `writing.md`, both research files, the run record's Handover, `src/reap/scan/cores.py`, `corespecs.py`,
  `scan/apps/cpp.py`, `appdata/cores.py`, RetroArch's four options places in its stored scan, and
  `plans/2026-12-22-display-first-pieces-design.md` for the shape of a design view.

## Open / blocked

- Nothing yet.
