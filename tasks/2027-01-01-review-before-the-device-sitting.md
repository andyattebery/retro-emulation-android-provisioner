# Review of everything merged since the deadline review (`ef75962..361165f` on `main`)

## Status: Done
Started: 2027-01-01 17:13 CST · Updated: 2027-01-01 18:58 CST
Read by twelve independent readers and this thread; no code, data or doc changed. Nothing found writes a wrong value on a
Nova with an empty config. Two lines of that first plan can't be followed as written, one test fails on Python 3.14, 24
things do the wrong thing for some real input, 32 rows of doc sentences are untrue or contradict each other, and 49 of 238
planted faults went unnoticed. "For the user" at the end has the short form.

## Goal
Review everything merged into `main` after `ef75962`, independently of the threads that built it, and say what is wrong
before the first run on a real handheld. Review only: this branch (`claude/review-since-dec-25-69c514`) adds this file and
backlog lines. The reviewer is a thread that built and merged none of it.

## Decisions
- One Opus reader per area (twelve), each given the area's files, its design section and its plan, and the user's review
  rule; never a conclusion of this thread's. Why: about 30,000 added lines can't be read slowly in one context.
- The seams stayed here, since a piece's reader can't see them: the settings step, config validation, the order of `apply`,
  the records in `state.json`, the merge settlements and the last fix commits that had no second review.
- A reader's finding is a claim until checked here. Each finding says how: **ran here** (a command or scratch test of this
  thread's, or the reader's probe run again by this thread), **read here** (the cited lines read by this thread), or
  **reader's run** (the reader ran it; this thread read its report).
- Scratch copies only, under the session's scratchpad, made with `git archive main`. No device, no network, no real secret.
- What is already a backlog line or an open device check is said so and gets no second line.
- An option taken out of the config and put back is left, where no `apply` with work ran in between: reproduced here, then
  found documented (`docs/topics/writing.md:1641-1642`, "the next `apply` with anything to do"). Not a finding.

- 2027-01-01 18:58 CST, the user, on a card asking which findings to fix before testing on the Nova, picked three of four: "WatermelonDS lines
  (Recommended), Obtainium import loop, Options held to the plan". That is A1 and A2, B1, and B2 (with B3, the same guard after
  the close). Not picked: "None: test first". This thread builds none of them; the orchestration session was told.

## Progress
- 2027-01-01 17:13 CST: read `CLAUDE.md`, `docs/spec.md`, `docs/architecture.md`, the last review; listed the notes folder.
- 2027-01-01 17:16 CST: the case set counted from `git` and `src/reap/data` by script.
- 2027-01-01 17:18 CST: twelve Opus readers started, one per area, each in its own scratch copy of `361165f`.
- 2027-01-01 ~17:19 to 17:24 CST: read here, whole: `src/reap/settings/step.py`, `state.py`, `pipeline.py`,
  `settings/on_record.py`, `settings/files.py`, `config/validate.py`, `config/resolve.py`, `config/merge.py`,
  `config/card.py`, `config/paths.py`, `secrets.py`, `config/secrets.py`, `device/staged.py`, `settings/kept.py`,
  `settings/theme.py`, `settings/theme_copy.py`; every conflict a merge settled by hand (`git show --remerge-diff` of the 14
  merges that had one); the last fix commits `7a93f6b`, `92aa361`, `911e296`, `e28a507`; the orchestration record from
  2026-12-31 22:07 CST on; the open checks of `docs/topics/devices.md`.
- 2027-01-01 ~17:22 CST: baseline in the scratch copy: 4363 passed, 1 skipped on Python 3.11 and on 3.13; 1 failed, 4362
  passed, 1 skipped on 3.14.
- 2027-01-01 ~17:23 to 17:56 CST: 24 faults planted in the seam code, one at a time, whole suite each: all 24 caught.
- 2027-01-01 ~17:33 CST: the library reader found that `uv run pytest` in a copy of the scratch base tested the base's
  source (the copied `.venv/bin/pytest` starts the base's interpreter). Every reader was told; each threw its first
  planted-fault run away and ran all of its faults again on a rebuilt `.venv`, with the import path checked. This thread's
  own fault copy had been rebuilt before its first run.
- 2027-01-01 ~17:35 to 17:56 CST: the twelve reports came in; each one's main claims run again or read here as marked.
- 2027-01-01 17:59 CST: this file and the backlog lines written; committed as `1db8c52`.
- 2027-01-01 18:58 CST: the user answered the card on what to fix before the sitting (Decisions).

## Open / blocked
Nothing blocked. Leftovers are in `tasks/backlog.md` (the two blocks headed "From the review before the device sitting,
2027-01-01").

## The case set
Counted from `git` and the data files at `361165f`, by script.

| what | count | source |
|---|---|---|
| commits in the range | 415; 53 merges, 49 on `main`'s first parent, 34 of those changing `src`, `tests` or `docs`, 30 changing Python | `git log ef75962..361165f` |
| files changed | 330; under `src`, `tests`, `docs`: 249, 30,414 lines added | `git diff --stat` |
| Python source | 101 files, 12,450 lines added; data 43 files; tests 91 files (41 new), 14,018 lines; docs 14 files, 2,443 lines | the same |
| merges with a conflict settled by hand | 14; code among them in 6 (`a6d7762`, `aebf72e`, `9f7ffcb`, `f876409`, `0a35371`, `e415c31`) | `git show --remerge-diff` |
| commits of the merging session's own in `src`, `tests`, `docs` | 2: `9ad41cb`, `db723ee` | `git log --first-parent --no-merges` |
| pieces | core options 7; library copy 5 in reap (2 to 6); ES-DE settings 7; Obtainium token 2; private apps 2; by-hand list and raw keys; Obtainium link and read-back; Dolphin's hotkeys; 2 app releases; 4 review-fix branches | `plans/`, `tasks/`, the merges |
| systems | 49; 33 on RetroArch | `data/defaults.yaml` |
| system set | 1, `up-to-sixth-gen`, 41 systems: RetroArch 33, Flycast 2, hakuX, WatermelonDS, Dolphin, ARMSX2, PPSSPP, DuckStation 1 each | `data/system_sets.yaml` |
| catalog apps | 22 | `defaults.yaml` |
| mappings | 12: the 11 of the last review and `obtainium`, which sets nothing | `data/apps/*.yaml` |
| routes in the mappings | 70: 40 file, 30 by hand (13 naming a key), 0 import, 0 automation; 8 `binds` blocks | the by-hand reader's count |
| stored scans | 10: retroarch 5,541 keys, dolphin 1,036, ppsspp 958, armsx2 387, esde 204, flycast 192, watermelonds 176, obtainium 91, melonds 81, hakux 55 | `data/apps/*.scan.json` |
| keys marked secret | 43 in 9 scans; 30 in a file adb can write | the same |
| files under `kept_on_device` | 1: ES-DE's `es_settings.xml`; 173 of its 203 keys under the rule | `esde.yaml`, the scan |
| cores | 24, all with stored options: 775 options, 7,609 listed choices, 49 open | `data/cores/*.scan.json` |
| core mappings | 3: `mupen64plus_next`, `virtualjaguar`, `yabasanshiro` | `data/cores/*.yaml` |
| chipset families, profiles | 2; 6 (2 chipset, 4 model) | `defaults.yaml`, `profiles.yaml` |
| models with screen facts | 1 of 4, the RP5. The Nova has none | `data/models/*.json` |
| settings | 24: display 9, hotkeys 7, folders 4, controls 2, device 2 | `data/settings.json` |
| top-level config keys | 15; new in the range: `library`, `accounts`, `obtainium.github_token`, `apps.<app>.raw` and `.theme`, `cores.<core>.options`, `systems.<system>.options` and `.library` | `config/validate.py:40-63` |
| commands | 9 for `reap`; new: `by-hand`, `config options`, `config keys`. New flags: `--no-library`, `--reimport` | `cli.py`, `commands/` |
| steps of an `apply` | 8: apps, grants, cores, library files, settings, library artwork, obtainium import, library games; 5 with `--no-library` | `pipeline.py:50-66` |
| sections of `state.json` | 11; new: `options`, `kept`, `themes`, and `arrived` and `sent` under `obtainium_import` | `state.py:13-16` |
| what reap writes on a device | an app's files by key; a core's, a folder's and a system's file; a core options file; a shader preset whole; a theme's folder; system files copied; `<file>.reap-tmp` and `<theme>.reap-tmp` while a write runs; the import script under `/data/local/tmp/reap` | `settings/`, `obtainium/link.py` |
| what reap keeps on the computer | `state.json`, originals under `var/devices/<serial>/originals/`, `library.json`, `library.lock`, `var/cache/themes/`, `var/tmp/<serial>/` while a file is pushed | `state.py`, `workspace.py`, `library/record.py` |
| open device checks | 34; 50 numbers have a result | `docs/topics/devices.md` |

## What a Nova's first run meets
Ran by two readers on a made-up Nova (QCS8550, "Retroid Pocket Nova", no screen facts), the settings step with the shipped
mappings, plan, apply and plan again; this thread ran the second of the two scripts again.

- **RetroArch:** 13 keys in `retroarch.cfg` (7 hotkeys, 4 face buttons, 2 folders). No driver change, no shader, no
  whole-number file, no core options file. Two notes say why: no screen facts, and a shader needs Vulkan. The second plan
  sets nothing.
- **`reap by-hand`:** 36 things with the apps installed, 38 on a fresh handheld: DuckStation 13, WatermelonDS 9, ARMSX2 7,
  Flycast 3, and one pick each for PPSSPP, Dolphin, hakuX and ES-DE. None twice, none for an app or a system that is off.
  Two of WatermelonDS's nine are findings A1 and A2. DuckStation's 13 are in reap's words (`controls.layout = xbox`,
  `hotkeys.modifier = select` apart from `hotkeys.menu = west`), which is the documented form for an app with no scan.
- **ARMSX2's and hakuX's button layouts aren't listed,** because the stored scans say both start with them on this pad.
  That rests on open checks 20 and 42, which name the RP5; the Nova sends the same four keycodes, so it can answer both. If
  a south press isn't Cross or A there, `plan` is silent about it.
- **Core options:** nothing is written unless the config names an option. **Obtainium:** with none installed, the install,
  the grant and one import with its tap; exit 2.
- **ES-DE, already set up by hand:** a value typed in the config is written over what was tuned in ES-DE the first time,
  each listed by `plan` first; a built-in value is left with a note. That is the design's table. To keep a tuned value, put
  it in the config before the first `apply`.

## Findings

### A. Will show on the first run
**A1. WatermelonDS (and melonDS) is told to set a folder in a setting that takes none.**
`src/reap/settings/places.py:488-490`; `src/reap/data/apps/watermelonds.scan.json`, `save_state_location`.
- Input: an empty config on the Nova; WatermelonDS is the set's DS emulator.
- What happens: `plan` and `by-hand` say `set watermelonds's save_state_location to /storage/emulated/0/Save States in the
  app`. The stored scan has that key as a choice of three (Save file directory, ROM directory, Internal directory), so no
  path can be entered. It is a `check` line, so `by-hand` keeps it and `plan`'s reminder counts it for good.
- Should: "listed with what to do" (`docs/spec.md:403`); `docs/topics/writing.md`, a place nothing can move "stays put".
- The sentence is older than the range (`d1ed708`); the scan learnt the three choices in `224d964`, and `10e5856` made the
  line permanent. Two tests pin the sentence (`tests/test_settings_step.py:842`, `tests/test_settings_raw.py:313`).
- Ran here: the reader's `nova.py`, and the key read from the stored scan. How much it matters: nothing is written wrongly;
  the person holding the Nova is sent to do something that can't be done.

**A2. The same app's saves pick names a key, not what is on screen.** `src/reap/settings/places.py:484-486`.
- `pick /storage/emulated/0/Save Files as watermelonds's saves folder; first set use_rom_dir = false in the app`. The app
  calls it "Save next to ROM file" (the stored scan has that label), and it is a switch to turn off.
- Ran here (the same run). `apps.watermelonds.raw` for the same key already words it as `Save next to ROM file = off`.

**A3. On Python 3.14 one test fails on unchanged source.** `tests/test_themelist.py:92`, the case `page4-recursion`.
- `uv run pytest -q` in a fresh checkout picked 3.14.11 on this machine (`pyproject.toml:9` allows `>=3.11`; nothing pins
  one): 1 failed, 4362 passed. The test looks for the word "recursion"; 3.14 says "Stack overflow". reap itself does right.
- Ran here, on 3.14, 3.13 and 3.11. It is the first thing a fresh worktree shows, and it made every reader's whole-suite
  run stop early until it was left out.

### B. Wrong for some real input
Most serious first. "The Nova" says whether the first sitting can meet it.

**B1. The Obtainium import never ends where Obtainium itself keeps an entry other than the pack has it.**
`src/reap/obtainium/applist.py:104-112`, `:130-138`; `src/reap/obtainium/step.py:217-219`.
- Input: the only entries the list lacks are ones Obtainium changes as it imports. The backlog names one in `v9.0.0`:
  since 1.7.6 it turns `useVersionCodeAsOSVersion` off with `versionDetection`; `_differences` forgives only the second.
  And one of: `apply --reimport`; no record (a lost `var/`, a second computer); a record from before 2026-12-25 (no
  `arrived`).
- What happens: the tap works, Obtainium turns the setting off again, reap says "it isn't in its app list yet" and exits 2.
  Every later `apply` sends it again and waits the full minute.
- Should: "what Obtainium changes itself" brings no import back (`docs/topics/obtainium.md:145-146`).
- Ran here: the reader's probe, three applies in a row, with an old record and with none. That Obtainium turns the setting
  off is the backlog's reading of its source, seen on no device. Not on a fresh Obtainium.
- The Nova: only if its record predates 2026-12-25 or is gone. This thread could not see one.

**B2. `apply` can write a core option that `plan` never listed.** `src/reap/settings/step.py:805`, `:809-811`;
`src/reap/settings/on_record.py:135`.
- Input: two Gambatte options in the config; the file has one as wanted, not yet on record, and another palette. `plan`
  lists the palette. Before the confirmation, the first is changed in RetroArch.
- What happens: "wrote 2 keys"; the option just changed goes back, and nothing says so. An option `plan` listed as
  `'GB - DMG' -> 'GB - Pocket'` is also written over `'GB - Light'`, a value `plan` never showed.
- Should: "you see every change first" (`docs/spec.md:427`). An options file is held to the plan by file; ES-DE's file,
  under the same rule, by key and old value (`held_to_plan`, called only where `now.kept`).
  `docs/topics/writing.md:49-51` says both.
- Ran here: the reader's probe. The Nova: yes, for an option the config names, while it has no record; the window is
  between the plan and the yes.

**B3. A core's size that RetroArch saves as reap closes it is written over by one reap worked out.**
`src/reap/settings/files.py:401-405`; `src/reap/settings/step.py:1021-1030`.
- Input: `resolution_scale: auto`, a model whose screen is read, the N64 core's size absent or at its default when `apply`
  reads it; RetroArch writes `960x720` as it is closed.
- What happens: `1280x960` is written over it, "wrote 1 key", no note, and the next `plan` is quiet.
- Should: "a value nobody typed … goes only over the option's default or reap's own" (`docs/spec.md:421-422`). After the
  close `rewrite` compares only ES-DE's keys; `OptionsFile.before` is there and isn't compared.
- Ran here: the reader's probe. Whether RetroArch saves its options on Home or a force-stop is not known; `devices.md` has
  no open check for it. The Nova: no, while it has no screen facts.

**B4. A cable pulled while a file is copied into place, and the next `apply` removes the one whole copy.**
`src/reap/settings/step.py:753`; `src/reap/settings/kept.py:138-140`; `src/reap/settings/files.py:420-423`.
- Input: the device is lost during `cp <file>.reap-tmp <file>`, after `cp` has emptied the file and written part of it.
- What happens: the next `plan` lists `remove … .reap-tmp`, and `apply` removes it first. ES-DE's half file then fails on
  every run. RetroArch's parses, so reap reports "wrote 12 keys" and whatever was in the lost half is gone.
- Should: the design says a copy left behind is removed first, and the code does; it didn't weigh this. `docs/spec.md:437`,
  "a changed file can be put back", holds then only for the original from before reap's first change.
- Reader's run, with the half file made up; read here. No device has shown `cp` leaving half a file. Rare: one `cp` of a
  small file.

**B5. `reap plan` ends in a traceback when the only games files left are empty and the storage is below what is kept free.**
`src/reap/library/step.py:82`, `:205-206`; `src/reap/library/check.py:59`.
- Input: a 0-byte file in a games folder that the device lacks, the card at 9 GB free with 10 kept.
- What happens: `largest` passes over systems with 0 bytes to send, `_names([])` raises `IndexError`, and the command ends
  for every device of the run; `apply` and `by-hand` too.
- Should: the library never stops the other steps (`docs/topics/library.md:276`).
- Ran here: the reader's test through `reap plan`. The Nova: needs `library:` in the config, a nearly full card and such a
  file.

**B6. With no card in, artwork asked for on a card stops the games too.** `src/reap/library/step.py:377`.
- Input: `library.copy: [games, artwork]`, no card, ES-DE's own `MediaDirectory` on a card.
- What happens: the guard reads the system files' report, and there is none; reap sends `--esde-dir sd`, and by the agreed
  interface the tool refuses, and the games with it.
- Should: the artwork's trouble is a note and the games go on (`docs/topics/library.md:205`).
- Reader's run, with a stand-in that refuses as the interface says; `tests/fakelibrary.py` never refuses that, which hides
  it. No open check (71 to 76) covers the copy tool on a handheld with no card.

**B7. A built-in look switches on a shader the user had switched off.** `src/reap/settings/shaders.py:149-155`, `:347-350`.
- Input: Vulkan, shaders off in `retroarch.cfg`, a preset of the user's own in a system's folder (`Snes9x/snes.slangp`),
  an empty config.
- What happens: `Snes9x/snes.cfg video_shader_enable (absent) -> 'true'`; the user's preset is left and now loads. The note
  says reap leaves the file, not that it turns it on.
- Should: "Keep theirs" (the user, 2026-12-25); `docs/topics/settings.md`, a shader you set up keeps its systems.
- Reader's run; read here: `_preset` returns true where it leaves a preset, and the switch follows. The earlier review's A2
  is otherwise fixed (a global or a core preset of yours, for all 13 systems). The Nova: only with
  `apps.retroarch.settings.display.backend: vulkan`.

**B8. Removing a theme's folder costs every choice tuned in ES-DE.** `src/reap/settings/step.py:741`;
`src/reap/settings/on_record.py:70`, `:106`.
- Input: reap copied the theme; variant and colour scheme were then changed in ES-DE, and `plan` says both are left. The
  folder is removed to get a newer copy, as `docs/topics/settings.md` says to ("reap never updates or replaces a theme").
- What happens: all six theme keys come off the record, and the next `apply` writes the config's variant and colour scheme
  over the ones chosen. Where another theme was chosen in ES-DE, reap sets the config's back.
- Should: "what you change in ES-DE afterwards stays". The design's words ask for the record to be dropped, because ES-DE
  puts `Theme` back to its default; that reason covers neither the five choices nor a `Theme` that is a third theme.
- Reader's run; read here. `plan` lists each write first, so this is a design question (For the user).

**B9. A write ES-DE undoes is left for good as "set on the device".** `src/reap/settings/on_record.py:35`.
- Input: reap writes a key; ES-DE, running with its old settings in memory, saves the old value back.
- What happens: a note on every run, nothing to do, and the config's value never lands. Before `a6d7762` the next `apply`
  wrote it again.
- Whether ES-DE does this when it is the home app is an old backlog line ("a launcher set as home"); check 82 opens ES-DE
  only after `apply`. Reader's run, with the undoing made up.

**B10. `aspect_ratio: automatic` is a problem on every run for a theme that declares no aspect ratio.**
`src/reap/appdata/themes.py:95-96`.
- `automatic` is ES-DE's own default for the key. The design (`plans/2026-12-31-esde-settings-design.md:151-152`) and
  `docs/topics/configuration.md:388` allow it always; `docs/topics/settings.md:431` and the code only where the theme
  declares one. Read here; reader's run.

**B11. Clearing Obtainium's data goes unnoticed.** `src/reap/obtainium/step.py:84`, `:123`.
- Opened again, Obtainium's list holds Obtainium itself, so it isn't empty: "nothing to do", and the pack's apps are gone.
  `docs/topics/obtainium.md:116` and `:148` say the opposite, and `tests/test_obtainium_commands.py:442` uses an empty
  list, which this Obtainium wouldn't leave. Already a backlog line (2026-12-31 obtainium-settings), there as "read in the
  code, not run"; now reader's run.

**B12. Obtainium, two more.** Reader's runs.
- An app removed from Obtainium is offered again by a computer that never saw it arrive, or where the list couldn't be
  read at the send (`step.py:155-157`; against `docs/spec.md:210`).
- Where a release adds one or two entries and the tap is missed, adding one by hand counts as the import
  (`applist.py:138`; `obtainium.md:143` holds only for three or more).

**B13. A Dolphin hotkey set by `raw` alone is written without the pad's name.** `src/reap/settings/wanted.py:330-336`,
`:516-517`. With the four hotkeys at `none` and one key under `apps.dolphin.raw`, `Hotkeys.ini` has no `Device`; by
`docs/topics/writing.md` Dolphin then ignores every button in it, and `plan` is silent. Reader's run.

**B14. ARMSX2's raw buttons become steps nobody can follow.** `src/reap/settings/raw.py:77-85`;
`src/reap/appdata/mapping.py:895`. `apps.armsx2.raw` with `pad.menu.keycode: 99` gives `Menu / Pause = 99, in armsx2's
settings`. `settings.md` refuses such keys for a binds file; ARMSX2 keeps its binds in its preferences file. 119 keys.
Reader's run.

**B15. `by-hand` says reap "can't see" something it has just read.** `src/reap/settings/step.py:373`;
`src/reap/pipeline.py:149-151`, `:186`. A built-in value that ARMSX2's settings copy shows undone is a `check` line and
counts in `plan`'s reminder. The Nova meets it once its screen is read. Reader's run.

**B16. System files that can't be copied lose their room to the games.** `src/reap/library/step.py:385`, `:389`. Against
`docs/topics/library.md:301`. Needs a card filled to within the system files' size, about 0.4 GB. Reader's run.

**B17. An `apply` that leaves the artwork to another run fails for it.** `src/reap/library/step.py:458-461`: exit 1 where
`docs/topics/cli.md` gives 0. Reader's run, at step level.

**B18. Options for a core no enabled system runs on do nothing, and nothing says so.** `src/reap/config/options.py:34-43`.
The same under a system gets a note and `(unused)`. Reader's run.

**B19. The record of a core's options doesn't follow RetroArch's config folder,** and the record of ES-DE's file moved by
hand follows it only at an `apply` with work. `src/reap/settings/options.py:126`, `:248`;
`src/reap/settings/on_record.py:73-76`. Against `docs/topics/writing.md:434-435`. Reader's runs.

**B20. `reap config keys eden`, `armsx1` and `armsx3` ask "did you mean" another app.** `src/reap/config/keys.py:35-37`.
They are right names of catalog apps with no stored scan. Ran here.

**B21. A setting given to Obtainium is taken and does nothing, without a note.** `src/reap/settings/step.py:448-451`;
against `docs/topics/writing.md:1551-1553`. From before the range for an app with no mapping. Reader's run.

**B22. A scan can miss half its sweep by the maintainer's git config.** `src/reap/scan/gitcache.py:153`. With
`grep.lineNumber` or `grep.column` set, a file that defines a name a core's `Spec` settles isn't seen. Reader's run on a
made-up repository; this machine's config sets neither. `c447afc`, merged while this review ran, rewrote the function and
still passes no `--no-line-number` (read here).

**B23. Four readers record a fact on a made-up source shape where their docs promise a stop;** no real release is known to
have one. Reader's runs.
- `src/reap/scan/coreoptions.py:180`, `:607`: a newer list's call that the build leaves out still picks that list.
- `src/reap/scan/assembled.py:477-481`: NeoCD's own-function option set in another form.
- `src/reap/scan/assembled.py:91`, `:280`, `:426`: an `#include` inside the function that builds the list.
- `src/reap/scan/apps/esdemenus.py:657`: a choice added after an early `return` counts as always there.

**B24. Three messages.** `src/reap/themelist.py:152` says "the plan didn't download it" when it did and the folder went
since. Ctrl-C while `plan` waits for the copy tool's report gives a traceback (`src/reap/cli.py`), and that wait can take
minutes now. A report nested very deep is a `RecursionError` (`src/reap/library/report.py:93-95`). Reader's runs.

Already in the backlog, seen again and not counted: `secret:<the password itself>` is printed; a secret in a
commented-out line stays in a kept original; an unknown name with nothing after it is shown under `library`, a look, a
theme and `builds` (ran here: `library: {hunter2-made-up}` prints it).

### C. Docs that say what the code or data doesn't
All checked by the readers against the code or data at the lines given; the rows marked * read here too.

| # | where | says | is |
|---|---|---|---|
| C1* | `docs/topics/install.md:224`, `:231`; `docs/topics/retroarch.md:19` | an app with legacy storage reads and writes an SD card by path, and reap goes by this table | `src/reap/access.py:24`: read only, so reap won't point RetroArch's saves or states at a card. `settings.md:198` and `install.md:169` agree with the code. Changed by `b638325`, a docs commit in the range, after check 14 saw folders made and no save written. Which side is right is a decision |
| C2 | `docs/topics/settings.md:692-694`; `writing.md:1009-1012` | RetroArch itself gets no whole-number answer, so one turned on in its menu stays | under `display.aspect: stretch` the rule answers false for the app (`settings/rules.py:88-89`) |
| C3* | `docs/topics/configuration.md:152-153` | a name reap doesn't know is shown only where it has a value | seven calls show it (`validate.py:180`, `:207`, `:248`, `:330`, `:395`, `:615`, `:664`); in the backlog |
| C4 | `docs/topics/settings.md:634`; `defaults.md:337` | a size you chose is never written over | not where it equalled the one reap wanted, which is then on record as reap's (`settings/options.py:176`, `:209`) |
| C5* | `docs/spec.md:8-9` | copying your library is "partly built" | `spec.md:40` says built; all five pieces are in |
| C6 | `docs/spec.md:209-210` | an app you removed from Obtainium stays removed | not where the release changes its entry (`obtainium.md:47-48` says so) |
| C7 | `docs/spec.md:412`, `:425` | a secret is in no kept copy; each is emptied | a commented-out line stays (`writing.md` says so) |
| C8 | `docs/spec.md:447` | reap asks the tool twice in a run | an `apply` that copies all three kinds asks five times (`library.md:144` is right) |
| C9 | `docs/spec.md:19-20`; `architecture.md:107`; `defaults.md:360`; `scanning.md:602`, `:606` | reap probed the Nova's triggers | the RP5's too (`data/models/rp5.json`) |
| C10 | `docs/topics/devices.md:170` | only check 31 has no number | 70 has none either |
| C11 | `docs/topics/writing.md:1111` | "the third note" | the fourth; a later piece put a line between |
| C12 | `docs/topics/writing.md:1302` | a preset "written this way" was seen to load on the RP5 | only the one-preset form; the other is open check 60 |
| C13 | `docs/topics/writing.md:24` | the controller mode is set first | leftovers are cleared first (`step.py:753`, `:757`); `writing.md:105-106` says so |
| C14 | `docs/topics/writing.md:1591-1592` | each of the first five formats writes a repeated key at every occurrence | not `flycast_mapping` (`formats.py:340-341`, `:385`) |
| C15 | `docs/topics/writing.md:819` | "the four sections below" | five follow |
| C16 | `docs/topics/writing.md:330` | a secret's copy is removed however the step ended | the next bullet says a lost device keeps one |
| C17 | `docs/topics/configuration.md:167` | `pack.version` is validated | only that it is text; `banana` passes `config show` |
| C18 | `docs/topics/configuration.md:385`, `:410` | `apps.<app>.settings` and a look's parameters have no built-in value but `crt`'s two | the chipset profiles set some, and the Nova's profile nine numbers |
| C19 | `docs/topics/settings.md:309-310` | "the built-in choices" above a block with `controls.layout: nintendo` | no built-in tier sets it |
| C20 | `docs/topics/settings.md:220-224` | no card stops the plan for `library.artwork: card` too | only for a folder written with `card:` |
| C21 | `docs/topics/settings.md:146`; `:645-646` | the same position does the same in every app; which settings code names | an aim, by `writing.md:749`; the step also names two device settings |
| C22 | `docs/topics/scanning.md:579-582` | the keys a mapping uses | also the shader, theme and account blocks' (`mapping.py:499-514`) |
| C23 | `docs/topics/scanning.md:803`, `:845`, `:1491` | an open option has no declared default; what a core's scan can't see; who reaches GitHub | 39 of VICE's do; a default or label changed as the core runs isn't seen either; Obtainium's rule does too |
| C24 | `docs/topics/scanning.md`, ES-DE's menus | a choice there only sometimes stops the scan; what it can't see | not after a `return` (B23); a row shown only sometimes is stored |
| C25 | `docs/architecture.md:206`, `:245`, `:254`, `:324`, `:119` | what `library games` reads; the time seams; the scanners' test files; what the step writes; who uses a helper | each list is short by one or more |
| C26 | `docs/topics/install.md:9-10`, `:19-20`, `:291-308` | installed packages are read again after the first step; what is read of Obtainium; the tree of `var/` | before every step; its app list too; two folders missing |
| C27 | `docs/topics/library.md:148`, `:316-317` | `sony_psp`; two lines printed together | no such system id; reap never prints the two together |
| C28 | `docs/topics/obtainium.md:86`, `:150` | after an error every link is sent again; a missing folder is never an empty list | only what the list lacks; it is, at the send |
| C29 | `docs/topics/defaults.md:292`, `:303` | one system of each look was looked at; check 1 read every part number | of three of the five looks; not SM8550 |
| C30 | `docs/topics/cli.md:82-83`, exit code 0 | every command accepts `--workspace` | only before the command; exit 0 also where nothing could be checked |
| C31 | `plans/2026-12-31-esde-settings-design.md:75`, `:334`, `:373-375`; `plans/2026-12-25-library-copy-design.md:5`; `plans/2026-12-31-obtainium-settings-design.md:3` | `apply` fetches a theme; the shape of `kept`; nothing is built | `plan` fetches; `kept.<app>.files.<path>`; pieces are built |
| C32 | `src/reap/settings/files.py:209`, `:415-419`; `src/reap/data/profiles.yaml:3`; `src/reap/obtainium/applist.py:6`; `src/reap/commands/config.py:24` | comments and help text | each points at a check that is closed, a step that no longer does it, or a name that moved |

Also: nine groups of claims in `writing.md` and `settings.md` rest on open checks they don't name (27, 34, 38, 60, 65 to
69, 75, 77 to 82); `configuration.md:288-289` lists which keys are secret and is short by five kinds; `settings.md:113-114`
has a dropped term that `tests/test_docs_terms.py` misses because it breaks over two lines.

History in `docs/`: `install.md:331-333` ("from before reap dropped `pack.variant`"), `configuration.md:142-144` (three
"now" sentences), `writing.md:337` ("an older reap"). Each describes code that is there.

What held, by the two docs readers: all 889 links and anchors; every list of steps against `default_steps`; every flag
against `--help`; the modules table; the layer table (its test); 14 of 14 example configs load; `library.md` against the
copy tool's agreed interface; the counts (41, 13, 24, 775, the shader pack's).

### D. Where pieces met
- **The conflicts settled at merge time** (14 merges; code in 6): read here as `git show --remerge-diff`. Nothing of either
  side is lost in `settings/files.py` (`0a35371`, `a6d7762`), `library/step.py` (`f876409`, `9f7ffcb`),
  `config/settings.py` and `config/validate.py` (`aebf72e`), or ARMSX2's mapping and scanner (`e415c31`).
- **`settings/theme.py` at `a6d7762`,** settled by hand over ES-DE 6: `theme_wanted` read whole here; `missing` is set from
  `found is None` and passed by each return. Two of those returns (`theme.py:112`, `:126`) can say `missing=False` with no
  test failing (E).
- **`9ad41cb`,** the merging session's own commit: read line by line by the new-scanners reader; right.
- **The last fix commits no second reader saw:** `7a93f6b`, `92aa361`, `911e296`, `e28a507` read here as diffs; `945d831`,
  `85eac85`, `dd5d797`, `d6aa912`, `49ae88c`, `5b915ca`, `95f1ba0` read by the readers as the code they left. Nothing found
  in them beyond B2, B3 and B19, which they don't cause. `92aa361` makes a value without quotes that goes on over two
  lines an error in all of `config.yaml`; documented (`configuration.md:150`).
- **One rule, three tellings:** a value changed on the device is told for core options, for ES-DE's file and for shader
  presets. The first two agree with each other and with `decide` row by row. Presets go by another rule (a changed one is
  never written over, even after a config change), and no doc says the three are one.
- **Where the rule is held to the plan:** ES-DE's keys by key and old value, before and after the close; options files by
  file only (B2, B3); presets by the bytes they were decided on.
- **`MediaDirectory`,** which the `library artwork` step writes through the settings step: outside the kept rule as a key
  that moves a folder, not recorded, and rewritten if changed in ES-DE. Consistent across both pieces.
- **The records in `state.json`:** `options` and `kept` share `OptionsRecord`; a `state.json` from before either piece is
  read, and the section starts empty, so everything counts as the first time. `apply` reads the file again before its
  first step, and a run beside a long copy is not overwritten.
- **Secrets across pieces:** an account's keys and a raw secret are outside the kept rule; no secret is in `kept` or
  `options`. The secrets reader put a made-up value through all 30 writable secret keys and 453 applies with one device
  call refused, lost or interrupted: in no output, command, record, original or traceback.
- **24 faults planted here in this seam code** (`settings/step.py` 13, `pipeline.py` 4, `on_record.py` 3, and one each in
  `state.py`, `files.py`, `staged.py`, `kept.py`): all caught.

### E. Do the suites notice
Baseline, scratch copy of `361165f`: 4363 passed, 1 skipped on Python 3.11 and 3.13; A3 on 3.14.

238 faults planted, one at a time: 189 failed a test, 49 passed. By area (planted, unnoticed): the seams here 24, 0; core
options' writing 19, 1; secrets 20, 3; by-hand and raw 20, 3; library 16, 3; the new scanners 27, 4; kept on the device
20, 4; review fixes and app scanners 28, 5; Obtainium's import 25, 8; core options' scanners 16, 8; themes 23, 10.

The unnoticed ones that matter:
- `src/reap/cores/sideload.py:62-63`: a core copy that never finished reported as installed. Runs for 24 cores on a first
  `apply`. Named by the last review; still no test, no backlog line.
- `src/reap/obtainium/step.py:18`, `:255`: the wait for Obtainium's first start (2 looks for 25; giving up at the first
  look with no folder). This is the Nova's own first run.
- `src/reap/obtainium/link.py:20`, `:45`: the limit one byte higher. The tests compare with `LIMIT` itself.
- `src/reap/obtainium/applist.py:125`, `:136`; `src/reap/obtainium/step.py:84`, `:241`.
- `src/reap/settings/kept.py:140`: the path in `rm -rf` unquoted. A core folder with a space (`Snes9x 2005`) would have
  its neighbour `Snes9x` removed. The code quotes it today.
- `src/reap/settings/theme_copy.py:59`: `df` asked of a themes folder that may not be there yet; the fake answers for any
  path. `src/reap/themelist.py:28`: another run's download removed after a minute, not a day.
- `src/reap/settings/theme.py:112`, `:126`: `missing=False` at the two returns settled by hand in `a6d7762`.
- `src/reap/settings/on_record.py:107`; `src/reap/settings/step.py:1033`, `:933`, `:608`; `src/reap/pipeline.py:174`.
- `src/reap/library/record.py:115`, `:124`: the lock's release and its shared look.
- `src/reap/scan/coreoptions.py:507`, `:611`, `:136`; `src/reap/scan/corespecs.py:587` (no test holds a `Spec`'s key
  families to the stored `made_keys`); `src/reap/scan/apps/esdemenus.py:406`, `:423`, `:435`; `src/reap/scan/apps/dart.py:78`.

The last review's five unnoticed faults, planted again: all five still pass. The two swapped `controls.on_screen` lines
have a backlog line; `integer_scale_share: 0.93 -> 0.90` and a system swapped in the set have none and no decision. Of
its others planted again: RetroArch's stretch index and the 64-pass limit still pass; the stored driver is caught now.

The last review's gap, no test taking a target model through the settings step with the shipped mappings: two readers
did it by hand for the Nova (above); the suite still has no such test.

The earlier review's A2 to A8 and C1 to C13: fixed, A2 to A8 run again by the review-fixes reader (A2 but for B7). A1,
the link's length: fixed; the length is checked where links are made and a pack splits.

### F. What no device has shown, and has no open check
`docs/topics/devices.md` has 34 open checks, and most of what the range rests on is among them (62, 63, 65 to 69, 71 to
82). Not among them:
- RetroArch reading an options file for one system's folder, and before the core's (67 covers only the core's own file).
- RetroArch saving an option changed in its menu where reap reads it, and whether it saves on Home or a force-stop (B3).
- ES-DE as the home app saving its old settings over reap's write (B9; an old backlog line).
- The copy tool on a handheld with no card (B6).
- What Android's picker refuses (`install.md:230`, "open to confirm", no number).
- Whether `cp` can leave half a file when the cable goes (B4).
- RetroArch emptying `cheevos_password` once it has a token (backlog; ES-DE's account has check 79).
- Dolphin's "Disable Emulation Speed Limit" may act only while held; `settings.md` says the hotkey turns fast-forward on
  and off. From two readers' memory of Dolphin; nothing here confirms it. Worth one press of Select+R2 beside check 66.
- ARMSX2 at 3.0.6: its by-hand lines begin "All Settings" now; nobody has followed them there (check 19 was at 3.0.5).
- Checks 20 and 42 name the RP5; the Nova can answer both (above).

No check marked passed was found to rest on a simulated device; checks 16 and 17 rest partly on reasoning, and say so.
Check 25's "after one launch with no tap" isn't what its record shows.

## The smallest fix for each serious finding
Briefs for someone else to build from; none is built.
- **A1:** in `_by` (`settings/places.py:488`), where the preference's stored key is an enum, give the note "`<app>` keeps
  its `<purpose>` in `<folder>`" and no instruction. Going further, have the scan say which choice each folder is. Change
  the two tests that pin the sentence.
- **A2:** word a mover's `needs` by the stored key's label and on or off, as `_by_hand` in `settings/raw.py` does.
- **A3:** have the test assert the message's fixed part only.
- **B1:** forgive `useVersionCodeAsOSVersion` in `_differences` as `versionDetection` is. For the general case, stop
  asking for an entry that is there and still differs after one send reap can't see land.
- **B2, B3:** hold an options file to the plan's keys and old values, as `held_to_plan` does for a file with `kept`; and in
  `rewrite`, with the app closed, compare each option to write with `options.before` and refuse the file with "run plan
  again" where one differs.
- **B4:** before a leftover is removed, where the file beside it is a strict beginning of it, copy it into the file again,
  or refuse with a problem that names both.
- **B5:** in `_files_or_games` and `_artwork`, call a kind short only where `here.need` is above 0.
- **B6:** with no earlier report, tell whether there is a card from `removable_volumes`; make `tests/fakelibrary.py`
  refuse `--esde-dir sd` without a card, as the interface says.
- **B7:** for a built-in look, leave the switch alone where the preset at that level is one reap leaves.
- **B8:** take only `Theme` off the record, and only where the device has the scan's fallback theme; keep the choices'.
- **B10:** decide which of the three documents is right; then one line of `takes` or two sentences.
- **B11:** count the list as emptied when none of the entries on record as arrived is in it.
- **E, the core copy:** one test of a copy whose log never says it ended.

## Not read, not checked
- No device. Nothing here says a game starts, a theme shows, a button works or a copy finishes.
- No network: no app's, core's or frontend's real source; no stored scan re-read from source; the real pack (`v9.0.0`,
  84 entries) not measured; no theme host; copy-library itself.
- The implementation plans' code blocks, by every reader's own list; each piece's merge diff as a diff, by most readers
  (they read the merged code). The design documents were read for their rules, long lines cut in some.
- `reap plan` as a command with the real pack, the resolver, the apps and grants steps: the first run was answered from the
  settings step with made-up apps and grants plans, and from the commands with a made-up pack.
- `docs/topics/scanning.md`'s model probe section and the older scanners' rows; `pack.md`'s counts; the results of
  `devices.md` beyond checks 12, 21, 29, 41, 46, 49, 51, 52, 57, 60 and the 18 the review-fixes reader followed.
- Reader findings not run again here: B6 to B9, B11 to B19, B21 to B24, and every planted fault but this thread's 24.
- Windows, a real password manager, a real token, Python 3.11 by most readers (this thread ran the unchanged tree on it).
- `c447afc`, merged to `main` while this review ran, is outside the range; its 54 lines were read here (B22).
- The rehearsal thread's report had not been seen when this was written.

## For the user
**Nothing found writes a wrong value on a Nova with an empty config.** RetroArch gets 13 keys and a second plan is quiet.

**You will see these first:**
1. WatermelonDS: one of its nine by-hand lines can't be done (set a folder where the app offers three choices), and the
   line beside it names a key, not the switch on screen.
2. ES-DE, if you tuned it by hand already: what your config types is written over it the first time. `plan` lists each
   one first. Put what you tuned in the config before the first `apply`.
3. Obtainium, only if this handheld's record is from before 2026-12-25 or gone: the import can ask for its tap on every
   run.

**Worth knowing at the sitting:**
- Don't pull the cable while `apply` writes. (B4)
- If you change something in RetroArch between `plan`'s list and your yes, `apply` can write over it. (B2)
- ARMSX2's and hakuX's buttons aren't listed because reap takes them as right already. Press the south button in each.
- In Dolphin, press Select+R2 once and let go: does fast-forward stay on?

**Yours to decide:**
- Which of these are fixed before the sitting: answered, A1 and A2, B1, B2 (Decisions).
- B8: whether removing a theme's folder should cost the variant and colours chosen in ES-DE.
- C1: whether RetroArch's saves may be pointed at a card.

**Counts for the rest:** 24 wrong for some real input (B1 to B24), 32 rows of doc contradictions, 49 of 238 planted faults
unnoticed, ten things resting on a device with no open check.
