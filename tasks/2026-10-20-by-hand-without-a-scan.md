# A by-hand mapping without a stored scan

## Status: Done
Started: 2026-10-20 14:00 CDT · Updated: 2026-10-20 14:20 CDT
`by_hand` block built; DuckStation's and NetherSX2's mappings say it; 885 passed on both Pythons. Committed on "commit".

## Goal
The user, 2026-10-20, on impl-06's Task 5: "i want reap to be able to say to configure these manually. needing to do a
probe on them first seems like a design flaw". Today a mapping needs a stored scan (`check_mapping` refuses one
without), so an app with no public source (DuckStation, NetherSX2) can't even be marked "set its settings in the
app". Fix: a mapping may say, as one maintainer fact, that every setting of the app is set by hand in the app, with
no stored scan; `plan` then lists each setting's value once with where. DuckStation and NetherSX2 get that mapping.
Task 5 (the device probe) stays in the impl-06 plan as not run, with a backlog line.

## Decisions
- **A mapping-level `by_hand: {where, checked_on?}` block,** not per-setting by_hand routes: with no scan and no
  source there are no facts about which actions the app has, so per-setting lines would claim actions exist; one
  block says "every setting, in the app" and `plan` lists every setting's value. It excludes `settings`, `binds` and
  `unbound`, and is the one block a mapping with no stored scan may hold. `checked_on` is optional here (no version
  was checked for either app).
- **`where` is coarse and true** ("in DuckStation's settings"): the earlier project's `discovered/apps/*.json` for
  both apps hold `settings: {}` and only identity notes; nothing names a screen. Refining it is a device look
  (backlog).
- **Task 5 not run** (the user: a probe first "seems like a design flaw"; "if this is cheap just do it now"; it isn't
  cheap and wouldn't give the by-hand text); backlog line so it isn't lost.

## Progress
- 2026-10-20 14:00 CDT — task file created; the earlier project's duckstation.json and nethersx2.json summarised by
  script (no settings facts); the code and doc passages located after the impl-06 merge.
- 2026-10-20 14:02 CDT — `ByHand` in appdata, `by_hand` in the mapping blocks and `load_mapping`, `check_mapping`'s two
  rules; the shipped-data test now checks every `*.yaml`, scans or not; five in-test cases; `duckstation.yaml` and
  `nethersx2.yaml`; scanning.md (field-table row, two sentences), writing.md (the step covers every mapped app; the
  every-setting-by-hand bullet; a note for an app with no mapping), spec Status; two backlog lines. 885 passed,
  1 skipped on 3.13 and 3.11.

- 2026-10-20 14:20 CDT — committed on "commit".

## Open / blocked
- Nothing. The two backlog lines (Task 5 not run; the coarse `where` texts) are in tasks/backlog.md.
