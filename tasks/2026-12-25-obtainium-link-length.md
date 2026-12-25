# The Obtainium import link's length

## Status: In progress
Started: 2026-12-25 15:37 CST · Updated: 2026-12-25 15:43 CST
The facts are in; the design waits on one answer from the user (what an over-long list looks like on the handheld).

## Goal

The hand-off of the pack to Obtainium stops failing when the pack grows, and `plan` and `apply` say so plainly whenever it
can't be done. From the review of 2026-12-24, findings A1 and B6 (tasks/2026-12-24-review-of-the-deadline-work.md).

## What was found

**Where the limit is.** Linux takes no single argument over 32 pages, the closing NUL included: 131,071 bytes with 4 KB pages.
Tried in a container on this computer: a script's 131,071-byte argument runs, 131,072 fails with "Argument list too long".
The staged script gets the link past adb's own limit; the argument limit applies when `sh` starts `am`. A device with 16 KB
pages takes four times as much.

**What the link carries.** Every entry of the pack, 84 in `v9.0.0`, whatever the config wants. About a quarter of the published
JSON is the quotes and backslashes of `additionalSettings`, a JSON text inside the JSON. Obtainium calls `jsonDecode` on that
field (`lib/providers/app_json_migration.dart`), so it has to stay a text.

**How Obtainium reads it** (source at v1.6.17 and v1.7.6, `interpretLink` in `lib/pages/home.dart`): the JSON is the link's `url`
query parameter, or else the decoded path. Dart's `Uri.parse` treats the two differently (`sdk/lib/core/uri.dart`):
- in a path, a raw `\` becomes `/`, and a `/../` or `/./` is resolved away, so the form in use now would garble an entry
  that held one. None of `v9.0.0`'s does.
- in a query, neither happens. `"`, `\`, `{`, `[` are escaped by Dart itself and read back as they were. What has to be escaped
  is `%`, `&`, `#` and `+` (read as a space), and `'` for the shell.
No route takes a file or a second address: `SEND` with a text only looks for an `https://` address in it.

**Several links.** Obtainium's link plugin (app_links) queues links that arrive before the app listens, since 7.2.2, which Obtainium
has had since v1.7.0. With 7.2.1 (Obtainium 1.6.17) only the first of them survives a cold start. Each link is its own dialog.

**Sizes**, `v9.0.0`, 84 entries, limit 131,071. "Read" is a port of Dart's functions and tables to Python, run on the pack and on
a made-up entry holding every sign, `/../`, `%41` and `+`. No Dart ran, and no device.

| form | bytes | left | more entries, average / all as big as the biggest | read: pack / made-up entry |
|---|---|---|---|---|
| path, all escaped (until 2026-12-24) | 144,101 | none | none | yes / yes |
| path, `:,/` as they are (now) | 130,481 | 590 | 0 / 0 | yes / no |
| path, `"{}[]` too | 110,115 | 20,956 | 15 / 10 | yes / no |
| query, `:,/"{}[]\` as they are | 95,816 | 35,255 | 30 / 21 | yes / yes |

**How fast the pack grows.** Its file went from 36 KB in January 2026 to 95 KB in December (GitHub's release list), about 5 KB a month,
and 17 KB in the last two. 35 KB is four to seven months. So the shorter form alone isn't enough.

## Decisions

## Progress

- 2026-12-25 15:43 CST: facts above gathered and measured.

## Open / blocked

- The user's answer.
