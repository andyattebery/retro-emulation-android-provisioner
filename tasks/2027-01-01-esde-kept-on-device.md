# ES-DE: what you change on the device stays (piece 4)

## Status: In progress
Started: 2027-01-01 10:43 CST · Updated: 2027-01-01 11:46 CST
Built, reviewed twice and fixed; the join with `main` is next. No handheld has shown it (check 82).

## Goal

Build piece 4, and only piece 4, of `plans/2026-12-31-esde-settings-design.md`: a key of `es_settings.xml` you changed in ES-DE since reap
wrote it is left, with a note. Built as the core options' record, made to serve a file's keys, with a switch per file in the mapping.
Branch `claude/quirky-lalande-19aa5e`.

## Decisions

- **The record has the options' shape,** `values`, `untyped` and `begun` for each file, and not the design's `{value, typed, at}` for each key. Why: an unfinished write
  has to be told from a change of yours, and one reader and one rule then serve both.
- **It is kept by the file's path, as the options' is, and follows the file when it moves.** It was by the file's place first, with one path beside it. That lost the record with a card that was out,
  and the first mend, going by the folders ES-DE still holds by a pick, wrote over every change once ES-DE had left a card for good, since Android keeps such a grant. By path each file has
  its own record, and nothing has to be guessed: a file with none takes that of one that isn't where it was. The cost: settings made afresh elsewhere look like settings put back.
- **A file that is gone takes its record with it,** unless it was on a card that is out. Else ES-DE's fresh defaults would count as your changes, and nothing would be written.
- **A key `plan` didn't list isn't written** in such a file, nor one under the rule that has another value by then. The backlog had this open for every key; it is settled here for the files under the rule,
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

- 2027-01-01 11:21 CST: the pre-flight is back (an Opus agent, its own clone). Its one serious finding: a card that is out for a run cost the record, and the next `apply` wrote over a change. All it
  found and what became of each is in the plan. The corrected code: 4285 passed, 1 skipped on both; 26 lines broken one at a time, each noticed; random sequences again, none bad. Told "ES-DE 6" how
  our two changes to `theme_wanted` join: `ThemeWanted.missing` has no default, so a return without it fails.

- ~2027-01-01 11:30 CST: **built** by one Opus agent, three commits (`fcf90ff`, `aa24a3e`, `3a5d930`), equal to the plan's diffs. It saw one more fault with the card out, and two false alarms as ES-DE closes:
  fixed (`a675182`).
- 2027-01-01 11:46 CST: **reviewed** by a fresh Opus agent, given the design and the branch and not this file, and then a second time on what its findings changed. What it found, each checked here:
  1. once ES-DE had left a card for good, every later change was written over: the mend of the pre-flight's first finding went by the folders ES-DE holds by a pick, and Android keeps those. The record goes
     by the file's path since (`bb367d4`);
  2. a theme copied while the settings file couldn't be read was never chosen after. Fixed;
  3. a theme's name mistyped for one `apply` costs what you chose for the theme. Kept, as the design has it; in the backlog;
  4. the second time: on a new card, removing the file didn't bring the config's values back; a card long gone was taken for where a new folder came from; a file gone since `plan` was said to have changed.
     Fixed. A folder moved by hand loses its record where an `apply` ran before the pick: the docs say so;
  5. sentences in the docs that said too much, and check 82's menu, which fitted two items. Mended.
  It ran an `apply` cut, refused or lost at each of its device calls (600 runs), and random sequences of its own over two cards and two folders: none wrote over a change.
  After the fixes 40 lines broken one at a time, all but one noticed, which has a test since; my random sequences again, none bad.

### Backlog lines on these files (the pre-flight's list, by first line at `ca5f8dd`)

- **Settled in part:** 196 (a key `plan` didn't list: settled for a file in `kept_on_device`).
- **Bear on it, and stay:** 122 (ES-DE as the home app may save as reap closes it: now refused, or a note), 471 and 514 (adopting from the device), 542 (`ScraperRegion` put back to `eu`), 607, 971, 1091 and
  1111 (the options' record, which a file's keys share), 1147 (a tab in a value).
- **Merely in the same files:** 34, 124, 127, 129, 135, 146, 214, 382, 386, 394, 422, 496, 573, 576, 590, 592, 594, 598, 600, 602, 612, 613, 633, 812, 824, 826, 923, 973, 1016, 1019, 1042, 1094, 1096,
  1099, 1103, 1107, 1122, 1129, 1141.

## Open / blocked
