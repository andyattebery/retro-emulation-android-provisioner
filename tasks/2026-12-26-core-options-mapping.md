# Core options, piece 6: a mapping per core

## Status: Done
Started: ~2026-12-26 14:36 CST · Updated: 2026-12-26 15:53 CST
Built, reviewed and fixed on `claude/nostalgic-thompson-9182a3`; the orchestration session checks and merges it. Plan: `plans/2026-12-26-core-options-6-mapping.md`.

## Goal
Piece 6 of `plans/2026-12-25-core-options-design.md`, the last: `data/cores/<core>.yaml` says which option of a core one of reap's settings sets.
`display.resolution_scale` reaches the N64, Jaguar and Saturn cores. Sections 4 and 5, and Broken in "A new release". No handheld. The orchestration session merges.

## Decisions
- **The stored options are the design's listing:** 13 sizes for the N64 core, 2 for the Jaguar's, 6 for the Saturn's, each with the default the design gives. Nothing differs.
- **A number you set counts as typed at any level,** `settings:` included; what `auto` comes to never does, though you typed `auto`. The design's second table is for "a value nobody typed".
- **A value nobody typed goes on record as such.** The record didn't say which values were typed, so naming an option in the config, after reap had worked the same value out and you had changed
  it on the device, would have been left with "was changed on the device". The design and `writing.md` both promise it is written.
- **`auto` at an option's default makes no record,** so the N64 core has no line in an RP5's plan. A record of a default nobody typed decides nothing.
- **A setting that comes to nothing** (a scale the core hasn't got, `auto` with no size) leaves an option you named less specifically in effect.
- **A core's one size** is the frame all its stored systems share. A mapped core whose systems differed would get nothing from `auto`; none does today.
- **A system's worked-out value goes by its core's file and record** where the system has no file, so a size chosen there is left for the system too.
- **A setting worked out by another rule than `resolution_fit` can't be mapped:** `integer_fit` goes by more than a core's own size. No mapping asks for one.
- **The record keeps two maps, typed and untyped values.** The review proposed one map of value and typed; the smaller change closes the bug it found without rewriting what piece 4 tested.
- **A `state.json` with an options write cut off under piece 4's code isn't read:** its entries have two parts, now three. The file is reshaped before the first release, as agreed.

## Progress
- 2026-12-26 14:45 CST: read the design, pieces 1 to 5's records, the code and the docs. The suite before any change: 3419 passed, 1 skipped, on 3.13 and 3.11.
- 2026-12-26 14:56 CST: docs committed (`b07c257`). The whole change drafted in a scratch copy: 3478 passed, 1 skipped, on 3.13 and 3.11. From the draft: a scan of the 24 cores says no change 24 times;
  on a simulated RP5 with no config the second `apply` writes `virtualjaguar_internal_resolution` at `2x` and nothing else of the kind, and a simulated Thor gets nothing. The plan is written, and its
  pre-flight is running (a fresh Opus agent, its own copy).
- 2026-12-26 15:28 CST: the pre-flight: nothing Critical, one Important (a worked-out value for one system went over a size put back to the default in the core's file), four Minor; fixed in the draft and the docs, with tests.
  3487 passed, 1 skipped, on both.
- Tasks 1 to 3 built by an Opus agent, one commit each, every block as written. It found the note on one file for every core naming a system with nothing to write; fixed in `c82a1aa`.
- An independent review by an agent that had seen none of it: nothing Critical, one Important (a worked-out value whose write was cut off, then named in the config, was never written), seven Minor. Fixed in `95f1ba0`, but
  for the one map above. About 51,000 random plan-and-apply steps.
- 2026-12-26 15:53 CST: the reviewer's recheck of `95f1ba0`: all settled but two sentences in the docs, fixed since; 15,128 more random steps, 2,764 of them with a refused write or a lost device, and no failure.
- On `95f1ba0`: 3496 passed, 1 skipped, on 3.13 and 3.11. A scan of the 24 cores says no change 24 times, exit 0; run on the built code twice.
- The command line on simulated handhelds (made-up pack, APKs and buildbot, the shipped data), `plan`, two `apply`s and a `plan`. The RP5, no config: `virtualjaguar_internal_resolution` to `2x` ("5 reaches 0.95 of
  1080 lines; ceiling 2"), nothing for the N64 or the Saturn core. With `resolution_scale: 3`: `mupen64plus-43screensize` to `960x720`, and a note each that the Jaguar and the Saturn core have no 3; the Jaguar's `2x`
  stays. A Thor, whose screen isn't read: nothing with no config, the same as the RP5 with 3. The last `plan` lists no option each time. All 24 cores install. The runs exit 1 for what the simulation has no answer for: the controller
  switch, RetroArch's `dataDir` (its shaders) and PPSSPP's own files.

## Open / blocked
- Not verified: a handheld (checks 68 and 69 in `docs/topics/devices.md` say what one would have to show); the real pack, APKs and buildbot but for the scan's cores; the N64's `1280x960` on a model with a
  stored screen, since none of the 8 Gen 2 models has one.
- Leftovers are in `tasks/backlog.md`, "From core options piece 6". Settled and gone: the design's two lines for the pieces, and piece 4's on a copied file. Reworded: the Jaguar's `2x`, the 8 Gen 2's ceilings, and
  piece 5's on values that change no size.
