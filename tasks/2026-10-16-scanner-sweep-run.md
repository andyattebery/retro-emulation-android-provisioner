# Run the scanner-sweep plan

## Status: Done
Started: 2026-10-16 22:32 CDT · Updated: 2026-10-17 10:20 CDT
Merged into `main` as `534f6ad` (branch `scanner-sweep` at `dc82a05`, 9 commits over `a817a9f`): all four tasks
done and reviewed, the final review's wave in and re-reviewed clean, WatermelonDS's stored scan regenerated at
its reviewed commit by the user's choice (c); 738 passed, 1 skipped on `main`. This file is untracked in the
main checkout and the worktree; the worktree and branch stay until the user says. Next: rc3's triage.

## Goal

Run `plans/2026-10-16-scanner-sweep.md` as its header and the Handoff in `tasks/2026-10-16-scanner-coverage.md` say:
superpowers:subagent-driven-development, branch `scanner-sweep` from `main` (`a817a9f`) in a worktree under
`.claude/worktrees/`, one fresh Opus subagent per task and per review, a read-only Opus pre-flight that applies
Tasks 1–3 in a scratch copy before Task 1, runs both scanners offline on the two clones, and makes the plan's first
measurement (melonDS's `SettingsBackupManager.kt` at `2.0.1`). Four tasks: the `Tree`; the sweep and `BEYOND`; the
two `Spec`s with the receiver as a code file; the re-accept and docs (Task 4 needs the network). Merging needs the
user's word. Before the worktree is removed, copy its uncommitted `tasks/` and `plans/` files to the main checkout,
then ask.

## Decisions

- **Every subagent on Opus** (memory `subagent-models`). Implementers commit on the branch under the user's
  standing words quoted in the plan's Global Constraints.
- **Branch and worktree** under the user's "continue" on the Handoff ("branch `scanner-sweep` from `main` in a
  worktree"); EnterWorktree made `worktree-scanner-sweep`, renamed with `git branch -m`.
- **The two clones** the plan header names both still exist (checked 22:32 CDT), so no re-clone.
- **Rulings** are in the SDD ledger (`.superpowers/sdd/2026-10-16-scanner-sweep/progress.md`, ignored); they are
  copied below at the end of the run and listed in the final message.

## Progress

- 2026-10-16 22:32 CDT: task read; `main` clean at `a817a9f` (docs and plans only above the Handoff's `eb781b9`);
  the `watermelonds-scanner` worktree and branch still present (merged; removal waits on the user); both clones
  present. Worktree `.claude/worktrees/scanner-sweep` on branch `scanner-sweep` at `a817a9f`; baseline in the
  worktree 710 passed, 1 skipped (3.13) = B. SDD workspace `.superpowers/sdd/2026-10-16-scanner-sweep/` made by hand
  (ledger, `plan-path`, `.gitignore` `*`); briefs cut with `sed -n` (Task 1 = plan 100–393, Task 2 = 396–630,
  Task 3 = 633–861, Task 4 = 864–922).

- 2026-10-16 22:41 CDT: conflict scan written to the ledger (21 rows): one defect by reading, in Task 3: the
  made-up trees hold four of the unread paths as unmarked fixtures (the General, Input and Video fragments, the
  preference helper), and the brief's stub comprehension either overwrites them (breaking `screens()`) or leaves
  them unmarked (failing the test that asserts every unread file is marked). Ruling R-1: a fixture the tree holds
  gains the marker in the real file's shape (a change-listener line in the fragments, a `SharedPreferences` line in
  the helper); only a path the tree lacks gets the stub. Two wording rulings: R-2, Task 1 also updates
  architecture.md's Testing-seams "app source" row and drops cli.py's unused `Callable`; R-3, Task 3's tests use
  `android.PKG`. Seven measurements left to the pre-flight (M1 the backup manager's branch; M2 `--refetch` over
  `file://`; M3 the sweep on both clones; M4 the `include` shapes; M5 the 129th key; M6 the receiver's setters on
  screen keys; M7 counts). Pre-flight (Opus, read-only, scratch copy without `.git`) dispatched.

- 2026-10-16 22:58 CDT: pre-flight back (workspace `preflight.md`). Tasks 1–3 apply with three corrections: a real
  bug in Task 1's `fetch_files` (the first blob-less fetch stores `partialclonefilter=blob:none` for the remote and
  `--refetch` inherits it, so the brief's one-go fetch brings no blobs; `--no-filter` fixes it and the brief's own
  test pins it); android.py's docstring still said `scan(spec, read)`; WatermelonDS's docstring keeps the sentence
  that the DLDI SD folder and shader root aren't places. Suite 710 → 715 → 725 → 730 on both Pythons; melonDS
  byte-identical; WatermelonDS 129 keys in 9 places with the sweep quiet; 17 of 17 and 28 of 28 marked files
  covered; the receiver's 13 setters on 12 keys all land on screen keys. M1: melonDS's `SettingsBackupManager.kt`
  names no key outside `restore`'s loop, so it is `Unread`, and melonDS isn't re-accepted. One finding beyond the
  measurements: `SoftInputBehaviourPreferencesFragment.kt` names no screen and is parsed as an editor in both apps,
  so its unread entry is dead with a false reason; dropped from both lists (P-5). Rulings P-1..P-6 in the ledger.
  Task 1 dispatched (Opus) at `a817a9f`.

- 2026-10-16 23:08 CDT: Task 1 implemented: `f4e1ea9` (`scan/tree.py`; the cache's `paths` and `fetch_files` with
  `--no-filter`; every scanner's `scan(tree)`; the CLI's `GitTree`; the test helpers as `DictTree`s; the two doc
  rows; the task file); 715 passed, 1 skipped on 3.13 and 3.11. The implementer re-measured the fetch fix. One
  observation for the reviewer: the git-backed and the made-up `paths` differ on a prefix without a trailing `/`;
  no caller passes one. Review running.

- 2026-10-16 23:13 CDT: Task 1 reviewed: spec compliant (the new module, tests and `paths` match the brief
  character for character; every caller of the changed signatures updated, 222 test calls counted; no trailers),
  Approved, no Important. Four minors pulled into a fix round by ruling: the one-go fetch never checks it brought
  anything (a no-op fetch leaves the sweep on lazy downloads, silent); the git-backed and made-up `paths` disagree
  on a prefix without a trailing `/` (the pathspec made the brief's filter dead); an unfetched repository reports
  "git isn't installed"; scanning.md's "a commit already in the cache isn't fetched again" is now false for the
  one-go fetch. Two deferred: submodule gitlinks in `ls-tree` (Task 2's reviewer checks the clones); the git
  version floor in the docs (Task 4). Fix round 1 running.

- 2026-10-16 23:18 CDT: Task 1 fix round 1 (`8caea3c`): the one-go fetch re-checks for missing objects after the
  fetch and fails loud if the files didn't arrive (pinned by a runner that swallows the refetch); the git-backed
  `paths` lists the whole tree and filters by text, so both trees mean the same by a prefix; the never-fetched
  guard; scanning.md's clause. 716 passed, 1 skipped on both Pythons. Scoped re-review running.

- 2026-10-16 23:21 CDT: Task 1 complete (`a817a9f..8caea3c`, re-review clean: all four addressed, no new breakage;
  the moved-ref case now errors instead of falling back to lazy reads, consistent with the moved-tag rule). Two
  more deferred minors: scanning.md's list of scanner problems doesn't name a source whose files didn't arrive
  (Task 4's docs); the plan copy's Step 7 block is pre-fix (the final wave). Task 2 dispatched (Opus) at `8caea3c`.

- 2026-10-16 23:34 CDT: Task 2 implemented: `7769a8c` (`Unread`, the five `Spec` fields, `sweep`, the two-line
  constant, `BEYOND` on every scanner with the registry test, 9 reader tests, the task file); 726 passed, 1 skipped
  on both Pythons. The implementer's `BEYOND` rule dropped three of the brief's twelve lines it couldn't confirm
  from a docstring or a place (ES-DE's `es_input.xml`, PPSSPP's `lang.ini`, WatermelonDS's
  `controller_config.json`); it also flags that `_INCLUDE` reads one module per `include()` call, silent on a
  multi-argument include. Review running.

- 2026-10-16 23:50 CDT: Task 2 reviewed: the code is the brief's verbatim and well tested; three Important, all
  plan- or ruling-mandated holes in "never silently": the provider modules (`AppModule.kt`, the named-file
  modules) are in the parsed set but read only for their opener, so a getter a release adds there would vanish
  (fix: a marked opener-only file holding a getter or setter is a scanner problem); a multi-argument `include` or
  a module with no `src/` is skipped silently (fix: every `include(` call yields one module, every module yields a
  set, else a scanner problem); ES-DE's `BEYOND` lost its binds file to the confirmability rule (fix: the
  docstring names `es_input.xml` and its real writer, InputManager, and the line returns). Two minors pulled in:
  `__post_init__` rejects a non-lower-case marker and a set in both lists; a `.java` test case. The reviewer's
  clone checks close Task 1's submodule minor for today's releases: both apps' submodules are native code under
  `cpp`. Fix round 1 running.

- 2026-10-16 23:49 CDT: Task 2 fix round 1 (`9f0d6ff`): the sweep takes the parsed and the opened files apart and
  is loud on a getter in an opened file, on an include it can't read, and on a module with no source set; ES-DE's
  binds file back in `BEYOND` with its real writer named; the two `Spec` checks; the `.java` case. 730 passed, 1
  skipped on both Pythons. Carried to Task 3: one stub file per non-app module in the made-up trees (the module
  rule would fire otherwise). Carried to Task 4: scanning.md's sweep paragraph names the new loud cases. Scoped
  re-review running.

- 2026-10-16 23:54 CDT: Task 2 complete (`8caea3c..9f0d6ff`, re-review clean: all five addressed; the re-reviewer
  probed 21 include and opener shapes). One new minor, a silent-miss shape (`_INCLUDE` unanchored, so a word
  ending in `include` can cancel an unreadable include), carried into Task 3 as a one-character fix with an
  assertion rather than a fix round. Task 3 dispatched (Opus) at `9f0d6ff` with its rulings: the `Unread` branch
  for the backup manager; no entry for the soft-input fragment; the marked fixtures; one stub per non-app module;
  the `beyond` confirmability rule; `android.PKG`; the receiver comment's "13 writes on 12 keys".

- 2026-10-17 00:06 CDT: Task 3 implemented: `c691315` (both `Spec`s sweep; the receiver a code file; the backup
  manager an unread entry; the made-up trees with the settings file, the marked fixtures, the module stubs and the
  receiver fixture; five tests; the `_INCLUDE` anchor; the task file); 735 passed, 1 skipped on both Pythons.
  Offline: melonDS byte-identical (60 keys in 7 places); WatermelonDS 129 keys in 9 places, exactly the receiver's
  key added, the sweep quiet with 17 and 28 marked files all parsed or listed. Review running against the clones.

- 2026-10-17 00:15 CDT: Task 3 reviewed: the code matches the brief and holds against the clones (every real
  source set classed; all 22 unread paths exist and are marked; the receiver's 13 setters on 12 keys all land on
  stored screen keys). Two Important, both plan-mandated reason strings that misdescribe their files: the General
  and Input fragments write nothing (only the fork's Video fragment writes a key by literal, one the repository
  reads and the stored scan holds, checked); three of five migrations don't rename (one resets folder keys, one
  trims a user name). Ruling: per-file true reasons. Pulled in: the helper's reason, a test on melonDS's stub
  comprehension, the tree docstring. Deferred: `BACKUP_MANAGER` defined in both app modules; the receiver
  fixture's flattened nesting; the fixture's `rootProject.name` line. Fix round 1 running.

- 2026-10-17 00:19 CDT: Task 3 fix round 1 (`31eca7f`): every unread reason says what its file does, each checked
  against both clones; melonDS's test now checks its own unread fixtures are marked; the tree docstring. 735
  passed, 1 skipped on both Pythons; both offline runs unchanged. Scoped re-review running, verifying the reasons
  against the clones.

- 2026-10-17 00:23 CDT: Task 3 complete (`9f0d6ff..31eca7f`, re-review clean: all 12 changed reasons verified
  against both clones' files and screen XMLs). Three wording refinements of my own reason strings carried to the
  final wave (the fork's General fragment also reads `ra_hardcore_enabled` by literal, a key another screen
  declares; the helper reads any bound element, not only picks; the Input fragments' `.value` assignment is an
  element write that stores nothing new). Task 4 dispatched (Opus) at `31eca7f`: the network run, with five doc
  items beyond the brief's three.

- 2026-10-17 00:31 CDT: Task 4 blocked on the network run: the pack's pick for WatermelonDS has moved to
  `0.8.0.rc3` (`9bd6a0d`), and its scan stops on a `MultiSelectListPreference` element in `pref_input.xml`, which
  the readers don't know. The reviewed commit (`6f716d7`) differs from the stored scan by exactly the predicted
  key; melonDS, RetroArch, ES-DE and PPSSPP reproduce. `accept` takes only the newest release, so rc2 can't be
  re-accepted through the CLI. Ruling: the re-accept is the user's scope call (take on rc3 now: a reader case
  and a schema type for a set of enum values, plus four new marked files; or re-accept rc2 outside the CLI; or
  neither). The docs and the task file proceed and are committed; the data files wait; a read-only measurement
  sizes the rc3 triage for the user.

- 2026-10-17 00:42 CDT: Task 4's docs committed (`3c6b264`: the sweep is built; the fetch clause, the git 2.36
  floor, the four other loud cases, the receiver as a code file in the Starting-facts row, the architecture row;
  the task file with every output line, Status: Blocked); 735 passed, 1 skipped on both Pythons; review running.
  The rc3 measurement is back (`.superpowers/sdd/2026-10-16-scanner-sweep/rc3-measurement.md`): rc3 is a GitHub
  release published 2026-10-16 21:18 CDT, during this run. The sweep caught four new marked files, each a loud
  scanner problem. The triage needs two decisions of the user's (a schema type for a multi-select element's string
  set; the DSi BIOS folder now inside a JSON profile string), two reader fixes (a false positive on
  `context.getString(R.string…)`; a `readScore(key)` helper), the four files, one unread reason false at rc3, and
  12 new keys, 2 changed, 0 gone, 0 broken.

- 2026-10-17 01:03 CDT: final whole-branch review (Opus) back: With fixes. The reviewer re-counted every case set
  itself and probed 21 made-up shapes; on both real releases no marked file is unlisted and every build shape
  tried is loud; rc3 gave the sweep 4 true positives, 0 false. Two Important: the branch leaves WatermelonDS's
  scanner and its stored scan out of step (scanning.md says they belong in one commit) — the user's decision,
  below; the triage table contradicts the sweep (an unread entry doesn't clear a getter in an opened file; no
  rows for the build-shape problems) — the wave. Eleven minors, most pulled into the wave by ruling: the one-go
  fetch comes before the lazy reads; melonDS reads its backup manager as a code file with `restore` skipped
  (byte-identical; reverses P-4, since a later key there is then loud, not silent); the sweep reports every
  file at once with line numbers and names the marker that matched; `includeBuild` is loud; RetroArch's `BEYOND`
  names its private preference; the git floor is 2.45; the residual says type inference can hide the marker;
  the plan copy carries the run's corrections with its boxes ticked. Parked: a moved ref during the refetch reads
  as "didn't arrive" (a race of seconds); `Tree.reads` has no consumer; three nits. The wave dispatched (one
  fresh Opus implementer) at `3c6b264`.

- 2026-10-17 01:28 CDT: the final fix wave (`ede4a38`): the sweep reports every unlisted file and opened-file
  getter at once, with line numbers, naming the marker; the one-go fetch comes before the lazy reads;
  `includeBuild` is loud; melonDS reads its backup manager as a code file with `restore` skipped (byte-identical),
  and `BACKUP_MANAGER` lives in `android.py`; RetroArch's `BEYOND` names its private preference; the triage table
  split into rows that match the sweep; the git floor 2.45; the residual names type inference; the two reason
  wordings; the plan copy with the run's corrections and its boxes ticked. 738 passed, 1 skipped on both Pythons;
  both offline runs unchanged. The implementer also reworded the spec's promise from "touches that mechanism" to
  "bears that mark", for the re-reviewer to judge. Scoped re-review running.

- 2026-10-17 01:40 CDT: the wave's re-review clean (all 28 items; the spec's "bears that mark" judged right; no
  new Important breakage). Parked: `compare.py`'s report indents only a multi-line problem's first line (a
  one-line fix); the spec's promise sentence is a shade stronger than the code for opener-only files (quiet
  unless they hold a getter); two word nits. Run finished at `ede4a38`. This file copied to the main checkout's
  `tasks/`; the SDD ledger appended below so it goes with the worktree.

- 2026-10-17 10:17 CDT: the user: "1. Do c 2. Then merge". Option (c) dispatched (Opus): the stored scan
  regenerated at the reviewed commit `6f716d7` through `save_stored`, the mapping's `reviewed` line unchanged;
  then the merge from the main checkout.

- 2026-10-17 10:20 CDT: (c) done: `dc82a05` (the stored scan regenerated at `6f716d7` through `save_stored`
  after `tag_release`'s re-check and `compare`'s Broken check: exactly one added line, the receiver's key; the
  mapping untouched; `scan watermelonds --reviewed` reproduces, exit 0; `scan watermelonds` still stops on rc3 as
  expected; 738 passed, 1 skipped on both Pythons; Task 4's task file Done; the plan copy's Step 1 ticked). Two
  plan-copy lines are stale and left (`:1044` "once it runs"; Task 4's Files list says `accept` generates the
  mapping). Branch at `dc82a05`, 9 commits over `a817a9f`. Merging next, from the main checkout.

- 2026-10-17 10:20 CDT: merged under the user's "Then merge": ExitWorktree (keep), `main` clean at `a817a9f`
  apart from another session's untracked impl-07 files, `merge-tree` clean, `git merge --no-ff scanner-sweep` →
  `534f6ad`; suite on `main` 738 passed, 1 skipped. Run done.

## Open / blocked

- **Committing this run file and the rc3 measurement** (the plan copy's header points at this file) waits on
  the user's word; "merge" covered the merge only.
- **Removing the `scanner-sweep` and `watermelonds-scanner` worktrees and branches** waits on the user's word.
- **rc3's triage:** a plan of its own (`tasks/2026-10-17-watermelonds-rc3-measurement.md`); the nightly run
  (plan 3) would have opened its issue.
- **Removing the worktree and branch** waits on the user's word; the `watermelonds-scanner` worktree and branch
  from the last run are still there too.
- **The user's decision:** WatermelonDS's re-accept, now that the pack's pick is `0.8.0.rc3`. The branch holds
  the scanner change without its stored scan, which scanning.md forbids in one commit, so it shouldn't merge as
  is. Options: (a) hand-add the one line `--reviewed` prints to the stored scan (a generated file); (b) take the
  receiver off the branch and land it with the rc3 accept; (c) regenerate the stored scan at the reviewed commit
  `6f716d7` through the same functions `accept` calls, which is what `accept` would have written had the pick not
  moved during the run (my recommendation; the mapping's `reviewed` line stays); then, separately, rc3: a plan of
  its own (the triage above, with two schema decisions).
- 2026-10-17 00:45 CDT: Task 4's docs reviewed: every new sentence true of the code, Approved; its minors queued
  for the final wave, one of them real: cache reuse needs git 2.45 (`--no-lazy-fetch`), not the 2.36 the doc
  states for `--refetch`; on 2.36–2.44 the cached commit is silently re-fetched every run (code from before this
  plan). Also queued: the triage table lacks rows for the new loud cases, and its "or an unread entry" doesn't
  clear a getter in an opened file. The final whole-branch review running over the seven commits.

## SDD ledger (copied from the worktree's ignored workspace at the end of the run)

# SDD ledger — plan: plans/2026-10-16-scanner-sweep.md

Worktree `.claude/worktrees/scanner-sweep`, branch `scanner-sweep` from `main` at `a817a9f`. Baseline B in the
worktree at `a817a9f`: 710 passed, 1 skipped (3.13, run by the controller 2026-10-16 22:35 CDT; the Handoff's B of
710 at `eb781b9` holds, `a817a9f` being docs and plans only). Every subagent on Opus (memory `subagent-models`).
Briefs cut with `sed -n`: Task 1 = plan 100–393, Task 2 = 396–630, Task 3 = 633–861, Task 4 = 864–922 (with "After
the run"). Run notes: `tasks/2026-10-16-scanner-sweep-run.md` (untracked in the worktree; copied to the main
checkout before the worktree goes).

Setup: Ruling: the SDD workspace and briefs made by hand (mkdir, sed by line range), as the last three runs did,
because the worktree guard refuses `bash <script>`, `awk` and a command with a computed value — cost if wrong: a
brief cut one line off; checked: each brief starts "### Task N", task-3-brief ends with Step 8's closing fence.
Setup: Ruling: each implementer writes its own task file `tasks/2026-10-16-scanner-sweep-task-<N>-<slug>.md` and
commits it by name, never `tasks/` as a whole (the controller's run notes are untracked there) — cost if wrong: one
extra file per commit.
Setup: Ruling: the pre-flight's scratch copy excludes `.git`, `.venv`, `var` and `.superpowers`, and runs no git
command, so nothing it does can touch the worktree's branch or index — cost if wrong: `uv run` in the copy fails
without git metadata, which the pre-flight reports.

## Conflict scan (before the pre-flight)

Spec reachable: `docs/spec.md` Maintenance and feature 13; `docs/topics/scanning.md` "Keeping up with releases",
"Building or fixing a scanner"; decisions in `plans/2026-10-16-scanner-coverage-design.md` as rescoped in
`tasks/2026-10-16-scanner-coverage.md`.

| pair / task | produces vs consumes | found |
|---|---|---|
| T1 ↔ T2 (`Tree`) | T2's `sweep` calls `tree.read(SETTINGS)`, `tree.paths()`, `tree.read(path)`; T1's `Tree` has `read(path)` and `paths(prefix="")`; T2's tests build trees with `tree({...})`, which T1 Step 9 makes a `DictTree`; the missing-settings test matches `settings\.gradle\.kts isn't in the source`, `DictTree`'s message | agree |
| T1 ↔ T3 | T3's tests call `watermelonds.scan(tree())` and `melonds.scan(tree(files))`; T1 makes both helpers return a `DictTree` | agree |
| T1 ↔ `tests/test_scan_cli.py` | `test_a_missing_file_is_a_scanner_problem_not_everything_gone` (:156) asserts `settings.txt isn't in`; `GitTree.read`'s message is `_reader`'s today (cli.py:95); `no_keys(read)` (:166) receives a `GitTree`, which `Tree.__call__` serves | agree |
| T1 self (old messages) | test_scan_melonds.py:452 matches `SramProvider.kt: no such file` and must match `isn't in the source` (the brief's grep names `: no such file`); ppsspp's helper already raises `isn't in the source` (:739); no test matches retroarch's `is missing` (:306) or esde's `isn't in the source at this commit` (:307) | agree |
| T1 self (git tests) | `upstream` at `v1.10.0` holds `a.txt` and `dir/b.txt` (test_scan_git.py:28–37); `GitCache(root, run=)` exists (gitcache.py:20) and `_git` passes `["git", *args]` first (:26–27), so `args[1:3] == ["fetch", "--quiet"]` sees each fetch; `fetch` runs one `fetch --quiet` per new commit (:67); local git 2.56.0 ≥ 2.36 | agree; whether `fetch --refetch --depth 1` without the filter brings the blobs over `file://` is a measurement (pre-flight M2) |
| T1 self (cli) | `_run_scanner`'s three callers (cli.py:132, :156, :179) each have `release` in scope with `.ref`; `Callable` is then unused in cli.py | agree; ruling R-2 drops the import |
| T1 self (docs) | architecture.md:161 (Testing seams, "app source") says `scan(read)` and "`read` over a made-up source tree"; the brief's docs step touches only the Modules row and scanning.md step 2 | stale after Task 1: ruling R-2 |
| T1 self (count) | B + 5 = 715: 3 tree tests + 2 git tests | agree |
| T2 self (`_STRING_CONST`) | used as `findall` over a file's whole text (android.py:352), so `=\s*"` crosses a line break | agree |
| T2 self (`parsed`) | `editors` are fragments that name no screen (android.py:222–255), so a screen fragment is read for its `R.xml` reference but never parsed and needs its unread entry; the `named_files` modules and `APP_MODULE` hold the openers | agree; files the readers read but neither parse nor list (`PICKER_CONTRACT`, `PERMISSIONS`, `ROM_LIST`, `ROMS_REPOSITORY`, `SRAM`, `VERIFIER`, `BIOS_PICKER`, `INPUT_PROCESSOR`, `STORAGE_PICKER`, the row classes) are swept, quiet only if unmarked on the clones: measurement (pre-flight M3) |
| T2 self (`spec()` helper, counts) | today's `spec()` takes `code_files, constants_from, secrets, row_classes` (test_scan_android.py:35), extended by the brief; 9 reader tests + 1 registry = 10; Step 4's 31 = 22 + 9 | agree |
| T2 ↔ T3 (`Spec` fields, imports) | T3's Specs pass `built, unbuilt, markers, unread, beyond`, which T2 declares with defaults; `Unread`, `JAVA` (android.py:32), `PKG` (:33) importable from `android`; `melonds` does not re-export `PKG` (melonds.py:18–45) | agree; ruling R-3: T3's tests use `android.PKG`, the brief's own fallback |
| T2 ↔ T3 (`BEYOND`) | T2 gives each Spec a one-line `beyond` so the registry test passes; T3 fills it | agree |
| T3 self (made-up trees vs the marker assertion) | base `FILES` (melonds_tree.py:876–922) holds `GeneralPreferencesFragment.kt` (an unmarked `fragment()` text) and `PreferenceFragmentHelper.kt` (`HELPER_KT`, unmarked); the fork overlay (test_scan_watermelonds.py:767–800) holds unmarked `InputPreferencesFragment.kt` and `VideoPreferencesFragment.kt`; all four are in the Specs' `unread`. The brief's comprehension "one MARKED stub at each path in `watermelonds.SPEC.unread`" either overwrites them (then `screens()` finds no `R.xml` reference and raises "names no R.xml screen", android.py:244–249) or, placed first, leaves them unmarked, and `test_the_sweep_is_quiet_on_the_made_up_tree_and_every_unread_file_is_marked` fails on them | DEFECT: ruling R-1 |
| T3 self (counts) | 4 fork tests + 1 melonDS test = 5; 59 = 55 + the receiver's 4 code-only keys; `video_renderer` is already in `SCREEN_KEYS` (:802) | agree |
| T3 self (receiver fixture vs readers) | `_GETTER` matches `.getBoolean(KEY_X, false)` by constant; `_CALL` doesn't match `getIntExtra(`; `EXTRA_MANUAL_VALUE` is never a key; the two-line constant needs T2's `_STRING_CONST`; `putString(KEY_VIDEO_RENDERER, …)` lands on the enum screen key under the readers' type-agreement rule | agree; the type agreement is a measurement (pre-flight M6) |
| T3 ↔ T4 (129 keys) | T3 Step 7 and T4 Step 1 expect 129 in 9 places: the 128 plus `video_vulkan_fastpath_enabled` (the last run's P-7: the receiver reads it, nothing writes it, no screen declares it; its other read, `video_renderer_debug_tools_enabled`, is presumably among the 128) | agree; measured by the pre-flight (M5) |
| T2 self (`settings.gradle.kts`) | `_INCLUDE` wants one module per `include(":x")`; a file with several modules in one call would match nothing (loud) or partly (silent) | measurement (pre-flight M4) on both clones |
| T4 self (docs anchors) | spec.md:9–12 Status holds "and the nightly run and the sweep\nin [Maintenance](#maintenance), are not built\nyet" (wrapped); scanning.md:507–508 "The run and the sweep below\nare specified and not yet built." (wrapped); architecture.md:80 holds "the build)" | agree; the implementer rewraps |
| T1–T4 (stored scans) | RetroArch's, ES-DE's and PPSSPP's `scan` bodies change only by `read = tree.read`; their suites are the offline byte-identity | agree |
| Global (layers) | `reap.scan.tree` imports `reap.errors` only (`GitTree(cache: Any)` needs no gitcache import) | agree |

Rulings from the scan:

- R-1 (Task 3, the made-up trees' unread files): Ruling: an unread path that the made-up tree already holds keeps its
  fixture and the fixture gains the marker in the shape the real file has; only an unread path the tree lacks gets
  the `MARKED` stub. Concretely: `tests/melonds_tree.py` defines `MARKED` (the brief's stub text) and
  `LISTENER = "        preferenceManager.sharedPreferences?.registerOnSharedPreferenceChangeListener(this)\n"`;
  `GeneralPreferencesFragment.kt`'s `fragment(...)` call passes `LISTENER` appended to its `extra`; `HELPER_KT`
  gains one line that names `SharedPreferences` (as a field or parameter); the fork overlay passes `LISTENER` as
  `extra` for its `InputPreferencesFragment.kt` and `VideoPreferencesFragment.kt`; both test files add stubs with
  `{entry.path: MARKED for entry in <app>.SPEC.unread if entry.path not in FILES}` after the explicit entries (a
  `FILES.update(...)` or a last spread). The test's loop then holds for every entry, and the made-up trees exercise
  the unread list (a marked, listed file is quiet) — spec: "lists, with a reason, each marked file it doesn't parse"
  — cost if wrong: a few fixture lines; the sweep's real case set is the clones (M3).
- R-2 (Task 1, docs and an import): Ruling: Task 1's docs step also rewrites architecture.md:161's "app source" row:
  in code "each scanner's `scan(tree)`", in tests "a `DictTree` over a made-up source tree" (the rest of the row
  unchanged); and cli.py drops `Callable` from its typing import once `_reader` is gone — Docs first — cost if
  wrong: a row and an import.
- R-3 (Task 3, `PKG`): Ruling: T3's tests write `android.PKG` (importing `android` from `reap.scan.apps`), the
  brief's own fallback, since `melonds` doesn't re-export it — cost if wrong: none.

No other defect found by reading. Open rows are measurements the pre-flight makes (M1–M7 in its brief).

Pre-flight (Opus, read-only; brief `preflight-brief.md`, report `preflight.md`) dispatched at 22:41 CDT with R-1..R-3 and M1–M7.

## Pre-flight (Opus, read-only; report `preflight.md`)

Tasks 1–3 apply with three corrections (one a real bug in the brief's code). Suite 710 → 715 → 725 → 730 on both
Pythons. melonDS byte-identical (60 keys in 7 places); WatermelonDS 129 keys in 9 places; no ScanError; 17 of 17
and 28 of 28 marked files covered, no "neither" file; M5 exactly `video_vulkan_fastpath_enabled` added; M6 all 13
receiver setters land on screen keys, type agreement quiet; R-1..R-3 confirmed. Rulings:

- Pre-flight P-1 (D1, Task 1 Step 7): Ruling: fixed in Task 1 — `fetch_files` passes `--no-filter`, because the
  first blob-less fetch stores `partialclonefilter=blob:none` for the remote and `--refetch` inherits it, so the
  brief's fetch brings no blobs (the test fails as written, two blobs missing; production would silently fetch
  nothing) — Review Focus 5 — cost if wrong: none (the test pins it).
- Pre-flight P-2 (D2): Ruling: fixed in Task 1 — android.py:5's docstring says `scan(spec, tree)` — cost if wrong: a
  word.
- Pre-flight P-3 (D3, Task 3 Step 4): Ruling: WatermelonDS's docstring keeps the sentence that the DLDI SD folder,
  the shader root and the per-ROM .opts are not places; the brief's rewrite changes only the receiver's clause
  (a code file) and says the rest are `beyond` — docs state current facts — cost if wrong: a sentence.
- Pre-flight P-4 (M1): Ruling: Task 3 Step 1 takes the "none" branch: melonDS's `Spec` lists
  `Unread(BACKUP_MANAGER, "the in-app backup, switched off at 2.0.1; its writes take their keys from the backup
  file")`, `BACKUP_MANAGER = PKG + "impl/SettingsBackupManager.kt"` in melonds.py; every put sits in `restore`'s
  loop over the backup's keys; `feature_switches.xml:3` is false — melonDS's scan stays byte-identical; Task 4
  doesn't re-accept it — cost if wrong: a later release names a key there and the sweep stays quiet on a listed
  file (the residual the reason records).
- Pre-flight P-5 (`SoftInputBehaviourPreferencesFragment.kt`): Ruling: dropped from both `unread` lists — it names
  no screen and is parsed as an editor in both apps (the sweep never reaches it), so the entry is dead and its
  reason ("a screen fragment") is false; "never a key missed silently" is served better by no entry: if a release
  makes it a screen fragment, the sweep trips loudly and triage adds the entry — cost if wrong: one loud scanner
  problem on that release.
- Pre-flight P-6 (PPSSPP's second `BEYOND` line): Ruling: the brief already says a line the implementer can't
  confirm from the docstring and the stored places is dropped and reported; Task 2's dispatch points at it — cost
  if wrong: a line.
- Pre-flight note (M6): the receiver comment in Task 3's Spec says "12 writes" where the real file makes 13 setter
  calls on 12 keys; Task 3's dispatch words it "13 writes on 12 keys, and 2 reads" — wording.
- Pre-flight note: the pre-flight ran `git --version` once (forbidden by its brief; touched no repository) and a
  temporary diagnostic test in its copy, since deleted; nothing in the worktree written but the report.

Task 1 dispatched (Opus) at BASE `a817a9f` with `task-1-rulings.md` (R-2, P-1, P-2, the old-message line, counts).

Task 1 implemented (23:05 CDT): `f4e1ea9` (the brief's 22 files); 715 passed, 1 skipped on 3.13 and 3.11; Step 10's
238 scanner and CLI tests pass before and after Step 9; the implementer re-measured P-1 (without `--no-filter` two
blobs stay missing; with it none). Concern for the reviewer: `GitCache.paths` and `DictTree.paths` differ on a
prefix without a trailing `/` (`ls-tree -- dir` lists only `dir/…`; `DictTree` also lists `dir2/…`); no caller
passes one. Choices: `release` annotated `Release`; esde's and ppsspp's `tree()` docstrings say "A `DictTree`";
`no_keys` in the CLI tests still calls `read(...)` through `Tree.__call__`. Review package
`task-1-review-package.md` (a817a9f..f4e1ea9, 1333 lines). Reviewer (Opus) dispatched at 23:08 CDT.

Task 1 reviewed (23:13 CDT): spec compliant (tree.py, the tree tests, the git tests and `GitCache.paths` match
the brief character for character; `fetch_files` is the brief's plus `--no-filter` with P-1's reason; the six
scanners' stat counts equal their import, signature and `read = tree.read` lines; every caller of the changed
signatures updated: cli.py:94, :119, :143, :166, and the 222 `.scan(` calls in the six test files; `Callable`
gone from five modules; both doc rows and the scanning.md bullet verbatim; layers hold); Approved, no Critical or
Important. ⚠️ items resolved by the controller: no trailers (`git log -1 --format=%B f4e1ea9` is the one subject
line); the network `--reviewed` reproduction is Task 4 Step 2. Six minors, four pulled into a fix round:
- Task 1 Minor 2 (`fetch_files` never checks the fetch did anything, gitcache.py:98–107: a fetch that brings no
  blobs, or a moved ref, leaves the sweep on one lazy download per file, correct but slow and silent — the shape
  P-1 caught): Ruling: pulled into round 1 — after the fetch, `rev-list --objects --missing=print` runs again and a
  path still missing is a ScanError naming the url and commit ("the files of <commit> didn't arrive"); the test
  pins it with a runner that swallows the `--refetch` fetch (returns a zero-status CompletedProcess without
  running it) — Review Focus 5, "runs every scan, or never" — cost if wrong: a loud error on a fetch that
  legitimately leaves objects missing (none known: the commit's own blobs are what the fetch brings).
- Task 1 Minor 1 (`DictTree.paths` and `GitCache.paths` disagree on a prefix without a trailing `/`; the brief's
  `startswith` filter in `GitCache.paths` never removes anything because git's pathspec already excludes
  `dir2/`): Ruling: pulled into round 1 — `GitCache.paths` drops the `["--", prefix]` pathspec and lists the whole
  tree, so the `startswith` filter is the one meaning both trees share; the git test adds a sibling folder case
  (`dir2/c.txt` in the `upstream` fixture would change other tests' expectations: instead the test asserts
  `cache.paths(url, commit, "di") == ["dir/b.txt"]`, which the pathspec version returns empty for) — a test
  double that disagrees with production on an interface Task 2 consumes is a silent gap — cost if wrong: one
  `ls-tree` over a whole tree per `paths` call (1,122 paths on the fork; negligible).
- Task 1 Minor 3 (`fetch_files` on an unfetched repository reports "git isn't installed", because the missing `cwd`
  raises FileNotFoundError): Ruling: pulled into round 1 — `fetch_files` gets the same `(repo / "HEAD").exists()`
  guard as `read` and `paths`, raising "<url> hasn't been fetched, so there's nothing to list"; one assertion in
  the existing never-fetched test — cost if wrong: none.
- Task 1 Minor 5 (scanning.md:352 "a commit already in the cache isn't fetched again" is now false for the one-go
  fetch of its files): Ruling: pulled into round 1 — the sentence gains ", except that a scanner that sweeps
  fetches its files once" (wording the implementer may tighten) — Docs first — cost if wrong: a clause.
- Task 1: minor (deferred to Task 2's review): `ls-tree -r` lists submodule gitlinks and nothing inside a
  submodule, so a build module that lives in a submodule lists no source sets silently; Task 2's reviewer checks
  the two clones for submodules.
- Task 1: minor (deferred to Task 4's docs): nothing in `docs/` states the git version floor (`--refetch` needs
  git ≥ 2.36; an older git fails loudly).
Task 1: fix round 1/5 dispatched (resume the implementer); FIX_BASE `f4e1ea9`.
Fix `8caea3c` (23:17 CDT): `fetch_files` re-runs the missing check after the fetch and raises "didn't arrive"
(pinned by a runner that swallows the refetch); the `paths` pathspec dropped so the `startswith` filter decides
(the `di` assertion added; seven prefixes agree between git and `DictTree`); the never-fetched guard; scanning.md's
clause. Covering 16 passed; 716 passed, 1 skipped on both Pythons. Implementer's concern (with the re-reviewer):
"didn't arrive" surfaces as a Scanner problem, like a failed lazy read. Scoped re-review (Opus) dispatched over
`f4e1ea9..8caea3c` (package `task-1-fix-1-package.md`, 271 lines) at 23:18 CDT.
Task 1: fix round 1/5 (4 addressed, 0 open — the post-fetch missing check; the text prefix in both trees; the
never-fetched guard; scanning.md's clause; commits f4e1ea9..8caea3c). Re-reviewer: the moved-ref case now errors
where it fell back to lazy reads, consistent with scanning.md's moved-tag rule; the only production caller of
`paths` is tree.py:69.
- Task 1: minor (deferred to Task 4's docs): scanning.md:377–379's list of scanner problems doesn't name a source
  whose files didn't arrive (it surfaces under "Scanner problem", exit 1 either way).
- Task 1: minor (deferred to the final wave): the plan copy's Step 7 block (plans/2026-10-16-scanner-sweep.md:320–330)
  shows the pre-fix `paths` and `fetch_files`; the accepted plan's copy is kept current (user rule).
Task 1: complete (commits a817a9f..8caea3c, review clean)

Task 2 dispatched (Opus) at BASE `8caea3c` with `task-2-rulings.md` (the state after Task 1, P-6, counts 726).

Task 2 implemented (23:33 CDT): `7769a8c` (the brief's 10 files); 726 passed, 1 skipped on 3.13 and 3.11.
Implementer's concerns (with the reviewer): (1) its `BEYOND` rule — every file a line names must be named in the
docstring or a place, every folder must be a place — drops 3 of 12 lines (ES-DE's `es_input.xml`, PPSSPP's
`lang.ini` (P-6), WatermelonDS's `controller_config.json`); (2) Task 3's planned WatermelonDS `beyond` names
`controller_config.json` again; (3) `_INCLUDE` reads one module per `include()` call, so a multi-argument include
would be swept partly and silently (today's sources: one per call, M4); (4) the brief's Step 2 claim "the existing
22 pass" was wrong until Step 3 (the extended `spec()` helper needs the fields; step order, not code). Review
package `task-2-review-package.md` (8caea3c..7769a8c, 664 lines). Reviewer (Opus) dispatched at 23:34 CDT with
two named risks (the `parsed` set vs what the readers parse; submodules in the clones, Task 1's deferred minor).

Task 2 reviewed (23:50 CDT): spec compliant (the brief's blocks verbatim: `sweep` android.py:608–630, the `Spec`
fields :151–159, the constants :38–40 and :90, `scan`'s call :182–184; all 10 files; the 12 `BEYOND` verdicts
re-checked against the five docstrings and the stored places; the widened `_STRING_CONST` changes no stored scan
today, the only next-line constant in either clone being the receiver's); Needs fixes on three Important, all
plan- or ruling-mandated. ⚠️ items resolved by the controller: no trailers (`git log -1 --format=%B 7769a8c` is
the subject line); the counts are quoted verbatim in the report. The reviewer's clone checks: both settings files
hold 4 single-argument includes; every included module has `src/main`; both `.gitmodules` list native submodules
under `app/src/main/cpp` used through CMake, no Kotlin or Java source (Task 1's deferred submodule minor: closed
for today's releases, and Important 2's fix makes a source-bearing one loud).
- Task 2 Important 1 (plan-mandated, android.py:183: `parsed` hands the sweep `APP_MODULE` and the named-file
  modules, which the readers read only for their opener token, so a getter or setter a release adds to one is
  never read and never flagged; none holds a call today in either app): Ruling: fixed in round 1 — invariant: a
  preferences getter or setter in a file the scanner reads only for its opener is loud. `scan` hands `sweep` two
  sets: `parsed` (the code files and the editors) and `opened` (the named-file modules and `APP_MODULE`, minus any
  that is also a code file); for a marked file in `opened`, the sweep raises
  `f"{path} holds a preferences getter or setter the scanner doesn't read"` when `_CALL` matches its text, and is
  quiet otherwise; tests: an opened module with a `.getBoolean("x", false)` call raises, one with the opener
  alone is quiet — spec: "every key in the files it parses"; constraint: "never a key missed silently" — cost
  if wrong: a loud error on a provider module that gains a call, which then becomes a code file at triage (the
  right outcome).
- Task 2 Important 2 (plan-mandated `_INCLUDE` and set listing, android.py:39, :613–620: a multi-argument or
  nested `include`, or an included module with no paths under `<module>/src/` (a gitlink, a moved `projectDir`),
  is skipped silently; today both files have 4 single-argument includes and every module has `src/main`): Ruling:
  fixed in round 1 — invariant: every `include(` call yields exactly one module the sweep sees, and every included
  module yields at least one source set. `sweep` counts `\binclude\s*\(` occurrences in `settings.gradle.kts` and
  raises `f"{SETTINGS}: an include the scanner can't read (one module per include(\":module\") call)"` when the
  count differs from `len(modules)`; an included module with no `<module>/src/<set>/` path raises
  `f"{module}/src/ has no source set at this commit"`; tests: `include(":a", ":b")` raises; an included module
  with no files raises — cost if wrong: a loud error on a release whose build includes a module with no `src/`
  (then the Spec needs a way to say so; none exists yet, and the error names the module).
- Task 2 Important 3 (ruling-mandated P-6, esde.py:34: ES-DE's `BEYOND` lost its binds file because the docstring
  doesn't name it; the brief also named the wrong writer): Ruling: fixed in round 1 — esde.py's docstring
  InputManager bullet (:13) names `es_input.xml` as the per-pad bindings InputManager writes, which the scanner
  checks for its token only (esde.py:385) and doesn't read; `BEYOND` restores the line as
  `"es_input.xml, the per-pad bindings InputManager writes"` — spec: each scanner states what it leaves alone;
  scanning.md:410 names a binds file — cost if wrong: a line.
- Task 2 Minor 1 (`__post_init__` checks only markers-with-built; a non-lower-case marker never matches and a set
  in both lists is skipped, both silent no-ops): Ruling: pulled into round 1 — two more ValueErrors (a marker must
  be lower case; `built` and `unbuilt` must be disjoint), one assertion each — silent no-op gaps — cost if wrong:
  none.
- Task 2 Minor 2 (no test for the "no include line" error, a `.java` file, or how `scan` builds `parsed`): Ruling:
  pulled into round 1 for the first two — the "no include" case is one assertion beside Important 2's tests; the
  marker test gains a `.java` path; `scan`'s sets are exercised by Task 3's app tests (and Important 1's test
  goes through `sweep` directly) — cost if wrong: two assertions.
Task 2: fix round 1/5 dispatched (resume the implementer); FIX_BASE `7769a8c`.
Fix `9f0d6ff` (23:48 CDT): `sweep(tree, spec, parsed, opened)` with the opened-file getter check; the include
count and the module-without-a-set rule; ES-DE's docstring and `BEYOND` line; the two `__post_init__` checks; the
`.java` case. Four new tests fail first then pass; a 14-shape probe gave the expected result on each. 730 passed, 1
skipped on both Pythons. Implementer's concerns: Task 3's made-up trees need a file per non-app module (ruled, in
`task-3-rulings.md`); a commented-out `include(":x")` is now loud as a module with no set (none in either app);
scanning.md's sweep paragraph doesn't name the three new loud cases (Task 4's docs). Scoped re-review (Opus)
dispatched over `7769a8c..9f0d6ff` (package `task-2-fix-1-package.md`, 487 lines) at 23:49 CDT with eight shapes
to probe.
Task 2: fix round 1/5 (5 addressed, 0 open — the opened-file getter rule (probed on 9 shapes); the include count
and the module rule (probed on 12 shapes: multi-argument, nested, spaced, colon-less and commented includes raise;
`includeBuild`, a multi-line include, a duplicate and a manifest-only set stay quiet; `app2` doesn't leak into
`app`); ES-DE's docstring and line; the two `Spec` checks; the `.java` case; commits 7769a8c..9f0d6ff).
- Task 2 re-review Minor (`_INCLUDE` lacks `\b` while `_INCLUDE_CALL` has one, so `myinclude(":app")` adds a match
  without a call and cancels an unreadable include; a silent miss, low incidence): Ruling: carried into Task 3's
  dispatch (one character and one assertion, reviewed with Task 3) rather than a fix round — cost if wrong: none.
- Task 2: minor (deferred; closed for today): `scan`'s `opened` construction (the subtraction of `parsed`, which
  matters for WatermelonDS's `DEBUG_STATE` and `TRACKER`) is exercised by Task 3's app tests and Step 7's offline
  runs; the real `AppModule.kt` and `GitHubProdModule.kt` of both apps hold no `_CALL` match (Task 2's reviewer).
Task 2: complete (commits 8caea3c..9f0d6ff, review clean)

Task 3 dispatched (Opus) at BASE `9f0d6ff` with `task-3-rulings.md` (the state after Task 2, P-3, P-4, P-5, R-1,
R-3, the `beyond` rule, the `_INCLUDE` anchor, the module stubs, M6's wording, counts 735).

Task 3 implemented (00:05 CDT): `c691315` (no trailers, checked); 735 passed, 1 skipped on 3.13 and 3.11. Step 7
offline: `melonds: 60 keys in 7 places; byte-identical`; `watermelonds: 129 keys in 9 places`, no ScanError,
exactly `video_vulkan_fastpath_enabled` added at the receiver's :108, places equal; 17 and 28 marked files each
parsed or listed, every unread entry matching a marked file. Rulings applied: P-4 (Unread), P-5, R-1, R-3, P-3, M6's
wording, the module stubs, the `_INCLUDE` anchor with an assertion; all 6 `beyond` lines confirmable (WatermelonDS's
docstring gained a sentence naming `controller_config.json` and `rom_data.json`). Concerns (with the reviewer):
scanning.md:467 doesn't say the receiver's keys are read (Task 4's docs); the fork's `SETTINGS_KTS` keeps a
`rootProject.name` line the real file lacks; `BACKUP_MANAGER` added to melonds.py's `__all__`. Review package
`task-3-review-package.md` (9f0d6ff..c691315, 821 lines). Reviewer (Opus) dispatched at 00:06 CDT with four
named risks against the clones (unread reasons; set coverage; the receiver fixture's shapes; the 13 setters).

Task 3 reviewed (00:15 CDT): spec compliant (the tuples, fixture, tests and docstrings match the brief and the
rulings verbatim; all 8 files); checked against the clones: 17 and 28 marked files, all 22 unread paths exist and
hold the marker; every real source set (melonDS 9, the fork 10, the three modules' `main`) is in `built` or
`unbuilt`; the receiver's 13 setters on 12 keys (:112…:580) and 2 reads (:51, :108) confirmed, all 12 setter keys
stored with matching types; the fixture's shapes match the real file's lines. ⚠️ item resolved by the controller:
Step 7's lines are quoted verbatim in the report and the pre-flight ran the same offline scans independently
with the same results. Needs fixes on two Important, both plan-mandated reason strings. Controller's check: the
Video fragment's literal `video_retroarch_shader_source` is in the stored scan and read by the repository
(SharedPreferencesSettingsRepository.kt:839–840), so no key is missed; the reasons are wrong, not the sweep.
- Task 3 Important 1 (plan-mandated: the fragment reason "a screen fragment; its own writes name keys the
  repository reads" is false for 4 of 5 entries — the General and Input fragments write nothing; they read by
  their elements' keys, by `getBoolean("ra_hardcore_enabled", …)`, or through a change listener; only the fork's
  Video fragment writes a key by literal): Ruling: fixed in round 1 — a reason is the scanner's only record of the
  residual, so each entry says what its file does: the General and Input fragments (both apps)
  "a screen fragment: it reads by keys its screens declare and writes none"; the fork's Video fragment
  "a screen fragment: it writes video_retroarch_shader_source, a key the repository reads, and keys its screens
  declare" — spec: "lists, with a reason, each marked file it doesn't parse" — cost if wrong: strings.
- Task 3 Important 2 (plan-mandated: "legacy renames at upgrade" is false for 3 of 5 migration entries —
  `Migration6to7` resets three folder keys to empty sets, `Migration40to41` trims `ra_username`, only
  `Migration34to35` renames): Ruling: fixed in round 1 — per entry: Migration6to7 (both apps) "a one-time upgrade
  step: resets bios_dir, rom_search_dirs and sram_dir to empty sets"; Migration34to35 (both) "a one-time upgrade
  step: renames input_show_soft to soft_input_behaviour"; Migration40to41 (fork) "a one-time upgrade step: trims
  ra_username" — cost if wrong: strings.
- Task 3 Minor 3 (the helper reason "persists picker grants; writes no key" omits its three reads by the element's
  key and, in the fork, a write through the element): Ruling: pulled into round 1 — "persists picker grants and
  reads or writes picks through the element's key; names no key" (both apps) — the same class as the Important
  ones — cost if wrong: a string.
- Task 3 Minor 6 (nothing tests melonDS's stub comprehension; deleting it leaves every test green): Ruling: pulled
  into round 1 — the melonDS test asserts, like the fork's, that every `melonds.SPEC.unread` path in `FILES`
  holds the marker — cost if wrong: three lines.
- Task 3 Minor 8 (melonds_tree.py:1–2 docstring doesn't cover the module stubs): Ruling: pulled into round 1 —
  one phrase — cost if wrong: none.
- Task 3: minor (deferred to the final review): `BACKUP_MANAGER` is defined in both melonds.py:85 and
  watermelonds.py:192 with the same value, where shared paths live in android.py (the brief put it in melonds.py).
- Task 3: minor (deferred): the receiver fixture simplifies the real file's nesting (`internal class`, `private
  companion object`, the latch-trace setter inside a `let`); the offline run covers the real nesting.
- Task 3: minor (deferred; brief-mandated): the fork's `SETTINGS_KTS` fixture has a `rootProject.name` line the
  real file lacks; harmless.
Task 3: fix round 1/5 dispatched (resume the implementer); FIX_BASE `c691315`.
Fix `31eca7f` (00:18 CDT): the 11 reasons rewritten per file (each checked against both clones, lines in the
report); the melonDS test asserts its unread fixtures are marked (shown to bite: removing the comprehension fails
it with a KeyError); the tree docstring. Covering 106 passed; 735 passed, 1 skipped on both Pythons; Step 7 re-run
identical (60 in 7 byte-identical; 129 in 9). Scoped re-review (Opus) dispatched over `c691315..31eca7f`
(package `task-3-fix-1-package.md`, 209 lines) at 00:19 CDT, verifying each reason against the clones.
Task 3: fix round 1/5 (5 addressed, 0 open — the 12 changed reasons each verified against both clones' files and
screen XMLs; the melonDS test's mutation reproduced; no old reason string left anywhere; commits c691315..31eca7f).
- Task 3 re-review M1 (my fragment wording "reads by keys its screens declare" omits the fork General fragment's one
  literal read, `getBoolean("ra_hardcore_enabled", false)` at :126, a key another screen declares; nothing lost):
  Ruling: carried into the final fix wave — the fork's General reason gains ", and ra_hardcore_enabled, a key
  another screen declares" — cost if wrong: a clause.
- Task 3 re-review M2 (my helper wording "reads or writes picks" understates: `bindPreferenceSummaryToValue` reads
  any bound element by its key): Ruling: carried into the final fix wave — "reads any bound element and writes
  picks through the element's key; names no key" — cost if wrong: a clause.
- Task 3 re-review M3 (the Input fragments assign a ListPreference's `.value`, which persists through the element,
  writing back what it read; "writes none" true in effect; the task file repeats "write nothing"): Ruling: parked
  — the scanner's sense of a write is a setter call (android.py:80), and the assignment stores nothing new; the
  final review may reword — cost if wrong: a word.
Task 3: complete (commits 9f0d6ff..31eca7f, review clean)

Task 4 dispatched (Opus) at BASE `31eca7f` with `task-4-rulings.md` (the state after Tasks 1–3; Step 1's measured
expectation; five doc items; the plan copy's corrections for the final wave; counts 735; network). GitHub's API
reachable from here (HTTP 200 at 00:22 CDT).

Task 4 BLOCKED (00:40 CDT): the pack's pick for WatermelonDS is now `0.8.0.rc3` (`9bd6a0d`), and `scan watermelonds`
stops on `app/src/main/res/xml/pref_input.xml: a MultiSelectListPreference element, which this scanner doesn't
know` (exit 1). `scan watermelonds --reviewed` (rc2, `6f716d7`) differs from the stored scan by exactly the
predicted `video_vulkan_fastpath_enabled` (exit 1, as Task 3 left it). Step 2: melonds 2.0.1, retroarch v1.22.2,
esde v3.5.0, ppsspp v1.20.4 each reproduce. `accept` takes only the newest release (the spec's rule), so rc2 can't be
re-accepted through the CLI. rc3: 175 changed `app/src` entries, seven screens and the repository among them, and
four newly marked files unknown to the Spec; whether the sweep flags them is unmeasured (the scan stops first).
- Task 4 Ruling (the block): the re-accept is a scope decision for the user — rc3 is a release review (a reader
  case for MultiSelectListPreference, which needs a type the closed schema doesn't have for a set of enum values;
  four new marked files to triage), or a re-accept of rc2 outside the CLI's accept-newest rule, or neither. The
  plan's own rule ("one round of fixing, then stop and report") and the dispatch ("don't change a scanner or a
  Spec to make it pass") both stop here. What doesn't depend on it proceeds: Task 4's Step 3 docs (true after
  Task 3: the sweep is built) and its task file (Status: Blocked on the re-accept) are committed; the two data
  files wait; the final whole-branch review runs over the code and docs; a read-only measurement (Opus) sizes
  the rc3 triage for the user: what the sweep says over rc3's built sets with the committed Spec, the
  MultiSelectListPreference elements and their keys, and the New/Gone/Changed shape if that element were read as
  a placeholder — cost if wrong: the user wanted rc3 taken on now, and a plan for it starts an hour later.
Task 4: fix round 1/5 dispatched (resume the implementer with the split); FIX_BASE `31eca7f`.
Task 4 docs commit (00:34 CDT): `3c6b264` (no trailers, checked): spec.md:11–12 (Status drops "and the sweep";
`Updated` moved to 2026-10-17); scanning.md:378 (the fetch clause in the scanner-problem list), :467 (the
receiver read as a code file), :506–510 (the git 2.36 floor), :514–515 (run not built, sweep built), :541–544
(the four other loud cases); architecture.md:81 (the sweep clause); the task file (Status: Blocked, every output
line). 735 passed, 1 skipped on both Pythons; docs-terms and architecture 4 passed. Implementer's concern: the
git-floor sentence's error wording is from reading the code, not a run on an older git. Review package
`task-4-review-package.md` (31eca7f..3c6b264, 324 lines). Reviewer (Opus) dispatched at 00:35 CDT, each sentence
checked against the code.
rc3 measurement back (00:50 CDT; `rc3-measurement.md`, written by the controller from the subagent's text: the
harness refused the subagent's report write). rc3 is a release (not a prerelease), published 2026-10-16 21:18 CDT,
i.e. during this run. The sweep did its job: 4 unlisted marked files, each a loud scanner problem; no set or
module unaccounted for. The triage: a type for a multi-select element (schema decision), the DSi BIOS folder moved
into a JSON profile string (place decision), two reader fixes (a `_CALL` false positive on `context.getString(R…)`,
a `readScore(key)` helper), four sweep files, one unread reason false at rc3 (`InputPreferencesFragment.kt` now
writes `input_cycle_layout_ids` through its element: a change inside a listed file, the documented residual),
12 new keys, 2 changed, 0 gone, 0 broken. For the user.

Task 4 docs reviewed (00:50 CDT): compliant; every new sentence checked true against the code with line cites;
the data files untouched; the task file's outputs verbatim; Approved. ⚠️ items resolved by the controller: the
old-git failure is inferred, not run (acceptable: git rejects an unknown option non-zero; the doc says "fails");
the earlier `Updated` stamp moves are in `git log -p docs/spec.md` (eb781b9 and 3e58841 moved it — not re-checked,
immaterial). Minors, all for the final wave or review:
- Task 4: minor (final wave; a real doc falsity): the git floor in scanning.md:506 is the failure floor (2.36 for
  `--refetch`), but `gitcache.py:67`'s `git --no-lazy-fetch` arrived in 2.45; on 2.36–2.44 the cat-file fails,
  the error is swallowed (:69–70) and the commit is fetched again every run, so scanning.md:352's "isn't fetched
  again" is false there (code from before this plan). Ruling: fixed in the final wave — the doc states 2.45 as the
  floor (one number, both behaviours hold above it) — cost if wrong: a maintainer on 2.36–2.44 reads a floor one
  version too high.
- Task 4: minor (final wave): scanning.md:541–544's sweep paragraph hangs "so no module goes unswept" off the
  getter case too, says "`include` line" where the code counts calls, and omits the no-include case; reword.
- Task 4: minor (final wave; a rule contradicted by a table): scanning.md:530–531's triage table has no row for
  the four new loud cases, and its "or an unread entry" fix doesn't clear the opened-file getter case (a listed
  opened file is still checked, android.py:645, :652–653): add rows — a getter in an opened file → it becomes a
  code file; an include the sweep can't read, a module with no source set, a set named neither way → the Spec's
  `built`/`unbuilt` or the sweep.
- Task 4: minor (final wave): scanning.md:506's "(`reap` itself doesn't)" now sits after "2.36 or later" and
  misreads; scanning.md:377–378 should say a one-go fetch that "fails or leaves a file missing".
- Task 4: minor (deferred): the task file cites the Starting-facts row as :467 (it is :468); two outputs are
  paraphrased; the file is dated 2026-10-16 by the brief's name while it started 2026-10-17.
Task 4: complete as far as it can go (commits 31eca7f..3c6b264, review clean); the re-accept is parked on the
user's decision (rc3 vs rc2 vs neither; `rc3-measurement.md`).

All four tasks done as far as the run can take them; the final whole-branch review (Opus) dispatched at 00:45 CDT
over `a817a9f..3c6b264` (package `final-review-package.md`, 2,899 lines; seven commits), pointed at the ledger's
deferred and parked lines, `final-wave-notes.md` and `rc3-measurement.md`.

Final whole-branch review (Opus) back (01:10 CDT): With fixes. The reviewer re-counted the case sets itself (17 and
28 marked files; 22 unread paths; both offline scans; 21 made-up shapes through `sweep`; ~15 unmarked files per
clone making get/put calls, all Bundle/Cursor/TypedArray/ByteBuffer/WorkData, so the marker holds); rc3 gave the
sweep 4 true positives and 0 false. Two Important, 11 Minor, 8 declined lines. Rulings:
- Final Important 1 (`watermelonds.py` reads the receiver but the stored scan lacks its key; scanning.md:504 says a
  scanner change and its stored scan belong in one commit; `--reviewed` exits 1): Ruling: the user's decision,
  carried to the final message with three options — (a) hand-add the one line `--reviewed` prints (a file
  architecture.md:72 says `accept` generates); (b) take the receiver off the branch and land it with the rc3
  accept; (c) regenerate the stored scan at the reviewed commit `6f716d7` through the same functions `accept`
  calls (`save_stored(StoredScan(…, Source(SOURCE, "0.8.0.rc2", commit), scan.facts))` from a `GitTree`), which
  is what `accept` would have written had the pick not moved at 21:18 CDT during the run — my recommendation is
  (c), with the mapping's `reviewed` line unchanged; not merging as is — cost if wrong: the user picks another
  option; nothing is built on it.
- Final Important 2 (scanning.md:531's triage table contradicts the sweep: "or an unread entry" doesn't clear a
  getter in an opened file; no rows for the build-shape problems): Ruling: fixed in the wave (already queued; the
  reviewer raises it from minor to Important, agreed: the table is the triage agent's instructions) — cost if
  wrong: rows.
- Final Minor 3 (git floor 2.45): fixed in the wave (queued). Minor 11 and 12 (scanner-problem list; the sweep
  paragraph): fixed in the wave (queued). M1 and M2 (reason wordings): fixed in the wave (queued).
- Final Minor 4 ("fetches in one go instead" overclaims: `android.scan` reads 55–65 files lazily before the
  sweep's `paths()` fetches): Ruling: fixed in the wave — `android.scan` calls `tree.paths()` first when
  `spec.markers` is set (one line, before the first read), so the doc claim holds — cost if wrong: one fetch
  per scan of a swept app, which is the design.
- Final Minor 5 (melonDS's backup manager as `CodeFile(BACKUP_MANAGER, skip=("restore",))` is byte-identical on
  2.0.1 and makes a later key there loud instead of silent; `BACKUP_MANAGER` moves to android.py): Ruling: fixed
  in the wave, reversing P-4 — "never a key missed silently" beats the plan's Step 1 rule; the melonDS made-up
  tree gains a `SettingsBackupManager.kt` fixture with a `restore` loop over data; the offline run must stay
  byte-identical; the Unread entry goes — cost if wrong: a fixture and a Spec line to revert.
- Final Minor 6 (RetroArch's `BEYOND` omits the Android frontend's private preferences, which its own scanner names
  as a mover, retroarch.py:371–381): Ruling: fixed in the wave — one line, confirmable from the module — cost if
  wrong: a line.
- Final Minor 7 (the sweep reports one file per run): Ruling: fixed in the wave — the sweep collects every marked
  unlisted file and every opened-file getter into one ScanError, one path per line, each with its first marked
  line's number (Minor 13's line-number nit too); the build-shape errors stay single — triage cost, shown by
  rc3 — cost if wrong: a multi-line message.
- Final Minor 8 (`includeBuild(` is silently not swept): Ruling: fixed in the wave — an `includeBuild(` in
  `settings.gradle.kts` is a scanner problem ("a composite build this scanner can't sweep"), one test — loud
  beats silent; none in either app — cost if wrong: a loud error on a release that adds one.
- Final Minor 9 (the marker claim stated as a law; Kotlin type inference can hide the type): Ruling: fixed in the
  wave — scanning.md's residual sentence gains that clause — cost if wrong: a clause.
- Final Minor 10 (a moved ref during the refetch reads as "didn't arrive"): parked — a race of seconds between
  `fetch` and `fetch_files`; the error is loud and names the commit — Ruling: stands.
- Final Minor 13 nits: `:651` hard-codes "SharedPreferences" (the message names the marker that matched: fixed
  in the wave with Minor 7); `Tree.reads` has no consumer (parked: the design's record of what was read, for
  the coverage block the user rescoped out; drop it if the user says); the unread-also-code-file case
  (parked: quiet by `:643`, harmless); `:191`'s `- parsed` redundant (parked); architecture.md:161's git row
  (fixed in the wave: name the runner that swallows the refetch); no CLI test pins `release.ref` (parked).
- Ledger triage accepted as the reviewer gave it; corrections taken: the `BACKUP_MANAGER` lines are melonds.py:59
  and watermelonds.py:55; the submodule claim is narrower (a gitlink inside a built set is skipped silently;
  `melonDS-android-lib` at the clones' root is native) — noted in the plan copy's parked list.
- The plan copy: fixed in the wave with every item in `final-wave-notes.md`, the 31 boxes ticked for the steps
  that ran (Task 4 Step 1's block unticked, with the rc3 note), one header sentence pointing at the run file.
- Declined lines: all eight predate the branch or lie outside it; no ruling needed, recorded.
Final fix wave (one dispatch, fresh Opus implementer) at FIX_BASE `3c6b264`.

Final fix wave `ede4a38` (01:27 CDT): every item in (C1–C5, D1–D7, the plan copy with its boxes); 13 files by
name; `src/reap/data/` untouched; offline `melonds: 60 keys in 7 places; byte-identical`, `watermelonds: 129 keys
in 9 places`; 738 passed, 1 skipped on both Pythons (3 new tests). Three calls past the notes (spec.md:277–279
"bears that mark"; a "final fix wave" section in the plan copy with Task 4 Steps 2–4, the conditionals and the
Tech Stack floor corrected; two extra assertions) and two concerns (the helper reason lost "persists picker
grants"; `compare.py`'s `render` indents only a multi-line problem's first line) — with the re-reviewer. Scoped
re-review (Opus) dispatched over `3c6b264..ede4a38` (package `final-wave-package.md`, 2,072 lines) at 01:28 CDT.

Final wave re-review (01:45 CDT): all 28 items addressed (C1–C5, D1–D7, the plan copy's 11 items, the boxes and
the header sentence), the three calls past the notes RIGHT, no new Critical or Important breakage; a 13-case
probe of `sweep` gave the notes' message shapes; both clones' settings files hold no `includeBuild`. Residuals,
adjudicated (no second wave):
- Wave Minor (`compare.py:43–44` `render` indents only a problem's first line, so C3's continuation lines sit
  level with the heading and a combined case puts one line at column 0): Ruling: parked, real and cosmetic — a
  one-line fix (indent every line of an item) for the user's word or the rc3 triage — cost if wrong: an
  unaligned report line.
- Wave nit (scanning.md:534's left cell says "naming `settings.gradle.kts` or a source set" where the no-set error
  names `<module>/src/`): Ruling: parked, a word — cost if wrong: none (the row's list covers the case).
- Wave nit (plans:981 "Step 1's branch"): Ruling: parked — cost if wrong: two words.
- Wave out-of-scope (spec.md:277–279 says a marked file neither parsed nor listed is a scanner problem; an
  opener-only file such as `AppModule.kt` is quiet unless it holds a getter): Ruling: parked for the user — the
  spec sentence predates the wave and is a shade too strong; the precise promise is the topic doc's — cost if
  wrong: a clause in the spec.
- Wave out-of-scope (plans:9 points at `tasks/2026-10-16-scanner-sweep-run.md`, untracked): the run file is copied
  to the main checkout and committed on the user's word (the Handoff's mechanics; the controller doesn't commit
  its own notes without a quote).
- Wave concern (the helper reason lost "persists picker grants"): Ruling: stands as my M2 wording; the grant
  persistence is what the `grant_tokens` reader checks on that file, and the reason records what it does with
  keys — cost if wrong: a phrase the rc3 triage can restore.
- Wave out-of-scope (`includeBuild` inside `pluginManagement {}` is loud too): by design (Minor 8's ruling); a
  release adopting it needs sweep work, not a Spec edit — noted in the plan copy's parked list by the wave.
Final review: clean after the wave (commits a817a9f..ede4a38). The branch is ready for the user's two decisions:
the re-accept (Important 1) and the merge.
