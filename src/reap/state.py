"""What reap did to one device: var/devices/<serial>/state.json (docs/topics/install.md#state-and-cache)."""

from __future__ import annotations

import json
import operator
import os
from collections.abc import Callable, Collection
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

EMPTY = {
    "pack": None, "apps": {}, "cores": {}, "retroarch": {}, "obtainium_import": None, "settings": {}, "places": {},
    "presets": {}, "options": {}, "kept": {}, "themes": {},
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_json_atomic(path: Path, data, *, indent: int | None = 2) -> None:
    """Write a temporary file next to `path`, then rename it over `path`."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=indent, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)


@dataclass(frozen=True)
class OptionsRecord:
    """What reap knows of one core options file, or of an app's file whose keys it leaves once you changed them on the device: `values`, by option or
    key path, the value it last wrote there or found there as wanted; `made`, whether it made the file; `there`, whether the file was there then, since a
    value can be right without one; `begun`, each option of a write it never saw finished, with the value before, the one to come and whether you typed
    that; and `untyped`, the value of each that nobody typed for that file, or that your config has stopped naming: what tells a value of reap's own, and
    not one to hold you to. For an app's file, `place` is which of its files it is, and `at` when reap last recorded a key of it."""

    values: dict[str, str] = field(default_factory=dict)
    made: bool = False
    begun: dict[str, tuple[str | None, str, bool]] = field(default_factory=dict)
    untyped: dict[str, str] = field(default_factory=dict)
    there: bool = True
    place: str | None = None
    at: str = field(default="", compare=False)

    def known(
        self, held: Callable[[str], str | None], typed: bool, same: Callable[[str, str], bool] = operator.eq,
    ) -> dict[str, str]:
        """What counts as on record for a value you `typed`, or for one nobody did: `values`, with each option of an unfinished write
        that the file, by what it `held`, has another value for than before it: that write landed, whatever the value is now. For a
        value nobody typed, `untyped` too. `same` says whether two texts are one value to the app."""
        landed = {
            name: new for name, (old, new, was_typed) in self.begun.items()
            if (was_typed or not typed) and (now := held(name)) is not None and (old is None or not same(now, old))
        }
        return {**({} if typed else self.untyped), **self.values, **landed}


def _begin(record: dict, changes: dict[str, tuple[str | None, str, bool]]) -> None:
    record.setdefault("begun", {}).update({name: list(change) for name, change in changes.items()})


def _settle(record: dict, values: dict[str, str], typed: Collection[str]) -> None:
    for name, value in values.items():
        for past in ("values", "untyped", "begun"):
            record.get(past, {}).pop(name, None)
        (record["values"] if name in typed else record.setdefault("untyped", {}))[name] = value


def _keep(record: dict, names: dict[str, bool]) -> None:
    for name in [name for name in record["values"] if not names.get(name)]:
        record.setdefault("untyped", {})[name] = record["values"].pop(name)
    record["begun"] = {
        name: [old, new, was_typed and names[name]] for name, (old, new, was_typed) in record.get("begun", {}).items() if name in names
    }


class DeviceState:
    def __init__(self, path: Path, data: dict):
        self.path = Path(path)
        self.data = data
        self._written: str | None = None  # what the file holds, as far as this run knows

    @classmethod
    def load(cls, path: Path) -> DeviceState:
        """Raises OSError or ValueError when the file can't be read or isn't a JSON object. The caller turns that
        into a ReapError: reap.errors is in this module's layer, so it can't be imported here."""
        path = Path(path)
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        if not isinstance(data, dict):
            raise ValueError("not a JSON object")
        written = json.dumps(data, sort_keys=True)
        for section in ("pack", "obtainium_import"):
            # A file from while the pack had two files also names the variant. It's ignored and goes with the next write.
            if isinstance(data.get(section), dict):
                data[section].pop("variant", None)
        state = cls(path, {**json.loads(json.dumps(EMPTY)), **data})
        state._written = written
        return state

    def record_pack(self, tag: str) -> None:
        self.data["pack"] = {"tag": tag}

    def record_app(
        self, package: str, key: str, version_code: int, version_name: str, sha256: str, source_url: str | None
    ) -> None:
        self.data["apps"][package] = {
            "key": key,
            "version_code": version_code,
            "version_name": version_name,
            "source_url": source_url,
            "sha256": sha256,
            "installed_at": now(),
        }

    def record_core(self, core: str, build: str, crc: str) -> None:
        self.data["cores"][core] = {"build": build, "crc": crc, "installed_at": now()}

    def record_obtainium_import(self, tag: str, first_install_time: str | None, arrived: dict[str, str], sent: list[dict]) -> None:
        """`first_install_time` is Obtainium's, from dumpsys; None when dumpsys didn't find Obtainium. `arrived` and `sent` are
        in docs/topics/install.md#state-and-cache."""
        self.data["obtainium_import"] = {
            "tag": tag,
            "obtainium_first_install_time": first_install_time,
            "sent_at": now(),
            "arrived": arrived,
            "sent": sent,
        }

    def record_obtainium_arrived(self, arrived: dict[str, str]) -> None:
        self.data["obtainium_import"]["arrived"].update(arrived)

    def listed(self, app: str) -> dict[str, str]:
        """The instructions reap listed for the app, by setting: the text it printed
        (docs/topics/writing.md#what-reap-records)."""
        entry = self.data["settings"].get(app) or {}
        return {label: record["text"] for label, record in (entry.get("listed") or {}).items()}

    def settings_first_install(self, app: str) -> str | None:
        """The app's firstInstallTime when its records were made; None when there are none."""
        return (self.data["settings"].get(app) or {}).get("first_install_time")

    def record_listed(self, app: str, label: str, text: str, first_install_time: str | None) -> None:
        """An instruction listed for the app, under its setting, beside the app's other records. A label and one under
        it (`folders.roms`, `folders.roms.<system>`) ask for one place in two ways, so recording one drops the other."""
        entry = self.data["settings"].setdefault(app, {})
        entry["first_install_time"] = first_install_time
        listed = entry.setdefault("listed", {})
        for other in [other for other in listed if other.startswith(f"{label}.") or label.startswith(f"{other}.")]:
            del listed[other]
        listed[label] = {"text": text, "at": now()}

    def forget_settings(self, app: str) -> None:
        """Drop the app's records: it was reinstalled, so what reap listed is listed again."""
        self.data["settings"].pop(app, None)

    def record_place(self, app: str, place: str, path: str) -> None:
        """The folder where reap found a place: something reap saw, not something it asked for."""
        self.data["places"].setdefault(app, {})[place] = {"found": path, "at": now()}

    def places_found(self, app: str) -> dict[str, str]:
        """Where reap last found each of the app's places, by place."""
        return {place: record["found"] for place, record in (self.data["places"].get(app) or {}).items()}

    def presets_written(self, app: str, first_install_time: str | None) -> dict[str, str]:
        """The shader presets reap wrote for the app, by path on the device: each one's text
        (docs/topics/writing.md#what-reap-records). None of them where they were made under another firstInstallTime:
        the app was reinstalled since."""
        entry = self.data["presets"].get(app) or {}
        if entry.get("first_install_time") != first_install_time:
            return {}
        return {path: record["text"] for path, record in (entry.get("written") or {}).items()}

    def presets_begun(self, app: str, first_install_time: str | None) -> dict[str, str]:
        """The shader presets reap began to write and never saw finished, by path on the device: the text each was to
        have. The file may hold the start of it. None of them under another firstInstallTime, as for those written."""
        entry = self.data["presets"].get(app) or {}
        return dict(entry.get("begun") or {}) if entry.get("first_install_time") == first_install_time else {}

    def _presets(self, app: str, first_install_time: str | None) -> dict:
        """The app's preset records, to add to. Those from another install go first."""
        entry = self.data["presets"].get(app) or {}
        if entry.get("first_install_time") != first_install_time:
            entry = {"first_install_time": first_install_time, "written": {}}
        self.data["presets"][app] = entry
        return entry

    def begin_preset(self, app: str, path: str, text: str, first_install_time: str | None) -> None:
        """A preset reap is about to write: on record until record_preset says it's written."""
        self._presets(app, first_install_time).setdefault("begun", {})[path] = text

    def record_preset(self, app: str, path: str, text: str, first_install_time: str | None) -> None:
        """A preset reap wrote, or found to be what the config says."""
        entry = self._presets(app, first_install_time)
        entry.setdefault("written", {})[path] = {"text": text, "at": now()}
        entry.get("begun", {}).pop(path, None)

    def options_recorded(self, app: str, first_install_time: str | None) -> dict[str, OptionsRecord]:
        """The app's core options files, by path on the device (docs/topics/writing.md#what-reap-records). None of them where they
        were made under another firstInstallTime, as for the presets."""
        return self._recorded("options", app, first_install_time)

    def kept_recorded(self, app: str, first_install_time: str | None) -> dict[str, OptionsRecord]:
        """The app's files whose keys are left once you changed them on the device, by path on the device (docs/topics/writing.md#a-key-you-changed-on-
        the-device). None of them under another firstInstallTime, as for the options."""
        return self._recorded("kept", app, first_install_time)

    def _recorded(self, section: str, app: str, first_install_time: str | None) -> dict[str, OptionsRecord]:
        entry = self.data[section].get(app) or {}
        if entry.get("first_install_time") != first_install_time:
            return {}
        return {
            name: OptionsRecord(
                dict(record["values"]), record.get("made", False), {key: tuple(each) for key, each in record.get("begun", {}).items()},
                dict(record.get("untyped", {})), record.get("there", True), record.get("place"), record.get("at", ""),
            )
            for name, record in entry.get("files", {}).items()
        }

    def _files(self, section: str, app: str, first_install_time: str | None) -> dict[str, dict]:
        """The app's records of files in one section, to add to. Those from another install go first."""
        entry = self.data[section].get(app) or {}
        if entry.get("first_install_time") != first_install_time:
            entry = {"first_install_time": first_install_time, "files": {}}
        self.data[section][app] = entry
        return entry.setdefault("files", {})

    def _options(self, app: str, path: str, first_install_time: str | None, made: bool) -> dict:
        """One options file's record, to add to: a new one where reap `made` the file."""
        files = self._files("options", app, first_install_time)
        if made or path not in files:
            files[path] = {"values": {}, "made": made, "there": True}
        return files[path]

    def begin_options(
        self, app: str, path: str, changes: dict[str, tuple[str | None, str, bool]], first_install_time: str | None, made: bool
    ) -> None:
        """Options reap is about to write, each with the value before, the one to come and whether you typed that: on record until record_options says they're
        written."""
        _begin(self._options(app, path, first_install_time, made), changes)

    def record_options(
        self, app: str, path: str, values: dict[str, str], typed: Collection[str], first_install_time: str | None, made: bool = False,
        there: bool = True,
    ) -> None:
        """The options reap wrote in a file, or found as wanted, over those on record, with which of them somebody `typed` for it; not
        `there`, they are right with no file, and what a file had before is forgotten."""
        record = self._options(app, path, first_install_time, made)
        if record["there"] and not there:
            record = self._options(app, path, first_install_time, made=True)  # a new record
        record.update({"at": now(), "there": there, "made": record["made"] and there})
        _settle(record, values, typed)

    def keep_options(self, app: str, in_effect: dict[str, dict[str, bool]], first_install_time: str | None) -> None:
        """Of each file in `in_effect`, only the options you typed there, those with true, stay in the record's `values`: one taken out of the
        config is new when you put it back, whatever became of a write of it."""
        entry = self.data["options"].get(app) or {}
        for path, names in in_effect.items() if entry.get("first_install_time") == first_install_time else ():
            if path in entry.get("files", {}):
                _keep(entry["files"][path], names)

    def _kept(self, app: str, place: str, path: str, first_install_time: str | None) -> dict:
        """The record of one of the app's files whose keys are left, the one of `place` at `path`, to add to."""
        return self._files("kept", app, first_install_time).setdefault(path, {"place": place, "values": {}})

    def begin_kept(
        self, app: str, place: str, path: str, changes: dict[str, tuple[str | None, str, bool]], first_install_time: str | None,
    ) -> None:
        """Keys reap is about to write in a file whose keys are left once you changed them, each as `begin_options` has it."""
        _begin(self._kept(app, place, path, first_install_time), changes)

    def record_kept(
        self, app: str, place: str, path: str, values: dict[str, str], typed: Collection[str], first_install_time: str | None,
    ) -> None:
        """The keys reap wrote in such a file, or found as wanted, with which of them somebody `typed`."""
        record = self._kept(app, place, path, first_install_time)
        record["at"] = now()
        _settle(record, values, typed)

    def keep_kept(
        self, app: str, path: str, in_effect: dict[str, bool] | None, first_install_time: str | None, was: str | None = None,
        drop: Collection[str] = (),
    ) -> None:
        """Of such a file's record, what still counts: of the keys, those `in_effect` as `keep_options` has it, or all, where that is None, and none of
        those in `drop`. `was` is the path the record is under now, where the file has moved since: it is copied from there."""
        if (was or path) not in self.kept_recorded(app, first_install_time):
            return
        files = self._files("kept", app, first_install_time)
        if was is not None:
            files[path] = {**json.loads(json.dumps(files[was])), "at": now()}
        for name in drop:
            for past in ("values", "untyped", "begun"):
                files[path].get(past, {}).pop(name, None)
        if in_effect is not None:
            _keep(files[path], in_effect)

    def forget_kept(self, app: str, path: str) -> None:
        """Drop such a file's record: the file is gone."""
        (self.data["kept"].get(app) or {}).get("files", {}).pop(path, None)

    def record_theme(self, app: str, name: str, source: str) -> None:
        """A theme reap copied to the device from `source`, its folder in the workspace. Nothing goes by it: the folders on the device say
        what is there."""
        self.data["themes"].setdefault(app, {}).setdefault("copied", {})[name] = {"from": source, "at": now()}

    def save(self) -> None:
        """Writes the file only where something changed since this run last read or wrote it: during the long copy of a library
        another run may be the one that writes here (docs/topics/library.md#a-second-run-beside-the-copy)."""
        data = json.dumps(self.data, sort_keys=True)
        if data != self._written:
            write_json_atomic(self.path, self.data)
            self._written = data
