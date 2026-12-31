# ES-DE settings: design

## Status: In progress
Started: 2026-12-31 17:13 CST · Updated: 2026-12-31 17:28 CST
Research and the design view are written; an independent review is reading the design. No decision is the user's yet.

## Goal

Work out how reap should configure ES-DE beyond what it sets today (the emulator for each system, the folders,
`MediaDirectory`), and bring the user a design view to approve. The user asked for their ScreenScraper account, their
theme, "etc" (2026-12-31). Nothing is built before approval.

Outputs:

- research: `tasks/2026-12-31-esde-settings-research.md`
- design view: `plans/2026-12-31-esde-settings-design.md`

## Decisions

Mine, in writing the design; the user's five are in the design view and not made yet.

- **ES-DE's source was read by named file and token, to plan a scanner extension, and nothing from it went into reap's
  data.** Why: the stored scan has no choices, no names and no theme facts, and the design has to say which files a
  reader would parse. Each fact in the research carries its file and line.
- **The general shape for a secret is a name in the config, not a second config tier.** A `secrets.yaml` merged as a
  tier was considered and dropped: the waterfall has seven tiers with a fixed order, and a secret needs no order, only a
  place that isn't committed. A map as the value (`{env: NAME}`) was dropped too: under `raw` a map is a deeper key
  path, so the reference has to be one text, as `card:ROMs` is.
- **RetroAchievements is out.** Every app but RetroArch holds a token its own login makes (the stored scans), so an
  account setting for it is mostly by hand and needs its own design.
- **A theme's choices are checked against its `capabilities.xml`, never against ES-DE's theme list.** The list holds
  names for people (`Grid Covers`); the key takes the file's names.
- **`linear-es-de` is the one theme taken as shipped.** The Android build files are closed; the list offers Modern and
  Slate to Android as downloads, and the source falls back to Linear by name. A device read settles it (check 4).
- **Custom systems are not an "etc" candidate.** Every default emulator has a command of ES-DE's own; the old backlog
  line (81) stays as it is.
- **No sibling thread was asked for a device read.** The one read that would help (which themes are on a handheld) doesn't
  change the design's shape; the other checks write to the device.
- **Rejected: writing `es_settings.xml` before ES-DE's first run.** reap finds the data folder by that file, and whether
  ES-DE's setup keeps one that is there isn't known. A new device takes two runs either way.

## Progress

- 2026-12-31 17:13 CST: task file started. Read `docs/spec.md` and `docs/architecture.md`.
- 2026-12-31 17:22 CST: research written and committed (`59e4b36`): reap's scan, mapping, file route and secret
  handling; ES-DE's theme folders, downloader, account keys and menu files at v3.5.0; ES-DE's theme list; the two older
  projects, which hold no ES-DE theme, scraper or account choice.
- 2026-12-31 17:28 CST: design view written and committed (`eb17fe2`), seven pieces and five decisions. A fresh reviewer is reading
  it against the code and the research.

## Open / blocked

(nothing yet)
