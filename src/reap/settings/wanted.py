"""Each app's wanted keys, binds, instructions and notes (docs/topics/writing.md#routes, #hotkeys and
#controller-binds): the values in effect for the app, put through its mapping's routes and encoders and the model's
controller facts in the arrangement device.controller_mode sets. Folders reach an app as its places move
(docs/topics/writing.md#moving-a-place-to-your-folder), not here, except in a mapping's `by_hand` block."""

from __future__ import annotations

import re
from collections.abc import Collection
from dataclasses import dataclass, replace
from typing import Any, Iterator

from reap.appdata import (
    NO_SHADER, ONE_ACTION_FORMATS, Arrangement, Binds, ByHand, Command, Controller, Facts, Mapping, Route, Setting, StoredScan,
    find_key, same_value, text,
)
from reap.config.paths import absolute, your_folder  # both also for the modules here that import them with the rest
from reap.config.settings import InEffect
from reap.settings.encoders import NO_FACTS, Unencodable, encode
from reap.settings.rules import Fit, for_route, work_out

SWAP = {"south": "east", "east": "south", "west": "north", "north": "west"}  # controls.layout: nintendo, on binds

_Effective = dict[str, InEffect]  # config.settings.effective's
_PLACEHOLDER = re.compile(r"\{(\w+)\}")


@dataclass(frozen=True)
class Scoped:
    """Which file of a scoped place (docs/topics/scanning.md#files-per-core-folder-game-or-system) a change is for:
    the values its path's placeholders take. A RetroArch core's files are named by the core's `library_name`, a
    content folder's by that and the folder's name under the ROM folder, an ES-DE gamelist by ES-DE's system."""

    library_name: str | None = None
    content_folder: str | None = None
    system: str | None = None

    def fill(self, path: str) -> str:
        """`path` with each placeholder replaced by its value. A placeholder without one refuses the path, `{game}`,
        `{game_id}` and `{controller}` always, so no path is used with a placeholder left in it."""
        values = {"library_name": self.library_name, "content_folder": self.content_folder, "system": self.system}

        def value(match: re.Match[str]) -> str:
            got = values.get(match.group(1))
            if got is None:
                raise ValueError(f"{path}: no value for {match.group(0)}")
            return got

        return _PLACEHOLDER.sub(value, path)

    def label(self) -> str:
        """The values set, joined by `/`, for messages."""
        return "/".join(value for value in (self.library_name, self.content_folder, self.system) if value is not None)


@dataclass(frozen=True)
class KeyChange:
    """A managed key's wanted value, encoded, in one of the app's files. `label` names what it's for: a setting
    (`hotkeys.menu`, `folders.saves`) or a bind (`bind south`). `folder` is a folder reap creates before writing the
    key (a key move: the app may ignore a folder that isn't there). `scoped` names which of a scoped place's files
    it's in; `below` is what the key compares as where that file doesn't hold it: the wanted value of the file below
    in a layered stack, or the instance's default. `why` is a rule's sentence for a value it worked out, which `plan`
    prints beside the change. `yours` is whether you typed the value, for a setting's or the config's own: what a rule works
    out nobody did, and no built-in one."""

    file: str
    key: tuple[str, ...]
    value: str
    label: str
    folder: str | None = None
    scoped: Scoped | None = None
    below: str | None = None
    why: str | None = None
    yours: bool = True


@dataclass(frozen=True)
class Instruction:
    """Something to do in the app by hand, listed once for each text. `folder` is a folder reap creates before listing
    it (a picker move). `repeats` is for one reap can see isn't done: it is listed on every run until it is. `has` names
    what the app has instead, folders or a value: `plan` prints it after the text, and the text alone is recorded and
    compared. `is_default` is for a value the app starts with, by its stored scan: it is listed only to undo one listed
    before. `ref` is the key it sets, by file and key path, where the mapping or the config names one, `value` what it asks for
    there, as the app holds it, for the step to compare with a settings copy, and `yours` whether your config set that
    value. `arriving` is for a pick of a folder your library is still to bring files to."""

    label: str
    text: str
    folder: str | None = None
    repeats: bool = False
    has: str | None = None
    is_default: bool = False
    ref: tuple[str, tuple[str, ...]] | None = None
    value: str | None = None
    yours: bool = True
    arriving: bool = False


@dataclass(frozen=True)
class Note:
    text: str


def arrangement_for(controller: Controller | None, mode: str) -> tuple[Arrangement | None, str | None]:
    """The arrangement the apps' binds are built in, and a note when it isn't `mode`'s
    (docs/topics/writing.md#the-controller-mode)."""
    if controller is None:
        return None, "no controller facts for this model: the controller mode isn't set, and reap writes its apps no binds"
    if mode not in controller.arrangements and len(controller.arrangements) == 1:
        [(name, arrangement)] = controller.arrangements.items()
        model = controller.probed.model
        return arrangement, f"{model} has one arrangement, {name}; device.controller_mode: {mode} doesn't apply"
    return controller.arrangements[mode], None


def join_and(items: list[str]) -> str:
    """`a`, `a and b`, `a, b and c`."""
    return _join(items, "and")


def join_or(items: list[str]) -> str:
    """`a`, `a or b`, `a, b or c`."""
    return _join(items, "or")


def _join(items: list[str], word: str) -> str:
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} {word} {items[-1]}"


def _by_hand(
    app: str, by_hand: ByHand, settings: dict[str, Setting], effective: _Effective, storage: str, roms: list[str],
    system_files: list[str], fit: Fit,
) -> list[Instruction | Note]:
    """Each value in effect once, with where the app sets them all, but for a folder set to `none` and a rule's input. `roms`
    and `system_files` are the folders `folders.roms` and `folders.system_files` name for the app, its systems' own; empty,
    the setting's value is the folder. A value a rule can't work out for the app isn't listed: one note names those left out
    since reap doesn't know the app's size."""
    own = {"folders.roms": roms, "folders.system_files": system_files}
    got: list[Instruction | Note] = []
    unsized: list[str] = []
    for name, setting in settings.items():
        if setting.device_wide or setting.input is not None or name not in effective:
            continue
        value = effective[name].value
        if setting.type == "shader":  # a look is from another app's shader pack: nothing to do here by hand
            if value != NO_SHADER and effective[name].yours:
                got.append(_no_key(app, name))
            continue
        if (rule := setting.rule_for(value)) is not None:
            if fit.missing is not None:
                unsized.append(name)
                continue
            value = work_out(rule, fit, _values(effective)).value
            if value is None:
                continue
        shown = your_folder(storage, value) if setting.group == "folders" else text(value)
        if shown is None:
            continue
        if own.get(name):
            shown = join_and(own[name])
        got.append(Instruction(name, f"{name} = {shown}, {by_hand.where}"))
    if unsized and fit.screen is not None:  # without a screen no rule works anything out, which the step says once
        got.append(Note(f"{app}: {fit.missing}, so reap can't work out {join_and(unsized)} for it"))
    return got


def _values(effective: _Effective) -> dict[str, Any]:
    """The values in effect alone, by name, as a rule reads them."""
    return {name: each.value for name, each in effective.items()}


def _shape(mapping: Mapping, stored: StoredScan | None) -> str:
    """How the app takes a hotkey (docs/topics/writing.md#hotkeys): a held `modifier`, two-button `chords`, or
    `none`."""
    if stored is not None and stored.facts.input is not None and stored.facts.input.modifier is not None:
        return "modifier"
    if mapping.chords is not None and mapping.chords.takes:
        return "chords"
    return "none"


def _value(effective: _Effective, name: str, unset: str) -> str:
    """A setting's value as text; `unset` where no tier gives it one."""
    return text(effective[name].value) if name in effective else unset


def _is_action(name: str) -> bool:
    """A hotkey action: a `hotkeys.*` setting other than the modifier."""
    return name.startswith("hotkeys.") and name != "hotkeys.modifier"


def _held(chord: str | None, value: Any, shown: str) -> str:
    """A by-hand value as it's shown, a hotkey with the modifier it's held with; one set to none names no chord."""
    return shown if chord is None or text(value) == "none" else f"{chord} + {shown}"


def _route(
    app: str, setting: Setting, route: Route, value: Any, mapping: Mapping, stored: StoredScan | None,
    arrangement: Arrangement | None, chord: str | None,
) -> KeyChange | Instruction | Note:
    """One setting by its route. `chord` is the modifier a hotkey action is held with. A value the line leaves out is one
    the app has none for, which check_mapping sees to."""
    name = setting.name
    if route.route == "file":
        if setting.type in ("enum", "number") and route.values is not None and text(value) not in dict(route.values):
            return Note(f"{app} {name}: it has no {text(value)}")
        key = find_key(stored.facts, route.file, route.key) if stored is not None else None
        try:
            encoded = encode(
                route.encoder, value, values=route.values, unbound=mapping.unbound, arrangement=arrangement, chord=chord,
                key=key,
            )
        except Unencodable as exc:
            return Note(f"{app} {name}: {exc}")
        return KeyChange(route.file, route.key, encoded, name)
    if route.route == "by_hand" and route.key is not None:
        key = find_key(stored.facts, route.file, route.key)
        theirs = dict(route.values or ()).get(text(value), text(value))
        if key.values is not None and theirs not in dict(key.values):
            return Note(f"{app} {name}: it has no {text(value)}")
        shown = _held(chord, value, dict(key.values or ()).get(theirs) or theirs)
        where = " > ".join(key.menu_path) if key.menu_path is not None else route.where
        return Instruction(name, f"{name}: {where}: {key.label} = {shown}", is_default=theirs == key.default,
                           ref=(route.file, route.key), value=theirs)
    if route.route == "by_hand":
        shown = encode("text", value, values=route.values, unbound=None, arrangement=None)
        return Instruction(name, f"{name}: {route.where} = {_held(chord, value, shown)}")
    return Note(f"{app} {name}: the {route.route} route isn't built")


def _unwritable_modifier(
    app: str, mapping: Mapping, effective: _Effective, arrangement: Arrangement | None
) -> Note | None:
    """For an app with a modifier key, under a modifier other than none: the one note when the modifier's file route
    can't be written here. Its actions then aren't written either, since each would fire on its button alone."""
    route = mapping.settings.get("hotkeys.modifier")
    if route is None or route.route != "file":
        return None
    value = effective["hotkeys.modifier"].value
    try:
        encode(route.encoder, value, values=route.values, unbound=mapping.unbound, arrangement=arrangement)
    except Unencodable as exc:
        return Note(f"{app}: {exc}; its hotkeys aren't written without the modifier")
    return None


def _no_key(app: str, name: str) -> Note:
    """Something you asked for that doesn't reach the app (docs/topics/writing.md#a-setting-an-app-cant-express)."""
    return Note(f"{app} {name}: no key for it")


def _unrouted(mapping: Mapping, settings: dict[str, Setting], shape: str) -> Iterator[str]:
    """The settings the app has no route for, other than folders and a rule's inputs. The binds' swap carries
    `controls.layout`; an app without a modifier key has nothing a modifier route could write (a chord holds it, or the
    app-level note says it can't be held); the mapping's shader block carries its setting."""
    for name, setting in settings.items():
        if setting.device_wide or setting.group == "folders" or setting.input is not None or name in mapping.settings:
            continue
        if mapping.shader is not None and name == mapping.shader.setting:
            continue
        if name == "controls.layout" and mapping.binds is not None:
            continue
        if name == "hotkeys.modifier" and shape != "modifier":
            continue
        yield name


def _no_key_notes(
    app: str, mapping: Mapping, settings: dict[str, Setting], effective: _Effective, shape: str, passed: Collection[str]
) -> list[Note]:
    """A note for each setting the app has no route for, where the value in effect is one you set: a built-in one the app
    can't take is passed over, and so is one that is `passed` on to a core. An app that routes no hotkey at all gets one note for its hotkeys instead
    (docs/topics/writing.md#a-setting-an-app-cant-express)."""
    no_hotkeys = not any(name.startswith("hotkeys.") for name in mapping.settings)
    got: list[Note] = []
    hotkeys_noted = False
    for name in _unrouted(mapping, settings, shape):
        if name not in effective or not effective[name].yours or name in passed:
            continue
        if settings[name].type == "shader" and effective[name].value == NO_SHADER:  # no shader is what it has already
            continue
        if no_hotkeys and name.startswith("hotkeys."):
            if not hotkeys_noted:
                got.append(Note(f"{app}: no hotkey keys"))
                hotkeys_noted = True
            continue
        got.append(_no_key(app, name))
    return got


def _binds(
    app: str, mapping: Mapping, stored: StoredScan | None, effective: _Effective, arrangement: Arrangement | None,
) -> list[KeyChange | Instruction | Note]:
    """The mapping's bind slots, each as this arrangement's input for it in every key the slot
    names; the four face slots swapped for `controls.layout: nintendo` when the app has no key of its own for the
    layout. Binds the app keeps to itself are one step for you instead."""
    binds = mapping.binds
    if binds is None:
        return []
    swap = _value(effective, "controls.layout", "xbox") == "nintendo" and "controls.layout" not in mapping.settings
    if binds.route == "by_hand":
        return _binds_by_hand(app, binds, stored, swap, arrangement)
    if arrangement is None:
        return [Note(f"{app}: {NO_FACTS}, so no binds")]
    got: list[KeyChange | Note] = []
    for slot, keys in binds.slots.items():
        source = SWAP.get(slot, slot) if swap else slot
        try:
            encoded = encode(binds.encoder, source, values=None, unbound=mapping.unbound, arrangement=arrangement)
        except Unencodable as exc:
            got.append(Note(f"{app} bind {slot}: {exc}"))
            continue
        got += [KeyChange(binds.file, key, encoded, f"bind {slot}") for key in keys]
    return got


def _needs_pad(mapping: Mapping, file: str | None) -> bool:
    """Whether the app takes a button in `file` only with the pad's name there."""
    return mapping.pad is not None and file in mapping.pad.keys


def _with_pad_names(
    mapping: Mapping, settings: dict[str, Setting], items: list[KeyChange | Instruction | Note], arrangement: Arrangement | None
) -> list[KeyChange | Instruction | Note]:
    """`items` with the pad's name before the first button bound in each file that needs it: a hotkey's or a bind's, not
    one set to nothing, which no pad presses. No button is bound without an arrangement, whose pad it is."""
    got: list[KeyChange | Instruction | Note] = []
    named: set[str] = set()
    for item in items:
        if isinstance(item, KeyChange) and _needs_pad(mapping, item.file) and item.file not in named:
            setting = settings.get(item.label)
            button = item.label.startswith("bind ") or (setting is not None and setting.type == "button")
            if button and item.value != mapping.unbound:
                named.add(item.file)
                name = mapping.pad.written_as.replace("{name}", arrangement.pad.name)
                got.append(KeyChange(item.file, mapping.pad.keys[item.file], name, "pad name"))
        got.append(item)
    return got


def _binds_by_hand(
    app: str, binds: Binds, stored: StoredScan, swap: bool, arrangement: Arrangement | None,
) -> list[Instruction | Note]:
    """Binds the app keeps where adb can't write, as one step for you: each slot's key with the position it goes on,
    worked out as for a file. It is the app's default when every slot's key starts as what that position sends here. A
    slot the encoder can't write here is a note. On a model with no controller facts reap can't tell what the app starts
    with here, so the line is listed."""
    got: list[Instruction | Note] = []
    said: list[str] = []
    starts_so = arrangement is not None
    for slot, keys in binds.slots.items():
        source = SWAP.get(slot, slot) if swap else slot
        encoded = None
        if arrangement is not None:
            try:
                encoded = encode(binds.encoder, source, values=None, unbound=None, arrangement=arrangement)
            except Unencodable as exc:
                got.append(Note(f"{app} bind {slot}: {exc}"))
                continue
        found = [find_key(stored.facts, binds.file, key) for key in keys]
        label = " and ".join(key.label for key in found)
        said.append(f"{label} on the {source} button" if not said else f"{label} {source}")
        starts_so = starts_so and all(key.default is not None and same_value(key, encoded, key.default) for key in found)
    if said:
        got.append(Instruction("controls.layout", f"controls.layout: {binds.where} = {', '.join(said)}", is_default=starts_so))
    return got


def _one_action_each(
    app: str, mapping: Mapping, stored: StoredScan | None, items: list[KeyChange | Instruction | Note], modifier: str
) -> list[KeyChange | Instruction | Note]:
    """`items`, where the app gives an input one action (ONE_ACTION_FORMATS): the first that wants an input in such a
    file gets it, a hotkey before a bind, and each other one is unbound, with a note. Were both written, the app would
    drop one as it next saves, and a later plan would list it again; were the other left as it was, an earlier bind of
    its would stay. Without a modifier a hotkey takes its button from the game, which one note says."""
    places = stored.facts.places if stored is not None else {}
    files = {name for name, place in places.items() if place.format in ONE_ACTION_FORMATS}
    has: dict[tuple[str, str], KeyChange] = {}  # (file, input): what has it
    got: list[KeyChange | Instruction | Note] = []
    for item in items:
        if isinstance(item, KeyChange) and item.file in files and item.value:
            first = has.setdefault((item.file, item.value), item)
            if first is not item:
                got.append(Note(f"{app} {item.label}: {first.label} has that button"))
                item = replace(item, value=mapping.unbound or "")
        got.append(item)
    if modifier == "none" and any(_is_action(first.label) for first in has.values()):
        got.append(Note(f"{app}: under hotkeys.modifier: none, a hotkey's button does nothing else in {app}"))
    return got


def _ref(item: KeyChange | Instruction | Note) -> tuple[str, tuple[str, ...]] | None:
    """The key an item sets, by file and key path; None for one that names none."""
    if isinstance(item, KeyChange):
        return item.file, item.key
    return item.ref if isinstance(item, Instruction) else None


def _setting_behind(label: str) -> str:
    """The setting a change is for, by its label: `controls.layout` for a face slot's bind."""
    slot = label.removeprefix("bind ")
    return "controls.layout" if slot != label and slot in SWAP else label


def _with_raw(
    app: str, mapping: Mapping, items: list[KeyChange | Instruction | Note], raw: list[KeyChange | Instruction | Note],
    effective: _Effective, level: bool,
) -> list[KeyChange | Instruction | Note]:
    """`items` with the app's own keys from the config over the settings that write the same ones
    (docs/topics/writing.md#an-apps-own-keys), the raw ones first, so one has its input before a bind does. A value of
    yours for one core or system is the more specific, so it stands there. A setting of yours that a raw key beats is a
    note. At a core's or a system's `level` only the raw keys that beat a setting come along: the others are in the app's
    own file alone. A key asked of you that a setting's line names goes on record as that setting, whether or not the setting
    has a value: one key has one record, so going from either to the other is a step again."""
    names = {(route.file, route.key): name for name, route in mapping.settings.items() if route.key is not None}
    raws = {ref: item for item in raw if (ref := _ref(item)) is not None}
    beaten: dict[tuple[str, tuple[str, ...]], KeyChange | Instruction] = {}
    kept: list[KeyChange | Instruction | Note] = []
    for item in items:
        ref = _ref(item)
        if ref not in raws:
            kept.append(item)
            continue
        setting = _setting_behind(item.label)
        here = effective.get(setting)
        yours = here is not None and here.yours
        if yours and here.where.startswith(("cores.", "systems.")):
            kept.append(item)
            continue
        beaten[ref] = item
        if yours:
            kept.append(Note(f"{app} {setting}: apps.{app}.raw sets {'/'.join(ref[1])} instead"))
    got: list[KeyChange | Instruction | Note] = []
    for item in raw:
        loser = beaten.get(_ref(item))
        if isinstance(item, Instruction):
            got.append(replace(item, label=names.get(item.ref, item.label)))
        elif loser is None:
            got += [] if level else [item]
        else:
            got.append(replace(item, why=f"{item.why}, over {loser.label}"))
    return got + kept


def app_wanted(
    app: str,
    mapping: Mapping,
    stored: StoredScan | None,
    settings: dict[str, Setting],
    effective: _Effective,
    arrangement: Arrangement | None,
    storage: str = "/storage/emulated/0",
    roms: list[str] | None = None,
    system_files: list[str] | None = None,
    fit: Fit = Fit(),
    raw: list[KeyChange | Instruction | Note] | None = None,
    level: bool = False,
    passed: Collection[str] = (),
) -> list[KeyChange | Instruction | Note]:
    """What `app` should hold for the values in `effective`, in this order: each route in the mapping's order, a note
    for each setting of yours it has no route for (one for all its hotkeys when it routes none), then its binds. A setting
    with no value is left alone. A mapping's `by_hand` block gives one instruction per setting instead, its folders on
    `storage`, and its ROM and system-files folders the ones in `roms` and `system_files`, where there are any. A derived
    value goes through its rule first, by `fit`: one the rule can't work out leaves its setting alone. `raw` is what the app's own keys in the
    config ask for (reap.settings.raw), which go over the settings; `level` is for a core's or a system's values. `passed` are the settings that reach a core as one of its
    own options (reap.settings.mapped), so that no note says there is no key for them."""
    if mapping.by_hand is not None:
        return _by_hand(app, mapping.by_hand, settings, effective, storage, roms or [], system_files or [], fit)
    shape = _shape(mapping, stored)
    mod = _value(effective, "hotkeys.modifier", "none")
    got: list[KeyChange | Instruction | Note] = []
    modifier = shape == "modifier" and mod != "none"  # under none, an action on its button alone is what you asked for
    unwritable = _unwritable_modifier(app, mapping, effective, arrangement) if modifier else None
    if unwritable is not None:
        got.append(unwritable)
    cant_hold = unnamed = False  # each noted once for the app
    for name, route in mapping.settings.items():
        if name not in effective:  # no tier gives it a value: reap doesn't manage it
            continue
        if unwritable is not None and name.startswith("hotkeys."):
            continue
        if _is_action(name) and shape == "none" and mod != "none":
            if not cant_hold:
                got.append(Note(
                    f"{app} can't hold {mod} as a hotkey modifier; set apps.{app}.settings.hotkeys.modifier: none"
                    " to bind each hotkey to its button alone"
                ))
                cant_hold = True
            continue
        chord = mod if _is_action(name) and shape == "chords" and mod != "none" else None
        if chord is not None and text(effective[name].value) == chord:  # no chord: an app may read it as the button alone
            got.append(Note(f"{app} {name}: {chord} is the hotkey modifier itself"))
            got.append(_route(app, settings[name], route, "none", mapping, stored, arrangement, None))  # or an earlier bind would stay
            continue
        value, why = effective[name].value, None
        if arrangement is None and settings[name].type == "button" and _needs_pad(mapping, route.file) and text(value) != "none":
            if not unnamed:
                got.append(Note(f"{app}: {NO_FACTS}, so no hotkeys"))
                unnamed = True
            continue
        if (rule := settings[name].rule_for(value)) is not None:
            derived = work_out(rule, for_route(fit, route, stored), _values(effective))
            if fit.missing is not None and fit.screen is not None and (derived.value is None or derived.why == fit.missing):  # none where no size was needed
                got.append(Note(f"{app} {name}: {fit.missing}"))
            if derived.value is None:
                continue
            value, why = derived.value, derived.why
        change = _route(app, settings[name], route, value, mapping, stored, arrangement, chord)
        if isinstance(change, KeyChange):
            change = replace(change, why=why, yours=effective[name].yours and why is None)
        elif isinstance(change, Instruction):
            change = replace(change, yours=effective[name].yours)
        got.append(change)
    got += _no_key_notes(app, mapping, settings, effective, shape, passed)
    got += _binds(app, mapping, stored, effective, arrangement)
    got = _with_pad_names(mapping, settings, got, arrangement)
    got = _with_raw(app, mapping, got, raw or [], effective, level)
    return _one_action_each(app, mapping, stored, got, mod)


def rescope(
    changes: list, facts: Facts, scope: str, scoped: Scoped, below: dict[tuple[str, tuple[str, ...]], str]
) -> list[KeyChange]:
    """`changes` (an `app_wanted` list) moved to one file of a scoped place: each KeyChange on an own-keys file F goes
    to the place of `scope` that takes F's keys (`keys_from` F), for `scoped`, with `below[(F, key)]` as what an
    absent key compares as there. A key move stays out (folders are the app's, not a core's or a system's), and so
    does a change no such place takes; instructions and notes are the app's own."""
    got = []
    for change in changes:
        if not isinstance(change, KeyChange) or change.folder is not None:
            continue
        place = next(
            (name for name, p in facts.places.items() if p.keys_from == change.file and p.scope == scope), None
        )
        if place is not None:
            got.append(KeyChange(
                place, change.key, change.value, change.label, scoped=scoped, below=below.get((change.file, change.key)),
                why=change.why,
            ))
    return got


def _launching(
    commands: tuple[Command, ...], package: str | None, core: str | None, builds: tuple[str, ...]
) -> list[Command]:
    """The commands that launch the app with `package`, in the frontend's order. Where they carry a core (the app runs
    cores), the ones on `core` or one of its `builds` (the build the cores step installs); else those whose first
    package is the app's, where any is (a rule may list another app's package after its own), else all of them."""
    theirs = [command for command in commands if package in command.packages]
    if any(command.core is not None for command in theirs):
        return [command for command in theirs if command.core is not None and command.core in (core, *builds)]
    first = [command for command in theirs if command.packages[0] == package]
    return first or theirs


def frontend_changes(
    app: str,
    mapping: Mapping,
    stored: StoredScan,
    systems: list[tuple[str, str, str, str | None]],
    packages: dict[str, str | None],
    builds: dict[str, tuple[str, ...]],
) -> list[KeyChange | Note]:
    """A frontend's emulator for each system, in its mapping's `emulator` file and key: `systems` holds `(system id,
    its folder under the ROM folder, the app that runs it, its core)` for each enabled system, `packages` each app's
    package, `builds` each core's build ids. Each system is the frontend's system with that folder, and its label the
    one command of it that launches the app (`_launching`); of several, the mapping's `prefer` for the app where it is
    one of them, else the first, with a note. A system with no such command is a note. What an absent key compares as
    is the system's first command, the frontend's default."""
    emulator = mapping.emulator
    listed = stored.facts.systems or {}
    got: list[KeyChange | Note] = []
    for system_id, folder, runs, core in systems:
        name = next((name for name, system in listed.items() if system.folder == folder), None)
        if name is None:
            got.append(Note(f"{app}: no system of its own has the folder {folder} ({system_id})"))
            continue
        commands = listed[name].commands
        found = _launching(commands, packages.get(runs), core, builds.get(core, ()))
        if not found:
            got.append(Note(f"{app}: no command of {name} launches {runs}"))
            continue
        labels = [command.label for command in found]
        label = labels[0]
        if len(labels) > 1:
            if emulator.prefer.get(runs) in labels:
                label = emulator.prefer[runs]
            else:
                got.append(Note(
                    f"{app}: {len(labels)} commands of {name} launch {runs} ({', '.join(labels)}); writing the first;"
                    f" set {app}'s emulator.prefer.{runs} to choose"
                ))
        got.append(KeyChange(
            emulator.file, emulator.key, label, f"systems.{system_id}.emulator", scoped=Scoped(system=name),
            below=commands[0].label,
        ))
    return got
