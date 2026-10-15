# Run the ES-DE scanner plan

## Status: Done
Started: 2026-10-14 23:02 CDT · Updated: 2026-10-15 09:04 CDT
Merged into `main` as `f243cb4` (the user: "commit then merge"); suite on `main` 532 passed, 2 skipped on 3.13 and 3.11. The
worktree `.claude/worktrees/esde-scanner` and branch `esde-scanner` remain; removing them is a separate yes.

## Goal

Run `plans/2026-10-14-esde-scanner.md` as its header and the Handoff in `tasks/2026-10-14-esde-scanner.md`
say: superpowers:subagent-driven-development, branch `esde-scanner` from `main` (`a8ba628`) in a worktree under
`.claude/worktrees/`, one fresh Opus subagent per task and per review, a read-only Opus pre-flight that applies
Tasks 1–2 verbatim in a scratch copy before Task 1. Three tasks: the schema at `format` 2 with RetroArch
re-accepted; ES-DE's scanner; ES-DE's stored scan (Tasks 1 and 3 need the network). Merging needs the user's
word. Before the worktree is removed, copy its uncommitted `tasks/` and `plans/` files to the main checkout,
then ask.

## Decisions

- **Every subagent on Opus** (memory `subagent-models`). Implementers commit on the branch under the user's
  standing words quoted in the plan's Global Constraints.
- **The branch starts before the Handoff's uncommitted files are committed.** The Handoff asks the user to
  commit seven files on `main` first (the plan, the design view, the research, the pre-flight, impl-05's run
  record and notes, the esde-scanner task file). They are still uncommitted at 23:02 and the user is not in the
  session; committing them myself has no authorizing words. So the branch is cut from `a8ba628` without them, and
  subagents read the plan and its briefs from the main checkout by absolute path. Cost if wrong: the merge
  carries nothing extra as long as the branch commits no file with the same name as an untracked file on
  `main`; the Task 3 implementer's own task file has a new name.

## Progress

- 2026-10-14 23:02 CDT: read the Handoff, `docs/spec.md` (Terms), `docs/architecture.md`, `docs/topics/scanning.md`, the
  plan's header, Global Constraints and Review Focus, the design view, the pre-flight record. Baseline on `main`
  `a8ba628`: 490 passed, 2 skipped (3.13).
- ~2026-10-14 23:05 CDT (times marked ~ are reconstructed; I wrote them from memory and corrected them against the shell at 23:45): worktree `.claude/worktrees/esde-scanner` created with EnterWorktree from `a8ba628`; its branch
  renamed from the tool's `worktree-esde-scanner` to `esde-scanner` (the Handoff's name). Baseline in the worktree:
  490 passed, 2 skipped on 3.13 and 3.11. SDD workspace under the worktree's
  `.superpowers/sdd/2026-10-14-esde-scanner/` (ledger, briefs, reports, review packages; ignored), made by hand
  because the worktree guard refuses the skill's bash scripts and `awk`; the briefs are the plan's Task sections
  cut by line range (111–772, 773–1814, 1815–1940). This file lives in the worktree's `tasks/` (the Edit tool
  refuses the main checkout from a worktree session) and is copied back before the worktree goes.
- ~2026-10-14 23:10 CDT: checked that the earlier pre-flight's fixes are in the plan: the two regexes (plan 1418–1419), the
  SyntaxError catches, the `settingsSkipSaving.cbegin()` token, the `USE_OPENGLES` comment, the two stale format
  tests flipped, writing.md's `saved: false` paragraph, 9 new Task 1 tests and 28 Task 2 tests. Conflict-scan table
  in the ledger. Read-only pre-flight subagent (Opus) dispatched: Tasks 1–2 verbatim in a scratch copy, both
  Pythons, the real scan offline on the existing v3.5.0 clone, Task 3's comparisons; report to the workspace's
  `preflight.md`.
- ~2026-10-14 23:25 CDT: pre-flight back (workspace `preflight.md`). Tasks 1–2 apply cleanly; the real v3.5.0 scan, run offline
  through the real CLI, matches Task 3 exactly (204 keys, 6 places, 195 systems; accept; `--reviewed` reproduces;
  the comparisons give 12 / 4 and 49 of 49). Two Importants, both plan-text defects in Task 1 (the flipped format
  test kept its `match="format 2…"`; `tests/test_scan_cli.py` missing from the Files list and the `git add`), six
  minors; rulings in the ledger (two Task 2 code fixes: unlabelled non-PLACEHOLDER commands become a ScanError;
  `saveMap` must also consult the skip list). Task 1 dispatched with its rulings.
- ~2026-10-14 23:38 CDT (commit 23:32, review ~3 min): Task 1 done and reviewed clean: `70bc363`, 499 passed, 2 skipped on both
  Pythons; RetroArch re-accepted at v1.22.2 with exactly the two expected lines changed. Seven minors deferred to
  the ledger (two doc wordings go to Task 3's docs step; devices.md check 15's fallback too). Task 2 dispatched
  with the pre-flight's two code rulings.
- ~2026-10-14 23:44 CDT (commits 23:41 and 23:43): Task 2 implemented: `107e5b2` (the scanner, 29 tests) and `013b054` (the
  saveMap guard's test, added before review because my pinned count had left it out); 529 passed, 2 skipped on
  both Pythons. Review running.
- 2026-10-14 23:55 CDT: Task 2 reviewed: two Importants in the brief's own code, both ruled fixed (a find rule with no
  Android package stored empty packages silently; the ROMs folder's default location wasn't checked against
  `ANDROID.md`); fix `c2fc67f` (32 ES-DE tests, 531 passed, 2 skipped both Pythons), re-review clean. The
  implementer confirmed in the local v3.5.0 clone that neither new guard fires on the real source. Task 2
  complete; Task 3 (the real scan, network) dispatched with four small doc fixes carried from the reviews.
- 2026-10-15 08:05 CDT: Task 3 done: `8f788dd`. ES-DE v3.5.0 (`50e4b60`) scanned from GitLab: 204 keys in 6 places, 195 systems,
  exactly as the plan expected; accepted; `--reviewed` reproduces it, a second scan says No change, RetroArch's
  format-2 file still reproduces. The earlier project's 211 keys: 12 only there (11 compiled out on Android, one
  commented out), 4 only in the scan (added in v3.5.0), no type differences; all 49 copy-library folders are ES-DE
  system names. 531 passed, 2 skipped on both Pythons. The implementer's agent ran for about eight hours overnight
  (its run time, not the scan's); its concerns are doc gaps outside the task (writing.md's marker fallback for
  grant-kept places; spec.md's Status naming only RetroArch). Review dispatched.
- 2026-10-15 08:17 CDT: Task 3 reviewed: one Important (scanning.md said every command names an emulator and has
  packages; six stored commands have only a label). I ruled the implementer's two doc concerns and the task files'
  citations of the ignored brief path into the same round. Fix `3a4ed2e`, re-review clean. Task 3 complete. Final
  whole-branch review (Opus) dispatched over `a8ba628..3a4ed2e` with the ledger's deferred minors to triage.
- 2026-10-15 08:33 CDT: final review back: "ready with fixes". It re-ran both scanners offline over the cached blobs (both
  reproduce), checked the stored facts against the v3.5.0 source by script (the 26 never-saved keys are exactly
  `settingsSkipSaving`; the 11 missing keys exactly the non-Android branches; check 10's sentence holds for 434 of
  434 commands). Two Importants: the gamelist writer token also matches `root.prepend_child`, a move ES-DE's own
  comments announce; writing.md doesn't say how two grant-kept places of one app are told apart. Ruled: fix the
  token with a test; one sentence on marker matching in writing.md (the existing evidence rule, no new policy);
  stale grants after a re-pick left open for impl-09. Three doc minors and two task-file items join the one fix
  wave; every other deferred minor stays deferred. Fix wave dispatched (fresh Opus).
- 2026-10-15 08:44 CDT: fix wave `09dabb0` (the token with a test, 33 ES-DE tests; the writing.md sentence; the terms, format
  list and spec wording; the two task files), re-review clean. Suite re-run by me at the head: 532 passed, 2
  skipped on 3.13 and 3.11. The plan in the main checkout got a "Run outcome" section before Task 1 listing every
  correction the run found; its code blocks are left as written, with the committed code named as the reference.
  This file copied to the main checkout's `tasks/`. The SDD workspace (ledger, briefs, reports, review packages,
  `preflight.md`, `final-fix-report.md`) stays in the worktree until the merge; its rulings and deferred minors
  are copied below.

- 2026-10-15 09:04 CDT: the user: "commit then merge". Left the worktree (kept); on `main`, `merge-tree` showed no conflicts;
  committed the nine notes files (Handoff step 4's seven, this file, the edited esde-scanner task file) as `5febb1b`;
  merged `esde-scanner` with `--no-ff` as `f243cb4`; suite on `main` 532 passed, 2 skipped on both Pythons. This
  status update is uncommitted. The SDD workspace (ignored) is still in the worktree; its rulings and deferred
  minors are below, so it can go with the worktree.

## Open / blocked

- The worktree and the branch remain until the user says to remove them. The worktree holds nothing
  uncommitted; the ignored SDD workspace is summarised below.
- Settled 2026-10-15 09:29 CDT, the user: "the volume ids are fine". devices.md's two result rows keep the real SD-card
  volume IDs (`75D7-DC5F`, `6AA3-1574`); a volume ID is not a serial under check 1.
- For impl-09 (the ES-DE route): what reap does with a stale grant after a re-pick; whether one folder may serve
  both picks (marker matching assumes two folders); whether both markers exist when reap reads the pick back;
  `LegacyGamelistFileLocation`'s second gamelist location.
- Next, per the Handoff: PPSSPP's and melonDS's scanners, one plan each (the schema stays unstable until both
  reproduce; a `format` bump re-accepts RetroArch and ES-DE), then impl-06 and impl-07. Parked from earlier:
  `accept --reviewed`, the ten `SETTING_PATH` keys, the copy-library dependency.

## Rulings (copied from the SDD ledger, in order)

- Setup: Ruling: the branch is cut before the Handoff's seven uncommitted files on `main` are committed — the user is not in the session and no words authorize me to commit them; subagents read the plan and briefs by absolute path — cost if wrong: nothing extra in the merge unless the branch commits a file with the name of an untracked file on `main` (none planned).
- Setup: Ruling: the SDD workspace and briefs were made by hand (mkdir, sed by line range) because the worktree guard refuses `bash <script>` and `awk` — cost if wrong: a brief cut one line off; checked first and last lines of each.
- Pre-flight I-A: Ruling: Task 1 Step 1 also changes `match="format 2.*accept"` to `match="format 1.*accept"` in `test_another_format_version_is_refused` — the message reads "format 1, not 2; accept…" — cost if wrong: none.
- Pre-flight I-B: Ruling: `tests/test_scan_cli.py` joins Task 1's Files and its Step 11 `git add` — a committed branch would otherwise fail one test — cost if wrong: none.
- Pre-flight M-a: Ruling: Step 7 replaces the "Moved privately" bullet through "folders reap knows about:" (the new text carries that sentence) — cost if wrong: a duplicated sentence.
- Pre-flight M-b: Ruling: Step 6 item 12's "### Systems" section goes at the end of "Places", before "### `<app>.yaml`: the mapping"; item 13's system line goes right after the place line — cost if wrong: a section order.
- Pre-flight M-c (earlier M3; the ledger's table wrongly said it landed — plan 1729 is a docstring): Ruling: fixed in Task 2 — `_systems` skips only a command whose text starts with `PLACEHOLDER`; any other unlabelled command is a ScanError naming the system; one made-up-tree test added (Step 4 becomes 29 passed, Step 6 Task 1's count + 29) — scanning.md: a scanner doesn't guess; a silent drop is the failure Review Focus 2 guards — cost if wrong: one test and a guard that never fires at v3.5.0.
- Pre-flight M-d (earlier M5): Ruling: fixed in Task 2 — `settingsSkipSaving.cbegin()` is also required inside `saveMap`'s body (25 of 26 never-saved keys are bool/int, saved there), and the made-up tree's `saveMap` gets the skip check — cost if wrong: none.
- Pre-flight M-e: Ruling: fixed in Task 1 — scanning.md's two "per core, folder or game" phrases gain "or system"; architecture.md:175 "every key and place" becomes "every key, place and system" — Docs first — cost if wrong: none.
- Setup: Ruling: each implementer writes its own task file `tasks/2026-10-14-esde-scanner-task-<N>-<slug>.md` in the worktree and commits it with its task, as impl-05's did (memory `tasks-plans-committed`) — cost if wrong: one extra file per commit.
- Task 1: minor (deferred): scanning.md:70's type table says `enum` is "one of `values`" while :75 allows `values_from` — Ruling: fixed in Task 3's docs step (one line in a file Task 3 edits).
- Task 1: minor (deferred): scanning.md:175's bold label "Files per core, folder or game." lacks system — Ruling: fixed in Task 3's docs step.
- Task 2: Ruling on the implementer's concern that the saveMap guard had no committed test: the implementer is resumed before review to add `test_a_save_map_without_the_skip_check_is_a_scanner_problem` (30 tests, 529) — a guard without a made-up-tree test breaks the plan's "every token the scanner relies on" pattern, and the gap was the controller's (it pinned the counts) — cost if wrong: one test.
- Task 2: Ruling (plan-mandated vs spec): both Importants are fixed in round 1 — scanning.md's rule that a scanner problem is never a silent change, and Review Focus 2's "not a system stored with no packages", outrank the brief's code. (1) `_systems` raises when a command's emulator rule has no `androidpackage` entry, naming system, command and FIND_RULES, after the implementer confirms against the local v3.5.0 clone (read-only) that every rule named by a command has one; (2) `_ROMS_PHRASES` gains the doc's location sentence ("located in the root of you device's internal storage", typo kept), after confirming it is verbatim in the clone's ANDROID.md. One test each (32 tests, 531) — cost if wrong: a guard too strict surfaces in Task 3's real scan as a scanner problem and is fixed there in the same commit as the accept.
- Task 2: minor (deferred): scanning.md:233 "every system it launches" vs placeholder-only systems stored with no commands — Ruling: Task 3's docs step rewords to "every system it lists".
- Task 3: Ruling: three Minors join fix round 1 as Docs-first matters that the final review would otherwise send back as a fix wave — writing.md "Where a place is now" gains the marker fallback for a `kept: grant` place (devices.md:129 states it); spec.md:8–10's Status says ES-DE's scanner and stored scan are built; the two committed task files cite the plan's Task section instead of the ignored `.superpowers/sdd/…` brief path — cost if wrong: a slightly longer round.
- Final I1: Ruling: fixed in the wave — the gamelist writer token becomes `doc.prepend_child("alternativeEmulator")` (both writer sites hold it at v3.5.0; `root.prepend_child` would silently pass while ES-DE's own comments announce that move), with one made-up-tree test (33 tests, 532) — cost if wrong: none.
- Final I2: Ruling: writing.md's `kept: grant` bullet gains one sentence: where an app holds more than one grant, reap tells which is which by the place's marker inside the granted folder (this follows the existing rule that the marker is the evidence of where a place is; it adds no new policy). What happens to a stale grant after a re-pick is NOT decided here: recorded as an open item for the ES-DE route (impl-09) in the Task 3 task file, and surfaced to the user — cost if wrong: one sentence to revise.
- Final M1–M3: Ruling: fixed in the wave — "the system's grant table" → "Android's grant table" in scanning.md and writing.md, with `system's grant` added to DROPPED in tests/test_docs_terms.py; writing.md:298's format list names `es_settings_xml` and `es_gamelist_xml`; spec.md's Term "Stored scan" and feature 13's "records" list mention systems — Docs first — cost if wrong: none.

## Deferred minors and parked items (copied verbatim from the SDD ledger)

- Pre-flight M-f: minor (deferred): `_ARITHMETIC` lets `()` through so `_default("int", "() * 3")` returns "()" and `(1)(2)` raises TypeError past `_run_scanner`; not in v3.5.0.
- Task 1: minor (deferred): compare.py:116 treats systems null and {} alike ("No change" between them; --reviewed catches it; no scanner returns {}).
- Task 1: minor (deferred): appdata.py:300 accepts `values_from: systems` on a key whose file place isn't `scope: system`.
- Task 1: minor (deferred): unused `system_item` import in tests/test_appdata.py:30 (brief-mandated).
- Task 1: minor (deferred): no compare test shows a changed `saved` or `values_from` landing in Changed (compare.py:73).
- Task 1: minor (deferred): devices.md:129 check 15's fallback covers only "moved privately" while writing.md:164 reads grant-kept picks through it — Task 3 Step 5 rewrites check 15's "what reap does" cell; the Task 3 implementer is told to make the fallback mention `kept: grant`.
- Task 2: minor (deferred, from implementer): the saveMap body search (`void saveMap(` to the next brace at the signature's indentation) would run on into saveFile if a reformat moved the brace; `_method` shares the weakness.
- Task 2: minor (deferred): `_skip_list` drops an entry on the `};` line and never reads the opening line's text (esde.py:209–217); real list has `};` alone.
- Task 2: minor (deferred): `_strip_comment` handles only `//`; a `/* */` block in setDefaults reads as live keys (esde.py:141–149).
- Task 2: minor (deferred): a second end-of-function rule beside `_method` (esde.py:308–312 vs 130–138); `_SAVE_TOKENS` checked only in saveFile's body, so a changed bool/int/float writer in saveMap passes.
- Task 2: minor (deferred): `_default` docstring overstates; `::` expressions give None; a float `1.0f` stored "1.0" where pugixml writes "1" (esde.py:222–238; no mFloatMap entries known at v3.5.0).
- Task 2: minor (deferred, from re-review): `rules.get(emulator, ())` at esde.py:416 is unreachable after the guard at 409–410; esde.py:75 is 163 characters.
- Task 3: minor (deferred, plan-mandated, for the user): devices.md:146–147 carry the real SD-card volume IDs `75D7-DC5F` and `6AA3-1574` from the brief; check 1 asks for records "without serials" and settings.md:136 uses a placeholder volume. Whether a volume ID counts is the user's call.
- Task 3: minor (deferred, plan-mandated): devices.md:129 check 15's cell opens with the normal path in the "if it fails" column.
- Task 3: minor (deferred, from implementer, for the final wave): tasks/2026-10-14-esde-scanner-task-1-format-2.md:14 still cites its ignored brief path (the ruling named only Tasks 2 and 3).
- Task 3: note for the user: the committed task files cite `plans/2026-10-14-esde-scanner.md`, which is uncommitted on `main` (Handoff step 4); the citations resolve once the user commits it.
- Task 3: minor (deferred, from re-review): tasks/2026-10-14-esde-scanner-task-2-scanner.md:4 Updated stamp stale (23:52) after its :13 edit in 3a4ed2e; scanning.md:238 "An app that launches nothing has `systems: null`" vs :46's "`null` for other apps" (RetroArch launches content); :234–235 "the first being its default" for systems with no commands.
- Final M4–M9: minor (deferred): a labelled command with neither `%EMULATOR_` nor `%ANDROIDAPP%` is stored label-only silently (esde.py:404–416); a duplicate `<emulator name>` silently replaces packages (:363–375); a duplicate command label surfaces as "scanner built a value outside the schema" without the file (appdata.py:249 via cli.py:108); scanning.md:181's "which is also its folder" is unguarded; a settings-root move passes if the new node is named `doc` (esde.py:306–307); `is_secret` lacks `Token`; no test for `#ifdef`/`#ifndef`/nesting; `Command` doesn't refuse packages or core without an emulator; scanning.md:46 "core file" is the file stem; scanning.md:139's "`own` unless … per system" vs gamelist.xml.
- Final: minor (deferred, for impl-09): marker matching of grants assumes ES-DE's data and ROM folders are different folders; ANDROID.md doesn't say one folder can't serve both.
