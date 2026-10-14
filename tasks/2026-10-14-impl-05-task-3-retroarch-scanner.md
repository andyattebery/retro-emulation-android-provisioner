# impl-05 task 3: RetroArch's scanner

## Status: Done
Started: 2026-10-14 15:33 CDT · Updated: 2026-10-14 15:49 CDT
Built (`e4400a4`), then review round 1 (key families release-checked, build.gradle scoped, two messages).
Whole suite 458 passed, 2 skipped on 3.13 and 3.11; the real v1.22.2 scan is unchanged.

## Goal

Task 3 of impl-05, run as a subagent on branch `impl-05-app-scan`: `reap.scan.apps` (`SCANNERS`) and
`reap.scan.apps.retroarch` (`SOURCE`, `newest(cache)`, `scan(read) -> Scan`), the tests in
`tests/test_scan_retroarch.py` on a made-up tree, and the Modules row in `docs/architecture.md`. Brief:
`.superpowers/sdd/2026-10-13-impl-05-app-scan/task-3-brief.md`. Tasks 5 (CLI) and 6 (the real scan) build
on it.

## Decisions

- Code and tests come from the brief's code blocks, copied by line range, not retyped. The controller's
  rulings are the only changes:
  1. the unguarded `next()` for the end of `key_strings` gets a default and a `ScanError` naming the file,
     with a test on a tree where the terminator is missing (pre-flight M2);
  2. scanning.md's `secret` line gains "a user name", since `_SECRET` matches `_username` (pre-flight M4);
  3. names follow the committed `appdata.py` (`Facts.keys`, `Mover.by`), not the brief's Interfaces prose.

- The guard's message, "input_remapping_save_file's key_strings never closes", follows the neighbouring
  lookups' form (file, then function). Only that spot was guarded: every other `next()` in the module has a
  default, and `calls[0]` in `_other_keys` can't be empty (each list is created with its first call).
- No other topic-doc edit: the module's claims (17 places, the overrides and remaps, the release rule) are
  what scanning.md already says. architecture.md gets the Modules row; the layer table already holds
  `reap.scan`, and `reap.scan.apps` imports only `reap.appdata`, `reap.errors` and `reap.scan` itself.

- Review round 1 (controller's rulings), as built:
  - **Binds:** no `DECLARE_BIND` is a ScanError. It's checked in `scan()` after "no keys found", not in
    `_binds`, so an empty `configuration.c` still reports "no keys found" (the brief's test, and
    scanning.md's own wording for that case).
  - **SETTING_ lines:** a line matching `^\s*SETTING_\w+\(\s*"` that `_SETTING` can't read is a
    ScanError naming `configuration.c:<line>` (a new type, or wrapped over lines).
  - **Defaults:** the check is on the defaults kept (defined once, plain value), not on any `DEFAULT_`
    define found. It's the stricter of the two: defines that all became non-literal would also leave every
    default None.
  - **Key strings:** N is read from the declaration `key_strings[RARCH_FIRST_CUSTOM_BIND + N]`, a declaration
    in another form is a ScanError, and the strings must number exactly 16 + N. `RARCH_FIRST_CUSTOM_BIND`
    itself stays the constant 16: reading it would mean another file (`input/input_defines.h`) in every
    test tree. A change to it still shows, since the initializer would then hold 16 + N + 1 strings.
  - **build.gradle:** `_gradle_block` finds a block by name only directly inside the given lines, by
    counting braces: `android` at the top level, then `productFlavors` and `defaultConfig` in it, then the
    flavor in `productFlavors`. `defaultConfig` is looked up only when the flavor has no target. A
    `targetSdk 28` (newer AGP spelling) is now a ScanError rather than accepted: the ruling scopes the
    lookup, and reading a new shape is a scanner change for when a release uses it.
  - **CONFIGFILE / global_config_enable:** two checks, each naming the file it was looked up in.
  - **Input:** no `input_autodetect_enable` is a ScanError; autodetect is then always `by_name`.
  - No topic-doc change: these are all "a file doesn't parse", which scanning.md already lists as a
    scanner problem. The module docstring gains one sentence on the key-family checks.

## Progress

- 2026-10-14 15:33 CDT: `tests/test_scan_retroarch.py` from the brief (25 tests) plus one for ruling 1
  (a tree whose `key_strings` has no `};`). RED: collection error,
  `ModuleNotFoundError: No module named 'reap.scan.apps'`.
- 2026-10-14 15:33 CDT: `scan/apps/__init__.py` and `scan/apps/retroarch.py` copied verbatim from the
  brief: 25 passed, 1 failed, the new test, with `StopIteration` at the unguarded `next()`. Ruling 1
  applied (`next(..., None)` and a `ScanError`): 26 passed. `diff` against the brief's blocks: the
  `__init__.py` is identical; `retroarch.py` and the tests differ only by ruling 1.
- 2026-10-14 15:33 CDT: architecture.md Modules row; scanning.md's `secret` line gains "a user name"
  (ruling 2).
- 2026-10-14 15:34 CDT: on the made-up tree, `where` has exactly build, version, input, the 17 places and
  the 1027 keys (1047 entries), none missing or extra. Whole suite 447 passed, 2 skipped on 3.13 and on
  3.11 (`--isolated`, Python 3.11.17).
- ~2026-10-14 15:45 CDT (before the dumped files' mtime): review round 1 received (controller's rulings): release-check the key families
  (binds, unreadable `SETTING_` lines, defaults, the key-string count); scope build.gradle's lookups to
  `productFlavors` and `defaultConfig` by brace matching; name `platform_unix.c` for a missing `CONFIGFILE`;
  a missing `input_autodetect_enable` is a ScanError.
- ~2026-10-14 15:45 CDT (the dumped files' mtime): real-source scan before the fix (scratch script, GitHub, v1.22.2 at `69a4f0e`):
  4273 keys (3450 `retroarch.cfg`, 823 `core_remap`), 17 places, `com.retroarch.aarch64`/`aarch64`/28 at
  `AndroidManifest.xml:4, build.gradle:41`, version 1.22.2, input `by_name`/`input_enable_hotkey` at
  `configuration.c:338`, 554 keys with a default, 12 secrets. Matches the pre-flight.
- 2026-10-14 15:47 CDT: probed the real files for the new checks' shapes: all 796 lines matching
  `^\s*SETTING_\w+\(\s*"` parse (the other `SETTING_` lines are one `strdup(key)` and three
  `SETTING_OVERRIDE`, with no quoted key); 36 `DECLARE_BIND`, 59 `DECLARE_META_BIND`; 712 `DEFAULT_`
  defines, 461 plain and defined once; `key_strings` is declared `[RARCH_FIRST_CUSTOM_BIND + 8]` in
  `input_remapping_save_file` (`:6290`). build.gradle: `android` at the top level holds `defaultConfig`
  (with a nested `externalNativeBuild`), `productFlavors` (with `aarch64` holding a nested `ndk`), and
  `sourceSets` after it, which has its own `aarch64` block.
- ~2026-10-14 15:48 CDT (between the 15:47 and 15:49 stamps): 11 tests added (one per check, two
  parametrized; three for build.gradle). RED on the committed code: 9 `DID NOT RAISE ScanError` (each a
  silent change), 1 wrong package (`com.retroarch` from `sourceSets`' `aarch64`), 1 message naming
  `UserPreferences.java` for `CONFIGFILE`. After the fix, the brief's `test_a_config_with_no_settings_is_a_scanner_problem` failed (the binds check fired first);
  moved the check after "no keys found". 37 passed.
- 2026-10-14 15:49 CDT: real-source scan after the fix, same script: 4273 keys (3450 `retroarch.cfg`,
  823 `core_remap`), 17 places, `com.retroarch.aarch64`/`aarch64`/28 at `AndroidManifest.xml:4,
  build.gradle:41`, version 1.22.2 at `AndroidManifest.xml:6`, input `by_name`/`input_enable_hotkey` at
  `configuration.c:338`, 554 defaults, 12 secrets, no ScanError. A second script scanned with the
  `e4400a4` module and the new one: `facts` equal, `where` equal. `tests/test_scan_retroarch.py
  tests/test_architecture.py` 40 passed; whole suite 458 passed, 2 skipped on 3.13 and 3.11.

## Open / blocked

- Nothing. The scratch scripts and the dumped v1.22.2 files stay in the session's scratchpad, uncommitted.
