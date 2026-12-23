# Display plan 2, native sizes: the run

## Status: Done
Started: 2026-12-23 09:12 CST · Updated: 2026-12-23 12:20 CST
Built, reviewed and checked at `69dc63a`; all 47 sizes are stored as approved. The branch waits for the user to merge it.
The user keeps the five open sizes as stored for now. One question for the user is in the backlog: whether the nightly
run should scan the cores.

## Goal

Run `plans/2026-12-23-display-2-native-sizes.md`, approved by the user on 2026-12-23 ("Approve as recommended"), on this
branch. Done is the 24 cores' and three apps' sizes read and stored, both suites green, the leftovers in the backlog, and
the branch ready for the user to merge.

## Decisions

- **Run by subagents, one per task with a review after each, all on Opus,** as reap's plans run.
- **The frames are checked from source by two reviewers before Task 4 is built,** not only in its review: their findings
  change the plan's blocks, and no test can tell a right number from a wrong one.
- **The Jaguar stays 320x240,** the user's decision 3, though the second reviewer reads it as wrong: no game draws 320
  wide. The user decided it knowing that each game sets its own size. What the source gives is in the plan ("What the
  source says that the design doesn't") and goes to the user with the report.
- **Dolphin's aspect stays 1.333,** the approved number, though Dolphin shows each game at its own shape and no one shape
  is shown to be typical. Its line moved to one that a running game goes through.
- **A stated number rests on the lines a running game goes through,** not on what a core reports before its first frame:
  most of the reviews' findings were pins on the wrong one of the two.
- **A `Read` number may name the lines it rests on too,** and every core's size does. The two reviews of the cores found sizes
  read from a line that nothing tied to the frame. Their fix was to state those numbers by hand; naming the lines keeps them
  read from source.
- **A line a number rests on has to match one place in its file.** Nine patterns could be met by a line an ordinary game doesn't
  run, so the one that counts could change unseen. The reader now refuses a second match. It can't see a pattern that matches
  once in the wrong function, as Handy's did: that still takes a person.
- **PicoDrive's Master System stays 256x192 and the Commodore 64 a PAL machine's 384x272,** as approved, though the console starts
  at 248 wide, and a C64 game whose path says `(USA)`, `(Japan)` or `NTSC` runs on an NTSC machine, 384x247. Both are in
  comments, and go to the user.
- **An app's `FRAME` pins no option default.** Its stored scan already holds each setting's default and reports a changed
  one. A core's options aren't read, so its `Spec` has to pin them.

## Rulings

Decisions made during the run on the user's behalf, each with what it costs if wrong.

**Numbers kept as you approved them, where the source gives another** (the user, afterwards: "Keep them", for now, with the
SuperGrafx's 352, which the source doesn't settle)

- **The Jaguar at 320x240.** Your decision 3, made knowing each game sets its own size. Cost if wrong: the width matches
  no game.
- **Dolphin at 1.333.** Its source has no one shape for a game. Cost: a wrong shape for some games, most of all the
  Wii's.
- **PicoDrive's Master System at 256x192,** though the console starts at 248 wide. Cost: whole multiples off on a
  1240x1080 screen for a game that would fit five times, and only where a config runs that system on PicoDrive.
- **The Commodore 64 as a PAL machine.** Cost: a wrong height and shape for games named `(USA)`, `(Japan)` or `NTSC`.

**Changes to the plan's design**

- **A `Read` number may name the lines it rests on, and every core's size does.** The reviewers would have stated those
  numbers by hand; this keeps them read from source. Cost: one optional field.
- **The reader refuses a pinned line that matches more than one place.** Nine such patterns had been found by hand.
  Cost: a core that repeats a line elsewhere stops that core's scan until its pattern is made narrower.
- **A value or a per-game system with no line at all is refused:** it would be the bare `null` your decision 1 rules
  out. Cost: none.
- **An app's `FRAME` pins no option default,** since its stored scan holds and compares each one. Cost: such a change
  shows on the setting, not on `native`.
- **Every aspect names the line that reports it.** The last review's one serious finding. Its line for VICE was one that
  never runs with cropping off, which the re-review found; that took one commit after the one round of fixes. Cost: none.
- **A core's changed name is reported even when one of its frames can't be read,** an exception to "a scanner problem
  stops the comparison": this branch had hidden it. Cost: a report with both, where the docs promised the problem alone.
- **A test holds the stored numbers to the `Spec`s' stated ones.** Cost: six lines of test.

**Left as they are**

- **No group check for the apps' patterns:** each app's own test compares the three numbers. Cost: none
  while those tests run.
- **The Genesis's and Sega CD's size is reported at its function's first line,** since naming the last line of a match
  would spoil five others. Cost: a maintainer looks up to 80 lines further down.
- **A core's report names only the first line it has lost.** In the backlog. Cost: a rerun for each lost line.

**Order and wording**

- Tasks 3 to 6 each started beside the review of the one before, since they touched other files or only its names; the
  last review started beside Task 6's re-review. Cost: some fixes landed after the next task's commit.
- Tasks 4 and 5 were fixed in one round, by Task 5's implementer: both are in `corespecs.py`. Cost: none.
- Task 1's nine findings, minor ones included, were fixed in one round: eight were in the plan's own text. Cost: a few
  more changed lines.
- Task 2's line-number fix went in before its review; of its review's four findings, three were fixed at once. Cost:
  none.
- The docs' example took the newly stored commit in Task 4, not Task 1; PicoDrive's other modes went in a comment before
  Task 5 was built; Task 6's implementer's own Flycast line replaced mine. Cost: none.

## Progress

- 2026-12-23 09:12 CST: workspace, ledger and pre-flight. The plan's blocks replay onto `0148e72` task by task.
- 2026-12-23 09:23 CST: Task 1 built (`f29e7df`, `f821213`): the docs, and `native` in both stored shapes; 2,150 passed
  and 1 skipped on both Pythons.
- 2026-12-23 09:25 CST: both fact reviews are in. They agree with 46 of the 47 pairs and two of the three apps; they
  don't with the Jaguar's width and Dolphin's aspect (Decisions). About twenty lines the numbers rest on weren't the
  ones a running game goes through, or left out an option.
- 2026-12-23 09:30 CST: found my check of the stored commits against the heads empty: it took the "stored" commits from
  the scratch copy, where they were already the heads. Run again on the commits really stored: all 47 read the same at
  both.
- 2026-12-23 09:38 CST: Task 2 built (`1c046c6`, `123c4da`): the reader. Its author found that a report could name a
  line one or two too high; fixed before the review. 2,163 passed and 1 skipped on both.
- 2026-12-23 09:38 CST: Task 1's review: nothing wrong with the code or the data, two untrue definitions in the plan's
  own text and seven smaller things. All nine are being fixed.
- 2026-12-23 09:41 CST: the plan's Tasks 4 to 6 rebuilt on the reviews and replayed: each task's tree is the one tested,
  and the last passes 2,176 with 1 skipped on both.
- 2026-12-23 09:43 CST: Task 1's nine fixes are in (`5506ea5`); 2,164 passed and 1 skipped on both.
- 2026-12-23 09:49 CST: Task 1's re-review is clean. Task 2's review found that a number read by a pattern that starts
  higher up was named at the pattern's line, up to 22 lines off, and that a value with no line at all passed. Both
  fixed.
- 2026-12-23 09:59 CST: Task 2's re-review is clean (`1c046c6`, `123c4da`, `800ec0f`). Task 3 is built (`682c55a`): the
  scan, the report and `accept` carry the frames; 2,170 passed and 1 skipped on both. My own read of Task 4's block
  before it was built found an argument with no test; the plan has one now.
- 2026-12-23 10:07 CST: Task 3 approved. Task 4 built (`7febdec`): the 33 frames, all as the plan's table, no
  `library_name` changed; 2,175 passed and 1 skipped on both.
- 2026-12-23 10:14 CST: Task 5 built (`da0ddea`): the 14 other pairs, as the table; the same totals.
- 2026-12-23 10:25 CST: Task 6 built (`4db6509`): the three apps, each reproducing its stored scan from its real source;
  2,179 passed and 1 skipped on both.
- 2026-12-23 10:49 CST: the reviews of Tasks 4 and 5 found every stored number right by the source but the Jaguar's, and
  lines that could change unseen. Two fix rounds (`274eafb`, `0785b9d`): of 26 one-line changes made to the cores'
  source in a copy, 44 frames had missed one, and none does now. All 24 cores still scan as stored; 2,181 passed and 1
  skipped on both.
- 2026-12-23 10:58 CST: the re-review of the cores' rounds is clean, and Task 6's fixes are in (`56b483e`, `30c5687`):
  Dolphin's words, the lines that multiply its size and Flycast's, and one helper for the three scanners. 2,181 passed
  and 1 skipped on both.
- 2026-12-23 11:32 CST: the whole-branch review: ready to merge with fixes. It read today's `Spec`s against each core's
  source of one, three, six and twelve months ago: 23, 22, 19 and 16 of the 24 still read, and none gave a wrong number.
  One serious finding: eight cores' aspects weren't tied to the line that reports them.
- 2026-12-23 11:54 CST: the one round of last fixes (`a153de2`, `cb7f5fb`), every point in; 2,186 passed and 1 skipped
  on both.
- 2026-12-23 12:08 CST: its re-review: all settled but VICE, whose line in my list never runs with cropping off. Fixed
  in `69dc63a`.
- 2026-12-23 12:15 CST: the last check, on `69dc63a`: 2,186 passed and 1 skipped on both Pythons; `cores scan` says no
  change for all 24 cores; PPSSPP, Dolphin and Flycast reproduce their stored scans from their real source; of 26
  one-line changes to the cores' source none goes unseen; the 47 stored sizes equal the approved tables; no
  `library_name`, format number, or file under `settings/` or `config/` changed.
- 2026-12-23 12:20 CST: the user keeps the five open sizes as stored for now. Their backlog lines moved from the user to
  display plan 4 and its device check D.

## Open / blocked

- The merge is the user's. The display branches' order is in `tasks/2026-12-23-display-merge-order.md` on
  `claude/display-research-6a517d`. Display plan 1 is in `main` (`0818337`); two document branches go next, then this one
  takes `main`, once, and merges. It conflicts with `main` in seven files, nine places: neighbouring lines and imports, of
  which both sides stay. Both suites run again after that.
- Everything else left over is in `tasks/backlog.md`, under "native-sizes run": one question for the user; ten notes for
  display plans 3 and 4, four of them for the design's device check D; and four for anyone passing.
