"""What one device run carries, and the contract every step meets (docs/architecture.md#steps)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from reap.config.resolve import Resolved
from reap.context import Context
from reap.device.adb import DeviceLike
from reap.device.facts import DeviceFacts
from reap.pack.model import Pack
from reap.state import DeviceState


@dataclass
class DeviceRun:
    """Everything a step may read about one device in one run."""

    ctx: Context
    device: DeviceLike
    facts: DeviceFacts
    resolved: Resolved
    pack: Pack
    installed: dict[str, int]  # read for planning; during apply the pipeline re-reads it before each later step
    state: DeviceState

    @property
    def values(self) -> dict[str, Any]:
        return self.resolved.values


@dataclass(frozen=True)
class Asked:
    """One thing reap asks you to do on the device, for `reap by-hand`. `unseen` is for one reap can't check: it can't say
    whether you have done it. `told` is for one an earlier `apply` listed, which `plan` no longer lists."""

    app: str
    text: str
    unseen: bool
    told: bool = False


@dataclass
class StepPlan:
    """One step's part of `reap plan`: its own data, what to print, and whether it changes or fails anything. `asked` is
    everything the step has for you to do, what `lines` leaves out because you were told before included. `waiting` is for
    changes that are all yours to make: `apply` would change nothing on the device. `idle` is for a step with no part in this
    run: `apply` passes it over, and never names it among those that didn't run. `unchecked` is
    for a step that couldn't look at something, so nobody can say there is nothing to do."""

    name: str
    data: Any = None
    lines: list[str] = field(default_factory=list)
    changes: bool = False
    failed: bool = False
    problems: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    asked: list[Asked] = field(default_factory=list)
    waiting: bool = False
    idle: bool = False
    unchecked: bool = False


@dataclass(frozen=True)
class Outcome:
    """One line of `reap apply` output. `pending` means it waits on the user, such as a tap reap can't see. `stopped` means the
    user pressed Ctrl-C in a step that catches it: no later step runs, and no further device."""

    ok: bool
    message: str
    pending: bool = False
    stopped: bool = False


class Step(Protocol):
    name: str

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan: ...

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]: ...
