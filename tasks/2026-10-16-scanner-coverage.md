# Scanner coverage: the SharedPreferences sweep, and a structural gaps statement per scanner

## Status: Blocked
Started: 2026-10-16 18:23 CDT · Updated: 2026-10-16 22:27 CDT
The spec section is in and the plan is written (the user, 2026-10-16: "make it ready for a new thread to
implement then commit"); a fresh session runs `plans/2026-10-16-scanner-sweep.md` from the Handoff below.

## Goal

Two things the user asked for after the WatermelonDS run (2026-10-16, "i guess add the SharedPreferences sweep";
"there needs to be something structural for an app's scanner to state what its gaps are"):

1. **A sweep over the whole source tree at the release** for the Android apps' storage mechanism (the
   SharedPreferences API), so a file the `Spec` doesn't name that touches preferences is a scanner problem, and the
   amortised model holds: a release that adds a preference-using class costs one file read, not the source.
2. **A structural way for every scanner to state what it is complete over and what it can't see,** so the docs'
   claim that a scanner "records every key the app has" is replaced by each scanner's own, checked statement.

## Decisions

- **The user delegated the design** (2026-10-16: "idk you claimed that this was the missing piece. i just said to
  make it structural rather than in prose"), so the design view carries my calls, each marked, for the user's
  review, as the last two scanners' did.
- **The sweep's marker is a case-insensitive `sharedpreferences`,** not the type name and not call shapes:
  measured on both clones (below), the type name misses the release receiver (it reaches preferences through an
  accessor named `sharedPreferences()`), call shapes match 63 files on the fork (Bundle, Cursor, JSON, resource
  reads), and `.edit` adds no file over the marker.
- **A sweep fetches the release's files in one go** (a second shallow fetch without the blob filter, `--refetch`):
  the blob-less cache downloads per file, and a sweep reads 716 files; the whole shallow fork is 6.3 MB.

## Progress

- 2026-10-16 18:23 CDT: task file created after the conversation that found the gap: the scanners read only the
  files their `Spec` names; WatermelonDS's release receiver reads `video_vulkan_fastpath_enabled`, which no named
  file touches; a device dump can't check completeness for private stores, and a key only ever read never reaches
  the file anyway; the other fifteen pack apps' storage mechanisms are unknown until each is read. The user's
  framing: the scanners exist so an agent doesn't read the source on every release; without a sweep, an Android
  scanner is complete only as of the day a human last read the source.

- 2026-10-16 18:39 CDT: measurements on the clones (the fork's built sets `main`, `gitHub`, `gitHubProd`,
  `release`; melonDS's without `release`): 716 Kotlin/Java files on the fork; 28 match `sharedpreferences`
  (case-insensitive), 14 of them parsed by the scanner, 14 not (the debug entry point, three DI modules, the
  free-keyed shader-compile store, three migrations, four screen fragments, the picker helper, the RA host
  receiver, the release receiver); melonDS 17 match, 7 parsed, 10 not, among them `impl/SettingsBackupManager.kt`,
  which melonDS's `Spec` never reads. `git ls-tree -r` lists the blob-less cache's tree (1,122 paths). Design view
  written: `plans/2026-10-16-scanner-coverage-design.md` (a `Tree` the scanners read from; the sweep in the
  Android readers; `Coverage` as a required field of `Facts` at `format` 6; nine decisions for the user). Builder
  check (Opus) dispatched before handing it over.

- 2026-10-16 18:53 CDT: builder check back with three questions, settled as my calls in the design view's new
  section: an `unread` entry pins the files it matched, not their contents; `--reviewed` keeps working across a
  `Spec` change because the coverage holds what the sweep found at the scanned commit (an unmatched pattern is
  left out and shows as Gone, not an error); the sweep covers every Gradle module `settings.gradle.kts` includes.
  Design view handed to the user with its nine decisions.

- 2026-10-16 22:00 CDT: the user judged the design view mostly infrastructure ahead of need, then stated the
  maintenance model nothing had written down: a nightly run scans new releases, opens an issue when the report
  needs attention (scanner problem, Broken, New/Gone/Changed), and an agent triages from the issue. Under it the
  sweep earns its place (a new preference-using class becomes a one-file issue instead of silence), the stored
  `coverage` block, the `format` bump and glob patterns don't (explicit `unread` paths make a new file a
  problem by construction, nothing needs storing). Spec first: `docs/spec.md` gains a Maintenance section (the
  run, the triage, what a scanner promises, why) with the Status paragraph and feature 13's claim corrected;
  `docs/topics/scanning.md` gains "Keeping up with releases" (the run, a triage table, the sweep, what it buys)
  and a "State what the scanner doesn't read" bullet. Uncommitted in the main checkout, for the user to correct.
  Note: the main checkout is at `dd8cb8a`; the unmerged `watermelonds-scanner` branch also edits spec.md's Status
  paragraph and scanning.md's last sentence, so the merge will conflict on those two spots (small).

## Decisions (continued)

- **Rescoped plan 2** (the sweep): the `Tree`, the one-go fetch, the sweep with explicit `unread` paths and
  reasons in the `Spec`, a required `beyond` per scanner checked by a registry test, the receiver as a code file,
  the two doc claims (done above). No schema change. The design view in `plans/` stays as the fuller option.
- **Plan 3** (the nightly run): a workflow running `reap-scan apps scan` nightly, one issue per app and release
  when the exit code is 1 or the report has New/Gone/Changed; needs the user's decisions on the repo, the token
  and the issue format.

- 2026-10-16 22:16 CDT: on the user's word ("stash the current work. merge in the watermelonds-scanner branch,
  pop and fix the conflict, commit, then continue"): the docs, this file, the design view and the WatermelonDS
  run notes stashed (tagged, applied by SHA, dropped); `watermelonds-scanner` merged into `main` as a merge
  commit; the two conflicts (the spec's Status paragraph, scanning.md's last sentence) resolved; committed as
  `eb781b9`; suite on `main` 710 passed, 1 skipped. The worktree and branch remain; removing them is a separate
  yes. The user's correction: what can break is also the raw keys a user names (`apps.<app>.raw`, validated
  against the stored scan), not only the mapping's; the spec's "why" and scanning.md's triage table and summary
  now say so (uncommitted). Plan 2 written: `plans/2026-10-16-scanner-sweep.md` (four tasks: the `Tree` with the
  cache's `paths` and one-go `fetch_files`; the sweep and `BEYOND` with a registry test; the two `Spec`s with the
  receiver as a code file and a two-line-constant reader fix the receiver needs; the re-accepts and docs). The
  pre-flight's first measurement is melonDS's `SettingsBackupManager.kt` at `2.0.1` (unread, or a code file if it
  names keys). Self-review done (counts, imports, the receiver fixture needs no screen additions).

- 2026-10-16 22:27 CDT: the user: "make it ready for a new thread to implement then commit". Handoff written
  below; the raw-keys correction, the plan and this file committed on `main`. This session stops here.

## Handoff

For a fresh session, to **run `plans/2026-10-16-scanner-sweep.md`**.

1. **Read first:** `docs/spec.md` (Terms, feature 13, Maintenance), `docs/architecture.md`,
   `docs/topics/scanning.md` ("The app scan", "Building or fixing a scanner", "Keeping up with releases"), then
   the plan's header, Global Constraints and Review Focus, and its four tasks. The decisions are this file's
   Decisions sections and `plans/2026-10-16-scanner-coverage-design.md` (the fuller option the user rescoped: no
   stored `coverage` block, no `format` bump, explicit `unread` paths instead of globs). The run record whose
   mode this copies is `tasks/2026-10-16-watermelonds-scanner-run.md` (its ledger holds the worktree mechanics;
   the memory note `plan-execution-mode` too: EnterWorktree names the branch `worktree-<name>`, rename with
   `git branch -m`; the worktree guard refuses the SDD scripts, `awk`, compound commands and any command whose
   text contains the word "git" in heredoc prose, while plain `git log/diff/status` reads run fine; make the SDD
   workspace by hand, cut briefs with `sed -n` by the plan's line ranges, write files with the Write and Edit
   tools, build review packages as three plain `git log/diff` redirects, add task files by name, never `tasks/`;
   `cp` into the main checkout works; leave the worktree with ExitWorktree (keep) before any git aimed at `main`).
2. **Run as the plan's header says:** superpowers:subagent-driven-development, branch `scanner-sweep` from `main`
   in a worktree, one fresh Opus subagent per task and per review (memory `subagent-models`), a read-only Opus
   pre-flight that applies Tasks 1–3 verbatim in a scratch copy (excluding `.git`, `.venv`, `var`,
   `.superpowers`; no git commands in the copy) before Task 1, runs both scanners offline on the two clones the
   plan header names (expected: WatermelonDS 129 keys in 9 places with the sweep quiet; melonDS 60 keys in 7
   places byte-identical, or the measured count if the next item flips), and makes the plan's first
   measurement: whether melonDS's `app/src/main/java/me/magnum/melonds/impl/SettingsBackupManager.kt` at `2.0.1`
   names any key by a literal or a constant outside a loop over data (Task 3 Step 1's two branches). Task 4 needs
   the network. Each implementer commits on the branch under the user's standing words quoted in the plan's
   Global Constraints. Merging needs the user's word; "merge" means the merge only.
3. **The plan's baseline count B** is 710 passed, 1 skipped on `main` at `eb781b9` (both Pythons; the commit
   after it is docs and plans only).
4. **Before the worktree is removed,** copy its uncommitted `tasks/` and `plans/` files to the main checkout, then
   ask.
5. **From before:** the `watermelonds-scanner` worktree (`.claude/worktrees/watermelonds-scanner`) and branch
   still exist, merged into `main` as of 2026-10-16; removing them waits on the user's word. The user's open
   decisions from that run are in `tasks/2026-10-16-watermelonds-scanner-run.md` (Open / blocked): the writing.md
   rule's "you say which are ROM folders" wording; two parked reader rules (a typed `persistent="false"` element is
   dropped; a list with no arrays is a `string` without the design's class condition); `android.py` is a
   melonDS-family module, not yet the base for the next `preferences` apps. The receiver decision is settled by
   this plan (a code file).
6. **Then,** per the user: plan 3, the nightly run (`docs/spec.md` Maintenance, `docs/topics/scanning.md` "Keeping
   up with releases": a workflow running `reap-scan apps scan` nightly, one issue per app and release when the
   exit code is 1 or the report has New, Gone or Changed items, an agent triaging from the issue), which needs
   the user's decisions on the repository that runs it, the token and the issue format. After that: the settings
   step and the first routes (features 12 and 14), which are what moves reap; coverage of the other pack apps
   over time. Parked: the DI-wiring pin (visible as the `*Module.kt` unread entries); parsing screen fragments; a
   DataStore marker; the deferred reader minors listed in the WatermelonDS run notes; device checks waiting for
   the Thor (check 8 with the defaults; the receiver's `setprop` gate; the mirror's restore dialog; `dumpsys
   activity permissions` with several ROM-folder grants).

## Open / blocked

- A fresh session runs the plan (Handoff).
