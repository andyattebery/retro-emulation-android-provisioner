"""The settings step (docs/topics/writing.md#the-settings-step): the controller mode, then each wanted app with a
mapping, in the apps plan's order: its build, its access, its places, its files read, its changes; `apply` writes
them. Every app is data, its stored scan and its mapping: nothing here names an app (docs/architecture.md)."""

from __future__ import annotations

import posixpath
import shlex
import time
from dataclasses import dataclass, field, replace

from reap.access import MANAGE_OP, Access, op_allowed, predict, read
from reap.appdata import (
    Apps, Arrangement, Controller, Facts, Mapping, Setting, StoredScan, controller_from, find_key, text,
)
from reap.config.settings import effective
from reap.device.adb import DeviceLike, MissingFile
from reap.device.facts import PackageInfo, package_info, uri_grants
from reap.errors import ConfigError, DeviceError
from reap.install.apply import NOT_ATTEMPTED
from reap.install.grants import Grant
from reap.install.plan import AppPlan
from reap.install.step import AppsPlan
from reap.run import DeviceRun, Outcome, StepPlan
from reap.settings.controller import ModePlan, apply_mode, plan_mode
from reap.settings.files import FileWork, Reads, rewrite, same, shown_name
from reap.settings.formats import FormatError, parse
from reap.settings.places import (
    DATA_FOLDER,
    SYSTEM_PURPOSES,
    AppContext,
    FolderMove,
    Located,
    data_place,
    is_volume_root,
    join_and,
    move,
    switched_off,
    system_files,
    within,
)
from reap.settings.wanted import (
    Instruction, KeyChange, Note, Scoped, absolute, app_wanted, arrangement_for, frontend_changes, rescope,
)

sleep = time.sleep  # the one wait; tests replace it
CLOSE_WAIT = 3  # seconds between the Home key and the force-stop: the app saves as it goes to the background
LAUNCH_WAIT = 3  # seconds an app's first run gets to write its files

_FOUND = ("marker", "grant", "key")  # how a place was found that state.json records (writing.md#what-reap-records)


@dataclass
class AppWork:
    """What the step does for one app. `found` maps a place to the folder where its marker, grant or key put it
    (recorded in apply); `first_run` is `launch` (a missing file the app's first run creates with no taps), `pending`
    (a missing file whose first run needs you), or None. `waits` is what to do in an app installed this run whose
    first run needs you before reap can place its files: a note in `plan`, a pending outcome in `apply`. `moves` are
    the folders a place leaves that hold anything (writing.md#moving-files-when-a-folder-changes): `plan` warns about
    them, and `apply --move-files` moves them. `located` maps each place reap located to its folder or file, and
    `moving` each place a key or a pick moves to the folder it moves to: what tells a folder that holds only the
    moving place from one another place shares."""

    key: str
    package: str
    mapping: Mapping
    files: list[FileWork]
    instructions: list[Instruction]
    folders: list[str]
    found: dict[str, str]
    notes: list[str]
    problems: list[str]
    first_run: str | None
    first_install_time: str | None
    waits: str | None = None
    moves: list[FolderMove] = field(default_factory=list)
    located: dict[str, str] = field(default_factory=dict)
    moving: dict[str, str] = field(default_factory=dict)


@dataclass
class SettingsWork:
    mode: ModePlan
    apps: list[AppWork]


def _controller(run: DeviceRun) -> tuple[Controller | None, str]:
    """The model's controller facts, if its profile has them, and `device.controller_mode`."""
    data = run.values.get("controller")
    controller = controller_from(data, profile=run.facts.codename or "device") if data else None
    return controller, text(run.values["device"]["controller_mode"])


def _lost(dev: DeviceLike) -> bool:
    """After a command failed: whether adb lost the device, which then fails `true` too. When the device still answers,
    the failure was the command's own (the install step's probe, docs/topics/install.md#order-of-an-apply)."""
    try:
        dev.shell("true")
    except DeviceError:
        return True
    return False


def _build_notes(key: str, mapping: Mapping, stored: StoredScan | None, info: PackageInfo | None) -> list[str]:
    """Another build, or a newer version, than the mapping describes: written anyway (writing.md#the-file-route)."""
    if info is None:
        return []
    notes = []
    built = stored.facts.build.target_sdk if stored is not None else None
    if built is not None and info.target_sdk is not None and built != info.target_sdk:
        notes.append(f"{key}: installed build targets SDK {info.target_sdk}, the facts describe SDK {built}; written anyway")
    reviewed = mapping.reviewed
    if reviewed is not None and not info.version_name.removeprefix("v").startswith(reviewed.version.removeprefix("v")):
        notes.append(f"{key}: {info.version_name} is newer than its mapping ({reviewed.version}); written anyway")
    return notes


def _access(run: DeviceRun, app_plan: AppPlan, grants: list[Grant], info: PackageInfo | None, predicted: bool) -> Access:
    """`plan` predicts from the APK and the grants planned or already in place (an app op already allowed isn't
    planned again); `apply` reads the device, after the apps and grants steps have run."""
    package = app_plan.package
    if predicted or info is None:
        planned = {g.name for g in grants if g.package == package}
        if info is not None:
            planned |= info.granted
            if op_allowed(run.device, package, MANAGE_OP):
                planned.add(MANAGE_OP)
        return predict(app_plan.apk, run.facts.sdk, planned)
    return read(run.device, package, run.facts.sdk)  # installed (info), so never None


def _close(dev: DeviceLike, package: str) -> None:
    """The gentle close (writing.md#closing-an-app): Home, a wait, then a force-stop."""
    dev.shell("input keyevent KEYCODE_HOME")
    sleep(CLOSE_WAIT)
    dev.shell(f"am force-stop {shlex.quote(package)}")


class _Closing:
    """The gentle close, once for an app in `apply`: before the first file reap moves or writes for it."""

    def __init__(self, dev: DeviceLike, package: str):
        self.dev, self.package, self.done = dev, package, False

    def __call__(self) -> None:
        if not self.done:
            _close(self.dev, self.package)
            self.done = True


def _folders(instructions: list[Instruction]) -> list[str]:
    """The folders to make before the instructions are listed, each once."""
    return list(dict.fromkeys(instruction.folder for instruction in instructions if instruction.folder))


def _key_folders(files: list[FileWork]) -> set[str]:
    """The folders the keys in these files move places to."""
    return {change.folder for file in files for change in file.changes if change.folder}


def _keeping(files: list[FileWork], held: dict[str, str]) -> list[FileWork]:
    """The files without the keys that move a place to a held folder, one whose items didn't all move: the app keeps
    the folder that holds them."""
    kept = []
    for file in files:
        changes = [change for change in file.changes if change.folder not in held]
        if changes:
            kept.append(replace(file, changes=changes))
    return kept


def _count(n: int) -> str:
    return f"{n} item{'' if n == 1 else 's'}"


def _inside(path: str, folder: str) -> bool:
    return path == folder or path.startswith(folder + "/")


def _waits(folder: FolderMove) -> str:
    """Why a pick isn't listed (and a key isn't written): what's in the folder it leaves didn't all move."""
    return f"not listed until what's in {folder.old} has moved"


def _picked_before(
    reads: Reads, name: str, located: Located, moved: KeyChange | Instruction, recorded: dict[str, str]
) -> bool:
    """Whether a place's items moved to your folder before you picked it there: its pick listed and recorded, its
    marker in your folder, and its grant or `at` still on the folder it left. Until you pick it, its files can't be
    read or written where the app will look."""
    marker = reads.facts.places[name].marker
    return (
        isinstance(moved, Instruction) and moved.folder is not None and recorded.get(moved.label) == moved.text
        and marker is not None and located.path is not None and located.path != moved.folder
        and reads.exists(f"{moved.folder}/{marker}")
    )


def _listing(dev: DeviceLike, folder: str) -> list[str]:
    """What a folder holds, by name: each file and folder `ls -A1` lists, hidden ones too."""
    return [name for name in dev.shell(f"ls -A1 {shlex.quote(folder)}").splitlines() if name]


def _names(dev: DeviceLike, old: str, new: str) -> list[str]:
    """What a folder holds that a move takes, by name: everything but the entry the new folder is in, when the new
    folder is inside the old one."""
    return [name for name in _listing(dev, old) if not f"{new}/".startswith(f"{old}/{name}/")]


def _move(dev: DeviceLike, app: str, folder: FolderMove) -> tuple[list[Outcome], bool, bool]:
    """One folder's items moved into the new folder, by name (writing.md#moving-files-when-a-folder-changes). reap
    never overwrites: a name the new folder holds already stays where it is, and is named. An item the device
    refuses to move stays, and the rest go on; when adb has lost the device, nothing more is tried. Returns the
    outcomes, whether every item that could move did, and whether adb lost the device."""
    old, new = folder.old, folder.new
    try:
        dev.shell(f"mkdir -p {shlex.quote(new)}")
        names = _names(dev, old, new)
    except DeviceError as exc:
        return [Outcome(False, f"{app}: moving {old} to {new}: {exc}")], False, _lost(dev)
    moved: list[str] = []
    kept: list[str] = []
    refused: list[str] = []
    error: DeviceError | None = None
    lost = False
    for name in names:
        try:
            if dev.exists(f"{new}/{name}"):
                kept.append(name)
                continue
            dev.shell(f"mv {shlex.quote(f'{old}/{name}')} {shlex.quote(f'{new}/{name}')}")
            moved.append(name)
        except DeviceError as exc:
            refused.append(name)
            error = error or exc
            if _lost(dev):
                lost = True
                break
    outcomes = []
    if refused:
        done, stayed = ", ".join(moved) or "nothing", ", ".join(refused)
        outcomes.append(Outcome(False, f"{app}: moving {old} to {new}: moved {done}; {stayed} didn't move: {error}"))
    elif moved:
        outcomes.append(Outcome(True, f"{app}: moved {_count(len(moved))} from {old} to {new}"))
    if kept:
        outcomes.append(Outcome(True, f"{app}: {_count(len(kept))} left in {old}: already in {new}: {', '.join(kept)}"))
    return outcomes, not refused, lost


def _closes(work: AppWork, moving: bool) -> bool:
    """Whether apply closes the app: to write a file that's there or a scoped file (created when it isn't), after the
    first run it launches, or, `moving` (--move-files), to move its files. A file waiting for a first run that needs
    you closes nothing."""
    writes = any(file.present or file.scoped is not None for file in work.files)
    writes = writes or (bool(work.files) and work.first_run == "launch")
    return writes or (moving and bool(work.moves))


def _lines(work: AppWork, moving: bool) -> list[str]:
    lines = []
    for file in work.files:
        for change in file.changes:
            old = file.old.get(change.key)
            was = "(absent)" if old is None else repr(old)
            was, now = ("(secret)", "(secret)") if change.key in file.secret else (was, repr(change.value))
            name = "/".join(change.key)
            lines.append(f"  {'set':<16} {work.key:<14} {file.shown:<24} {name:<30} {was} -> {now}")
    for folder in work.moves:
        if moving:
            lines.append(f"  {'move':<16} {work.key:<14} {_count(folder.count)} {folder.old} -> {folder.new}")
        else:
            lines.append(
                f"  {'warning':<16} {work.key:<14} {_count(folder.count)} in {folder.old} won't be seen after the"
                " change; `reap apply --move-files` moves them"
            )
    for instruction in work.instructions:
        lines.append(f"  {'pick' if instruction.folder else 'by hand':<16} {work.key:<14} {instruction.text}")
    return lines


# A core's and a system's files in a layered stack (writing.md#es-de-and-retroarchs-cores): which ones, from the config
# and the facts alone, with no device call.


def _written(mapping: Mapping) -> set[str]:
    """The files the mapping writes: its file routes' and its binds'."""
    files = {route.file for route in mapping.settings.values() if route.route == "file"}
    return files | ({mapping.binds.file} if mapping.binds is not None else set())


def _stacked(facts: Facts, scope: str, written: set[str]) -> str | None:
    """The app's layered (`stack`) place of `scope` that takes its keys from a file the mapping writes; None when it
    has none."""
    return next(
        (
            name for name, place in facts.places.items()
            if place.scope == scope and place.layering == "stack" and place.keys_from in written
        ),
        None,
    )


def _runs(values: dict, app: str) -> list[tuple[str, dict]]:
    """The enabled systems `app` runs, each with its config entry, in the config's order."""
    return [
        (system, spec) for system, spec in values["systems"].items()
        if spec.get("enabled") and spec.get("emulator") == app
    ]


def _cores(systems: list[tuple[str, dict]]) -> list[str]:
    """The cores these systems run on, each once, sorted."""
    return sorted({spec["core"] for _system, spec in systems if spec.get("core")})


def _below(changes: list, source: str) -> dict[tuple[str, tuple[str, ...]], str]:
    """Each wanted value in `source`, an unscoped own-keys file, by `(file, key)`: what a key that a file layered on it
    doesn't hold compares as (`rescope`'s `below`). A key move isn't one: folders are the app's, not a core's."""
    return {
        (change.file, change.key): change.value for change in changes
        if isinstance(change, KeyChange) and change.file == source and change.scoped is None and change.folder is None
    }


def _sets(effects: dict, where: str) -> bool:
    """Whether any setting in `effects` (effective's) takes its value from `where`, such as `cores.snes9x.settings`."""
    return any(source == where for _value, source in effects.values())


def _no_folder_notes(values: dict, settings: dict[str, Setting], app: str) -> list[Note]:
    """For an app with no file per content folder, a note for each enabled system it runs whose own settings the
    config sets: those settings don't reach it (docs/topics/settings.md#overrides-for-one-app-core-or-system)."""
    return [
        Note(f"{app}: has no file per folder, so systems.{system}.settings don't apply to it")
        for system, _spec in _runs(values, app)
        if _sets(effective(values, settings, app=app, system=system), f"systems.{system}.settings")
    ]


def _with_settings(
    values: dict, settings: dict[str, Setting], app: str, core: str, systems: list[tuple[str, dict]]
) -> list[str]:
    """The core, then each of its systems, whose own settings the config sets: what a switched-off note names."""
    got = [core] if _sets(effective(values, settings, app=app, core=core), f"cores.{core}.settings") else []
    return got + [
        system for system, _spec in systems
        if _sets(effective(values, settings, app=app, core=core, system=system), f"systems.{system}.settings")
    ]


def _level_notes(app: str, level: str, items: list, below: set[str]) -> list[Note]:
    """The notes `app_wanted` gave for a core's or a system's values (`level`, such as `cores.snes9x`) that the level
    below didn't (`below`, its note texts), named by the level: `retroarch (cores.snes9x) hotkeys.menu: …`. Each
    starts with the app's key, as every app_wanted note does."""
    return [
        Note(f"{app} ({level}){item.text.removeprefix(app)}")
        for item in items if isinstance(item, Note) and item.text not in below
    ]


class SettingsStep:
    name = "settings"

    def __init__(self, apps: Apps | None = None, settings: dict[str, Setting] | None = None, move_files: bool = False):
        self.apps = apps if apps is not None else Apps()
        self._settings = settings
        self._move_files = move_files

    @property
    def settings(self) -> dict[str, Setting]:
        return self._settings if self._settings is not None else self.apps.settings

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        controller, mode = _controller(run)
        mode_plan = plan_mode(run.device, controller, mode)
        notes = [note for note in (mode_plan.note, arrangement_for(controller, mode)[1]) if note]
        problems: list[str] = []
        works: list[AppWork] = []
        apps: AppsPlan = earlier["apps"].data
        after = apps.installed_after(run.installed)
        emulators = {spec.get("emulator") for spec in run.values["systems"].values()}
        for app_plan in apps:
            if app_plan.outcome == "blocked" or app_plan.package not in after:
                continue
            key = app_plan.want.key
            try:
                mapping = self.apps.mapping(key)
            except ConfigError as exc:
                problems.append(f"{key}: {exc}")
                continue
            if mapping is None:  # an app that is no system's emulator (Obtainium) has no settings to miss
                if key in emulators:
                    notes.append(f"{key}: reap has no facts about its settings")
                continue
            work = self._work(run, app_plan, earlier["grants"].data, predicted=True)
            works.append(work)
            notes += work.notes
            problems += work.problems
        yours = self._yours(run)
        for work in works:  # once every app's places are located: a folder another place uses is never moved from
            refused = self._refusals(work, works, yours)
            work.moves = [folder for folder in work.moves if folder not in refused]
            notes += refused.values()
        lines = [mode_plan.line] if mode_plan.line else []
        moving = self._move_files
        for work in works:
            lines += _lines(work, moving)
        closes = [work.key for work in works if _closes(work, moving)]
        if closes:
            closing = join_and(closes)
            lines.append(f"  {'warning':<16} writing settings closes {closing}: save any game in progress first")
        return StepPlan(
            self.name,
            data=SettingsWork(mode_plan, works),
            lines=lines,
            changes=mode_plan.changes
            or any(work.files or work.instructions or (moving and work.moves) for work in works),
            failed=bool(problems),
            problems=problems,
            notes=list(dict.fromkeys(notes)),
        )

    def _work(self, run: DeviceRun, app_plan: AppPlan, grants: list[Grant], predicted: bool) -> AppWork:
        """One app's work, from the device as it is: `predicted` (plan) takes its access from its APK and the planned
        grants, else (apply) from the device."""
        key, package = app_plan.want.key, app_plan.package
        mapping, stored = self.apps.mapping(key), self.apps.stored(key)
        storage = text(run.values["device"]["storage"])  # where your folders are: `absolute` resolves them
        effects = effective(run.values, self.settings, app=key)
        info = package_info(run.device, package)
        work = AppWork(
            key, package, mapping, files=[], instructions=[], folders=[], found={},
            notes=_build_notes(key, mapping, stored, info), problems=[], first_run=None,
            first_install_time=info.first_install_time if info is not None else None,
        )
        arrangement = arrangement_for(*_controller(run))[0]
        wanted = app_wanted(key, mapping, stored, self.settings, effects, arrangement, storage=storage)
        work.notes += [item.text for item in wanted if isinstance(item, Note)]
        listed = run.state.listed(key)
        same_install = work.first_install_time == run.state.settings_first_install(key)
        recorded = listed if same_install else {}
        held: dict[str, str] = {}  # a folder whose items can't be counted, with --move-files: its key or pick waits
        if mapping.by_hand is None:  # without a stored scan a mapping is by hand (check_mapping): no places or files
            reads = self._reads(run, app_plan, grants, info, predicted, stored.facts, effects, storage)
            pending: dict[str, str] = {}  # a place whose items moved to its new folder, before you pick it
            wanted += self._moves(reads, work, recorded, held, pending)
            scoped = self._scoped(run, reads, work, wanted, arrangement, storage, pending)
            work.notes += [item.text for item in scoped if isinstance(item, Note)]
            wanted += scoped
            self._files(run, reads, work, wanted, fresh=app_plan.outcome == "install" or info is None, pending=pending)
            keyed = _key_folders(work.files)  # a key's files move only when the key is written
            work.moves = [folder for folder in work.moves if folder.by != "key" or folder.new in keyed]
            work.files = _keeping(work.files, held)
            work.located = reads.found()
            work.problems += [problem for problem in reads.problems.values() if problem not in work.problems]
        else:  # every setting by hand, so no file per folder: a system's own settings don't reach it
            work.notes += [note.text for note in _no_folder_notes(run.values, self.settings, key)]
        if work.first_run == "launch":
            work.notes.append(f"{key}: its files appear on its first run; apply opens it once and closes it")
        if work.waits:
            work.notes.append(work.waits)
        work.notes = list(dict.fromkeys(work.notes))
        work.instructions = [  # each listed once for each text, and again after a reinstall
            item for item in wanted
            if isinstance(item, Instruction) and recorded.get(item.label) != item.text and item.folder not in held
        ]
        work.folders = _folders(work.instructions)
        return work

    def _reads(
        self, run: DeviceRun, app_plan: AppPlan, grants: list[Grant], info: PackageInfo | None, predicted: bool,
        facts: Facts, effects: dict, storage: str,
    ) -> Reads:
        """The app's Reads, holding its AppContext on this device."""
        key = app_plan.want.key
        folders = {
            self.settings[name].leaf: absolute(storage, text(value))
            for name, (value, _where) in effects.items() if self.settings[name].group == "folders"
        }
        data_folder = (run.values["apps"].get(key) or {}).get("data_folder")
        picks = any(mover.kept == "grant" for place in facts.places.values() for mover in place.moved_by)
        reads = Reads(run.device, key, facts)
        reads.ctx = AppContext(
            app=key, package=app_plan.package, facts=facts, access=_access(run, app_plan, grants, info, predicted),
            device_sdk=run.facts.sdk,
            data_folder=absolute(storage, text(data_folder)) if data_folder else None, folders=folders,
            read_key=reads.read_key,
            grants=uri_grants(run.device, info.uid) if picks and info is not None and info.uid is not None else [],
            exists=reads.exists, last_found=run.state.places_found(key),
        )
        return reads

    def _moves(
        self, reads: Reads, work: AppWork, recorded: dict[str, str], held: dict[str, str], pending: dict[str, str]
    ) -> list[KeyChange | Instruction]:
        """Each place of a purpose you set a folder for (and the data place, with a data_folder), moved there by the
        first of its movers that works: a key to write or an instruction, and what it leaves behind in `work.moves`;
        a note goes to `work.notes`, the system-files places' as one note for the app. A place whose items moved to
        your folder before you picked it (its pick `recorded`, its marker there) goes in `pending`, with a note."""
        ctx = reads.ctx
        wanted = [*ctx.folders.items(), *([("data", ctx.data_folder)] if ctx.data_folder else [])]
        got: list[KeyChange | Instruction] = []
        system: list[Located] = []
        for purpose, folder in wanted:
            for name in [name for name, place in ctx.facts.places.items() if place.purpose == purpose]:
                located = reads.located(name)
                if located.note:
                    work.notes.append(located.note)
                if located.path is not None and located.how in _FOUND:
                    work.found[name] = located.path
                moved = move(ctx, name, located, folder)
                if purpose in SYSTEM_PURPOSES and isinstance(moved, Note):
                    system.append(located)
                elif isinstance(moved, Note):
                    work.notes.append(moved.text)
                elif moved is not None:
                    got.append(moved)
                    if moved.folder is not None:
                        work.moving[name] = moved.folder
                    if _picked_before(reads, name, located, moved, recorded):
                        pending[name] = moved.folder
                        work.notes.append(f"{work.key}: {name}'s files are in {moved.folder}; pick it in the app before"
                                          " its settings can be written")
                    else:
                        self._left(reads, work, name, located, moved, held)
        if system:
            work.notes.append(system_files(ctx.app, system).text)
        return got

    def _left(
        self, reads: Reads, work: AppWork, name: str, located: Located, moved: KeyChange | Instruction,
        held: dict[str, str],
    ) -> None:
        """What a key or a pick leaves behind (writing.md#moving-files-when-a-folder-changes): when the place is in a
        folder now that is there and holds anything, a FolderMove in `work.moves`. A volume's root holds more than
        the app's files, so it gets a note instead, and is never listed. A folder reap can't list is a note; with
        --move-files it is a problem, and the key or pick waits in `held`."""
        old, new = located.path, moved.folder
        if old is None or new is None or old == new or not reads.exists(old):
            return
        if is_volume_root(old):
            work.notes.append(
                f"{work.key}'s {name} folder, {old}, is a volume's root: reap doesn't count or move what's in it"
            )
            return
        try:
            count = len(_names(reads.dev, old, new))
        except DeviceError as exc:
            if self._move_files:
                work.problems.append(f"{work.key}: can't list {old}, so its {name} folder stays as it is: {exc}")
                held[new] = f"can't list {old}"
            else:
                work.notes.append(f"{work.key}: can't list {old}, so reap can't say what's left in it: {exc}")
            return
        if count:
            by = "key" if isinstance(moved, KeyChange) else "picker"
            work.moves.append(FolderMove(work.key, name, old, new, count, by))

    def _yours(self, run: DeviceRun) -> dict[str, str]:
        """Your folders on this device, absolute, each with what it is: every `folders.*` value, the device's and
        each app's, and each app's `data_folder`."""
        storage = text(run.values["device"]["storage"])
        apps = run.values.get("apps") or {}
        got: dict[str, str] = {}
        for app in [None, *apps]:
            for name, (value, _where) in effective(run.values, self.settings, app=app).items():
                if self.settings[name].group == "folders":
                    got.setdefault(absolute(storage, text(value)), name)
        for app, entry in apps.items():
            folder = entry.get("data_folder") if isinstance(entry, dict) else None
            if folder:
                got.setdefault(absolute(storage, text(folder)), f"{app}'s data_folder")
        return got

    def _refusals(self, work: AppWork, works: list[AppWork], yours: dict[str, str]) -> dict[FolderMove, str]:
        """Each of the app's moves from a folder that holds more than the moving place
        (writing.md#moving-files-when-a-folder-changes), with the note that says why reap never moves from it."""
        got = {}
        for folder in work.moves:
            holds = self._holds(folder, works, yours)
            if holds is not None:
                got[folder] = (
                    f"{work.key}'s {folder.place} folder, {folder.old}, also holds {holds}: reap doesn't count or move"
                    " what's in it"
                )
        return got

    def _holds(self, folder: FolderMove, works: list[AppWork], yours: dict[str, str]) -> str | None:
        """What else the folder a place leaves holds, outside the folder it moves to: one of your folders, or a place
        of any app in this run that is neither the moving place, a place inside it, nor moving to the same folder.
        None when it holds only the moving place."""

        def other(path: str) -> bool:
            return _inside(path, folder.old) and not _inside(path, folder.new)

        for path, what in yours.items():
            if other(path):
                return what
        facts = self.apps.stored(folder.app).facts
        for work in works:
            for place, path in work.located.items():
                if not other(path) or work.moving.get(place) == folder.new:
                    continue
                if work.key == folder.app and (place == folder.place or within(facts, place, folder.place)):
                    continue
                return f"{work.key}'s {place}"
        return None

    def _scoped(
        self, run: DeviceRun, reads: Reads, work: AppWork, wanted: list[KeyChange | Instruction | Note],
        arrangement: Arrangement | None, storage: str, pending: dict[str, str],
    ) -> list[KeyChange | Note]:
        """The app's changes in the files of its scoped places, one file per scope value
        (docs/topics/writing.md#es-de-and-retroarchs-cores): a frontend's emulator for each enabled system, and the
        cores' and systems' settings in a layered stack. `wanted` is the app's own changes. While a file those are in
        isn't there yet, none: a scoped file is created only once the app's first run has made its own files. Then a
        change that would be written (one whose value differs from what applies without the file) gives one note in
        place of the work, its notes included; with none such, the work's notes stand alone. An own file inside a
        `pending` place isn't asked for: it's neither read nor written until you pick it."""
        key, mapping, facts = work.key, work.mapping, reads.facts
        own = {item.file for item in wanted if isinstance(item, KeyChange) and item.scoped is None}
        own = {file for file in own if not any(within(facts, file, place) for place in pending)}
        missing = any(reads.document(file) is None for file in own)  # read first: then no scoped folder is looked at
        got: list[KeyChange | Note] = []
        if mapping.emulator is not None:
            got += self._frontend(run, key, mapping)
        got += self._layered(run, reads, work, wanted, arrangement, storage, look=not missing)
        if not missing:
            return got
        if any(isinstance(item, KeyChange) and (item.below is None or item.value != item.below) for item in got):
            return [Note(f"{key}: its own files aren't there yet; its per-core and per-system files follow on a later"
                         " run")]
        return [item for item in got if not isinstance(item, KeyChange)]

    def _layered(
        self, run: DeviceRun, reads: Reads, work: AppWork, wanted: list[KeyChange | Instruction | Note],
        arrangement: Arrangement | None, storage: str, look: bool,
    ) -> list[KeyChange | Note]:
        """The cores' and systems' settings in a layered stack: for each core of the enabled systems the app runs, the
        file of its `core` place, then each of its systems' files of the `content_folder` place, both the `stack` places
        that take their keys from a file the mapping writes (RetroArch's overrides, over retroarch.cfg). A core with no
        stored facts is a note when the config sets its settings or one of its systems'. While a key switches the
        core's files off, none are written, and one note for the app names the cores and systems whose settings won't
        take effect. A system with settings on an app with no such file per folder is a note. Without `look` (the
        app's own files aren't there yet, so nothing scoped is written), no core's folder is listed, and none of its
        files read."""
        key, facts = work.key, reads.facts
        written = _written(work.mapping)
        systems = _runs(run.values, key)
        core_place, folder_place = _stacked(facts, "core", written), _stacked(facts, "content_folder", written)
        got: list[KeyChange | Note] = []
        if folder_place is None:
            got += _no_folder_notes(run.values, self.settings, key)
        if core_place is None:
            return got
        off = switched_off(reads.ctx, core_place)  # the key the place waits on, with its value here, when it's off
        unused: list[str] = []  # the cores and systems whose settings won't take effect while it is
        for core in _cores(systems):
            stored = self.apps.core(core)
            on_core = [(system, spec) for system, spec in systems if spec.get("core") == core]
            if stored is None:
                if _with_settings(run.values, self.settings, key, core, on_core):  # only what the config sets is lost
                    got.append(Note(f"{key}: no facts for core {core}; its settings aren't written"))
                continue
            located = reads.located(core_place, Scoped(library_name=stored.library_name))
            if located.path is None and located.how == "unknown" and off is not None:
                unused += _with_settings(run.values, self.settings, key, core, on_core)
                continue
            folder = posixpath.dirname(located.path) if look and located.path is not None else None
            listed, notes = self._listed(reads, key, folder)
            got += notes
            got += self._core_files(run, reads, work, core, located, listed, on_core, folder_place, wanted, arrangement,
                                    storage)
        if unused:
            condition, value = off
            got.append(Note(f"{key}: {'/'.join(condition.key)} is {value}, so the settings for {join_and(unused)} won't"
                            " take effect"))
        return got

    def _core_files(
        self, run: DeviceRun, reads: Reads, work: AppWork, core: str, located: Located, listed: list[str],
        systems: list[tuple[str, dict]], folder_place: str | None, app_level: list[KeyChange | Instruction | Note],
        arrangement: Arrangement | None, storage: str,
    ) -> list[KeyChange | Note]:
        """One core's files, `located` being its core file and `listed` what its folder holds: that file when the config
        sets the core's settings or the file is listed (design decision 4), its absent keys comparing as the app's own
        file's wanted values (in `app_level`, the app's own changes); then each of its `systems`' folder files the same
        way, an absent key comparing as the core's wanted value, else the app's; then the layered-files check of what
        else the folder holds. A note the core's or a system's values give that the level below doesn't (a value that
        can't be encoded) is named by its level."""
        key, facts, mapping, stored = work.key, reads.facts, work.mapping, self.apps.stored(work.key)
        below = _below(app_level, facts.places[located.place].keys_from)
        effects = effective(run.values, self.settings, app=key, core=core)
        changes = app_wanted(key, mapping, stored, self.settings, effects, arrangement, storage=storage)
        got: list[KeyChange | Note] = list(
            _level_notes(key, f"cores.{core}", changes, {item.text for item in app_level if isinstance(item, Note)})
        )
        if _sets(effects, f"cores.{core}.settings") or located.path in listed:
            got += rescope(changes, facts, "core", located.scoped, below)
        ours = {located.path}
        if folder_place is not None:
            under = {**below, **_below(changes, facts.places[folder_place].keys_from)}
            seen = {item.text for item in changes if isinstance(item, Note)}  # the core level's notes
            folders = self.apps.folders()
            for system, _spec in systems:
                if system not in folders:
                    got.append(Note(f"{key}: no folder known for {system}; reap-scan folders import"))
                    continue
                scoped = Scoped(library_name=located.scoped.library_name, content_folder=folders[system])
                path = reads.located(folder_place, scoped).path
                ours.add(path)
                theirs = effective(run.values, self.settings, app=key, core=core, system=system)
                if _sets(theirs, f"systems.{system}.settings") or path in listed:
                    wanted = app_wanted(key, mapping, stored, self.settings, theirs, arrangement, storage=storage)
                    got += _level_notes(key, f"systems.{system}", wanted, seen)
                    got += rescope(wanted, facts, "content_folder", scoped, under)
        return got + self._layers(reads, key, located, [path for path in listed if path not in ours], below)

    def _listed(self, reads: Reads, key: str, folder: str | None) -> tuple[list[str], list[Note]]:
        """The paths in a core's folder (None: not looked at), listed once when it is there. A folder reap can't list
        lists nothing, with a note: what it was for is only what's in it (writing.md#errors)."""
        if folder is None or not reads.exists(folder):
            return [], []
        try:
            return [f"{folder}/{name}" for name in _listing(reads.dev, folder)], []
        except DeviceError as exc:
            return [], [Note(f"{key}: can't list {folder}, so reap can't see the files in it: {exc}")]

    def _layers(
        self, reads: Reads, key: str, located: Located, others: list[str], below: dict[tuple[str, tuple[str, ...]], str]
    ) -> list[Note]:
        """The layered-files check (design decision 7): each of `others`, the rest of the core's folder, that is of the
        core file's kind (its extension: a folder's or a game's file) is read, and one that holds a key reap manages
        for the core gets a note, since it beats the core's file for the games it covers; reap leaves it. One reap
        can't read or parse is a note too."""
        if not others:  # a core folder that isn't there, or can't be listed, has none
            return []
        place = reads.facts.places[located.place]
        extension = posixpath.splitext(located.path)[1]
        managed = [k for _file, k in below]
        got = []
        for path in [path for path in others if path.endswith(extension)]:
            try:
                doc = parse(place.format, reads.dev.read(path))
            except (DeviceError, FormatError) as exc:
                got.append(Note(f"{key}: can't read {path} to see what it sets: {exc}"))
                continue
            found = next((k for k in managed if doc.get(k) is not None), None)
            if found is not None:
                got.append(Note(f"{key}: {path} sets {'/'.join(found)} for the games it covers; reap leaves it"))
        return got

    def _frontend(self, run: DeviceRun, key: str, mapping: Mapping) -> list[KeyChange | Note]:
        """A frontend's emulator for each enabled system (`frontend_changes`), from the config's systems, apps and
        cores and the folder table."""
        folders = self.apps.folders()
        got: list[KeyChange | Note] = []
        systems = []
        for system_id, spec in run.values["systems"].items():
            if not spec.get("enabled"):
                continue
            if system_id not in folders:
                got.append(Note(f"{key}: no folder known for {system_id}; reap-scan folders import"))
                continue
            systems.append((system_id, folders[system_id], spec["emulator"], spec.get("core")))
        packages = {app: entry.get("package") or entry.get("pack_id") for app, entry in run.values["apps"].items()}
        builds = {core: tuple(build["id"] for build in entry["builds"]) for core, entry in run.values["cores"].items()}
        return got + frontend_changes(key, mapping, self.apps.stored(key), systems, packages, builds)

    def _files(
        self, run: DeviceRun, reads: Reads, work: AppWork, wanted: list[KeyChange | Instruction | Note], fresh: bool,
        pending: dict[str, str],
    ) -> None:
        """The changes, by file, a scoped place's by each of its files: each key the file doesn't hold yet (every key,
        in an own-keys file that isn't there, which the app's first run makes; each key that differs from the file
        below or the default, in a scoped file that isn't there, which apply creates). `fresh`: the app is installed
        this run, so a first run that needs you is still to come and makes its data folder. A file inside a `pending`
        place is neither read nor written until you pick it."""
        key, facts, mapping = work.key, reads.facts, work.mapping
        data = data_place(facts)
        unknown = data is not None and reads.located(data).how == "unknown"
        picking = any(isinstance(item, Instruction) and item.label == DATA_FOLDER for item in wanted)
        picking = picking or DATA_FOLDER in run.state.listed(key)
        asks = mapping.first_run.asks if mapping.first_run is not None else None  # absent: a first run that needs you
        groups: dict[tuple[str, Scoped | None], list[KeyChange]] = {}
        for change in [item for item in wanted if isinstance(item, KeyChange)]:
            groups.setdefault((change.file, change.scoped), []).append(change)
        for (file, scoped), group in groups.items():
            if any(within(facts, file, place) for place in pending):  # its place's note says why
                continue
            located = reads.located(file, scoped)
            if located.note:
                work.notes.append(located.note)
            if located.path is None:
                if scoped is not None:  # never a wait or a first run's: those are for the app's own files
                    looked = f" (looked in {', '.join(located.looked)})" if located.looked else ""
                    work.problems.append(f"{key}: {file} for {scoped.label()} is nowhere reap can see{looked}")
                elif unknown and picking:  # the pick comes first
                    work.notes.append(f"{key}: {file} waits for {key}'s data folder to be picked; its settings follow"
                                      " on a later run")
                elif located.how == "both":  # in two places, found by the place it's inside
                    found = list(located.found)
                    data_both = data is not None and reads.located(data).how == "both"
                    where = "its data folder" if data_both else "its folder"
                    count = "two" if len(found) == 2 else str(len(found))
                    work.problems.append(f"{key}: {file}: {where} is in {count} places ({join_and(found)}); reap changes"
                                         " neither")
                elif unknown and fresh and asks != "nothing":  # writing.md#files-that-dont-exist-yet
                    what = "pick a folder" if asks == "pick" else "tap through its setup"
                    work.waits = f"{key}: its first run asks you to {what}; its settings follow on the next run"
                else:
                    looked = f" (looked in {', '.join(located.looked)})" if located.looked else ""
                    work.problems.append(f"{key}: {file} is nowhere reap can see{looked}; set apps.{key}.data_folder"
                                         " to where its data is")
                continue
            doc = reads.document(file, scoped)
            shown = shown_name(file, located.path, scoped)
            if shown in reads.problems:  # neither absent nor written
                continue
            place, kept, old, secret = facts.places[file], [], {}, set()
            keys_in = file if place.keys_from == "own" else place.keys_from  # a place that takes another file's keys
            compared = doc is not None or scoped is not None  # an own-keys file that isn't there gets every key
            for change in group:
                stored = find_key(facts, keys_in, change.key)
                current = doc.get(change.key) if doc is not None else None
                if compared and same(current, change.value, stored, mapping.unbound, below=change.below):
                    continue
                kept.append(change)
                old[change.key] = current
                if stored is not None and stored.secret:
                    secret.add(change.key)
                if stored is not None and not stored.saved and place.keeps_foreign is not True:
                    work.notes.append(f"{key}: {'/'.join(change.key)} in {shown} lasts only until {key} next saves its"
                                      " settings; a later plan may list it again")
            if not kept:  # a scoped file that isn't there and needs no key is never created
                continue
            present = doc is not None
            work.files.append(FileWork(file, located.path, place.format, kept, present, old, frozenset(secret), scoped))
            if not present and scoped is None and work.first_run is None:
                work.first_run = "launch" if asks == "nothing" else "pending"

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        work: SettingsWork = plan.data
        moving = self._move_files
        todo = [
            app for app in work.apps
            if app.files or app.instructions or app.found or app.waits or (moving and app.moves)
        ]
        try:
            mode = apply_mode(run.device, work.mode)
        except DeviceError as exc:  # refused, the mode fails and the apps go on; lost, nothing more is attempted
            mode = Outcome(False, f"controller mode: {exc}")
            if _lost(run.device):
                return [mode, *(Outcome(False, f"{app.key}: {NOT_ATTEMPTED}") for app in todo)]
        outcomes = [mode] if mode is not None else []
        for index, planned in enumerate(todo):
            done, lost = self._apply_app(run, planned, earlier, work.apps)
            outcomes += done
            if lost:  # the cores step's pattern: the next step's installed_packages stops the device
                outcomes += [Outcome(False, f"{rest.key}: {NOT_ATTEMPTED}") for rest in todo[index + 1 :]]
                break
        return outcomes

    def _apply_app(
        self, run: DeviceRun, planned: AppWork, earlier: dict[str, StepPlan], works: list[AppWork]
    ) -> tuple[list[Outcome], bool]:
        """One app: its work again from the device as it is now, which decides the values, kept to the files,
        instructions and, with --move-files, folders to move that the plan listed (you see every change first); then
        its folders made, a key's folder moved, its files written, a pick's folder moved, its instructions listed and
        recorded. A key or a pick whose folder didn't all move, or whose move the plan didn't list, is held: the key
        isn't written and the pick isn't listed, so the app keeps seeing what's there. `works` are every app's, as
        planned. Returns the outcomes, and whether adb lost the device. A command the device refuses fails what it
        was for, and the rest goes on."""
        key = planned.key
        if planned.package not in run.installed:
            return [Outcome(False, f"{key}: not installed, so its settings weren't written")], False
        try:
            now = self._work(run, earlier["apps"].data.get(key), earlier["grants"].data, predicted=False)
        except DeviceError as exc:
            return [Outcome(False, f"{key}: {exc}")], _lost(run.device)
        if now.first_install_time != run.state.settings_first_install(key):
            run.state.forget_settings(key)  # reinstalled: what was listed for it is listed again
        outcomes = [Outcome(False, problem) for problem in now.problems]
        if now.waits:
            outcomes.append(Outcome(True, now.waits, pending=True))
        files = {(file.place, file.scoped) for file in planned.files}  # a scoped place's by each of its files
        labels = {instruction.label for instruction in planned.instructions}
        unplanned = [file.shown for file in now.files if (file.place, file.scoped) not in files]
        unplanned += [instruction.text for instruction in now.instructions if instruction.label not in labels]
        held: dict[str, str] = {}  # a folder whose key isn't written and whose pick isn't listed, with why
        moves: list[FolderMove] = []
        if self._move_files:  # without it nothing moves, so there's nothing to keep to the plan
            listed = {(folder.place, folder.old, folder.new) for folder in planned.moves}
            refused = self._refusals(now, [now, *(other for other in works if other.key != key)], self._yours(run))
            for folder in now.moves:
                planned_it = (folder.place, folder.old, folder.new) in listed
                if folder in refused:  # as in the plan, a note; planned, it now holds another place too
                    if planned_it:
                        outcomes.append(Outcome(False, refused[folder]))
                        held[folder.new] = _waits(folder)
                elif not planned_it:
                    unplanned.append(f"moving {folder.old} to {folder.new}")
                    held[folder.new] = _waits(folder)
                else:
                    moves.append(folder)
        outcomes += [Outcome(False, f"{key}: {what}: not in the plan; run plan again") for what in unplanned]
        instructions = [instruction for instruction in now.instructions if instruction.label in labels]
        work = replace(
            now, files=[file for file in now.files if (file.place, file.scoped) in files], instructions=instructions,
            folders=_folders(instructions),
        )
        keyed = _key_folders(work.files)
        first = [folder for folder in moves if folder.by == "key" and folder.new in keyed]  # its key's file is listed
        later = [folder for folder in moves if folder.by == "picker"]
        for folder in work.folders:  # made before the instruction to pick it is listed
            try:
                run.device.shell(f"mkdir -p {shlex.quote(folder)}")
            except DeviceError as exc:
                held[folder] = str(exc)
        close = _Closing(run.device, work.package)
        moved, lost = self._move_folders(run, work, first, close, held)  # before the keys that change the folders
        outcomes += moved
        if lost:
            outcomes += [Outcome(False, f"{key}: {file.shown}: {NOT_ATTEMPTED}") for file in work.files]
        else:
            work = replace(work, files=_keeping(work.files, held))
            written, lost = self._write_files(run, work, close)
            outcomes += written
        if lost:
            outcomes += [Outcome(False, f"{key}: moving {f.old} to {f.new}: {NOT_ATTEMPTED}") for f in later]
        else:  # after the files are written, so one in the old folder moves too; before the pick is listed
            moved, lost = self._move_folders(run, work, later, close, held)
            outcomes += moved
        for instruction in work.instructions:
            if instruction.folder in held:  # not listed, so not recorded: listed again next time
                outcomes.append(Outcome(False, f"{key}: {instruction.text}: {held[instruction.folder]}"))
            elif lost:
                outcomes.append(Outcome(False, f"{key}: {instruction.text}: {NOT_ATTEMPTED}"))
            else:
                outcomes.append(Outcome(True, f"{key}: {instruction.text}", pending=True))
                run.state.record_listed(key, instruction.label, instruction.text, work.first_install_time)
        if not lost:
            for place, path in work.found.items():
                run.state.record_place(key, place, path)
        return outcomes, lost

    def _move_folders(
        self, run: DeviceRun, work: AppWork, moves: list[FolderMove], close: _Closing, held: dict[str, str]
    ) -> tuple[list[Outcome], bool]:
        """Each folder's items moved into its new folder, the app closed first; a folder already `held` (one that
        couldn't be made) isn't tried. A close the device refuses fails on its own, and nothing moves. A folder whose
        items didn't all move goes in `held`, so its key isn't written and its pick isn't listed: the app keeps the
        folder that still holds them. Returns the outcomes, and whether adb lost the device, when the other moves
        aren't attempted."""
        dev, key = run.device, work.key
        moves = [folder for folder in moves if folder.new not in held]
        if not moves:
            return [], False
        try:
            close()
        except DeviceError as exc:
            held.update({folder.new: _waits(folder) for folder in moves})
            outcomes = [Outcome(False, f"{key}: closing the app: {exc}")]
            outcomes += [Outcome(False, f"{key}: moving {f.old} to {f.new}: {NOT_ATTEMPTED}") for f in moves]
            return outcomes, _lost(dev)
        outcomes = []
        for index, folder in enumerate(moves):
            done, whole, lost = _move(dev, key, folder)
            outcomes += done
            if not whole:
                held[folder.new] = _waits(folder)
            if lost:
                rest = moves[index + 1 :]
                held.update({other.new: _waits(other) for other in rest})
                outcomes += [Outcome(False, f"{key}: moving {f.old} to {f.new}: {NOT_ATTEMPTED}") for f in rest]
                return outcomes, True
        return outcomes, False

    def _write_files(self, run: DeviceRun, work: AppWork, close: _Closing) -> tuple[list[Outcome], bool]:
        """Each file with changes: each folder a key in it moves a place to made first (the app may ignore a key's
        folder that isn't there), or, for a scoped file that isn't there, the folder it is created in; then the app
        closed, unless a move closed it. When the app's first run creates a missing own-keys file with no taps, it is
        launched once, before anything is written, and closed. A DeviceError fails that file; when adb has lost the
        device, the app's other files aren't attempted."""
        dev, key, package = run.device, work.key, work.package
        launch = work.first_run == "launch" and any(not file.present and file.scoped is None for file in work.files)
        outcomes: list[Outcome] = []
        for index, file in enumerate(work.files):
            try:
                if launch:
                    launch = False  # once, even when it fails
                    dev.shell(f"monkey -p {shlex.quote(package)} -c android.intent.category.LAUNCHER 1")
                    sleep(LAUNCH_WAIT)
                    _close(dev, package)
                    close.done = True
                if file.scoped is not None and not file.present:  # created: rewrite starts it empty
                    dev.shell(f"mkdir -p {shlex.quote(posixpath.dirname(file.path))}")
                elif not file.present and not (work.first_run == "launch" and dev.exists(file.path)):
                    message = f"{key}: {file.shown} doesn't exist yet; open {key} once and leave it, then run again"
                    outcomes.append(Outcome(True, message, pending=True))
                    continue
                for folder in dict.fromkeys(change.folder for change in file.changes if change.folder):
                    dev.shell(f"mkdir -p {shlex.quote(folder)}")
                close()
                outcomes.append(self._write(run, work, file))
            except DeviceError as exc:
                outcomes.append(Outcome(False, f"{key}: {file.shown}: {exc}"))
                if _lost(dev):
                    rest = work.files[index + 1 :]
                    outcomes += [Outcome(False, f"{key}: {other.shown}: {NOT_ATTEMPTED}") for other in rest]
                    return outcomes, True
        return outcomes, False

    def _write(self, run: DeviceRun, work: AppWork, file: FileWork) -> Outcome:
        """One file rewritten, or a scoped one created (writing.md#the-file-route, "Write it"), the original of one
        that was there kept under var/devices/<serial>/originals/<package>/<path on the device>."""
        workspace = run.ctx.workspace
        original = workspace.device_dir(run.facts.serial) / "originals" / work.package / file.path.lstrip("/")
        try:
            differs = rewrite(run.device, file, self.apps.stored(work.key).facts, original, workspace.var / "tmp")
        except (MissingFile, FormatError) as exc:  # this file fails; the device is still there
            return Outcome(False, f"{work.key}: {file.shown}: {exc}")
        if differs is not None:
            return Outcome(False, f"{work.key}: {file.shown} read back differs after writing: {differs}")
        count = len(file.changes)
        return Outcome(True, f"{work.key}: wrote {count} key{'' if count == 1 else 's'} in {file.shown}")
