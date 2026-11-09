# impl-09 Task 6: the 24 stored core scans (network)

## Status: Done
Started: 2026-11-09 01:04 CST · Updated: 2026-11-09 01:07 CST
All 24 cores' facts are stored under `src/reap/data/cores/`, each name as the plan's table expects; no `Spec` changed.
1188 passed, 1 skipped on 3.13 and 3.11. Committed on `impl-09-scoped-files`.

## Goal
Run `reap-scan cores scan` on reap's 24 cores at each branch's head, check every `library_name` against the plan's
expected table (`plans/2026-11-08-impl-09-scoped-files.md`, Task 5's "Expected names"), fix any `Spec` the scanner
trips on, and accept each matching core into `src/reap/data/cores/<core>.scan.json`. A name differing from the table
stops the task for the controller's ruling. Brief: `.superpowers/sdd/impl-09-scoped-files/task-6-brief.md`.

## Decisions
- **Case set:** the 24 cores of `defaults.yaml` (`test_cores_are_exactly_the_24_the_systems_use`), equal to
  `cores.SPECS`' keys and to the plan's expected-name table (asserted in the check script below).
- **The table check is mechanical, not by eye:** `scratchpad/where.py` (not committed) runs `cores.library_name` over
  the same cache at each head and compares with the 24 expected names, printing each `where` and its source line
  (the scan's "No stored facts yet" report shows no line). Same heads as the scan.
- **The test reads the cores from `defaults.yaml`**, not a hard-coded list: the 24 are pinned there by
  `test_cores_are_exactly_the_24_the_systems_use`; the test also asserts 24 and 24 distinct names.

## Progress
- 2026-11-09 01:04 CST: `test_every_core_has_stored_facts_with_a_library_name` added to `tests/test_builtin_data.py`;
  fails with all 24 cores missing facts.
- 2026-11-09 01:06 CST: `uv run reap-scan cores scan` (all 24, exit 0): every core `No stored facts yet` with the
  expected name; no scanner problem, so no `Spec` change. Check script: differing 0.

  | core | head | library_name | where | source line |
  |---|---|---|---|---|
  | a5200 | 40c6f2f | a5200 | libretro/libretro.c:1365 | `info->library_name = "a5200";` |
  | bluemsx | e3086eb | blueMSX | libretro.c:681 | `info->library_name     = "blueMSX";` |
  | fbneo | 77016b4 | FinalBurn Neo | src/burner/libretro/libretro.cpp:457 | `info->library_name = APP_TITLE;` (macro, title.h) |
  | gambatte | 77f2567 | Gambatte | libgambatte/libretro/libretro.cpp:1655 | `info->library_name = "Gambatte";` |
  | genesis_plus_gx | f27655b | Genesis Plus GX | libretro/libretro.c:3124 | `info->library_name = "Genesis Plus GX";` |
  | handy | bc55d46 | Handy | libretro/libretro.cpp:974 | `info->library_name     = "Handy";` |
  | mame2003_plus | dff0ba6 | MAME 2003-Plus | src/mame2003/mame2003.c:176 | `info->library_name = "MAME 2003-Plus";` |
  | mednafen_ngp | a50d5ac | Beetle NeoPop | libretro.c:616 | `info->library_name     = MEDNAFEN_CORE_NAME;` |
  | mednafen_pce_fast | 2de1ce1 | Beetle PCE Fast | libretro.c:2610 | `info->library_name     = MEDNAFEN_CORE_NAME;` |
  | mednafen_supergrafx | 9c11dcd | Beetle SuperGrafx | libretro.cpp:1782 | `info->library_name     = MEDNAFEN_CORE_NAME;` |
  | mednafen_vb | d5ae54c | Beetle VB | libretro.cpp:1318 | `info->library_name     = MEDNAFEN_CORE_NAME;` |
  | mesen | 0102910 | Mesen | Libretro/libretro.cpp:1162 | `info->library_name = "Mesen";` |
  | mesen-s | 9e4fdeb | Mesen-S | Libretro/libretro.cpp:749 | `info->library_name = "Mesen-S";` |
  | mgba | 7a12d6d | mGBA | src/platform/libretro/libretro.c:1341 | `info->library_name = projectName;` (macro, CMakeLists.txt) |
  | mupen64plus_next | 15bada8 | Mupen64Plus-Next | libretro/libretro.c:656 | `info->library_name = "Mupen64Plus-Next";` |
  | neocd | b1e04c7 | NeoCD | src/libretro.cpp:84 | `info->library_name = "NeoCD";` |
  | picodrive | 1890c29 | PicoDrive | platform/libretro/libretro.c:690 | `info->library_name = "PicoDrive";` |
  | pokemini | 132111b | PokeMini | libretro/libretro.c:976 | `info->library_name     = "PokeMini";` |
  | prosystem | 8a88014 | ProSystem | core/libretro.c:392 | `info->library_name = "ProSystem";` |
  | snes9x | fae2fea | Snes9x | libretro/libretro.cpp:1081 | `info->library_name = "Snes9x";` |
  | stella | 5d206d7 | Stella | src/os/libretro/libretro.cxx:936 | `info->library_name = stella.getCoreName();` (macro, StellaLIBRETRO.hxx) |
  | vice_x64sc | 76cde0b | VICE x64sc | libretro/libretro-core.c:7884 | `info->library_name     = "VICE " CORE_NAME;` (defines) |
  | virtualjaguar | 428cd88 | Virtual Jaguar | libretro.c:4999 | `info->library_name     = "Virtual Jaguar";` |
  | yabasanshiro | 09ed8e5 | YabaSanshiro | yabause/src/libretro/libretro.c:660 | `info->library_name     = "YabaSanshiro";` |
- 2026-11-09 01:07 CST: `uv run reap-scan cores accept <core>` × 24, each at the scan's head commit (the same 24
  short SHAs as above). `git status`: 24 new `src/reap/data/cores/*.scan.json`, the test, this file. The stored
  files' `library_name`s read back equal to the table. A second `reap-scan cores scan`: `No change.` for all 24,
  exit 0.
- 2026-11-09 01:07 CST: suite 1188 passed, 1 skipped on 3.13 and on `--isolated --python 3.11`; the new test passes.

## Open / blocked
None.
