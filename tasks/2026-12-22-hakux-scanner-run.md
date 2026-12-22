# Run: hakuX's scanner and mapping

## Status: Done
Started: 2026-12-22 14:13 CST · Updated: 2026-12-22 14:26 CST
Built, reviewed and ready to merge on `claude/hakux-scanner-6a392e`.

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
- **Ruling, review finding 2 (Important):** the by-hand text changes from the approved design's wording, because it told
  someone with a Nova to break a right layout. Decision 2, by hand, stands. Cost if wrong: one line of text.
- **Ruling, findings 5 to 7 (graded Minor):** fixed in the same pass, not deferred. 5 and 7 made sentences in the code and
  docs false, and 6 would have stopped a scan with a wrong reason. Each code fix had a failing test first.
- **Ruling, findings 3 and 4 (Minor):** left to the backlog. Both are in the settings step, which the Dolphin step thread
  owns, and 3 reaches melonDS too. Cost: after a change of controller mode, nobody is told to check hakuX's buttons; and
  on a first run the two lines are in the wrong order.

## Progress
- 2026-12-22 14:14 CST: Task 0: `main` (`ff90b3b`) merged as `5ed479c`; 1209 passed, 1 skipped on 3.14 and 3.11, the plan's B.
- 2026-12-22 14:14 CST: Task 1: the six failures the plan expects, then 132 passed; 1215 passed, 1 skipped on both Pythons; melonDS 2.0.1
  and WatermelonDS 0.8.0.rc3 reproduce with `--reviewed`.
- 2026-12-22 14:15 CST: Task 2: the import error the plan expects, then 42 passed; 1257 passed, 1 skipped on both Pythons.
- 2026-12-22 14:15 CST: Task 3: the three failures the plan expects; hakuX v1.3.0 (`a90f01e`) scanned from GitHub and accepted, 35 keys in
  4 places, the plan's sha256; `--reviewed` reproduces for hakuX, melonDS and WatermelonDS; 1260 passed, 1 skipped on both.
- 2026-12-22 14:26 CST: the final review by a fresh subagent on Opus: 0 Critical, 2 Important, 6 Minor. Fixed: both Important, and
  Minor 5, 6 and 7. Minor 8 went into "For the merge", 3 and 4 to the backlog. Eleven tests failed first, then passed.
  **1269 passed, 1 skipped on 3.14 and on 3.11.** hakuX v1.3.0, melonDS 2.0.1 and WatermelonDS 0.8.0.rc3 reproduce with
  `--reviewed`. 31 ways of breaking the code are each caught by a test. The branch merges into `main` (`4b7fda4`) with no
  conflict, by `git merge-tree`.

## Summary
- **Naming:** `hakux` is the app's key everywhere: the catalog, `SCANNERS`, both data files. The scanner's names follow
  `watermelonds.py`'s (`SOURCE`, `PACK_ID`, `SPEC`, `BEYOND`, `newest`, `scan`).
- **Structure:** the module is over `android.py` alone and takes nothing from the melonDS family. No schema change, no
  code under `src/reap/settings/`.
- **Leftovers:** four backlog lines from this run and its plan; the shared docs' sentences are in the research file, "For the
  merge", and until they are written `scanning.md`'s and `settings.md`'s counts of apps are one short.
- **Goal:** met, except for what a device shows: checks 40 to 45. Until the ROM-folder rule merges, `plan` names `ROMs`.

## Open / blocked
- The merge into `main` is the orchestrator's, on the user's word.
