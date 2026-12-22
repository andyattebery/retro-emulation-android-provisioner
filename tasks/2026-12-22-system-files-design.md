# S1: the system-files design view (worker thread of the gc-ps2-rp5 goal)

## Status: Blocked
Started: ~2026-12-22 12:58 CST · Updated: 2026-12-22 13:40 CST
The design is approved. The plan isn't started: it waits for three merges, and for the orchestrator to say so.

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
- **Nothing is pointed** (after the cross-check). The first version wrote ARMSX2's `[Folders] Bios`; ARMSX2 rewrites it at every
  start. No app in the goal has a usable key that names one system's folder, so the way went.
- **ARMSX2 is an instruction and nothing else.** Its setup demands a picked folder and copies from it, so a copy by reap would
  save the user no step. reap reads the app's BIOS folder to see that it's done.
- **Flycast is a copy, not a pick.** Its one folder serves Dreamcast and NAOMI, and adb can write it. A pick is two trips
  through its menus. The risk is that the folder also holds saves, so reap never makes it: a folder adb creates in `Android/data`
  may be one the app can't write, which nobody has checked (check 48).
- **`range` is on the mapping's needed file, not on the scan's `holds`,** so there is no `format` bump.
- **RetroArch is copied into.** One system folder serves every core. A `system_directory` in the per-folder
  override was considered and dropped: RetroArch doesn't apply that override to a game in a subfolder.
- **The mapping holds the new facts, not the stored scan,** so nothing is re-accepted and no `format` is bumped.
- **The first version was written without the four app designs,** as the brief had it. The revision reads them at `e983875`
  (ARMSX2), `7b37dce` (Dolphin), `cd65be0` (Flycast) and `2e020a6` (hakuX), and P2's map at `752d881`.
- **Approved** (relayed by the orchestrator: the user answered "Approve as recommended" on 2026-12-22). Decisions 1, 2 and 4 to
  8 take their recommended answers. Decision 3 asks what copy-library calls its subfolders, which the user hasn't said: go
  with ES-DE's names (`ps2`) and keep it a one-line change.

## Progress

- ~2026-12-22 13:03 CST: the docs, the backlog's lines, the stored scans and the settings code read. The app quit once
  during this; nothing was lost.
- ~2026-12-22 13:08 CST: first case set, from info and docs.
- ~2026-12-22 13:12 CST: corrected against 12 cores' source.
- 2026-12-22 13:14 CST: design view written and read through against the code and the case set; three backlog lines added.
- 2026-12-22 13:32 CST: revised after the cross-check. ARMSX2's setup and BIOS search, Flycast's lookup and folder creation, and
  Dolphin's folder creation (`UICommon.cpp:279-282`, called from `MainAndroid.cpp:517`) read in source at the apps' releases. The
  mapping samples parse as YAML. Nothing was run on a device.
- 2026-12-22 13:40 CST: approval recorded. Nothing else done.

## For the merge

The sentences this thread wants in shared docs, for the orchestrator to write:

- **`docs/spec.md`, Status:** drop "placing system files (`folders.bios` is declared, but no `bios` or `firmware` place is
  written yet)" from what isn't built. Add: "System files are placed: copied into RetroArch's, Flycast's and Dolphin's
  folders, listed as a pick for WatermelonDS, melonDS and ARMSX2, and named for DuckStation; a `firmware` place is still never
  written."

## Review

- **Naming:** `folders.system_files`, the mapping block `system_files` and the module `system_files.py` share the user's
  term. The places keep the purpose `bios`; renaming that would re-accept every stored scan.
- **Structure:** the research file has the facts, the design has the choices, and neither repeats the other's tables.
- **Leftovers:** in `tasks/backlog.md`, dated 2026-12-22. The `string_set` question stays on its own line there.
- **Goal:** every part of the brief has a section, and each of the cross-check's four points and four rulings is taken in.

## Open / blocked

- **Don't start the plan until the orchestrator says these are merged,** in this order: Dolphin's settings-step changes (I5,
  branch `dolphin-step`), then Flycast's stage 2. Task 1 also needs ARMSX2's stored scan and mapping in `main`, and Task 3
  Flycast's and Dolphin's.
- I5's brief includes the two things this design needs: a function beside `scoped._runs` giving an app's enabled systems with
  their folders under a root passed in, and a first-run wait that takes the paths to wait for. Check both in the merged code
  before planning.
- Decision 3's fact, copy-library's subfolder names: the orchestrator passes it on when the user gives it.
