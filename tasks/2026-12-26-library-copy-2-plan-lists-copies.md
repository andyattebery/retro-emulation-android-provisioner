# Library copy, piece 2: `plan` lists the copies

## Status: In progress
Started: 2026-12-26 10:49 CST · Updated: 2026-12-26 11:05 CST
The docs and the plan are written, the plan is pre-flighted; the build is next.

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
  and artwork. Again right after: 2.9 s for system files. copy-library's own backlog says why: it opens every file of every set
  of every system, about 105,000, where the sets a copy sends have about 10,000.
- 2026-12-26 11:05 CST: the draft, with a stand-in tool replaying those two reports on the simulated device: every folder of the 41 systems is
  the one reap goes by, and nothing in the reports is outside the schema.

## Open / blocked
- The user's decision 2, asking the tool on every run: the design sends it back to them if a report takes minutes.
