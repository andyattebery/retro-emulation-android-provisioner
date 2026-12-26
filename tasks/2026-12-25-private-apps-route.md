# A route for the apps reap can only list by hand

## Status: Done
Started: 2026-12-25 16:48 CST · Updated: 2026-12-25 17:42 CST
The research and the design view are committed, the design is approved, and nothing is built. The plans for its pieces aren't written.

## Goal
Research and design how reap could set, without root and with as few taps as possible, the settings of ARMSX2,
WatermelonDS, melonDS, hakuX and DuckStation, which it can only list by hand today. A design view for the user, no code.
The brief is from the orchestration session (`tasks/2026-12-22-gc-ps2-rp5.md` on `main`).

Outputs:
- `tasks/2026-12-25-private-apps-route-research.md`: what each app offers, with file and line.
- `plans/2026-12-25-private-apps-route-design.md`: the design view.

## Decisions
- **Research by one subagent per app, then the load-bearing facts read again here.** The brief asks for file and line on every
  fact; five reads in parallel took about ten minutes. Each section of the research file says which lines were read twice.
- **The research file holds notes, not reap's data.** The user's rule is that an app's facts reach reap through a scanner. So
  the design says, for each fact it wants in a stored scan, which scanner reads it.
- **Three mechanisms, not one route.** No single way reaches all five apps: WatermelonDS and ARMSX2 take a file in, melonDS and
  hakuX take nothing but taps, DuckStation is closed and about to be replaced. The design keeps them as separate pieces so
  the cheap, certain ones don't wait on the uncertain one.
- **The mapping line names the app's private key,** and the copy that carries it is a place in the scan. Tried first in my
  head: a line naming the import file and a path in it, as the provisional `import` shape does. Dropped, because the same
  line then couldn't fall back to by hand or be read back, and by-hand lines already name private keys.
- **Not proposed: ARMSX2's restore zip.** It is the only file that reaches its hotkeys, and it replaces the whole private
  preferences file, so reap would author keys it doesn't manage. Recorded in the design under "Considered, and not proposed".
- **Not proposed: a file per game** (WatermelonDS's `<rom>.opts`, DuckStation's `<serial>.ini`), though both need no tap: hundreds
  of files in the user's ROM folders, each cutting its game loose from the app's own settings.

- **The user's decisions,** on cards, 2026-12-25 17:35 CST, each in their words:
  - scripted taps: "After its checks (Recommended)";
  - an app newer than the release reap read: "Hold it back (Recommended)";
  - DuckStation: "Try the beta now". The recommendation was to wait for the new app. So the design gains check 16 (the
    beta on one handheld, with exact steps) and piece 6 (DuckStation's scanner, after that check);
  - the approval: "Well won't my answers to the previous questions change it?" Not an approval. Answered: the first two
    were the recommendations already written, the third changed the DuckStation part. Asked again after the change.
- **The beta goes in through `extra-apks/`,** not `adb install` by hand: reap installs an extra APK in place of the pack's for
  the same package, checks its signer, and then never downgrades it.
- **The device step isn't this thread's.** The brief says no device is used here; check 16 is written out in the design for
  whoever runs it with the user.

## Progress
- ~2026-12-25 16:55 CST: read `docs/spec.md`, `docs/architecture.md`, `writing.md` (routes, places, hotkeys, binds, records)
  and `scanning.md` (stored scan, places, mapping, apps with no public source). The 24 by-hand lines of the RP5's first
  `apply`, from the RP5's `state.json` (`var/rp5-gift/var/devices/2d469d9a/state.json` in the main checkout, entries stamped
  06:01 UTC): DuckStation 10, ARMSX2 7, WatermelonDS 6, hakuX 1. melonDS wasn't installed (WatermelonDS is the DS default).
  The 11 folder picks listed two minutes later are a separate count.

- 2026-12-25 17:01 CST: sources cloned at the stored scans' commits (ARMSX2 `c1bd6b2a`, WatermelonDS `5545a758`, melonDS
  `5ec3648d`, hakuX `a90f01ee`) and DuckStation's public core at `611bb8fb`, which `git describe --match 0.1` names
  `0.1-8969`, the installed build's number. Five subagents on Opus dispatched: ARMSX2, the melonDS family, hakuX,
  DuckStation, and what adb can do on Android 13. Read here meanwhile: WatermelonDS's `SettingsBackupManager.kt` and its three
  callers (the restore still exists at 0.8.1 and carries the binds file), ARMSX2's `ConfigStore.kt:604-673` (a settings file
  in the data folder that a fresh install adopts and that the app rewrites at each save).

- 2026-12-25 17:12 CST: all five reads in. Read again here at the cited lines: hakuX's default map, backup filter, debug
  property and launch intent; ARMSX2's restore and settings-file reader; WatermelonDS's whole backup manager and its
  callers; melonDS's hidden rows and manifest; DuckStation's settings layers, per-game path and Android-only hotkey
  exclusions, and `core.cpp` at head. The project's beta page was fetched a second time by a separate agent. The research
  file is written, 452 lines.
- 2026-12-25 17:17 CST: design view drafted and committed with the research (`a8d9840`). A fresh subagent on Opus is reviewing
  it against the sources and the schema.

- 2026-12-25 17:31 CST: the review is in (27 findings: 4 critical, 17 important, 6 minor; it checked the count, the copies' behaviour and
  the capture code against the sources, and not the AOSP claims, the beta page, or hakuX's screen paths). Its four critical
  claims were read again here (`src/reap/settings/places.py:296-311`, `docs/topics/writing.md:952`, ARMSX2's
  `ConfigStore.kt:232-296`, the stored scans' key types) and hold. The design is rewritten to them; the table below says
  what became of each.

### The review's findings

`D:` is the design at `a8d9840`, the version reviewed.

| # | finding | what became of it |
|---|---|---|
| C1 | `melonDualDS.opts` spelled with `at` resolves to nowhere: a place stops at a condition on a private key | a copy has its own rule and its own fact, `in`: every folder it may be in is written and read ("Where a copy is") |
| C2 | "the type the scan gives" doesn't exist: the keys that matter are all `enum` | a key fact, `stored_as`, and which scanner reads it |
| C3 | an old copy on a card reads as "all done" on a new install | "Which file is this install's own": the bytes on record, the file's time against the install's, and a record of the hand-over |
| C4 | ARMSX2's own folder doesn't exist on a fresh handheld, and reap may not make it or open the app | the file goes only into a `data_folder` you set; check 6 says whether the default folder can follow |
| I1 | "Import game settings" and the prepared setup left out | both under "Considered, and not proposed", with why |
| I2 | hakuX's `binds` shape not given; `binds` beside a `controls.layout` line already means something else | hakuX's YAML is shown; a `binds` block replaces the line |
| I3 | a `Key` can't hold a default of two binds, and the file is a list | the binds file gets a format of its own, with `binding` values in the encoder's text form |
| I4 | `holds` can't say which keys ARMSX2's button-map file has | `only`, with a pattern |
| I5 | no rule for a key the copy lacks | the key's stored default, as the file route |
| I6 | a file ARMSX2 can't read does the harm a wrong type does | named, with the way out: reap writes `{"games": {}}` over its own untouched file |
| I7 | check 4's pass condition fails on right behaviour | check 5 now passes on the two values kept and `autoTune` added |
| I8 | the button-map file is "listed again" by the table and "listed once" by the text | the table has the case: a copy the app never writes is listed once |
| I9 | replacing a set-up app's whole button map isn't a small thing | it no longer happens: an app already set up has nothing replaced, and gets a note on how to let reap read it |
| I10 | the RP5's hotkeys, set by hand and on record, would be asked for again | lines on record stay as they are |
| I11 | no row for reap's file waiting while the config changes | added: written again |
| I12 | the instruction leaves out closing the app | "then close WatermelonDS", and check 3 says whether it's needed |
| I13 | decision 2's cost is understated: a fresh handheld is ahead too | the cost says so, and that `reap-scan` is then run before a handheld is set up |
| I14 | a tap then a key is wrong for the DS apps: Clear first, and chords go through "Combo" | piece 5 is an outline that lists both; it gets its own design round |
| I15 | the screens above a key aren't in the scans for most of these keys | listed as scanner work in piece 5 |
| I16 | no check for the language switch; ARMSX2 has its own | check 13 |
| I17 | piece 3 can't start "now" if it waits on ARMSX2's checks | split into 3a (WatermelonDS) and 3b (ARMSX2) |
| M1 | "five things", four listed, wrong check numbers | renumbered; five checks, 9 to 13 |
| M2 | "a Thor or a Pocket DMG" isn't the whole set | "where the south button sends `BUTTON_B`" |
| M3 | DuckStation's block can't hold what use showed | a new field in the block, as its own small piece after check 14 |
| M4 | `holds`, `kept` and `ask` collide with names in use | `carries`, `written`, `steps`; `read` for when the app reads |
| M5 | reap's sparse file turns off ARMSX2's choice of renderer on a device without Vulkan 1.1 | said, under ARMSX2's two copies |
| M6 | the piece table doesn't list the docs | a line under the table |

- 2026-12-25 17:35 CST: decisions put to the user on four cards, after sending them the design file. Three answered; the fourth, the
  approval, came back as a question. Read at DuckStation's head for the beta trial: `src/core/android_strings.h:759`, `:965`
  and `src/core/core.cpp:266-268`, which point at `Android/data/…/files` for the new app's `settings.ini`. Design and research
  updated.

- 2026-12-25 17:42 CST: asked for the approval again, with the change named; the user answered "Approve". The design's header says so.
  Leftovers are in `tasks/backlog.md` (lines dated 2026-12-25, private-apps-route), and a note for the sibling threads is in
  the session group's notes folder, outside the repo.

## Summary at the end
- **Names:** the design's new words are `carries`, `in`, `read`, `written` (a copy's facts), `stored_as` (a key's), `through` (a
  line's) and `route` on `binds`; none is in the schema today, and `holds`, `kept` and `ask`, which the first draft used, are
  gone from the design. "Copy" is used in one sense throughout; reap's own `.reap-tmp` files are called temporary copies in
  the docs, which a plan should keep apart.
- **Structure:** research in `tasks/`, design in `plans/`, as the earlier design rounds; the design has the pieces, the
  flow, each file's shape, the checks, the decisions and what is enforced.
- **Leftovers:** no code, no docs change. The research file's sections for the four apps keep the subagents' line numbers;
  those behind a decision were read again and each section says which.
- **Goal:** the brief asked for a route per app, the general shape, the count against the 24 lines, numbered device checks,
  pieces with sizes, and the user's decisions. All are in the design; the count is 24, then 17, then 10.

## Open / blocked
- Nothing here. What waits: the plans for pieces 1 to 4; the device checks; DuckStation's beta (check 16). All in the backlog.
