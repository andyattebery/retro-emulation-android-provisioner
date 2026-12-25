# Review fixes: the settings step and its docs

## Status: In progress
Started: 2026-12-25 16:39 CST · Updated: 2026-12-25 16:46 CST
A3, A4 and A6 are fixed; the shader findings, the doc rows and the tests are next.

## Goal
Fix what `tasks/2026-12-24-review-of-the-deadline-work.md` found in `src/reap/settings/` and in `docs/topics/settings.md`, `writing.md`
and `defaults.md`: A2, A3, A4, A6, A7; C1, C5, C6, C7, C12, C13; and the planted faults (E) there that no test noticed. Each
is reproduced first. Not ours: `src/reap/obtainium/`, `src/reap/scan/`, `src/reap/config/` and their docs.

## Decisions
- **A3: RetroArch itself and a core get no answer from the whole-number rule,** where they got false. Why: `true` promises whole
  steps where they nearly fill the screen, and one false for the whole app also reached what no rule had looked at (a game in a
  subfolder, a system that isn't enabled). settings.md already said that a setting is left alone where a rule has nothing to go
  by, and false for "no one size" was its one exception. The design (`plans/2026-12-22-display-first-pieces-design.md:380`) had
  asked for false in `retroarch.cfg`, on the assumption that it held false already ("false is RetroArch's own", :501).
  - Cost: on a device where you turned it on in the menu, each enabled system it doesn't suit gets a file of its own (26 with
    the whole set on an RP5), where one line in `retroarch.cfg` did it. With RetroArch's own false, nothing changes.
  - Rejected: keeping the write and printing a reason beside it. It quiets the finding and still turns off what you turned on.
- **A system whose games each have their own size still gets false** at a share above 0, now with why. Left alone instead, its file
  would keep a `true` from a share of 0 after you took that share out of your config.
- **A4: a share of 0 gives true without a size,** for a system and not for the app: written to `retroarch.cfg`, it would stay
  there after the share was gone.

## Progress
- 2026-12-25 16:39 CST: read the review, the settings code, the three docs, the display design and the shader tests.
- 2026-12-25 ~16:43 CST: all reproduced on made-up devices, by one script over the tests' fakes:
  - A2: with a `global.slangp`, and with a `Snes9x/Snes9x.slangp`, of the user's: thirteen new presets, no note about either.
  - A3: `retroarch.cfg video_scale_integer 'true' -> 'false'`, no reason, and seven systems' files `true`.
  - A4: no line and no note for the Neo Geo, the Saturn and both arcade systems; `true` for the SNES.
  - A6: "the settings for nintendo_snes won't take effect" with `false` in the config and in `retroarch.cfg`.
  - A7, a refused look: the switch is still set true. A7, the unpacking: RetroArch was closed only because another file of its
    was written afterwards; with a preset alone to write, nothing would close it. A7, a cut-off preset: the next run says it
    "isn't one reap wrote".
- 2026-12-25 ~16:44 CST: baseline, 2490 passed and 1 skipped on 3.13.
- 2026-12-25 16:46 CST: A3, A4 and A6 fixed, each with a test that failed first; settings.md and writing.md say it. 3.13: 2501 passed, 1 skipped.

## Open / blocked
- A2's second half, whether a default look should leave a device alone that has a shader of the user's, is the user's; the
  orchestration session asks and sends the answer.
