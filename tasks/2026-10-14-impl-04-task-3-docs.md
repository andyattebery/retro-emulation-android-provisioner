# impl-04 Task 3 Step 2: record the Thor run in the docs

## Status: Done
Started: 2026-10-14 12:54 CDT · Updated: 2026-10-14 13:13 CDT
Docs committed (`78c3fc2`), then review fix round 1 committed on top of `428fce8`; 388 passed, 2 skipped.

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

- 2026-10-14 13:01 CDT: committed `78c3fc2`.
- 2026-10-14 13:13 CDT: review fix round 1 (3 Important, 4 Minor), on top of `428fce8` (the user's "Tap
  Continue" fix, left intact):
  - pack.md:173-176: "open check 4 in devices.md#open-checks" → "check 4 in devices.md#results"; added that
    a placeholder-id app shows as not installed instead, so the outside check doesn't cover it.
  - devices.md:163-164: added that the pack sets `versionDetection: true` for RetroArch, so Obtainium
    turned it off itself when installing it; why isn't verified.
  - obtainium.md:70: "after the first Import" → "after the first import" (the Nova's button label wasn't
    recorded). Same change, same reason, in the Nova notes at devices.md:115 and :129 ("After Import",
    "a second Import").
  - devices.md:81: "had to be confirmed" → "need confirming" (check 5's Android 14+ half and check 8 are
    still open).
  - devices.md:104: Thor row 4 cut to a verdict plus "See the notes below".
  - devices.md:150-151: the Flutter bullet cut to one sentence.
  - obtainium.md:120: "because `import()` looks the app up by its `id`" → link to
    `#the-links-obtainium-understands`, which already says it.
  - `uv run pytest -q`: 388 passed, 2 skipped.

## Open / blocked

- Resolved by `428fce8` (not this task): reap now says "Tap Continue in its Import apps dialog".
- Resolved in fix round 1: pack.md's outside check now says it doesn't cover placeholder-id apps.
