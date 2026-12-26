"""The rules that work a derived value out (docs/topics/settings.md#values-reap-works-out): each gives one of the
setting's plain values, for one app or one system, from the screen apps open on, the size the picture is drawn at, and the
other settings in effect there."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

from reap.appdata import Apps, Native, Route, Screen, Setting, StoredCore, StoredScan, find_key, screen_from
from reap.config.resolve import Resolved
from reap.config.settings import effective
from reap.install.wanted import wanted_keys

_SHAPES = {"4:3": 4 / 3, "16:9": 16 / 9}  # display.aspect's fixed ones; `original` is the picture's own


@dataclass(frozen=True)
class Fit:
    """What a rule goes by besides the settings: the `screen` apps open on, None where the model's hasn't been read, and
    the `native` size the picture is drawn at. That is None where there is no one size: an app that runs many systems, or,
    with `per_game`, one system whose games each have their own. `missing` says why, where reap should know the size and
    doesn't. `largest` is the most the app's own setting goes up to, where its stored scan lists what it takes, and `scales` are
    the ones a core has, lowest first, by its mapping."""

    screen: Screen | None = None
    native: Native | None = None
    missing: str | None = None
    largest: int | None = None
    per_game: bool = False
    scales: tuple[int, ...] | None = None


def screen_of(values: dict[str, Any]) -> Screen | None:
    """The screen apps open on, where the config's model has screen facts."""
    data = values.get("screen")
    return screen_from(data).screens[0] if data else None


def app_fit(screen: Screen | None, stored: StoredScan | None) -> Fit:
    """What a rule goes by for an app: its 1x size, from its stored scan. An app without one has a size reap doesn't know."""
    return Fit(screen, missing="its 1x size isn't known") if stored is None else Fit(screen, stored.facts.native)


def scaled(native: Native, scale: int, start: int) -> Native:
    """A core's frame at a `scale` of its mapping, from the one it draws at the scale it starts at."""
    width, height = native.size
    return Native((width // start * scale, height // start * scale), native.aspect)


def core_fit(screen: Screen | None, stored: StoredCore, option: str, scales: dict[str, int]) -> Fit:
    """What a rule goes by for a core: its 1x size, from the frame its systems share, and the `scales` its `option` has, by choice.
    A core whose systems have no one size between them has none."""
    sizes = {frame.native for frame in stored.native.values()}
    native = sizes.pop() if len(sizes) == 1 else None
    if native is not None and scales:
        native = scaled(native, 1, scales[stored.options[option].default])
    return Fit(screen, native, scales=tuple(sorted(scales.values())) or None)


def for_route(fit: Fit, route: Route, stored: StoredScan | None) -> Fit:
    """`fit` for a value that goes by `route`: where it's the number itself, no rule gives more than the largest whole number
    the route's key takes, by the stored scan."""
    if stored is None or route.key is None or route.values is not None:
        return fit
    key = find_key(stored.facts, route.file, route.key)
    numbers = [int(value) for value, _label in key.values or () if value.isdecimal()]
    return replace(fit, largest=max(numbers)) if numbers else fit


@dataclass(frozen=True)
class Derived:
    """A rule's answer: one of the setting's plain values, or None where the rule has nothing to go by, and why."""

    value: Any
    why: str | None = None


def _integer_fit(fit: Fit, values: dict[str, Any]) -> Derived:
    """Whether the largest whole multiple of the frame that fits the screen reaches display.integer_scale_share of the
    picture that fills it. RetroArch's own arithmetic at its defaults: the width is the height times the shape, rounded, and
    nothing is scaled in whole steps where one step doesn't fit (gfx/video_driver.c:2432-2459, :2557-2559 at v1.22.2).
    A system with no one size gets them only at a share of 0, which needs none. The app and a core have nothing to go by:
    each of their systems has its own answer, in its own file."""
    aspect = values.get("display.aspect", "original")
    if aspect == "stretch":
        return Derived(False)
    if fit.native is None:
        if not fit.per_game and fit.missing is None:
            return Derived(None)
        if values["display.integer_scale_share"] == 0:
            return Derived(True, "a share of 0 is always")
        return Derived(False, fit.missing or "its games each have their own size")
    width, height = fit.screen.held
    rows = fit.native.size[1]
    columns = math.floor(rows * _SHAPES.get(aspect, fit.native.aspect) + 0.5)
    fills = min(width / columns, height / rows)
    times = math.floor(fills)
    if times == 0:
        return Derived(False, "1x is larger than the screen")
    return Derived(times / fills >= values["display.integer_scale_share"], f"{times}x is {times / fills:.1%} of the screen")


def _resolution_fit(fit: Fit, values: dict[str, Any]) -> Derived:
    """The smallest whole multiple of the app's 1x height that reaches display.resolution_target of the height its picture
    is shown at, up to display.resolution_scale_max and to what the app has. Its picture is as high as the screen, or less where the screen is too
    narrow for the app's shape. For a core, of the scales it has up to the ceiling: the lowest that reaches it, else the highest."""
    if fit.native is None:
        return Derived(None)
    width, height = fit.screen.held
    shown = min(height, width / fit.native.aspect)
    target, most = values["display.resolution_target"], values["display.resolution_scale_max"]
    most = most if fit.largest is None else min(most, fit.largest)
    reaches = max(1, math.ceil(target * shown / fit.native.size[1]))
    why = f"{reaches} reaches {target} of {round(shown)} lines"
    if fit.scales is not None:
        return _of_scales(fit.scales, reaches, most, why)
    return Derived(min(reaches, most), why if reaches <= most else f"{why}; ceiling {most}")


def _of_scales(scales: tuple[int, ...], reaches: int, most: int, why: str) -> Derived:
    fitting = [scale for scale in scales if scale <= most]
    if not fitting:
        return Derived(None)
    scale = next((each for each in fitting if each >= reaches), fitting[-1])
    if scale > reaches:
        why = f"{why}; the next it has is {scale}"
    elif scale < reaches:
        why = f"{why}; ceiling {most}" if scale == most or scales[-1] > most else f"{why}; it goes up to {scale}"
    return Derived(scale, why)


HANDLERS: dict[str, Callable[[Fit, dict[str, Any]], Derived]] = {"integer_fit": _integer_fit, "resolution_fit": _resolution_fit}


def work_out(rule: str, fit: Fit, values: dict[str, Any]) -> Derived:
    """The rule's answer for the settings' `values` in effect, by name. Nothing where the screen hasn't been read."""
    return HANDLERS[rule](fit, values) if fit.screen is not None else Derived(None)


def answers(resolved: Resolved, settings: dict[str, Setting], apps: Apps) -> dict[tuple[str, ...], str]:
    """What each derived value comes to for the wanted apps that take it, for `reap config show`, by the path of the value it
    is written as: `3` for one app's own, `dolphin 1, flycast 2` for one several apps share. A rule's answer for each system
    isn't in it, nor one for an app with no size to go by."""
    screen = screen_of(resolved.values)
    got: dict[tuple[str, ...], list[tuple[str, str]]] = {}
    for app in wanted_keys(resolved.values):
        mapping, stored = apps.mapping(app), apps.stored(app)
        if mapping is None or stored is None or stored.facts.native is None:
            continue
        effects = effective(resolved, settings, app=app)
        values = {name: each.value for name, each in effects.items()}
        for name in [name for name in mapping.settings if name in effects]:
            rule = settings[name].rule_for(values[name])
            if rule is None:
                continue
            fit = for_route(app_fit(screen, stored), mapping.settings[name], stored)
            if (answer := work_out(rule, fit, values).value) is None:
                continue
            level = ("settings",) if effects[name].where == "settings" else ("apps", app, "settings")
            got.setdefault((*level, *name.split(".")), []).append((app, str(answer)))
    return {
        path: ", ".join(f"{app} {value}" for app, value in each) if path[0] == "settings" else each[0][1]
        for path, each in got.items()
    }
