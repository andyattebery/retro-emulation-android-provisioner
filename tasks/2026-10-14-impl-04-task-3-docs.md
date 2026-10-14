# impl-04 Task 3 Step 2: record the Thor run in the docs

## Status: Done
Started: 2026-10-14 12:54 CDT · Updated: 2026-10-14 13:01 CDT
Docs updated and committed on `impl-04-obtainium`; 388 passed, 2 skipped.

## Goal

Record what the Thor run (impl-04 Task 3, 2026-10-14) showed: check 4 answered (Obtainium doesn't match the
placeholder id `487343354` to a RetroArch adb installed; one Install tap fixes it), check 6 with the
dual-screen link, and the ignored first Continue press. Facts come only from the brief,
`.superpowers/sdd/2026-10-12-impl-04-obtainium/task-3-docs-brief.md`, and two later facts from the
controller (the pseudo-version notice and when Obtainium shows it). Docs only. Fix every statement the
results make stale.

## Decisions

- **The placeholder-id fact moved from "What reap can't verify" to "Updates" in `obtainium.md`.** It is no
  longer unverified, and its consequence (Obtainium doesn't update the app until it has installed it once)
  is about updates. "Updates" already has bold-lead bullets for the same kind of fact (Android's prompt, the
  harmless update), and `#updates` already exists, so no new anchor was needed. The one link to
  `#what-reap-cant-verify` (devices.md check 4's "if it fails") now points at `#updates`. The "can't
  verify" section keeps its one bullet, the tap.
- **One results row per run.** Checks 4 and 6 each get a second row for the Thor, with its own "where and
  when", rather than two runs merged into one cell. The dual-screen link size moved from the Nova's check 6
  row to the Thor's, where that link was actually sent.
- **The Thor's check 4 row doesn't say "passed" or "failed".** It says what was seen. The resolver half of
  check 4 ("no update straight away") wasn't tested on the Thor: reap installed only Obtainium (no
  `config.yaml`).
- **Spec changed, first:** feature 8's "Each costs one tap" was false on the Thor (two presses); feature 9's
  "Obtainium updates the same apps" was false for RetroArch until one Install tap.
- **Not recorded:** the GitHub rate-limit/timeouts in Obtainium's refreshes (optional in the brief; no
  doc discusses Obtainium's own update errors, and it doesn't affect reap). Not used: the pack's
  `allowIdChange`/`versionDetection` values for RetroArch (controller: only if a statement in pack.md
  needed them; none did). pack.md's `isTempId` claim left as it was (the swap wasn't observed).
- **The pseudo-version notice** is recorded as seen, plus one cited clause on when Obtainium shows it. No
  reason given for version detection being off; the controller said it's not verified.

## Progress

- 2026-10-14 12:54 CDT: read CLAUDE.md, spec.md, the brief, devices.md, obtainium.md, pack.md; grepped all
  docs for `487343354`, "check 4", "placeholder", "open check", "Either path", dialog wording.
- 2026-10-14 13:00 CDT: edited spec.md (features 8, 9), obtainium.md (dialog paragraph, placeholder bullet
  moved to Updates, "Either path" qualified, harmless-update bullet qualified), pack.md#entry-ids, devices.md
  (top paragraph, open-checks intro, check 4 link, results rows 4 and 6, Thor notes).
- 2026-10-14 13:01 CDT: re-grepped; no link to `#what-reap-cant-verify` remains; `uv run pytest -q`: 388
  passed, 2 skipped.

Stale statements found and fixed (line numbers before this change):
- `docs/spec.md:126` "Each costs one tap." → "Each means confirming the import on the device again."
- `docs/spec.md:137` "Obtainium updates the same apps on the device." → adds that a placeholder-id app
  needs one Install tap in Obtainium first.
- `docs/topics/devices.md:8` "checks 2–7 ran once, on the Nova" → they need one device; they ran on the
  Nova, check 4 was answered on the Thor, which also ran check 6 with the dual-screen link.
- `docs/topics/devices.md:80` "facts … that haven't been confirmed on the target models yet" → "had to be
  confirmed", pointing at Results.
- `docs/topics/devices.md:89` link `obtainium.md#what-reap-cant-verify` → `obtainium.md#updates`.
- `docs/topics/devices.md:102` "Not yet run for the whole pack with its ids unchanged" → removed; the Thor
  row answers it.
- `docs/topics/obtainium.md:104-107` "whether Obtainium matches a placeholder id … hasn't been shown … open
  check 4" → replaced by what was seen, under Updates.
- `docs/topics/obtainium.md:112` "Either path can pick up where the other left off." → except a
  placeholder-id app, until Obtainium has installed it once.
- `docs/topics/obtainium.md:118-123` "So it offers RetroArch's own build again" (right after the import)
  → noted as seen on the Nova with rewritten ids; with the pack's id, RetroArch shows as not installed.
- `docs/topics/pack.md:73` the `isTempId` claim kept; added that until then Obtainium doesn't match the
  placeholder to a copy adb installed.

## Open / blocked

- reap prints "Tap Import on the device", and the docs say "tap Import" (spec feature 8, obtainium.md), but
  the Thor's dialog buttons are Cancel and Continue. Changing the message is a code change, out of scope.
- `docs/topics/pack.md:173-175` (after this change) describes checking the resolver by "no update shown after the import". A
  placeholder-id app (RetroArch) shows as not installed instead, so that outside check can't cover it until
  Obtainium has installed it. Left as is: not contradicted, and not a fact the brief gave.
