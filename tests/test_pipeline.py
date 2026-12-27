import io
import json
from types import SimpleNamespace

from reap import pipeline
from reap.config.builtin import load_builtin
from reap.context import Context
from reap.device.facts import read_facts
from reap.errors import DeviceError
from reap.pack.model import Pack
from reap.run import Outcome, StepPlan
from reap.workspace import Workspace
from tests.fakes import FakeDevice


class Recorder:
    """A stand-in step. `fails_in="plan"` or `"apply"` makes it raise, as a step does when adb loses the device."""

    def __init__(self, name, changes=False, pending=False, problem=None, fails_in=None, stopped=False):
        self.name = name
        self._changes, self._pending, self._problem, self._fails_in, self._stopped = changes, pending, problem, fails_in, stopped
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
        return [Outcome(True, f"{self.name} done", pending=self._pending, stopped=self._stopped)]


def planned(tmp_path, monkeypatch, steps):
    monkeypatch.setattr(pipeline, "fetch_pack", lambda http, cache, version: Pack("v7.19.0", ()))
    ctx = Context(Workspace(tmp_path), None, io.StringIO(), io.StringIO())
    device = FakeDevice()
    return pipeline.plan_device(ctx, device, read_facts(device), load_builtin(), {}, steps)


def test_the_steps_in_order_with_the_library_around_the_settings(tmp_path):
    ctx = Context(Workspace(tmp_path), None, io.StringIO(), io.StringIO())
    steps = pipeline.default_steps(ctx, SimpleNamespace())
    assert [s.name for s in steps] == ["apps", "grants", "cores", "library files", "settings", "library artwork", "obtainium import", "library games"]
    steps = pipeline.default_steps(ctx, SimpleNamespace(no_library=True))
    assert [s.name for s in steps] == ["apps", "grants", "cores", "settings", "obtainium import"]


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


def test_an_apply_error_stops_the_device_and_keeps_what_was_done(tmp_path, monkeypatch):
    steps = [Recorder("first"), Recorder("second", fails_in="apply"), Recorder("third")]
    outcomes = pipeline.apply_device(planned(tmp_path, monkeypatch, steps), steps)
    assert outcomes == [
        Outcome(True, "first done"),
        Outcome(False, "second: device went away; stopped, so third did not run"),
    ]
    assert steps[2].installed_at_apply is None


def test_outcomes_are_shown_as_each_step_ends(tmp_path, monkeypatch):
    seen = []
    steps = [Recorder("first"), Recorder("second"), Recorder("third", fails_in="apply")]
    plan = planned(tmp_path, monkeypatch, steps)
    second = steps[1].apply
    steps[1].apply = lambda *given: seen.append("second starts") or second(*given)
    outcomes = pipeline.apply_device(plan, steps, lambda done: seen.append(done))
    assert seen == [outcomes[:1], "second starts", outcomes[1:2], outcomes[2:]] and len(outcomes) == 3


def test_a_step_you_stopped_ends_the_device(tmp_path, monkeypatch):
    steps = [Recorder("first", stopped=True), Recorder("second"), Recorder("third")]
    assert pipeline.apply_device(planned(tmp_path, monkeypatch, steps), steps) == [
        Outcome(True, "first done", stopped=True), Outcome(False, "first: stopped, so second, third did not run")]
    assert steps[1].installed_at_apply is None
    [last] = [Recorder("last", stopped=True)]
    assert pipeline.apply_device(planned(tmp_path, monkeypatch, [last]), [last]) == [Outcome(True, "last done", stopped=True)]


def test_apply_goes_by_the_record_as_it_is_now(tmp_path, monkeypatch):
    """Another run can have written it since this one's plan, while the device before this one copied its library."""
    steps = [Recorder("first")]
    plan = planned(tmp_path, monkeypatch, steps)
    path = tmp_path / "var" / "devices" / "THOR0001" / "state.json"
    path.parent.mkdir(parents=True)
    path.write_text('{"cores": {"snes9x": {"build": "b"}}}', encoding="utf-8")
    pipeline.apply_device(plan, steps)
    assert json.loads(path.read_text(encoding="utf-8"))["cores"] == {"snes9x": {"build": "b"}}
    path.write_text("[]", encoding="utf-8")
    [outcome] = pipeline.apply_device(plan, steps)
    assert not outcome.ok and "record of this device can't be read" in outcome.message


def test_apply_passes_over_a_step_with_no_part_in_the_run(tmp_path, monkeypatch):
    steps = [Recorder("first", fails_in="apply"), Recorder("idle"), Recorder("last")]
    plan = planned(tmp_path, monkeypatch, steps)
    plan.steps["idle"].idle = True
    assert pipeline.apply_device(plan, steps) == [Outcome(False, "first: device went away; stopped, so last did not run")]
    steps[0]._fails_in = None
    assert pipeline.apply_device(plan, steps) == [Outcome(True, "first done"), Outcome(True, "last done")]
    assert steps[2].saw_at_apply == ["first", "idle"]  # its plan can still be read


def test_a_plan_error_leaves_the_device_alone(tmp_path, monkeypatch):
    steps = [Recorder("first", changes=True), Recorder("second", fails_in="plan"), Recorder("third")]
    plan = planned(tmp_path, monkeypatch, steps)
    assert list(plan.steps) == ["first"]
    assert plan.failed and not plan.changes
    assert pipeline.render_plan(plan).splitlines()[-1] == (
        f"  {'problem':<16} second: device went away; planning stopped, so nothing is applied to this device"
    )
