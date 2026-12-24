# Display: the order its branches merge in

## Status: Done
Started: 2026-12-23 12:12 CST · Updated: 2026-12-23 23:48 CST
The order was set and followed for the display branches: plan 1, this thread's documents, the review and plan 2 are in
`main`; plan 3 is building. The orchestration session ("Orchestrator 2") took the order over for every branch on
2026-12-23, on the user's word to it, and its "Merge order" section in `tasks/2026-12-22-gc-ps2-rp5.md` is the one that
stands. This thread merged nothing into `main`.

## Goal

The user, 2026-12-23: "you handle the order the merges should be done in". Five display branches are waiting. Set the
order they go into `main` in, from how they actually conflict, and tell each session its part.

## Decisions

- **The order:**
  1. `claude/sad-goldwasser-6a9925`, display plan 1 (screen facts), built. It is level with `main` and merges
     clean, so it goes first and nothing built has to be merged twice.
  2. `claude/display-research-6a517d`, the research and the approved design, documents only. It conflicts with
     `main` in `tasks/backlog.md` alone; this thread merges `main` into it first, once plan 1 is in.
  3. `claude/display-design-review-d615d1`, the design's review, documents only. The design cites it. It was cut from
     the design branch, so it follows it.
  4. `claude/keen-curran-2933d7`, display plan 2 (native sizes), when its run closes. It conflicts with plan 1 in six
     files, so it merges `main` into itself after steps 1 to 3, keeps both sides, and reruns both suites.
  5. `claude/nice-vaughan-4d550f`, display plan 3 (ARMSX2 and hakuX), which is a plan today, not a build. Once the
     user approves the plan and step 4 is in, it merges `main` into itself, builds (its 1x sizes need plan 2's
     reader), and then goes in.
  6. Display plan 4 is written from `main` after step 5, on a new branch.
- **Why plan 1 before the documents:** the documents conflict with plan 1 in `tasks/backlog.md`. Whichever goes second
  resolves it. The document branch is mine and has no tests to rerun, so it goes second.
- **Why plan 2 after plan 1 and not before:** plan 1 is finished and level with `main`; plan 2 is still in its last
  fix round. The one that merges second resolves the six files.
- **This thread merges nothing into `main`.** The orchestration thread does that, on the user's yes for each.

## Progress

- 2026-12-23 12:13 CST: read each branch against `main` (`35d8fc2`) and trial-merged each pair with `git merge-tree --write-tree`,
  which changes no branch:

  | pair | result |
  |---|---|
  | `main` + plan 1 | clean; plan 1 is 10 ahead, 0 behind |
  | `main` + plan 2 | clean; 22 ahead, 19 behind |
  | `main` + plan 3 | conflict in `tasks/backlog.md` only; 3 ahead, 19 behind; 4 files, none code |
  | `main` + the design branch | conflict in `tasks/backlog.md` only; 9 ahead, 78 behind; 7 files, none code |
  | `main` + the review branch | clean; 8 files, none code |
  | plan 1 + plan 2 | conflicts in `docs/spec.md`, `docs/topics/scanning.md`, `src/reap/appdata/__init__.py`, `tests/test_appdata.py`, `tests/test_builtin_data.py`, `tests/test_scan_cli.py` |
  | plan 1 + plan 3 | conflict in `tasks/backlog.md` only |
  | plan 2 + plan 3 | clean |
  | plan 1 + the design branch | conflict in `tasks/backlog.md` only |
  | plan 2 + the design branch | clean |

  The system-files branch is already in `main` (`90a9353`), so plan 4 no longer waits on it.
- 2026-12-23 12:13 CST: sent the order to the orchestration thread and to the three plan sessions.
- 2026-12-23 12:15 CST: the user said this thread may merge `main` into its own branch for step 2 ("Yes, merge main in", to "Once plan 1 is
  in main, may I merge main into my own branch"). Plan 1 isn't in `main` yet (`main` is at `45ca5af`), so nothing is
  merged; asked the orchestration thread to say when it is.
- 2026-12-23 12:19 CST: the orchestration thread reported plan 1 merged as `0818337`, which is so (`claude/sad-goldwasser-6a9925` is an
  ancestor of `main`, at `9df816e`). Merged `main` into this branch on the user's "Yes, merge main in". One conflict,
  in `tasks/backlog.md`: two lines added at the end of "Waits on the user", both kept. Two of this thread's backlog
  lines dropped as done (the three models' screens, which plan 1's own line now carries; the format-number rule, which
  is in `docs/topics/scanning.md`), and one rewritten (plans 2 to 4). 2,240 passed and 1 skipped on Python 3.13 and on
  3.11, the same as `main`. The branch differs from `main` in 8 files, none of them code.
- 2026-12-23 12:20 CST: a new orchestration session, "Orchestrator 2: reap goal and display merges"
  (`local_f57eebd2-b1fc-4ebb-9d61-adc8425f7781`), says it took over from "Project status", which ran out of context. It
  has checked step 2 itself (this branch at `c5b319e`, a clean dry-run merge, 8 files and none code; the review branch
  clean on top) and will ask the user for steps 2 and 3. It asks for one message when a later display branch is ready
  for `main`, since the plan threads' notes reach this thread and not it. My own report of step 2 to the old
  orchestration thread was refused by auto mode and never sent; the new one didn't need it.
- 2026-12-23 ~13:00 CST: the orchestration session took over the order for all unmerged branches and asked this thread
  to stop asking the user about merges and not to commit until its branch was in. It merged this branch as `c985fe5`.
- 2026-12-23 23:48 CST: plan 2 is in `main` too (`8ec8798`, checked here: Genesis Plus GX's stored facts carry `native`). Closed.

## Open / blocked

- Nothing here. Plan 3's merge and plan 4 are the orchestration session's to place.
