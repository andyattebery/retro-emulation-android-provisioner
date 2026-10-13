# Simplify the Obtainium hand-off: whole pack, one link, re-sent on a new tag

## Status: Done
Started: 2026-10-13 11:05 CDT · Updated: 2026-10-13 11:17 CDT
Docs and the impl-04 plan describe the whole-pack, one-link, re-send-on-tag design. Nothing committed.

## Goal

The user's decisions (2026-10-13), relayed by the main session:

- reap sends the whole pack JSON for the device's variant, entries exactly as published, as one
  `obtainium://apps/<url-encoded JSON array>` link. It records the pack tag sent in state, and re-sends only
  when the tag changes. `--reimport` stays only if trivial.
- Dropped: the import set (installed + track-only), id rewriting, splitting / the 100 KB limit, the SHA-256
  check of Obtainium's APK and its verifier hook.
- Device facts (Nova, Android 13, 2026-10-13): whole standard v7.19.0 pack as one link is 110,773 bytes
  (dual-screen 117,537); sent via a one-line script pushed to `/data/local/tmp/reap/` and run with
  `adb shell sh`; `am start` exited 0 with "Activity not started, its current task has been brought to the
  front"; Obtainium showed "Imported 65 apps"; the dialog came back once with no refresh sent.

Edits: docs/spec.md feature 8 first, then docs/topics/obtainium.md, devices.md (check 6 passed, check 4's
refresh note corrected), any other doc stating the old design, and plans/2026-10-12-impl-04-obtainium.md
rewritten small. Files only: no src/, no tests/, no git writes.

## Decisions

- **The link carries the pack's `apps` list, re-serialised compactly, not the file bytes.** `obtainium://apps/`
  takes a JSON array (obtainium.md, `interpretLink`), and the published file is `{"apps": [...], "settings": ...}`.
  Entries are unchanged; only whitespace differs.
- **Where the published list comes from: a new `Pack.published` field (compare=False), filled by `parse_pack`.**
  Rejected: reading `var/cache/packs/<tag>/<variant>.json` again in the step, which would repeat the cache layout
  that `pipeline.py` and `pack/fetch.py` already own. `Pack.entries` alone isn't enough: `parse_pack` drops id-less
  entries.
- **Tag only, not tag + variant, decides a re-send.** The user's words: "re-sends only when the tag changes".
  `--reimport` covers a variant change, and a dismissed dialog.
- **`--reimport` kept:** one parser line and one condition; and it is the only way back to the dialog once the
  tag is recorded, since reap can't see the tap.
- **`Activity not started, its current task has been brought to the front` is success;** only a line starting
  `Error` is failure (device fact 2026-10-13). The plan's test pins this, because the obvious check would be wrong.
- **Script written as bytes with `\n`,** not `write_text`, so Windows doesn't add `\r` to the link argument.
- **Verifier hook removed from `AppsStep` in the plan** (it's in src now, unused since impl-04 drops the SHA-256
  check). Folded into the step task rather than its own task.
- **Device step kept, narrowly:** it answers the one open question, whether Obtainium matches RetroArch's
  placeholder id to an adb-installed copy (check 4), and is the first run of reap's own sending code.

## Progress

- ~2026-10-13 11:05 CDT: read docs/spec.md, architecture.md, topics (obtainium, devices, install, cli, pack,
  defaults, configuration), the old impl-04 plan, impl-03's sideload/step sections, and src/reap (pipeline, run,
  install/step, state, pack/fetch, pack/model, net, device/adb, commands/plan_apply), tests/fakes, fakenet,
  test_plan_apply_commands, test_pipeline. impl-02 is merged on main; impl-03 not started (no src/reap/cores).
- 2026-10-13 11:11 CDT: edited docs/spec.md (feature 8, status date), docs/topics/obtainium.md (rewritten), devices.md (checks 4
  and 6 rows, results 4 and 6, notes), install.md (order item 5, staging link, state line), cli.md (`--reimport`),
  architecture.md (obtainium modules row, hooks example), defaults.md (dropped .sha256 bullet), pack.md
  (track-only line).

- 2026-10-13 11:17 CDT: rewrote plans/2026-10-12-impl-04-obtainium.md as 3 tasks (link + send; the step, pipeline,
  `--reimport`, verifier-hook removal; manual device step for check 4). obtainium.md step 3 now says a non-zero
  exit or an `Error` line counts as not sent. Re-grepped docs/ and the plan for `import set`, `split`, `100,000`,
  `sha256`, `verif`, `track-only`, `refresh`, `importset`, `check_download`, `rewrit`: every remaining hit is
  legitimate (APK/signer SHA-256, `verifyLatestTag`, the `refresh` action row, check 4's 2026-10-12 history).
  End-of-work summary: naming consistent (`obtainium/link.py`, `pack_link`, `send`, `SCRIPT`, `Pack.published`,
  state key `obtainium_import` with `tag`/`sent_at`, same names in docs and plan); plan keeps the other plans'
  header shape; no leftovers of importset/links/send/verify modules; matches the user's decisions.

## Open / blocked

- **Not verified, only reasoned:** whether `am start` on Android 13 reports "unable to resolve" with a non-zero
  exit (stderr) or exit 0 (stdout). The plan handles both: `AdbDevice.shell` raises on non-zero, and `send`
  checks for an `Error` line.
- **Plan headers say `plans/` is git-ignored,** but the working tree's `.gitignore` has an uncommitted change
  removing `tasks/` and `plans/` from it. Left as is (same text in impl-02/03); the main session should know.
- **The test-device command test in `test_plan_apply_commands.py`** may have been changed by impl-03 before
  impl-04 runs; the plan says "add three handlers" rather than replacing the helper, to survive that.
