"""The settings step (docs/topics/writing.md#the-settings-step): the controller mode, then each wanted app with a
mapping, in the apps plan's order: its build, its access, its places, its files read, its changes; `apply` writes
them. Files with one per core or system are in `scoped`, and moving files when a folder changes in `moving`. Every app
is data, its stored scan and its mapping: nothing here names an app (docs/architecture.md)."""

from __future__ import annotations

import posixpath
import shlex
import time
from collections.abc import Callable, Collection
from contextlib import suppress
from dataclasses import dataclass, replace

from reap.access import MANAGE_OP, Access, op_allowed, predict, read
from reap.appdata import (
    Apps, Arrangement, Controller, Facts, Key, Mapping, Setting, StoredScan, controller_from, find_key, raw_text, same_value, text,
    written_copies,
)
from reap.config.options import unused_options
from reap.config.settings import effective
from reap.device.adb import DeviceLike, MissingFile
from reap.device.facts import PackageInfo, package_info, uri_grants
from reap.errors import ConfigError, DeviceError
from reap.install.apply import NOT_ATTEMPTED
from reap.install.grants import Grant
from reap.install.plan import AppPlan
from reap.install.step import CHANGES, AppsPlan
from reap.run import Asked, DeviceRun, Outcome, StepPlan
from reap.secrets import Secrets
from reap.settings.accounts import accounts_wanted
from reap.settings.arriving import Arriving
from reap.settings.artwork import plan_artwork
from reap.settings.controller import ModePlan, apply_mode, plan_mode
from reap.settings.copying import _copy, _planned_copies
from reap.settings.files import AppWork, FileWork, KeptFile, Reads, _lost, held_secret, rewrite, same, shown_name
from reap.settings.formats import Document, FormatError, parse
from reap.settings.kept import Leftovers, clear, left_on_computer, left_on_device, to_empty, without_secrets
from reap.settings.mapped import reached
from reap.settings.moving import _count, _keeping, _key_folders, _move_folders, _moves, _refusals, _waits, _yours
from reap.settings.on_record import FileKeys, held_to_plan, named
from reap.settings.options import core_options, options_held_to_plan
from reap.settings.places import (
    DATA_FOLDER, AppContext, FolderMove, _plain, data_place, join_and, named_after_pad, preference_labels, within,
)
from reap.settings.raw import raw_wanted, with_secrets
from reap.settings.rules import app_fit, screen_of
from reap.settings.scoped import (
    LATER, _known_rom_folders, _no_folder_known, _no_folder_notes, _own_missing, _rom_folders, _runs, _scoped,
    _system_file_folders,
)
from reap.settings.shaders import begin
from reap.settings.system_files import _count_files, _loose_notes, _system_files, system_files_to_come
from reap.settings.theme import ThemeWanted, named_keys, only_planned, theme_wanted, without_theme
from reap.settings.theme_copy import copy_theme, left_themes
from reap.settings.wanted import Instruction, KeyChange, Note, Scoped, absolute, app_wanted, arrangement_for, your_folder
from reap.themelist import ThemeList

sleep = time.sleep  # every wait; tests replace it
CLOSE_WAIT = 3  # seconds between the Home key and the force-stop: the app saves as it goes to the background
LAUNCH_WAIT = 30  # the most seconds an app's first run gets to make its files, looked for once a second
UNPACK_WAIT = 180  # the most seconds an app gets to unpack its bundle, its record read once a second; not timed on a device
_FROM_LIBRARY = "once copied from your library"  # said of what waits for files the library's first step brings


@dataclass
class SettingsWork:
    mode: ModePlan
    apps: list[AppWork]
    left: Leftovers


def _controller(run: DeviceRun) -> tuple[Controller | None, str]:
    """The model's controller facts, if its profile has them, and `device.controller_mode`."""
    data = run.values.get("controller")
    controller = controller_from(data, profile=run.facts.codename or "device") if data else None
    return controller, text(run.values["device"]["controller_mode"])



def _build_notes(app_plan: AppPlan, mapping: Mapping, stored: StoredScan | None, info: PackageInfo | None, predicted: bool) -> list[str]:
    """Another build, or another version, than the mapping describes: written anyway (writing.md#the-file-route). An app this run is to
    upgrade is judged by the build it gets."""
    if info is None:
        return []
    key, notes = app_plan.want.key, []
    if predicted and app_plan.outcome == "upgrade":
        info = replace(info, version_name=app_plan.apk.version_name, target_sdk=app_plan.apk.target_sdk)
    built = stored.facts.build.target_sdk if stored is not None else None
    if built is not None and info.target_sdk is not None and built != info.target_sdk:
        notes.append(f"{key}: installed build targets SDK {info.target_sdk}, the facts describe SDK {built}; written anyway")
    reviewed = mapping.reviewed
    if reviewed is not None and not info.version_name.removeprefix("v").startswith(reviewed.version.removeprefix("v")):
        notes.append(f"{key}: {info.version_name} isn't the version its mapping describes ({reviewed.version}); written anyway")
    return notes


def _option_notes(run: DeviceRun, apps: Apps) -> list[str]:
    """What `plan` says of each core option of yours that does nothing."""
    unused = unused_options(run.values, apps)
    return [f"{'.'.join(path)} is unused: {why}" for path, why in unused.items() if path in run.resolved.yours]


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


def _wait_for(dev: DeviceLike, paths: list[str]) -> None:
    """Until each of `paths`, files or folders, is there, looked for once a second for up to LAUNCH_WAIT seconds. What
    isn't there by then is for the caller to look for again: an app may make its files only as it closes."""
    for _second in range(LAUNCH_WAIT):
        if all(dev.exists(path) for path in paths):
            return
        sleep(1)


class _Closing:
    """The gentle close, once for an app in `apply`: before the first file reap moves or writes for it."""

    def __init__(self, dev: DeviceLike, package: str):
        self.dev, self.package, self.done = dev, package, False

    def __call__(self) -> None:
        if not self.done:
            _close(self.dev, self.package)
            self.done = True

    def opened(self) -> None:
        """The app was opened again, so it is to be closed again before anything of its is written."""
        self.done = False


def _to_make(work: AppWork) -> list[str]:
    """What apply waits for in an app's first run, which alone makes it: its own files that aren't there, the folder of each
    one reap makes, and the folders its copies wait for, each once."""
    files = [file.path for file in work.files if not file.present and not file.created]
    folders = [file.made_in for file in work.files if not file.present and file.made_in is not None]
    return files + list(dict.fromkeys(folders + [copies.target for copies in work.copies if copies.to_make]))


def _launch(dev: DeviceLike, package: str, close: _Closing) -> None:
    """The app opened. One whose launch the device reports as failed may be open all the same, so it's closed; what failed
    is the launch, whatever the close does."""
    try:
        dev.shell(f"monkey -p {shlex.quote(package)} -c android.intent.category.LAUNCHER 1")
    except DeviceError:
        if not _lost(dev):
            with suppress(DeviceError):
                close()
        raise


def _open_once(dev: DeviceLike, package: str, paths: list[str], close: _Closing) -> None:
    """An app's first run, one that needs no taps: opened, then closed once each of `paths` is there or it has had long
    enough. Which of them came is for the caller to look for. A close the device refuses is asked for once more, so an app
    reap opened isn't left running without a word."""
    _launch(dev, package, close)
    try:
        _wait_for(dev, paths)
    except DeviceError:  # one look refused: the app is still closed, and each path looked for again
        if _lost(dev):
            raise
    try:
        close()
    except DeviceError:  # refused, or the device is lost, and then this is too
        close()


def _unpacked(dev: DeviceLike, path: str, format: str, key: tuple[str, ...], wanted: str) -> bool:
    """Whether the app's record, a key of the file at `path`, says it has unpacked this build's bundle."""
    try:
        return parse(format, dev.read(path)).get(key) == wanted
    except (MissingFile, FormatError):
        return False


def _open_to_unpack(dev: DeviceLike, package: str, done: Callable[[], bool], close: _Closing) -> None:
    """The app opened so that it unpacks its bundle, then closed once `done` says its record shows it has, or it has
    had UNPACK_WAIT seconds. Whether it did is for the caller to read again, with the app closed."""
    close.opened()
    _launch(dev, package, close)
    try:
        for _second in range(UNPACK_WAIT):
            if done():
                break
            sleep(1)
    finally:
        try:
            close()
        except DeviceError:  # refused, or the device is lost, and then this is too
            close()


def _from_library(run: DeviceRun, earlier: dict[str, StepPlan], planning: bool) -> tuple[Arriving, int]:
    """Your system files that the device hasn't got as your library has them, and how many of those it has at another size and won't
    get now. Neither where the library's step isn't in the run, has none left, or couldn't tell."""
    library = earlier.get("library files")
    if library is None or library.data.system_files is None:
        return Arriving(), 0
    copying = planning and bool(library.data.copies)
    arriving, cut = system_files_to_come(run.device, *library.data.system_files, copying=copying)
    return arriving, 0 if copying else cut


def _folders(instructions: list[Instruction]) -> list[str]:
    """The folders to make before the instructions are listed, each once."""
    return list(dict.fromkeys(instruction.folder for instruction in instructions if instruction.folder))


def _open_first(work: AppWork, stored: StoredScan, files: list[FileWork]) -> str:
    """What you do for an app to make the files it hasn't yet, in words."""
    press = any(named_after_pad(stored.facts.places[file.place]) for file in files)
    return f"open {work.key} once{', press any button on the pad' if press else ''} and leave it"


def _asked(work: AppWork, stored: StoredScan | None, instructions: list[Instruction], recorded: dict[str, str]) -> list[Asked]:
    """Everything there is for you to do in the app: a first run that needs you, then each instruction, whether or not an
    earlier apply listed it (docs/topics/writing.md#what-is-yours-to-do). A pick of a folder your library is still to fill says
    so, since it has to wait."""
    files = [file for file in work.files if not file.present and not file.created]
    got = []
    if work.setup is not None:
        got.append(Asked(work.key, f"open {work.key} and {work.setup}, then run reap apply", unseen=False))
    elif (files and work.first_run == "pending") or any(copies.waits for copies in work.copies):
        got.append(Asked(work.key, f"{_open_first(work, stored, files)}, then run reap apply", unseen=False))
    for item in instructions:
        text = f"{item.text} (it has {item.has})" if item.has is not None else item.text
        if item.arriving:
            text = f"{text} ({_FROM_LIBRARY})"
        got.append(Asked(work.key, text, unseen=not item.repeats, told=not item.repeats and recorded.get(item.label) == item.text))
    return got


def _to_move(work: AppWork, moving: bool) -> bool:
    """Whether apply moves any of the app's files: with --move-files (`moving`), what a place leaves, ROMs aside."""
    return moving and any(not folder.stays for folder in work.moves)


def _closes(work: AppWork, moving: bool) -> bool:
    """Whether apply closes the app: to write a file that's there or a scoped file (created when it isn't), after the
    first run it launches, or, `moving` (--move-files), to move its files. A file or a copy waiting for a first run that
    needs you closes nothing."""
    writes = any(file.present or file.created for file in work.files)
    writes = writes or (work.first_run == "launch" and bool(_to_make(work)))
    return writes or _to_move(work, moving)


def _options(values: dict[str, str]) -> str:
    return f"{len(values)} option{'' if len(values) == 1 else 's'}"


def _keys(count: int) -> str:
    return f"{count} key{'' if count == 1 else 's'}"


def _without(kept: list[KeptFile], keys: Collection[tuple[str, ...]]) -> list[KeptFile]:
    """`kept` with none of `keys` to go on record."""
    names = {named(key) for key in keys}
    return [replace(file, right={name: value for name, value in file.right.items() if name not in names}) for file in kept]


def _theme_waits(work: AppWork) -> bool:
    """Whether the theme your config names won't be on the device by the end of an apply, as far as reap can see: one it copies has its keys listed."""
    return work.theme is None or work.theme.waits is not None


def _records(work: AppWork) -> bool:
    """Whether apply changes the record of a file whose keys are left once you changed them on the device, for a key `plan` names."""
    return any(file.right or file.off for file in work.kept)


def _lines(work: AppWork, moving: bool) -> list[str]:
    lines = work.theme.lines(work.key) if work.theme is not None else []
    for file in work.files:
        lines += file.lines(work.key)
    for folder in work.moves:
        if folder.stays:
            lines.append(
                f"  {'warning':<16} {work.key:<14} {_count(folder.count)} in {folder.old} won't be seen after the"
                " change; reap never moves ROMs"
            )
        elif moving:
            lines.append(f"  {'move':<16} {work.key:<14} {_count(folder.count)} {folder.old} -> {folder.new}")
        else:
            lines.append(
                f"  {'warning':<16} {work.key:<14} {_count(folder.count)} in {folder.old} won't be seen after the"
                " change; `reap apply --move-files` moves them"
            )
    for shown, _text in work.adopt.values():  # a preset that is the config's look already, and not yet on record
        lines.append(f"  {'record':<16} {work.key:<14} {shown} is your config's look already; reap takes it as its own")
    for each in work.recorded.values():  # options that are as wanted already, and not yet on record
        are, them = ("is", "it") if len(each.values) == 1 else ("are", "them")
        shown, so = (each.shown, "already") if each.there else (f"{each.shown} isn't needed", "without it")
        lines.append(f"  {'record':<16} {work.key:<14} {shown}: {_options(each.values)} {are} as wanted {so}; reap records {them}")
    for file in work.kept:  # keys that are as wanted already and not yet on record, and those of a theme that is gone
        if file.right:
            tail = f"(as wanted already; reap records {'it' if len(file.right) == 1 else 'them'})"
            lines.append(f"  {'record':<16} {work.key:<14} {file.place:<24} {', '.join(file.right)}   {tail}")
        if file.off and _theme_waits(work):
            lines.append(f"  {'record':<16} {work.key:<14} {file.place:<24} {', '.join(file.off)}   (off the record until the theme is back)")
    for copies in work.copies:
        what = f"{_count_files(len(copies.files))} {copies.source} -> {copies.target}"
        if copies.arriving:
            some = f"{copies.arriving} of them " if copies.arriving < len(copies.files) else ""
            what += f"   ({some}{_FROM_LIBRARY})"
        lines.append(f"  {'copy':<16} {work.key:<14} {what}")
    for instruction in work.instructions:
        what = f"{instruction.text} (it has {instruction.has})" if instruction.has is not None else instruction.text
        lines.append(f"  {'pick' if instruction.folder else 'by hand':<16} {work.key:<14} {what}")
    lines += [f"  {'warning':<16} {work.key:<14} {warning}" for warning in work.warnings]
    return lines


def _copy_shows(reads: Reads, facts: Facts, file: str, key: tuple[str, ...]) -> str | None:
    """What a settings copy shows for one of the app's keys, as the app holds it; None with no copy there, with something at
    the key that is no one value, or with anything but an object above it. A key that its object in the copy lacks, or whose
    object the one above lacks, reads as its stored default. A copy the app writes only under conditions isn't read: nothing
    here judges them."""
    stored = find_key(facts, file, key)
    for copy, path in written_copies(facts, file, key):
        if facts.places[copy].written.when != "always":
            continue
        doc = reads.copy(copy)
        if doc is None:
            continue
        value = doc.get(path)
        if value is None:
            return stored.default if stored is not None and doc.lacks(path) else None
        if stored is not None and stored.type == "bool" and value in ("true", "false"):
            return raw_text(facts, stored, value == "true")  # in the key's own words
        return value
    return None


def _in_words(facts: Facts, key: Key, value: str) -> str:
    """A key's value as the app shows it, by its stored scan, as an instruction for it says the wanted one."""
    if key.secret:
        return held_secret(value)
    if key.type == "bool":
        for state, word in ((True, "on"), (False, "off")):
            if value == raw_text(facts, key, state):
                return word
    return dict(key.values or ()).get(value) or value or "(empty)"


def _read_back(
    reads: Reads, facts: Facts, wanted: list[KeyChange | Instruction | Note]
) -> list[KeyChange | Instruction | Note]:
    """`wanted`, each instruction that names a key judged by a settings copy of it the app keeps where adb can read
    (docs/topics/writing.md#reading-a-setting-back): one the copy shows done is dropped; one it shows undone, for a value
    of yours, is listed on every run until it is, with the value the app has. A built-in value the app doesn't hold is
    left as it was, since you may have set the other in the app on purpose. So is a key with no copy there."""
    got: list[KeyChange | Instruction | Note] = []
    for item in wanted:
        if isinstance(item, Instruction) and item.ref is not None and item.value is not None:
            key, shown = find_key(facts, *item.ref), _copy_shows(reads, facts, *item.ref)
            if shown is not None and same_value(key, shown, item.value):
                continue
            if shown is not None and item.yours:
                item = replace(item, repeats=True, has=_in_words(facts, key, shown), is_default=False)
        got.append(item)
    return got


class SettingsStep:
    name = "settings"

    def __init__(
        self, apps: Apps | None = None, settings: dict[str, Setting] | None = None, move_files: bool = False, secrets: Secrets | None = None,
    ):
        self.apps = apps if apps is not None else Apps()
        self._settings = settings
        self._move_files = move_files
        self._secrets = secrets  # None: the workspace's own, from the first look-up on
        self._theme_lists: ThemeList | None = None  # made for the first app whose theme is looked for

    def _look_up(self, run: DeviceRun, value: str) -> str:
        """A secret's value, looked up once for all the devices of a run, in `plan` and in `apply`."""
        if self._secrets is None:
            self._secrets = Secrets(run.ctx.workspace.secrets_path)
        return self._secrets.look_up(value)

    def _themes(self, run: DeviceRun) -> ThemeList:
        """The frontends' own lists of themes, asked for once for all the devices of a run, in `plan` and in `apply`."""
        if self._theme_lists is None:
            ctx = run.ctx
            self._theme_lists = ThemeList(ctx.http, ctx.workspace.downloaded_themes, lambda text: print(text, file=ctx.err, flush=True))
        return self._theme_lists

    def _left(self, run: DeviceRun, works: list[AppWork]) -> Leftovers:
        """What earlier runs left that holds a secret, this device's: in the originals of every app reap has facts of, wanted or not."""
        workspace, serial = run.ctx.workspace, run.facts.serial
        folder, known = workspace.device_dir(serial) / "originals", {}
        for app, entry in run.values["apps"].items():
            package = str(entry.get("package") or entry.get("pack_id"))
            if (folder / package).is_dir() and (stored := self.apps.stored(app)) is not None:
                known[package] = (app, stored.facts)
        originals, notes = to_empty(folder, known)
        device = [(work.key, path) for work in works for path in work.left]
        return Leftovers(left_on_computer(workspace.var / "tmp", serial), device, originals, notes)

    @property
    def settings(self) -> dict[str, Setting]:
        return self._settings if self._settings is not None else self.apps.settings

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        controller, mode = _controller(run)
        mode_plan = plan_mode(run.device, controller, mode)
        notes = [note for note in (mode_plan.note, arrangement_for(controller, mode)[1]) if note]
        if screen_of(run.values) is None:
            notes.append("no screen facts for this model: nothing that depends on the screen is worked out")
        notes += _option_notes(run, self.apps)
        problems: list[str] = []
        works: list[AppWork] = []
        apps: AppsPlan = earlier["apps"].data
        after = apps.installed_after(run.installed)
        emulators = {spec.get("emulator") for spec in run.values["systems"].values()}
        arriving, cut = _from_library(run, earlier, planning=True)
        if cut:
            root, _files = earlier["library files"].data.system_files
            notes.append(f"{_count_files(cut)} in {root} {'is' if cut == 1 else 'are'}n't of the size your library has: cut short on"
                         f" {'its' if cut == 1 else 'their'} way, or not the same file. No app gets {'it' if cut == 1 else 'them'} until"
                         f" {'it is' if cut == 1 else 'they are'} copied again")
        for app_plan in apps:
            if app_plan.outcome == "blocked" or app_plan.package not in after:
                continue
            key = app_plan.want.key
            try:
                mapping = self.apps.mapping(key)
            except ConfigError as exc:
                problems.append(f"{key}: {exc}")
                continue
            # an app that is no system's emulator has no settings to miss, nor any reap sets where its mapping has only the review (Obtainium)
            if mapping is None or (mapping.sets_nothing and key not in emulators):
                if key in emulators:
                    notes.append(f"{key}: reap has no facts about its settings")
                continue
            work = self._work(run, app_plan, earlier["grants"].data, predicted=True, arriving=arriving)
            works.append(work)
            notes += work.notes
            problems += work.problems
        for work in works:  # once every app's places are located: a folder another place uses is never moved from
            refused = _refusals(run, self.settings, self.apps, work, works)
            work.moves = [folder for folder in work.moves if folder not in refused]
            notes += refused.values()
        notes += _loose_notes(run, works, _yours(run, self.settings))
        left = self._left(run, works)
        notes += left.notes
        lines = left.lines() + ([mode_plan.line] if mode_plan.line else [])
        moving = self._move_files
        for work in works:
            lines += _lines(work, moving)
        closes = [work.key for work in works if _closes(work, moving)]
        if closes:
            closing = join_and(closes)
            lines.append(f"  {'warning':<16} writing settings closes {closing}: save any game in progress first")
        for work in works:
            if work.pointing is not None and work.key not in closes:
                closing = f"  {'warning':<16} {work.key:<14} is closed for this change"
                work.artwork = replace(work.artwork, lines=(*work.artwork.lines, closing))
        own = mode_plan.changes or bool(left) or any(
            work.files or work.copies or work.adopt or work.recorded or _records(work) or _to_move(work, moving) for work in works
        )
        own = own or any(not run.device.exists(folder) for work in works for folder in work.folders)  # apply makes them
        own = own or any(work.theme is not None and work.theme.waits is None for work in works)
        yours = any(work.instructions for work in works)
        return StepPlan(
            self.name,
            data=SettingsWork(mode_plan, works, left),
            lines=lines,
            changes=own or yours,
            asked=[each for work in works for each in work.asked],
            waiting=yours and not own,
            failed=bool(problems),
            problems=problems,
            notes=list(dict.fromkeys(notes)),
        )

    def _work(
        self, run: DeviceRun, app_plan: AppPlan, grants: list[Grant], predicted: bool, arriving: Arriving | None = None
    ) -> AppWork:
        """One app's work, from the device as it is: `predicted` (plan) takes its access from its APK and the planned
        grants, else (apply) from the device. `arriving` are the system files your library is about to bring, or didn't."""
        arriving = arriving if arriving is not None else Arriving()
        key, package = app_plan.want.key, app_plan.package
        mapping, stored = self.apps.mapping(key), self.apps.stored(key)
        storage = text(run.values["device"]["storage"])  # where your folders are: `absolute` resolves them
        effects = effective(run.resolved, self.settings, app=key)
        info = package_info(run.device, package)
        work = AppWork(
            key, package, mapping, files=[], instructions=[], folders=[], found={},
            notes=_build_notes(app_plan, mapping, stored, info, predicted), problems=[], first_run=None,
            first_install_time=info.first_install_time if info is not None else None,
            # the build the app has once the apps step has run: an upgrade in this run hasn't unpacked its bundle yet
            build=app_plan.apk.version_code if predicted and app_plan.outcome in CHANGES else run.installed.get(package),
            arriving=arriving,
        )
        arrangement = arrangement_for(*_controller(run))[0]
        fit = app_fit(screen_of(run.values), stored)
        table = self.apps.folders()
        roms = _rom_folders(run.values, effects, table, key, storage)
        known = _known_rom_folders(run.resolved, self.settings, table, key, storage)
        yours = absolute(storage, text(effects["folders.system_files"].value))  # the folder your system files are in
        whole = your_folder(storage, effects["folders.roms"].value)

        def rom_folders(system: str) -> list[str]:  # one you set for the app may be the system's or hold it
            if whole is None:  # `none`: reap doesn't know where they are
                return []
            return [roms[system]] if system in roms else [whole, *([f"{whole}/{table[system]}"] if system in table else [])]

        def look_up(value: str) -> str:
            return self._look_up(run, value)

        named = (run.values["apps"].get(key) or {}).get("raw")
        found, missing = with_secrets(key, named, stored, look_up)
        account, unmet = accounts_wanted(key, mapping, stored, run.values.get("accounts") or {}, named or {}, found, look_up)
        work.problems += missing + unmet
        raw = raw_wanted(key, found, stored)
        work.raw = [item for item in raw if isinstance(item, KeyChange)]
        reach = reached(self.apps, run.values, key, stored.facts) if stored is not None else frozenset()
        wanted = app_wanted(
            key, mapping, stored, self.settings, effects, arrangement, storage=storage, roms=list(roms.values()),
            system_files=list(_system_file_folders(run.values, key, yours).values()), fit=fit, raw=raw, passed=reach,
        )
        wanted += account
        wanted += [_no_folder_known(key, system) for system, _spec in _runs(run.values, key) if system not in table]
        work.notes += [item.text for item in wanted if isinstance(item, Note)]
        listed = run.state.listed(key)
        same_install = work.first_install_time == run.state.settings_first_install(key)
        recorded = listed if same_install else {}
        held: dict[str, str] = {}  # a folder whose items can't be counted, with --move-files: its key or pick waits
        if mapping.by_hand is None:  # without a stored scan a mapping is by hand (check_mapping): no places or files
            reads = self._reads(run, app_plan, grants, info, predicted, stored.facts, effects, storage, arrangement, arriving)
            pending: dict[str, str] = {}  # a place whose files are in its new folder before you've picked it
            set_raw = {item.ref for item in raw if isinstance(item, Instruction)}  # a preference of yours stands over a folder's
            moves = _moves(reads, work, recorded, held, pending, self._move_files, roms, known)
            wanted += [item for item in moves if not (isinstance(item, Instruction) and item.ref in set_raw)]
            labels = preference_labels(reads.ctx)  # one key, one record: a folder's instruction for it has the same one
            wanted = [
                replace(item, label=labels.get(item.ref, item.label)) if isinstance(item, Instruction) else item for item in wanted
            ]
            given, theme = (run.values["apps"].get(key) or {}).get("theme"), None
            if mapping.theme is not None and given and not any(within(stored.facts, mapping.theme.file, place) for place in pending):
                # in a pending place its file waits for a pick, which a note says, and so does a theme in there
                picking = work.moving.get(data_place(stored.facts))
                theme = theme_wanted(reads, mapping.theme, given, run.ctx.workspace.themes_dir, self._themes(run), picking, planning=predicted)
                wanted += theme.items
                work.theme = theme.copy
                work.notes += [item.text for item in theme.items if isinstance(item, Note)]
                work.problems += theme.problems
            wanted += _system_files(run, reads, work, yours, rom_folders)
            missing = _own_missing(reads, wanted, pending)
            shown_roms = _plain(whole).removeprefix(f"{_plain(storage)}/") if whole is not None else None
            # first: the frame a core draws goes by them
            options = core_options(self.apps, self.settings, run, reads, work, missing, shown_roms, fit.screen)
            looks = begin(self.apps, run, reads, work, info)  # an app that takes a look from its own shader pack
            if looks is not None:
                wanted += looks.for_app(effects, wanted)
            scoped = _scoped(
                self.apps, self.settings, run, reads, work, wanted, arrangement, storage, fit.screen, pending, options.frame, reach, looks,
            )
            work.notes += [item.text for item in scoped if isinstance(item, Note)]
            wanted += scoped
            self._files(run, reads, work, wanted, fresh=app_plan.outcome == "install" or info is None, pending=pending, theme=theme)
            options.add_to(work)
            work.later = f"{key}: {LATER}" in work.notes
            wanted = _read_back(reads, stored.facts, wanted)
            work.notes += [
                f"{why}; it is {key}'s own copy of its settings, so what is by hand is listed as if it weren't there"
                for why in reads.unread.values()
            ]
            if looks is not None:
                looks.close(work)
            keyed = _key_folders(work.files)  # a key's files move only when the key is written
            work.moves = [folder for folder in work.moves if folder.by != "key" or folder.new in keyed]
            work.files = _keeping(work.files, held)
            work.located = reads.found()
            if predicted:  # `plan` lists them, and `apply` goes by its list
                work.left = left_on_device(run.device, reads) + (left_themes(reads, mapping.theme) if mapping.theme is not None else [])
            placed = set(work.located.values())
            work.picked = [grant for grant in reads.ctx.grants if grant not in placed and reads.exists(grant)]
            work.problems += [problem for problem in reads.problems.values() if problem not in work.problems]
            work.artwork = plan_artwork(run, reads, work)  # last: what it reads is no part of the app's own work
        else:  # every setting by hand, so no file per folder: a system's own settings don't reach it
            work.notes += [note.text for note in _no_folder_notes(run.resolved, self.settings, key)]
            _system_files(run, None, work, yours, rom_folders)
        if work.first_run == "launch" and _to_make(work):  # nothing, where each key of the missing file is held
            what = "files" if any(not file.present and not file.created for file in work.files) else "folders"
            work.notes.append(f"{key}: its {what} appear on its first run; apply opens it once and closes it")
        if work.waits:
            work.notes.append(work.waits)
        work.notes = list(dict.fromkeys(work.notes))
        every = [  # what the app starts with is asked for only to go back to it
            item for item in wanted if isinstance(item, Instruction) and (item.label in recorded or not item.is_default)
        ]
        work.instructions = [  # one that repeats every time, any other once for each text, and again after a reinstall
            item for item in every if item.folder not in held and (item.repeats or recorded.get(item.label) != item.text)
        ]
        work.asked = _asked(work, stored, every, recorded)
        work.folders = _folders(work.instructions)
        return work

    def _reads(
        self, run: DeviceRun, app_plan: AppPlan, grants: list[Grant], info: PackageInfo | None, predicted: bool,
        facts: Facts, effects: dict, storage: str, arrangement: Arrangement | None, arriving: Arriving,
    ) -> Reads:
        """The app's Reads, holding its AppContext on this device."""
        key = app_plan.want.key
        folders = {
            self.settings[name].leaf: folder for name, each in effects.items()
            if self.settings[name].group == "folders" and (folder := your_folder(storage, each.value)) is not None
        }
        data_folder = (run.values["apps"].get(key) or {}).get("data_folder")
        picks = any(mover.kept == "grant" for place in facts.places.values() for mover in place.moved_by)
        reads = Reads(run.device, key, facts, arriving)
        reads.ctx = AppContext(
            app=key, package=app_plan.package, facts=facts, access=_access(run, app_plan, grants, info, predicted),
            device_sdk=run.facts.sdk,
            data_folder=absolute(storage, text(data_folder)) if data_folder else None, folders=folders,
            read_key=reads.read_key,
            grants=uri_grants(run.device, info.uid) if picks and info is not None and info.uid is not None else [],
            exists=reads.exists, last_found=run.state.places_found(key),
            controller=arrangement.pad.name if arrangement is not None else None,
        )
        return reads

    def _files(
        self, run: DeviceRun, reads: Reads, work: AppWork, wanted: list[KeyChange | Instruction | Note], fresh: bool,
        pending: dict[str, str], theme: ThemeWanted | None,
    ) -> None:
        """The changes, by file, a scoped place's by each of its files: each key the file doesn't hold yet (every key,
        in an own-keys file that isn't there, which the app's first run makes; each key that differs from the file
        below or the default, in one that isn't there and that apply creates). `fresh`: the app is installed
        this run, so a first run that needs you is still to come and makes its data folder. A file inside a `pending`
        place is neither read nor written until you pick it. In a file the mapping lists in `kept_on_device`, a key you changed on the device since reap
        wrote it is left (reap.settings.on_record), and `theme`, a frontend's, is what says whether its keys count as on record."""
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
                elif located.how == "unnamed":
                    pass  # its note says why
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
                    what = "pick its data folder" if asks == "pick" else "tap through its setup"
                    work.setup = f"{what} on its first run"
                    work.waits = f"{key}: its first run asks you to {what}; its settings follow on the next run"
                else:
                    if unknown and asks == "pick" and data not in run.state.places_found(key):  # it may never have been opened
                        work.setup = "pick its data folder, if it asks for one"
                    looked = f" (looked in {', '.join(located.looked)})" if located.looked else ""
                    work.problems.append(f"{key}: {file} is nowhere reap can see{looked}; set apps.{key}.data_folder"
                                         " to where its data is")
                continue
            doc = reads.document(file, scoped)
            shown = shown_name(file, located.path, scoped)
            ruled = self._file_keys(run, reads, work, file, located.path, doc, theme, shown in reads.problems) if file in mapping.kept_on_device else None
            if shown in reads.problems:  # neither absent nor written
                if ruled is not None:
                    ruled.add_to(work, None)
                continue
            place, kept, old, secret = facts.places[file], [], {}, set()
            keys_in = file if place.keys_from == "own" else place.keys_from  # a place that takes another file's keys
            made_in = posixpath.dirname(located.path) if place.made is not None else None
            compared = doc is not None or scoped is not None or made_in is not None  # one the first run makes gets every key
            for change in group:
                stored = find_key(facts, keys_in, change.key)
                current = doc.get(change.key) if doc is not None else None
                if ruled is not None and ruled.covers(stored):
                    if not ruled.to_write(change, stored, current):
                        continue
                elif compared and same(current, change.value, stored, mapping.unbound, below=change.below):
                    continue
                kept.append(change)
                old[change.key] = current
                if stored is not None and stored.secret:
                    secret.add(change.key)
                    old[change.key] = held_secret(current)  # the value itself goes no further than this
                if stored is not None and not stored.saved and place.keeps_foreign is not True:
                    work.notes.append(f"{key}: {'/'.join(change.key)} in {shown} lasts only until {key} next saves its"
                                      " settings; a later plan may list it again")
            present = doc is not None
            work_on = FileWork(file, located.path, place.format, kept, present, old, frozenset(secret), scoped, made_in=made_in) if kept else None
            if ruled is not None:
                ruled.add_to(work, work_on)
            if work_on is None:  # a file that isn't there and needs no key is never created
                continue
            work.files.append(work_on)
            needs_run = not present and scoped is None and not (made_in is not None and reads.exists(made_in))
            if needs_run and work.first_run is None:
                work.first_run = "launch" if asks == "nothing" else "pending"

    @staticmethod
    def _file_keys(
        run: DeviceRun, reads: Reads, work: AppWork, file: str, path: str, doc: Document | None, theme: ThemeWanted | None, unread: bool,
    ) -> FileKeys:
        """One file's keys by the rule for what you changed on the device, with what is on record of it."""
        keys = work.mapping.theme if work.mapping.theme is not None and work.mapping.theme.file == file else None
        given = (run.values["apps"].get(work.key) or {}).get("theme") or {}
        return FileKeys(
            reads, work, file, path, doc, run.state.kept_recorded(work.key, work.first_install_time),
            held=named_keys(keys, given) if keys is not None else (),
            missing=keys.keys() if keys is not None and theme is not None and theme.missing else (), unread=unread,
        )

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        work: SettingsWork = plan.data
        moving = self._move_files
        arriving, _cut = _from_library(run, earlier, planning=False)
        todo = [
            app for app in work.apps
            if app.files or app.instructions or app.found or app.waits or app.copies or app.adopt or app.recorded
            or _to_move(app, moving) or app.theme is not None or _records(app)
        ]
        cleared = clear(run.device, work.left)
        if not all(outcome.ok for outcome in cleared) and _lost(run.device):
            return [*cleared, *(Outcome(False, f"{app.key}: {NOT_ATTEMPTED}") for app in todo)]
        try:
            mode = apply_mode(run.device, work.mode)
        except DeviceError as exc:  # refused, the mode fails and the apps go on; lost, nothing more is attempted
            mode = Outcome(False, f"controller mode: {exc}")
            if _lost(run.device):
                return [*cleared, mode, *(Outcome(False, f"{app.key}: {NOT_ATTEMPTED}") for app in todo)]
        outcomes = cleared + ([mode] if mode is not None else [])
        for index, planned in enumerate(todo):
            done, lost = self._apply_app(run, planned, earlier, work.apps, arriving)
            outcomes += done
            if lost:  # the cores step's pattern: the next step's installed_packages stops the device
                outcomes += [Outcome(False, f"{rest.key}: {NOT_ATTEMPTED}") for rest in todo[index + 1 :]]
                break
        return outcomes

    def _apply_app(
        self, run: DeviceRun, planned: AppWork, earlier: dict[str, StepPlan], works: list[AppWork], arriving: Arriving
    ) -> tuple[list[Outcome], bool]:
        """One app: its work again from the device as it is now, which decides the values, kept to the files,
        instructions and, with --move-files, folders to move that the plan listed (you see every change first); then
        its folders made, its first run, its theme copied, a key's folder moved, its files written, a pick's folder moved, its system files
        copied, its instructions listed and recorded. A key or a pick whose folder didn't all move, or whose move the
        plan didn't list, is held: the key isn't written and the pick isn't listed, so the app keeps seeing what's there.
        `works` are every app's, as planned, and `arriving` the system files your library didn't bring. Returns the outcomes, and whether adb lost the device. A command the device
        refuses fails what it was for, and the rest goes on."""
        key = planned.key
        if planned.package not in run.installed:
            return [Outcome(False, f"{key}: not installed, so its settings weren't written")], False
        try:
            now = self._work(run, earlier["apps"].data.get(key), earlier["grants"].data, predicted=False, arriving=arriving)
        except DeviceError as exc:
            return [Outcome(False, f"{key}: {exc}")], _lost(run.device)
        if now.first_install_time != run.state.settings_first_install(key):
            run.state.forget_settings(key)  # reinstalled: what was listed for it is listed again
        run.state.keep_options(key, now.in_effect, now.first_install_time)  # one you took out of the config is new when it's put back
        for file in now.kept:
            run.state.keep_kept(key, file.path, file.in_effect, now.first_install_time, was=file.was, drop=file.off)
            for path in file.gone:
                run.state.forget_kept(key, path)
                if file.anew:
                    run.state.record_kept(key, file.place, path, {}, (), now.first_install_time)
        outcomes = [Outcome(False, problem) for problem in now.problems]
        outcomes += [
            Outcome(True, f"{key}: {join_and(list(file.off))} of {file.place} off the record until the theme is back")
            for file in now.kept if file.off and _theme_waits(now)
        ]
        if now.waits:
            outcomes.append(Outcome(True, now.waits, pending=True))
        now.files, late = only_planned(now.files, planned.files)
        now.files, unlisted, changed = held_to_plan(now.files, planned.files, now.kept, self.apps.stored(key).facts) if now.kept else (now.files, [], [])
        options_seen = {*now.right, *now.options_left, *(file.path for file in now.files if file.options is not None)}
        now.files, late_options, changed_options = options_held_to_plan(now.files, planned.files, now.options_left)
        outcomes += [
            Outcome(False, f"{key}: {what} wasn't written: changed on the device since the plan; run plan again") for what in [*changed, *changed_options]
        ]
        files = {(file.place, file.scoped) for file in planned.files}  # a scoped place's by each of its files
        labels = {instruction.label for instruction in planned.instructions}
        extra = [file for file in now.files if (file.place, file.scoped) not in files]
        if planned.later and any(file.created or file.scoped is not None for file in extra):
            # the plan said these follow on a later run: the app's own files came since, and their changes weren't shown
            extra = [file for file in extra if not (file.created or file.scoped is not None)]
            outcomes.append(Outcome(True, f"{key}: its per-core and per-system files follow on the next run; run reap again",
                                    pending=True))
        unplanned = [file.shown for file in extra] + late + unlisted + late_options
        theme = now.theme
        if theme is not None and (planned.theme is None or planned.theme.target != theme.target):
            unplanned.append(f"copying the theme {theme.name} to {theme.folder}")
            theme = None
        unplanned += [instruction.text for instruction in now.instructions if instruction.label not in labels]
        current = {(file.place, file.scoped) for file in now.files}
        for file in planned.files:  # what the plan listed and is no longer reap's to write: you changed it since
            if (file.place, file.scoped) in current:
                continue
            if file.options is not None and file.path not in options_seen and not any(file.shown in each for each in now.problems):
                outcomes.append(Outcome(False, f"{key}: {file.shown} wasn't written: what is on the device changed since the plan; run"
                                               " plan again"))
            if file.whole is not None and file.path not in now.adopt:
                outcomes.append(Outcome(False, f"{key}: {file.shown} wasn't written: it changed on the device since the"
                                               " plan; run plan again"))
        held: dict[str, str] = {}  # a folder whose key isn't written and whose pick isn't listed, with why
        moves: list[FolderMove] = []
        if self._move_files:  # without it nothing moves, so there's nothing to keep to the plan
            listed = {(folder.place, folder.old, folder.new) for folder in planned.moves}
            others = [other for other in works if other.key != key]
            refused = _refusals(run, self.settings, self.apps, now, [now, *others])
            for folder in [folder for folder in now.moves if not folder.stays]:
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
        copies, more, gone = _planned_copies(now, planned)
        unplanned += more
        outcomes += gone
        outcomes += [Outcome(False, f"{key}: {what}: not in the plan; run plan again") for what in unplanned]
        there = {instruction.label for instruction in now.instructions}
        short = [pick for pick in planned.instructions if pick.arriving and (pick.label not in there or arriving.lacks(pick.folder))]
        outcomes += [
            Outcome(False, f"{key}: {pick.text}: not all of what the plan counted on came from your library; run plan again") for pick in short
        ]
        labels -= {pick.label for pick in short}
        instructions = [instruction for instruction in now.instructions if instruction.label in labels]
        work = replace(
            now, files=[file for file in now.files if (file.place, file.scoped) in files], instructions=instructions,
            folders=_folders(instructions), copies=copies,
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
        lost = False
        if work.first_run == "launch" and (to_make := _to_make(work)):  # once, for all of it, before anything of its changes
            try:
                _open_once(run.device, work.package, to_make, close)
            except DeviceError as exc:
                outcomes.append(Outcome(False, f"{key}: opening it once for its first run: {exc}"))
                lost = _lost(run.device)
        whole = [file for file in work.files if file.whole is not None]
        if not lost and work.unpack is not None and whole:  # a preset names files the app's own unpacking makes
            try:
                work = self._await_unpack(run, work, whole, close, outcomes)
            except DeviceError as exc:
                outcomes.append(Outcome(False, f"{key}: opening it once to unpack its files: {exc}"))
                lost = _lost(run.device)
                work = replace(work, files=[file for file in work.files if file.whole is None])
        if now.theme is not None and not lost:
            copied = False
            if theme is not None:
                outcome, copied, lost = copy_theme(run, key, theme)
                outcomes.append(outcome)
            if not copied:  # a frontend replaces the name of a theme it can't find
                work = replace(work, files=without_theme(work.files), kept=_without(work.kept, work.mapping.theme.keys()))
        if lost:
            outcomes += [Outcome(False, f"{key}: moving {f.old} to {f.new}: {NOT_ATTEMPTED}") for f in first]
        else:
            moved, lost = _move_folders(run, work, first, close, held)  # before the keys that change the folders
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
            moved, lost = _move_folders(run, work, later, close, held)
            outcomes += moved
        if lost:
            outcomes += [Outcome(False, f"{key}: copying {c.source} to {c.target}: {NOT_ATTEMPTED}") for c in work.copies]
        else:
            copied, lost = _copy(run, work)
            outcomes += copied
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
            for path, (shown, written) in now.adopt.items():  # the config's look already: reap's from here on
                if path in planned.adopt:
                    run.state.record_preset(key, path, written, work.first_install_time)
                    outcomes.append(Outcome(True, f"{key}: {shown} is on record as reap's"))
            for path, each in now.recorded.items():  # as wanted already, by the time apply looked
                if path in planned.recorded or any(file.path == path for file in planned.files):
                    run.state.record_options(key, path, each.values, each.typed, work.first_install_time, there=each.there)
                    outcomes.append(Outcome(True, f"{key}: {_options(each.values)} of {each.shown} on record"))
            for file in [file for file in work.kept if file.right]:
                typed = [name for name in file.right if file.in_effect[name]]
                run.state.record_kept(key, file.place, file.path, file.right, typed, work.first_install_time)
                outcomes.append(Outcome(True, f"{key}: {_keys(len(file.right))} of {file.place} on record"))
        return outcomes, lost

    def point_artwork(self, run: DeviceRun, plan: StepPlan) -> Outcome:
        """For the `library artwork` step: the key written that points the frontend at the folder its artwork is to be in
        (docs/topics/library.md#where-the-artwork-goes), with the app closed."""
        work = next(work for work in plan.data.apps if work.pointing is not None)
        [change] = work.pointing.changes
        try:
            run.device.shell(f"mkdir -p {shlex.quote(change.folder)}")
            _close(run.device, work.package)
            return self._write(run, work, work.pointing)
        except DeviceError as exc:
            return Outcome(False, f"{work.key}: {work.pointing.shown}: {exc}")

    def _await_unpack(
        self, run: DeviceRun, work: AppWork, whole: list[FileWork], close: _Closing, outcomes: list[Outcome]
    ) -> AppWork:
        """The app opened once so that it unpacks its bundle, where its record says it hasn't unpacked this build's:
        the presets reap writes name files in it (docs/topics/writing.md#retroarchs-shader-presets). Where the record
        still doesn't come, the presets are held, with one pending outcome, and the app's other files go on."""
        file, record, wanted = work.unpack
        path, format = work.located.get(file), self.apps.stored(work.key).facts.places[file].format
        done = (lambda: _unpacked(run.device, path, format, record, wanted)) if path is not None else (lambda: False)
        _open_to_unpack(run.device, work.package, done, close)
        if done():
            return work
        count = len(whole)
        outcomes.append(Outcome(
            True,
            f"{work.key}: its shaders aren't unpacked yet, so {count} shader file{'' if count == 1 else 's'}"
            f" {'was' if count == 1 else 'were'}n't written; open {work.key} once and leave it until it has finished"
            " unpacking, then run again",
            pending=True,
        ))
        return replace(work, files=[each for each in work.files if each.whole is None])

    def _write_files(self, run: DeviceRun, work: AppWork, close: _Closing) -> tuple[list[Outcome], bool]:
        """Each file with changes: each folder a key in it moves a place to made first (the app may ignore a key's
        folder that isn't there), or, for a scoped file that isn't there, the folder it is created in; then the app
        closed, unless a move or its first run closed it. An own-keys file that its first run was to make and didn't is
        pending. A DeviceError fails that file; when adb has lost the device, the app's other files aren't attempted."""
        dev, key = run.device, work.key
        outcomes: list[Outcome] = []
        for index, file in enumerate(work.files):
            try:
                if file.present:
                    there = True
                elif file.made_in is not None:  # rewrite starts it empty, in a folder of the app's own making
                    there = dev.exists(file.made_in)
                elif file.created:  # rewrite starts it empty, or writes it whole
                    there = True
                    dev.shell(f"mkdir -p {shlex.quote(posixpath.dirname(file.path))}")
                else:
                    there = work.first_run == "launch" and dev.exists(file.path)
                if not there:
                    first = _open_first(work, self.apps.stored(key), [file])
                    message = f"{key}: {file.shown} doesn't exist yet; {first}, then run again"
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
        record = (work.key, file.path, file.whole.decode("utf-8"), work.first_install_time) if file.whole is not None else None

        ruled = [change for change in file.changes if file.kept is not None and change.key in file.kept.before]
        made = False  # whether reap makes the options file: one the app saved as it closed is the app's

        def writing() -> None:  # a write that stops part way leaves a preset that is still reap's, or options that may be
            if record is not None:
                run.state.begin_preset(*record)
            if file.options is not None:
                nonlocal made
                made = file.created and not run.device.exists(file.path)
                changes = {
                    name: (file.options.before[name], change.value, name in file.options.typed) for change in file.changes for name in change.key
                }
                run.state.begin_options(work.key, file.path, changes, work.first_install_time, made=made)
            if ruled:
                before = file.kept.before
                changes = {named(change.key): (before[change.key], change.value, change.yours) for change in ruled}
                run.state.begin_kept(work.key, file.place, file.path, changes, work.first_install_time)

        try:
            facts = self.apps.stored(work.key).facts
            differs = rewrite(
                run.device, file, facts, original, workspace.staging(run.facts.serial), lambda data: without_secrets(facts, file.place, data)[0], writing,
            )
        except (MissingFile, FormatError) as exc:  # this file fails; the device is still there
            return Outcome(False, f"{work.key}: {file.shown}: {exc}")
        if differs is not None:
            return Outcome(False, f"{work.key}: {file.shown} read back differs after writing: {differs}")
        if record is not None:  # a shader preset: on record as reap's, so a later change to its look reaches it
            run.state.record_preset(*record)
            return Outcome(True, f"{work.key}: wrote {file.shown}")
        if file.options is not None:
            run.state.record_options(work.key, file.path, file.options.records, file.options.typed, work.first_install_time, made=made)
        if ruled:
            typed = [named(change.key) for change in ruled if change.yours]
            values = {named(change.key): change.value for change in ruled}
            run.state.record_kept(work.key, file.place, file.path, values, typed, work.first_install_time)
        return Outcome(True, f"{work.key}: wrote {_keys(len(file.changes))} in {file.shown}")
