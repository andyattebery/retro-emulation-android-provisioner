# Obtainium's settings: can reap set them? Research

## Status: Done
Started: ~2026-12-31 17:13 CST · Updated: 2026-12-31 21:46 CST
The research and the design view (`plans/2026-12-31-obtainium-settings-design.md`) are done and reviewed, and the user made its five decisions and approved it. Nothing is built, and the pieces' plans aren't written.

## The answer

**Yes, by a file and about five taps on the handheld. No link and no adb command does it.** Obtainium's own "Obtainium import"
takes a JSON file with a `settings` block, and the GitHub token is one of those settings. The links reap already uses carry
apps only. With one more of Obtainium's settings in the same file, Obtainium writes its settings back out (without the token)
two seconds later, where adb can read them, so reap could see that the import took. The user chose not to have that, so reap asks instead.

## Goal

The user, 2026-12-31: "start another thread to see if obtainium can be configured. the github token is the main thing to set".

## What was read

- **Obtainium `v1.7.6`,** commit `9f0bb2c82a4d91361f5c2f709a3f730cd9d39629`, released 2026-12-18, the newest release on
  2026-12-31. reap's catalog takes the newest non-`fdroid` release (`src/reap/data/defaults.yaml:123-135`), so this is the one it installs. Compared
  with `v1.7.4` (`35c3e7f`), the version on the Nova.
- **Its APK,** from one of reap's own caches (`1.7.6`, versionCode 33643, arm64), through reap's manifest reader.
- **The plugins it pins:** `shared_preferences_android` 2.5.5 and `android_file_picker` 2.1.2, at their tags.
- **The pack's `v9.0.0` file,** from one of reap's caches.
- No device was used, and no credential was read. The pack's 75 `github-creds` slots were counted as empty or set, and nothing
  more was read of them: all 75 are empty.

This was read by hand, for the design. A fact that goes into reap's data comes from a scanner, which is the design's piece 1.

Paths below are Obtainium's at `v1.7.6` unless they start with `src/reap`, `docs/`, `plans/` or `tasks/`. `IE` is
`lib/providers/apps_provider_import_export.dart`, `SP` is `lib/providers/settings_provider.dart`.

## 1. Where the settings are

- **One private preferences file.** Every setting goes through `SharedPreferences.getInstance()` (`SP:115`), which on Android is
  `FlutterSharedPreferences.xml` in the app's own storage, each key with `flutter.` in front of it
  (`SharedPreferencesPlugin.kt:33`, `LegacySharedPreferencesPlugin.kt:34`, `shared_preferences_legacy.dart:22`).
- **The token is the key `github-creds`,** a string: the field "GitHub access token" (`lib/app_sources/github.dart:63-71`).
  Two more tokens are kept the same way, `gitlab-creds` and `forgejo-creds` (`gitlab.dart:48`, `codeberg.dart:15`).
- **adb can neither read nor write it without root.** The APK isn't debuggable, so `run-as` is refused. It targets SDK 36, so
  `adb backup` and `adb restore` leave its data out (`tasks/2026-12-25-private-apps-route-research.md`, "Private storage stays closed").
- **What adb can reach** is the app list, `Android/data/dev.imranr.obtainium/files/app_data`, one file for each app, which reap
  reads already. No setting is in it, with one exception: an entry's own token (section 2, way 3).
- **Android's own backup is on** (`allowBackup` isn't set, so it is allowed). On a handheld that backs up to a Google account, the
  token goes with it, however it was put there.

## 2. Every way in

| # | way | a setting | the token | taps | what it does to what is there | can reap see it worked |
|---|---|---|---|---|---|---|
| 1 | **a file, by "Obtainium import"** | yes, all | **yes** | 4 or 5, one more if it holds apps that are there | each key in the file replaces that key; the rest stay | yes, by way 6 |
| 2 | links: `obtainium://app`, `apps`, `add`, `open`, `refresh` | no | no | 1 | | |
| 3 | the `apps` link, with the token inside each app entry | no | only for those entries | 1, the tap reap asks for today | replaces the whole entry | yes, in the app list |
| 4 | intents: share a text, Android's "app details" | no | no | | they become an `add` or `open` link | |
| 5 | Android's backup | closed | closed | | | |
| 6 | its export: by a button, or by itself after changes | out only | never, by default | none once it is on | | it is the read-back |
| 7 | typing in the field, by hand or by adb | the one field | yes | about 3, then 40 to 93 characters | replaces | no |

**1. The file.**
- Settings > Import/export > Obtainium import opens Android's document picker (`ACTION_OPEN_DOCUMENT`, any type, no starting
  folder: `FileUtils.kt:224-230`; `lib/pages/import_export.dart:318`), and the picked file goes to `import()` (`:383`).
- `import()` takes `{"apps": […], "settings": {…}}` with or without a `schemaVersion` (`IE:214-265`). `"apps": []` is accepted.
  A `schemaVersion` above the app's own is refused (`IE:311`).
- `_applyImportedSettings` writes each key by its JSON type: whole number, decimal, true or false, list of text, text
  (`IE:268-285`). Nothing filters the keys, so `github-creds` is written like any other. A key that isn't in the file stays. An
  empty text clears the token (`SP:501-504` reads an empty text as none).
- If the file holds an app that is already in the list, a dialog says how many it overwrites and asks for Continue
  (`import_export.dart:371`). With `"apps": []` there is none.
- At the end it says "Imported N apps + settings". The token is on no screen.
- The picker's plugin copies the picked file into Obtainium's private cache (`FileUtils.kt:698-715`), which other apps can't read.

**2. The links.** The handler puts whatever the link holds under `apps` itself: `{'apps': parsedData}` (`lib/pages/home.dart:261-263`). So a
`settings` block in a link is never seen by `import()`. The same at `v1.7.4`.

**3. A token in each entry.**
- An app entry can hold its own `github-creds`, and one that isn't empty beats the one in the settings (`lib/app_sources/app_source.dart:698-722`). The pack publishes
  an empty one, which falls back to the settings' token, in all 75 of its GitHub entries. reap could fill them in and send the link it sends today.
- **Against it:**
  - it reaches those entries only, not an app you add yourself;
  - for a GitHub app no screen of Obtainium shows it or clears it (the per-app fields come from another list, `app_source.dart:663-684`;
    `add_app.dart:738-741` shows it only for a source you override by hand);
  - it is 75 copies, in files adb can always read;
  - the Import apps dialog shows it under "Raw JSON", and `am start` could print the link in an error;
  - a new token means sending all 75 entries again, over what you changed in them.

**6. The export, which is also the read-back.**
- With `autoExportOnChanges` on and an `exportDir` set, Obtainium writes a full export two seconds after entries are saved
  (`IE:122-147`, `lib/providers/apps_provider.dart:887`). An import saves its entries first and applies its settings straight
  after (`IE:254-263`), and saving an empty list counts too (`lib/providers/apps_provider_lifecycle.dart:485`, `:545`). So the import that turns the export on
  is itself followed by one, which holds the settings just imported.
- `exportDir: "tv-downloads:"` needs no folder pick: it writes `Download/Obtainium/<name>.json` (`SP:30`, `:810`; `MainActivity.kt:510`).
  The button for it is shown on TVs only, but nothing in the code that writes checks for a TV.
- `exportSettings` is 0 for no settings, 1 for all but the tokens, 2 for all; 1 unless you change it (`SP:1075`). At 1, every key ending in
  `-creds` is left out, in the settings and in each entry (`IE:62-82`).
- So the export shows every setting that came with the token, and never the token.
- **Any later save writes one too:** update checks and coming to the front save entries (`apps_provider_updates.dart:122`, `:328`, `:340`; `apps_provider.dart:905`). So an export
  proves an import only by something new in it. `_applyImportedSettings` keeps a key Obtainium doesn't know, and the export lists every key there is, so a marker can be that.
- **A custom export name breaks after a reinstall:** the new install can't delete the old one's file, and Android's media store gives the new file another name (from AOSP's source, by the
  reviewer; not seen on a device). The default name, `…-auto.json`, has the time in it.
- **`tv-downloads:` is new in 1.7.0,** and needs Android 10.

**7. Typing.** The field hides what is typed (`github.dart:67`). `adb shell input text` types into whatever has the focus; three
fields on that screen hide their text (GitHub, GitLab, Forgejo), so reap couldn't tell which one it is typing into. Nobody has tried it.

## 3. What reap has for Obtainium

- **The import and its read-back:** `src/reap/obtainium/` (`link.py`, `applist.py`, `step.py`), described in `docs/topics/obtainium.md`. The
  read-back already leaves out every setting ending in `-creds` (`applist.py`, `_form`).
- **No scanner, no stored scan, no mapping.** What reap knows of Obtainium's files was read by hand at `v1.7.4` and is in
  `applist.py`'s docstring. `src/reap/data/apps/` has no `obtainium` file.
- **The approved route for private apps** (`plans/2026-12-25-private-apps-route-design.md`): pieces 1 and 2 are built. Of
  the facts a settings copy has, `carries` and `written` are in the schema, `read` and `without` aren't (`src/reap/appdata/scan.py:135-162`). Piece 3a,
  the import route, isn't built; it waits on a check with WatermelonDS.

## 4. reap's own token

- `GITHUB_TOKEN` in the environment of the computer, and nothing else (`src/reap/net.py`, `Http.__init__`). It goes to `api.github.com` alone.
- `reap doctor` prints what is left of the allowance and whether a token is in use (`src/reap/commands/doctor.py:73-84`). It is never written down
  or sent to a device.

## 5. Does Obtainium need one, and what else is worth setting

- **The limit is real for the pack.** GitHub allows 60 anonymous requests an hour. The pack has 75 GitHub entries in 74 repositories,
  and one check asks for at least one page of each. So one check of the whole list can't finish.
- **By default Obtainium checks the whole list,** installed or not (`onlyCheckInstalledOrTrackOnlyApps` is false unless set:
  `SP:931`, `apps_provider_updates.dart:131-155`).
- **The pack's own settings change that.** Its file has a `settings` block of 11 keys, which the link can't carry (`docs/topics/obtainium.md`, "Not the pack's
  settings"): check only what is installed or track-only, once a day; group by category, with the categories' colours; compact list; what isn't
  installed last; groups closed at start; no swipe actions; no track-only warning; parallel downloads.
- **Nothing else stands out** as the same on every handheld. The rest is appearance and habits.
- **A rejected token fails silently.** On "bad credentials" Obtainium asks again without the token (`github.dart:368-398`), so an expired token looks
  like no token.

## What isn't known, and would be a device check

None of these decides the answer, so the Nova checks thread wasn't asked.

- Where the picker opens, and whether a file adb put in `Download` is listed there at once.
- Whether the export appears in `Download/Obtainium` on a handheld that isn't a TV, and adb can read it.

## Decisions

- **The research didn't need the handheld:** each fact that decides the answer is in the source.
- **The secret's form is the ES-DE thread's.** It was told at the start (~2026-12-31 17:14 CST) that this is a second secret. The design lists what it needs.

## The design's review

By a fresh subagent, 2026-12-31. Every finding was taken in; the load-bearing ones were read again in the source here first.

| finding | what became of it |
|---|---|
| C1 a new export proves nothing after the first hand-over | a marker, new each time |
| C2 the pack's entries arriving doesn't prove the token did | they count for the pack alone |
| I1 the fixed export name breaks after a reinstall | the default name; every automatic export is read for the marker |
| I2 clearing Obtainium's data goes unnoticed | asked again when none of the entries that arrived is left. The same gap in today's code is a backlog line |
| I3 `plan` can't remove a leftover file | a change `plan` lists and `apply` does first |
| I4 `import: false`, `--reimport` and an empty token weren't settled | settled under "What you write"; `none` in place of empty text |
| I5 a token typed by hand never settles | the offer is gone |
| I6 a first start takes more taps | said in `plan` |
| I7 the pack's settings may make the token unnecessary | said up front, and an option in decision 4 |
| I8 the secrets scheme isn't there yet | said in "The answer first" |
| I9 `doctor` would have sent reap's own token | a request of its own |
| M1 to M10 | in the text: check C, older Obtainium, the two facts, the private cache, the rewritten export, Ctrl-C and `--all`, a file that isn't reap's, adb's errors, empty slots. M6 (a new token turns the export on again) follows from decision 3 |

## Progress

- ~2026-12-31 17:14 CST: read the repository's docs and the private-apps design; messaged the ES-DE thread.
- ~2026-12-31 17:18 CST: Obtainium, its plugins and its APK read; the ways in settled.
- 2026-12-31 17:20 CST: this file written.
- 2026-12-31 17:21 CST: the design view drafted; its requirements sent to the ES-DE thread.
- 2026-12-31 17:27 CST: reviewed and revised.
- 2026-12-31 21:45 CST: the user answered the five cards: four as recommended, and "Don't read back" for the third. The design is rewritten to that and to the secrets scheme,
  which the user has approved. The export and its marker (C1, C2, I1 in the review) are gone with it.
- 2026-12-31 21:46 CST: the user approved the design: "Approve".

## Open / blocked

- The secrets scheme (`plans/2026-12-31-esde-settings-design.md` on `main`, piece 1) is approved and not built; pieces 2 and 3 wait for it.
