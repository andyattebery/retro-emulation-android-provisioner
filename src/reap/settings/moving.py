"""Moving an app's files when a folder changes (docs/topics/writing.md#moving-files-when-a-folder-changes), for the
settings step: the places your folders move, each with the key or the instruction that moves it and what it leaves
behind (`_moves`); the folders reap never moves from, since something else uses them, or may (`_yours`, `_refusals`); the keys
that wait for a folder whose items didn't all move (`_key_folders`, `_keeping`); and, in `apply --move-files`, the moves
themselves (`_move_folders`)."""

from __future__ import annotations

import posixpath
import shlex
from collections.abc import Callable
from dataclasses import replace

from reap.appdata import Apps, Setting, text
from reap.config.settings import effective
from reap.device.adb import DeviceLike
from reap.errors import DeviceError
from reap.install.apply import NOT_ATTEMPTED
from reap.run import DeviceRun, Outcome
from reap.settings.files import AppWork, FileWork, Reads, _listing, _lost
from reap.settings.places import (
    SYSTEM_PURPOSES, AppContext, FolderMove, Located, _alike, _plain, holds_instead, is_default, is_volume_root, locate, move,
    within,
)
from reap.settings.wanted import Instruction, KeyChange, Note, absolute, join_and, your_folder

_FOUND = ("marker", "grant", "key")  # how a place was found that state.json records (writing.md#what-reap-records)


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
    path, folder = _alike(path), _alike(folder)
    return path == folder or path.startswith(folder + "/")


def _waits(folder: FolderMove) -> str:
    """Why a pick isn't listed (and a key isn't written): what's in the folder it leaves didn't all move."""
    return f"not listed until what's in {folder.old} has moved"


def _picked_before(
    reads: Reads, name: str, located: Located, moved: KeyChange | Instruction, recorded: dict[str, str]
) -> bool:
    """Whether a place's files are in your folder before you've picked it, moved there or there already: its pick listed on
    an earlier run and still to make, and its marker in your folder. Until you pick it, its files can't be read or written
    where the app will look. One that reap finds in two folders has no path: it's a problem, and stays one."""
    marker = reads.facts.places[name].marker
    return (
        isinstance(moved, Instruction) and moved.folder is not None and recorded.get(moved.label) == moved.text
        and marker is not None and located.path is not None and reads.exists(f"{moved.folder}/{marker}")
    )


def _names(dev: DeviceLike, old: str, new: str) -> list[str]:
    """What a folder holds that a move takes, by name: everything but the entry the new folder is in, when the new
    folder is inside the old one."""
    return [name for name in _listing(dev, old) if not _inside(new, f"{old}/{name}")]


def _asked(ctx: AppContext, purpose: str, folder: str, roms: dict[str, str]) -> list[tuple[str, str | None, str]]:
    """Each place of `purpose`, with a folder it's wanted in and the system that folder is for: a ROM folder that moves
    by the picker first is wanted in each system's own (`roms`), where there are any; any other place in the one folder
    you set, for no system."""
    got: list[tuple[str, str | None, str]] = []
    for name, place in ctx.facts.places.items():
        if place.purpose == purpose:
            picked = purpose == "roms" and bool(place.moved_by) and place.moved_by[0].by == "picker"
            got += [(name, *asked) for asked in (roms.items() if picked and roms else [(None, folder)])]
    return got


def _moves(
    reads: Reads, work: AppWork, recorded: dict[str, str], held: dict[str, str], pending: dict[str, str],
    move_files: bool, roms: dict[str, str], known: dict[str, str],
) -> list[KeyChange | Instruction]:
    """Each place of a purpose you set a folder for (and the data place, with a data_folder), moved there by the
    first of its movers that works: a key to write or an instruction, and what it leaves behind in `work.moves`;
    a note goes to `work.notes`. A place whose files are in your folder before you've picked it (its pick `recorded`,
    its marker there) goes in `pending`, with a note. One whose folder you set to `none` stays where it is: it is located,
    and that's all. System-files places aren't here (`reap.settings.system_files`).
    `move_files` is --move-files. `roms` holds the ROM folder of each system the app runs, which a ROM folder that
    moves by the picker is asked for one by one, each its own instruction and none leaving anything behind. `known` holds
    the ROM folders reap knows by name (`_known_rom_folders`): a ROM pick reap can see isn't made says which of them the app
    has instead, but for one you're asked to pick in it for another of its places."""
    ctx = reads.ctx
    wanted = [*([("data", ctx.data_folder)] if ctx.data_folder else []), *ctx.folders.items()]  # data: asked for first
    asked = {  # what you're asked to pick in it, for any of its places
        target for purpose, folder in wanted for name, _system, target in _asked(ctx, purpose, folder, roms)
        if any(mover.by == "picker" for mover in ctx.facts.places[name].moved_by)
    }
    got: list[KeyChange | Instruction] = []
    for purpose, folder in wanted:
        for name, rom_system, target in _asked(ctx, purpose, folder, roms):
            if rom_system is None:
                located = reads.located(name)
            else:  # where that folder is wanted: found when it's among the picked ones
                located = locate(replace(ctx, folders={**ctx.folders, purpose: target}), name)
            if located.note:
                work.notes.append(located.note)
            if rom_system is None and located.path is not None and located.how in _FOUND:
                work.found[name] = located.path
            moved = move(ctx, name, located, target)
            if rom_system is not None and isinstance(moved, Instruction):
                moved = replace(moved, label=f"{moved.label}.{rom_system}")
            if purpose == "roms" and isinstance(moved, Instruction) and moved.repeats:
                instead = holds_instead(ctx, name, known, asked)
                moved = replace(moved, has=join_and(instead) if instead else None)
            if isinstance(moved, Note):
                work.notes.append(moved.text)
            elif moved is not None:
                got.append(moved)
                if moved.folder is not None:
                    work.moving[name] = moved.folder
                if purpose != "roms" and _picked_before(reads, name, located, moved, recorded):  # ROMs never move
                    pending[name] = moved.folder
                    work.notes.append(f"{work.key}: {name}'s files are in {moved.folder}; pick it in the app before"
                                      " its settings can be written")
                elif rom_system is None:  # else reap knows only some of what else was picked
                    _left(reads, work, name, located, moved, held, move_files)
    for name, place in ctx.facts.places.items():  # and each set to `none`: a folder that holds one is never moved from
        if place.purpose not in (None, "data", *SYSTEM_PURPOSES, *ctx.folders):
            reads.located(name)
    return got


def _left(
    reads: Reads, work: AppWork, name: str, located: Located, moved: KeyChange | Instruction,
    held: dict[str, str], move_files: bool,
) -> None:
    """What a key or a pick leaves behind (writing.md#moving-files-when-a-folder-changes): when the place is in a
    folder now that is there and holds anything, a FolderMove in `work.moves`. A volume's root holds more than
    the app's files, so it gets a note instead, and is never listed. A folder reap can't list is a note; with
    --move-files it is a problem, and the key or pick waits in `held`. What a ROM folder or an artwork folder (a place with no
    purpose) leaves `stays`: reap never moves either, so --move-files changes nothing for it. A ROM folder leaves nothing behind where it is, or is in, the folder of
    one of the app's own systems in the new one: the app looks for games there (ES-DE's `ROMs/snes`, once it has `ROMs`)."""
    old, new = located.path, moved.folder
    stays = {"roms": "ROMs", None: "artwork"}.get(reads.facts.places[name].purpose, "")
    if old is None or new is None or _alike(old) == _alike(new) or not reads.exists(old):
        return
    if stays == "ROMs" and any(_inside(old, f"{new}/{system.folder}") for system in (reads.facts.systems or {}).values()):
        return
    if is_volume_root(old):
        work.notes.append(
            f"{work.key}'s {name} folder, {old}, is a volume's root: reap doesn't count or move what's in it"
        )
        return
    try:
        count = len(_names(reads.dev, old, new))
    except DeviceError as exc:
        if move_files and not stays:
            work.problems.append(f"{work.key}: can't list {old}, so its {name} folder stays as it is: {exc}")
            held[new] = f"can't list {old}"
        else:
            work.notes.append(f"{work.key}: can't list {old}, so reap can't say what's left in it: {exc}")
        return
    if count:
        by = "key" if isinstance(moved, KeyChange) else "picker"
        work.moves.append(FolderMove(work.key, name, old, new, count, by, stays, is_default(reads.ctx, name, old)))


def _yours(run: DeviceRun, settings: dict[str, Setting]) -> dict[str, str]:
    """Your folders on this device, absolute, each with what it is: every `folders.*` value but `none`, the device's and
    each app's, and each app's `data_folder`."""
    storage = text(run.values["device"]["storage"])
    apps = run.values.get("apps") or {}
    got: dict[str, str] = {}
    for app in [None, *apps]:
        for name, here in effective(run.resolved, settings, app=app).items():
            if settings[name].group == "folders" and (folder := your_folder(storage, here.value)) is not None:
                got.setdefault(folder, name)
    for app, entry in apps.items():
        folder = entry.get("data_folder") if isinstance(entry, dict) else None
        if folder:
            got.setdefault(absolute(storage, text(folder)), f"{app}'s data_folder")
    return got


def _rom_roots(run: DeviceRun, settings: dict[str, Setting], apps: Apps, works: list[AppWork]) -> list[str]:
    """The ROM folders reap knows: every app's `folders.roms`, unless it's `none`, and the folder each `roms` place in this
    run is in now."""
    storage = text(run.values["device"]["storage"])
    asked = [effective(run.resolved, settings, app=app).get("folders.roms") for app in [None, *(run.values.get("apps") or {})]]
    roots = [root for each in asked if each is not None and (root := your_folder(storage, each.value)) is not None]
    for work in works:
        for place, path in work.located.items():
            if apps.stored(work.key).facts.places[place].purpose == "roms":
                roots.append(path)
    return list(dict.fromkeys(roots))


def _refusals(
    run: DeviceRun, settings: dict[str, Setting], apps: Apps, work: AppWork, works: list[AppWork]
) -> dict[FolderMove, str]:
    """Each of the app's moves from a folder that holds more than the moving place, that is in or around a ROM folder, or that
    may hold your games: any the app doesn't use by default, while its `folders.roms` is `none` and reap isn't told where they
    are (writing.md#moving-files-when-a-folder-changes). Each has the note that says why reap never moves from it. What
    `stays` is no move, so nothing refuses it."""
    got = {}
    yours, roots = _yours(run, settings), _rom_roots(run, settings, apps, works)
    names = set(apps.folders().values())
    roms = your_folder(text(run.values["device"]["storage"]), effective(run.resolved, settings, app=work.key)["folders.roms"].value)
    for folder in work.moves:
        if folder.stays:
            continue
        why = _holds(apps, folder, works, yours) or _roms_in(folder, roots, names)
        if why is None and roms is None and not folder.default:
            why = "may hold your games too, since folders.roms is none"
        if why is not None:
            got[folder] = (
                f"{work.key}'s {folder.place} folder, {folder.old}, {why}: reap doesn't count or move what's in it"
            )
    return got


def _roms_in(folder: FolderMove, roots: list[str], names: set[str]) -> str | None:
    """How the folder a place leaves has ROMs in it: it is in one of the ROM folders in `roots`, or holds one, or has
    one of `names`, the systems' folders', as a ROM folder from before `folders.roms` changed would. One that is in the
    folder it moves to, itself inside the old one, stays where it is."""
    old, new = folder.old, folder.new
    for root in roots:
        if _inside(old, root):
            return f"is in the ROM folder {root}"
        if _inside(root, old) and not (_inside(new, old) and _inside(root, new)):
            return f"holds the ROM folder {root}"
    return "has the name of a system's ROM folder" if posixpath.basename(_plain(old)) in names else None


def _holds(apps: Apps, folder: FolderMove, works: list[AppWork], yours: dict[str, str]) -> str | None:
    """What else the folder a place leaves holds, in words: one of your folders, a place of any app in this run that is
    neither the moving place, a place inside it, nor moving to the same folder, or a folder you picked in an app, whatever it
    is for (a DS BIOS set looks like any other). What is in the folder it moves to doesn't count where that is inside the old
    one, since it stays (`_names`). A pick of the old folder itself is none in an app with a place in the new folder or moving
    to it, as the moving app has: most likely it is that place's own, from before. None when it holds only the moving place."""
    stays = _inside(folder.new, folder.old)

    def other(path: str) -> bool:
        return _inside(path, folder.old) and not (stays and _inside(path, folder.new))

    def is_new(path: str | None) -> bool:
        return path is not None and _alike(path) == _alike(folder.new)

    for path, what in yours.items():
        if other(path):
            return f"also holds {what}"
    facts = apps.stored(folder.app).facts
    for work in works:
        for place, path in work.located.items():
            if not other(path) or is_new(work.moving.get(place)):
                continue
            if work.key == folder.app and (place == folder.place or within(facts, place, folder.place)):
                continue
            return f"also holds {work.key}'s {place}"
        follows = any(is_new(path) for path in [*work.moving.values(), *work.located.values()])
        for path in work.picked:
            if _alike(path) != _alike(folder.old):
                if other(path):
                    return f"also holds {path}, picked in {work.key}"
            elif not follows:
                return f"is also picked in {work.key}"
    return None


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


def _move_folders(
    run: DeviceRun, work: AppWork, moves: list[FolderMove], close: Callable[[], None], held: dict[str, str]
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
