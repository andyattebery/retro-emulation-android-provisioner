# Phase 3, melonDS's routes: a design view

**Decided (user, 2026-10-18):** Q1 and Q2 yes ("write by_hand and look at the file"). The row's label is "Key
mapping" (`res/xml/pref_input.xml:6-10` → `strings.xml:255`, under the "Input" screen, `pref_main.xml:41`, read
from the scanner's git cache at 2.0.1).

What this is: what melonDS's mapping can and can't say, two questions, and the lines that follow from each answer.
Line numbers are in `src/reap/data/apps/melonds.scan.json` at `main` `3383fd6` (2.0.1); source line numbers are from
the scanner research, `tasks/2026-10-15-melonds-research.md`, read at the same release.

## The case set

| | |
|---|---|
| settings a route can take | 8: the 7 hotkeys and `controls.layout`. The 4 `folders.*` take no line: `roms`, `saves` and both `bios` places move by Android's picker; `states` by a private preference (lines 8–14) |
| own-keys files | 2, both private SharedPreferences (`base: private`): `me.magnum.melonds_preferences.xml` (57 keys), `preferences-github.xml` (3). adb can't write either, so no `file` route can serve any setting |
| where the hotkeys and binds live | `files/controller_config.json`, private, **not in the stored scan** (the scanner run left it out until a route exists: research I.6). 8 frontend actions: Pause, Fast Forward (Toggle), Toggle Microphone, Reset, Swap Screens, Quick Save, Quick Load, Rewind (research E) |
| `input` | `autodetect: by_keycode`, `modifier: null` (line 16); no chords (`InputProcessor.kt:26-52`) |
| routes left | `by_hand` (needs only `where`), or the provisional `import`/`automation`. melonDS has neither an import (the backup is hidden in 2.0.1 and has no adb trigger, research F) nor a receiver (that's WatermelonDS's) |

## What each setting can do

| setting | melonDS has | route available |
|---|---|---|
| `hotkeys.modifier` | no modifier | none; writing.md's "neither" row: `plan` notes it, and `hotkeys.modifier: none` for melonDS binds each action alone |
| `hotkeys.menu` | `Pause` (opens the pause menu; default bind `BUTTON_MODE`) | `by_hand` |
| `hotkeys.save_state` | `Quick Save` | `by_hand` |
| `hotkeys.load_state` | `Quick Load` | `by_hand` |
| `hotkeys.fast_forward` | `Fast Forward (Toggle)` | `by_hand` |
| `hotkeys.exit` | no action | none |
| `hotkeys.show_fps` | no action; `fps_counter_position` (line 39) is a display setting, a raw key | none |
| `controls.layout` | no swap key; the default map is DS A ← `BUTTON_B`, B ← `BUTTON_A`, X ← `BUTTON_Y`, Y ← `BUTTON_X` (`DefaultControllerConfigurationFactory.kt:11-28`), which on a model whose keycodes follow position is A east: the `nintendo` layout | `by_hand`, rebinding A, B, X, Y in the Key mapping screen |

All of these are set on the same screen: Settings › Input › the `input_key_mapping` row, which opens the Key mapping
screen (`ui/inputsetup`). The row's on-screen label wasn't recorded by the research; it needs one look at
`res/xml/pref_input.xml` at 2.0.1 before a `where` names it.

## Questions

**Q1. `by_hand` lines for the four hotkeys melonDS has, or no lines?** writing.md today says melonDS gets one note:
"their hotkey actions live in a private binds file reap doesn't store, and neither has a modifier" (:238-241). That
was written before the mapping had `by_hand`. With `by_hand` lines, `plan` lists each hotkey once per value, with
where to set it, and records that it did (writing.md's route table), so the next `plan` is empty; reap still writes
nothing. Two things to know:

- melonDS takes no modifier and no chords, so with the default `hotkeys.modifier: select` the step's rule for
  "neither" applies: `plan` notes that melonDS can't take a held modifier. The instructions become useful when you
  set `apps.melonds.settings.hotkeys.modifier: none`, and then each action is its button alone. The lines cost
  nothing when the modifier is set; how the step phrases that is impl-08's.
- This would be the first `by_hand` route shipped, and the backlog has "`Route` accepts empty `where` … refuse them
  when phase 3 writes the first by_hand route": that change comes with it.

Recommended: the four lines. They are what `by_hand` is for ("a raw key that the app keeps in private storage can't
be written over adb, so its route is by hand", settings.md), and writing.md's sentence changes to say melonDS's
hotkeys are by hand. The alternative keeps the one note.

**Q2. `controls.layout` by hand too?** The instruction would be: in Key mapping, bind A to the south button, B east,
X west, Y north for `xbox`; for `nintendo`, melonDS's default map already is that, so the instruction is to leave
it, or to restore the default if it was changed. `values` carries the two texts. Recommended: yes, the same way;
otherwise `plan` says melonDS can't express `controls.layout` and the default `xbox` silently isn't what melonDS does.

## Proposed `melonds.yaml`, if both are yes

```yaml
# melonds's mapping (docs/topics/scanning.md#the-two-files-for-each-app).
reviewed: {"release": "2.0.1", "commit": "5ec3648d68382dea9c17d6fbf02544e5c2c0afed", "version": "2.0.1"}
first_run: {asks: nothing, checked_on: "2.0.1"}
settings:
  hotkeys.menu:         {route: by_hand, where: "Settings > Input > <Key mapping>: Pause"}
  hotkeys.save_state:   {route: by_hand, where: "Settings > Input > <Key mapping>: Quick Save"}
  hotkeys.load_state:   {route: by_hand, where: "Settings > Input > <Key mapping>: Quick Load"}
  hotkeys.fast_forward: {route: by_hand, where: "Settings > Input > <Key mapping>: Fast Forward (Toggle)"}
  controls.layout:      {route: by_hand, where: "Settings > Input > <Key mapping>: A, B, X, Y",
                         values: {xbox: "A on the south button, B east, X west, Y north", nintendo: "melonDS's default map (A east, B south, X north, Y west)"}}
```

`<Key mapping>` was confirmed as "Key mapping" and the shipped file says so.

## Facts, with where each was checked

| fact | value | checked |
|---|---|---|
| `first_run.asks` | `nothing` | research D: no forced screen; the ROM-folder prompt is a button in the ROM list and the app runs without it; no storage permission (B). From source, not a device. Nothing reap writes depends on it: melonDS has no file route |
| `chords` | absent | `InputProcessor.kt:26-52`: one keycode, one input |
| `binds`, `unbound` | absent | no binds file in the scan; no file route for a button setting |

## Changes that come with the lines

| file | change |
|---|---|
| `src/reap/data/apps/melonds.yaml` | the lines above, per the answers |
| `src/reap/appdata.py` | `Route` refuses an empty `where`, `intent` or `actions` entry (the backlog line) |
| `tests/test_appdata.py` | the refusal |
| `docs/topics/writing.md` | Hotkeys: melonDS's four hotkeys are by hand (if Q1 is yes); the "one note" sentence keeps WatermelonDS until its run |
| `docs/spec.md` | Status |
| `tasks/backlog.md` | the Key mapping row's label, if not looked up now; phase 6: the by-hand instructions on a device |

## Enforced, or convention

| | |
|---|---|
| each line names a setting, a known route, and non-empty `where`; `values` names the enum's values | **enforced**: `load_mapping`, `check_mapping` |
| a release that renames an action | **not seen**: a by_hand route names no key, so the Broken check can't cover it; the `where` text goes stale silently until someone follows it. That's the cost of a private file the scan doesn't hold |
| the default map and the screen path | **convention** until phase 6 |
