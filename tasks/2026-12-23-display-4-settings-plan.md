# Display plan 4: writing the plan for the settings, the rules, the mapping lines and the chipset profiles

## Status: Done
Started: 2026-12-23 23:54 CST · Updated: 2026-12-24 00:31 CST
The plan is written and committed: `plans/2026-12-24-display-4-settings.md`. Nothing is built; it waits for the user's approval.

## Goal
The implementation plan for plan 4 of the display design (`plans/2026-12-22-display-first-pieces-design.md`, read at `762baee` on
`claude/display-research-6a517d`, with R12 and R13).

## Decisions
- **The plan's code was run before it was written down:** built task by task in a scratch clone of this branch, and the plan's
  blocks made from those commits. The plan's own text, replayed on `main` at `d19b97b`, gives the same tree, in the order 1 to 12
  and with 11, 12, 10, 9 after 8.
- **The chipset profiles are shared with the system-set work** (`plans/2026-12-23-system-set-design.md`, section 4, on
  `claude/rp5-system-set-24329e` at `7cb96bf`): one profile for each family, `snapdragon-865` and `snapdragon-8-gen-2`; that work
  owns `system_set:`, this one `settings:` and `apps:`. Whichever lands first makes the profile. Its design says the same.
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
  the system-set thread the profiles' shape once; no answer had come by the end, and its design already agrees.
- ~2026-12-24 00:30 CST: twelve commits in the scratch clone, each passing the suite on 3.13 and 3.11, each task's new tests failing
  without its code. An RP5's screen with every system on gives the seven RetroArch files the design worked out by hand.
- 2026-12-24 00:31 CST: 49 planted faults: 44 caught, four gaps closed, one line of dead code removed. The plan generated and replayed.

## Open / blocked
- The user: approve the plan, and its one question (a by-hand line for a value the app starts with).
- Task 9 waits on device checks 16 and 17, Task 10 on check 52 (the design's A), Task 12 on display plan 3's merge.
