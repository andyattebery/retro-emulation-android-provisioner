# Core options, piece 7: the readers for fbneo, mame2003_plus and neocd

## Status: Done
Started: ~2026-12-25 23:16 CST · Updated: 2026-12-26 00:25 CST
Built, reviewed, fixed and joined with piece 3 on `claude/core-options-three-readers-880fa2`; the orchestration session checks and merges it.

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
- **`main` merged into this branch** on the orchestration session's word and the user's standing one: asked "May worker threads merge main into their own
  branches whenever they need to?", they said "Yes, they may" (2026-12-22, `tasks/2026-12-22-gc-ps2-rp5.md`). Piece 3 was in `main` first, so the changes that join the two
  are here.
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
- Tasks 2 to 5 built by an Opus agent, one commit each (`2a2b9f8` to `eb115c8`), every block as written.
- An independent review by an agent that had seen none of it: no wrong stored value and no wrong build judgement (it compiled both large cores' functions itself). One Important
  finding, an option changed by a macro that pastes its struct's name, and Minor ones of pins too loose and of harmless edits stopped by a misleading message. Fixed in `31eb6ca`, but
  for a push after an `if` with no braces, which stops with a clear message.
- `main` merged in (`fceed6b`) with two conflicts, both in docs, and joined with piece 3 (`7a2d7c9`): a key of a family is refused with what it's one for, wherever it's named,
  and `reap config options` lists all 24 cores.
- The reviewer's recheck of those fixes: one of them had opened a hole in the reader of the 21 other cores (`case 1:` taken for a type), and a macro used in another function still
  changed an option unseen. Fixed in `945d831`, the macros by a simpler rule: none may name a struct or paste onto the start of its name. This last fix has had no second reader.
- 2026-12-26 00:25 CST, on the joined code: `cores scan` of all 24 over the network, twice, No change for each, exit 0, and none said to be unread. `apps scan --reviewed` reproduces all nine
  apps. 3205 passed, 1 skipped, on 3.13 and 3.11. 103 replayed upstream edits, and the pre-flight's own, stop the scan or are read right. Of the deliberate breakages of the new module
  one survives the tests, a guard against asking git for no text. `reap config options` lists all three cores, and `reap config show` shows a config that names their options.

## Findings
- **The seven fbneo options whose choices the language table replaces** (the design's open question): `fbneo-diagnostic-input`, `fbneo-fm-interpolation`,
  `fbneo-frameskip-type`, `fbneo-lightgun-crosshair-emulation`, `fbneo-memcard-mode`, `fbneo-sample-interpolation`, `fbneo-vertical-mode`.
- fbneo has a gate the 2026-12-22 read didn't: `ENABLE_RECOMPILER_FRAMEWORK`, off in the Android build; the built core has no such option.
- **The seven names these `Spec`s settle,** each settled the other way against the real built cores: five change a key the check then catches (`FBNEO_DEBUG`,
  `ENABLE_RECOMPILER_FRAMEWORK`, `USE_CYCLONE`, `HAS_CYCLONE`, `HAS_DRZ80`), `SUPPORT_SPLIT_DRIVER` stops the reader, and `__IOS__` changes one default alone, so it rests on its build
  files.
- All 88 names and all 88 labels are in the three built cores.
- mame2003_plus's list would end early at a slot of its enum that nothing fills, so the reader checks every slot.

## Open / blocked
- Not verified: `reap plan` and `reap apply` run with an option of these cores in the config (nothing writes one before piece 4); a built core that is older than its source; libretro's
  shared CI templates; anything on a device.
- Leftovers are in `tasks/backlog.md`, "From core options piece 7".
