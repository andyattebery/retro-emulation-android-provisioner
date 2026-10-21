# impl-08 task 4: places: where each is now, and how it moves

## Status: Done
Started: 2026-10-21 00:38 CDT · Updated: 2026-10-21 00:51 CDT
Built and committed with the brief's subject. 1015 passed, 1 skipped on 3.13 and 3.11.

## Goal
Brief: `.superpowers/sdd/impl-08-settings-step/task-4-brief.md`. `AdbDevice` gains a bytes read (`[ -f ]` then
`exec-out cat`) and an existence check. `reap.device.facts` gains `uri_to_path` and `uri_grants` (the grant table).
`FakeDevice` gains `read`, `exists`, `remote_dirs`, `reads`, and `mkdir -p` / `mv -f`. New `reap.settings.places`
(`Located`, `AppContext`, `absolute`, `volume_of`, `locate`, `move`) follows writing.md "Where a place is now" and
"Moving a place to your folder".

## Decisions
- `MissingFile` lives in `reap.device.adb`, beside `AdbDevice.read`, which raises it. `FakeDevice` imports it from
  there.
- `Adb.run` and `run_bytes` share one `_call`, so a missing or unrunnable adb raises the same `DeviceError`s.
- `uri_to_path` takes the tree id as the whole segment after `/tree/` (`fullmatch`). It returns None for:
  - a URI with more after the tree id (a `/document/…` URI);
  - any volume other than `primary` or `XXXX-XXXX` (uppercase hex, as `/storage/` names it).
- `uri_grants`:
  - A line not indented deeper than the `* UID <uid> holds:` header ends its block. The brief says "less indent",
    but a sibling heading such as `Pending Uri Permissions:` sits at the header's own indent and isn't under it.
    `_requested` in the same module uses the same rule.
  - A token is `content://` up to whitespace, a brace or a bracket, with a trailing `,` or `;` dropped.
  - Each folder appears once, because two equal grants would make "the one grant holding the marker" ambiguous.
- `FakeDevice` runs `shlex` only on commands that start `mkdir -p ` or `mv -f `. Every other command still reaches
  the unexpected-command assertion unchanged.
- `wanted._absolute` is renamed `absolute`, with no alias, since nothing else used the old name. `places` imports it
  and lists it in `__all__` as a re-export (`scan/apps/melonds.py` sets the precedent for `__all__`).
- An `at` alternative whose `when: key` names a private file ends the `at` search with no path, and the place goes to
  the marker search. The brief's step 3, read literally, would take a later alternative that holds. writing.md says
  reap "can't tell whether it holds" and looks for the marker, as for a mover's `needs` on a private file, which the
  brief also skips. No shipped place has this case: every `when: key` is on `retroarch.cfg`.
- A place whose `at` base is another place with no path takes that place's `how` and `note`. For example, PPSSPP's
  `controls.ini` is `unknown` when its data folder is. The brief says the note carries up and doesn't say what `how`
  becomes. The loop case comes out as `unknown` either way.
- A Located with no path always has volume `primary`, as the brief's loop and private cases do.
- A marker found in one folder gets the "not yet in" note only when a wanted folder exists and differs. With no
  wanted folder, the note would read "not yet in None".
- A grant found by its marker that isn't your folder gets no note. The brief writes that note only for the marker
  search. `move` then lists the pick, which already says the change is due.
- `move`'s "keeps its <purpose> in" note covers every purpose other than `data`, not only `saves` and `states`.
  writing.md's "otherwise" is a note, and `roms` would get the same text. No shipped `roms` place lacks a mover.
- The picker-refusal note reads `"<app>'s <purpose or data> folder can't be <wanted>: the picker refuses it"`. The
  brief elides the start of the text.
- Several `needs` conditions are joined with " and ". A key path is joined with "/".

## Progress
- 2026-10-21 00:38 CDT: created the task file. Baseline per controller: 991 passed, 1 skipped.
- 2026-10-21 00:44 CDT: stage 1 (adb, facts, FakeDevice). RED: collection errors, `cannot import name 'MissingFile'`
  and `cannot import name 'uri_grants'`. GREEN: `tests/test_adb.py tests/test_facts.py` 31 passed. Two extra tests
  the rules need: `test_read_fails_when_exec_out_does` and
  `test_the_fake_device_reads_pushes_moves_and_makes_folders`.
- ~2026-10-21 00:47 CDT (between the 00:44 and 00:51 shell stamps): stage 2 (places). RED: `No module named
  'reap.settings.places'`. GREEN: `tests/test_settings_places.py` 18 passed. That is the brief's 15 tests plus
  `test_absolute_and_volume_of`, `test_ppsspp_data_picked_in_the_grant_table_is_that_folder` and
  `test_ppsspp_saves_inside_its_data_folder_stay_put`. A scratchpad script located and moved every place of the five
  shipped apps under legacy (granted and not), scoped and picked setups. Each result matched writing.md and Task 5's
  expectations: RetroArch's `savefile_directory` and `savestate_directory` keys, PPSSPP's pick, ES-DE's two grants,
  and melonDS's pick-with-needs and preference.
- 2026-10-21 00:51 CDT: slow-read fixes: `UNSET` made private, `_data_path` folded into `_under_data`, and a tuple
  return parenthesised. Architecture rows added for `device/adb.py`, `device/facts.py`, `settings/wanted.py`
  (`absolute`), `settings/places.py` and the devices testing seam. Full suite: 1015 passed, 1 skipped on 3.13 and on
  `--isolated --python 3.11`.

## Open
These are for the controller to rule on or put in the backlog. None blocks Task 5.
- `uri_grants` skips a line that says `persisted=0x0`. In AOSP's dump-all shape that flag sits on the detail line
  under the `UriPermission{…}` line, not on the URI line, so a grant that isn't persisted would still be counted. The
  Running section's capture of the real table settles it.
- The marker search looks in every `at` alternative's folder, whether or not its `when` holds. On a scoped PPSSPP, a
  `PSP/SYSTEM/ppsspp.ini` left at the storage root by an older install would be taken as the data folder (with the
  "not yet in" note). writing.md lists the `at` alternatives without that condition.
- A wanted folder with a trailing `/` (`folders.roms: ROMs/`) never equals a grant or a located path, so the pick
  would be listed again. `absolute` keeps the slash, and no validation strips it.
- Android 11 and later also refuse `Android/data/<sub>`, `Android/obb` and its subfolders in the picker. install.md
  and the brief name only the root, `Download` and `Android/data`, and that is what's built.
