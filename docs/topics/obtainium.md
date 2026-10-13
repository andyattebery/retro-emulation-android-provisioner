# Obtainium

[Obtainium](https://github.com/ImranR98/Obtainium) installs and updates Android apps straight from their
release pages, and the Obtainium Emulation Pack is built for it. reap installs Obtainium and hands it
the apps reap installed, so the device can keep them updated without a computer.

## Install

- **Where it comes from:** Obtainium isn't a pack entry. Its built-in app entry carries an inline
  source in Obtainium's own format ([defaults.md](defaults.md#apps)):
  - the `ImranR98/Obtainium` GitHub releases;
  - the non-`fdroid` build;
  - the device's own ABI.
- **How:** it is resolved and installed like any pack app ([install.md](install.md)).
- **Checksum:** each release asset comes with a `.sha256` file (seen on v1.6.17, 2026-09-13). reap
  compares the download's SHA-256 with it and refuses the APK on a mismatch. If no `.sha256` is
  published, or it can't be read, the plan shows a warning that the download is not verified; it
  doesn't count as a pass. The `.sha256.sig` signature files aren't checked, because reap has no
  trusted copy of the key.
- **Package:** `dev.imranr.obtainium`, as Obtainium's `android/app/src/main/AndroidManifest.xml`
  declares.
- **Grant:** `appops set dev.imranr.obtainium REQUEST_INSTALL_PACKAGES allow`
  ([install.md](install.md#grants)).

With `apps.obtainium.install: false`, reap neither installs nor updates Obtainium. The import still runs
if Obtainium is already on the device; otherwise reap skips it and says why.

## Import

### The links Obtainium understands

Obtainium's manifest registers its `MainActivity` for `VIEW` intents with the scheme `obtainium`.
`interpretLink` in `lib/pages/home.dart` handles `obtainium://<action>/<data>` (or `?url=<data>`):

| action | effect |
|---|---|
| `add/<url>` | opens the add-app page for that URL |
| `app/<json>` | imports one app (an Obtainium app object) after a confirmation dialog |
| `apps/<json array>` | imports several apps after **one** confirmation dialog |
| `refresh` (optional `?id=`) | checks for updates now |

`app` and `apps` call the same `import()` as importing a file
(`lib/providers/apps_provider_import_export.dart`). For each app, `import()` looks up the installed
version by the app's `id` (`getInstalledInfo(a.id)`).

### What reap sends

- **Every pack app in the plan that is installed on the device and not blocked,** including apps that
  were already there and left unchanged. Each one's `id` is set to the installed package, so Obtainium
  finds the app already present and tracks its version. Without that,
  RetroArch's placeholder id `487343354` ([pack.md](pack.md#entry-ids)) would show as not installed.
  Everything else in each entry (`url`, `additionalSettings`, `preferredApkIndex`) is sent unchanged,
  so Obtainium checks for updates with the pack's own rules.
- **Every pack entry with `trackOnly: true`.** In v7.19.0 these are the two GPU-driver trackers, ES-DE
  Custom Systems, and the pack itself, so Obtainium also tells you when a new pack is out.
- **Not sent:** extra APKs (they have no source to update from) and Obtainium itself.

### How it is sent

1. reap builds the JSON array and URL-encodes it as one path segment, percent-encoding everything
   except unreserved characters.
2. It runs `adb shell am start -a android.intent.action.VIEW -d 'obtainium://apps/<encoded>'`, with the
   URI as a single shell-quoted argument.
3. If one link would be longer than 100,000 bytes, reap splits the entries across several links, each
   with its own dialog. Linux limits one command-line argument to 131,072 bytes (`MAX_ARG_STRLEN`),
   and 100,000 leaves a margin. The real limit on each device is open check 6
   ([devices.md](devices.md#open-checks)).
4. It prints: "sent N entries to Obtainium (M links). Tap Import on the device. reap can't check that
   you did." The run then exits with code 2 ([cli.md](cli.md#exit-codes)).

reap doesn't send `obtainium://refresh` afterwards. On the Nova with Obtainium 1.6.17, a refresh link
sent after an import that started Obtainium brought the import dialog back, with the same entries
([devices.md](devices.md#results)). Obtainium checks for updates on its own schedule. To check
straight away, pull down on its app list.

### When it is sent

reap sends the import on the first apply that has `obtainium.import` on. It sends it again only when
the import set (entry ids plus pack tag) differs from the last one sent, or when you pass
`--reimport`. Re-sending is safe: the pack's FAQ says re-importing updates existing entries without
removing apps added separately.

### Why not the whole pack

- **The settings are lost.** A link carries apps only. The pack's Obtainium `settings`, which include
  `onlyCheckInstalledOrTrackOnlyApps` and `buryNonInstalled`, would be dropped, so Obtainium would
  check every one of about 65 apps for updates.
- **It doesn't fit.** URL-encoded, v7.19.0 is 110,754 bytes (standard) and 117,518 bytes
  (dual-screen). That is 85–90% of the argument limit, and the pack grows with each release.

To import the full catalogue anyway, follow the pack's README. Download its JSON on the device, then
use Obtainium's Import/Export → Obtainium Import. That route also brings in the pack's settings.

### What reap can't verify

reap can't tell whether you tapped Import, because Obtainium keeps its app list in private storage.
reap records only that the import was sent, and when ([install.md](install.md#state-and-cache)).

## Updates

- Obtainium updates the apps it tracks from the same pack entries, so it uses the same sources and the
  same signers as reap. Either path can pick up where the other left off.
- reap compares versionCodes. If Obtainium has installed something newer, reap reports "newer
  installed" and leaves it alone ([install.md](install.md#outcomes)).
- **Android asks before each update of an app ADB installed** (seen on the Nova, Android 13, 2026-10-12).
  Obtainium declares `UPDATE_PACKAGES_WITHOUT_USER_ACTION`, but that only skips the prompt for apps it
  installed itself. After its first update, Obtainium is the app's installer of record.
- **A harmless update right after the import:** Obtainium can offer an app's own build as an update
  when the app's version name carries a word Obtainium doesn't count as packaging. RetroArch reports
  `1.22.2_GIT`, while Obtainium 1.6.17 reads `1.22.2` from the release and doesn't ignore `git`
  (`lib/utils/version_normalization.dart`). So it offers RetroArch's own build again. Taking it is an
  ordinary update (same package, same signer), so the app keeps its data. Afterwards Obtainium records
  the release version and stops offering it.
- **Update ownership, Android 14+:** Obtainium's manifest also declares `ENFORCE_UPDATE_OWNERSHIP`.
  After Obtainium has updated an app, it may own that app's updates. Whether reap's `adb install -r`
  still works then is also open check 5.
