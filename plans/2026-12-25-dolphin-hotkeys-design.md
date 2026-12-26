# Dolphin's hotkeys, written by reap: design view

**Status:** approved by the user on cards on 2026-12-25, with A for both decisions, and built the same day. Open check 66 in
`docs/topics/devices.md` is what a device still has to show.

## What changes for you
Today `plan` lists four lines for you to do in Dolphin. After this it writes them, on a fresh install and on one that is set up:

```
  set   dolphin   Hotkeys.ini   Hotkeys/Device                                         (absent) -> 'Android/1/Xbox Wireless Controller'
  set   dolphin   Hotkeys.ini   Hotkeys/General/Emulation Menu                         (absent) -> '@(`Select`+`Button X`)'
  set   dolphin   Hotkeys.ini   Hotkeys/Save State/Save to Selected Slot               (absent) -> '@(`Select`+`Button R1`)'
  set   dolphin   Hotkeys.ini   Hotkeys/Load State/Load from Selected Slot             (absent) -> '@(`Select`+`Button L1`)'
  set   dolphin   Hotkeys.ini   Hotkeys/Emulation Speed/Disable Emulation Speed Limit  (absent) -> '@(`Select`+`Axis 18+`)'
```

(An RP5 in the `xbox` arrangement.) The next `plan` lists none of them.

## What Dolphin does (2612, `66e4618`)
- **A chord** is `@(first+second)`: the first is held, the second fires it (`ExpressionParser.cpp:1049`, `:565`). While the first is
  held, Dolphin keeps the second from the game, so Select+R1 doesn't also press the GameCube's Z.
- **With no `Hotkeys.ini`** it starts with no hotkeys. It reads one that holds only some keys, and takes its defaults for the rest
  (`InputConfig.cpp`, `LoadConfig`; `ControlGroup.cpp:58`).
- **It makes the file** when you change a setting or leave its settings (`Settings.kt:52`). The scanner checks that this saves the
  hotkeys and that `HotkeyManager.cpp` doesn't; it doesn't sweep for another caller. Were there one, the file would be there
  already, and reap would write into it.
- **It saves** by writing `Hotkeys.ini.xxx` and renaming that over the old file (`IniFile.cpp`, `Save`). So a file adb made doesn't
  stop it: the file RetroArch couldn't save over (check 13) was one it opens and writes in place.

## The pieces

| # | piece | where |
|---|---|---|
| 1 | the encoder writes a chord: `` @(`Select`+`Button X`) `` | `settings/encoders.py` |
| 2 | the pad's name goes in every file that needs it (decision 1) | `appdata/mapping.py`, `settings/wanted.py` |
| 3 | reap makes `Hotkeys.ini` (decision 2) | `appdata/scan.py`, Dolphin's scanner, `settings/files.py`, `settings/step.py` |
| 4 | `unbound: ""`, and four `file` routes in place of the by-hand ones | `data/apps/dolphin.yaml` |

A trigger in a chord is written as its axis, as the GameCube's own trigger bind is: Dolphin keeps back only the input a chord names,
so with the trigger's key there, Select+R2 would also press the GameCube's R.

## Decision 1: where the mapping says which files need the pad's name
**Recommended, A: one block for the app, in place of `binds.device`.**

```yaml
pad:                                   # Dolphin takes a button in these files only with the pad's name in them
  written_as: "Android/1/{name}"
  keys: {GCPadNew.ini: [GCPad1, Device], Hotkeys.ini: [Hotkeys, Device]}
```

The rule is then one rule for any app: a button reap writes in a file listed there takes the pad's name with it, and where reap
doesn't know the name, no button in that file is written, with one note for the file. The encoder `device_name`, the only one
`binds.device` could name, goes.

| | for | against |
|---|---|---|
| **A. a `pad` block** | the name's form is said once; a third file is one more entry | moves a field that works today: Dolphin's mapping, its schema and its tests change |
| B. keep `binds.device`, add a second one for the hotkeys | nothing that works moves | two copies of the form, and two places in the code that keep the same rule |
| C. a `device` on each hotkey's line | no new block | four copies in Dolphin's mapping |

## Decision 2: how reap knows it may make the file
**Recommended, A: a fact in the stored scan.** The place `Hotkeys.ini` gets `made: on_save`: the app's first run doesn't make this file,
the app does without it, and its saves replace it. Dolphin's scanner states it only while the source still does all three, so a
release that changes one stops the scan. reap then makes such a file as it makes a core's override, with one difference: only in a
folder the app has made. On a fresh install `apply` opens Dolphin once, waits for the folder `Config`, closes it, then writes. If reap
made `Config` itself it would be adb's, and Dolphin couldn't save its settings there.

| | for | against |
|---|---|---|
| **A. a fact its scanner checks** | checked again at every release; the next app like it needs no code | a field in the scan's schema; Dolphin is accepted again |
| B. a line in the mapping, `makes: [Hotkeys.ini]` | no scanner work | typed by hand, and nothing notices when a release makes it wrong |
| C. ask you to open Dolphin's settings once, then run again | no new code in the step | a by-hand step and a second run on every fresh install |

## Settled without asking
- **A file with no hotkey to hold isn't made:** the pad's name is written only beside a button that is bound.
- **Hotkeys you set yourself in Dolphin** are replaced for these four actions, as with every file route; the others stay. The original
  is kept on the computer.
- **No format number changes.** `docs/` and the backlog line follow in the same work.

## Not shown until a device shows it
That Dolphin reads a `Hotkeys.ini` adb made, in its own `Android/data` folder. RetroArch read such a file on the Nova. The one device
check covers it: on a fresh install, Select+X opens Dolphin's menu in a game, and Select alone doesn't.

## Size
Small: four pieces, one plan, on this branch.
