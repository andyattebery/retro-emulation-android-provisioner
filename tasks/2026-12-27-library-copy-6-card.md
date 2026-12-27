# Library copy, piece 6: `card:` in a folder

## Status: Done
Started: 2026-12-27 00:35 CST · Updated: 2026-12-27 00:59 CST
Built and reviewed on `claude/funny-swartz-63c34e`; waiting to be merged, before piece 5, which uses its `card_root`.

## Goal
Row 6 of `plans/2026-12-25-library-copy-design.md`, and only it: a folder may be written `card:ROMs`, for that folder on the device's SD
card, so one config serves several handhelds.

## Decisions
- **Which keys take it: `folders.roms` and `folders.system_files`,** under `settings` and under `apps.<app>.settings`. The design doesn't list
  the keys. This is the narrowest reading that makes its example work: they are the folders the copy tool fills.
  Refused, each with why: `folders.saves`, `folders.states` and `apps.<app>.data_folder`, which an app writes to (the design keeps saves and states on
  internal storage, and Android may keep an app from writing to a card by path), and `device.storage`, which would take the saves along. A
  whole path on a card still works for all of them, as before. Widening it is one word for each in `settings.json`.
- **The settings list says which folders take it** (`"card": true`), since settings are data and validation reads that list.
- **It is resolved once, after the tiers merge,** into the config itself. So every step, the agreement checks with the copy tool, and
  `--move-files` see a plain path, and none can forget it. `absolute` refuses a value still written with `card:`.
- **The card is asked for only when the config uses `card:`** (`sm list-volumes public`), so a config without it sends the device the same commands.
- **The card is the device's one removable volume,** mounted, with its folder there. None, one with no folder, or a second one, mounted or not,
  stops that device's plan with the keys named. At first a second volume that wasn't mounted didn't count; the review showed that a USB stick
  was then taken for a card still being checked.
- **An app's own key (`raw`) refuses `card:` too:** reap would have written the word into the app's file.
- **The copy tool's problem line says `card:ROMs`** in place of the card's path, as the design words it. It is the one text that changed for a config
  without `card:`.
- **One reader of the card, shared with piece 5** (`local_bfa4008d-…`), whose `library.artwork: card` needs the card's root too: `card_root` in
  `reap.config.card`, owned here. It raises for none or two, so neither piece can guess.
- **`plan` and `by-hand` say it in a note for each such folder,** not on every line that prints the path: a pick's text is what reap records and compares.
- **`reap pack` leaves `card:` as it is:** it uses no folder, so it needs no card.

## Progress
- 2026-12-27 00:35 CST: read the design, the earlier pieces' records, and how folders and storages are worked out. Library copy 5 was
  told which files this piece changes.
- 2026-12-27 00:41 CST: docs committed (`8963b37`). The code was drafted in a scratch copy and `plans/2026-12-27-library-copy-6-card.md` made from it.
  Pre-flight: the plan's blocks applied to a fresh clone give the draft, file for file; each task's tests fail before its code and pass after
  it; both suites 3,601 passed, 1 skipped. It caught one fault in the plan, a block cut short by a line, and it is fixed.
- 2026-12-27 00:41 CST: the pre-flight's backlog lines that touch the same files, none of them settled or made worse here: `data_folder: none` (`_check_data_folder`), the
  `PSP` folder in any case (same place), folders per core (`_check_settings`), a pick on a card whose id isn't `XXXX-XXXX`
  (`uri_to_path`): `card:` finds such a card, but the pick still can't be read back. No line names piece 6 or `card:`.
- 2026-12-27 00:46 CST: an Opus subagent built the three tasks as the plan has them (`13d419c`, `1e5b179`, `7f9a265`), each task's tests failing first, and
  `card_root` for piece 5 (`ff9db24`). Its totals on both Pythons: 3,603 passed, 1 skipped. By hand it tried profiles, YAML mistakes, long volume
  ids, adopted storage and three devices at once, and found nothing to fix.
- 2026-12-27 00:59 CST: a fresh Opus review compared old and new without `card:` (26 configs, 330 runs, 8,974 adb commands: the same but for the line above) and `card:X`
  with the whole path (12 configs, 154 runs: the same but for asking for the card and the notes), swapped cards between applies, and made 42 mutations.
  Fixed from it, tests first (`4e94d2f`, `593ecde`): a second volume that isn't mounted, `card:` in a raw key, a wrong reason for `data_folder`, a card with no id,
  `card:..`, a message without `(card:…)`, and a USB stick with no folder for apps. Its second look found the raw key's reason hiding a truer one: fixed.
- 2026-12-27 00:59 CST: `reap plan`, `by-hand` and `config show` run on simulated devices with `card:ROMs` and `card:BIOS` and the stand-in copy tool. One card: every line has
  `/storage/1234-ABCD/…`, with a note for each folder; `config show` has `/storage/1234-ABCD/ROMs (card:ROMs)`. None, and two: exit 1, both keys named, nothing applied.
- 2026-12-27 00:59 CST: both suites: 3,614 passed, 1 skipped, on 3.13 and 3.11.

## Open / blocked
- No handheld here: what `sm list-volumes public` prints, and that a USB stick has no folder for apps, are from memory of Android's source (check 75).
- Leftovers are in `tasks/backlog.md`, "library copy 6".
