# phase 3: PPSSPP's routes

## Status: Done
Started: 2026-10-18 23:21 CDT · Updated: 2026-10-18 23:32 CDT
PPSSPP's mapping written (5 hotkey routes, face binds, first_run pick, chords, `unbound: ""`, the PSP refusal); the
`ppsspp_binding` encoder named. 804 passed on both Pythons. Committed on "commit and continue".

## Goal
Phase 3 of plans/2026-10-13-app-configuration.md, second app: PPSSPP's mapping lines in
`src/reap/data/apps/ppsspp.yaml` (hotkeys, `controls.layout`, `first_run`, `chords`, `binds`, `unbound`), by the
RetroArch run's method (tasks/2026-10-18-phase-3-retroarch-routes.md): a design view, the uncertain lines as
questions, then the lines on the user's answers.

## Decisions
- **`hotkeys.menu` → `Pause`, `hotkeys.fast_forward` → `Fast-forward`** (user: "1 and 2, your recs are fine"): the
  names name the settings; hold-vs-toggle and "opens the menu" are phase 6 device checks (backlog).
- **The encoder is `ppsspp_binding`,** one name per form (scanning.md's rule); the app's name is in it because the
  form is PPSSPP's own, unlike `keycode`, which several apps share.
- **`unbound: ""`:** PPSSPP reads an empty value as no mapping and drops the line on save; impl-08 compares an absent
  key as equal (backlog).
- **Only the four face slots in `binds`,** written for `xbox` (the RetroArch ruling): PPSSPP's two default maps agree
  on the d-pad, shoulders, Start/Select and the left stick and differ only on the face buttons.
- **No line for `hotkeys.modifier` or `hotkeys.show_fps`:** no modifier key, no FPS action.

## Progress
- 2026-10-18 23:21 CDT — task file created; reading begins.
- 2026-10-18 23:24 CDT — read: ppsspp.scan.json's places, input and the 68 controls.ini keys by grep; the ppsspp.ini
  keys near the settings' meanings; tasks/2026-10-15-ppsspp-research.md C (binding encoding, the 36 actions, chords,
  no modifier, no swap key, the Retroid default map), D (the first-run pick); the two PPSSPP backlog lines. Found:
  Save State, Load State, Exit App certain by name; Pause (menu) and Fast-forward (hold vs SpeedToggle) are
  questions; no FPS action (iShowStatusFlags is a setting); a new encoder `ppsspp_binding` is needed; `unbound: ""`
  since PPSSPP deletes an empty-valued key on save. Design view written; the proposed mapping passes
  `check_mapping` in a scratch copy with the encoder stubbed as keycode (5 routes, 9 keys used).

- 2026-10-18 23:30 CDT — the user: "yes, 1 and 2, your recs are fine". Written: ppsspp.yaml, `ppsspp_binding` in
  `ENCODERS`, scanning.md's encoder list, spec Status, two backlog lines (impl-08's absent-key rule and the encoder's
  trigger form; phase 6's device checks). 804 passed, 1 skipped on 3.13 and 3.11; `reap-scan apps scan ppsspp
  --reviewed` reproduces the stored scan.

- 2026-10-18 23:32 CDT — committed on "commit and continue".

## Open / blocked
- Nothing. Next app: ES-DE. The two backlog lines from this run are in tasks/backlog.md.
