# phase 3: WatermelonDS's routes

## Status: Done
Started: 2026-10-19 00:40 CDT · Updated: 2026-10-19 08:43 CDT
WatermelonDS's mapping written: six by_hand lines, `chords: true`, `first_run: nothing`. 807 passed on both Pythons.
Committed on "commit"; the five scanned apps' mappings now have their routes.

## Goal
Phase 3 of plans/2026-10-13-app-configuration.md, fifth and last app: WatermelonDS's mapping lines in
`src/reap/data/apps/watermelonds.yaml`, by the earlier runs' method (melonDS's is the nearest: private preferences,
private binds). The open items: which settings its twelve actions can take by hand, whether its exported broadcast
receiver and settings mirror are worth recording as provisional `automation`/`import` candidates for the gate,
`first_run`, and `controls.layout`.

## Decisions
- **by_hand for the five hotkeys and `controls.layout`** (user: "by_hand for now"); the settings mirror is recorded as
  the import candidate in the backlog for the gate, not as a line, since a setting takes one route.
- **`chords: true`:** rc3's binds take two-button chords (the rc3 run; scanning.md's row), so the default modifier
  works and the instruction names Select and the button together. rc2's research said no chords; rc3 changed it.
- **`hotkeys.exit` → Exit game,** new in the fork, certain by name; `fast_forward` → Fast Forward (Toggle), the toggle
  as for RetroArch (the fork also has the Hold).
- **Labels read from rc3's source** in the scanner's cache (`strings.xml:449, 451, 585-595, 1149`; `pref_input.xml:7-8`),
  not from memory.

## Progress
- 2026-10-19 00:40 CDT — task file created; reading begins.
- 2026-10-19 00:42 CDT — read: watermelonds.scan.json (places, input, the 139 keys); the rc2 research's E (input) and F (the
  receiver's 12 keys, the hidden backup, the settings mirror); the rc3 facts' F7 (the input screen) and F11 (the
  receiver unchanged); the rc3 backlog lines; scanning.md's WatermelonDS row (12 actions, chords). `reap-scan apps
  scan watermelonds --reviewed` filled the cache and reproduced the stored scan; labels read there at rc3: Input,
  Key mapping, Pause, Fast Forward (Toggle)/(Hold), Quick Save, Quick Load, Exit game. Found: five hotkeys match an
  action by label (exit is new in the fork), `chords: true`, the receiver writes none of reap's settings, the mirror
  carries `controllerConfig` and is the only import candidate. Design view written with one question.

- 2026-10-19 07:46 CDT — the user: "by_hand for now". Written: watermelonds.yaml, spec Status (all five mappings have
  their routes), writing.md's hotkeys bullet (melonDS and WatermelonDS by hand; the fork's chords, which closes half of
  the rc3 docs backlog line), two backlog lines (the gate: the mirror; phase 6: the Thor). 807 passed, 1 skipped on
  3.13 and 3.11.

- 2026-10-19 08:43 CDT — committed on "commit". Phase 3's five-app pass: 13 file routes, 11 by_hand, 0 import, 0 automation
  (tabulated from the shipped mappings with `appdata.Apps()`); two candidates in the backlog for the gate.

## Open / blocked
- Nothing in this run. Phase 3 by the 2026-10-13 plan still has the 24 default cores' scans, the other standalone
  apps' scanners, and the Nova probe before the gate.
