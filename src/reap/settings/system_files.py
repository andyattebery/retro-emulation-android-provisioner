"""Your system files (BIOS, firmware and disk images), and how each reaches the app that needs it
(docs/topics/writing.md#system-files), for the settings step. They are in `folders.system_files`, a folder for each
system, and the app's mapping says whose each of its places takes. A place the app fixes is copied into, never over a
file already there; one it takes through Android's picker, or only from inside the app, is an instruction; and `plan`
warns when a system's games won't start for want of one."""

from __future__ import annotations

import posixpath
import shlex
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace

from reap.appdata import BiosFile, NeededFile, Place, SystemFeed, SystemFiles
from reap.device.adb import DeviceLike
from reap.errors import DeviceError
from reap.install.apply import NOT_ATTEMPTED
from reap.run import DeviceRun, Outcome
from reap.settings.files import AppWork, Copies, Reads, _lost
from reap.settings.moving import _FOUND
from reap.settings.places import SYSTEM_PURPOSES, _by, _plain, locate, picker_refuses, system_files
from reap.settings.scoped import _enabled, _runs, _system_file_folders
from reap.settings.wanted import Instruction, Note, join_and, join_or

_Files = dict[str, int]  # each file's path under a folder, with its size in bytes
_AT_ONCE = 50  # the pairs of files compared in one command, well under what a command line holds
_ONE_EACH = 3  # the most files of one of your folders, or folders of an app's, that each get a note of their own; more share one
_NAMED = 3  # the most names a note gives of what an app looks for, and a warning of your files that would do elsewhere
_Feeds = list[tuple[str, SystemFiles, str, SystemFeed]]  # each place, its block, and a system with what its files are to it


def _tree(dev: DeviceLike, folder: str) -> _Files:
    """The files in a folder and its subfolders; none when it isn't there. Hidden files, and those in a hidden folder, are
    left out."""
    if not dev.exists(folder):
        return {}
    got = {}
    for line in dev.shell(f"find {shlex.quote(folder)} -type f -exec stat -c '%s %n' {{}} +").split("\n"):
        size, _, path = line.partition(" ")
        name = path.removeprefix(f"{folder}/")
        if size.isdecimal() and name != path:
            if not any(part.startswith(".") for part in name.split("/")):
                got[name] = int(size)
    return got


def _held(dev: DeviceLike, work: AppWork, folder: str) -> _Files | None:
    """`_tree`, or None, with a note, for a folder the device won't list. A lost device is raised: what `apply` was to
    copy then fails, rather than going unsaid."""
    try:
        return _tree(dev, folder)
    except DeviceError as exc:
        if _lost(dev):
            raise
        work.notes.append(f"{work.key}: can't list {folder}, so reap can't see the system files in it: {exc}")
        return None


def _inside(name: str, folder: str) -> str | None:
    """A file's path under `folder`; None when it isn't in it. Case doesn't matter, as in Android's shared storage."""
    return name[len(folder) + 1 :] if name.casefold().startswith(f"{folder.casefold()}/") else None


def _under(files: _Files, folder: str) -> _Files:
    """The files in one subfolder, by their path under it."""
    return {inner: size for name, size in files.items() if (inner := _inside(name, folder)) is not None}


def _differ(dev: DeviceLike, pairs: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """The pairs of files on the device whose bytes differ."""
    got = []
    for start in range(0, len(pairs), _AT_ONCE):
        some = pairs[start : start + _AT_ONCE]
        command = "; ".join(f"cmp -s {shlex.quote(a)} {shlex.quote(b)} || echo {n}" for n, (a, b) in enumerate(some))
        got += [some[int(line)] for line in dev.shell(command).split()]
    return got


def _unmet(feed: SystemFeed, files: _Files) -> list[tuple[NeededFile, ...]]:
    """The groups of a system's needs that none of `files` meets."""
    return [
        group for group in feed.needs
        if not any(item.named(name) and item.fits(size) for item in group for name, size in files.items())
    ]


def _size(count: int) -> str:
    """A byte count as a person reads it, exact: `512 KiB`, `4 MiB`, `8208 bytes`."""
    for unit, size in (("MiB", 1 << 20), ("KiB", 1 << 10)):
        if count % size == 0:
            return f"{count // size} {unit}"
    return f"{count} bytes"


def _sizes(item: NeededFile) -> str:
    return " to ".join(_size(each) for each in item.range) if item.range else join_or([_size(each) for each in item.sizes])


def _what(item: NeededFile) -> str:
    """A needed file in words: its name, or `a file` where any will do, and the size the emulator takes."""
    name = item.name if item.name != "*" else "a file"
    return f"{name} of {_sizes(item)}" if item.range or item.sizes else name


def _lacks(
    system: str, feed: SystemFeed, unmet: list[tuple[NeededFile, ...]], source: str, others: list[str], deeper: _Files
) -> str:
    """The warning for needs that nothing meets in `source`, your folder for the system, nor in `others`. It ends with those of
    `deeper`, files of yours, that would meet one but for the folder they are in (`_would_do`)."""
    what = join_and([join_or([_what(item) for item in group]) for group in unmet])
    hint = f"; {feed.hint}" if feed.hint is not None else ""
    where = join_or(list(dict.fromkeys([source, *others])))
    return f"{system} may not work without {what}: none in {where}{hint}{_would_do(feed, unmet, source, deeper)}"


def _would_do(feed: SystemFeed, unmet: list[tuple[NeededFile, ...]], source: str, mine: _Files) -> str:
    """Your files that would meet a need if they weren't in a deeper folder than the app looks in, each with where it would do:
    the first few by path (`_NAMED`). Where the need's file is in a folder itself, one file stands for the whole of a folder
    of that name."""
    got: dict[tuple[str, ...], str] = {}  # by the file's path, or by that of the folder it stands for
    for name, size in sorted(mine.items()):
        parts = _in_place(name, feed.into).split("/")
        for item in [item for group in unmet for item in group]:
            too_deep = len(parts) - len(item.name.split("/"))
            end = "/".join(parts[too_deep:])
            if too_deep > 0 and item.named(end) and item.fits(size):
                got.setdefault(tuple(parts[: too_deep + 1]), f"; {source}/{name} would do as {source}/{end}")
    return "".join(list(got.values())[:_NAMED])


def _count_files(files: int) -> str:
    return f"{files} file{'' if files == 1 else 's'}"


@dataclass(frozen=True)
class _Clash:
    """A file of yours, in `source`, your folder for a system, whose place is taken: `there` is what to compare it with,
    the app's file, or the file of yours that is copied there. `first` is the file of yours that comes first for the
    place, when that isn't this one."""

    source: str
    mine: str
    there: str
    first: str | None = None


@dataclass
class _Filling:
    """A folder of the app's that reap copies into, or one of yours that you pick for it (`_picks`): what it holds, and, for
    each file reap wants in it, your file, so two systems on one core that share a file (Neo Geo's `neogeo.zip`) copy it once.
    `clashes` are the files of yours to compare with what has their place, and `coming` the files that will be in it once
    `apply` has copied them. `sought` are those of yours the app looks for, and `over` those it doesn't, for each of your
    folders. Names are looked up in lower case, since Android's shared storage takes `A.bin` and `a.bin` for one file."""

    path: str
    held: _Files
    own: bool  # in the app's own storage, where only the app makes folders
    default: bool  # where the app puts it by default, so that its first run makes it
    holds: list[NeededFile]  # the files the app looks for in it, by its stored scan; none: it doesn't say, so any may go in
    known: list[NeededFile]  # those, and what each system you've enabled needs in it
    claimed: dict[str, str] = field(default_factory=dict)
    clashes: list[_Clash] = field(default_factory=list)
    coming: _Files = field(default_factory=dict)
    sought: list[tuple[str, int]] = field(default_factory=list)
    over: list[tuple[SystemFeed, str, _Files]] = field(default_factory=list)
    folders: dict[str, bool] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.names = {name.casefold(): name for name in self.held}

    def has(self, dev: DeviceLike, folder: str) -> bool:
        """Whether it, or a folder in it, is there, asked once."""
        if folder not in self.folders:
            self.folders[folder] = dev.exists(folder)
        return self.folders[folder]


def _system_files(
    run: DeviceRun, reads: Reads | None, work: AppWork, root: str, rom_folders: Callable[[str], list[str]]
) -> list[Instruction]:
    """What the app's system-files places get, for the systems it runs, from your folder `root`: the instructions
    returned, and copies, warnings and notes in `work`. `reads` is None for an app set by hand, which has no place reap
    knows. `rom_folders` gives where a system's ROMs may be."""
    dev, key, block, root = run.device, work.key, work.mapping.system_files, _plain(root)
    if reads is not None:  # each located, needed here or not: a folder that holds one is never moved from
        places = {name: reads.located(name) for name, place in reads.facts.places.items() if place.purpose in SYSTEM_PURPOSES}
        work.found |= {name: each.path for name, each in places.items() if each.path is not None and each.how in _FOUND}
        unsaid = [each for name, each in places.items() if name not in block]
        if unsaid:  # until its mapping says whose files they take
            work.notes.append(system_files(key, unsaid).text)
    folders = _system_file_folders(run.values, key, root)
    feeds: _Feeds = [(name, files, *feed) for name, files in block.items() for feed in files.feeds(_runs(run.values, key))]
    if not block or not folders:  # it takes no files, or runs none of the enabled systems
        return []
    yours = _held(dev, work, root)
    if yours is None:
        return []
    if reads is not None:
        copied = any(files.ask is None and not _picked(reads.facts.places[name]) for name, files in block.items())
        work.notes += _untaken(key, copied, folders, root, feeds, yours)
    got: list[Instruction] = []
    filling: dict[str, _Filling | None] = {}  # by place; None for one reap can't place or list, whose note says so
    # What each system still needs is judged last: one system's file can meet another's need.
    needs: list[tuple[_Filling, str, SystemFeed, str, _Files, set[str]]] = []
    for name, files, system, feed in feeds:
        source = f"{folders[system]}/{feed.from_}" if feed.from_ is not None else folders[system]
        mine = _under(yours, source.removeprefix(f"{root}/"))
        if reads is None:
            if unmet := _unmet(feed, mine):
                work.warnings.append(_lacks(system, feed, unmet, source, [], mine))
        elif files.ask is not None:
            got += _asked(dev, reads, work, name, files.ask, system, feed, source, mine)
        elif _picked(reads.facts.places[name]):
            inner = [f"{folders[system]}/{each.from_}" for _, _, other, each in feeds if other == system and each.from_ is not None]
            got += _picks(reads, work, name, files.also, system, feed, source, mine, [folders[system], *inner])
        else:
            if name not in filling:
                filling[name] = _filling(dev, reads, work, name, [each for other, _, _, each in feeds if other == name])
            folder = filling[name]
            if folder is not None:
                mine = _beside_games(dev, work, system, feed, source, mine, rom_folders(system))
                needs.append((folder, system, feed, source, mine, _copied(dev, work, folder, system, feed, source, mine)))
    picked = [grant for grant in reads.ctx.grants if reads.exists(grant)] if needs else []
    for folder, system, feed, source, mine, supplied in needs:
        _still_needs(dev, work, folder, system, feed, source, mine, supplied, rom_folders(system), picked)
    work.loose = root, _in_no_folder(run.values["systems"], root, yours, filling.values())
    for each in [each for each in filling.values() if each is not None]:
        for feed, source, over in each.over:
            work.notes += _passed_over(key, each, feed, source, over, "copied")
        differ = set(_differ(dev, [(clash.mine, clash.there) for clash in each.clashes]))
        work.notes += _taken(key, each.path, [clash for clash in each.clashes if (clash.mine, clash.there) in differ])
    return got


def _in_no_folder(systems: Iterable[str], root: str, yours: _Files, filling: Iterable[_Filling | None]) -> _Files:
    """Your files, in `root`, that are in no system's folder, enabled or not: at its top, or in a folder of another name. One that
    is where a file of yours is copied, by an app that keeps its own in `root`, is that copy, or in its way."""
    ids = {system.casefold() for system in systems}
    into = [folder for folder in filling if folder is not None and folder.path.casefold() == root.casefold()]
    placed = {target for folder in into for target in folder.claimed}
    return {
        name: size for name, size in yours.items()
        if ("/" not in name or name.split("/")[0].casefold() not in ids) and name.casefold() not in placed
    }


def _loose_notes(run: DeviceRun, works: list[AppWork], folders: Iterable[str]) -> list[str]:
    """The note on your files in no system's folder, which reap never looks at: one for each folder you keep them in, not one
    for each app. A file isn't counted where any app of the run knows it for its own (`AppWork.loose`), nor one in a folder
    inside yours that is a place of an app's, or another of your `folders`."""
    loose: dict[str, _Files] = {}
    for root, files in [work.loose for work in works if work.loose is not None]:
        loose[root] = {name: size for name, size in files.items() if name in loose.get(root, files)}
    others = [_plain(path) for path in [*folders, *(path for work in works for path in work.located.values())]]
    got = []
    for root, files in loose.items():
        if left := len(_less(root, files, others)):
            such = f"{root}/{_enabled(run.values)[0][0]}"
            got.append(f"{_count_files(left)} in {root} {'is' if left == 1 else 'are'} in no system's folder: reap looks in one for"
                       f" each system, named by its id, such as {such}")
    return got


def _untaken(app: str, copied: bool, folders: dict[str, str], root: str, feeds: _Feeds, yours: _Files) -> list[str]:
    """The notes on files of yours that no place of the app takes: those in your folder for a system it runs, `folders`, but in
    none of the subfolders it takes that system's from (a feed's `from`; one without takes the whole folder). `copied`: reap
    copies files to the app, rather than the app taking them from a folder you pick, or asking for them itself."""
    got = []
    for system, folder in folders.items():
        parts = list(dict.fromkeys(feed.from_ for _name, _files, each, feed in feeds if each == system))
        if None in parts:
            continue
        mine = _under(yours, folder.removeprefix(f"{root}/"))
        if left := sum(all(_inside(name, part) is None for part in parts) for name in mine):
            what = f"only what is in {join_and(parts)} there" if parts else f"none for {system}"
            got.append(f"{app}: {_count_files(left)} in {folder} not {'copied' if copied else 'used'}: {app} takes {what}")
    return got


def _taken(app: str, place: str, clashes: list[_Clash]) -> list[str]:
    """The notes on files of yours that aren't copied since another file has their place: the app's own, or another of
    yours that comes first. One for each file, or one for them all where one of your folders has many (`_ONE_EACH`)."""
    got = []
    for source in dict.fromkeys(clash.source for clash in clashes):
        here = [clash for clash in clashes if clash.source == source]
        theirs, later = [c for c in here if c.first is None], [c for c in here if c.first is not None]
        if len(theirs) > _ONE_EACH:
            got.append(f"{app}: {len(theirs)} files in {source} aren't the same as those in {place}, {theirs[0].there} for one;"
                       " reap leaves them. Delete those to have yours copied")
        else:
            got += [f"{app}: {c.there} isn't the same file as {c.mine}; reap leaves it. Delete it to have yours copied" for c in theirs]
        if len(later) > _ONE_EACH:
            got.append(f"{app}: {len(later)} files in {source} aren't copied: {later[0].first} and others go to the same places,"
                       " and come first")
        else:
            got += [f"{app}: {c.mine} isn't copied: {c.first} goes to the same place, and comes first" for c in later]
    return got


def _picked(place: Place) -> bool:
    """Whether the place has no folder until you pick one in Android's picker."""
    return all(alternative.base == "none" for alternative in place.at) and any(m.by == "picker" for m in place.moved_by)


def _inner(source: str, folders: list[str]) -> list[str]:
    """Those of `folders` that are inside `source`."""
    return [folder for folder in folders if _inside(folder, source) is not None]


def _less(source: str, mine: _Files, others: list[str]) -> _Files:
    """Your files in `source` less those in a folder inside it that is one of `others`, such as those the system's other entries
    take (`dsi`), and any you picked."""
    inner = _inner(source, others)
    return {name: size for name, size in mine.items() if all(_inside(f"{source}/{name}", other) is None for other in inner)}


def _other_sets(source: str, folders: list[str]) -> str:
    """How what is said of the set in `source` ends where another of `folders`, those the system's entries take, is inside it."""
    inner = _inner(source, folders)
    goes = "set goes" if len(inner) == 1 else "sets go"
    return f"; the other {goes} in {join_and(inner)}" if inner else ""


def _picks(
    reads: Reads, work: AppWork, name: str, also: str | None, system: str, feed: SystemFeed, source: str, mine: _Files,
    folders: list[str],
) -> list[Instruction]:
    """A place you pick in Android's picker: your folder for the system, `source`, once it holds every file the app looks for
    there (the place's `holds`), since the app takes no part of a set. Where some are there and not all as they must be, or
    yours is picked already, a warning says what's wrong, and notes say which of your files aren't used; both name the folder
    in yours that the system's other set goes in (`_other_sets`). One the picker refuses is a note and no more. Nothing is said
    where reap can see one of your own picked, by the place's marker, nor of the files in a folder inside yours that you picked.
    `folders` are your folder for the system and those in it that its entries take: another's is none of your own, and what
    it holds is not counted here."""
    place, others = reads.facts.places[name], {folder.casefold() for folder in folders} - {source.casefold()}
    grants = [grant for grant in map(_plain, reads.ctx.grants) if grant.casefold() not in others and reads.exists(grant)]
    picked = source.casefold() in {grant.casefold() for grant in grants}
    if not picked and place.marker is not None and any(reads.exists(f"{grant}/{place.marker}") for grant in grants):
        return []
    ctx = replace(reads.ctx, folders={**reads.ctx.folders, place.purpose: source}, grants=grants)
    located = locate(ctx, name)  # its marker in your folder says only that you supplied it
    mine = _less(source, mine, [*folders, *grants])
    mover = next(mover for mover in place.moved_by if mover.by == "picker")
    pick = _by(ctx, name, place, mover, located, source, f"folders.system_files.{system}.{name}")
    if isinstance(pick, Note) and mine and not picked:  # refused; a grant on yours says it isn't
        work.notes.append(pick.text)
        return []
    looked_for, elsewhere = _looked_for(reads, name), _other_sets(source, folders)
    folder = _Filling(source, mine, _own(source), False, looked_for, looked_for)
    top = {file: size for file, size in _sought(folder, feed, source, mine).items() if "/" not in file}
    for *_, over in folder.over:
        work.notes += _passed_over(work.key, folder, feed, source, over, "used", elsewhere)
    if looked_for:
        wrong = [what for file in place.holds or () if (what := _wrong(_either(file), top)) is not None]
    else:  # its stored scan doesn't say what it looks for, so any file will do
        wrong = [] if any(top.values()) else [f"{file} is empty" for file in sorted(top)]
        if mine and not top:
            work.notes.append(f"{work.key}: {_count_files(len(mine))} in {source} not used: {work.key} looks for files at its top"
                              f"{elsewhere}")
    if wrong and (top or picked):
        state = "is picked, but" if picked else "isn't complete:"
        work.warnings.append(f"{source} {state} {join_and(wrong)}{elsewhere}")
        return []
    if picked or not top:
        return []
    return [replace(pick, text=f"{pick.text}{f' ({also})' if also is not None else ''}")]


def _wrong(items: list[NeededFile], top: _Files) -> str | None:
    """What's wrong with your files for one the app looks for in a folder you pick, by any of its names, `items`; None when one
    is as it must be. The app looks in that folder by exact name, unlike a path on Android's shared storage."""
    here = [item for item in items if item.name in top]
    if any(item.fits(top[item.name]) for item in here):
        return None
    if here:
        item, size = here[0], top[here[0].name]
        return f"{item.name} is {_size(size)}, not {_sizes(item)}" if size else f"{item.name} is empty"
    for item in items:
        if other := next((file for file in sorted(top) if file.casefold() == item.name.casefold()), None):
            return f"{other} isn't named {item.name}"
    return f"{items[0].name} isn't there"


def _looked_for(reads: Reads, name: str) -> list[NeededFile]:
    """The files the app looks for in a place, by its stored scan's `holds`."""
    return [item for file in reads.facts.places[name].holds or () for item in _either(file)]


def _either(file: BiosFile) -> list[NeededFile]:
    """A file in `holds` by each name that will do: a `.zip` stands for the `.7z` of that name too."""
    names = [file.name, *([f"{file.name[:-4]}.7z"] if file.name.casefold().endswith(".zip") else [])]
    return [NeededFile(each, file.sizes or ()) for each in names]


def _own(path: str) -> bool:
    """Whether a folder is in an app's own storage. adb can put a file there that the app reads, but the app may not be
    able to write in a folder adb made, and an app can keep its saves in the same one (Flycast's `data`). On any volume,
    by any name for it: RetroArch's key can name a card's, or one under `/sdcard`."""
    return "/android/data/" in f"{path}/".casefold()


def _unread(reads: Reads, file: str) -> bool:
    """Whether a settings file is there and reap can't read it, which `plan` lists as a problem."""
    path = reads.located(file).path
    return path is not None and reads.document(file) is None and reads.exists(path)


def _by_default(reads: Reads, name: str) -> bool:
    """Whether a place is where the app puts it by itself: at its default, and so is any place it's inside."""
    places = reads.facts.places
    inside = {alternative.base for alternative in places[name].at if alternative.base in places}
    return reads.located(name).how == "at" and all(_by_default(reads, each) for each in inside)


def _filling(dev: DeviceLike, reads: Reads, work: AppWork, name: str, feeds: list[SystemFeed]) -> _Filling | None:
    """The app's folder for a place, and what the enabled systems it's for look for in it; None, with a note, when reap
    can't tell where it is (the file whose key names it can't be read, say) or can't list it."""
    located, movers = reads.located(name), reads.facts.places[name].moved_by
    if located.note is not None:
        work.notes.append(located.note)
    if located.path is None or any(mover.by == "key" and _unread(reads, mover.file) for mover in movers):
        work.notes.append(f"{work.key}: reap can't tell where its {name} folder is, so no system files are copied to it")
        return None
    path = _plain(located.path)
    held = _held(dev, work, path)
    if held is None:
        return None
    holds, needed = _looked_for(reads, name), [item for feed in feeds for group in feed.needs for item in group]
    return _Filling(path, held, _own(path), _by_default(reads, name), holds, [*holds, *needed])


def _beside_games(
    dev: DeviceLike, work: AppWork, system: str, feed: SystemFeed, source: str, mine: _Files, roms: list[str]
) -> _Files:
    """Your files less those the core looks for only beside its games (`only_beside_rom`), at the top of your folder or of
    one in it named as the feed's `into`, with a note while any of those isn't in one of the system's ROM folders, `roms`."""
    only = [NeededFile(name) for name in feed.only_beside_rom or ()]
    plain = {name: _in_place(name, feed.into) for name in mine}
    beside = [name for name, size in mine.items() if any(item.named(plain[name]) and item.fits(size) for item in only)]
    if missing := sum(not any(dev.exists(f"{rom}/{plain[name]}") for rom in roms) for name in beside):
        them = "it" if missing == 1 else "them"
        work.notes.append(f"{work.key}: {_count_files(missing)} in {source} not copied: {system} looks for {them} only beside its"
                          f" games; put {them} in {roms[0]}")
    return {name: size for name, size in mine.items() if name not in beside}


def _in_place(name: str, into: str | None) -> str:
    """A file of yours by its path in the feed's `into`, where it has one: yours may be laid out with that folder in it."""
    return (_inside(name, into) if into is not None else None) or name


def _as_written(name: str, items: list[NeededFile]) -> str:
    """A file's name as the app writes it, where it's one of `items` in another case."""
    return next((item.name for item in items if item.name.casefold() == name.casefold()), name)


def _looks_for(folder: _Filling, feed: SystemFeed, name: str) -> bool:
    """Whether the app looks for a file of this name in the place: one its stored scan lists, which is no pattern, or one a need
    of the feed's names."""
    listed = any(item.name.casefold() == name.casefold() for item in folder.holds)
    return listed or any(item.named(name) for group in feed.needs for item in group)


def _sought(folder: _Filling, feed: SystemFeed, source: str, mine: _Files) -> _Files:
    """Your files less those the app doesn't look for in the place, where its stored scan says what it does (`holds`; a need of
    the feed's counts too). The app may keep files of its own there, so these are compared with nothing; `_passed_over` says
    them once every system's files are known."""
    if not folder.holds:
        return mine
    found = {name: size for name, size in mine.items() if _looks_for(folder, feed, _in_place(name, feed.into))}
    folder.sought += [(_in_place(name, feed.into), size) for name, size in found.items()]
    folder.over.append((feed, source, {name: size for name, size in sorted(mine.items()) if name not in found}))
    return found


def _passed_over(
    app: str, folder: _Filling, feed: SystemFeed, source: str, over: _Files, done: str, elsewhere: str = ""
) -> list[str]:
    """The notes on your files the app doesn't look for, which aren't `done`: `copied`, or `used` in a folder you pick. One counts
    them, and ends with `elsewhere` (`_other_sets`). A good one with a name it looks for, but in a deeper folder of yours, is
    said by itself, or in one note for them all where there are many (`_ONE_EACH`), unless another good one of that name is at
    the top of your folder for a system, or in the app's."""

    def fits(name: str, size: int) -> bool:
        return any(item.fits(size) for item in folder.known if item.name.casefold() == name.casefold() or item.named(name))

    good = {name.casefold() for name, size in [*folder.held.items(), *folder.sought] if fits(name, size)}
    lasts = {name: posixpath.basename(name) for name, size in over.items() if fits(posixpath.basename(name), size)}
    deeper = {name: last for name, last in lasts.items() if last.casefold() not in good and _looks_for(folder, feed, last)}
    looks = [*folder.holds, *(item for group in feed.needs for item in group)]
    if len(deeper) > _ONE_EACH:
        notes = [f"{app}: {_count_files(len(deeper))} in {source} not {done}: {app} looks for them only at the top of that folder,"
                 f" {source}/{next(iter(deeper))} for one; move them there"]
    else:
        notes = [f"{app}: {source}/{name} not {done}: {app} looks for {_as_written(last, looks)} only at the top of {source}; move"
                 " it there" for name, last in deeper.items()]
    if rest := len(over) - len(deeper):
        names = list(dict.fromkeys(item.name for item in looks))
        few, them = len(names) <= _NAMED, "it" if rest == 1 else "them"
        what = f"looks only for {join_and(names)}" if few else f"doesn't look for {them}"
        notes.append(f"{app}: {_count_files(rest)} in {source} not {done}: {app} {what} there{elsewhere}")
    return notes


def _copied(
    dev: DeviceLike, work: AppWork, folder: _Filling, system: str, feed: SystemFeed, source: str, mine: _Files
) -> set[str]:
    """A place reap copies into (writing.md#system-files): each of your files it doesn't hold goes in `work.copies`,
    under the feed's `into` where it has one, which a file already under a folder of that name isn't put in twice. One the app
    doesn't look for isn't copied, where reap knows what it does (`_sought`). Nor is an empty file, or one of a size that no
    enabled system takes, since it would then keep a good one out, or one that would need a folder made in the app's own
    storage. Returns the names of what you supplied, as the emulator looks for them."""
    place, into = folder.path, feed.into
    if place.casefold() == source.casefold():  # the app looks in your folder itself
        if into is not None and mine and not _under(mine, into) and (not feed.needs or _unmet(feed, mine)):
            work.notes.append(f"{work.key}: {system}'s core looks in {place}/{into}, inside your own folder; move its files there")
        return set()
    if _inside(place, source) is not None:  # the app's folder is in yours: what it holds isn't yours to copy again
        mine = {name: size for name, size in mine.items() if _inside(f"{source}/{name}", place) is None}
    mine = _sought(folder, feed, source, mine)
    supplied: set[str] = set()
    files: list[tuple[str, str, int]] = []
    left: dict[str, int] = {}  # how many files would need each folder made in the app's own storage
    for name, size in sorted(mine.items()):
        plain = _as_written(_in_place(name, into), folder.known)
        supplied.add(plain)
        if not size:
            work.warnings.append(f"{source}/{name} is empty: not copied")
            continue
        wants = [item for item in folder.known if item.name == plain]
        if wants and not any(item.fits(size) for item in wants):
            right = join_or(list(dict.fromkeys(_sizes(item) for item in wants)))
            work.warnings.append(f"{source}/{name} is {_size(size)}, not {right}: not copied")
            continue
        target = f"{into}/{plain}" if into is not None else plain
        parent = posixpath.dirname(f"{place}/{target}")
        if folder.own and parent != place and not folder.has(dev, parent):
            left[parent] = left.get(parent, 0) + 1
            continue
        yours = f"{source}/{name}"
        first = folder.claimed.setdefault(target.casefold(), yours)
        theirs = folder.names.get(target.casefold())
        if theirs is None and first == yours:
            files.append((name, plain, size))
            folder.coming[target] = size
        else:
            there = f"{place}/{theirs}" if theirs is not None else first
            folder.clashes.append(_Clash(source, yours, there, first if first != yours else None))
    alone = f"and only {work.key} makes folders in its own storage"
    if len(left) > _ONE_EACH:
        work.notes.append(f"{work.key}: {_count_files(sum(left.values()))} in {source} not copied: they go in {len(left)} folders that"
                          f" aren't there, {next(iter(left))} for one, {alone}")
    else:
        for parent, count in left.items():
            goes = "it goes" if count == 1 else "they go"
            work.notes.append(f"{work.key}: {_count_files(count)} in {source} not copied: {goes} in {parent}, which isn't there,"
                              f" {alone}")
    if files:
        waits, first = folder.own and not folder.has(dev, place), work.mapping.first_run
        to_make = waits and folder.default and first is not None and first.asks == "nothing"
        work.copies.append(Copies(system, source, place if into is None else f"{place}/{into}", tuple(files), to_make))
        if to_make:
            work.first_run = "launch"
        elif waits:
            work.notes.append(f"{work.key}: its system files are copied once it has made {place}; open {work.key} once and leave it,"
                              " then run again")
    return supplied


def _still_needs(
    dev: DeviceLike, work: AppWork, folder: _Filling, system: str, feed: SystemFeed, source: str, mine: _Files,
    supplied: set[str], roms: list[str], picked: list[str],
) -> None:
    """The warning for a system whose needs aren't met by what is in the place, what will be, whichever system it comes
    with, or, `beside_rom`, a file in its ROM folder or at the top of one you `picked` in the app. One that a file of yours
    would have met, had it been copied, says so. One of `mine` in a deeper folder is named, unless its own note says so already,
    which it has where the stored scan says what the app looks for (`_passed_over`)."""
    files = {**folder.held, **folder.coming}
    if feed.into is not None:
        files |= _under(files, feed.into)
    unmet = _unmet(feed, files)
    looked = [f"{folder.path}/{feed.into}" if feed.into is not None else folder.path]
    if feed.beside_rom and unmet:
        beside = [*roms, *picked]
        unmet = [group for group in unmet if not any(dev.exists(f"{each}/{item.name}") for each in beside for item in group)]
        looked += [*roms, *([f"a folder you picked in {work.key}"] if picked else [])]
    kept = [group for group in unmet if any(item.named(name) for item in group for name in supplied)]
    if kept:
        what = join_and([join_or([_what(item) for item in group]) for group in kept])
        work.warnings.append(f"{system} may not work without {what}: yours in {source} isn't copied")
    if missing := [group for group in unmet if group not in kept]:
        work.warnings.append(_lacks(system, feed, missing, source, looked, {} if folder.holds else mine))


def _planned_copies(now: AppWork, planned: AppWork) -> tuple[list[Copies], list[str], list[Outcome]]:
    """The copies worked out in `apply`, kept to the files the plan listed; what else there is now, in words; and an
    outcome for each system whose listed files aren't all to be copied now (a card taken out, a folder reap can't list, a
    file that has got there since)."""

    def of(work: AppWork) -> set[tuple[str, str, str]]:
        return {(each.source, each.target, target) for each in work.copies for _name, target, _bytes in each.files}

    listed, wanted = of(planned), of(now)
    kept, more, gone = [], [], []
    for each in now.copies:
        files = tuple(file for file in each.files if (each.source, each.target, file[1]) in listed)
        more += [f"copying {each.source}/{file[0]}" for file in each.files if file not in files]
        if files:
            kept.append(replace(each, files=files))
    for each in planned.copies:
        count = sum((each.source, each.target, target) not in wanted for _name, target, _bytes in each.files)
        if count:
            why = f"{_count_files(count)} the plan listed can't be copied now, or needn't be; run plan again"
            gone.append(Outcome(False, f"{now.key}: copying {each.source} to {each.target}: {why}"))
    return kept, more, gone


def _copy(run: DeviceRun, work: AppWork) -> tuple[list[Outcome], bool]:
    """The copies made (`apply`): each file beside its place as `<file>.reap-tmp`, which gets the name once its size is
    right, and only while nothing has it. A folder in the app's own storage that still isn't there waits for you to open
    the app, said once for all the systems whose files go there. A file the device refuses stops that system's. Returns the
    outcomes, and whether adb lost the device, when the rest aren't attempted."""
    dev, key = run.device, work.key
    outcomes: list[Outcome] = []
    made: set[str] = set()  # the folders copied into, each made once
    waits: set[str] = set()  # those only the app makes, and hasn't
    for index, copies in enumerate(work.copies):
        put = 0
        wrong: list[str] = []
        taken: list[str] = []
        refused: DeviceError | None = None
        tmp = None
        try:
            if _own(copies.target) and not dev.exists(copies.target):
                if copies.target not in waits:
                    message = f"{key}: {copies.target} isn't there yet; open {key} once and leave it, then run again"
                    outcomes.append(Outcome(True, message, pending=True))
                    waits.add(copies.target)
                continue
            for name, target, size in copies.files:
                path = f"{copies.target}/{target}"
                parent = posixpath.dirname(path)
                if parent not in made and not _own(path):
                    dev.shell(f"mkdir -p {shlex.quote(parent)}")
                    made.add(parent)
                tmp = f"{path}.reap-tmp"
                yours, copy, free = shlex.quote(f"{copies.source}/{name}"), shlex.quote(tmp), shlex.quote(path)
                came = dev.shell(f"cp {yours} {copy} && stat -c %s {copy}").strip()
                if came != str(size):
                    wrong.append(f"{target} not copied to {copies.target}: it came out as {came} bytes, not {size}")
                elif dev.shell(f"if [ ! -e {free} ]; then mv -n {copy} {free}; fi && if [ -e {copy} ]; then echo kept; fi").strip():
                    taken.append(target)  # there since reap listed the folder, or a folder of that name: never over it
                else:
                    put += 1
                    tmp = None
                    continue
                dev.shell(f"rm -f {copy}")
                tmp = None
        except DeviceError as exc:
            refused = exc
        if put and refused is None:
            outcomes.append(Outcome(True, f"{key}: copied {_count_files(put)} from {copies.source} to {copies.target}"))
        outcomes += [Outcome(False, f"{key}: {what}") for what in wrong]
        if taken:
            outcomes.append(Outcome(False, f"{key}: {join_and(taken)} not copied to {copies.target}: already there"))
        if refused is None:
            continue
        done = _count_files(put)
        outcomes.append(Outcome(False, f"{key}: copying {copies.source} to {copies.target}: {refused}; {done} copied"))
        if _lost(dev):
            rest = work.copies[index + 1 :]
            outcomes += [Outcome(False, f"{key}: copying {each.source} to {each.target}: {NOT_ATTEMPTED}") for each in rest]
            return outcomes, True
        if tmp is not None:
            try:
                dev.shell(f"rm -f {shlex.quote(tmp)}")
            except DeviceError:
                pass  # left as a .reap-tmp, which the next copy writes over
    return outcomes, False


def _asked(
    dev: DeviceLike, reads: Reads, work: AppWork, name: str, ask: str, system: str, feed: SystemFeed, source: str,
    mine: _Files,
) -> list[Instruction]:
    """A place only the app can fill: where in it to pick your folder, while the app's own doesn't meet the system's needs
    and yours has the rest. The app takes what is at the top of the folder you pick."""
    place = reads.located(name).path
    theirs = None
    if feed.needs and place is not None:
        theirs = _held(dev, work, place)
        if theirs is None:  # its note is all reap can say
            return []
    missing = _unmet(feed, theirs or {})
    if theirs is not None and not missing:
        return []
    work.warnings += [f"{source}/{name} is empty" for name, size in sorted(mine.items()) if not size]
    mine = {name: size for name, size in mine.items() if size}
    if unmet := [group for group in _unmet(feed, mine) if group in missing]:  # each folder on its own: names can repeat
        work.warnings.append(_lacks(system, feed, unmet, source, [place] if place is not None else [], mine))
        return []
    if not any("/" not in path for path in mine):
        return []
    if refused := picker_refuses(work.key, reads.facts.places[name].purpose or name, source):
        work.notes.append(refused.text)
        return []
    text = f"pick {source} {ask}"
    return [Instruction(f"folders.system_files.{system}.{name}", text, folder=source, repeats=theirs is not None)]
