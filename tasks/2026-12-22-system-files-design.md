# S1: system files, designed and built (worker thread of the gc-ps2-rp5 goal)

## Status: Done
Started: ~2026-12-22 12:58 CST · Updated: 2026-12-22 21:24 CST
Built and reviewed on `claude/system-files-design-9f558c` at `a349e41`, ready to merge (2145 passed, 1 skipped, on 3.13 and 3.11). Nothing was run on a
device: checks 46 to 51 wait for the RP5 run.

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
- **`main` merged a third time,** at `f5c8390` (`e59a08d`), with Flycast's two stages, between Tasks 3 and 4. Same words of the user's.
- **What the build changed from the design** is in the plan, "Where this plan differs from the design", 1 to 18. The ones a person meets:
  a DS or DSi folder is asked for once its set is complete, since both apps check for every file; where the stored scan lists the
  files an app looks for, only those are copied, since Dolphin and Flycast keep saves in the same folders; MAME 2003-Plus's sets
  aren't copied but named with their ROM folder (`only_beside_rom`, a new field); DuckStation takes three BIOS sizes, not one; and
  every file of yours that isn't used is said.
- **`--move-files` never takes a folder you picked in an app along.** Not in the design: a review moved a picked DSi set with it. The same
  work closed an older hole, a move into a parent folder.
- **The plan's second place to open an app was dropped** for the design's one, before anything is written or moved.
- **Every review was given the code to break, not to read:** random layouts against an oracle, and each device call refused or lost in
  turn. That is where most findings came from; the fake device's exact case hid some until late, so it can now ignore case.

### Rulings made while building, with what each costs if it's wrong

What a person sees:

1. A second, different file of yours for one place gets a note on every run while the two differ. *A standing note.*
2. A copy's size is checked before it gets its name, and nothing is written over by `mv`. *One more command for each file.*
3. A file that got to its place between `plan` and `apply` counts as a failed copy, the same or not. *An odd failure line, rarely.*
4. Only the systems you've enabled refuse a file for its size. *A wrong file can be copied, and gets "Delete it" once its system is on.*
5. Where the stored scan lists what an app looks for (`holds`), only that is copied; a `.zip` in it stands for the `.7z`. *A file the scan misses is
   left out, with a note.*
6. `only_beside_rom`, a new field, for MAME 2003-Plus alone (`src/fileio.c:215-259` at `60b0504c`). *A field for one core.*
7. A DS or DSi folder is asked for only when complete, by exact names. *No early pick; if the apps don't mind case, a needless warning (check 50).*
8. An app is opened once, before anything is written or moved, for files and folders alike, and only for a folder at its default. *The full 30
   seconds when a folder never comes; a folder a key names waits for you.*
9. `--move-files` never moves from a folder with one in it that you picked in an app reap reads the grants of. *A move refused, with a note, for an old
   grant.*
10. A picked folder that is the very one left does move, when its app follows to the same new folder. *A DS set kept right among RetroArch's saves
    would move with them.*
11. Folders are compared without case, and `/sdcard` is internal storage, in `moving.py`. *None known; a system's folder name still counts case.*
12. NAOMI's BIOS counts in any folder picked in Flycast. *A grant that outlasts Flycast's list hides the warning.*
13. Files in no system's folder get one note for the run. *A note for someone who keeps other things in `BIOS`.*
14. When `system_directory` is your own folder for a system whose core has a folder of its own, a note says to move the files. *You move them.*

Left as they are, each in the backlog or the plan's "Known limits": one name wanted at two sizes; an empty NAOMI set beside the games; a game's own
deeper folder; picks in apps set by hand, outside the config or kept in keys; a key's files moving though its settings file never came
(older than this plan); a wrong reason when a close is refused before a move (older).

How the work was run: the plan's later tasks were written again after each task from a scratch build, so its diffs always applied; findings that
touched the next task's code went into that task and had its review; after the last review one more round of five one-line fixes was
made, checked by this thread and not by another reviewer.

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
- 2026-12-22 15:59 CST: the go. Built task by task with a subagent for each and a review after each, the plan's later tasks written again on
  what was built. Commits: Task 1 `c1c426e`; 2 `3d3deb5`, `508798c`; 3 `ed76698`, `a870b26`; 4 `6405fb4`, `a5a8246`; 5 `9751865`, `b9f6023`; 6 `81d95ee`,
  `0b7891b`, `4281977`; 7 `49c84a3`, `f4900cb`, `0a1ec1d`; 8 `67b090c`, `c9b00d3`, `cc90cc8`; 9 `c01b1f3`.
- 2026-12-22 21:06 CST: the whole-branch review's and Task 9's findings fixed (`f5ba8eb`, `4ccf0d6`, `60b287b`, `c87c00b`).
- 2026-12-22 21:24 CST: the last five small points fixed (`a349e41`). Read and checked here: both suites, about 2,360 random whole runs with up to nine
  apps, 1,080 layouts whose every note is predicted, and `plan`, `apply`, `plan` on a made-up RP5.

## For the merge

The sentences this thread wants in shared docs, for the orchestrator to write:

- **`docs/spec.md`, Status:** drop "placing system files (`folders.bios` is declared, but no `bios` or `firmware` place is
  written yet)" from what isn't built. Add, after `reap apply --move-files`: "System files are placed: copied into
  RetroArch's, Dolphin's and Flycast's folders, asked for as a pick for WatermelonDS, melonDS and ARMSX2, and named for
  DuckStation, with a warning for a system that can't work without one."

## Review

- **Naming:** `folders.system_files`, the mapping's `system_files` block, and the modules `system_files.py` (what each app gets) and `copying.py` (`apply`'s
  copies). The places keep the purpose `bios`; renaming that would re-accept every stored scan.
- **Structure:** the research file has the facts, the design the choices, the plan what was built and where it differs.
- **Leftovers:** in `tasks/backlog.md`, dated 2026-12-22, each "system-files".
- **Goal:** each of the seven apps gets its files by the way it allows, and `plan` says what's missing and why a file isn't used.

## Open / blocked

- Device checks 46 to 51, in the RP5 run. 46 and 47 first: copying rests on them.
