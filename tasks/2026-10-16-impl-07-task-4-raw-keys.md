# impl-07 Task 4: raw keys, core options and `data_folder` against the stored scans; `(secret)` in `config show`

## Status: Done
Started: 2026-10-17 01:11 CDT · Updated: 2026-10-17 01:20 CDT
Raw keys, core options and `data_folder` are checked at every tier against the stored scans; PPSSPP's mapping
refuses a `PSP` data folder; `config show` prints `(secret)`. 751 passed, 1 skipped on 3.13 and 3.11 (741 + 10:
the brief's 9 and one for a list key named by its stored path). Committed on `impl-07-settings`.

## Goal
`apps.<app>.raw`, `cores.<core>.options` and `apps.<app>.data_folder` checked against the stored scans at every
tier (`validate.py`, threading an `Apps` lookup through `Builtin`, `load_user`, `load_configs`);
`appdata.check_raw_value`; PPSSPP's `data_folder` refusal in the shipped `ppsspp.yaml`;
`reap.config.settings.secret_paths` and `render(resolved, secret=)` so `config show` prints `(secret)`. Docs:
configuration.md Validation ("An app's own keys", "Paths on the device"), settings.md "An app's own keys". Brief:
`.superpowers/sdd/impl-07-settings/task-4-brief.md`.

## Case set (measured on the shipped data, 2026-10-17 01:11 CDT)
- raw files (own keys, no scope): RetroArch 1 (`retroarch.cfg`, 4,718 keys), ES-DE 1 (`es_settings.xml`, 203),
  PPSSPP 2 (`ppsspp.ini` 817, `controls.ini` 68), melonDS 2 (60), WatermelonDS 4 (128).
- key depth: 1 everywhere but PPSSPP (2: section, name). No key is also a prefix of another key, so "a key, not a
  section" and "a section, not a key" never both apply to one path.
- list keys: PPSSPP 3, `{n}` always in the last part, so a section prefix is matched literally.
- no key part that YAML 1.1 reads as a non-string (bool, null, number); 14 PPSSPP parts hold a dot (`An.Down`).
- `hex`: RetroArch 1 (`video_message_color`), PPSSPP 24 (defaults `0x00000000` form). `enum` with `values_from`:
  none in a raw file.
- secret keys: 12, 3, 4, 3, 5, all in raw files. `cheevos_password` secret, `cheevos_enable` bool
  (retroarch.scan.json:939, 936).
- data place movers: RetroArch launcher ×2; ES-DE picker; PPSSPP picker + first_run; melonDS, WatermelonDS none.
  `data_folder_moves`: F, T, T, F, F. Shipped mappings: 5, no refusals, no routes (PPSSPP gains the one refusal).

## Decisions
- **The dispatch's resolutions, as given:** a non-map under `raw` or a raw file is "expected a map"; the hint at
  a level lists the next parts of the file's key paths sharing the prefix, list keys as stored (`FileName{n}`);
  `_check_data_folder` checks text, stored scan, moves, refusals in that order, on
  `value.rstrip("/").rsplit("/", 1)[-1]`; `secret_paths` marks only leaves `find_key` resolves; `(secret)` takes no
  `(unused)` suffix; `validate_layer(apps=None)` builds `Apps(settings=settings)`.
- **Shape first, then the scan,** for `raw`, `options` and `data_folder` alike: the brief's options test needs
  "expected a map" for `options: x`, and the three read the same way.
- **A list key named by its stored path (`FileName{n}`) is refused** ("is a list key; name an entry by its number
  in place of {n}"), one extra test. Why: `find_key` returns an exact match first (a mapping names list keys that
  way), and the hint shows `FileName{n}`, so a user following the hint would have been accepted with a key the
  app has no line for. Never fail open.
- **`hex` needs a string** (`_HEX.fullmatch`, so `"1F\n"` from a block scalar fails too). An unquoted `0x1F` is
  YAML int 31; accepting ints would write `31`, a different value. configuration.md says to quote hex digits.
- **Every other type takes str, int, float or bool, not null:** `text(None)` would write `None`.
- **A broken mapping or stored scan raises its own ConfigError** out of `validate_layer` (not collected as a
  config problem): it is a built-in-data fault, as `load_settings` raising is.
- **Section detection is a literal prefix match** on the file's key paths: the case set has `{n}` only in last
  parts, and the walked prefix is always literal sections.

## Progress
- 2026-10-17 01:11 CDT — read the common notes, brief, design view, constraints, spec (Terms, 12–14),
  architecture, settings.md, configuration.md, appdata.py from `Route`, the config package, the commands; case
  set measured with a scratch script over `Apps()`.
- 2026-10-17 01:13 CDT — RED: test_appdata.py collection error (`check_raw_value`); test_validate.py the same (it
  imports `tests.test_appdata`), then after `check_raw_value` 6 failed (`validate_layer()` takes no `apps`; the
  shipped case "unknown key `data_folder`"); test_config_show.py 2 failed (`render()` takes no `secret`; the CLI
  case "apps.retroarch: unknown key `raw`").
- 2026-10-17 01:16 CDT — GREEN: the three files 109 passed; full suite 750 passed, 1 skipped on both Pythons.
  Edge probe over the shipped scans: dotted INI names, list keys, quoted and unquoted hex, enum, scoped file,
  profiles, ES-DE's and melonDS's `data_folder`, `secret_paths` — each as intended.
- 2026-10-17 01:19 CDT — self-review: `fullmatch` for hex; the list-key hole found and closed (RED: DID NOT RAISE
  with the guard disabled; GREEN with it); docs reworded so "anything else" says a single value written as text.
  751 passed, 1 skipped on 3.13 and 3.11.

## Open / blocked
- A string raw value with a newline (`|` block) is accepted; the writer (impl-08) must refuse or escape it for
  line-based formats.
- An unquoted hex value gets "expected hexadecimal digits" though the user wrote hex digits; the message is the
  brief's, and configuration.md says to quote them.
