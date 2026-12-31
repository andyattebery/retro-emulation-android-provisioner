# Setting Obtainium's GitHub token: a design view

**Status:** a proposal. Nothing is built, and the user hasn't approved it.
**Facts behind it:** `tasks/2026-12-31-obtainium-settings-research.md` ("the research"), read from Obtainium `v1.7.6`, the release reap
installs today. No device was used. Reviewed by a subagent that saw none of the conversation behind it (2 findings critical, 9
important, 10 minor) and revised to what it found; the research file lists what became of each.

## The answer first

**reap can set the token, by a file, with about five taps on the handheld.** It can't be done with no tap, and the import link reap
sends today can't carry it. reap can see afterwards that Obtainium took the file. It can't see the token itself.

It is the approved route for apps reap can't write (`plans/2026-12-25-private-apps-route-design.md`, "the approved design"): a file the app reads when you ask
it to, and another it writes that reap reads back. Of that design it needs piece 2 (built) and two facts that aren't built yet, `read` and `without`. It doesn't
wait for the rest of piece 3a, or for scripted taps. **It does wait for the ES-DE thread's secrets scheme,** which is being designed: only the scanner (piece 1) can start before that is
approved and built.

## What it is for

GitHub allows 60 requests an hour without a token and 5,000 with one. The pack has 75 GitHub entries, and Obtainium checks all of them, installed or not,
unless told otherwise. So one full check runs into the limit.

**The pack has a cure of its own,** which reap doesn't bring across today: its settings make Obtainium check only what is installed or track-only, once a day. That is
probably under 60 requests on most handhelds. A token still helps when you check by hand, install many apps at once, or have several handhelds behind one
internet address, since the 60 are counted for the address. The same file carries both (decision 4).

Typing a token on a handheld is 40 to 93 characters. After this, you put it in the config once.

## What you write

```yaml
obtainium:
  import: true
  github_token: …     # a secret, written the way the ES-DE thread's scheme says
```

- **One new key.** Without it everything stays as it is today: the link, one tap, no settings.
- **It merges through the waterfall.** One handheld's profile can have another token, or `none`. A handheld you give away shouldn't carry yours.
- **`none`** means no token for this handheld. If reap handed one to it before, the file is offered once more, to clear it. Otherwise nothing is asked.
- **Taking the key out** leaves the token in Obtainium, as with every setting reap stops managing.
- **With `obtainium.import: false`** the token still goes, in a file with no apps: that switch is about the pack.
- **`--reimport`** sends everything again by the file when a token is configured, by the link when none is.

## What you see

A new handheld. `plan`:

```
  import           pack v9.0.0, your GitHub token and the pack's own settings into Obtainium, from a file you pick there
                   (about 5 taps, and 3 more the first time Obtainium opens)
                   not sent to this device before
```

`apply`, as its Obtainium step:

```
  in Obtainium: Settings > Import/export > Obtainium import, then pick reap-obtainium.json in Download
  waiting up to 5 minutes. The file holds your token, and reap removes it when the wait ends
  ok    Obtainium took the import: pack v9.0.0's 84 apps, the pack's settings and your GitHub token
  ok    reap-obtainium.json is out of Download
```

A handheld that has the pack already, or a token you changed in the config:

```
  import           your GitHub token into Obtainium, from a file you pick there (about 5 taps)
                   not sent to this device before          (or: changed in your config)
```

- **If the time runs out,** the file is removed, the run exits 2, and the next `plan` lists the line again.
- **Ctrl-C** removes the file and ends the whole run, as it does everywhere else. With `--all`, each handheld has its own wait.
- **The three extra taps** are Obtainium's own first start: two notices and Android's question about notifications. Today's link has them too.
- **The token never shows:** `plan`, `config show`, `by-hand` and every error say `(secret)`.

## The flow

```
reap plan
  ├─ no token to hand over ─► the link for the pack, as today
  └─ a token to hand over ─► one line for the file. It takes the pack's entries that are due too, so there is no link as well

reap apply
  marker recorded ─► file pushed to Download/reap-obtainium.json ─► Obtainium brought to the front ─► you tap
     ─► Obtainium imports, and about 2 s later writes its export ─► reap finds the marker in the export
     ─► the file is removed ─► recorded as taken
  whatever ends the wait (taken, time up, Ctrl-C, an error), the file is removed before the step ends
```

**What the file holds.** The pack file's own form, which Obtainium has to go on reading for the pack's sake:

```json
{"apps": [ … the pack's entries that are due, as published; empty when none are … ],
 "settings": {"github-creds": "…",
              "reap-import": "7f3a…",
              "exportDir": "tv-downloads:", "autoExportOnChanges": true, "exportSettings": 1}}
```

- Only the keys in the file change; every other setting stays.
- **`reap-import` is the marker:** a random value, new for each hand-over. Obtainium keeps keys it doesn't know and exports them, so the marker comes back only if this
  very file was imported. It stays in Obtainium's settings as one unused key.
- **The last three turn on Obtainium's own export** (decision 3). They are left out where Obtainium holds an export folder you picked, which Android's grant table shows; there
  reap looks for the marker in that folder, and changes nothing about your export.
- The pack's own settings go in too, on a new Obtainium only (decision 4). "New" means that reap has handed this install nothing yet, and its app list, before the
  import, is missing or holds Obtainium alone, which adds itself at its first start.
- If the file holds entries that are in the list already, Obtainium asks once more before it replaces them: one more Continue.

## How reap knows it worked

| what reap finds | it says |
|---|---|
| the marker of this hand-over, in an export | **taken.** The marker and the token are written by one loop with no waiting in it, so where one is, the other is |
| no marker, but an export can be read | not taken: the line stays in `plan` |
| no export it can read (you turned it off, Android 9 or older, an Obtainium before 1.7.0, your own folder without automatic export) | handed over, not seen: listed under `check` in `reap by-hand`, exit 2, as the link does today |

- **The pack's entries arriving proves nothing about the token:** they can come from an earlier link or the pack's own file. They count for the pack alone, as today.
- **The marker is recorded before the file is pushed.** So an import you finish after the time ran out is seen by the next `plan`.
- **An export is rewritten, deleted first, while Obtainium checks for updates.** reap looks again when it finds none, and reads every automatic export in the folder, since one from
  an earlier install can lie beside the new.
- **Asked again** when Obtainium was reinstalled (its `firstInstallTime`), or its data cleared (none of the entries reap saw arrive is in the list any more).
- **What it can't tell:** that you changed or cleared the token in Obtainium afterwards, or typed one yourself. That is yours, and a token reap saw taken isn't sent again until the config's
  changes. If you typed it yourself, leave `github_token` out of the config.
- **Whether GitHub takes the token** is something reap can check from the computer: `reap doctor` asks GitHub with each different token in your config, by a request of its own that never
  uses reap's `GITHUB_TOKEN`, and says how much is left or that GitHub refuses it. Obtainium itself goes on without a token that has expired, and doesn't say so.

## The token on its way

The secrets scheme is the ES-DE thread's (`tasks/2026-12-31-esde-settings-design.md` on its branch). This is what Obtainium needs of it:

1. **A value reap can hand to an app,** not only write into a settings file reap edits.
2. **A file on shared storage in the clear, for minutes.** Obtainium's picker reaches nothing else. While it is there, any app with access to all files can read it, and most emulators
   have that. The rule asked for: only a file reap made, only while `apply` waits, removed however the wait ends.
3. **A way back for a file that stayed,** after a pulled cable or a computer that went to sleep. reap records the file before it pushes it. A later `plan` lists `remove reap-obtainium.json (it holds
   your token)` as a change of its own, and `apply` does that first, before any other step. `plan` itself changes nothing.
4. **Never on a command line,** here or on the device: `ps` shows those. The token moves inside files only.
5. **Never in an error.** reap's adb errors quote what a failed command printed, so the step replaces them, as the reading of the app list does.
6. **Knowing it changed, without keeping it:** `plan` has to tell "the config's token is another one than the one I handed over". What reap may record for that is the scheme's to say.
7. **A read-back that may hold it.** If you set Obtainium's export to include everything, the token is in the export. reap drops every key ending in `-creds` as it reads, before anything can print or
   record it.
8. **Set in the config but not to be had** (an unset variable, say) is a problem line, never an empty token, which would clear the one in the app.

A copy stays in Obtainium's private cache after the pick, as Android's file pickers leave them. Other apps can't read it. Where a handheld backs up to a Google account, the
token goes with Obtainium's settings, however it was put there.

## Decisions for you

Asked on cards; the recommendation is first in each.

1. **How the token gets in.**
   - **The file (recommended).** About five taps for each handheld, and again when the token changes. It goes where Obtainium keeps its own, so it covers every app you add, and you can change it in
     Obtainium. Cost: the taps, and the token in a file in Download while you make them.
   - **Inside every pack entry, by today's link.** No extra tap. But 75 copies that Obtainium shows nowhere and you can't clear there, readable over adb for good, and nothing for apps you add yourself.
   - **By hand.** `plan` lists `Settings > Source-specific > GitHub access token` once, and you type it. The token isn't in reap's config at all.
2. **Which token.**
   - **One of its own (recommended):** `obtainium.github_token`, never filled in from the `GITHUB_TOKEN` reap uses. A handheld can be lost or given away. A token with no permissions is enough, and you can
     revoke it alone. Cost: making one more.
   - **The same as reap's.** One token to look after, but whatever it can do, the handheld can too.
3. **Seeing that it worked.**
   - **Have Obtainium write its export (recommended).** It keeps a file in `Download/Obtainium` up to date by itself, without the token. reap finds its marker there, and you have a backup of the app list.
     Cost: Obtainium rewrites that file after changes and during update checks.
   - **Don't.** reap says what it handed over and asks you to check.
4. **The pack's own settings,** on a new Obtainium only. An Obtainium in use is left as you have it.
   - **In the token's file (recommended).** No extra tap.
   - **For every new Obtainium, token or not.** It may make the token unnecessary, and it costs everyone the five taps in place of one.
   - **Leave them out,** as today.
5. **An Obtainium newer than the one reap's facts come from.** For private apps you chose "Hold it back".
   - **Send it anyway, with a note (recommended, for Obtainium alone).** It had six releases in the two months to 18 December, so holding back would mean hardly ever sending. The file's form is the one the
     pack itself publishes, and the marker shows whether it took.
   - **Hold it back,** as for the others: the line goes by hand until a maintainer has run `reap-scan`.

Small things decided here; say so if one should go another way:

- The wait is 5 minutes, not the link's one: there are more taps.
- A pack entry that becomes due later goes by the link, one tap, as today. The file is only for a token still to be handed over.
- No keys for Obtainium's other settings. Nothing else stood out as the same on every handheld.
- A file named `reap-obtainium.json` that reap has no record of is left alone, and `plan` says so. reap doesn't write over it.

## The pieces, in build order

| # | piece | what it touches | size | needs |
|---|---|---|---|---|
| 1 | **Obtainium's scanner** | a new `scan/apps/obtainium.py` with readers for Dart; `obtainium.scan.json`; the place facts `read` and `without`, as the approved design has them | medium: four tasks | nothing |
| 2 | **The token in the config** | `obtainium.github_token` with its checks and `none`; `config show`; `reap doctor`'s line and its own request | small: two or three tasks | the ES-DE thread's scheme, built |
| 3 | **The file import** | the Obtainium step: the marker, pushing, waiting, removing, reading back; a leftover file removed first; `state.json`'s record; `plan`, `apply`, `by-hand` | large: seven or eight tasks | 1 and 2, and check A |

**What the scanner reads** (piece 1), each fact failing the scan when the source no longer says it:

- the settings: each key, its type and default, and which are secret;
- that the import takes `apps` and `settings`, puts in only the keys given, any key, and does so after the entries;
- that the export holds every key but those ending in `-creds`, what turns it on, and where it goes;
- the labels to tap, in order.

Each piece changes `docs/spec.md` first (features 8 and 12), then `docs/topics/obtainium.md`, `scanning.md`, `configuration.md` and `cli.md`.

## Enforced by code, or convention

| | |
|---|---|
| the token is never printed | enforced: the scheme's masking, and a test over every output of the step |
| the file is out of `Download` when the step ends | enforced while the device is connected and reap runs. After a pulled cable it stays until the next `apply`, and `plan` says so |
| only reap's own file is removed or written over | enforced: one fixed name, and only when reap's record says it put it there |
| "taken" is only said of this very file | enforced: the marker |
| nothing but the keys in the file changes in Obtainium | Obtainium's own doing; the scanner fails if its import stops working so |
| the token isn't the one reap uses | enforced that reap never fills it in from `GITHUB_TOKEN`; that you made a separate one is up to you |
| the token has no permissions | not enforced: the docs say how to make one |

## What has to be seen on a device

| # | for | do | it passes when |
|---|---|---|---|
| A | piece 3, before it is built | push a file with `{"apps": [], "settings": {"reap-import": "check-a", "exportDir": "tv-downloads:", "autoExportOnChanges": true, "exportSettings": 1}}` to `Download`; Obtainium: Settings > Import/export > Obtainium import, and pick it. No token in it | the file is in the picker without a restart; "Imported 0 apps + settings" shows; within a few seconds adb can read a file in `Download/Obtainium` that holds `"reap-import": "check-a"` |
| B | the same | note where the picker opens, and count the taps | recorded: the text and the count in `plan` go by it |
| C | piece 3, built | `reap apply` with a token on a handheld | the outcome says it took; the file is gone; the field on Obtainium's Source-specific screen isn't empty; no file under `Download` holds the text `github-creds` |

A comes first because decision 3 rests on it: the export to `Download` has a button on TVs only, though the code that writes it doesn't ask. If it fails there, reap can hand the token over but
can't see it arrive. A turns the export on in that Obtainium; Settings > Import/export turns it off.

## Considered, and not proposed

- **Typing the token over adb** while you hold the field open. No file at all, but three fields on that screen hide their text and reap can't tell which has the focus, so a token could land in the
  wrong one, or in another app.
- **Scripted taps** through the import. The approved design's piece 5 could take these five taps too, once it is built.
- **Waiting for piece 3a.** Its import route lives in the settings step and its first app is WatermelonDS, whose device check is outstanding. Obtainium's file has to carry the pack as well, which is the
  Obtainium step's. Both use the same facts from a scan.
