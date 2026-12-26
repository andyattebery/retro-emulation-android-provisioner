# Copying a game library as part of a reap run: the design

## Status: Done
Started: 2026-12-25 18:15 CST · Updated: 2026-12-25 18:53 CST
The design view is written, reviewed and revised; the user made its five decisions and approved it for building
("Approved"). Nothing is built: this thread wrote the design only.

## Goal
A design view, `plans/2026-12-25-library-copy-design.md`, for the user's approval: how `reap apply` would call the user's
copy-library tool for games, BIOS and artwork, so that setting up a handheld is one command. No code in either repository.
The piece the user picked on 2026-12-25 as "Copy games from reap (design)" (`tasks/2026-12-22-gc-ps2-rp5.md`, Handover).

## Sources
- **copy-library** at `6dd7008` (2026-12-23, its newest commit, clean tree), read inside its repository only: `README.md`,
  `docs/spec.md`, `docs/layouts.md`, `config/android.yaml`, `config/system_presets.yaml`, and under `src/library/` the modules
  `copy_library.py`, `transport.py`, `storages.py`, `space.py`, `sizes.py`, `copy_plan.py`, `selection.py`, `programs.py`,
  `leftovers.py`, `exclusions.py`, `android_config.py`, `paths.py`, `clean.py`. Its git-ignored
  `tasks/2026-10-12-adb-transport.md` for what a real run has and hasn't covered. Paths marked `CL:` are in that repository.
- No command of copy-library's was run: every one but `copy --dry-run`, `presets` and `systems` connects to the machine that
  holds the library, to a device, or to both, and its `CLAUDE.md` asks for the owner's yes first. Nothing outside its
  repository was read: no library folder, no mounted card.
- reap: `docs/spec.md`, `docs/architecture.md`, `docs/topics/settings.md` (Folders), `writing.md` (The settings step, System
  files), `install.md` (Order of an apply, By volume), `cli.md`, `configuration.md` (Key reference); `src/reap/pipeline.py`.
- The records: `tasks/2026-12-22-copy-library-facts.md`, `tasks/2026-12-23-rp5-run.md`, `tasks/backlog.md` ("From the RP5 run").
- No device was used.

## What copy-library offers (at `6dd7008`)

### What it takes
- `copy-library copy <layout> <destination> <selector> [--device HOST | --adb] [--rom-variant S=V]... [--only PHASE]...
  [--dry-run | --rsync-dry-run] [--verbose] [--force]`; `sizes`, `presets`, `leftovers`, `check`, `clean`, `systems`
  (`CL:docs/spec.md:12-23`, `CL:src/library/copy_library.py:62-116`).
- **A selector is one thing:** `all`, one preset, or one system's id (`CL:src/library/selection.py:62-76`). No form takes
  several systems. `--rom-variant` is refused for a system the selector doesn't hold (`selection.py:35-38`).
- **Kinds:** `--only bios|roms|media`, repeatable; the order is always bios, roms, media (`CL:src/library/copy_plan.py:19`,
  `copy_library.py:78-79,135`).
- **Its config is found from its checkout**, not from an argument: `config/source_config.yaml` (where the library is, the
  host that holds it), `config/system_presets.yaml`, `config/android.yaml` (`CL:src/library/paths.py:10-16`). No flag or
  environment variable moves any of them, and no flag overrides a value in them.
- **Run as** `uv run copy-library …` inside the checkout, or `copy-library` on PATH after `uv tool install --editable .`,
  which still reads the checkout's config (`CL:README.md:23-25`). Python 3.12 or later (`CL:pyproject.toml:10`); reap is 3.11.
  A subprocess needs neither to match.
- **The preset** `up-to-gamecube-ps2`: reap's 41 systems and PICO-8, PlayStation and GameCube at their minimal sets
  (`CL:config/system_presets.yaml:143-171`). Measured 414.6 GB: 395.2 games, 0.4 BIOS, 18.9 artwork.

### How it reaches a device
- `--adb`: the one device adb sees, or the one `ANDROID_SERIAL` names; its own adb calls carry no `-s`
  (`CL:src/library/transport.py:272-275,322-355`). Refuses an unauthorized or offline device with what to do.
- Needs adb here; Android 7 or later and toybox's `tar`, `find`, `stat`, `du`, `df`, `mkdir` on the device; GNU tar or bsdtar on
  the machine that holds the library (`transport.py:382-410`). Each is checked before anything is copied.
- **Where each kind goes is its own rule:** games and BIOS on the SD card when there is one, else on internal storage
  (`CL:src/library/storages.py:49-59`); more than one removable volume is refused (`transport.py:303-319`). Artwork goes to
  `<storage>/ES-DE/downloaded_media/<ES-DE folder>` (`CL:layouts/esde.json:5`), on the storage `esde_dir` names in
  `config/android.yaml`: `internal` as checked in (`CL:config/android.yaml:8`). No flag chooses either.
- The destination argument is a folder under each storage's root (`/` for the roots) and must exist
  (`storages.py:40-46,68-74`). It makes each system's folder itself (`copy_library.py:225-226`).
- Each transfer is one stream: tar on the library's machine (over ssh when that is another machine), through this
  computer, into the device's tar (`transport.py:412-420`). One ssh connection a machine is shared for 60 s after its last use
  (`CL:src/library/programs.py:18-19`); with no key, a password is asked once per machine per run (`CL:docs/spec.md:122-132`).

### What it prints, and what it can say without copying
- **`copy --dry-run`:** contacts nothing; the header (selector, source, layout, destination, how many systems and transfers),
  the `Not copied` groups by reason, and each system's transfers as source -> destination (`copy_library.py:211-217`,
  `copy_plan.py:156-192`). Over adb it shows the storages as `<sd>` and `<internal>` and can't say whether anything fits.
- **`sizes <selector> --layout android`:** contacts the library's machine only; one row a system with its set, games, BIOS and
  artwork, and a total (`CL:src/library/sizes.py:18-72`). With `--destination / --adb` it also asks the device and prints one line
  a storage: `ROMs and BIOS -- Needs X; Y free on the SD card, keeping Z: fits, W spare.` or `short by W.`, and the same for
  `Media`, ending `No media is copied.` when it doesn't fit (`copy_library.py:270-285`, `storages.py:106-143`,
  `CL:src/library/space.py:31-38`). **It exits 0 either way** (`sizes.py:72`).
- **`copy … --adb --rsync-dry-run`:** connects to both, copies nothing, and lists each file a transfer would send, by name
  (`transport.py:448-451`). It leaves out artwork that doesn't fit, but doesn't print whether games and BIOS fit
  (`copy_library.py:219-224`).
- **A copy:** `Measuring the sources…`, the header, the fit lines, then `[n/m] phase system -> destination` before each
  transfer (`copy_plan.py:205-207`) and a progress line, `X of Y (Z%), R/s`, **only when its output is a terminal**
  (`transport.py:525-551`). It ends `Done in T: n of m transfers copied.`, the `Not copied` groups, and each failed transfer
  with why (`copy_library.py:241-255`).
- **Exit codes:** 0; 1 for a refusal (a config mistake, no device, doesn't fit) or any failed transfer
  (`copy_library.py:120-127,255`); 2 for an argument mistake. Nothing tells "doesn't fit" from the other refusals but the text.
- **Nothing is machine-readable:** no command has a JSON or other structured form (no `json` in `copy_library.py`, `sizes.py`
  or `transport.py`). `presets` prints each preset's count of systems, not the systems (`copy_library.py:301-309`).
- **The space check is by folder, not by file:** what goes into each destination folder less what `du` says the folder holds,
  never below zero (`space.py:13-28`). A folder holding other files of the same total size reads as needing nothing.

### How it resumes, and what it does with a file already there
- Per transfer it lists both sides with sizes and sends the files the device lacks or holds at another size
  (`transport.py:429-454`). A file there at the same size is left; contents are never compared (`CL:docs/spec.md:233-241,488-489`).
- **Interrupted:** the files a stream finished are kept. The one it was writing is left under its own name at a shorter
  length (the device's tar writes straight into the folder, `transport.py:420`), so the next run sends it whole again. Running
  the same command again is the way to resume (`CL:README.md:8-10`).
- A failed transfer doesn't stop the run; the others go on and the exit is 1 (`transport.py:435-440,452-454`).
- **It never deletes or moves** (`CL:docs/spec.md:233-241,486-487`). `leftovers … --adb` lists what a changed selection left
  behind and removes nothing (`CL:src/library/leftovers.py:17-69`).

### Space
- Each storage keeps `keep_free_gb` free: as checked in, **1 GB on the card** and 10 GB on internal storage
  (`CL:config/android.yaml:12-14`, `storages.py:122-123`).
- Games and BIOS that don't fit are refused before anything is copied; `--force` copies anyway (`copy_library.py:219-222`).
- Artwork gets what is left on its storage, all of it or none: `no room for media`, and the games are copied either way
  (`storages.py:128-143`, `CL:docs/spec.md:104-107`).
- What it leaves out for size is a set: `--rom-variant <system>=<set>`, or a preset's `rom_variants`
  (`CL:docs/spec.md:52-62`); `copy-library systems --variants` lists each system's sets.

### macOS files
- `._*`, `.DS_Store` and the like are never sent, from any source (`CL:src/library/exclusions.py:14-25`), and the stream runs
  with `COPYFILE_DISABLE=1` (`transport.py:416`). So a copy over adb puts none on a device: the RP5's 9,522 were on the
  card from an earlier life in a card reader.
- `clean` removes them from a folder on this computer only (`CL:src/library/clean.py:49-57`). Nothing of copy-library's lists or
  removes them on a device.

### What no real run of it has covered
Its own record (`CL:tasks/2026-10-12-adb-transport.md`, "Open / blocked"): a device with no card, `esde_dir: sd`, artwork that
doesn't fit, wireless debugging, a library on this computer. One system was copied to a Nova with a card and checked file by
file; a second run sent nothing in 2 s. The RP5 run then copied BIOS (20 transfers, 3 min) and about 43 GB of games through it.

## What reap has that the design builds on
- The steps and their order live in `pipeline.default_steps`; a step plans from the device as it is plus what earlier steps
  plan (`docs/architecture.md`, Steps). `apply` prints a device's outcomes once, after its last step
  (`src/reap/pipeline.py:84-103,127-131`, `src/reap/commands/plan_apply.py:59-60`).
- The settings step copies system files from `folders.system_files/<system id>/` into RetroArch, Dolphin and Flycast, and
  lists picks for the apps that take a folder; in `apply` a copy the plan didn't list fails with `run plan again`
  (`docs/topics/writing.md`, System files; The settings step).
- reap creates each folder it asks an app to pick, so an empty ROM folder is there for the pick (`docs/spec.md`, feature 14).
- ES-DE's stored scan has its artwork folder as a place: `downloaded_media`, in its data folder, moved by the key
  `MediaDirectory` in `es_settings.xml` (`src/reap/data/apps/esde.scan.json:10,283`).
- `folders.roms` and `folders.system_files` on a card are written with the card's id, `/storage/1234-ABCD/ROMs`
  (`docs/topics/settings.md:194-196`). Nothing in a config says "the card" without it.
- `reap apply` flags that redo a recorded thing: `--reimport`, `--reinstall-cores` (`docs/topics/cli.md`).

## The review (a fresh Opus subagent, 2026-12-25)
It read the design against copy-library's code and reap's docs and code, with no program run. Each finding was checked
here before it was applied. What held, and what the design does about it:

| finding | checked against | the design now |
|---|---|---|
| "A card is never filled" wasn't true: copy-library's fit check is by folder, what it sends is by file | `CL:src/library/space.py:13-28`, `transport.py:441` | reap works the fit out itself from the report's per-file figures; the tool's check stays behind it |
| one report before the settings step can't know where ES-DE's artwork goes | `docs/architecture.md`, Steps (a step reads earlier plans only); `CL:storages.py:49-59` | each library step asks for its own report; this also lets `set: none` keep a system's BIOS |
| a second `apply` during the copy loses its records: a run holds `state.json` from its `plan` and writes it whole after each step | `src/reap/pipeline.py:71,102`, `src/reap/state.py:139-140` | `state.json` isn't written once the long copy starts; the library's record and lock are files of their own |
| "one command" overclaimed: five apps make their files only after a first run with a pick or a tap | `first_run` in `src/reap/data/apps/{armsx2,esde,flycast,hakux,ppsspp}.yaml`; `tasks/2026-12-23-rp5-run.md:52,159-160` | said plainly: the second `apply` stays, and runs beside the copy |
| any refusal would read as "can't reach the library" | `CL:copy_library.py:120-127` (every refusal is exit 1 and text) | the report has a refusal form that tells the two apart; a refusal is a problem, not a note |
| the example said artwork "fits the card" when the games had left it no room; PS2 was shown with a set it doesn't have | `CL:storages.py:128-137`; `CL:config/source_config.yaml:245-252` | examples corrected; sets shown with sizes, since a name says nothing of size (`tiny` is 75 GB, `minimal` 23) |
| "nothing new is measured" understated the report | `CL:exclusions.py:33-42`, `storages.py:140-143` | change 1 says what is new: artwork listed though it would be left out, the other sets measured, macOS files a new search |
| after a lost cable no fresh report can be had; Ctrl-C is a traceback in copy-library | `CL:copy_library.py:123-127` | the outcome says so; change 5 |
| the 1 GB reserve didn't cause the RP5's full card: games were picked one by one, then ES-DE's scraper filled it | `tasks/2026-12-23-rp5-run.md:142,162-165` | the claim is gone; the design says what `keep_free` does and doesn't prevent |
| the report's time is partly known: `sizes` alone took 45 s | `tasks/2026-12-22-copy-library-facts.md:194` | in decision 2's cost, with `by-hand` and the password |
| the architecture test doesn't keep `reap.net` out of a new unit | `tests/test_architecture.py` (imports must point down; `reap.net` is layer 1) | a new test is named |
| not handled: a hand-picked part of a system; no way to `apply` without the copy; ES-DE not installed or never opened; `folders.roms: none`; a lock left by a crash | `src/reap/data/defaults.yaml:122`; `docs/topics/settings.md:160-162` | each has a line: sets are whole or `none`; `--no-library`; artwork only with ES-DE, and waiting for its first run when moved; refused at load; a lock names its process |

Not applied: nothing. One thing it could not check and neither could I: how long a report takes on the real library.

## Decisions
(the design's own are in the plan; this section holds how the work was done)
- **The user's, 2026-12-25, on selection cards** (the words are the option picked; the plan has the table): the systems reap
  sets up decide whose games are copied; copy-library is asked on every run whether anything is left; when the artwork
  doesn't fit, `plan` says so and the user chooses; BIOS first, games last; "Yes, both" to the JSON report and several
  systems in one run in copy-library; and of the optional changes there, all three: "Free space and artwork storage as
  options, macOS files on a handheld, A clean stop on Ctrl-C".
- Decided without asking, as small and changeable in a config: 10 GB kept free on each storage; `library.command` as a
  command line; `--no-library` to leave the copy out of one run.
- copy-library was read, not run: its commands reach the user's library or a device, and both need their yes.
- Hostnames, paths on the library's machine, card ids and game titles are left out: this file is committed.

## Progress
- 2026-12-25 18:15 CST — read reap's spec, architecture, the settings and writing topics, the run's record and Handover, the
  copy-library facts and the RP5 run.
- 2026-12-25 18:20 CST — copy-library read at `6dd7008`; this file written.

- 2026-12-25 18:22 CST — design view written and committed (`5f88bd1`); a fresh Opus subagent set to review it.
- 2026-12-25 18:32 CST — the review's findings checked against the code and applied; the design revised throughout.

- 2026-12-25 18:48 CST — the user answered both cards; the answers are in the plan and above. Leftovers are in
  `tasks/backlog.md`.

- 2026-12-25 18:53 CST — asked whether the design is approved to build, the user answered "Approved".

## Open / blocked
- Building is approved and not started. It is the orchestration session's to start, piece 1 first, in copy-library. The
  pieces and their order are in the plan.
- What the design leaves open is in the plan's last section and, as lines, in `tasks/backlog.md`.
