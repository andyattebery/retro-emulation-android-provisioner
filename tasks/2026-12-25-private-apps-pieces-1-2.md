# Private apps, pieces 1 and 2: the run

## Status: In progress
Started: 2026-12-25 18:14 CST · Updated: 2026-12-25 18:14 CST
The plan is written; its pre-flight is running. Nothing is built.

## Goal
Plan and build pieces 1 and 2 of the approved design (`plans/2026-12-25-private-apps-route-design.md`): what an app's buttons
start as, and reading back a copy an app keeps of its settings. The orchestration session asked for it on 2026-12-25, after
merging the design into `main` (`e258660`). The plan is `plans/2026-12-25-private-apps-pieces-1-2.md`.

## Decisions
- **`main` brought into this branch as a fast-forward** (`6414f19`), on the orchestration session's word and the user's
  standing one in the run's record: workers may merge `main` into their own branches ("Yes, they may",
  `tasks/2026-12-22-gc-ps2-rp5.md:181`).
- **Four differences from the approved design,** each in the plan's own section with its reason: a copy with a plain
  location uses `at`; piece 2 adds only the facts something reads now; "which file is this install's own" moves to piece
  3a; a by-hand layout line names every slot.
- **The plan carries the code of the schema, the step and the format handler, and a specification for the three
  scanners** (the places, keys, defaults and pins each must produce, and its scanner problems), not their code: a scanner
  is written against its own readers, which its implementer reads.

## Progress
- 2026-12-25 18:14 CST: `main` merged in (fast-forward). Read as they are now: `appdata/scan.py`, `appdata/mapping.py` (Binds, Mapping,
  check_mapping), `settings/wanted.py`, `settings/raw.py`, `settings/step.py` (how a step for you is kept, listed and
  asked), `settings/files.py` (Reads), `settings/formats.py` (Document), `scan/compare.py`, `commands/by_hand.py`; the three
  apps' default maps in their sources. The source caches copied into this worktree's `var/sources`. Plan written.

## Open / blocked
- The pre-flight's findings.
