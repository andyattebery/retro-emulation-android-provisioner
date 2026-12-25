# The review's findings in the config code and the device docs

## Status: Done
Started: 2026-12-25 16:40 CST · Updated: 2026-12-25 16:49 CST
A5 is settled in code and doc, C8 to C10 and the three stale lines are corrected, and the config code's faults that no test
noticed have tests. Both suites pass. On `claude/review-fixes-config-1beb6c`; the orchestration session merges.

## Goal
Fix what `tasks/2026-12-24-review-of-the-deadline-work.md` found in `src/reap/config/`, `docs/topics/configuration.md`,
`docs/topics/devices.md` and three task files: A5, C8, C9, C10, the three stale lines, and the planted faults of section E
that belong here. Other threads own `settings/`, `scan/` and `obtainium/`. No device.

## Findings
| finding | seen | done |
|---|---|---|
| A5, C8 | reproduced: with `chipsets: {snapdragon_865: {soc_models: [SM9999]}}` an RP5 is in no family, 0 systems, not 41 | a family's part numbers add up (`merge.py`); 41 again; the doc says so |
| C9, check 60 | S3's record, 11:41 and 12:31: a script gave `SettingsStep.apply` RetroArch's seven lines, on S3's branch. The RP5 run's, 13:51: `main`'s reap wrote the other ten looks, none seen in a game | the row says both |
| C10, the RP5's probe | `b3f10e9` changed the triggers and the retro pad's descriptor (`c575e8…` to `dc75af…`). The Nova's (`5c95258`) changed its triggers alone | the sentence names the descriptor |
| nit, `2026-12-23-system-set.md:40` | the user dropped the note (the orchestrator's record, 2026-12-24 00:38) | closed; its status line names the merge, `15f17a8` |
| nit, `2026-12-24-shader-s1-retroarch-scanner.md:5` | merged as `c5e51e4` | says so |
| nit, `2026-12-23-display-3-armsx2-hakux.md:252` | the run is done, merged as `99ef76d` | says so |
| E | it names no fault under `src/reap/config/`. The nearest is the set-name check on a real config, `src/reap/commands/common.py:45` | a test for it, and tests for faults of my own, below |

## Decisions
- **A5: a family's `soc_models` is the one list that adds.** The user, 2026-12-25, on a card: "Add to the list". Asked because it
  changes what a line written before means. Neither reap config found on the Mac has one. The options:
  1. The doc says to repeat the built-in numbers. No code, but leaving one out still takes a handheld's systems away, and
     a number reap adds later never reaches a config that repeats the list.
  2. The list adds (chosen). Its cost: one exception to "lists replace", and a built-in number can't be taken out or moved to a
     family of your own. What its profile sets can still be undone by your own values.
  3. A warning when a family loses a connected device's number. It reports the trap and leaves it there.
  4. A map from part number to family. No exception and a number could be moved, but every `chipsets:` block changes form, and a
     family's description needs another home. Not worth it for a move nobody has asked for.
- **`config show` names both tiers** for such a list, `built-in defaults + config.yaml top level`, since each gave part of it.
- **A number twice in one family is allowed,** as the code did already; the doc's "twice is an error" now says "in two".

## Progress
- 2026-12-25 16:40 CST: A5 reproduced with the shipped data and a made-up RP5.
- 2026-12-25 16:43 CST: 64 faults planted in `src/reap/config/`, one at a time, against the eleven test files nearest to it: 36
  caught, 28 passed. A run of the 28 against the rest of the suite was stopped, because the Mac was overloaded, so some of
  them may be caught by a test further away.
- 2026-12-25 16:45 CST: tests for 19 of the 28 and for `common.py:45`; each fault planted again fails a test. The other nine show in
  nothing a user sees: a source or a "yours" mark nobody reads, a check another check repeats, two `<<` keys in one map.
- 2026-12-25 16:46 CST: the docs and task files (`3c805fe`).
- 2026-12-25 16:47 CST: A5 built, its two tests failing first. 2497 passed, 1 skipped, on Python 3.13 and on 3.11, each in five shards.

## Open / blocked
Nothing. The backlog's A5 line is gone. Its line on the review's table C still names check 60's wording, which is done here; the other
rows are other threads', so the line goes when all are merged.
