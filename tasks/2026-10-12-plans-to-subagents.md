# Switch impl-02..04 to subagents on branches

## Status: Done
Started: 2026-10-12 17:29 CDT · Updated: 2026-10-12 17:32 CDT
The three plans' run headers and Git lines say subagents on stacked branches, with per-task commits authorized.

## Goal

The user: "impl-02, impl-03, impl-04 should be changed to be executed by sub agents and in branches".
The plans still said "main session, executing-plans, not subagents" and "work on `main`, no branches".

## Decisions

- **Stacked branches, one per plan:** `impl-02-pack-and-install` from `main`; `impl-03-retroarch-cores`
  from impl-02's branch; `impl-04-obtainium` from impl-03's (or from `main` once the earlier one is merged).
  Why: each plan's Prerequisite names the one before it (impl-03: "impl-02 is complete"; impl-04: "impl-03
  is complete").
- **Per-task commits are not yet authorized.** superpowers:subagent-driven-development's implementer commits
  per task by design, but "in branches" doesn't say commits are allowed. The Git line now says: get the
  user's word before Task 1 and quote it in each implementer's brief.
- **Rejected: relabelling the commit steps** from "Commit (only with authorization)" to "Commit on the plan
  branch" (sed over all three plans). The auto-mode classifier denied it as removing an authorization gate.
  It was right: the user hasn't granted per-task commits. Labels left as they were.
- **Device steps come back to the main session:** impl-03 and impl-04 Task 5 Step 5 ("Try it on a real
  device"). A subagent can't wait for the user's "ready". Task 5's subagent does Steps 1–4 and 6, so Step 5
  runs after the commit, and any fix it needs is a further commit. impl-02 has no device step (Task 17 is
  network only).
- **plans/ is git-ignored**, so a worktree has no copy of the plan. The header says to use the main
  checkout's path.
- **Worktree directory isn't ignored** (`git check-ignore` matched only `.superpowers/sdd/`). The worktree
  skill would add it to `.gitignore` and commit on `main`; the header says that needs the user's word.

## Progress

- 2026-10-12 17:29 CDT: read the three plans' headers, Git lines, device steps; the SDD and worktree skills'
  setup sections; impl-01's run file and the two memories.
- 2026-10-12 17:31 CDT: edited line 3 (run header, plus device-step note in 03/04) and the Git line in
  impl-02 (:30), impl-03 (:31), impl-04 (:35). Grep for "useful by itself|no branches|main session|
  executing-plans|Not with subagents" in the three plans: no hits left. Task 5 in 03/04 has Steps 1–6 as
  the header assumes. Memory `plan-execution-mode` and impl-01's run file updated.
- 2026-10-12 17:32 CDT: the user authorized per-task commits: "yes they can. the sub agent approach doesn't
  work without it". Recorded in all three Git lines (checked by grep), and in memories
  `git-main-useful-commits` and `plan-execution-mode`. Commit-step labels unchanged; the brief carries the
  quote.

## Open / blocked

- None. impl-02 waits for the user to start it.
