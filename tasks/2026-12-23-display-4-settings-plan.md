# Display plan 4: writing the plan for the settings, the rules, the mapping lines and the chipset profiles

## Status: Done
Started: 2026-12-23 23:54 CST · Updated: 2026-12-24 00:42 CST
The plan is written and committed: `plans/2026-12-24-display-4-settings.md`. The user approved it. Nothing is built:
Task 1 starts once the system set is in `main`.

## Goal
The implementation plan for plan 4 of the display design (`plans/2026-12-22-display-first-pieces-design.md`, read at `762baee` on
`claude/display-research-6a517d`, with R12 and R13).

## Decisions
- **The plan's code was run before it was written down:** built task by task in a scratch clone of this branch, and the plan's
  blocks made from those commits. The plan's own text, replayed on its base, gives the same tree, in the order 1 to 12 and with
  11, 12, 10, 9 after 8.
- **It starts from `main` with the system set merged** (`claude/rp5-system-set-24329e` at `c3b6e54`, built and queued). That work
  makes both chipset profiles with `system_set:`; this plan adds `settings:` and `apps:`. Its set is a layer of tier 3, so a value
  from it never counts as the user's. It puts the tests' made-up device on a chip in no family, so four of this plan's test edits
  went: written against `main` alone, they would have had to be taken back.
- **`effective` takes the `Resolved`,** not its values: whose tier set a value is known there, and a caller can't forget to say.
- **A derived value goes through its rule inside `app_wanted`,** per route, not before it over all settings: a setting the app
  has no line for keeps the note for what you set.
- **A by-hand line names its key.** The label, the value's name and what the app lacks then come from the stored scan (R4). A
  setting's value may be missing from such a line where nothing the app calls a value of that key is that word: the rule for
  file routes (no value left) would refuse melonDS's renderer, whose `Software` is free.
- **`display.integer_scale` starts `false`:** the design holds `true` until device checks 17 and 16 pass, so `true` is a task of
  its own, as the Vulkan line is.
- **Raw bool keys:** the design says they are spelled as the stored default is. reap writes no raw key yet, so `spelled` is
  there for when it does, and settings.md says so.

## Progress
- 2026-12-23 23:58 CST: read the design, the docs it names, the code, plan 3's branch and the backlog's lines for plan 4. Sent
  the system-set thread the profiles' shape once.
- ~2026-12-24 00:30 CST: twelve commits in the scratch clone, each passing the suite on 3.14 and 3.11, each task's new tests failing
  without its code. An RP5's screen with every system on gives the seven RetroArch files the design worked out by hand.
- 2026-12-24 00:31 CST: 49 planted faults: 44 caught, four gaps closed, one line of dead code removed. The plan generated and replayed.
- 2026-12-24 00:38 CST: the system-set thread agreed to all of it. The plan fitted to its branch and to plan 3's at `61641d9`, which now stores
  both 1x sizes; every commit run again on both Pythons, and the plan replayed in both orders.
- 2026-12-24 00:40 CST: the user answered the plan's one question: a by-hand line for a value the app starts with is left out. The plan
  was written that way, so no code changed.
- 2026-12-24 00:42 CST: the user approved the plan ("Approve the plan").

## Open / blocked
- Every task waits on the system set's merge into `main`; Task 9 also on device checks 16 and 17, Task 10 on check 52 (the design's A), Task 12 on display plan 3's merge.
