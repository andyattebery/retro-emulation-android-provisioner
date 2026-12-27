"""What reap works out from a report, with no device call: whether the tool's folders are reap's
(docs/topics/library.md#how-the-two-tools-stay-in-step), and whether a kind fits, with what would make it (docs/topics/library.md#space)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from reap.config.paths import alike
from reap.library.report import Report, Transfer

LEAST, MOST = 3, 6  # how many systems the line for games that don't fit names


def disagreement(report: Report, kind: str, root: str, folders: Mapping[str, str]) -> tuple[str, str] | None:
    """Where the tool puts a kind and where reap has it, for the first of its folders that isn't `root` and the system's name
    in `folders`; None when all of them are. Two folders that differ only in what is above the system's are given as that."""
    for transfer in report.of(kind):
        name = folders[transfer.system]
        if alike(transfer.to) != alike(f"{root}/{name}"):
            above, _, last = transfer.to.rpartition("/")
            return (above, root) if last.casefold() == name.casefold() else (transfer.to, f"{root}/{name}")
    return None


@dataclass(frozen=True)
class Room:
    """What a kind needs of its storage, in bytes. `free` is what is left there once the kinds before it are copied."""

    storage: str
    need: int
    free: int
    keep: int

    @property
    def spare(self) -> int:
        """What is left over and above what is kept free; below 0, how much is lacking."""
        return self.free - self.keep - self.need


def room(report: Report, kind: str, taken: Mapping[str, int]) -> Room:
    """`taken` is what the kinds before this one add to each storage. A kind's folders are all in one, so on one storage."""
    transfers = report.of(kind)
    name = transfers[0].storage
    storage = report.storages[name]
    return Room(name, sum(each.send_bytes for each in transfers), storage.free - taken.get(name, 0), storage.keep_free)


def would_fit(report: Report, kind: str, storage: str, taken: Mapping[str, int]) -> bool:
    """Whether the whole of a kind would fit another storage than the one it goes to."""
    other = report.storages.get(storage)
    return other is not None and other.free - taken.get(storage, 0) - other.keep_free >= sum(each.bytes for each in report.of(kind))


def largest(report: Report, lacking: int) -> list[Transfer]:
    """The systems whose games take the most of what is still to send, until they come to the bytes `lacking`: LEAST of them at
    least, where there are as many, and MOST at most."""
    got: list[Transfer] = []
    for each in sorted((each for each in report.of("games") if each.send_bytes), key=lambda each: -each.send_bytes):
        if len(got) == MOST or len(got) >= LEAST and sum(one.send_bytes for one in got) >= lacking:
            break
        got.append(each)
    return got


def duration(seconds: float) -> str:
    """A time as a person says it: `1 h 22 min`, `3 min 1 s`, `45 s`."""
    minutes, rest = divmod(round(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours} h {minutes} min"
    return f"{minutes} min {rest} s" if minutes else f"{rest} s"


def size(count: int) -> str:
    """Bytes as a person reads them, in decimal units, as on a card's label."""
    for unit, factor in (("GB", 10**9), ("MB", 10**6), ("KB", 10**3)):
        if count >= factor * 0.99995:  # what rounds up to one of these is one
            return f"{count / factor:.1f} {unit}"
    return f"{count} B"
