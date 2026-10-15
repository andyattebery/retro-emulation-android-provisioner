# ppsspp-scanner format 4: a scoped place says which of its source's keys it takes

## Status: Done
Started: 2026-10-15 15:31 CDT · Updated: 2026-10-15 16:07 CDT
`format` 4 (`a77b49b`) and its fix round 1 are committed on `ppsspp-scanner`; every reviewed scan reproduces;
suite 606 passed, 2 skipped on 3.13 and 3.11.

## Goal

One commit on branch `ppsspp-scanner`: stored-scan `format` 4, where a place whose `keys_from` isn't `own`
says which of its source's keys it takes (`takes: all` or `per_game`), plus the user's decisions on the
PPSSPP run's open items (the touch `Scale` keys and the portrait `DisplayOffsetY`/`ImmersiveMode` store no
default), a test that loads every shipped stored scan and mapping, and RetroArch, ES-DE and PPSSPP
re-accepted. The plan is `plans/2026-10-15-ppsspp-scanner.md` ("Run outcome").

## Decisions

- **The user's decision (2026-10-15, "do the format change"), after the PPSSPP scanner run:** a `game`
  place's `keys_from: <file>` meant "all of that file's keys" for RetroArch's `game_override` and "the keys
  marked `per_game`" for PPSSPP's `game_config`, told apart only by whether any key of the file carried the
  flag (a sentence in scanning.md). The user rejected the sentence: the model carries the fact. A place
  states `takes` (`all` or `per_game`); a key is `per_game` only where some game place `takes: per_game`
  from its file.
- **`takes` checks, split by what each object can see.** `Place.__post_init__`: `takes` in `TAKES`, present
  exactly when `keys_from` is neither `None` nor `own`, `per_game` only with `scope: game`.
  `Facts.__post_init__`: a `per_game` key needs a place taking `per_game` from its file (this replaces the
  old check, which also let a key on a game place's own file be `per_game`: no such key exists in any stored
  scan, and the brief's rule refuses it); a `takes: per_game` place whose source marks no key is refused,
  checked after the keys so a key's own error comes first.
- **RetroArch's `global_options` takes `all` too.** It isn't scoped, but its `keys_from` is `cores`, and the
  model requires `takes` on every place whose `keys_from` isn't `own`. `_scoped` sets `all` for every
  scoped file with a source and `None` for `core_remap` (`own`).
- **The pin moved, not added:** `KeyMap::SaveToIni(iniFile);` and `KeyMap::LoadFromIni(iniFile);` left
  `_control_keys` (where they backed the unconditional `per_game=True`) for `_files`, beside
  `game_controls`, under the labels `SaveGameConfig` and `LoadGameConfig`. `_control_keys` keeps
  `KeyMap::SaveToIni(controllerIniFile);`, which is about `controls.ini` itself.
- **The touch Scale's `!section ||` pin is dropped,** and `_touch_defaults` no longer resolves
  `defaultControlScale` (`_CONTROL_SCALE` removed): no stored value rests on the line's scale any more, and a
  pin for a fact the stored scan doesn't state would fail a scan over an irrelevant change. X and Y keep
  their pins; the existing token test now edits the Y line.
- **The portrait rule reads the branch, not two names.** `_portrait_reset` finds every line holding the
  `if (endsWith(blockName, ".Portrait")) {` token (outside a `//` comment; none is a scanner problem), takes
  each branch's struct from the enclosing `bool <Struct>::ResetToDefault(std::string_view blockName) {` line,
  and every `member = value;` line up to the branch's `}`; keys of that struct's members in a section ending
  `.Portrait` store no default. Any other line in a branch, a branch outside a reset, or a member its struct
  doesn't declare as a plain member (a `_FORMS` type) is a scanner problem naming the line. Plain members
  only: a touch position's X and Y come from its line whenever the section is missing, so a reset's value
  wouldn't be the default there, and a reset of one is refused rather than skipped. (Fix round 1: the first
  version read only the first branch and didn't check members against the struct, so a second branch or a
  touch-position member would have been skipped silently.)

## Progress

- 2026-10-15 15:37 CDT: read the brief, `docs/spec.md`, `docs/architecture.md`, `docs/topics/scanning.md`,
  the plan's Global Constraints, `appdata.py`, `compare.py`, the three scanners and their tests. Case set,
  from the stored scans: the places whose `keys_from` isn't `own` are RetroArch's 9 (`core_options`,
  `content_folder_options`, `game_options` and the unscoped `global_options`, all `cores`; the three
  overrides, `retroarch.cfg`; `content_folder_remap` and `game_remap`, `core_remap`, which is itself `own`)
  and PPSSPP's 2 (`game_config`, `game_controls`); ES-DE has none (`gamelist.xml` is `own`). So the brief's
  "core options x3, overrides x3, remaps x3" is 4 + 3 + 2 in the code, still 9. PPSSPP: 68 `controls.ini`
  keys, all `per_game`; 60 touch-position `Scale` keys at `1.150000` (30 per orientation; the 4 stick-head
  scales at `1.000000` are plain float settings, not touch positions); `DisplayLayout.Portrait`'s
  `DisplayOffsetY` (`0.500000`) and `ImmersiveMode` (`True`).
- 2026-10-15 15:37 CDT: the tokens, read from the bare cache at `fa50bb1` (extracted to the scratchpad; the
  cache changed only by `UI/GamepadEmu.cpp`'s blob, below). The per-game file takes all of `controls.ini`
  because `Config::SaveGameConfig` calls `KeyMap::SaveToIni(iniFile);` (`Core/Config.cpp:1876`) and
  `Config::LoadGameConfig` calls `KeyMap::LoadFromIni(iniFile);` (`:1936`); `_control_keys` already pins both
  (as "the control files"). The portrait reset: `DisplayLayoutConfig::ResetToDefault` (`:649`) holds
  `if (endsWith(blockName, ".Portrait")) {` (`:652`), then `fDisplayOffsetY = 0.25f;` and
  `bImmersiveMode = false;` (`:655`–`:656`). The touch scale: of the files the scanner reads, only comments
  in `Core/Config.cpp` (`:872`, `:945`) name `InitPadLayout`/`CreatePadLayout`, so its pin is a new read,
  `UI/GamepadEmu.cpp` (its blob downloaded into the cache on first read): `InitPadLayout` (`:823`) sets
  `touch->scale = scale * extraScale;` (`:834`) whenever the position is uninitialized (`:831`).
- ~2026-10-15 15:40 CDT: docs first, scanning.md: the `format` row and the abridged example (4); the
  `per_game` bullet loses its convention sentence; the Places paragraph names `takes` (and no longer says a
  non-`own` `keys_from` means a scoped file: RetroArch's unscoped `global_options` takes `cores`); the
  "Files per core…" list gains `takes`; the PPSSPP case line names both places' `takes`; the Changed list
  gains `takes`; `"takes": "all"` on the example's `core_options` and `core_override`. writing.md and
  settings.md: no `per_game` or `keys_from`, and no sentence about per-game subsets; nothing to change.
- ~2026-10-15 15:42 CDT: tests RED. `uv run pytest -q` on the compare, CLI, RetroArch and ES-DE tests: 6
  failed (`takes` unknown to `Place`, the CLI's format-3 file still loading); `test_appdata.py` and
  `test_scan_ppsspp.py` failed at collection (`takes`, `GAMEPAD_EMU` unknown).
- ~2026-10-15 15:45 CDT: code GREEN. `appdata.py`, `compare.py`, `retroarch.py`, `ppsspp.py`. The PPSSPP
  tests, run against HEAD's `ppsspp.py` with only the format-4 part applied (`takes`, no `per_game` on the
  controls keys): 7 failed, the item-4 and moved-pin tests; on the new scanner 52 passed.
- 2026-10-15 15:46 CDT: `uv run pytest -q`: 1 failed (`test_every_shipped_stored_scan_and_mapping_loads`,
  `esde` still at format 3, as it must be until the re-accepts), 602 passed, 2 skipped.
- ~2026-10-15 15:47 CDT: re-accepts, each first try, each replacing a format-3 file as unreadable:
  `retroarch: accepted v1.22.2 (69a4f0e): 5541 keys in 17 places`; `esde: accepted v3.5.0 (50e4b60): 204 keys
  in 6 places`; `ppsspp: accepted v1.20.4 (fa50bb1): 885 keys in 7 places`. The mappings didn't change (same
  `reviewed`). Every difference from HEAD, classified by a script over both JSON forms (nothing else
  differs, line counts equal): RetroArch, `format` 3 -> 4 and `"takes": "all"` on its 9 places above (10
  lines); ES-DE, `format` only (1 line); PPSSPP, `format`, `game_config` `takes: per_game`, `game_controls`
  `takes: all`, the 68 `controls.ini` keys without `per_game`, and 62 keys without `default`: the 60 touch
  scales (all were `1.150000`) and `DisplayLayout.Portrait`'s `DisplayOffsetY` (was `0.500000`) and
  `ImmersiveMode` (was `True`) (133 lines). `git diff --stat src/reap/data/apps/`: esde 2, ppsspp 266,
  retroarch 20; 144 insertions, 144 deletions.
- ~2026-10-15 15:48 CDT: `scan retroarch --reviewed`: `retroarch v1.22.2: reproduces the stored scan`;
  `scan esde --reviewed`: `esde v3.5.0: reproduces the stored scan`; `scan ppsspp --reviewed`:
  `ppsspp v1.20.4: reproduces the stored scan`; `scan ppsspp`: `ppsspp v1.20.4 (fa50bb1) against the stored
  scan (v1.20.4)` / `No change.`; all exit 0.
- ~2026-10-15 15:48 CDT: `uv run pytest -q` (3.13.16) and `uv run --isolated --python 3.11 pytest -q`
  (3.11.17): 603 passed, 2 skipped each (593 + 10 new), no warnings.
- 2026-10-15 15:49 CDT: the plan's "Run outcome" gained one 5-line entry, so every plan line the section
  cites moved by 5; each was checked to hold the same text at its new number. Read every change end to end
  (the diffs of the 14 changed files). `docs/architecture.md`'s `appdata.py` row ("the closed schema …,
  reading them, and writing them deterministically") stays true, no import changed, and the architecture
  test is green: nothing to change there. `docs/spec.md` feature 13 names no place field: nothing to change.
- 2026-10-15 16:01 CDT: fix round 1 from the review: one Important (the task-3 file's claims) and six Minors.
- ~2026-10-15 16:03 CDT: `ppsspp.py`: `_portrait_reset` reads every `.Portrait` branch and checks each member
  against its struct (Decisions). The made-up tree's `DisplayLayoutConfig` declares `bImmersiveMode`, which
  moves `Config.h`'s reset line from 34 to 35. Three tests: every branch read (a second branch in
  `TouchControlConfig::ResetToDefault` with a `TouchControls.Portrait` row), an undeclared and a non-plain
  member each a scanner problem naming the line, and the member names from source (the branch without
  `fDisplayOffsetY` leaves Portrait `DisplayOffsetY` at `0.500000`). On `a77b49b`'s scanner the first two
  fail and the third passes, as it should; on a variant with the two names hard-coded, the first and the
  third fail. 55 passed on the new scanner.
- ~2026-10-15 16:04 CDT: `tests/test_appdata.py`: the fixture's `per_game` case moved to a `game_config` taking
  `per_game` from a `ppsspp.ini` place (`EnableCheats` marked); `game_controls` takes `all` and `Cross` isn't
  marked, as in PPSSPP. The dump test asserts both places' lines and both keys' lines; the shared-path test
  is back to no keys. scanning.md's `per_game` bullet defines the flag once. 44 and 1 passed.
- 2026-10-15 16:05 CDT: the task-3 file's Status, `Scale` decision, Portrait handoff and Open say what format
  4 stores, with a stamped Progress entry there.
- ~2026-10-15 16:07 CDT: `scan ppsspp --reviewed`: `ppsspp v1.20.4: reproduces the stored scan` (exit 0), so
  the reader's change stores nothing new. Covering tests (`test_scan_ppsspp.py`, `test_appdata.py`,
  `test_docs_terms.py`): 100 passed. `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`:
  606 passed, 2 skipped each (603 + 3).

## Open / blocked

- `_portrait_reset`'s "never ends" error has no test: the reader stops at the first line after a branch that
  is a lone `}`, the branch's own closing brace, so only a file that ends inside a branch reaches it.
