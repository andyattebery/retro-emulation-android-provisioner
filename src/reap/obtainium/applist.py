"""Obtainium's own app list, read back over adb, and what it lacks of the pack
(docs/topics/obtainium.md#reading-the-list-back).

What reap knows of the files is from Obtainium's source: one JSON file for each app, on one line (`_writeAppJson` in
lib/providers/apps_provider_lifecycle.dart), with `additionalSettings` as JSON in a string (`toJson` in lib/models/app.dart).
Obtainium's scanner checks each of these facts (`APP_LIST` in reap.scan.apps.obtainium), so a release that changes one stops its scan."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any, Iterable

from reap.device.adb import DeviceLike
from reap.errors import DeviceError
from reap.pack.model import BAD_DATA

DATA = "/storage/emulated/0/Android/data"
# An id Obtainium replaces with the package when it installs the app (`isTempId` in lib/models/app.dart).
_PLACEHOLDER = re.compile(r"[0-9]+|[0-9a-f]{12}")

Form = dict[str, Any]  # an entry as it is compared: its address, its source and each setting


@dataclass(frozen=True)
class AppList:
    """Obtainium's entries by id. `apps` is None when reap can't see them, for the reason in `why`; `no_folder` when that is
    because there is no list where reap looks, which is also so until Obtainium first starts."""

    apps: dict[str, Form] | None
    why: str = ""
    no_folder: bool = False


def _form(entry: dict[str, Any]) -> Form:
    """Leaves out every setting that can hold a credential: nothing after this sees one."""
    settings = entry.get("additionalSettings") or {}
    if isinstance(settings, str):
        settings = json.loads(settings)
    form = {f"settings.{key}": value for key, value in settings.items() if not key.endswith("-creds")}
    form["url"] = entry["url"]
    if entry.get("overrideSource"):
        form["source"] = entry["overrideSource"]
    return form


def _hash(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:12]


def list_script(package: str, data: str = DATA) -> str:
    """Prints `list` and each entry on a line of its own; `none` where there is no list; `refused` where the shell may not
    look. A file that can't be read is a line that isn't JSON."""
    app = f"{data}/{package}"
    return (
        f"if cd {app}/files/app_data 2>/dev/null && [ -r . ]; then echo list;"
        " for f in *.json; do if [ -e \"$f\" ]; then cat \"$f\" 2>/dev/null || echo unreadable; echo; fi; done;"
        f" elif [ -r {data} ] && {{ [ ! -e {app} ] || [ -r {app} ]; }} && [ ! -e {app}/files/app_data ]; then echo none;"
        " else echo refused; fi"
    )


def parse_list(output: str) -> AppList:
    # Not splitlines(): JSON may hold a U+2028 as it is, which that takes for the end of a line.
    said, *lines = output.split("\n")
    if said == "none":
        return AppList(None, "it has no app list where reap looks", no_folder=True)
    if said != "list":
        return AppList(None, "adb isn't allowed to read it")
    try:
        entries = [json.loads(line) for line in lines if line]
        return AppList({entry["id"]: _form(entry) for entry in entries})
    except BAD_DATA:
        return AppList(None, "a file in it isn't an entry as reap knows them")


def read_list(device: DeviceLike, package: str) -> AppList:
    try:
        return parse_list(device.shell(list_script(package)))
    except DeviceError:
        device.shell("true")  # a device that has gone raises again. The first error may quote the files, so it isn't shown
        return AppList(None, "the device refused the command")


def pack_entries(published: Iterable[Any]) -> dict[str, dict[str, Any]]:
    """The pack's entries by id, as published. One that is malformed can't be looked for, so it is left out."""
    entries = {}
    for entry in published:
        try:
            _form(entry)
            entries[entry["id"]] = entry
        except BAD_DATA:
            continue
    return entries


def form_hash(entry: dict[str, Any]) -> str:
    """The form the pack gives an entry, for the record."""
    return _hash(_form(entry))


def _differences(want: Form, have: Form) -> dict[str, str]:
    """What the pack gives the entry and Obtainium's doesn't have, each with a hash of the pack's value."""
    return {
        key: _hash(value)
        for key, value in want.items()
        if (key not in have or have[key] != value)
        # Obtainium turns it off itself where it can't compare the installed app's version (`reconcileInstallStatus`).
        and not (key == "settings.versionDetection" and value is True and have.get(key) is False)
    }


def lacking(entries: dict[str, dict[str, Any]], apps: dict[str, Form]) -> dict[str, dict[str, str]]:
    """The pack's entries that the list doesn't hold as the pack has them: by id, what differs, or nothing for one that
    isn't there at all."""
    others = [form for id, form in apps.items() if id not in entries]
    lacks = {}
    for id, entry in entries.items():
        want = _form(entry)
        if id in apps:
            if differs := _differences(want, apps[id]):
                lacks[id] = differs
        elif not (_PLACEHOLDER.fullmatch(id) and any(not _differences(want, form) for form in others)):
            lacks[id] = {}
    return lacks


def has_arrived(lacked: dict[str, dict[str, str]] | None, apps: dict[str, Form]) -> bool:
    """Whether a link was imported, from what the list lacked of it as it was sent; None, when reap couldn't see, never tells.
    An import writes every entry of its link, so a few are your own doing: added by hand after a missed tap, or removed
    after one that took."""

    def there(id: str, differed: dict[str, str]) -> bool:
        return id in apps and (not differed or any(_hash(apps[id].get(key)) == wanted for key, wanted in differed.items()))

    return lacked is not None and 2 * sum(there(id, differed) for id, differed in lacked.items()) >= len(lacked)
