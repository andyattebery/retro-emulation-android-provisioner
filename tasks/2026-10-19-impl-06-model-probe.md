# impl-06: the model probe

## Status: In progress
Started: 2026-10-19 09:08 CDT · Updated: 2026-10-19 10:06 CDT
Plan written and committed with its design view; a fresh session runs it subagent-driven (the plan's "Running this
plan" section). This session wrote nothing under src/ for impl-06.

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

## Handoff
A new session runs `plans/2026-10-19-impl-06-model-probe.md` by its "Running this plan" section, logging into this
file (Progress, newest last) and keeping its ledger in `.superpowers/sdd/impl-06-model-probe/progress.md`, copied
here at the end as impl-07's was.

## Open / blocked
- The run itself; then the Nova probe (the user), then impl-08.
