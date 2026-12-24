# Folder check: a pick stays listed until it's made

**Status:** approved by the user, 2026-12-23, with `none` as the way to say no to a folder. The build
plan is `plans/2026-12-23-folder-check.md`. Built, and in `main` as `c49d6c4` (2026-12-23). It builds on system files
(`claude/system-files-design-9f558c`, read at `0b7891b`), so it starts once that has merged, and lands before the RP5 run.
It comes from concept 1 of `tasks/2026-12-22-old-project-survey.md`. The user chose "keep listing it" on 2026-12-22.

## What you'd see

```
$ reap plan
  pick   armsx2         pick /storage/emulated/0/ROMs/ps2 as armsx2's roms folder (it has ROMs/psx)
```

The line stays on every run until ARMSX2 holds `ROMs/ps2`. Then it goes, and `plan` can say "nothing to do". The words in
brackets appear only when the app holds another system's folder, or `ROMs` itself.

## What happens today

Run on the tests' simulated device with default settings, on the system-files branch:

| app | asked for | second plan, nothing picked | everything picked |
|---|---|---|---|
| ARMSX2, Dolphin, Flycast, hakuX, PPSSPP | its system's ROM folder | silent | silent |
| melonDS, WatermelonDS | `ROMs/nds`, and `Save Files` for saves | silent | silent |
| ES-DE | nothing: reap takes `ROMs`, ES-DE's own default, as already in place, though ES-DE's setup needs the pick. This change asks for it, as for the others | silent | silent |

So `plan` says the same thing whether you made the pick or not, though reap can tell: seven of these apps keep it in
Android's grant table, and Dolphin in a list in its own file. The RP5 run's goal is a second plan that says "nothing to do".
Today it could reach that with every pick missing.

## The change

1. **A pick reap can read back is listed until it's there.** System files brings the switch for this,
   `Instruction.repeats`, and uses it for ARMSX2's BIOS. Every pick kept in the grant table or in a readable key gets it.
2. **A wrong folder is named,** when the app holds `ROMs` itself or the folder of a system it isn't asked for
   (`data/folders.json`). Any other folder is taken as one you added yourself.
3. **You can say no.** See the decision below.

By-hand settings, private preferences and first-run choices stay listed once: reap can't see those.

If reap is wrong about where an app keeps its pick, you'll see a pick you've made still listed. That shows the mistake, where
today's silence hides it.

## Decided: how you say no to a folder

melonDS and WatermelonDS keep saves beside the game unless told otherwise. reap's built-in `folders.saves: Save Files` asks you
to change that, and config has no way to say "leave it". Listed once, that didn't matter. Listed until done, it would never
go away.

| | what it means | for | against |
|---|---|---|---|
| **A. `none`** (the user's choice, 2026-12-22) | `folders.saves: none`, for one app or all: the folder stays where the app keeps it. The same for `states` and `roms`. Hotkeys already take `none` | config and device can agree on every folder | the largest part of this change: validation, and RetroArch's folder keys have to respect it |
| B. ROM folders only | saves picks stay listed once | small | a missed saves pick stays silent: you'd think your saves are in `Save Files` when they aren't |
| C. No way out | every pick repeats until made | smallest | nags about saves you never asked to move |

With `none`, a key reap wrote earlier stays as it is: reap doesn't move the folder back.

## Approaches to listing it

- **Keep it in the list** (chosen): `plan` isn't "nothing to do" while a pick is missing.
- **A note beside "nothing to do":** turned down on 2026-12-22.
- **Remember the pick was seen, and warn if it goes:** more state for the same answer, since the device is read on every run.

## What changes where

| file | change |
|---|---|
| `settings/places.py` | a picker move whose `kept` is `grant` or `key` sets `repeats` |
| `settings/moving.py` | works out the folder to name; leaves out a folder set to `none` |
| `settings/system_files.py` | nothing: a DS or DSi BIOS folder you filled is a pick too, so it also stays listed until picked |
| `settings/wanted.py`, `step.py` | the words in brackets are a field of their own, printed after the text. The text stays as recorded, because `--move-files` compares it |
| `data/settings.json`, `appdata/settings.py`, `config/validate.py` | `folders.roms`, `saves` and `states` take `none` |
| docs | `spec.md` features 12 and 14; `settings.md` "Folders"; `writing.md` "Moving a place" and "What reap records"; `devices.md` checks 21 and 41, which say a pick is listed once |

**Tests,** each for a fault it would catch: a missed or wrong pick goes silent on the second plan; a pick that's made is still
listed; the brackets break the comparison `--move-files` makes; `none` still asks, or still writes RetroArch's key.

## Enforced, or convention

| | |
|---|---|
| a pick reap can read is listed until it's there | **enforced** by the code |
| the grant table shows each app's pick | **a device check**: 15 passed for four apps on the Thor; 21, 36 and 41 are open for the RP5 |
| picking `ROMs` isn't enough | **ES-DE's guide says so**; checks 28 and 40 decide it. If they pass with `ROMs`, it counts as made |

## Not in this

The line for each reason a step is yours to do, and anything about by-hand settings.
