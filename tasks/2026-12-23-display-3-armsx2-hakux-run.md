# Display plan 3, ARMSX2 and hakuX: the run

## Status: Done
Started: 2026-12-23 12:21 CST · Updated: 2026-12-24 02:16 CST
Built and reviewed at `522dba5`: 15 of hakuX's settings and 50 of ARMSX2's have their label and their place in the app, all 261
settings ARMSX2 keeps in one value are recorded, and both apps have a 1x size. The merge into `main` is the orchestration
session's.

## Goal

Run `plans/2026-12-23-display-3-armsx2-hakux.md` on this branch, `claude/nice-vaughan-4d550f`. Done is both scanners reading
what the plan says, both stored scans written by them, both suites green, the leftovers in the backlog, and the branch ready
to be merged.

## Decisions

- **The merge of `main` into this branch has the user's yes.** They were asked "Approve display plan 3, which starts by
  merging main into its branch once plan 2 is in?", with the branch named, and answered "Approve" (2026-12-23). The merge of
  this branch into `main` at the end isn't covered by it, and is the orchestration session's.
- **It runs with subagents on Opus, one a task, with a review after each,** as told to the user before they approved.
- **It starts on the orchestration session's message "build now",** not on my own look at `main`. That session does the
  merges into `main`, in the order the user had it set (`tasks/2026-12-22-gc-ps2-rp5.md` on `main`, "Merge order": this
  branch is step 7). `main` isn't merged in before then. Plan 2 is in; the removal of about 300 tests goes in between, so that
  this is built once, on the smaller suite. On the message, check the plan's gate too:
  `test_the_apps_whose_scanner_reads_a_1x_size` is in `tests/test_builtin_data.py`.

**Rulings made during the run,** by the session that ran it, each with what it costs if wrong. Where a later one replaced an
earlier, only the later is here.

- **What a reader can't follow stops the scan, for each gap found while building,** rather than being left as a note: the plan
  promises it, and each would have stored a wrong or missing fact without a word. If wrong: a scan stops where it needn't.
- **A setting that hakuX's screen, or ARMSX2's Renderer tab, so much as mentions has a row,** or is named in `LEFT`. It took
  the place of a pattern for each way a setting can be changed. If wrong: a mention that sets nothing stops the scan.
- **A row stands straight in its section or list, with no `return` above it;** ARMSX2's 13 that wait for another setting are
  listed (`SOMETIMES`). My first rule read Kotlin's conditions, and grew over three rounds; the last review showed the simpler
  one, which hakuX's reader had already, stops more. If wrong: a new row behind a setting stops the scan until it's listed, a
  `return` in a handler above a row is a false alarm, and what a listed row waits for isn't checked again.
- **An argument a reader doesn't know stops the scan,** on a row, a section, a switch, a choice or a heading. If wrong: so does
  a decorative one.
- **A list entry clears its stop and never drops a key** (`LEFT`, `NO_VALUES`, `SOMETIMES`, `NOT_SECRET`). If wrong: a listed row
  hides a change in it.
- **ARMSX2's own list of what its bug reports leave out is read,** so that a new secret under any name stops the scan. If
  wrong: a private name that isn't a secret stops it too, as two microphones' names would have.
- **A function both of the tab's files declare is the calling file's own,** as Kotlin has it. If wrong: a row is read under the
  wrong section.
- **What stays a limit is written in the plan** ("What the two readers leave"), each tried on the real source. If wrong: a key
  has no label, or its place lacks a heading.
- **Each 1x size names every setting it depends on** (`FRAME_AT`), those that touch only some games too; hakuX's shape pins its
  two numbers, and its height the lines most games' 480 comes from. If wrong: a default that matters to few games stops the
  scan when it changes.
- **`_SECRET_LIKE` repeats Flycast's pattern,** since each scanner keeps its own names. If wrong: one line moves.
- **Tests that never alone noticed a planted fault go:** five before the run, eighteen after the last review. If wrong: they
  are in git.
- **The reviews' points became two tasks of the plan** (6 and 7), so that the last review read what would be merged. If wrong:
  one more implementer's time.
- **`fill_default` is fixed here,** though it's melonDS's: one line, and display plan 4 may need it. If wrong: nothing, both
  scans read the same.
- **hakuX's whole scan reads back to v1.2.0,** not v1.1.0 as the plan first said: a line older than this plan stops it.
- **The last re-review's small points wait in the backlog,** not in another round: none stores a wrong fact for the apps as
  they are, and seven branches were waiting for this one. If wrong: a later release meets one first.

## Progress

- 2026-12-23 12:21 CST: approved. `main` is at `9df816e`: plan 1 is in, plan 2 isn't. This branch is at `e7f604a`.
- 2026-12-23 12:27 CST: the start moved from my own watch of `main` to the orchestration session's message; the watch is stopped.
- 2026-12-23 20:52 CST: plan 2 is in `main` (`8ec8798`). The whole plan replayed on it in a scratch clone, all five tasks as
  written: 2400 passed, 1 skipped, on 3.11 and 3.14, and `--reviewed` reproduces both scans. This branch is untouched.
- 2026-12-23 21:07 CST: "build now" from the orchestration session. `main` (`5345e6a`) merged in as `aa92ad5`, on the user's "Approve"; one
  conflict, in the backlog, both sides kept, and nothing either side removed came back. 1938 passed, 1 skipped, on 3.14 and
  3.11.
- 2026-12-23 21:07 CST: the plan's blocks fitted to that. Five test edits sat against tests the removal took out. My own new tests measured as
  the removal measured the suite's: 201 faults planted in the new code, 172 noticed, and the same 172 without five of
  them, which are out. The plan replayed from its text on a fresh clone: 1940, 1949, 1984, 2037 and 2040 passed after each
  task, the last on both Pythons, and `--reviewed` reproduces both scans.
- ~2026-12-23 21:11 CST: Task 1, `menu_path` and the docs (`8df839d`). 1940 passed.
- ~2026-12-23 21:29 to 22:09 CST: Task 2, the Kotlin readers (`ae7cd10`), and three fix rounds for shapes they passed over in
  silence (`06124ac`). 1949 passed.
- ~2026-12-23 22:29 to 22:51 CST: Task 3, hakuX's settings screen (`90c6913`), and two rounds (`59ef9f6`). The review checked all
  15 stored keys against the source. 1992 passed.
- ~2026-12-23 23:14 to 2026-12-24 00:02 CST: Task 4, ARMSX2's settings and its Renderer tab (`31fa4d2`), and two rounds
  (`4c83ea7`). The review checked all 261 stored lines without the reader's code. 2067 passed.
- ~2026-12-24 00:30 CST: Task 5, the 1x sizes, 640x480 and 640x448 (`61641d9`). Every one of the 27 lines they rest on stops the
  scan when it goes. 2070 passed.
- ~2026-12-24 00:54 CST: Task 6, the small points of the five reviews (`123df82`). 2080 passed.
- 2026-12-24 01:30 CST: the review of the whole branch: no stored fact wrong; ready with fixes. Its three important findings:
  the documented way to clear a stop often didn't, the rule on where a row may stand was more complicated than it had to be,
  and hakuX's reader let by an argument it didn't know.
- 2026-12-24 02:16 CST: Task 7, those fixes (`b6fa63c`, `8ea032b`, `522dba5`), and a re-review of them: every finding addressed, and
  nothing it broke that matters today. 2058 passed, 1 skipped, on 3.14 and 3.11, and both reviewed scans reproduce. `main` has gained only the orchestration session's record since it was merged in here.

## ARMSX2's next release

Its `master` at `6ce63fa` (2026-12-23) has the settings redesigned. The scan stops there, as it should; no fact is taken
wrongly on the way. What it will ask for, tried in memory with the scanner as it is here:

- **To teach, in `src/reap/scan/apps/armsx2settings.py`:** the settings' title, "All Settings" now and written another way; the
  list of tabs, which takes arguments and is filtered; a third map of English texts, `PAUSE_EN`.
- **Then nine stops, which entries in its lists clear,** with all 261 settings kept and 44 labelled:
  - `renderer`'s row, Graphics API, one of the four display plan 4 uses: it saves through a function beside it, after asking about
    a restart. In `LEFT` it keeps its label and loses its values, so this one is better taught;
  - the upscaler and CAS as one row that sets both: `upscaler`'s values, and `casMode` with no row;
  - three new parts: `ConfirmOverlay`, `SpeedOutputRows` (GS multi-threading has moved there) and `ShaderPresetPicker`;
  - a row that waits for another setting, `hwRov`: `SOMETIMES`;
  - `shaderChainPreset` and `customDriverId`, set with no row.
- **The 1x size reads the same there.**

## What the last re-review left

Small, each tried on the apps' real sources, none about a fact stored today. Lines are those of `8ea032b`, in
`src/reap/scan/apps/`:

1. **`armsx2settings.py:308`:** a row in `LEFT` that names one setting and changes another gives the named one its label. Fix: take
   a listed row that copies something, and not the setting it names, as one for something else.
2. **`hakux.py:230` and `:226`:** once a wrapper round the list is in `PARTS`, a bare `Text` in the list no longer stops the scan
   as a possible heading, so rows after it could get the heading before it. Fix: count as a row's only a part with no row in it.
3. **`hakux.py:257`:** a title given by its place is read, and then refused as an argument nobody knows. Fix:
   `call.others(ARGUMENTS, 1)`.
4. **`hakux.py:230`:** a `ListItem` that isn't `clickable` stops as a possible heading, and its title in `LEFT` doesn't clear it.
5. **`armsx2settings.py:239`:** `listOf(…) - hidden` after the list of tabs goes by; the pattern has `.`, `?` and `+`, and no `-`.
6. **`hakux.py:317`:** no test holds the exact form of the row that opens a choice. The case with `openScale` in
   `tests/test_scan_hakux.py` would, written `clickable(enabled = hd) { scaleDialog = true }`.

Beside them: a part in hakuX's `LEFT` that is given `prefs` and holds the whole list would go by, a contrived shape; a name in
`SECRETS` that the scan doesn't record stops with a message that isn't true (`armsx2settings.py:125`); and `armsx2.py`'s `beyond`
names `SEVERAL`'s two settings by hand.

## Open / blocked

Nothing waits here. The leftovers are in `tasks/backlog.md`, dated 2026-12-24.
