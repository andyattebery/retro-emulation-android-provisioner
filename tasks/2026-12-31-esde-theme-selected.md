# ES-DE's theme, selected (piece 3)

## Status: In progress
Started: 2026-12-31 21:45 CST · Updated: 2026-12-31 22:10 CST
The docs are written; the plan is next.

## Goal

Build piece 3, and only piece 3, of `plans/2026-12-31-esde-settings-design.md`: `apps.esde.theme`, for a theme already on the
handheld. Pieces 4 (kept on the device), 5 (copied), 6 (fetched) and 7 (menus) are others'. Plan:
`plans/2026-12-31-esde-theme-selected.md`. Branch `claude/vibrant-pascal-dee0c1`.

## Decisions

- **The reader of `capabilities.xml` is in `reap.appdata`,** since the scanner (layer 3) and the settings step (layer 5) both
  read one, and a theme's facts are stored there too.
- **The scanner checks the words ES-DE reads in that file** (`variant`, `selectable`, …), so a release that renames one is a
  scanner problem, as for `es_settings.xml`'s writer.
- **The scan stores the folder names ES-DE passes over** (`themes-list`, and any that ends in `disabled`), which the design's
  file shape didn't have. Why: ES-DE's own downloader renames a theme to `<name>_DISABLED`, which still holds a
  `capabilities.xml`; reap would write its name, ES-DE would undo it, and `plan` would list it again on every run.
- **All three themes of the source tree are stored,** as the design's file shape says, and only the one ES-DE falls back to is
  taken as shipped. Device check 77 says whether the other two ship too.
- **A name matches in any case,** and reap writes the folder's own spelling: ES-DE compares theme names so (`ThemeData.h:206-211`).
- **A tier that names another theme starts the choices afresh.** The design says the block merges through the tiers. Merged key
  by key, a profile that names another theme would keep the first one's variant, which the tiers have no way to unset, and get
  a problem on every run. It is what a look in `shaders:` does.
- **`copy_to` is left out of the mapping's block:** piece 5 is what reads it.
- **A choice without a `name` is refused** once the tiers have merged: nothing says which theme it is of.

## Progress

- 2026-12-31 21:45 CST: read the design, its research, the repo's docs, the settings step, the scan schema and the mapping.
- 2026-12-31 21:55 CST: told the "secrets by name" session which files this piece changes. A scan of the reviewed release
  reproduces the stored one, and a scan of the newest (still v3.5.0) says no change, so `accept` will add the theme facts alone.

## Open / blocked

- Nothing.
