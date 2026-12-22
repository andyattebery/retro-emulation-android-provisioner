"""Each model's controller facts, reap/data/models/<profile>.json (docs/topics/devices.md#controllers): a closed schema,
written like the stored scan."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from reap.appdata.common import SLOTS, _check, _drop_none, _json, _lines, _record, _text_field, _write_atomic
from reap.errors import ConfigError

# A model's controller facts (docs/topics/devices.md#controllers), in data/models/<profile>.json. An arrangement is
# one of device.controller_mode's values; labels say where A is printed: east (nintendo) or south (xbox); the
# arrangement switch is a key in one of Android's settings tables.
CONTROLLER_FORMAT = 1
ARRANGEMENTS = ("xbox", "retro")
LABELS = ("nintendo", "xbox")
SETTINGS_TABLES = ("system", "secure", "global")
SIGNS = ("+", "-")


def _number(name: str, value: Any) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"{name} is a whole number, not {value!r}")


_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


@dataclass(frozen=True)
class Signal:
    """What one press of a slot sent: an Android keycode, an axis and the way it moved, or both (a trigger can)."""

    key: int | None = None
    axis: int | None = None
    sign: str | None = None

    def __post_init__(self) -> None:
        if self.key is None and self.axis is None:
            raise ValueError("a signal has a key, an axis or both")
        for name in ("key", "axis"):
            if getattr(self, name) is not None:
                _number(name, getattr(self, name))
        if self.axis is None and self.sign is not None:
            raise ValueError("only an axis has a sign")
        if self.axis is not None:
            if self.sign is None:
                raise ValueError("an axis needs a sign")
            _check("sign", self.sign, SIGNS)


@dataclass(frozen=True)
class Pad:
    """The pad as Android sees it in one arrangement: its name, vendor and product ids, and input descriptor."""

    name: str
    vendor: str
    product: str
    descriptor: str

    def __post_init__(self) -> None:
        for name in ("name", "vendor", "product", "descriptor"):
            _text_field(name, getattr(self, name))


@dataclass(frozen=True)
class Switch:
    """The vendor's controller-style switch: a key in one of Android's settings tables, and its value in each
    arrangement."""

    table: str
    key: str
    values: dict[str, str]

    def __post_init__(self) -> None:
        _check("table", self.table, SETTINGS_TABLES)
        _text_field("key", self.key)
        if not isinstance(self.values, dict) or set(self.values) != set(ARRANGEMENTS):
            raise ValueError(f"values names both arrangements, {' and '.join(ARRANGEMENTS)}, not {self.values!r}")
        for arrangement in ARRANGEMENTS:
            if not isinstance(self.values[arrangement], str):
                raise ValueError(f"values.{arrangement} is text, not {self.values[arrangement]!r}")
        object.__setattr__(self, "values", {arrangement: self.values[arrangement] for arrangement in ARRANGEMENTS})


@dataclass(frozen=True)
class Probed:
    """What the facts were probed on, which a firmware update changes: the model string, ro.build.fingerprint, the
    Android version, and the date."""

    model: str
    fingerprint: str
    android: int
    date: str

    def __post_init__(self) -> None:
        _text_field("model", self.model)
        _text_field("fingerprint", self.fingerprint)
        if not isinstance(self.android, int) or isinstance(self.android, bool) or self.android < 1:
            raise ValueError(f"android is the Android version, a whole number, not {self.android!r}")
        if not isinstance(self.date, str) or not _DATE.fullmatch(self.date):
            raise ValueError(f"date is YYYY-MM-DD, not {self.date!r}")


@dataclass(frozen=True)
class Arrangement:
    """The pad in one arrangement, and what each of the 24 slots sends: None for one the pad doesn't send."""

    pad: Pad
    slots: dict[str, Signal | None]

    def __post_init__(self) -> None:
        if not isinstance(self.slots, dict):
            raise ValueError(f"slots maps each slot to its signal, not {self.slots!r}")
        for slot in self.slots:
            _check("slot", slot, SLOTS)
        missing = [slot for slot in SLOTS if slot not in self.slots]
        if missing:
            raise ValueError(f"missing {', '.join(missing)}")
        object.__setattr__(self, "slots", {slot: self.slots[slot] for slot in SLOTS})


@dataclass(frozen=True)
class Controller:
    """A model's controller facts (docs/topics/devices.md#controllers): the built-in profile they belong to, what they
    were probed on, where the letters are printed, the arrangement switch (None on a model with one arrangement), and
    each arrangement's pad and slots. data/models/<profile>.json holds them; load_builtin attaches them to the
    profile as its `controller:` block."""

    profile: str
    probed: Probed
    labels: str
    switch: Switch | None
    arrangements: dict[str, Arrangement]

    def __post_init__(self) -> None:
        _text_field("profile", self.profile)
        _check("labels", self.labels, LABELS)
        if not isinstance(self.arrangements, dict) or not self.arrangements:
            raise ValueError("arrangements names at least one arrangement")
        names = list(self.arrangements)
        for name in names:
            try:
                _check("arrangement", name, ARRANGEMENTS)
            except ValueError as exc:
                raise ValueError(f"arrangements: {exc}") from None
        if self.switch is None and len(names) != 1:
            raise ValueError(f"arrangements: one arrangement without a switch, not {', '.join(names)}")
        if self.switch is not None and set(names) != set(self.switch.values):
            raise ValueError(f"arrangements: one for each of the switch's values, {', '.join(self.switch.values)}, not {', '.join(names)}")
        object.__setattr__(self, "arrangements", {name: self.arrangements[name] for name in ARRANGEMENTS if name in self.arrangements})


_CONTROLLER_FIELDS = ("probed", "labels", "switch", "arrangements")


def _built(path: str, build: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
    try:
        return build(*args, **kwargs)
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from None


def controller_from(data: Any, *, profile: str | None = None) -> Controller:
    """Controller facts from their JSON: a models file's, which carries its format and profile, or a profile's
    `controller:` block, which carries neither, so `profile` names it. The data's own profile wins. A ValueError
    names the field that's wrong."""
    if not isinstance(data, dict):
        raise ValueError(f"expected a map, not {data!r}")
    if data.get("format", CONTROLLER_FORMAT) != CONTROLLER_FORMAT:
        raise ValueError(f"format {data['format']!r} isn't {CONTROLLER_FORMAT}; accept it again")
    _record(data, "", _CONTROLLER_FIELDS, ("format", "profile"))
    profile = data.get("profile", profile)
    if profile is None:
        raise ValueError("needs profile, the name of the model profile the facts belong to")
    probed = _built("probed", Probed, **_record(data["probed"], "probed", ("model", "fingerprint", "android", "date")))
    switch = data["switch"]
    if switch is not None:
        switch = _built("switch", Switch, **_record(switch, "switch", ("table", "key", "values")))
    if not isinstance(data["arrangements"], dict):
        raise ValueError(f"arrangements: expected a map, not {data['arrangements']!r}")
    arrangements = {}
    for name, given in data["arrangements"].items():
        here = f"arrangements.{name}"
        given = _record(given, here, ("pad", "slots"))
        pad = _built(f"{here}.pad", Pad, **_record(given["pad"], f"{here}.pad", ("name", "vendor", "product", "descriptor")))
        if not isinstance(given["slots"], dict):
            raise ValueError(f"{here}.slots: expected a map, not {given['slots']!r}")
        slots = {}
        for slot, signal in given["slots"].items():
            at = f"{here}.slots.{slot}"
            slots[slot] = None if signal is None else _built(at, Signal, **_record(signal, at, (), ("key", "axis", "sign")))
        arrangements[name] = _built(f"{here}.slots", Arrangement, pad, slots)
    return Controller(profile, probed, data["labels"], switch, arrangements)


def _signal_json(s: Signal | None) -> dict[str, Any] | None:
    return None if s is None else _drop_none([("key", s.key), ("axis", s.axis), ("sign", s.sign)])


def controller_json(c: Controller) -> dict[str, Any]:
    """The facts as a profile's `controller:` block: a models file's form without its format and profile."""
    return {
        "probed": asdict(c.probed),
        "labels": c.labels,
        "switch": asdict(c.switch) if c.switch is not None else None,
        "arrangements": {
            name: {"pad": asdict(a.pad), "slots": {slot: _signal_json(signal) for slot, signal in a.slots.items()}}
            for name, a in c.arrangements.items()
        },
    }


def dump_controller(c: Controller) -> str:
    """The facts as data/models/<profile>.json holds them: format and profile, then controller_json's keys, in a fixed
    order with one slot per line in SLOTS order, so that a diff shows exactly what changed."""
    block = controller_json(c)
    arrangements: list[str] = []
    for i, (name, arrangement) in enumerate(block["arrangements"].items()):
        slots = [f"{_json(slot)}: {_json(signal)}" for slot, signal in arrangement["slots"].items()]
        arrangements += [
            f"    {_json(name)}: {{",
            f'      "pad": {_json(arrangement["pad"])},',
            '      "slots": {',
            *_lines(slots, "        "),
            "      }",
            "    }" + ("," if i < len(block["arrangements"]) - 1 else ""),
        ]
    lines = [
        "{",
        f'  "format": {CONTROLLER_FORMAT},',
        f'  "profile": {_json(c.profile)},',
        f'  "probed": {_json(block["probed"])},',
        f'  "labels": {_json(block["labels"])},',
        f'  "switch": {_json(block["switch"])},',
        '  "arrangements": {',
        *arrangements,
        "  }",
        "}",
    ]
    return "\n".join(lines) + "\n"


def save_controller(models_dir: Path, c: Controller) -> None:
    _write_atomic(Path(models_dir) / f"{c.profile}.json", dump_controller(c))


def load_controller(models_dir: Path, profile: str) -> Controller | None:
    """The facts in <models_dir>/<profile>.json, or None when there's no such file. The profile they belong to is the
    one the file names, so a probe session's facts.json reads as load_controller(folder, "facts"). A file that isn't
    exactly what dump_controller writes for its facts is refused, as load_stored refuses a hand-edited stored scan."""
    path = Path(models_dir) / f"{profile}.json"
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, ValueError) as exc:
        raise ConfigError(f"{path}: not readable JSON ({exc})") from exc
    try:
        controller = controller_from(data)
    except ValueError as exc:
        raise ConfigError(f"{path}: {exc}") from exc
    if dump_controller(controller) != text:
        raise ConfigError(f"{path}: not exactly what accept writes, so it was edited by hand; accept it again")
    return controller
