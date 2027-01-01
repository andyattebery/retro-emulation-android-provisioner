# ES-DE's menus read, and `reap config keys` (piece 7)

## Status: Done
Started: ~2026-12-31 23:17 CST · Updated: 2027-01-01 00:24 CST
Built, reviewed and fixed on `claude/epic-davinci-119896`; joined with `main` in a scratch copy; the orchestration session merges it. The design has no device check for this piece, and nothing of it was seen on a handheld.

## Goal

Build piece 7, and only piece 7, of `plans/2026-12-31-esde-settings-design.md`: ES-DE's scanner reads each menu key's choices, name on
screen and menu; a menu file it doesn't parse stops the scan; a raw key's wrong choice is refused when the config loads; and
`reap config keys <app> [word]` lists any scanned app's keys. Plan: `plans/2026-12-31-esde-menus-and-config-keys.md`. Branch
`claude/epic-davinci-119896`.

## Decisions

- **Seven menu files, not five.** The design and its research counted five. `GuiSystemStatusOptions.cpp` (5 keys) and `GuiGameImporter.cpp`
  (7 keys) also set keys from a menu. A count by hand missed them, which is the case the sweep is for.
- **The sweep's mark is a call that sets a key** (`setBool(`, `setInt(`, `setFloat(`, `setString(`), in any C++ file under `es-app/src` and
  `es-core/src`. Every menu has to make one. A file that has one is parsed, or named in the scanner as no menu with why, and a named one may hold
  none of ES-DE's controls. Looking for the controls alone would miss a menu with a new kind of control.
- **A key is tied to its row by the code that saves it:** the call that sets the key from the control. The name on screen, the choices and the menu follow
  from the control. A switch is checked a second way, by the key it starts from, so a row that shows a key the other way round is a scanner problem.
- **A choice list ES-DE builds as it runs is named in the scanner** (the theme's, the collections, the start-up system, the importer's system). Such a
  key keeps its name and menu, and has no choices. Any other list the reader can't read word for word is a scanner problem, and so is a named list
  that has become readable. The design: "a list it can't tie is a scanner problem, not a guess".
- **`held_as`, a new field of a key.** `es_settings.xml` names each element after the key's type, and two keys with choices are whole numbers in it
  (`ScreenRotate`, and `ScraperFilter`, which ES-DE never saves). As an enum alone, reap would add `<string name="ScreenRotate">`, which ES-DE reads
  into another map and ignores. Rejected: letting an `int` have `values`, since every other app's scan has such a key as an enum.
- **`scale`, the other new field:** how many of a number's units make one of the unit the screen shows. ES-DE's three timers are labelled in minutes or seconds and kept in milliseconds,
  so the name this piece adds would have people write `ScreensaverTimer: 5` for five minutes. The source shows the factor where the slider is saved. Rejected: a general footnote, which
  nobody reads at the one key it is for. Not stored: a slider's range, which the design leaves out.
- **Names are kept as ES-DE's screen shows them, in capitals.** The design's example has them in sentence case; a scanner that changed the case would
  write `Wi-fi` and `Vram limit`, names no screen shows.
- **The command shows a choice's name beside it** (`us (USA)`), which the design's example leaves out: for an app whose choices are numbers, ARMSX2's
  `0` to `5`, the number alone says nothing. It is how `reap config options` shows them.

## Progress

- ~2026-12-31 23:20 CST: pieces 1 and 3 are in `main`, which this branch starts at. Told piece 5's session which files this piece changes.
- 2026-12-31 23:23 CST: read the seven menu files at v3.5.0 from a copy of reap's git cache, to plan the reader. Nothing read there was typed into reap's data.

- 2026-12-31 23:35 CST: the docs are committed (`98d3d18`). The plan is written, `plans/2026-12-31-esde-menus-and-config-keys.md`: four tasks, each a diff taken from a scratch
  clone where both suites pass (3893 passed, 1 skipped). On ES-DE's own source the reader ties 161 of the 203 keys, 36 of them with choices; the 42 left are ones no
  menu sets. `apps scan esde` says no change after `accept`, and `--reviewed` that it reproduces the stored scan.
- 2026-12-31 23:35 CST: 66 plausible upstream edits replayed on the real source (a script outside the repo): a choice added, taken out, commented out, in a loop, behind an `if`, by a helper, by
  an alias; a key saved another way; rows, entries and menu files new, renamed or gone; a new macro; a new way to set a key. Each stopped the scan or was read right.
  The first run found two holes, a choice kept in a variable that is changed after, and a row whose key had gone unseen; both stop the scan now.

- 2026-12-31 23:56 CST: **the pre-flight is back** (an Opus agent on a clone of its own). The four tasks run as written. It read today's 161 keys a second way, by a reader of its own and by eye: all right.
  945 choices of the nine apps typed back through YAML: all taken. But 93 upstream edits of its own found about 20 the reader took wrongly with no scanner problem. Each was checked against the
  code and is fixed, with tests:
  1. the sort orders' list passed by what the reader knew of the list: an order added, skipped, or the count changed went unseen;
  2. a key with choices that a menu also sets to another value, and a choice kept in a variable and changed by a call;
  3. a row variable declared again kept the former row's name, so a menu or a name was wrong;
  4. choices added in a menu's header, through the list's constructor, by `this->`, in an included file, or in a method before the constructor;
  5. a second menu made in one method; 6. the updater switched off for Android in a block of its own in `CMakeLists.txt`.
  In the command: 7. the three timers' units (`scale`); 8. 398 Dolphin keys with a `/` inside one name, now in quotes; 9. a key the app never saves now says so. And the refusal lists a choice that
  holds a comma in quotes. Left as the design has it: a region ES-DE would send though its menu doesn't offer it is refused (10; in the backlog).
  The edits again, mine and its: 159, of which 155 do as expected, and the four others are two safe stops and two right reads. Both suites on the corrected code: 3912 passed, 1 skipped.

### Backlog lines on these files (the pre-flight's list, by line at `1f80e79`)

- **Settled:** none.
- **Touched, and left:** 533 (a slider's range; its unit is known now), 300 (19 scanner minors at the next ES-DE release), 346 (PPSSPP's choices as enums: the same trade), 390 (each scanner's own
  `#if` reader), 579 (`rewrite` uses `find_key`), 642 (the quote-it hint), 777 (two `git` processes for each file read), 779 (`strip_comment` and `'"'`), 876 (`compare.py` lists its fields by hand),
  899 (`#ifdef X // comment`), 1066 (`config options` names no system).
- **Left, in ES-DE, raw keys, secrets or these files:** 37, 43, 46, 78, 81, 120, 196, 199, 202, 205, 225, 278, 281, 531, 535, 537, 574, 596, 602, 622, 705, 937, 960, 1000, 1005, 1008, 1010, 1011.

- 2027-01-01 00:15 CST: **built** by one Opus agent, four commits (`6b2eac2` to `34f994c`), each block applied as it is: 3912 passed, 1 skipped on both Pythons. The code is the scratch copy's.
- 2027-01-01 00:15 CST: **the review is back** (a fresh Opus agent that read the design and the branch before this file). It read the choices of today's source a second way, with a reader of its own: all
  right. It ran 72 edits of its own and broke 63 lines. Each finding was checked against the code; fixed in `3a8dcd8`, with tests:
  1. a row moved into a menu made inside a menu's own class kept the wrong menu; 2. a function that saves what is typed in two keys gave the row's name to the last;
  3. `reap config keys` never said that reap can't write an app's file (617 keys of five apps, 304 of them with no name on screen): it names the file now, and marks those keys;
  4. a choice that isn't a number in a whole-number key; 5. a setter handed on by its name, or a new one in `Settings.h`; 6. the updater's condition is compared word for word;
  8. a row's text changed after the row is built; 9. a menu opened two ways stops the scan whatever the depth, which also made the code shorter; 11. a path can be looked for as it is shown.
  Left, and in the docs and the backlog: 7, a choice shown and then not saved. Of 20 lines broken after the fixes, the tests notice 20.
  Both suites: 3931 passed, 1 skipped. `apps scan esde` says no change, and `--reviewed` that it reproduces the stored scan.
- 2027-01-01 00:15 CST: **through the real command line:**

  | ran | saw |
  |---|---|
  | `reap config keys esde` | 204 keys, 161 with their menu and name, 36 with their choices |
  | `reap config keys esde region` | `ScraperRegion` with its 20 regions, `eu` marked as the default, and `ScraperRegionFallback` |
  | `reap config keys dolphin` | 1036 keys; 57 have a name on screen, 32 have choices, and it says none has a menu |
  | `reap config keys retroarch rewind` | 12 of 5541 keys; it says the scan has no names, menus or choices |
  | a config with `ScraperRegion: usa`, `ScreenRotate: 45`, `ScraperLanguage: no` and `Theme: x` | all four refused when the config loads, exit 1: the first three with the choices, the third with a hint to quote it, the theme with `apps.esde.theme.name` |
- 2027-01-01 00:17 CST: **joined with `main` at `aebf72e`** (Obtainium's token, and pieces 2 and 5) in a scratch copy. Three files conflict, docs and the design alone; the settled ones are in the
  shared notes folder, `esde-menus-merge`. Joined: 4090 passed, 1 skipped on both Pythons, and `apps scan --reviewed` reproduces each of the nine stored scans.
- 2027-01-01 00:24 CST: **joined again, with `main` at `25f3bd4`** (Obtainium's scanner in it), in a scratch copy; this takes the place of the join before. Four files conflict: `docs/architecture.md`,
  `docs/spec.md`, `docs/topics/scanning.md` and the design. One clash git doesn't see: reap has Obtainium's keys and sets none of them, and `reap config keys obtainium` sent you to
  `apps.obtainium.raw`, which the config refuses. In the join the command says so, with a test; it needs `Mapping.sets_nothing`, which only `main` has, so the change is in the settled files and not
  in this branch. Joined: 4217 passed, 1 skipped on both Pythons, and `apps scan --reviewed` reproduces each of the ten stored scans.

## Open / blocked

- On a handheld: nothing of this piece has been seen. The design has no check for it; what it would show is that ES-DE keeps a raw key's value reap wrote, which the last of the raw keys'
  own backlog lines asks for every app.
- Leftovers are in `tasks/backlog.md`: the slider's line kept, and three new ones after it.

## Summary of the finished work

- **Names:** `label`, `menu_path` and `values` are the fields the other scans have; `held_as` and `scale` are new, in the schema, the docs, the report and the command alike.
- **Structure:** the reader is a module of its own beside `esde.py`; the command's text is in `reap.config.keys`, beside `options.py`; no code outside the scanner names ES-DE.
- **Leftovers:** none in the code.
- **Goal:** each line of row 7 is built, and nothing of pieces 2, 4, 5 and 6.
