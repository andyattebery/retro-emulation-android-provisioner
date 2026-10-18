# watermelonds-rc3 final wave: the whole-branch review's fixes, in one commit

## Status: Done
Started: 2026-10-18 00:36 CDT · Updated: 2026-10-18 00:44 CDT
All six items done in one commit on `watermelonds-rc3`; the suite is 756 passed, 1 skipped on 3.13 and 3.11. A
scoped re-review is the controller's next step.

## Goal

The single fix wave after the whole-branch review of `watermelonds-rc3` (head `8ee2c5c`), run as a subagent on that
branch: six items. 1: writing.md's and `watermelonds.py`'s docstring name the screenshot and WFC settings folders
as untracked grants. 2: the docstring's release says 0.8.0.rc3. 3: two reconstructed stamps in tasks 1 and 2 get
their `~`. 4: a test renamed to what it checks. 5: the plan copy carries the run's corrections. 6 (optional): the
WatermelonDS row in scanning.md names two-button chords, if the rc3 source holds. Then the suite on 3.13 and 3.11
(756 passed, 1 skipped expected) and one commit, files by name.

## Decisions

- **Item 6 done:** the reviewer's citations hold in the rc3 clone. `InputConfigDto.kt:46` declares
  `modifierKeyCode` on a key assignment, `:71` writes `TYPE_CHORD` when it is set, and `:51` declares an axis
  assignment. `InputProcessor.kt:45` builds a `KeyChord` from every non-system input whose modifier is set and
  differs from its key. `Input.kt:41` makes the non-system inputs the 12 with `keyCode` -1 (`PAUSE` .. `SCREENSHOT`),
  so chords are exactly the hotkey actions.
- writing.md:237's "neither has a modifier" is left alone. It is outside the brief, and a chord isn't a held
  modifier, so the sentence still holds.
- **Four plan edits beyond the brief's list, each so the copy agrees with itself or with the run:**
  - Task 1 Step 5's test name follows item 4's rename (the old name would be stale).
  - "Not in this plan" loses "dropping the rc2 shapes … (After the run)", which the new After-the-run line
    contradicts.
  - Task 4 Step 3 gains the release-rule row (R-4), which the run notes list among the plan copy's corrections.
    Task 4 made that change (task 4's Decisions, scanning.md:396).
  - Task 2's Files line names `_no_named_key`, which the added rule changes.
- **Task 2 Step 3's `_record` bullet is corrected in place.** Its code becomes the shipped
  `helper.default if helper.default is not None else …` (android.py:541). Adding a separate "is not None" rule
  beside the old `helper.default or …` would contradict it.
- **Counts as the brief gives them:** 744, 751, 756, 756. Task 1's and Task 2's Step 1/5 test listings still show
  the plan's original tests (5 and 4); the extra tests came from the review fix rounds, which the plan's steps
  don't list.
- This file is added to the commit by name, as each task's file was. The brief's list didn't name one.

## Progress

- 2026-10-18 00:40 CDT: 1: writing.md:174's clause names the "DLDI SD card, shader, screenshot and WFC settings
  folders", with the labels the rc3 strings give them (`values/strings.xml:1163`, `:1168`). Both keys are
  `StoragePickerPreference`s in the rc3 source (`pref_general.xml:57`, `pref_internal_firmware_settings.xml:62`).
  The `watermelonds.py` docstring names "the screenshot folder, the WFC settings folder" after the shader root, and
  its wfcsettings.bin clause is unchanged. 2: the docstring says `0.8.0.rc3`, as scanning.md:396 does. 3: the two
  stamps are `~2026-10-17 23:12 CDT` (task 1:50, commit 23:11:52) and `~2026-10-17 23:26 CDT` (task 2:50, commit
  23:26:15). 4: the test is renamed. `uv run pytest -q tests/test_scan_android.py -k string_set`: 3 passed, and the
  renamed test is among them. 6: scanning.md:473 has the brief's clause (Decisions).
- 2026-10-18 00:43 CDT: 5: plan copy edited in place, no box ticked. Changes: Task 1 Step 7 has the default guard;
  Steps 10/5/8/4 have the counts 744/751/756/756; Task 2 Step 3 has P-1, P-2 and the three review rules; Task 3
  Step 1 has R-3's anchor and R-1's fixture, and R-2's two string clauses and assertion are gone; Task 3 Step 2 has
  P-4; Task 3 Step 4 has P-3; Task 4 Step 1 has `Changed (3)` with the version line; Task 4 Step 3 has the accept's
  date. After the run keeps the screen shape. The checks behind them: `bios()` reads the screen shape first
  (android.py:868), `BiosPick.key` has no default (:162), and the `MultiSelectListPreference` default guard is at
  android.py:414–415. The helper rules are at :537, :541 and :548, and `_no_named_key` reads `_HELPER_CALL` at
  :567. Task 4's real `Changed (3)` output is in its task file. Plus the four edits in Decisions.
- 2026-10-18 00:44 CDT: `uv run pytest -q` 756 passed, 1 skipped (3.13.16); `uv run --isolated --python 3.11
  pytest -q` 756 passed, 1 skipped (3.11.17). No test reads `plans/`, so the plan edits made after the run don't
  affect it.
- 2026-10-18 00:44 CDT: committed on `watermelonds-rc3` with the brief's message, files by name.

## Open / blocked

- None.
