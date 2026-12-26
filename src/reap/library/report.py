"""Your copy tool's report (docs/topics/library.md#the-report): one JSON document that says what a copy would do to a device,
or why there is none. The schema is closed: a report with a field missing, one too many or one of the wrong type is refused.
What comes out is in reap's words; the tool's own (`roms`, `sd`, `variant`) stay here and in `tool`."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from reap.errors import LibraryError

FORMAT = 1
KINDS = {"bios": "system_files", "roms": "games", "media": "artwork"}  # the tool's word -> reap's
STORAGES = {"sd": "card", "internal": "internal"}

# Why a system isn't copied, in the tool's words, and what each means.
NONE_IN_LIBRARY = ("no BIOS source", "no source ROMs")
NO_PLACE = ("no BIOS dir in this layout", "not in this layout")
MISSING = ("BIOS missing on the source", "ROMs missing on the source")
NO_ARTWORK = "media missing on the source"
_REASONS = (*NONE_IN_LIBRARY, *NO_PLACE, *MISSING, NO_ARTWORK)


@dataclass(frozen=True)
class Storage:
    """One of the device's storages, sizes in bytes: what is free on it, and what a copy leaves free."""

    root: str
    free: int
    keep_free: int


@dataclass(frozen=True)
class Transfer:
    """One folder a copy would fill: `files` and `bytes` are what the library holds for it, `send_files` and `send_bytes` what
    the device lacks of them. Games have the `set` a copy sends and `sets`, the size of each the library names (None: its
    folder isn't there). System files have `names`: each file's path under `to`, and its size."""

    kind: str
    system: str
    storage: str
    to: str
    files: int
    bytes: int
    send_files: int
    send_bytes: int
    set: str | None = None
    sets: dict[str, int | None] | None = None
    names: dict[str, int] | None = None


@dataclass(frozen=True)
class NotCopied:
    kind: str
    system: str
    reason: str


@dataclass(frozen=True)
class Report:
    serial: str
    storages: dict[str, Storage]
    transfers: tuple[Transfer, ...]
    not_copied: tuple[NotCopied, ...]
    macos_files: int

    def of(self, kind: str) -> list[Transfer]:
        return [transfer for transfer in self.transfers if transfer.kind == kind]

    def left_out(self, kind: str, *reasons: str) -> list[str]:
        """The systems the tool leaves out of a kind for any of these reasons."""
        return [each.system for each in self.not_copied if each.kind == kind and each.reason in reasons]

    @property
    def missing(self) -> bool:
        """Whether the library had none of the folders asked for, as when its disk isn't mounted: its machine still answers,
        with nothing to send. It is no sign that everything is copied."""
        return not self.transfers and any(each.reason in MISSING for each in self.not_copied)


@dataclass(frozen=True)
class Refusal:
    """Why there is no report, in the tool's words. `unreachable`: the library's machine or the device couldn't be reached,
    and the same command can work later."""

    unreachable: bool
    message: str


def read_report(text: str) -> Report | Refusal:
    """The document the tool printed. A LibraryError says what isn't as the schema has it."""
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise LibraryError(f"your copy tool printed something other than its report ({exc})") from exc
    if isinstance(data, dict) and data.get("format") != FORMAT:
        raise LibraryError(f"your copy tool's report has format {data.get('format')!r}, and reap reads format {FORMAT}: one of the"
                           " two is newer than the other")
    try:
        if isinstance(data, dict) and "refused" in data:
            refused = _record(_record(data, "the report", "format", "refused")["refused"], "refused", "why", "message")
            why = _one_of(refused["why"], "refused.why", ("unreachable", "refused"))
            return Refusal(why == "unreachable", " ".join(_text(refused["message"], "refused.message").split()))
        return _report(data)
    except ValueError as exc:
        raise LibraryError(f"your copy tool's report isn't one reap can read: {exc}") from exc


def _report(data: Any) -> Report:
    _record(data, "the report", "format", "device", "storages", "transfers", "not_copied", "macos_files")
    device = _record(data["device"], "device", "serial", "model")
    if device["model"] is not None:
        _text(device["model"], "device.model")
    storages = {}
    for name, each in _map(data["storages"], "storages").items():
        here = f"storages.{name}"
        _record(each, here, "root", "free", "keep_free")
        storages[STORAGES[_one_of(name, "storages", STORAGES)]] = Storage(
            _folder(each["root"], f"{here}.root"), _count(each["free"], f"{here}.free"), _count(each["keep_free"], f"{here}.keep_free"),
        )
    skipped = []
    for index, each in enumerate(_list(data["not_copied"], "not_copied")):
        here = f"not_copied[{index}]"
        _record(each, here, "kind", "system", "reason")
        skipped.append(NotCopied(
            KINDS[_one_of(each["kind"], f"{here}.kind", KINDS)], _text(each["system"], f"{here}.system"),
            _one_of(each["reason"], f"{here}.reason", _REASONS),
        ))
    return Report(
        _text(device["serial"], "device.serial"), storages,
        tuple(_transfer(each, f"transfers[{index}]", storages) for index, each in enumerate(_list(data["transfers"], "transfers"))),
        tuple(skipped), _count(data["macos_files"], "macos_files"),
    )


def _transfer(data: Any, here: str, storages: dict[str, Storage]) -> Transfer:
    kind = _one_of(_map(data, here).get("kind"), f"{here}.kind", KINDS)
    own = {"roms": ("variant", "variants"), "bios": ("names",), "media": ()}[kind]
    _record(data, here, "kind", "system", "storage", "to", "files", "bytes", "send", *own)
    storage = STORAGES[_one_of(data["storage"], f"{here}.storage", STORAGES)]
    if storage not in storages:
        raise ValueError(f"{here}.storage: `{data['storage']}` isn't in storages")
    to = _folder(data["to"], f"{here}.to")
    if not to.startswith(f"{storages[storage].root}/"):
        raise ValueError(f"{here}.to: {to} isn't on its storage, {storages[storage].root}")
    send = _record(data["send"], f"{here}.send", "files", "bytes")
    chosen = sets = names = None
    if kind == "roms":
        sets = {name: None if size is None else _count(size, f"{here}.variants.{name}")
                for name, size in _map(data["variants"], f"{here}.variants").items()}
        chosen = _one_of(data["variant"], f"{here}.variant", sets)
    elif kind == "bios":
        names = {name: _count(size, f"{here}.names.{name}") for name, size in _map(data["names"], f"{here}.names").items()}
    return Transfer(
        KINDS[kind], _text(data["system"], f"{here}.system"), storage, to,
        _count(data["files"], f"{here}.files"), _count(data["bytes"], f"{here}.bytes"),
        _count(send["files"], f"{here}.send.files"), _count(send["bytes"], f"{here}.send.bytes"), chosen, sets, names,
    )


def _map(value: Any, here: str) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"{here}: expected a map, not {value!r}")
    return value


def _list(value: Any, here: str) -> list:
    if not isinstance(value, list):
        raise ValueError(f"{here}: expected a list, not {value!r}")
    return value


def _record(value: Any, here: str, *fields: str) -> dict:
    """A map with exactly these fields."""
    got = _map(value, here).keys()
    if lacks := [field for field in fields if field not in got]:
        raise ValueError(f"{here}: no `{lacks[0]}`")
    if more := sorted(got - set(fields)):
        raise ValueError(f"{here}: unknown field `{more[0]}`")
    return value


def _text(value: Any, here: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{here}: expected text, not {value!r}")
    return value


def _one_of(value: Any, here: str, choices: Any) -> str:
    if not isinstance(value, str) or value not in choices:
        raise ValueError(f"{here}: {value!r} is none of {', '.join(choices)}")
    return value


def _folder(value: Any, here: str) -> str:
    if not _text(value, here).startswith("/") or value.endswith("/"):
        raise ValueError(f"{here}: expected an absolute path with no / at its end, not {value!r}")
    return value


def _count(value: Any, here: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{here}: expected a whole number, 0 or more, not {value!r}")
    return value
