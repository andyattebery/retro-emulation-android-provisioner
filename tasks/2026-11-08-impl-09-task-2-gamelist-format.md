# impl-09 Task 2: the es_gamelist_xml format handler

## Status: Done
Started: 2026-11-08 23:23 CST · Updated: 2026-11-08 23:29 CST
`_EsGamelistXml` built and registered; `FORMATS_HANDLED` and `_LINE_FORMATS` hold `es_gamelist_xml`; 1126 passed,
1 skipped on 3.13 and 3.11. Committed on `impl-09-scoped-files`.

## Goal
`_EsGamelistXml` in `src/reap/settings/formats.py` over `_Lines`: one key, `("alternativeEmulator", "label")`, read
from `<alternativeEmulator><label>…</label></alternativeEmulator>` on one line or three, before `<gameList>` or inside
it; `set` rewrites the label in place or inserts the three lines before the first `<gameList` line; empty bytes render
ES-DE's own new gamelist. `FORMATS_HANDLED` and `appdata._LINE_FORMATS` gain the format. Brief:
`.superpowers/sdd/impl-09-scoped-files/task-2-brief.md`.

## Decisions
- **Found by line shape, nesting not tracked.** The one-line form is one regex; the three-line form is a start-tag
  line, a `<label>…</label>` line and an end-tag line in a row. Neither checks whether the element sits at the top level
  or directly in `<gameList>`: telling that apart means following every game's tags, and the design names no third
  place (ES-DE's source not read here). A `&lt;alternativeEmulator&gt;` inside a `<desc>` is escaped text and never matches (probed on a
  20,000-game list: 2.5 MB, parse + get + keys + set + render in 0.07 s).
- **Both places at once:** the Document protocol's rule holds (the last occurrence is read, every one is written). Not
  a case ES-DE produces; no special path for it.
- **The key is checked before the line break**, so `set(("name",), "a\nb")` says "holds one key" rather than naming
  `alternativeEmulator/label` in a line-break message about another key.
- **An empty file goes through the same insert:** `set` on no lines appends `<?xml version="1.0"?>` and `<gameList />`,
  then inserts the three lines before `<gameList />` like any file. One insert path; the brief's skeleton comes out
  byte for byte (LF, since `_Lines` of `b""` takes LF).
- **The value is escaped as element text: `escape(value)`** (&, <, >), quotes left as they are; reading unescapes all
  five entities, as es_settings_xml does.
- **`_HANDLERS: dict[str, type[_Handler] | type[_EsGamelistXml]]`**, as the brief says; the class follows the Document
  protocol structurally.
- **Not handled, as they don't occur:** an empty `<label />` (ES-DE removes the element for the default command rather
  than writing it empty; this handler would read None and add a second element); `<gameList>` on the XML
  declaration's line (the element would be inserted before the declaration). A file without `<gameList>` that holds the
  element is rewritten in place without the "no <gameList>" refusal.
- **The module docstring's "a key it adds is a new line" became "goes on new lines"**: the gamelist's key is three.

## Progress
- 2026-11-08 23:26 CST: RED: the brief's five tests added after the es_settings_xml block, and `("es_gamelist_xml",
  GAMELIST, LABEL)` added to `test_set_refuses_a_value_with_a_line_break`'s cases. `uv run pytest
  tests/test_settings_formats.py -q -k "gamelist or line_break"`: 6 failed, 2 passed, every failure
  `es_gamelist_xml: no handler for this format`.
- ~2026-11-08 23:28 CST: GREEN: `_EsGamelistXml` in formats.py, `_LINE_FORMATS` widened; one more test,
  `test_gamelist_reads_only_its_one_key` (the Interfaces' "any other key: None"). `uv run pytest
  tests/test_settings_formats.py -q`: 27 passed. Full suite: `uv run pytest -q` 1126 passed, 1 skipped; `uv run
  --isolated --python 3.11 pytest -q` 1126 passed, 1 skipped (baseline 1121 + 6 new − 1 parametrized no-handler case).
- 2026-11-08 23:29 CST: self-review of the diff; docstrings reworded to say only what reap does (no claim about how
  ES-DE escapes).

## Open
- `docs/topics/writing.md` "Encoders and formats" (lines 470–481) still says three handlers are built and that
  `es_gamelist_xml` waits; Task 8's file list doesn't name that bullet. For the controller to fold into Task 8.
