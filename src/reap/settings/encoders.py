"""The encoders (docs/topics/writing.md#encoders-and-formats): each turns a setting's value, or a slot, into the text
one app writes, from the mapping line's `values`, the mapping's `unbound` and the model's controller facts in the
arrangement `device.controller_mode` sets (docs/topics/scanning.md#the-facts). A value an encoder can't write raises
Unencodable, whose message is the note `plan` prints for that setting."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import Any

from reap.appdata import SLOTS, Arrangement, Key, Signal, spelled, text

NO_FACTS = "no controller facts for this model"
# Dolphin's names for the keycodes the models' pads send: KEYCODE_NAMES in ControllerInterface/Android/Android.cpp, at
# Dolphin 2609b.
DOLPHIN_KEYS = {
    96: "Button A", 97: "Button B", 99: "Button X", 100: "Button Y", 102: "Button L1", 103: "Button R1",
    104: "Button L2", 105: "Button R2", 106: "Button L3", 107: "Button R3", 108: "Start", 109: "Select",
}
# The keycodes Flycast turns the hat axes into before its binds see them, so a bind on the axis itself never fires:
# onGenericMotionEvent in BaseGLActivity.java, at Flycast v2.7.
FLYCAST_HATS = {(15, "-"): 21, (15, "+"): 22, (16, "-"): 19, (16, "+"): 20}

_Values = tuple[tuple[str, str], ...] | None


class Unencodable(Exception):
    """A value the encoder can't write for this mapping or on this model. The message is the note `plan` prints."""


def _entry(values: _Values, value: Any) -> str | None:
    """The `values` entry for `text(value)`, or None when there isn't one."""
    return dict(values or ()).get(text(value))


def _unbound(values: _Values, unbound: str | None) -> str:
    """What the app writes for a button bound to nothing: the `values` entry for `none`, else the mapping's word."""
    entry = _entry(values, "none")
    if entry is not None:
        return entry
    if unbound is not None:
        return unbound
    raise Unencodable("no word for an unbound button in this mapping")


def _signal(arrangement: Arrangement | None, slot: str) -> Signal:
    """What `slot` sends in this arrangement. A name that isn't a slot is a programming error."""
    if arrangement is None:
        raise Unencodable(NO_FACTS)
    if slot not in SLOTS:
        raise ValueError(f"{slot!r} isn't a slot")
    signal = arrangement.slots[slot]
    if signal is None:
        raise Unencodable(f"{slot} sends nothing on this model")
    return signal


def _axis_first(arrangement: Arrangement | None, slot: str) -> Signal:
    """What `slot` sends, as its axis alone where it sends both a key and an axis (the Nova's and the Pocket DMG's
    triggers): for an app that reads how far a trigger is pressed, which a key can't say."""
    signal = _signal(arrangement, slot)
    return replace(signal, key=None) if signal.axis is not None else signal


def _one_button(encoder: str, chord: str | None) -> None:
    """An encoder that writes one button can't write a chord: refused, rather than writing the button bare."""
    if chord is not None:
        raise Unencodable(f"{encoder} can't write a two-button chord")


def _text(value: Any, *, values: _Values, chord: str | None, key: Key | None, **_: Any) -> str:
    """The value, or its `values` entry, as the app writes it in `key` (`reap.appdata.spelled`), or as text without one."""
    if text(value) != "none":  # a hotkey set to none names no chord
        _one_button("text", chord)
    entry = _entry(values, value)
    given = entry if entry is not None else value
    return spelled(key, given) if key is not None else text(given)


def _keycode(
    value: Any, *, values: _Values, unbound: str | None, arrangement: Arrangement | None, chord: str | None, **_: Any
) -> str:
    if value == "none":  # a hotkey set to none names no chord
        return _unbound(values, unbound)
    _one_button("keycode", chord)
    signal = _signal(arrangement, value)
    if signal.key is None:
        raise Unencodable(
            f"{value} sends only an axis on this model; probe it with reap-scan models probe --slots {value}"
        )
    return str(signal.key)


def _binding_input(arrangement: Arrangement | None, slot: str) -> str:
    """One slot in the first pad's binding form: `10-<keycode>`, or `10-<4000 + axis*2, +1 if negative>` for an axis."""
    signal = _signal(arrangement, slot)
    if signal.key is not None:
        return f"10-{signal.key}"
    return f"10-{4000 + signal.axis * 2 + (1 if signal.sign == '-' else 0)}"


def _ppsspp_binding(
    value: Any, *, values: _Values, unbound: str | None, arrangement: Arrangement | None, chord: str | None, **_: Any
) -> str:
    if value == "none":
        return _unbound(values, unbound)
    if chord is not None:
        return f"{_binding_input(arrangement, chord)}:{_binding_input(arrangement, value)}"
    return _binding_input(arrangement, value)


def _dolphin_expression(
    value: Any, *, values: _Values, unbound: str | None, arrangement: Arrangement | None, chord: str | None, **_: Any
) -> str:
    """One slot as Dolphin's bind expression: the control's name between backticks, `` `Button A` `` for a key,
    `` `Axis 17+` `` for an axis and the way it moves. A chord is `` @(`Select`+`Button X`) ``: the first is held, and
    while it is, Dolphin keeps the second from the game's own binds. It keeps back only the input the chord names, so a
    trigger is its axis there too, as the game's bind on it is."""
    if value == "none":
        return _unbound(values, unbound)
    if chord is not None:
        return f"@({_dolphin_input(arrangement, chord)}+{_dolphin_input(arrangement, value)})"
    return _dolphin_input(arrangement, value)


def _dolphin_input(arrangement: Arrangement | None, value: str) -> str:
    signal = _axis_first(arrangement, value)
    if signal.axis is not None:
        return f"`Axis {signal.axis}{signal.sign}`"
    if signal.key not in DOLPHIN_KEYS:
        raise Unencodable(f"{value} sends keycode {signal.key}, which reap has no Dolphin name for")
    return f"`{DOLPHIN_KEYS[signal.key]}`"


def _flycast_input(signal: Signal) -> str:
    """One input as Flycast names it: an axis and the way it moves, `18+`, or a keycode."""
    if signal.axis is None:
        return str(signal.key)
    hat = FLYCAST_HATS.get((signal.axis, signal.sign))
    return str(hat) if hat is not None else f"{signal.axis}{signal.sign}"


def _flycast_binding(
    value: Any, *, values: _Values, unbound: str | None, arrangement: Arrangement | None, chord: str | None, **_: Any
) -> str:
    """One slot, or the modifier and the slot in the order they're pressed, `109,99`. Flycast wants a chord's inputs one
    right after the other. The Nova's triggers send a key first, then an axis (devices.md, Trigger keycodes), and
    reap takes the DMG's to do the same, so one held as the modifier is written as its axis, and one pressed after the modifier as its key. Alone, it's the
    axis, which takes the place of the game's own bind on it."""
    if value == "none":
        return _unbound(values, unbound)
    if chord is None:
        return _flycast_input(_axis_first(arrangement, value))
    signal = _signal(arrangement, value)
    pressed = str(signal.key) if signal.key is not None else _flycast_input(signal)
    return f"{_flycast_input(_axis_first(arrangement, chord))},{pressed}"


HANDLERS: dict[str, Callable[..., str]] = {
    "text": _text,
    "keycode": _keycode,
    "ppsspp_binding": _ppsspp_binding,
    "dolphin_expression": _dolphin_expression,
    "flycast_binding": _flycast_binding,
}


def encode(
    encoder: str,
    value: Any,
    *,
    values: _Values,
    unbound: str | None,
    arrangement: Arrangement | None,
    chord: str | None = None,
    key: Key | None = None,
) -> str:
    """`value` as the encoder writes it. `chord` is the modifier's slot, held with `value`, for an encoder that writes
    a chord. `key` is the stored key it's written in, for `text`, which spells a value as that key does. Raises
    Unencodable for a value it can't write here."""
    return HANDLERS[encoder](value, values=values, unbound=unbound, arrangement=arrangement, chord=chord, key=key)
