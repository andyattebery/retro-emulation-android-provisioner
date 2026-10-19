# Phase 3, WatermelonDS's routes: a design view

**Decided (user, 2026-10-19):** Q1 by_hand ("by_hand for now"); the mirror is a backlog line for the gate.

What this is: the lines proposed for `src/reap/data/apps/watermelonds.yaml`, one question, and the facts with where
each was checked. Line numbers are in `src/reap/data/apps/watermelonds.scan.json` at `main` `1d6daa6` (0.8.0.rc3);
source facts are from `tasks/2026-10-16-watermelonds-research.md` (rc2) and `tasks/2026-10-17-watermelonds-rc3-facts.md`,
and the labels below were read from the scanner's git cache at rc3 (`res/values/strings.xml`, `res/xml/pref_input.xml`).

## The case set

| | |
|---|---|
| settings a route can take | 8: the 7 hotkeys and `controls.layout`. The 4 `folders.*` take no line: the ROM folders, saves and both BIOS places move by Android's picker (the DSi one from the profiles dialog), `states` by a private preference (lines 8–16) |
| own-keys files | 4, all private SharedPreferences. adb can't write any, so no `file` route |
| where the hotkeys and binds live | `files/controller_config.json`, private, not in the stored scan. 12 frontend actions: melonDS's 8 plus Fast Forward (Hold), Cycle layout, Exit game, Take screenshot; a bind may be a key, an axis or a two-button chord (scanning.md's WatermelonDS row; the rc3 run) |
| `input` | `autodetect: by_keycode`, `modifier: null` (line 18); the default map is melonDS's, DS A on `BUTTON_B` |
| other routes | the exported `ReleaseStateCommandReceiver` (an `automation` candidate) writes 12 preference keys, none of them a setting of reap's; the settings mirror (`save_internal_config_as_file`) writes and restores `melonDualDS.opts`, which carries `controllerConfig`, so it is an `import` candidate for the hotkeys and the layout (research F) |

## Proposed `watermelonds.yaml`

```yaml
# watermelonds's mapping (docs/topics/scanning.md#the-two-files-for-each-app).
reviewed: {"release": "0.8.0.rc3", "commit": "9bd6a0db59f944cda961e1df7f6e692eb6d4e65b", "version": "0.8.0.rc3"}
first_run: {asks: nothing, checked_on: "0.8.0.rc3"}
chords: {takes: true, checked_on: "0.8.0.rc3"}
settings:
  hotkeys.menu:         {route: by_hand, where: "Settings > Input > Key mapping: Pause"}
  hotkeys.save_state:   {route: by_hand, where: "Settings > Input > Key mapping: Quick Save"}
  hotkeys.load_state:   {route: by_hand, where: "Settings > Input > Key mapping: Quick Load"}
  hotkeys.fast_forward: {route: by_hand, where: "Settings > Input > Key mapping: Fast Forward (Toggle)"}
  hotkeys.exit:         {route: by_hand, where: "Settings > Input > Key mapping: Exit game"}
  controls.layout:      {route: by_hand, where: "Settings > Input > Key mapping: A, B, X, Y",
                         values: {xbox: "A on the south button, B east, X west, Y north", nintendo: "WatermelonDS's default map (A east, B south, X north, Y west)"}}
```

## The lines, one by one

| setting | WatermelonDS has | match |
|---|---|---|
| `hotkeys.modifier` | no modifier key; chords instead | no line: with `chords: true`, writing.md writes (here: tells) each action as the modifier and its button together, so the default `select` works, unlike melonDS |
| `hotkeys.menu` | Pause (`strings.xml:585`) | as melonDS (the user's Q1 there) |
| `hotkeys.save_state`, `hotkeys.load_state` | Quick Save, Quick Load (`:594-595`) | certain |
| `hotkeys.fast_forward` | Fast Forward (Toggle) (`:586`); Fast Forward (Hold) (`:587`) is the hold | certain: the toggle, as for RetroArch; here the fork names both |
| `hotkeys.exit` | Exit game (`:1149`) | certain by name; new in the fork |
| `hotkeys.show_fps` | no action; `fps_counter_position` (line 61) is a display setting | no line |
| `controls.layout` | the default map is `nintendo`; rebinding A, B, X, Y in Key mapping | by hand, as melonDS (the user's Q2 there) |

The screen path: Settings › Input (`strings.xml:449`) › Key mapping (`:451`, `pref_input.xml:7-8`, which opens
`InputSetupActivity`; rc3 facts F7).

## Question

**Q1. `by_hand` now, or the settings mirror as a provisional `import`?** A setting has one route. The mirror is the one
path that could set WatermelonDS's hotkeys and binds from a file: reap would write `melonDualDS.opts` into the ROM or
saves folder, and you'd turn the mirror switch on or re-pick the folder, and tap Restore in the dialog. Against it:
the restore merges every setting in the file and replaces all cheats; the switch is off by default; the dialog
appears only on a folder pick or when the switch goes on; none of it is checked on a device (research F, open
question 4). Recommended: `by_hand` lines, which work today and read like melonDS's, and a backlog line for the gate
naming the mirror as WatermelonDS's import candidate, so the count sees it without a line that can't be used yet.
The alternative writes `{route: import, file: melonDualDS.opts, start: tap}` on the six lines for the gate to count
and loses the by-hand instructions until the gate decides.

## Facts, with where each was checked

| fact | value | checked |
|---|---|---|
| `first_run.asks` | `nothing` | as melonDS: no forced screen, no storage permission (research B, D); nothing reap writes depends on it |
| `chords.takes` | `true` | the rc3 run (scanning.md's row: "each a key, an axis or a two-button chord"); rc2's research E said none, and rc3 changed it |
| `binds`, `unbound` | absent | no binds file in the scan; no file route for a button setting |

## Changes that come with the lines

| file | change |
|---|---|
| `src/reap/data/apps/watermelonds.yaml` | the lines above |
| `docs/topics/writing.md` | Hotkeys: WatermelonDS's five hotkeys are by hand and it takes chords (also closing the rc3 backlog line that writing.md didn't say so) |
| `docs/spec.md` | Status: all five mappings have their routes |
| `tasks/backlog.md` | the gate: the mirror as WatermelonDS's import candidate; phase 6: the six instructions on the Thor |

## Enforced, or convention

| | |
|---|---|
| each line names a setting, a known route and non-empty `where`; `values` names the enum's values | **enforced**: `load_mapping`, `check_mapping` |
| a release that renames an action | **not seen**, as melonDS: a by_hand route names no key |
| chords, the default map and the screen path | **convention** until phase 6; `checked_on` says when someone last looked |
