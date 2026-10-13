# Device Checks Implementation Plan

> **How to run this plan:** in the main session, task by task, with superpowers:executing-plans, so the user can answer questions and react as it goes. Not with subagents (the user's choice, 2026-10-12). Steps use checkbox (`- [ ]`) syntax for tracking.
>
> This plan is a hands-on procedure run against physical devices. There is no code and no TDD. Every
> task ends with a result written into the docs. A person has to be at the devices: several steps need
> taps, and some need eyes on the screen.
>
> **Steps that need eyes or taps:** say what to look for, wait for the person's "ready", run only that
> step, then ask what they saw. Don't flag it in passing and carry on: on 2026-10-12 that lost Task 2's
> screen observations.

**Goal:** Run the open checks in `docs/topics/devices.md` and write each result into the docs. Check 1 is read from one device of each target model. Checks 2–7 run once, on one test device, because they test Android and app behaviour rather than the model. Check 8 runs on the Thor.

**Architecture:** Each check uses `adb` from a computer, with the same commands reap will use. Results go into `docs/topics/devices.md` (a results table that says where and when each check ran). Model strings and part numbers go into `docs/topics/defaults.md`. Where a check fails, the doc it names changes, as that check's "if it fails" column says.

**Tech Stack:** Android platform-tools (`adb`), `bash`, `curl`, `python3`, `unzip`. The commands are written for bash, so if your login shell is fish, run them inside `bash`.

**Spec:** `docs/spec.md`, `docs/topics/devices.md` (the open checks), `docs/topics/retroarch.md`, `docs/topics/obtainium.md`, `docs/topics/install.md#grants`.

## Global Constraints

- Never uninstall an app, clear an app's data, or delete a device file other than under `/data/local/tmp/reap/`. This is the spec's Safety feature, and it applies to checks too.
- Record values exactly as the device prints them. Never write a value that wasn't read from the device.
- Every recorded result carries the date (`date +%F`) and the device's Android version (`ro.build.version.release`).
- `docs/spec.md` changes only if a check changes a feature. Otherwise only the topic docs change.
- Git: work on `main`; one workflow runs at a time, so no branches. Commit a task when its work is useful by itself. That is the user's standing rule (2026-10-12): "if the work unit actually is useful by itself then commit". Quote it when committing, and skip the commit step for a task that isn't useful alone.

## Review Focus

The ways this procedure most likely gives a wrong answer:

1. **A device that already has RetroArch or Obtainium with the user's own data.** The checks install over it. Same signer means an upgrade that keeps data; a different signer means `INSTALL_FAILED_UPDATE_INCOMPATIBLE`. Never "fix" that by uninstalling. Record it, and run that check on another device. Task 2 Step 1 records what was there before.
2. **Obtainium already holds entries.** Check 4 then measures the existing entries, not the import. Task 4 Step 2 records the app list Obtainium shows before the import.
3. **Check 5 run on Android 13 or earlier.** Update ownership doesn't exist before Android 14, so a pass there proves nothing. Task 5 Step 1 skips devices with SDK < 34 and records them as "n/a (SDK <34)".
4. **The ADB connection id used as the serial.** Under wireless debugging the connection id is `ip:port`. Task 1 records `ro.serialno` separately.
5. **The size test's own shell overflowing.** Generating a 140 KB argument on the computer can hit the computer's limit before the device's. Task 6 builds the argument inside a bash variable and passes it through Python's `subprocess`, which has no such limit.

---

### Task 1: Read the identity properties (check 1)

**Files:**
- Modify: `docs/topics/devices.md` (add a "Recorded properties" section under "How a device is identified")
- Modify: `plans/2026-10-12-impl-01-foundation.md` (Task 4's `profiles.yaml` and `defaults.yaml` blocks: the values the code reads)
- Modify: `docs/topics/defaults.md` (chipset families: the Thor's part number)

- [ ] **Step 1: List connected devices**

Run: `adb devices -l`
Expected: one line per device in state `device`. A device in state `unauthorized` needs its on-screen
"Allow USB debugging" prompt accepted; then run the command again. A device that isn't listed at all,
although the computer sees it on USB (on macOS, `ioreg -p IOUSB -l | grep 'USB Product Name'`), was missed
by the adb server: run `adb kill-server && adb start-server`, then list again. That happened with the
Pocket DMG on 2026-10-12.

- [ ] **Step 2: Read the properties from each device**

For each device id `$ID` from Step 1, run:

```bash
adb -s "$ID" shell 'for p in ro.serialno ro.product.manufacturer ro.product.model ro.product.device ro.soc.manufacturer ro.soc.model ro.board.platform ro.product.cpu.abilist ro.build.version.sdk ro.build.version.release ro.opengles.version; do echo "$p=$(getprop $p)"; done'
```

Expected: eleven `key=value` lines. `ro.soc.model` may be empty on Android 11 or earlier.

- [ ] **Step 3: Record the results in `docs/topics/devices.md`**

Add this section after the "How a device is identified" table, with one column per target model and the
values exactly as printed:

```markdown
### Recorded properties

Read with `getprop` on <date>, from one device of each target model. Values exactly as printed.

| property | Retroid Pocket 5 | Retroid Pocket Nova | AYANEO Pocket DMG | AYN Thor |
|---|---|---|---|---|
| ro.product.manufacturer | … | … | … | … |
| ro.product.model | … | … | … | … |
| ro.product.device | … | … | … | … |
| ro.soc.manufacturer | … | … | … | … |
| ro.soc.model | … | … | … | … |
| ro.board.platform | … | … | … | … |
| ro.product.cpu.abilist | … | … | … | … |
| ro.build.version.sdk | … | … | … | … |
| ro.build.version.release | … | … | … | … |
| ro.opengles.version | … | … | … | … |
```

The `…` cells are filled from Step 2's output. Don't leave any of them empty: write `(empty)` where
the device printed nothing.

Leave `ro.serialno` out of this table. It identifies your own unit, and nothing built-in uses it. Note
only that each device printed one, and keep the values in this run's task file under `tasks/`, which is
gitignored.

- [ ] **Step 4: Write the values the code reads into the built-in data**

The code reads model strings and part numbers from `src/reap/data/`, which impl-01 Task 4 creates from
its YAML blocks. Write them there, not into a doc:

- In impl-01 Task 4's `profiles.yaml` block, replace each `<… ro.product.model; impl-00 Task 1 writes it here>` with that model's recorded `ro.product.model`, exactly as printed.
- In impl-01 Task 4's `defaults.yaml` block, under `chipsets:`:
  - add the Thor's `ro.soc.model` to the family that matches its silicon, if it isn't listed; if no family fits, add a family;
  - if any recorded `ro.soc.model` differs from the part number listed for that model, correct it. The device's value wins.
- Make the same part-number changes in `docs/topics/defaults.md#chipset-families`, which describes that data, and replace "AYN Thor not yet confirmed" there with the Thor's part number.

- [ ] **Step 5: Handle an empty `ro.soc.model`**

If any device printed `(empty)` for `ro.soc.model`:
- In `docs/topics/configuration.md#chipset-families`, add: "When `ro.soc.model` is empty, the family is the one whose `board_platforms` contains `ro.board.platform`."
- In `docs/topics/defaults.md#chipset-families`, add a `board_platforms` column with that device's `ro.board.platform`.
- In `docs/topics/devices.md`, mark check 1 "passed with fallback".

Otherwise mark check 1 "passed".

---

### Task 2: Install RetroArch and stage a core (checks 2 and 3, and the RetroArch half of check 7)

**Files:**
- Modify: `docs/topics/devices.md` (the results for checks 2, 3 and 7)

- [ ] **Step 1: Record what's already installed**

Run: `adb -s "$ID" shell pm list packages --show-versioncode | grep -E 'retroarch|obtainium'`
Expected: zero or more `package:… versionCode:…` lines. Write them into the results so a later reader
knows whether the device was clean.

- [ ] **Step 2: Download the stable RetroArch and one small core**

```bash
mkdir -p /tmp/reap-checks && cd /tmp/reap-checks
curl -fLO https://buildbot.libretro.com/stable/1.22.2/android/RetroArch_aarch64.apk
curl -fLO https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/gambatte_libretro_android.so.zip
unzip -o gambatte_libretro_android.so.zip
curl -fsSL https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/.index-extended | grep ' gambatte_libretro_android.so.zip$'
python3 -c "import zlib;print(format(zlib.crc32(open('gambatte_libretro_android.so','rb').read())&0xffffffff,'08x'))"
```

Expected: the CRC that Python prints equals the second field of the index line, which confirms the CRC
is computed over the extracted `.so` (`docs/topics/retroarch.md#index-and-crc`).

- [ ] **Step 3: Install and grant**

```bash
adb -s "$ID" install -r RetroArch_aarch64.apk
adb -s "$ID" shell pm grant com.retroarch.aarch64 android.permission.READ_EXTERNAL_STORAGE
adb -s "$ID" shell pm grant com.retroarch.aarch64 android.permission.WRITE_EXTERNAL_STORAGE
adb -s "$ID" shell dumpsys package com.retroarch.aarch64 | grep -E 'targetSdk|EXTERNAL_STORAGE: granted'
```

Expected: `Success`, then `targetSdk=28`, then both permissions `granted=true`. The buildbot build uses
legacy storage, so it needs these two runtime permissions, not all-files access
(`docs/topics/install.md#storage-access`). On 2026-10-12, `appops set --uid … MANAGE_EXTERNAL_STORAGE`
exited 0 on the Nova but changed nothing, because this build never requests that permission.

- [ ] **Step 4: First launch (check 3)**

```bash
adb -s "$ID" shell monkey -p com.retroarch.aarch64 -c android.intent.category.LAUNCHER 1
sleep 3
adb -s "$ID" shell am force-stop com.retroarch.aarch64
```

Expected: RetroArch opens to its menu with **no** storage prompt. Watch the screen. A prompt
here means the grant didn't take effect, and check 7 fails for RetroArch.

- [ ] **Step 5: Stage and sideload from `/data/local/tmp/reap/` (check 2)**

```bash
adb -s "$ID" shell mkdir -p /data/local/tmp/reap
adb -s "$ID" push gambatte_libretro_android.so /data/local/tmp/reap/gambatte_libretro_android.so
T=$(adb -s "$ID" shell date +'%m-%d\ %H:%M:%S.000' | tr -d '\r')
adb -s "$ID" shell am start -n com.retroarch.aarch64/com.retroarch.browser.debug.CoreSideloadActivity --es LIBRETRO /data/local/tmp/reap/gambatte_libretro_android.so
sleep 2
adb -s "$ID" shell logcat -d -T "'$T'" -s sideload:D
```

Expected: two lines, `Copying /data/local/tmp/reap/gambatte_libretro_android.so to …/cores/gambatte_libretro_android.so`
and `Running RetroArch with core …/cores/gambatte_libretro_android.so`. The second line is the pass
signal. Also check the screen: RetroArch should start with the Gambatte core.

- [ ] **Step 6: Clean up**

```bash
adb -s "$ID" shell am force-stop com.retroarch.aarch64
adb -s "$ID" shell rm /data/local/tmp/reap/gambatte_libretro_android.so
```

- [ ] **Step 7: If Step 5 showed no "Running" line, try the fallbacks in order**

1. Stage in `/data/local/tmp` itself, which worked on the Nova in earlier work: run Step 5 with
   `/data/local/tmp/gambatte_libretro_android.so`.
2. Stage in RetroArch's own app folder: run Step 5 with
   `/sdcard/Android/data/com.retroarch.aarch64/files/gambatte_libretro_android.so`.

Record which path worked. If it wasn't the first, change the staging path in
`docs/topics/retroarch.md#procedure` and `docs/topics/install.md#safety-rules` to the one that worked. reap must only
ever delete inside that path.

- [ ] **Step 8: Record checks 2, 3 and 7 (RetroArch) in `docs/topics/devices.md`**

For each device record: check 2 passed, or passed with a named fallback; check 3 passed or failed;
check 7 (RetroArch) passed or failed. Include the date and Android version.

---

### Task 3: Install Obtainium and grant it (the Obtainium half of check 7)

**Files:**
- Modify: `docs/topics/devices.md` (the result for check 7)

- [ ] **Step 1: Download Obtainium's arm64 release and verify its checksum**

```bash
cd /tmp/reap-checks
TAG=$(curl -fsSL https://api.github.com/repos/ImranR98/Obtainium/releases/latest | python3 -c 'import json,sys;print(json.load(sys.stdin)["tag_name"])')
curl -fLO "https://github.com/ImranR98/Obtainium/releases/download/$TAG/app-arm64-v8a-release.apk"
curl -fLO "https://github.com/ImranR98/Obtainium/releases/download/$TAG/app-arm64-v8a-release.apk.sha256"
cat app-arm64-v8a-release.apk.sha256; shasum -a 256 app-arm64-v8a-release.apk
```

Expected: the published hash (the first field of the `.sha256` file) equals the computed one. Record
the exact format of the `.sha256` file (whether it holds just the hash, or the hash and a file name).
impl-04 parses it.

- [ ] **Step 2: Install and grant**

```bash
adb -s "$ID" install -r app-arm64-v8a-release.apk
adb -s "$ID" shell appops set dev.imranr.obtainium REQUEST_INSTALL_PACKAGES allow
adb -s "$ID" shell appops get dev.imranr.obtainium REQUEST_INSTALL_PACKAGES
```

Expected: `Success`, then `REQUEST_INSTALL_PACKAGES: allow`. The rest of check 7 for Obtainium (no
"install unknown apps" detour) is observed in Task 5.

---

### Task 4: Import through a deep link (check 4)

**Files:**
- Modify: `docs/topics/devices.md` (the result for check 4)

- [ ] **Step 1: Build the import payload**

This is the payload reap will send: the RetroArch entry with its id rewritten to the real package,
plus the pack's track-only entries.

```bash
cd /tmp/reap-checks
PACK=$(curl -fsSL https://api.github.com/repos/RJNY/Obtainium-Emulation-Pack/releases/latest | python3 -c 'import json,sys;r=json.load(sys.stdin);print([a["browser_download_url"] for a in r["assets"] if a["name"]=="obtainium-emulation-pack-"+r["tag_name"]+".json"][0])')
curl -fsSL "$PACK" -o pack.json
python3 - <<'EOF'
import json, urllib.parse
apps = json.load(open("pack.json"))["apps"]
sent = []
for app in apps:
    settings = json.loads(app["additionalSettings"])
    if app["id"] == "487343354":
        sent.append(dict(app, id="com.retroarch.aarch64"))
    elif settings.get("trackOnly"):
        sent.append(app)
uri = "obtainium://apps/" + urllib.parse.quote(json.dumps(sent, separators=(",", ":")), safe="")
open("import-uri.txt", "w").write(uri)
print(len(sent), "entries,", len(uri), "bytes")
EOF
```

Expected: `5 entries, … bytes`, where the size is well under 100,000.

- [ ] **Step 2: Record what Obtainium shows before the import**

Open Obtainium and write down the apps it already lists. "None" is the clean case.

- [ ] **Step 3: Cold-start import**

```bash
adb -s "$ID" shell am force-stop dev.imranr.obtainium
python3 -c "import subprocess,sys;u=open('/tmp/reap-checks/import-uri.txt').read();sys.exit(subprocess.run(['adb','-s',sys.argv[1],'shell','am','start','-a','android.intent.action.VIEW','-d',\"'\"+u+\"'\"]).returncode)" "$ID"
```

Expected: Obtainium opens and shows an "Import apps" dialog listing the raw JSON. Tap Import.

- [ ] **Step 4: Check the result**

In Obtainium's app list, confirm that:
- RetroArch shows as **installed**, with version 1.22.2;
- RetroArch shows **no** update available;
- the four track-only entries are listed.

Then pull down on Obtainium's app list to check for updates, and confirm that RetroArch shows no
update. Don't send `obtainium://refresh`: after an import that started Obtainium, it brought the import
dialog back on 2026-10-12. Obtainium may offer RetroArch's own build as an update, because its version
name is `1.22.2_GIT`. That's harmless (`docs/topics/obtainium.md#updates`).

- [ ] **Step 5: Record check 4**

- **Pass:** all three hold.
- **RetroArch shows as not installed:** the id rewrite doesn't work. Change
  `docs/topics/obtainium.md#what-reap-sends` to send entries unchanged, and say so in its "What reap can't
  verify" section.
- **RetroArch shows an update straight away:** reap's APK choice and Obtainium's differ for this entry.
  Record which APK Obtainium offers (in Obtainium, tap the app, then "Update"; it shows the file name).
  That becomes a resolver fix in impl-02.
- **No dialog on a cold start:** retry with Obtainium already running. If that works, change
  `docs/topics/obtainium.md#how-it-is-sent` to start Obtainium first, wait, and then send the link.

---

### Task 5: Obtainium and ADB updates together (check 5, and the Obtainium half of check 7)

**Files:**
- Modify: `docs/topics/devices.md` (the result for check 5, and the Obtainium half of check 7)

- [ ] **Step 1: Decide which steps apply**

Steps 2 and 3 run on every device. They observe whether Obtainium asks before updating an app adb
installed, which applies from Android 12, and the Obtainium half of check 7. Steps 4 and 5 test update
ownership, which arrived in Android 14. If the device's `ro.build.version.sdk` from Task 1 is below 34,
skip them and record that half of check 5 as "n/a (Android <14)". All four target models ran Android 13
(SDK 33) when Task 1 read them on 2026-10-12.

- [ ] **Step 2: Put an older build of a GitHub-sourced app on the device**

Use Azahar, a default app with a plain GitHub source. On
`https://github.com/azahar-emu/azahar/releases`, download the **second-newest** release's APK whose
name contains `vanilla` (the pack's `apkFilterRegEx` for Azahar), then:

```bash
adb -s "$ID" install -r ./<that older azahar apk>
```

Expected: `Success`.

- [ ] **Step 3: Let Obtainium update it**

Send Azahar's pack entry, with the same id rewrite as Task 4, to Obtainium through a deep link, and tap
Import. In Obtainium, tap "Update" on Azahar. Record:
- whether Android asked for confirmation before the update;
- whether the "install unknown apps" settings screen appeared. This is check 7 for Obtainium: it should
  **not** appear, because of the Task 3 grant.

- [ ] **Step 4: Install over it with ADB**

Download the **newest** Azahar `vanilla` APK, then:

```bash
adb -s "$ID" install -r ./<newest azahar apk>
```

Expected: `Success`. Even though it is the same version Obtainium just installed, `-r` allows
reinstalling it.

- [ ] **Step 5: Record check 5**

- **Pass:** Step 4 printed `Success` (on a device that ran it).
- **Fail** (Step 4 printed `INSTALL_FAILED_…` mentioning update ownership): add a row to
  `docs/topics/install.md#errors` mapping that code to "updated by Obtainium; update it there". Also add a
  sentence to `docs/topics/obtainium.md#updates`.

Record the Step 3 prompt result under check 5 as well. It confirms or corrects the "Expected" line in
`docs/topics/obtainium.md#updates`.

---

### Task 6: Deep-link size limit (check 6)

**Files:**
- Modify: `docs/topics/devices.md` (the result for check 6)

- [ ] **Step 1: Probe payload sizes with an intent that resolves to nothing**

The `reapsizetest` scheme matches no app, so no dialog opens. `am` still builds the intent and sends it
through binder, which is the path reap uses.

```bash
for N in 50000 100000 120000 130000 131000 140000 200000; do
  python3 - "$ID" "$N" <<'EOF'
import subprocess, sys
dev, n = sys.argv[1], int(sys.argv[2])
uri = "reapsizetest://x/" + "a" * n
r = subprocess.run(["adb", "-s", dev, "shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", "'" + uri + "'"], capture_output=True, text=True)
out = (r.stdout + r.stderr).replace("\n", " ")[:160]
print(n, "->", out)
EOF
done
```

Expected: small sizes print `Error: Activity not started, unable to resolve Intent …`, meaning the
argument arrived. Past the limit you'll see an error such as `Argument list too long`,
`TransactionTooLargeException`, or an adb protocol error.

- [ ] **Step 2: Record check 6**

Record the largest N that produced "unable to resolve Intent". If it is below 100,000 on any device,
change the threshold in `docs/topics/obtainium.md#how-it-is-sent` to 90% of the smallest recorded value.

---

### Task 7: WatermelonDS on the Thor (check 8)

**Files:**
- Modify: `docs/topics/devices.md` (the result for check 8)

- [ ] **Step 1: Install WatermelonDS**

On `https://github.com/SapphireRhodonite/WatermelonDS/releases/latest`, download the arm64 APK. If
there are several APKs, pick the one whose name contains `arm64`, which is what the pack's CPU filter
picks. Then:

```bash
adb -s "$ID" install -r ./<watermelonds apk>
```

- [ ] **Step 2: Launch a DS game you own**

Open WatermelonDS, add the folder that holds your DS ROMs (its own folder picker), and start a game.
Don't change any settings.

- [ ] **Step 3: Record check 8**

- **Pass:** the game shows on both Thor screens with no settings changed.
- **Fail:** note which setting makes it use both screens. That setting goes into the settings revision
  (record it in `docs/topics/devices.md` under check 8).

---

### Task 8: Close out

**Files:**
- Modify: `docs/topics/devices.md`
- Modify: `tasks/2026-10-12-spec-installation.md` (or the task file this run belongs to)

- [ ] **Step 1: Complete the results**

In `docs/topics/devices.md#results`, give each check its result, and the device, Android version and date
it ran on. Say why for any check that wasn't run.

- [ ] **Step 2: Re-read the changed docs end to end**

Read every doc changed by Tasks 1–7 in full. Confirm that no statement still contradicts a recorded
result: for example, a staging path, a threshold, or "not yet confirmed" wording left behind.

- [ ] **Step 3: Commit (only with authorization)**

With the user's quoted authorization:

```bash
git add docs/topics/devices.md docs/topics/defaults.md docs/topics/configuration.md docs/topics/retroarch.md docs/topics/install.md docs/topics/obtainium.md
git commit -m "docs: record device check results"
```

Without authorization, list the changed files and stop.
