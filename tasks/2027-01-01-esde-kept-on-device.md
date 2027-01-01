# ES-DE: what you change on the device stays (piece 4)

## Status: In progress
Started: 2027-01-01 10:43 CST · Updated: 2027-01-01 11:05 CST
The docs and the plan are written; the pre-flight is running.

## Goal

Build piece 4, and only piece 4, of `plans/2026-12-31-esde-settings-design.md`: a key of `es_settings.xml` you changed in ES-DE since reap
wrote it is left, with a note. Built as the core options' record, made to serve a file's keys, with a switch per file in the mapping.
Branch `claude/quirky-lalande-19aa5e`.

## Decisions

- **The record has the options' shape,** `values`, `untyped` and `begun` for each file, and not the design's `{value, typed, at}` for each key. Why: an unfinished write
  has to be told from a change of yours, and one reader and one rule then serve both.
- **It is kept by the file's place and not its path,** with the path beside it. Why: ES-DE's data folder moves, and a record by path would be lost with the move, so the next
  `apply` would write over what you changed. A file in another folder while the one on record is still there is another file.
- **A file that is gone takes its record with it,** unless it was on a card that is out. Else ES-DE's fresh defaults would count as your changes, and nothing would be written.
- **A key `plan` didn't list isn't written** in such a file, nor one that has another value by then. The backlog had this open for every key; it is settled here for the files under the rule,
  since otherwise a value chosen between `plan` and `apply` would be written over. The file is read again with ES-DE closed, for the same reason.
- **What is on record stays while reap can't work a key out:** a theme it can't read for a run, a choice the theme hasn't got.
- **The theme's keys come off the record with a line, once.** The design has no line for it; but it is a change `apply` makes, and where a theme can't be copied for want of room it is the only one.
- **The table holds for a theme's choices too when the config names another theme:** a variant you changed in ES-DE is left though the theme it was chosen for is replaced. The design's table says so;
  in the backlog, since the new theme may not have that variant.

## Progress

- 2027-01-01 10:44 CST: read the design, its research, the records of the five pieces built, the core options writing piece and the settings step. Told "ES-DE 6" which
  files this changes.

- 2027-01-01 11:05 CST: docs committed (`5df0f2f`). The code is worked out on a scratch clone: 4269 passed, 1 skipped on both Pythons. Random sequences of config edits, changes in
  ES-DE, applies, failed writes, a theme and a file that go and come back, against a model of their own: 1,523 sequences, 22,839 steps, none wrote over a change, and a rule broken on purpose is
  noticed. The plan carries the code as three diffs.

## Open / blocked
