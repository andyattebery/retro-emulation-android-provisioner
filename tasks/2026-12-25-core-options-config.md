# Core options, piece 3: options in the config

## Status: In progress
Started: 2026-12-25 23:17 CST · Updated: 2026-12-25 23:42 CST
The plan is written and pre-flighted (`plans/2026-12-25-core-options-3-config.md`); an Opus agent builds it next.

## Goal
Piece 3 of `plans/2026-12-25-core-options-design.md` and only that: `cores.<core>.options` and `systems.<system>.options` in
the config, checked against the stored options, shown by `reap config show`, listed by `reap config options <core>`, and one
line in `plan` saying options aren't written yet. Nothing is written to a device (piece 4). No handheld. The orchestration session merges.

## Findings
- **The stored options, counted 2026-12-25:** 687 options in 21 cores; fbneo, mame2003_plus and neocd hold `null`. No key is in two cores. No
  option has two words for yes, or two for no, and none has two choices that read as one number. 41 are open, 39 of them with no choice listed.
- **Long lists:** eleven options have 65 choices or more, up to 117, and one list is 2,857 characters.
- **Choices YAML reads as something else:** ratios (`4:3` is 243) in eight options, and hexadecimal (`0xd420`) in two. One choice ends in a space
  (`gambatte_gb_palette_pixelshift_1`).
- **`_check_options` refuses every `cores.<core>.options` today,** and `systems.<system>.options` is an unknown key.

## Decisions
- **A core's options are checked in each tier, a system's once the tiers have merged,** as the design says: only then is the system's core known. So a
  system's typo in a profile for another device shows when that device is planned, as a wrong `core` does today.
- **The merged config holds the core's own word** for a value (`false` becomes `disabled`), so `config show` says what piece 4 will write.
- **A hexadecimal number is refused with the hint to quote it,** as `4:3` is and as a raw key's is.
- **An error gives the whole list of choices up to 800 characters,** past which it gives the count and names the command. Only four options are longer. A
  limit of 20 choices was tried first and would have cut 123 options' lists, against the design's "gets the list".
- **`reap config options` reads no config and no device,** so it works while `config.yaml` has an error.
- **A choice with a bracket of its own is shown in quotes** (`'mame (ym2612)'`), since the listing puts the menu's word in brackets. 88 choices in 15 options
  read as a choice and a remark otherwise.
- **An open option refuses a line break and a double quote,** though the design says any text passes: RetroArch's options file has no way to hold them, as
  raw keys of `retroarch.cfg` already are refused for.
- **Piece 7's two changes to the stored facts (`made_keys`, a `null` default) stay off this branch,** agreed with its session: nothing here could test
  them. Whoever is merged second makes the one call in `_no_such_option` and has `listing` show an option with no default.

## Progress
- 2026-12-25 23:17 CST: read the design, its review, pieces 1 and 2, `spec.md`, `architecture.md`, the config package, the settings step and the backlog.
- 2026-12-25 23:24 CST: docs written, and the whole change drafted in a scratch copy. 3072 passed, 1 skipped, on 3.13 and 3.11. Every choice of all 687 options, typed as
  `reap config options` shows it, reads back through reap's YAML loader as that choice.
- 2026-12-25 23:24 CST: `reap plan` ran from the draft on a config that names options, against the tests' simulated Nova and the real pack, APKs and buildbot: exit 2, both
  cores found in the buildbot's index (the code moved to `reap.buildbot`), the "doesn't write core options yet" note, the note for the unused option, no
  `set` line for an option, and no command that changes the device.
- 2026-12-25 23:42 CST: the pre-flight (a fresh Opus agent, its own copy) found nothing Critical, three Important and nine Minor; what it found and what became of each is in the
  plan. After the fixes: 3091 passed, 1 skipped, on 3.13 and 3.11, and the suite passes after each of the four tasks.

## Open / blocked
- Nothing.
