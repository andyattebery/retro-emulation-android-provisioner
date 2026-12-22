# Run: hakuX's scanner and mapping

## Status: In progress
Started: 2026-12-22 14:13 CST · Updated: 2026-12-22 14:15 CST
All tasks of `plans/2026-12-22-hakux-scanner.md` built on `claude/hakux-scanner-6a392e`; the final review is next.

## Goal
Build the plan's three tasks: the generic readers' constant defaults, hakuX's scanner, its stored scan and mapping. End
ready to merge: both suites pass, and hakuX, melonDS and WatermelonDS reproduce their stored scans.

## Decisions
- **The merge of `main` into this branch.** The orchestrating thread asked the user "May worker threads merge `main` into
  their own branches whenever they need to, or should they ask each time?"; the user's reply there was "Yes, they may"
  (2026-12-22, read in that thread's transcript before merging). It covers `main` into this branch, not merging into
  `main`, pushing or rebasing.
- **Inline, with one fresh review at the end,** as the plan recommends and the orchestrator agreed: three small tasks whose
  code had already run.
- **`tasks/backlog.md`'s conflict:** both sides' new lines kept; the impl-09 line on splitting `step.py` and `appdata.py`
  stays removed, since the refactor did it.

## Progress
- 2026-12-22 14:14 CST: Task 0: `main` (`ff90b3b`) merged as `5ed479c`; 1209 passed, 1 skipped on 3.14 and 3.11, the plan's B.
- 2026-12-22 14:14 CST: Task 1: the six failures the plan expects, then 132 passed; 1215 passed, 1 skipped on both Pythons; melonDS 2.0.1
  and WatermelonDS 0.8.0.rc3 reproduce with `--reviewed`.
- 2026-12-22 14:15 CST: Task 2: the import error the plan expects, then 42 passed; 1257 passed, 1 skipped on both Pythons.
- 2026-12-22 14:15 CST: Task 3: the three failures the plan expects; hakuX v1.3.0 (`a90f01e`) scanned from GitHub and accepted, 35 keys in
  4 places, the plan's sha256; `--reviewed` reproduces for hakuX, melonDS and WatermelonDS; 1260 passed, 1 skipped on both.

## Open / blocked
