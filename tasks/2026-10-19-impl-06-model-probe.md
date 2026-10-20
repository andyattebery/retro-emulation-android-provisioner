# impl-06: the model probe

## Status: Blocked
Started: 2026-10-19 09:08 CDT · Updated: 2026-10-20 14:02 CDT
Tasks 1–4 built, reviewed, and fixed after the whole-branch review (12 commits on `impl-06-model-probe`, 885 passed, 1 skipped on both
Pythons). Merged into `main` as `8a59605` on 2026-10-20. Task 5 not run (the user, 2026-10-20; backlog). Waits on the user: the Nova probe; the worktree's removal.

## Goal
impl-06 of plans/2026-10-13-app-configuration.md, taken ahead of the other scanners (user, 2026-10-19: "ok, do
impl-06" after my reorder recommendation): `reap-scan models probe` and `accept`, the `controller:` facts in each
model's built-in profile and their validation, and the device probe for apps with no public source. Unblocks impl-08's
`keycode` encoder and settles the trigger (key or axis) question on the backlog. One device step: the Nova probe.

## Decisions
- **Facts schema in `reap.appdata`,** not a new layer-1 module: same-layer imports are refused by the architecture
  test, so a `reap.modeldata` couldn't reuse appdata's helpers; the split-into-a-package backlog item stays the
  user's call.
- **Format 6 re-store through a new `accept --reviewed`** rather than a network `accept`, which stores the newest
  release and could silently take a release past the reviewed one.
- **No brainstorming questions beyond the first** (user: "i thought it was defined already"): impl-06 is defined by
  scanning.md's probe section, devices.md's Controllers and the 2026-10-13 plan (the device probe for closed-source
  apps included, approved 2026-10-14). The design view fills in only what those leave to implementation.

## Progress
- 2026-10-19 09:08 CDT — task file created; superpowers:brainstorming opened with the user.
- 2026-10-19 09:18 CDT — the user answered the one question ("whatever will give the best data") and then pushed back on a
  second ("you don't know what impl-06 really is then?"); read: the plan's probe section, defaults.md's model
  profiles, architecture's layer/module tables, the device layer (`DeviceLike`, `FakeDevice.on`), `scan/cli.py`'s
  shape, `profiles.yaml`, `Source`'s fields, `Context`'s yes/no prompt, and the earlier probe's four entries
  (`device_specs.yaml`, facts only: the Nova, RP5, Thor, DMG). Design view written: 8 pieces, the session's 8
  steps, the facts' JSON from the Nova entry, the device probe for closed-source apps, 10 decisions.

- 2026-10-19 09:29 CDT — the user: "your recommendations are fine". Plan written with superpowers:writing-plans in `plans/` (the
  repo's convention, not docs/superpowers/): T1 schema + data/models + profile attachment + validation; T2 the
  readers; T3 the session, comparison, two commands; T4 the four imported models and docs; T5 the device probe for
  closed-source apps with `Source`'s device form, format 6, and `accept --reviewed` (which closes the 2026-10-14
  backlog line and avoids a network re-accept that could pick up a newer release). Self-review done.

- 2026-10-19 10:06 CDT — the user: "sub agent. make the plan read for a new thread to run it. commit and tell me when i can point a
  new thread at it". The plan gained "Running this plan" (worktree, SDD workspace by hand, pre-flight, per-task
  subagents on Opus 5.5, Task 5 optional, merge and the Nova step wait on the user). Committed.

- 2026-10-19 10:16 CDT — run session: worktree and branch `impl-06-model-probe` made at `1990884`; SDD workspace by hand under
  `.superpowers/sdd/impl-06-model-probe/` (ledger `progress.md`); the plan's read-first list read; the controller's
  pre-flight conflict table and six provisional rulings (R1–R6) written to the ledger; baseline suite started;
  the pre-flight subagent (Opus 5.5) dispatched on a scratch copy.
- 2026-10-19 10:50 CDT — pre-flight (Opus 5.5, scratch copy with Tasks 1–4 applied, 847 passed): 6 Critical, 16 Important,
  17 Minor. Three tests as written couldn't pass (SLOTS order, the session script's missing "press" answer and
  before/after schedule, the restore rule vs the asserted puts); three device-level faults (the pad read once and never
  after the flip, the capture started after the press, `timeout`'s exit 124 raising in `shell`); the key layout, `getevent -p`
  and `dumpsys input` grammars corrected from AOSP as the reviewer knew them (not from a capture: the Nova probe's raw
  files will tell). Decision taken: a profile's `controller` is atomic in the merge and one summary row in `config show`.
  All rulings and their costs in the ledger; the plan and design view edited (both copies) and committed on the branch.
- 2026-10-19 11:20 CDT — Task 1 complete after one fix round (commits 7dc461e, 5cb4e29; 828 passed, 1 skipped on both
  Pythons). The review's one Important finding was a plan-vs-docs conflict: configuration.md allows `controller` only in
  model- or serial-matched profiles, the plan said "any tier"; ruled for the docs, so a chipset profile's block is
  refused. Also ruled: `load_controller` refuses a hand-edited file byte for byte like `load_stored`, and a `controller:`
  written by hand in profiles.yaml beside a models file is refused. Deferred minors in the ledger.
- 2026-10-19 11:48 CDT — Task 2 complete after one fix round (7ccfe6f, ed2d5cb; 849 passed, 1 skipped on both Pythons).
  Both Important findings were plan defects: the key layout's `invert`/`split` modes were dropped (now kept; invert flips
  the sign, split picks the low or high half, Android's semantics) and an abs code with no layout line was recorded as
  the raw Linux code (now null with a warning). The plan's Task 2 text corrected to the as-built contracts (d2a753d).
- 2026-10-19 12:28 CDT — Task 3 built (f6e8ce5; 871 passed) and reviewed: one Important (a capture with events but no
  signal was recorded as null without asking; now asked about, naming what was seen), three hazards ruled into the fix
  (a refused re-probe overwrote the day's good session → `-refused` folders; a latent rmtree of all of var/probes; a model
  slug colliding with a profile name on `accept`); fix 182d261 (874 passed) in re-review. Two device-level risks the
  reviewer could not check are recorded for the Nova step: getevent's stdout under `adb shell` is a pipe and may be fully
  buffered, so `timeout`'s SIGTERM could lose every capture (check `adb shell 'timeout 5 getevent /dev/input/eventN || true' | cat`
  first; the fix would be a pty for that one call); `dumpsys input` may lag the node's reappearance in /proc after a flip.
- 2026-10-19 13:05 CDT — Task 3 complete (182d261). Task 4 complete after one docs fix round (f3d4c60, 947b816; 875 passed): the four
  models' facts imported by a one-off script kept in the scratchpad (`task4/import_models.py`, not committed), verified
  independently by the reviewer against device_specs.yaml (168 slots, 7 pads, 3 switches, 4 labels all match; 78 slot
  signs are Android's convention where the earlier probe recorded none, said in devices.md). The docs' M1/M2 claim
  corrected (back buttons aren't slots). Whole-branch review dispatched on 1990884..947b816; merge dry-run clean.
- 2026-10-19 13:57 CDT — whole-branch review (Opus 5.5): ready with fixes; 2 Important (the pad found only through a `jsN` handler no
  device was checked for; a `settings put` that doesn't move the pad silently recording a copy of the first arrangement)
  and 10 Minor; 22 deferred minors triaged to the backlog. One fix wave (3f18f0d, 885 passed): candidates by `jsN` or
  the dumpsys GAMEPAD/JOYSTICK class, else the user picks from every node with a vendor; the poll also waits for the
  dumpsys block; a warning when the put doesn't move the pad; per-press echo, plain slot names, "saw nothing" and
  stderr shown (`2>&1`), an abort's raw kept under `-aborted/`, `warnings.txt`, `accept PROFILE`; the four task files'
  stale status lines fixed. Re-review clean; its residual minors and the plan's three stale lines handled (plan edited,
  both copies; backlog lines). Both suites re-run by this session at 3f18f0d.

- 2026-10-20 13:44 CDT — merged on the user's "merge": the four duplicate copies in the main checkout restored with a checkout
  (identical to the branch's), `git merge --no-ff` → `8a59605`; 885 passed, 1 skipped on 3.13 and 3.11 on the merged
  tree; `data/models/` holds the four files. The worktree and branch stay until the user says so.

## Handoff
The run is done for Tasks 1–4. Next, in order: the user merges `impl-06-model-probe` into `main` (the main checkout
holds identical uncommitted copies of the two plan files, this task file and the backlog, made by `cp` as the plan
prescribes; restore them first with a checkout of `plans/` and `tasks/`, or the merge refuses to overwrite them); the
user says whether Task 5 runs (if yes, the SDD workspace in the worktree still holds the ledger and briefs; a session
continues from "Task 5: dispatched"); then the Nova probe, with the pre-checks in `tasks/backlog.md`'s "Waits on the
user" line, run in the user's terminal; the session that runs it compares with the imported `rp-nova.json` and
explains any difference here.

## Open / blocked
- Task 5: not run (the user, 2026-10-20: a probe before "configure manually" is a design flaw; the `by_hand` block
  in tasks/2026-10-20-by-hand-without-a-scan.md covers that; the probe itself is a backlog line). The Nova probe (the user; pre-checks in the
  backlog). Then impl-08.
- Device-level risks nothing here could check: getevent's stdout buffering under `timeout` (a pty for that call if
  captures come back empty); the parsers' grammars for `dumpsys input`, `getevent -p` and `.kl` were written from
  AOSP as the reviewers knew them, not from a capture; the raw files under `var/probes/` will tell.

## Ledger (copied from .superpowers/sdd/impl-06-model-probe/progress.md at the end of the run)

# SDD ledger — plan: plans/2026-10-19-impl-06-model-probe.md

Worktree: .claude/worktrees/impl-06-model-probe, branch impl-06-model-probe

## Pre-flight scan (controller, before Task 1)

Spec: plans/2026-10-19-impl-06-design.md (reachable). Baseline suite started in the worktree.

| pair / task | produces vs consumes | found |
|---|---|---|
| T1 → T2 | `Signal`, `SETTINGS_TABLES` in appdata; T2 imports them | consistent |
| T1 → T3 | `Controller`, `dump_controller`, `load_controller`, `save_controller`; T3's `write_session`/`accept` use them | consistent |
| T1 → T4 | `controller_from`/`save_controller` write the four files; T4's test reads `load_builtin().profiles[..]["controller"]` as the in-profile form (no `format`/`profile`) | consistent with T1 Step 5's pin |
| T2 → T3 | the parsers and `signal_from`; T3's `probe` drives them | consistent; T2's warning text names only the scancode, Review Focus 4 wants the file too → Ruling R3 |
| T3 → T5 | `Session` shape, `choose_device`/`run_and_keep` move to `scan/session.py` | consistent, conditional |
| T1 alone | `controller_from(data)` "defaults `profile` to the profile's name": the signature has no way to know it | Ruling R1 |
| T1 alone | `controller_json(c)` must both include `format`/`profile` for the file and leave them out for the profile block | Ruling R2 |
| T1 alone | test expects "arrangements.xbox.slots: missing east, " but `SLOTS` begins north, south, east: with only `south` given, north is missing first | Ruling R4 (plan text edit) |
| T3 alone | the session test's puts `[… 0, … 1]` with before/after tables: consistent only if "restore" means the value before the probe's own first `settings put` (the state the user left it in) | Ruling R5 |
| T2 alone | `signal_from` with an abs event whose code has no range | Ruling R6 |
| T4 alone | the Nova was measured in the xbox arrangement only; its retro slots come from the documented swap (A↔B, X↔Y), the RP5's too; the Thor's don't swap | pre-flight to check against device_specs.yaml |

Rulings (pre-flight, provisional until the pre-flight subagent reports):
- R1 Ruling: `controller_from(data, *, profile: str | None = None)`; `data["profile"]` wins when present, else the parameter, neither → ValueError naming `profile` — the in-profile form has no `profile` key and validate knows the name — cost if wrong: one signature change in T1 and its two callers.
- R2 Ruling: `controller_json(c)` is the in-profile form (no `format`, no `profile`); `dump_controller` writes those two keys itself first — the test pins both — cost: none downstream, T4's test reads the in-profile form.
- R3 Ruling: `signal_from`'s warning is exactly the T2 test's text; `probe` (T3) prefixes the layout file's device path when it records it in `Session.warnings` — satisfies Review Focus 4 without changing T2's test — cost: a one-line change in T3 if the reviewer wants the file elsewhere.
- R4 Ruling: missing slots are listed in `SLOTS` order; the T1 test's expected text becomes "arrangements.xbox.slots: missing north, east, west, " — the plan's "missing east, " cannot be produced by any order that keeps `SLOTS` (north precedes east) — cost: a test string.
- R5 Ruling: "restore" puts the switch back to the value in the `after` tables (what the device had when the probe took over setting it, i.e. after the user's hand flip), matching the test's `[put 0, put 1]` — cost if wrong: the device ends in the arrangement the user flipped to; one hand flip fixes it.
- R6 Ruling: an abs event with no range for its code: value > 0 is `+`, < 0 is `-`, 0 is skipped — hats report -1/0/1 and `getevent -p` lists them, so this is the fallback only — cost: a wrong sign on an axis `getevent -p` didn't list, visible in the raw capture.

## Pre-flight subagent (Opus 5.5): report at preflight-report.md — 6 Critical, 16 Important, 17 Minor; R1–R6 all agreed

Baselines: 807 passed, 1 skipped on 3.13 and 3.11 in the worktree. Scratch copy with Tasks 1–4 applied: 847 passed.

Rulings on the report (each applied to the plan text by edit-plan.py, 54 edits, plus 6 to the design view; both copied to the main checkout):
- C1 Ruling: adopt (= R4) — proven by the scratch test — cost: none.
- C2 Ruling: adopt: the ask dict gains "press" → ""; before text on the first call per table — the script as written can't drive the probe — cost: none.
- C3 Ruling: adopt (= R5): restore the `after` value, in a `finally` — the only reading consistent with the test's puts — cost: the device ends in the arrangement the user flipped to.
- C4 Ruling: adopt: re-read the pad after the hand flip and after each put, polling up to 10 s for a js node; per-arrangement raw file names — the design (line 61) already said so — cost: a slower session on a model whose node never re-enumerates (none known).
- C5 Ruling: adopt: prompt "press Enter, then press <slot> within 5 s", capture after ask returns — getevent prints only new events — cost: 5 s per slot of fixed waiting (noted in docs, M17).
- C6 Ruling: adopt `|| true` — timeout exits 124 and shell raises — cost: a genuinely failed getevent reads as an empty capture, which the "nothing? [y/n]" question then surfaces.
- I1 Ruling: adopt: `_check_profiles` only, PROFILE_TOP_KEYS unchanged — cost: none.
- I2 Ruling (the decision the report asked for): `controller` is atomic in the merge (highest tier's block replaces whole), and `config show` prints it as one summary row — every tier's block is complete by validation, so a key-by-key merge can only produce an invalid mix; 93 leaf rows would bury the settings — cost if wrong: a user wanting to override one slot must give the whole block (the schema requires it anyway); the show row's format is a display choice.
- I3 Ruling: adopt: load_builtin refuses a file whose profile isn't its stem; data's profile wins in controller_from (R1) — cost: none.
- I4 Ruling: adopt: accept refuses an unknown model — a file for it would break every reap command — cost: none.
- I5 Ruling: adopt Android's axis grammar (split LOW HIGH, flat n, key usage/led skipped); first split name recorded — cost: a split axis (rare on pads) records its low half only, visible in the raw .kl.
- I6, I7, I8 Ruling: adopt (continuation lines; signed values and optional prefix; rest-relative sign with AbsRange.value) — the reporter cited AOSP getevent.c from memory, not a capture; the raw captures under var/probes will show on the Nova — cost: a parser fix after the Nova probe if the formats differ.
- I9 Ruling: adopt: match the Event Hub block by `Path:`; parse_dumpsys_input(text, event); no block → refused with the path, raw folder written — the device_specs.yaml "ControllerNumber 1" evidence supports it, and matching by path is right regardless — cost: same as I6–I8.
- I10 Ruling: adopt: candidates are js nodes; ask only with more than one; none → refused — Review Focus 2 reworded — cost: a pad with no js handler (none known) is refused rather than guessed.
- I11 Ruling: adopt: list the changed keys and ask which — cost: none.
- I12 Ruling: adopt: with no switch the arrangement is `xbox`, not asked — Task 4 names the DMG's `xbox` and writing.md covers `retro` on such a model — cost: none.
- I13 Ruling: adopt: restore in a finally; an abort writes nothing, exits 1 — cost: the captures so far are lost on abort (a re-probe is four minutes).
- I14 Ruling: adopt slot-level comparison lines with `->` — cost: none.
- I15 Ruling: adopt all five (facts.py gains version_code/target_sdk; picker <kept>; .cfg dropped, .xml added; package from defaults.yaml's package or a package-shaped pack_id, else --package; accept's device branch) — cost: none; Task 5 is optional anyway.
- I16 Ruling: adopt: load_stored(previous=True) for the re-store; copy var/sources (6.6 MB) into the worktree first — cost: a parameter that exists for one-off format bumps.
- M1–M11, M13–M17 Ruling: adopt into the plan text where it changes what an implementer does (M12 as a note on FakeDevice.on; M17 as a docs sentence) — cost: none.
- M16 Ruling: the design view is edited too (format 6, numeric getevent, no cfg, the xbox name, exit codes in scanning.md) — it's the spec and must not contradict the plan — cost: none.
- R1 addition adopted: a profile's block may not carry format or profile. R3 addition adopted: the second warning text. R6 addition adopted: a warning when it fires.
- Ruling: the plan and design corrections go in one commit of their own on the branch before Task 1 ("impl-06 plan: the pre-flight's corrections") — the run's commits are authorized by the user's "sub agent" choice and the plan's step 4 orders the edit; uncommitted plan edits would not survive the merge — cost if wrong: one commit the user can drop.

## Task loop

Task 1: dispatched (Opus 5.5) — BASE 41a9388
Task 1: implementer DONE_WITH_CONCERNS — commit 7dc461e; 824 passed, 1 skipped on both Pythons (17 new tests). Concerns (observations, passed to the reviewer unjudged): no byte-for-byte hand-edit check in load_controller; a hand-written controller in profiles.yaml would be overwritten by the models file; SIGNS added as a vocabulary; config show lists a user block's arrangements in typed order.
Task 1: reviewer dispatched (Opus 5.5) on 41a9388..7dc461e
Task 1: review — spec ✅; quality Needs fixes: 1 Important (controller accepted in a chipset-matched profile; configuration.md:144,194 forbid it), 9 Minor.
Task 1: Ruling: configuration.md is the spec; the brief's "any tier" meant every config tier, not every match kind → validate refuses `controller` in a chipset profile — cost if wrong: one check to delete.
Task 1: Ruling: load_controller gets load_stored's byte-for-byte check ("accept it again") — the "diff of an accept is exactly what changed" constraint and the design's "like StoredScan" — cost: a hand-edited models file must be re-accepted (user profiles in YAML are unaffected).
Task 1: Ruling: a profiles.yaml entry carrying controller: beside a models file is refused, not overwritten — Task 4's docs will say nothing goes in profiles.yaml by hand; this makes it enforced — cost: none today (no such entry).
Task 1: minor (deferred): `format: true`/`1.0` passes as 1 (True == 1), hand edits only (appdata.py:780)
Task 1: minor (deferred): a Switch whose xbox and retro values are equal is accepted (appdata.py:673-678)
Task 1: minor (deferred): YAML-retyped ints (vendor: 2022, values: {xbox: 1}) refused without the quote-it hint configuration.md gives elsewhere (appdata.py:612-614, :676-677)
Task 1: minor (deferred): schema errors name the absolute path, attach refusals `models/<name>` (appdata.py:867 vs builtin.py:36)
Task 1: minor (deferred): config show prints a user block's arrangements in typed order; built-ins always xbox, retro (show.py:39-40)
Task 1: minor (deferred): load_controller passes controller_from no fallback profile, so a models file without `profile` is refused while one without `format` is accepted (appdata.py:869) — consistent with the stem check; left as is
Task 1: fix round 1/5 dispatched to the implementer (4 items: the Important, the two rulings, the layout assertion); FIX_BASE 7dc461e
Task 1: fix round 1 implementer DONE — commit 5cb4e29; 828 passed, 1 skipped both Pythons; re-reviewer dispatched (Opus 5.5) on 7dc461e..5cb4e29
Task 1: fix round 1/5 (4 addressed, 0 open; commits 7dc461e..5cb4e29)
Task 1: minor (deferred): validate.py:314-315 comment overclaims ("empty or malformed match is reported above"; a non-empty malformed map still gets the tier message, which is true)
Task 1: carry to Task 3: load_controller's "accept it again" wording also hits a probe session's facts.json read as load_controller(folder, "facts"); the probe's own message for an edited session should say "probe again" (re-reviewer, appdata.py:875)
Task 1: carry to Task 4 docs: data/models/ and the two new refusals (hand-edited models file; profiles.yaml controller beside a models file) are undocumented anywhere in docs/
Task 1: complete (commits 41a9388..5cb4e29, review clean after 1 fix round)

Task 2: dispatched (Opus 5.5) — BASE 5cb4e29
Task 2: implementer DONE_WITH_CONCERNS — commit 7ccfe6f; 847 passed, 1 skipped on both Pythons (19 new tests). Concerns: unknown axis name → null axis with a warning (mirrors the key rule); settings_change reports a one-sided key with "null" for the missing side; InputNode has no handlers field (Task 3 needs js filtering); the layout-file name is Task 3's to add to the warning; fixtures modelled on Android's formats, not captures.
Task 2: carry to Task 3: a settings key present on one side only can't be the switch (a `settings put <key> null` would store the text "null"); candidates are keys that differ with both sides present, one-sided keys go in a warning. InputNode needs a `js: bool` (or handlers) field for the candidate rule; Task 3 adds it.
Task 2: reviewer dispatched (Opus 5.5) on 5cb4e29..7ccfe6f
Task 2: review — spec ✅ (tables and fixtures checked against AOSP formats as the reviewer knew them); quality Needs fixes: 2 Important plan-mandated (invert/split axis mode lost → wrong sign or axis; raw-code fallback records a different valid Android axis), 4 Minor.
Task 2: Ruling: KeyLayout keeps the axis mode; invert flips the sign; split picks LOW below the split value and HIGH above, sign + — Android's JoystickInputMapper semantics, and a silently wrong sign would feed impl-08's encoders — cost if wrong: a wrong sign on an inverted axis of a pad that uses invert (none of the four known layouts is known to); the brief's pinned KeyLayout value changes.
Task 2: Ruling: an abs code with no layout line records axis None with the warning (not the raw code) — Android assigns GENERIC_n, never the raw code; None is loud, a plausible wrong number is not — cost: a pad whose layout misses an axis gets null for that slot until the layout is fixed (the warning names the code).
Task 2: Ruling: settings_change reports a one-sided key with None, not "null" — removes the ambiguity Task 3 would have to work around — cost: none.
Task 2: minor (deferred): parse_getevent/parse_abs_ranges merge several devices' output when given a bare `getevent` capture; Task 3 always passes the device path (plan), so no action (models.py:59, :168)
Task 2: minor (deferred): a matching Event Hub block with no Descriptor: line gives DumpsysPad("") rather than None (models.py:135)
Task 2: minor (deferred): untested edge cases that work by reading: release before press, upper-case 0X, trailing spaces/CRLF, no ABS block; the gpio-keys fixture is KEYBOARD-class with an empty KeyLayoutFile, unrealistic (test_scan_models.py:64-75)
Task 2: ⚠️ resolved: scan/cli.py's architecture row gains `models` in Task 3 (docs reflect current state); InputNode's js field is Task 3's (carried); R3/R6 live in the plan and Task 3.
Task 2: fix round 1/5 dispatched (3 items); FIX_BASE 7ccfe6f
Task 2: fix round 1 implementer DONE — commit ed2d5cb; 849 passed, 1 skipped both Pythons; re-reviewer dispatched (Opus 5.5) on 7ccfe6f..ed2d5cb
Task 2: fix round 1/5 (3 addressed, 0 open; commits 7ccfe6f..ed2d5cb)
Task 2: minor (deferred): parse_key_layout sets axes[code] before parsing the split value, so `axis 0x10 split zz HAT_Y GAS` becomes a plain axis instead of being skipped (models.py:167-168)
Task 2: minor (deferred): the split-axis `+` rule assumes the axis rests at its split value; no known pad rests elsewhere (a limit of the ruling)
Task 2: plan corrected to the as-built contracts (KeyLayout's inverted/splits, the None fallback, settings_change's None sides; edit-plan-2.py, 5 edits, both copies) — committed on the branch before Task 3
Task 2: complete (commits 5cb4e29..ed2d5cb, review clean after 1 fix round)

Task 3: dispatched (Opus 5.5) — BASE d2a753d (the plan-correction commit)
Task 3: implementer DONE_WITH_CONCERNS — commit f6e8ce5; 871 passed, 1 skipped on both Pythons (22 new: 13 session, 9 CLI). Concerns passed to the reviewer: the polling rule's reading ("js list changed and as many js nodes as before, else what's listed after 10 s"); "which input node" asked at every pad read; additions beyond the brief (refusals write raw/; no KeyLayoutFile refused; unknown model not compared; accept on raw-only folder refuses; -d takes the connection id only).
Task 3: carry to Task 4 docs: architecture.md's reap.appdata rows don't name data/models/ or save_controller; scanning.md now holds the models file schema under "The facts", so Task 4's docs link to it rather than restate it.
Task 3: reviewer dispatched (Opus 5.5) on d2a753d..f6e8ce5
Task 3: review — spec ❌ on Review Focus 1 (a capture with events but no signal recorded as null without asking; partly plan-mandated by "empty = no key or abs event"); everything else as specified, the five extras judged justified; 12 Minor.
Task 3: Ruling: ask "nothing?" whenever the capture gives no signal and no warning, naming what was seen — "never guesses" is Review Focus 1's text — cost: one more question on a jittery stick.
Task 3: Ruling: refused probe folders are named <profile>-<date>-refused — a refusal must not destroy the day's good session — cost: none.
Task 3: Ruling: write_refused never removes an unset folder (constructor argument) — a latent rmtree of all of var/probes — cost: none.
Task 3: Ruling: accept checks probed.model against the profile's match.model — a slug collision ("Thor" → thor) would store another device's facts under a profile — cost: none.
Task 3: Ruling: -d takes the connection id only (I agreed to it in the dispatch: "with -d, that connection id"); reap's richer chooser is layer 7, unreachable from layer 3 — cost: the maintainer types the id adb shows, not a serial.
Task 3: device risk (to the task file for the Nova step): getevent's stdout under `adb shell` is a pipe, so bionic may fully buffer it and `timeout`'s SIGTERM loses it; check first with `adb shell 'timeout 5 getevent /dev/input/eventN || true' | cat`; if captures come back empty the fix is a pty (`adb shell -tt`) for that one call. Also: dumpsys input may lag the node's reappearance in /proc; watch for a "has no block" refusal right after a flip.
Task 3: minor (deferred): the poll's >= may stop on a transient state listing old and new nodes together; == would wait the full 10 s when the count grows (models.py:408)
Task 3: minor (deferred): "which input node" re-asked at every pad read; remembering by vendor:product would fail on the Nova (product changes), so acceptable (models.py:416-418)
Task 3: minor (deferred): when only one-sided keys changed, the retry prompt says "nothing changed" and an `n` answer loses their warnings (models.py:444-451)
Task 3: minor (deferred): Ctrl-C during write_session or the comparison prints a traceback and can leave a .<name>.tmp folder (cli.py:215-224)
Task 3: minor (deferred): accept doesn't refuse a profile that carries controller: in profiles.yaml (load_builtin would then refuse every command); latent, no such block today
Task 3: minor (deferred): models.py ~608 lines holds parsers, session, folder I/O and comparison; a scan/probe.py would mirror compare.py; choose_device is a CLI concern (plan-mandated home) — for the final review's triage
Task 3: minor (deferred): test gaps: the 10 s poll cap; a Refused after the probe's put (restore + raw); invalid answers re-asked
Task 3: minor (deferred): scanning.md:638 runs past the wrap width
Task 3: fix round 1/5 dispatched (5 items); FIX_BASE f6e8ce5
Task 3: fix round 1 implementer DONE_WITH_CONCERNS — commit 182d261; 874 passed, 1 skipped both Pythons; deviations: item 5 trimmed to avoid "probe again" + "accept it again"; the facts.json-missing refusal kept for a hand-deleted file; probe also skips the comparison when the model does not match; re-reviewer dispatched (Opus 5.5) on f6e8ce5..182d261
Task 3: fix round 1/5 (5 addressed, 0 open; commits f6e8ce5..182d261)
Task 3: minor (deferred): scanning.md:519-520 says an empty capture "says what it saw"; an empty capture prints no "saw" line (models.py:492)
Task 3: minor (deferred): the unmapped-scancode test doesn't assert "nothing?" was never asked (test_scan_models.py:598)
Task 3: minor (deferred): a model string with no [a-z0-9] slugs to "" and Controller("") raises after all 48 presses, an uncaught traceback (models.py:511, :531); pre-existing, unlikely
Task 3: complete (commits d2a753d..182d261, review clean after 1 fix round)

Task 4: dispatched (Opus 5.5) — BASE 182d261
Ruling (run shape): the plan says "Ask before starting [Task 5]" and the user is not present; after Task 4 the whole-branch review and its fix wave run over Tasks 1–4 (which the plan says stand alone), then the session reports and asks about Task 5 without starting it — a mergeable branch when the user returns beats a branch parked mid-plan — cost if wrong: if the user wants Task 5, it needs its own task review plus a scoped whole-branch re-review of its range.
Task 4: implementer DONE_WITH_CONCERNS — commit f3d4c60; 875 passed, 1 skipped on both Pythons; the four files byte-identical to the pre-flight's. Concerns: docs claim a serial profile's controller can name M1/M2 but SLOTS has no back buttons (backlog); signs the earlier probe didn't record follow Android's convention, said in devices.md; two small extra doc edits.
Task 4: reviewer dispatched (Opus 5.5) on 182d261..f3d4c60, with the data verification against device_specs.yaml as its main job
Task 4: review — spec ✅; data verified independently (168 slots, 7 pads, 3 switches, 4 labels, 4 probed: all match device_specs.yaml and the brief's rules; 78 slot signs are the named convention, none contradicted); quality Needs fixes: 1 Important (devices.md/configuration.md/validate.py comment claim a serial profile can name M1/M2; SLOTS has no back buttons), 6 Minor (docs).
Task 4: Ruling: the M1/M2 claim is corrected to the current fact in all three places — docs hold current facts; the plan defers M1/M2 as slots — cost: none.
Task 4: Ruling: the five docs minors inside the diff ride in the same fix round (restated schema; "named xbox" as a rule; "nothing by hand" vs step 2; android: 13's provenance; var/ not the workspace) — all one- or two-line docs edits, cheaper than a backlog line each — cost: none.
Task 4: minor (deferred, outside the diff): scanning.md:616 says `accept MODEL` while its prose and devices.md say `<profile>` — for the final review
Task 4: fix round 1/5 dispatched (6 docs items); FIX_BASE f3d4c60
Task 4: fix round 1 implementer DONE — commit 947b816; 875 passed, 1 skipped both Pythons; no JSON changed; re-reviewer dispatched (Opus 5.5) on f3d4c60..947b816
Task 4: fix round 1/5 (6 addressed, 0 open; commits f3d4c60..947b816)
Task 4: minor (deferred): configuration.md:145 and validate.py:314 say "or one unit's" but no doc says why one unit's pad would differ from its model's (the design's "correct a model")
Task 4: minor (deferred): writing.md:261 builds binds from arrangements[mode] while :55-56 lets a non-matching mode through with a note; which slots the binds then use is impl-08's to say
Task 4: complete (commits 182d261..947b816, review clean after 1 fix round)

## Whole-branch review
Controller's own verification at 947b816: 875 passed, 1 skipped on 3.13 and on 3.11. Merge dry-run against main (1990884): clean.
Final reviewer dispatched (Opus 5.5) on 1990884..947b816 with final-review.diff and final-review-ledger-lines.md
Final review (Opus 5.5; suite re-run by the reviewer, data re-checked): Ready to merge with fixes. 0 Critical, 2 Important (pad candidates depend on a jsN handler no device was checked for; a settings put that doesn't move the pad silently records a copy of the first arrangement), 10 Minor. Triage: 2 deferred minors to fix before merge (scanning.md:520 vs the code; MODEL vs PROFILE), 22 to the backlog, the appdata-split backlog line to update. Rulings judged: I10 risky as stated (no device evidence), C6's cost understated, I13 reconsidered (write raw on abort); the rest sound.
Ruling (fix wave): I10 revised — candidates are nodes with a jsN handler or whose dumpsys Event Hub block names GAMEPAD/JOYSTICK; with neither, every nonzero-vendor node is listed and the user picks, no refusal — the refusal rested on an unchecked kernel assumption and the user is holding the device — cost if wrong: one extra question on a device that would have been found anyway.
Ruling (fix wave): the poll also waits for the dumpsys block within the same 10 s — closes the recorded lag risk — cost: none.
Ruling (fix wave): a put that doesn't move the pad after the hand flip did → a recorded warning naming the put, not a refusal — the comparison or the user judges — cost: a model whose switch never re-enumerates gets a warning it can ignore.
Ruling (fix wave): I13 revised — an abort keeps its raw captures under <profile>-<date>-aborted/ (facts.json still unwritten, exit 1) — with `|| true` a systematic capture failure would otherwise leave no evidence — cost: none.
Ruling (fix wave): the ten Minors that change what the Nova run shows ride along (per-press echo; qualified slot names; "saw nothing" + non-event lines; the restore's error keeps the first; warnings.txt; PROFILE metavar and refusal listing the profiles; configuration.md:213; the four task files' stale lines) — one dispatch, each a few lines — cost: none.
Backlog (not fixed now): adb inherits the terminal's stdin during captures (layer-1 adb.py, pre-existing); YAML date retyping in a hand-written controller block; and the 22 triaged minors.
Fix wave dispatched (fresh Opus 5.5 implementer, fix-wave-brief.md); FIX_BASE 947b816
Fix wave: implementer DONE_WITH_CONCERNS — commit 3f18f0d; 885 passed, 1 skipped both Pythons (10 new tests). Concerns: 2>&1 added to the capture (stderr otherwise invisible); the poll waits for the whole node list to change; dumpsys lag with no jsN → the vendor-list question; a restore failing after a complete session raises and drops the facts (backlog); the vendor fallback asks even with one candidate. Re-reviewer dispatched (Opus 5.5) on 947b816..3f18f0d
Fix wave: re-review — all findings addressed (items 1, 2, 3's eight bullets, 4), no new Critical/Important breakage; the implementer's five concerns judged (2>&1 accepted; whole-list poll accepted; lag-with-no-jsN falls to the vendor question; a restore failing after a complete session drops the facts; the fallback asks even with one candidate: correct per Review Focus 2). Controller's own verification at 3f18f0d: 885 passed, 1 skipped on 3.13 and 3.11; merge dry-run against main clean.
Parked — Ruling: the re-review's four Minors (dumpsys text not kept on an abort at the node question; the put warning printed twice; the dumpsys wait matching by Path only, so a pad re-enumerating to the same eventN could pass on a stale block; an unrelated node within ~1.5 s of the put ending the poll early) and the two concerns (restore failure after a complete session drops facts and raw; re-read dumpsys before the vendor fallback) go to the backlog, not a second fix wave — none blocks the Nova run, which the pre-checks now cover (eventN across the flip; the Classes line), and the skill allows one wave — cost if wrong: a Nova run that trips one of them loses at most one session's presses, with the raw kept in most paths.
Plan corrected to the as-built behaviour a third time (edit-plan-3.py, 4 edits: the candidate rule, the abort/restore/echo/warnings text, accept PROFILE; both copies).
Backlog: 11 lines added to tasks/backlog.md (3 for the user: the Nova probe with its pre-checks, Task 5's yes/no, M1/M2 as slots; 1 updated: the appdata split; 7 for anyone passing: appdata, parser, session ×3, adb stdin, docs minors).
Run closed 2026-10-19 13:57 CDT: Tasks 1–4 complete, whole-branch review clean after one fix wave; 12 commits on impl-06-model-probe; Task 5 not started (the plan says ask); merge and worktree removal wait on the user; the SDD workspace kept until the user decides on Task 5 (its ledger would continue).
