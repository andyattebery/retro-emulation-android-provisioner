# P2 refactor: split `android.py`, `appdata.py`, `step.py`

## Status: In progress
Started: 2026-12-22 12:58 CST · Updated: 2026-12-22 13:02 CST
Baseline taken; splitting `scan/apps/android.py` first.

## Goal
Piece P2 of `plans/2026-12-22-gc-ps2-rp5.md`: three modules split with no change in behaviour, so the four scanner
threads and two settings threads stop editing the same files. The backlog lines it completes: "2026-10-17 impl-07,
updated 2026-10-19 impl-06" (split `reap.appdata`), "2026-10-16 watermelonds-scanner → the next `preferences` app's
scanner" (generic Android readers out of the melonDS-family module), "2026-11-09 impl-09 final review → the next
plan that touches them, as its first commit" (split `step.py` and `appdata.py`, fold the "no folder known" note).

Done: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q` pass with the baseline count;
`tests/test_architecture.py` passes; one commit per module on `claude/refactor-split-a694be`; the old-to-new map
below; the completed backlog lines removed.

## Baseline (main at 9a34a4a)
- Python 3.13: 1208 passed, 1 skipped.
- Python 3.11 (`--isolated`): 1208 passed, 1 skipped.

## Decisions

## Old-to-new map

## Progress
- 2026-12-22 13:00 CST — read CLAUDE.md, spec.md, architecture.md, the three backlog lines and the watermelonds
  final-review ruling (Final Minor 8: "split generic readers from melonDS-family places; helpers into the `Spec`").
  Baseline taken on both Pythons.

## Open / blocked
