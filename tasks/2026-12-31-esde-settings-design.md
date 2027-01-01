# ES-DE settings: design

## Status: Done
Started: 2026-12-31 17:13 CST · Updated: 2026-12-31 20:26 CST
The design is approved and handed to the orchestration session; nothing is built. Piece 1 (secrets by name) is first.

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
- **Custom systems are not an "etc" candidate.** Every default emulator has a command of ES-DE's own, by a rough check of
  the 49 default systems against the scan's commands (the N64's through its core's build id); the old backlog line (81)
  stays as it is.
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

- 2026-12-31 17:34 CST: the review came back with eleven findings and five smaller ones. Each was checked against its cited
  lines (ES-DE's source for the transitions, the theme folders' order and the account; `settings/wanted.py` for a setting
  reaching every app; `writing.md` for the options record) and taken in; the design's last section says what became of
  each. Three changed the design's shape: the account is its own `accounts:` block and not a setting; a secret is outside
  the left-on-the-device rule, so nothing made from one is recorded; `transitions` takes ES-DE's own three.
- 2026-12-31 17:34 CST: the Obtainium settings thread sent eight requirements for the secrets scheme (its token goes into a file the
  user picks on the handheld). All eight are in piece 1 as general rules: a secret on its way, never on a command line,
  never in an error, dropped as it is read back, an empty look-up is a problem, `none` to opt out, and one hash function
  for an app reap can't read, with its cost. Answered it with where the scheme is.
- 2026-12-31 17:34 CST: leftovers written to `tasks/backlog.md` (four lines under "Waits on a named plan", six under "Anyone, when
  passing").
- 2026-12-31 20:23 CST: the user answered the five decisions on cards: named secrets with the three sources, an `accounts` block,
  reap downloads and copies the theme, a change made in ES-DE is left, and all four groups of other settings. Recorded in
  the design view, "The user's answers".
- 2026-12-31 20:26 CST: the user approved the design as a whole on a card: "Approved". The orchestration session is told the branch, the
  commit and the first piece.

## Open / blocked

- Nothing for this task. The seven pieces each get a plan of their own; their leftovers are in `tasks/backlog.md`.

## Review of this task's two documents (2026-12-31)

Read end to end after the review's findings went in.

- **Names:** `accounts.screenscraper`, `apps.esde.theme`, `secret:`/`env:`/`command:`/`none`, `kept_on_device`,
  `themes`/`downloaded_themes` are used the same way in the flow, "What you write", "File shapes" and the decisions.
- **Structure:** the design view has the sections reap's two recent ones have: what it is for, pieces, flow, what you
  write, what `plan` shows, enforced or convention, device checks, build order, decisions, not in these pieces, open,
  the review's findings.
- **Leftovers:** none in the documents; ten lines in the backlog.
- **Goal:** the two required things (account, theme) each have a usable piece early (2 and 3); the "etc" is decision 5.
