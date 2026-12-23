# Review of the display design view: the run

## Status: Done
Started: 2026-12-22 19:11 CST · Updated: 2026-12-22 19:30 CST
The review is written: `tasks/2026-12-22-display-design-review.md`. Nothing in the design, the research, `docs/` or
`src/` was changed, and nothing was written to a device.

## Goal

An independent review of `plans/2026-12-22-display-first-pieces-design.md`, asked for by the user ("have a fresh fable
thread review the display design"). The findings go to `tasks/2026-12-22-display-design-review.md`.

## Decisions

- **The case set came first, from the real sources,** before the design was opened: `defaults.yaml`, `settings.json`,
  `profiles.yaml`, the models files, every stored scan and mapping, the connected RP5, and the earlier project's
  `natives`, `device_specs.yaml` and two `dumpsys display` captures (facts only).
- **The user's recorded answers aren't re-argued.** Where the design doesn't carry one out, where two conflict, or
  where one rests on a fact that isn't so, the review says so and puts it as a question (Q1 to Q9).
- **App source was read to check cited lines, not to gather facts for reap's data.** Dolphin's and PPSSPP's cited
  files came from the main checkout's `var/sources/` caches with `git --no-lazy-fetch show`, which fetches and writes
  nothing. Files the caches don't hold (PPSSPP's `PresentationCommon.cpp` and `Parsers.cpp`, five of Flycast's,
  RetroArch's `gfx/video_driver.c`) were fetched from GitHub at each mapping's reviewed commit into the scratchpad.
  Why go past the cited lines: the design's whole-number rule is a claim about what each app does with its switch, and
  only the code that reads the switch can show it. That is where finding 4.1 came from.
- **One subagent, on Opus, for the 24 cores.** No cache holds a core's source. It was given the cores, their stored
  commits and the design's two definitions of size and shape, and not the design's numbers or what I suspected. I read
  the deciding lines of three cores myself afterwards (Genesis Plus GX, PCE Fast, PicoDrive) and they are as it
  reported; the other 21 are its reading, and the review says so. Its table is the review's appendix, since the
  scratchpad doesn't last.
- **A quote is the user's only when the words are theirs.** The first draft quoted two memory notes' "how to apply"
  lines as the user's rules. Those lines are an earlier thread's reading. The review now quotes the user's own words
  ("not repeatable"; "for apps that you can scan, that should write what isn't supported") or cites the doc.
- **Tried and dropped:** a finding that the rules name settings in code, against `settings.md:252-253`. `wanted.py`
  already names `hotkeys.modifier`, `controls.layout` and `folders.roms`, so the doc's sentence is loose today and the
  design adds nothing new there. What survived of it is finding 3.1, the three numbers nothing routes.

## Progress

- 2026-12-22 19:11 CST: started. Read `CLAUDE.md`, `docs/spec.md`, `docs/architecture.md` and the topic docs
  (settings, scanning, writing, configuration, devices, defaults).
- 2026-12-22 19:14 CST: the case set, by script and from the RP5 (`wm size`, `wm density`, `dumpsys display`): counts
  at the top of the review.
- 2026-12-22 19:18 CST: read the research and then the design, start to finish. Then its claims against the code
  (`appdata/settings.py`, `appdata/mapping.py`, `config/settings.py`, `merge.py`, `builtin.py`, `validate.py`,
  `settings/wanted.py`, `encoders.py`, `scoped.py`, `scan/cli.py`, `scan/cores.py`) and the 16 mapped keys against the
  stored scans.
- 2026-12-22 19:24 CST: the design's source citations checked (all as cited), both tables recomputed (all cells right
  for the inputs assumed), and RetroArch's, PPSSPP's and Flycast's whole-number scaling code read.
- 2026-12-22 19:26 CST: the suite on both Pythons: 1,780 passed, 1 skipped on each.
- 2026-12-22 19:29 CST: the subagent's report on the 24 cores, three cores spot-checked, the whole-number table
  recomputed from what the cores report: six answers differ from the design's.
- 2026-12-22 19:30 CST: the review written and read through; two counts and four attributions corrected on the read.

## Open / blocked

- Nothing is blocked. The review's seven blocking findings and nine questions wait on the display thread and the user.
- **No line was added to `tasks/backlog.md`,** which the rule for leftovers asks for: this run was told to write two
  files only. The review's minor findings (0.1, 0.2, P.1, 1.4, 2.6, 3.6, 3.7, 3.8, 4.7, 5.2, 6.2) are the leftovers,
  and the session that started this run was told so, to put them in the backlog with the display thread's lines.
