"""The settings step (docs/topics/writing.md#the-settings-step): the controller mode, then each wanted app with a
mapping, in the apps plan's order: its build, its access, its places, its files read, its changes; `apply` writes
them. Every app is data, its stored scan and its mapping: nothing here names an app (docs/architecture.md)."""

from __future__ import annotations

import shlex
import time
from dataclasses import dataclass, replace

from reap.access import MANAGE_OP, Access, op_allowed, predict, read
from reap.appdata import Apps, Controller, Facts, Mapping, Setting, StoredScan, controller_from, find_key, text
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
from reap.settings.files import FileWork, Reads, rewrite, same
from reap.settings.formats import FormatError
from reap.settings.places import (
    DATA_FOLDER,
    SYSTEM_PURPOSES,
    AppContext,
    Located,
    data_place,
    join_and,
    move,
    system_files,
)
from reap.settings.wanted import Instruction, KeyChange, Note, absolute, app_wanted, arrangement_for

sleep = time.sleep  # the one wait; tests replace it
CLOSE_WAIT = 3  # seconds between the Home key and the force-stop: the app saves as it goes to the background
LAUNCH_WAIT = 3  # seconds an app's first run gets to write its files

_FOUND = ("marker", "grant", "key")  # how a place was found that state.json records (writing.md#what-reap-records)


@dataclass
class AppWork:
    """What the step does for one app. `found` maps a place to the folder where its marker, grant or key put it
    (recorded in apply); `first_run` is `launch` (a missing file the app's first run creates with no taps), `pending`
    (a missing file whose first run needs you), or None. `waits` is what to do in an app installed this run whose
    first run needs you before reap can place its files: a note in `plan`, a pending outcome in `apply`."""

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


def _folders(instructions: list[Instruction]) -> list[str]:
    """The folders to make before the instructions are listed, each once."""
    return list(dict.fromkeys(instruction.folder for instruction in instructions if instruction.folder))


def _closes(work: AppWork) -> bool:
    """Whether apply closes the app: to write a file that's there, or after the first run it launches. A file waiting
    for a first run that needs you closes nothing."""
    return any(file.present for file in work.files) or (bool(work.files) and work.first_run == "launch")


def _lines(work: AppWork) -> list[str]:
    lines = []
    for file in work.files:
        for change in file.changes:
            old = file.old.get(change.key)
            was = "(absent)" if old is None else repr(old)
            was, now = ("(secret)", "(secret)") if change.key in file.secret else (was, repr(change.value))
            name = "/".join(change.key)
            lines.append(f"  {'set':<16} {work.key:<14} {file.place:<16} {name:<30} {was} -> {now}")
    for instruction in work.instructions:
        lines.append(f"  {'pick' if instruction.folder else 'by hand':<16} {work.key:<14} {instruction.text}")
    return lines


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
        lines = [mode_plan.line] if mode_plan.line else []
        for work in works:
            lines += _lines(work)
        closes = [work.key for work in works if _closes(work)]
        if closes:
            closing = join_and(closes)
            lines.append(f"  {'warning':<16} writing settings closes {closing}: save any game in progress first")
        return StepPlan(
            self.name,
            data=SettingsWork(mode_plan, works),
            lines=lines,
            changes=mode_plan.changes or any(work.files or work.instructions for work in works),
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
        if mapping.by_hand is None:  # without a stored scan a mapping is by hand (check_mapping): no places or files
            reads = self._reads(run, app_plan, grants, info, predicted, stored.facts, effects, storage)
            wanted += self._moves(reads, work)
            self._files(run, reads, work, wanted, fresh=app_plan.outcome == "install" or info is None)
            work.problems += [problem for problem in reads.problems.values() if problem not in work.problems]
        if work.first_run == "launch":
            work.notes.append(f"{key}: its files appear on its first run; apply opens it once and closes it")
        if work.waits:
            work.notes.append(work.waits)
        work.notes = list(dict.fromkeys(work.notes))
        listed = run.state.listed(key)
        same_install = work.first_install_time == run.state.settings_first_install(key)
        work.instructions = [  # each listed once for each text, and again after a reinstall
            item for item in wanted
            if isinstance(item, Instruction) and not (same_install and listed.get(item.label) == item.text)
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

    def _moves(self, reads: Reads, work: AppWork) -> list[KeyChange | Instruction]:
        """Each place of a purpose you set a folder for (and the data place, with a data_folder), moved there by the
        first of its movers that works: a key to write or an instruction; a note goes to `work.notes`, the
        system-files places' as one note for the app."""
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
        if system:
            work.notes.append(system_files(ctx.app, system).text)
        return got

    def _files(
        self, run: DeviceRun, reads: Reads, work: AppWork, wanted: list[KeyChange | Instruction | Note], fresh: bool
    ) -> None:
        """The changes, by file: each key the file doesn't hold yet (every key, in a file that isn't there). `fresh`:
        the app is installed this run, so a first run that needs you is still to come and makes its data folder."""
        key, facts, mapping = work.key, reads.facts, work.mapping
        data = data_place(facts)
        unknown = data is not None and reads.located(data).how == "unknown"
        picking = any(isinstance(item, Instruction) and item.label == DATA_FOLDER for item in wanted)
        picking = picking or DATA_FOLDER in run.state.listed(key)
        asks = mapping.first_run.asks if mapping.first_run is not None else None  # absent: a first run that needs you
        groups: dict[str, list[KeyChange]] = {}
        for change in [item for item in wanted if isinstance(item, KeyChange)]:
            groups.setdefault(change.file, []).append(change)
        for file, group in groups.items():
            located = reads.located(file)
            if located.note:
                work.notes.append(located.note)
            if located.path is None:
                if unknown and picking:  # the pick comes first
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
            doc = reads.document(file)
            if file in reads.problems:  # neither absent nor written
                continue
            place, kept, old, secret = facts.places[file], [], {}, set()
            for change in group:
                stored = find_key(facts, file, change.key)
                current = doc.get(change.key) if doc is not None else None
                if doc is not None and same(current, change.value, stored, mapping.unbound):
                    continue
                kept.append(change)
                old[change.key] = current
                if stored is not None and stored.secret:
                    secret.add(change.key)
                if stored is not None and not stored.saved and place.keeps_foreign is not True:
                    work.notes.append(f"{key}: {'/'.join(change.key)} in {file} lasts only until {key} next saves its"
                                      " settings; a later plan may list it again")
            if not kept:
                continue
            work.files.append(FileWork(file, located.path, place.format, kept, doc is not None, old, frozenset(secret)))
            if doc is None and work.first_run is None:
                work.first_run = "launch" if asks == "nothing" else "pending"

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        work: SettingsWork = plan.data
        todo = [app for app in work.apps if app.files or app.instructions or app.found or app.waits]
        try:
            mode = apply_mode(run.device, work.mode)
        except DeviceError as exc:  # refused, the mode fails and the apps go on; lost, nothing more is attempted
            mode = Outcome(False, f"controller mode: {exc}")
            if _lost(run.device):
                return [mode, *(Outcome(False, f"{app.key}: {NOT_ATTEMPTED}") for app in todo)]
        outcomes = [mode] if mode is not None else []
        for index, planned in enumerate(todo):
            done, lost = self._apply_app(run, planned, earlier)
            outcomes += done
            if lost:  # the cores step's pattern: the next step's installed_packages stops the device
                outcomes += [Outcome(False, f"{rest.key}: {NOT_ATTEMPTED}") for rest in todo[index + 1 :]]
                break
        return outcomes

    def _apply_app(self, run: DeviceRun, planned: AppWork, earlier: dict[str, StepPlan]) -> tuple[list[Outcome], bool]:
        """One app: its work again from the device as it is now, which decides the values, kept to the files and
        instructions the plan listed (you see every change first); then its folders made, its files written, its
        instructions listed and recorded. Returns the outcomes, and whether adb lost the device. A command the device
        refuses fails what it was for, and the rest goes on."""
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
        files = {file.place for file in planned.files}
        labels = {instruction.label for instruction in planned.instructions}
        unplanned = [file.place for file in now.files if file.place not in files]
        unplanned += [instruction.text for instruction in now.instructions if instruction.label not in labels]
        outcomes += [Outcome(False, f"{key}: {what}: not in the plan; run plan again") for what in unplanned]
        instructions = [instruction for instruction in now.instructions if instruction.label in labels]
        work = replace(
            now, files=[file for file in now.files if file.place in files], instructions=instructions,
            folders=_folders(instructions),
        )
        unmade: dict[str, DeviceError] = {}
        for folder in work.folders:  # made before the instruction to pick it is listed
            try:
                run.device.shell(f"mkdir -p {shlex.quote(folder)}")
            except DeviceError as exc:
                unmade[folder] = exc
        written, lost = self._write_files(run, work)
        outcomes += written
        for instruction in work.instructions:
            if instruction.folder in unmade:
                outcomes.append(Outcome(False, f"{key}: {instruction.text}: {unmade[instruction.folder]}"))
            elif lost:  # not listed, so not recorded: listed again next time
                outcomes.append(Outcome(False, f"{key}: {instruction.text}: {NOT_ATTEMPTED}"))
            else:
                outcomes.append(Outcome(True, f"{key}: {instruction.text}", pending=True))
                run.state.record_listed(key, instruction.label, instruction.text, work.first_install_time)
        if not lost:
            for place, path in work.found.items():
                run.state.record_place(key, place, path)
        return outcomes, lost

    def _write_files(self, run: DeviceRun, work: AppWork) -> tuple[list[Outcome], bool]:
        """Each file with changes: each folder a key in it moves a place to made first (the app may ignore a key's
        folder that isn't there), then the app closed. When the app's first run creates a missing file with no taps,
        it is launched once, before anything is written, and closed. A DeviceError fails that file; when adb has lost
        the device, the app's other files aren't attempted."""
        dev, key, package = run.device, work.key, work.package
        launch = work.first_run == "launch" and any(not file.present for file in work.files)
        outcomes: list[Outcome] = []
        closed = False
        for index, file in enumerate(work.files):
            try:
                if launch:
                    launch = False  # once, even when it fails
                    dev.shell(f"monkey -p {shlex.quote(package)} -c android.intent.category.LAUNCHER 1")
                    sleep(LAUNCH_WAIT)
                    _close(dev, package)
                    closed = True
                if not file.present and not (work.first_run == "launch" and dev.exists(file.path)):
                    message = f"{key}: {file.place} doesn't exist yet; open {key} once and leave it, then run again"
                    outcomes.append(Outcome(True, message, pending=True))
                    continue
                for folder in dict.fromkeys(change.folder for change in file.changes if change.folder):
                    dev.shell(f"mkdir -p {shlex.quote(folder)}")
                if not closed:
                    _close(dev, package)
                    closed = True
                outcomes.append(self._write(run, work, file))
            except DeviceError as exc:
                outcomes.append(Outcome(False, f"{key}: {file.place}: {exc}"))
                if _lost(dev):
                    rest = work.files[index + 1 :]
                    outcomes += [Outcome(False, f"{key}: {other.place}: {NOT_ATTEMPTED}") for other in rest]
                    return outcomes, True
        return outcomes, False

    def _write(self, run: DeviceRun, work: AppWork, file: FileWork) -> Outcome:
        """One file rewritten (writing.md#the-file-route, "Write it"), its original kept under
        var/devices/<serial>/originals/<package>/<path on the device>."""
        workspace = run.ctx.workspace
        original = workspace.device_dir(run.facts.serial) / "originals" / work.package / file.path.lstrip("/")
        try:
            differs = rewrite(run.device, file, self.apps.stored(work.key).facts, original, workspace.var / "tmp")
        except (MissingFile, FormatError) as exc:  # this file fails; the device is still there
            return Outcome(False, f"{work.key}: {file.place}: {exc}")
        if differs is not None:
            return Outcome(False, f"{work.key}: {file.place} read back differs after writing: {differs}")
        count = len(file.changes)
        return Outcome(True, f"{work.key}: wrote {count} key{'' if count == 1 else 's'} in {file.place}")
