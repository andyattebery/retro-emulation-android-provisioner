# Display plan 2, native sizes: writing the plan

## Status: Done
Started: 2026-12-23 07:57 CST · Updated: 2026-12-23 08:20 CST
The plan is written and waits for the user's approval, with three decisions in it. Nothing is built.

## Goal

Write `plans/2026-12-23-display-2-native-sizes.md` from section 2 of the approved display design
(`plans/2026-12-22-display-first-pieces-design.md` on branch `claude/display-research-6a517d`, commit `c0e3bf2`).
Nothing is built here. Done is the plan and this file committed on this branch, for the user to approve.

## Decisions

- **Two ways to give a number, as the design says, and one shared reader** (`scan/apps/native.py`) for the cores and the
  three apps: `Read` (file and pattern) where the source spells the number a game is drawn at; `Stated` (value and the
  lines it rests on) where it depends on an option's default, a mode, a region or arithmetic.
- **A per-game system names its line too** (`PerGame`): a bare `null` would be a note nothing checks. The design
  doesn't ask for it, so it is a decision for the user.
- **The reader is in `scan/apps/`, not `scan/`.** In `scan/` it made an import cycle: it needs `apps/cpp.py`, importing
  that loads every scanner, and three scanners import the reader.
- **`Spec` and `SPECS` get a module of their own,** `scan/corespecs.py`: with the frames they are some 350 lines of
  data, against 150 of reader.
- **A stated value's lines hold its numbers and the option defaults it depends on,** so a core that changes either is a
  scanner problem. Rejected: a third form for "the aspect is the width over the height". The design has two forms, and
  the pinned size lines already catch a change.
- **The three apps' values go in by script and are proved by `scan --reviewed`,** not by `accept`, which would bring a
  newer release's changes along.
- **What isn't scanned is said in the plan as decisions:** the 14 other pairs of system and core ES-DE lists, and whether
  the Jaguar is 320x240 or `null`.

## Progress

- 2026-12-23 07:58 CST: read the design, the review's section 2 and appendix, scanning.md, architecture.md, the core scanner, the
  stored shapes, compare and the CLI.
- 2026-12-23 08:05 CST: every core's named files read at its stored commit with throwaway scripts (a core's `retro_get_system_av_info`,
  its `video_cb`, the file that sets the frame, and the option defaults behind them). 17 of the 24 branches have moved
  since. What it corrects or settles in the review's appendix:
  - **Stella hands RetroArch a 160x228 frame**, not 320x228: `video_cb(…, stella.getVideoWidth() - crop_left, …)`
    (`src/os/libretro/libretro.cxx:1870-1873`), where `getVideoWidth` is the TIA's 160. 320 is only the reported base
    width. No on or off changes: RetroArch takes the width from the height and the aspect.
  - **blueMSX reports an aspect of 0**; RetroArch then uses base width over base height (`gfx/video_driver.c:1957-1960` at
    `v1.22.2`), so what is stored is 272/240.
  - VICE's 272 lines settled: `vice/src/video/video-canvas.c:186-187` sets the size from the VIC-II's normal PAL
    borders, lines 16 to 287 (`vice/src/viciisc/vicii-timing.h:68-69`). 384x288 is the window before that.
  - Jaguar: a game programs its own width; 320x240 is what the core reports until it does.
- 2026-12-23 08:05 CST: the apps' 1x sizes found. PPSSPP: `UI/EmuScreen.cpp:416-417`, `480 * iInternalResolution` by `272 * …`.
  Dolphin: `Source/Core/VideoCommon/VideoCommon.h:15-16`, 640 by 528. Flycast: `core/ui/settings_video.cpp:162`, `:166`.
- 2026-12-23 08:20 CST: the whole change prototyped in the session's scratchpad, not in the repo: 33 systems read the same at the
  stored commits and at that day's heads, all 24 cores accept with no name changed, and the three apps reproduce their
  stored scans with the new line. VICE's line had moved between its stored commit and its head, and the pin caught it.
- 2026-12-23 08:20 CST: the plan written from five staged commits, then its own blocks replayed onto a fresh copy: each task's
  tests fail as the plan says, each task gives the tested commit exactly, and the last passes the suite on 3.14 and 3.11
  (2,173 passed, 1 skipped).
- 2026-12-23 08:20 CST: a note left for plans 3 and 4 in the shared notes folder (`plan-2-native-sizes-for-siblings.md`).

## Open / blocked

- The user's approval of the plan, and its three decisions. If they choose to read the 14 other pairs, that task is
  written, and its `Spec`s read, before the run.
