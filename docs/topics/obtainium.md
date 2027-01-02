# Obtainium

[Obtainium](https://github.com/ImranR98/Obtainium) installs and updates Android apps straight from their
release pages, and the Obtainium Emulation Pack is built for it. reap installs Obtainium and hands it
the whole pack, so the device can keep its apps updated without a computer.

## Install

- **Where it comes from:** Obtainium isn't a pack entry. Its built-in app entry carries an inline
  source in Obtainium's own format ([defaults.md](defaults.md#apps)):
  - the `ImranR98/Obtainium` GitHub releases;
  - the non-`fdroid` build;
  - the device's own ABI.
- **How:** it is resolved and installed like any pack app ([install.md](install.md)).
- **Package:** `dev.imranr.obtainium`, as Obtainium's `android/app/src/main/AndroidManifest.xml`
  declares.
- **Grant:** `appops set dev.imranr.obtainium REQUEST_INSTALL_PACKAGES allow`
  ([install.md](install.md#grants)).

With `apps.obtainium.install: false`, reap neither installs nor updates Obtainium. The import still runs
if Obtainium is already on the device; otherwise reap skips it and says why.

## Import

### The links Obtainium understands

Obtainium's manifest registers its `MainActivity` for `VIEW` intents with the scheme `obtainium`.
`interpretLink` in `lib/pages/home.dart` handles `obtainium://<action>/<data>`, or `obtainium://<action>/?url=<data>`,
which it looks for first:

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

- **The first time, the whole pack:** every entry in the `apps` list of the pack file reap fetched, exactly as
  published, ids included. That covers apps reap didn't install and the track-only entries too.
- **After that, only what Obtainium's list lacks:** the entries a new pack release adds or changes, or those a missed tap left
  out, each as published. An app you removed from Obtainium stays removed, and one you edited stays as you left it, unless the
  pack changed that same entry. How reap tells is under [Reading the list back](#reading-the-list-back).
- **The whole pack again** with `--reimport`, and wherever reap can't read Obtainium's list.
- **Not the pack's settings:** a link carries apps only, so the pack's Obtainium `settings` aren't
  applied. To get them, follow the pack's README: download its JSON on the device, then use
  Obtainium's Import/Export → Obtainium Import.
- **Not sent:** extra APKs, which aren't in the pack.

### How long a link can be

The link is one argument of `am start`, and Linux takes no argument over 32 memory pages, its closing NUL included: 131,071
bytes with Android's 4 KB pages, which the Nova has. A longer one fails with `Argument list too long`. A device with 16 KB pages takes more, but
reap goes by the smaller limit everywhere.

- **One link while the pack fits.** `v9.0.0`'s 84 entries make a link of 95,816 bytes. Another 21 entries fit even if each is as
  long as the pack's longest, and about 30 of average length.
- **Then as few links as it takes**, each holding whole entries, in the pack's order. Obtainium shows one Import apps dialog
  for each link, and every entry is imported once you tap Continue in all of them. `plan` and `apply` say how many there are.
- **An entry too long for a link of its own** can't be sent, so reap sends nothing. `plan` names the entry as a problem and
  says how to import the pack by hand, and the run exits with code 1. The longest entry of `v9.0.0` makes a link of about 1,700 bytes.

If Obtainium wasn't running, it shows the first dialog, and the next one after you answer it. If it was, the dialogs lie on top
of each other. Obtainium before 1.7.0 keeps only the first link when it starts cold (its link plugin, app_links, queues
them since 7.2.2): with such a version, open Obtainium and run `reap apply` again. All of this is read from source;
several links haven't been sent to a device ([devices.md](devices.md#open-checks), check 63).

### How it is sent

1. reap writes the `apps` list as compact JSON and puts it in the link's query: `obtainium://apps/?url=<json>`. The signs JSON is
   full of (`"`, `\`, `{`, `}`, `[`, `]`, `:`, `,` and `/`) go as they are, and the rest is percent-encoded but for the unreserved
   characters. By the source of Dart's `Uri.parse`, a query reads back exactly as sent, whereas a path has each `\` turned
   into `/` and each `/../` resolved away. Obtainium reads the query since 1.6.0 (July 2026). No device has shown Obtainium importing this form yet
   ([devices.md](devices.md#open-checks), check 62). The imports seen used a path with every sign escaped.
2. A link is too long for one adb command. So for each link reap writes
   `am start -a android.intent.action.VIEW -d '<link>' 2>&1` into a one-line script, pushes it to
   `/data/local/tmp/reap/`, runs it with `adb shell sh`, and deletes it.
3. If Obtainium is already open, `am start` prints "Activity not started, its current task has been
   brought to the front" and exits 0. The link is delivered anyway, so reap counts it as sent. An error
   from `am start`, either a non-zero exit or a line starting with `Error`, counts as not sent, and
   nothing is recorded: the next `apply` sends every link again. The script merges `am`'s two output streams,
   so reap sees an `Error` line whichever stream `am` prints it on.
4. It waits for your tap, about a minute at most, by [reading Obtainium's list](#reading-the-list-back) every two seconds. With
   several links it asks for a tap on each. With `--all`, each device gets its own wait.
   - **Once the entries are there** it prints "Obtainium has pack <tag>'s 84 apps", and nothing is left for you. If some of
     them aren't there as the pack has them, it names them, once.
   - **If they aren't there in time,** it says so, and the run exits with code 2 ([cli.md](cli.md#exit-codes)). Your tap still counts
     later: the next `plan` reads the list again.
   - **Where it can't read the list,** it says that it can't check, and exits with code 2. It waits only where there was no list
     yet, since Obtainium makes one as it starts.

Obtainium can show the import dialog a second time after the first import, with no other link sent
(seen on the Nova, 2026-10-13). It can also ignore the first press of the dialog's Continue button: the
button shows as pressed and the dialog stays open, and a second press imports (seen on the Thor,
2026-10-14). Neither cause is known. Tapping again is safe (see below).

reap doesn't send `obtainium://refresh`. Obtainium checks for updates on its own schedule. To check
straight away, pull down on its app list.

### When it is sent

With `obtainium.import` on and Obtainium installed, or about to be, `plan` lists the import while Obtainium's list lacks something
the pack has for it, and prints the first of these reasons that holds under the import line. With five entries or fewer, it names them.

| when | reason |
|---|---|
| you pass `--reimport` | `--reimport` |
| reap has no record of sending the pack to this device | not sent to this device before |
| Obtainium isn't installed yet, so the apps step installs it in this run, as after a factory reset or an uninstall | Obtainium isn't installed yet, and a new install starts with an empty app list |
| Obtainium's `firstInstallTime` (from `dumpsys package`) differs from the record: it was reinstalled, and its app list went with its data | Obtainium was reinstalled (its firstInstallTime changed), so its app list is empty |
| the pack had arrived, and the list is empty now, as after clearing Obtainium's data | Obtainium's app list is empty now |
| the pack tag differs from the record, as on a new pack release | the pack tag changed from `<tag>` |
| the pack was sent, and the tap was missed | sent on `<date>`, but it isn't in Obtainium's app list. Of several parts, it says which didn't arrive |

After a missed tap, `reap apply` opens the import again, for as long as it takes; `--reimport` isn't needed. If you don't want the
import, set `obtainium.import: false`; the line for a missed tap says so. A list that already holds everything the pack has for it is sent
nothing, whatever the record says: another computer may have sent it.

After every link is sent, reap records the pack tag, Obtainium's `firstInstallTime`, and what it needs to recognise the
entries' arrival ([install.md](install.md#state-and-cache)). Importing an entry twice is safe: the pack's FAQ says re-importing updates
existing entries without removing apps added separately.

### Reading the list back

Obtainium keeps its app list in `Android/data/dev.imranr.obtainium/files/app_data/`, one JSON file for each app, named by the app's id
(`lib/providers/apps_provider_lifecycle.dart`). adb could read it on the Nova (Android 13, Obtainium 1.7.4, 2026-12-25), the only
device where that was tried. That a file is written by the import, on your tap, is from Obtainium's source; no device has
shown reap seeing it ([devices.md](devices.md#open-checks), check 62).

- **What is compared:** the entry with the same id, by its address, its source and each setting the pack gives it. Obtainium adds
  settings of its own beside them, which don't count. A setting ending in `-creds` can hold a credential, so reap neither compares, prints nor
  records it.
- **What Obtainium turns off itself is no difference:** for an installed app whose versions it can't compare it turns `versionDetection`
  off, and since 1.7.6 `useVersionCodeAsOSVersion` with it. Which settings these are is in its stored scan (`turns_off` of `app_data`). While
  `versionDetection` is on in the entry, Obtainium did no such thing, so each counts. They count too where reap has reason to think the pack's
  present form of the entry never arrived: it arrived in another, which the pack has changed since, or a send that had to change it hasn't arrived.
- **A placeholder id:** installing such an app in Obtainium gives its entry the package's id. So an entry under another id,
  one the pack doesn't have, stands for it when address, source and settings are all the same.
  When a later release changes such an entry, the import adds it again under the placeholder, beside the one you installed.
- **An import that took:** as it sends a link, reap records which of its entries the list lacks. An import writes every entry of a link, so
  once at least half of those are there, the link arrived. Fewer is a missed tap: you may have added an app or two by hand.
  A file's date isn't used, because Obtainium's update check rewrites them all.
- **An entry that was in the list before the send** counts as there once it has something of the pack's that it lacked. Its last check is one such thing:
  Obtainium notes in each entry when it last checked the app for updates (`lastUpdateCheck`), and an import puts the pack's in its place, which is
  none. So reap sees an import that took even where Obtainium changed the rest of the entry back at once. It names the entry as not being
  as the pack has it, once, and doesn't send it again. By itself a last check is never a difference.
- **What it can't see:** a tap after `apply` stopped waiting, on an entry that differs in nothing but what Obtainium changes back, once Obtainium has checked
  for updates again; and a tap on such an entry that Obtainium has never checked. There `plan` lists the import again, and it is settled by the
  next tap `apply` sees on an entry Obtainium has checked. reap asks again rather than take a missed tap for one that took.
  With no record, an entry of an older pack that lacks only what Obtainium has turned off in it looks the same as one that arrived, so it isn't listed.
- **What you change afterwards is yours:** reap records the form each entry arrived in, and doesn't send that form again. So
  an app you remove or edit in Obtainium brings no import back, and neither does what Obtainium changes itself.
- **`--reimport` onto a list that already holds everything:** your tap changes nothing reap could see, so it says that it can't check.
- **Emptying the whole list** counts as clearing Obtainium's data, since the two look the same: the import is listed again.
- **When reap can't read it:** there is no such folder, adb is refused, or a file isn't an entry as reap knows them. Obtainium makes
  the folder when it first starts, and falls back to private storage if it can't. reap never takes this for an empty list. It goes by its
  record alone: the pack is sent when the first of the reasons above that needs no list holds, and the tap is under `check` in
  `reap by-hand`. `plan` notes that it can't see. Then clearing Obtainium's data goes unseen too: use `--reimport`.

## Your GitHub token

Obtainium asks GitHub about each entry that comes from there. GitHub answers 60 requests an hour to one internet address without a token, and 5,000 to an account
with one. 75 of `v9.0.0`'s 84 entries are GitHub's.

```yaml
# config.yaml
obtainium:
  github_token: secret:obtainium_github_token
```

- **It is a secret,** so it takes the name of one and never the token itself ([configuration.md](configuration.md#secrets)). `none`, in one handheld's profile,
  leaves that Obtainium alone.
- **It isn't the one reap uses.** reap's own requests go by `GITHUB_TOKEN` in the environment ([pack.md](pack.md#http)), and neither is ever filled in from the other. `env:GITHUB_TOKEN`
  would hand Obtainium yours, with all it may do.
- **reap can't hand it to Obtainium yet.** `plan` says so in a note, where Obtainium is on the device or about to be, and `apply`, which prints the plan first, with it. Neither looks the token up.
- **`reap doctor`** asks GitHub with each different token in your config, profiles included, by a request of its own that costs nothing of the allowance. It says how much is left, or that
  GitHub refuses the token. One that holds a space or a line break is a mistake it names without asking. Two names for one token are asked about once. A token that comes from a `command:` isn't asked about, since `reap doctor` runs no command, and one that can't be looked
  up is in its `secrets` lines.

**To make one:** on GitHub, Settings > Developer settings > Personal access tokens > Fine-grained tokens > Generate new token. Give it no permissions: any token reads public
repositories, and the pack's are public. Make one for Obtainium alone, so that you can revoke it without touching anything else. The 5,000 are the account's, over all its tokens. It expires
after 30 days unless you choose another date there, and Obtainium doesn't say when it has: `reap doctor` does.

## Its settings and its import

What reap knows of Obtainium comes from its source, through a scanner ([scanning.md](scanning.md#building-or-fixing-a-scanner)), in
`data/apps/obtainium.scan.json`. reap sets nothing in Obtainium, so it uses only one of these facts yet: what Obtainium turns off itself in
an app's entry ([Reading the list back](#reading-the-list-back)).

- **The settings** are in private storage, which adb can't reach, so the scan lists each key with its type and its default for the
  import's sake. They go by Obtainium's own names, such as `github-creds`; in the file Flutter's preferences plugin puts `flutter.` before
  each. Every key ending in `-creds` is secret, by Obtainium's own rule: its export leaves those out, and each password field of its
  Source-specific screen is one. So is the session it keeps for AppGallery, which its export has in it.
- **The import** ("Obtainium import") reads a JSON file you pick, `{"apps": […], "settings": {…}}`. Each setting in it replaces that
  one. The rest stay as they are, but for the categories: after every import Obtainium gives a colour to each category an app has and its
  list lacks, and writes `categories` and `categoriesExcludedFromChecks` again. The scan has it as a settings copy the app reads when asked
  ([scanning.md](scanning.md#places)), with the labels to tap, Settings > Import/export > Obtainium import, what it says at the end,
  "Imported 84 apps + settings", and the Continue it asks for first when the file has an app that is in the list already.
- **What reap goes by in the app list** ([Reading the list back](#reading-the-list-back)) is checked by the same scan: the folder, the file
  named by an app's id, the entry's names reap compares, what a placeholder id looks like, what Obtainium
  turns off itself and how it writes it, and that an import keeps the last check the entry came with. A release whose source no longer says one stops its scan.

With `apps.obtainium.raw`, which would set one of its keys, the config is refused: reap sets none of them.

## Updates

- Obtainium updates the apps it tracks from the same pack entries, so it uses the same sources and the
  same signers as reap. Either path can pick up where the other left off, except that Obtainium doesn't
  update an app with a placeholder id until it has installed it once (below).
- reap compares versionCodes. If Obtainium has installed something newer, reap reports "newer
  installed" and leaves it alone ([install.md](install.md#outcomes)).
- **Android asks before each update of an app ADB installed** (seen on the Nova, Android 13, 2026-10-12).
  Obtainium declares `UPDATE_PACKAGES_WITHOUT_USER_ACTION`, but that only skips the prompt for apps it
  installed itself. After its first update, Obtainium is the app's installer of record.
- **An app with a placeholder id shows as not installed:** after the import, Obtainium doesn't match a
  placeholder id, such as RetroArch's `487343354` ([pack.md](pack.md#entry-ids)), to the app adb
  installed ([The links Obtainium understands](#the-links-obtainium-understands)). Apps adb installed
  whose id is their package were recognised. The cost is one Install tap on the app's entry in
  Obtainium, then Android's update prompt: Obtainium downloads the same build, and Android, which
  matches by package, updates the app in place. The app keeps its data, and Obtainium becomes its
  installer of record. Until then, Obtainium doesn't update that app; `reap apply` still does. Seen on
  the Thor, Android 13, 2026-10-14 ([devices.md](devices.md#results), check 4).
- **A harmless update right after the import:** Obtainium can offer an app's own build as an update
  when the app's version name carries a word Obtainium doesn't count as packaging. RetroArch reports
  `1.22.2_GIT`, while Obtainium 1.6.17 reads `1.22.2` from the release and doesn't ignore `git`
  (`lib/utils/version_normalization.dart`). So it offers RetroArch's own build again. Taking it is an
  ordinary update (same package, same signer), so the app keeps its data. Afterwards Obtainium records
  the release version and stops offering it. This was seen on the Nova, whose import had RetroArch's id
  rewritten to its package. With the pack's own id, RetroArch shows as not installed instead (above).
- **Update ownership, Android 14+:** Obtainium's manifest also declares `ENFORCE_UPDATE_OWNERSHIP`.
  After Obtainium has updated an app, it may own that app's updates. Whether reap's `adb install -r`
  still works then is also open check 5.
