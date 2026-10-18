# Backlog sweep: leftovers from old task files

## Status: Done
Started: 2026-10-17 22:33 CDT · Updated: 2026-10-17 23:02 CDT
79 task files read; 307 leftover items classified: 192 open (appended to `tasks/backlog.md` as 45 lines), 75 done,
35 obsolete, 5 unclear. Nothing committed.

## Goal

Every run parked its leftovers in its own task file ("Open / blocked", "Parked", "Deferred", "Handoff", "Later", ...),
and nothing re-reads those. Read every file in the main checkout's `tasks/` (except `backlog.md` and
`2026-10-16-impl-07-settings.md`, already swept), decide each leftover's state against the current code and docs on
`main` (233a311), append the open ones to `tasks/backlog.md`, and record the done, obsolete and unclear ones here with
evidence.

## Decisions

### How items were classified

- **Code and docs checked on `main` (233a311);** where impl-07 (this worktree, unmerged) already does an item, it
  counts as done, citing the worktree's file. Paths below are the main checkout's unless they say "worktree".
- **An item counts once.** Where one item recurs across files (`accept --reviewed` is in six), it is one item and
  its backlog line cites the sources. A file's own "resolved since" or "fixed in this round" lines aren't items.
- **"Done" includes "tracked":** an item whose whole point was not to be forgotten, and which a topic doc, the spec,
  `devices.md` or a named plan now holds, is done, with the place that holds it cited. Items the docs state only in
  general but whose run added a detail the docs lack stay open (the route notes, the BIOS "in use" condition).
- **Device checks:** the ones `devices.md` still lists as open are open and go in one backlog line by check number;
  device checks no doc holds get their own lines.
- **Record nits are obsolete:** wording, counts and citations inside old task files and plan copies. The user's
  rules: task files are timestamped records, true at the time (`tasks/2026-10-12-docs-topics-folder.md`, Decisions);
  plan documents are plans, and only `docs/` must reflect current state (`tasks/2026-10-15-ppsspp-scanner-run.md`,
  the user's decision 6).
- **Accepted rulings aren't items** ("no change; cost if wrong: …"), unless the ruling deferred the work to a later
  plan; then the item is that later plan's, and whether it got done.
- **Grouping in the backlog:** a run's minors of the same kind in the same code share one line, with the count in
  the line, as impl-07's reviewers' lines already do. 192 open items make 45 lines: 16 waiting on the user, 12 on a
  named plan, 17 for anyone.
- **Scanner-hardening minors were checked by finding the named code still there** (the function, pattern or line),
  not each one re-probed; the scanners' code in those spots is unchanged since the run that deferred them, apart
  from the sweep's `Tree` refactor.

### Done (75), with evidence

- `2026-10-12-device-checks.md`: check 6 not run: `devices.md` Results, check 6 rows (Nova 2026-10-13, Thor
  2026-10-14). Re-run checks 2–7 on a newer Android or app build: tracked, `devices.md:10-11`.
- `2026-10-12-device-nomenclature.md`: the check-1 recording proposal: settled in the file's own Decisions;
  `devices.md` "Recorded properties"; profiles match on `model`.
- `2026-10-12-impl-01-run.md`: doctor's network checks (deferred to impl-02): `commands/doctor.py:66`
  `network_checks`. `.APK` matching on Linux (deferred to impl-02): `install/wanted.py:75` `suffix.lower()`.
- `2026-10-13-app-configuration.md`:
  - impl-07 must not validate the ten `SETTING_PATH` keys as paths: worktree `src/reap/appdata.py:1116`,
    `check_raw_value` takes any scalar for a `path` key (where the type corrections live stays open);
  - the gate items (automation, app imports): tracked, `plans/2026-10-13-app-configuration.md` phase 4 and impl-10
    (:465);
  - impl-09's `global_core_options` note: `scanning.md:108`, `:265`, the core-options places' `when: key` on
    `global_core_options`;
  - the open checks it listed for ES-DE's `SDCARD`/`EXTERNAL` and dumpsys picker grants: `devices.md` check 10's last
    cell; check 15's Results rows;
  - ARMSX's first-run roots, the both-volume apps, NetherSX2, the `?` cells: tracked, `spec.md:9-12` ("the other
    apps' scanners ... are not built yet").
- `2026-10-13-impl-03-followup.md`: a broken `packs/` or `signers/` cache: `ac890d7`, `248b86b`; `install.md:228`.
- `2026-10-13-impl-03-run.md`: removing the worktree and branch: not in `git worktree list`.
- impl-03 task files (stale open items `impl-03-run` already called resolved): the unreadable index's routing,
  `retroarch.md:49-50` and `architecture.md:141`; the IndexCache failure-branch test,
  `tests/test_core_index.py:49`; ApkCache's raw OSErrors, `47d6b11` (`CacheError`); "update available" with no
  reason, `retroarch.md:121-122`; the unreadable install time, `retroarch.md:127-128`; build and CRC in the record,
  `retroarch.md:118-119`; cores "not attempted" in install.md, F-1 `a15f09f`.
- `2026-10-13-impl-04-run.md`: `architecture.md`'s settings step "after cores": now `architecture.md:25`, "settings,
  before the import".
- `2026-10-14-esde-preflight.md`: C1, I1, I2, M1, M3–M6: ruled into the plan (`2026-10-14-esde-scanner-run.md`
  rulings) and in the code and docs: `scanning.md:499` ("unless something is Broken"), `writing.md:101-104`
  (`saved: false`), `esde.py:140`, `:180` (SyntaxError), `:251` (the skip check in `saveMap`). The network steps:
  run in the ES-DE plan's Tasks 1 and 3.
- `2026-10-14-esde-research.md`: Q1 (the data-folder pick: any folder, `at_volume_root` gone,
  `2026-10-14-esde-scanner.md` 20:53); Q2 (`org.es_de.frontend`, its Decisions); Q7 (`UIMode_passkey` secret,
  `esde.py:96-98`); Q8 (no name-based `path` typing, Decisions); Q9 (never-saved keys kept as `saved: false`).
- `2026-10-14-esde-scanner-run.md`: the worktree and branch: removed 2026-10-15 23:25
  (`2026-10-15-pack-single-file.md`); "the first being its default" for systems with no commands: gone from
  `scanning.md`.
- `2026-10-14-esde-scanner-task-3-stored-scan.md`: the plan's citation, uncommitted then: committed in `5febb1b`.
- `2026-10-14-impl-05-task-1-appdata.md`: `accept` a dead end after a refused stored scan: `scan/cli.py:157-161`.
- `2026-10-14-impl-05-run.md`:
  - M8, `data_dir` unused: worktree `appdata.py:683`, `:1206`; `tests/test_appdata.py:420`;
  - M10, a moved tag scans the cached commit: `scan/gitcache.py:55-76` keys the cache on the commit;
    `scan/cli.py:139-140`;
  - T1, leftover names (`setting` holding a Key): the final fix wave's M5;
  - T1, a misspelt `route:` drops the setting: worktree `appdata.py:456`, the route vocabulary;
  - T2, tests assume git ≥ 2.45 and nothing records it (also the run's "Recorded" line): `scanning.md` "Running it"
    states the 2.45 floor (the scanner-sweep's final wave, D2);
  - T4, nothing validates a mapping's file routes: impl-07's `check_mapping` (worktree; design decision 13);
  - T5, "stored list" in a test name: no `stored_list` left in `tests/`;
  - T6, the plan copy's counts: `plans/2026-10-13-impl-05-app-scan.md:31`, its Run outcome;
  - declined, GitLab untested: ES-DE's scanner reads GitLab;
  - declined, `load_stored`'s re-dump cost: impl-07's `Apps` loads each stored scan once per run (worktree
    `appdata.py:1206`).
- `2026-10-15-armsx-catalog.md`: pack ids said to come from v7.19.0: `defaults.md:13-14` now names `v8.0.1`, checked
  2026-10-15.
- `2026-10-15-melonds-research.md`: the 13 questions: answered, `2026-10-15-melonds-scanner.md` 23:40. dumpsys for
  melonDS's grants: check 15's Results show dumpsys lists each app's persisted grants under its uid. WatermelonDS's
  approximate key count: its stored scan has exactly 129 (`dc82a05`).
- `2026-10-15-melonds-scanner.md`: melonDS's binds file and per-ROM config: tracked by its `BEYOND` lines
  (`scanning.md:412`; `melonds.py` docstring).
- `2026-10-15-melonds-scanner-task-3-stored-scan.md`: melonDS's routes as later work: tracked, `spec.md:9-12`.
- `2026-10-15-pack-single-file.md`: ARMSX1–3 missing from `defaults.yaml`: armsx-catalog, `3f10a07`. Removing the
  worktree: removed 2026-10-15 23:25.
- `2026-10-15-pack-single-file-impl.md`: scanning.md's WatermelonDS row: `scanning.md:469`.
- `2026-10-15-ppsspp-research.md`: the 10 questions: `2026-10-15-ppsspp-scanner.md` 10:57. dumpsys for PPSSPP's
  grant: check 15 as above.
- `2026-10-15-ppsspp-scanner.md`: the two judgment calls (server lists `string`, `version` from the README): kept,
  the user's decision (`2026-10-15-ppsspp-scanner-run.md` Open).
- `2026-10-15-ppsspp-scanner-run.md`: the user's decisions 1, 2, 4, 5 and 6: format 4, `a77b49b`.
- `2026-10-15-ppsspp-scanner-task-2-scanner.md`: the table-line check and the touch defaults, to confirm on the real
  scan: Task 3's real scan raised no scanner problem; format 4 settled the defaults.
- `2026-10-15-ppsspp-scanner-task-3-stored-scan.md`: the `PSP` folder-name rule for impl-07: done as the mapping's
  `data_folder.refuse` (worktree; its case question is already a backlog line); the Portrait defaults: format 4.
- `2026-10-16-impl-07-design.md`: the rest of "Not in this plan": tracked by plan name and docs (`spec.md` Status
  for features 12–14, `architecture.md:216`, `scanning.md:371` for core scans, the existing `checked_on` backlog
  line).
- `2026-10-16-scanner-sweep-run.md`: committing the run file and the rc3 measurement: `233a311`. The rc3 triage:
  tracked, `plans/2026-10-17-watermelonds-rc3.md`. The re-accept decision: option (c), `dc82a05`.
- `2026-10-16-watermelonds-research.md`: the 11 questions: the user's "your recommendations for all of them are
  fine" (`2026-10-16-watermelonds-scanner.md` 10:01).
- `2026-10-16-watermelonds-scanner.md`: the release receiver as a code file: scanner-sweep Task 3 (`c691315`),
  stored at `dc82a05`. Coverage of the other pack apps over time: tracked, `spec.md` Status. The merge: `eb781b9`.
- `2026-10-12-impl-02-run.md`: the merge (`5d1383a`); the commit prompts (the user removed the ask rules,
  2026-10-13 08:09); Dolphin's 403 (browser headers, `23cc71b`, `net.py:20`); the 3.11 test (`375d2e7`);
  `obtainium.install` (`c8491b5`); impl-03's `failure("retroarch")` (`cores/step.py:53`); the Content-Length check
  and partial-file cleanup for cores (`cores/fetch.py:41`, `:64`); the plans' `obtainium: {install: false}` (impl-03
  and impl-04 ran); M8, a full disk's traceback (the cache folders raise `CacheError` since impl-03's follow-ups, a
  disk full mid-download is a `NetError`, and `state.save`'s OSError was set aside by impl-03's final review, its
  declined item 8); the hold carried to the extra that replaces an app (`install/step.py:49`, `:73-74`).

### Obsolete (35), with what superseded each

- `2026-10-12-architecture-doc.md`: the execution method for impl-01..04: they ran (memory `plan-execution-mode`;
  the run files).
- `2026-10-12-device-checks.md`: a per-app record of target SDK and manifest permissions for the install check:
  replaced on 2026-10-14 by reading storage facts from the APK manifest and the device
  (`2026-10-13-app-configuration.md` 09:58–10:12; `install.md` "Storage access"); the min-SDK block is
  `install/plan.py:64`.
- `2026-10-12-impl-01-run.md`: two devices sharing a serial ("impl-02 must handle it"): impl-02's final review set
  "serialno path" aside (`2026-10-12-impl-02-run.md:151`).
- `2026-10-12-spec-installation.md`: `PROJECT_URL` unset in the User-Agent: reap sends browser headers since the
  user's "just look like a browser" (`2026-10-12-impl-02-run.md` 2026-10-13 08:09); no `PROJECT_URL` in `src/` or
  `docs/`.
- `2026-10-12-step-design-fixes.md`, `2026-10-12-step-design-review.md`: finding 5 (declared reads, enforced step
  order): the user chose findings 1–4.
- `2026-10-13-app-configuration.md`: the user's review of the 2026-10-14 decisions and uncommitted docs: impl-05
  merged (`a8ba628`) and every later run built on them.
- `2026-10-13-impl-03-run.md`: ledger 130 ("reported once" against a per-item cache failure): ruled "no change" in
  the line itself. The stale open items in the Task 1 and Task 3 notes: records; their items are classified here.
- `2026-10-13-impl-03-task-5-cores-step.md`: R1 treats any `DeviceError` from `sideload` as a lost device: set aside
  by impl-03's final review (declined item 4, `2026-10-13-impl-03-run.md:240`).
- `2026-10-13-impl-04-task-1-link.md`: whether `am` prints its `Error` line on stderr: moot, the script ends
  ` 2>&1` (`obtainium/link.py:33-35`).
- `2026-10-14-impl-04-final-fix.md`: reading `firstInstallTime` before the send: ruled keep
  (`2026-10-13-impl-04-run.md`, "Final fix concern 1").
- `2026-10-13-obtainium-handoff-simplify.md`: `am start`'s exit on "unable to resolve" (both cases handled,
  `link.py:37-42`); the plan headers' "plans/ is git-ignored" (`plans/` tracked since `54d8db6`); the test-device
  command test changing under impl-03 (impl-04 ran).
- `2026-10-14-esde-research.md`: Q3, the system-name table: superseded by the copy-library dependency
  (`2026-10-14-esde-scanner.md` Decisions; that item is open). Q4, `nintendo_64`'s core: reap takes
  `mupen64plus_next_gles3` at GLES 3 (`2026-10-13-impl-03-task-1-core-index.md`) and every target model reports GLES
  3.2 (`devices.md:71`), which is the core ES-DE's n64 command launches. Q5, PS2's two NetherSX2 labels: ARMSX2 is
  the PS2 default (`defaults.md:94-96`).
- Records (task-file and plan-copy wording, counts and citations): `2026-10-14-esde-scanner-run.md`'s task-2 stamp;
  `2026-10-14-impl-05-run.md`'s T4 task-file claim, T5 stale sentence, T6 `grep -xF` claim;
  `2026-10-16-melonds-scanner-run.md`'s records for the user (the Handoff's scratch path and pointers, the design
  view's 61, the plan's Run outcome); `2026-10-15-ppsspp-scanner-run.md`'s pre-flight M-3 message count, task-2
  cosmetic, and the final wave's residuals; `2026-10-16-scanner-sweep-run.md`'s `plans:981` and plan-copy lines and
  the task-4 file's citations; `2026-10-16-watermelonds-scanner-run.md`'s parked prose.
- `2026-10-14-impl-05-run.md`: T6's `_body` rewording: ruled harmless, nothing to do.
- `2026-10-15-melonds-research.md`: whether `adb backup` carries melonDS's data: `adb backup` isn't pursued
  (`2026-10-13-app-configuration.md` Decisions).
- `2026-10-15-pack-single-file.md`: reap picking the standard Cemu for single-screen models: the user, "that's fine
  for the regular version of cemu" (`2026-10-15-cemu-ds-dual-screen.md` 23:16).
- `2026-10-16-scanner-sweep-run.md`: a moved ref during the refetch reads as "didn't arrive": ruled, stands. Task 3's
  M3 ("writes none" for the Input fragments): rc3 makes that reason false and the rc3 plan rewrites it
  (`2026-10-17-watermelonds-rc3-measurement.md`, M1b).
- `2026-10-16-watermelonds-scanner.md`: a picker mover's `adds` flag: design decision 10 kept melonDS's `roms` shape,
  with `writing.md:172-175`'s candidate rule instead.
- `2026-10-12-impl-02-run.md`: the two signer spec questions (a rotated key, the record's key): the user, "that's
  fine until sometime get's re-signed" (2026-10-13).

### Unclear (5), and what would settle each

- `2026-10-13-app-configuration.md`: whether the buildbot RetroArch enables `HAVE_SAF` (the picker code exists under
  it). No doc or scanner records it, and RetroArch's stored places have no picker mover. Settled by reading the
  buildbot build's flags.
- `2026-10-14-impl-05-run.md`, declined: "the 121 non-`SETTING_` keys' semantics". The line names no keys, and the
  final review that listed them went with the worktree. Settled by phase 3's RetroArch mapping review, or by
  regenerating the list.
- `2026-10-15-melonds-research.md`, `2026-10-16-watermelonds-research.md`: `settings_backup_restore_enabled` and
  `settings_audio_latency_enabled` unchecked in the APKs' `resources.arsc`. Settled by reading the two release APKs'
  resources.
- `2026-10-12-impl-02-run.md`: M12, "the `_READ_ERRORS` comment". `net.py:66-69` has a comment now; the finding's
  text was in the deleted ledger. Settled by deciding whether that comment says what M12 wanted.
- `2026-10-12-impl-02-run.md`: the 12 code-review findings the user didn't pick, and the follow-up review's minors,
  kept in `code-review-skill-findings.md` and the ledger in the deleted impl-02 worktree. Settled by re-running the
  code-review skill over the impl-02 code, or by finding a copy of that file.

## Progress

- 2026-10-17 22:33 CDT: 79 files to read in the main checkout's `tasks/` (81 minus `backlog.md` and
  `2026-10-16-impl-07-settings.md`). The main checkout is `main` at 233a311 (scanner-sweep merged); impl-07-settings
  is 7 commits ahead of merge-base a817a9f and doesn't have the scanner-sweep merge.
- ~2026-10-17 22:58 CDT (reconstructed; no stamp taken then): all 79 read. The long research reports and run ledgers were read whole except
  `2026-10-17-watermelonds-rc3-facts.md`, whose F1–F8 are quoted source: its header and F9–F11 were read, and the
  rest searched for leftover markers (none). Candidates checked against `src/reap`, `tests/`, `docs/` and the
  worktree's impl-07 code by grep and by reading the named functions.
- 2026-10-17 22:59 CDT: **counts: 79 files read; 307 items found: 192 open, 75 done, 35 obsolete, 5 unclear.** One
  duplicate (the git 2.45 requirement, in impl-05's run twice) merged before counting.
- 2026-10-17 23:01 CDT: 45 lines appended to `tasks/backlog.md`: 16 under "Waits on the user", 12 under "Waits on a
  named plan", 17 under "Anyone, when passing" after a one-line lead naming this file. The existing lines are
  unchanged; four of the new ones rewrapped to the file's width.

## Open / blocked

- Nothing for this sweep. The backlog's new lines carry the open items; the unclear ones above wait on what each
  names.
