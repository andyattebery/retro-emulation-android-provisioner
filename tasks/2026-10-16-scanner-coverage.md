# Scanner coverage: the SharedPreferences sweep, and a structural gaps statement per scanner

## Status: In progress
Started: 2026-10-16 18:23 CDT · Updated: 2026-10-16 18:23 CDT
Brainstorming with the user; no design written yet.

## Goal

Two things the user asked for after the WatermelonDS run (2026-10-16, "i guess add the SharedPreferences sweep";
"there needs to be something structural for an app's scanner to state what its gaps are"):

1. **A sweep over the whole source tree at the release** for the Android apps' storage mechanism (the
   SharedPreferences API), so a file the `Spec` doesn't name that touches preferences is a scanner problem, and the
   amortised model holds: a release that adds a preference-using class costs one file read, not the source.
2. **A structural way for every scanner to state what it is complete over and what it can't see,** so the docs'
   claim that a scanner "records every key the app has" is replaced by each scanner's own, checked statement.

## Decisions

- **The user delegated the design** (2026-10-16: "idk you claimed that this was the missing piece. i just said to
  make it structural rather than in prose"), so the design view carries my calls, each marked, for the user's
  review, as the last two scanners' did.
- **The sweep's marker is a case-insensitive `sharedpreferences`,** not the type name and not call shapes:
  measured on both clones (below), the type name misses the release receiver (it reaches preferences through an
  accessor named `sharedPreferences()`), call shapes match 63 files on the fork (Bundle, Cursor, JSON, resource
  reads), and `.edit` adds no file over the marker.
- **A sweep fetches the release's files in one go** (a second shallow fetch without the blob filter, `--refetch`):
  the blob-less cache downloads per file, and a sweep reads 716 files; the whole shallow fork is 6.3 MB.

## Progress

- 2026-10-16 18:23 CDT: task file created after the conversation that found the gap: the scanners read only the
  files their `Spec` names; WatermelonDS's release receiver reads `video_vulkan_fastpath_enabled`, which no named
  file touches; a device dump can't check completeness for private stores, and a key only ever read never reaches
  the file anyway; the other fifteen pack apps' storage mechanisms are unknown until each is read. The user's
  framing: the scanners exist so an agent doesn't read the source on every release; without a sweep, an Android
  scanner is complete only as of the day a human last read the source.

- 2026-10-16 18:39 CDT: measurements on the clones (the fork's built sets `main`, `gitHub`, `gitHubProd`,
  `release`; melonDS's without `release`): 716 Kotlin/Java files on the fork; 28 match `sharedpreferences`
  (case-insensitive), 14 of them parsed by the scanner, 14 not (the debug entry point, three DI modules, the
  free-keyed shader-compile store, three migrations, four screen fragments, the picker helper, the RA host
  receiver, the release receiver); melonDS 17 match, 7 parsed, 10 not, among them `impl/SettingsBackupManager.kt`,
  which melonDS's `Spec` never reads. `git ls-tree -r` lists the blob-less cache's tree (1,122 paths). Design view
  written: `plans/2026-10-16-scanner-coverage-design.md` (a `Tree` the scanners read from; the sweep in the
  Android readers; `Coverage` as a required field of `Facts` at `format` 6; nine decisions for the user). Builder
  check (Opus) dispatched before handing it over.

- 2026-10-16 18:53 CDT: builder check back with three questions, settled as my calls in the design view's new
  section: an `unread` entry pins the files it matched, not their contents; `--reviewed` keeps working across a
  `Spec` change because the coverage holds what the sweep found at the scanned commit (an unmatched pattern is
  left out and shows as Gone, not an error); the sweep covers every Gradle module `settings.gradle.kts` includes.
  Design view handed to the user with its nine decisions.

- 2026-10-16 22:00 CDT: the user judged the design view mostly infrastructure ahead of need, then stated the
  maintenance model nothing had written down: a nightly run scans new releases, opens an issue when the report
  needs attention (scanner problem, Broken, New/Gone/Changed), and an agent triages from the issue. Under it the
  sweep earns its place (a new preference-using class becomes a one-file issue instead of silence), the stored
  `coverage` block, the `format` bump and glob patterns don't (explicit `unread` paths make a new file a
  problem by construction, nothing needs storing). Spec first: `docs/spec.md` gains a Maintenance section (the
  run, the triage, what a scanner promises, why) with the Status paragraph and feature 13's claim corrected;
  `docs/topics/scanning.md` gains "Keeping up with releases" (the run, a triage table, the sweep, what it buys)
  and a "State what the scanner doesn't read" bullet. Uncommitted in the main checkout, for the user to correct.
  Note: the main checkout is at `dd8cb8a`; the unmerged `watermelonds-scanner` branch also edits spec.md's Status
  paragraph and scanning.md's last sentence, so the merge will conflict on those two spots (small).

## Decisions (continued)

- **Rescoped plan 2** (the sweep): the `Tree`, the one-go fetch, the sweep with explicit `unread` paths and
  reasons in the `Spec`, a required `beyond` per scanner checked by a registry test, the receiver as a code file,
  the two doc claims (done above). No schema change. The design view in `plans/` stays as the fuller option.
- **Plan 3** (the nightly run): a workflow running `reap-scan apps scan` nightly, one issue per app and release
  when the exit code is 1 or the report has New/Gone/Changed; needs the user's decisions on the repo, the token
  and the issue format.

## Open / blocked

- The user's corrections to the spec and scanning.md text, then plan 2 with superpowers:writing-plans; plan 3
  after it.
