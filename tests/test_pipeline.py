import io
import json
from types import SimpleNamespace

from reap import pipeline
from reap.config.builtin import load_builtin
from reap.context import Context
from reap.device.facts import read_facts
from reap.errors import DeviceError, NetError
from reap.pack.model import Pack
from reap.run import Outcome, StepPlan
from reap.workspace import Workspace
from tests.fakes import FakeDevice


class Recorder:
    """A stand-in step. `fails_in="plan"` or `"apply"` makes it raise, as a step does when adb loses the device."""

    def __init__(self, name, changes=False, pending=False, problem=None, fails_in=None):
        self.name = name
        self._changes, self._pending, self._problem, self._fails_in = changes, pending, problem, fails_in
        self.saw = None
        self.saw_at_apply = None
        self.installed_at_apply = None

    def plan(self, run, earlier):
        self.saw = list(earlier)
        if self._fails_in == "plan":
            raise DeviceError("device went away")
        return StepPlan(self.name, lines=[f"  {self.name}"], changes=self._changes,
                        problems=[self._problem] if self._problem else [])

    def apply(self, run, plan, earlier):
        self.saw_at_apply = list(earlier)
        self.installed_at_apply = dict(run.installed)
        if self._fails_in == "apply":
            raise DeviceError("device went away")
        return [Outcome(True, f"{self.name} done", pending=self._pending)]


class Installer(Recorder):
    """Installs a package while applying, as the apps step does."""

    def apply(self, run, plan, earlier):
        run.device.packages["org.example"] = 1
        return super().apply(run, plan, earlier)


def planned(tmp_path, monkeypatch, steps):
    monkeypatch.setattr(pipeline, "fetch_pack", lambda http, cache, version: Pack("v7.19.0", ()))
    ctx = Context(Workspace(tmp_path), None, io.StringIO(), io.StringIO())
    device = FakeDevice()
    return pipeline.plan_device(ctx, device, read_facts(device), load_builtin(), {}, steps)


def test_the_step_sits_between_cores_and_the_import(tmp_path):
    ctx = Context(Workspace(tmp_path), None, io.StringIO(), io.StringIO())
    steps = pipeline.default_steps(ctx, SimpleNamespace())
    assert [s.name for s in steps] == ["apps", "grants", "cores", "settings", "obtainium import"]


def test_steps_plan_in_order_and_see_only_earlier_steps(tmp_path, monkeypatch):
    first, second = Recorder("first"), Recorder("second", changes=True)
    plan = planned(tmp_path, monkeypatch, [first, second])
    assert (first.saw, second.saw) == ([], ["first"])
    assert list(plan.steps) == ["first", "second"]
    assert plan.changes and not plan.failed


def test_render_prints_the_pack_then_each_steps_lines_then_problems(tmp_path, monkeypatch):
    plan = planned(tmp_path, monkeypatch, [Recorder("first", problem="it broke"), Recorder("second")])
    assert pipeline.render_plan(plan).splitlines() == [
        "THOR0001 (AYN TestThor): pack v7.19.0", "  first", "  second", f"  {'problem':<16} it broke",
    ]
    assert plan.failed


def test_apply_records_the_pack_and_passes_outcomes_through(tmp_path, monkeypatch):
    steps = [Recorder("first"), Recorder("second", pending=True)]
    plan = planned(tmp_path, monkeypatch, steps)
    assert pipeline.apply_device(plan, steps) == [Outcome(True, "first done"), Outcome(True, "second done", pending=True)]
    saved = json.loads((tmp_path / "var" / "devices" / "THOR0001" / "state.json").read_text(encoding="utf-8"))
    assert saved["pack"] == {"tag": "v7.19.0"}


def test_each_apply_sees_what_earlier_steps_installed(tmp_path, monkeypatch):
    steps = [Installer("first"), Recorder("second")]
    pipeline.apply_device(planned(tmp_path, monkeypatch, steps), steps)
    assert steps[0].installed_at_apply == {}
    assert steps[1].installed_at_apply == {"org.example": 1}
    assert (steps[0].saw_at_apply, steps[1].saw_at_apply) == ([], ["first"])


def test_an_apply_error_stops_the_device_and_keeps_what_was_done(tmp_path, monkeypatch):
    steps = [Recorder("first"), Recorder("second", fails_in="apply"), Recorder("third")]
    outcomes = pipeline.apply_device(planned(tmp_path, monkeypatch, steps), steps)
    assert outcomes == [
        Outcome(True, "first done"),
        Outcome(False, "second: device went away; stopped, so third did not run"),
    ]
    assert steps[2].installed_at_apply is None


def test_a_plan_error_leaves_the_device_alone(tmp_path, monkeypatch):
    steps = [Recorder("first", changes=True), Recorder("second", fails_in="plan"), Recorder("third")]
    plan = planned(tmp_path, monkeypatch, steps)
    assert list(plan.steps) == ["first"]
    assert plan.failed and not plan.changes
    assert pipeline.render_plan(plan).splitlines()[-1] == (
        f"  {'problem':<16} second: device went away; planning stopped, so nothing is applied to this device"
    )


def test_an_error_before_the_steps_leaves_the_device_alone(tmp_path, monkeypatch):
    def offline(http, cache, version):
        raise NetError("https://api.github.com/repos/RJNY/Obtainium-Emulation-Pack/releases/latest: timed out")

    monkeypatch.setattr(pipeline, "fetch_pack", offline)
    step = Recorder("first", changes=True)
    ctx = Context(Workspace(tmp_path), None, io.StringIO(), io.StringIO())
    device = FakeDevice()
    plan = pipeline.plan_device(ctx, device, read_facts(device), load_builtin(), {}, [step])
    assert step.saw is None and plan.run is None and plan.steps == {}
    assert plan.failed and not plan.changes
    assert pipeline.render_plan(plan).splitlines() == [
        "THOR0001 (AYN TestThor)",
        f"  {'problem':<16} https://api.github.com/repos/RJNY/Obtainium-Emulation-Pack/releases/latest: timed out; "
        "planning stopped, so nothing is applied to this device",
    ]
