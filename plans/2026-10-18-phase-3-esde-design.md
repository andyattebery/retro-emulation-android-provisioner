# Phase 3, ES-DE's routes: a design view

**Decided (user, 2026-10-18):** Q1, the per-system emulator block, is impl-09's ("leave it to impl-09").

What this is: the lines proposed for `src/reap/data/apps/esde.yaml`, the facts with where each was checked, and
the one thing ES-DE needs that the mapping can't say yet. Line numbers are in `src/reap/data/apps/esde.scan.json` at
`main` `22b0c4d` (v3.5.0); source line numbers are from the scanner research, `tasks/2026-10-14-esde-research.md`.
No ES-DE key has a `label` in the stored scan; the one match below is by the label the research recorded from
`GuiMenu.cpp`.

## The case set

| | |
|---|---|
| settings a route can take | 8: the 7 hotkeys and `controls.layout`. The 4 `folders.*` take no line: ES-DE's `roms` place moves by Android's picker (line 13), and it has no `bios`, `saves` or `states` place |
| own-keys files | 2: `es_settings.xml` (203 keys), `gamelist.xml` (1 key, per system) |
| hotkey candidates | none: ES-DE is a frontend with no hotkey keys (research E; scanning.md's starting facts). writing.md gives such an app one note in `plan` |
| `input` | `autodetect: by_guid`, `modifier: null` (line 15) |
| what else ES-DE must take | each enabled system's emulator, `systems.<system>.emulator`, into `gamelists/<system>/gamelist.xml` as `alternativeEmulator/label` (line 417, `values_from: systems`) |

## Proposed `esde.yaml`

```yaml
# esde's mapping (docs/topics/scanning.md#the-two-files-for-each-app).
reviewed: {"release": "v3.5.0", "commit": "50e4b600ae533d772bae3ff880d11a09b05dbe84", "version": "3.5.0"}
first_run: {asks: pick, checked_on: "3.5.0"}
settings:
  controls.layout: {route: file, file: es_settings.xml, key: InputSwapButtons, encoder: text, values: {xbox: "false", nintendo: "true"}}
```

## The lines, one by one

| setting | key (line) | match |
|---|---|---|
| `hotkeys.*` (7) | no line | ES-DE has no hotkey keys. `plan` notes it once ([writing.md](../docs/topics/writing.md#hotkeys)) |
| `controls.layout` | `InputSwapButtons` (267), bool, default `false` | certain by label: "SWAP THE A/B AND X/Y BUTTONS" (`GuiMenu.cpp:1574`), which is the setting's definition. ES-DE's unswapped positions are SDL's GameController positions, where A is south, so `false` is `xbox` and `true` is `nintendo` |

Not a route, but worth knowing: `InputControllerType` (263, default `xbox`, also `snes` and others) is cosmetic, the
help-bar icons (research E). Someone who sets `nintendo` may also want `apps.esde.raw.es_settings.xml.InputControllerType: snes`.
That's a raw key for the user, not a line; reap maps a setting to one key.

## Facts, with where each was checked

| fact | value | checked |
|---|---|---|
| `first_run.asks` | `pick` | the configurator asks for the data folder and the ROM folder in Android's picker (research, `ANDROID.md:17`, `CHANGELOG.md:667`); seen on the Nova on 2026-10-14, devices.md check 15: both grants appear right after the wizard |
| `chords` | absent (takes none) | no hotkeys to chord |
| `binds` | absent | ES-DE has no binds file in the scan: it detects a pad by SDL GUID and keeps per-pad configs in `settings/es_input.xml`, which the scanner doesn't read (research E). So on a model whose face buttons send the printed letter (the Thor, the DMG), reap can't write ES-DE the four face binds that writing.md's rule gives apps that detect the pad; whether SDL's mapping puts A at the position or the letter there is a device check |
| `unbound` | absent | no file route serves a button setting; `check_mapping` would refuse one |

## What the mapping can't say yet: each system's emulator

writing.md says ES-DE takes "the emulator for each enabled system from `systems.<system>.emulator`" and that "how
ES-DE stores each one is in its mapping". The mapping's `settings.<name>` takes only names in `settings.json`, and
`systems.<system>.emulator` isn't one; it's a config key of feature 4. So today no line can carry it. What a line
would need, none of it decided:

- a block for a frontend's per-system emulator, naming the file (`gamelist.xml`, `scope: system`) and the key
  (`alternativeEmulator/label`);
- the value: reap's `emulator` (and `core`, for RetroArch) to that system's command label, which differs by system
  (`values_from: systems`: 735 labels over 195 systems);
- reap's system id to ES-DE's system name (backlog: copy-library's `esde.json`, and ES-DE's custom systems).

**Q1.** This is impl-09's work by the plan ("RetroArch per-core settings and ES-DE"), and its plan is where the
value mapping and the system-name mapping get decided together. Recommended: leave it out of phase 3, with a
backlog line naming the block the schema lacks, so impl-09's pre-flight sees it. The alternative is to add the
block now with the value mapping left open, which is a schema change nothing can use yet.

## Changes that come with the lines

| file | change |
|---|---|
| `src/reap/data/apps/esde.yaml` | the lines above |
| `docs/spec.md` | Status: ES-DE's routes |
| `tasks/backlog.md` | impl-09: the per-system emulator block; phase 6: ES-DE's face buttons on the Thor and the DMG |

## Enforced, or convention

| | |
|---|---|
| the key, the file and the enum's `values` exist and are complete | **enforced**: `check_mapping` in the shipped-data test |
| a release that drops `InputSwapButtons` is Broken | **enforced**: `uses()`; `reap-scan apps scan esde --reviewed` |
| `false` means `xbox` in ES-DE | **convention** until phase 6 |
| the first-run facts | **convention**; seen once on the Nova |
