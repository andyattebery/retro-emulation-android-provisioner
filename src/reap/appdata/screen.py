"""A model's screen facts (docs/topics/devices.md#screens): a closed schema, held in its models file beside the
controller facts."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any

from reap.appdata.common import Probed, _built, _json, _lines, _record, _text_field


def stored_rate(value: float) -> int | float:
    """A refresh rate as reap stores it: to two places, and a whole number where that is one. Android's `60.000004` is
    60 and its `59.94` stays."""
    rounded = round(value, 2)
    return int(rounded) if rounded == int(rounded) else rounded


def _size(name: str, value: Any) -> tuple[int, int]:
    whole = isinstance(value, (list, tuple)) and len(value) == 2 and all(type(n) is int and n > 0 for n in value)
    if not whole:
        raise ValueError(f"{name} is a width and a height, two whole numbers, not {value!r}")
    return (value[0], value[1])


@dataclass(frozen=True)
class Screen:
    """One built-in screen: Android's name for it, its size with the handheld as it's held, its panel's size, and the
    rates of its modes, ascending. `presentation` is Android's flag for a display meant for a second picture, as the
    Thor's lower screen has."""

    name: str
    held: tuple[int, int]
    panel: tuple[int, int]
    rates: tuple[int | float, ...]
    presentation: bool = False

    def __post_init__(self) -> None:
        _text_field("name", self.name)
        for name in ("held", "panel"):
            object.__setattr__(self, name, _size(name, getattr(self, name)))
        if sorted(self.held) != sorted(self.panel):
            raise ValueError(f"held and panel are the same two numbers in either order, not {self.held} and {self.panel}")
        given = self.rates
        if not isinstance(given, (list, tuple)) or not given:
            raise ValueError(f"rates lists at least one refresh rate, not {given!r}")
        for each in given:
            if type(each) not in (int, float) or not math.isfinite(each) or each <= 0 or each != stored_rate(each):
                raise ValueError(f"a rate is a number above 0 with at most two decimal places, not {each!r}")
        rates = tuple(stored_rate(each) for each in given)
        if list(rates) != sorted(set(rates)):
            raise ValueError(f"rates are ascending, each once, not {list(rates)}")
        object.__setattr__(self, "rates", rates)
        if not isinstance(self.presentation, bool):
            raise ValueError(f"presentation is true or false, not {self.presentation!r}")


@dataclass(frozen=True)
class ScreenFacts:
    """A model's screens, in Android's display order, so the first is the one apps open on, and what they were read
    from."""

    probed: Probed
    screens: tuple[Screen, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "screens", tuple(self.screens))
        names = [screen.name for screen in self.screens]
        if not names:
            raise ValueError("screens lists at least one screen")
        repeated = sorted({name for name in names if names.count(name) > 1})
        if repeated:
            raise ValueError(f"screens: two are named {repeated[0]}")


def screen_from(data: Any) -> ScreenFacts:
    """Screen facts from their JSON, a models file's `screen` or a profile's `screen:` block. A ValueError names the
    field that's wrong."""
    _record(data, "", ("probed", "screens"))
    probed = _built("probed", Probed, **_record(data["probed"], "probed", ("model", "fingerprint", "android", "date")))
    if not isinstance(data["screens"], list):
        raise ValueError(f"screens: expected a list, not {data['screens']!r}")
    screens = []
    for number, given in enumerate(data["screens"]):
        at = f"screens[{number}]"
        screens.append(_built(at, Screen, **_record(given, at, ("name", "held", "panel", "rates"), ("presentation",))))
    return ScreenFacts(probed, tuple(screens))


def screen_json(facts: ScreenFacts) -> dict[str, Any]:
    """The facts as a models file's `screen` and a profile's `screen:` block; `presentation` only where it's true."""
    screens = []
    for s in facts.screens:
        screen = {"name": s.name, "held": list(s.held), "panel": list(s.panel), "rates": list(s.rates)}
        screens.append({**screen, "presentation": True} if s.presentation else screen)
    return {"probed": asdict(facts.probed), "screens": screens}


def screen_lines(facts: ScreenFacts) -> list[str]:
    """The block as a models file lays it out: one screen per line."""
    block = screen_json(facts)
    screens = [_json(screen) for screen in block["screens"]]
    return ["{", f'  "probed": {_json(block["probed"])},', '  "screens": [', *_lines(screens), "  ]", "}"]
