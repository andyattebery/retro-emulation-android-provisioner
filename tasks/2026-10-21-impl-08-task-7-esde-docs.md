# impl-08 Task 7: ES-DE in the catalog, and the docs

## Status: Done
Started: 2026-10-21 10:05 CDT · Updated: 2026-10-21 10:53 CDT
Code (`885fdf3`), docs (`e1516f2`) and review fix round 1 (the grant read-back, the beside-ROM note, where reap
looked, four doc minors) in; both Pythons 1057 passed, 1 skipped.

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
- **Docs: what isn't built is said where it's described** (import and automation routes, `--move-files` and the
  files-left warning, per-core/per-system files, the set-of-folders rule, a list key's folder move, `binds.device`),
  so the topic docs hold current facts while keeping the specified behaviour. The first pass's spec Status missed
  three of them (the set-of-folders rule, a list key's folder move, `binds.device`); the fix round added them, so
  Status now lists every one.
- **scanning.md's encoder list:** the dispatch said "`keycode` writes the `values` entry where there is one"; the code
  (`encoders.py:61-72`) consults `values` only for `none` (via `_unbound`), so the docs say that: `keycode` and
  `ppsspp_binding` write `none` as the `values` entry for `none`, else `unbound`.
- **Review rule (fix round 1): the docs are the spec.** Where a doc promised something the code didn't do, the code
  changes and the doc keeps the promise. Rejected by it, from the first pass: rewording install.md's grant read-back
  sentence to "reap doesn't read a grant back" (now `GrantsStep.apply` reads each grant back with `grants.in_place`,
  renamed from `_in_place` since `step.py` uses it, and fails one not in place); rewording writing.md's beside-ROM
  bullet to "`plan` doesn't name the games yet" (now `locate` adds the note); dropping "says where reap looked"
  (now `Located.looked` carries the marker search's folders to the "nowhere" problem).
- **The beside-ROM note goes on every branch of `locate`** (a wrapper over the old body, now `_locate`), so the
  grant, marker-search and plain-`at` cases all say both; it is joined after the place's own note with "; ".
- **`InstallingDevice` makes `pm grant` and `appops set` take effect** (dumpsys and `appops get`), so the command
  tests' second `plan` proves the grant read back, instead of a test patching `appops get` between runs.
- **writing.md "Where a place is now":** the code takes a holding `at` before the marker search for a privately moved
  place, and for a `kept: grant` place whose grant reap can't name (`places.locate`); the doc now says so.
- **"System files … placed by a later revision"** in settings.md (the dispatch's "later design"): "revision" is the
  spec's term (Terms), and spec.md uses it in the same sentence.

## Progress

- 2026-10-21 10:05 CDT: started; baseline 1047 passed, 1 skipped (the dispatch's count).
- 2026-10-21 10:11 CDT: tests written: 7 failed (RED): catalog count and the esde entry, the validate message,
  `wanted_apps` KeyError on `pack_id`, `take_over` taking 2 arguments, the AppsStep test and the ES-DE step test
  (`apps.esde: needs a \`pack_id\``).
- 2026-10-21 10:14 CDT: implemented; focused files 107 passed (GREEN). Added the pack-missing filter test after the
  code; it fails with the filter disabled (checked), passes with it. Both Pythons 1054 passed, 1 skipped.
- ~2026-10-21 10:14 CDT (the commit's date): committed the code and tests, `885fdf3`.
- 2026-10-21 10:32 CDT: docs pass: spec.md (Status, features 6 and 12, Planned), writing.md (most sections),
  settings.md, install.md, configuration.md, defaults.md, devices.md, architecture.md, cli.md, scanning.md;
  backlog lines closed and added. `test_docs_terms` and `test_architecture` pass; both Pythons 1054 passed,
  1 skipped. `reap apply --move-files` checked to exit with "unrecognized arguments" before writing cli.md's line.
- 2026-10-21 10:45 CDT: review fix round 1 started.
- 2026-10-21 10:53 CDT: grant read-back (RED: 1 failed in test_grants, GREEN after; two command tests then failed
  on the old fake, fixed by modelling grants in `InstallingDevice`); the beside-ROM note (RED: 3 failed in
  test_settings_places, GREEN); "looked in" (RED: the new step test failed, GREEN; two places tests updated for
  `looked`); docs (install.md read-back sentence restored word for word; writing.md "`plan` says both" and "says
  where reap looked"; the picker's refusal set only in install.md "By volume"; install.md's state list links to
  writing.md for the record fields; spec Status's three gaps; the Package identity bullet; defaults.md's clause
  dropped); backlog: the read-back and beside-ROM lines deleted. Covering files 69 passed; both Pythons 1057
  passed, 1 skipped.

## Open / blocked

- Nothing for this task. The leftovers are in `tasks/backlog.md` (the 2026-10-21 impl-08 lines, the "Parked by
  impl-08's reviewers" block and "Found by impl-08 Task 7's docs pass").
