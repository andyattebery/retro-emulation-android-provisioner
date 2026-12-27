# Copying your library

reap can have your own copy tool copy your library to a device: your games, your system files and ES-DE's artwork, from the
machine your library is on. `reap plan` lists those copies with their sizes and whether they fit. `reap apply` copies the system
files before it sets the apps up, and the games and the artwork as the last thing in the run.

reap copies no game itself and doesn't know where your library is. It starts the command you named, for the device you
chose, and reads the report it prints. The tool is copy-library, or any other that prints [the report](#the-report).

## What you write

```yaml
library:
  command: copy-library                  # how to start your copy tool; without this line nothing is asked or copied
  copy: [games, system_files, artwork]   # the kinds; all three unless you say
  artwork: card                          # or internal; left out, wherever ES-DE keeps its artwork
  keep_free: {card: 10, internal: 10}    # GB left free on each storage; these are the defaults

settings:
  folders:
    roms: card:ROMs                      # the folders the tool fills; `card:` is the device's SD card
    system_files: card:BIOS

systems:
  sony_playstation: {library: {set: minimal}}   # which of your library's sets of this system's games
  snk_neo_geo_cd: {library: {set: none}}        # none of its games; its system files still come
```

- **`library.command`** is a command line, split into words as a shell splits one: `copy-library` on your `PATH`, or
  `uv run --project ~/copy-library copy-library`. A word that starts with `~` is under your home folder. Nothing else a shell
  does is done: no variables, no pipes. On Windows, write a path with `/`.
- **`library.copy`** lists the kinds: `games`, `system_files`, `artwork`. An empty list, `[]`, copies nothing: a profile turns
  the copy off with it for the devices it matches.
- **`library.keep_free`** is in GB of 1,000,000,000 bytes, 0 or more. The built-in 10 GB covers what the sizes leave out: they
  are the files' lengths, and a card formatted with large clusters takes more than that for many small files.
- **`library.artwork`** puts ES-DE's artwork on that storage ([Where the artwork goes](#where-the-artwork-goes)).
- **Which systems:** those enabled for the device. One list decides what a handheld runs and what it holds.
- **`systems.<system>.library.set`** picks a set by the name your library gives it. Left out, it is the one your copy tool's own config picks. A
  profile for a handheld with a small card can pick smaller sets than one with a large card. A name your library doesn't have is refused by
  the tool: `plan` shows its message, and no games or artwork are copied until it is right.
- **`set: none`** leaves the system's games out, and with them its artwork. Its system files still come, and what is on the device stays: it
  is the value for a system whose games you picked by hand, since a set is copied whole or not at all.
- **`library` merges through the waterfall** like every other key ([configuration.md](configuration.md#merging)). The built-in
  data has none, so a config without it never starts a command.
- **`card:`** in the two folders the tool fills stands for the device's SD card, so one config serves handhelds with different cards
  ([settings.md](settings.md#a-folder-on-the-sd-card)). Everything below goes by the path it comes to.
- **`folders.roms: none` with `games` in `copy`** is an error: reap couldn't tell an app where the games are.
- **`--no-library`,** on `plan`, `apply` and `by-hand`, leaves the library out of one run.

## The steps

| step | where in the run | does |
|---|---|---|
| `library files` | before the settings step | copies the system files |
| `library artwork` | after the settings step, before the Obtainium import | asks about the games and the artwork, and points ES-DE at [`library.artwork`'s folder](#where-the-artwork-goes) |
| `library games` | last, after the Obtainium import | copies the games, then the artwork |

*Why two copies:* the apps need their system files to be set up, and those are small. The games are large, and nothing else in a run
needs them. *Why each has a report of its own:* where the artwork goes depends on where ES-DE's artwork folder is, which the
settings step works out.

For each copy:

1. reap starts the tool for this device and reads the report.
2. It checks that the tool and reap [agree](#how-the-two-tools-stay-in-step) on the folders.
3. It works out whether each kind [fits](#space).
4. It lists a line for each kind that has something left to copy, and `apply` has the tool copy it.

```
  library          system files   20 systems, 412.3 MB -> /storage/1234-ABCD/BIOS   (fits: 391.6 GB spare, keeping 10)
  library          games          37 systems, 320.2 GB -> /storage/1234-ABCD/ROMs   (fits: 71.4 GB spare, keeping 10)
  library          artwork        23 systems, 18.9 GB -> /storage/emulated/0/ES-DE/downloaded_media   (fits: 76.1 GB spare, keeping 10)
  note             library: no games in your library for microsoft_xbox and sega_naomi
  note             library: `apply` copies the games and artwork last; what is yours to do can be done meanwhile
```

- **Part of a kind already there:** `21 systems, 212.4 GB of 395.2 GB still to copy -> …`.
- **How long the games take** is in their line once reap has copied 1 GB or more of them to this device in one go, at the speed it saw then:
  `…; about 1 h 19 min at the last copy's 84.1 MB/s)`.
- **Everything there:** no line. reap asks the tool on every run, so "done" means what the tool
  means by it: every file is there by name and size. New games in your library, and a game you deleted on the device, are both
  listed, and the next `apply` copies them. A file of the right size with the wrong contents isn't noticed.
- **When the library couldn't be checked,** `plan` ends with `nothing else to do` where nothing else is left, never with `nothing to
  do`, and `by-hand` lists the library as something to check, unless that is because a copy is running.

## The system files

`apply` starts your copy tool for the system files of every enabled system, after the cores and before the settings step. They are asked
for by themselves, so they are copied, and the apps get them, even when the games don't fit.

- **What happened,** the terminal and the lock are as in [the long copy](#the-long-copy). When some files are left behind, the outcome is a
  failure that names the systems, and the run goes on: the apps get what did arrive.
- **Ctrl-C** ends the run there, before any app is set up.
- **A second `plan`** lists nothing for them: they are there by name and size.
- **Wait for this copy before you start another run.** What is safe [beside the long copy](#a-second-run-beside-the-copy) isn't beside
  this one: the run still has the apps to set up, and `state.json` to write.

**What `plan` counts on.** The settings step works out what each app gets from your system files, and `apply` makes no copy that `plan`
didn't list. So `plan` goes by your folder as it will be: what is on the device, and every file the step is to bring, by the name and the
size the report gives. A file that is on the device at another size counts at its new one.

```
  library          system files   20 systems, 412.3 MB -> /storage/1234-ABCD/BIOS   (fits: 391.6 GB spare, keeping 10)
  copy             retroarch      3 files /storage/1234-ABCD/BIOS/sega_cd -> /storage/emulated/0/RetroArch/system   (once copied from your library)
  pick             armsx2         pick /storage/1234-ABCD/BIOS/sony_playstation_2 on its BIOS page
```

- **`(once copied from your library)`** ends the line of a copy whose files are on their way. Where only some are:
  `(2 of them once copied from your library)`. In `reap by-hand` it ends a pick of a folder with files on their way to its top, where
  the app looks, since that pick has to wait.
- **Only what the step is to copy counts.** Where the system files don't fit, the tools disagree on their folder, or the library couldn't
  be asked, the settings step goes by the folder as it is.
- **A file cut short stays out of the apps.** A copy that stops, as when the card is full, leaves the file it was at under its own name, and in an
  app's folder that one would keep the whole one out. So where the report says files are left, one on the device at another size than your
  library's doesn't count: not in `plan` when it won't be copied again now, which a note says, and not in `apply` once the copy is over. A run that
  gets no report can't tell, and goes by the file.
- **A file on its way can't be compared** with one that has its place in an app's folder. One of another size is another file, and gets the
  note it would get once it is there ([writing.md](writing.md#system-files)). For those of the same size `plan` says that it can't tell
  yet, and the next `plan` compares them. Either way nothing is written over.
- **In `apply`** the settings step looks at the device again. A copy or a pick the plan listed whose files didn't all arrive whole
  fails with `run plan again`. So does a copy the plan didn't list, as when the library got a new file in
  between. When another run holds the lock by then, the files are that run's to bring, and what waits for them here fails the same way.
- **What `plan` can't know:** a file a core looks for only beside its games is judged by the ROM folder, and the report gives games as
  counts, not names. The first `plan` can carry a note for such a file that the `plan` after the games are copied doesn't.

## The long copy

The `library games` step starts your copy tool for the games, then for the artwork. Everything else in the run is done and
printed by then:

```
THOR0001:
  ok    esde: pick /storage/1234-ABCD/ROMs as its ROM folder
  the games copy starts now: 395.2 GB. What is listed above is yours to do meanwhile. Ctrl-C stops it; the next apply goes on from there
  [your copy tool's own lines]
  the artwork copy starts now: 18.9 GB. Ctrl-C stops it; the next apply goes on from there
  [your copy tool's own lines]
  ok    library: games for 37 systems copied in 1 h 22 min
  ok    library: artwork for 23 systems copied in 6 min 4 s
```

- **The tool has the terminal** while it copies: its lines go straight there, and it can ask you something, such as a password.
  reap reads none of it.
- **What happened** comes from the tool's exit code and a new report on the kind that was copied, which takes as long as the one
  before it. A kind is copied when that report has nothing of it left to send, whatever the exit code. A system that was to be copied and
  that the new report leaves out counts as left, and the line asks whether the library's disk is still mounted.
- **Something left** is a failure, and `apply` exits 1. One transfer that fails doesn't stop the others, so the line names the
  systems: `library: the games copy ended (exit 1) with 4.2 GB left for sony_psp: the next apply goes on from there`.
- **No report to be had,** as when the cable is out: `library: the games copy stopped (exit 1) and reap can't ask what is left: run
  plan`. The artwork then isn't started. Where the tool ended with exit 0, that line isn't a failure but something to check.
- **reap doesn't ask again before it copies:** the tool works out for itself what the device lacks, and looks at the room again.

**Ctrl-C** stops the copy: the tool ends itself, and reap then asks what is left, which a second Ctrl-C leaves out. Every finished
file stays. The one being written is left short under its own name until a copy sends it again. The run ends there, with
exit 1 where anything of the library is left to copy: no artwork, and under `--all` no further device. reap names what it didn't get to. A cable that comes out ends the copy too, and the
next `apply` goes on from there the same way.

*Why the whole run:* it is what Ctrl-C does everywhere else, and a run that went on would start the next device's copy.

### A second run beside the copy

Some apps make their files only after you've opened them, and the `apply` after that writes to them. That `apply` can run from
another terminal while the first is still copying:

- **The copying run holds a lock,** `library.lock` beside the device's `state.json`. A run that finds it held leaves the library's
  steps out, asks the tool nothing, and says so: `library: reap is copying to this device now (begun by process 4711 at 21:40): left out of this run`.
  An `apply` whose plan was made before the copy began says the same when it gets to the games, and leaves them to the other run.
- **It is the operating system's lock on the file,** which goes when the process does. A run that was killed never blocks the next, and the
  file itself means nothing: it stays where it is. The tool holds it with reap, so a tool that goes on after reap was killed still counts, but for on
  Windows, where only reap holds it.
- **`state.json` isn't written by the copying run** once the copy has begun, so what the second run records there stays.

## Where the artwork goes

ES-DE looks for its artwork in one folder, and the copy goes there:

1. its `MediaDirectory`, where that is set, by your config (`apps.esde.raw`) before ES-DE's own file;
2. else `downloaded_media` in its data folder: where that folder is, or where it will be once you have picked it;
3. on a device where ES-DE has never been opened, that is `ES-DE` on internal storage, or your `apps.esde.data_folder`.

**A device without ES-DE** gets no artwork, and `plan` notes that. Nor does one with an ES-DE that reap isn't setting up: reap doesn't know where
that one looks, and the note says how to have reap set it up.

**`library.artwork: card`** (or `internal`) keeps the artwork on that storage. The `library artwork` step sets `MediaDirectory` to
`ES-DE/downloaded_media` there, the one folder on a storage your copy tool puts artwork in, and the last step has it copied to it:

```
  set              esde           es_settings.xml          MediaDirectory                 '' -> '/storage/1234-ABCD/ES-DE/downloaded_media'   (library.artwork)
  library          artwork        23 systems, 18.9 GB -> /storage/1234-ABCD/ES-DE/downloaded_media   (fits: 52.5 GB spare, keeping 10)
```

- **Where ES-DE looks there already,** nothing is written.
- **Only where the artwork is about to be copied there, or is there already.** Where it doesn't fit, waits for the games, or the library couldn't be asked,
  ES-DE keeps the folder it has, with what is in it. *Why a step of its own:* the settings step plans before reap knows that.
- **ES-DE is closed for it** ([writing.md](writing.md#closing-an-app)), so it comes before the Obtainium import, whose dialog nothing may cover, and before the
  games: hours later you may be using ES-DE. Until the games are done and the artwork follows, ES-DE shows none; where a copy is stopped before that, until the
  `apply` that finishes it.
- **Where the key can't be written,** the games are copied and the artwork isn't, since ES-DE wouldn't find it. The same goes for a `MediaDirectory` under
  `apps.esde.raw`. And where reap can't read ES-DE's file, it can't tell where ES-DE looks: no artwork is copied, and a note says so.
- **On a new device it takes another `apply`,** after you have opened ES-DE, which makes the file that holds the key. The same goes while ES-DE's data folder, which
  has that file, is still to be picked. Until then the artwork waits, and `plan` says so. The games don't wait.
- **Artwork in the old folder stays there,** and ES-DE no longer sees it: `plan` warns how many items that is. reap moves none of it, and the copy brings your library's again. A
  `downloaded_media` in ES-DE's data folder does go along when `--move-files` moves that folder ([writing.md](writing.md#moving-files-when-a-folder-changes)).
- **`apps.esde.raw` with a `MediaDirectory` of its own** beats it, and `plan` notes that.
- **On a device with no card, or with two removable volumes,** `card` changes nothing in ES-DE and no artwork is copied. A note says why, and the rest
  of the plan goes on.
- **It goes with the artwork's copy:** where `library.copy` has no `artwork`, or with `--no-library`, reap leaves ES-DE's folder alone. Taking the line out
  again leaves it where it is.

**A folder the tool can't fill.** Where ES-DE looks anywhere else, as when you picked another data folder in ES-DE's setup than the one reap went by, no artwork
is copied. A note names both folders, says how much is in the tool's already, and, where there is room, gives the line that points ES-DE at it:

```
  note             library: artwork isn't copied: ES-DE looks in /storage/emulated/0/Frontend/downloaded_media, and your copy tool puts it in /storage/emulated/0/ES-DE/downloaded_media, where 18.9 GB of it is already. library.artwork: internal points ES-DE there
```

## What reap records

`library.json`, beside the device's `state.json`: for each kind, how many bytes the last report had left to send and when that was,
and the speed of the last games copy, in bytes a second.

```json
{"kinds": {"games": {"asked": "2026-12-25T21:40:03+00:00", "left": 212400000000}}, "speed": 84100000}
```

It is read for two lines only, the time in `plan` and the note when the library can't be reached. reap never takes it for what is on the
device. A file reap can't read counts as missing, and one it can't write is let be.

## The command reap runs

    <library.command> copy android / <system>,<system>,… --adb --rsync-dry-run --json --only <kind>…
        [--rom-variant <system>=<set>]… --keep-free-gb sd=<GB> --keep-free-gb internal=<GB> [--esde-dir sd|internal]

That asks for a report. The copy is the same command for one kind, without `--rsync-dry-run --json`.

- **`ANDROID_SERIAL`** in its environment names the device, as adb does, so another one plugged in is never the one asked about.
- **`--rsync-dry-run`** makes it a report: the tool connects to your library's machine and to the device, and writes to neither.
- **`--rom-variant`** goes with games, once for each system whose set you picked. The systems with `set: none` are left out of the list of systems, for games
  and for artwork.
- **`--esde-dir`** goes with artwork: the storage ES-DE's artwork folder is on.
- **A report's standard input is empty,** so it can't take the answer meant for reap. ssh asks for a password on the terminal itself.
  A copy has reap's own input and output.
- **There is no time limit.** The tool prints nothing for a report until it has listed both sides, so reap says on standard error that it is
  asking. That can take minutes when the library's machine hasn't read those folders lately. A machine that doesn't answer takes
  as long as ssh takes to give up, which can be over a minute.

reap's words and the tool's differ, and only the caller knows the tool's:

| in reap | in the tool |
|---|---|
| `games`, `system_files`, `artwork` | `roms`, `bios`, `media` |
| `card`, `internal` | `sd`, `internal` |
| a set of a system's games | `variant`, `variants` |

## The report

One JSON document on standard output. copy-library's own `docs/report.md` describes it field by field. reap reads format 1, by
a closed schema: a field missing, one too many or one of the wrong type refuses the report, and so does another format. What
reap goes by:

- **`storages`:** each storage's root and what is free on it;
- **`transfers`:** for each kind and system, the folder it goes to, its files and bytes, how many are still to send, for games
  the set and what the other sets measure, and for system files every file's name and size;
- **`not_copied`:** the systems left out, each with why;
- **`macos_files`:** how many files macOS left on the device.

What comes back in place of a report:

| what happened | what reap does |
|---|---|
| a refusal that says `unreachable`: your library's machine or the device couldn't be reached | a note with the tool's message, and what the last report had left: `It last reported everything copied on 2026-12-25`; nothing was checked, and the other steps plan as before |
| any other refusal: a set it doesn't have, two removable volumes, a mistake in its config | a problem with the tool's message |
| the command can't be started, ends with no report, or prints one reap can't read | a problem that says which |
| a report about another device, that names a system or a kind reap didn't ask about or says nothing of one it did, that has another set than the one you picked, or that keeps another room free than `library.keep_free` | a problem |

After any of these reap doesn't ask again in that run. Only the library stops: the run's other steps carry on.

**Folders missing from your library.** The report leaves out a folder your library's machine doesn't have, and says so. reap
notes which systems that is, but for artwork, which some systems don't have. When every folder of a kind is missing, that kind has
nothing to send and wasn't compared: reap says so and asks whether the library's disk is mounted, since that is what an unmounted
disk looks like. It never takes it for done. The kinds that are there go on.

## How the two tools stay in step

Each folder in the report is compared with the one reap goes by, equal by any of its names (`/sdcard`, another case):

| the report's | must be | if not |
|---|---|---|
| each games folder | `folders.roms`, then the system's folder in the folder table ([scanning.md](scanning.md#the-folder-table)) | a problem that names both; no games are copied |
| each system-files folder | `folders.system_files`, then the system's id | the same, for system files |
| each artwork folder | [ES-DE's artwork folder](#where-the-artwork-goes), then the system's folder | a note that names both; no artwork is copied |

- **The usual difference is the card:** the tool puts games and system files on the card whenever there is one, and reap's
  built-in folders are on internal storage. The problem names the line to write: `set settings.folders.roms to card:ROMs`. A folder you wrote
  with `card:` is named by its path and by what you wrote: `/storage/1234-ABCD/Games (card:Games)`.
- **A `folders.*` you set for one app** isn't compared: the tool fills the folders every app goes by.
- **A system the tool doesn't know** makes it refuse the whole list, naming the system.

## Space

reap does the arithmetic itself, from the report. For each storage: what is free, less `keep_free`, less what is still to send,
in the order system files, games, artwork.

- **A kind that doesn't fit isn't copied,** and no part of it is. For system files and games that is a problem that says by how
  much; for artwork, a warning.
- **For games the problem names the largest systems:** what each still has to copy, the set it takes, and what your library's other sets of it measure, since a set's name
  says nothing of its size. It names three, and up to six where three don't come to what is lacking. Pick another set for one, or `none`, and
  `plan` again shows the new total.
- **Games of a set you no longer copy stay on the device,** and count against the room: reap deletes nothing, and the report doesn't tell of them. Where
  the games don't fit, a note says so and names the tool's `leftovers`, which lists such files.
- **Where the artwork would fit on the other storage,** after the system files and games that are to go there, the warning says so, with the line that moves it.
- **Artwork on the games' storage waits for them:** when the games don't fit, or the tools don't agree on their folder, it isn't
  copied either. On a storage of its own it doesn't wait.

```
  warning          library: artwork (18.9 GB) doesn't fit internal storage (12.1 GB free, keeping 10): not copied. It fits the card: library.artwork: card
  problem          library: the games need 431.2 GB; the card has 402.0 GB free, keeping 10: short by 39.2 GB. No games are copied. The largest are sony_playstation_2 102.0 GB (best, its only set), sony_playstation 75.0 GB (tiny; minimal is 23.0 GB) and nintendo_gamecube 39.0 GB (minimal; best is 86.0 GB). systems.<system>.library.set picks another set, or `none` of a system's games
```

*Why not leave it to the tool:* copy-library checks the room too, by comparing each folder's total size on the two sides, so a
folder that holds an older set reads as having room it doesn't have.

## What reap never does

| rule | enforced by |
|---|---|
| no `library` unless your config has it | a test over the built-in data |
| nothing is fetched for the library | a test that `reap.library` doesn't import `reap.net` |
| never `--force`, never a command that deletes, and never a report without `--rsync-dry-run` | a test over the command lines the caller builds |
| the tool's own config is neither read nor written | convention: nothing checks it |

It deletes and moves nothing on the device for the library: no old set, no macOS file, no artwork. `library.artwork` changes where ES-DE looks, and nothing else. When the report counts files
macOS left, the games step notes how many and that the tool's `clean` removes them.

## `reap doctor`

Starts each `library.command` in your config with `--help`, and says whether it starts. It asks nothing of the library's
machine. A config with no command gets no line.
