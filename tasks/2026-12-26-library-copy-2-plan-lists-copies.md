# Library copy, piece 2: `plan` lists the copies

## Status: In progress
Started: 2026-12-26 10:49 CST · Updated: 2026-12-26 10:58 CST
Design, interface and code read; docs next.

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

## Open / blocked
- The report's time on the real library: to measure.
