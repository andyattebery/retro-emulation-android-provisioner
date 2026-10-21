# impl-08 Task 2: encoders, wanted values and the controller mode

## Status: Done
Started: 2026-10-20 23:35 CDT · Updated: 2026-10-21 00:00 CDT
`reap.settings.encoders`, `.wanted` and `.controller` are built with their tests. Since then: the coordinator's rule-4
ruling, and the task review's one Important and three minors. 972 passed, 1 skipped on 3.13 and 3.11 (918 + 20 encoder
+ 25 wanted + 9 controller tests). Committed on `impl-08-settings-step`: the task (`81d4d69`), the ruling (`473cc2a`)
and the review fixes.

## Goal
Three modules in `reap.settings` (layer 5): `encoders.py` (`encode`, `HANDLERS`, `Unencodable`: the four `ENCODERS`),
`wanted.py` (`KeyChange`, `Instruction`, `Note`, `SWAP`, `arrangement_for`, `app_wanted`: each app's wanted keys, binds,
instructions and notes) and `controller.py` (`ModePlan`, `plan_mode`, `apply_mode`: `device.controller_mode` through the
model's switch). Module-table rows in `docs/architecture.md`. Brief:
`.superpowers/sdd/impl-08-settings-step/task-2-brief.md`.

## Case set (read from the shipped data, 2026-10-20 23:35 CDT)
- Mappings, 7: `retroarch` (shape modifier: `input.modifier: input_enable_hotkey`; 7 hotkey file routes, keycode;
  binds 4 face slots, keycode; `unbound: nul`), `ppsspp` (chords `takes: true`; 5 hotkey file routes, ppsspp_binding,
  no `hotkeys.modifier` or `show_fps` route; binds 4 face slots; `unbound: ""`), `esde` (neither; one route,
  `controls.layout` text with values), `melonds` (neither; 4 hotkey by_hand routes and `controls.layout` by_hand with
  values), `watermelonds` (chords; 5 hotkey by_hand routes and `controls.layout` by_hand), `duckstation` and
  `nethersx2` (`by_hand` block, no stored scan).
- Stored scans' `input.modifier`: retroarch `input_enable_hotkey`; esde, melonds, ppsspp, watermelonds `null`.
- Settings, 14 (12 non-device): 7 `hotkeys.*` buttons, `controls.layout` enum, 4 `folders.*` paths. Defaults: modifier
  select, menu west, save_state r1, load_state l1, fast_forward r2, exit start, show_fps north; layout xbox; folders
  `ROMs`, `BIOS`, `Save Files`, `Save States` (relative to `device.storage`, `/storage/emulated/0`).
- Models, 4: rp-nova, rp5, thor (switch `system flip_button_layout`, xbox `1`, retro `0`), pocket-dmg (no switch, one
  arrangement `xbox`). No `null` slot in any. Triggers: key and axis on the Nova and DMG; axis only on the RP5 and Thor.

## Decisions
- **"no word for an unbound button in this mapping"**: the brief writes `<this mapping>`, but `encode` takes no app, so
  the words are literal; `app_wanted` prefixes the app and setting (`<app> <name>: …`). check_mapping makes `unbound`
  present wherever a file route serves a button, so the shipped data never reaches it.
- **`encode` passes every handler the same keywords** (`values`, `unbound`, `arrangement`, `chord`), so it's one call;
  each handler names the ones it uses and takes the rest as `**_` (`chord` is ppsspp_binding's only; `keycode` and
  `text` ignore one, which no shipped mapping gives them). Handler names are the `ENCODERS` vocabulary names, as Task 1
  named its handlers by `FORMATS` names.
- **`ModePlan.line` is None unless `changes`**: the brief gives the line's text only; writing.md says `plan` "lists a
  change when it differs", so a matching switch prints nothing.
- **`settings get`/`put` quote the key and value with `shlex.quote`** (beyond the brief): the shipped `flip_button_layout`,
  `1` and `0` come out bare, so the commands are the brief's; a probed key is data, not code.
- **`unbound` is checked with `is not None`**: PPSSPP's word is `""`, which is a word.
- **`<model>` in `arrangement_for`'s note is `controller.probed.model`** ("Pocket DMG has one arrangement, xbox; …"),
  not the profile name `pocket-dmg`: the docs call it "the Pocket DMG". Pinned by a test; one word to change.
- **The "can't hold" note goes where the first skipped hotkey route is**, so it's the app's first note (rule 3 runs
  before rule 4's "no key" notes).
- **A by-hand block's folder is `_absolute(storage, value)`**, a private helper in `wanted.py` with Task 4's
  `absolute` rule (`folder if folder.startswith("/") else f"{storage}/{folder}"`). Task 4's `places.py` imports
  `wanted.py` for `KeyChange`/`Instruction`/`Note`, so `wanted.py` can't import it back; Task 4 can import this one.
- **`effective[name]` is read without a fallback**: validation requires every setting to have a default
  (`validate.py:396`), so every non-device setting is in `effective`.
- **`binds.device` (a pad-name key) isn't written**: the brief's rule 5 doesn't include it and no shipped mapping has
  one. The coordinator: it stays out until a mapping has one.
- **Rule 4 exempts `hotkeys.modifier` whenever the shape isn't `modifier`** (coordinator's ruling, 2026-10-20, on
  concern 1; the brief exempted it under `chords` only). Why: an app with no modifier key has nothing a route could
  write; under `none` the app-level "can't hold" note already says what matters. So melonDS under `modifier: none` and
  ES-DE get no modifier note: ES-DE's hotkey notes go from 7 to 6.
- **An app that routes no `hotkeys.*` setting gets one `"<app>: no hotkey keys"` note** in place of the per-hotkey
  notes. This was the task review's Important, ruled by the coordinator 2026-10-21 with writing.md as the spec:
  writing.md:243 says "an app with no hotkey keys at all gets one note". ES-DE now gets one note instead of six. An app
  that routes some hotkeys and not others keeps a note per missing one (PPSSPP `show_fps`; melonDS `exit`, `show_fps`).
  Task 7's brief still expects ES-DE's "seven 'no key for it' notes"; flagged to the coordinator.
- **`text`, `keycode` and `device_name` refuse a chord** with `Unencodable("<encoder> can't write a two-button
  chord")` (review minor, fail-open). Before, they silently wrote the bare button. `keycode` checks `none` first, so a
  hotkey set to `none` is still the unbound word under a chord, as `ppsspp_binding` does (M18: `none` names no chord).
- **A by-hand route's shown value goes through `encode("text", …)`** (review minor): one `values` lookup, not two.

## Progress
- 2026-10-20 23:35 CDT — read the brief, constraints, writing.md (controller mode, routes, hotkeys, binds, encoders),
  scanning.md (mapping, facts), appdata's mapping and controller dataclasses, `effective()`, `Outcome`, `DeviceLike`,
  `FakeDevice`, the shipped mappings, scans' `input`, models, settings and defaults.
- 2026-10-20 23:40 CDT — RED: `tests/test_settings_encoders.py` collection error, `No module named
  'reap.settings.encoders'`. GREEN: 18 passed (the brief's 10, plus `none` through `values`, an empty `unbound`, no
  `unbound`, a slot that sends nothing, a non-slot name, ppsspp_binding and device_name without facts, text without an
  entry).
- 2026-10-20 23:42 CDT — RED: `tests/test_settings_wanted.py` collection error, `No module named
  'reap.settings.wanted'`. GREEN: 22 passed (the brief's 11, plus route order, the full swap, an axis-only hotkey's
  note, PPSSPP's exact notes, melonDS's exact notes and by-hand values entry, a by-hand `none` naming no chord, a
  by-hand block on another storage with an absolute folder, an unbuilt route, and `arrangement_for`'s other two cases).
- ~2026-10-20 23:44 CDT (between the 23:42 and 23:46 shell stamps) — RED: `tests/test_settings_controller.py` collection error, `No module named
  'reap.settings.controller'`. GREEN: 9 passed (the brief's 6, plus a one-arrangement model in its arrangement, no
  controller facts, and apply with nothing to change). Module-table rows for the three in `docs/architecture.md`.
- 2026-10-20 23:46 CDT — lines wrapped to the package's 120 columns; private aliases `_Values`, `_Effective`,
  `_NO_FACTS`. Full suite 967 passed, 1 skipped on 3.13 and 3.11. No app key, package or file name in the three
  modules (grep: only the `ppsspp_binding` vocabulary name). Committed `81d4d69`.
- 2026-10-20 23:50 CDT — the coordinator's ruling on rule 4. RED: 4 failed in `tests/test_settings_wanted.py` (ES-DE's
  notes, melonDS's notes with and without a modifier, the unbuilt-route test; each still had `hotkeys.modifier: no key
  for it`). GREEN after `_unrouted` exempts the modifier for `shape != "modifier"`: 23 passed (one new test: melonDS
  under `modifier: none`; PPSSPP under `none` asserted in its notes test). Full suite 968 passed, 1 skipped on 3.13
  and 3.11. Committed `473cc2a`.
- 2026-10-21 00:00 CDT — the task review's fixes. RED: 3 failed, 42 passed over the wanted and encoder tests.
  - ES-DE and the made-up app still got six per-hotkey notes.
  - `keycode` with a chord DID NOT RAISE.
  - The two new coverage tests passed from the start, since they cover code already there: an axis-only bind (`r2` on
    the Thor, via `dataclasses.replace` on RetroArch's binds) and PPSSPP's binds swapped under nintendo.

  GREEN after `_no_key_notes`, `_one_button` and the by-hand `encode("text", …)`: the three covering files gave 54
  passed. Full suite: 972 passed, 1 skipped on 3.13 and 3.11.

## Open / blocked
- **`absolute` for Task 4**: the coordinator says Task 4 imports `absolute` from `wanted.py`. The helper here is
  private (`_absolute`), so Task 4 renames it public or imports the private name.
- **Task 7's ES-DE step test** expects seven "no key for it" notes. Under the ruling it gets one: `esde: no hotkey keys`.
- Ledgered by the coordinator, not in this round:
  - `(empty)` for an empty `settings get`;
  - the `typing.Iterator` import;
  - one 121-column line (`wanted.py:139`).
