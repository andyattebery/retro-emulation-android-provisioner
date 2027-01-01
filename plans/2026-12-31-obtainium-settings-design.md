# Setting Obtainium's GitHub token: a design view

**Status:** the user made its five decisions on cards on 2026-12-31 ([The decisions](#the-decisions)) and approved it for building (2026-12-31 21:46 CST): "Approve". Nothing is built.
**Facts behind it:** `tasks/2026-12-31-obtainium-settings-research.md` ("the research"), read from Obtainium `v1.7.6`, the release reap
installs today. No device was used. Reviewed by a subagent that saw none of the conversation behind it, and revised to what it found; the research file lists what became of each
finding. The user's answer on reading back came after that review and took the read-back out.
**It builds on** piece 1, "Secrets by name", of `plans/2026-12-31-esde-settings-design.md` ("the secrets scheme"), which the user has approved and nobody has built yet.

## The answer first

**reap can set the token, by a file, with about five taps on the handheld.** It can't be done with no tap, and the import link reap
sends today can't carry it. Obtainium says on its screen that it took the settings; reap asks you whether it did, and goes by your answer.

It is the approved route for apps reap can't write (`plans/2026-12-25-private-apps-route-design.md`, "the approved design"): a file the app reads when you ask
it to. Of that design it needs what piece 2 built and one fact that isn't built yet, `read`. It doesn't wait for the rest of piece 3a, or for scripted taps. **It does wait for the secrets
scheme:** only the scanner (piece 1) can start before that is built.

## What it is for

GitHub allows 60 requests an hour without a token and 5,000 with one. The pack has 75 GitHub entries, and Obtainium checks all of them, installed or not,
unless told otherwise. So one full check runs into the limit.

**The pack has a cure of its own,** which reap doesn't bring across today: its settings make Obtainium check only what is installed or track-only, once a day. That is
probably under 60 requests on most handhelds. A token still helps when you check by hand, install many apps at once, or have several handhelds behind one
internet address, since the 60 are counted for the address. The same file carries both (decision 4).

Typing a token on a handheld is 40 to 93 characters. After this, you put it in the config once.

## What you write

```yaml
# config.yaml
obtainium:
  import: true
  github_token: secret:obtainium_github_token
```

```yaml
# secrets.yaml, beside it, never committed
obtainium_github_token: …
```

- **One new key,** marked secret, so it takes the scheme's forms and refuses the value itself: `secret:<name>`, `env:<NAME>`, `command:<…>` or `none`.
- **Without it** everything stays as it is today: the link, one tap, no settings.
- **It merges through the waterfall.** One handheld's profile can name another token, or `none`, which leaves what Obtainium has. A handheld you give away shouldn't carry yours.
- **reap never clears a token.** To take one off a handheld, empty the field in Obtainium, or revoke the token on GitHub.
- **With `obtainium.import: false`** the token still goes, in a file with no apps: that switch is about the pack.
- **`--reimport`** sends everything again: by the file when a token is configured, by the link when none is.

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
  The file holds your token. reap removes it when you answer, or after 5 minutes
  Did Obtainium say "Imported 84 apps + settings"? [y/N] y
  ok    Obtainium has pack v9.0.0's 84 apps, and by your word its settings and your GitHub token
  ok    reap-obtainium.json is out of Download
```

A handheld that has the pack already, or a token you changed:

```
  import           your GitHub token into Obtainium, from a file you pick there (about 5 taps)
                   not sent to this device before          (or: your token is another one than the one sent)
```

- **Any answer but yes** leaves the line in the next `plan`, and the run exits 2.
- **Ctrl-C** removes the file and ends the whole run, as it does everywhere else. With `--all`, each handheld is asked about in turn.
- **With no terminal to ask at,** nothing is pushed: the line stays, and the outcome says that this import needs you there. `--yes` skips only the question before the run.
- **The three extra taps** are Obtainium's own first start: two notices and Android's question about notifications. Today's link has them too.
- **The token never shows,** here or in any error.

## The flow

```
reap plan
  ├─ no token to hand over ─► the link for the pack, as today
  └─ a token to hand over ─► one line for the file. It takes the pack's entries that are due too, so there is no link as well

reap apply
  the file recorded ─► pushed to Download/reap-obtainium.json ─► Obtainium brought to the front ─► you tap ─► you answer
     ─► the file is removed ─► on a yes, the hand-over is recorded
  whatever ends the wait (an answer, 5 minutes, Ctrl-C, an error), the file is removed
```

After 5 minutes the file goes even if the question is still open. An answer after that still counts.

**What the file holds.** The pack file's own form, which Obtainium has to go on reading for the pack's sake:

```json
{"apps": [ … the pack's entries that are due, as published; empty when none are … ],
 "settings": {"github-creds": "…", … the pack's own settings, on a new Obtainium … }}
```

- Only the keys in the file change; every other setting stays, but for the categories (found while piece 1 was built: see "Enforced by code, or convention").
- **"A new Obtainium"** means that reap has handed this install nothing yet, and its app list, before the import, is missing or holds Obtainium alone, which adds itself at its first start. Any
  other keeps the settings it has, but for the token.
- If the file holds entries that are in the list already, Obtainium asks once more before it replaces them: one more Continue.
- Any key ending in `-creds` in the pack's own settings is left out, should the pack ever publish one.

## How reap knows it worked

By your answer, and for the pack's entries by reading the list, as today. reap says which is which.

| you answer | the list | reap says |
|---|---|---|
| yes | has the entries that were sent, or none were sent | done, and the token is recorded as handed over |
| yes | lacks them | not done: `you said yes, but pack v9.0.0 isn't in Obtainium's app list`. The line stays |
| yes | can't be read | done by your word |
| no, or nothing | has the entries | the pack is there; the token isn't recorded, and its line stays |

- **Asked again when:** the config's token is another one than the one handed over, by the scheme's one hash function; Obtainium was reinstalled (its `firstInstallTime`); its data was cleared
  (none of the entries reap saw arrive is in the list any more).
- **What reap can't tell:** that you changed or cleared the token in Obtainium afterwards, or typed one yourself. A token you said was taken isn't sent again until the config's changes. If you
  typed it yourself, leave `github_token` out of the config.
- **Whether GitHub takes the token** is something reap can check from the computer: `reap doctor` asks GitHub with each different token in your config, by a request of its own that never
  uses reap's `GITHUB_TOKEN`, and says how much is left or that GitHub refuses it. Obtainium itself goes on without a token that has expired, and doesn't say so.

## The token on its way

The secrets scheme's rules hold here; nothing is added to them. What they come to for this file:

- **It is in the clear in `Download` for up to 5 minutes.** Obtainium's picker reaches nothing else. While it is there, any app with access to all files can read it, and most emulators have that.
- **A file that stayed,** after a pulled cable or a computer that went to sleep: reap records the file before it pushes it. A later `plan` lists `remove reap-obtainium.json (it holds your token)` as a
  change of its own, and `apply` does that first, before any other step.
- **Never on a command line:** the token moves inside files only.
- **Never in an error:** reap's adb errors quote what a failed command printed, so the step replaces them, as the reading of the app list does.
- **What is recorded** is the scheme's salted slow hash, which this design needs since reap can't read Obtainium's token. A GitHub token is random, so it can't be got back from that.
- **A copy stays in Obtainium's private cache** after the pick. Other apps can't read it. Where a handheld backs up to a Google account, the token goes with Obtainium's settings, however it
  was put there.

## The decisions

The user's, made on cards on 2026-12-31. Each was put with a recommendation.

| # | decision | the answer | what follows |
|---|---|---|---|
| 1 | **How the token gets in:** a file you pick, inside every pack entry by today's link, or by hand | "A file you pick (Recommended)" | about five taps for each handheld, and again when the token changes |
| 2 | **Which token:** one of its own, or the one reap uses | "One of its own (Recommended)" | `obtainium.github_token` is never filled in from `GITHUB_TOKEN` |
| 3 | **Seeing that it worked:** have Obtainium write its export for reap to read, or don't | "Don't read back" (the recommendation was the export) | reap asks you, and nothing extra is written on the handheld |
| 4 | **The pack's own settings,** on a new Obtainium: with the token's file, for every new Obtainium, or not at all | "With the token's file (Recommended)" | without a token in the config everything stays as today |
| 5 | **An Obtainium newer than reap's facts:** send it with a note, or hold it back as for the other private apps | "Send it, with a note (Recommended)" | an exception for Obtainium alone; the approved design's decision 2 stands for the rest |

Small things decided here; say so if one should go another way:

- A pack entry that becomes due later goes by the link, one tap, as today. The file is only for a token still to be handed over.
- No keys for Obtainium's other settings. Nothing else stood out as the same on every handheld.
- A file named `reap-obtainium.json` that reap has no record of is left alone, and `plan` says so. reap doesn't write over it.

## The pieces, in build order

| # | piece | what it touches | size | needs |
|---|---|---|---|---|
| 1 | **Obtainium's scanner** | a new `scan/apps/obtainium.py` with readers for Dart; `obtainium.scan.json`; the place fact `read`, as the approved design has it | medium: three or four tasks | nothing |
| 2 | **The token in the config** | `obtainium.github_token`, marked secret; `reap doctor`'s line and its own request | small: two tasks | the secrets scheme, built |
| 3 | **The file import** | the Obtainium step: making, pushing, asking, removing; a leftover file removed first; `state.json`'s record; `plan`, `apply`, `by-hand` | medium: five or six tasks | 1 and 2 |

**What the scanner reads** (piece 1), each fact failing the scan when the source no longer says it:

- the settings: each key, its type and default, and which are secret;
- that the import takes `apps` and `settings`, and puts in only the keys given;
- the labels to tap, in order, and the message at the end.

Each piece changes `docs/spec.md` first (features 8 and 12), then `docs/topics/obtainium.md`, `scanning.md`, `configuration.md` and `cli.md`.

## Enforced by code, or convention

| | |
|---|---|
| the token is never printed, and never on a command line | enforced: the secrets scheme and its test, which this step joins |
| the file is out of `Download` after 5 minutes at most | enforced while the device is connected and reap runs. After a pulled cable it stays until the next `apply`, and `plan` says so |
| only reap's own file is removed or written over | enforced: one fixed name, and only when reap's record says it put it there |
| Obtainium took the settings | not enforced: your word. The pack's entries are checked where some were sent |
| nothing but the keys in the file changes in Obtainium, and the categories: after every import it adds those its apps have and its list lacks, and writes `categories` and `categoriesExcludedFromChecks` again | Obtainium's own doing; the scanner fails if its import stops working so |
| the token isn't the one reap uses | enforced that reap never fills it in from `GITHUB_TOKEN`; that you made a separate one is up to you |
| the token has no permissions | not enforced: the docs say how to make one |

## What has to be seen on a device

| # | for | do | it passes when |
|---|---|---|---|
| A | piece 3, before it is built | push a file with `{"apps": [], "settings": {"hideTrackOnlyWarning": true}}` to `Download` (one of the pack's own settings, no token); Obtainium: Settings > Import/export > Obtainium import, and pick it. Count the taps | the file is in the picker without a restart, and "Imported 0 apps + settings" shows. Where the picker opened and the count go into `plan`'s text |
| B | piece 3, built | `reap apply` with a token on a handheld | the file is gone from `Download`, and the field on Obtainium's Source-specific screen isn't empty |

## Considered, and not proposed

- **Obtainium's own export as a read-back.** The same file could turn it on, with a marker that comes back only if this very file was imported. The user chose not to (decision 3); the research
  has how it would work.
- **Typing the token over adb** while you hold the field open. No file at all, but three fields on that screen hide their text and reap can't tell which has the focus, so a token could land in the
  wrong one, or in another app.
- **Scripted taps** through the import. The approved design's piece 5 could take these five taps too, once it is built.
- **Waiting for piece 3a.** Its import route lives in the settings step and its first app is WatermelonDS, whose device check is outstanding. Obtainium's file has to carry the pack as well, which is the
  Obtainium step's. Both use the same fact from a scan.
