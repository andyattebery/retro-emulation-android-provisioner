# phase 3: melonDS's routes

## Status: Done
Started: 2026-10-18 23:36 CDT · Updated: 2026-10-19 00:40 CDT
melonDS's mapping written: five by_hand lines (four hotkeys, controls.layout) under Settings > Input > Key mapping;
`Route` refuses empty where/intent/actions. 807 passed on both Pythons. Committed on "commit then continue".

## Goal
Phase 3 of plans/2026-10-13-app-configuration.md, fourth app: melonDS's mapping lines in
`src/reap/data/apps/melonds.yaml`, by the earlier runs' method. melonDS keeps every key in private SharedPreferences
(scanning.md's starting facts), so its routes are by hand or provisional candidates for the gate; the open items are
which settings it can express at all, `first_run`, `chords`, and whether any `by_hand` line is worth writing.

## Decisions
- **by_hand lines for the four hotkeys melonDS has, and for `controls.layout`** (user: "write by_hand and look at the
  file"): a private file the scan doesn't hold has no file route; by_hand is what settings.md names for private keys.
  writing.md's one-note sentence now says melonDS's four are by hand and keeps the note for WatermelonDS.
- **The `where` label read from source, not guessed** (user: "look at the file"): `pref_input.xml:6-10` →
  `@string/key_mapping` = "Key mapping", under the "Input" screen; fetched through `reap-scan apps scan melonds
  --reviewed`, which filled the scanner's git cache, then `git show`.
- **`Route` now refuses an empty `where`, `intent`, `file`, `start`, `check` or action** (the backlog line said to do
  it with the first by_hand route; the line is removed).
- **`first_run: nothing`,** from source (no forced screen, no storage permission); nothing reap writes depends on it.

## Progress
- 2026-10-18 23:36 CDT — task file created; reading begins.
- 2026-10-18 23:39 CDT — read: melonds.scan.json (places, input, all 60 keys); the research's Decisions, D (no data folder, the
  pickers, the ROM folder), E (input: the 8 actions, the default map, no modifier/chords), I (open questions and
  their recommendations); writing.md's hotkeys section; the melonDS backlog lines. Found: both own-keys files are
  private, so no file route; the 8 hotkey actions live in `controller_config.json`, private and not stored; four
  settings match an action by label (Pause, Quick Save, Quick Load, Fast Forward (Toggle)); no exit, no FPS hotkey;
  the default map is the `nintendo` layout. Design view written with two questions: by_hand lines for the four
  hotkeys (writing.md:238-241 currently says one note), and controls.layout by hand. The Key mapping row's label
  isn't in the research. The first by_hand route brings the backlog's "refuse empty where" change.

- 2026-10-18 23:43 CDT — the user: "write by_hand and look at the file". The scan `--reviewed` fetched melonDS 2.0.1
  into `var/sources/github.com/rafaelvcaetano/melonDS-android` (and reproduced the stored scan); `pref_input.xml` and
  `strings.xml` read there: "Key mapping" under "Input". Written: melonds.yaml (five by_hand lines), `Route`'s
  non-empty rule with three test cases, writing.md's hotkeys bullet, spec Status, the backlog (the empty-where line
  removed; a phase 6 line added), the design view's decision header. 807 passed, 1 skipped on 3.13 and 3.11.

- 2026-10-19 00:40 CDT — committed on "commit then continue".

## Open / blocked
- Nothing. Next app: WatermelonDS, the last of the five. The backlog line from this run is in tasks/backlog.md.
