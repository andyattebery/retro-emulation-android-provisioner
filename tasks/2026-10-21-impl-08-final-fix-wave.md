# impl-08 final fix wave: the whole-branch review's items

## Status: Done
Started: 2026-10-21 11:24 CDT · Updated: 2026-10-21 11:42 CDT
Every item fixed, docs and backlog updated; 1071 passed, 1 skipped on 3.13 and 3.11; committed.

## Goal

Fix every item the whole-branch review of `impl-08-settings-step` found (Important 1-3, Minor 1-8, L73,
L130c), each code item test-first, then commit code+tests and docs+backlog on the branch.

## Decisions

- **The probe is `tests/fakes.py`'s, not each bench's.** `FakeDevice` answers `true` with nothing
  after every handler, so a test that loses the device gives `true` a raising handler. A handler in
  `nova_device` couldn't be overridden: `on` sorts by prefix length, stably, so the first handler for
  the same prefix wins.
- **A failed controller mode probes too.** Refused: the mode's outcome fails and the apps go on. Lost:
  the mode fails and every app is `NOT_ATTEMPTED`, returned rather than raised, as the apps do.
- **Key-move folders are made before the close,** after the "doesn't exist yet" check, so a refused
  `mkdir` fails the file without closing the app. `KeyChange.folder` carries the folder (set only by
  `places._by`'s key mover), mirroring `Instruction.folder`.
- **The first-run launch is marked done before it runs,** so a refused `monkey` fails one file and
  isn't retried for each of the app's files.
- **Minor 1 applies to "no controller facts" too.** Without facts the modifier is Unencodable, so
  RetroArch's 7 per-hotkey notes become one (`test_binds_without_controller_facts_are_one_note` updated).
  No hotkey was written in that case before either.
- **Important 2 does not mention `data_folder` in the first-run note.** With `data_folder` set, the data
  place's move gives the pick instruction and the "waits for the pick" branch comes first, so the
  first-run branch only sees a set `data_folder` when the move gave no instruction: in the shipped data,
  only when the picker refuses that folder, where naming it as the folder to pick would contradict the
  refusal note. `first_run` absent or `tap` says "tap through its setup".
- **Minor 5's message carries `Located.found`.** `_search` sets it for `both`, and a place inside
  another carries it like `note` and `looked`. "its data folder" when the data place is the one in two
  places, else "its folder"; "two" for two folders, else the count.
- **Minor 6's shared helpers are public:** `places.join_and` and `places.data_place`.
- **Minor 1 doesn't apply under `hotkeys.modifier: none`** (found in the read of the diff): there an
  action on its button alone is what you asked for, so an unwritable `none` keeps the old per-setting note
  and the actions are written. Covered by
  `test_under_modifier_none_an_unwritable_modifier_keeps_the_hotkeys`, written after the change (not
  RED-first).

## Progress

- 2026-10-21 11:29 CDT: read `settings/{step,places,wanted,controller,encoders,files}.py`,
  `install/apply.py`, `cores/step.py`, `device/adb.py`, the settings tests, `tests/fakes.py`,
  `docs/topics/writing.md`, spec.md Status, architecture.md Steps, the backlog's impl-08 lines.
- ~2026-10-21 11:31 CDT (between the 11:29 and 11:36 stamps): RED. 13 new or changed tests fail on the old code (focused run: 13 failed,
  95 passed); two new tests pass already by design (a fresh PPSSPP with `data_folder` lists the pick;
  a lost device in the recompute).
- 2026-10-21 11:36 CDT: GREEN. Focused 108 passed; full suite on 3.13 1070 passed, 1 skipped.
- 2026-10-21 11:42 CDT: docs (writing.md: order sentence, file route step 2, `saved: false` "notes",
  "a wanted emulator", the fresh first-run note, the `key` row, the modifier bullet, Errors; spec.md:
  Status rewrap, feature 14's folders line) and backlog (Task 6 line, two parked lines, one new; the
  `_text`, PPSSPP-version and recompute-coverage lines removed). Read the whole diff; the `none` exception
  above came from it. Full suite: 1071 passed, 1 skipped on 3.13 and on 3.11 (`--isolated`).

## Open

- Nothing in this wave. Its leftovers are in `tasks/backlog.md`: the Task 6 line (waits on the user) and
  the three parked lines added under "Anyone, when passing".
