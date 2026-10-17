# Run the WatermelonDS scanner plan

## Status: Done
Started: 2026-10-16 13:37 CDT · Updated: 2026-10-16 18:03 CDT
Branch `watermelonds-scanner` at `291acf9` (12 commits over `dd8cb8a`): all four tasks done and reviewed, the
final review's fixes in and re-reviewed; 710 passed, 1 skipped on 3.13 and 3.11; melonDS and WatermelonDS both
reproduce byte for byte. Merge waits on the user; this file is untracked in the worktree and copied to the main
checkout; the worktree stays until the user says.

## Goal

Run `plans/2026-10-16-watermelonds-scanner.md` as its header and the Handoff in
`tasks/2026-10-16-watermelonds-scanner.md` say: superpowers:subagent-driven-development, branch
`watermelonds-scanner` from `main` (`dd8cb8a`) in a worktree under `.claude/worktrees/`, one fresh Opus subagent per
task and per review, a read-only Opus pre-flight that applies Tasks 1–3 verbatim in a scratch copy before Task 1,
runs melonDS's offline byte-identical check and WatermelonDS's offline scan on the two clones, and measures Task 4's
expected counts. Four tasks: the lift into `reap.scan.apps.android`; the fork's shapes and `pack_release`;
`watermelonds.py`; the real scan and accept (Tasks 1 and 4 need the network). Merging needs the user's word. Before
the worktree is removed, copy its uncommitted `tasks/` and `plans/` files to the main checkout, then ask.

## Decisions

- **Every subagent on Opus** (memory `subagent-models`). Implementers commit on the branch under the user's
  standing words quoted in the plan's Global Constraints.
- **Branch and worktree** under the user's "start" on the Handoff ("branch `watermelonds-scanner` from `main` in a
  worktree"); EnterWorktree made `worktree-watermelonds-scanner`, renamed with `git branch -m`.
- **The two clones** the plan header names both still exist in the earlier sessions' scratchpads (checked
  13:37 CDT), so no re-clone.

## Progress

- 2026-10-16 13:37 CDT: task read; `main` clean at `dd8cb8a` (docs only above the Handoff's `3f10a07`); no
  worktree or branch pending; both clones present.
- 2026-10-16 13:38 CDT: worktree `.claude/worktrees/watermelonds-scanner` on branch `watermelonds-scanner` at
  `dd8cb8a`; baseline in the worktree 664 passed, 1 skipped (3.13) = B. SDD workspace
  `.superpowers/sdd/2026-10-16-watermelonds-scanner/` made by hand (ledger, `plan-path`, `.gitignore` `*`); briefs
  cut with `sed -n` (Task 1 = plan 132–1037, Task 2 = 1038–1922, Task 3 = 1923–3218, Task 4 = 3219–3423).

- 2026-10-16 13:52 CDT: conflict scan written to the ledger (17 rows): no defect found by reading; four rows are
  measurements left to the pre-flight (melonDS byte-identity after each task; Task 3's 55 keys on the made-up
  tree; the 128 keys on the clone; Task 4's comparison groups). One note carried to Task 4: devices.md:144 holds a
  second check-8 row the plan doesn't name. Pre-flight brief written (`preflight-brief.md`); pre-flight (Opus,
  read-only, scratch copy without `.git`) dispatched.

- 2026-10-16 14:17 CDT: pre-flight back (workspace `preflight.md`, 295 lines). Tasks 1–3 apply with five one-line
  corrections, none in Task 3: Task 1's import list lacks `PREF_SYSTEM` and its Step 5 count is 51 not 49; Task 2's
  constant-named-file test asserts `:8` where the edited fixture gives `:7`, its widened `_PREFS_NAME` matched the
  `name` a melonDS test substitutes (narrowed to a SCREAMING_CASE identifier), and its appended release tests need
  `import pytest`. Suite 664 → 664 → 685 → 703 on both Pythons; melonDS byte-identical after every task; the fork's
  offline scan gives exactly 128 keys in 9 places; Task 4's groups measured at 55 / 4 / 1 / 69 (63 default, 5
  tracker, 1 debug — the brief's 64 still counted `input_show_soft`); every by-eye item holds. One finding for the
  user, not a defect: the release receiver reads `video_vulkan_fastpath_enabled` (nothing writes it, no screen
  declares it) and `video_renderer_debug_tools_enabled`, so it is not "reads nothing back"; the key stays out of the
  128 (design decisions 3 and 5 are the user's). Rulings P-1..P-7 in the ledger. Task 1 dispatched (Opus) at
  `dd8cb8a` with P-1 and P-2.

- 2026-10-16 14:26 CDT: Task 1 implemented: `e6a4aa0` (the shared `android` module, melonDS shrunk to its `Spec`,
  the made-up tree in `tests/melonds_tree.py`, architecture.md's two rows, the task file); 664 passed, 1 skipped on
  3.13 and 3.11; the offline `2.0.1` scan byte-identical (13664 bytes); `scan melonds --reviewed` reproduces over
  the network. Implementer's observations (for the reviewer): `Spec.source` is unread; `row_classes` untested until
  Task 2; the architecture row and tree docstring name fork tests that land in Task 3. Review running.

- 2026-10-16 14:37 CDT: Task 1 reviewed: the code is the brief's byte for byte (the reviewer diffed both modules
  against the brief and the moved block against the old file; every message and every order kept); one Important,
  plan-mandated: architecture.md:80 still said `melonds` uses `cpp`'s `find`, now `android` does. Fix round 1
  (`90fc446`): the row names `android`; the unused `fragment` import dropped; 52 covering tests pass. Rulings in
  the ledger, including one carried to Task 2: a listed row class carrying `android:defaultValue` escapes the
  plain-row default guard, so Task 2's guard covers `rows` too, with an assertion. Deferred minors: `Spec.source`
  is read by nothing (final review); architecture.md:161 and the tree's docstring name Task 3's tests (recheck in
  Task 3); `screen_keys` takes `secrets`/`rows` where the other readers take the `spec` (polish). Scoped re-review
  running; `task-2-rulings.md` written.

- 2026-10-16 14:39 CDT: Task 1 complete (`dd8cb8a..90fc446`, re-review clean: both findings addressed, no new
  breakage). Task 2 dispatched (Opus) at `90fc446` with `task-2-rulings.md`; `task-3-rulings.md` drafted (the
  architecture row's `android` clause; the two ahead-of-fact sentences to recheck; the counts).

- 2026-10-16 14:57 CDT: Task 2 implemented: `7d734f4` (the readers' extensions with 16 tests, `pack_release` with 5,
  scanning.md's release-rules row and git-only sentence, architecture.md's release row, the task file); 685 passed,
  1 skipped on 3.13 and 3.11; melonDS byte-identical offline and `--reviewed` reproduces. One change beyond the
  brief, for the reviewer to judge: the brief's `_FUN` pattern backtracked exponentially with indentation (4 s of a
  4 s scan of the `2.0.1` clone); the implementer's `^\s*(?:[\w<>,]+\s+)*fun…` matches identically on every clone
  line the old one finishes and scans in 0.06 s. Also raised: the `.edit` lookback for a setter in a two-file class
  searches the whole file (the plan's design). Review running.

- 2026-10-16 15:11 CDT: Task 2 reviewed: the code is the brief plus the six rulings (diffed); the `_FUN` rewrite
  confirmed by probe and kept; three Important. Two are silent-miss gaps in the brief's own code, both reproduced
  by probes: `_body_end` counted braces and a `{` inside a string in a skipped function ran the skip to the class's
  end (fix: a body ends at the line that is the signature's indent plus `}`, else an error); `_route`'s `.edit`
  lookback crossed functions, so a setter through an `editor` parameter took another function's file (fix: the
  lookback stops at the enclosing function). The third is a plan contradiction I ruled on the plan's side: Review
  Focus 4 said a newest release with no APK or marked prerelease must be an error, but with the entry's
  `fallbackToOlderReleases` on, Obtainium installs the older release, so that is the pack's pick (design decision
  2); the tests pin it instead (a newer prerelease the pick skips; the fallback with the real entry). Pulled in:
  any-persist guard for row classes; a linearity test for `_FUN`; the release tests' imports to the top; `DOTALL`
  dropped. Deferred: a helper call with a non-constant default blames the key. Fix round 1 running.

- 2026-10-16 15:31 CDT: Task 2 fix round 1 (`8858c73`): all seven findings addressed (688 passed, 1 skipped on both
  Pythons; melonDS byte-identical), but the re-reviewer found my ruling's word "exactly" reopened the silent skip:
  a skipped body closing as `} // end` runs on to the next function's same-indent `}`. Round 2 dispatched: the body
  ends at the first later line indented no deeper than the signature, which must begin with `}`, else an error;
  the task file's claim corrected; the function-start pattern widened (generic extension signatures, `init`,
  `constructor`). The re-reviewer's case sets: the new body rule runs on 15 of the fork's 2661 brace-bodied
  functions and 4 of melonDS's 1511, all ending where the brace count did; the only two-file class in the fork has
  every setter's `.edit` in its own function.

- 2026-10-16 15:36 CDT: Task 2 fix round 2 (`77fcca5`): the dedent rule for skipped and helper bodies; the task
  file's sentence corrected; the function-start pattern widened (annotations count as modifiers). 688 passed, 1
  skipped on both Pythons; melonDS byte-identical. Deferred minor: a property accessor doesn't stop the `.edit`
  lookback (none in the fork's one two-file class). Round-2 re-review running.

- 2026-10-16 15:46 CDT: Task 2 round-2 re-review: the three findings addressed; one new latent Important in my
  dedent rule (a tab-indented signature with a space-indented body counts a tab as one character and skips to the
  class's end silently; no such line in the fork's code files) and two minors (`} else {` at the signature's indent
  closes a body early; anchoring the function-start pattern lost annotated signatures with arguments). Round 3
  dispatched: mixed indentation is a loud error; a `}` line that reopens a brace continues the body; the old
  unanchored form returns as an alternative. The reviewer's sweep: across 5,401 functions in both clones, only 4
  (none in a code file) end differently under the new and old rules.

- 2026-10-16 15:51 CDT: Task 2 fix round 3 (`ea5207b`): mixed indentation around a skipped body is a loud error; a
  `}` line that reopens a brace continues the body; the unanchored `fun <name>(` form back in the lookback stop.
  690 passed, 1 skipped on both Pythons; melonDS byte-identical. Round-3 re-review running.

- 2026-10-16 15:58 CDT: Task 2 complete (`90fc446..ea5207b`; round-3 re-review clean). The re-reviewer's sweep
  over both clones: the ten functions the skip rule runs on end on the same line under the new and old rules; the
  restored lookback stop changes no outcome over every setter call. Two latent zero-incidence minors ledgered
  (`{` counted on a closing line; an annotation argument with `)` plus a generic extension). Task 3 dispatched
  (Opus) at `ea5207b` with `task-3-rulings.md`; `task-4-rulings.md` drafted.

- 2026-10-16 16:06 CDT: Task 3 implemented: `bb0fe2d` (`watermelonds.py`, its registration, 18 tests on melonDS's
  tree overlaid with 15 replaced and 15 added files, architecture.md's two rows, the task file); 708 passed, 1
  skipped on 3.13 and 3.11; the offline scan of the `0.8.0.rc2` clone matches the plan's block exactly (128 keys in
  9 places); melonDS byte-identical; the stricter skip and `.edit` rules quiet on the clone. Review running.

- 2026-10-16 16:17 CDT: Task 3 reviewed: spec compliant (both new files line-identical to the plan's blocks),
  Approved, no Important; the reviewer checked every Spec path and token against the `0.8.0.rc2` clone, that the
  skipped bodies hold no named key, and that every preferences-file opener in `app/src` is in the Spec or the
  approved exclusion. Deferred minors (test gaps; the module docstring's "restore functions"; the untested default
  pack folder) in the ledger for the final review. No trailers on any of the branch's seven commits. Task 3
  complete (`ea5207b..bb0fe2d`). Task 4 dispatched (Opus) at `bb0fe2d` with `task-4-rulings.md`; it needs the
  network (the pack's pick through the GitHub API, the source from GitHub).

- 2026-10-16 16:36 CDT: Task 4 implemented: `e5ed822`; WatermelonDS `0.8.0.rc2` (`6f716d7`) scanned from GitHub
  through the pack's pick: 128 keys in 9 places, exactly as the plan expected, no scanner or test change; accepted;
  `--reviewed` reproduces, a rescan says No change, the four other apps reproduce; every by-eye item holds; the
  comparison with melonDS's 60 keys: same 55, changed 4, gone 1, added 69 (63 default, 5 tracker, 1 debug); 708
  passed, 1 skipped on both Pythons. The second check-8 row in devices.md left (check 8 still unrun). Review
  running.

- 2026-10-16 16:46 CDT: Task 4 reviewed: spec compliant; the reviewer re-derived every count from the two stored
  scans and the research's tables (they agree on every axis) and found no stale doc sentence; two Important, both
  from the plan's and my own text: my ruling had read the brief's "reads nothing back" as "the receiver reads no
  keys", where the research meant the receiver gives reap no read-back (logcat only) — the record gets both
  facts; and writing.md's new ROM-folder rule caught a file grant (the DSi camera image) and folder picks that
  are deliberately not places (DLDI SD card, shader folder) — reworded to folder grants only, with the untracked
  folders named. Three minors pulled in (the task file's citations, the H-table pointer, the receiver's `1.0`
  float encoding). Fix round 1 running.

- 2026-10-16 16:53 CDT: Task 4 fix round 1 (`98c71e6`): writing.md's rule reworded to folder grants with the
  untracked picked folders named; the receiver record keeps its two reads and adds "no read-back, logcat only";
  the task file's citations, the pointer to the research's table (section C, not H as I had said) and the `1.0`
  float note. 4 covering tests pass. Scoped re-review running.

- 2026-10-16 16:59 CDT: Task 4 complete (`bb0fe2d..98c71e6`, re-review clean). The re-reviewer enumerated every
  persisted grant in the fork at `6f716d7`: seven folder grants (five places; the DLDI SD card and shader folders
  untracked) and the file grants (DSi camera image, backgrounds, GBA-slot ROM and save), so the reworded rule
  names exactly the untracked folders and excludes every file. Minors for the final wave: the task file's "70
  rows" (17 rows naming 70 keys); the accepted plan's copy keeps four superseded sentences. For the user: "you say
  which are ROM folders" names no mechanism. All four tasks done; the final whole-branch review (Opus) dispatched
  over `dd8cb8a..98c71e6`, pointed at the ledger's deferred and parked lines.

- 2026-10-16 17:25 CDT: final whole-branch review (Opus) back: With fixes. The reviewer re-ran both offline scans
  (byte-identical) and the suite, probed the fork's whole `app/src` for keyed calls outside the Spec's files (only
  the receiver's one key is missed, the parked decision), and reproduced Task 4's numbers. Two Important: writing.md
  said melonDS's picks add to its ROM set (melonDS `2.0.1` replaces the set with one folder; only the fork adds),
  and a skipped or helper body is never read, so a named key added inside one in a later release would vanish
  silently and a changed helper would give a wrong default without a report change. Both fixed in one wave with
  the record fixes (the docstring, the task files' citations, the plan copy's superseded sentences and boxes, the
  planning task file's Status). Parked for the user: a typed non-persistent element is dropped (plan rule); a list
  with no arrays is a string without the design's class condition (the plan's deviation stands); `android.py` is a
  melonDS-family module, not yet the base for the next `preferences` apps. Fix wave running.

- 2026-10-16 17:51 CDT: final fix wave (`291acf9`): a named key inside a skipped or helper body is a scanner
  problem and the helper is pinned by its body token; writing.md's rule names WatermelonDS's ROM folders only; the
  docstring, the task files' citations, the plan copy (the superseded sentences, the boxes, one header sentence
  pointing here) and the planning task file's Status. 710 passed, 1 skipped on both Pythons; both offline scans
  byte-identical; both `--reviewed` reproduce. One existing test's skipped `catch` body had a literal key, which
  the new check rightly rejects; it now uses an unresolved identifier and still proves its point. Scoped
  re-review running.

- 2026-10-16 18:03 CDT: the wave's re-review clean (all nine items; the named-key check runs on four real bodies and
  names nothing; the helper pin matches the fork's line). Five minors parked, three of them record prose: the plan
  copy's Review Focus 4 rewording credits the fallback for the prerelease skip (`includePrereleases: false` does
  that regardless) and omits two tests; "results go to logcat only" is too strong (the receiver also writes
  capture files; the true clause is "no settings read-back for reap"); two task files still say "brief lines".
  Run finished: branch at `291acf9`. This file copied to the main checkout's `tasks/`; the SDD ledger appended
  below so it goes with the worktree.

## Open / blocked

- **Merge waits on the user** ("merge" means the merge only). Before it: commit this run file on the branch
  (the plan header and the planning task file point at it), and, if wanted, the three parked prose fixes above.
- **Removing the worktree and branch** waits on the user's word.
- **Decisions for the user, from the run:** whether the release receiver becomes a code file, adding
  `video_vulkan_fastpath_enabled` (129 keys); the writing.md rule's "you say which are ROM folders" (no mechanism
  named; `settings.folders.roms` takes one path); the two parked reader rules (a typed `persistent="false"`
  element is dropped; a list with no arrays is a `string` without the design's class condition); `android.py` is a
  melonDS-family module (paths, flavors, helpers hard-coded), so the next `preferences` app's scanner starts by
  splitting generic readers from melonDS-family places.
- **Deferred reader gaps, all zero incidence on both releases:** dotless getters (`_CALL` needs `.get`); a second
  opener in a single-role class; property accessors and `@A("x()") fun <T> …` signatures don't stop the `.edit`
  lookback; `{` counted on a closing line; a skipped one-line body or code after `{` on the signature unread; a
  `getEnumPreference` call inside a skipped body unchecked; a second `KNOWN_HELPERS` entry would be read the enum
  way; `Spec.source` unread; `pack_release`'s `problem`, non-GitHub and fetch-failure branches untested.

## SDD ledger (copied from the worktree's ignored workspace at the end of the run)


- For the user: the writing.md rule's wording (folder grants, untracked folders listed) is my ruling on a plan
  sentence; reword at phase 3's gate if you want it narrower.
- For the user: whether the release receiver becomes a code file (adds `video_vulkan_fastpath_enabled`, 129 keys)
  — at phase 3's gate.
- Merge waits on the user.
# SDD ledger — plan: plans/2026-10-16-watermelonds-scanner.md

Worktree `.claude/worktrees/watermelonds-scanner`, branch `watermelonds-scanner` from `main` at `dd8cb8a`. Baseline
B in the worktree at `dd8cb8a`: 664 passed, 1 skipped (3.13, run by the controller 2026-10-16 13:38 CDT; the
Handoff's B of 664 at `3f10a07` holds, `dd8cb8a` being docs only). Every subagent on Opus (memory
`subagent-models`). Briefs cut with `sed -n`: Task 1 = plan 132–1037, Task 2 = 1038–1922, Task 3 = 1923–3218,
Task 4 = 3219–3423 (with "After the run"). Run notes: `tasks/2026-10-16-watermelonds-scanner-run.md` (untracked
in the worktree; copied to the main checkout before the worktree goes).

Setup: Ruling: the SDD workspace and briefs made by hand (mkdir, sed by line range), as in the melonDS run,
because the worktree guard refuses `bash <script>`, `awk` and compound commands — cost if wrong: a brief cut one
line off; checked: task-4-brief starts "### Task 4", task-3-brief ends with the closing fence of Step 8.
Setup: Ruling: each implementer writes its own task file `tasks/2026-10-16-watermelonds-scanner-task-<N>-<slug>.md`
and commits it by name, never `tasks/` as a whole (the controller's run notes are untracked there) — cost if
wrong: one extra file per commit.

## Conflict scan (before Task 1)

Spec reachable: `docs/spec.md` feature 13, `docs/topics/scanning.md`, `docs/topics/writing.md`; decisions in
`plans/2026-10-16-watermelonds-scanner-design.md` (last section: the user's answers).

| pair / task | produces vs consumes | found |
|---|---|---|
| T1 ↔ T2 (`android.py`) | T2 replaces `_PARENT`, `_GETTER`, `_SETTER`, `_LITERAL`, `_PREFS_NAME`, `CodeFile`, `code_keys`, `named_preferences_file`, two statements in `kind` and two lines in `screen_keys`; T1's module defines each with the exact text T2 quotes (plan 285–288, 292, 299, 309–314, 458–459, 497–498, 571, 637) | agree |
| T1 ↔ T2 (`Spec`) | T2's `spec()` helper and T3's `SPEC` pass the 14 fields T1's dataclass declares (source … secrets, `row_classes`) | agree |
| T1 ↔ T3 (`tests/melonds_tree.py`) | T3 overlays `base.FILES` and names `base.XML`, `GITHUB_XML`, `FRAGMENTS`, `PREFERENCES`, `HEAD`, `APP_CONFIG_KT`, `GRADLE_KTS`, `WORKFLOW`, `PREF_MAIN`, `PREF_SYSTEM`, `PREF_SAVE_FILES`, `PREF_UPDATES_GITHUB`, `ARRAYS_XML`, `STRINGS_XML`, `GITHUB_CONSTANTS_KT`, `fragment`, `SCREEN_KEYS`, `CODE_KEYS`; all exist in `tests/test_scan_melonds.py` today (lines 7–12, 14, 26, 71, 90, 97, 175, 203, 277, 287, 307, 328, 643, 924, 929), inside the block T1 moves (7–930) | agree |
| T1 ↔ T3 (replace targets) | `versionName = "2.0.1"` (:22), `applicationId = "me.magnum.melonds"` (:35), `./gradlew :app:assembleGitHubProdRelease` (:75) each occur in the fixture named; base has no `pref_video.xml`, `pref_input.xml`, `pref_retroachievements.xml`, no `settings_home_*`, no `video_renderer*` array, no `<string name="input">`, so the overlay adds, never clashes | agree |
| T1 ↔ T4 (byte-identity) | T1 Step 7 expects `13664 vs 13664`; `melonds.scan.json` is 13664 bytes, commit `5ec3648d…`, `target_sdk` 36 | agree |
| T2 ↔ T3 (`CodeFile`, helpers, skips) | T3's `CodeFile(BACKUP_MANAGER, skip=("restore", "restoreSettingsJson", "createCheatsJson"))`: all three are single-line `fun` signatures with brace bodies in T3's fixture; `CodeFile(UPDATES, receivers=…)`: every setter sits in a `statePreferences.edit {` block, every getter is on a named receiver; `getEnumPreference` has a brace body (T2's helper rule reads `lines[index+1:end]`) | agree |
| T2 ↔ T3 (`pack_release`) | T3's `newest(cache, http, pack_dir)` → `pack_release(cache, SOURCE, PACK_ID, http, pack_dir)`; the CLI calls `scanner.newest(cache)` (cli.py:125, :177), so the defaults `Http()` and `cache.root.parent / "cache" / "packs"` apply (`GitCache.root` = `var/sources`) | agree |
| T2 self (`pack_release` tests vs `reap.pack`) | `fetch_pack(http, dir, "latest")` GETs `{PACK_API}/releases/latest` then the asset `obtainium-emulation-pack-v8.0.1.json`; `parse_pack` needs only `apps`; `Pack.tag`, `by_id`, `PackEntry.url/source/problem/settings/name` exist; `resolve_github` GETs only `…/releases?per_page=100` (no `/latest` without `verifyLatestTag`); `_select` with `includePrereleases` false skips `0.7.0.rc5`, sorts by date, takes `0.8.0.rc2`; `filter_apks` with no regex keeps every `.apk`; the no-APK case raises `… no release with a matching APK in …`; `FakeWeb` raises on any other URL; the existing `Tags` fake maps name → `<name>-commit`; `tag_release` raises `{url}: no tag {name}` | agree |
| T2 self (errors) | `ResolveError`, `CacheError`, `NetError` all extend `ReapError` (errors.py:13–33) | agree |
| T2 self (reader tests) | line numbers recomputed from the fixtures: REPO:5 (constant through a class), REPO:5 (split call), UPDATES:11 (skip setter), :16 (unrouted read), :10 (write with no `.edit`), BACKUP:16 (`key` in a function not skipped), REPO:22 (helper with a constant key), :18 (unreadable helper), :8 (unknown helper), DEBUG_STATE:8 — all as asserted | agree |
| T2 self (counts) | Step 11 expects B + 21; 16 reader tests + 5 release tests = 21 `def test_` in the brief | agree |
| T3 self (counts) | Step 4 expects 18; 18 `def test_` in the brief; `where` lines DEBUG_STATE:9 and TRACKER:4 recomputed from the fixtures as written | agree |
| T3 self (55 keys, 9 places) | depends on base's key count after the overlay; only a run decides | open: the pre-flight measures it |
| T3 ↔ T4 (128 keys) | T3 Step 5 and T4 Step 1 expect the same 128 = 120 + 2 + 1 + 5 in 9 places; the research's 129 less `input_show_soft` | agree; the pre-flight measures it on the clone |
| T4 self (comparison groups) | 55 / 4 / 1 / 69 are the research's numbers at the same commit | open: the pre-flight measures them |
| T1, T2, T3, T4 (docs anchors) | architecture.md:79 (`scan/gitcache.py, scan/release.py` row), :80 (`scan/apps/` row), :161 (`app source` row); scanning.md:385 (release-rules first row), :495–496 (the git-only sentence, wrapped), :457 (WatermelonDS's Starting-facts row); writing.md:168 (the grant-table bullet), :232–233 (the hotkeys note, wrapped); spec.md:9–12 (the Status paragraph, already `Updated 2026-10-16`); devices.md:122 (check 8); defaults.md:90 (the "reported" sentence) — all exist as quoted | agree; note: devices.md:144 holds a second check-8 row ("deferred to the settings revision") the plan doesn't name, carried to Task 4's dispatch as a pointer |
| T1 self (tokens) | T1's melonDS `Spec` carries exactly today's `_CODE_FILES`, `_SAVES_TOKENS`, `_STATES_TOKENS`, `_GRANT_TOKENS`, the two ROM tokens and the SRAM token (melonds.py:108–133, 480–483); `rom_branch` = `_SAVES_TOKENS[3]` | agree |

No defect found by reading. The open rows are measurements the pre-flight makes (the melonDS byte-identity after
each task; the 55 and 128 counts; the comparison groups; whether `_FUN`'s key-helper rule and the new `_PARENT`
stay quiet on melonDS `2.0.1`'s real files).

Setup: Ruling: the pre-flight's scratch copy excludes `.git`, `.venv`, `var` and `.superpowers`, and runs no git
command, so nothing it does can touch the worktree's branch or index (a copied `.git` file would point at the
real worktree's gitdir) — cost if wrong: `uv run` in the copy needs git metadata and fails, which the pre-flight
reports.

## Pre-flight (Opus, read-only; report `preflight.md`)

Tasks 1–3 apply with five one-line corrections (two in Task 1's text, three in Task 2's); Task 3 verbatim. Suite 664
→ 664 → 685 → 703 (3.13; 703 on 3.11). melonDS byte-identical after every task. WatermelonDS offline: 128 keys in 9
places, the brief's block exactly. Task 4's groups measured: same 55, changed 4, gone 1, added 69 (63 default / 5
tracker / 1 debug); every by-eye item holds; 89 screen + 31 code-only; types as the brief says. Conflict-scan
correction: the "DEBUG_STATE:8" row held for t2's first assertion only; the second (after the `.replace` deletes a
line) is `:7`. Rulings:

- Pre-flight P-1 (D1): Ruling: fixed in Task 1 — the import list in `tests/test_scan_melonds.py` gains
  `PREF_SYSTEM` (the brief's grep misses it; `test_an_app_fragment_is_followed` names it) — cost if wrong: none.
- Pre-flight P-2 (D2): Ruling: Task 1 Step 5 expects 51 passed (48 + `test_architecture.py`'s 3), not 49 — wording
  — cost if wrong: none.
- Pre-flight P-3 (D3): Ruling: fixed in Task 2 — `test_a_preferences_file_named_by_a_constant`'s second assertion
  matches `DebugCommandStateStore\.kt:7:` (the `.replace` deletes a fixture line above the call) — cost if wrong:
  none.
- Pre-flight P-4 (D4): Ruling: fixed in Task 2 — `_PREFS_NAME`'s identifier branch is `([A-Z_][A-Z0-9_]*)` (a
  SCREAMING_CASE constant), because the brief's `([A-Za-z_]\w*)` matched the `name` that melonDS's test
  `test_a_moved_default_preferences_file_is_a_scanner_problem` substitutes and broke that test; the brief itself
  says an extension that isn't quiet on melonDS is narrowed, never the melonDS test — every real site in the fork
  names `PREFERENCES_NAME` — cost if wrong: a fork naming its file through a camelCase `val` gets "no
  getSharedPreferences" instead of the constant message; loud either way.
- Pre-flight P-5 (D5): Ruling: fixed in Task 2 — the block appended to `tests/test_scan_release.py` starts with
  `import json`, `import pytest`; the brief's note that `pytest` is already imported there is wrong — cost if wrong:
  none.
- Pre-flight P-6 (t4:62): Ruling: Task 4's dispatch carries the measured split of the 69 added keys: 63 in the
  default file (the brief's 64 still counts `input_show_soft`), 5 tracker, 1 debug — cost if wrong: a wrong number
  in Task 4's task file, which its review reads.
- Pre-flight P-7 (`video_vulkan_fastpath_enabled`): Ruling: not stored in this run; recorded for the user — the
  release receiver (`app/src/release/…/ReleaseStateCommandReceiver.kt:107–108`) reads this bool (default `false`)
  that nothing in `app/src` writes and no screen declares, and also reads `video_renderer_debug_tools_enabled`
  (`:51`), so Task 4's record of the receiver says it reads those two keys, not "reads nothing back"; the design
  view's decisions 3 (the receiver is recorded, not stored) and 5 (128 keys) are the user's, and making the receiver
  a code file would change the count the user approved — the user decides at phase 3's gate — cost if wrong: one
  legacy key absent from the stored scan until a later accept adds it.
- Pre-flight note (t2:862): the scanning.md sentence's opening code span is mis-quoted in the brief (a doubled
  backtick); Task 2's implementer writes it in the form the old sentence has — wording only.

Task 1 dispatched (Opus) at BASE `dd8cb8a` with P-1 and P-2.

Task 1 implemented: `e6a4aa0` (6 files); Step 2 48 passed, Step 5 51, Step 7 byte-identical (13664), Step 8
reproduces over the network; 664 passed, 1 skipped on 3.13 and 3.11; `where` (70 entries) and `SPEC` (70 values)
identical to the old module on the clone. Implementer concerns (observations, left for the reviewer to weigh):
`Spec.source` unread yet; `row_classes` untested until Task 2; architecture.md:161 and the tree's docstring name
fork tests that land in Task 3. Review package `task-1-review-package.md` (dd8cb8a..e6a4aa0). Reviewer (Opus)
dispatched.

Task 1 reviewed (~14:30 CDT): the code is the brief's byte for byte (the reviewer diffed both modules against the
brief's blocks and the moved block against the old file); every ScanError text and every order kept; Needs fixes on
one Important, plan-mandated. ⚠️ items (Steps 7, 8, 9's lines) resolved by the controller: the implementer's report
quotes each output line verbatim, and the pre-flight ran Step 7 independently with the same result.
- Task 1 Important 1 (plan-mandated, architecture.md:80): Ruling: fixed in round 1 — the `scan/apps/` row's clause
  becomes "`find`, which `esde`, `ppsspp` and `android` use" (melonds.py no longer imports `cpp`; android.py:27
  does) — Docs first — cost if wrong: a word. Task 3's row (plan 3196) repeats the clause: carried to Task 3's
  dispatch.
- Task 1 Minor 2 (`fragment` imported, unused, tests/test_scan_melonds.py:18, plan-mandated list): Ruling: pulled into
  round 1 — dropped from the import list — cost if wrong: one line.
- Task 1 Minor 3 (android.py:120 says a listed row class "is checked for a persist call"; nothing checks until
  Task 2, and a listed row class carrying `android:defaultValue` escapes the `_ROW` default guard at :286):
  Ruling: Task 2's dispatch carries it — Task 2 adds the persist check as planned, and its `screen_keys` guard for
  a plain Preference with a default covers a listed row class too (`element.tag == _ROW or element.tag in rows`),
  with an assertion in `test_a_listed_row_class_stores_nothing_unless_it_persists` for a listed row class that
  carries a default — "never a key missed silently" — cost if wrong: a condition and an assertion.
- Task 1: minor (deferred to Task 3's docs step): architecture.md:161 and tests/melonds_tree.py:1–2 name fork tests
  that land in Task 3; recheck then.
- Task 1: minor (deferred to the final review): android.py:107 `Spec.source` is read by nothing; `newest` reads the
  module's `SOURCE`, so the URL is held twice.
- Task 1: minor (deferred): android.py:274 vs :357 `screen_keys` takes `secrets` and `rows` while the other readers
  take the `spec` (brief-mandated signatures; polish).
- Task 1: minor (note): the implementer's report put the Modules row at line 132; it is line 80.
Task 1: fix round 1/5 dispatched (resume the implementer); FIX_BASE `e6a4aa0`.
Fix `90fc446`: the architecture row names `android`; `fragment` dropped from the import list; covering tests
(`test_docs_terms`, `test_architecture`, `test_scan_melonds`) 52 passed. Scoped re-review (Opus) dispatched over
`e6a4aa0..90fc446` (package `task-1-fix-1-package.md`).
Task 1: fix round 1/5 (2 addressed, 0 open — the architecture row names `android`; the unused `fragment` import;
commits e6a4aa0..90fc446). Re-reviewer: only three modules import `cpp` (`android`, `ppsspp`, `esde`); an AST check
shows every remaining import used; no new breakage.
Task 1: complete (commits dd8cb8a..90fc446, review clean)

Task 2 dispatched (Opus) at BASE `90fc446` with `task-2-rulings.md` (P-3, P-4, P-5, the t2:862 wording, Task 1
Minor 3's row-class default guard).

Task 2 implemented (14:57 CDT): `7d734f4`; 685 passed, 1 skipped on 3.13 and 3.11; Step 4 64 passed, Step 8 10;
melonDS byte-identical offline and `--reviewed` reproduces over the network. Implementer's concerns, with the
reviewer: (1) one change beyond the brief and rulings — the brief's `_FUN` pattern `^\s*(?:[\w<>, ]+\s)*fun…`
backtracks exponentially with a line's indent (4.0 s of the 4.1 s offline scan on the 2.0.1 clone, ~1 s per line at
32 spaces, ×1.65 per extra space); replaced with `^\s*(?:[\w<>,]+\s+)*fun…`, identical matches and groups on the
38,585 clone lines the old pattern finishes, scan 0.06 s; no speed test added; (2) the brief's `.edit` lookback for
a setter in a `receivers` file searches back through the whole file, so a write through an `editor` parameter
would take an earlier function's file silently; (3) `Spec.named_files`'s comment now says the file name may be a
`const val`. Review package `task-2-review-package.md` (90fc446..7d734f4). Reviewer (Opus) dispatched.

Task 2 reviewed (~15:05 CDT): the code is the brief plus the six rulings (diffed `code_keys`…`_record` against the
brief: identical); the `_FUN` deviation confirmed correct by probe (exponential vs linear, identical groups on 11
signature shapes, a strict superset); Needs fixes on three Important. ⚠️ items resolved by the controller: the
byte-identity and suite lines are quoted verbatim in the implementer's report; scanning.md's "same client and token
as `reap pack`" holds because Task 3's `newest` builds `Http()`, which reads `GITHUB_TOKEN` as every `Http` does
(net.py:95–96); whether the fork's real files have the two silent shapes is measured by Task 3's offline run.
- Task 2 Important 1 (brief-mandated `_body_end`: brace counting ignores string literals, so a `{` in a string inside
  a skipped or helper function runs the skip to the class's end, and a body that never closes skips to the file's
  end): Ruling: fixed in round 1 — a brace-bodied function's body ends at the first later line that is exactly the
  signature's indentation plus `}`; a body with no such line is a ScanError naming the function; the
  expression-body and same-line cases keep their rule; a test puts a keyed function after a skipped one whose body
  holds `startsWith("{")` and reads the key, and a never-closing body raises — Review Focus 2, "never a key missed
  silently" — cost if wrong: a real skipped or helper function that closes at another indent trips the error on
  the clone (Task 3's offline run shows it; the three skipped functions and the helper are ordinary Kotlin).
- Task 2 Important 2 (brief-mandated `.edit` lookback over the whole file: a setter through an `editor` parameter
  in a later function takes an earlier function's file silently): Ruling: fixed in round 1 — the lookback stops at
  the nearest preceding line that starts a function (a `_FUN` match, or the first line of a multi-line signature,
  which `_FUN` can't match: use a pattern that needs only `fun <name>(`), raising the existing "no .edit before it"
  message; a third case in `test_an_unrouted_receiver_is_a_scanner_problem` with the reviewer's shape — Review
  Focus 5 — cost if wrong: a real two-file class writing through an editor built in another function trips the
  error (Task 3's offline run shows it).
- Task 2 Important 3 (Review Focus 4 vs `pack_release` under the real entry's `fallbackToOlderReleases: true`: a
  newest release with no APK, or one GitHub marks a prerelease, yields the older release, not a scanner problem):
  Ruling: the rule stands and Review Focus 4's wording is overbroad — the design view's decision 2 (the user) makes
  the release "the pack's pick, as Obtainium picks it", and with fallback on Obtainium installs the older release,
  so scanning it is scanning the pack's pick, not "some other commit"; what must never happen is scanning a commit
  the pack doesn't install, which the entry, APK, prerelease and tag checks still guarantee; pulled into round 1:
  `test_pack_release_takes_the_entrys_github_pick` gains a newer prerelease (`0.8.0.rc3`, 2026-10-01, prerelease)
  that the pick skips, so the test shows the flag, not the tag, decides; and one test with the real `ENTRY` pins
  the fallback (newest without an APK → the older release) — cost if wrong: a later maintainer wants the fallback
  loud; one test to flip.
- Task 2 Minor 4 (the row-class guard checks only `_PERSISTS`'s four tokens): Ruling: pulled into round 1 — the
  guard uses `\bpersist[A-Z]\w*\(` (any persist call), with one assertion (`persistLong(`) — cost if wrong: none.
- Task 2 Minor 6 (no test pins `_FUN`'s linearity): Ruling: pulled into round 1 — one test asserting
  `_FUN.match(" " * 64 + "val x = foo(a, b)") is None` (the brief's pattern would not finish) — a regression guard
  for a cliff, not a ritual — cost if wrong: one test.
- Task 2 Minor 7 (ruling 3 put `import json` / `import pytest` mid-file): Ruling: pulled into round 1 — the imports
  move to the top of `tests/test_scan_release.py` — cost if wrong: none.
- Task 2 Minor 9 (`re.DOTALL` on `_PARENT` does nothing): Ruling: pulled into round 1 — dropped — cost if wrong:
  none (`[^{]` crosses newlines).
- Task 2: minor (deferred): android.py:437 a `getEnumPreference` call whose default isn't `Enum.CONST` fails loud
  but blames the key.
Task 2: fix round 1/5 dispatched (resume the implementer); FIX_BASE `7d734f4`.
Fix `8858c73`: a skipped or helper body ends at its own closing brace (else a ScanError); the `.edit` lookback stops at
the enclosing function; any persist call marks a listed row; the pick, the fallback and `_FUN`'s linearity pinned;
imports at the top; `DOTALL` dropped. Covering 74 passed (18 android + 48 melonDS + 8 release); 688 passed, 1
skipped on both Pythons; melonDS byte-identical offline and `--reviewed` reproduces. Implementer's choice beyond the
ruling, with the re-reviewer: `_body_end` runs only for skipped functions and those taking `key: String` (other
bodies are read line by line, so an odd closing indent there isn't an error). Scoped re-review (Opus) dispatched
over `7d734f4..8858c73` (package `task-2-fix-1-package.md`).
Task 2: fix round 1/5 (7 addressed, 1 new Important open — a skipped body closing as `} // end` or `}  ` runs on
silently to the next function's same-indent `}`, because the ruled rule compared the line exactly; commits
7d734f4..8858c73). Re-reviewer's case sets: `_body_end` runs on 15 of 2661 brace-bodied functions in the fork and 4
of 1511 in melonDS, all ending where the brace count did; the "only used bodies" choice weakens nothing (sound);
`_FUN_START` misses 21 of 3935 declaration lines in the fork (generic extension signatures, `init`, accessors,
secondary constructors), none in the one receivers file.
- Task 2 round-1 Important (my rule's word "exactly"): Ruling: fixed in round 2 — a brace-bodied skipped or helper
  function's body ends at the first later non-blank line whose indentation is at most the signature's; that line
  must begin, after its indent, with `}` (trailing whitespace or a comment allowed), else — or at end of file — a
  ScanError that the body never closes; tests: `} // end restore` closes the body and a key after it is read; a
  dedented line that isn't `}` raises — cost if wrong: a real skipped function with an odd close trips the error
  (Task 3's offline run shows it).
- Task 2 round-1 Minor (the task file's lines 104–105 claim `} // end` stops the scan): Ruling: pulled into round 2
  — the sentence states the round-2 rule — cost if wrong: a wrong sentence.
- Task 2 round-1 Minor (`_FUN_START` misses generic extension signatures, `init` blocks, accessors, secondary
  constructors): Ruling: pulled into round 2 — `_FUN_START` needs only the leading modifiers then `fun\b`, and also
  stops at `init {` and `constructor(`; one assertion with `fun <T> List<T>.ext(` — cost if wrong: none on the
  receivers file.
Task 2: fix round 2/5 dispatched (resume the implementer); FIX_BASE `8858c73`.
Fix `77fcca5`: the dedent rule for skipped and helper bodies (a trailing comment allowed; a dedent that isn't `}`
raises); the task file's sentence corrected; `_FUN_START` stops at any modifiers (annotations included) then `fun`,
at `init {` and `constructor(`. Covering 66 passed (18 + 48); 688 passed, 1 skipped on both Pythons (assertions,
not tests); melonDS byte-identical and `--reviewed` reproduces.
- Task 2: minor (deferred): the `.edit` lookback doesn't stop at a property accessor (`get()` / `set(value) {`), so
  a setter inside an accessor with no `.edit` of its own could take an earlier function's file; none in the one
  receivers file (the implementer's note).
Scoped re-review round 2 (Opus) dispatched over `8858c73..77fcca5` (package `task-2-fix-2-package.md`).
Task 2: fix round 2/5 (3 addressed, 1 new Important open — a tab-indented signature with a space-indented body:
indent measured in characters, so the skip runs to the class's column-0 `}` silently; commits 8858c73..77fcca5).
Re-reviewer's case set: the rule runs on 10 fork functions and 1 melonDS function, all ending where the brace count
did; across 5,401 functions in both clones only 4 (none a code file's) end differently; no tab-indented line in the
fork's 11 code files; a column-0 comment inside a skipped body now raises loudly (0 occurrences).
- Task 2 round-2 Important (mixed tab/space indentation): Ruling: fixed in round 3 — where a line's leading
  whitespace and the signature's aren't one a prefix of the other, the scanner can't compare depth and raises a
  ScanError naming the function; test: a tab-indented signature with a space-indented body raises — cost if wrong:
  a real mixed-indent skipped function trips the error (none in the code files).
- Task 2 round-2 Minor (`} else {`, `} catch (…) {`, `}.also {` at the signature's indent close the body early, so a
  literal-key put in a skipped function's `catch` is read): Ruling: pulled into round 3 — a dedented `}` line that
  opens a brace again continues the body; test: a skipped `= try { … } catch (…) { putString("settings_restore_error", …) }`
  contributes no key and the next function's key is still read — cost if wrong: none on the case set.
- Task 2 round-2 Minor (anchoring `_FUN_START` lost `@Deprecated("…") fun`-style annotated signatures the old
  pattern stopped at): Ruling: pulled into round 3 — the old unanchored `fun <name>(` form returns as a further
  alternative; one assertion — cost if wrong: none (0 such lines in either clone).
Task 2: fix round 3/5 dispatched (resume the implementer); FIX_BASE `77fcca5`.
Fix `ea5207b`: mixed tabs and spaces around a skipped or helper body raise; a `}` line that opens a brace again
continues the body; `fun <name>(` back in `_FUN_START`; the skip fixture lifted to module level for the two new
tests. Covering 68 passed (20 + 48); 690 passed, 1 skipped on both Pythons; melonDS byte-identical and
`--reviewed` reproduces. Scoped re-review round 3 (Opus) dispatched over `77fcca5..ea5207b` (package
`task-2-fix-3-package.md`).
Task 2: fix round 3/5 (3 addressed, 0 open; commits 77fcca5..ea5207b). Re-reviewer: the ten case-set functions end on
the same `}` line under the new and old rules; across 2,719 + 1,558 block-body functions in the two clones the
rules differ only on the five tab cases and two `} else {` cases, none in a code file; the restored `_FUN_START`
alternative changes 0 lookback outcomes over every `put…(` call in both clones.
- Task 2: minor (deferred; latent, zero incidence): android.py:472 decides "opens a brace again" with `"{" not in
  rest`, so a `}.also { x }`, a `${…}` template or a `} // {` comment on the closing line continues the body; what
  follows is loud (the next signature raises "never closes") or harmless (the enclosing `}` ends it).
- Task 2: minor (deferred; latent, zero incidence): a signature with an annotation argument containing `)` and a
  generic-receiver extension (`@A("x()") fun <T> List<T>.ext(`) matches neither `_FUN_START` alternative.
Task 2: complete (commits 90fc446..ea5207b, review clean)

Task 3 dispatched (Opus) at BASE `ea5207b` with `task-3-rulings.md` (the architecture row's `android` clause; the two
ahead-of-fact sentences to recheck; counts 18 + 48 + 20 and 708; the stricter skip-body and `.edit` rules).

Task 3 implemented (~16:05 CDT): `bb0fe2d`; Step 4 86 passed; Step 5's offline block matches the brief's by `cmp`
(128 keys in 9 places); melonDS byte-identical; 708 passed, 1 skipped on both Pythons; the stricter rules quiet on
the clone (skips at SettingsBackupManager.kt:251, :341, :401; the helper at :122). Ruling 2 rechecked: both
sentences true (44 base files, 15 replaced, 15 added). Implementer's minors (with the reviewer): the module
docstring says "restore functions" are skipped where `createCheatsJson` is too; the task file's stamp is a minute
before the commit's. Review package `task-3-review-package.md` (ea5207b..bb0fe2d). Reviewer (Opus) dispatched.

Task 3 reviewed (~16:15 CDT): spec compliant (both new files line-identical to the brief's blocks: 1033/1033 and
130/130 lines; the Spec differs from melonDS's exactly as the brief's "How it differs" says), Approved, no Critical
or Important. Reviewer's checks on the clone: all 18 Spec files exist; every token appears exactly once; the three
skipped bodies hold no literal- or constant-keyed call; every `getSharedPreferences` opener in `app/src` is in the
Spec or is the approved exclusion (`RetroAchievementsHostOverrideReceiver.kt` delegates to `RA_ENDPOINT`); the two
line-number fixtures mirror the real files. ⚠️ items resolved by the controller: scanning.md:457's stale
WatermelonDS row is Task 4's Step 5 (in its brief); no trailers on any of the branch's seven commits (checked with
`git log --format=%B`); the real pack entry is Task 4's live run.
- Task 3: minor (deferred to the final review): test:883–886 `test_newest_is_the_packs_github_pick` would pass a
  highest-tag rule too; a later-dated higher-versioned prerelease (`0.9.0.rc1`) would pin the pack's pick.
- Task 3: minor (deferred): test:972–980 `restore`'s skip is covered only implicitly; an explicit loop over the
  three names would make Review Focus 2 visible.
- Task 3: minor (deferred): test:936–939 only `InGameLockedPreference` is made to persist; test:1001–1010 two of the
  fork's new tokens are never removed.
- Task 3: minor (deferred; plan-mandated text): watermelonds.py:6 says "restore functions … from the mirror file"
  where `createCheatsJson` is a cursor read and `restoreSettingsJson` reads the backup's `settings`; the comment at
  :67 is right.
- Task 3: minor (deferred): watermelonds.py:121 the default `pack_dir` derivation (`cache.root.parent / "cache" /
  "packs"`) is untested and couples to the CLI's `var/sources` layout; correct today.
Task 3: complete (commits ea5207b..bb0fe2d, review clean)

Task 4 dispatched (Opus) at BASE `bb0fe2d` with `task-4-rulings.md` (P-6's split; P-7's receiver record; the second
check-8 row; counts 708; the stricter rules; network and caches).

Task 4 implemented (~16:33 CDT): `e5ed822`; WatermelonDS `0.8.0.rc2` (`6f716d7`) scanned from GitHub through the
pack's pick, 128 keys in 9 places exactly as expected, no reader, Spec or test change; accepted; `--reviewed`
reproduces, a rescan says No change, the four other apps reproduce; every by-eye item holds; the groups match the
rulings (55 / 4 / 1 / 69 = 63 + 5 + 1); 708 passed, 1 skipped on both Pythons. Ruling 3: devices.md:144's Results
row left (check 8 still unrun). Implementer's concerns (with the reviewer): the writing.md sentence was placed
after the bullet's first `marker` sentence, not its second; ruling 2's "nothing in app/src writes
`video_vulkan_fastpath_enabled`" rests on the pre-flight's grep of the clone, not re-run through git. Review
package `task-4-review-package.md` (bb0fe2d..e5ed822). Reviewer (Opus) dispatched.

Task 4 reviewed (~16:43 CDT): spec compliant; the stored scan checked by the reviewer's own script against the
research's independent counts on every axis (types, the 31 code-only keys, the groups, the places; schema fields,
enum defaults, sorting, LF); two doc rows byte-identical to the brief, the rest re-wrapped; no stale neighbour in
`docs/`; Needs fixes on two Important, neither the implementer's. ⚠️ items resolved by the controller: the network
outputs and suite counts are quoted verbatim in the report; no trailers (checked at Task 3 for the branch; the
Task 4 commit's message is the brief's one line); the task file's receiver citations match the research's F.
- Task 4 Important 1 (ruling-mandated: my P-7 read the brief's "reads nothing back" as "the receiver reads no
  keys"; the research meant the receiver gives reap no read-back — results go to logcat only): Ruling: fixed in
  round 1 — the record keeps the two reads and adds that the receiver gives reap no read-back (logcat only), the
  fact the gate weighs against the mirror — cost if wrong: a clause.
- Task 4 Important 2 (plan-mandated: writing.md:172–174's new rule "every grant that is no other place's is a
  candidate" also catches a file pick (both apps' DSi camera image) and folder picks that are deliberately not
  places (WatermelonDS's DLDI SD card folder and shader folder, design decision 10)): Ruling: fixed in round 1 — the
  rule names folder (tree) grants only, and says the list may include a picked folder reap doesn't track (the DLDI
  SD card and shader folders), so a file grant is never a ROM-folder candidate and the folder case is stated
  rather than hidden; design decisions 8 and 10 are the user's, the sentence is the plan's, and this is the
  smallest wording that keeps both true — cost if wrong: the user rewords one sentence at phase 3's gate.
- Task 4 Minor 1–3 (the task file cites ignored workspace paths; names only the small added groups; omits F's
  `SET_FRAME_LIMIT_SPEED` writing `1.0` where the stored enum value is `1`): Ruling: pulled into round 1 — the
  citations become the plan's Task 4 section; the groups point at the research's H table; the float-encoding note
  added for impl-07 — cost if wrong: three lines.
Task 4: fix round 1/5 dispatched (resume the implementer); FIX_BASE `e5ed822`.
Fix `98c71e6`: writing.md's rule names folder grants and the untracked picked folders; the receiver record keeps
its two reads and adds "no read-back, logcat only" (checked: no `setResult` in the receiver); the citations, the
table pointer (the research's C, not H — my finding named the wrong section; the implementer corrected it) and the
`1.0` float note. `test_docs_terms` + `test_architecture` 4 passed. Scoped re-review (Opus) dispatched over
`e5ed822..98c71e6` (package `task-4-fix-1-package.md`).
Task 4: fix round 1/5 (5 addressed, 0 open; commits e5ed822..98c71e6). Re-reviewer's case set for the writing.md
rule: every persisted grant in the fork at `6f716d7` — 7 folder grants (5 places, the DLDI SD card and shader
folders untracked) and file grants (the DSi camera image, backgrounds, GBA-slot ROM and save), all excluded by
"folder grant"; melonDS adds no untracked folder. The receiver has no `setResult`; the `1.0` note matches
`:198–203` and the stored enum. `video_vulkan_fastpath_enabled` occurs once in the tree, the receiver's constant.
- Task 4: minor (deferred to the final wave): task file :188 says the research table has "70 rows"; it has 17 rows
  naming 70 keys.
- Task 4: minor (deferred; my ruling's wording): writing.md:174–175 "and you say which are ROM folders" names no
  mechanism (`settings.folders.roms` takes one path); for the user at phase 3's gate.
- Task 4: minor (deferred to the final wave): the accepted plan's copy `plans/2026-10-16-watermelonds-scanner.md`
  keeps the superseded wording at :3279 ("64 in the"), :3295–3296 ("take every grant as a candidate"), :3304
  ("reads nothing back"), :3367–3369 (the set-of-folders sentence) — the user's rule corrects the accepted copy as
  execution finds failures.
- Task 4: observation (for the user): "no other place's" relies on a marker, and among the grant-kept places only
  `bios_dsi` has one, so `bios_ds` and `saves` grants show among the candidates too; "you say which" covers it.
- Note: the re-reviewer's `git grep` in the worktree's blob-less source cache may have fetched blobs into that
  ignored cache; nothing tracked changed.
Task 4: complete (commits bb0fe2d..98c71e6, review clean)

Final whole-branch review (Opus, per memory `subagent-models`) dispatched over `dd8cb8a..98c71e6` (package
`final-review-package.md`), pointed at this ledger's deferred and parked lines.

Final review (~17:20 CDT): With fixes. The reviewer re-ran both offline scans (byte-identical: melonDS 13664, the
fork 26199 bytes) and the suite (708/1); probed the fork's whole `app/src` for keyed calls outside the Spec's files
(only debug/nightly sets, migrations, fragments whose keys other files name, and the receiver); the 9 used bodies
hold no named key; no default conflicts over 105 calls; Task 4's numbers reproduced. Two Important, nine Minor,
triage of every deferred line. Rulings:
- Final Important 1 (writing.md:172 says melonDS's picks add to the ROM set; melonDS `2.0.1` replaces the set with
  one folder — `StoragePickerPreference.kt:43–44`, `SharedPreferencesSettingsRepository.kt:531–535`, its research
  :219–226): Ruling: fixed in the final wave — the parenthetical names WatermelonDS's ROM folders only; the plan
  copy's sentence too — Docs first, current fact — cost if wrong: none.
- Final Important 2 (plan gap: a skipped or known-helper body is never read, so a literal- or constant-keyed call
  added inside one in a later release is dropped silently, and the helper's meaning — `getString(key,
  default.name.lowercase())` — is assumed, so a changed helper gives a wrong default with no report change): Ruling:
  fixed in the final wave — inside a skipped or helper body, any getter or setter whose key is quoted or a constant
  `names` resolves is a ScanError (data-keyed calls, `put(key, …)` over a loop variable, stay allowed); and
  `KNOWN_HELPERS` maps each helper to a body token (`getEnumPreference` → `getString(key,
  default.name.lowercase())`) the body must hold, else a ScanError; two tests; quiet on both releases (0 named
  calls in the 9 fork bodies and melonDS's 1; the token is at the fork's repository :123) — Review Focus 2 — cost
  if wrong: a later release's refactor of the helper trips the error, which is the point.
- Final Minor 1 (plan-mandated: a typed element with `android:persistent="false"` and no default is dropped without
  looking for its writer; `video_retroarch_shader_source` is a row the fragment writes by hand, in the scan only
  because the repository reads it): Ruling: parked for the user — the plan's rule was the design view's; a typed
  non-persistent element as a scanner problem is a design choice for the next scanner, zero incidence today (the
  fork's four are rows or a screen) — cost if wrong: a later release's typed non-persistent element is dropped
  until the rule changes.
- Final Minor 2 (the plan dropped the design view's condition that a list with no arrays is a `string` "only when
  its class is the code-entries one"; the fork's list is a plain `ListPreference`): Ruling: the plan's deviation
  stands — the design's condition can't be written for the real shape; not silent (Changed or New on the report);
  recorded for the user — cost if wrong: a Spec pin by key name later.
- Final Minor 3 (task-4 file :158–159 says the shader library writes `video_retroarch_shader_source`; the video
  fragment writes it, the repository reads it): pulled into the wave.
- Final Minor 4 (task files 1–3 cite ignored workspace paths and scratch scripts): pulled into the wave — the
  plan's Task sections; "a scratch script, not kept".
- Final Minor 5 (`_CALL` needs `.get`, so dotless getters are invisible; pre-existing; 0 in either app): deferred.
- Final Minor 6 (`named_preferences_file` reads the first opener only; a second `getSharedPreferences` in the same
  class would misroute; 0 occurrences): deferred.
- Final Minor 7 (`pack_release`'s `problem`, non-GitHub source and fetch-failure branches untested): deferred.
- Final Minor 8 (architecture: `android.py` is a melonDS-family module — every path under `me/magnum/melonds`, the
  flavor dimensions and the helpers module-level — not yet the base design decision 1 named for Azahar, Flycast,
  Xemu, ARMSX1): Ruling: not for this branch; recorded for the user as the shape of the next scanner's work (split
  generic readers from melonDS-family places; helpers into the `Spec`) — cost if wrong: a refactor when the next
  app lands, which is when its shape is known.
- Final Minor 9 (merge prep: the planning task file still says Blocked; the plan copy has 37 unchecked boxes and
  the superseded wording at :970/:3196 (`melonds` uses `find`), :3279, :3296, :3304, :3367–3368, and Review Focus
  4): Ruling: pulled into the wave — the planning task file's Status becomes Done with one Progress line naming
  the run notes; the plan copy's boxes ticked and those sentences corrected, with one sentence in its header
  pointing at the run notes for the code deviations the reviews made (the code blocks aren't rewritten) — the
  user's rule that the accepted copy carries execution's corrections — cost if wrong: the user wants the blocks
  rewritten too.
- Triage accepted as the reviewer gave it: T3 docstring and T4 "70 rows" into the wave; every other deferred line
  can wait; P-7 the user's call at the gate.
Final fix wave (fresh Opus) dispatched at `98c71e6` with `final-wave-brief.md`.
Wave `291acf9` (~17:48 CDT): all nine items; 710 passed, 1 skipped on both Pythons; both offline scans
byte-identical; both `--reviewed` reproduce over the network; its own task file added. Deviations: one existing
test's skipped `catch` body used a literal key, which the new check rightly rejects — the key became an
unresolved identifier (`errorKey`) and the test still proves the `catch` belongs to the skipped body; test (b)
also covers a named key inside the helper's body; task 1's :30 scratch citation fixed too. Wave's concerns
(outside its brief; ledgered): a `getEnumPreference(…)` call inside a skipped or helper body isn't checked; a
body on its signature's line isn't checked; `_HELPER_CALL` reads every helper the enum way, so a second helper
needs its own pattern; the Review Focus 4 rewording's "only when the entry has no fallback" is a necessary
condition only. No real source has the first two shapes. Scoped re-review (Opus) dispatched over
`98c71e6..291acf9` (package `final-wave-package.md`).
Final wave re-reviewed: all nine items addressed, no new Critical or Important. Case set: `_no_named_key` runs on
4 real bodies (the fork's three skips, 28 calls, every key `key`/`i`/`columnIndex`; the helper, one call) and
names nothing; the token pin is a substring of the fork's :123; all 15 helper call sites sit in that file; 88
scanner tests; the commit message is the brief's one line. Residuals, parked (no second wave):
- Final wave: parked — plan copy :127–130, Review Focus 4's rewording credits the fallback for the prerelease skip,
  which `includePrereleases: false` does regardless, and omits the two no-APK tests — Ruling: real, record prose
  only; for the user's commit of the run notes, with the suggested wording in the re-review.
- Final wave: parked — plan copy :3311–3312 and the task-4 file's receiver record say "results go to logcat only";
  the receiver also writes capture files under `getExternalFilesDir` (`ReleaseStateCommandReceiver.kt:344`,
  :623–626; the research's D) — Ruling: real; the true clause is "gives reap no settings read-back"; same route.
- Final wave: parked — task-2 :29 and task-3 :19 say "brief lines …" where the citations now point at the plan;
  task-3 :15 says five rulings where four are recorded — Ruling: real, cosmetic; same route.
- Final wave: parked — `_no_named_key` never reads the signature line (a one-line expression body, or code after
  `{` on the signature) and doesn't check a `getEnumPreference(…)` call inside a body — Ruling: latent, zero
  incidence; joins the deferred reader gaps for the next scanner's work.
- Final wave: parked — a second `KNOWN_HELPERS` entry would be read the enum way (`_HELPER_CALL` covers every key);
  the pin fires only where the helper's definition sits in a scanned file — Ruling: latent; documented at :77–78.
- Out of scope, carried to the handover: the run notes are untracked and both the plan header and the planning
  task file point at them, so they need a commit before the merge (the user's word); Review Focus 2 and 3 in the
  plan copy still read "would be missed" and don't list the wave's two tests.
Final review: complete (branch dd8cb8a..291acf9; 710 passed, 1 skipped on both Pythons; both stored scans
reproduce; 5 parked minors).
