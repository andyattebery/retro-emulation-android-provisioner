# impl-06: the model probe

## Status: Done
Started: 2026-10-19 09:08 CDT · Updated: 2026-10-20 20:39 CDT
Tasks 1–4 built, reviewed, and fixed after the whole-branch review (12 commits on `impl-06-model-probe`, 885 passed, 1 skipped on both
Pythons). Merged into `main` as `8a59605` on 2026-10-20. Task 5 not run (the user, 2026-10-20; backlog); the worktree removed; the Nova step done with `--slots l2,r2` on 2026-10-20
(tasks/2026-10-20-probe-slots.md).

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

- 2026-10-20 18:05 CDT — the user: "you run the probe". Read-only pre-checks on the Nova (`6624e18`, Android 13, fingerprint
  `…eng.RPN.20260722…`, newer than the 2026-09 probe): the pad is "Retroid Pocket Controller" 2022:3001 on `event7`,
  descriptor `dc75afea…` (the imported retro one), no `jsN` handler, dumpsys `Classes: KEYBOARD | GAMEPAD | JOYSTICK |
  VIBRATOR | EXTERNAL`, `KeyLayoutFile: /system/usr/keylayout/Generic.kl`; beside it "Retroid Pocket Virtual Mouse"
  2022:3001 (CURSOR_ICON) on `event8`. **`settings get system flip_button_layout` is `null`** while the pad is the
  retro one: on this firmware the key is unset by default or the switch moved; the probe's settings diff will tell.
  The three settings tables and /proc saved to the scratchpad as the "before". The press-dependent checks and the
  probe itself need the user's hands at the device.

- 2026-10-20 18:12 CDT — the user flipped retro → xbox by hand. Settings diff (system table only): three keys appeared,
  `flip_button_layout=1`, `no_create_gamepad_button_layout=0`, `temp_abxy_layout_mode=0` (none existed before). The pad
  re-enumerated as "Xbox Wireless Controller" 2022:3002 on the **same** `event7` (dumpsys device id 8 → 12), descriptor
  `ee6d26f8…` = the imported xbox one. So the switch key is unchanged from the earlier probe; a fresh firmware just
  leaves it unset until the first flip, and the flip writes two more keys beside it.

- 2026-10-20 18:14 CDT — capture pre-check: `adb shell 'timeout 5 getevent /dev/input/event7 2>&1 || true' | cat` while the user
  tapped south gave 32 lines (eight presses of scancode 0x130 = 304 = BTN_SOUTH), so getevent's output survives
  `timeout`'s kill through adb's pipe; no pty needed. Generic.kl maps 304 → BUTTON_A = 96, the imported xbox `south`.
  The parsers run on the real capture and layout (below). The probe itself is handed to the user's terminal.

- 2026-10-20 18:16 CDT — the user: the full Nova probe repeats the old project's work; only the triggers were open. Trigger
  captures instead. **xbox R2:** 138 lines, seven pulls, each `0001 0139` (313 = BTN_TR2, a key) **and** `0003 0009`
  (ABS_GAS) rising to 0x7fff: the trigger sends both a key and an axis, as the DMG's notes said of the DMG. So the
  imported `r2: {axis: 22, sign: +}` for the Nova is incomplete: `key: 105` belongs beside it.

- 2026-10-20 18:17 CDT — **xbox L2:** 230 lines, eight pulls, each `0001 0138` (312 = BTN_TL2 → BUTTON_L2, 104) and `0003 000a`
  (ABS_BRAKE → BRAKE, 23) to 0x7fff: both again. The retro arrangement's two captures follow.

## Handoff
The run is done for Tasks 1–4. Next, in order: the user merges `impl-06-model-probe` into `main` (the main checkout
holds identical uncommitted copies of the two plan files, this task file and the backlog, made by `cp` as the plan
prescribes; restore them first with a checkout of `plans/` and `tasks/`, or the merge refuses to overwrite them); the
user says whether Task 5 runs (if yes, the SDD workspace in the worktree still holds the ledger and briefs; a session
continues from "Task 5: dispatched"); then the Nova probe, with the pre-checks in `tasks/backlog.md`'s "Waits on the
user" line, run in the user's terminal; the session that runs it compares with the imported `rp-nova.json` and
explains any difference here.

## Open / blocked
- Nothing. Task 5 not run (backlog); the Nova step done (tasks/2026-10-20-probe-slots.md): the device-level risks the
  reviewers named didn't bite (getevent's output came through adb's pipe; the `.kl`, `getevent -p` and `dumpsys input`
  grammars read the Nova's real files). Then impl-08.
