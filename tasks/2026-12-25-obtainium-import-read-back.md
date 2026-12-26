# reap reads Obtainium's app list back

## Status: Done
Started: 2026-12-25 18:19 CST · Updated: 2026-12-25 18:34 CST
Built and tested on fakes. No device has shown reap seeing an import: devices.md check 62, which the next real import answers by itself.

## Goal
reap sees for itself whether Obtainium took the pack, and `plan` lists the import until it has. No device is used: tests run on
fakes, and the first real run shows what is still unseen.

## What Obtainium does (source at v1.7.4, the Nova's version)
- **Where:** `<external files>/app_data/<id>.json`, one file for each entry (`lib/providers/apps_provider_lifecycle.dart:127-151,157-166`;
  `getAppStorageDir`, `lib/providers/apps_provider.dart:729-740`). The folder is the same from v1.0.0 to v1.7.6. If it can't be made,
  Obtainium uses private storage. It makes the folder when it loads its list, which is at every start (`:281`), so
  no folder means it hasn't been opened, or keeps the list elsewhere: reap can't tell which.
- **Form:** `jsonEncode(app.toJson())`, so one line; written to a `.tmp` and renamed (`:162-165`), so never half a file under `.json`.
  `additionalSettings` is JSON inside a string.
- **An import writes every entry of its link** (`saveApps(…, onlyIfExists: false)`, `apps_provider_import_export.dart:221`), side by side.
- **What it changes on the way:** it adds each setting the source has a default for (`app_json_migration.dart:281-289`), so only the
  pack's own settings can be compared. It turns `versionDetection` off for an installed app whose version it can't compare
  (`lifecycle.dart:247-256`). Old names of settings are rewritten (`:63-94`); `v9.0.0` has none.
- **What changes an entry later:** an update check writes all of them and gives the address in the source's own form
  (`source_provider.dart:344`), so a file's date proves nothing about an import. Installing an app with a placeholder id removes that entry and writes one
  under the package (`apps_provider_install.dart:134-153`). Removing an app deletes the file (`lifecycle.dart:520-527`).
- **The Nova, 2026-12-25:** 53 of the 69 pack entries there equalled the pack's address and settings as compared above; 16 had older ones.

## Design
**What is compared.** An entry of the pack is matched by its id. An entry with a placeholder id also counts as there under another id
that the pack doesn't have, with the same address, source and settings: that is what installing it leaves. It *holds* the pack's entry when
the address, the source and each of the pack's own settings are the same, but for `versionDetection` that Obtainium turned off and any `-creds`.

**What is due.** An entry the list doesn't hold as the pack has it, unless reap saw this very form of it arrive before: then the
difference is the user's (removed, edited) or Obtainium's own, and it is left alone. So the record keeps, for each entry that arrived,
a hash of the form it arrived in. A new release makes due only the entries it adds or changes.

**When a sent link counts as taken.** At the send, reap records which entries of each link the list lacked, and how. The link was
taken once at least half of those are there. An import writes all of a link's entries at once, so none of them means a missed tap, and most of them
means it took and the user has since changed the rest. Half, not one, since someone who missed the dialog may add an app or two by hand.

| state | `plan` |
|---|---|
| never sent | the import, with why |
| sent, tapped | nothing |
| sent, not tapped | the import again: sent on <date>, and not there yet. `apply` opens it again |
| two links, the first arrived | the import, of the second's entries alone |
| user removed or edited an entry after it arrived | nothing |
| new release | the import, if it adds or changes an entry the list doesn't hold |
| list empty, though entries had arrived (Obtainium's data cleared) | the import, whole |
| list already holds the pack (another computer sent it) | nothing |
| list can't be read | as today, by the record of what was sent; a note says reap can't see |

**Can't be read** is: no folder, a refused read, or a line that isn't an entry. Never taken for an empty list. A device that has gone is an error, as everywhere.

**`--reimport`** sends the whole pack whatever the list holds. **`reap by-hand`** lists the tap as "to do" while reap can see it is missing,
not at all once it took, and as "check" where the list can't be read.

**No forever offer:** what is left is someone who never wants the import. That is `obtainium.import: false`, and the line for a missed tap says so.

Set aside:
- *Presence only:* a missed tap on a release that changes addresses or settings (16 of 69 on the Nova) would read as done.
- *The files' dates:* an update check rewrites them all, so a missed tap would read as done.
- *Comparing with the pack on every run:* each edit or removal of the user's would bring the import back.

## Decisions
- **`apply` waits up to about a minute for the tap** (the user, on a card, 2026-12-25; over ending at once). Cost: with nobody at the handheld it
  sits there that long, once for each device.
- **A new release sends only the entries it adds or changes** (the user, on a card, 2026-12-25; over the whole pack each time). An app removed
  from Obtainium stays removed. Cost: Obtainium's list can differ from the pack by what the user changed.
- **The import is found by the list, not by the record:** a list that holds the pack is sent nothing, even with no record of a send.
- **An emptied list counts as cleared data.** Someone who removed all 84 one by one would look the same, and has `obtainium.import: false`.
- **The first run counts "no list" as an empty one, at the send only:** Obtainium makes the folder as it starts, so what appears after the send came from the import.
  In `plan` after a send, no folder means reap can't see.
- **A credential never leaves the function that reads an entry,** and a failed read's own error isn't shown, since it could quote the files.

## Progress
- 2026-12-25 18:19 CST: read the import, the Nova notes, the pack's 84 entries and Obtainium's source; wrote the design.
- 2026-12-25 18:34 CST: docs, code and tests. 2,675 passed and 1 skipped on 3.13 and on 3.11. Sixteen faults planted, one at a time: fourteen failed a test,
  and the other two (a credential compared, an app there before the first send) have a test each since, which they fail. The command that reads
  the list was run by this computer's `sh` on real folders, closed ones included. The real `v9.0.0`, all 84 entries, reads back as held.

## Closing check
- **Naming:** "arrived" and "lacks" in code, record and docs; "entry" for the pack's and Obtainium's alike, as before.
- **Structure:** reading and comparing in `applist.py`, deciding and wording in `step.py`. Outside `obtainium/`: the record in `state.py`, one
  help text, the fake device's answer, and the tests' waits.
- **Leftovers:** two lines in `tasks/backlog.md`; the line this closes and check 62's old one are out.
- **Goal:** each state in the design's table has a test.

## Open / blocked
Nothing blocked. Not seen on a device: an import in the link's present form, and reap reading the list after it.
