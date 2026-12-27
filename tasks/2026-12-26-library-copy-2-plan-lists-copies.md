# Library copy, piece 2: `plan` lists the copies

## Status: Done
Started: 2026-12-26 10:49 CST · Updated: 2026-12-27 00:36 CST
Built and reviewed on `claude/mystifying-torvalds-b3eff5`; merged into `main`.

## Goal
Row 2 of `plans/2026-12-25-library-copy-design.md`, and only it: `library:` in the config, the caller of the copy tool and
the report's schema, the checks that the two tools agree, the fit arithmetic, `reap doctor`, `--no-library`, and `plan`
listing the copies. `apply` copies nothing yet and says so. Built against `tasks/2026-12-26-copy-library-interface.md`.

## Decisions
- **`library.artwork` and `systems.<system>.library.set` stay out:** row 5 of the design's pieces has both. A key that is
  accepted and does nothing would be worse than one refused.
- **The user's words stay the design's:** `card`, `set`, `games`, `system_files`, `artwork`. The caller alone knows the
  tool's: `sd`, `variant`, `roms`, `bios`, `media`.
- **Two steps now, not one:** `library files` before the settings step and `library games` last, as the design's flow has
  them, each with its own report. Pieces 3 and 4 then fill in `apply`.
- **`reap.library` sits at layer 4,** below the settings step, which reads its plan in piece 3. Where ES-DE keeps its
  artwork is the settings step's to say, so `pipeline.py` hands that in as a hook, as architecture.md asks.
- **The defaults of `copy` and `keep_free` are in code, not in `defaults.yaml`:** the design's rule is that the built-in data
  holds no `library` at all, and a test over it can then say so.

## Progress
- 2026-12-26 10:58 CST: read the design, the interface, copy-library's `docs/report.md` and `report.py`, the spec, the
  architecture, and the config, pipeline, commands and settings code.
- 2026-12-26 11:05 CST: docs written first (`docs/topics/library.md` is new). The code was drafted in a scratch copy and
  `plans/2026-12-26-library-copy-2-plan-lists-copies.md` written from it. Pre-flight: a script applied the plan's own code blocks to a
  fresh copy, task by task. Each task's tests failed before its code and passed after; the whole suite then gave 3,297 passed, 1
  skipped, on 3.13 and 3.11.
- 2026-12-26 11:05 CST: the report on the real library, for the 41 systems of `up-to-sixth-gen`. The device side was a stand-in `adb` over an empty
  folder, so no handheld was used and its share of the time isn't in these numbers. First run: 57 s for system files, 375 s for games
  and artwork. Again right after: 2.9 s and 254 s. copy-library's own backlog says why: it opens every file of every set
  of every system, about 105,000, where the sets a copy sends have about 10,000.
- 2026-12-26 11:05 CST: the draft, with a stand-in tool replaying those two reports on the simulated device: every folder of the 41 systems is
  the one reap goes by, and nothing in the reports is outside the schema.
- ~2026-12-26 11:07 CST: an Opus subagent built the plan's four tasks as written (`18a4d69` to `427a933`). Its questions led to `309e3d5`:
  a report that says nothing of a system asked about, or keeps another room free, is refused; an idle step's plan stays readable.
- 2026-12-26 11:17 CST: a fresh Opus review. It compared a config without `library:` before and after: same output, same adb commands. Fixed from it:
  "this device has no ES-DE" was said of an ES-DE reap doesn't set up; artwork was planned for the old folder when the same run
  changes `MediaDirectory` by `raw`; a library nobody could check still ended in `nothing to do`, and `by-hand` was silent; a missing
  games folder went unasked when artwork answered. Tests were added for the guards its mutations found untested. Left as it is: the
  schema takes a report that contradicts itself (the same folder twice, more to send than there is); copy-library makes none.
- 2026-12-26 11:17 CST: `reap plan`, `by-hand`, `apply` and `doctor` on the simulated device, the stand-in tool replaying the real reports. With
  900 GB free on the card: 19 systems' system files (356.3 MB), 37 systems' games (501.6 GB) and 23 systems' artwork (18.8 GB), each
  with the room it leaves. With 230 GB: the games are a problem, short by 281.9 GB. `doctor` says the command starts.
- 2026-12-26 18:22 CST: the branch is in `main` (`85eac85`). The user kept decision 2.
- 2026-12-26 18:54 CST: copy-library's thread reported its faster report, `c5cf070`, not merged there yet: 1 s and 12 s repeated, where
  it was 2 s and 253 s. `wc -c` opened every file; `stat` opens none. `format` stays 1 and the document is the same but for the free
  space. One difference: a file the library's machine can't read no longer refuses the report; it is counted, and the copy fails on it.
- 2026-12-27 00:36 CST: the faster report is in copy-library's `main`, pushed, on the user's "Merge and push" there.

## Names that differ from the design
The tool's `variant`, `sd`, `roms`, `bios`, `media` are the design's `set`, `card`, `games`, `system_files`, `artwork`: `reap.library.report` and
`reap.library.tool` map them, and nothing else sees the tool's.

## Not verified
The real tool started by reap (only its captured reports), a real handheld, ssh asking for a password, Ctrl-C while the tool
runs, Windows.

## Open / blocked
- Nothing here. The user answered decision 2 on 2026-12-26, "Every run, but faster": the speed-up is copy-library's, in the backlog.
