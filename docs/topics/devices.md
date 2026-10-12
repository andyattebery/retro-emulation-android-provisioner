# Devices

## Target devices

reap's built-in profiles target the four devices below. They become **verified** once the
[open checks](#open-checks) have passed on them. As of revision 1, none of the checks has been run.

| device | chipset family | SoC part number | notes |
|---|---|---|---|
| Retroid Pocket 5 | snapdragon_865 | SM8250 | |
| Retroid Pocket Nova | snapdragon_8_gen_2 | QCS8550 | the IoT part of the 8 Gen 2 |
| AYANEO Pocket DMG | snapdragon_8_gen_2 | SG8275 | sold as Snapdragon G3x Gen 2 |
| AYN Thor | not yet confirmed (check 1) | not yet confirmed (check 1) | two screens: uses the `dual-screen` pack variant, and runs DS on WatermelonDS ([defaults.md](defaults.md#device-profiles)) |

The part numbers come from earlier work on these devices. Check 1 reads them again from each device.

## Other devices

- Any Android device with ADB works with the built-in defaults.
- A device with no model profile gets no model-specific settings.
- A device whose SoC isn't in the chipset table has no family, and no chipset tier applies to it.
  `reap devices` shows it as "no family".

To add a device:

1. Run `reap devices` to see its model, SoC part number and serial ([cli.md](cli.md)).
2. Put its settings in a `devices:` entry ([configuration.md](configuration.md#matching-a-device)),
   or contribute a built-in model profile.
3. If its SoC part number is missing, add it to a chipset family.

## How a device is identified

| property | used for |
|---|---|
| `ro.serialno` | the device's identity: matching `serial` and naming its state folder. The ADB connection id isn't used, because it changes under wireless debugging |
| `ro.product.manufacturer`, `ro.product.model`, `ro.product.device` | matching model profiles and model entries |
| `ro.soc.model` | finding the chipset family. This property exists on Android 12 and later |
| `ro.product.cpu.abilist` | choosing the APK ([pack.md](pack.md#choosing-one-apk)) and the ABI check ([install.md](install.md#outcomes)) |
| `ro.build.version.sdk` | the `minSdkVersion` check |
| `ro.opengles.version` | choosing the core build ([retroarch.md](retroarch.md#build-choice)) |

## Open checks

These are facts reap depends on but that haven't been confirmed on the target devices yet. Each is
listed with how to check it and what changes if it fails. Running them is the first implementation
plan.

| # | check | how | if it fails |
|---|---|---|---|
| 1 | Identity properties | Read every property in the table above from each device, plus `ro.board.platform`. Record the model strings in [defaults.md](defaults.md#device-profiles), confirm the part numbers, and record the Thor's part number and each device's Android version. | If `ro.soc.model` is empty on any device, chipset families gain a `board_platforms` fallback list. |
| 2 | RetroArch can read a staged core | Sideload one core from `/data/local/tmp/reap/` and look for the success line ([retroarch.md](retroarch.md#procedure)). | First try `/data/local/tmp` itself, which worked on the Nova in earlier work. If that fails too, stage cores in RetroArch's own `Android/data/<pkg>/files/` folder. |
| 3 | RetroArch's first launch creates its cores folder | After the one launch and force-stop, the first sideload succeeds. | Lengthen the wait. If that's not enough, the first launch becomes a manual step that reap asks you to do. |
| 4 | The Obtainium import works as designed | Cold-start the import. Check that the dialog appears; that after Import every app reap installed shows as installed with its version, RetroArch included; and that none shows an update straight away. | Apps showing as not installed means rewriting the id doesn't work: send the entries unchanged and document that. An update showing straight away means reap chose a different APK from Obtainium: fix the resolver ([pack.md](pack.md#resolving-an-entry-to-one-apk)). |
| 5 | reap and Obtainium updates live together (Android 14+) | Let Obtainium update one app, then `adb install -r` a newer build. Also note whether Obtainium asks before each update of an app ADB installed. | If `adb install -r` is refused after an Obtainium update, reap reports "updated by Obtainium; update it there" for that app. |
| 6 | Deep-link size | Send larger and larger deep links with `am start`, using a scheme no app handles so that no dialog opens. Record the largest each device accepts. | If any device's limit is below 100,000 bytes, lower the split threshold ([obtainium.md](obtainium.md#how-it-is-sent)). |
| 7 | The grants take effect | `appops get` shows `allow`. RetroArch starts without the all-files prompt, and Obtainium installs without the unknown-sources prompt. | That grant becomes a documented manual step. |
| 8 | WatermelonDS uses both Thor screens | Launch a DS game on the Thor. | If it needs a setting changed, that setting goes into the settings revision. |
