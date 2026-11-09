# impl-09 final fix wave

## Status: Done
Started: 2026-11-09 03:31 CST · Updated: 2026-11-09 03:38 CST
All six findings fixed, both suites green, committed on `impl-09-scoped-files`; the scoped re-review is next (not this run's).

## Goal
Fix the whole-branch review's findings on `impl-09-scoped-files` (head 570538e) in one wave: (1) `folders.*` under
`cores.<core>.settings` / `systems.<system>.settings` refused by validation; (2) the no-facts-for-core note only when
the core or one of its systems has settings set, without the `reap-scan` hint; (3) docs say RetroArch picks a folder
file by the game's own parent folder; (4) writing.md says per-core/per-system files and gamelists aren't read while an
own file is missing; (5) the plan's steps ticked; (6) backlog lines for the parked items (a)-(m). Report at
`.superpowers/sdd/impl-09-scoped-files/final-fix-report.md`.

## Decisions
- Finding 1: `_check_settings`'s `override` flag became `level` (the entry kind, `apps`/`cores`/`systems`, None at the
  top level), so the one function tells the kinds apart; `device` is refused for any `level`, `folders` for `cores` and
  `systems`. A profile's `cores`/`systems` go through `_check_layer` → `_check_entries`, so they're refused there too.
  The refusal sits after the two `device` branches and before the unknown-group check (`folders` is a known group).
- Finding 1 docs: settings.md "Overrides" got the ruled sentence. configuration.md "Validation" lists the `device`
  refusal with its error text, so the `folders` one went beside it; spec feature 12's "each app, core and system can
  override the settings for itself" gained "(folders only per app)", since CLAUDE.md puts a feature change in the
  spec first.
- Finding 2: `on_core` moved above the `stored is None` check so `_with_settings` can take it; the note's text drops
  "yet" and the `reap-scan` hint, as ruled. The test now runs three configs (a core's settings, a system's, none).
- Finding 3: the brief's example names ES-DE's `Game.m3u/` folders on segacd, tg-cd, saturn, neogeocd. No stored fact
  in the repo carries which ES-DE systems take a `.m3u` folder (esde.scan.json's systems hold folder and commands
  only), so the docs give the general case ("a multi-disc game kept in a folder of its own") with RetroArch's rule,
  which scanning.md's `{content_folder}` ("the name of the folder a game is in") already states.
- Finding 4: checked in step.py before writing it: with an own file missing, `_scoped` returns only notes, so `_files`
  never sees a scoped KeyChange and reads no scoped file; `_frontend` reads no gamelist; `_layered` with `look=False`
  lists no folder.
- Finding 5: 39 `- [ ]` steps ticked (5 per task for Tasks 1-7, 4 for Task 8). The plan's line 3 keeps its `- [ ]`:
  it's the header note describing the checkbox syntax, not a step. The plan's Task 7 Interfaces still quote the old
  no-facts text (line 662); the plan is the record of what was planned, so it stays.
- Backlog placement: (l) under "Waits on the user" (phase 6 on the Nova, beside the check 16 line); (i) under "Waits
  on a named plan" → the core options plan (the core reader's next change, as existing lines name it); (m) under
  "Waits on a named plan" → the next plan that touches step.py or appdata.py, as its first commit; the
  `savefile_directory` line and (a)-(h), (j), (k) under "Anyone, when passing", at the top of that section.

## Progress
- 2026-11-09 03:36 CST: findings 1-4 edited: validate.py (`level`, the folders refusal), test_validate.py (new test),
  step.py (`_layered` note gated by `_with_settings`, new text, docstring), test_settings_step.py (three-config test),
  settings.md, writing.md (three places), configuration.md, spec.md. `tests/test_validate.py` and the no-facts test
  pass on 3.13; full suites not run yet.
- 2026-11-09 03:38 CST: plan steps ticked (39); 14 backlog lines added (1 user, 2 named plan, 11 anyone). Full
  suite: 3.13 `1208 passed, 1 skipped`; 3.11 (`--isolated`) `1208 passed, 1 skipped`.

## Open / blocked
- Nothing of this wave's own. Every parked item from the final review is a line in `tasks/backlog.md`.
