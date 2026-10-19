# Phase 3, PPSSPP's routes: a design view

**Decided (user, 2026-10-18):** Q1 `Pause`, Q2 `Fast-forward` ("your recs are fine"); Q3–Q5 followed from earlier
rulings (the user: "some of those aren't questions").

What this is: the lines proposed for `src/reap/data/apps/ppsspp.yaml`, the uncertain ones as questions, and the
per-app facts with where each was checked. Written for the user to decide on. Line numbers are in
`src/reap/data/apps/ppsspp.scan.json` at `main` `c50d5ad` (v1.20.4); source line numbers (`KeyMap.cpp:…`) are from
the scanner research, `tasks/2026-10-15-ppsspp-research.md`, read at the same release. No PPSSPP key has a `label`
(backlog), so every match is by key name.

## The case set

| | |
|---|---|
| settings a route can take | 8: the 7 hotkeys and `controls.layout`. The 4 `folders.*` take no line: PPSSPP has no `roms` or `bios` place, and its `saves` and `states` are fixed inside the memstick (`PSP/SAVEDATA`, `PSP/PPSSPP_STATE`, lines 14–15), which `data_folder` moves |
| own-keys files | 2: `ppsspp.ini` (817 keys), `controls.ini` (68 keys, one section `[ControlMapping]`, all of type `binding`) |
| the hotkey candidates | the 36 actions among `controls.ini`'s 68 names: 24 are PSP buttons, 8 stick directions |
| `input` | `autodetect: by_keycode`, `modifier: null` (line 16) |
| a `binding` value | `<device>-<code>` inputs, `:` joins a chord, `,` separates alternatives; device 10 is the first pad; a code of 4000 or more is an axis direction, `4000 + axis*2 + (1 if negative)` (scanning.md's `binding` row; research C) |

## Proposed `ppsspp.yaml`

```yaml
# ppsspp's mapping (docs/topics/scanning.md#the-two-files-for-each-app).
reviewed: {"release": "v1.20.4", "commit": "fa50bb1976065c4f8b1b47af227d367fe9771555", "version": "v1.20.4"}
first_run: {asks: pick, checked_on: "v1.20.4"}
chords: {takes: true, checked_on: "v1.20.4"}
unbound: ""
binds:
  file: controls.ini
  encoder: ppsspp_binding
  slots: {south: [ControlMapping, Cross], east: [ControlMapping, Circle], west: [ControlMapping, Square], north: [ControlMapping, Triangle]}
data_folder: {refuse: [{named: PSP, why: "PPSSPP treats a folder named PSP as the PSP folder itself and moves every path beneath it up a level"}]}
settings:
  hotkeys.menu:         {route: file, file: controls.ini, key: [ControlMapping, Pause], encoder: ppsspp_binding}
  hotkeys.save_state:   {route: file, file: controls.ini, key: [ControlMapping, Save State], encoder: ppsspp_binding}
  hotkeys.load_state:   {route: file, file: controls.ini, key: [ControlMapping, Load State], encoder: ppsspp_binding}
  hotkeys.fast_forward: {route: file, file: controls.ini, key: [ControlMapping, Fast-forward], encoder: ppsspp_binding}
  hotkeys.exit:         {route: file, file: controls.ini, key: [ControlMapping, Exit App], encoder: ppsspp_binding}
```

## The lines, one by one

| setting | key (line) | match |
|---|---|---|
| `hotkeys.modifier` | no line | PPSSPP has no modifier key (`input.modifier: null`). It takes chords (below), so writing.md's hotkeys table writes each action as the modifier and its button together, and the modifier itself has nothing to be written to |
| `hotkeys.menu` | `Pause` (53) | **Q1** |
| `hotkeys.save_state` | `Save State` (68) | certain |
| `hotkeys.load_state` | `Load State` (48) | certain |
| `hotkeys.fast_forward` | `Fast-forward` (42) | certain by name; **Q2** on what it does |
| `hotkeys.exit` | `Exit App` (41) | certain: quits PPSSPP, the same choice as RetroArch's `input_exit_emulator_btn` |
| `hotkeys.show_fps` | no line | none of the 36 actions names FPS or speed display. `Graphics.iShowStatusFlags` (476, an `int`) is the on-screen counters, a setting not a hotkey; `plan` notes the setting as one PPSSPP can't express |
| `controls.layout` | no line; through `binds` | no key swaps the face buttons (research: `SystemParam.ButtonPreference`, 611, is the PSP system's confirm button, Cross or Circle, not a pad swap) |

## Questions

**Q1. `hotkeys.menu` → `Pause`?** settings.md: "opens the app's menu". PPSSPP's in-game menu is its pause screen, and
`Pause` opens it; `Pause (no menu)` (54) pauses without it. The name says pause, not menu, so by the rule this is
yours. Recommended: `Pause`.

**Q2. `Fast-forward` or `SpeedToggle`?** settings.md: "turns fast-forward on and off", and for RetroArch that
wording picked the toggle over the hold. PPSSPP has `Fast-forward` (42), `SpeedToggle` (72), `Alt speed 1`/`2`
(19–20) and `Analog speed` (26). The scanner research didn't record which of them hold and which toggle; the
stored scan can't say. Recommended: `Fast-forward`, the one whose name names the setting. If you want
toggle-vs-hold settled, that's a device check in phase 6, not a source read now.

**Q3. A new encoder, `ppsspp_binding`.** The `keycode` encoder writes a bare number; PPSSPP writes `10-<keycode>`,
with `:` for a chord and `4000 + axis*2 (+1)` for an axis direction. That's a form of its own, so by scanning.md's
rule it's one new `ENCODERS` name. The existing names are value forms (`text`, `keycode`, `device_name`); this one is
PPSSPP's own form, so the app's name is in it, as the design view for impl-07 foresaw ("PPSSPP's `<device>-<code>`
bindings or Dolphin's bind expressions"). Its meaning goes in scanning.md's list; its code is impl-08's. With
`chords: true`, the encoder writes a hotkey as `10-<modifier>:10-<button>`, and with `modifier: none` as
`10-<button>`. Recommended: add it.

**Q4. `unbound: ""`.** PPSSPP's reader takes an empty value as "no mapping" (`KeyMap.cpp:818-852`), and its writer
drops a name with no mapping, so after PPSSPP next saves, the line is gone (`IniFile.cpp:261-266`). reap's compare
then has to treat an absent key as equal to `""`, or a second `plan` lists it again. That's an impl-08 rule
(backlog line). Recommended: `""`, with the note.

**Q5. `controls.layout` through `binds`, written for `xbox`.** PSP's face is positional: Cross south, Circle east,
Square west, Triangle north. Under `xbox` the slots say that. Under `nintendo`, the four face slots swap, so Cross
goes east. Two things to know:
- PPSSPP picks a default map by the device's model, once, when there's no `controls.ini`: any `Retroid:` device gets
  Cross on `BUTTON_B` and Circle on `BUTTON_A`, the generic map the other way round (`KeyMapDefaults.cpp:205-261`).
  On the Nova and the RP5 that puts Cross east, which is the `nintendo` layout, and it's the reason reap writes
  PPSSPP's face binds on every model: `by_keycode` detection doesn't get the positions right by itself (the backlog
  already has "PPSSPP's Retroid default map on reap's models" as a device check).
- PPSSPP binds the d-pad, L1/R1, Start/Select and the left stick the same way in both maps, so only the four face
  slots are proposed, as for RetroArch. The triggers: both maps bind `Fast-forward` to R2 and `Pause` to L2, which
  reap's hotkey lines overwrite.

Recommended: as proposed.

## Facts, with where each was checked

| fact | value | checked |
|---|---|---|
| `first_run.asks` | `pick` | research D: on SDK 30 and above, a fresh install shows the memstick screen first, "Create or Choose a PSP folder" (Android's folder picker) or "Skip for now". The target models are Android 13. The `data` place's `moved_by` has both (line 10) |
| `chords.takes` | `true` | research: `ControlMapper` requires every input of a `:` chord to be down (`Core/ControlMapper.cpp:378-400`); `Control.AllowMappingCombos` (115) only gates the mapping screen, not the file |
| `unbound` | `""` | `KeyMap.cpp:818-852`, `IniFile.cpp:261-266`, as Q4 |
| `data_folder.refuse` | as shipped | impl-07, Task 4 |

## Changes that come with the lines

| file | change |
|---|---|
| `src/reap/data/apps/ppsspp.yaml` | the lines above |
| `src/reap/appdata.py` | `ENCODERS` gains `ppsspp_binding` |
| `docs/topics/scanning.md` | the encoder list gains its meaning |
| `docs/spec.md` | Status: PPSSPP's routes |
| `tasks/backlog.md` | impl-08: an absent `controls.ini` key equals `unbound: ""`; the encoder's axis form needs the controller facts to say whether a trigger is a key or an axis (the same open as RetroArch's) |

## Enforced, or convention

| | |
|---|---|
| every key, slot and encoder named exists | **enforced**: `check_mapping` in the shipped-data test |
| `unbound` present, since file routes serve button settings | **enforced**: `check_mapping` |
| a release that drops a used key is Broken | **enforced**: `uses()` covers 5 route keys and 4 slot keys; `reap-scan apps scan ppsspp --reviewed` |
| the name matches (Q1, Q2) | **convention**: your answers |
| the chord, first-run, unbound and default-map facts | **convention** until phase 6; `checked_on` says when someone last looked |
