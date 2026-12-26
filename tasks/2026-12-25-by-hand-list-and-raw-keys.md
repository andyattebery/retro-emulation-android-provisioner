# By-hand list and raw keys: design, plan, build

## Status: Done
Started: 2026-12-25 16:44 CST · Updated: 2026-12-25 17:42 CST
Built, reviewed and fixed on this branch over `main` at `db723ee`; not merged, and no device used.

## Goal
Two additions: ask reap for every step that is yours to do by hand, at any time; and write an app's own keys
(`apps.<app>.raw`) where adb can, with `plan` saying so where it can't. Done means what
`plans/2026-12-25-by-hand-list-and-raw-keys-design.md` shows, the spec and topic docs saying what is so, both suites passing.

## What is there today (read and run at `e57f6ad`)
- **A by-hand line is dropped after its first `apply`.** `SettingsStep._apply_app` records it
  (`src/reap/settings/step.py:607`, `src/reap/state.py:90`, by setting name and text). `_work` then leaves out each
  instruction whose recorded text is the same, unless reap can see it isn't done (`repeats`) (`step.py:363-368`). Run on the
  tests' fake Nova with WatermelonDS: 9 lines for you in the first plan, 2 in the second.
- **Raw keys are checked and shown, never written.** Checked: `src/reap/config/validate.py:310-354`. Shown:
  `src/reap/config/show.py`, secrets hidden by `src/reap/config/settings.py:69`. Nothing under `src/reap/settings/` reads
  `raw`. Run: `raw: {retroarch.cfg: {quit_press_twice: false}}` gives no line and no note.
- **Where the file route writes a mapping's keys:** `app_wanted` (`wanted.py:337`) gives `KeyChange`s, `_files`
  (`step.py:404`) compares each with the file (`same`, `files.py:192`), `rewrite` (`files.py:207`) writes and reads back.

## Decisions
See the design view. Those that came from evidence:
- **A number is compared as a number.** RetroArch saves `0.75` as `0.750000`; compared as text, a second plan would list it
  again after the app saves.
- **True and false have no stored spelling for 66 PPSSPP and 54 RetroArch keys** (no stored default), so `spelled` raises for
  them. The other keys of each file agree: 265 of 265, and 379 of 380. So the file's commonest words are used.
- **A raw key carried to a core's file would undo itself.** A core's file is worked out from the settings again, so without the
  raw key there, a built-in setting for the same key would be written over it, core by core.

- **The user, on cards, 2026-12-25:** a command of its own, `reap by-hand`, with a one-line reminder in `plan` and `apply`
  (over an option on `plan`, and over `plan` always listing them); and no ticking off (over `--done <app>`).

## Progress
- 2026-12-25 16:44 CST: read the settings step, the config checks, the stored scans (all nine, by script) and the docs; both gaps
  reproduced on the fakes.
- 2026-12-25 16:49 CST: design view written; the user chose on both cards.
- 2026-12-25 17:06 CST: the plan is written, its code first run on a scratch copy of `e57f6ad`, task by task: 2,501, 2,509 and 2,514 passed. A
  copied `.venv` had made two earlier runs test another folder's code; they were thrown away and rerun with clean ones.
- 2026-12-25 17:06 CST: tried on thread F2's branch at `85fdb15`: five hunks need refitting, in `files.py` (`same`) and `scoped.py`.
- ~2026-12-25 17:30 CST: `main` at `db723ee` merged in on the orchestration session's word (`46538a0`). Refitted: `same`, `_core_files`
  (which now takes the mapping), and the Obtainium step, whose pack may go in several parts or not at all; both are in `reap by-hand`.
- 2026-12-25 17:31 CST: the pre-flight's findings are in. It ran every raw-writable key of the nine apps, 7,606 less the 19 refused, to a quiet
  second plan. Fixed from it: one record for a key a setting and a raw key share (going from one to the other lost a step); a raw
  `video_driver` judged by a system's look in the same run; a malformed Flycast bind refused, since it broke the pad's file for
  good; hex written with the app's `0x`; a raw preference over the folder it stands for; an empty value in words; eight doc sentences.
  Left, in the backlog: five.
- 2026-12-25 17:31 CST: built. Two commits instead of the plan's three, `reap by-hand` first, since the raw keys' tests use it. 2,644 passed and 1
  skipped on 3.13 and 3.11.
- 2026-12-25 17:42 CST: the fresh review's six defects fixed, each with a test: a folder's preference and a raw key for it share one record; an
  unquoted axis, secret, yes/no or decimal in a text key is refused, since YAML drops what was typed (`+6` became `6`); `reap by-hand`
  keeps "open the app and pick its data folder" after the install; it says `apply` has something to do while a folder to pick isn't
  made yet; a 32-bit decimal RetroArch saved again (`60.098801` for `60.0988`) isn't listed each time; a pack too long to send is
  `check`, not `to do`. Four doc sentences corrected. 2,651 passed and 1 skipped on 3.13 and 3.11. Six faults planted, one at a
  time: each failed a test.

## Closing check
- **Naming:** `raw` in the config, `raw_wanted`, `raw_text`, `raw_refusal`; `asked` for what is yours, in the code, and "instruction" in the docs.
- **Structure:** a raw key is a `KeyChange` or an `Instruction` before anything else sees it, so no second write path.
- **Leftovers:** `tasks/backlog.md`, "From the by-hand list and raw keys, 2026-12-25": seven lines. Six older lines closed.
- **Goal:** both parts are as the design shows; what differs from it is wording, and more values refused as the config loads.

## Open / blocked
Nothing blocked. Not seen on a device: that an app reads a raw key reap wrote, and keeps it.
