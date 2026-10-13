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


@dataclass
class StepPlan:
    """One step's part of `reap plan`: its own data, what to print, and whether it changes or fails anything."""

    name: str
    data: Any = None
    lines: list[str] = field(default_factory=list)
    changes: bool = False
    failed: bool = False
    problems: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Outcome:
    """One line of `reap apply` output. `pending` means it waits on the user, such as a tap reap can't see."""

    ok: bool
    message: str
    pending: bool = False


class Step(Protocol):
    name: str

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan: ...

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]: ...
