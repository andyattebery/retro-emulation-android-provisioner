# Private apps, pieces 1 and 2: the run

## Status: Done
Started: 2026-12-25 18:14 CST · Updated: 2026-12-25 20:18 CST
Both pieces are built, reviewed and fixed on this branch, which holds `main` as of `a93f3cf`: ARMSX2 at 3.0.6, 2988 passed and 1
skipped on both Pythons, four stored scans reproduced. Not merged into `main`. No device has shown either piece
(`docs/topics/devices.md`, checks 20, 42 and 65).

## Goal
Plan and build pieces 1 and 2 of the approved design (`plans/2026-12-25-private-apps-route-design.md`): what an app's buttons
start as, and reading back a copy an app keeps of its settings. The orchestration session asked for it on 2026-12-25, after
merging the design into `main` (`e258660`). The plan is `plans/2026-12-25-private-apps-pieces-1-2.md`.

## Decisions
- **`main` brought into this branch as a fast-forward** (`6414f19`), on the orchestration session's word and the user's
  standing one in the run's record: workers may merge `main` into their own branches ("Yes, they may",
  `tasks/2026-12-22-gc-ps2-rp5.md:181`).
- **Four differences from the approved design,** each in the plan's own section with its reason: a copy with a plain
  location uses `at`; piece 2 adds only the facts something reads now; "which file is this install's own" moves to piece
  3a; a by-hand layout line names every slot.
- **The plan carries the code of the schema, the step and the format handler, and a specification for the three
  scanners** (the places, keys, defaults and pins each must produce, and its scanner problems), not their code: a scanner
  is written against its own readers, which its implementer reads.

- **A settings copy that shows another value makes a line repeat only for a value of yours** (the pre-flight's M7). The
  design's table repeats it whoever set the value; a built-in value would then ask on every run of someone who changed
  that setting in the app on purpose, against what the user has said about settings tuned on the device. Cheap to turn
  the other way: one condition in `_read_back`.
- **The by-hand layout line keeps the `= ` form and each app's old `where`** (I2), so ARMSX2's and hakuX's texts are the ones
  devices have on record and nothing is listed again.
- **A model with no controller facts still gets the layout line** (I3): it is in positions, which need no facts.

## Progress
- 2026-12-25 18:14 CST: `main` merged in (fast-forward). Read as they are now: `appdata/scan.py`, `appdata/mapping.py` (Binds, Mapping,
  check_mapping), `settings/wanted.py`, `settings/raw.py`, `settings/step.py` (how a step for you is kept, listed and
  asked), `settings/files.py` (Reads), `settings/formats.py` (Document), `scan/compare.py`, `commands/by_hand.py`; the three
  apps' default maps in their sources. The source caches copied into this worktree's `var/sources`. Plan written.

- 2026-12-25 18:35 CST: the pre-flight is in (`/private/tmp/claude-501/s/667160995358/scratchpad/research/preflight.md`; 1 critical, 9
  important, 12 minor). Baseline 2651 passed, 1 skipped on both Pythons; the plan's code as written, 11 failed (changed
  texts and lists the plan hadn't all named); with its fixes, 2678 passed. Folded into the plan:

  | # | finding | what became of it |
  |---|---|---|
  | C1 | the JSON handler had no `format`, and two imports were missing | fixed in the plan's code |
  | I1 | a test asserts every handled format is a line format | the assertion excepts `json` |
  | I2 | the new layout text would re-list a line the RP5 has on record | the `= ` form and the old `where` are kept: same text |
  | I3 | with no controller facts four apps would lose their layout line | the by-hand branch comes first; listed, never the default |
  | I4 | a layout of yours beaten by a raw key got no note | the note every beaten setting gets |
  | I5 | `input_reset` is an alias, `@string/reset` | followed, with a test |
  | I6 | scanner tests and docstrings the plan didn't name | named in each task |
  | I7 | nothing pinned where the DS apps' binds file is | three pins in the repository class |
  | I8 | "copy" already has a sense in the docs | "settings copy" |
  | I9 | doc sentences the change makes false | listed in Tasks 1.1 and 2.1 |
  | M1 | `Reads.copy` could demote another file's problem | it takes only its own file's |
  | M2 | a bool read as "true" beside "on" | shown as on or off |
  | M3 | an object at a key read as the default | as no copy |
  | M4 | a raw key with no label isn't read back | said in the docs |
  | M5 | a by-hand block's file counted as written | one condition in `scoped._written` |
  | M6 | a data folder moved back leaves its old copy | one sentence in the docs |
  | M7 | a built-in value would ask on every run | repeats only for a value of yours (above) |
  | M8 | the pins stopped short of the writer | one more pin |
  | M9 | reader notes for the two scanners | in Tasks 1.4 and 1.5 |
  | M10 | a slot with several keys named one label | all, joined |
  | M11 | a backlog line this plan closes | removed in Task 2.6 |
  | M12 | a check that can't fire | dropped |

- 2026-12-25 18:43 CST: Tasks 1.1 to 1.3 done: the docs for piece 1, `binds` with `route: by_hand` (schema, checks, the one layout line), and
  ARMSX2's block in place of its `controls.layout` line. On the RP5's facts under `xbox` ARMSX2 has no layout line, on the
  Thor's it has the old text; the old text on record lists nothing. 2674 passed, 1 skipped on 3.13 and 3.11. The docs already
  describe hakuX's and the DS apps' binds files, which Tasks 1.4 and 1.5 build.

- 2026-12-25 18:50 CST: Task 1.4 done: hakuX's scanner reads `controllers.json`: a place, a key for each of the 20 inputs with the
  controller screen's label, and nine defaults. v1.3.0 is still the newest release, so `accept` made the stored scan: 35
  keys in 4 places before, 55 in 5 now, and `scan hakux --reviewed` reproduces it. Its block replaces the `controls.layout`
  line: nothing listed on the Nova's facts under `xbox` or the Thor's under `nintendo`, the old text on each otherwise.
  Beyond the plan's scanner problems, it also stops when `defaults` returns anything but the one map (a second `return`,
  something added to it), and when a line saying a pad with no saved map gets that map has changed. One docs sentence
  corrected: the left stick has no stored default because it is an axis, not because it depends on the pad. 2700 passed,
  1 skipped on 3.13 and 3.11.

- 2026-12-25 19:02 CST: Task 1.5 done, for both DS apps: the family's scanner reads `controller_config.json`: a place, and a key for each input with
  the key mapping screen's label and the binds it starts with. 2.0.1 and 0.8.1 are still the newest releases, so `accept` made
  both stored scans: melonDS 60 keys in 7 places before, 81 in 8 now; WatermelonDS 151 in 10, 176 in 11; `scan --reviewed`
  reproduces both, and hakuX's. Each block replaces its `controls.layout` line: listed on the Nova's facts under `xbox` and the
  Thor's under `nintendo`, with "after Clear", and not on the other two. Beyond the plan's pins and scanner problems, the scan
  stops when any line of the block that reads the file changes, when the class wired in as the default factory does, when the
  factory does more than return its list, when an input left out of it no longer starts unbound, or when the screen takes its
  labels elsewhere. `shown` and `shown_text` moved from hakuX's scanner to `reap.scan.apps.android`, which both use. A triage
  row for scanner problems about a binds file is in the docs; the backlog line on Clear is gone. 2742 passed, 1 skipped on
  3.13 and 3.11.

- 2026-12-25 19:11 CST: Tasks 2.1 to 2.3 done: the docs for piece 2 (writing.md has "Reading a setting back"), a settings copy in the stored scan
  (`keys_from: carried`, `carries`, `written`, `written_copies`), and a `json` format handler that only reads. No shipped data
  changed, and every shipped stored scan loads as it was. One change to the plan's code: the handler's `keys` lists an empty
  object too, since with the plan's `leaves` an empty object at a key would read as the key's default, not as no one value.
  The docs already describe ARMSX2's settings copy and the step reading it back, which Tasks 2.4 and 2.5 build. 2763
  passed, 1 skipped on 3.13 and 3.11.

- 2026-12-25 19:16 CST: Task 2.4 done: ARMSX2's scanner reads its settings copy, `armsx2-settings.json`, from `config/ConfigStore.kt`: the name, the folder,
  the path it carries `config.global` under, and that a save writes it, each a scanner problem when it can't be read. `3.0.6`
  (`70413bf`) is out and the scan of it stops, so the stored scan was generated at the reviewed `3.0.5`: one new place line,
  and `scan armsx2 --reviewed` reproduces it. The name and the path in the copy are read, so a release that only renames one is
  reported as a changed place, not a scanner problem. `3.0.6`'s two stops are in the backlog. 2789 passed, 1 skipped on 3.13 and 3.11.

- 2026-12-25 19:24 CST: Tasks 2.5 and 2.6 done: the step reads ARMSX2's settings copy back (`_read_back`, `_copy_shows`, `_in_words` in `settings/step.py`,
  `Reads.copy`, and `Instruction`'s `value` and `yours`). Changes to the plan's code: a copy whose `written` has conditions isn't
  read; a number or text above the key says nothing, as an object at it does; and true or false in a key with no stored default is
  compared in the words of its file's other keys, as `apps.<app>.raw` spells it, where the plan's code would have compared
  `true` with `True`. The first two are in `docs/topics/writing.md`. A `null` or a list above the key still reads as nothing there
  (backlog). Seven one-line faults put in the new code each failed a test. `scan --reviewed` reproduces the stored scans of
  armsx2, hakux, melonds and watermelonds. Open check 65 is new; the backlog lost its line on ARMSX2's settings copy and gained two.
  2822 passed, 1 skipped on 3.13 and 3.11.

- 2026-12-25 20:13 CST: The branch review's fixes, on `e415c31`. A raw key can't set a button of a by-hand layout, nor any key of hakuX's or the
  DS apps' binds files; that replaces leaving a raw key's slot out of the layout line, which left a wrong bind unsaid once the raw
  key went. ARMSX2's four functions from a save to its settings copy are compared whole, with the folder it goes in and each
  setting's own default in `fromJson`; hakuX's binds file is looked for in both its functions, with no map shipped for a pad. The
  review's altered lines, put in the real sources, each stop the scan now. `null` or a list above a key in a settings copy reads as
  no copy, a file nested too deeply is refused, and a number shows six places at most. `binds` are by hand exactly where the file
  is the app's own, with one line for the layout. Said as limits, not built: a layout line's record is its text, so a controller
  mode changed and changed back can leave buttons wrong with no line (backlog, piece 3a), and an old settings copy is read after
  a move reap can't see. Not covered by the comparison: `backupFile`, looked at by its two lines alone, and what `forEdit` filters
  out. The stored scans of armsx2, hakux, melonds and watermelonds are unchanged and reproduced. 2933 passed, 1 skipped on 3.13
  and 3.11.

- 2026-12-25 19:40 CST (~, from the merge commit): `main` merged in at the orchestration session's word (`e415c31`): another
  thread had accepted ARMSX2 at 3.0.6 there. Seven files conflicted. Kept `main`'s scanner and its "All Settings" paths; this
  branch's settings-copy place on top, with the pin on saving taught 3.0.6's shape (`saveGlobal` calls `written()`, which
  calls `writeBackupMirror()`); the stored scan made by `accept` at 3.0.6, 387 keys in 7 places; this branch's backlog line
  on 3.0.6 dropped. Thirty of this branch's tests expected 3.0.5's paths and were given 3.0.6's. 2886 passed on both Pythons.
- 2026-12-25 20:05 CST (~): the fresh review of the whole branch
  (`/private/tmp/claude-501/s/667160995358/scratchpad/research/branch-review.md`): no critical finding, 5 important, 11
  minor. It tried the layout line in 80 combinations of app, model, mode and layout, each row of the read-back table, and
  26 one-line faults, of which the suite missed three. The entry of 20:13 above is what became of each.
- 2026-12-25 20:18 CST: `main` merged in again (`a93f3cf`, the core options reader; no conflict). 2988 passed, 1 skipped on 3.13 and on
  3.11; `reap-scan apps scan armsx2 hakux melonds watermelonds --reviewed` reproduces all four. Read here after the fix wave:
  `raw_refusal` and `_copy_shows`.

## The one check that would unblock the most

Piece 3a (WatermelonDS's settings file: five of the RP5's 24 lines) rests on something no device has shown: that
WatermelonDS reads a file adb put in its ROM folder, through its own Restore. It is the design's check 1. If it fails,
piece 3a isn't built as designed.

- **Needs:** one handheld with WatermelonDS 0.8.1 installed and its ROM folder picked, "Save internal config as a file" off
  (its default). About five minutes.
- **Do:** `adb push` the file below to `<the ROM folder>/melonDualDS.opts`; in the app, Settings > System > Save internal
  config as a file; a dialog titled "Previous settings detected" should show; choose Restore; close the app and open it.
- **Passes when:** Settings > Input > Key mapping shows Quick Save on Select + R1; A, B, X, Y and the d-pad still work in a
  game; Select + R1 saves a state; Settings > Screens shows Internal resolution 2x; and `adb shell cat` of the file now shows
  every setting, written by the app.
- **The file** (every default bind as the app's source has it, Quick Save as a chord, and one setting):

```json
{"settings": {"video_internal_resolution": "2"}, "controllerConfig": {"inputMapper": [{"input": "A", "assignment": {"type": "key", "deviceId": null, "keyCode": 97}, "altAssignment": {"type": "none"}}, {"input": "B", "assignment": {"type": "key", "deviceId": null, "keyCode": 96}, "altAssignment": {"type": "none"}}, {"input": "DOWN", "assignment": {"type": "axis", "deviceId": null, "axisCode": 16, "direction": "POSITIVE"}, "altAssignment": {"type": "axis", "deviceId": null, "axisCode": 1, "direction": "POSITIVE"}}, {"input": "L", "assignment": {"type": "key", "deviceId": null, "keyCode": 102}, "altAssignment": {"type": "none"}}, {"input": "LEFT", "assignment": {"type": "axis", "deviceId": null, "axisCode": 15, "direction": "NEGATIVE"}, "altAssignment": {"type": "axis", "deviceId": null, "axisCode": 0, "direction": "NEGATIVE"}}, {"input": "PAUSE", "assignment": {"type": "key", "deviceId": null, "keyCode": 110}, "altAssignment": {"type": "none"}}, {"input": "QUICK_SAVE", "assignment": {"type": "chord", "deviceId": null, "keyCode": 103, "modifierKeyCode": 109}, "altAssignment": {"type": "none"}}, {"input": "R", "assignment": {"type": "key", "deviceId": null, "keyCode": 103}, "altAssignment": {"type": "none"}}, {"input": "RIGHT", "assignment": {"type": "axis", "deviceId": null, "axisCode": 15, "direction": "POSITIVE"}, "altAssignment": {"type": "axis", "deviceId": null, "axisCode": 0, "direction": "POSITIVE"}}, {"input": "SELECT", "assignment": {"type": "key", "deviceId": null, "keyCode": 109}, "altAssignment": {"type": "none"}}, {"input": "START", "assignment": {"type": "key", "deviceId": null, "keyCode": 108}, "altAssignment": {"type": "none"}}, {"input": "UP", "assignment": {"type": "axis", "deviceId": null, "axisCode": 16, "direction": "NEGATIVE"}, "altAssignment": {"type": "axis", "deviceId": null, "axisCode": 1, "direction": "NEGATIVE"}}, {"input": "X", "assignment": {"type": "key", "deviceId": null, "keyCode": 100}, "altAssignment": {"type": "none"}}, {"input": "Y", "assignment": {"type": "key", "deviceId": null, "keyCode": 99}, "altAssignment": {"type": "none"}}]}}
```

## Summary at the end
- **Names:** "settings copy" in the docs and docstrings; `carries`, `written` and `keys_from: carried` in the stored scan;
  `route` and `where` on `binds`; `Reads.copy`, `_read_back`, `_copy_shows`, `_in_words`, and `Instruction.value` and `.yours`
  in the step. The schema's refusal messages say "a copy's keys_from is carried", the one place "copy" stands alone.
- **Structure:** each piece's docs came first and its code was held to them; each scanner's place, keys and stored scan are
  one commit; the stored scans were made by `accept`, ARMSX2's at 3.0.6 after the merge.
- **Leftovers:** in `tasks/backlog.md`, the lines dated 2026-12-25 "private apps, pieces 1 and 2": what piece 2 leaves to
  3a, the record of what each slot was asked to send, and two pins ARMSX2's scanner doesn't hold.
- **Goal:** piece 1 and piece 2 as the plan has them, with the plan's six differences from the design, and three more from
  the review: a layout's button and a binds-file key are refused as raw keys; a JSON number shows to six places; a value
  above the key that is no object is as no settings copy.

## Open / blocked
- Merging the branch: the orchestration session's.
- What no device has shown: check 65 (ARMSX2 writes its settings copy as its source says), 20 and 42 (ARMSX2's and hakuX's own
  buttons).
