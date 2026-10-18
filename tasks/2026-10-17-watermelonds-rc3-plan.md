# Plan WatermelonDS's 0.8.0.rc3 triage

## Status: Done
Started: 2026-10-17 21:55 CDT · Updated: 2026-10-17 22:15 CDT
The plan is written: `plans/2026-10-17-watermelonds-rc3.md` (four tasks, the full code). The facts are in
`tasks/2026-10-17-watermelonds-rc3-facts.md`. The user reviews; the run starts on their word.

## Goal

The user ("write it", 2026-10-17): a plan that takes WatermelonDS's scanner through `0.8.0.rc3`, the release the
pack now picks, and accepts it. The triage was sized in `tasks/2026-10-17-watermelonds-rc3-measurement.md`: a
schema type for a multi-select element's string set; the DSi BIOS folder now inside a JSON profile string; two
reader fixes (a `_CALL` false positive on `context.getString(R.string…)`; a `readScore(key)` helper); four files
the sweep caught; one unread reason false at rc3; twelve new keys, two changed.

## Decisions

- **The user's, 2026-10-17:** a new type is added, not named `set` (I propose `string_set`, Android's own word);
  the DSi BIOS folder is modelled where rc3 keeps it (the active profile's `directoryUri` inside `dsi_profiles`),
  with no support for the legacy `dsi_bios_dir` location ("this app hasn't been run on a device. there is no need
  to support a migration"); the WFC settings folder is an untracked folder grant, not a place (the app creates
  `wfcsettings.bin` there itself), `wfc_settings_file` an ordinary string key; `screenshot_directory` likewise an
  untracked grant.
- **The plan carries the full code,** as the last four scanner plans did, and runs as they ran (memory
  `plan-execution-mode`): subagent-driven on a branch in a worktree, Opus throughout, a read-only pre-flight.

## Progress

- 2026-10-17 21:55 CDT: task file created; facts: an Opus subagent reads rc3's files (the repository's profile
  code and the profile model, `AndroidRAUserProfileStore.readScore`, the four sweep files, the input fragment,
  the changed screens) from the cached source; the controller reads reap's `bios`, `kind`, `_KINDS`, the
  schema's type list and the mover's `kept` shape.

- 2026-10-17 22:15 CDT: facts back (`tasks/2026-10-17-watermelonds-rc3-facts.md`, F1–F11: the profile JSON is one object with
  `profiles[]` and `defaultProfileId`; the DSi pick is launched in code by the custom-firmware fragment and persists
  its grant; `readScore(key)` reads `getLong(key, 0L)` with an `Int` fallback; the receiver and verifier are
  byte-identical to rc2; one unknown element tag on the screens). Plan written: Task 1 `string_set` in the schema
  and readers (a code `getStringSet` is `string_set`, compatible with a screen's `picker_uri`; a multi-select with
  entry values is loud); Task 2 the resource-read skip and `Helper` (token, kind, fixed or call-given default);
  Task 3 `BiosPick` in two shapes (screen or profile fragment), the fork's `Spec` at rc3 with its four new unread
  files and 71 made-up keys; Task 4 the real scan and accept (141 keys in 9 places expected). Self-review: the
  screen-test helper's real shape taken into Task 1's tests; the counts given as expectations.

## Handoff

For a fresh session, to **run `plans/2026-10-17-watermelonds-rc3.md`**.

1. **Read first:** `docs/spec.md` (Terms, feature 13, Maintenance), `docs/architecture.md`,
   `docs/topics/scanning.md` ("The two files for each app", Places, "Building or fixing a scanner", "Keeping up
   with releases"), then the plan's header, Design, Global Constraints and Review Focus, and its four tasks. The
   facts the plan's fixtures mirror are `tasks/2026-10-17-watermelonds-rc3-facts.md` (F1–F11, verbatim source) and
   the sizing is `tasks/2026-10-17-watermelonds-rc3-measurement.md`. The decisions are this file's Decisions. The
   run record whose mode this copies is `tasks/2026-10-16-scanner-sweep-run.md` (its ledger holds the worktree
   mechanics; the memory note `plan-execution-mode` too: EnterWorktree names the branch `worktree-<name>`, rename
   with `git branch -m`; the worktree guard refuses the SDD scripts, `awk`, compound commands, a `$(...)` value in
   an option position, and any command whose text holds the word "git" in heredoc prose, while plain
   `git log/diff/status` reads run fine; make the SDD workspace by hand, cut briefs with `sed -n` by the plan's
   line ranges, write files with the Write and Edit tools, build review packages as three plain `git log/diff`
   redirects, add task files by name, never `tasks/`; `cp` into the main checkout works; leave the worktree with
   ExitWorktree (keep) before any git aimed at `main`).
2. **Run as the plan's header says:** superpowers:subagent-driven-development, branch `watermelonds-rc3` from
   `main` in a worktree, one fresh Opus subagent per task and per review (memory `subagent-models`), a read-only
   Opus pre-flight that applies Tasks 1–3 verbatim in a scratch copy (excluding `.git`, `.venv`, `var`,
   `.superpowers`; no git commands in the copy) before Task 1 and runs the three offline scans the plan's header
   names (expected: melonDS `60 keys in 7 places; byte-identical` after every task; WatermelonDS rc2
   `129 keys in 9 places; byte-identical` after every task; WatermelonDS rc3 after Task 3 `141 keys in 9 places`,
   New 12, Changed 2, Gone 0). Task 4 needs the network. Each implementer commits on the branch under the user's
   standing words quoted in the plan's Global Constraints. Merging needs the user's word; "merge" means the merge
   only.
3. **The plan's baseline count B** is 738 passed, 1 skipped on `main` at `534f6ad` (both Pythons; the commits after
   it are notes and plans only).
4. **The rc3 source tree** for the pre-flight comes from the sweep worktree's git cache with `git archive` (the
   plan's header has the command; no network); if that worktree is gone, a shallow clone at the tag.
5. **Before the worktree is removed,** copy its uncommitted `tasks/` and `plans/` files to the main checkout, then
   ask. The `scanner-sweep` and `watermelonds-scanner` worktrees and branches from the last two runs still exist,
   both merged; removing them waits on the user's word.
6. **Then:** plan 3, the nightly run; then the settings step and the first routes (features 12 and 14). Parked: the
   `compare.py` report indent; the DI-wiring pin; a DataStore marker; the sweep run's deferred minors.

## Open / blocked

- A fresh session runs the plan (Handoff).
