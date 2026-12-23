# Display, the first pieces: writing the design view

## Status: Done
Started: 2026-12-22 18:09 CST · Updated: 2026-12-23 07:49 CST
The design view is written and the user has answered its nine decisions; `plans/2026-12-22-display-first-pieces-design.md`
holds the design as decided. No plan is written and nothing is built: the plan waits for the system-files thread to
merge, since both change `src/reap/settings/`.

**Since revised:** an independent review found the design wrong in places, and it was rewritten on 2026-12-23 to the
review and the user's answers to it. The record of that is `tasks/2026-12-22-display-design-revision.md`; what follows
is how the first form was written.

## Goal

A design view the user can decide on, for the first three pieces of the display work in the order they chose
(`tasks/2026-12-22-display-shaders-core-options-research.md`, section 10): screen facts for each model, each system's
native size, and the plain display settings with the two rules. The plan follows their answers.

## Decisions

- **Drawn from real output, not memory.** The screen schema comes from the RP5's `dumpsys display` (read today) and
  the earlier project's captures of the Nova's and the Thor's (`retro-emulation-scripts/tests/fixtures/{nova,thor}/dumpsys-display.txt`).
  Those captures settle a point the research left open: the Thor's second screen lists a 120 Hz mode as well as 60
  (2026-09-19), and was running at 60.
- **App values read from each app's source,** from named files fetched at the commit each mapping was reviewed at
  (PPSSPP `v2.0.2`, Dolphin `2609b`, Flycast `v2.7`), into the scratchpad. reap's maintainer caches under
  `var/sources/` hold only the files the scanners read, and were left alone.
- **Whole-number scaling as a three-way policy** (`never`, `always`, `when_close`), not a switch with a rule beside it:
  the waterfall has no "unset", so a tier that turned it on could never hand it back to the rule. That leaves no plain
  switch in these pieces, which is put to the user as decision 3 (when the `bool` type is built).
  **Rejected by the user:** "there should just be a "integer scale" bool setting that uses 0.93 for this when true. and
  with integer scale off, it should fill the screen". Their shape is simpler and loses nothing: a share of 0 gives
  "always". My worry came from giving the switch a forced-on state it didn't need.
- **A rule's share measured against the picture that fills the screen,** not against the panel's height: a GBA picture
  on a 4:3 panel is bound by the width, and 5x of it is 93.8% of what fits, though 83% of the height. The research's
  table used the height; the design's table is the corrected one.
- **The per-core mapping file arrives here,** holding native sizes only: a native size is what a core draws, and
  decision 11 already made that file the home of what a maintainer decides about a core.
- **Each recommendation is the design I think better, with its cost beside it** (the user's question at decision 4 of
  the research).

## Progress

- 2026-12-22 18:09 CST: started. Read the model-probe design view for its shape, and the code the pieces touch:
  `appdata/settings.py`, `appdata/controller.py`, `appdata/mapping.py`, `config/settings.py`, `config/builtin.py`,
  `config/show.py`, `config/merge.py`, `settings/wanted.py`, `settings/encoders.py`, `scan/models.py`, `scan/cli.py`.
- 2026-12-22 18:17 CST: the design view written and checked: its tables' shapes, its YAML and JSON (parsed), each of the 16 mapped
  keys against the stored scans (all found), its line numbers against the files. Six corrections made in the check
  (the count of recorded native sizes, three line numbers, PokeMini's multiple, PPSSPP's backend form, since the
  settings step applies no `written_as`).
- 2026-12-22 19:03 CST: went through the nine decisions with the user, one at a time. Five went as recommended (the models file
  in two blocks, native sizes per core and app, derived values as a field, a setting with no default, `unsupported`).
  Four changed the design: no format number is bumped before a release (the user's question); resolution gets its own
  target, a factor of the panel set by chipset, since it is "tune for the soc capability not only for the panel";
  whole-number scaling is a `bool`, which brings the `bool` type and each app's words for true and false into this
  plan; and the target ships at 0.95 on the 865 and 1.5 on the 8 Gen 2. Sections 1 to 5 of the design view rewritten to
  match, and its data blocks, mapped keys, boolean words and resolution table checked again by script.

## Open / blocked

- Nothing waits on the user. Next is the plan, after the system-files thread merges.
- For the other threads: no format number is bumped before reap's first release.
- Found on the way, not part of this design: the settings step applies no key's `written_as` (only the bind device's),
  so a raw `GraphicsBackend` for PPSSPP would be written without its name. In the backlog.
