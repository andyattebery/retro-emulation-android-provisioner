# Scanner coverage: a design view

What this is: a sweep that makes an Android scanner fail loud when a release adds a file that touches its storage
mechanism, and a required, checked statement in every stored scan of what its scanner does not read. Written for
the user to decide on; the plan follows the decisions in the last section. The measurements are from the two
clones at melonDS `2.0.1` and WatermelonDS `0.8.0.rc2`.

## Why

The scanners read the files their `Spec` names. Inside those files nothing changes silently; outside them nothing
is seen. WatermelonDS's release receiver reads `video_vulkan_fastpath_enabled`, which no named file touches, and no
run would ever have said so. The scanners exist so an agent doesn't read the source on every release; without a
sweep, an Android scanner is complete only as of the day a human last read the source. And `docs/spec.md` claims
every scanner "records every key the app has", which none can promise.

Two findings from measuring, before any design:

- A type-name match (`SharedPreferences`) misses the receiver: it gets its preferences through an accessor named
  `sharedPreferences()`. A case-insensitive match on `sharedpreferences` catches it, and adds no noise over the
  type-name match on either clone. A match on getter and setter call shapes alone is far too noisy (63 files on
  the fork: Bundle, Cursor, JSON and resource reads).
- On the fork, 716 Kotlin and Java files sit in the source sets the release builds; 28 match the marker; the
  scanner parses 14 of them. On melonDS, 17 match and the scanner parses 7. One of melonDS's unparsed ten is
  `impl/SettingsBackupManager.kt`, which exists at `2.0.1` and touches preferences: the sweep raises a finding on
  the already-accepted melonDS scan on its first run. Whether that class names a key melonDS's 60 lack is the
  plan's pre-flight's first measurement.

## Pieces

1. **`reap.scan.tree.Tree`** (new, inside `reap.scan`, no layer change): what a scanner reads from. `read(path)`
   returns a file's text or raises ScanError; `paths(prefix)` lists every path under a prefix at the commit;
   `reads` records every path read. The CLI builds one over the git cache; tests build one over a dict. Every
   scanner's `scan(tree)` takes it (the three C++ scanners bind `read = tree.read` and change nowhere else; their
   tests' `tree()` helpers return one).
2. **`GitCache.paths(url, commit, prefix)`** (`git ls-tree -r --name-only`, which works on the blob-less cache;
   1,122 paths under the fork's `app/src`) and **`GitCache.fetch_files(url, ref, commit)`**: a second shallow fetch
   without the blob filter, with `--refetch`, so a sweep reads 716 files from disk instead of 716 lazy downloads.
   The whole shallow fork is 6.3 MB, melonDS 1.4 MB. Only a scanner that sweeps calls it.
3. **The sweep, in `reap.scan.apps.android`:** after the readers run, it reads the modules `settings.gradle.kts`
   includes (`include(":app")` lines; both apps include `app`, `common`, `masterswitch`, `rcheevos-api`) and lists
   each module's `src/<set>` directories; each set is built or unbuilt by the `Spec`'s names, and a set it names
   neither way is a scanner problem (a release added a set or a module). In the built sets, every `.kt` and
   `.java` file whose text contains a marker (case-insensitive) must be a file the scanner **parsed** (a code
   file, an editor fragment, a named-file or default-file module) or match one of the `Spec`'s **unread**
   patterns. Anything else is a scanner problem naming the file. The sweep returns, for each unread pattern, the
   files it matched at this commit; a pattern that matched nothing is left out of the coverage, so it shows as
   Gone in the report rather than failing the scan (see "Calls after the builder check").
4. **`Spec` gains** `built` (set names the flavor and release build: `main`, `gitHub`, `prod`, `gitHubProd`,
   `release`, …), `unbuilt` (the rest, named: `debug`, `nightly`, `playStore`, `test`, `androidTest`, …),
   `markers` (`("sharedpreferences",)`), `unread` (pattern + why), `beyond` (storage the scanner knows exists and
   doesn't read, as prose: the per-ROM `.opts`, the binds file, `shader_compile_times.xml`, the settings mirror
   file).
5. **`Coverage` in `reap.appdata`**, a required field of `Facts`: `sets` (the built `<module>/src/<set>` paths
   found at the commit), `unbuilt` (the rest found), `markers`, `unread` (pattern, why, the files it matched),
   `beyond`. Written to the stored scan by `accept`, one unread entry per line; compared like every other fact
   (a matched file that appears or goes, a set that appears or goes, an entry that appears or goes: Changed);
   refused if missing. The three C++ scanners supply one with empty sweep fields and their own `beyond`.
6. **The report** prints coverage as it prints the rest: New when there is no stored scan, Changed when it
   moved. Nothing prints when nothing changed, as for keys.
7. **Docs:** `spec.md` feature 13 and `scanning.md`'s first lines stop claiming every key; the stored-scan field
   table gains `coverage`; "The app scan" step 2 and 3 gain the sweep and the one-go fetch; "Building or fixing a
   scanner" gains the rule that a scanner states what it doesn't read, and that a sweep is written where the
   mechanism has a marker; the Starting facts rows keep their role as starting facts.

## A run, step by step

```
release rule ──► fetch (blob-less) ──► scan(tree):
                                         readers: screens, code files, places, build, input   (as today)
                                         sweep:   fetch_files once ─► modules from settings.gradle.kts ─► sets known?
                                                  for each .kt/.java in built sets: marker in text?
                                                    parsed ─► fine      unread pattern ─► recorded under it
                                                    neither ─► ScanError "<path> touches SharedPreferences …"
                                                  unread pattern that matched nothing ─► left out (Gone on compare)
                                         Facts(…, coverage=Coverage(sets, unbuilt, markers, unread, beyond))
compare ──► New/Changed lines for coverage as for keys ──► accept writes it
```

## The stored scan, proposed (`format` 6)

```json
{
  "format": 6,
  "app": "watermelonds",
  "build": {...},
  "source": {...},
  "version": "0.8.0.rc2",
  "coverage": {
    "sets": ["app/src/gitHub", "app/src/gitHubProd", "app/src/main", "app/src/release", "common/src/main", "masterswitch/src/main", "rcheevos-api/src/main"],
    "unbuilt": ["app/src/androidTest", "app/src/debug", "app/src/gitHubNightly", "app/src/nightly", "app/src/playStore", "app/src/test", "rcheevos-api/src/test"],
    "markers": ["sharedpreferences"],
    "unread": [
      {"pattern": "app/src/main/java/me/magnum/melonds/debug/DebugCommandEntryPoint.kt", "why": "hands the default file to the release receiver", "files": ["app/src/main/java/me/magnum/melonds/debug/DebugCommandEntryPoint.kt"]},
      {"pattern": "app/src/main/java/me/magnum/melonds/di/*Module.kt", "why": "wiring: which preferences file each class receives; a pin for later", "files": ["app/src/main/java/me/magnum/melonds/di/MelonModule.kt", "app/src/main/java/me/magnum/melonds/di/MigrationModule.kt", "app/src/main/java/me/magnum/melonds/di/RAModule.kt"]},
      {"pattern": "app/src/main/java/me/magnum/melonds/impl/ShaderCompileTimeStore.kt", "why": "a free-keyed file, not a place", "files": ["app/src/main/java/me/magnum/melonds/impl/ShaderCompileTimeStore.kt"]},
      {"pattern": "app/src/main/java/me/magnum/melonds/migrations/Migration*.kt", "why": "legacy renames at upgrade", "files": ["app/src/main/java/me/magnum/melonds/migrations/Migration34to35.kt", "app/src/main/java/me/magnum/melonds/migrations/Migration40to41.kt", "app/src/main/java/me/magnum/melonds/migrations/Migration6to7.kt"]},
      {"pattern": "app/src/main/java/me/magnum/melonds/ui/settings/PreferenceFragmentHelper.kt", "why": "persists picker grants; writes no key", "files": ["app/src/main/java/me/magnum/melonds/ui/settings/PreferenceFragmentHelper.kt"]},
      {"pattern": "app/src/main/java/me/magnum/melonds/ui/settings/fragments/*PreferencesFragment.kt", "why": "screen fragments; their own writes name keys the repository reads", "files": ["…/GeneralPreferencesFragment.kt", "…/InputPreferencesFragment.kt", "…/SoftInputBehaviourPreferencesFragment.kt", "…/VideoPreferencesFragment.kt"]},
      {"pattern": "app/src/main/java/me/magnum/melondualds/RetroAchievementsHostOverrideReceiver.kt", "why": "delegates to the endpoint storage, which is read", "files": ["app/src/main/java/me/magnum/melondualds/RetroAchievementsHostOverrideReceiver.kt"]}
    ],
    "beyond": ["the per-ROM .opts files", "controller_config.json, the binds", "shader_compile_times.xml, free-keyed", "melonDualDS.opts, the settings mirror"]
  },
  "places": {...}, "input": {...}, "systems": null, "keys": [...]
}
```

The receiver is not in that list: decision 2 below makes it a code file. For melonDS the list is the same shape
with `SettingsBackupManager.kt` resolved one way or the other (decision 7). For RetroArch, ES-DE and PPSSPP:
`sets`, `unbuilt`, `markers` and `unread` empty, `beyond` written by each scanner's task from what its docstring
says it leaves out (RetroArch's core option files, overrides and remaps are places whose keys aren't stored;
PPSSPP's per-game files; ES-DE's per-system `alternativeEmulator`).

## Schema change

`Facts.coverage: Coverage` (required). `Coverage(sets, unbuilt, markers, unread: tuple[Unread, ...], beyond)`;
`Unread(pattern, why, files)`. `dump_stored` writes `coverage` between `version` and `places`, `unread` one per
line sorted by pattern. `compare` reports `coverage.<field>` Changed with both sides, and an unread entry New or
Gone. `FORMAT = 6`: every stored scan is re-accepted (five apps; RetroArch, ES-DE and PPSSPP change only by the
new block; melonDS and WatermelonDS by the block and anything the sweep's first run turns up).

## Calls after the builder check

A fresh reader planned from the document and asked three questions. My calls, each overturnable:

- **What an `unread` entry pins: the files it matched, not their contents.** A new `Migration41to42.kt` or a fifth
  `*PreferencesFragment.kt` is a Changed line in the report, where a maintainer sees it; the contents of an
  unread file are the residual the `why` claims (a fragment that starts writing a new key by hand goes unseen).
  Hashing contents would make every UI edit a Changed line and bring the per-release read back for those files,
  which is what the sweep is meant to end.
- **`--reviewed` keeps working across a `Spec` change: the coverage holds what the sweep found at the commit it
  scanned.** `sets` and `unbuilt` are the directories present, classified by the `Spec`; an `unread` pattern that
  matches nothing at a commit is left out, so the reviewed release still reproduces after a pattern is added for
  a newer one, and a pattern whose file a release deleted shows as Gone instead of failing the scan. This drops
  "a stale entry fails the scan" from the enforced table; the Gone line is the same signal a removed key gives.
  (Adding a code file still breaks `--reviewed` until the new release is accepted, as it does today.)
- **The sweep covers every module `settings.gradle.kts` includes, not `app/src` alone:** `common`, `masterswitch`
  and `rcheevos-api` add about 40 files; none carries the marker today, and a module that starts using
  preferences, or a new `include`, is then seen.

The reader's other points it could settle itself: how the `Tree` triggers the one-go fetch (the CLI's `Tree`
holds the ref), what `Tree.reads` is for (the parsed set and the report), and that each made-up test tree needs
a stub file per unread pattern.

## Decisions for you

1. **Where the statement lives.** Recommended: in the stored scan, `format` 6 (above). A release that changes what
   the scanner doesn't read is then a diff like any other, and the file is the one place to look. The alternative
   is no bump: the `Spec` holds the same fields, the sweep runs, and the report prints the statement on every
   scan; nothing is stored or compared.
2. **The release receiver.** Recommended: a code file now. Its 12 writes and 2 reads use constants in its own
   file and the readers' shapes; it adds `video_vulkan_fastpath_enabled` (129 keys). Otherwise an `unread` entry
   with its reason, as the design view's decision 3 left it.
3. **How a sweep gets file contents.** Recommended: one shallow fetch of the release without the blob filter
   (`--refetch`), 1–7 MB, only for scanners that sweep. The alternative, lazy per-file reads, is 716 downloads per
   scan.
4. **Screen fragments.** Recommended: `unread` with the stated reason. Parsing them needs the readers to tell a
   `Context.getString(R.string.x)` from a preference read, which they can't today; their one hand-written key on
   the fork (`video_retroarch_shader_source`) is in the scan through the repository.
5. **DI modules.** Recommended: `unread` now ("wiring"), and the DI-wiring pin stays parked. The sweep is what
   makes that pin a visible gap rather than a forgotten one.
6. **Markers per mechanism.** Recommended: `sharedpreferences` only, in the `Spec`. DataStore (`datastore`) is a
   second marker when the first app that uses it (Xendroid, per the Starting facts) gets a scanner.
7. **melonDS's `SettingsBackupManager.kt`.** The sweep's first run on melonDS raises on it. Recommended: the plan's
   pre-flight reads it; if it names keys, melonDS's `Spec` gains it as a code file with the skips the fork's has,
   and the 60 may grow; if not, an `unread` entry. Either way melonDS re-accepts.
8. **Branch.** Recommended: merge `watermelonds-scanner` first (reviewed clean), then `scanner-coverage` from
   `main`. The alternative stacks on the unmerged branch.
9. **What the report prints.** Recommended: coverage as other facts (New once, Changed when it moves). The
   alternative prints the unread list on every scan.

## Enforced by code, or convention

| | |
|---|---|
| a scanner must state its coverage | **enforced:** `Facts` requires it; a stored scan without it is refused; the suite's shipped-scan test loads all five |
| an unlisted file that touches the mechanism fails the scan | **enforced** by the sweep, for scanners with a marker |
| an `unread` entry whose files are gone shows as Gone; a file a pattern newly matches shows as Changed | **enforced** by the comparison, like a key |
| a new source set or Gradle module fails the scan | **enforced** |
| the `why` on an `unread` entry is true | **convention** (prose); the pattern it attaches to is checked |
| `beyond` is complete | **convention**; it is prose the first read of the source writes |
| a C++ scanner's completeness | **unchanged**: no marker, no sweep; its `beyond` is the honest statement |

## What the source can't show

A storage mechanism with no marker (an app's own JSON written through plain file APIs) can't be swept; its
scanner's `beyond` says so, and that is the residual the user accepted on 2026-10-16. A key only ever read with a
default never reaches a preferences file, so no device dump would find it either; source is its only trace.

## Cost

One plan, run as the last three: Task 1 the `Tree`, the cache's two calls and the C++ scanners' one-line change
with their test helpers; Task 2 `Coverage` in `appdata` (format 6), the dump, load and compare, and the docs;
Task 3 the sweep in `android` with the two `Spec`s' coverage and the pre-flight's melonDS finding; Task 4 the
five re-accepts (network) and the task file. Suite growth: roughly 20 tests.
