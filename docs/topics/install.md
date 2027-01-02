# Installing apps

This doc covers what `reap plan` decides and what `reap apply` does with apps. It also covers extra
APKs, updates, errors, safety, and the record reap keeps on the computer. Where APKs come from is in
[pack.md](pack.md). Cores are in [retroarch.md](retroarch.md), and Obtainium in [obtainium.md](obtainium.md).

## Device facts

reap reads these once per device per run, except the installed packages, which `apply` reads again
before each step after the first:

- **getprop:**
  - identity: `ro.serialno`, `ro.product.manufacturer`, `ro.product.model`, `ro.product.device`,
    `ro.soc.model`
  - hardware and OS: `ro.product.cpu.abilist`, `ro.build.version.sdk`, `ro.opengles.version`
- **Installed packages and their versionCodes:** `pm list packages --show-versioncode`.
- **For RetroArch, when cores are involved:** from `dumpsys package <pkg>`, the `firstInstallTime`
  and `primaryCpuAbi` ([retroarch.md](retroarch.md#the-record)).
- **For Obtainium, when the import is on:** from `dumpsys package <pkg>`, the `firstInstallTime`
  ([obtainium.md](obtainium.md#when-it-is-sent)).
- **Grant state:** for the grants below, `dumpsys package <pkg>` for a permission and
  `appops get <pkg> <op>` for an app op.
- **For the settings step,** for each app with a mapping: from `dumpsys package <pkg>`, the target SDK,
  uid, versionName, `firstInstallTime`, and the permissions requested and granted; `appops get` for its
  storage app ops ([Storage access](#storage-access)); Android's grant table, `dumpsys activity
  permissions`, for an app whose places a pick keeps there; and the controller switch, with `settings get`
  ([writing.md](writing.md#the-settings-step)).

## Wanted apps

The apps a device should have, its **wanted apps**, are the union of:

1. the emulator of every enabled system ([defaults.md](defaults.md#systems));
2. every app with `install: true`;
3. every extra APK in `extra_apks.dir` ([Extra APKs](#extra-apks)).

The RetroArch cores follow from the same enabled systems ([retroarch.md](retroarch.md)). If a wanted
app has no entry in this pack release, that app fails with an error naming the missing `pack_id`.

An app with only a `package` in the catalog, and no `pack_id` or `source`, comes only from `extra-apks/`.
ES-DE is one: it's paid, so it isn't in the pack. Such an app is wanted by the same rules, and the extra
APK with its package is installed under its name ([Package identity](#package-identity)). With no APK
there with that package, it fails with an error naming the package. With two, the two-extras error
below stops it.

## Download and inspect

1. **Resolve** each pack app to one APK URL ([pack.md](pack.md#resolving-an-entry-to-one-apk)).
   Resolution happens once per run and is shared by every device with the same pack entry and ABI list.
2. **Download** over HTTPS into the cache, keyed by URL.
   - A cached file is revalidated with `ETag` or `Last-Modified` when the server sends them, and
     downloaded again otherwise.
   - The file's SHA-256 is recorded.
3. **Read from the APK on the computer** (no Android SDK tools needed):
   - package, versionCode, versionName, `minSdkVersion`;
   - what the app asks for in storage access: `targetSdkVersion`, each storage permission with its
     `maxSdkVersion`, and `requestLegacyExternalStorage` ([Storage access](#storage-access));
   - native ABIs, from the `lib/<abi>/` folders;
   - the SHA-256 of every signing certificate in the v3 and v2 signature blocks. A v1-only APK has no
     such block, so its signer is unknown. Android's own signature check at install time is then the
     safeguard.

Extra APKs are inspected the same way.

## Package identity

- **Match:** the APK's package must equal the app's `package` in the catalog, which defaults to
  `pack_id` when that is a package name.
- **Mismatch where the pack entry has `allowIdChange: true`:** the APK is accepted with a warning to
  update the catalog.
- **Any other mismatch:** the app is **blocked**, because the pack entry now points at a different app.
- **Shared packages:** if an extra APK has the same package as a pack app, the extra APK wins and
  `plan` says so. It takes the pack app's place, so it gets that app's grants and its `hold`. reap
  reads the extra APKs first: when one has the app's expected `package`, the pack app isn't resolved
  or downloaded, so it doesn't matter whether its source answers. Two extra APKs with the same package
  is an error, since reap can't tell which you meant: neither is installed, and nor is the pack app
  with that package.
- **An extra APK with a catalog app's package** that no wanted app has takes that app's name and its
  `hold` the same way, even when nothing wants the app, and `plan` notes it (`extra-apks/ES-DE.apk is
  esde (org.es_de.frontend)`). Grants and the settings step then find it under that name, so its
  mapping applies. An extra with the package of a wanted app that has already failed, because the pack has
  no entry for it, keeps its own file name and doesn't stand in for that app.

## Outcomes

Every wanted app gets exactly one outcome in `plan`:

| outcome | when | `apply` does |
|---|---|---|
| install | not installed | `adb install -r` |
| upgrade | installed, the candidate's versionCode is higher, not held, `updates.apps` on | `adb install -r` |
| unchanged | same versionCode | nothing |
| update available | the candidate is higher, but the app has `hold: true` or `updates.apps` is off | nothing; shows both versions |
| newer installed | the installed versionCode is higher, e.g. Obtainium updated it | nothing; **never downgrades** |
| blocked | signer mismatch, `minSdkVersion` above the device's SDK, no matching ABI, or an identity mismatch | nothing; says why and what you can do |

## Signer check

When an app is already installed and would be upgraded, reap compares signers first:

1. `adb shell pm path <pkg>` gives the path of `base.apk`.
2. `adb pull` copies it to the computer.
3. reap compares its certificates with the candidate's. They match when any certificate is shared,
   so a key rotated under APK Signature Scheme v3 (the old key stays in the v2 block) still matches. If
   either side has no v2/v3 block, the signer is unknown and the check doesn't block. The result is
   cached per package and versionCode.

If the signers differ, the installed copy came from somewhere else, such as the Play Store or another
fork. The app is **blocked**. Android would refuse the update anyway (`INSTALL_FAILED_UPDATE_INCOMPATIBLE`),
and getting past that means uninstalling, which deletes the app's data, saves included. reap tells you
this and leaves the choice to you.

## Order of an apply

1. Pack apps, in catalog order, then extra APKs by file name.
2. Obtainium.
3. Grants.
4. RetroArch cores ([retroarch.md](retroarch.md)), which need RetroArch installed and granted.
5. Your library's system files, which your copy tool copies ([library.md](library.md#the-system-files)), when your config names one. The
   apps' settings go by them.
6. App settings ([writing.md](writing.md)). They come after the cores: a core sideload starts
   RetroArch, and RetroArch rewrites its config when it exits normally.
7. Where ES-DE looks for its artwork, when `library.artwork` in your config moves it ([library.md](library.md#where-the-artwork-goes)). It closes ES-DE.
8. The Obtainium import ([obtainium.md](obtainium.md#import)), which needs Obtainium installed. It
   comes after everything else that opens something on the device, so that nothing reap starts afterwards covers its dialog.
9. Your library's games and artwork, which your copy tool copies ([library.md](library.md#the-long-copy)). They can take hours, and nothing else
   in a run needs them.

What each step did is printed as it ends. State is written after each step that changes something in it: the last step never does,
so a second run beside the long copy keeps what it recorded.

A failure stops only the app it belongs to, and anything that needs that app: a grant for an app
that failed to install isn't attempted. The run carries on and exits with code 1
([cli.md](cli.md#exit-codes)).

An error that belongs to no single app, such as adb losing the device, stops that device. During
`apply`, reap reports what it had already done and which steps didn't run. If adb loses the device
while apps or cores are being installed, the apps or cores it hadn't reached yet are reported as not
attempted. During `plan`, it reports the error, and nothing is applied to that device. Either way it
goes on to the next device.

## Grants

The storage rows follow from each APK as reap reads it, on this device ([Storage access](#storage-access)),
for every app it plans, an extra APK included; only Obtainium's row is by its app key:

| app | grant | why |
|---|---|---|
| every app with legacy storage on this device that asks for both storage permissions here: in the catalog, RetroArch and Pico8 (both target SDK 28) | `pm grant <pkg> android.permission.READ_EXTERNAL_STORAGE`, and the same for `WRITE_EXTERNAL_STORAGE` | The buildbot build uses legacy storage ([Storage access](#storage-access)), which runs on these two runtime permissions. Granting them up front gives the first launch, before cores are sideloaded, storage access without a prompt ([retroarch.md](retroarch.md#procedure)). |
| Obtainium | `appops set dev.imranr.obtainium REQUEST_INSTALL_PACKAGES allow` | It installs updates without the "install unknown apps" detour ([obtainium.md](obtainium.md#install)). |
| every app whose APK requests all-files access (`MANAGE_EXTERNAL_STORAGE`) on a device that has it (SDK 30 or later), such as ES-DE | `appops set <pkg> MANAGE_EXTERNAL_STORAGE allow` | Its first run then reaches shared storage without a prompt, and it can read the folders and files reap sets up there ([writing.md](writing.md)). |

A legacy app that asks for only one of the two permissions, or one capped below this device's SDK, gets
neither, and a scoped app gets no storage grant.

`plan` lists a grant only when the device shows it isn't in place yet: `dumpsys package` must show the
permission as `granted=true`, and `appops get` must show the app op as `allow`. Check 7 in
[devices.md](devices.md#results) confirmed RetroArch's and Obtainium's grants. reap reads every
grant back after making it, so a grant that doesn't take effect, the all-files app op included, fails
there.

## Storage access

How an app reaches shared storage (ROMs, BIOS files, saves) decides what reap can set up for it from a
computer:

| model | the app | what reap can do over ADB |
|---|---|---|
| legacy storage | targets SDK 28 or lower, or SDK 29 with `requestLegacyExternalStorage` | grant `READ_EXTERNAL_STORAGE` and `WRITE_EXTERNAL_STORAGE`; the app can then use any path on the primary volume, and read an SD card ([By volume](#by-volume)) |
| all-files access | requests `MANAGE_EXTERNAL_STORAGE` | set the `MANAGE_EXTERNAL_STORAGE` app op; the app can then use any path ([By volume](#by-volume)) |
| scoped storage | targets SDK 30 or higher without all-files access, or SDK 29 without the legacy flag | nothing: the app reaches a folder only after you pick it in the app (the Storage Access Framework) |

The table is for a device at SDK 30 or later, where all-files access exists. The device's own SDK comes
first:

- **SDK 28 or lower:** there is no scoped storage and no all-files access, so every app has legacy storage.
- **SDK 29:** the app's target SDK and legacy flag decide between legacy and scoped storage; there is no
  all-files access yet.
- **SDK 30 or later:** as the table says, all-files access first for an app that requests it.

RetroArch's buildbot build targets SDK 28 and requests legacy storage, as read on the Nova on
2026-10-12. That is why reap installs it and not the Play Store build
([retroarch.md](retroarch.md#which-retroarch)).

**An app's model depends on the device,** and an app can have more than one:
- **more than one:** all-files access once it's granted, and the picker until then;
- **the legacy flag:** Android ignores it on Android 11 and later for an app that targets SDK 30 or
  higher;
- **permissions that stop:** a permission with a `maxSdkVersion` doesn't exist on a newer device.
  ARMSX1–3's write permission stops at SDK 28.

So reap doesn't keep these facts itself. `reap.access` reads them where they're decided, with the rules
above:

- **In `apply`, from the device,** once the apps and grants steps have run, which is the truth. Android
  has already dropped any permission whose `maxSdkVersion` is below the device's, and decided whether
  legacy storage applies.
  - `dumpsys package` gives the target SDK, the storage permissions the app requests, and which of them
    are granted;
  - `appops get` gives the all-files app op (`MANAGE_EXTERNAL_STORAGE`), and whether legacy storage is
    in effect (`LEGACY_STORAGE`), which makes an app legacy whatever its target SDK says.
- **In `plan`, from the APK** in the apps step's plan ([Download and inspect](#download-and-inspect)): the
  model its target SDK, permissions and legacy flag give on this device, granted when the grants step
  plans the grants it runs on, or the device already has them. The grants step uses the same prediction
  to decide which grants to list.
- **From source, only what code shows:** whether the app calls the folder picker, and where it puts
  files with and without shared access. That's in its stored scan
  ([scanning.md](scanning.md#the-two-files-for-each-app)).

The result decides how the app's settings and folders can be written ([writing.md](writing.md#routes),
[writing.md](writing.md#places)).

A device reports all this as expected (check 10 in [devices.md](devices.md#results)).

### By volume

What an app can do by path differs between the primary volume and an SD card. Since Android 4.4, an app
can write to an SD card by path only inside its own folder there. That's Android's documented rule, and it doesn't hold for
every app: RetroArch, with legacy storage, made folders elsewhere on a card by path on the Nova, though no file it saved
there was looked at (check 14 in [devices.md](devices.md#results)).

| the app has | on the primary volume | on an SD card |
|---|---|---|
| legacy storage, with its permissions granted | read and write | read and write, as far as was seen (check 14) |
| all-files access, granted | read and write | read and write (check 14) |
| neither | its own folders only | its own folders only |

A folder you pick in the app's picker is readable and writable through the pick, on either volume. It must
be a subfolder the picker takes: on Android 11 and later it refuses the root of a volume, `Download`
itself, and `Android/data`, `Android/obb` and everything under them (open to confirm on a target model).
This is what reap reads to decide where an app's places are and how they can move
([writing.md](writing.md#what-the-app-can-reach)).

## Extra APKs

- `extra_apks.dir` defaults to `extra-apks/` in the workspace. reap reads every file at its top level
  whose name ends in `.apk`, in any case, except hidden files, whose names start with a dot. It doesn't
  look in subfolders, and it takes the files in file-name order, ignoring case.
- Every extra APK goes to every device. To give one device a different set, point `extra_apks.dir` at
  another folder in a profile ([configuration.md](configuration.md#matching-a-device)).
- They have the same outcomes as pack apps: upgraded when the file's versionCode is higher, never
  downgraded.
- They aren't imported into Obtainium, because there is no source to update them from.
- reap never writes to this folder. Paid APKs such as ES-DE stay there, and the folder is never
  committed.

## Updates

- An app is upgraded only on a **higher versionCode**. The pack's HTML sources often have only
  pseudo-versions, and versionCode is the one number every APK carries and every source agrees on.
- `apps.<app>.hold: true` freezes one app. `updates.apps: false` turns app upgrades off everywhere;
  `plan` still lists them as "update available".
- Obtainium can update the same apps on the device. How the two paths fit together is in
  [obtainium.md](obtainium.md#updates).

## Errors

| what happened | what reap does |
|---|---|
| `INSTALL_FAILED_UPDATE_INCOMPATIBLE` | reported as a signer mismatch. Normally the signer check catches it first and the plan shows the app as blocked |
| `INSTALL_FAILED_OLDER_SDK` | reported (`minSdkVersion`). Normally caught first; the plan shows it as blocked |
| `INSTALL_FAILED_NO_MATCHING_ABIS` | reported (ABI). Normally caught first; the plan shows it as blocked |
| `INSTALL_FAILED_DEPRECATED_SDK_VERSION` (Android 14+, target SDK too old) | reported. reap never passes `--bypass-low-target-sdk-block` |
| `INSTALL_FAILED_VERSION_DOWNGRADE` | reported as a reap bug, because reap never downgrades |
| `INSTALL_FAILED_INSUFFICIENT_STORAGE` | reported |
| `INSTALL_PARSE_FAILED_*` | the cached file is deleted and the error reported. The next run downloads it again. If the file can't be deleted, reap says which file to delete |
| device offline, unauthorized, or none connected | the run stops before changing anything |
| resolver or download error | that app fails and the others carry on |
| a folder in reap's APK, core or signer cache (`var/cache/apks/`, `var/cache/cores/`, `var/cache/signers/`) can't be read or written | that app or core fails, and the others carry on. The exception is the device's own signer folder (`var/cache/signers/<serial>/`) when it exists but can't be written: the `adb pull` into it fails, and a failed pull stops the device, as a lost device does |
| a folder in reap's theme cache (`var/cache/themes/`) can't be read or written | the theme is a problem, and the app's other settings carry on |
| a folder in reap's pack cache (`var/cache/packs/`) can't be read or written | that device stops, because every app needs the pack |

## Safety rules

These are the details behind feature 10 in the [spec](../spec.md#10-safety):

- **No uninstalls or data wipes:** reap never runs `pm uninstall` or `pm clear`.
- **No downgrades:** it never installs a lower versionCode.
- **No deleting device files** except its own staging folder `/data/local/tmp/reap/`
  ([retroarch.md](retroarch.md#procedure), [obtainium.md](obtainium.md#how-it-is-sent)), the settings
  step's own `<file>.reap-tmp` copies ([writing.md](writing.md#safety)), and the files you tell it to move
  with `--move-files`, which it never moves over a file already there or out of a folder something else uses
  ([writing.md](writing.md#moving-files-when-a-folder-changes)).
- **Signer mismatch:** it blocks the app and never works around it.
- **Downloads:** HTTPS only, with browser headers ([pack.md](pack.md#http)).
- **No surprises:** every change appears in `plan` before `apply` makes it, and `apply` asks first
  unless given `--yes`.

## State and cache

```
var/
  cache/
    packs/<tag>/pack.json          pack files
    apks/<sha256>.apk              downloaded APKs
    apks/index.json                URL → sha256, ETag, Last-Modified
    cores/<abi>/<build>-<crc>.so   extracted, CRC-checked cores; only the latest version of each build is kept
    signers/<serial>/<package>-<versionCode>.json   signers of installed copies (signer check)
    themes/<app>/<theme>/          a theme downloaded from a frontend's own list, whole; kept until you remove it (writing.md)
    themes/<app>.part-…/           one on its way there, removed however the download ends
  devices/<serial>/state.json      what reap did to this device
  devices/<serial>/library.json    what your copy tool last had left to copy, and its speed (library.md)
  devices/<serial>/library.lock    held while a copy runs (library.md)
  devices/<serial>/originals/<package>/<path>   files as they were before reap first changed them, less their secrets (writing.md)
  tmp/<serial>/                    a settings file on its way to the device, while it's written (writing.md)
  sources/<host>/<owner>/<repo>    bare git caches for reap-scan, on a maintainer's computer only (scanning.md)
  sources/apks/<sha256>.apk        APKs reap-scan shaders downloaded, with index.json, URL → sha256 (scanning.md)
```

`state.json` holds:

- the pack's tag;
- for each app (keyed by package): its app key, versionCode, versionName, source URL, SHA-256 and
  install time. An extra APK records the key of the app it replaces or whose package it has, or else
  its file name;
- for each core: its build id, CRC and install time;
- RetroArch's `firstInstallTime`;
- the Obtainium import: the pack tag it sent, Obtainium's `firstInstallTime` then, and when it was
  sent; `arrived`, a hash of each entry in the form it arrived in; and `sent`, for each link, its entries' hashes and
  what Obtainium's list lacked of them, an entry's last check included ([obtainium.md](obtainium.md#reading-the-list-back));
- the settings step's six sections: `settings` (the instructions it listed), `places` (where it found
  each place), `presets` (the shader presets it wrote), `options` (the cores' options it wrote or found right), `kept` (the same for the keys it leaves once you change them on the device) and `themes` (the themes it copied); their fields are in
  [writing.md](writing.md#what-reap-records). No secret is in it ([writing.md](writing.md#secrets)).

For apps, the device is the source of truth; `state.json` records what reap did. Files are written
atomically (write a temporary file, then rename it). `var/` belongs to one computer and is never
committed.

A cache file reap can't read (`apks/index.json`, a signer record) counts as missing, and is written
again. A `state.json` reap can't read stops that device, with an error naming the file. A `state.json`
from before reap dropped `pack.variant` ([configuration.md](configuration.md#validation)) can still
hold a `variant` under the pack and the Obtainium import. reap reads it without complaint and leaves
it out of the next write.
