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


def test_plan_mode_lists_a_change_when_the_switch_differs():
    dev = FakeDevice(); dev.on(GET, lambda c: "0\n")
    plan = plan_mode(dev, NOVA, "xbox")
    assert plan.changes and plan.line.endswith("system flip_button_layout: 0 -> 1")
    assert plan.line == "  controller mode  xbox           system flip_button_layout: 0 -> 1"
    assert (plan.current, plan.wanted, plan.note) == ("0", "1", None)


def test_plan_mode_is_quiet_when_it_matches():
    dev = FakeDevice(); dev.on(GET, lambda c: "1\n")
    plan = plan_mode(dev, NOVA, "xbox")
    assert not plan.changes and plan.line is None


def test_a_null_switch_counts_as_different():  # Review Focus 4
    dev = FakeDevice(); dev.on(GET, lambda c: "null\n")
    plan = plan_mode(dev, NOVA, "retro")
    assert plan.changes and plan.current == "null" and plan.line.endswith("system flip_button_layout: null -> 0")


def test_a_one_arrangement_model_has_no_switch_and_notes_a_retro_mode():
    dev = FakeDevice()
    plan = plan_mode(dev, DMG, "retro")
    assert plan.switch is None and not plan.changes and "has one arrangement, xbox" in plan.note and dev.commands == []
    assert plan.line is None and apply_mode(dev, plan) is None and dev.commands == []


def test_a_one_arrangement_model_in_its_arrangement_has_no_note():
    plan = plan_mode(FakeDevice(), DMG, "xbox")
    assert plan.switch is None and plan.note is None and not plan.changes


def test_no_controller_facts_is_a_note_and_no_command():
    dev = FakeDevice()
    plan = plan_mode(dev, None, "xbox")
    assert plan.note == "no controller facts for this model: the controller mode isn't set and its apps get no binds"
    assert not plan.changes and dev.commands == []


def test_apply_mode_puts_and_reads_back():
    dev = switch_reads("0\n", "1\n")
    plan = plan_mode(dev, NOVA, "xbox")
    assert apply_mode(dev, plan) == Outcome(True, "controller mode: system flip_button_layout = 1")
    assert dev.commands == [GET, PUT, GET] and dev.commands[-1] == "settings get system flip_button_layout"


def test_apply_mode_fails_when_the_put_did_not_take():
    dev = switch_reads("0\n", "0\n")
    plan = plan_mode(dev, NOVA, "xbox")
    assert apply_mode(dev, plan) == Outcome(False, "controller mode: system flip_button_layout is 0 after writing 1")


def test_apply_mode_writes_nothing_when_the_switch_matches():
    dev = switch_reads("1\n")
    assert apply_mode(dev, plan_mode(dev, NOVA, "xbox")) is None and dev.commands == [GET]
