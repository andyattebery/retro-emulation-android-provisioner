# By-hand list and raw keys: design view

**Status:** waiting on the user's three decisions (marked **Yours**). Nothing is built. Plan to follow:
`plans/2026-12-25-by-hand-list-and-raw-keys.md`.

## 1. Seeing your steps again

### What happens today
The first `apply` lists each step reap can't do or check, then records it as told. No later `plan` shows it. On a fake
handheld with WatermelonDS, the first plan has 9 lines for you and the second has 2. If someone else ran that `apply`, you
never see the other 7.

### What you'd type and see (option A)

```
$ reap by-hand
NOVA0001 (Retroid Retroid Pocket Nova): 9 steps for you

watermelonds
  to do   pick /storage/emulated/0/ROMs/nds as watermelonds's roms folder
  check   hotkeys.menu: Settings > Input > Key mapping: Pause = select + west
  check   hotkeys.save_state: Settings > Input > Key mapping: Quick Save = select + r1
  ...
obtainium
  check   tap Continue in its Import apps dialog (pack v9.0.0, sent 2026-12-24)

to do: reap sees it isn't done. check: reap can't see it; the app should say this.
north, east, south and west are the four face buttons by where they sit.
```

It changes nothing on the handheld and records nothing. The text is plain, so `reap by-hand > steps.txt` is what you hand to
the person holding it.

**Yours 1: how you ask.**

| | for | against |
|---|---|---|
| **A. `reap by-hand`, and `plan` ends with a reminder** (recommended) | the list is only steps, for the person who does them; the reminder means nobody has to know the command | one more command. As slow as `plan`, since it works out the same things |
| B. `reap plan --by-hand` | no new command | the steps sit among installs and key changes; you have to know the flag |
| C. `plan` always lists them all | nothing to learn | `plan` never says "nothing to do" again on a device with such an app, so a real change is easy to miss |

The reminder, in `plan` and after `apply`: `note  7 steps for you were listed before, and reap can't see whether they're done:
reap by-hand lists them`.

**Yours 2: ticking off.** reap can't see these settings, so "done" can only be your word for it.

| | for | against |
|---|---|---|
| **A. No ticking** (recommended) | the list says what the app should show, so it's right whoever did the step, and after someone changes it back | in the middle of 24 steps, it doesn't say where you stopped |
| B. `reap by-hand --done watermelonds` | shows what is left | the word of whoever sits at the computer, not at the handheld; wrong from the moment someone changes the setting |

### Awkward cases
- **A pick you've made** isn't listed: reap can read it. One you haven't is `to do`.
- **An app that must be opened once** before reap can write its files is a step for you: `to do   open flycast once, press any
  button on the pad and leave it, then run reap apply`.
- **Before the first `apply`,** the list has the steps of the apps still to be installed, and starts with `reap apply has
  changes of its own to make first`.
- **A value the app starts with** isn't listed, as today, unless an earlier line asked for something else.
- **A setting you change** changes its line; there is no old line beside it.
- **Reinstalled app:** its steps are all listed, as in `plan`.
- **A missing BIOS** stays a warning in `plan`: it's a file to supply, not a step on the handheld.

## 2. An app's own keys

### What you'd type and see

```yaml
apps:
  retroarch: {raw: {retroarch.cfg: {quit_press_twice: false, video_smooth: true}}}
  armsx2:    {raw: {ARMSX2.xml: {config.global: {displayBilinear: 0}}}}
```

```
$ reap plan
  set      retroarch   retroarch.cfg   quit_press_twice   'true' -> 'false'   (apps.retroarch.raw)
  set      retroarch   retroarch.cfg   video_smooth       'false' -> 'true'   (apps.retroarch.raw, over display.filter)
  by hand  armsx2      raw ARMSX2.xml config.global/displayBilinear: <its screen in the app>: <its name there> = <the choice's name>
```

`apply` writes it, reads it back and keeps the original, as for a setting.

### Which apps
| the app's file | apps | what `plan` does |
|---|---|---|
| adb can write it | RetroArch, ES-DE, PPSSPP, Dolphin, Flycast | lists it old to new |
| private, and the scan has the key's name in the app | ARMSX2 (171 of 385 keys), hakuX (15 of 35), melonDS (50 of 60), WatermelonDS (98 of 151) | a step for you, also in `reap by-hand` |
| private, and the scan has no name for it | the rest of those four | a note on every run: `reap can't write it, and doesn't know where the app shows it` |
| no stored scan | DuckStation, NetherSX2 | refused as the config loads, as today |

### Rules
- **A raw key beats a setting that writes the same key** (already in `settings.md`), and `plan` names both. When it beats a
  setting you set yourself, a note says so on every run, since your setting then does nothing.
- **A setting of yours for one core or system still wins there,** because it's more specific than the app's raw key. A built-in
  one doesn't: without that rule, reap's own defaults would put the key back, core by core.
- **A key a core's own file already holds, that no setting of reap's writes,** is left there with a note: RetroArch reads that
  file over yours. `raw` has no per-core form, so rewriting it would lose a choice you couldn't write down.
- **Three kinds of key are refused as the config loads,** each pointing at the right way: one that moves a folder reap has a
  setting for (`savefile_directory`: use `folders.saves`, which also makes the folder and warns about the files left behind); the
  shader switch (`video_shader_enable`: use `display.shader`); and a folder only Android's picker can grant (Dolphin's `ISOPath0`).
- **Spelling:** `true`/`false` for a yes/no key whatever the app writes; a choice by the app's own value, as the scan lists it;
  numbers as numbers. reap writes the app's form.
- **Compared by meaning:** `0.75` and `0.750000` are the same, so an app that saves its file again doesn't make `plan` list it.
- **A key the scan doesn't have** stops the config from loading, with the closest name, as today. The same goes for a key a new
  release of the app took away, once its scan is accepted.
- **Taking a raw key out of the config** leaves the app as it is, unless a setting writes that key.
- **A password** is written, and shows as `(secret)` everywhere, also in the step for you.

**Yours 3: the private keys.** `settings.md` already says "by hand". The other way is a note alone, which keeps the by-hand list
to reap's own settings.

| | for | against |
|---|---|---|
| **A. A step for you** (recommended) | what you wrote in the config reaches the handheld one way or the other, and shows in `reap by-hand` | more lines there |
| B. A note: `armsx2: reap can't write this key` | shortest | you have to find the setting in the app yourself, though reap often knows where it is |

## Not in this
`raw` for one core or one system; core options; reading a value back from the device into the config.
