# Core options, piece 4: writing options to the device

## Status: Done
Started: 2026-12-26 10:49 CST · Updated: 2026-12-26 12:16 CST
Built, reviewed and fixed on `claude/hungry-sanderson-6774c4`; the orchestration session checks and merges it. Plan: `plans/2026-12-26-core-options-4-writing.md`.

## Goal
Piece 4 of `plans/2026-12-25-core-options-design.md` and only that: section 3 (how an option is written, with decision 1 as the user
answered it) and section 6. Pieces 5 (frame sizes) and 6 (the resolution mapping) stay unbuilt. No handheld.

## Decisions
- **An existing core's file that lacks an option compares as the core's default,** not as RetroArch's one file for every core: RetroArch reads
  that one only to start a core's first file. The design's table gives one cell for both cases; its case set says which is which.
- **Whether reap made a system's file is on record** (`made`), because the design treats a core's option of yours in it two ways: as typed in a
  file reap made, as nobody's in one that was there before.
- **"Records it" is a line in `plan`** (`record`), as a shader preset's is: `plan` changes nothing, and `apply` runs only where there is something
  to do. Without the record, reap would write over the next value chosen on the device.
- **An option left in the core's file is left in a new system's file too,** and goes on record there, so the next run doesn't write over it.
- **A file that isn't there is made again** though its options are on record, as a shader preset is: it holds no choice of yours.
- **A built-in value for a system never makes a file over a value chosen in its core's.** None exists today; piece 6 will give such values.
- **`(new)` follows the file's name, and what it starts as follows the value,** on a new file's first line only: the name's column stays short.
- **`retroarch_cfg` reads a key with a hyphen.** Four cores' options have one (177 of 775), and reap would have added a second line for each.

- **A system's value on record is left where the system has no file** and the core's file was changed on the device (the pre-flight's finding 2). The design's
  "created when" cell says make the file; the user's answer to decision 1 says keep what was set in RetroArch, and that outranks it. The cost: on a core several
  systems share, a change made while playing one is left for the others too, with a note.
- **The third note says `your config gives`,** where the design has `reap wrote`: reap may only have found the value right.
- **`begun` in the record,** as a preset has: adb lost between the copy and the read-back would otherwise let reap write the same value over a change.
- **An option the config stops naming is set aside in the record (`dropped`), not forgotten:** typed again, it's new, so it's written; for a value nobody typed it still
  says which value on the device is reap's own. Random sequences of config changes gave a false "changed on the device" without it.
- **The two switches count as this run leaves them,** unlike `auto_overrides_enable`, so that a second `plan` lists nothing.

- **A value is on record as right with a file or without one (`there`).** Without that, a system's value whose file you removed was never written again, with a note
  that blamed the core's file (the review's finding 1). A record from when the file was there starts over once it's gone.
- **More than three other options files in a core's folder get one note with a count,** where the design has a note for each: a folder of games with a file each gave
  a page of them on every run.
- **The branch isn't merged with `main` here.** The orchestration session asked for that at 11:01 CST; the user's git rule asks for the user's own words before any merge,
  and a message from a session isn't that. The join was worked out and tested as a plain folder instead, with a script that settles its three conflicts, in the shared notes folder.

## Progress
- 2026-12-26 10:49 CST: read the design, its review, the earlier pieces' records, `spec.md`, `architecture.md`, `writing.md`, the settings step and the backlog.
- 2026-12-26 11:02 CST: docs written. The whole change drafted in a scratch copy, where the suite passes but for two of the new tests, which were wrong and are fixed since.

- 2026-12-26 11:35 CST: the plan written (`plans/2026-12-26-core-options-4-writing.md`) and pre-flighted by a fresh agent on a copy: one Critical finding (a system's option
  lost when its core's changes in the same run), four Important, five Minor, and 19 of 51 breakages no test caught. All ten fixed in the plan, with a test for each
  that has a behaviour and for the breakages that matter to a user.

- Tasks 1 to 3 built by an Opus agent, one commit each (`22ad7ff`, `fe037ba`, `91be384`), every block as written. It raised two points: a doc sentence that said too much
  (narrowed, the rest in the backlog), and `made` recorded for a file RetroArch saved as it closed (`315d1b0`).
- An independent review by an agent that had seen none of it: nothing Critical, three Important, eight Minor, about 4,500 random sequences of its own. All fixed in `b2c0d9f`.
- 2026-12-26 12:06 CST: on `b2c0d9f`, 3276 passed, 1 skipped, on 3.13 and 3.11. 83 random sequences of config changes, device changes and applies: no write over a change, no second `plan`
  that lists an option, and the one false note the backlog has.
- The command line on the tests' simulated RP5 (`reap plan` and `reap apply --yes`, made-up pack, APK and buildbot; options for the Game Boy core and for the Game Gear): the
  first `apply` opens RetroArch and says the options follow; the next makes `Gambatte.opt` with two options and `gamegear.opt` as a copy of the core's file with one changed; a
  second `plan` lists no option, nor does one after each core has rewritten its file with every option it has; a palette changed in the file is left with the note, by `plan` and
  by `apply`; another palette in the config is written over it. What that second `plan` still lists is shaders, since the simulated RetroArch never unpacks its own.
- The reviewer's recheck of `b2c0d9f`: ten of the eleven fixed and one partly, one Important problem more (a first write that never landed, then a game, left the value unwritten for
  good) and five Minor. Fixed in `7a93f6b`, but for one very rare sequence that is in the backlog. Nobody but me has read that last commit.
- 2026-12-26 12:16 CST: on `7a93f6b`, 3279 passed, 1 skipped, on 3.13 and 3.11. The reviewer's own random test, about 2,285 sequences with failed writes, lost devices and removed files: no
  option written over a change made on the device, none listed by a second `plan`, and no value left unwritten. It flags seven notes; each one I read is a value chosen in the core's
  file that a new system's file was given.
- The join with `main` at `985864d` (the library copy's piece 2), as a plain folder: 3382 passed, 1 skipped, on both; the command-line run above passes there; `reap-scan apps scan
  --reviewed` reproduces the stored scan for all nine apps.

## Open / blocked
- Not verified: a handheld (RetroArch reading a file reap wrote is check 67 in `docs/topics/devices.md`); the real pack, APKs and buildbot, which only stood-in ones were used for;
  `--move-files` together with options; a run that installs RetroArch and has options (they follow on the next run, by a test at the step and the simulated run).
- Leftovers are in `tasks/backlog.md`, "From core options piece 4, writing options". Piece 3's two lines that named piece 4 and the 2026-12-22 one are settled and gone; piece 7
  left none that names it.
