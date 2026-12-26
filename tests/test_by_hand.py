"""`reap by-hand` and the reminders of it (docs/topics/writing.md#what-is-yours-to-do)."""

import pytest

from reap.appdata.mapping import ByHand, Mapping
from reap.pipeline import DevicePlan, render_by_hand
from tests.test_plan_apply_commands import device, run, web, workspace
from tests.test_settings_flycast import on
from tests.test_settings_step import (
    ASPECT as MODE, ROMS, STORAGE, copy_bench, enabled, fresh_ppsspp, melonds_bench, ppsspp_bench, rom_bench,
)

ASPECT = "display.aspect = original, in its settings"


@pytest.fixture
def ppsspp_by_hand(monkeypatch):
    """PPSSPP as an app whose every setting is by hand: what the settings step makes of a mapping is its own tests'."""
    by_hand = Mapping("ppsspp", None, {}, by_hand=ByHand("in its settings"))
    monkeypatch.setattr("reap.appdata.Apps.mapping", lambda self, app: by_hand if app == "ppsspp" else None)


@pytest.mark.usefixtures("ppsspp_by_hand")
def test_what_apply_listed_once_is_there_whenever_you_ask(tmp_path):
    dev, net = device(), web()
    before = run(workspace(tmp_path), ["by-hand"], dev, net)[1]
    assert "`reap apply` still has changes of its own to make" in before and f"  check  {ASPECT}" in before
    _code, applied = run(tmp_path, ["apply", "--yes"], dev, net)
    assert applied.rstrip().endswith("`reap by-hand` lists what is yours to do, at any time")
    code, plan = run(tmp_path, ["plan"], dev, net)
    assert code == 0 and "nothing to do" in plan and ASPECT not in plan
    assert "were listed before, and reap can't see whether they are done: `reap by-hand` lists them" in plan
    state = (tmp_path / "var" / "devices" / "THOR0001" / "state.json").read_bytes()
    dev.commands.clear()
    for _time in range(2):
        code, text = run(tmp_path, ["by-hand"], dev, net)
        assert code == 0 and "\nppsspp\n" in text and f"  check  {ASPECT}" in text
        assert "changes of its own" not in text and "\nobtainium\n  check  tap Continue in its Import apps dialog" in text
    assert (tmp_path / "var" / "devices" / "THOR0001" / "state.json").read_bytes() == state
    assert not [c for c in dev.commands if c.startswith(("mkdir", "settings put", "am ", "monkey", "sh "))]


@pytest.mark.usefixtures("ppsspp_by_hand")
def test_a_device_with_nothing_for_you_says_so(tmp_path):
    config = "systems: {sony_playstation_portable: {enabled: false}}\nobtainium: {import: false}\n"
    code, text = run(workspace(tmp_path, config=config), ["by-hand"], device(), web())
    assert code == 0 and "THOR0001 (AYN TestThor): nothing for you to do" in text and "check:" not in text


@pytest.mark.usefixtures("ppsspp_by_hand")
def test_an_app_that_failed_is_not_passed_over_in_silence(tmp_path):
    code, text = run(workspace(tmp_path), ["by-hand"], device(), web(ppsspp_min_sdk=40))
    assert code == 1 and "an app may be missing here: `reap plan` says what" in text


def test_a_pick_still_to_make_is_told_apart_from_what_reap_cant_check(tmp_path):
    b = melonds_bench(tmp_path)
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    asked = b.step.plan(b.run, b.earlier).asked
    assert [(each.unseen, each.told) for each in asked] == [(True, True), (False, False), (False, False), (True, True)]
    assert asked[1].text == "pick /storage/emulated/0/ROMs as melonds's roms folder"
    text = render_by_hand(DevicePlan(b.run.facts, b.run, {"settings": b.step.plan(b.run, b.earlier)}))
    marks = [line.split()[0] for line in text.splitlines() if line.startswith("  ")]
    assert marks == ["to", "to", "check", "check"]  # what is still to do comes first


def test_a_first_run_that_needs_you_is_yours_to_do(tmp_path):
    b = on(tmp_path, pads=())
    assert "open flycast once, press any button on the pad and leave it, then run reap apply" in [
        each.text for each in b.step.plan(b.run, b.earlier).asked if not each.unseen
    ]


def test_a_first_run_that_asks_for_a_folder_reap_cant_name_is_yours_to_do(tmp_path):
    b = fresh_ppsspp(tmp_path, "systems: {sony_playstation_portable: {enabled: true}}\n")
    assert "open ppsspp and pick its data folder on its first run, then run reap apply" in [
        each.text for each in b.step.plan(b.run, b.earlier).asked
    ]
    b = ppsspp_bench(tmp_path / "installed", "systems: {sony_playstation_portable: {enabled: true}}\n")  # and never opened
    assert "open ppsspp and pick its data folder, if it asks for one, then run reap apply" in [
        each.text for each in b.step.plan(b.run, b.earlier).asked
    ]


def test_a_wrong_folder_the_app_has_is_named(tmp_path):
    b = rom_bench(tmp_path, "watermelonds", enabled("nintendo_ds"), grants=["primary%3AROMs%2Fgc"])
    assert f"pick {ROMS}/nds as watermelonds's roms folder (it has ROMs/gc)" in [each.text for each in b.step.plan(b.run, b.earlier).asked]


def test_by_hand_says_when_apply_has_something_to_do_first(tmp_path):
    b = melonds_bench(tmp_path)
    assert not b.step.plan(b.run, b.earlier).waiting  # the folders to pick aren't there: apply makes them
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    b.dev.remote_dirs |= {f"{STORAGE}/ROMs", f"{STORAGE}/Save Files"}
    assert b.step.plan(b.run, b.earlier).waiting  # only the picks are left
    b.dev.switch = "0"
    assert not b.step.plan(b.run, b.earlier).waiting  # and the controller mode


@pytest.mark.usefixtures("ppsspp_by_hand")
def test_a_device_whose_planning_stopped_isnt_said_to_have_nothing_for_you(tmp_path):
    state = workspace(tmp_path) / "var" / "devices" / "THOR0001" / "state.json"
    state.parent.mkdir(parents=True)
    state.write_text("{")
    code, text = run(tmp_path, ["by-hand"], device(), web())
    assert code == 1 and "planning stopped, so this isn't everything" in text and "nothing for you to do" not in text


def test_a_setting_a_settings_copy_shows_undone_is_to_do_with_what_the_app_has(tmp_path):
    b = copy_bench(tmp_path, copy={"global": {"aspectRatio": 1}})
    for _run in range(2):  # told or not, reap can see it isn't done
        plan = b.step.plan(b.run, b.earlier)
        text = render_by_hand(DevicePlan(b.run.facts, b.run, {"settings": plan}))
        assert f"\n  to do  {MODE}4:3 (it has Auto)\n" in text
        b.step.apply(b.run, plan, b.earlier)
