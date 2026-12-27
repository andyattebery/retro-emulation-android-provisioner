# Copying your library as part of a reap run: design view

**Status:** the user made its five decisions on 2026-12-25 ([The user's answers](#the-users-answers-2026-12-25)); each took the
recommended answer, and every change asked of copy-library got a yes. The user approved it for building on 2026-12-25:
"Approved". Nothing is built yet, in reap or in copy-library.
**Facts behind it:** `tasks/2026-12-25-library-copy-design.md` (copy-library's command line, with file and line, and the
review this went through), `tasks/2026-12-22-copy-library-facts.md` (what it puts where), `tasks/2026-12-23-rp5-run.md`
(what went wrong by hand).

## What it is for

Today a handheld takes two tools and a person in between: copy-library for the games, BIOS and artwork, reap for the apps
and their settings. On the RP5 the copy ran on the side, the apps that need a BIOS waited for it, a card ended up with
0.8 GB free, and no `plan` showed any of it coming.

After this, `library:` in reap's config makes the copy part of the run. `reap plan` says what would be copied, how big it is
and whether it fits. `reap apply` copies the system files before the apps are set up and the games after everything else.

reap still copies no game itself. It starts your copy tool, reads what the tool says, and checks that the two agree.

**What "one command" comes to.** One `reap apply` installs, sets up and starts the copy. It doesn't remove the second
`apply` a new handheld needs today: ES-DE, PPSSPP, ARMSX2, hakuX and Flycast make their own files only once you have opened
them and made their picks, and reap writes those files in the `apply` after. What changes is that this second `apply`
runs while the games are still copying, with the BIOS already in place, and not after a copy made by hand.

## The pieces

| piece | where | what it does |
|---|---|---|
| **A report** | copy-library | one command that says, as JSON and without copying: where each kind goes on this device, each folder's size, what is still to send, what it leaves out and why; or why it refuses |
| **`library:` in the config** | reap | which command starts the tool, which kinds to copy, how much to keep free; per system, which of your sets |
| **The tool's caller** | reap, a new unit `reap.library` | starts the tool for one device, reads the report into a closed schema, checks it against reap's own folders and systems, and works out from it whether each kind fits |
| **Two steps** | reap | `library files` (system files) before the settings step; `library games` (games, then artwork) as the last step |
| **The settings step, told what is coming** | reap | plans each app's system files from the files the first step will bring |
| **Outcomes as they happen** | reap's pipeline | each step's results are printed when it ends, so what is yours to do is on screen before the long copy starts |
| **A record of its own** | reap | the library's record and its lock are files beside `state.json`, which isn't written again once the long copy has started |

## The flow

```
reap plan
  └─ library files: asks the tool for a report on the system files, for every enabled system
       ├─ can't reach the library's machine ─► one note; the other steps plan as before
       ├─ the tool refuses (a set it doesn't have, two cards, its config) ─► a problem with its message; the library steps stop
       ├─ the tool and reap disagree on a folder or a system ─► a problem naming both; that kind isn't copied
       └─ a line: what is still to send, its size, where it goes
  └─ settings: system files planned as if the first step had run
  └─ library games: asks for a report on games and artwork, now that the settings step has said where ES-DE's artwork goes
       ├─ games don't fit ─► a problem: short by how much, the largest systems with their sets' sizes, the line that changes one
       ├─ artwork doesn't fit where ES-DE keeps it ─► a warning: not copied, and the line that moves it, if it fits elsewhere
       └─ lines: what is still to send, per kind

reap apply
  apps ─► grants ─► cores ─► library files ─► settings ─► obtainium import ─► library games
                              (minutes)        (your picks are listed here)     (hours; the device is yours meanwhile)
```

**Why two steps.** ARMSX2 can't finish its setup without a BIOS folder to pick, DuckStation wants its BIOS, and reap itself
gives RetroArch, Dolphin and Flycast their files from `BIOS/<system>/`. All of that is 0.4 GB and took 3 minutes on the RP5.
The games are 395 GB and nothing reap does needs them: an app is asked for a ROM folder, and reap makes that folder whether
or not it is full yet. So the small copy goes before the settings step and the long one goes last, after the Obtainium
import, which stays the last thing that opens anything on the screen.

**Why each step asks for its own report.** A step may read earlier steps' plans, never a later one's. Where the artwork
goes depends on where ES-DE's artwork folder is, which the settings step works out; so the artwork can only be asked about
after it. The two reports also let `set: none` leave a system's games out and keep its system files, which one selection
for every kind can't.

**Why the settings step is told what is coming.** In `apply`, a copy of a system file that `plan` didn't list fails with
`run plan again`. That rule is what makes `plan` the whole truth, and it stays. So `plan` has to list those copies before
the files are on the device: the report gives the name and size of every system file the first step brings, and the
settings step plans from the folder as it is plus those. Such a file can't be compared with one already in the app's
folder until it has arrived; `apply` compares it then, as it does now.

**What one `plan` can't know.** A file a core looks for only beside its games (MAME 2003-Plus's sets) is judged from the ROM
folder, and the report gives games as counts, not names. The first `plan` may carry a note for such a file that the `plan`
after the copy doesn't.

## What you write

```yaml
library:
  command: copy-library          # how to start your copy tool. Without this line nothing is copied
  copy: [games, system_files, artwork]   # the kinds; all three unless you say
  artwork: card                  # or internal. Left out: wherever ES-DE keeps its artwork
  keep_free: {card: 10, internal: 10}    # GB left free on each storage; these are the defaults

settings:
  folders:
    roms: card:ROMs              # the folders the tool fills; `card:` is the device's SD card
    system_files: card:BIOS

systems:
  sony_playstation: {library: {set: minimal}}   # which of your sets of this system's games
  snk_neo_geo_cd: {library: {set: none}}        # none of its games; its system files still come
```

- **`library.command`** is a command line: `copy-library` on your PATH, or `uv run --project <its checkout> copy-library`.
  No built-in profile sets it, so a config without `library:` behaves exactly as today.
- **Where your library is stays in copy-library's own config.** reap doesn't read that file and has no key for it.
- **Which systems** is decision 1. As recommended: the systems enabled for the device, so there is one list.
- **`set`** is copy-library's "variant": `minimal`, `best`, `tiny`, whatever your library names them. It merges through the
  waterfall, so a profile for a handheld with a 256 GB card picks smaller sets than one with 1 TB.
- **A system's games are whole or not there.** The tool copies a set, never part of one. A handheld with twelve PS2 games
  picked by hand, as the RP5 has, is asked for the rest of the set once PS2 is in the copy; `set: none` leaves it as it is.
- **`card:`** in a folder saves writing the card's id, which differs per card. Without it you write
  `/storage/1234-ABCD/ROMs`, and `plan` prints that path when the folders disagree. `device.storage` stays as it is, so
  saves and states stay on internal storage.
- **`folders.roms: none`** with games in `copy` is refused when the config loads: reap couldn't tell an app where they are.
- **`reap apply --no-library`** (and `plan`, `by-hand`) leaves both library steps out of a run, for the `apply` that only
  changes a hotkey.

## What `plan` and `apply` show

A new handheld with a 512 GB card:

```
  library          system files   20 systems, 0.4 GB -> /storage/1234-ABCD/BIOS
  copy             retroarch      3 files /storage/1234-ABCD/BIOS/sega_cd -> /storage/emulated/0/RetroArch/system   (once copied from your library)
  pick             armsx2         pick /storage/1234-ABCD/BIOS/sony_playstation_2 on its BIOS page
  …
  library          games          37 systems, 395.2 GB -> /storage/1234-ABCD/ROMs   (fits: 71.4 GB spare, keeping 10)
  library          artwork        23 systems, 18.9 GB -> /storage/emulated/0/ES-DE/downloaded_media   (fits: 76.1 GB spare, keeping 10)
  note             library: no games in your library for microsoft_xbox, sega_naomi, nintendo_pokemon_mini, nintendo_virtual_boy
  note             library: the games are copied last; what is yours to do can be done meanwhile
```

When the games don't fit, and the artwork has no room on internal storage either (the free space and the total are made up; the sets' sizes are
the ones copy-library's config notes):

```
  problem          library: the games need 431.2 GB; the card has 402.0 GB free, keeping 10: short by 39.2 GB. No games are copied
  note             library: the largest are sony_playstation_2 102.0 GB (its only set), sony_playstation 75.0 GB (tiny; minimal is 23.0 GB),
                   nintendo_gamecube 39.0 GB (minimal; best is 86.0 GB). A smaller set: systems.<system>.library.set; none of a system's games: set: none
  warning          library: artwork (18.9 GB) doesn't fit internal storage (12.1 GB free, keeping 10): not copied
```

- The system files are asked for by themselves, so they are copied and the apps get them even when the games don't fit.
- The artwork line says `It fits the card: library.artwork: card` only when the card has room for it after the games.
  Artwork on a storage of its own is copied whether or not the games fit; artwork that shares the games' storage waits for
  them.

`apply`, with each step's results printed as it ends:

```
  ok    library: system files for 20 systems copied in 3 min 1 s
  ok    retroarch: 3 files copied to /storage/emulated/0/RetroArch/system
  ok    armsx2: pick /storage/1234-ABCD/BIOS/sony_playstation_2 on its BIOS page
  …
  the games copy starts now: 395.2 GB. What is listed above is yours to do meanwhile. Ctrl-C stops it; the next apply goes on from there
  [4/37] roms sony_playstation_2 -> /storage/1234-ABCD/ROMs/ps2
    61.2 GB of 102.0 GB (60%), 84.1 MB/s
  …
  ok    library: games for 37 systems copied in 1 h 22 min
  ok    library: artwork for 23 systems copied in 6 min
```

The lines between are copy-library's own, passed through untouched: it draws its progress line only on a terminal, so reap
gives it the terminal and reads nothing from it. What happened is taken from the tool's exit code and a fresh report
afterwards, never from its text. When the report can't be had either (the cable is out), the outcome says only that:
`library: the copy stopped (exit 1) and reap can't ask what is left: run plan`.

A `plan` once everything is copied lists nothing for the library. A `plan` after an interrupted copy lists what is left:
`library  games  21 systems, 212.4 GB of 395.2 GB still to copy -> …`.

## How reap knows the copy is done

This is decision 2. As recommended: **it asks the tool, every time.** The report lists both sides, file by file, by name and
size, which is exactly how copy-library itself decides what to send when it is run again. So "done" means the same thing to
both tools, and reap keeps no second opinion that could go stale.

What follows from that, and is the cost of it:

- **It is as true about your library as about the device.** New games in the library, and a game you deleted on the
  handheld to make room, both show in the next `plan` as something to copy, and the next `apply` copies them unless you
  answer no, pass `--no-library`, or set that system's `set` to `none`.
- **Every `plan`, `apply` and `by-hand` takes one report longer.** The one number there is: `sizes` for the 41 systems,
  which reads only the library's side, took 45 s on 2026-12-23. A report reads both sides. Piece 2 measures it.
- **When the library's machine can't be reached,** `plan` doesn't fail. It says `library: couldn't reach your library
  (<the tool's message>): not checked. It last reported everything copied on 2026-12-25`, as a note, and the other steps
  go on. reap keeps the last report's summary for that line and for nothing else.
- **Anything else the tool refuses** (a set your library doesn't have, a second removable volume, a mistake in its config)
  is a problem with the tool's message, and the library steps stop. The report says which of the two it is.
- **With no ssh key for the library's machine,** each run asks its password, and an `apply` may ask a second time before
  the games: the tool lets its connection go a minute after it was last used.
- **Sizes, not contents.** A file of the right size with the wrong contents isn't noticed, by either tool.

## Space

- **reap does the arithmetic itself, from the report.** For each storage: what is free, less `keep_free`, less what is
  still to send, in the order system files, games, artwork. A kind that doesn't fit isn't started. copy-library's own check
  stays behind it, but can't be the only one: it compares each folder's total size on the two sides, so a card that holds
  an older set, or files of your own, in a folder reads as having room it doesn't have. That is the RP5's card.
- **`keep_free` is 10 GB on each storage unless you say.** copy-library's own setting leaves 1 GB on a card. reap never
  passes `--force`.
- **What that does and doesn't prevent.** It keeps reap's copy from being what fills a card. It doesn't stop ES-DE's own
  scraper from filling one, which is what took the RP5's card from 0.8 GB to nothing: that is why the artwork folder
  belongs on internal storage unless you say otherwise.
- **The sizes are the files' lengths.** A card formatted with large clusters takes more than that for many small files
  (tens of thousands of pictures can cost several GB). The 10 GB is what covers it; reap doesn't work the clusters out.
- **Games that don't fit are not copied at all:** the problem line says how short, names the largest systems with the set
  each takes and what its other sets measure, and the config line that changes one. Choosing what is left out is choosing
  another set, or `set: none`, for a system; `plan` again shows the new total. Sets are named by your library and a name
  says nothing of size, so the sizes are in the line.
- **Artwork is copied only for a device that has ES-DE,** installed or about to be. Without ES-DE, `plan` notes that it
  isn't copied.
- **Artwork goes where ES-DE looks for it:** its `MediaDirectory` if that is set, else `downloaded_media` in its data
  folder; on a handheld where ES-DE has never been opened, the folder it will use by default, `ES-DE` on internal
  storage, or your `apps.esde.data_folder`. The tool copies artwork whole or not at all.
- **When the artwork doesn't fit there** is decision 3. As recommended: `plan` says so, says where it would fit, and
  `library.artwork: card` (or `internal`) is the one line that moves it: reap points ES-DE's `MediaDirectory` at
  `<that storage>/ES-DE/downloaded_media`, with ES-DE closed, and the tool copies there. ES-DE keeps that key in a file it
  makes on its first run, so on a new handheld the artwork then waits for the `apply` after you have opened ES-DE, and
  `plan` says so.
- **An artwork folder the tool can't fill:** copy-library writes artwork only to `<a storage>/ES-DE/downloaded_media`. If
  ES-DE's is anywhere else, or you pick another data folder in ES-DE's setup than the one reap planned for, `plan` notes
  that the artwork isn't where ES-DE looks, and where it is. reap doesn't move it.

## Time

- **What you see:** the size before it starts, then copy-library's own lines: which system, how much of how much, and the
  speed. A slow line (the RP5's copy ran at 2 MB/s through a relay) shows there in the first minute, and Ctrl-C costs
  nothing. `plan` gives a time only when reap has the speed of an earlier copy to this device to go by.
- **Interrupted** (Ctrl-C, a cable, a sleeping computer): every finished file stays. The file being written is left short,
  under its own name, until the next run sends it again; until then ES-DE may list a game that doesn't start. reap ends the
  step with what a fresh report says is left, exit 1, and the next `apply` sends only what is missing. Ctrl-C is caught by
  reap for this step; copy-library ends it with a traceback today (change 5).
- **Nothing in the run waits for it.** It is the last step, so every app is installed and set before it starts. With
  `--all`, the next device does wait; that is the one cost of copying inside the run.
- **The second `apply`, while it copies.** The `apply` after your picks is run from another terminal while the first is
  still copying. Two things make that safe:
  - a lock, a file beside the device's state that names the copying process: a run that finds it leaves the library steps
    out with a note, and a lock whose process is gone is ignored and removed;
  - the device's `state.json` is saved before the long copy starts and not written again by that run. Today a run holds
    the state from its `plan` and writes all of it back after each step, so the copying run would end by undoing what the
    second run recorded. The library's own record is a separate file.
- **One transfer failing** doesn't stop the others, as in copy-library. reap's outcome names the systems that still have
  something to send, and the run exits 1.

## How the two tools stay in step

By checking at `plan` time, not by trusting. The report says where the tool would put every folder; reap compares that with
what it would tell the apps:

| the report's | must equal reap's | if not |
|---|---|---|
| system ids | reap's own ids (the same 49 today) | a problem naming the id; that system isn't copied |
| each games folder | `folders.roms` + the folder table's name for the system | a problem naming both paths; no games are copied |
| each system-files folder | `folders.system_files/<system id>` | the same, for system files |
| the artwork folder | where ES-DE's artwork folder is, or will be | a note; the artwork isn't copied |
| `keep_free` | `library.keep_free` | only if the tool can't take it on the command line: a problem naming the line in its config |

The folder names themselves still come from one place: reap's folder table is imported from copy-library's layout
(`reap-scan folders import`), and both read ES-DE's. The check is what tells you when one of them has moved on.

On the first run the usual disagreement is the card: the tool puts games on the card whenever there is one, and reap's
built-in `folders.roms` is `ROMs` on internal storage. `plan` then says
`library: copy-library puts games in /storage/1234-ABCD/ROMs and folders.roms is /storage/emulated/0/ROMs: set folders.roms
to card:ROMs`, and nothing is copied until they agree.

## What reap must never do

The spec's "Not doing" has "Downloading ROMs, BIOS, keys or firmware". This design keeps that line and says where it is:

- reap fetches no game, BIOS or artwork from anywhere, has no address for one, and holds no list of games or of BIOS
  hashes to go looking with.
- reap doesn't know where your library is. That is in your copy tool's config, which reap neither reads nor writes.
- reap doesn't ship, install or configure the copy tool, and no built-in profile turns `library` on.
- The only thing the step does is start the command you named, for the device you chose, and read its report.
- It never deletes or moves anything on the device for the library: no old set, no macOS file, no artwork. It never passes
  `--force`.

The spec line would read: "Downloading ROMs, BIOS, keys or firmware. Copying your own library from your own machine to your
own device is your copy tool's work, which reap can start."

| rule | enforced by |
|---|---|
| no `library` unless your config sets it | a test over the built-in data |
| nothing fetched for the library | a new test that `reap.library` doesn't import `reap.net` (the layer test alone would allow it) |
| never `--force`, never a delete | a test over the command lines the caller can build |
| copy-library's config unread | convention: nothing checks it |

## What it asks of copy-library

Each is yours to say yes or no to. Nothing is changed there without your word.

| # | change | needed for | without it |
|---|---|---|---|
| 1 | **A report as JSON:** `copy … --adb --rsync-dry-run --json` prints one document and no other text, also when it refuses. Most of it is what that command and `sizes --adb` work out already. New in it: artwork is listed even when the tool would leave it out for room; each chosen system's other sets are measured too; a refusal says whether a machine couldn't be reached or something is wrong | everything here | the design isn't built: reap would be reading text written for people to decide what to copy |
| 2 | **Several systems as one selector,** such as `nintendo_snes,sony_playstation_2` | decision 1 as recommended | a preset is named in reap's config instead, and `plan` notes where its systems differ from the device's |
| 3 | **`--keep-free-gb` and `--esde-dir` on the command line,** over `config/android.yaml` | `library.keep_free` and `library.artwork` per device | reap checks the report's values and names the line of `android.yaml` to edit; one value then serves every device |
| 4 | **macOS files on a device:** counted in the report, which is a new search of the device, and `clean --adb` removes them | a note in `plan` when a card that was once in a reader has them (the RP5's 9,522) | reap says nothing about them. It never deletes them itself either way |
| 5 | **Ctrl-C ends a copy with one line,** not a traceback | a clean stop of the long copy | the traceback is printed, and nothing else differs |

### The report's shape (change 1)

```json
{"format": 1,
 "device": {"serial": "…", "model": "…"},
 "storages": {"sd": {"root": "/storage/1234-ABCD", "free": 402000000000, "keep_free": 10000000000},
              "internal": {"root": "/storage/emulated/0", "free": 105000000000, "keep_free": 10000000000}},
 "transfers": [
   {"kind": "roms", "system": "sony_playstation", "storage": "sd", "to": "/storage/1234-ABCD/ROMs/psx",
    "set": "tiny", "sets": {"tiny": 75000000000, "minimal": 23000000000},
    "files": 266, "bytes": 75000000000, "send": {"files": 266, "bytes": 75000000000}},
   {"kind": "bios", "system": "sony_playstation_2", "storage": "sd",
    "to": "/storage/1234-ABCD/BIOS/sony_playstation_2",
    "files": 4, "bytes": 8500000, "send": {"files": 4, "bytes": 8500000},
    "names": {"<file>": 4194304}},
   {"kind": "media", "system": "nintendo_snes", "storage": "internal",
    "to": "/storage/emulated/0/ES-DE/downloaded_media/snes",
    "files": 2310, "bytes": 610000000, "send": {"files": 2310, "bytes": 610000000}}],
 "not_copied": [{"kind": "roms", "system": "microsoft_xbox", "reason": "no source ROMs"}],
 "macos_files": 0}
```

A refusal, in place of all that: `{"format": 1, "refused": {"why": "unreachable", "message": "…"}}`, where `why` is
`unreachable` (the library's machine, or the device) or `refused` (everything else).

- `files` and `bytes` are what the library holds for that folder; `send` is what the device lacks or holds at another size.
- `names` is given for system files only: every file wanted, with its size, for the settings step.
- It names no folder on the library's machine. The exact fields are settled when it is built, in copy-library's own words.

## What reap records

A file of its own beside the device's `state.json`:

```json
{"asked": "2026-12-25T21:40:03",
 "kinds": {"system_files": {"left": 0}, "games": {"left": 212400000000}, "artwork": {"left": 0}},
 "speed": 84100000}
```

It is read for two lines only: the note when the library can't be reached, and a time in `plan`. The lock is another file
beside it. `state.json` itself gains nothing, and no format number is raised.

## The pieces in build order

| # | piece | where | size | depends on |
|---|---|---|---|---|
| 1 | The JSON report (change 1), and changes 2 to 5 as you say | copy-library | medium | your yes |
| 2 | `library:` in the config with its validation; the tool's caller and the report's schema; the checks that the two agree; the fit arithmetic; `reap doctor` says whether the command starts; `--no-library`. `plan` lists the copies; `apply` doesn't copy yet. The report's time on the real library is measured here | reap | medium | 1 |
| 3 | The `library files` step, and the settings step planning from the files to come | reap | medium | 2 |
| 4 | The `library games` step: last in the order, the terminal handed to the tool, outcomes printed as each step ends, Ctrl-C, the lock, the record of its own, and `state.json` not written after the copy starts | reap | medium to large | 2 |
| 5 | Space: the lines for what doesn't fit, `systems.<system>.library.set`, `library.artwork` and ES-DE's `MediaDirectory` | reap | medium | 2; change 3 for per-device values |
| 6 | `card:` in a folder | reap | small | nothing; can be left out |

Each piece changes `docs/spec.md` first (a feature 15, and the "Not doing" line), then a new `docs/topics/library.md`, and
`docs/architecture.md`: the new code goes in the layer table, and the two steps in the step table. Where it sits is
settled in piece 2's plan. The constraint: the settings step reads the first step's plan, and the last step reads from the
settings step's plan where ES-DE's artwork folder is, so the two steps sit on either side of the settings step.

After piece 4 the copy is part of the run. Pieces 5 and 6 make what doesn't fit, and one config for several handhelds, easy.

## The user's answers (2026-12-25)

Given on selection cards; the words are the option each picked.

| # | asked | answered |
|---|---|---|
| 1 | which systems' games reap copies | "The systems reap sets up (Recommended)" |
| 2 | how a later run knows nothing is left to copy | "Ask copy-library every run (Recommended)" |
| 3 | what happens when the artwork doesn't fit where ES-DE keeps it | "plan says so; I choose (Recommended)" |
| 4 | where the long copy goes in a run | "BIOS first, games last (Recommended)" |
| 5 | the report as JSON, and several systems in one run, in copy-library | "Yes, both (Recommended)" |
| 5 | the three optional changes to copy-library | "Free space and artwork storage as options, macOS files on a handheld, A clean stop on Ctrl-C" |

On 2026-12-26 piece 2 measured a report at 4 to 7 minutes, and decision 2 went back to the user as "What it leaves open" says. They
kept it: "Every run, but faster". reap goes on asking on every run, and copy-library's report is to be made faster.

So all five changes in [What it asks of copy-library](#what-it-asks-of-copy-library) are to be made when this is built, and
every "as recommended" above is the design. `library.preset` and `--check-library`, which belong to the answers not taken,
are not built.

## Decisions that are yours

The options as they were put, kept for the reasons and the costs.


1. **Which systems' games are copied.**
   - **Recommended: the systems enabled for the device.** One list decides what a handheld runs and what it holds; sets
     are chosen per system in reap's config, per device where that matters. **Cost:** change 2 in copy-library, and the two
     smaller sets your preset `up-to-gamecube-ps2` picks for a 512 GB card are written again in reap's config.
   - Or: a copy-library preset named in reap's config (`library.preset`). No change 2. Two lists then say what a handheld
     has, kept alike by hand; `plan` notes each system one has and the other doesn't (the preset has PICO-8 today).
2. **How reap knows the copy is done.**
   - **Recommended: ask the tool on every run.** Always true, against the library and the device, with nothing remembered.
     **Cost:** every `plan`, `apply` and `by-hand` takes a report longer (45 s is the one number so far, for half of what a
     report reads; piece 2 measures it); the library's machine has to be reachable for the check (otherwise one note);
     with no ssh key each run asks its password; and every `apply` copies whatever is new in the library or missing on
     the device, a game you deleted there included, unless you pass `--no-library`.
   - Or: remember a finished copy, and on later runs look only at the device (same card, the folders still there, no
     fewer files than recorded). Fast, and works away from the library. It doesn't see new games in your library until you
     ask (`reap plan --check-library`), and it is a second idea of "done" that can be wrong.
3. **When the artwork doesn't fit where ES-DE keeps it.**
   - **Recommended: `plan` says so and names the line that moves it.** Where 19 GB lands is something you wrote, the same
     on every run. **Cost:** on a device where it doesn't fit, one more line in the config and one more `plan` before the
     artwork is copied; nothing has been copied by then, so no time is lost.
   - Or: reap puts it on the other storage by itself when it fits there, and says so. One step fewer; where the artwork is
     then depends on what was free that day.
4. **Where the long copy sits.**
   - **Recommended: system files before the settings step, games and artwork last.** Every app is set up in the first
     minutes, and you make the picks while the games copy. **Cost:** the settings step has to plan from files that aren't
     there yet (piece 3); the first `plan` may carry a note about a file beside the games that the next one doesn't; and
     the second `apply` runs beside the copy, which is what the lock and the state file's change are for (piece 4, the
     largest).
   - Or: everything copied before the settings step. Simpler: no planning ahead, no second run beside a copy. But the
     apps' settings and your picks wait behind hours of copying, and an interrupted copy stops the run before any app is
     set.
5. **The changes to copy-library,** each yes or no (the table above).

Decided here, small enough to change in the config: 10 GB kept free on each storage; `library.command` as a command line;
`--no-library` as the way to leave the copy out of one run.

## What it leaves open

- **How long a report takes** for 41 systems against the real library. If it is minutes, decision 2's other answer looks
  better; piece 2 measures it before anything rests on it.
- **Whether a handheld that goes to sleep stalls an hours-long copy.** No device has shown either way: the RP5 was kept
  awake for other reasons. The first real copy shows it. If it stalls, reap would keep the device awake while plugged in
  for the length of the copy and put the setting back.
- **A card that gives wrong sizes.** On the RP5, with the card at 0 KB free, a file's size and contents were sometimes
  another file's until the card was remounted. A report read then could ask for a file again or miss one. Keeping 10 GB
  free is the only thing here that bears on it, and whether a full card is what causes it isn't known.
- **Old sets and stray files.** A copy never deletes, so a device that held a bigger set keeps it, and it counts against
  the room. `copy-library leftovers` lists them; reap doesn't call it.
- **copy-library isn't published.** reap's docs would describe a `library.command` nobody else can get. Publishing it, or
  describing the report so another tool could give it, is yours to decide when reap is released.
- **copy-library's paths no real run has covered:** a device with no card, artwork on the card (`esde_dir: sd`), artwork
  that doesn't fit, wireless debugging. `library.artwork: card` is the first to use the second.
