"""Your system files copied to an app (docs/topics/writing.md#system-files), in `apply`: the copies kept to those the plan
listed (`_planned_copies`), and made, each beside its place first and never over a file already there (`_copy`).
`reap.settings.system_files` works out which."""

from __future__ import annotations

import posixpath
import shlex
from dataclasses import replace

from reap.errors import DeviceError
from reap.install.apply import NOT_ATTEMPTED
from reap.run import DeviceRun, Outcome
from reap.settings.files import AppWork, Copies, _lost
from reap.settings.system_files import _count_files, _own
from reap.settings.wanted import join_and


def _planned_copies(now: AppWork, planned: AppWork) -> tuple[list[Copies], list[str], list[Outcome]]:
    """The copies worked out in `apply`, kept to the files the plan listed, each at the size it had there, so that one cut short on its way
    from your library stays out of the app; what else there is now, in words; and an
    outcome for each system whose listed files aren't all to be copied now (a card taken out, a folder reap can't list, a
    file that has got there since)."""

    def of(work: AppWork) -> set[tuple[str, str, str, int]]:
        return {(each.source, each.target, target, size) for each in work.copies for _name, target, size in each.files}

    listed, wanted = of(planned), of(now)
    known = {each[:3] for each in listed}
    kept, more, gone = [], [], []
    for each in now.copies:
        files = tuple(file for file in each.files if (each.source, each.target, file[1], file[2]) in listed)
        more += [f"copying {each.source}/{file[0]}" for file in each.files if (each.source, each.target, file[1]) not in known]
        if files:
            kept.append(replace(each, files=files))
    for each in planned.copies:
        count = sum((each.source, each.target, target, size) not in wanted for _name, target, size in each.files)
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
