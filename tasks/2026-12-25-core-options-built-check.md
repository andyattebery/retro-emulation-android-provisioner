# Core options, piece 2: the check against the built cores

## Status: Done
Started: ~2026-12-25 19:59 CST · Updated: 2026-12-25 20:43 CST
Built, reviewed and fixed on `claude/core-options-built-check-d82110`; the orchestration session checks and merges it.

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
  makefiles put in the version text. The design says nothing tells which commit a built core
  came from; for most cores this does. Of the 21 checked, Mesen, Mesen-S and PokeMini name no commit, and Stella and Virtual Jaguar name another
  than the head (`b5eb57b`, `972d654-dirty`). An earlier version of this file, and of the docs, said those two name none:
  "doesn't hold the head's" had been taken for "holds none", and the review caught it.
- The buildbot's index gives each core's build date, a day.
- **An option's label is there too, and says more than its key.** All 687 stored labels are in the built cores. Of the two
  N64 options the reader drops and the core holds by name (`mupen64plus-EnableN64DepthCompare`, `-EnableShadersStorage`), neither label is: the core
  asks for them (`libretro/libretro.c:1125`, `:1339`) and doesn't declare them.

## The judgements
Piece 1 settled 48 names for 10 cores by reading build files. Each was settled the other way, one at a time, and checked against the real
built core.

- **Confirmed by a key, 25:** gambatte `HAVE_NETWORK`; genesis_plus_gx `HAVE_OPLL_CORE`, `USE_PER_SOUND_CHANNELS_CONFIG`; handy
  `FRONTEND_SUPPORTS_XRGB8888`; mednafen_vb `HAVE_VR`, `HAVE_OPENGLES2`, `WANT_32BPP`; mgba `COLOR_16_BIT`, `COLOR_5_6_5`; mupen64plus_next `HAVE_OPENGLES2`,
  `HAVE_THR_AL`, `HAVE_PARALLEL_RDP`, `CORE_NAME`; picodrive `DRC_SH2`; vice_x64sc `__X64SC__` and the eight other machines' but `__X64__`;
  yabasanshiro `DYNAREC_DEVMIYAX`, `__APPLE__`.
- **Confirmed by a label only, 1:** mupen64plus_next `HAVE_OPENGLES`. The core asks for its two options by name either way, so their keys say
  nothing; their labels aren't in the core. Checked by hand, not by the scan.
- **Changed: none.**
- **Tested by nothing in a built core, 22,** since settling them the other way changes no key: gambatte `PS2`, `PSP`, `VITA`, `_3DS`, `DINGUX`; genesis_plus_gx
  `M68K_OVERCLOCK_SHIFT`, `Z80_OVERCLOCK_SHIFT`, `HAVE_YM3438_CORE`; mednafen_vb `HAVE_OPENGL`; mupen64plus_next `HAVE_PARALLEL_RSP`, `HAVE_LLE`, `DYNAREC`, `VC`,
  `HAVE_LIBNX`; pokemini `_3DS`; vice_x64sc `__X64__`, `__WIN32__`, `PSP`, `VITA`, `__SWITCH__`, `DINGUX`, `HAVE_RESID33`. They rest on their build lines.

## Decisions
- **Drafted and run in a scratch copy before the plan was written,** as piece 1 was, so the plan's blocks are what ran.
- **A left-out row whose key can't be read is a note and stops nothing.** The plan had it stop the scan; both reviews showed a harmless upstream row
  for another platform doing so with nothing to put in a `Spec` against it.
- **Three `Spec`s say their core names no commit** (`names_commit`), so for the others a missing commit means another build, whatever the dates.
- **The check goes by key, as the design has it,** though a label would also catch an option that is judged declared, isn't, and is
  still asked for by name. That is a change to the approved check, so it's a backlog line and not built.
- **The buildbot's index and download move to `reap.buildbot`, layer 2:** `reap.scan` may not import `reap.cores`. Raising
  `reap.scan` instead was rejected (the plan, "Decided here").
- The other small decisions are in the plan.

## Progress
- 2026-12-25 20:02 CST: probed the 24 built cores (list above), and scanned all 24 at today's heads: No change for each.
- 2026-12-25 20:12 CST: drafted the whole change in a scratch copy. The scan of all 24 cores ends clean; 2787 passed, 1 skipped, on 3.13 and 3.11. Each name
  the `Spec`s settle was settled the other way against the real built cores: every one that decides a key is caught.
- The pre-flight (a fresh Opus agent, its own copy): no Critical finding, five Important and seven Minor, all fixed in the plan before the build. My
  first fix for a key that spans an `#if` was wrong for VICE's rows; the scan of the real cores showed it, where the made-up tests had passed.
- Tasks 1 to 4 built by an Opus agent, one commit each (`1baab90` to `40617e4`), every block as written.
- An independent review by an agent that had seen none of it: one Important finding, that Stella and Virtual Jaguar do name a commit, and six Minor. Fixed
  in `c079b4c`, but for two runs fetching one core at once, in the backlog. Its recheck found four Minor more: one fixed, three in the backlog.
- 2026-12-25 20:43 CST, on the final code: `cores scan` of all 24 over the network ends clean, No change for each, exit 0 (Stella's head had moved meanwhile, to `a1f17ec`). 2809
  passed, 1 skipped, on 3.13 and 3.11. 51 deliberate breakages are each caught by a test. Each of the 687 keys altered in its real core was reported (the
  reviewer's run), and so was every name settled the wrong way that changes a key.

## Open / blocked
- Not verified: a core that is really older than its source, which only made-up ones stood for; `reap plan` and `reap apply` run on a config. The
  cores step's code moved to `reap.buildbot` with its behaviour as it was, by the suite and by reading.
- Leftovers are in `tasks/backlog.md`, "From core options piece 2, the check against the built core".
