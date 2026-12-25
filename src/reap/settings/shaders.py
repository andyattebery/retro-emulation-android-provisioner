"""An app's looks from its own shader pack (docs/topics/writing.md#retroarchs-shader-presets), for the settings step.
A look is a name in the config's table of shader names; the mapping's `shader` block says how the app takes one. At each
level, the app, a core and a system's folder, `Looks` gives the switch (a key of that level's file) and decides the
level's preset file: created, rewritten when it is the one reap last wrote, or left with a note. A preset is compared
by what the app would load from it (reap.appdata.presets), never by its text. Nothing here names an app."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from reap.appdata import (
    NO_SHADER, Apps, Condition, Loaded, ShaderFacts, Unfollowed, chain_problems, differences, find_key,
    loaded_look, loaded_text, look_text, number_text, spelled,
)
from reap.config.settings import InEffect
from reap.device.facts import PackageInfo
from reap.errors import DeviceError
from reap.run import DeviceRun
from reap.settings.files import AppWork, FileWork, Reads, shown_name
from reap.settings.formats import parse
from reap.settings.places import conditions, join_and
from reap.settings.wanted import KeyChange, Scoped

_Ref = tuple[str, tuple[str, ...]]  # a key, by its file place and key path
_LISTED = 3  # how many differing numbers a note names before it counts the rest


def _numbers(parameters: dict[str, Any]) -> str | None:
    """A look's own numbers, for `plan` to print after its name: `sat 1, warpY 0`."""
    return ", ".join(f"{name} {number_text(value)}" for name, value in sorted(parameters.items())) or None


def _differs(device: Loaded, wanted: Loaded, name: str) -> str:
    """What a preset on the device loads that the config's look doesn't, for the note on one reap leaves."""
    if (device.passes, device.textures) != (wanted.passes, wanted.textures):
        return f"it loads {device.preset or 'passes of its own'}; your config gives {name}"
    found = differences(device, wanted)
    shown, rest = found[:_LISTED], len(found) - _LISTED
    more = f" and {rest} more" if rest > 0 else ""
    theirs = ", ".join(f"{each} {number_text(old)}" for each, old, _new in shown)
    if len(found) == 1:
        return f"{theirs}; your config gives {number_text(found[0][2])}"
    return f"{theirs}{more}; your config gives {', '.join(f'{each} {number_text(new)}' for each, _old, new in shown)}{more}"


class Looks:
    """One app's looks in one run: what its mapping's `shader` block names, the device's table of shader names, the
    shader facts (loaded when the first preset is decided), where the pack is on the device, and what reap wrote
    before; and what the levels' work gathers: `files` to write whole, `adopt`, presets to record as written, `notes`
    and `problems`. `live` is whether the app's own file with the switch is there: until it is, nothing is decided, and
    `pending` says a look is wanted."""

    def __init__(self, apps: Apps, run: DeviceRun, reads: Reads, work: AppWork, info: PackageInfo | None):
        self.apps, self.run, self.reads, self.info = apps, run, reads, info
        self.app, self.package = work.key, work.package
        self.mapping = work.mapping
        self.block = work.mapping.shader
        self.table: dict[str, dict] = run.values.get("shaders") or {}
        self.install = work.first_install_time
        self.build = work.build
        self.written = run.state.presets_written(self.app, self.install)
        self.begun = run.state.presets_begun(self.app, self.install)
        # nothing is decided for an app that isn't installed yet, or whose file with the switch isn't there
        self.live = info is not None and reads.document(self.block.switch.file) is not None
        self.pending = False
        self.files: list[FileWork] = []
        self.adopt: dict[str, tuple[str, str]] = {}
        self.notes: list[str] = []
        self.problems: list[str] = []
        self._ready: bool | None = None
        self._facts: ShaderFacts | None = None
        self._root = ""
        self.switch_ref: _Ref = (self.block.switch.file, self.block.switch.key)  # the key that turns the app's shaders on
        self._app_wanted: dict[_Ref, str] = {}
        self._ours: set[str] = set()  # every level's own preset path, written or not
        self._cant: dict[tuple[_Ref, str, str], list[tuple[str, bool]]] = {}  # (key, needed, held): each level and whether its look is yours
        self._loaded = 0  # the levels whose name can load
        self._listed: set[str] = set()  # what the cores' folders hold, each path in lower case
        self._found: dict[str, tuple[str, str | None] | None] = {}  # each preset below a built-in look: _whose's answer
        self._kept: dict[tuple[str, str | None], list[str]] = {}  # a shader of yours, by name and what it loads: the levels it stays for
        self.app_look: InEffect | None = None  # the app's own look, and the name its level carries for the cores
        self.carried: str | None = None

    # --- the switch ----------------------------------------------------------------------------------------------

    def _word(self, on: bool) -> str:
        """True or false as the app spells it in the switch."""
        return spelled(find_key(self.reads.facts, *self.switch_ref), on)

    def _preset_place(self, scope: str | None) -> str:
        """The app's shader_preset place of `scope`, which check_mapping says it has."""
        return next(
            name for name, place in self.reads.facts.places.items()
            if place.format == "shader_preset" and place.keys_from == "shaders" and place.scope == scope
        )

    def _default(self, ref: _Ref) -> str | None:
        stored = find_key(self.reads.facts, *ref)
        return stored.default if stored is not None else None

    def _judge(
        self, look: InEffect, scope: str | None, wanted: dict[_Ref, str], held: Callable[[_Ref], str | None]
    ) -> tuple[dict[_Ref, str], tuple[Condition, str | None] | None]:
        """Whether a level's preset can load: each condition of its place, judged by the value in effect at the level
        (docs/topics/writing.md#retroarchs-shader-presets): the switch as reap is about to write it, else what reap
        wants in that level's file (`wanted`), else what the device holds there and below (`held`), else the key's
        stored default. Returns those values, and the first condition that fails with the value it has."""
        given: dict[_Ref, str] = {}
        failing = None
        for condition in conditions(self.reads.ctx, self._preset_place(scope)):
            ref = (condition.file, condition.key)
            if ref == self.switch_ref:
                value: str | None = self._word(look.value != NO_SHADER)
            else:
                value = wanted.get(ref) or held(ref) or self._default(ref)
            if value is not None:
                given[ref] = value
            if value != condition.is_ and failing is None and ref != self.switch_ref:
                failing = (condition, value)
        return given, failing

    def level(
        self, name: str, look: InEffect | None, below: str | None, scope: str | None, scoped: Scoped | None,
        wanted: dict[_Ref, str], held: Callable[[_Ref], str | None],
    ) -> tuple[KeyChange | None, str | None]:
        """One level's look: the switch to put in the level's file, and the name the levels above find below them.
        `name` is the level's (a system, a core or the app), `look` its look in effect, `below` the name the level
        below carries. A name whose preset can load gets its preset decided and the switch true, or, where the preset is a
        problem, neither; one that can't load gets neither, and is remembered for the app's one note; nor does a built-in
        one where a shader of yours covers the level; `none` gets the switch false. Without a look, nothing."""
        if look is None:
            return None, below
        if not self.live:
            self.pending = True
            return None, None
        setting = self.block.setting
        if look.value == NO_SHADER:
            return KeyChange(*self.switch_ref, self._word(False), setting), None
        given, failing = self._judge(look, scope, wanted, held)
        if failing is not None:
            condition, value = failing
            ref = (condition.file, condition.key)
            key = (ref, condition.is_, value if value is not None else "not set")
            self._cant.setdefault(key, []).append((name, look.yours))
            return None, None
        if not self._prepare():
            return None, None
        if not look.yours and (yours := self._yours_below(scope, scoped, held)) is not None:
            self._kept.setdefault(yours, []).append(name)
            return None, None
        if not self._preset(look, below, self._preset_place(scope), scoped, given):
            return None, None
        self._loaded += 1
        return KeyChange(*self.switch_ref, self._word(True), setting), look.value

    def for_app(self, effects: dict[str, InEffect], wanted: list) -> list[KeyChange]:
        """The app's own level: its look is the one in `effects`, its file the one the switch is in, its preset the
        place with no scope. Returns the switch to add to the app's `wanted` changes, if any."""
        self.app_look = effects.get(self.block.setting)
        mine = {(each.file, each.key): each.value for each in wanted if isinstance(each, KeyChange) and each.scoped is None}
        self._app_wanted = mine
        change, self.carried = self.level(self.app, self.app_look, None, None, None, mine, lambda ref: self.reads.read_key(*ref))
        return [change] if change is not None else []

    def _for_app(self, ref: _Ref) -> str | None:
        """What the app's own level has for a key: what reap wants there, else what its file holds, else the default."""
        return self._app_wanted.get(ref) or self.reads.read_key(*ref) or self._default(ref)

    def in_folder(self, listed: list[str]) -> None:
        """What a core's folder holds, before its levels are decided."""
        self._listed |= {path.casefold() for path in listed}

    def _yours_below(
        self, scope: str | None, scoped: Scoped | None, held: Callable[[_Ref], str | None]
    ) -> tuple[str, str | None] | None:
        """The shader of yours that covers a level whose look can load, by its shown name and what it loads (None: reap
        can't follow it): the first preset the app finds there, where that is from a level below and isn't one of reap's,
        and the device has shaders on at the level."""
        if (held(self.switch_ref) or self._default(self.switch_ref)) != self._word(True):
            return None
        below: list[tuple[str | None, Scoped | None]] = [(None, None)] if scope is not None else []
        if scope == "content_folder":
            below.insert(0, ("core", Scoped(library_name=scoped.library_name)))
        for each, named in [(scope, scoped), *below]:
            path = self.path_of(each, named)
            if path is None or not (path.casefold() in self._listed if named is not None else self.reads.exists(path)):
                continue
            if each == scope or path in self.adopt:
                return None
            if path not in self._found:
                self._found[path] = self._whose(self._preset_place(each), path, named)
            return self._found[path]
        return None

    def _whose(self, place: str, path: str, scoped: Scoped | None) -> tuple[str, str | None] | None:
        """A preset on the device by its shown name and what it loads, where it's yours; None where it's one of reap's.
        It's read for a note alone, so one adb can't read is no problem of the app's."""
        shown = shown_name(place, path, scoped, whole=True)
        try:
            text = parse(self.reads.facts.places[place].format, self.reads.dev.read(path)).text
        except DeviceError:
            return None if path in self.written else (shown, None)
        device = self._follow(text, path)[0]
        if self._is_reaps(path, text, device):
            return None
        return shown, (device.preset or "passes of its own") if device is not None else None

    def wants(self) -> bool:
        """Whether any level's look gives reap something to write."""
        return self.pending or bool(self.files)

    def drop(self) -> None:
        """Forget what was gathered: the app's own files aren't all there yet, so nothing of this is written."""
        self.files, self.adopt, self.notes, self.problems, self._cant, self._kept = [], {}, [], [], {}, {}

    # --- where the pack is ---------------------------------------------------------------------------------------

    def _prepare(self) -> bool:
        """The shader facts and the pack's folder on this device, worked out once, when the first preset is decided.
        A reason reap can't say where the pack is is the app's problem, and then no preset is written and no switch
        is set for a name."""
        if self._ready is None:
            problem = self._locate_pack()
            if problem is not None:
                self.problems.append(f"{self.app}: {problem}")
            self._ready = problem is None
        return self._ready

    def _locate_pack(self) -> str | None:
        facts = self.apps.shader_pack()
        if facts is None or facts.app != self.app:
            return "reap has no shader facts for it, so no shader is written"
        data_dir = self.info.data_dir if self.info is not None else None
        if not data_dir:
            return "dumpsys package gives no dataDir for it, so reap can't say where its shaders are"
        to = self.block.unpacked_to
        unpacked_to = self.reads.read_key(to.file, to.key)
        if unpacked_to and unpacked_to.rstrip("/") != data_dir.rstrip("/"):
            return (f"{'/'.join(to.key)} is {unpacked_to}, not its own folder {data_dir}, so reap can't say where its"
                    " shaders are")
        place = self.reads.facts.places[self.block.shaders].at[0].path or ""
        inside = facts.root.removeprefix("assets/")  # the app unpacks its bundle with that prefix dropped
        if inside == facts.root or not f"{inside}/".startswith(f"{place}/"):
            return f"its shader facts' root, {facts.root}, isn't under {place}"
        self._facts, self._root = facts, f"{data_dir.rstrip('/')}/{inside}"
        return None

    # --- the preset ----------------------------------------------------------------------------------------------

    def path_of(self, scope: str | None, scoped: Scoped | None) -> str | None:
        """Where a level's preset is when its place is in use: its path with every condition met."""
        place = self._preset_place(scope)
        return self.reads.located(place, scoped, self._met(place)).path

    def _met(self, place: str) -> dict[_Ref, str]:
        """A preset place's conditions, each with the value that meets it."""
        return {(c.file, c.key): c.is_ for c in conditions(self.reads.ctx, place)}

    def _follow(self, text: str, path: str) -> tuple[Loaded | None, str]:
        """What a preset's text loads at `path`, or None and why reap can't say."""
        try:
            return loaded_text(self._facts, text, path, self._root), ""
        except Unfollowed as exc:
            return None, str(exc)

    def _loads(self, text: str, path: str) -> Loaded | None:
        return self._follow(text, path)[0]

    def _is_reaps(self, path: str, text: str, device: Loaded | None) -> bool:
        """Whether a preset on the device, `text`, which loads `device`, is one reap wrote or began to write: the very text,
        even where the facts no longer follow it, one that loads the same, or the start of one it began."""
        begun = self.begun.get(path)
        return (begun is not None and begun.startswith(text)) or any(
            each is not None and (text == each or (device is not None and self._loads(each, path) == device))
            for each in (self.written.get(path), begun)
        )

    def _preset(self, look: InEffect, below: str | None, place: str, scoped: Scoped | None, given: dict[_Ref, str]) -> bool:
        """A level's preset, for a name that can load (docs/topics/writing.md#retroarchs-shader-presets): created where
        it isn't there, unless the level below has the look; nothing where it loads as the config's look; rewritten
        where it loads as the text reap last wrote there, or is what a write of reap's that stopped part way left; left,
        with a note, where it is anything else. A look of one pack preset is a `#reference` to it; a look of several is one
        file that lists every pass. False where reap can't decide it, which is a problem."""
        name = look.value
        entry = self.table[name]
        presets, parameters = entry["presets"], entry.get("parameters") or {}
        whys = []  # a built-in name the facts no longer give: a name of yours is checked as the config loads
        for preset in presets:
            stored = self._facts.presets.get(preset)
            if stored is None:
                whys.append(f"shaders.{name} uses {preset}, which the shader facts don't hold")
            elif stored.unusable is not None:
                whys.append(f"shaders.{name} uses {preset}, which reap can't use: {stored.unusable}")
        if not whys:
            whys = [f"shaders.{name} doesn't load as it stands: {problem}" for problem in chain_problems(self._facts, presets)]
        if whys:
            self.problems += [problem for why in whys if (problem := f"{self.app}: {why}") not in self.problems]
            return False
        wanted = loaded_look(self._facts, presets, parameters)
        text = look_text(self._facts, self._root, presets, parameters)
        located = self.reads.located(place, scoped, given)
        if located.path is None:
            self.problems.append(f"{self.app}: {place} for {scoped.label() if scoped else self.app} is nowhere reap can see")
            return False
        path = located.path
        self._ours.add(path)
        doc = self.reads.document(place, scoped, given)
        shown = shown_name(place, path, scoped, whole=True)
        if shown_name(place, path, scoped) in self.reads.problems:  # there and unreadable: its problem is listed
            return False
        setting = self.block.setting

        def write(changes: list[KeyChange], old: dict[tuple[str, ...], str | None], was: bytes | None) -> None:
            self.files.append(FileWork(
                place, path, self.reads.facts.places[place].format, changes, was is not None, old, frozenset(), scoped,
                whole=text.encode("utf-8"), was=was,
            ))

        named = KeyChange(place, ("shader",), name, setting, scoped=scoped, why=_numbers(parameters))
        if doc is None:
            if name != below:  # else the file below serves
                write([named], {}, None)
            return True
        device, why = self._follow(doc.text, path)
        record = self.written.get(path)
        if device == wanted:
            if record is None or self._loads(record, path) != wanted:
                self.adopt[path] = (shown, doc.text)  # the config's already: on record, it is reap's from here on
            return True
        begun = self.begun.get(path)
        if begun is not None and doc.text not in (record, begun) and begun.startswith(doc.text):
            write([named], {("shader",): "part of a preset reap wrote"}, doc.render())
            return True
        reaps = self._is_reaps(path, doc.text, device)
        if reaps and device is None:
            write([named], {("shader",): "a preset reap wrote earlier"}, doc.render())
            return True
        if reaps:
            if (device.passes, device.textures) == (wanted.passes, wanted.textures):
                found = differences(device, wanted)
                changes = [KeyChange(place, (each,), number_text(new), setting, scoped=scoped) for each, _old, new in found]
                write(changes, {(each,): number_text(old) for each, old, _new in found}, doc.render())
            else:
                write([named], {("shader",): device.preset or "passes of its own"}, doc.render())
            return True
        kind = "was changed on the device" if record is not None else "isn't one reap wrote"
        what = _differs(device, wanted, name) if device is not None else f"reap can't follow it: {why}"
        self.notes.append(f"{self.app}: {shown} {kind} ({what}); reap leaves it")
        return True

    def loaded(self) -> int:
        """How many levels have a name that can load, so far."""
        return self._loaded

    def others(self, listed: list[str], extension: str) -> None:
        """The rest of a core's folder: another preset there, a game's or a folder's that isn't an enabled system's,
        is the shader for the games it covers. For the caller to ask only where a level of that core has a name that
        loads."""
        ours = {path.casefold() for path in self._ours}
        for path in listed:
            if extension and path.endswith(extension) and path.casefold() not in ours:
                self.notes.append(f"{self.app}: {path} is the shader for the games it covers; reap leaves it")

    def own(self, path: str | None) -> None:
        """A level's own preset path, whether or not reap writes it: never one of `others`."""
        if path is not None:
            self._ours.add(path)

    # --- what the app's plan says --------------------------------------------------------------------------------

    def _route(self, ref: _Ref, needed: str) -> tuple[str, str] | None:
        """The setting that writes a key, and its value that gives `needed`; None where no file route does."""
        for name, route in self.mapping.settings.items():
            if route.route == "file" and (route.file, route.key) == ref:
                ours = next((ours for ours, theirs in route.values or () if theirs == needed), None)
                if ours is not None:
                    return name, ours
        return None

    def close(self, work: AppWork) -> None:
        """The looks' work into the app's: the presets to write, the records, the notes and the problems; the one note
        for each key that keeps a name from loading; and, on a plan that writes a preset, what the app's own record
        says of its pack (docs/topics/writing.md#retroarchs-shader-presets)."""
        for ((ref, needed, value), levels) in self._cant.items():
            key = "/".join(ref[1])
            route = self._route(ref, needed)
            names = [name for name, _yours in levels]
            if route is not None:  # a setting turns it on: said for built-in looks too
                setting, ours = route
                if self._loaded == 0 and self._for_app(ref) != needed:  # the app itself is kept out: its setting helps
                    self.notes.append(f"{self.app}: a shader needs {key} {needed} and it is {value} here, so none is written;"
                                      f" apps.{self.app}.settings.{setting}: {ours} turns them on")
                else:
                    them = "it" if len(names) == 1 else "them"
                    self.notes.append(f"{self.app}: a shader needs {key} {needed} and it is {value} for {join_and(names)},"
                                      f" so none is written for {them}")
            elif yours := [name for name, mine in levels if mine]:
                self.notes.append(f"{self.app}: {key} is {value}, so the shaders for {join_and(yours)} won't take effect")
        for (shown, loads), names in self._kept.items():
            what = f"{shown} ({loads})" if loads is not None else shown
            self.notes.append(f"{self.app}: your own shader {what} stays for {join_and(names)}; the built-in look isn't"
                              f" written there. To get it, set {self.block.setting} there in your config, or remove yours in"
                              " the app")
        work.files += self.files
        work.adopt = dict(self.adopt)
        work.problems += [problem for problem in self.problems if problem not in work.problems]
        if self.files:
            installed = self.build
            ref = self.block.unpacked
            record = self.reads.read_key(ref.file, ref.key)
            built = self._facts.build.version_code
            if record != str(installed):
                work.unpack = (ref.file, ref.key, str(installed))
                self.notes.append(f"{self.app}: it hasn't unpacked its shaders yet; apply opens it once and waits")
            elif installed != built:
                self.notes.append(f"{self.app}: build {installed} is installed and reap's shader facts describe {built};"
                                  " written anyway")
            else:
                self.notes.append(f"{self.app}: its shaders are in its own storage, where reap can't look; its record"
                                  f" says it unpacked build {installed}'s")
        work.notes += self.notes


def begin(apps: Apps, run: DeviceRun, reads: Reads, work: AppWork, info: PackageInfo | None) -> Looks | None:
    """The app's looks for this run; None for an app whose mapping has no shader block."""
    return Looks(apps, run, reads, work, info) if work.mapping.shader is not None else None
