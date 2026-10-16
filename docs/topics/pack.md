# The Obtainium Emulation Pack

reap installs apps from the [Obtainium Emulation Pack](https://github.com/RJNY/Obtainium-Emulation-Pack)
(RJNY, Unlicense). The pack is an [Obtainium](https://github.com/ImranR98/Obtainium) import file that
lists Android emulators and related apps, with the rules for finding each one's APK at its official
source. The pack's CI checks every entry daily. Because of that, reap keeps no download URLs of its own.

Facts marked *(v7.19.0)* were read from release v7.19.0 on 2026-10-12. They can change with later
releases. Re-check them when the pack's format changes. What changed in `v8.0.0` was read from the
release notes of `v8.0.0` and `v8.0.1`, and the pack's README, on 2026-10-15.

## Releases

- reap reads GitHub releases from `RJNY/Obtainium-Emulation-Pack`:
  - `pack.version: latest` uses `GET /repos/RJNY/Obtainium-Emulation-Pack/releases/latest`;
  - a tag uses `/releases/tags/<tag>`.
- reap takes the release asset `obtainium-emulation-pack-<tag>.json`, e.g.
  `obtainium-emulation-pack-v8.0.1.json`, for every device. Older releases such as `v7.19.0` also carry
  a dual-screen file ([Two files, then one](#two-files-then-one)). Their standard file has that same
  name, so a pinned older tag needs nothing special. If the release lacks the asset, each device on that
  release gets an error. So does a release, or a pack file, that reap can't read.
- reap uses release assets, not the files on the `main` branch. Assets are versioned and don't change,
  and the tag in use is recorded in the device's state ([install.md](install.md#state-and-cache)).
- A fetched pack is cached by tag.

## Two files, then one

- **Up to `v7.19.0`:** the pack shipped two files, `obtainium-emulation-pack-<tag>.json` (standard) and
  `obtainium-emulation-pack-dual-screen-<tag>.json`. A package id may appear only once per file, so a
  standard build and its dual-screen fork couldn't sit in the same one. reap picked a file for each
  device with `pack.variant`, and the Thor's built-in profile picked `dual-screen`.
- *(v7.19.0)* Standard had 65 entries and dual-screen had 69:
  - dual-screen added Emulnk, ES-DE Companion, Jarngreipr and Mjolnir;
  - dual-screen swapped the Cemu fork. The id stayed `info.cemu.cemu`; the URL changed from
    `github.com/SSimco/Cemu` to `github.com/sapphirerhodonite/cemu`.
- **From `v8.0.0`** (2026-10-15): one file. Its notes say "The dual-screen file is gone". reap dropped
  `pack.variant` with it, and a config that still sets it fails validation
  ([configuration.md](configuration.md#validation)).
- **Cemu:** the pack's `info.cemu.cemu` is now the dual-screen fork, Cemu (DS), from
  `github.com/sapphirerhodonite/cemu`. The standard Cemu is one of the apps the pack's README lists
  outside the pack. To have it, bring its APK through `extra-apks/` ([install.md](install.md#extra-apks)).
  Whether the two builds share a signer isn't checked. What follows from reap's rules:
  - on a device that already has the standard Cemu, `cemu` now resolves to the fork. When the fork's
    build would be an upgrade and the signers differ, the signer check blocks it
    ([install.md](install.md#signer-check));
  - a standard Cemu kept through `extra-apks/` with the same package takes the app's place in reap, but
    the Obtainium import still sends the pack's entry ([obtainium.md](obtainium.md#what-reap-sends)). So
    Obtainium tracks that package against the fork's source.

## Entry format

The file's top level has `apps` (the entries) and `settings` (Obtainium's own app settings). reap reads
`apps` and ignores `settings`.

Each entry has these fields:

| field | meaning |
|---|---|
| `id` | the Android package, or a placeholder ([Entry ids](#entry-ids)) |
| `url` | where the source lives |
| `overrideSource` | the source type. *(v7.19.0)* Every entry sets it: GitHub (58 standard / 62 dual-screen) or HTML (7) |
| `name`, `author` | display |
| `preferredApkIndex` | which APK to take when several remain ([Choosing one APK](#choosing-one-apk)) |
| `additionalSettings` | a **JSON-encoded string** holding every source setting |
| `categories` | display only |
| `allowIdChange` | whether the upstream package may change |

Notes on what's in v7.19.0:

- The HTML-source entries are:
  - Dolphin Emulator, Eden, Play!, PPSSPP and ScummVM;
  - RetroArch (AArch64), from `buildbot.libretro.com/stable`;
  - DuckStation, from a third-party mirror (`duckstation-mirror.rmacias.workers.dev`).

  reap shows each app's source URL in `plan`, so where an APK comes from is never hidden.
- Four entries are `trackOnly: true`: Adreno-Tools-Drivers, Mr. Purple Turnip Drivers, ES-DE Custom
  Systems and the pack itself. reap never installs them; Obtainium gets them with the rest of the
  pack ([obtainium.md](obtainium.md#import)).
- ES-DE isn't in the pack, because it's paid. It goes in `extra-apks/` ([install.md](install.md#extra-apks)).

## Entry ids

`id` is the Android package when the pack knows it. Otherwise it is a placeholder:

- RetroArch (AArch64) is `487343354`.
- The track-only entries have numeric ids.
- Obtainium swaps a placeholder for the real package when it installs the app itself
  (`isTempId` in Obtainium's `lib/models/app.dart`, used in `lib/providers/apps_provider_install.dart`).
  Until then, it doesn't match the placeholder to a copy that adb installed, and shows the app as not
  installed ([obtainium.md](obtainium.md#updates)).

`allowIdChange: true` marks entries whose upstream package may change. *(v7.19.0)* Nine entries set it,
among them Azahar, Eden and WatermelonDS.

reap never treats `id` as the package. It reads the package from the downloaded APK and checks it
against the app catalog ([install.md](install.md#package-identity)).

## Resolving an entry to one APK

**Contract:** for the same entry and the same device, reap picks the same APK that Obtainium would.
Obtainium's code is the authority. The pack's own `scripts/test-apps.py` (Unlicense) is a Python
reference for the parts it covers. That script is what the pack's daily CI runs. It doesn't do
`verifyLatestTag`, release sorting, the CPU filter or `preferredApkIndex`.

reap implements the two source types the pack uses. Each of the following is a summary, and the named
Obtainium file is authoritative.

**GitHub** (`lib/app_sources/github.dart`):

1. Fetch the repo's releases with `GET /repos/<owner>/<repo>/releases`. When `verifyLatestTag` is set,
   also fetch `/releases/latest` and position that release as the newest.
   - *(v7.19.0)* Six standard and seven dual-screen entries set `verifyLatestTag`, including Vita3K, a
     default emulator.
2. Sort the releases by `sortMethodChoice`. *(v7.19.0)* Every entry uses `date`: ascending by
   `published_at`, where a release without one counts as year 0. With `verifyLatestTag`, the latest
   release then moves to the newest position. The list is reversed, so the newest comes first.
3. Walk the releases from newest to oldest:
   - drafts are skipped;
   - prereleases are skipped unless `includePrereleases`;
   - a release whose title doesn't match `filterReleaseTitlesByRegEx`, or whose notes don't match
     `filterReleaseNotesByRegEx`, is passed over. The title is the release `name`, or `tag_name` when
     the name is empty, trimmed.
4. The candidates are the release's APK-type assets: `.apk`, `.xapk`, `.apkm` and `.apks`
   (Obtainium's `apkContainerExtensions`), after `apkFilterRegEx` (inverted when `invertAPKFilter`).
   Bundles stay in the running so that reap chooses the same file Obtainium would; see
   [Settings reap refuses](#settings-reap-refuses). reap downloads an asset from its
   `browser_download_url`.
5. If a release is passed over, or has no candidates left, the walk moves to the next older release
   only when `fallbackToOlderReleases` is set. Without it, the walk ends at the first release that
   wasn't skipped, and finding nothing there is an error. Skipped releases (drafts, unwanted
   prereleases) don't count, so the walk always reaches the first release that isn't one of those.

**HTML** (`lib/app_sources/html.dart`; the authority is `grabLinksCommon` and `getLatestAPKDetails`).
The pack's `test-apps.py` follows the same outline but differs in the details, so port from
`html.dart`.

1. **Intermediate steps.** Only `intermediateLink` steps with a non-empty `customLinkFilterRegex`
   count, and at most 10 of them. For each, in order:
   - fetch the current URL;
   - collect its links using the step's own settings (below);
   - when the step sets `autoLinkFilterByArch`, apply the CPU filter
     ([Choosing one APK](#choosing-one-apk), step 2);
   - take the **last** link. No links is an error.
2. **The final page.** Fetch it, collect its links using the entry's settings, then apply
   `apkFilterRegEx` (inverted when `invertAPKFilter`). The **last** link is the APK, so an HTML entry
   always yields exactly one candidate. No links is an error.

Collecting links:

- **`<a href>` links,** made absolute against the page URL. Each remembers its text, or its last path
  segment when it has no text.
- **When there are no `<a>` links, or `matchLinksOutsideATags` is set,** reap adds more URLs:
  - URLs found in the text, matching `(?:(?:http|https|ftp)://)[^\s"'<>()\[\]{}]+` with trailing
    `.,;:!?` removed. A JSON body contributes the URLs inside its strings.
  - With `matchLinksOutsideATags`, also absolute or root-relative URLs in any element attribute.
- **Filtering:** keep the links that match `customLinkFilterRegex`. The regex is tested against the
  URL-decoded link, or its text when `filterByLinkText` is set. Without a regex, keep links whose path
  is an APK-type file.
- **Sorting:** unless `skipSort`, sort with Obtainium's alphanumeric comparison
  (`lib/utils/string_compare.dart`, where runs of digits compare as numbers). The comparison uses the
  whole URL, or only the last non-empty path segment when `sortByLastLinkSegment` is set. Then reverse
  the list when `reverseSort` is set.

The entry's `requestHeader` values are sent, `User-Agent` included ([HTTP](#http)). Each header line is
split at its first `:`.

**Version strings** (`versionExtractionRegEx`, `matchGroupToUse`, `versionExtractWholePage`,
pseudo-versions) are for display only. reap decides upgrades by the APK's versionCode
([install.md](install.md#updates)).

## Choosing one APK

Steps 1 and 2 apply to every entry's candidates, because Obtainium's `getApp`
(`lib/providers/source_provider.dart`) applies them to every source's result. An HTML entry has
exactly one candidate, named by its file name. Step 1 can drop it, which is an error. Step 2 leaves
it alone. When more than one candidate is left, reap applies Obtainium's order:

| step | rule | Obtainium code |
|---|---|---|
| 1 | Keep the candidates whose file name matches `apkFilterRegEx`, or the ones that don't when `invertAPKFilter` is set. | `filterApks` in `lib/services/apk_filter_service.dart`, called from `lib/providers/source_provider.dart` |
| 2 | If `autoApkFilterByArch` is set and more than one candidate remains: for each of the device's ABIs, in `ro.product.cpu.abilist` order, match file names case-insensitively against the ABI and its aliases (arm64-v8a → aarch64, arm64; armeabi-v7a → armv7, armeabi; x86_64 → x64). Keep the result of the first ABI that leaves some candidates but fewer than before. | `filterApksByArch`, same file |
| 3 | Take `candidates[preferredApkIndex]`. An index past the end becomes the last candidate. A negative index becomes 0, and a missing one is −1, so also 0. | `lib/providers/apps_provider_install.dart` |

*(v7.19.0)* Four entries set `preferredApkIndex` above 0: GameHub Lite (4), GameNative (1),
NetherSX2-Turnip (1) and X360 Mobile (1). None of them is a default app.

Whether reap matches Obtainium is checked from the outside too. After the Obtainium import, Obtainium
should show no update available for any app reap just installed (check 4 in
[devices.md](devices.md#results)). An app with a placeholder id, such as RetroArch, shows as not
installed instead ([obtainium.md](obtainium.md#updates)), so this check doesn't cover it.

## Settings reap refuses

reap would rather report an entry than guess. It refuses an entry (error, nothing installed for it)
when any of these hold:

- its source type is not GitHub or HTML. *(v7.19.0)* No entry uses another type, though the pack's
  tooling knows about a dozen more, such as GitLab, Codeberg and F-Droid;
- `includeZips`, `allowInsecure`, `useLatestAssetDateAsReleaseDate` or `directAPKLink` is `true`;
- `zippedApkFilterRegEx`, `github-creds` or `GHReqPrefix` is non-empty;
- a GitHub entry's `sortMethodChoice` is anything but `date`. A missing value means Obtainium's
  default, `smartname-datefallback`, so it is refused too. *(v7.19.0)* Every GitHub entry sets `date`.
  HTML entries have no sort method, so the rule doesn't apply to them;
- `overrideSource` is missing. *(v7.19.0)* Every entry sets it;
- `additionalSettings`, or one of its `intermediateLink` steps, contains a key reap doesn't know;
- the **chosen** file is `.xapk`, `.apkm` or `.apks`, since split-APK bundles are a non-goal for now;
- any URL in the chain uses `http://`;
- the entry is malformed in the pack file, such as a missing `url` or an `additionalSettings` that isn't
  JSON. An entry without an `id` can't be named by any app, so reap skips it and `plan` notes that.

When an entry's data, or what its source returns, isn't what reap expects, the app that needs it fails
and the others carry on. That includes a regex Python can't compile: Obtainium's regexes are Dart's,
and the two differ in places, such as named groups (`(?<name>…)` in Dart).

These settings are **ignored**, because they don't change which APK is chosen:

- `about`, `appName`, `appAuthor`
- `versionDetection`, `releaseTitleAsVersion`, `releaseDateAsVersion`, `useVersionCodeAsOSVersion`,
  `defaultPseudoVersioningMethod`
- `skipUpdateNotifications`, `exemptFromBackgroundUpdates`, `refreshBeforeDownload`
- `shizukuPretendToBeGooglePlay`

*(v7.19.0)* Of the entries reap may install, only MelonDS Nightly is refused, because it sets
`useLatestAssetDateAsReleaseDate`. It isn't a default app. Track-only entries are never resolved.

## HTTP

- **HTTPS only.**
- **Headers:** every request carries what a desktop browser sends: a Chrome `User-Agent`, `Accept` and
  `Accept-Language`. dolphin-emu.org answers 403 to a browser User-Agent sent alone.
- **An HTML entry's `requestHeader` values** are sent on that entry's pages as Obtainium sends them,
  `User-Agent` included, each in place of the default of the same name. The pack sets
  `User-Agent: Obtainium/1.0` on Dolphin's entry, and dolphin-emu.org redirects that to a page it keeps
  for Obtainium.
- **GitHub API:** requests get `Accept: application/vnd.github+json` in place of the browser's `Accept`.
  The anonymous limit is 60 requests an hour, and `GITHUB_TOKEN` in the environment raises it. Each
  entry is resolved once per run and the result is shared by every device.
