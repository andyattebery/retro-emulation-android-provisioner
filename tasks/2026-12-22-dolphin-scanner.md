# Dolphin: research and design view (R2 of the GC/PS2 goal)

## Status: Blocked
Started: 2026-12-22 13:00 CST · Updated: 2026-12-22 13:34 CST The research and the design view are written, the design
revised after the orchestrator's cross-check. Implementation waits for the orchestrator to say the design is approved.

## Goal

R2 of `plans/2026-12-22-gc-ps2-rp5.md`: research Dolphin's source at the release the pack offers into
`tasks/2026-12-22-dolphin-research.md`, then write the design view `plans/2026-12-22-dolphin-scanner-design.md` for
the user: scanner, stored scan, mapping, and the three settings-step changes Dolphin needs (`binds.device`, a folder
held by a list key, a settings file the app never creates). No code in this stage. The orchestrator cross-checks the
four designs; the implementation starts only on its word.

## Decisions

- **Release:** the pack v9.0.0's Dolphin entry is an HTML source (`https://dolphin-emu.org/download/?ref=btn`, sent
  with `User-Agent: Obtainium/1.0`, which redirects to `https://dolphin-emu.org/update/obtainium`). That page answered
  (2026-12-22 12:59 CST) with a JSON object whose `beta` link is
  `https://dl.dolphin-emu.org/releases/2609b/dolphin-2609b.apk`, the only link the entry's filter takes. So the tag is
  `2609b`, peeled commit `3a5b3743b18da3e8f04cbc44f20dc50fbd3a9ef3`.
- **Clone for research:** shallow, blob-less, sparse (`Source/Core`, `Source/Android`) in the session scratchpad,
  nothing built or run. reap's own cache under `var/sources/` is the scanner's, at implementation time.
- **Separate files:** this file tracks the work; the research file holds the facts with file and line; the design view
  is the plan for the user.
- **Two subagents read, I checked:** one read the C++ config system, one the Android app. I re-read the facts the
  design rests on; the research file marks which.
- **reap reads the ROM folder list and never writes it:** each entry is a pick's address, and Dolphin deletes one it
  can't open. So "a folder held by a list key" is a read for Dolphin; writing paths into a list stays unbuilt.
- **reap creates no file for Dolphin:** the source says the first launch makes all nine INI files. Creating one was
  rejected because of check 13 (an app can't save over a file adb made in `Android/data`); it stays the fallback if
  device check 25 fails.
- **The pad's `Device` needs a number.** I looked for a way round it: a blank number doesn't match, and a bind doesn't
  fall back to another pad. The Nova's probe shows 1.
- **Left out of the mapping:** rumble and stick calibration, because writing them would undo your own calibration on
  every run.
- **No `format` bump:** the design's excerpt loads through `reap.appdata` at format 5, and `places.locate` and `move`
  give the notes and the pick the design describes.
- **The ROM folder rule is this design's, for every app** (the orchestrator, 2026-12-22, if the user approves it): one
  folder for each enabled system an app runs. hakuX's and ARMSX2's designs won't build theirs.
  - It asks which systems the app runs, not whether it is a frontend: ES-DE runs none, so it keeps the root.
  - Rejected: listing every other picked folder as a candidate, the backlog's "set of folders" plan. reap only needs
    to know whether the folder it wants is among the picked ones.
- **`device_name` with a `written_as` template, not a second encoder.** The prefix `Android/1/` is Dolphin's own
  spelling, so it belongs in its mapping, as `unbound` does. The first version's `dolphin_device` would have left
  `device_name` unused.
- **The version comes from `CMake/ScmRevGen.cmake`,** not from the tag. The first version of the design didn't say
  where it came from, and no file spells `2609b`. ARMSX2's design proposes telling a scanner its tag; Dolphin doesn't
  need that.

## For `docs/spec.md`, written by the orchestrator at merge

The Status paragraph is not edited on this branch. The sentences it needs:

- When the step changes merge: "The settings step also writes `binds.device`, the key that ties an app's binds to the
  pad's name; asks an app that picks its ROM folder for one folder for each enabled system it runs; and waits up to 30
  seconds for an app's first run to make its files." `the binds.device key` and `the set-of-folders rule for an app
  with several ROM folders` leave the "Not built yet" list. `moving a folder that a list key holds` stays, as "writing
  a folder into a list key".
- When the scanner merges: Dolphin joins the scanners, the stored scans and the mappings.

## Progress

- 2026-12-22 13:00 CST — read `CLAUDE.md`, `spec.md`, `architecture.md`, `scanning.md`, `writing.md`, `settings.md`,
  and the pattern files (PPSSPP research and scanner design, the two phase-3 route designs, impl-09's design). Pack
  v9.0.0's Dolphin entry read; the page offers `2609b`; source cloned at `3a5b374`.
- ~2026-12-22 13:15 CST: both source reports in; the facts the design rests on re-read in the source.
- ~2026-12-22 13:20 CST: ES-DE's guide says to pick each system's own folder. That reaches other apps, so it went into
  the shared notes as `r2-dolphin-rom-folder-picks.md`.
- 2026-12-22 13:23 CST: research file and design view written and read through; five backlog lines added. Both suites
  pass (1208 passed, 1 skipped, on each), with no code changed.
- 2026-12-22 13:34 CST: design revised after the cross-check's six points. A throwaway prototype of pieces A, B and C,
  on a scratch copy of P2's branch (`752d881`), planned every app on a fake RP5 (ARMSX2, hakuX and Flycast as
  stand-ins with only a ROM folder); the plan lines in the design are its output. With it, the suite fails only two
  tests that assert what changes: the shape of `binds.slots`, and the fixed 3-second wait. P2's `sweep` passes on
  Dolphin's real source unchanged. The prototype also showed that check 29 (was D5) couldn't fail as written, because
  reap lists a pick once whether or not it was made; it now looks at `Dolphin.ini`.

## Open / blocked

- Waiting for the user's answers to the design's eight decisions, and the orchestrator's word to build.
- Six device checks, 25 to 30 in the design, for the RP5 run. Nothing here has been seen on a device.
