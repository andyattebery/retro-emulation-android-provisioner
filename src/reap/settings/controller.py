"""The controller mode (docs/topics/writing.md#the-controller-mode): `device.controller_mode` through the model's
switch, a key in one of Android's settings tables, read with `settings get` and set with `settings put`. A model with
one arrangement has no switch, and a model with no controller facts has nothing to set: both get a note."""

from __future__ import annotations

import shlex
from dataclasses import dataclass

from reap.appdata import Controller, Switch
from reap.device.adb import DeviceLike
from reap.run import Outcome
from reap.settings.wanted import arrangement_for


@dataclass(frozen=True)
class ModePlan:
    """The switch as it is (`current`, the text `settings get` printed) and as `mode` wants it, or no switch and the
    note saying why."""

    mode: str
    switch: Switch | None
    current: str | None
    wanted: str | None
    note: str | None

    @property
    def changes(self) -> bool:
        return self.switch is not None and self.current != self.wanted

    @property
    def line(self) -> str | None:
        """The plan's line for a change; None when there's nothing to change."""
        if not self.changes:
            return None
        switch = f"{self.switch.table} {self.switch.key}"
        return f"  {'controller mode':<16} {self.mode:<14} {switch}: {self.current} -> {self.wanted}"


def _get(switch: Switch) -> str:
    return f"settings get {switch.table} {shlex.quote(switch.key)}"


def plan_mode(dev: DeviceLike, controller: Controller | None, mode: str) -> ModePlan:
    """The switch read from the device. An unset key prints `null`, which never equals a value, so it's a change."""
    if controller is None or controller.switch is None:
        return ModePlan(mode, None, None, None, arrangement_for(controller, mode)[1])
    switch = controller.switch
    return ModePlan(mode, switch, dev.shell(_get(switch)).strip(), switch.values[mode], None)


def apply_mode(dev: DeviceLike, plan: ModePlan) -> Outcome | None:
    """Put the switch to the wanted value and read it back; None when nothing changes."""
    if not plan.changes:
        return None
    switch, wanted = plan.switch, plan.wanted
    dev.shell(f"settings put {switch.table} {shlex.quote(switch.key)} {shlex.quote(wanted)}")
    got = dev.shell(_get(switch)).strip()
    if got == wanted:
        return Outcome(True, f"controller mode: {switch.table} {switch.key} = {wanted}")
    return Outcome(False, f"controller mode: {switch.table} {switch.key} is {got} after writing {wanted}")
