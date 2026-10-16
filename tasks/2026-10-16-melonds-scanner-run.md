# Run the melonDS scanner plan

## Status: Done
Started: 2026-10-16 00:15 CDT · Updated: 2026-10-16 02:28 CDT
Merged into `main` as `d6143b9` (the user, 2026-10-16: "commit the task update then merge to main"); this file
committed first as `cbee811`; suite on `main` 663 passed, 1 skipped on 3.13 and 3.11. The worktree
`.claude/worktrees/melonds-scanner` and branch `melonds-scanner` remain; removing them is a separate yes. This
status update is uncommitted.

## Goal

Run `plans/2026-10-15-melonds-scanner.md` as its header and the Handoff in `tasks/2026-10-15-melonds-scanner.md`
say: superpowers:subagent-driven-development, branch `melonds-scanner` from `main` (`7c250c1`) in a worktree under
`.claude/worktrees/`, one fresh Opus subagent per task and per review, a read-only Opus pre-flight that applies
Tasks 1–2 verbatim in a scratch copy before Task 1 and runs the scanner offline on the `2.0.1` clone. Three tasks:
the schema at `format` 5 with RetroArch, ES-DE and PPSSPP re-accepted; melonDS's scanner; melonDS's stored scan
(Tasks 1 and 3 need the network). Merging needs the user's word. Before the worktree is removed, copy its
uncommitted `tasks/` and `plans/` files to the main checkout, then ask.

## Decisions

- **Every subagent on Opus** (memory `subagent-models`). Implementers commit on the branch under the user's
  standing words quoted in the plan's Global Constraints.
- **The Handoff's uncommitted files are already committed** (`7c250c1`), so the branch carries the plan and
  subagents may read it by path in the worktree.
- **Branch and worktree** under the user's "start" on the Handoff ("branch `melonds-scanner` from `main` in a
  worktree"); EnterWorktree made `worktree-melonds-scanner`, renamed with `git branch -m`.

## Progress

- 2026-10-16 00:10 CDT: task read; `main` clean at `7c250c1`; the `2.0.1` clone (`5ec3648`) still in the earlier
  session's scratchpad; the earlier project's `melonds.json` present. Baseline on `main`: 611 passed, 1 skipped
  (3.13). `armsx-catalog` is still unmerged, so B = 611.
- 2026-10-16 00:15 CDT: worktree `.claude/worktrees/melonds-scanner` on branch `melonds-scanner` at `7c250c1`. SDD
  workspace `.superpowers/sdd/2026-10-15-melonds-scanner/` made by hand (ledger, `plan-path`, `.gitignore` `*`);
  briefs cut with `sed -n` (Task 1 = plan 135–518, Task 2 = 519–2413, Task 3 = 2414–2553). Conflict scan in the
  ledger: one defect found by reading (Task 2's `_SETTER` pattern can't match the test edit `putString(userKey(),
  …)`, so that test can't raise); the rest agree. Pre-flight next.

- 2026-10-16 00:33 CDT: pre-flight back (workspace `preflight.md`). Neither task applies verbatim: Task 1 fails one
  assertion (the `sram` line sorts last, no trailing comma); Task 2 fails 22 of 38 (a function-boundary pattern
  that let the last BIOS function's body run to the end of the class; the `_SETTER` defect confirmed; a test
  assertion that can't hold because the repository reads every firmware-screen key); the real source raises at the
  first fact (the release workflow also builds a Play Store variant). With the fixes: 38/38, 652 + the expected
  shipped-scan failure on both Pythons, and the real `2.0.1` scan gives exactly 60 keys in 7 places with every
  Task 3 checklist item agreeing. Task 3's comparison groups corrected (16 type differences, all enums `string`
  in the earlier data; 7 untyped there). Rulings in the ledger (I-1..I-5, M-1..M-4). Task 1 dispatched (Opus) at
  `7c250c1`.
- 2026-10-16 00:49 CDT: Task 1 implemented and reviewed: `dc81358`; 615 passed, 1 skipped on 3.13 and 3.11 (re-run by
  me on 3.13); RetroArch v1.22.2, ES-DE v3.5.0 and PPSSPP v1.20.4 re-accepted over the network, each stored scan
  changed only on its `format` line, all three `--reviewed` reproduce. Review: spec compliant, Approved, no
  Important. Deferred minors in the ledger: the rewrapped `first_run` sentence and item 4's styling in scanning.md
  (to Task 3's docs step), the `holds` duplicate message, three small test gaps; parked: `needs` on `first_run` has
  no stored case yet (the design's decision). Task 2 dispatched (Opus) at `dc81358` with the pre-flight's four
  scanner corrections.
- 2026-10-16 00:56 CDT: Task 2 implemented: `0077b3b` (the scanner, 38 tests on a made-up tree of 44 files, the
  registration, architecture.md's two rows, the task file); 653 passed, 1 skipped on 3.13 and 3.11; the scanner is
  the plan's code plus exactly the four ruled corrections, checked by a diff against the brief. Two doc concerns
  from the implementer (architecture.md's `cpp` row now says "the C++ scanners share" while the Kotlin scanner
  imports `find` from it too; scanning.md's release-rules table doesn't name melonDS's highest-`N.N.N` rule) are
  with the reviewer. Review running.
- 2026-10-16 01:10 CDT: Task 2 reviewed: spec compliant (the brief plus exactly the four rulings, by diff); one
  Important in the guard my I-3 ruling mandated: it checked per line, so a second getter on a line or a `getFloat`
  still dropped a key silently (the reviewer's probe showed it). Ruled fixed, with two minors pulled in (an
  assertion for the unresolved-identifier branch; architecture.md's `cpp` cell): fix `70be093`, 3 tests, 656 passed,
  1 skipped on both Pythons; the fixed scanner reproduces the pre-flight's real scan byte for byte. Seven minors
  deferred in the ledger (among them: a receiver-less `getString(` isn't seen; a custom class error names the `.kt`
  path, not the screen; Kotlin literal suffixes store no default). The release-rules table cell and Task 1's two
  scanning.md minors go to Task 3's docs step. Re-review running.
- 2026-10-16 01:15 CDT: Task 2 re-review clean (the re-reviewer counted the case set: 35 fixture calls on 35 lines; 76
  real calls at `2.0.1`, none sharing a line, no Float, no receiver-less getter). Task 2 complete. One more deferred
  minor: cpp.py's docstring says "Reading C++ source" while melonds uses `find` on Kotlin. Task 3 dispatched (Opus)
  at `70be093` with the rulings file (the measured comparison groups; three scanning.md additions; two records for
  the user).
- 2026-10-16 01:25 CDT: Task 3 done: `3e58841`. melonDS `2.0.1` (`5ec3648`) scanned from GitHub: 60 keys in 7 places,
  exactly as the plan expected, no scanner problem on the real source (so no scanner or test change); accepted;
  `--reviewed` reproduces, a rescan says No change, RetroArch, ES-DE and PPSSPP still reproduce; all 35 checklist
  items pass; the comparison with the earlier project's 52 keys measured the pre-flight's groups exactly (7 names
  only in the scan, none only there, 16 enums typed `string` there, 7 untyped there, no default differs); 656
  passed, 1 skipped on both Pythons. The implementer corrected my ruling's reason for the release-rules clause
  (melonDS's pack entry is its own repository; the reason is design decision 9's: the highest `N.N.N` tag read from
  git alone). Review running.
- 2026-10-16 01:36 CDT: Task 3 reviewed: spec compliant (the reviewer re-measured the comparison and the stored scan's
  shape by script and reconciled the task file's arithmetic); one Important in the plan's own doc text: the new
  WatermelonDS row in Starting facts carried no source mark, so the table credited this plan's research to the
  earlier project, which recorded the opposite. Ruled fixed, with two minors pulled in (the hotkeys note names
  melonDS again and says it gets the one note; the task file's open flags on the release-rules reason closed): fix
  `e129a97`; 656 passed, 1 skipped on both Pythons. Re-review running; the final whole-branch review package is
  built over `7c250c1..e129a97`.
- 2026-10-16 01:39 CDT: Task 3 re-review clean; Task 3 complete. Final whole-branch review (Opus) dispatched over
  `7c250c1..e129a97` with the ledger's deferred minors and parked rulings to triage. Suite re-run by me at `e129a97`:
  656 passed, 1 skipped on 3.13 and 3.11.
- 2026-10-16 01:57 CDT: final review back (workspace `final-review.md`): "ready with fixes". It reproduced all four
  stored scans from the caches, checked melonDS's scan shape by script, ran both suites and the touched tests with
  `-W error`, and probed the real `2.0.1` tree in memory. Two Importants, both Review Focus gaps against the real
  source's shape: discovery follows only `android:fragment`, and melonDS already uses `app:fragment` (a row moved
  to it made six screens' keys go Gone or Changed with no scanner problem); the `beside_rom` branch's body isn't
  pinned, so saves could move without a word. Ten minors: four more unpinned facts (which file a code class
  writes; `sram_dir`'s grant attributes; an `applicationIdSuffix`; a false comment), three plan-mandated doc
  wordings (`float` missing from the `preferences` element list; the DSi sizes sentence; "bindable" for "hotkey"),
  two record items, and spec feature 13 not naming what a BIOS folder holds. Ledger triage: nothing deferred must
  be fixed before merge. Ruled into one fix wave (two commits: scanner, then docs and records, with a "Run
  outcome" section in the plan on the branch and the plan's task file set to Done); the DI-wiring pins (M-1)
  deferred to the hardening pass before melonDS's next accept, for the user, since they need three files the
  scanner doesn't read. Fix wave dispatched (fresh Opus) at `e129a97`.
- 2026-10-16 02:19 CDT: fix wave `2cc90d9` (the scanner: `app:fragment` followed and a key's editor fragment read as a
  code file when it makes a preference call — the implementer caught that my first wording would have let a master
  switch without its include pass, and I ruled the narrower form; the saves branch body, `sram_dir`'s grant
  attributes and the three picked-folder getters pinned; an `applicationIdSuffix` on the released variant refused;
  7 tests) and `422cdd6` (spec feature 13 names what a BIOS folder holds; the three doc wordings; the task files
  closed; a "Run outcome" section in the plan on the branch; the plan's task file set to Done). 663 passed, 1
  skipped on both Pythons; the offline `2.0.1` scan is byte-identical to the stored scan and `--reviewed`
  reproduces it. Scoped re-review running.
- 2026-10-16 02:28 CDT: fix-wave re-review clean: all sixteen items addressed, no new breakage; the re-reviewer re-ran
  the scanner offline on the `2.0.1` clone (byte-identical) and checked every new token against the real files.
  Two residuals parked, no second wave: the scanner's docstring says a keyed element's calling fragment "is that
  key's editor" where the code reads it only when the element includes no screen (the safer order; a two-line
  docstring fix); the plan's new Run outcome section claims completeness but leaves out the `usernameKey`
  assertion and the deferred M-1. Suite re-run by me at `422cdd6`: 663 passed, 1 skipped on both Pythons. This file
  copied to the main checkout's `tasks/`. The SDD workspace (ignored) stays in the worktree; its ledger is copied
  below so it can go with the worktree.

## Open / blocked (running list)

- **Merge:** needs the user's word. `main` at `7c250c1`; the branch fast-forwards. Then `tasks/2026-10-15-melonds-scanner.md`
  on `main` (Status Done, set on the branch) and this file are the records.
- **For the user, records:** the Handoff in `tasks/2026-10-15-melonds-scanner.md:112` (committed before this run)
  holds a scratch path under `/private/tmp/claude-501/…`, and its plan line pointers (:101–102) are 40 lines off
  since the Run outcome section; the design view's defaults count (design.md:171) adds to 61 where the scan has 60;
  the two parked residuals above.

- **For the user, from the final review's "Declined to judge":** reap has no rule yet for telling several folder
  grants apart when none of their places has a marker; melonDS is the first app that needs one (`roms`, `saves` and
  `bios_ds` all picked, only `bios_dsi` marked by `nand.bin`): feature 14 and the BIOS placement spec. And `in_roms`
  holds only for a ROM melonDS has scanned into its cache (a game under the ROM folder it hasn't scanned saves in
  `Android/data`); the docs say so; what `plan` says is feature 14.
- **Hardening before melonDS's next accept (no format bump):** pin which preferences file each code class is wired
  to (`RAModule.kt`, `MelonModule.kt`, `MigrationModule.kt`, `GitHubProdModule.kt`'s constructor line; refuse
  `sharedPreferencesName`/`preferenceDataStore` in the fragments read); the deferred Task 2 minors in the ledger.

## Open / blocked

- **For the user:** the design view's defaults count (`plans/2026-10-15-melonds-scanner-design.md:171`) adds to 61
  where the scan has 60 (43 XML defaults, 6 code literals, 11 none); a plan document, left as is this run.
# SDD ledger — plan: plans/2026-10-15-melonds-scanner.md

Worktree `.claude/worktrees/melonds-scanner`, branch `melonds-scanner` from `main` at `7c250c1`. Baseline B on `main`
at `7c250c1`: 611 passed, 1 skipped (3.13, run by the controller 2026-10-16 00:11 CDT). Every subagent on Opus
(memory `subagent-models`). Briefs cut with `sed -n`: Task 1 = plan 135–518, Task 2 = 519–2413, Task 3 = 2414–2553.
Run notes: `tasks/2026-10-16-melonds-scanner-run.md` (untracked in the worktree; copied to the main checkout
before the worktree goes).

Setup: Ruling: the SDD workspace and briefs were made by hand (mkdir, sed by line range), as in the PPSSPP run,
because the worktree guard refuses `bash <script>`, `awk` and compound commands — cost if wrong: a brief cut one
line off; first and last lines checked below.
Setup: Ruling: each implementer writes its own task file `tasks/2026-10-15-melonds-scanner-task-<N>-<slug>.md`
and commits it by name, never `tasks/` as a whole (the controller's run notes are untracked there) — cost if
wrong: one extra file per commit.

## Conflict scan (before Task 1)

Spec reachable: `docs/spec.md` feature 13, `docs/topics/scanning.md`, `docs/topics/writing.md`; decisions in
`plans/2026-10-15-melonds-scanner-design.md`.

| pair / task | produces vs consumes | found |
|---|---|---|
| T1 ↔ T2 (`reap.appdata`) | T2 builds `Alternative("beside_rom", when="in_roms")`, `Mover("picker", kept="grant", needs=(Condition,))`, `Place(..., holds=(BiosFile,...))`, `Mover("preference", name=...)`, `Alternative("saves")` (a place name as base), `Alternative("private", path)`, `Alternative("app_external", "saves")`, `Alternative("none")`; T1 adds exactly `in_roms`, `needs`, `holds`, `BiosFile`. `BASES` (appdata.py:30) already has `app_external`, `private`, `beside_rom`, `none` and allows a place name. `Facts(build, version, places, input, keys)` (appdata.py:288–296) matches T2's call | agree |
| T1 ↔ T2 (`cpp.find`) | T2 needs a 1-based line and the message `{file}: {context} no longer has {token!r}`; cpp.py:15–20 gives both | agree |
| T1 ↔ T3 (stored-scan text) | T3's by-eye checklist expects `needs` after `to`, `holds` after `marker`, `{"name", "sizes"}` entries; T1's `_mover_json`, `_bios_file_json`, `place_json` write that order | agree |
| T2 ↔ T3 (counts) | T3 expects 60 keys in 7 places (57 + 3; 18 bool, 16 enum, 9 int, 5 picker_uri, 9 string) and the Step 2 groups; only the real source decides | open: the pre-flight's offline run on the `2.0.1` clone measures it |
| T1 self | Step 10 expects B + 4; Step 1 defines 3 appdata tests + 1 compare test = 4 | agree |
| T1 self | `test_a_bios_folder_may_say_what_it_holds` expects `["kind", "purpose", "at", "moved_by", "holds"]` on a place with no movers; `place_json` writes `"moved_by": []` (appdata.py:421; `_drop_none` drops None only, :384) | agree |
| T1 self | `test_a_changed_holds_is_reported`'s `where` omits `input`; `make_scan` in the same file passes `None` for input too | agree |
| T1 self (docs) | the 9 scanning.md anchors (rows :39, :69, :145, :171, :156, :243, :343, :99) and 3 writing.md anchors (:172, :164, :198) exist as quoted | agree |
| T2 self | `_SETTER` is `\bput(...)\(\s*(?:"(\w+)"\|([A-Za-z_]\w*))\s*,`; the test edit `putString(userKey(), …)` has `(` after the identifier, so the pattern doesn't match, the line is skipped silently and `test_a_key_named_by_a_constant_resolves_and_an_unknown_one_is_a_scanner_problem` can't raise | **defect** (Review Focus 3's class); pre-flight to confirm, ruling below |
| T2 self | `_screens` reads `ms_includedPrefScreen` before `android:fragment` on the same element, so the master-switch fragment with no `R.xml` passes; the test removing the include expects the error | agree |
| T2 self (line numbers) | recomputed from the fixtures: VERIFIER :51/:56, pref_general :6, gitHub pref_general_updates :6, AppModule :7, GitHubProdModule :6, pref_roms :6, GRADLE :9, AppConfig :8, InputProcessor :5, RA_AUTH :12 — all as asserted; REPOSITORY :88/:99 not recomputed here | agree so far; pre-flight runs them |
| T2 self | Step 4 expects 38 tests; 38 `def test_` in Step 1 | agree |
| T3 self (docs) | scanning.md:438–439 (melonDS, WatermelonDS rows), writing.md:227 (the hotkeys note), spec.md:10 (the Status sentence) exist as quoted; architecture.md:80 and :161 for T2 | agree |

Pre-flight P-1 (drafted, pending the pre-flight's confirmation): Ruling: a line holding a `.get<Kind>(` or
`put<Kind>(` call that the strict getter/setter pattern can't read is a scanner problem naming file, line and the
argument text (`{path}:{n}: the key is {argument}, which isn't a string literal or constant this scanner reads`),
so a key named by an expression is never skipped silently; the test edit stays `userKey()` and its regex `the key
is userKey` matches — Review Focus 3 says "never a key missed" — cost if wrong: the guard may fire on the real
source in Task 3 if melonDS reads a preference through an expression; then the scanner is fixed on the real shape.

## Pre-flight (Opus, read-only; report `preflight.md`)

Neither task applies verbatim: Task 1 fails one assertion; Task 2 fails 22 of 38 tests; the real source raises at
the first fact. With the five corrections, 38/38, and the real `2.0.1` scan gives Task 3's numbers exactly (60 keys
in 7 places, every checklist item). Suite after Task 1: 614 + the expected shipped-scan failure (= 615 once Step 9
runs); after Task 2: 652 + 1 (= 653). Rulings:

- Pre-flight I-1: Ruling: fixed in Task 1 — the `sram` place sorts last in `PLACES`, so its expected line in
  `test_the_stored_scan_is_laid_out_for_diffs` ends `…"is": "false"}]}]}` with no trailing comma — cost if wrong: none.
- Pre-flight M-1: Ruling: fixed in Task 1 — the `first_run` anchor `: PPSSPP's "Skip for now"` spans scanning.md's
  line wrap (:184–185); the implementer rewraps the two lines so the bullet reads "…names that folder's base, and
  may carry `needs` the same way: PPSSPP's "Skip for now"…" — cost if wrong: none.
- Pre-flight M-2: Ruling: fixed in Task 1 — Step 6 edit 3's replacement starts with the code span `` `preferences` ``
  (the brief's double-backtick quoting swallowed the opening backtick) — cost if wrong: a broken code span.
- Pre-flight I-2: Ruling: fixed in Task 2 — `_BIOS_FUNCTION` becomes `^\s*(?:\w+ )*fun (\w+)\(` so a table
  function's body ends at the next function of any signature (`getBiosFileStatus` takes more parameters, so the
  brief's pattern let `getDSiNandStatus` run to the end of the class, on the made-up tree and the real source
  alike) — cost if wrong: none (38 tests and the real scan verified).
- Pre-flight I-3 (= P-1, confirmed): Ruling: fixed in Task 2 — the `_CALL` guard, with `(?:\.get|\bput)` so
  `).getString(expr, …)` is caught too, plus `_argument`; a line with a getter/setter call that neither strict
  pattern reads is a scanner problem `{path}:{n}: the key is {argument}, which isn't a string literal or constant
  this scanner reads`; the existing unresolved-constant message takes the same wording — Review Focus 3 — cost if
  wrong: none on `2.0.1` (quiet on the five real files); a later release may trip it, which is its purpose.
- Pre-flight I-4: Ruling: fixed in Task 2 — the last assertion of
  `test_screens_are_found_from_the_main_screen_through_fragments_and_includes` becomes
  `key(…, "firmware_settings_nickname").label is None` (the repository reads every firmware-screen key, so an
  unreached screen leaves the key as code-only without its label; `not in names` can't hold) — cost if wrong: none.
- Pre-flight I-5: Ruling: fixed in Task 2 — the real `release.yaml` has a second, Play Store job; `_build`
  collects every `:app:assemble<Variant>Release` and requires `gitHubProd` among them (message `the release is built
  from {variants}, not gitHubProd`); the made-up `WORKFLOW` gains the Play Store job and the test's first regex
  becomes `the release is built from gitHubNightly, playStoreProd, not gitHubProd` — cost if wrong: none (verified).
- Pre-flight M-3: Ruling: Task 3's dispatch carries the measured groups — types differ where both sides have one on
  16 (every enum is `string` in the earlier data); untyped there on 7 (the brief's list); `rom_sorting_mode`'s
  default is identical on both sides, not a quoting difference — the brief's numbers were estimates — cost if
  wrong: a wrong line in Task 3's task file, which its review reads.
- Pre-flight M-4: Ruling: parked for the user in the run notes — the design view's defaults count (design.md:171)
  adds to 61 where the scan has 60 (43 XML, 6 code literals, 11 none); a plan document, not `docs/`, so not this
  run's edit — cost if wrong: a stale count in a plan doc.

Task 1 dispatched (Opus) at BASE `7c250c1` with I-1, M-1, M-2.

Task 1 implemented: `dc81358` (11 files); 615 passed, 1 skipped on 3.13 and 3.11; the three re-accepts over the
network changed only each `"format"` line and all three `--reviewed` reproduce. Implementer concerns (cosmetic,
left for the reviewer to weigh): the `holds` duplicate message names a doubled file twice (appdata.py:202); item 4's
bold styling differs from items 1–3 in scanning.md; the rewrapped `first_run` bullet reads as if `to` carries
`needs`. Review package `task-1-review-package.md` (7c250c1..dc81358). Reviewer (Opus) dispatched.

Task 1 reviewed (00:49 CDT): spec compliant, Approved, no Critical or Important. ⚠️ items resolved by the
controller: suite re-run at `dc81358` by me, 615 passed, 1 skipped (3.13); the commit message is the one subject
line, no trailers; `sram` sorting last is proven by the passing layout test; the three stored scans' stat lines are
1/1 each; the melonDS doc facts and `docs/spec.md` are Task 2's and Task 3's to confirm.
- Task 1: minor (deferred to Task 3's docs step; Docs first): scanning.md:156–157 the rewrapped `first_run` sentence
  reads as if `to` carries `needs` and as if `needs` depends on a fixed-folder choice; the code allows `needs` on any
  `first_run` mover. Reword: "…`to` names that folder's base: PPSSPP's "Skip for now" puts the memstick in
  `app_external`. A `first_run` mover may carry `needs` as a `picker` may;".
- Task 1: minor (deferred to Task 3's docs step): scanning.md:161 item 4's bold `**`holds`**,` should match items 1–3's
  `**`at`:**` styling.
- Task 1: parked — `needs` on a `first_run` mover has no case in the stored apps (plan-mandated) — Ruling: stands; the
  user's design decision (design view, `needs` on `picker` and `first_run` movers) — cost if wrong: one unused tuple
  element in `Mover.__post_init__`.
- Task 1: minor (deferred to the final wave): appdata.py:441 the `holds` duplicate message names a doubled file as
  many times as it appears.
- Task 1: minor (deferred): no test for `needs` refused on `key`/`launcher`, for a bool size, or for `first_run` with
  both `to` and `needs` (the one layout showing `needs` after `to`).
- Task 1: parked — the task file is named `2026-10-15-…` but started 2026-10-16 — Ruling: stands; the plan names the
  per-task files after itself, the repo's habit since the ES-DE run — cost if wrong: a date prefix.
Task 1: complete (commits 7c250c1..dc81358, review clean)

Task 2 dispatched (Opus) at BASE `dc81358` with I-2, I-3, I-4, I-5 (exact code in `preflight.md`).

Task 2 implemented (00:56 CDT): `0077b3b` (5 files); 38/38 in `tests/test_scan_melonds.py`; 653 passed, 1 skipped on
3.13 and 3.11; the scanner is the brief's code (extracted by script) plus exactly the four ruled lines, no fixture
reflowed. Implementer concerns (docs, left for the reviewer): architecture.md's new `scan/apps/` row says `cpp`'s
helpers are what "the C++ scanners share", but melonds (Kotlin) imports `find` from it too; scanning.md's Release
rules table files GitHub-release apps under "the release the pack resolver picks" while melonDS's rule is the
highest `N.N.N` tag (design decision 9), and the table doesn't name it. Review package `task-2-review-package.md`
(dc81358..0077b3b). Reviewer (Opus) dispatched.

Task 2 reviewed (01:03 CDT): spec compliant (the code is the brief plus exactly the four rulings, checked by diff);
Needs fixes: one Important, plan-mandated, in the I-3 guard the controller ruled.
- Task 2 Important (plan-mandated, I-3's code): Ruling: fixed in round 1 — the guard works per call, not per line:
  for each `_CALL.finditer(line)` match, the strict getter/setter pattern is tried anchored at that call, and a call
  neither reads is a scanner problem; `Float` joins `_CALL` so a `getFloat`/`putFloat` fails loud (a message naming
  the Float call and that this scanner doesn't type it, since melonDS has no float key); tests: a second getter on
  one line with an expression key raises, a second getter with a literal key is read, `getFloat("x", 1.0f)` raises —
  Review Focus 3 says "never a key missed", and the reviewer's probe showed `getString(a, null) ?: getString(b(),
  null)` dropping `b()` silently — cost if wrong: the guard may fire on the real source in Task 3 (the pre-flight's
  real run saw no second call per line, so unlikely); then it is fixed on the real shape.
- Task 2 Minor 1: Ruling: pulled into round 1 — one assertion for the strict-match unresolved-identifier branch
  (`putString(usernameKey, …)` raises naming `usernameKey`), Review Focus 3's own example — cost if wrong: one line.
- Task 2 Minor 2 (plan-mandated doc wording): Ruling: pulled into round 1 — architecture.md:80's `cpp` cell becomes
  "`cpp` holds the source-reading helpers the scanners share (`find`, and the C++ readers)" or equivalent true
  wording — Docs first; this task wrote the row — cost if wrong: a phrase.
- Task 2: minor (deferred): melonds.py:261–270 a custom or dotted class error names the class's `.kt` path, not the
  screen file (Review Focus 1's wording); a fully-qualified library tag gives a missing-file error; both fail loud.
- Task 2: minor (deferred): melonds.py:396–401 `_fill_default` doesn't check a code literal against an enum's values
  (no current case: every enum has an XML default).
- Task 2: minor (deferred): melonds.py:86 `_LITERAL` rejects Kotlin suffixes (`0L`, `1.0f`), so such a default is
  stored as none (Changed on compare, not silent).
- Task 2: minor (deferred): melonds.py:329–340 `_argument` returns the rest of the line when `)` closes before a comma.
- Task 2: minor (deferred): melonds.py:205–212 `_read_screen` treats any ScanError on the gitHub path as "no gitHub
  file", including a failed `git show`.
- Task 2 Minor 8 (scanning.md:383 the release-rules table doesn't name melonDS's highest-`N.N.N` rule): Ruling:
  deferred to Task 3's docs step with Task 1's two scanning.md minors — Docs first, Task 3 edits scanning.md anyway
  — cost if wrong: a table cell.
Task 2: fix round 1/5 dispatched (resume the implementer); FIX_BASE `0077b3b`.
Fix `70be093` (01:10 CDT): per-call reading, a Float call its own scanner problem, 3 tests + the `usernameKey`
assertion, the architecture.md `cpp` cell names who uses the helpers (RetroArch imports nothing from `cpp`, so
"the scanners share" would be false too); 656 passed, 1 skipped on both Pythons; the fixed scanner reproduces the
pre-flight's real `2.0.1` scan byte for byte. Implementer's noted gap, ledgered:
- Task 2: minor (deferred): a receiver-less `getString(` (inside a `with(preferences)` block, say) isn't seen by
  `_CALL`, which needs `.get`; the dot is what keeps `Context.getString(R.string.x)` out; none in the five real
  files at `2.0.1`.
Scoped re-review (Opus) dispatched over `0077b3b..70be093`.
Task 2: fix round 1/5 (3 addressed, 0 open — per-call guard with Float; the `usernameKey` assertion; the `cpp` cell;
commits 0077b3b..70be093). Re-reviewer checked the case set: 35 fixture calls on 35 lines; 76 real calls at
`2.0.1`, none sharing a line, no Float, no receiver-less getter; a later call's literal can't become an earlier
call's default (`_LITERAL` is anchored to the call's own `)`).
- Task 2: minor (deferred to the final wave): cpp.py:1 the docstring says "Reading C++ source", while melonds uses
  `find` on Kotlin.
Task 2: complete (commits dc81358..70be093, review clean)

Task 3 dispatched (Opus) at BASE `70be093` with `task-3-rulings.md` (M-3's measured groups; three scanning.md
additions from the Task 1 and 2 reviews; the two records for the user).

Task 3 implemented (01:25 CDT): `3e58841`; melonDS `2.0.1` (`5ec3648`) scanned from GitHub, 60 keys in 7 places exactly
as the brief expected, no scanner or test change; accepted; `--reviewed` reproduces, a rescan says No change, the
three other apps still reproduce; all 35 checklist items pass; all six Step 2 groups match the rulings' measured
numbers; 656 passed, 1 skipped on both Pythons.
- Task 3 implementer concern 1: Ruling (correction of `task-3-rulings.md` addition 3's reason): melonDS's pack entry is
  its own repository (`defaults.yaml:86`, `me.magnum.melonds`), not WatermelonDS's; the release-rules clause gives
  design decision 9's reason (the highest `N.N.N` tag, read from git alone without the GitHub API) — the implementer
  wrote the true reason; my reason was wrong — cost if wrong: a table cell, which the reviewer reads.
- Task 3 implementer concern 2 (left for the reviewer): Starting facts says its rows come from the earlier project
  "unless marked otherwise", and the new WatermelonDS row's facts come from this plan's research, unmarked.
Review package `task-3-review-package.md` (70be093..3e58841). Reviewer (Opus) dispatched.

Task 3 reviewed (01:37 CDT): spec compliant; the reviewer re-measured the comparison and the stored scan's shape by
script (field order on all 60 keys and 7 places, sorted, LF, every enum default among its values) and reconciled
the task file's arithmetic; Needs fixes on one Important in the brief's own text.
- Task 3 Important (plan-mandated text): Ruling: fixed in round 1 — scanning.md:456 the WatermelonDS row gets a
  source mark in its notes cell ("From melonDS's research, 2026-10-15" in the style of the other rows' "Scanned
  <date>"), because :435–436 says unmarked rows come from the earlier project, which said the opposite — Docs
  first — cost if wrong: a few words.
- Task 3 Minor (plan-mandated text): Ruling: pulled into round 1 — writing.md:231–233 says which note melonDS gets:
  it has no hotkey key and no modifier, so it gets the one note; the earlier project also listed it among the apps
  with none (the reviewer summarised `melonds.json`: no hotkey or bind setting) — a reworded sentence that keeps
  both facts true — cost if wrong: a sentence.
- Task 3 Minor: Ruling: pulled into round 1 — the task file's "Flagged for the controller" (:39) and open item (:206)
  on the release-rules reason are closed with the correction above — cost if wrong: none.
Task 3: fix round 1/5 dispatched (resume the implementer); FIX_BASE `3e58841`.
Fix `e129a97` (01:36 CDT): the WatermelonDS row ends "From melonDS's research, 2026-10-15"; the hotkeys note names
melonDS again and says it gets the one note; the task file's two open flags closed; docs tests 4 passed; 656
passed, 1 skipped on both Pythons. Scoped re-review (Opus) dispatched over `3e58841..e129a97`. Final review package
`final-review-package.md` (7c250c1..e129a97, 3499 lines) built; regenerated if the re-review adds a commit.
Task 3: fix round 1/5 (3 addressed, 0 open — the source mark; the hotkeys sentence; the task file's flags; commits
3e58841..e129a97). Re-review: no new breakage; one nit (a 122-character line in the task-3 file) and one
observation (`task-3-rulings.md:44–45` still gives the wrong fork reason; the correction is in this ledger and the
run notes) — both non-blocking.
Task 3: complete (commits 70be093..e129a97, review clean)

Final whole-branch review (Opus) dispatched over `7c250c1..e129a97` with this ledger's deferred minors and parked
lines to triage.

Final review back (01:57 CDT; `final-review.md`): "With fixes". It reproduced all four stored scans from the caches,
checked the melonDS scan's shape by script, ran both suites (656) and the touched tests with `-W error`, and probed
the real `2.0.1` tree in memory. Two Importants, ten minors, no ledger item must be fixed before merge. Rulings:
- Final I-1: Ruling: fixed in the wave — discovery follows `app:fragment` as well as `android:fragment` (AndroidX's
  documented form; melonDS `2.0.1` uses it at `pref_input.xml:25`); a fragment that names no screen is allowed only
  where its element includes a screen (as now) or stores its own key, and then that fragment is read as a code
  file for the default preferences file (its literal getter/setter calls join `_code_keys`); on `2.0.1` that is
  `SoftInputBehaviourPreferencesFragment.kt`'s one getter and one setter of `soft_input_behaviour`, which the
  research named and the plan dropped without a decision; three made-up-tree tests — Review Focus 2: the probe
  showed General's and five other screens' keys going Gone or Changed with no scanner problem — cost if wrong:
  the guard may fire on `2.0.1` (the reviewer checked both calls are readable: unlikely); then fixed on the real
  shape.
- Final I-2: Ruling: fixed in the wave — the `beside_rom` branch body is pinned: the stripped line after `if
  (rom.parentTreeUri != null) {` must be `getRomParentDirectory(rom)`, and `uriHandler.getUriTreeDocument(rom.parentTreeUri)`
  is a required token; one test edits the branch body — Review Focus 4's own words — cost if wrong: none at
  `2.0.1` (the reviewer read `:386` and `:423`).
- Final M-2, M-3, M-4: Ruling: pulled into the wave — `sram_dir` checked for `app:type="directory"` and
  `app:persistPermissions="true"` as `rom_search_dirs` is; the three `getStringSet` lines behind `at: none`
  pinned; an `applicationIdSuffix` inside the `gitHub`, `prod` or `release` blocks refused (the research asked for
  that token, research.md:489); the `_LIBRARY` comment corrected (the class is vendored under `masterswitch/`) —
  each a `find` or a line in files already read — cost if wrong: guards that fire on a later release, their purpose.
- Final M-1: Ruling: deferred to the hardening pass before melonDS's next accept — pinning which preferences file
  each code class is wired to needs three DI files the scanner doesn't read (`RAModule.kt`, `MelonModule.kt`,
  `MigrationModule.kt`), a change to the planned read list, which is a design-level decision for the user —
  cost if wrong: a class moved onto its own preferences file (a secrets file, say) would keep the stale file
  name until the next accept's review.
- Final M-5, M-6, M-7: Ruling: fixed in the wave — Docs first: the `preferences` format sentence lists `float`
  and attaches the element clause to SharedPreferences only (DataStore has no elements); the DSi `holds` sentence
  names the sizes; "eight hotkey actions" — cost if wrong: none.
- Final M-8, M-9: Ruling: fixed in the wave — the task-3 file's "the mapping notes" becomes "recorded here for the
  mapping's routes" (the mapping holds `reviewed` and `settings: {}`; the plan's Global Constraints and Task 3
  disagree, Task 3 was followed); the task-1 and task-2 files' Status and Open sections closed with the commits
  that closed them — the user's rule: a task file's end state matches reality — cost if wrong: none.
- Final M-10: Ruling: fixed in the wave — spec.md feature 13's places clause gains "and the files each BIOS folder
  must hold": spec first (project CLAUDE.md), and the clause is summary-level (memory `spec-doc-shape`) — cost if
  wrong: a clause the user may cut.
- Ledger ride-alongs: Ruling: pulled into the wave — the `holds` duplicate message names each doubled file once;
  cpp.py's docstring says the scanners that use it; a custom-class error names the screen file as well as the
  class's `.kt` (Review Focus 1's wording) — cost if wrong: none.
- Records: Ruling: the wave adds a "Run outcome" section to `plans/2026-10-15-melonds-scanner.md` on the branch
  (the PPSSPP run's precedent) listing every correction the run found, so the task files' ruling IDs resolve; and
  `tasks/2026-10-15-melonds-scanner.md` (the plan's own task file, Status Blocked) gets Status "Done" with a Progress
  entry pointing at the run notes, since the run is complete and only the merge remains — cost if wrong: a
  section the user may prefer elsewhere.
- Final "Declined to judge" lines: Ruling: none blocks; two go to the run notes for the user — reap has no rule yet
  for telling several folder grants apart when none has a marker (melonDS has three: `roms`, `saves`, `bios_ds`;
  feature 14 and the BIOS placement spec), and `in_roms` holds only for a ROM melonDS has scanned into its cache
  (the docs say so) — cost if wrong: none.
Fix wave (fresh Opus) dispatched at `e129a97` with `final-wave-brief.md`.
- Wave NEEDS_CONTEXT (I-1 rule b): Ruling: option A — a fragment that names no screen counts as its key's editor
  only if its text holds at least one getter/setter call (`_CALL`); a keyed element whose fragment names no screen
  and makes no call is still the "names no R.xml screen" scanner problem. As I worded (b), a master switch
  (`enable_rewind`, bool) with its include removed would have been read as an editor with no calls and `pref_rewind`
  would drop silently, failing the existing master-switch test — the very loss I-1 stops. On `2.0.1`,
  `RewindPreferencesFragment.kt` has no call and `SoftInputBehaviourPreferencesFragment.kt` has two — cost if
  wrong: a future editor fragment that edits its key through a helper with no call in its own text fails loud,
  not silently.
Fix wave done (02:19 CDT): `2cc90d9` (the scanner: I-1 with ruling A, I-2, M-2, M-3, M-4, the Review Focus 1 wording,
the two cosmetics; 7 tests) and `422cdd6` (spec feature 13's clause; the three doc wordings; the two record fixes;
"Run outcome" in the plan; the plan's task file Done; the wave's task file); 663 passed, 1 skipped on both Pythons;
the offline `2.0.1` scan is byte-identical to the stored scan (13664 bytes) and `--reviewed` reproduces it; no
line-number assertion shifted. Implementer concerns: under A, a master switch that loses its include while its
fragment gains an unrelated getter would be read as an editor (no case at `2.0.1`) — ledgered as a deferred minor;
the plan task file's last Open item reworded to "merge waits on the user" (beyond the brief; true); the plan's
pre-existing `/Users/…` path at :2493 and two `## Open / blocked` headings in the plan task file, pre-existing.
- Wave: minor (deferred): a master switch whose include is removed while its fragment holds an unrelated
  getter/setter call is read as an editor, not a scanner problem (ruling A's edge).
Scoped re-review (Opus) dispatched over `e129a97..422cdd6`.
Fix wave re-review (02:28 CDT): all sixteen items ADDRESSED, no new Critical/Important breakage; the re-reviewer ran
the scanner offline on the real `2.0.1` clone (14 screens, 1 editor fragment, 60 keys, 7 places, byte-identical
13664 bytes) and checked each new token against the real files. Residuals, parked (no second wave):
- Wave residual 1: melonds.py:13–15 and :225–230 say a keyed storing element's fragment that makes a call "is that
  key's editor", while the code considers an editor only when the element includes no screen (:250) — Ruling:
  parked; the code's order is the safer one (an include is read first; a master switch that keeps its include and
  whose fragment also makes calls would skip the fragment, with no case at `2.0.1`); the docstring is a two-line
  record fix for the user or the next commit — cost if wrong: a docstring that overstates by one case.
- Wave residual 2: plans/2026-10-15-melonds-scanner.md:138 says "Every correction is listed", but Task 2's fix-round
  line leaves out the `usernameKey` assertion and "Not corrected" names only pre-flight M-4, not final M-1 (deferred)
  — Ruling: parked; two phrases in a plan document, for the user — cost if wrong: none.
- Out of scope, for the user: tasks/2026-10-15-melonds-scanner.md:112 (the Handoff, committed on `main` before this
  run) holds a `/private/tmp/claude-501/…` scratch path, and its plan line pointers (:101–102) are 40 lines off since
  the Run outcome section; the editor fragment's preferences file is assumed default (same class as final M-1).
Final review: complete (commits 7c250c1..422cdd6; 2 residuals parked). Suite re-run by the controller at `422cdd6`:
663 passed, 1 skipped on 3.13 and 3.11. `main` still at `7c250c1`.
