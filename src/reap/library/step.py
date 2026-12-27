"""The library's steps (docs/topics/library.md#the-steps): the system files before the settings step, the games and the artwork
last, and between the two the one that points ES-DE at the artwork's folder. Before each copy reap asks your copy tool what it would do
to this device, checks the answer and lists what is left; `apply` then has the tool copy it. What the first step brings is the settings step's to plan from (`LibraryPlan.system_files`)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from reap.appdata import CARD, Apps
from reap.config.library import ARTWORK_FOLDER, Library, library_of
from reap.config.paths import alike, volume_of, your_folder
from reap.errors import LibraryError
from reap.library import record
from reap.library.check import Room, disagreement, duration, largest, room, size, would_fit
from reap.library.report import MISSING, NO_PLACE, NONE_IN_LIBRARY, Refusal, Report, Transfer
from reap.library.tool import ask, copy
from reap.run import Asked, DeviceRun, Outcome, StepPlan

WORDS = {"system_files": "system files", "games": "games", "artwork": "artwork"}
ON = {"card": "the card", "internal": "internal storage"}
GOES_ON = "the next apply goes on from there"
SPEED_FROM = 10**9  # bytes: a smaller copy is mostly the tool getting ready, and says nothing of how long a large one takes
SPEED_TO = 10**9  # bytes a second: no handheld's cable or card is as fast, so something else had copied most of it since the plan


@dataclass(frozen=True)
class Copying:
    """One kind's copy: how many systems have something left, how many bytes that is, and the folder it goes to."""

    kind: str
    systems: int
    bytes: int
    to: str

    @property
    def text(self) -> str:
        return f"{WORDS[self.kind]} for {_count(self.systems, 'system')} ({size(self.bytes)}) to {self.to}"


@dataclass
class LibraryPlan:
    """One step's data. `taken` is what its copies add to each storage. `stopped` says the tool gave no report or a copy is
    running, so the other step doesn't ask. `speed` is what the last games copy to this device ran at, in bytes a second.
    `system_files` is for the settings step, while any of them is left to copy: your folder for them, and every file your library has for it,
    there already or not, by its path under that folder, with its size."""

    report: Report | None = None
    copies: list[Copying] = field(default_factory=list)
    taken: dict[str, int] = field(default_factory=dict)
    stopped: bool = False
    speed: float | None = None
    system_files: tuple[str, dict[str, int]] | None = None


@dataclass(frozen=True)
class ArtworkFolder:
    """Where ES-DE looks for its artwork, or None and `why` none is to be copied. `set_by` is the line of your config that names
    the folder itself, which `library.artwork` doesn't beat. `lines` are for a folder ES-DE doesn't look in yet, which the
    `library artwork` step points it at where the artwork will be there: what `plan` says of that."""

    path: str | None
    why: str = ""
    set_by: str | None = None
    lines: tuple[str, ...] = ()


def _count(number: int, what: str) -> str:
    return f"{number:,} {what}{'' if number == 1 else 's'}"


def _systems(run: DeviceRun, library: Library, kind: str) -> list[str]:
    """The systems a kind is asked about and copied for: the enabled ones, less, for games and their artwork, those whose games
    your config leaves out."""
    enabled = [system for system, spec in run.values["systems"].items() if spec.get("enabled")]
    return enabled if kind == "system_files" else [system for system in enabled if not library.without_games(system)]


def _names(systems: list[str]) -> str:
    """Systems in a sentence: `a`, `a and b`, `a, b and c`."""
    return systems[0] if len(systems) == 1 else f"{', '.join(systems[:-1])} and {systems[-1]}"


def _folder(run: DeviceRun) -> Path:
    """Where the record and the lock of this device's copies are: beside its state.json."""
    return run.ctx.workspace.device_dir(run.facts.serial)


def _unchecked(plan: StepPlan, why: str, last: str = "") -> None:
    """Something reap couldn't look at: a note, with what the `last` report said, and a line for `reap by-hand`."""
    plan.notes.append(f"library: {why}{last}")
    plan.asked.append(Asked("library", f"run `reap apply` again once reap can see your library: {why}", unseen=True))
    plan.unchecked = True


def _last(run: DeviceRun, kinds: tuple[str, ...]) -> str:
    """What the last reports said of these kinds, as a sentence to add; "" when there was none. Its day is the oldest one's."""
    on_record = record.load(_folder(run)).kinds
    known = {kind: on_record[kind] for kind in kinds if kind in on_record}
    if not known:
        return ""
    day = min(each.asked for each in known.values()).astimezone().date()
    if left := sum(each.bytes for each in known.values()):
        return f". It last reported {size(left)} still to copy on {day}"
    return f". It last reported {'everything' if len(known) == len(kinds) else _names([f'the {WORDS[kind]}' for kind in known])} copied on {day}"


class _LibraryStep:
    name: str

    def __init__(self, apps: Apps | None = None):
        self.apps = apps if apps is not None else Apps()

    def _start(self, run: DeviceRun, *kinds: str) -> tuple[Library | None, list[str], StepPlan]:
        """The device's library, the kinds of this step it copies, and a plan with nothing in it yet. While another run copies to
        this device there is no kind to copy, and the plan says so."""
        library, plan = library_of(run.values), StepPlan(self.name, data=LibraryPlan(), idle=True)
        if library is None or not library.copy or not _systems(run, library, kinds[0]):
            return library, [], plan
        if (who := record.holder(_folder(run))) is not None:
            plan.notes.append(f"library: reap is copying to this device now ({who}): left out of this run")
            plan.unchecked = plan.data.stopped = True
            return library, [], plan
        plan.data.speed = record.load(_folder(run)).speed
        return library, [kind for kind in kinds if kind in library.copy], plan

    def _ask(self, run: DeviceRun, plan: StepPlan, library: Library, kinds: list[str], artwork_on: str | None = None) -> Report | None:
        """The tool's report, which `plan` then has; None, with why in the plan, when it gave none or had nothing to compare."""
        print(f"asking your copy tool about the {_names([WORDS[kind] for kind in kinds])}: it lists your library and the device,"
              " which can take minutes", file=run.ctx.err, flush=True)
        try:
            got = ask(library, run.device.connection_id, kinds, _systems(run, library, kinds[0]), artwork_on)
        except LibraryError as exc:
            plan.problems.append(f"library: {exc}")
            plan.data.stopped = True
            return None
        if isinstance(got, Refusal):
            if got.unreachable:
                _unchecked(plan, f"couldn't reach your library or the device ({got.message}): not checked", _last(run, library.copy))
            else:
                plan.problems.append(f"library: your copy tool refuses: {got.message}")
            plan.data.stopped = True
            return None
        plan.data.report = got
        record.save(_folder(run), {kind: sum(each.send_bytes for each in got.of(kind)) for kind in kinds if not got.missing(kind)})
        gone = [WORDS[kind] for kind in kinds if got.missing(kind)]
        if gone:
            _unchecked(plan, f"your library's machine has no folder of {' or '.join(gone)} for any of these systems: is the library's"
                             " disk mounted? Not checked")
        for kind in kinds:
            self._left_out(plan, got, kind)
        return got

    def _left_out(self, plan: StepPlan, report: Report, kind: str) -> None:
        """The notes on the systems the tool leaves out of a kind. Many systems need no system files, and some have no artwork,
        so of those only the odd cases are said."""
        what = WORDS[kind]
        if kind == "games" and (none := report.left_out(kind, *NONE_IN_LIBRARY)):
            plan.notes.append(f"library: no games in your library for {_names(none)}")
        if kind != "artwork" and (none := report.left_out(kind, *NO_PLACE)):
            plan.notes.append(f"library: your copy tool has no folder on the device for the {what} of {_names(none)}: not copied")
        if not report.missing(kind) and (none := report.left_out(kind, *MISSING)):
            plan.notes.append(f"library: the {what} of {_names(none)} aren't where your copy tool's config says: not copied")

    def _list(self, plan: StepPlan, kind: str, root: str, here: Room) -> None:
        """The line for a kind that fits, and its copy."""
        transfers = [each for each in plan.data.report.of(kind)]
        left = [each for each in transfers if each.send_files]
        whole = sum(each.bytes for each in transfers)
        amount = size(here.need) if here.need == whole else f"{size(here.need)} of {size(whole)} still to copy"
        speed = plan.data.speed if kind == "games" else None  # thousands of small pictures go at a speed of their own
        takes = f"; about {duration(here.need / speed)} at the last copy's {speed / 10**6:.1f} MB/s" if speed else ""
        plan.lines.append(f"  {'library':<16} {WORDS[kind]:<14} {_count(len(left), 'system')}, {amount} -> {root}"
                          f"   (fits: {size(here.spare)} spare, keeping {here.keep / 10**9:g}{takes})")
        plan.data.copies.append(Copying(kind, len(left), here.need, root))
        plan.data.taken[here.storage] = plan.data.taken.get(here.storage, 0) + here.need
        plan.changes = True
        plan.idle = False

    def _files_or_games(
        self, run: DeviceRun, plan: StepPlan, kind: str, root: str, setting: str, folders: dict[str, str], taken: dict[str, int]
    ) -> bool:
        """System files or games: listed where the tools agree on the folder and there is room, else a problem. Whether
        nothing stands in their way."""
        report, what = plan.data.report, WORDS[kind]
        if (differ := disagreement(report, kind, root, folders)) is not None:
            theirs, ours = differ
            yours = run.resolved.on_card.get(tuple(setting.split(".")))
            written = f" ({yours})" if yours is not None else ""
            if ours == root:
                to = _to_write(report, theirs)
                fix = f"your copy tool puts {what} in {theirs} and {setting} is {ours}{written}: set {setting} to {to}"
            else:
                fix = f"your copy tool puts {what} in {theirs}, and reap's folder for them is {ours}{written}"
            plan.problems.append(f"library: {fix}. No {what} are copied until they agree")
            return False
        if not any(each.send_files for each in report.of(kind)):
            return True
        here = room(report, kind, taken)
        if here.spare < 0:
            plan.problems.append(f"library: the {what} need {size(here.need)}; {ON[here.storage]} has {_free(here)}:"
                                 f" short by {size(-here.spare)}. No {what} are copied")
            if kind == "games":
                large = [_takes(each) for each in largest(report, -here.spare)]
                plan.problems[-1] += (f". The largest {'is' if len(large) == 1 else 'are'} {_names(large)}. systems.<system>.library.set picks"
                                      " another set, or `none` of a system's games")
                plan.notes.append("library: games on the device that are of a set you no longer copy count against the room; your copy tool's"
                                  " `leftovers` lists them")
            return False
        self._list(plan, kind, root, here)
        return True

    def _left_to(self, run: DeviceRun) -> Outcome:
        """What an `apply` says that finds another run copying, which began since the plan."""
        who = record.holder(_folder(run)) or "begun by another process"
        return Outcome(True, f"library: reap is copying to this device now ({who}): left to that copy")

    def _copy(self, run: DeviceRun, plan: StepPlan, copies: list[Copying], aside: str = "") -> list[Outcome]:
        """These of the step's copies made, a kind at a time, and what became of each. `aside` is what the line before the first one adds.
        Nothing is asked before a copy: the tool works out for itself what the device lacks, and whether there is room."""
        library, outcomes = library_of(run.values), []
        try:
            with record.hold(_folder(run)) as lock:
                if lock is None:
                    return [self._left_to(run)]
                for index, copying in enumerate(copies):
                    print(f"  the {WORDS[copying.kind]} copy starts now: {size(copying.bytes)}.{'' if index else aside} Ctrl-C stops it;"
                          f" {GOES_ON}", file=run.ctx.out, flush=True)
                    outcome, over = self._copy_one(run, plan.data.report, library, copying, lock)
                    outcomes.append(outcome)
                    if over is not None:
                        outcomes += [Outcome(False, f"library: {later.text} not copied: {over}") for later in copies[index + 1 :]]
                        break
        except LibraryError as exc:  # the lock can't be had
            outcomes.append(Outcome(False, f"library: {exc}"))
        return outcomes

    def _copy_one(self, run: DeviceRun, report: Report, library: Library, copying: Copying, lock: int) -> tuple[Outcome, str | None]:
        """One kind copied, and what a new report says of it: the tool's exit code alone doesn't say what the device has now. Also
        why no other copy can follow, or None when one can."""
        kind, what = copying.kind, WORDS[copying.kind]
        on = report.of(kind)[0].storage if kind == "artwork" else None
        try:
            ended = copy(library, run.device.connection_id, kind, _systems(run, library, kind), on, lock)
        except LibraryError as exc:
            return Outcome(False, f"library: {exc}"), "your copy tool didn't start"
        stopped = ended.stopped
        try:
            left, gone = self._left(run, report, library, kind, on, stopped)
        except KeyboardInterrupt:  # you don't want to wait for the answer: the copy itself is over
            left, gone, stopped = None, [], True
        over = "you stopped the run" if stopped else None
        how = f"you stopped the {what} copy" if ended.stopped else f"the {what} copy {{}} (exit {ended.code})"
        if left is None:
            fine = ended.code == 0 and not ended.stopped
            how = how.format("ended" if fine else "stopped")
            return Outcome(fine, f"library: {how} and reap can't ask what is left: run plan", pending=fine, stopped=stopped), (
                over or f"reap can't tell what became of the {what} copy")
        sent = copying.bytes - sum(left.values())
        speed = sent / ended.seconds if kind == "games" and sent >= SPEED_FROM and ended.seconds else None
        record.save(_folder(run), {kind: sum(left.values())}, speed if speed is not None and speed <= SPEED_TO else None)
        if not left:
            text = f"library: {what} for {_count(copying.systems, 'system')} copied in {duration(ended.seconds)}"
            return Outcome(True, text, stopped=ended.stopped), over
        still = _names(list(left)) if not ended.stopped else _count(len(left), "system")
        text = f"library: {how.format('ended')} with {size(sum(left.values()))} left for {still}: {GOES_ON}"
        if gone:
            text += f". Your library's machine no longer has the {what} of {_names(gone)}: is the library's disk mounted?"
        return Outcome(False, text, stopped=ended.stopped), over

    def _left(
        self, run: DeviceRun, before: Report, library: Library, kind: str, on: str | None, stopped: bool
    ) -> tuple[dict[str, int] | None, list[str]]:
        """What a new report has left of a kind just copied, in bytes by system, or None when there is no report to be had; and the
        systems the copy was for that it has no folder of. Those count as left: the library's disk may be gone, with its machine
        still answering."""
        print(f"asking your copy tool what is left of the {WORDS[kind]}, which can take minutes"
              + (": Ctrl-C again leaves that out" if stopped else ""), file=run.ctx.err, flush=True)
        try:
            got = ask(library, run.device.connection_id, [kind], _systems(run, library, kind), on)
        except LibraryError:
            return None, []
        if isinstance(got, Refusal):
            return None, []
        there = {each.system for each in got.of(kind)}
        gone = {each.system: each.send_bytes for each in before.of(kind) if each.send_files and each.system not in there}
        return {**{each.system: each.send_bytes for each in got.of(kind) if each.send_files}, **gone}, list(gone)


def _takes(games: Transfer) -> str:
    """A system's games in the line for those that don't fit: what is still to copy, the set, and what its other sets measure."""
    amount = size(games.send_bytes) if games.send_bytes == games.bytes else f"{size(games.send_bytes)} of {size(games.bytes)}"
    others = sorted((count, name) for name, count in games.sets.items() if name != games.set and count is not None)
    sets = "; ".join([games.set, ", ".join(f"{name} is {size(count)}" for count, name in others)]) if others else f"{games.set}, its only set"
    return f"{games.system} {amount} ({sets})"


def _to_write(report: Report, folder: str) -> str:
    """A folder of the tool's as your config would name it: with `card:` where it is on the device's SD card."""
    card = report.storages.get("card")
    on_card = card is not None and folder.startswith(f"{card.root}/")
    return CARD + folder.removeprefix(f"{card.root}/") if on_card else folder


def _free(here: Room) -> str:
    return f"{size(max(here.free, 0))} free, keeping {here.keep / 10**9:g}"


class LibraryFilesStep(_LibraryStep):
    name = "library files"

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        library, kinds, plan = self._start(run, "system_files")
        if not kinds or self._ask(run, plan, library, kinds) is None:
            return plan
        root = your_folder(run.values["device"]["storage"], run.values["settings"]["folders"]["system_files"])
        folders = {system: system for system in _systems(run, library, "system_files")}
        self._files_or_games(run, plan, "system_files", root, "settings.folders.system_files", folders, {})
        transfers = plan.data.report.of("system_files")
        if any(each.send_files for each in transfers) and disagreement(plan.data.report, "system_files", root, folders) is None:
            plan.data.system_files = root, {f"{each.system}/{name}": size for each in transfers for name, size in each.names.items()}
        return plan

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        return self._copy(run, plan, plan.data.copies)


def _something_to_do(earlier: dict[str, StepPlan]) -> bool:
    """Whether a step before this one lists something for you to do. A library reap couldn't see isn't: that waits for a later run."""
    return any(not asked.told and not (asked.app == "library" and asked.unseen) for step in earlier.values() for asked in step.asked)


class LibraryArtworkStep(_LibraryStep):
    """Points ES-DE at the folder `library.artwork` names, where the artwork is about to be copied there or is there already. Only the
    report on the games and the artwork says that, so this step asks for it and plans the last step too (`data`); it comes before the
    Obtainium import, since it closes ES-DE and nothing may cover the import's dialog."""

    name = "library artwork"

    def __init__(
        self, artwork: Callable[[DeviceRun, dict[str, StepPlan]], ArtworkFolder], apps: Apps | None = None,
        point: Callable[[DeviceRun, dict[str, StepPlan]], Outcome] | None = None,
    ):
        """`artwork` gives ES-DE's artwork folder from the earlier steps' plans, and `point`, in `apply`, has ES-DE look there."""
        super().__init__(apps)
        self._artwork_folder, self._point = artwork, point

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        lines: list[str] = []
        last = self._last_step(run, earlier, lines)
        return StepPlan(self.name, data=last, lines=lines, changes=bool(lines), idle=not lines)

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        try:
            with record.hold(_folder(run)) as lock:
                return [self._point(run, earlier) if lock is not None else self._left_to(run)]
        except LibraryError as exc:  # the lock can't be had
            return [Outcome(False, f"library: {exc}")]

    def _last_step(self, run: DeviceRun, earlier: dict[str, StepPlan], lines: list[str]) -> StepPlan:
        """The `library games` step's plan. `lines` gets what `plan` says of pointing ES-DE elsewhere, where that is to be done."""
        files: StepPlan = earlier["library files"]
        if files.data.stopped:
            return StepPlan(LibraryGamesStep.name, data=LibraryPlan(), idle=True)
        library, kinds, plan = self._start(run, "games", "artwork")
        plan.name = LibraryGamesStep.name
        if not kinds:
            return plan
        artwork = self._artwork_folder(run, earlier) if "artwork" in kinds else ArtworkFolder(None)
        if "artwork" in kinds and artwork.path is None:
            kinds.remove("artwork")
            plan.notes.append(f"library: artwork isn't copied: {artwork.why}")
        if artwork.set_by is not None and library.artwork is not None:
            plan.notes.append(f"library: library.artwork does nothing: {artwork.set_by} names ES-DE's artwork folder")
        on = None if artwork.path is None else "internal" if volume_of(artwork.path) == "primary" else "card"
        if on == "card" and files.data.report is not None and "card" not in files.data.report.storages:
            kinds.remove("artwork")  # asked about a card that isn't there, the tool would refuse the games with it
            fix = "library.artwork: internal has it copied to internal storage" if artwork.set_by is None else f"{artwork.set_by} says so"
            plan.notes.append(f"library: artwork isn't copied: ES-DE looks in {artwork.path}, and this device has no card. {fix}")
            artwork, on = ArtworkFolder(None), None
        report = self._ask(run, plan, library, kinds, on) if kinds else None
        if report is None:
            return plan
        table, taken = self.apps.folders(), dict(files.data.taken)
        going = True
        if "games" in kinds:
            root = your_folder(run.values["device"]["storage"], run.values["settings"]["folders"]["roms"])
            going = self._files_or_games(run, plan, "games", root, "settings.folders.roms", table, taken)
        for storage, count in plan.data.taken.items():
            taken[storage] = taken.get(storage, 0) + count
        if artwork.path is not None:
            left = files.data.report is not None and not files.data.copies  # system files that can't be copied keep their claim on the room
            short = {each.storage for each in files.data.report.of("system_files") if each.send_files} if left else set()
            if self._artwork(plan, artwork, table, taken, going, short):
                lines += artwork.lines
        if report.macos_files:
            plan.notes.append(f"library: {_count(report.macos_files, 'file')} macOS left on this device; your copy tool's `clean` removes them")
        return plan

    def _artwork(
        self, plan: StepPlan, folder: ArtworkFolder, table: dict[str, str], taken: dict[str, int], going: bool, short: set[str]
    ) -> bool:
        """The artwork: a note where the tool can't fill ES-DE's folder, a warning where it has no room, each with the line that
        would help. On the games' storage it waits for them (`going`: nothing stands in their way). `short` has the storages with no
        room for the system files. Whether the artwork is in the folder, or is about to be."""
        report = plan.data.report
        here = room(report, "artwork", taken) if report.of("artwork") else None
        held = set() if going else {each.storage for each in report.of("games")}  # where the games are to go, and can't
        if (differ := disagreement(report, "artwork", folder.path, table)) is not None:
            fits = here.spare >= 0 and here.storage not in held | short
            plan.notes.append(self._elsewhere(report, *differ, here.storage if fits and folder.set_by is None else None))
            return False
        if not any(each.send_files for each in report.of("artwork")):
            return any(each.files for each in report.of("artwork"))
        why, fix = None, ""
        if here.storage in held:
            why = f"waits for the games, which aren't copied to {ON[here.storage]}"
        elif here.spare < 0:
            why = f"doesn't fit {ON[here.storage]} ({_free(here)})"
            other = "internal" if here.storage == "card" else "card"
            if other not in held | short and would_fit(report, "artwork", other, taken):
                fix = f". It fits {ON[other]}: library.artwork: {other}" if folder.set_by is None else (
                    f". It fits {ON[other]}, and {folder.set_by} says where it goes")
        if why is not None:
            plan.lines.append(f"  {'warning':<16} library: artwork ({size(here.need)}) {why}: not copied{fix}")
            return False
        self._list(plan, "artwork", folder.path, here)
        return True

    def _elsewhere(self, report: Report, theirs: str, ours: str, storage: str | None) -> str:
        """The note on artwork the tool puts elsewhere than ES-DE looks: where, how much is there already, and the line that points
        ES-DE at it, for a `storage` where that would do."""
        there = sum(each.bytes - each.send_bytes for each in report.of("artwork"))
        text = f"library: artwork isn't copied: ES-DE looks in {ours}, and your copy tool puts it in {theirs}"
        text += f", where {size(there)} of it is already" if there else ""
        fixes = storage is not None and alike(theirs) == alike(f"{report.storages[storage].root}/{ARTWORK_FOLDER}")
        return text + (f". library.artwork: {storage} points ES-DE there" if fixes else "")


class LibraryGamesStep(_LibraryStep):
    name = "library games"

    def __init__(self, missed: Callable[[DeviceRun, dict[str, StepPlan]], str | None] = lambda run, earlier: None):
        """`missed` says, in `apply`, why ES-DE doesn't look in the artwork's folder yet, or None when it does."""
        super().__init__()
        self._missed = missed

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        plan: StepPlan = earlier["library artwork"].data
        if plan.data.copies and _something_to_do(earlier):
            what = _names([WORDS[copying.kind] for copying in plan.data.copies])
            plan.notes.append(f"library: `apply` copies the {what} last; what is yours to do can be done meanwhile")
        return plan

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        artwork = [copying for copying in plan.data.copies if copying.kind == "artwork"]
        why = self._missed(run, earlier) if artwork else None
        held = artwork if why is not None else []  # copied, it would be where ES-DE doesn't find it
        aside = " What is listed above is yours to do meanwhile." if _something_to_do(earlier) else ""
        return [Outcome(False, f"library: {copying.text} not copied: {why}") for copying in held] + self._copy(
            run, plan, [copying for copying in plan.data.copies if copying not in held], aside)
