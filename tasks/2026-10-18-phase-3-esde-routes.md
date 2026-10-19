# phase 3: ES-DE's routes

## Status: Done
Started: 2026-10-18 23:32 CDT · Updated: 2026-10-18 23:36 CDT
ES-DE's mapping written (`first_run: pick`, `controls.layout` → `InputSwapButtons`); 804 passed on both Pythons.
Committed; the per-system emulator block is impl-09's (user).

## Goal
Phase 3 of plans/2026-10-13-app-configuration.md, third app: ES-DE's mapping lines in `src/reap/data/apps/esde.yaml`,
by the RetroArch and PPSSPP runs' method: a design view, the uncertain lines as questions, then the lines on the
user's answers. ES-DE is a frontend: no hotkeys (scanning.md's starting facts), so the open items are
`controls.layout`, `first_run`, `chords`, `binds`, and how `systems.<system>.emulator` reaches `gamelist.xml`.

## Decisions
- **`controls.layout` → `InputSwapButtons`** (certain by label "SWAP THE A/B AND X/Y BUTTONS", `GuiMenu.cpp:1574`,
  from the 2026-10-14 research): `false` is `xbox` because ES-DE's unswapped positions are SDL's, A south.
- **No hotkey lines, no `chords`, no `binds`, no `unbound`:** ES-DE has no hotkey keys and no binds file in the scan
  (`es_input.xml` is unread). The lines followed earlier rulings, so they were written with the design view rather
  than after it; the one question is scope.
- **The per-system emulator (`systems.<system>.emulator` → `gamelist.xml`) can't be a mapping line today:** it isn't a
  `settings.json` name. The user ("leave it to impl-09"): impl-09's plan adds the block; backlog line written.

## Progress
- 2026-10-18 23:32 CDT — task file created; reading begins.
- 2026-10-18 23:34 CDT — read: esde.scan.json's places, input, the `Input*` keys and the gamelist key; the research's
  data-folder, first-run, per-system-emulator and Input sections; the ES-DE backlog lines; defaults.md's systems
  notes. Design view written (plans/2026-10-18-phase-3-esde-design.md); esde.yaml written; spec Status; two backlog
  lines (impl-09's emulator block; phase 6's Thor/DMG face-button check). 804 passed, 1 skipped on 3.13 and 3.11;
  `reap-scan apps scan esde --reviewed` reproduces the stored scan.

- 2026-10-18 23:36 CDT — the user: "yeah, leave it to impl-09. commit and continue"; committed.

## Open / blocked
- Nothing. Next app: melonDS. The two backlog lines from this run are in tasks/backlog.md.
