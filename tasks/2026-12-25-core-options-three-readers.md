# Core options, piece 7: the readers for fbneo, mame2003_plus and neocd

## Status: In progress
Started: ~2026-12-25 23:16 CST · Updated: 2026-12-26 00:01 CST
The plan is pre-flighted and fixed; Tasks 2 to 5 are being built.

## Goal
Piece 7 of `plans/2026-12-25-core-options-design.md` and only that: a reader each for FinalBurn Neo, MAME 2003-Plus and NeoCD, so
`reap-scan cores` stores options for all 24 cores, checked against the built cores as piece 2 does. Keys a core makes as it runs are
refused by family. Pieces 1 and 2: `tasks/2026-12-25-core-options-reader.md`, `tasks/2026-12-25-core-options-built-check.md`. No device.
The orchestration session merges.

## Decisions
- **Drafted and run in a scratch copy before the plan was written,** as pieces 1 and 2 were, so the plan's blocks are what ran.
- **The refused families are stored,** as `made_keys` beside `options`: the design has the refusal come from the `Spec`'s list, and the config can't
  import `reap.scan`. Piece 3's thread has the exact patch, in the shared notes folder (`core-options-7-stored-facts.md`), so whichever is merged
  first, the other fits. The refusal itself is a call of `StoredCore.made_key` in piece 3's check.
- **`neocd_bios` has no default (`null`).** The design's fields had none for that; its default is the first BIOS file on the device.
- The other small decisions are in the plan.

## Progress
- 2026-12-25 23:17 CST: read the design, both earlier plans' records, the reader, the `Spec`s and the check. Told piece 3's thread which stored
  shapes stay as they are, and that one field for the refused families is likely.
- 2026-12-25 23:41 CST: sources fetched at the heads (fbneo `a559778`, mame2003_plus `1313f4a`, neocd `b1e04c7`). Drafted all three readers: 37, 43 and 8 options,
  each as clang gives it, each name in its built core; a scan of all 24 ends clean. 77 replayed upstream edits stop the scan or are read as the
  compiler would. Neither of the two large cores is larger than the piece table sized it.
- 2026-12-25 23:41 CST: docs committed (`23d2814`), the plan written (`plans/2026-12-25-core-options-7-three-readers.md`).
- 2026-12-26 00:01 CST: the pre-flight (a fresh Opus agent, its own copy) found no wrong option and no wrong build judgement today, but four Critical and three Important
  holes, nearly all of upstream edits the scan would have read wrong in silence. All seven are fixed in the plan, with the Minor ones that matter; its Status lists them.
  About 35 edits of its own, replayed on the fixed draft, each stop the scan or are read right, but for three that only keep an option no game gets.
  284 deliberate breakages of the new module: one survives, and changes nothing. The draft's suite: 3102 passed, 1 skipped, on 3.13 and 3.11.

## Findings
- **The seven fbneo options whose choices the language table replaces** (the design's open question): `fbneo-diagnostic-input`, `fbneo-fm-interpolation`,
  `fbneo-frameskip-type`, `fbneo-lightgun-crosshair-emulation`, `fbneo-memcard-mode`, `fbneo-sample-interpolation`, `fbneo-vertical-mode`.
- fbneo has a gate the 2026-12-22 read didn't: `ENABLE_RECOMPILER_FRAMEWORK`, off in the Android build; the built core has no such option.
- mame2003_plus's list would end early at a slot of its enum that nothing fills, so the reader checks every slot.

## Open / blocked
- **Where this meets piece 3** (branch `claude/core-options-config-8c3674`; agreed with its thread, 2026-12-25). Whichever is merged second makes these
  changes; names as they stood then, before its code was committed:
  1. `_no_such_option` in `src/reap/config/validate.py`: ask `apps.core(core).made_key(name)` first, and refuse such a key by what it's made for.
  2. `listing()` in `src/reap/config/options.py`: `option.typed(option.default)` takes text only, and `neocd_bios`'s default is `null`.
  3. `src/reap/appdata/cores.py`: the import lines will likely conflict (it adds `difflib`, `re` and `yaml`); nothing else should.
  4. `docs/topics/settings.md`, "A core's options", last bullet; `docs/spec.md`, Status; the words of `no_options()` in `validate.py`, which describe
     these three cores and have to fit any core whose `options` is `null`.
  5. `tests/test_config_options.py`, which uses fbneo as the real core with none stored.
