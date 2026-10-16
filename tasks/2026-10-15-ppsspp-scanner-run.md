# Run the PPSSPP scanner plan

## Status: Done
Started: 2026-10-15 12:47 CDT · Updated: 2026-10-15 17:03 CDT
Merged into `main` as `dd6840b` (the user: "commit the docs, then merge"); suite on `main` 606 passed, 2 skipped on 3.13 and 3.11. The worktree `.claude/worktrees/ppsspp-scanner` and branch `ppsspp-scanner` remain; removing them is a separate yes.

## Goal

Run `plans/2026-10-15-ppsspp-scanner.md` as its header and the Handoff in `tasks/2026-10-15-ppsspp-scanner.md`
say: superpowers:subagent-driven-development, branch `ppsspp-scanner` from `main` (`824d1c3`) in a worktree under
`.claude/worktrees/`, one fresh Opus subagent per task and per review, a read-only Opus pre-flight that applies
Tasks 1–2 verbatim in a scratch copy before Task 1 and runs the scanner offline on the v1.20.4 clone. Three tasks:
the schema at `format` 3 with RetroArch and ES-DE re-accepted; PPSSPP's scanner; PPSSPP's stored scan (Tasks 1
and 3 need the network). Merging needs the user's word. Before the worktree is removed, copy its uncommitted
`tasks/` and `plans/` files to the main checkout, then ask.

## Decisions

- **Every subagent on Opus** (memory `subagent-models`). Implementers commit on the branch under the user's
  standing words quoted in the plan's Global Constraints.
- **The Handoff's uncommitted files are already committed** (`824d1c3`, "docs: PPSSPP scanner research, design
  view, plan and task file"), so the branch carries the plan and subagents may read it by path in the worktree.

- **The user's decisions on the run's open items** (2026-10-15 15:26 CDT): (1, 2) store no default for the 60 touch-position
  `Scale` keys and for `DisplayLayout.Portrait`'s `DisplayOffsetY` and `ImmersiveMode` (a scanner change and a
  re-accept, in the hardening change before PPSSPP's next accept); (3) `version` keeps its `v`; (5) add a test that
  loads every shipped stored scan and mapping; (6) the design view's sample JSON gets a note that it predates the
  scan (done in the main checkout; plan docs are plans, only `docs/` must reflect current state); (4) the
  `per_game` sentence in scanning.md is not the answer: the open question is the model for apps whose per-game
  file takes a subset of keys against apps whose per-game file takes all of them (the user: "a model question").

## Progress

- 2026-10-15 12:47 CDT: task file created. Read the Handoff, `docs/spec.md`, `docs/architecture.md`,
  `docs/topics/scanning.md`, the plan's header, Global Constraints and Review Focus (lines 1–133 of 2783; Task 1
  at 134, Task 2 at 699, Task 3 at 2640, After the run at 2776), the ES-DE run notes and the memory notes on the
  worktree mechanics. `main` is clean at `824d1c3`; the v1.20.4 clone is still in the earlier session's
  scratchpad.

- 2026-10-15 12:49 CDT: worktree `.claude/worktrees/ppsspp-scanner` created with EnterWorktree from `824d1c3`; its branch
  renamed from `worktree-ppsspp-scanner` to `ppsspp-scanner`. Baseline in the worktree: 532 passed, 2 skipped on 3.13
  and 3.11. SDD workspace `.superpowers/sdd/2026-10-15-ppsspp-scanner/` made by hand (ledger, `plan-path`, `.gitignore`
  `*`); briefs cut with `sed -n` (Task 1 = plan 134–698, Task 2 = 699–2639, Task 3 = 2640–2775; first and last lines
  checked). This file lives in the worktree's `tasks/` and is copied back before the worktree goes.
- 2026-10-15 12:55 CDT: conflict scan written to the ledger (one open question: Task 1's brief defines eleven tests
  where Step 10 expects ten new). Pre-flight (Opus, read-only) dispatched: Tasks 1–2 verbatim in a scratch copy, both
  Pythons, the real scan offline on the v1.20.4 clone (still present in the earlier session's scratchpad), Task 3's
  comparisons; report to the workspace's `preflight.md`.

- 2026-10-15 13:20 CDT: pre-flight back (workspace `preflight.md`). Tasks 1–2 apply cleanly; verbatim, 4 tests fail on both
  Pythons (a missing `place_json` import; the two "another format" tests still flip 2→1) and the scanner raises on the
  real `build.gradle.kts` (the first `create("normal")` is in `sourceSets`, not `productFlavors`). With its fixes: 582
  passed, 2 skipped on both Pythons; the real v1.20.4 scan through the real CLI offline matches Task 3 Steps 1, 3 and 4
  exactly (885 keys in 7 places; accept; `--reviewed` reproduces; No change; RetroArch and ES-DE reproduce). Task 3
  Step 2's expected groups were wrong (24 / 86 / 95, not 23 / 86 / 28). Rulings in the ledger: I-1, I-2, M-2 fixed in
  Task 1; I-3, M-1 in Task 2; I-4's corrected numbers go to Task 3's dispatch; counts are 543 and 582. Task 1
  dispatched (Opus) at `824d1c3` with its rulings.

- 2026-10-15 13:24 CDT: Task 1 implemented: `2e506b7`; 543 passed, 2 skipped on both Pythons. RetroArch v1.22.2 and ES-DE v3.5.0
  re-accepted over the network and both `--reviewed` reproduce; only the `"format"` line changed in each stored scan.
  Implementer concerns on the brief's code (to the reviewer): the shared-path check in `Facts` would also refuse two
  picked file places both at `none` (Xemu's, later); a `first_run` mover's `to` may name its own place. Review running.

- 2026-10-15 13:36 CDT: Task 1 reviewed: spec compliant; one Important in the brief's own code (the new shared-path check in
  `Facts` refused two picked file places at `none`, the case scanning.md documents for Xemu, and compared a third
  place on a path only against the first). Ruled fixed, with the two closed-schema minors (a `first_run` mover's `to`
  naming its own place or `none`; a non-bool `keeps_foreign`): fix `bb6af9d`, 4 tests, 547 passed, 2 skipped on both
  Pythons; re-review clean. Three minors deferred to the ledger. Task 1 complete. Task 2 dispatched (Opus) with the
  pre-flight's `_build` fix (read the flavor inside `productFlavors`, with a `sourceSets` block in the made-up tree).

- 2026-10-15 13:43 CDT: Task 2 implemented: `202f7b3` (the shared `cpp.py` helpers, ES-DE's scanner using them, PPSSPP's scanner, 39
  tests on a made-up tree of 22 files, architecture.md's two rows); 586 passed, 2 skipped on both Pythons. The
  pre-flight's `_build` fix is in (the build fact reads from inside `productFlavors`). Review running.

- 2026-10-15 13:58 CDT: Task 2 reviewed: spec compliant (the code is the brief verbatim plus the rulings, checked by a mechanical
  diff; all 27 ES-DE helper call sites rewritten); one Important in the brief's code (`_constants` skipped an
  unreadable enum line without marking the enum broken, so a later enumerator's value shifted silently). Ruled fixed,
  with three minors pulled in (a resetting struct's uninitialised member stores no default; any other table line is a
  scanner problem; a negative test for the bounded flavor search): fix `ef8143c`, 590 passed, 2 skipped on both
  Pythons. Five minors deferred (unpinned member types and two rule facts; `_log_keys` without `compiled_lines` or a
  count check; the threshold window; `_SHIFT` and string-literal edge cases). Re-review running.

- 2026-10-15 14:04 CDT: Task 2 re-review clean; Task 2 complete. Two deferred minors from it: enumerators written on the `enum … {`
  line itself are still dropped silently (`_ENUM` has no end anchor), and a broken enum gives a translator a short
  `values` list without error. Task 3 dispatched (Opus) with the pre-flight's corrected comparison groups (24 only
  earlier, 86 only in the scan, 95 type differences, 21 function defaults), a check of the real constants files for
  an `enum {` line with enumerators, Task 1's deferred writing.md phrase ("App Private Data" → `Android/data`,
  `app_external`), and the rule that a scanner problem on the real source is fixed in the scanner with a test.

- 2026-10-15 14:17 CDT: Task 3 done: `64ad78c`. PPSSPP v1.20.4 (`fa50bb1`) scanned from GitHub: 885 keys in 7 places, exactly as
  the plan expected, with no scanner problem on the real source (so no scanner or test change); accepted; `--reviewed`
  reproduces it, a rescan says No change, RetroArch and ES-DE still reproduce; 590 passed, 2 skipped on both Pythons.
  The comparison with the earlier project's 823 keys measured the pre-flight's groups exactly (24 only there, 86 only
  in the scan, 95 type differences, 21 function defaults). None of the 31 enums in the constants files has an
  enumerator on its `{` line. One concern ruled: the 60 touch-position `Scale` defaults are stored as `1.150000`,
  the line literal, which PPSSPP overrides from the screen at layout time; kept this run, recorded in the task file,
  for the user. Review running.

- 2026-10-15 14:23 CDT: Task 3 reviewed: Approved, no Important. The reviewer checked the stored scan's shape by script (field
  orders on all 885 keys and 7 places, sorted, LF, the flags written as the constraints say) and reconciled the task
  file's arithmetic. Three task-file wording minors deferred to the final wave (the touch-Scale entry predates the
  ruling; "…Scale" also matches the stick-head scales; "the brief" should cite the plan). Task 3 complete. Final
  whole-branch review (Opus) dispatched over `824d1c3..64ad78c` with the ledger's deferred minors to triage.

- 2026-10-15 14:42 CDT: final review back (workspace `final-review.md`): "ready with fixes". It reproduced all three stored scans
  offline byte for byte from the source caches, confirmed the touch-default ruling on the source (a touch position
  takes its line default whenever its section is missing), found no personal data, and ran the 3.13 suite clean (590).
  Three Importants: scanning.md's new `per_game` bullet reads as if a game place takes only `per_game` keys, which
  contradicts RetroArch's stored overrides; the two source facts the default rules rest on (`ResetToDefault` →
  `applyDefaultPerSetting = false`; the touch `!section ||` form) aren't token-pinned, so a later release could move
  426 defaults silently; the task-3 file still frames the touch-Scale defaults as pending and misstates the reason.
  Ruled into one fix wave with five doc minors the branch introduced or the plan left out (the free-keyed sections
  left out; PPSSPP's release rule in the table; `keeps_foreign`'s ES-DE example; the binding encoding stated twice;
  the docstring's file list) and a "Run outcome" section in the plan on the branch so the task files' ruling IDs
  resolve. Six scanner-hardening minors deferred to before PPSSPP's next accept; `DisplayLayout.Portrait`'s two
  stored defaults (not the effective ones) and a test that loads every shipped scan are for the user. Suite re-run by
  me at `64ad78c`: 590 passed, 2 skipped on 3.13 and 3.11. Fix wave dispatched (fresh Opus).

- 2026-10-15 15:04 CDT: fix wave `42755e3` (the `per_game` sentence; the two default rules token-pinned with 3 tests, and
  `scan ppsspp --reviewed` still reproduces; the five doc minors; the task-3 record with the ruling and the
  `!section ||` reason; a "Run outcome" section in the plan on the branch; the implementer's own task file);
  re-review: all ten items addressed, no new breakage. Residuals parked (no second wave): the final-fixes task file
  says "(120 keys with Scale)" where X and Y are 120 and 180 with Scale; three plan nits. Suite re-run by me at
  `42755e3`: 593 passed, 2 skipped on 3.13 and 3.11. This file copied to the main checkout's `tasks/`. The SDD
  workspace (ledger, briefs, reports, review packages, `preflight.md`, `final-review.md`, `final-fix-report.md`)
  stays in the worktree until the merge; its rulings and deferred minors are copied below.

- 2026-10-15 15:31 CDT: the user: "do the format change". Design (mine, in the ledger and the brief `format-4-brief.md`): a place whose
  `keys_from` is `cores` or a file place carries `takes: all | per_game`; a key is `per_game` only where a game place
  `takes: per_game` from its file; PPSSPP's `game_controls` becomes `takes: all` and the 68 controls keys lose their
  flag; all three apps re-accepted; the touch-`Scale` and the two Portrait defaults go, and the shipped-scan test is
  added, in the same commit. Implementer (Opus) dispatched at `42755e3`.

- 2026-10-15 15:53 CDT: format 4 committed: `a77b49b` (one commit: the schema and its checks, compare, the three scanners, docs,
  the three re-accepts, the two PPSSPP default rules with token pins, the shipped-scan test, 10 new tests); RetroArch's
  stored scan changed by 20 lines, ES-DE's by 2, PPSSPP's by 266, as expected; all three `--reviewed` reproduce and a
  rescan says No change; 603 passed, 2 skipped on both Pythons. Deviations the implementer flagged: RetroArch's
  unscoped `global_options` also takes all (its `keys_from` is `cores`); the controls pin moved from the keys to the
  place; the touch-scale rule pinned by a new read of `UI/GamepadEmu.cpp`; the portrait rule reads the reset's members
  from source. Not done: the task-3 file still lists the touch-Scale decision as open; no test for the portrait
  reader's never-ends error. Review running.

- 2026-10-15 16:16 CDT: format 4 reviewed: spec compliant (the four model rules enforced and tested; every non-`own` place in the
  scanners states `takes`; the stored-scan diffs classified by script are exactly the expected ones). One Important
  in the records (the task-3 file told impl-07 the old stored defaults) and six minors ruled into one round, among
  them two fail-open gaps in the new portrait reader (only the first `.Portrait` branch; members unchecked against
  the struct): fix `e821ca0`, 3 tests, 606 passed, 2 skipped on both Pythons, `scan ppsspp --reviewed` reproduces;
  re-review clean. Format 4 complete. Suite re-run by me at `e821ca0`: 606 passed, 2 skipped on 3.13 and 3.11. This
  file copied to the main checkout's `tasks/`; the rulings and deferred minors below refreshed from the ledger.

- 2026-10-15 17:03 CDT: the user: "commit the docs, then merge". Left the worktree (kept); on `main`, `merge-tree` showed no conflicts;
  committed the three docs files (this file, the Handoff task file, the design view's note) as `e1c49fc`; merged
  `ppsspp-scanner` with `--no-ff` as `dd6840b`; suite on `main` 606 passed, 2 skipped on both Pythons. This status
  update is uncommitted. The SDD workspace (ignored) is still in the worktree; its rulings and deferred minors are
  below, so it can go with the worktree.

## Open / blocked

- The worktree and the branch remain until the user says to remove them. The worktree holds nothing uncommitted;
  the ignored SDD workspace is summarised below.
- **For the user, from this run (what's left):** `version` is stored as `v1.20.4` (kept, their decision); the two
  server-list keys are `string` with default `""`; scanning.md's `per_game` bullet is now one sentence under
  `format` 4's `takes` model.
- **Scanner hardening before PPSSPP's next accept** (no format bump): the deferred minors below.
- **Then,** per the Handoff: melonDS's scanner, with a research pass, a design view and a plan; the schema stays
  unstable until it reproduces, and a `format` bump re-accepts RetroArch, ES-DE and PPSSPP. After it, impl-06 and
  impl-07. Parked from before: labels for PPSSPP's keys; `keeps_foreign` for ES-DE's and RetroArch's files;
  `accept --reviewed`; the ten `SETTING_PATH` keys; the copy-library dependency.

## Rulings (copied from the SDD ledger, in order)

- Setup: Ruling: the SDD workspace and briefs were made by hand (mkdir, sed by line range) because the worktree guard refuses `bash <script>`, `awk` and compound commands — cost if wrong: a brief cut one line off; checked first and last lines of each (Task 1 565 lines = plan 134–698; Task 2 1941 = 699–2639; Task 3 136 = 2640–2775).
- Setup: Ruling: each implementer writes its own task file `tasks/2026-10-15-ppsspp-scanner-task-<N>-<slug>.md` (the names the plan gives) and commits it by name with its task, never `tasks/` as a whole — the controller's run notes `tasks/2026-10-15-ppsspp-scanner-run.md` are untracked there — cost if wrong: one extra file per commit.
- Pre-flight I-1: Ruling: fixed in Task 1 — `place_json` joins `tests/test_appdata.py`'s import list after `place_item` (two new tests call it, among them Review Focus 5's) — cost if wrong: none.
- Pre-flight I-2: Ruling: fixed in Task 1 — `test_another_format_version_is_refused` replaces `"format": 3` with `"format": 2` and matches `format 2.*accept`; `tests/test_scan_cli.py`'s `test_accept_again_replaces_a_stored_scan_in_another_format` replaces `"format": 3,` with `"format": 2,`; `tests/test_scan_cli.py` joins Task 1's Files and its `git add`. The literal form, as the pre-flight verified it; the `FORMAT`-derived form is not adopted — the same defect recurs at the next bump and is caught the same way — cost if wrong: one more pre-flight finding next bump.
- Pre-flight I-3: Ruling: fixed in Task 2 — `_gradle_block` takes an `after` index and `_build` finds `create("normal") {` inside the `productFlavors {` block (the first match at v1.20.4 is in `sourceSets`); the made-up `GRADLE_KTS` gains a `sourceSets` block with a `create("normal")` before `productFlavors`, and `test_build_version_and_input`'s `where["build"]` line moves to `:16`; the pre-flight's exact text is in `preflight.md` I-3 — a scanner that reads the wrong block is Review Focus 2's silent failure — cost if wrong: none (39 tests and the real scan verified).
- Pre-flight I-4: Ruling: Task 3's brief expectations are corrected in the dispatch, not the brief file — only in the earlier data 24 (not 23); types differ on 95 (the 68 `controls.ini` keys are `binding` where the earlier data has `string`; the server lists are `string` on both sides); 21 function defaults (not 22); the earlier data recorded `CfgFlag::PER_GAME` as the default of 36 block-table lines and `0` for the 20 `Custom*Mapping` keys — the scan is right and the brief's numbers were estimates — cost if wrong: a wrong line in Task 3's task file, which its review reads.
- Pre-flight I-5: Ruling: Task 1 defines 11 tests; the suite expectations are 543 after Task 1 and 582 after Task 2 and 3. Counts are expectations, not limits — cost if wrong: none.
- Pre-flight M-1: Ruling: fixed in Task 2 — the architecture.md Testing seams cell is written with balanced backticks (`tests/test_scan_retroarch.py`, `tests/test_scan_esde.py` and `tests/test_scan_ppsspp.py`) — cost if wrong: none.
- Pre-flight M-2: Ruling: fixed in Task 1 — the scanning.md "Where it is now" sentence ends "found in a folder reap knows about ([writing.md](writing.md#where-a-place-is-now)), among them the folder a mover's `to` names", so it doesn't read as writing.md's full list — Docs first — cost if wrong: a sentence.
- Task 1 Important 1 (plan-mandated): Ruling: fixed in round 1 — the shared-path check in `Facts` skips alternatives whose base is `none` (scanning.md defines `none` as "someone must choose first", the natural `at` of a picked file, and documents Xemu's three picked files), and keys its map `(base, path) -> {keys_from: place name}` so a third place on one path is compared against every earlier one; one test with two picked files at `none` accepted, one with three places on one path where the second and third share a source refused — the spec (scanning.md) outranks the brief's code — cost if wrong: a check looser than the plan's on `none`, which no stored app exercises.
- Task 1 Minor 1 and 2: Ruling: fixed in the same round — a `first_run` mover's `to` refuses its own place and `none` (Global Constraints: "a base or another place"; `none` is no folder), and `keeps_foreign` refuses a non-bool (Global Constraints: the closed schema refuses any other value; `secret`/`saved`/`per_game` can't round-trip a non-bool, this could) — one test each — cost if wrong: two guards no scanner trips.
- Task 2 Important (plan-mandated): Ruling: fixed in round 1 — `_constants` marks an enum `broken` when a non-blank line inside it doesn't match `_ENUMERATOR` (as its `#` branch does), so a default naming a later enumerator is an unresolved constant (a scanner problem), not a shifted value; one test with a two-enumerator line followed by a default naming a later enumerator — scanning.md: a scanner doesn't guess — cost if wrong: the guard may fire on the real source in Task 3 if a read enum holds such a line and a default names one of its later enumerators; Task 3 Step 1 then fixes the scanner on the real shape.
- Task 2 Minor (:553): Ruling: pulled into round 1 — a member of a resetting block struct with no initializer stores no default (None) instead of the line literal PPSSPP ignores; one test — storing the literal is a guess; None can't fail the real scan — cost if wrong: a missing default where a later reading could give one.
- Task 2 Minor (:499–503): Ruling: pulled into round 1 — a non-blank table line that is not a comment, not a closing brace and not a continuation line of an entry the parser already joins, and that holds no `ConfigSetting(`, is a scanner problem naming file and line (Review Focus 2's class: a new form must not surface as Gone). If the parser can't tell continuation lines apart, the implementer reports that instead of adding the guard — cost if wrong: a guard that fires on the real source in Task 3 and is fixed there.
- Task 2 Minor (missing negative test for ruling 1): Ruling: pulled into round 1 — one test keeps `create("normal")` in `sourceSets` and removes it from `productFlavors`, expecting the scanner problem — cost if wrong: one test.
- Task 1 deferred doc minor (writing.md "PPSSPP's App Private Data folder"): Ruling: fixed in Task 3's docs step — "(PPSSPP's `Android/data` folder, `app_external`)" — Docs first, and Task 3 edits docs anyway — cost if wrong: a phrase.
- Task 3 implementer concern: Ruling: the 60 touch-position `Scale` defaults stay as stored (`1.150000`, the line literal) this run — the research note (research.md:246–248) and the implementer agree the value is what the line gives on a fresh file and that `InitPadLayout` then sets x, y and scale from the screen, so the effective value is screen-dependent and no fixed default exists; the plan treats the other effective-default exceptions (`DisplayLayout.Portrait`, `ShowTouchPause`) the same way: store the rule's value, record the exception in the task file (done at task-3 file 38–40, 202–208) and surface it to the user; changing the rule is a scanner design change outside the user's accepted decisions, and a later change shows as Changed on re-accept — cost if wrong: 60 defaults PPSSPP overrides, which no route uses yet. Review dispatched over ef8143c..64ad78c.
- Final I1: Ruling: fixed in the wave — scanning.md's `per_game` bullet gains the sentence that where no key of a file is `per_game`, a game place taking its keys takes every key, as RetroArch's overrides do (states what the stored data already means; marking RetroArch's keys would be a different decision, the user's) — cost if wrong: a sentence.
- Final I2: Ruling: fixed in the wave — the two facts the default rules rest on are token-pinned: `if (configBlock->ResetToDefault(meta.section)) {` and `applyDefaultPerSetting = false;` in `Core/Config.cpp`; the `!section || (!section->Get(ini3_, &touchPos->scale) && applyDefaultIfMissing)` form in `Core/ConfigSettings.cpp`; and a `Config.h` line holding `CanResetToDefault` that isn't exactly `_RESETS` is a scanner problem; one made-up-tree test each, the stubs growing by a line — Review Focus 5's silent path, and the module's own docstring promises it — cost if wrong: guards a later release trips, which is their purpose; PPSSPP must still reproduce (the reviewer named the tokens at fa50bb1).
- Final I3: Ruling: fixed in the wave — the task-3 file records the ruling and the `!section ||` reason in Decisions, turns Open into the user's decision, names the touch-position scales (30 per orientation, not the stick-head scales), and cites the plan's Task 3 instead of "the brief" (covers the three deferred task-3 minors) — cost if wrong: none.
- Final M1–M4, M10: Ruling: fixed in the wave — Docs first, each a false or missing doc statement the branch introduced or the plan left out: (M1) one line in scanning.md's PPSSPP case list that the free-keyed `[PostShaderSetting]`, `[HostAliases]` and `[PlayTime]` sections are left out (design row 7); (M2) the release-rule row names PPSSPP's rule, the highest `vN.N` or `vN.N.N` tag; (M3) `keeps_foreign`'s "as ES-DE does" becomes "(not yet read by its scanner)" or goes; (M4) writing.md's binding encoding becomes a link to scanning.md's `binding` row; (M10) ppsspp.py's docstring lists `InputDeviceState.java` — cost if wrong: none.
- Final recommendation (plan corrections): Ruling: the wave adds a "Run outcome" section to `plans/2026-10-15-ppsspp-scanner.md` on the branch, before Task 1, listing every correction the run found (pre-flight I-1…I-5, M-1, M-2; the three review rounds' fixes; the final wave), so the committed task files' ruling IDs resolve through the plan — the plan is committed here, unlike the ES-DE run's — cost if wrong: a section the user may prefer elsewhere.
- Final "Declined to judge" lines: the stale-grant route, the later first-run choice, SDK < 30 without permission, `Save` clearing four free-keyed sections, the `vN.N`/`vN.N.0` tie, the CLI `--reviewed` needing the network, commit trailers, the design doc's sample JSON, RetroArch's own readers, no test loading shipped scans, the 3.11 suite (the controller ran it: 590) — Ruling: none blocks; the design doc's sample JSON disagreement (design.md:88–89) is noted for the user — cost if wrong: none.
- Final fix wave re-review: all ten items ADDRESSED, no new Critical/Important breakage. Residuals, parked (no second wave): (1) tasks/2026-10-15-ppsspp-scanner-final-fixes.md:18 "(120 keys with Scale)" — X and Y are 120, with Scale 180; the count came from the final review and this ledger — Ruling: parked, a one-phrase record fix for the user or the next commit — cost if wrong: a wrong count in one task file; (2) plan :162 "four headers" should be "four files" (one is LogManager.cpp); (3) plan :149–150 leaves out 547 after Task 1's fix round; (4) some Run outcome entries run to 3–4 lines; (5) the implementer's one extra grep of Config.cpp for the three free-keyed section names, disclosed, nothing copied — Ruling: all parked as records nits — cost if wrong: none.
- Format 4: Ruling (design, mine, stated to the user): a place whose `keys_from` is `cores` or a file place carries `takes: all | per_game` (required there, refused elsewhere; `per_game` only with `scope: game`); a key is `per_game` only where a game place `takes: per_game` from its file; a `takes: per_game` place with no marked key is refused; `game_controls` becomes `takes: all` and the 68 controls keys lose their flag; all three apps re-accepted; items 1, 2 and 5 ride along — the fact lives where the scanner reads it, and no doc sentence is load-bearing — cost if wrong: a schema the melonDS plan may move again (the schema is unstable until it reproduces).
- Format 4 Important: Ruling: fixed in round 1 — the task-3 file's three passages (Status :7–8; the impl-07 handoff :191–196 which says DisplayOffsetY 0.500000 / ImmersiveMode True are stored; Open :210–221) say format 4 (a77b49b) stores no default and point to the format-4 task file — a handoff that misstates the stored data — cost if wrong: none.
- Format 4 Minors (portrait reader fails open; fixture; doc): Ruling: pulled into round 1 — (a) a second `.Portrait` branch is a scanner problem (not silently ignored); (b) a portrait member not declared in the struct, or not a plain member, is a scanner problem, and the stub declares `bImmersiveMode`; (c) one test removes `fDisplayOffsetY = 0.25f;` from the branch and expects Portrait DisplayOffsetY back at 0.500000; (d) tests/test_appdata.py's fixture stops stating the reverse of PPSSPP's real fact under real names (the per_game case moves to game_config ← ppsspp.ini, or neutral names); (e) scanning.md's per_game bullet states the flag once; (f) the format-4 task file's :112 sentence about the never-ends error corrected — the two fail-open gaps are Review Focus 2's class, the rest are cheap — cost if wrong: a longer round.

## Deferred minors (copied from the SDD ledger)

- Pre-flight M-3: minor (deferred): Task 2 Step 1's "the helpers' messages are unchanged" is off by one message (an unterminated `#if` now reads "{file}: a #if never ends"); no test matches either text.
- Task 1: minor (deferred): appdata.py:205 `written_as` may name `{label}` on an enum whose values lack labels (scanning.md: a label only where the source has one).
- Task 1: minor (deferred): no test for a per_game key whose own place is `game`-scoped (appdata.py:321's other branch) nor for a `to` naming a place rather than a base.
- Task 1: minor (deferred): writing.md:176 "PPSSPP's App Private Data folder" (the brief's wording) sits next to the `private` base and names `app_external`; suggested "(PPSSPP's `Android/data` folder, `app_external`)" — for Task 3's docs step or the final wave.
- Task 1: minor (deferred, from re-review): appdata.py:310–313 a mover's `to` naming a file place is accepted (the message says "a folder"); `Alternative.base` naming a file place likewise at :298. Existing behaviour.
- Task 2: minor (deferred): ppsspp.py:122–123 `_TOUCH_FORMS`/`_BUTTON_FORMS` hard-code the `ConfigCustomButton`/`ConfigTouchPos` member types rather than pinning them in ConfigValues.h (a width change would move 100 hex defaults with no scanner problem).
- Task 2: minor (deferred): ppsspp.py:529/:553 the two facts the default rules rest on (ConfigSettings.cpp's `!section ||` test for touch positions; `ReadAllSettings`' `applyDefaultIfMissing = false`) aren't token-pinned.
- Task 2: minor (deferred): ppsspp.py:576–581 `_log_keys` reads `g_logTypeNames` without `compiled_lines` and doesn't check the count against `Log::NUMBER_OF_LOGS`.
- Task 2: minor (deferred): ppsspp.py:655–656 the scoped-storage threshold is read from a 20-line window after the case label, not bounded by the next `case `.
- Task 2: minor (deferred): ppsspp.py:93/:213–214 `_SHIFT` lets an unbalanced `(1 << 3,` raise SyntaxError past ScanError; :419–422/`_args` adjacent string literals and an escaped quote.
- Task 2: minor (deferred, from re-review): ppsspp.py:234–237/`_ENUM` (:91) has no end anchor, so enumerators on the `enum … {` line itself are dropped without breaking the enum (same silent shift as the fixed finding); none in the made-up tree; Task 3's implementer checks the real constants files for one.
- Task 2: minor (deferred, from re-review): a broken enum gives a translator a short `values` list without error (ppsspp.py:551–553 refuses only an empty list).
- Task 2: minor (deferred, cosmetic): the task-2 task file's two new Progress entries sit after a blank line.
- Task 3: minor (deferred to the final wave): task-3 file :7–8, :40, :210 still frame the touch-Scale defaults as pending with the controller; record the ruling and make :202–211 the user's open decision.
- Task 3: minor (deferred to the final wave): task-3 file :211 "the 60 `…Scale`/`comboKeyScale{n}` keys" also matches the four stick-head scales (1.000000); name the touch-position scales.
- Task 3: minor (deferred to the final wave): task-3 file :25 "The brief's '23'" should cite the plan's Task 3.
- Final M5–M9, M11: minor (deferred, scanner hardening before PPSSPP's next accept, no format bump): a bare enumerator name defined by two enums takes the last value (none used as a default at v1.20.4); the custom-button branch would add a key named `nullptr`; `Android_IsExternalStoragePreservedLegacy()` matches a comment too; `is_secret` is a closed name list; the version `v`, the list start indices and the written forms aren't token-pinned; `DisplayLayout.Portrait`'s two stored defaults (0.500000, True) are not the effective ones (0.25, false) — M11 is for the user (store none, or read the override).
- Format 4: minor (deferred): ppsspp.py:360 the portrait reader's never-ends error has no test (reachable only at end of file).
- Format 4: minor (deferred, from re-review): tests/test_scan_ppsspp.py:904's added g_sectionMeta row names `&g_Config.touchControlsPortrait`, which the made-up Config.h doesn't declare (the scanner never reads the row's block expression); two record lines over the width; `_portrait_reset` reads Config.cpp outside `compiled_lines` (a branch in an untaken `#if` arm would drop a default, never add a wrong one).
