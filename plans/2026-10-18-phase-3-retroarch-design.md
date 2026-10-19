# Phase 3, RetroArch's routes: a design view

**Decided (user, 2026-10-18):** Q1 `input_exit_emulator_btn`, with `quit_press_twice` documented in settings.md so
it's easy to override; Q2 the slots are written for `xbox`. Q3, reframed by the user ("i don't understand why this is a retroarch specific issue"): `none` is a value
of the `button` type, so every app with a file route for a hotkey has to write "no button", and only the spelling is
the app's. Neither option below was right (per-line `values` repeats the app's one word; an app-only encoder breaks
"one encoder per value form"). Built: a per-mapping `unbound` field (`unbound: nul`), which `check_mapping` requires
exactly when a file route serves a button setting, and refuses `values` naming `none` on such a route.

What this is: the lines proposed for `src/reap/data/apps/retroarch.yaml`, the uncertain ones as questions, and
the per-app facts with where each was checked. Written for the user to decide on. Line numbers are in
`src/reap/data/apps/retroarch.scan.json` at `main` `b14128f` (v1.22.2). No key of RetroArch's stored scan has a
`label` (0 of 5,541), so every match below is by key name.

## The case set

| | |
|---|---|
| settings a route can take | 12: 7 `hotkeys.*`, `controls.layout`, 4 `folders.*` (the 2 `device.*` take none) |
| `folders.*` | no line: they reach RetroArch through its places (`bios`, `saves`, `states` are moved by `system_directory`, `savefile_directory`, `savestate_directory`); RetroArch has no `roms` place |
| that leaves | 8: the 7 hotkeys and `controls.layout` |
| own-keys file | 1: `retroarch.cfg` |
| `input` | `autodetect: by_name`, `modifier: input_enable_hotkey` (line 26) |
| each hotkey action | six keys: `input_<action>` (keyboard), `_axis`, `_axis_label`, `_btn`, `_btn_label`, `_mbtn` |

## Proposed `retroarch.yaml`

```yaml
# retroarch's mapping (docs/topics/scanning.md#the-two-files-for-each-app).
reviewed: {"release": "v1.22.2", "commit": "69a4f0ea1e8aaf442ae4858f2e7f2b31a1776576", "version": "1.22.2"}
first_run: {asks: nothing, checked_on: "1.22.2"}
chords: {takes: false, checked_on: "1.22.2"}
binds:
  file: retroarch.cfg
  encoder: keycode
  slots: {south: [input_player1_a_btn], east: [input_player1_b_btn], west: [input_player1_x_btn], north: [input_player1_y_btn]}
settings:
  hotkeys.modifier:     {route: file, file: retroarch.cfg, key: input_enable_hotkey_btn, encoder: keycode, values: {none: nul}}
  hotkeys.menu:         {route: file, file: retroarch.cfg, key: input_menu_toggle_btn, encoder: keycode, values: {none: nul}}
  hotkeys.save_state:   {route: file, file: retroarch.cfg, key: input_save_state_btn, encoder: keycode, values: {none: nul}}
  hotkeys.load_state:   {route: file, file: retroarch.cfg, key: input_load_state_btn, encoder: keycode, values: {none: nul}}
  hotkeys.fast_forward: {route: file, file: retroarch.cfg, key: input_toggle_fast_forward_btn, encoder: keycode, values: {none: nul}}
  hotkeys.exit:         {route: file, file: retroarch.cfg, key: input_exit_emulator_btn, encoder: keycode, values: {none: nul}}
  hotkeys.show_fps:     {route: file, file: retroarch.cfg, key: input_fps_toggle_btn, encoder: keycode, values: {none: nul}}
```

## The lines, one by one

| setting | key (line) | match |
|---|---|---|
| `hotkeys.modifier` | `input_enable_hotkey_btn` (1149) | certain: the name, and the stored scan's `input.modifier` |
| `hotkeys.menu` | `input_menu_toggle_btn` (1215) | certain |
| `hotkeys.save_state` | `input_save_state_btn` (4930) | certain |
| `hotkeys.load_state` | `input_load_state_btn` (1208) | certain |
| `hotkeys.fast_forward` | `input_toggle_fast_forward_btn` (4987) | certain: settings.md defines it as "turns fast-forward on and off", which is the toggle; `input_hold_fast_forward_btn` (1191) is the hold |
| `hotkeys.show_fps` | `input_fps_toggle_btn` (1161) | certain |
| `hotkeys.exit` | `input_exit_emulator_btn` (1155) or `input_close_content_btn` (1100) | **Q1** |
| `controls.layout` | no line; through `binds` | **Q2** |

## Questions

**Q1. `hotkeys.exit`: quit RetroArch, or close the game?** settings.md says "leaves the game", and both keys do:

- `input_exit_emulator_btn` (1155) quits RetroArch. Launched from ES-DE, that returns to ES-DE. `quit_press_twice`
  (5328) defaults to `true`, so it takes two presses.
- `input_close_content_btn` (1100) closes the game and leaves RetroArch at its menu. `quit_on_close_content`
  (5327, an int) can make it quit as well.

Recommended: `input_exit_emulator_btn`, since reap's systems launch RetroArch per game from ES-DE. Both side keys
stay raw keys you can set.

**Q2. `controls.layout`, and which way round the bind slots are written.**

- No key names the game's face buttons. The one swap key is `menu_swap_ok_cancel_buttons` (5139, default `true`),
  and its name says it swaps the *menu's* OK and Cancel. By the rule, it gets no line.
- So `controls.layout` goes through `binds`, as writing.md says for an app with no swap key ("swaps the app's four
  face-button binds"). That needs a decision the docs leave open: **which layout the slots are written in.**
  Proposed: the slots say where each key goes under `xbox`, and `nintendo` swaps the four face slots. So under
  the default, RetroPad A (`input_player1_a_btn`) gets the south button's keycode.
- What follows, from my understanding of RetroArch rather than from the stored scan (to check on the device in
  phase 6):
  - the RetroPad is Nintendo-shaped (A east, B south), so the default `xbox` means reap rewrites RetroArch's four
    face binds on every model, and every core's buttons move with them. For a core whose console isn't laid out
    like a SNES pad (Genesis, Neo Geo), that's the RetroPad swap all the same; `cores.<core>.settings.controls.layout`
    is the way out;
  - a bind written in `retroarch.cfg` beats the autoconfig profile RetroArch picks by the pad's name;
  - the menu reads the same RetroPad buttons, so its OK and Cancel move with the swap. If they land the wrong way
    round, `apps.retroarch.raw.retroarch.cfg.menu_swap_ok_cancel_buttons` is the fix. A route can't carry it: a
    setting has one route, and `controls.layout`'s is `binds`.
- `docs/topics/scanning.md`'s example (line 309) shows the slots the other way round (`south: input_player1_b_btn`).
  It changes to match, and the `binds` row says which layout the slots are in.

Recommended: as proposed. The alternative writes the slots in the app's own layout and adds a field saying which
one that is (`binds.layout: nintendo`), so the step swaps only when the wanted layout differs.

**Q3. `none` for a button: `values: {none: nul}` on each hotkey line.** With `hotkeys.modifier: none`, reap has to
unbind `input_enable_hotkey_btn`, and RetroArch writes an unbound bind as `nul`. That form isn't in the stored scan
(no key has a `nul` default): it's my knowledge of `retroarch.cfg`, to confirm on the device. The `keycode`
encoder is defined as "the position's keycode on this model", so scanning.md's encoder list gains: where the route's
`values` has an entry for the value, that entry is written instead. That keeps `nul` as RetroArch's data in its
mapping, rather than in an encoder every app shares. Recommended: as proposed. The alternative is a RetroArch-only
encoder that owns `nul`.

## Facts, with where each was checked

| fact | value | checked |
|---|---|---|
| `first_run.asks` | `nothing` | devices.md checks 3 and 7, the Nova, 2026-10-12, RetroArch 1.22.2: after `pm grant`, the one launch and force-stop needed no tap and showed no storage prompt |
| `chords.takes` | `false` | the stored scan at 1.22.2: each action's `_btn` key holds one `button`; the two `*_gamepad_combo` keys (1217, 4874, `int`) pick from RetroArch's fixed combos for the menu and quit only. RetroArch has a modifier, so writing.md writes the modifier and each button either way |
| `binds` | the four face slots only | RetroArch detects the pad by name, so it needs binds only for `controls.layout` and for a model whose face buttons send the printed letter (the Thor, the DMG). A full binding (d-pad, sticks, triggers) isn't proposed |

## Not settled here: the triggers

The default `fast_forward: r2`. In the earlier probe (`retro-emulation-scripts/discovered/device_specs.yaml`), the
Nova's, RP5's and Thor's triggers were recorded as axes (`ABS_GAS` → axis 22, or 18 on the RP5 and Thor in the Xbox
arrangement: lines 82, 184-186, 281-283); the `105` keycode each entry lists for R2 is the key layout's answer, not
a press (lines 83, 147, 244). Only the DMG's notes say a trigger press sends both a keycode and an axis
(lines 337-339). If a trigger sends only an axis, `input_toggle_fast_forward_btn` can't
take it, and RetroArch's axis bind is `input_toggle_fast_forward_axis` (4985). A file route names one key.

Proposed: write the `_btn` route now, and leave it to impl-06's probe to say whether the triggers send a keycode. If
they don't, the route schema needs a second key for apps that keep a button and an axis bind per action. Backlog line.

## Changes that come with the lines

| file | change |
|---|---|
| `src/reap/data/apps/retroarch.yaml` | the lines above |
| `docs/spec.md` | Status: RetroArch's routes are written |
| `docs/topics/scanning.md` | the `binds` row and example say which layout the slots are in; the `keycode` encoder writes a `values` entry where there is one |
| `tasks/backlog.md` | the triggers line; the device checks behind Q2 and Q3 for phase 6 |

## Enforced, or convention

| | |
|---|---|
| every key, slot and encoder named exists in the stored scan and vocabularies | **enforced**: `check_mapping` in `test_every_shipped_stored_scan_and_mapping_loads` |
| a release that drops a used key is Broken | **enforced**: `uses()` covers the seven route keys and four slot keys; `reap-scan apps scan retroarch --reviewed` confirms it |
| the name match is right | **convention**: the rule, and your answers here |
| `first_run`, `chords`, `nul`, the bind precedence and the menu swap are true | **convention** until phase 6 on the device; `checked_on` says when someone last looked |
