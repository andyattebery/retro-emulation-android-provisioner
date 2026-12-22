# Dolphin: research, design, and the scanner half (R2 and I4 of the GC/PS2 goal)

## Status: Done
Started: 2026-12-22 13:00 CST · Updated: 2026-12-22 15:24 CST
The scanner half is built, Tasks 1 to 4: the scanner, the stored scan at `2609b`, and the GameCube pad's mapping, each reviewed. Ready to
merge, with ARMSX2 and PPSSPP 2.0.2 merged in; the device checks are what's left.

## Goal

R2 of `plans/2026-12-22-gc-ps2-rp5.md`: research Dolphin's source at the release the pack offers into
`tasks/2026-12-22-dolphin-research.md`, then write the design view `plans/2026-12-22-dolphin-scanner-design.md` for
the user: scanner, stored scan, mapping, and the three settings-step changes Dolphin needs (`binds.device`, a folder
held by a list key, a settings file the app never creates). No code in this stage. The orchestrator cross-checks the
four designs; the implementation starts only on its word.

I4, the scanner half: the design's tasks 4 to 7, planned in `plans/2026-12-22-dolphin-scanner.md`.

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
- **The design is approved** (the user, 2026-12-22, through the orchestrator: "Approve as recommended"): every
  decision takes its recommended answer. This thread builds the scanner half, the design's tasks 4 to 7; a new thread
  (`claude/dolphin-step-cd06d4`) builds tasks 0 to 3 and merges first.
- **The plan carries the code,** as the earlier scanners' plans do. It was built and run in a scratch copy first, so
  the plan's blocks are files that passed, not sketches.
- **One check past the design:** the scan stops if the Android app's code starts naming hotkeys, or a pad gets default
  binds. The mapping rests on both being absent, and no other report would show either changing.
- **The C++ sweep reads the sources and headers an Android build compiles,** not the desktop app's. The first version
  left the headers out, and a setting declared `inline` in one would have gone missing. With them a scan reads 1,907
  files and takes 46 seconds instead of 23, because the cache starts two `git` processes for each file.
- **Fetching:** ARMSX2's plan (its Task 1) makes `tree.paths()` list only and adds `Tree.fetch(paths)`. This scanner
  reads 1,907 files, so its first line then has to be `tree.fetch(tree.paths())`. Whichever branch merges second
  makes that change. Agreed with the ARMSX2 thread, 2026-12-22.
- **Floats and unsigned numbers are stored as Dolphin writes them** (`1.0`, `0x0a42`), read from its formatting code.
  I haven't seen a real file, so the float form is from the format string alone.

## The pre-flight

An Opus subagent ran the plan's Tasks 1 to 3 as written in a fresh copy, checked the scan against its own readers of the
source, changed the source 146 ways to see what the scan did, and tried Task 4 on the step half's plan (`78672cb`). Every
key, enum value, default and pad key matched. What it found, and the ruling on each:

- **The encoder test failed on the step half's real code,** whose `DOLPHIN_KEYS` leaves the stick clicks out. The test now
  asks that every name the encoder writes is one the scanner checks.
- **The two `saves` movers were wrong.** `GCIFolderAPath` moves slot A's cards, not `GC`; `NANDRootPath` moves the whole
  NAND, not only the saves. reap would have written both on Android 9 and lower. No mover on either now, the two keys are
  `string`, and the design is corrected.
- **The scan could miss a setting without saying so:** one in a header or in a shape it doesn't know, one the app reads in
  a new file, one under an `#if` in the folder and log files, one added to the pad in another form, and one in a block
  comment, which it took for code. Each is now read right or stops the scan, with a test.
- **Taken from the minor points:** a leading-zero number, `MemoryCardSize` (never loaded from `Dolphin.ini`),
  `TimePlayed.ini` in what the scan leaves out, tokens in comments, default binds outside `#ifdef ANDROID`, a new region
  folder, an enum turned unsigned, two enums with one last name, a path set twice, and a release build with its own package name.
- **Not taken:** a key C++ drops stays in the scan while the app's Kotlin still names it, since the app still writes it.
  A double quote as a C++ character (`'"'`) before a comment confuses `strip_comment`; no file read here has one, and it
  is in the backlog.
- After the fixes I ran the subagent's changed sources again: no crash. Those that still change nothing are right to:
  the Kotlin case above, a longer spelling of a setting's system, which is now read, and three in code the scan doesn't
  rest on.

## The review of Tasks 1 and 2

A fresh Opus reviewer compared the scan with its own readers of the source: no key, type, default, enum number, path or
control name was wrong. It found gaps in what the scan promises to notice. All seven findings are fixed (`7c34a86`),
ten tests failing first:

- **Settings read past the config system.** `USB_KBD.cpp` and `PostProcessing.cpp` open `Dolphin.ini` themselves, for
  `[USB Keyboard] Layout` and `[<shader>-options]`. Both are now named in `BEYOND`, and another file that names a settings
  file's path stops the scan. They aren't keys of the scan: the shader sections have no fixed names.
- **The app's settings screen was exempt from the sweep,** and it is where a new setting of its own is likeliest. It may
  now make only the two kinds it makes today.
- **How a key is named, and a pad's name and number,** were half checked, and a change there means a dead pad.
- **The pad's groups:** a new constructor argument, or a new key written on save, stops the scan.
- **Secrets:** `[BluetoothPassthrough] LinkKeys`, real pairing keys, is marked; a secret that is renamed stops the scan.
- `architecture.md` no longer says the scanner uses `find`, and the test spells the control names out itself.

## The branch review, after Task 3

A second fresh Opus reviewer. One Important finding, about order: without the step half, Dolphin's facts alone make `plan`
ask for `ROMs` instead of `ROMs/gc`. The step half was in `main` by then and is merged here (`1eb0796`), which settles it.
Small ones fixed in `38c6c42`: a file that builds a settings file's path from its folder also stops the scan (seven more
files listed), nine checks on names and places that no test held now have one, each seen to fail with its check removed,
`Hotkeys.ini` is loaded on Android but not acted on, and three triage rows match the messages. The stored scan didn't change.

## The review of Task 4

A third fresh Opus reviewer: nothing Critical or Important. It read reap's written file back by Dolphin's own rules for all
four models, both modes and both layouts, and every control landed where it should. Its five points were about documents:

- **Rumble.** The approved decision 4 said that rumble goes off on a fresh install and that you can set it "as raw keys or
  in Dolphin". Raw keys are validated and never written, for any app (a backlog line of hakuX's), so only Dolphin's own
  settings work. The design and `writing.md` say so now. The mapping stands: writing rumble would undo your own setting.
- **Wii Remotes:** `writing.md` now says that a Wii Remote's controls aren't mapped. `plan` doesn't, which is in the backlog.
- Two sentences in `writing.md` and one in `scanning.md` that the mapping or the sweep had made untrue.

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
- ~2026-12-22 13:50 CST: `main` merged into this branch (`ac26b61`), 1209 passed and 1 skipped on both Pythons. The
  scanner, its tests and the mapping built in a scratch copy; the plan written from them.
- 2026-12-22 14:24 CST: the pre-flight's findings ruled on and fixed. In scratch: 1282 passed, 1 skipped on both Pythons; the real
  source through reap's own cache gives 904 keys and 16 places, and `--reviewed` reproduces; `2606a` reads as it is
  (902 keys); `master` stops on its `u8` setting, as it should. Against the earlier project's 515 keys: 495 in both, 20
  only there, 409 only here, 46 with another type, all explained in the plan. On the step half's code, the seven mapping
  tests pass.
- ~2026-12-22 14:29 CST: the orchestrator's word to build. `main` merged first (`014298e`), on the user's word: asked
  "May worker threads merge main into their own branches whenever they need to?", they typed "Yes, they may" (14:12 CST,
  the orchestration session; read there). 1209 passed, 1 skipped.
- ~2026-12-22 14:32 CST: Task 1 (`bdde4c2`, 1212 passed) and Task 2 (`c2c2c15`, 1282 passed), each failing first as the
  plan says. `main` merged again (`d843c41`: hakuX, WatermelonDS 0.8.1), one conflict, in `SCANNERS`: 1349 passed.
- 2026-12-22 14:35 CST: Task 3. The scan over the network, `accept` and `--reviewed` gave the plan's lines exactly: 904 keys, 16
  places, reproduces. The stored scan is byte for byte the scratch one. Against the earlier project's 515 keys: 495 in
  both, 20 only there, 409 only here, 46 with another type, as the plan's table says. Both suites: 1349 passed, 1
  skipped (Python 3.14 and 3.11).

- 2026-12-22 14:45 CST: the review's findings fixed, and the scan accepted again: one line changes, the pairing keys' secret mark.
  `--reviewed` reproduces. Both suites: 1357 passed, 1 skipped.
- ~2026-12-22 14:53 CST: `main` with the step half merged (`1eb0796`), one conflict in `scanning.md`'s Starting facts
  (Dolphin's row from here, PPSSPP's from there): 1429 passed. The branch review's fixes (`38c6c42`): 1435 passed.
- ~2026-12-22 14:56 CST: Task 4 (`691f900`) as planned, unchanged: 4 failed and 3 passed before the mapping, all after it.
  On the made-up RP5, `plan` lists 23 binds in `GCPadNew.ini` and one pick, `ROMs/gc` (and `ROMs/wii` with Wii on); a
  second plan lists nothing for Dolphin. Both suites: 1442 passed, 1 skipped. The scan says `No change.`
- 2026-12-22 14:57 CST: `--reviewed` reproduces at `2609b` with the final code. `Tree.fetch` isn't in `main` yet.

- 2026-12-22 15:04 CST: the review of Task 4 back, its document points fixed. Both suites: 1442 passed, 1 skipped.

- 2026-12-22 15:24 CST: `main` merged again (`99c6e76`: ARMSX2, PPSSPP 2.0.2), six conflicts, both sides' rows kept. ARMSX2
  merged first, so the `Tree.fetch` change was made here, with a test that failed first. From an empty cache, one download
  brings the commit's files (17 MB) and `--reviewed` reproduces at `2609b` in 51 seconds. Without it, a scan had made 251
  single downloads of about 1,900 when I stopped it at 75 seconds. Both suites: 1566 passed, 1 skipped. The made-up RP5:
  23 binds, one pick, and an empty second plan, as before.

## Open / blocked

- Six device checks, 25 to 30 in `docs/topics/devices.md`, for the RP5 run. Nothing here has been seen on a device.
