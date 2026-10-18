# Run the WatermelonDS 0.8.0.rc3 plan

## Status: Done
Started: 2026-10-17 22:35 CDT · Updated: 2026-10-18 09:51 CDT
Merged into `main` as `63d5ec3` (branch `watermelonds-rc3` at `b92d78b`, 8 commits over `233a311`) on the user's
"merge, then remove the worktrees and branches that you've merged"; 756 passed, 1 skipped on `main`. WatermelonDS's
stored scan is accepted at 0.8.0.rc3 (141 keys in 9 places). The `watermelonds-rc3`, `scanner-sweep` and
`watermelonds-scanner` worktrees and branches are removed (their notes verified in `main` first). This file and
`tasks/backlog.md` are untracked in `main`.

## Goal

Run `plans/2026-10-17-watermelonds-rc3.md` as its header and the Handoff in `tasks/2026-10-17-watermelonds-rc3-plan.md`
say: superpowers:subagent-driven-development, branch `watermelonds-rc3` from `main` in a worktree under
`.claude/worktrees/`, one fresh Opus subagent per task and per review, a read-only Opus pre-flight that applies
Tasks 1–3 in a scratch copy before Task 1 and runs the three offline scans (melonDS `2.0.1`, WatermelonDS `0.8.0.rc2`
and `0.8.0.rc3`). Four tasks: `string_set`; the resource-read skip and the `Helper`; `BiosPick` and the fork's `Spec`
at rc3; the scan and accept (Task 4 needs the network). Merging needs the user's word. Before the worktree is
removed, copy its uncommitted `tasks/` and `plans/` files to the main checkout, then ask.

## Decisions

- **Every subagent on Opus** (memory `subagent-models`). Implementers commit on the branch under the user's standing
  words quoted in the plan's Global Constraints.
- **Branch and worktree** under the user's "continue" on the Handoff ("branch `watermelonds-rc3` from `main` in a
  worktree"); EnterWorktree made `worktree-watermelonds-rc3`, renamed with `git branch -m`.
- **The rc3 tree is a shallow clone at the tag** in this session's scratchpad, because the worktree guard refuses
  `git --git-dir=` aimed at the sweep worktree's cache (the plan header's first choice).
- **Rulings** are in the SDD ledger (`.superpowers/sdd/2026-10-17-watermelonds-rc3/progress.md`, ignored); they are
  copied below at the end of the run and listed in the final message.

## Progress

- 2026-10-17 22:42 CDT: task and plan read; `main` clean at `233a311` (docs and plans only above the plan's
  `534f6ad`); the `scanner-sweep`, `watermelonds-scanner` and `impl-07-settings` worktrees still present (the first
  two merged; removal waits on the user). Both clones from the sweep run present. Worktree
  `.claude/worktrees/watermelonds-rc3` on branch `watermelonds-rc3` at `233a311`; baseline in the worktree 738
  passed, 1 skipped (3.13) = B. SDD workspace made by hand; briefs cut with `sed -n` (Task 1 = plan 107–248,
  Task 2 = 250–400, Task 3 = 402–697, Task 4 = 699–748). rc3 cloned shallow at the tag into the scratchpad.

- 2026-10-17 22:45 CDT: conflict scan written to the ledger (24 rows): two defects by reading, both in Task 3's
  fixtures: the fork's made-up tree has no `InGameLockedSwitchPreference.kt`, which the new `video_low_latency`
  element's class read needs (R-1: add it, extending `SwitchPreference`); and no screen declares
  `system_app_log_file_enabled`, which the new test asserts a label for (R-2: drop the assertion; the label change
  is pinned by the rc3 offline run and Task 4). Two wording rulings: R-3 (the multi-select's anchor in `PREF_INPUT`),
  R-4 (scanning.md:392 says rc3 after the accept). Measurements left to the pre-flight: M1 the three offline runs
  after each task; M2 the rc3 tree's marked-file case set; M3 the `""` default's dump/load round-trip; M4 the suite
  counts; M5 the facts behind R-1 and R-2.

- 2026-10-17 23:06 CDT: pre-flight back (workspace `preflight.md`). Tasks 1–3 apply with two corrections, both in
  Task 2's wording (the key-helper sentence lives in `code_keys`'s docstring; the stale comments on `KNOWN_HELPERS`
  and `_HELPER_CALL` go). Suite 738 → 743 → 747 → 752 on both Pythons. melonDS and rc2 byte-identical after every
  task; rc3 after Task 3: 141 keys in 9 places, 12 added, 2 changed, 0 removed, exactly the plan's lists; 32 marked
  files at rc3, the four new ones listed, no "neither" file; the `""` defaults round-trip. Rulings P-1..P-4 in the
  ledger. Task 1 dispatched (Opus) at `233a311`.

- ~2026-10-17 23:21 CDT: Task 1 complete (`233a311..b4671a6`): `4a0bf06` the type, the readers' mapping, the
  entry-values guard, five tests, the type-table row; reviewed spec-compliant and Approved with four minors, two
  pulled into a fix round by ruling (a multi-select with a default is now a scanner problem; the guard's `entries`
  branch tested) as `b4671a6`, re-reviewed clean. 744 passed, 1 skipped on both Pythons; both offline runs
  byte-identical. Two minors deferred (a test name; the guard's order against the missing-key check) and one from
  the re-review (a `~` missing on a reconstructed stamp in Task 1's task file). Task 2 dispatched (Opus) at `b4671a6`.

- ~2026-10-17 23:38 CDT: Task 2 implemented as `62ced9c` (the resource-read skip; `Helper` with both helpers; the
  shape check; four tests; the pre-flight's two docstring corrections); reviewed spec-compliant and Approved with six
  minors, three pulled into a fix round by ruling (an empty fixed default would crash instead of raising; a helper
  call inside a skipped body dropped its key silently; a helper call was read in a file that doesn't define the
  helper, which would record a made-up key) as `6758d20`; three deferred (the two-argument resource skip, kept by
  ruling; a wrong-shape call's message blames the key; a key-parameter function reading only a resource is loud).
  751 passed, 1 skipped on both Pythons; both offline runs byte-identical. Scoped re-review running.

- ~2026-10-17 23:41 CDT: Task 2 complete (`b4671a6..6758d20`, re-review clean; one minor deferred: a `_record` error
  can precede the new "defines no helper" error in a file calling a helper it doesn't define). Task 3 dispatched
  (Opus) at `6758d20` with R-1..R-3 and P-3, P-4.

- ~2026-10-17 23:53 CDT: Task 3 implemented as `3f729cb` (`BiosPick` in two shapes; both Specs; the fork's rc3
  fixtures with the three rulings; five tests; the Places case). 756 passed, 1 skipped on both Pythons. Offline:
  melonDS and rc2 byte-identical; rc3 141 keys in 9 places, 12 added, 2 changed, 0 removed, as the plan expects.
  Review running.

- ~2026-10-18 00:00 CDT: Task 3 complete (`6758d20..3f729cb`): reviewed spec-compliant (fixtures and strings checked
  against the facts one by one), Approved, no Important; six minors deferred to the final review, one with a ruling
  (the screen shape is the readers' rule, so the plan's "may drop the screen shape" line is reworded at the end).
  Task 4 dispatched (Opus) at `3f729cb` with R-4.

- 2026-10-18 00:08 CDT: Task 4's implementer caught that the stamps above from 23:21 on were my estimates, not the
  shell's (they ran about 35 minutes ahead); corrected to `~` times anchored on the commits. Task 4 implemented as
  `defbb85`: `watermelonds: accepted 0.8.0.rc3 (9bd6a0d): 141 keys in 9 places`; `--reviewed` reproduces; No change
  after; the other four apps reproduce; the two doc rows. The report said Changed (3): the two keys and the `version`
  line, which the compare lists by design; the accept stands by ruling. Two doc concerns (defaults.md's "at rc2";
  the "9 hotkey actions" count against rc3's cycle-layout shortcut) handed to the reviewer. Review running.

- 2026-10-18 00:20 CDT: Task 4 complete (`3f729cb..8ee2c5c`): reviewed; the data and the accept exact; two stale doc
  facts found (defaults.md's "at rc2"; the hotkey count, 12 at rc3 with "Cycle layout", "Exit game" and "Take
  screenshot" added) and fixed as `8ee2c5c`, re-reviewed clean against the clone. Three minors deferred (rc3's
  two-button chords in the binds file; the hotkey count in two docs; the task file's open items → backlog). Final
  whole-branch review dispatched (Opus) over `233a311..8ee2c5c` with the ledger's deferred minors and rulings.

- 2026-10-18 00:53 CDT: final review back (~00:34): ready with fixes, no Critical or Important, every ruling agreed;
  eight minors, six fixed in one wave as `b92d78b` (writing.md and the fork's docstring name the screenshot and WFC
  folders as untracked; the docstring at rc3; two `~` stamps; a test renamed; the plan copy carries the run's
  corrections; the chord clause in the WatermelonDS row, verified against the clone), re-reviewed clean; four small
  residuals parked with rulings and sent to the backlog. Done: 8 commits, 756 passed, 1 skipped on both Pythons.

- 2026-10-18 09:51 CDT: merged as `63d5ec3` (`--no-ff`, no conflicts per `merge-tree`); 756 passed, 1 skipped on
  `main`. The three merged worktrees removed (`--force` past their untracked notes, each verified identical to or
  committed in `main`; the sweep's measurement copy differed only by an anonymised path) and their branches deleted
  with `-d`. `impl-07-settings` stays (not merged, locked). The two backlog lines for these removals left the
  backlog.

## Open / blocked

- Next: plan 3, the nightly run. This file and `tasks/backlog.md` are untracked in `main`.
- The ledger (rulings, deferred minors, fix rounds) follows, copied from the SDD workspace.

## The SDD ledger, copied at the end of the run

# SDD ledger — plan: plans/2026-10-17-watermelonds-rc3.md

Worktree `.claude/worktrees/watermelonds-rc3`, branch `watermelonds-rc3` from `main` at `233a311` (docs and plans
only above the plan's `534f6ad`). Baseline B in the worktree at `233a311`: 738 passed, 1 skipped (3.13, run by the
controller 2026-10-17 22:42 CDT). Every subagent on Opus (memory `subagent-models`). Briefs cut with `sed -n`:
Task 1 = plan 107–248, Task 2 = 250–400, Task 3 = 402–697, Task 4 = 699–748 (with "After the run"). Run notes:
`tasks/2026-10-17-watermelonds-rc3-run.md` (untracked in the worktree; copied to the main checkout before the
worktree goes). The sweep run's offline script is here as `offline-sweep-run.py` (its melonDS commit and the
watermelonds diff against the stored scan are what Step 7 wants).

Setup: Ruling: the branch and worktree were made under the user's "continue" on the Handoff ("branch
`watermelonds-rc3` from `main` in a worktree"), as the sweep run did; EnterWorktree made `worktree-watermelonds-rc3`,
renamed with `git branch -m` — cost if wrong: a branch to delete.
Setup: Ruling: the SDD workspace and briefs made by hand (mkdir, sed by line range), because the worktree guard
refuses the SDD scripts and compound commands — cost if wrong: a brief cut one line off; checked: each brief starts
"### Task N", task-4-brief ends with "After the run".
Setup: Ruling: the rc3 source tree is a shallow clone at the tag (the plan header's fallback), because the guard
refuses `git --git-dir=` aimed at the sweep worktree's cache; it is at
`/private/tmp/claude-501/-Users-andy-Projects-retro-emulation-android-provisioner/8edd620e-89ff-4608-9581-e9682f813371/scratchpad/rc3/WatermelonDS`
(versionName `0.8.0.rc3`, HEAD `9bd6a0d`) — cost if wrong: one network clone.
Setup: Ruling: each implementer writes its own task file `tasks/2026-10-17-watermelonds-rc3-task-<N>-<slug>.md` and
commits it by name, never `tasks/` as a whole — cost if wrong: one extra file per commit.
Setup: Ruling: the pre-flight's scratch copy excludes `.git`, `.venv`, `var`, `.superpowers`, `.pytest_cache` and
`__pycache__`, and runs no git command, so nothing it does can touch the worktree's branch or index — cost if
wrong: `uv run` in the copy fails without git metadata, which the pre-flight reports.

## Conflict scan (before the pre-flight)

Spec reachable: `docs/spec.md` feature 13 and Maintenance; `docs/topics/scanning.md` "The two files for each app"
(the type table, Closed), Places, "Building or fixing a scanner", "Keeping up with releases"; the user's decisions
in `tasks/2026-10-17-watermelonds-rc3-plan.md`; the facts in `tasks/2026-10-17-watermelonds-rc3-facts.md`.

| pair / task | produces vs consumes | found |
|---|---|---|
| T1 ↔ T3 (`string_set` reads) | T3's repository fixture reads `getStringSet("input_cycle_layout_ids", null)`, `("screenshot_directory", null)` and `("dsi_bios_dir", null)`; T1 maps `StringSet` to `string_set` with `compatible("picker_uri", "string_set")`; `dsi_bios_dir` becomes a code-only `string_set` with no label | agree |
| T1 self (`emptySet()` default) | the picker/string-set test's first case reads `getStringSet("sram_dir", emptySet())`; `literal` (android.py:396–404, `_LITERAL` :106) returns None for `emptySet()`, so no `fill_default` and `keys == []` | agree |
| T1 self (closed test) | test_appdata.py:518 doesn't enumerate `TYPES`; `Key.__post_init__` checks the type (appdata.py:238) before values (:245), whose message "only an enum has values or values_from" matches the test's regex as a prefix | agree |
| T1 ↔ stored scans (Review Focus 1) | both stored scans hold zero `picker_uri` keys without a label (checked: 129 keys and 60 keys) | agree; byte-identity measured by the pre-flight (M1) |
| T2 self (line numbers) | `RESOURCE_KT`'s `dsi_profiles` getter is line 8; `SCORE_KT`'s first `readScore(` call is line 12 and its signature line 17; `HELPER_KT`'s frameskip call is content line 18 (test_scan_android.py:424 − 406) | agree |
| T2 self (`_body_end` on `= try {`) | the signature holds one `{`; `} catch (…) {` reopens (android.py:518–520 continue); the body ends at the `}` at the signature's indent (line 22) | agree |
| T2 self (`_HELPER_CALL` groups) | name 1, quoted 2, identifier 3, constant 4; the one-argument enum call gives `(default is None) != (g4 is not None)` = True → raise; the two-argument `readScore` likewise; `modeKey()` doesn't match → the existing "isn't a string literal" message (test :443) | agree |
| T2 self (resource skip) | `_RESOURCE_READ` matches `.getString(me.magnum.melonds.R.string.x` and `.getString(R.string.x`; `preferences.getString("x", null)` doesn't start `R.string` → read as before | agree |
| T2 ↔ T3 (`readScore`) | T3's `RA_PROFILE_KT` keeps `putLong(SCORE_KEY, …)` (int) beside the helper's int; `_record` agrees on type | agree |
| T3 self (the locked switch class) | `PREF_VIDEO` gains `InGameLockedSwitchPreference video_low_latency`; `kind` reads `JAVA + <class>.kt` (android.py:296–305); the fork's FILES hold `InGameLockedListPreference.kt`, `InGameLockedPreference.kt`, `RetroAchievementsProfilePreference.kt` only (test_scan_watermelonds.py:833–835) and no `InGameLockedSwitchPreference.kt` anywhere in tests/, so `DictTree` raises "isn't in the source" | DEFECT: ruling R-1 |
| T3 self (`system_app_log_file_enabled`) | the brief's test asserts its label is "WatermelonDS Log" and `STRINGS_XML` changes its strings; the key is on no fork screen fixture (grep over tests/: no hit), so `key()` raises StopIteration | DEFECT: ruling R-2 |
| T3 self (`PREF_INPUT` anchor) | "before the `SoftwareInputBehaviourPreference` element": the fork's `PREF_INPUT` (:90–97) holds only `input_key_mapping` | wording: ruling R-3 |
| T3 self (DSi `holds`) | the test's `holds` = `VERIFIER_KT`'s DSi table (melonds_tree.py:852, :856, :868, :884–889); test_scan_melonds.py:380 asserts the same tuple | agree |
| T3 self (screen-shape test) | base `PREF_CUSTOM_FIRMWARE` declares `dsi_bios_dir` (picker_uri, "DSi BIOS directory", a base string); rc3's `REPOSITORY_KT` migration line still holds the getter token; `pickers` has "dsi" → the screen branch | agree |
| T3 self (`edit` counts) | `DirectoryPickerContract(` and `persistDirectoryPermissions(uri` each occur once in `PICKER_FIELD` | agree |
| T3 self (plain rows) | `dsi_profiles`, `rtc_offset_minutes`, `wfc_settings_reset` and the unkeyed WFC header are plain `Preference`s without a default: `screen_keys` skips them (android.py:339–342), and "has no android:key" fires only for stored kinds (:343) | agree |
| T3 self (`""` default) | the three Freedreno `EditTextPreference`s carry `android:defaultValue=""` → `Key(…, "string", "")`; `Key` doesn't reject ""; whether `dump_stored`/`load_stored` round-trip an empty default isn't in the plan | measurement M3 |
| T3 self (the fragment's marker) | rc3's `CustomFirmwarePreferencesFragment.kt` isn't in `unread`; F2 quotes no `SharedPreferences` text but not the whole file; if it is marked, the rc3 offline run is a sweep problem | measurement M2 |
| T3 self (counts) | 59 + 9 screen + 3 code = 71; 5 new tests | agree |
| T3 self (`bios()` loop) | one loop: each pick's shape finds its getter then its place; DS stays the screen shape on all three trees | agree |
| T3 ↔ T4 (141) | 129 + 12 = 141 | agree; measured (M1) |
| T4 self (docs anchors) | scanning.md:469 holds "Scanned 2026-10-16"; scanning.md:392 (the release-rule table) names `0.8.0.rc2`; spec.md names no release | ruling R-4 for :392 |
| Global (layers) | no new module; `BiosPick` and `Helper` live in android.py | agree |
| Global (`tests/test_scan_apps.py`) | exists | agree |

Rulings from the scan:

- R-1 (Task 3, Step 1): Ruling: the fork's FILES gain `PREFERENCES + "InGameLockedSwitchPreference.kt"` = a class in
  `LOCKED_LIST_KT`'s shape whose header ends `) : SwitchPreference(context, attrs, defStyleAttr) {` (F8: the real
  class extends `SwitchPreference`), so `custom_kind` resolves it to `bool` through `_PARENT` — spec: the fixture
  mirrors the source — cost if wrong: one fixture; the rc3 offline run reads the real class.
- R-2 (Task 3, Step 1 and the test): Ruling: `test_rc3_keys_land_with_their_types` drops its
  `system_app_log_file_enabled` assertion, and Step 1's clause on its strings in `STRINGS_XML` is void, because the
  fork's made-up tree never declared that key; the label change is a Changed item the rc3 offline run (Step 7:
  Changed 2) and Task 4's real scan pin — the made-up tree tests shapes, and a label change needs no reader change
  — cost if wrong: one assertion.
- R-3 (Task 3, Step 1): Ruling: the `MultiSelectListPreference` goes before `PREF_INPUT`'s `</PreferenceScreen>`
  (the fork's fixture has no soft-input element) — cost if wrong: none.
- R-4 (Task 4, Step 3): Ruling: scanning.md:392's release-rule row says `0.8.0.rc3` where it says `0.8.0.rc2` once
  rc3 is accepted (docs hold current facts) — cost if wrong: one word.

No other defect found by reading. Open rows are measurements the pre-flight makes (M1–M5 in its brief).

Pre-flight (Opus, read-only; brief `preflight-brief.md`, report `preflight.md`) dispatched at 22:46 CDT with
R-1..R-3 and M1–M5. Reviewers' constraints file: `constraints.md` (plan lines 67–105, Global Constraints and Review
Focus verbatim).

## Pre-flight (Opus, read-only; report `preflight.md`; back 23:06 CDT)

Tasks 1–3 apply with two corrections, both in Task 2 Step 3. Suite 738 → 743 → 747 → 752 on both Pythons. M1 after
every task: melonDS `60 keys in 7 places; byte-identical`; rc2 `129 keys in 9 places; byte-identical`; after Task 3
rc3 `141 keys in 9 places`, no ScanError, 12 added, 2 changed, 0 removed, places equal, all as the brief names them.
M2: 32 marked files at rc3, the four new ones listed as unread, no NEITHER file; `CustomFirmwarePreferencesFragment.kt`
is unmarked. M3: the rc3 dump round-trips through `load_stored`; the Freedreno defaults are `""`. M5: R-1 and R-2's
facts confirmed. Rulings:

- P-1 (Task 2, D1): Ruling: the key-helper sentence to update is `code_keys`'s docstring (android.py:430–432), not
  the module docstring — the brief named the wrong docstring — cost if wrong: a sentence.
- P-2 (Task 2, D2): Ruling: the old comments on `KNOWN_HELPERS` and `_HELPER_CALL` (android.py:84–85, :89), which
  describe the enum helper only, are replaced by the brief's `Helper` docstring and go — a false comment is worse than
  none — cost if wrong: two comment lines.
- P-3 (Task 3, N2): Ruling: `BiosPick` isn't added to melonds.py's `__all__` (that list holds the tree's paths and the
  module's own names for the tests; the tests don't import `BiosPick` through `melonds`) — cost if wrong: one name.
- P-4 (Task 3, N3): Ruling: Step 2's expected failure for the sweep test is the DSi-pick ScanError, since `scan()`
  calls `bios()` before `sweep()`; the brief's "fails on an unlisted file" is a wording slip, not a defect — cost if
  wrong: none.
- N1 (Task 1, Step 2): the expected failure reads `type must be one of …, not 'string_set'`; wording only.
- `tests/melonds_tree.py` and `tests/test_scan_melonds.py` need no change in Task 3; they leave the `git add`.

Task 1 dispatched (Opus) at `233a311`, ~23:07 CDT.

## Task 1

Task 1 implemented: `4a0bf06` (`string_set` in `TYPES`; `_BUILT_IN`, `_KINDS`, `compatible`, `fill_default`, the
entry-values guard; 5 tests; the type-table row; the task file); 743 passed, 1 skipped on both Pythons; melonDS and
rc2 byte-identical. DONE_WITH_CONCERNS: the guard checks `stored == "string_set"` rather than the tag (catches a
custom subclass too); a multi-select with `android:defaultValue` would record the `@array/…` text as its default (no
guard in the brief; rc3's element has none); the `fill_default` exclusion has no test. Review (Opus) dispatched at
23:14 CDT against `233a311..4a0bf06` (package `task-1-review-package.md`), the concerns left to the reviewer.

Task 1 reviewed (~23:15 CDT): spec ✅ (every step in the diff, the six files exactly the brief's `git add`; Review
Focus 1 checked against the stored scans: 5 and 7 `picker_uri` keys, every one labelled), Approved, no Important.
Four Minors. Ruling: Minor 1 (a `string_set` element with `android:defaultValue` records the `@array/…` text as its
default; `enum`, `bool`, `int` and `picker_uri` each guard theirs) and Minor 3 (the `android:entries` half of the
entry-values guard is untested) go into a fix round — the plan's constraint "never a key missed silently … each a
scanner problem naming the file" covers a recorded wrong default as much as unrecorded values, and the guard's
untested branch is one `replace` — cost if wrong: two lines and two test cases.
Task 1: minor (deferred): the "keeps no default" half of `test_a_picker_screen_key_agrees_with_a_string_set_read_and_keeps_no_default`
checks nothing reachable (plan-mandated name; `literal()` returns None for every set default) — the final review
triages the name.
Task 1: minor (deferred): the entry-values guard runs before the missing-key check, so a keyless multi-select with
entries would say "None is a MultiSelectListPreference…" (same shape as the existing persistent-default check).
Task 1 fix round 1 dispatched (the implementer resumed) at ~23:16 CDT.
Task 1: fix round 1/5 (2 addressed per the implementer, 0 open — the default guard with its test; the entries case
in the existing test; commits 4a0bf06..b4671a6); 744 passed, 1 skipped on both Pythons (the entries case joined an
existing test, so +1 not +2); both offline runs still byte-identical. Scoped re-review (Opus) dispatched at ~23:19 CDT
(package `task-1-fix-1-package.md`).
Task 1 re-reviewed (~23:21 CDT): both findings ADDRESSED (the guard at android.py:380–381 in the elif chain, its
message unique in the tree; the entries case loops both attributes with `raises` inside the loop); no code breakage;
the re-reviewer walked the seven ways a `string_set` element reaches `screen_keys`.
Task 1: minor (deferred): `tasks/2026-10-17-watermelonds-rc3-task-1-string-set.md:50`'s "23:12 CDT" was written
after the fact without the `~` the timestamp rule wants (the file's other reconstructed stamps carry it) — the final
wave fixes it.
Task 1: complete (commits 233a311..b4671a6, review clean after fix round 1)
Task 2 dispatched (Opus) at `b4671a6`, ~23:21 CDT, with P-1 and P-2.

## Task 2

Task 2 implemented: `62ced9c` (`_RESOURCE_READ`, `Helper`, `KNOWN_HELPERS` with both helpers, `_HELPER_CALL`'s four
groups, the shape check and the resource skip in `code_keys`; 4 tests; P-1 and P-2 applied; the task file); 748
passed, 1 skipped on both Pythons; melonDS and rc2 byte-identical. One addition beyond the brief: a docstring clause
on the resource skip and the shape check. Review (Opus) dispatched at ~23:27 CDT against `b4671a6..62ced9c` (package
`task-2-review-package.md`).

Task 2 reviewed (~23:32 CDT): spec ✅ (every piece verbatim, P-1 and P-2 applied, the extra docstring clause
accurate; nine call shapes probed in the reviewer's scratch), Approved, no Important. Six Minors. Ruling: Minors 2, 5
and 6 go into a fix round — `helper.default or match.group(4).lower()` raises AttributeError, not ScanError, on a
future `""` default (one-line fix, `is not None`); `_no_named_key` ignores helper calls, so `readScore(SCORE_KEY)`
inside a skipped body drops a key silently, which the function's own docstring forbids; and the helper loop reads
`readScore(CONST)` in any code file without checking that file holds a `readScore` passing the token check, so an
unrelated function of that name would record a made-up `int`/"0" key — the spec's "doesn't guess what the code
doesn't show"; both helpers are private functions called in their own file, so the check is per file — cost if
wrong: a few lines and three tests; the offline runs re-measure.
Task 2: minor (deferred): the resource skip also silences a two-argument `.getString(R.string.x, "d")`, which used to
fail loudly — Ruling: kept as the brief wrote it: `R.string.*` is a resource id and never a SharedPreferences key
whatever the arity, and a format-argument resource read in a code file would otherwise be a false alarm; no wrapper
keyed by resource ids exists in either app — cost if wrong: one such wrapper in a future release.
Task 2: minor (deferred): a wrong-shaped helper call (`readScore(SCORE_KEY, 5)`, or a Kotlin trailing comma) fails
loudly but blames the key ("isn't a string literal or constant") instead of the shape.
Task 2: minor (deferred): a function taking `key: String` whose body only reads a string resource is still "a key
helper this scanner can't read" (loud).
Task 2 fix round 1 dispatched (the implementer resumed) at ~23:32 CDT.
Task 2: fix round 1/5 (3 addressed per the implementer, 0 open — the `is not None` default; `_no_named_key` walks
helper calls; a helper call is read only in a file that defines the helper with its token; three tests; the
docstrings; commits 62ced9c..6758d20); 751 passed, 1 skipped on both Pythons; both offline runs byte-identical.
Scoped re-review (Opus) dispatched at ~23:38 CDT (package `task-2-fix-1-package.md`).
Task 2 re-reviewed (~23:41 CDT): all three ADDRESSED (the `is not None` branch; `_no_named_key` walks helper calls
with the same message; `defined`/`called` per code file, the post-loop check), the definition-after-calls, no-call
and body-error-first shapes each checked against the fixtures; no Critical or Important breakage.
Task 2: minor (deferred): in a file that calls a helper it doesn't define, the call still runs through the shape
check, `_route`, `_resolve` and `_record` before the post-loop check, so a `_record` error built on the helper's kind
can fire first with a misleading message (every path still ends in a ScanError; a pre-pass collecting `defined` would
order it).
Task 2: complete (commits b4671a6..6758d20, review clean after fix round 1)
Task 3 dispatched (Opus) at `6758d20`, ~23:41 CDT, with R-1, R-2, R-3, P-3, P-4.

## Task 3

Task 3 implemented: `3f729cb` (`BiosPick`, `Spec.bios_places` as picks, `bios()` in two shapes; both Specs; the
fork's rc3 fixtures with R-1..R-3 applied, the locked switch class copied from the rc3 clone; five tests; the Places
case; the task file); 756 passed, 1 skipped on both Pythons. Offline: melonDS byte-identical; rc2 byte-identical;
rc3 141 keys in 9 places, 12 added, 2 changed, 0 removed, places equal. Concern noted: the profile pick is confirmed
by two text tokens, so a fragment launching an unrelated picker would pass (the brief's design). Review (Opus)
dispatched at ~23:53 CDT against `6758d20..3f729cb` (package `task-3-review-package.md`, 1,063 lines).

Task 3 reviewed (~00:00 CDT): spec ✅ (12 fixture elements and 20 strings checked against F2/F8 one by one; the five
`Unread` reasons against F6/F7; every `bios_places` reader migrated; two no-effect deviations: the freedreno container
fixture omits F8's `android:layout`/`android:summary`, and a comment drops backticks), Approved, no Important. Six
Minors, none pulled in:
Task 3: minor (deferred): `BiosPick` always tries the screen shape first and `key` is required, so a Spec can't say
"code shape only" — Ruling: that is the readers' rule the plan's own parenthesis names ("the fallback itself is the
readers' rule, kept for the next reshape"); the plan copy's After-the-run line "may drop the DSi pick's screen shape"
is reworded at the end of the run, since there is nothing to drop — cost if wrong: a future release that puts a DSi
screen picker back beside the dialog would be read from the screen and its fragment unchecked (the pick would still
be recorded, as a `picker_uri`).
Task 3: minor (deferred): in the code shape the repository getter is checked before the fragment, so a commit with
neither shape and no `getString("dsi_profiles", null)` blames the repository, not the missing picker (loud).
Task 3: minor (deferred): the two fragment tokens match on any line, so a fragment launching an unrelated
`DirectoryPickerContract` passes (the brief's text-token design, as `find()` elsewhere).
Task 3: minor (deferred): in the code shape `where[bios_dsi]` names the verifier row only, not the fragment's line.
Task 3: minor (deferred): no test for `BiosPick.__post_init__`'s ValueError or for the code shape with the profile
getter missing from the repository.
Task 3: minor (deferred): `test_the_sweep_is_quiet_on_rc3s_four_new_files` largely repeats the existing sweep test
(brief-mandated).
Task 3: complete (commits 6758d20..3f729cb, review clean)
Task 4 dispatched (Opus) at `3f729cb`, ~00:00 CDT, with R-4.

## Task 4

Task 4 implemented: `defbb85` (the accept: `watermelonds: accepted 0.8.0.rc3 (9bd6a0d): 141 keys in 9 places`;
`--reviewed` reproduces; the scan after it says No change; melonDS, RetroArch, ES-DE and PPSSPP reproduce; the
release-rule row and the Starting-facts row with "Scanned 2026-10-18"; the task file); 756 passed, 1 skipped on both
Pythons. DONE_WITH_CONCERNS: (1) the report said `Changed (3)`, the extra line `version: "0.8.0.rc2" -> "0.8.0.rc3"`,
and the implementer accepted; (2) defaults.md:90 still says "WatermelonDS's source at `0.8.0.rc2`"; (3) the row's
"9 hotkey actions" may be stale against rc3's "Cycle layout shortcut"; (4) the controller's stamps after 23:06 were
inferred, not read from the shell.
Setup: Ruling (on concern 4, 00:08 CDT by the shell): the ledger's and the run notes' stamps from Task 1's dispatch
to Task 4's were written from estimates and ran about 35 minutes ahead of the clock (the shell said 00:08 when the
estimates said 00:45); each is replaced by a `~`-prefixed time anchored on the commit it precedes or follows
(`git log --format=%ci`), per the timestamp rule — cost if wrong: the order holds, the minutes are approximate.
Ruling (concern 1): the accept stands; `version` Changed is in scanning.md's own list of what the compare reports
("the build, version or input Changed"), it is the release's own number, and the brief's "Changed (2)" counted keys
(the offline runs compare keys and places only); the brief's stop clause was for a pick past rc3 — cost if wrong:
reverting `defbb85` and re-running the accept.
Review (Opus) dispatched at 00:09 CDT against `3f729cb..defbb85` (package `task-4-review-package.md`), concerns 2
and 3 handed to it as named checks.

Task 4 reviewed (~00:14 CDT): spec ❌ on two doc facts; the generated files exactly the accept's output (every removed
and added line checked against the 12 keys and 2 changes; `format` 5; 141 keys and 9 places counted); the mapping's
one line; R-4 done; `docs/spec.md` rightly unchanged; the `Changed (3)` acceptance judged correct against
scanning.md:373 and compare.py:132–133. Two Important: defaults.md:90's "at `0.8.0.rc2`" (the key behind it is in the
rc3 scan with the same default) and the hotkey-action count, 9 → 12 at rc3 (`CYCLE_LAYOUT`, `EXIT_GAME`, `SCREENSHOT`
join `configurableInput`; scanning.md:473 and writing.md:236). Three Minors:
Task 4: minor (deferred): rc3's binds file takes two-button chords (`InputConfigDto.kt` `TYPE_CHORD` with
`modifierKeyCode`; `InputProcessor.kt:45`), which the rc2 research didn't record and the Starting-facts row doesn't
say; "no modifier" stays literally true (no held modifier) — backlog.
Task 4: minor (deferred): the hotkey count is stated in two topic docs (scanning.md:473, writing.md:236), against
"every fact lives in one topic doc" — pre-existing; backlog.
Task 4: minor (deferred): the task file's "left for the controller" items go to `tasks/backlog.md` at the end.
Task 4 fix round 1 dispatched (the implementer resumed) at ~00:15 CDT.
Task 4: fix round 1/5 (2 addressed per the implementer, 0 open — defaults.md:90 says rc3; "12 hotkey actions" in
scanning.md:473 and "twelve" with "Cycle layout", "Exit game", "Take screenshot" in writing.md:236–237, the labels
read from rc3's strings.xml; commits defbb85..8ee2c5c); docs and architecture tests pass; `docs/` greps clean of the
old wording. Scoped re-review (Opus) dispatched at 00:18 CDT (package `task-4-fix-1-package.md`).
Task 4 re-reviewed (00:19 CDT): both ADDRESSED (rc3 on defaults.md:90, the sentence otherwise unchanged; 12 and the
three labels, checked against the clone's `ControllerConfiguration.kt:9–33` and `strings.xml:1148, :1149, :1167`);
no new breakage; `docs/` clean of the old wording.
Task 4: complete (commits 3f729cb..8ee2c5c, review clean after fix round 1)

## Final review

Whole-branch review (Opus, memory `subagent-models`) dispatched at 00:20 CDT over `233a311..8ee2c5c` (package
`final-review-package.md`, 2,100 lines; the deferred minors and rulings in `final-deferred.md`, 37 lines).

Final review back (~00:34 CDT): ready to merge with fixes; no Critical, no Important; the case set queried (141 keys
with 8 labelled pickers and 2 string sets; rc3's 9 string-set reads, 1 multi-select, 2 resource reads, 17 helper
calls, both BIOS shapes, 7 persisted screen pickers); every ruling agreed ("no ruling looks wrong"; `Changed (3)` a
plan defect). The branch has 7 commits (the brief said 9: my miscount). Eight Minors; fix before merge: 1 (the
screenshot and WFC folders missing from writing.md:174's untracked list and the fork docstring's — a plan defect),
2 (the docstring's rc2), 3 (two `~` stamps in the Task 1 and Task 2 task files), 4 (the test name), 7 (the plan copy's
corrections), 8 (the run notes' header, mine); backlog: 5 (`_PERSISTS` maps `persistStringSet(` to `picker_uri`, the
one string-set path that still guesses), 6 (the resource skip lives only in `code_keys`; `sweep()` is loud on it,
`screens()` quietly makes such a fragment an editor). Deferred triage: all the ledger's minors to the backlog except
the test name and the two stamps. Declined-to-judge items 1–9 ruled below. Ruling: item 6's chords clause goes in
the wave as optional, verified against the clone first — cost if wrong: one clause.
Ruling on the declined items: 1 (several DSi profiles, one `bios_dsi` place; the writing side tells grants apart by
marker) → backlog, for impl-08; 2 (a literal set default is "no default", the existing first-literal rule) → no
action; 3 (how a `string_set` is written in `apps.<app>.raw`) → backlog, for the settings step; 4 (`setDsiBiosDirectory`
has no caller) → no action; 5 (an unread path the commit lacks is ignored) → by design; 6 (plain-row keys take no
label) → the existing rule; 7 (non-string resource getters are loud false alarms) → backlog with item 6; 8 (the
backlog is untracked in main) → the user's; 9 (the commit count) → mine.
Final wave dispatched (Opus, one fixer) at 00:35 CDT with `final-wave-brief.md` (items 1–6; the backlog lines and the
run notes are the controller's).
Final wave done (00:45 CDT): `b92d78b`, 8 files, items 1–6 (the chord clause verified against the clone:
`InputConfigDto.kt:46, :51, :71`, `InputProcessor.kt:45`, `Input.kt:41`); four plan-copy edits beyond the list so the
copy agrees with itself (the renamed test's name in Task 1 Step 5; "Not in this plan" drops the rc2-shapes clause;
Task 4 Step 3 names the release-rule row; Task 2's Files names `_no_named_key`); the `_record` bullet corrected in
place; the fixer's own task file `tasks/2026-10-18-watermelonds-rc3-final-wave.md`. 756 passed, 1 skipped on both
Pythons. Two notes: the plan copy's Task 1 and 2 test listings still show the pre-fix-round tests (the counts say 6
and 7); writing.md:237's "neither has a modifier" holds (a chord isn't a held modifier) and doesn't mention chords.
Scoped re-review (Opus) dispatched at 00:46 CDT (package `final-wave-package.md`).
Final wave re-reviewed (00:52 CDT): all six ADDRESSED (the chord clause verified against `InputConfigDto.kt:46, :51,
:71, :98–102` and `InputProcessor.kt:42–46, :113`; every plan-copy correction found at its line; the five extra edits
accurate and decision-neutral); no Critical or Important. Four Minor residuals and two out-of-scope observations,
adjudicated (no second wave):
Final: parked — the plan copy's Task 1 and Task 2 counts (plan:243 "B + 6", :403 "+ 7") disagree with their test
listings (5 and 4), since the fix rounds' four tests aren't listed — Ruling: real, not load-bearing; the counts are
what shipped, the listings are what the plan proposed; a backlog line — cost if wrong: a reader of the plan copy
counts twice.
Final: parked — plan:714's Task 4 Files line still names only the Starting-facts row while Step 3 now names the
release-rule row, and the plan copy doesn't carry Task 4's review-fix doc edits (defaults.md:90, writing.md:236–237,
the row's count) — Ruling: same backlog line — cost if wrong: none to the code.
Final: parked — the fixer's task file `tasks/2026-10-18-watermelonds-rc3-final-wave.md:22` miscounts `Input.kt`'s
-1 inputs (13 with `TOGGLE_SOFT_INPUT`; the 12 are `ControllerConfiguration.kt`'s configurable list) and :62/:5 carry
a predicted commit stamp without `~` — Ruling: real; the docs' 12 is right for the right reason elsewhere; a backlog
line — cost if wrong: a wrong sentence in a run record.
Final: parked — writing.md:236–237 doesn't say WatermelonDS's binds take chords, while :231's table and scanning.md:473
use the phrase — Ruling: joins the backlog's "hotkey count in two docs" line, since both sentences move together when
the fact gets one home — cost if wrong: one clause.
Final review clean after the wave. Branch `watermelonds-rc3` at `b92d78b`, 8 commits over `233a311`; 756 passed,
1 skipped on both Pythons; WatermelonDS's stored scan at 0.8.0.rc3 (141 keys in 9 places), the other four unchanged.
Merging needs the user's word.
