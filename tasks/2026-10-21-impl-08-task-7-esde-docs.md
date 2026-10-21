# impl-08 Task 7: ES-DE in the catalog, and the docs

## Status: In progress
Started: 2026-10-21 10:05 CDT · Updated: 2026-10-21 10:14 CDT
Code and tests done (both Pythons 1054 passed, 1 skipped); the docs pass next.

## Goal

ES-DE (an extra APK, not in the pack) reaches the settings step: `apps.esde` in the catalog with `package` only,
validate accepts `package` alone, `wanted_apps` skips it, `take_over` gives an extra a catalog key by package, and
`AppsStep.plan` reports a wanted package-only app no extra took. Then the docs pass to the as-built state of impl-08,
and `tasks/backlog.md` (lines closed, leftovers added). Brief:
`.superpowers/sdd/impl-08-settings-step/task-7-brief.md`; plan `plans/2026-10-20-impl-08-settings-step.md` Task 7.
Task 6 (`--move-files`) has not run: cli.md says the flag isn't built.

## Decisions

- **`wanted_keys`, `from_extras_only`, `catalog_packages` in `install/wanted.py`:** the wanted set and the
  package-only rule are needed by both `wanted_apps` and `AppsStep.plan`; one definition each.
- **The catalog take needs exactly one extra with the package** (as the want take does): two extras with one package
  keep their file names, and `settle_packages` stops both and names them.
- **A wanted package-only app whose package two extras share** gets the clash's problem as its failure, not "no APK
  there has package …" (which would be false); the clash is already in `problems`, so it isn't added twice.
- **An app that already failed in `wanted_apps` (its pack has no entry) is left out of the catalog**, so an extra with
  its package keeps its file name, as before this change. Without the filter the key would be in both `items` and
  `failures`, which `AppsPlan`'s docstring rules out. (Whether an extra should rescue a pack-missing app is a
  separate question; not asked.)
- **`take_over`'s `takes` maps a file to `(key, hold)`**, not to a Want: the catalog path has no Want to point at.
  `_in_place_of` stays for `settle_packages`.
- **The ES-DE step test runs `AppsStep.plan` and `GrantsStep.plan` on the bench** (no hand-made AppPlan), so it covers
  the extra taking `esde` from the catalog through to the write; it also applies and checks the bytes and the
  `places` record.

## Progress

- 2026-10-21 10:05 CDT: started; baseline 1047 passed, 1 skipped (the dispatch's count).
- 2026-10-21 10:11 CDT: tests written: 7 failed (RED): catalog count and the esde entry, the validate message,
  `wanted_apps` KeyError on `pack_id`, `take_over` taking 2 arguments, the AppsStep test and the ES-DE step test
  (`apps.esde: needs a \`pack_id\``).
- 2026-10-21 10:14 CDT: implemented; focused files 107 passed (GREEN). Added the pack-missing filter test after the
  code; it fails with the filter disabled (checked), passes with it. Both Pythons 1054 passed, 1 skipped.

## Open / blocked
