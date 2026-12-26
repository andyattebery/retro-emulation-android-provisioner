# Core options, piece 5: frame sizes that know their options

## Status: Done
Started: ~2026-12-26 13:35 CST · Updated: 2026-12-26 14:28 CST
Built, reviewed and fixed on `claude/cool-poitras-0a4a9d`; the orchestration session checks and merges it. Plan: `plans/2026-12-26-core-options-5-frame-sizes.md`.

## Goal
Piece 5 of `plans/2026-12-25-core-options-design.md` and only that: the section "A frame size that depends on an option". A stored frame lists the
options it was read at; where a system's value in effect is another, whole-number scaling has no size to go by. Piece 6 (an option's value
mapped to a frame) stays unbuilt: until then a changed option always means no size. No handheld. The orchestration session merges.

## Decisions
- **The value in effect is what the options file a system's games use holds once the run is done,** worked out by piece 4's own code. The design says "the one
  reap wants, else the one the file on the device holds, else the default"; the two differ only where reap leaves a value changed on the device, or writes no
  options at all (`global_core_options`). There the game draws at the device's value, so the device's counts.
- **The options are on the `Frame` (`at`), not among a number's lines:** one list for the whole frame, each held to the options the same scan read. A size reads
  the same way for all 18 cores, whatever form the core's source has.
- **The Saturn's entry lists its option too,** though it has no size: with its 720p option it has one, which reap doesn't know.
- **The N64's size is stated, 640x480 at `640x480`,** no longer read from the option's default: a new default stops the scan and asks for the size to be read again.
- **An option gone, or with another default, is a scanner problem,** as an app's `FRAME_AT` is: `accept` stores nothing until the `Spec` is fixed.
- **A value reap doesn't have among an option's choices counts as a change,** though RetroArch starts an option at its default for a choice the core has dropped: a newer core may have the
  choice, and draw another size with it.
- **A size that isn't needed gets no note:** under `display.aspect: stretch` the note is gone for any unknown size, since an option set in a menu would bring it on every run.
- **The options are worked out before the per-core and per-system settings and listed after them,** so there is one place that says what a file will hold, and `plan`'s order stays.

## Progress
- 2026-12-26 13:42 CST: read the design, the earlier pieces' records, `spec.md`, `architecture.md`, the frames' reader and `Spec`s, the settings step. The suite before any change: 3382 passed,
  1 skipped. A scan of the 24 cores: no change in 22, and two branches moved with nothing changed (fbneo, stella).
- 2026-12-26 13:52 CST: docs committed (`e13ea5c`). The whole change drafted in a scratch copy: 3409 passed, 1 skipped, on 3.13 and 3.11. The options the new lists hold are the ones the old patterns
  named, compared by a script: 18 cores, 58 options, 36 frames. In the copy a scan of the 24 cores listed the new `at` of those 18 and nothing else, no size changed, and
  after `accept` a second scan said no change 24 times.
- The command line on the simulated RP5 (made-up pack, APK and buildbot; a Game Gear, which seven whole steps fill to 93.3%), from the draft: with `genesis_plus_gx_overscan: full` in the
  config, `plan` puts whole steps off for the Game Gear beside the option it writes, with the note, and a second `plan` has the note alone. With the option only in the device's
  file, the same, and nothing of the option itself. Turned off again there, whole steps come back.
- The plan written: `plans/2026-12-26-core-options-5-frame-sizes.md`.
- 2026-12-26 14:08 CST: the pre-flight (a fresh Opus agent, its own copy): nothing Critical, three Important, four Minor; all fixed in the plan but for one kept as it is and one in the backlog. The plan's
  "Pre-flight" has them. The draft after the fixes: 3413 passed, 1 skipped, on both.
- Tasks 1 and 2 built by an Opus agent, one commit each (`f757712`, `4138507`), every patch as written; an import nothing uses any more went in `fc51b1a`.
- 2026-12-26 14:25 CST: on `fc51b1a`, a scan of the 24 cores twice: no change 24 times, exit 0, both times. The command line on the simulated RP5 again, from the built code: as from the draft.
- An independent review by an agent that had seen none of it: nothing Critical, one Important (Pokémon Mini with `global_core_options` on, until then in the backlog: one line fixes it), nine Minor.
  Fixed in `b4d8460`, but for a check that states the rule and changes nothing, left, and one that is in the backlog. 4,400 applies in random sequences against its own model of which file RetroArch reads:
  no other mismatch, and every second plan quiet. On `b4d8460`: 3418 passed, 1 skipped, on 3.13 and 3.11; four breakages of the lines the new tests are for are each caught.
- 2026-12-26 14:28 CST: the reviewer's recheck of `b4d8460`: every finding settled, 5,920 more random applies with Pokémon Mini and the global switch, no mismatch. Two Minor points more, an order no test held and an unclear
  sentence, both fixed in the last code commit.

## Open / blocked
- Not verified: a handheld; the real pack, APKs and buildbot, which only stood-in ones were used for; whether RetroArch saves an option when reap force-stops it; that each `at` names every option
  that can change its size, since the lists are the ones the old patterns had.
- Leftovers are in `tasks/backlog.md`, "From core options piece 5".
