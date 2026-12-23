"""The model probe's reader of a device's screens, in `dumpsys display` (docs/topics/scanning.md#the-model-probe)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from reap.appdata import Screen, stored_rate

# One line for each display device: DisplayDeviceInfo{"Built-in Screen": uniqueId="…", …, type INTERNAL, …}
_DEVICE = re.compile(r'\s*DisplayDeviceInfo\{"(?P<name>.*?)": uniqueId=(?P<rest>.*)')
_TYPE = re.compile(r", type (?P<type>[A-Z_]+)[,}]")
_MODES = re.compile(r", supportedModes \[(?P<modes>.*?)\], colorMode ")  # each mode holds a list of its own
_MODE = re.compile(r"\{id=\d+, width=(?P<width>\d+), height=(?P<height>\d+), fps=(?P<fps>\d+(?:\.\d+)?),")
_PRESENTATION = re.compile(r", FLAG_PRESENTATION[,}]")
# One line for each logical display, with its size as held; `null` where Android's window manager has set none.
# Android prints a quote after the id: `displayId 0",`
_LOGICAL = re.compile(r"\s*mOverrideDisplayInfo=(?P<info>.*)")
_INFO = re.compile(
    r'DisplayInfo\{"(?P<name>.*?)", displayId (?P<id>\d+)"?,.*?'
    r", real (?P<width>\d+) x (?P<height>\d+),.*?, rotation (?P<rotation>[0-3]),"
)


@dataclass(frozen=True)
class Shown:
    """One built-in screen, and the rotation it was read at (quarter turns from the panel's own way up), which is for
    the person at the probe to judge its size as held by, and isn't stored."""

    screen: Screen
    rotation: int


def _short(line: str) -> str:
    line = line.strip()
    return line if len(line) <= 80 else f"{line[:80]}…"


def _panel(name: str, rest: str) -> tuple[tuple[int, int], tuple[int | float, ...]]:
    """A display device's panel size and its modes' rates, from its supportedModes."""
    found = _MODES.search(rest)
    modes = list(_MODE.finditer(found["modes"])) if found else []
    if not modes or len(modes) != found["modes"].count("{id="):
        raise ValueError(f"can't read the modes of {name}")
    sizes = sorted({(int(mode["width"]), int(mode["height"])) for mode in modes})
    if len(sizes) > 1:
        raise ValueError(f"{name}'s modes differ in size: {', '.join(f'{w}x{h}' for w, h in sizes)}")
    return sizes[0], tuple(sorted({stored_rate(float(mode["fps"])) for mode in modes}))


def parse_screens(text: str) -> tuple[list[Shown], list[str]]:
    """The built-in screens `dumpsys display` lists, in displayId order, and a warning for each display that isn't
    built in, which is left out. Each `DisplayDeviceInfo` line (the panel) is joined by its name to a logical display's
    `mOverrideDisplayInfo` line (the size as held). A ValueError says what can't be told from the text: nothing is
    guessed."""
    panels: dict[str, tuple[tuple[int, int], tuple[int | float, ...], bool]] = {}
    left_out: dict[str, str] = {}
    logical: list[tuple[int, str, tuple[int, int], int]] = []
    for line in text.splitlines():
        if line.lstrip().startswith("DisplayDeviceInfo{"):
            device = _DEVICE.fullmatch(line)
            kind = _TYPE.search(device["rest"]) if device else None
            if kind is None:
                raise ValueError(f"can't read this line: {_short(line)}")
            name = device["name"]
            built_in = kind["type"] == "INTERNAL"
            if name in panels or (built_in and name in left_out):
                raise ValueError(f"two displays are named {name}")
            if not built_in:
                left_out[name] = kind["type"]
                continue
            panels[name] = (*_panel(name, device["rest"]), _PRESENTATION.search(device["rest"]) is not None)
        elif (found := _LOGICAL.fullmatch(line)) and found["info"] != "null":
            info = _INFO.match(found["info"])
            if info is None:
                raise ValueError(f"can't read this line: {_short(line)}")
            logical.append((int(info["id"]), info["name"], (int(info["width"]), int(info["height"])), int(info["rotation"])))
    if not panels:
        raise ValueError("it lists no built-in screen")
    shown: dict[str, Shown] = {}
    for _id, name, held, rotation in sorted(logical):
        if name in left_out:
            continue
        if name not in panels:
            raise ValueError(f"no display device is named {name}, as a logical display is")
        if name in shown:
            raise ValueError(f"two logical displays are named {name}")
        panel, rates, presentation = panels[name]
        try:
            shown[name] = Shown(Screen(name, held, panel, rates, presentation), rotation)
        except ValueError as exc:
            raise ValueError(f"{name}: {exc}") from None
    missing = [name for name in panels if name not in shown]
    if missing:
        raise ValueError(f"no logical display gives the size of {missing[0]} as held")
    return list(shown.values()), [f"{name} isn't built in (its type is {kind}), so it's left out" for name, kind in left_out.items()]
