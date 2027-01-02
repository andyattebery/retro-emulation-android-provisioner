# The Obtainium import that asks for its tap on every run

## Status: Done
Started: 2027-01-01 19:17 CST · Updated: 2027-01-01 19:21 CST
Built and tested on fakes; the branch is ready for the orchestrator to check and merge.

## Goal
Finding B1 of `tasks/2027-01-01-review-before-the-device-sitting.md`: where the only entry lacking is one Obtainium rewrites as it
imports, `plan` lists the import for ever, with no record or a record from before 2026-12-25. Fix it without hiding an import that
didn't land. No device is used.

## What Obtainium does (source at `v1.7.6`, `9f0bb2c`, the functions named)
- `setInstalledVersionMatch(settings, off)` (`lib/models/app.dart`) writes three settings: `installedVersionMatch` "off",
  `versionDetection` false, `useVersionCodeAsOSVersion` false. `reconcileInstallStatus` calls it, through
  `autoDisableVersionDetection`, as an app is saved, an import included. `_differences` forgives the second only.
- **An import leaves an entry with the pack's last-checked time, which is none.** `App.fromJson` takes `lastUpdateCheck` from the entry, and
  `prepareImportedApp` and `saveApps` leave it. No entry of pack `v9.0.0` has one (0 of 84). Every update check, failed or not, sets it to now.
  So an entry that had a time before the send and has none after it was replaced: reap can see an import land that changed nothing else.
- The stored scan holds none of this. The two functions were pins in the scanner, and the setting's name was typed in `applist.py`.

## Decisions
- **What Obtainium turns off itself is read by its scanner** into the stored scan (`turns_off` of the `app_data` place), over a second name typed in
  `applist.py`. It is no difference, but only while the entry's `versionDetection` is off: otherwise a pack entry changed to go by version codes
  would read as one Obtainium had changed.
- **Nor is it forgiven where reap has reason to think the pack's present form never arrived:** the entry arrived in another form, or a send that had to change it
  hasn't arrived. One entry of `v9.0.0` (iiSU) has `useVersionCodeAsOSVersion` on. Had the pack turned it on after Obtainium turned detection off, forgiving it
  would have hidden the change, and then the missed tap. The same now holds for `versionDetection`, which was forgiven always.
- **For any other rewrite, reap looks for the import itself and doesn't count sends.** The review's brief was to stop asking after one send reap can't see land. From the compared
  settings alone, an import that was changed back and a missed tap look the same, so that rule would hide a missed tap on a changed entry, which has to stay listed.
  The last check tells them apart: an import takes it away, and nothing else does to an entry that had one. So the send records that the
  entry had one, and its absence is the arrival. The loop ends at the first `apply` that sees the tap.
- **Where it can't tell, it asks again:** a tap after `apply` stopped waiting, once Obtainium has checked for updates since; and an entry Obtainium has never checked.

## Progress
- 2027-01-01 19:17 CST: read the review, the code, the import's design and the named functions of Obtainium's source (the repository's own clone).
- ~2027-01-01 19:20 CST: new tests run on the unchanged code: the loop shows with no record and with an old one.
- 2027-01-01 19:21 CST: built, with docs. All ten stored scans are reproduced, Obtainium's from its real source at `v1.7.6`. Eight faults planted in the rule, one at a time: each fails a
  test. Both limits above were run on the fakes: each asks once more and is then settled.

## Open / blocked
Nothing blocked. Not seen on a device: that an import takes the last check away (a line in `tasks/backlog.md`).
