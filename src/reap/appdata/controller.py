"""A model's controller facts (docs/topics/devices.md#controllers): a closed schema, held in its models file beside the
screen facts."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from reap.appdata.common import SLOTS, Probed, _built, _check, _drop_none, _json, _lines, _record, _text_field

# An arrangement is one of device.controller_mode's values; labels say where A is printed: east (nintendo) or south
# (xbox); the arrangement switch is a key in one of Android's settings tables.
ARRANGEMENTS = ("xbox", "retro")
LABELS = ("nintendo", "xbox")
SETTINGS_TABLES = ("system", "secure", "global")
SIGNS = ("+", "-")


def _number(name: str, value: Any) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"{name} is a whole number, not {value!r}")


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
    each arrangement's pad and slots."""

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


def controller_from(data: Any, *, profile: str) -> Controller:
    """Controller facts from their JSON, a models file's `controller` or a profile's `controller:` block. Neither names
    the profile they belong to, so `profile` does. A ValueError names the field that's wrong."""
    _record(data, "", _CONTROLLER_FIELDS)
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
    """The facts as a models file's `controller` and a profile's `controller:` block."""
    return {
        "probed": asdict(c.probed),
        "labels": c.labels,
        "switch": asdict(c.switch) if c.switch is not None else None,
        "arrangements": {
            name: {"pad": asdict(a.pad), "slots": {slot: _signal_json(signal) for slot, signal in a.slots.items()}}
            for name, a in c.arrangements.items()
        },
    }


def controller_lines(c: Controller) -> list[str]:
    """The block as a models file lays it out: controller_json's keys, with one slot per line in SLOTS order."""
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
    return [
        "{",
        f'  "probed": {_json(block["probed"])},',
        f'  "labels": {_json(block["labels"])},',
        f'  "switch": {_json(block["switch"])},',
        '  "arrangements": {',
        *arrangements,
        "  }",
        "}",
    ]
