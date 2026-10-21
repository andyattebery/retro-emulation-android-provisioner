# impl-08 Task 1: format handlers, and the newline refusal

## Status: Done
Started: 2026-10-20 23:04 CDT · Updated: 2026-10-20 23:31 CDT
`reap.settings.formats` parses `retroarch_cfg`, `ini` and `es_settings_xml`, ending lines at CRLF, CR and LF only;
`set` and raw validation refuse a line break on all three. 918 passed, 1 skipped on 3.13 and 3.11 (894 + 22 format
tests + 2 validation tests). Committed on `impl-08-settings-step`: the task, the es_settings_xml ruling, the task
file's BOM text, and the review's fixes.

## Goal
`reap.settings.formats` (new package `reap.settings`, layer 5): `parse(format, data) -> Document` for
`retroarch_cfg`, `ini` and `es_settings_xml`, keeping every untouched byte; `FormatError`. `appdata.check_raw_value`
gains `format` and refuses a line break in a `str` value on `retroarch_cfg` and `ini` (and `es_settings_xml`, by the
coordinator's ruling); `validate._check_raw` passes the
file's format down. Layer-table and module-table rows in `docs/architecture.md`. Brief:
`.superpowers/sdd/impl-08-settings-step/task-1-brief.md`.

## Case set (measured over `Apps()` with a scratch script, 2026-10-20 23:10 CDT)
- File places by format: RetroArch 11 `retroarch_cfg` (raw: `retroarch.cfg` only, 4,718 keys; the other 10 are
  scoped); ES-DE `es_settings_xml` 1 (`es_settings.xml`, 203 keys: bool 119, string 55, int 29) and
  `es_gamelist_xml` 1; PPSSPP 4 `ini` (raw: `ppsspp.ini` 817 keys, `controls.ini` 68); melonDS 2 and WatermelonDS 4
  `preferences` (private storage, never written).
- Mapped files (shipped mappings' `file:`): `retroarch.cfg`, `es_settings.xml`, `controls.ini`. Raw keys reach those
  plus `ppsspp.ini`.
- Key names against the brief's patterns: `retroarch.cfg` 0 of 4,718 outside `[A-Za-z0-9_]+`; `core_remap` (scoped,
  no route reaches it) 256 of 823 hold `+`/`-` (`input_player10_key_l_x+`), which the pattern can't read. INI: all
  depth 2, 35 names with spaces (`Save State`, `Enable Logging`), none the key pattern refuses. ES-DE: no `"`, `&`
  or `<` in a name.
- PPSSPP writes a UTF-8 BOM at the top of its INI files and accepts CRLF on read (tasks/2026-10-15-ppsspp-research.md:283,
  from `IniFile.cpp:525-527`, `:485-490`). Its first line is then `\ufeff[Section]`, which the brief's header pattern
  doesn't match (`\s` doesn't match U+FEFF; checked in a scratch script).

## Decisions
- **A leading UTF-8 BOM is kept apart in `_Lines`** and put back by `render` (beyond the brief). Why: PPSSPP writes
  one, so without it `controls.ini`'s `[ControlMapping]` header doesn't parse, every key lands in section `""`, `get`
  finds none of the mapped hotkeys, and `set` appends a second `[ControlMapping]` at the end. Done for every format
  (an encoding mark is never content); test `test_ini_keeps_a_byte_order_mark_and_still_reads_the_first_section`,
  RED with the handling disabled.
- **An INI comment line (`^\s*[;#]`) is classified before key lines** (beyond the brief's regexes). Why: the brief's key
  pattern alone reads `  ; FirstRun = True` as the key ` ; FirstRun` (its `\s*` backtracks into the name's first
  character). Test `test_an_indented_ini_comment_is_never_a_key`, RED with the check disabled.
- **A rewritten line is exactly the brief's shape** (`name = "value"`, `name = value`) plus the line's ending: no indent
  kept, though `_CFG_KEY` captures it. Neither app writes indented lines.
- **INI append with no key line in the section** goes after the section's header; for section `""` with no key, at the
  top. Duplicate sections: after the last key line of any occurrence.
- **An unfollowable line in an error shows a non-UTF-8 byte as `\xNN`** (`_shown`), so the message prints: a lone
  surrogate from `surrogateescape` would raise on a strict UTF-8 stream.
- **The line-break check runs before the type checks** in `check_raw_value`, so any key type gets that message for a
  `str` with `\n` or `\r` on a line format.
- **`es_settings_xml` is a line format for the refusal too** (coordinator's ruling, after the first commit, on the
  first report's concern 1): the plan's rule is about files a line break breaks, and this handler keeps one element per line, so a
  written `\n` made the next `parse` fail. `_LINE_FORMATS = ("retroarch_cfg", "ini", "es_settings_xml")`.
- **A line ends at CRLF, CR or LF only** (the task review's ruling; the brief said `splitlines`). Why:
  `str.splitlines` also ends a line at `\v`, `\f`, `\x1c`-`\x1e`, `\x85`, U+2028 and U+2029, which the raw refusal
  doesn't refuse and the apps don't treat as line ends; the reviewer showed `x\x0cy` growing a retroarch_cfg file on
  every set/parse cycle and breaking the next es_settings_xml parse. `_LINE_END = (\r\n|\r|\n)`, split and paired.
- **`set` raises `FormatError` for a value holding CR or LF** (review, minor): only raw validation guarded it, and later
  routes call `set` directly; a line break is a change no format here can make.
- **`appdata._LINE_FORMATS` repeats `FORMATS_HANDLED`** because layer 1 can't import layer 5; a test in
  `tests/test_settings_formats.py` keeps them in step.
- **configuration.md's raw-value rule gains the line-break sentence** (beyond the brief's file list): docs hold current
  facts, and that list says what a raw value is checked for.
- **No app key, package or file name in `reap.settings`' docstrings** (constraints: the step is data-driven); formats are
  named by their vocabulary names.

## Progress
- 2026-10-20 23:04 CDT — read the brief, constraints, the plan's Review Focus, architecture.md, writing.md (the file
  route, Encoders and formats), `check_raw_value`, `_check_raw`/`_check_raw_level`, the raw-key tests.
- 2026-10-20 23:10 CDT — case set measured (above); BOM fact found in the PPSSPP research task file.
- 2026-10-20 23:11 CDT — RED: `tests/test_settings_formats.py` collection error, `No module named 'reap.settings'`.
- 2026-10-20 23:12 CDT — GREEN: 19 passed (the brief's 9, plus BOM, indented comment, five entities, the escaped
  error line, and the 6 unhandled `FORMATS` names). Each of the two beyond-brief tests failed with its handling
  disabled. Architecture rows added; `test_architecture.py` passes.
- 2026-10-20 23:13 CDT — RED: `test_a_raw_string_with_a_line_break_is_refused_on_a_line_format` DID NOT RAISE.
  GREEN after the `format` parameter and the two pass-throughs: test_validate, test_appdata, formats, architecture
  150 passed.
- 2026-10-20 23:16 CDT — a literal U+FEFF the file tool wrote for `_BOM` replaced by `"\ufeff"`. Full suite 914 passed,
  1 skipped on 3.13 and 3.11. Committed `59e1645`.
- 2026-10-20 23:19 CDT — coordinator ruled on concern 1: refuse a line break on `es_settings_xml` too. RED:
  `test_a_raw_string_with_a_line_break_is_refused_in_es_settings_xml` DID NOT RAISE. GREEN after adding the format
  to `_LINE_FORMATS`; configuration.md's sentence names the three. Formats and validate 59 passed; full suite 915
  passed, 1 skipped on 3.13 and 3.11. Committed `b866b1f`; the task file's literal U+FEFF text fixed in `df5b906`.
- 2026-10-20 23:30 CDT — review fixes. RED: `test_only_cr_and_lf_end_a_line` (the `\x0c…` value read back as `"a`)
  and `test_set_refuses_a_value_with_a_line_break` (DID NOT RAISE); `test_every_handled_format_refuses_a_raw_line_break`
  passed from the start (the ruling had already added es_settings_xml). GREEN after `_LINE_END`, the `set` refusal and
  the per-class `format`; the `_Ini` docstring names no app key. Formats and validate 62 passed; full suite 918
  passed, 1 skipped on 3.13 and 3.11.

## Open / blocked
- **INI value trim:** leading or trailing spaces in a value can never read back equal (`get` trims them). Ledgered by
  the coordinator for Task 5's compare or validation.
- **retroarch_cfg can't hold a `"` in a value**, as the app quotes values without escaping; a raw value with `"` is
  accepted, written as `key = "a"b"`, and reads back equal through `get` (first and last `"` stripped). Not verified
  against RetroArch's reader (no ad hoc source reading). Deferred by the coordinator to the final review.
- **The remap files' keys hold `+`/`-`** (`core_remap`, 256 of 823), which `_CFG_KEY` can't read; no route reaches a
  scoped file yet (impl-09's).
- **INI handling of PPSSPP's own escapes** (`\#`, quoted values keeping `#`) and its case-insensitive section and key
  match aren't modelled; `get` returns the text after `=` as is.
