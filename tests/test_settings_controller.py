from reap.appdata import data_dir, load_model
from reap.run import Outcome
from reap.settings.controller import apply_mode, plan_mode
from tests.fakes import FakeDevice

NOVA = load_model(data_dir() / "models", "rp-nova").controller
DMG = load_model(data_dir() / "models", "pocket-dmg").controller
GET = "settings get system flip_button_layout"
PUT = "settings put system flip_button_layout 1"


def switch_reads(*answers):
    """A FakeDevice whose `settings get` answers each of `answers` in turn, and whose `settings put` succeeds."""
    dev = FakeDevice()
    count = [0]

    def get(command):
        count[0] += 1
        return answers[count[0] - 1]

    dev.on(GET, get)
    dev.on(PUT, lambda c: "")
    return dev


def test_a_null_switch_counts_as_different():  # Review Focus 4
    dev = FakeDevice(); dev.on(GET, lambda c: "null\n")
    plan = plan_mode(dev, NOVA, "retro")
    assert plan.changes and plan.current == "null" and plan.line.endswith("system flip_button_layout: null -> 0")


def test_a_one_arrangement_model_has_no_switch_and_notes_a_retro_mode():
    dev = FakeDevice()
    plan = plan_mode(dev, DMG, "retro")
    assert plan.switch is None and not plan.changes and "has one arrangement, xbox" in plan.note and dev.commands == []
    assert plan.line is None and apply_mode(dev, plan) is None and dev.commands == []


def test_apply_mode_fails_when_the_put_did_not_take():
    dev = switch_reads("0\n", "0\n")
    plan = plan_mode(dev, NOVA, "xbox")
    assert apply_mode(dev, plan) == Outcome(False, "controller mode: system flip_button_layout is 0 after writing 1")
