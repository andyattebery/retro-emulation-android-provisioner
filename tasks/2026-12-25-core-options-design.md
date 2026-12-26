# Core options: the design view

## Status: Done
Started: 2026-12-25 18:15 CST · Updated: 2026-12-25 18:51 CST
The design is approved by the user, with their three decisions in it. Nothing is built; the seven pieces are to be planned, piece 1 first.

## Goal

A design view, for the user's approval, of how a config sets a RetroArch core's own options: what the user types and
what `plan` shows, how reap knows each core's options, how it writes them, how they sit beside reap's settings, which get
a built-in value, the pieces in build order, and the decisions that are the user's. It goes in
`plans/2026-12-25-core-options-design.md`. No code.

Started by the orchestration session (`local_f57eebd2-b1fc-4ebb-9d61-adc8425f7781`); the user picked the piece on
2026-12-25 ("Core options (design)"). Branch `claude/core-options-design-ee63d6`, its own worktree. This thread writes
only under `plans/` and `tasks/`, commits there, and never merges, pushes or rebases.

## Decisions

- **Settled before this thread, and not reopened** (the research's answers 10 and 11, 2026-12-22,
  `tasks/2026-12-22-display-shaders-core-options-research.md`, "The user's answers"): a system takes options too,
  `systems.<system>.options`, written as the core's with the system's laid over; and a mapping per core says which of
  a core's options one of reap's settings sets, starting with the resolution of the N64, Saturn and Jaguar cores.
- **The research isn't redone.** The 778-option read (`tasks/2026-12-22-core-options-read.md`) is the case set. 16 of
  the 24 cores' stored commits have moved since it was read (I first wrote three, from the three I had looked at; the
  review counted them by script, and so did I afterwards), so its counts are of the commits it names, not of today's
  stored facts.
- **One file of third-party source was read for this design:** Handy's `libretro/libretro_core_options.h` at its
  stored commit (`bc55d462`), so the proposed stored shape is written from a real declaration and not from memory.
- **Two facts of RetroArch's were read from the scanner's own cache of its source** at `v1.22.2`, since the design
  leans on them and the research cites only the first: the file a closing core's options are saved to, with every
  option and every other line kept (`runloop.c:1033-1081`), and that the menu's "Save content directory options"
  writes every option at its current value into the new folder file (`runloop.c:4979-5045`). The second is why a new
  system's file starts as its core's.
- **The N64 core's list of sizes was read at its stored commit** (`libretro/libretro_core_options.h:87-109` at
  `8623e490`), for the mapping sample: 13 sizes, `1440x1080` among them, which is no whole multiple of 240 lines.
- **What I added to the brief, each put to the user as a decision or named as decided here:** checking option names
  against the built core; leaving an option changed on the device (the user's ruling for shader presets, 2026-12-24,
  which the memory note says to prefer); a command that lists a core's options; frame sizes that know the options
  they were read at.
- **Decided without asking, since small:** a new folder file starts as the core's file on the device; an option only
  some games have is written; RetroArch's one file for every core isn't written in the first pieces; a system's
  option for a core it no longer runs on is unused, not an error.
- **The review changed the design, not only its wording** (`tasks/2026-12-25-core-options-design-review.md`, 43
  findings, none rejected):
  - **What reap writes the first time.** My draft wrote the config's value over anything the first time, a worked-out
    one included. That would have replaced an N64 size chosen on the device with a value nobody typed, and rewritten
    a folder's options file the user saved from RetroArch's menu. Now a value nobody typed is written only over the
    default or reap's own last write. Why: the user's ruling for presets, and a built-in look already keeps off a
    shader of the user's.
  - **Whole-number scaling under the resolution mapping.** My draft made a frame size unknown whenever its option
    changed, which would have turned whole steps off for the N64 on the Nova by default. The mapping already says
    scale n is n times the 1x frame, so the frame follows from it.
  - **The Jaguar's hold is dropped.** I had recommended a built-in ceiling of 1 for it and made that a decision. The
    user's answers 9 and 11 name the Jaguar and accept unmeasured ceilings, so it was the cheaper way reopening a
    settled answer. It follows the rule; what is unsure about its `2x` is said.
  - **`some_games` is dropped,** where the review offered a rename: nothing would act on the field.
  - **No shared list of other platforms' names:** each is held to the core's build files like any flag.
- **No device check is proposed.** RetroArch saving over an options file adb made is still listed as open by the Nova
  read; I reason from the same save over a shader preset in the same folder (RP5, check 58), and the design says so.
- **No core file was downloaded.** The design proposes checking each core's option names against the built core;
  whether a name is plain text in that file is the first thing that piece looks at, and the design says so. No cached
  core is on this computer (`var/cache` holds only the pack).

- **The user's three decisions** (2026-12-25 18:45 CST), each the option chosen on its card, all three the recommended one:
  - an option changed in RetroArch's menu against the config: "Leave the device's (Recommended)";
  - checking option names against the built cores: "Check built cores (Recommended)";
  - the three cores the general reader can't read: "A reader each (Recommended)".
  The cards said what each costs: a record per device and options behaving unlike other settings; 24 downloads a scan
  and a stop on a day the source is ahead of the build; three more readers to keep working.

## Progress

- 2026-12-25 18:15 CST: started. Read `CLAUDE.md`, `docs/spec.md`, `docs/architecture.md`, `docs/topics/settings.md`,
  the cores, native sizes and places sections of `scanning.md`, the per-core files and shader presets sections of
  `writing.md`, both research files, the run record's Handover, `src/reap/scan/cores.py`, `corespecs.py`,
  `scan/apps/cpp.py`, `appdata/cores.py`, RetroArch's four options places in its stored scan, and
  `plans/2026-12-22-display-first-pieces-design.md` for the shape of a design view.

- 2026-12-25 18:29 CST: the design view written (500 lines) and committed as a first draft. A fresh Opus subagent is reviewing
  it against the research, the code, the stored data and RetroArch's source; its report goes to
  `tasks/2026-12-25-core-options-design-review.md`.

- 2026-12-25 18:41 CST: the review came back (43 findings). Each checked against what it cites; three re-run by me (the 16 moved
  commits, `cpp.py:90-92`, `state.py:106-113`). The design rewritten to them, with a table of what became of each.
  Also read `tasks/2026-12-25-nova-display-reads.md`, on the orchestration session's word that the display thread is
  archived: the Nova's `mGBA.opt` holds 17 options, the read's count.

- 2026-12-25 18:45 CST: the three decisions asked on cards and answered; recorded in the design and here. Leftovers added to
  `tasks/backlog.md`. Read back for names left over from the first draft: `some_games`, `reviewed` and "decision 4"
  are only in the table of the review's findings; "three ways" was wrong for a list of four and is fixed.

- 2026-12-25 18:51 CST: the user approved the design as a whole: "Yes", to "Approve the core options design so its seven pieces
  can be planned?". Recorded in the design's opening; the approval line taken out of the backlog.

## Open / blocked

- Nothing waits on the user. Each of the seven pieces gets a plan of its own: piece 1 (the reader) first; piece 7
  can run beside pieces 3 to 6. This thread was for the design only; the orchestration session starts the plans.
- Piece 6 acts only on a model whose screen is read: the Nova's, the Thor's and the Pocket DMG's aren't.
