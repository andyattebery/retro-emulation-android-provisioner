"""The library's two steps (docs/topics/library.md#the-two-steps): the system files before the settings step, the games and the
artwork last. Each asks your copy tool what a copy would do to this device, checks the answer and lists what is left.
`apply` doesn't copy yet: it lists the same copies as yours to do."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from reap.appdata import Apps
from reap.config.library import Library, library_of
from reap.config.paths import volume_of, your_folder
from reap.errors import LibraryError
from reap.library.check import Room, disagreement, room, size
from reap.library.report import MISSING, NO_PLACE, NONE_IN_LIBRARY, Refusal, Report
from reap.library.tool import ask
from reap.run import Asked, DeviceRun, Outcome, StepPlan

WORDS = {"system_files": "system files", "games": "games", "artwork": "artwork"}
ON = {"card": "the card", "internal": "internal storage"}
NOT_YET = "library: reap doesn't copy yet, so `apply` leaves these to you: run your copy tool"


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
    """One step's data. `taken` is what its copies add to each storage. `stopped` says the tool gave no report, so the other
    step doesn't ask again."""

    report: Report | None = None
    copies: list[Copying] = field(default_factory=list)
    taken: dict[str, int] = field(default_factory=dict)
    stopped: bool = False


def _count(number: int, what: str) -> str:
    return f"{number:,} {what}{'' if number == 1 else 's'}"


def _systems(run: DeviceRun) -> list[str]:
    return [system for system, spec in run.values["systems"].items() if spec.get("enabled")]


def _names(systems: list[str]) -> str:
    """Systems in a sentence: `a`, `a and b`, `a, b and c`."""
    return systems[0] if len(systems) == 1 else f"{', '.join(systems[:-1])} and {systems[-1]}"


def _unchecked(plan: StepPlan, why: str) -> None:
    """Something reap couldn't look at: a note, and a line for `reap by-hand`, since what is left to copy is still yours."""
    plan.notes.append(f"library: {why}")
    plan.asked.append(Asked("library", f"copy what is left of your library, which reap couldn't see: {why}", unseen=True))
    plan.unchecked = True


class _LibraryStep:
    name: str

    def __init__(self, apps: Apps | None = None):
        self.apps = apps if apps is not None else Apps()

    def _start(self, run: DeviceRun, *kinds: str) -> tuple[Library | None, list[str], StepPlan]:
        """The device's library, the kinds of this step it copies, and a plan with nothing in it yet."""
        library = library_of(run.values)
        wanted = [kind for kind in kinds if library is not None and kind in library.copy and _systems(run)]
        return library, wanted, StepPlan(self.name, data=LibraryPlan(), idle=True)

    def _ask(self, run: DeviceRun, plan: StepPlan, library: Library, kinds: list[str], artwork_on: str | None = None) -> Report | None:
        """The tool's report, which `plan` then has; None, with why in the plan, when it gave none or had nothing to compare."""
        print(f"asking your copy tool about the {_names([WORDS[kind] for kind in kinds])}: it lists your library and the device,"
              " which can take minutes", file=run.ctx.err, flush=True)
        try:
            got = ask(library, run.device.connection_id, kinds, _systems(run), artwork_on)
        except LibraryError as exc:
            plan.problems.append(f"library: {exc}")
            plan.data.stopped = True
            return None
        if isinstance(got, Refusal):
            if got.unreachable:
                _unchecked(plan, f"couldn't reach your library or the device ({got.message}): not checked")
            else:
                plan.problems.append(f"library: your copy tool refuses: {got.message}")
            plan.data.stopped = True
            return None
        plan.data.report = got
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
        plan.lines.append(f"  {'library':<16} {WORDS[kind]:<14} {_count(len(left), 'system')}, {amount} -> {root}"
                          f"   (fits: {size(here.spare)} spare, keeping {here.keep / 10**9:g})")
        copying = Copying(kind, len(left), here.need, root)
        plan.data.copies.append(copying)
        plan.data.taken[here.storage] = plan.data.taken.get(here.storage, 0) + here.need
        plan.asked.append(Asked("library", f"copy the {copying.text} with your copy tool: reap doesn't copy yet", unseen=False))
        plan.changes = plan.waiting = True
        plan.idle = False

    def _files_or_games(
        self, plan: StepPlan, kind: str, root: str, setting: str, folders: dict[str, str], taken: dict[str, int]
    ) -> bool:
        """System files or games: listed where the tools agree on the folder and there is room, else a problem. Whether
        nothing stands in their way."""
        report, what = plan.data.report, WORDS[kind]
        if (differ := disagreement(report, kind, root, folders)) is not None:
            theirs, ours = differ
            if ours == root:
                fix = f"your copy tool puts {what} in {theirs} and {setting} is {ours}: set {setting} to {theirs}"
            else:
                fix = f"your copy tool puts {what} in {theirs}, and reap's folder for them is {ours}"
            plan.problems.append(f"library: {fix}. No {what} are copied until they agree")
            return False
        if not any(each.send_files for each in report.of(kind)):
            return True
        here = room(report, kind, taken)
        if here.spare < 0:
            plan.problems.append(f"library: the {what} need {size(here.need)}; {ON[here.storage]} has {_free(here)}:"
                                 f" short by {size(-here.spare)}. No {what} are copied")
            return False
        self._list(plan, kind, root, here)
        return True

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        return [Outcome(True, f"library: {copying.text} not copied: reap doesn't copy yet; run your copy tool", pending=True)
                for copying in plan.data.copies]


def _free(here: Room) -> str:
    return f"{size(max(here.free, 0))} free, keeping {here.keep / 10**9:g}"


class LibraryFilesStep(_LibraryStep):
    name = "library files"

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        library, kinds, plan = self._start(run, "system_files")
        if not kinds or self._ask(run, plan, library, kinds) is None:
            return plan
        root = your_folder(run.values["device"]["storage"], run.values["settings"]["folders"]["system_files"])
        self._files_or_games(plan, "system_files", root, "settings.folders.system_files", {each: each for each in _systems(run)}, {})
        if plan.data.copies:
            plan.notes.append(NOT_YET)
        return plan


class LibraryGamesStep(_LibraryStep):
    name = "library games"

    def __init__(self, artwork: Callable[[DeviceRun, dict[str, StepPlan]], tuple[str | None, str]], apps: Apps | None = None):
        """`artwork` gives ES-DE's artwork folder from the earlier steps' plans, or None and why there is none."""
        super().__init__(apps)
        self._artwork_folder = artwork

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        library, kinds, plan = self._start(run, "games", "artwork")
        files: StepPlan = earlier["library files"]
        if files.data.stopped or not kinds:
            return plan
        artwork, why = self._artwork_folder(run, earlier) if "artwork" in kinds else (None, "")
        if "artwork" in kinds and artwork is None:
            kinds.remove("artwork")
            plan.notes.append(f"library: artwork isn't copied: {why}")
        on = None if artwork is None else "internal" if volume_of(artwork) == "primary" else "card"
        report = self._ask(run, plan, library, kinds, on) if kinds else None
        if report is None:
            return plan
        table, taken = self.apps.folders(), dict(files.data.taken)
        going = True
        if "games" in kinds:
            root = your_folder(run.values["device"]["storage"], run.values["settings"]["folders"]["roms"])
            going = self._files_or_games(plan, "games", root, "settings.folders.roms", table, taken)
        for storage, count in plan.data.taken.items():
            taken[storage] = taken.get(storage, 0) + count
        if artwork is not None:
            self._artwork(plan, artwork, table, taken, going)
        if plan.data.copies and NOT_YET not in files.notes:
            plan.notes.append(NOT_YET)
        if report.macos_files:
            plan.notes.append(f"library: {_count(report.macos_files, 'file')} macOS left on this device; your copy tool's `clean` removes them")
        return plan

    def _artwork(self, plan: StepPlan, root: str, table: dict[str, str], taken: dict[str, int], going: bool) -> None:
        """The artwork: a note where the tool can't fill ES-DE's folder, a warning where it has no room. On the games' storage
        it waits for them (`going`: nothing stands in their way)."""
        report = plan.data.report
        if (differ := disagreement(report, "artwork", root, table)) is not None:
            plan.notes.append(f"library: your copy tool puts artwork in {differ[0]} and ES-DE looks in {differ[1]}: not copied")
            return
        if not any(each.send_files for each in report.of("artwork")):
            return
        here = room(report, "artwork", taken)
        why = None
        if not going and here.storage in {each.storage for each in report.of("games")}:
            why = f"waits for the games, which aren't copied to {ON[here.storage]}"
        elif here.spare < 0:
            why = f"doesn't fit {ON[here.storage]} ({_free(here)})"
        if why is not None:
            plan.lines.append(f"  {'warning':<16} library: artwork ({size(here.need)}) {why}: not copied")
            return
        self._list(plan, "artwork", root, here)
