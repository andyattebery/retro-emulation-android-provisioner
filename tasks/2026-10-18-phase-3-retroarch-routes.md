# phase 3: RetroArch's routes

## Status: Done
Started: 2026-10-18 21:39 CDT · Updated: 2026-10-18 23:19 CDT
RetroArch's mapping complete (7 hotkey routes, binds, first_run, chords, `unbound: nul`); the `unbound` field added
to the schema; test line 445 deleted. 804 passed on both Pythons. Committed on the user's word.

## Goal
Phase 3 of plans/2026-10-13-app-configuration.md, first app: RetroArch's mapping lines in
`src/reap/data/apps/retroarch.yaml` — a route for each of the 12 non-device settings, plus `first_run`,
`chords` and `binds` where reap writes them. Interactive with the user: a short design view first, the
uncertain lines as questions (handoff in tasks/2026-10-16-impl-07-settings.md).

## Decisions

- **`hotkeys.exit` → `input_exit_emulator_btn`** (user, 2026-10-18: "yeah exit and quit_press_twice should be
  documented someplace so it can be overwritten easily"): documented as "Exit in RetroArch" in settings.md's
  Hotkeys, beside "Select in RetroArch", with the raw-key example (validated with `reap config show`).
- **Bind slots are written for `xbox`; `nintendo` swaps the four face slots** (user: "yeah write them for xbox").
  scanning.md's `binds` row says so, and its example, which showed the RetroPad's own layout, now matches.
  Rejected: slots in the app's own layout plus a `binds.layout` field.
- **The shipped-data test's `uses() == set()`** pinned "no routes yet"; replaced by "every used key is a stored
  key exactly", then deleted (user: "delete"): line 444's `check_mapping` already refuses a missing or
  misspelt key.
- **`unbound` is a per-mapping field, not per-line `values` or an app-only encoder** (user, 2026-10-18, after
  "i don't understand why this is a retroarch specific issue"): `none` belongs to the `button` type, so every app
  needs it; only the word is the app's. Required exactly when a file route serves a button setting, so a stale
  `unbound` (no such route) is refused too, like a refusal on an app whose data folder can't move.

## Progress
- 2026-10-18 21:39 CDT — task file created from the handoff; reading begins.
- 2026-10-18 21:47 CDT — read: spec (Status, Terms, 12–14), settings.md, scanning.md, writing.md, the impl-07 design
  view, appdata.py's mapping schema and `check_mapping`, the 2026-10-13 plan's Phases, retroarch.md's settings note,
  devices.md Controllers and checks 3/7, the backlog. Grepped retroarch.scan.json: 0 of 5,541 keys have a `label`,
  so every match is by name. Six hotkey lines certain by name; `hotkeys.exit` (exit_emulator vs close_content),
  `controls.layout` (no game swap key; through binds; which layout the slots are in) and `none` → `nul` are
  questions. Trigger finding: device_specs.yaml records the Nova/RP5/Thor triggers as axes, the 104/105 keycodes
  are the key layout's answer (lines 83, 147, 244), so `fast_forward: r2` may need RetroArch's `_axis` key.
  The proposed mapping passes `load_mapping` + `check_mapping` in a scratch copy (7 routes, 11 keys used). No RetroArch
  source cache under `var/sources/` in this checkout, so source facts in the questions (nul, bind precedence over
  autoconfig, the menu reading RetroPad buttons) are labelled unverified, for the device in phase 6.

- 2026-10-18 22:04 CDT — the user answered Q1 and Q2 and asked about Q3 (does `none` write a bunch of nulls?
  answered: only a hotkey set to `none`, only when the file differs; skipping would leave an earlier bind in place).
  Written: spec Status (RetroArch's routes), settings.md "Exit in RetroArch", scanning.md's binds row and example,
  `retroarch.yaml` without `values`, the test change. 803 passed, 1 skipped on 3.13 and 3.11;
  `reap-scan apps scan retroarch --reviewed` reproduces the stored scan, exit 0. Backlog: the triggers line and the
  phase 6 device-facts line added.

- 2026-10-18 23:09 CDT — Q3 reframed with the user: `none` is a value of the `button` type, so every app that takes a button
  must say how it writes it; my RetroArch-only framing (per-line `values` or a RetroArch encoder) missed that. The
  gap is in the mapping schema. Recommended: one `unbound` field per mapping, required by `check_mapping` when the
  mapping writes a button key.

- 2026-10-18 23:15 CDT — the user's go on `unbound` ("yes", after agreeing the rule is for file routes serving button
  settings). `Mapping.unbound`, `_MAPPING_BLOCKS`, `_unbound` in load_mapping; `check_mapping` requires it exactly
  when a file route serves a button setting and refuses `values` naming `none` there; scanning.md's field table row
  and example; writing.md's Hotkeys bullet; `unbound: nul` in retroarch.yaml; four test assertions. 804 passed,
  1 skipped on 3.13 and 3.11; `--reviewed` scan reproduces.

- 2026-10-18 23:19 CDT — "1. delete 2. commit": test line 445 deleted, 804 passed, 1 skipped on both Pythons; committed.

## Open / blocked
- Nothing. Next app: PPSSPP (its own task file). The two backlog lines from this run are in tasks/backlog.md.
- Not committed; commit waits on the user's word.
