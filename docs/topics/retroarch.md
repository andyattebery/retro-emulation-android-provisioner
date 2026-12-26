# RetroArch

This doc covers installing **cores**. RetroArch's settings are declared and written like every app's
([settings.md](settings.md), [writing.md](writing.md)), a core's and a system's into its per-core and
per-folder override files ([writing.md](writing.md#retroarchs-per-core-and-per-system-files)), named by each
core's `library_name` ([scanning.md](scanning.md#cores)). Each core's own options ([settings.md](settings.md#a-cores-options)) go into
its options files ([writing.md](writing.md#retroarchs-core-options-files)). A shader is a look from the pack inside RetroArch's own APK
([settings.md](settings.md#shaders)), written as a preset for a system, a core or the whole app
([writing.md](writing.md#retroarchs-shader-presets)); RetroArch unpacks that pack into its private storage on its first
start, and records the build it unpacked in `retroarch.cfg`.

## Which RetroArch

RetroArch comes from the pack entry "RetroArch (AArch64)", which is the libretro buildbot's stable
`RetroArch_aarch64.apk`. Its package is `com.retroarch.aarch64`; see [defaults.md](defaults.md#apps)
for where that comes from. As of 2026-10-12 the latest stable release is 1.22.2, tagged 2025-11-20.

This build targets SDK 28 and requests legacy storage (`requestLegacyExternalStorage`). With its two
storage permissions ([install.md](install.md#grants)) it can read and write any folder by path. The
Play Store build has to target a current SDK, so it can't. That is why reap installs this build and
never the Play Store one ([install.md](install.md#storage-access)). Read on the Nova on 2026-10-12:
`targetSdk=28`; requested permissions `READ_EXTERNAL_STORAGE` and `WRITE_EXTERNAL_STORAGE` only, with
no `MANAGE_EXTERNAL_STORAGE`.

## Which cores

reap installs the core of every enabled system whose emulator is `retroarch`
([defaults.md](defaults.md#cores)).

## Source

- Cores come from `https://buildbot.libretro.com/nightly/android/latest/<abi>/`. This is where
  RetroArch's own Core Downloader gets them on Android, for every ABI, even in stable releases. In
  RetroArch's `config.def.h`, `DEFAULT_BUILDBOT_SERVER_URL` is the `nightly/android/latest/<abi>/` URL
  for each Android ABI.
- RetroArch's default spells that URL with `http://`. reap uses `https://`, which the buildbot serves.
- `<abi>` is the installed RetroArch's `primaryCpuAbi`, from `dumpsys package`. When RetroArch is being
  installed in the same run, it is instead the first of the device's ABIs that the RetroArch APK
  includes. Either way it is `arm64-v8a` for the pack's RetroArch.
- Each core is a file named `<build>_libretro_android.so.zip` with exactly one `.so` inside.

## Index and CRC

- **The index:** `.index-extended`, in the same folder, has one line per core: `<date> <crc32> <file>`,
  for example `2026-10-12 052910a4 mednafen_psx_hw_libretro_android.so.zip`. The date is the day the core was built, which
  only `reap-scan` uses ([scanning.md](scanning.md#the-check-against-the-built-core)).
- **What the CRC covers:** the CRC32 is of the **extracted `.so`**, not the zip. That matches how
  RetroArch's own updater checks a core (`tasks/task_core_updater.c`, the CRC32 of a core file). If
  you checked the zip instead, every core would always look out of date.
- **No caching:** the index is fetched fresh on every run. A stale index would report core changes
  wrongly while looking authoritative.
- **An unreadable index:** if the index can't be fetched, or lists no core, the cores step fails with
  "could not read the core index for <abi>" and installs no core; the other steps carry on. Only lines
  whose CRC is 8 hex digits count, so an error page served in place of the index reads as unreadable,
  not as every core missing.
- **Checking a download:** after downloading, reap extracts the zip and requires exactly one `.so`. The
  `.so`'s CRC32 must equal the index's. If it doesn't, reap discards the download, caches nothing for
  that core, and that core fails.

## Build choice

- `cores.<core>.builds` lists the builds in order of preference.
- reap takes the first build that is in the index and whose `min_gles` is at most the device's GLES
  major version: `ro.opengles.version >> 16`, so 196610 means GLES 3.2, major 3.
- `mupen64plus_next` has no plain Android build, only `mupen64plus_next_gles3` and
  `mupen64plus_next_gles2` (buildbot listing, 2026-10-12).
- If no build qualifies, that core fails with "no Android build".

## Procedure

1. **Grant the two storage permissions** ([install.md](install.md#grants)), so that RetroArch's first
   launch has storage access without a prompt.
2. **Launch RetroArch once,** wait about 3 seconds, then force-stop it. *Why:* the sideload copies into
   RetroArch's cores folder and refuses if that folder doesn't exist yet. It reports that only on the
   device's screen, so step 3 would otherwise fail without a trace.
3. **For each core to install:**
   1. `adb push` the `.so` to `/data/local/tmp/reap/<build>_libretro_android.so`. Keep that file name:
      the activity names the installed core after the staged file.
   2. Note the device's current time, then run
      `adb shell am start -n <pkg>/com.retroarch.browser.debug.CoreSideloadActivity --es LIBRETRO /data/local/tmp/reap/<file>`.
   3. Read logcat from that time for the tag `sideload` (`logcat -d -T '<time>' -s sideload`). Poll
      until `Running RetroArch with core <destination>` appears. reap gives up when no copy has started
      within 4 s, or one that has started isn't finished within 60 s: a 6 MB core took about 100 ms on
      the Nova, and `fbneo` (81 MB) and `mame2003_plus` (45 MB) each took more than 4 s on the RP5.
   4. Force-stop RetroArch, because the activity starts RetroArch with the new core once it has copied it.
   5. Delete the staged file.
   6. Record the core's build and CRC in state ([install.md](install.md#state-and-cache)).

Because steps 2 and 3 force-stop RetroArch, which closes a game left open in it and loses anything
unsaved, `plan` warns before apply whenever a core will be installed or updated.

reap reads logcat from a timestamp instead of clearing it, so other apps' logs are kept.

RetroArch reads the staged file from `/data/local/tmp/reap/`. Check 2 passed on the Nova on 2026-10-12
([devices.md](devices.md#results)).

## What `CoreSideloadActivity` does

Facts from RetroArch's source:

- **It is exported:** the 1.22.2 manifest (`pkg/android/phoenix/AndroidManifest.xml`) declares
  `com.retroarch.browser.debug.CoreSideloadActivity` with `exported="true"`, and master does too. Its
  class comment reads: "This activity allows developers to sideload and run a core from their PC
  through adb".
- **It copies the core into place**
  (`pkg/android/phoenix/src/com/retroarch/browser/debug/CoreSideloadActivity.java`):
  - it requires the extra `LIBRETRO` (the path to a core); `ROM` is optional;
  - it copies the file, keeping its name, into the `libretro_path` preference, or `<dataDir>/cores/`
    when that isn't set.
- **It logs two lines**, both under the tag `sideload`:
  - `Copying <src> to <dst>` before it starts;
  - `Running RetroArch with core <dst>` **only after a successful copy**.
- **Errors appear on screen only:** "Input file doesn't exist", "Destination directory doesn't
  exist", and copy errors never reach the `sideload` tag. The second log line is therefore the only
  success signal.
- **It then starts RetroArch** (`RetroActivityFuture`) with the new core.

## The record

- reap can't list RetroArch's cores, because they are in private storage. Its record on the computer
  is therefore the source of truth for which cores are installed.
- A core is installed or reinstalled when:
  - it isn't in the record;
  - the record's build differs from the chosen build ([Build choice](#build-choice)), or its CRC from
    the index's, and `updates.cores` is on;
  - `--reinstall-cores` is given ([cli.md](cli.md)).
- With `updates.cores` off, `plan` lists a core whose build or CRC changed as "update available",
  with the reason "updates.cores is off", and `apply` doesn't install it. With `--reinstall-cores`, it
  gets the current build, the only one the buildbot serves, and `plan` says so.
- The whole record is dropped when RetroArch's `firstInstallTime` changes. That means RetroArch was
  reinstalled, and its data went with it. `plan` gives that as the reason for each core the record
  held, unless `--reinstall-cores` is given.
- reap can't detect the case where someone clears RetroArch's data in Android's settings, because
  `firstInstallTime` stays the same. Nor can it detect a reinstall on a device whose `dumpsys` shows
  no `firstInstallTime`, because reap then reads the same empty value before and after. Use
  `--reinstall-cores` after either.
- If you update cores with RetroArch's own updater, they come from the same buildbot. reap's record
  then shows an older CRC, so reap re-sideloads the same file. That is harmless.

## Why not another route

- **Private storage:** RetroArch's cores folder is private, and ADB can't write to it without root.
- **Shared storage:** it is mounted `noexec`, so a core can't load from there.
- **`RetroDocumentsProvider`:** it exposes RetroArch's files, but requires `MANAGE_DOCUMENTS`, a
  signature permission that ADB doesn't hold.
- **`InstalledCoresReceiver`** (`com.retroarch.QUERY_INSTALLED_CORES`): it was added to master on
  2026-03-29 and isn't in 1.22.2. It also replies with a separate broadcast, which
  `adb shell am broadcast` can't receive.
- **Driving RetroArch's Online Updater menus remotely:** it would break across RetroArch versions and
  menu drivers.

## Note for the settings revisions

Every sideload starts RetroArch. RetroArch rewrites `retroarch.cfg` when it exits normally, because
`config_save_on_exit` is on by default. So configuration must be written **after** cores are
installed, and RetroArch must not run between reap's write and the end of the run. The settings step
closes it, which ends with a force-stop, before reading and writing, and leaves it closed
([writing.md](writing.md#closing-an-app)).
