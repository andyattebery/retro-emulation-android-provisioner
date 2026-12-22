# S1: the system-files design view (worker thread of the gc-ps2-rp5 goal)

## Status: Blocked
Started: ~2026-12-22 12:58 CST · Updated: 2026-12-22 15:57 CST
The design is approved and the implementation plan is written and pre-flighted (`plans/2026-12-22-system-files.md`). Nothing is built: the build
waits for the orchestrator's word.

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
- **Decision 3's fact:** copy-library names its BIOS folders by system id (`tasks/2026-12-22-copy-library-facts.md` on
  `claude/copy-library-facts-4eea1a`), so reap does. `scoped._system_folders` is called with a table of ids to themselves.
- **`main` merged into this branch twice,** at `4ea363f` and `22d189e`. The user, 2026-12-22, asked "May worker threads merge main into
  their own branches whenever they need to?": "Yes, they may". Checked in the orchestration session's transcript.
- **The plan was built in a scratch clone first, and its diffs are that build's.** Other threads' plans carry their code the same
  way. It isn't in this repo.
- **Needs are judged after every system's copies are known.** Neo Geo's `neogeo.zip` can come with FinalBurn Neo's folder.
- **Every system-files place is located on each run, needed or not.** Leaving that out let `--move-files` move an app's
  system files, which the old code refused.
- **Dropped while building:** a rule for finding reap's own `.reap-tmp` files (nothing needs it), comparing sizes before bytes
  (`cmp` does both), and changes to `AppContext` and `_reads` (a place is located with its own folder put in for the moment, as
  the ROM folders are).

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
- 2026-12-22 14:51 CST: `main` merged in (`a508333`), one conflict, in the backlog. Both suites passed.
- ~2026-12-22 15:05 CST: built in the scratch clone, five tasks, tests first. The module's shell commands were also run in a real shell on
  files with awkward names.
- ~2026-12-22 15:14 CST: first pre-flight. A subagent applied the plan from its text: every diff and count was right. Its review
  reproduced eight groups of bugs, `--move-files` moving system files and a folder made in a card's `Android/data` the worst.
  All fixed, each with a test but the rarest (a line break in a file name).
- 2026-12-22 15:43 CST: `main` merged again (`d92807e`), with ARMSX2 and Dolphin in it, so their blocks no longer wait. The plan written again.
- ~2026-12-22 15:47 CST: second pre-flight, by the same subagent. Every diff and count was right again. In about 8,800 random layouts
  no file was overwritten and no failed copy went unreported. It reproduced one bug worth fixing (a wrong-size file from one system took the place of another's good one) and
  seven small ones. Five are fixed, each with a test: the bug, a core that looks in your own folder being given a file
  twice, two notes for one pair of files, and `apply` using a file the plan didn't list or failing one already in place.
  The other three are the plan's known limits.
- 2026-12-22 15:57 CST: checked after the fixes, all in the scratch clone. The build: 1667 passed, 1 skipped on both Pythons; 42 of 42
  mutations caught; 450 more random layouts clean. The plan's diffs, applied from its text in a fresh clone, give the build's
  `src`, `docs` and `tests` after every task. No subagent has reviewed the last fixes.
- 2026-12-22 15:57 CST: Task 8 tried on Flycast's real scan and mapping (its branch at `633f0ab`, merged in the scratch clone only): 1 failure before
  the block, then 1786 passed, 1 skipped on both Pythons. Nothing was run on a device.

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

- **The build waits for the orchestrator's word.** Tasks 1 to 4 don't meet Flycast's stage 2; Task 5 edits `_write_files` beside it.
- Task 8 waits for Flycast's stored scan and mapping in `main`.
- What the pre-flights found and the plan leaves as it is: its "Known limits", and lines in `tasks/backlog.md`.
- Device checks 46 to 51 wait for the RP5 run.
