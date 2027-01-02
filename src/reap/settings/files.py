"""An app's files on the device (docs/topics/writing.md#the-file-route), for the settings step: each read and parsed once
(`Reads`, which also answers where each place is and whether a path is there), whether a key holds its wanted value
already (`same`), and a file rewritten with only its managed keys changed, or a scoped file created (`rewrite`). A
scoped place's file is one instance per scope value, `(place, Scoped)`, wherever this module keys by place. `AppWork`,
one app's files and the rest of its work, is what the step, `scoped` and `moving` pass between them."""

from __future__ import annotations

import shlex
from collections.abc import Callable, Collection
from dataclasses import dataclass, field, replace
from pathlib import Path

from reap.appdata import Facts, Key, Mapping, find_key, same_value
from reap.device.adb import DeviceLike, MissingFile
from reap.device.staged import staged
from reap.errors import DeviceError
from reap.library.check import size
from reap.library.step import ArtworkFolder
from reap.run import Asked
from reap.settings.arriving import Arriving
from reap.settings.formats import Document, FormatError, parse
from reap.settings.places import AppContext, FolderMove, Given, Located, locate
from reap.settings.wanted import Instruction, KeyChange, Scoped


def shown_name(place: str, path: str, scoped: Scoped | None, whole: bool = False) -> str:
    """What `plan` and the outcomes call a file: its place's name, or, for a scoped place's file, the last two
    segments of its path (`Snes9x/Snes9x.cfg`, `snes/gamelist.xml`), which tell its instances apart. A file written
    `whole` that isn't scoped goes by its own name (`global.slangp`): its place's name is the stored scan's word."""
    if scoped is None:
        return path.rsplit("/", 1)[-1] if whole else place
    return "/".join(path.split("/")[-2:])


def held_secret(current: str | None) -> str:
    """All reap says, or keeps, of what an app has for a secret that isn't yours: never the value (writing.md#secrets)."""
    return "(absent)" if current is None else "(another)" if current else "(empty)"


@dataclass(frozen=True)
class OptionsFile:
    """What a core options file has beside its changes (reap.settings.options): `records`, the value to have on record for each option once
    the file is written, and which of them somebody `typed` for it; `before`, what each option to write counts as until then, its `default` where the file has no line for it;
    `read`, what each counted as when reap read the file, or the one it starts as, which this run may change first; and,
    for a file that isn't there, what it starts as: the lines of the file at `starts_as`, where that is there when it's written, else
    `start`, None where nothing else will do, since that file was there when reap read it. Such a file is made only to write one of the options it's `made_for`."""

    records: dict[str, str]
    typed: frozenset[str]
    before: dict[str, str | None]
    read: dict[str, str | None]
    default: dict[str, str | None]
    made_for: frozenset[str]
    start: bytes | None = b""
    starts_as: str | None = None

    def changed(self, name: str, held: str | None, wanted: str, started: bool = False) -> bool:
        """Whether an option's value in the file, None for no line, is neither as read nor as wanted. In a file reap has just `started` as another, it may
        also be as this run left it there."""
        now = held if held is not None else self.default[name]
        return now not in (self.read[name], wanted) and not (started and now == self.before[name])

    def without(self, names: Collection[str]) -> OptionsFile:
        """This, with none of `names` to go on record."""
        return replace(self, records={name: value for name, value in self.records.items() if name not in names})


@dataclass(frozen=True)
class Recorded:
    """The options of one core options file that are as wanted already and aren't on record so: the file's `shown` name, each one's value,
    which of them somebody `typed` for it, and whether the file is `there`."""

    shown: str
    values: dict[str, str]
    typed: frozenset[str]
    there: bool


@dataclass(frozen=True)
class KeptKeys:
    """The keys to write in a file that go by the rule for what you changed on the device (reap.settings.on_record): `before`, by key path, what each
    counts as until it is written, its default where the file has no line for it."""

    before: dict[tuple[str, ...], str | None]


@dataclass
class KeptFile:
    """What is to become of the record of a file whose keys are left once you changed them on the device, by the file's `place` and its `path`:
    `in_effect`, each key with a wanted value, with whether you typed it, None for a file reap can't read; `right`, the value of each that is as wanted and
    isn't on record so; `left`, those reap leaves; `off`, those on record that count for nothing, since the theme they are for is gone; `was`, the path the
    record is under, where the file has moved since; `gone`, the paths of records whose file isn't there any more; and `anew`, that the app has no file now,
    so that the next one at any of those paths starts with nothing on record, and not as one that moved there."""

    place: str
    path: str
    in_effect: dict[str, bool] | None = field(default_factory=dict)
    right: dict[str, str] = field(default_factory=dict)
    left: set[str] = field(default_factory=set)
    off: tuple[str, ...] = ()
    was: str | None = None
    gone: tuple[str, ...] = ()
    anew: bool = False


@dataclass
class FileWork:
    """One of an app's files with keys to change. `old` holds each changed key's value in the file now (None: absent),
    for `plan`'s lines, and `secret` the changed keys whose values never print: `old` holds `held_secret` for one; `present` is whether the file is
    there. `scoped` names which of a scoped place's files it is: one that isn't there is created. `whole` is the file's
    every byte, for a file that is written whole and never key by key (a shader preset): its changes are then what
    `plan` lists, and `was` the bytes of the file the decision to write was made on, None for one that wasn't there.
    `made_in` is the folder of an own file the app makes only as it saves (its place's `made`), so reap makes it: in that
    folder alone, which the app's first run makes. One adb made would be adb's, and the app couldn't save its other files
    there. `options` is for a core options file, and `kept` for one whose keys are left once you changed them on the device."""

    place: str
    path: str
    format: str
    changes: list[KeyChange]
    present: bool
    old: dict[tuple[str, ...], str | None] = field(default_factory=dict)
    secret: frozenset[tuple[str, ...]] = frozenset()
    scoped: Scoped | None = None
    whole: bytes | None = None
    was: bytes | None = None
    made_in: str | None = None
    options: OptionsFile | None = None
    kept: KeptKeys | None = None

    @property
    def shown(self) -> str:
        return shown_name(self.place, self.path, self.scoped, self.whole is not None)

    def lines(self, app: str) -> list[str]:
        """What `plan` prints of its changes, a line for each key."""
        got = []
        for change in self.changes:
            old = self.old.get(change.key)
            was = "(absent)" if old is None else repr(old)
            was, now = (old, "(secret)") if change.key in self.secret else (was, repr(change.value))
            why = f"   ({change.why})" if change.why is not None else ""
            shown = f"{self.shown} (new)" if self.options is not None and self.created else self.shown
            got.append(f"  {'set':<16} {app:<14} {shown:<24} {'/'.join(change.key):<30} {was} -> {now}{why}")
        return got

    @property
    def created(self) -> bool:
        """A file that isn't there and that reap makes itself: a scoped place's, one written whole, or one the app makes
        only as it saves. Any other waits for the app's first run."""
        return not self.present and (self.scoped is not None or self.whole is not None or self.made_in is not None)


@dataclass(frozen=True)
class Copies:
    """One system's files to copy into one of an app's folders (writing.md#system-files): `files` holds each file's path
    under `source`, your folder for the system, its path under `target`, and its size. `target` is the app's folder, or the
    one in it that the system's core looks in. `to_make`: it isn't there yet, and the app makes it in its first run, which
    needs no taps. `waits`: it isn't there either, and you have to open the app for it. `arriving`: how many of the files your
    library is still to bring."""

    system: str
    source: str
    target: str
    files: tuple[tuple[str, str, int], ...]
    to_make: bool = False
    waits: bool = False
    arriving: int = 0


@dataclass(frozen=True)
class ThemeCopy:
    """A theme on this computer to copy to the device (writing.md#a-theme-copied-from-your-computer): `name`, its folder's, which is `source` on the
    computer and goes into `folder`, the app's for themes. `files` holds each file's path under `source` with its size, the one that says
    it is a theme last. `waits` is what has to come before the copy, in words; None when nothing has to. `fetched` is the repository this run
    downloaded it from (writing.md#a-theme-from-the-frontends-list); None for one that was here already."""

    name: str
    source: Path
    folder: str
    files: dict[str, int]
    waits: str | None = None
    fetched: str | None = None

    @property
    def target(self) -> str:
        return f"{self.folder}/{self.name}"

    @property
    def size(self) -> str:
        return size(sum(self.files.values()))

    def lines(self, app: str) -> list[str]:
        """What `plan` prints of it."""
        count = f"{len(self.files):,} file{'' if len(self.files) == 1 else 's'}"
        waits = f"; {self.waits}" if self.waits is not None else ""
        copied = f"  {'copy theme':<16} {app:<14} {self.name} -> {self.folder}   ({self.size}, {count}{waits})"
        if self.fetched is None:
            return [copied]
        return [f"  {'fetch theme':<16} {app:<14} {self.name} from {app}'s theme list ({self.fetched}), downloaded to this computer", copied]


@dataclass
class AppWork:
    """What the step does for one app. `found` maps a place to the folder where its marker, grant or key put it
    (recorded in apply); `first_run` is `launch` (a missing file, or a missing folder that copies go to, which the app's
    first run makes with no taps), `pending` (a missing file whose first run needs you), or None. `waits` is what to do
    in an app installed this run whose first run needs you before reap can place its files: a note in `plan`, a pending
    outcome in `apply`; `setup` is what its first run asks of you. `moves` are the folders a place leaves that hold anything
    (writing.md#moving-files-when-a-folder-changes): `plan` warns about them, and `apply --move-files` moves them.
    `located` maps each place reap located to its folder or file, and `moving` each place a key or a pick moves to the
    folder it moves to: what tells a folder that holds only the moving place from one another place shares, with `picked`,
    the folders you picked in the app that reap can't tell the place of. `copies` are
    the system files to copy to the app, `warnings` what `plan` warns about them, and `loose` your folder they come from with
    the files there, and their sizes, that are in no system's folder, as far as this app can tell; None where it takes none.
    `adopt` maps a shader preset's path to its shown name and its text, for one that is the config's look already and
    isn't on record as written: `plan` lists it and `apply` records it. `unpack` is the key that holds the build whose
    bundle the app last unpacked, with the value it has once it has unpacked this build's, set where a preset waits for
    that. `build` is the app's versionCode once the apps step has run. `later` says the app's own files weren't there, so
    its per-core and per-system files follow on a later run. `raw` holds your keys of the app's own (`apps.<app>.raw`) that
    adb can write, and `asked` everything there is for you to do in the app, what you were told before included. `artwork` is a
    frontend's artwork folder (reap.settings.artwork), and `pointing` the key that moves it, which the library's games step has written. `recorded`
    maps a core options file to its options that are as wanted already and aren't on record so: `plan` lists it and `apply` records
    them. `in_effect` maps each options file's path to the options in effect for it, each with whether you typed it for that file, and `right`
    holds the paths of those that need nothing written: all is as the config wants. `arriving` holds the system files your library is
    about to bring, which count as there, and those that are late, which don't. `left` are the copies a stopped run left beside the app's files.
    `theme` is a theme on this computer to copy to the device before its keys are written. `kept` are the files whose keys are left once you changed them on
    the device, with what is to become of their record. `options_left` holds the options reap leaves in each options file, by its path: you changed
    them on the device."""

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
    setup: str | None = None
    moves: list[FolderMove] = field(default_factory=list)
    located: dict[str, str] = field(default_factory=dict)
    moving: dict[str, str] = field(default_factory=dict)
    picked: list[str] = field(default_factory=list)
    copies: list[Copies] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    loose: tuple[str, dict[str, int]] | None = None
    adopt: dict[str, tuple[str, str]] = field(default_factory=dict)
    unpack: tuple[str, tuple[str, ...], str] | None = None
    build: int | None = None
    later: bool = False
    raw: list[KeyChange] = field(default_factory=list)
    asked: list[Asked] = field(default_factory=list)
    artwork: ArtworkFolder | None = None
    pointing: FileWork | None = None
    recorded: dict[str, Recorded] = field(default_factory=dict)
    in_effect: dict[str, dict[str, bool]] = field(default_factory=dict)
    right: set[str] = field(default_factory=set)
    arriving: Arriving = field(default_factory=Arriving)
    left: list[str] = field(default_factory=list)
    theme: ThemeCopy | None = None
    kept: list[KeptFile] = field(default_factory=list)
    options_left: dict[str, set[str]] = field(default_factory=dict)


def _lost(dev: DeviceLike) -> bool:
    """After a command failed: whether adb lost the device, which then fails `true` too. When the device still answers,
    the failure was the command's own (the install step's probe, docs/topics/install.md#order-of-an-apply)."""
    try:
        dev.shell("true")
    except DeviceError:
        return True
    return False


def _listing(dev: DeviceLike, folder: str) -> list[str]:
    """What a folder holds, by name: each file and folder `ls -A1` lists, hidden ones too."""
    return [name for name in dev.shell(f"ls -A1 {shlex.quote(folder)}").splitlines() if name]


def _files_in(dev: DeviceLike, folder: str) -> dict[str, int]:
    """Each file in a folder that is there and in its subfolders, by its path under it, with its size."""
    got = {}
    for line in dev.shell(f"find {shlex.quote(folder)} -type f -exec stat -c '%s %n' {{}} +").split("\n"):
        size_, _, path = line.partition(" ")
        name = path.removeprefix(f"{folder}/")
        if size_.isdecimal() and name != path:
            got[name] = int(size_)
    return got


class Reads:
    """What one app's work asks the device, each asked once: whether a path is there, where each place is, and each
    file's Document, a scoped place's for each of its files asked for. A file that can't be read or parsed has its
    problem in `problems`, by its shown name, and no Document; a settings copy's is in `unread` instead. What is `arriving`
    counts as there. `ctx` is set once the AppContext holding `read_key` and `exists` is built."""

    def __init__(self, dev: DeviceLike, app: str, facts: Facts, arriving: Arriving | None = None):
        self.dev, self.app, self.facts = dev, app, facts
        self.arriving = arriving if arriving is not None else Arriving()
        self.ctx: AppContext | None = None
        self.problems: dict[str, str] = {}
        self.unread: dict[str, str] = {}
        self._exists: dict[str, bool] = {}
        self._located: dict[tuple, Located] = {}
        self._docs: dict[tuple[str, Scoped | None], Document | None] = {}
        self.scoped_files: dict[str, str] = {}  # each scoped place's file read so far: its path, and its place

    def exists(self, path: str) -> bool:
        if path not in self._exists:
            self._exists[path] = self.arriving.holds(path) or self.dev.exists(path)
        return self._exists[path]

    def located(self, name: str, scoped: Scoped | None = None, given: Given | None = None) -> Located:
        """Where a place is, or one file of a scoped place. `given` holds the values its conditions are judged by in
        place of the file's (places.locate): those in effect at the level the file is for."""
        key = (name, scoped, tuple(sorted(given.items())) if given else ())
        if key not in self._located:
            self._located[key] = locate(self.ctx, name, scoped=scoped, **({"given": given} if given else {}))
        return self._located[key]

    def found(self) -> dict[str, str]:
        """Each place located so far that has a path, by name; a scoped place's files aren't places of their own, and nor
        is one found only under values given for a level."""
        return {
            name: located.path for (name, scoped, given), located in self._located.items()
            if scoped is None and not given and located.path is not None
        }

    def document(self, file: str, scoped: Scoped | None = None, given: Given | None = None) -> Document | None:
        """The file parsed; None when it isn't there, or can't be read or parsed (then it has a problem). `given` is as
        for `located`: the values the file's place is found by."""
        if (file, scoped) in self._docs:
            return self._docs[(file, scoped)]
        self._docs[(file, scoped)] = None  # while it's read, a place that needs it again finds it absent
        path = self.located(file, scoped, given).path
        if path is None:
            return None
        shown = shown_name(file, path, scoped)
        try:
            self._docs[(file, scoped)] = parse(self.facts.places[file].format, self.dev.read(path))
            if scoped is not None:
                self.scoped_files[path] = file
        except MissingFile:  # not there, or there and unreadable: only the first is absent
            if self.exists(path):
                self.problems[shown] = f"{self.app}: {shown} is at {path}, but reap can't read it"
        except (DeviceError, FormatError) as exc:
            self.problems[shown] = f"{self.app}: {shown}: {exc}"
        return self._docs[(file, scoped)]

    def copy(self, file: str) -> Document | None:
        """A settings copy the app keeps of its own keys, parsed; None when it isn't there. One reap can't read or parse
        is no problem of reap's work, since reap writes nothing to it: it goes in `unread`, by its shown name, for a note."""
        doc, path = self.document(file), self.located(file).path
        if path is not None and (shown := shown_name(file, path, None)) in self.problems:
            self.unread[shown] = self.problems.pop(shown)
        return doc

    def read_key(self, file: str, key: tuple[str, ...]) -> str | None:
        doc = self.document(file)
        return doc.get(key) if doc is not None else None


def one_value(stored: Key | None, one: str | None, other: str | None) -> bool:
    """Whether what a key has at two times is one value to the app, None being no value at all."""
    return one == other or (one is not None and other is not None and same_value(stored, one, other))


def reads_as(current: str | None, stored: Key | None, unbound: str | None, below: str | None = None) -> str | None:
    """What a key's value in a file comes to: an absent key as `below`, where there is a file below, else as the stored key's default, else, for a button
    or binding key, as the mapping's unbound; None where nothing says."""
    if current is not None or below is not None or stored is None:
        return current if current is not None else below
    return unbound if stored.default is None and stored.type in ("button", "binding") else stored.default


def same(current: str | None, wanted: str, stored: Key | None, unbound: str | None, below: str | None = None) -> bool:
    """Whether a key holds the wanted value already (design decision 6), an absent one by what it reads as (`reads_as`; `below` is the file
    below's wanted value, in a scoped file that layers on another), and never where nothing says. A number is compared as one (same_value)."""
    current = reads_as(current, stored, unbound, below)
    return current is not None and same_value(stored, current, wanted)


def _first_lines(dev: DeviceLike, file: FileWork) -> bytes:
    """What a file reap makes starts as: nothing, but for a core options file (OptionsFile)."""
    if file.options is None:
        return b""
    source = file.options.starts_as
    if source is not None and dev.exists(source):
        return dev.read(source)
    if file.options.start is None:
        raise FormatError(f"{source} is gone since it was read; run plan again")
    return file.options.start


def rewrite(
    dev: DeviceLike, file: FileWork, facts: Facts, original: Path, tmp: Path, keep: Callable[[bytes], bytes],
    writing: Callable[[], None] = lambda: None,
) -> str | None:
    """The file read again and kept at `original` the first time, as `keep` gives it (reap never overwrites an original), its managed keys
    changed, or, for a file written `whole`, its every byte replaced, pushed by way of `tmp` beside the old one as `<path>.reap-tmp`,
    copied into the old one and read back, and the copy removed whether or not that worked (reap.device.staged). A file written whole is written only over the bytes
    it was decided on (`was`); another is a FormatError, and the file is left. A scoped file that wasn't there when the
    work was planned, and still isn't, starts empty, or a core options file as another (`_first_lines`), and is created,
    with no original to keep; one that appeared since (closing the app can write it) is read like any other. A key under the rule for what you
    changed on the device, or a core's option, that has another value by now than it was decided on is a FormatError, and the file is left. `writing` is
    called just before the file itself is written: from then on a failure can leave part of it. Returns
    None when the file reads back as the bytes pushed; else what differs: the first managed key that didn't read back,
    or `bytes differ` when every one did. MissingFile and FormatError fail this file; any other DeviceError is adb
    failing."""
    created = file.created and not dev.exists(file.path)
    data = _first_lines(dev, file) if created else dev.read(file.path)
    if file.whole is not None and (None if created else data) != file.was:
        # written whole only over the bytes it was decided on: a preset saved in the app since then is yours
        raise FormatError(f"{file.path} changed since it was read; run plan again")
    doc = parse(file.format, data)
    for key in [change.key for change in file.changes if file.kept is not None and change.key in file.kept.before]:
        was, stored = file.kept.before[key], find_key(facts, file.place, key)
        now = reads_as(doc.get(key), stored, None)
        if doc.get(key) != file.old[key] and not one_value(stored, now, was):  # the app saved it as it closed
            raise FormatError(f"{'/'.join(key)} changed on the device since it was read; run plan again")
    for change in file.changes if file.options is not None else []:
        (name,) = change.key
        if file.options.changed(name, doc.get(change.key), change.value, started=created):
            raise FormatError(f"{name} changed on the device since it was read; run plan again")
    if not created and not original.exists():
        original.parent.mkdir(parents=True, exist_ok=True)
        original.write_bytes(keep(data))
    if file.whole is None:
        for change in file.changes:  # a place that takes another file's keys has no stored keys of its own: no key_type
            stored = find_key(facts, file.place, change.key)
            doc.set(change.key, change.value, key_type=(stored.held_as or stored.type) if stored is not None else None)
    pushed = file.whole if file.whole is not None else doc.render()
    # Copied into the file, not moved over it: cp writes into the file that is there, which keeps the app's owner and
    # mode, where a file adb creates belongs to the shell user and the app can't write it back (devices.md, open
    # check 13). No -f: with it, cp deletes a file it can't open for writing and makes a new one, the shell user's;
    # without it, that file fails. A file read above is there; a created scoped file isn't, and cp makes it: it is the
    # shell user's, and whether the app can save over it is the device step's check. The app is closed, so it never
    # reads half a file.
    with staged(dev, pushed, file.path, tmp) as copy:
        writing()
        dev.shell(f"cp {shlex.quote(copy)} {shlex.quote(file.path)}")
        data = dev.read(file.path)
    if data == pushed:
        return None
    if file.whole is not None:
        return "bytes differ"
    back = parse(file.format, data)
    differs = next((change for change in file.changes if back.get(change.key) != change.value), None)
    return "/".join(differs.key) if differs is not None else "bytes differ"
