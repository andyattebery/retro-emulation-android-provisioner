# ARMSX2's scanner: the run of the implementation plan

## Status: Done
Started: 2026-12-22 14:13 CST · Updated: 2026-12-22 14:53 CST
Built, reviewed task by task and as a whole, and fixed; `main` is merged in as of `4ea363f`. Ready to merge into `main`.

## Goal
Run `plans/2026-12-22-armsx2-scanner.md` on `claude/armsx2-scanner-5d80e4`, a review after each task and a whole-branch
review at the end, both suites green, ending ready to merge. The merge into `main` is the orchestrator's.

## Decisions
- **The merge of `main` into this branch** rests on the user's words. Asked "May worker threads merge `main` into their own
  branches whenever they need to?", the user answered on 2026-12-22: "Yes, they may". Read in the orchestration thread's
  own transcript, not only as relayed. It doesn't cover merging into `main`, pushing or rebasing.
- **The plan's code is applied by this thread, and a fresh Opus subagent reviews each task.** The code had already been
  applied from the plan's text twice, by the pre-flight and by a replay, so an implementing subagent per task would only
  repeat that. This one record stands in for a task file per task.

## Progress
- 2026-12-22 14:13 CST: merged `main` (`ff90b3b`) as `c7d4450`. Baseline: 1209 passed, 1 skipped, both Pythons.
- 2026-12-22 14:14 CST: Task 1. The 8 new or changed tests failed as the plan says, then 1213 passed, 1 skipped, both
  Pythons. From empty caches, `melonds 2.0.1` and `watermelonds 0.8.0.rc3` reproduce their stored scans (`--reviewed`).
  The whole change to `melondsfamily.scan` is one line: `tree.paths()`, called for its side effect of fetching the commit,
  is now `tree.fetch(tree.paths())`.
- 2026-12-22 14:22 CST: Task 1's review: nothing Critical, 1 Important, 5 Minor; no wrong behaviour. Fixed: the docs said a scan
  fetches only what it reads, which the melonDS family's doesn't; three tests that would pass with their guard broken now
  fail when it is (each broken in a scratch copy to see). The scanner contract in `scan/apps/__init__.py` lands with Task 2.
  "Most of ARMSX2's files that touch its preferences name only `MainActivityRuntime.prefs`" is counted: 62 of 81. Left: a
  file whose name starts with `:` can't be read by `GitCache.read`, as before; no scanned app has one (backlog).
- 2026-12-22 14:22 CST: Task 2 applied: 1249 passed, 1 skipped, both Pythons (one more than the plan's 1248, from Task 1's fixes). The
  real source at `3.0.5`: 124 keys in 6 places, no scanner problem.
- 2026-12-22 14:23 CST: two facts from the orchestrator's `reap plan` on the wiped RP5 (pack v9.0.0), checked against the source:
  - **The APK is `ARMSX2-3.0.5-a11-armv8.2-sdk30.apk`, version name `3.0.5`.** The `sdk` in the name is the *minimum* SDK.
    A release has four APKs, minimum 26, 30, 33 and 35 (`platforms/android/tools/build-release-targets.sh:73-82`), all
    from one Gradle build whose target is a fixed 37 (`app/build.gradle.kts:149-150`); no script or manifest changes it.
    So the scan's `target_sdk: 37` describes every variant, and storage access is the same for each. The APK's own
    manifest wasn't read here. The version-name half of device check 24 holds.
  - **reap grants all-files access before setup runs.** With it, "Custom folder" skips Android's settings screen and opens
    the folder picker at once (`OnboardingScreen.kt:106-122`). It changes no default and answers no page: setup still wants
    a BIOS folder and a ROM folder picked before it finishes (`OnboardingViewModel.kt:381-386`). `first_run: asks: pick` stands.
- 2026-12-22 14:35 CST: Task 2's review: the stored facts are right; nothing Critical, 4 Important, 6 Minor. All ten taken:
  - the pin on the settings push now follows every step from a game's start to the INI, each as a line of its own; the
    package and version are pinned from the tag to the Gradle build, and every place that could change them is counted;
  - `beyond` and the design name two more cases reap can't see: a data folder moved back to Internal (backlog), and the
    INI's one read as input; the "undone" claim is limited to the keys the app pushes;
  - the BIOS folder is pinned to what the core is given, the ROM picker to what it adds, and the hotkeys and binds to the
    lists a game reads; a last entry with no comma is accepted; two file reasons widened;
  - tests: each of 45 pinned pieces is commented out in turn. A script then deleted each of the scanner's 67 checks in a
    scratch copy: 63 were noticed, and the 4 that weren't, each behind a second check, have a case now.
  - Found on the way: ARMSX2 skips setup when a BIOS is in its folder and a game is started. It goes to the system-files
    thread through the orchestrator (design, "For the system-files design").
- 2026-12-22 14:36 CST: Task 3: `accept` stored `3.0.5` (`c1bd6b2`), 124 keys in 6 places, byte for byte the design's excerpt, before the
  scanner's fixes; `--reviewed` reproduces it after them. Read end to end: 48 hotkeys with 2 keys each, 25 binds, 3 folder
  keys, no setting's value, nothing secret. 1303 passed, 1 skipped, both Pythons.
- 2026-12-22 14:38 CST: merged `main` again (hakuX's scanner, WatermelonDS 0.8.1), on the same standing word. Three conflicts, each two
  threads adding at one spot: `devices.md`'s checks, `scanning.md`'s sentence on a sweep's marks, and `SCANNERS`; both sides
  kept. ARMSX2's `Layout` takes only `settings` now that the rest has defaults. 1370 passed, 1 skipped, both Pythons (1276 on
  `main`, 94 from here). From empty caches, `armsx2 3.0.5`, `melonds 2.0.1`, `watermelonds 0.8.1` and `hakux v1.3.0`
  reproduce their stored scans; after the commit itself they make 3, 1, 1 and 5 downloads.
- 2026-12-22 14:44 CST: Task 3's review: every menu path, label and layout text is right against the source; nothing Critical, 4 Important, 7
  Minor. Fixed: device checks 21 and 22 looked at `plan`'s pick line, which is listed once whether the pick was made or not,
  so they now look at the grant table and at where `plan` says saves are; checks 23 and 24 say what each outcome means; the
  `nintendo` text is derived in a test from the default binds and the swap; a picked data folder's effect on saves, states
  and BIOS is tested with the grants in place; ARMSX2's row says what setup needs, when it's skipped, and that
  `--move-files` never moves its default data folder. For every app, not this one, so in the backlog: the BIOS note, raw
  keys never written, and two texts.
- The suites run on Python 3.14 (this machine's `uv run`) and 3.11; "both Pythons" above means those two.
- 2026-12-22 14:53 CST: the whole-branch review (of `2900671`): nothing Critical, 3 Important, 6 Minor; ready to merge once they were
  dealt with. What became of them:
  - **The pins held spelling, not facts.** Run over older releases, one would have stopped the scan at `3.0.4` for a renamed
    variable. Loosened throughout, with a test of nine harmless edits that must still scan. Now `2.9.3`, `2.9.6`, `2.9.7`,
    `3.0` to `3.0.5` and `master` (`baf899a`) all scan with no problem, the sweep quiet on each: 120 keys to `3.0.1`, 124 since.
  - **The version chain was over-built** (Task 2's review had asked for it). The workflow and the script between are no
    longer read: they protect one note in `plan`, and device check 24 covers the result.
  - **"A line of its own" didn't prove a call is made,** so that check is gone, and the docstring says what a pin can't tell.
  - No test counts hotkeys or listed files any more: a release may add some. 66 checks deleted one at a time: all noticed.
  - Dolphin's scanner has to change `tree.paths()` to `tree.fetch(tree.paths())` when it merges, or it downloads 1,907
    files singly, with no conflict or test to show it. Its thread was told; it is in the report too.
  - The merge commits from `main` keep git's default body; not worth rewriting history for.
- 2026-12-22 14:53 CST: merged `main` a third time (Dolphin's settings-step changes), no conflict. With PS2 enabled, `plan` says to pick
  `ROMs/ps2`, tested here on the shipped facts. 1446 passed, 1 skipped, on Python 3.14 and 3.11. From empty caches, `armsx2
  3.0.5`, `melonds 2.0.1`, `watermelonds 0.8.1`, `hakux v1.3.0` and `ppsspp v1.20.4` reproduce their stored scans.

## Sentences for the orchestrator to write at the merge
| where | write |
|---|---|
| `spec.md` Status | ARMSX2 joins the apps whose scanner, stored scan and mapping are built; every setting of it is by hand |
| `scanning.md`, the count above Starting facts | one fewer split, one more private |
| `scanning.md`, "The cases behind it" | the Vita3K line's "ARMSX1–3's by a first-run pick" becomes "ARMSX1's and ARMSX3's by a first-run pick", and a line of its own: "ARMSX2's data folder is `Android/data/com.armsx2/files` or one picked in Android's folder picker, kept in the grant table and marked by `PCSX2-Android.ini`; its BIOS folder stays in `Android/data` wherever the data folder is" |
| `scanning.md`, the triage table, New or Changed | add: "a changed label may be named in a by-hand line's `where`, which has to follow it" |
| `settings.md`, An app's data folder | "ARMSX1–3, whose onboarding offers …" stays true; add "ARMSX2's can be reopened" |
| `writing.md`, Hotkeys | after WatermelonDS's sentence: "ARMSX2's hotkeys are private preferences, by hand too, each taking one button or two" |
| `writing.md`, Controller binds | "has no `binds`": add ARMSX2 |
| `writing.md`, Encoders and formats | take ARMSX2 out of the `ini` handler's list |
| `architecture.md`, the `scan/apps/` row | add `armsx2` to the scanners, to `find`'s users, and to the sweep's; `cpp` also holds `strip_comment`, which it uses |
| `architecture.md`, the "app source" row | add `tests/test_scan_armsx2.py` |

## Open / blocked
- The merge into `main`: the orchestrator's, on the user's word.
- Device checks 19 to 24, on the RP5.
