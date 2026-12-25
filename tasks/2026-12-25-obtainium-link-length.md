# The Obtainium import link's length

## Status: Done
Started: 2026-12-25 15:37 CST · Updated: 2026-12-25 17:44 CST
Built and tested on fakes. No device has seen the new link: devices.md checks 62 and 63.

## Goal

The hand-off of the pack to Obtainium stops failing when the pack grows, and `plan` and `apply` say so plainly whenever it
can't be done. From the review of 2026-12-24, findings A1 and B6 (tasks/2026-12-24-review-of-the-deadline-work.md).

## What was found

**Where the limit is.** Linux takes no single argument over 32 pages, the closing NUL included: 131,071 bytes with 4 KB pages.
Tried in a container on this computer: a script's 131,071-byte argument runs, 131,072 fails with "Argument list too long".
The staged script gets the link past adb's own limit; the argument limit applies when `sh` starts `am`. A device with 16 KB
pages takes four times as much.

**What the link carries.** Every entry of the pack, 84 in `v9.0.0`, whatever the config wants. Most of an entry is
`additionalSettings`, a JSON text inside the JSON, whose quotes are escaped twice. Obtainium calls `jsonDecode` on that
field (`lib/providers/app_json_migration.dart`), so it has to stay a text.

**How Obtainium reads it** (source at v1.6.17 and v1.7.6, `interpretLink` in `lib/pages/home.dart`): the JSON is the link's `url`
query parameter, or else the decoded path. Dart's `Uri.parse` treats the two differently (`sdk/lib/core/uri.dart`):
- in a path, a raw `\` becomes `/`, and a `/../` or `/./` is resolved away, so the form in use before this task would garble an entry
  that held one. None of `v9.0.0`'s does.
- in a query, neither happens. `"`, `\`, `{`, `[` are escaped by Dart itself and read back as they were. What has to be escaped
  is `%`, `&`, `#` and `+` (read as a space), and `'` for the shell.
Obtainium reads the query since v1.6.0 (v1.5.2 reads the path alone).
No route takes a file or a second address: `SEND` with a text only looks for an `https://` address in it.

**Several links.** Obtainium's link plugin (app_links) queues links that arrive before the app listens, since 7.2.2, which Obtainium
has had since v1.7.0. With 7.2.1 (Obtainium 1.6.17) only the first of them survives a cold start. Each link is its own dialog.

**Sizes**, `v9.0.0`, 84 entries, limit 131,071. "Read" is a port of Dart's functions and tables to Python, run on the pack and on
a made-up entry holding every sign, `/../`, `%41` and `+`. No Dart ran, and no device.

| form | bytes | left | more entries, average / all as big as the biggest | read: pack / made-up entry |
|---|---|---|---|---|
| path, all escaped (until 2026-12-24) | 144,101 | none | none | yes / yes |
| path, `:,/` as they are (2026-12-24 until this task) | 130,481 | 590 | 0 / 0 | yes / no |
| path, `"{}[]` too | 110,115 | 20,956 | 15 / 10 | yes / no |
| query, `:,/"{}[]\` as they are | 95,816 | 35,255 | 30 / 21 | yes / yes |

**How fast the pack grows.** Its file went from 36 KB in January 2026 to 95 KB in December (GitHub's release list), about 5 KB a month,
and 17 KB in the last two. 35 KB is four to seven months. So the shorter form alone isn't enough.

## Decisions

- **The JSON goes in the query, with the signs JSON is full of unescaped.** The shortest form Obtainium's source reads, and the only short one
  that brings every sign back. Cost: Obtainium older than 1.6.0 can't read it, and no device has shown it.
- **A pack too long for one link goes in as few links as hold it, one dialog each.** The user chose this on 2026-12-25 ("Two Continue taps"),
  shown the two alternatives below. No pack size breaks it. Cost: one more tap once the pack passes the limit, in 21 entries at the
  earliest (each as long as the longest), about 30 at the average length.
- **The length is checked where the links are made**, so no link over the limit exists to be sent. What is left that can't be
  sent is one entry over 131,071 bytes by itself (the longest today: 1,665). `plan` names it as a problem and says how to import by hand.
- **Nothing is recorded until every part is sent**, so a failure in part 2 sends both again. Importing twice is safe.

Set aside:
- *Only the apps the config wants:* shorter, but fewer apps in Obtainium. Shown to the user, not chosen.
- *Send nothing and have the user import the file:* more steps on the handheld. Shown to the user, not chosen; it stays as the advice
  for an entry that fits no link.
- *Leaving out settings equal to Obtainium's defaults:* far shorter, but reap would hold a table of another app's defaults, and a changed
  default would alter the pack without a word.
- *`additionalSettings` as an object instead of a text:* Obtainium fails to decode it.
- *A helper program run on the device, which has no argument limit:* reap puts no app on the device, and it would call Android's hidden
  interfaces, which differ by version.
- *A second part on the next `apply`:* no timing to trust, but the user would run reap twice. It is check 63's fallback.

## Progress

- 2026-12-25 15:43 CST: facts above gathered and measured.

- ~2026-12-25 16:36 CST: docs, tests, then code. The tests failed first against the old code; four faults put in on purpose were each
  caught. The real pack, and three times the pack, made by the new code read back whole through the port of Dart's reader.
- 2026-12-25 16:40 CST: both suites: 2,495 passed, 1 skipped, on Python 3.13 and on 3.11. Backlog: the two old lines out, three in.
- 2026-12-25 17:44 CST: read the Nova (reads only; nothing sent). Obtainium 1.7.4, so it reads the query form and queues a second link; 4,096-byte
  pages, so the limit is 131,071 there. Its app list is readable by adb: 71 entries, 69 of `v9.0.0`'s 84, 15 missing, 16 with an older
  address or older settings. With a workspace of its own whose config enables no system, `reap plan` lists the import and nothing else, one link as it is
  and two with the limit lowered to 60,000 (52 and 32 entries). Checks 62 and 63 wait on the user's taps, in the
  orchestrator's session.

## Open / blocked

In `tasks/backlog.md`, "From the Obtainium link's length".
