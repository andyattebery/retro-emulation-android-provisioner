# The pack ships one file: drop the variant

## Status: Done
Started: 2026-10-15 21:25 CDT · Updated: 2026-10-15 21:25 CDT
Merged into `main` as `fb38fff` (the user: "i guess merge them in"); suite on `main` 611 passed, 1 skipped on 3.13 and 3.11. The worktree `.claude/worktrees/pack-single-file` and branch remain; removing them is a separate yes.

## Goal

The Obtainium Emulation Pack's `v8.0.0` (2026-10-15) and `v8.0.1` ship one asset,
`obtainium-emulation-pack-<tag>.json`; the dual-screen file is gone, and the pack itself now carries Cemu (DS), the
dual-screen Cemu fork (`sapphirerhodonite/cemu`), instead of the standard Cemu ("If you want Cemu, add it from the
README"). reap expects an asset per variant and errors when a device's variant asset is missing, and the Thor's
built-in profile picks `dual-screen`, so the Thor errors on `pack.version: latest`. Fix: the variant goes.

Found by the melonDS research pass (`tasks/2026-10-15-melonds-research.md`, A). The user, 2026-10-15: "fix this. also 8.0.1 is
out now."

## Decisions

- **The user, 2026-10-15:** fix it; WatermelonDS becomes the default DS emulator for every model, and both melonDS and
  WatermelonDS stay supported (reap should eventually cover most of the pack's apps, default or not).

## Progress

- 2026-10-15 21:25 CDT: task file created; the code and docs that know the variant listed (fetch, model, validate, the Obtainium
  step's record, pipeline's header line, the pack command; spec features 5 and 8; pack.md, configuration.md,
  defaults.md, devices.md, obtainium.md; profiles.yaml's Thor row; eleven test files).

- 2026-10-15 21:27 CDT: the pack's README and the v8.0.0/v8.0.1 notes read (fetched): one file, "The dual-screen file is gone";
  "Cemu is the exception. The pack includes Cemu (DS). If you want Cemu, add it from the README" (so the user's
  reading was reversed: the DS fork is in the pack, the standard Cemu is the README app). Decisions for the change
  (mine, under the user's "fix this"): the variant goes entirely (one asset, cache by tag; a pinned pre-v8 tag takes
  its standard-named file, the same name); `pack.variant` stops being a config key and a config still setting it
  fails with a message naming v8.0.0; state and the Obtainium step drop the variant (an old state file still loads);
  WatermelonDS is the default DS emulator for every model and the Thor profile keeps only its match; docs first
  across spec.md, pack.md, configuration.md, defaults.md, obtainium.md, devices.md. Implementer (Opus) dispatched
  with the brief inline; it makes worktree `.claude/worktrees/pack-single-file` and branch `pack-single-file` itself
  so this session stays in the main checkout for melonDS.

- 2026-10-15 21:41 CDT: implemented: `66b697b` on branch `pack-single-file` (worktree `.claude/worktrees/pack-single-file`), 36
  files; the variant also lived in `install/wanted.py`, `commands/pack.py`, `install.md`, `cli.md` and seven more tests,
  all updated; 611 passed, 1 skipped on both Pythons (the live test lost its variant parameter, so one fewer skip; 5
  new tests). An old `state.json`'s `variant` is dropped on read. Review (Opus) dispatched. `REAP_LIVE=1
  tests/test_live.py` run by me in the worktree: the pack's single asset fetched and parsed, then the per-app lookups
  hit GitHub's unauthenticated rate limit (HTTP 403), so the per-app resolution is unverified live.

- 2026-10-15 21:41 CDT: catalog against the research's cached `v8.0.1` pack, by script (`scratchpad/catalog_vs_pack.py`): 69 pack
  entries, 15 catalog apps, none missing; `info.cemu.cemu` is named "Cemu (DS)" there (defaults.md's "Cemu" name for
  the entry is stale, as the implementer suspected); MelonDS and WatermelonDS both present.

- 2026-10-15 21:46 CDT: review (Opus) back: Approved; all 34 files that named the variant are in the diff, no reader of it remains
  in src or tests, no doc states two files as a current fact. One Important: defaults.md:106 still names the cemu
  entry "Cemu". Minors pulled into one round: a conditional sentence in the Cemu note (signer check; Obtainium
  tracking for an `extra-apks/` standard Cemu); the Thor-profile test asserts no `pack`/`systems` rather than an exact
  dict; configuration.md's now-caseless "consequence" paragraph cut; defaults.md's DS note records the why as the
  user's decision; the fetch fixture's tag. Fix round 1 dispatched (resumed implementer).

- 2026-10-15 21:49 CDT: fix round 1: `fcdfc30` (all six items; the Cemu consequences as two bullets in pack.md with defaults.md
  linking there; the catalog check found all 19 ids of defaults.md's apps table in v8.0.1, including ARMSX1–3, which
  the table lists though `defaults.yaml` doesn't, a mismatch that predates this change). Suite re-run by me on the
  branch: 611 passed, 1 skipped on 3.13 and 3.11. Scoped re-review (Opus) running.

- 2026-10-15 21:54 CDT: re-review clean: all six items addressed (19 of 19 table ids and names match v8.0.1 by script; the Cemu
  consequences are conditionals grounded in install.md and obtainium.md; the Thor test asserts intent; the
  configuration.md paragraph is gone; the DS note quotes the user's decision, spelling normalised, checked by the
  controller against the conversation; the fixture uses `v8.0.1`). Three optional wording nits left as they are
  (pack.md's two Cemu bullets read as branches; "Obtainium tracks" assumes the Continue tap; "the user" in a doc
  addressed to "you"). Out of scope, predating the fix: obtainium.md:109–110's "same sources and the same signers"
  isn't true for an extra APK sharing a pack app's package; defaults.md's ARMSX1–3 rows aren't in `defaults.yaml`.

- 2026-10-15 22:04 CDT: the user asked three questions on the branch's docs (the Thor profile keeps only its match; pack.md's
  "Two files, then one" section is history the user's docs rule may not want; Cemu (DS) is the pack's only Cemu for
  every device) and then: "i guess merge them in". `merge-tree` showed no conflicts; merged with `--no-ff` as
  `fb38fff`; suite on `main` 611 passed, 1 skipped on both Pythons. This file is uncommitted on `main`.

- 2026-10-15 23:25 CDT: the user's rule (memory `docs-reflect-current-state`): docs/ holds current state, no history. A subagent
  refreshed pack.md (13 facts), obtainium.md (the link size, 118,521 bytes) and defaults.md (2 facts) against the
  cached `v8.0.1` file by script, cut "Two files, then one" (the Cemu facts stay as a Releases bullet), fixed the
  links in defaults.md, configuration.md and install.md, reworded the entry-fields sentence (68 of 69 have
  `preferredApkIndex`; a missing one is stored −1 and picks the first candidate), stated reap's real handling of an
  HTML entry's `requestHeader` (honoured; replaces the browser header of the same name on page fetches; the APK
  download keeps the Chrome User-Agent), and cut the unverifiable tooling claim. docs-terms test green. Uncommitted
  on `main`. Worktrees `esde-scanner`, `ppsspp-scanner`, `pack-single-file` and their branches removed (the user:
  "remove the merged worktrees and branches"); their run notes were already superseded by main's committed copies.

## Open / blocked

- For the user: ARMSX1–3 are in defaults.md's apps table and in the v8.0.1 pack but not in `defaults.yaml`: add the
  three catalog entries, or drop the rows?
- (settled) cut pack.md's history section to the one sentence a pinned old tag needs and refresh the two
  `(v7.19.0)` counts against v8.0.1 (proposed, not done); whether reap should pick the standard Cemu for
  single-screen models (would need a catalog source outside the pack).
- Removing the worktree and branch is a separate yes.
- Older mismatches: defaults.md's ARMSX1–3 rows aren't in `defaults.yaml`; obtainium.md:109–110's "same sources and
  signers" isn't true for an extra APK sharing a pack app's package.
- Older mismatch, for a later change: defaults.md's apps table lists ARMSX1–3 which `defaults.yaml` lacks.
