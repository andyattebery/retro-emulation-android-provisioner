# Display, the first pieces: revising the design after its review

## Status: Done
Started: 2026-12-22 20:42 CST · Updated: 2026-12-23 07:52 CST
The design view is rewritten to the review's findings and the user's eleven answers, and the user approved it. The four
plans are the next work, each its own; none is written here.

## Goal

Take the independent review of `plans/2026-12-22-display-first-pieces-design.md`
(`tasks/2026-12-22-display-design-review.md` on branch `claude/display-design-review-d615d1`, commit `98cc9e1`) finding
by finding: check each against the source it cites, change the design or say why the finding doesn't hold, put the
user's questions to them, and rewrite the design view with a section saying what became of each finding. No plan until
the user approves the revised design. Nothing is built.

## Decisions

- **Each finding is checked before it is accepted.** What I read myself is listed in Progress; the rest of the review's
  appendix (what each core reports) is its subagent's reading, used as the better data and labelled so.
- **For the four findings the review's author flagged** (4.2, 3.3, 3.1, 2.4), the earlier decision is read first:
  impl-09's decisions 2 and 4, impl-07's precedence and its note rule.
- **A user's standing principle the design missed:** "What an app can't do is written by its scanner, or comes from
  someone using the app; never a reason typed into a mapping by hand" (the user, 2026-12-22, in another thread;
  memory `absences-from-scanner-or-use`). It bears on three things I proposed as hand-written: native sizes,
  `unsupported`, and `booleans`. Each goes back to the user with that said.

## Progress

- 2026-12-22 20:42 CST: started; read the review whole (405 lines).
- 2026-12-22 20:46 CST: checked against source, and found as the review says:
  - 4.1: Flycast steps in multiples of `rend.Resolution` and divides when none fits
    (`core/rend/transform_matrix.cpp:369-390` at `v2.7`); PPSSPP in multiples of 480 times `InternalResolution`, by
    width (`GPU/Common/PresentationCommon.cpp:190-211` at `v2.0.2`). The design's rule is wrong for both.
  - 2.1: RetroArch scales the frame the core hands it, the reported base size only when there is none, and takes the
    width from the height and the aspect (`gfx/video_driver.c:2432-2457` at `v1.22.2`).
  - 2.2: Genesis Plus GX reports 4:3 for the Game Gear, 1.524 for the Master System and 1.306 for the Genesis
    (`libretro/libretro.c:1244-1269`, worked through); the PC Engine core 1.2 times 243 over the running height
    (`libretro.c:42-46`, `:2449-2453`). My shapes (4:3 for a television system, square pixels for a handheld) were an
    assumption and are wrong for these.
  - 4.2: a system's file is managed only when the config sets that system's settings or the file is there
    (`src/reap/settings/scoped.py:232-233`), which is impl-09's decision 4.
  - 3.1: every setting an app has no route for gets a note (`settings/wanted.py:175-202`).
  - Also found: built-in data must give every setting a default (`config/validate.py:397-403`), which my question for
    the design's decision 6 didn't say.
- 2026-12-22 21:35 CST to 2026-12-23 07:24 CST: the ten questions that are the user's, one card each. Nine of the
  review's (its Q2 wasn't asked again: the user chose that at the design's decision 6 with the caveat in the option's
  text), and two the findings forced: the gate on a core's or a system's file (4.2), and the by-hand apps (5.4).
- 2026-12-23 07:25 CST: recomputed both tables from what cores report, by script, with RetroArch's own arithmetic.
  They agree with the review's six changed cells. With real shapes ten cases sit within half a point of the 0.93
  line, where the user was shown two.
- 2026-12-23 07:48 CST: working one `plan` through by hand showed about ten "no key for it" notes on every run for
  built-in display defaults an app can't take; asked an eleventh question (R11).
- 2026-12-23 07:49 CST: the design view rewritten whole, with a row for each of the review's 37 findings and its "not covered" list.
  Checked by script: its JSON and YAML parse, its tables' shapes, and each of its 14 mapped keys against the stored
  scans. Looking up the example's file names showed a clash the default makes live: Pokémon Mini's folder file is its
  core's file on storage that ignores case (the backlog's 2026-11-09 line). In the design and the backlog.
- 2026-12-23 07:52 CST: the user approved the revised design ("Approve it").

## The user's answers in this round

Asked one at a time on selection cards, 2026-12-22.

- **R1, native sizes (review Q1, findings 2.3 and 2.4):** from the scanners (2026-12-22 21:35 CST). `reap-scan cores` reads each core's
  size and shape into its generated facts, and each app's scanner its 1x size. This reverses the design's decision 2,
  which I had put to the user as "24 readers" against a hand-written file, without the standing rule that reap's data
  comes from a scanner or the user's principle that a scanner writes what a scanner can establish.

- **R2, whole-number scaling in PPSSPP and Flycast (review Q9, finding 4.1):** RetroArch only (2026-12-23 07:16 CST). The two apps get
  no `display.integer_scale` line in this plan.

- **R3, what the resolution rule measures against (review Q4, finding 4.6):** the height the app's picture is shown at
  on that screen, from the app's shape (2026-12-23 07:16 CST). On a 1240x1080 screen a 4:3 picture is 930 lines, so Dolphin and
  Flycast get 3x at a target of 1.5, not 4x.

- **R4, typed facts in a mapping (review Q6, findings 5.1 and 5.3):** worked out from the stored scan (2026-12-23 07:17 CST). No
  `unsupported` and no `booleans`. A value missing from an enum's line is accepted only where the scan shows the app's
  key has no value left for it; true and false are spelled as the key's stored default is. This reverses the design's
  decision 7 and the mapping half of its decision 3, both chosen from options that offered nothing derived.

- **R5, a built-in per-app value against the user's general one (review Q3, finding 3.3):** the user's value wins, at
  any level (2026-12-23 07:18 CST). For each setting a value from the user's config beats a built-in one whichever of system, core,
  app or `settings:` each was written at; within the user's and within the built-in ones the more specific wins, as
  today. It reopens impl-07's order (system, core, app, `settings`, from the merged result), which no built-in
  per-app value had tested, and is what `spec.md` feature 2 says ("Any of your tiers beats any built-in tier").

- **R6, when a core's or a system's file is managed (findings 4.2 and 4.4):** when any value reap wants there differs
  from the level below, or the file is there (2026-12-23 07:19 CST). It restates impl-09's decision 4 ("when the core has its own
  `settings` in the config or the file already exists") by its purpose; every case that decision covered comes out
  the same, and a rule's value now counts. A near-empty config then creates override files, so device checks 16 and
  17 come before the default ships.

- **R7, the apps set by hand (findings 5.4 and 2.7):** extend ARMSX2's and hakuX's scanners in this work, so all four
  apps with a scan get by-hand display lines and ARMSX2 keeps its ceilings (2026-12-23 07:20 CST). Not what I recommended (lines only
  where today's scans have them). ARMSX2's scanner has to read its graphics settings, which sit in one private JSON
  value today; hakuX's its settings' labels. DuckStation and NetherSX2 have no scan, so a worked-out value waits for
  someone using them to record their 1x.

- **R8, `display.filter` (review Q5, finding 3.6):** no built-in default (2026-12-23 07:23 CST). The research's table had `nearest`; I
  had changed it without asking.
- **R9, the name of `display.aspect`'s default value (review Q7, finding 3.7):** `original`, not `core` (2026-12-23 07:23 CST).

- **R10, how the work is planned (review Q8, finding 0.2):** one design view, four plans (2026-12-23 07:24 CST): screen facts; native
  sizes in the core and app scanners; ARMSX2's and hakuX's scanners; the settings, rules, mapping lines, chipset
  profiles and the precedence change. The first three touch no settings code and can start once the design is
  approved; the fourth follows them and the system-files merge.

- **R11, when the "no key for it" note prints (the rest of finding 3.1, found working the example through):** only
  for a value the user's config set (2026-12-23 07:48 CST). A built-in default an app can't take is silent. It changes impl-07's rule
  that a setting with no line is skipped with a note, on the user's word, and silences today's notes for a default
  hotkey an app lacks.

## Open / blocked

- Waits on the user: the Pokémon Mini ruling, which plan 4's default needs.
- Next: plans 1, 2 and 3 can be written now; plan 4 after them and the system-files merge.
- Not rejected, but accepted in part, and said so in the design: 2.7 (PPSSPP's and Dolphin's 1x are still uncited),
  4.5 (`reap config show` gives an app's `auto`, not each system's answer), 5.4 (plan 3 isn't designed here: each
  scanner change starts with a read of its app's source).
- Unchecked: 22 of the 27 rows of what each core reports are the review's subagent's reading; I read five.
