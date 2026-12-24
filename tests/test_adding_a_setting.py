"""The structural check docs/topics/settings.md#adding-a-setting promises: a made-up setting, declared in test data
only and mapped for a fake app, is validated, resolved for an app, shown by `reap config show`, and planned and
written by the settings step, with no code change."""

import io
import json
import shutil
from pathlib import Path

import pytest
import yaml

from reap.apk.inspect import inspect_apk
from reap.appdata import Alternative, Build, Facts, Key, Place, Source, StoredScan, data_dir, save_stored
from reap.config.builtin import load_builtin, system_ids
from reap.config.resolve import resolve
from reap.config.settings import effective
from reap.config.show import render
from reap.config.user import load_user
from reap.context import Context
from reap.device.facts import DeviceFacts, installed_packages, read_facts
from reap.errors import ConfigError
from reap.install.plan import AppPlan
from reap.install.step import AppsPlan
from reap.install.wanted import Want
from reap.pack.model import Pack
from reap.run import DeviceRun, StepPlan
from reap.settings.step import SettingsStep
from reap.settings.wanted import app_wanted
from reap.state import DeviceState
from reap.workspace import Workspace
from tests.apkbuild import make_apk
from tests.fakes import FakeDevice

FACTS_THOR = DeviceFacts(connection_id="T1", serial="SERIAL1", manufacturer="AYN", model="TestThor", codename="thor",
                         soc_model="SM8550", abis=("arm64-v8a",), sdk=34, gles_major=3)


def data_with_a_made_up_setting(tmp_path) -> Path:
    data = tmp_path / "data"; (data / "apps").mkdir(parents=True)
    shipped = data_dir()
    for name in ("profiles.yaml", "system_sets.yaml"):
        shutil.copy(shipped / name, data / name)
    shutil.copy(shipped / "apps" / "nethersx2.yaml", data / "apps" / "nethersx2.yaml")  # every setting by hand
    settings = json.loads((shipped / "settings.json").read_text())
    settings["display.scale"] = {"type": "enum", "values": ["1", "2"]}
    (data / "settings.json").write_text(json.dumps(settings, indent=2) + "\n")
    defaults = yaml.safe_load((shipped / "defaults.yaml").read_text())
    defaults["settings"].setdefault("display", {})["scale"] = "1"
    defaults["apps"]["fakeapp"] = {"pack_id": "org.example.fakeapp", "install": False, "hold": False}
    (data / "defaults.yaml").write_text(yaml.safe_dump(defaults))
    facts = Facts(Build("org.example.fakeapp", None, 34), "1.0",
                  {"fake.ini": Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "fake.ini"),))},
                  None, (Key("fake.ini", ("Video", "Scale"), "int", default="1"),))
    save_stored(data / "apps", StoredScan("fakeapp", Source("r", "v1", "c"), facts))
    (data / "apps" / "fakeapp.yaml").write_text(
        "reviewed: {release: v1, commit: c, version: '1.0'}\n"
        "settings:\n  display.scale: {route: file, file: fake.ini, key: [Video, Scale], encoder: text, values: {'1': '1', '2': '2'}}\n")
    return data


def test_a_made_up_setting_is_validated_shown_and_resolved_without_code(tmp_path):
    data = data_with_a_made_up_setting(tmp_path)
    builtin = load_builtin(data=data)
    assert builtin.settings["display.scale"].values == ("1", "2")
    assert builtin.apps.mapping("fakeapp").uses() == {("fake.ini", ("Video", "Scale"))}
    config = tmp_path / "config.yaml"
    config.write_text("settings: {display: {scale: '2'}}\napps: {fakeapp: {settings: {display: {scale: '3'}}}}\n")
    with pytest.raises(ConfigError, match=r"apps.fakeapp.settings.display.scale: expected one of 1, 2, not '3'"):
        load_user(config, system_ids(builtin), settings=builtin.settings, apps=builtin.apps)
    config.write_text("settings: {display: {scale: '2'}}\n")
    user = load_user(config, system_ids(builtin), settings=builtin.settings, apps=builtin.apps)
    resolved = resolve(builtin, user, FACTS_THOR)     # a DeviceFacts as tests/test_resolve.py's thor()
    assert effective(resolved, builtin.settings, app="fakeapp")["display.scale"] == ("2", "settings", True)
    line = [l for l in render(resolved).splitlines() if l.startswith("settings.display.scale")][0]
    assert line.split() == ["settings.display.scale", "2", "config.yaml", "top", "level"]


FAKEAPP = "org.example.fakeapp"
FAKE_INI = f"/storage/emulated/0/Android/data/{FAKEAPP}/files/fake.ini"


def test_a_made_up_setting_is_planned_and_written_without_code(tmp_path):
    builtin = load_builtin(data=data_with_a_made_up_setting(tmp_path))
    config = tmp_path / "config.yaml"
    config.write_text("settings: {display: {scale: '2'}}\n")  # the default is '1'
    user = load_user(config, system_ids(builtin), settings=builtin.settings, apps=builtin.apps)
    dev = FakeDevice()  # a TestThor: no controller facts, so no controller mode
    dev.packages[FAKEAPP] = 1
    dev.dumpsys[FAKEAPP] = "    userId=10150\n    versionCode=1 minSdk=21 targetSdk=34\n    versionName=1.0\n    firstInstallTime=2026-10-20 10:00:00\n"
    dev.on("appops get ", lambda command: "No operations.\n")
    for prefix in ("input keyevent ", "am force-stop "):
        dev.on(prefix, lambda command: "")
    dev.remote_files[FAKE_INI] = b"[Video]\nScale = 1\n"
    facts = read_facts(dev)
    ctx = Context(Workspace(tmp_path), None, io.StringIO(), io.StringIO())
    state = DeviceState.load(ctx.workspace.device_dir(facts.serial) / "state.json")
    run = DeviceRun(ctx, dev, facts, resolve(builtin, user, facts), Pack("v7.19.0", ()), installed_packages(dev), state)
    apk = tmp_path / "fakeapp.apk"
    apk.write_bytes(make_apk(FAKEAPP, 1, target_sdk=34))
    fakeapp = AppPlan(Want("fakeapp", "pack", None, FAKEAPP, False, None), "unchanged", FAKEAPP, 1, inspect_apk(apk), apk, None)
    earlier = {"apps": StepPlan("apps", data=AppsPlan((fakeapp,))), "grants": StepPlan("grants", data=[])}
    step = SettingsStep(apps=builtin.apps, settings=builtin.settings)
    plan = step.plan(run, earlier)
    assert any(l.startswith("  set              fakeapp        fake.ini                 Video/Scale") and l.endswith("'1' -> '2'") for l in plan.lines)
    step.apply(run, plan, earlier)
    assert dev.remote_files[FAKE_INI] == b"[Video]\nScale = 2\n"
    assert not any(l.startswith("  set") for l in step.plan(run, earlier).lines)


def test_a_setting_with_no_default_reaches_no_app_until_a_tier_sets_it(tmp_path):
    data = data_with_a_made_up_setting(tmp_path)
    defaults = yaml.safe_load((data / "defaults.yaml").read_text())
    del defaults["settings"]["display"]["scale"], defaults["settings"]["hotkeys"], defaults["settings"]["controls"]
    (data / "defaults.yaml").write_text(yaml.safe_dump(defaults))
    builtin = load_builtin(data=data)

    def wanted(app, user):
        effects = effective(resolve(builtin, user, FACTS_THOR), builtin.settings, app=app)
        return app_wanted(app, builtin.apps.mapping(app), builtin.apps.stored(app), builtin.settings, effects, None)

    assert wanted("fakeapp", {}) == []
    assert [(c.label, c.value) for c in wanted("fakeapp", {"settings": {"display": {"scale": "2"}}})] == [("display.scale", "2")]
    by_hand = [i.label for i in wanted("nethersx2", {})]
    assert by_hand[:4] == ["folders.roms", "folders.system_files", "folders.saves", "folders.states"] and "display.scale" not in by_hand
    del defaults["settings"]["folders"]["saves"]  # where a folder is, reap has to know
    (data / "defaults.yaml").write_text(yaml.safe_dump(defaults))
    with pytest.raises(ConfigError, match="gives no value for settings.folders.saves"):
        resolve(load_builtin(data=data), {}, FACTS_THOR)


def test_a_rules_input_reaches_no_app(tmp_path):
    data = data_with_a_made_up_setting(tmp_path)
    settings = json.loads((data / "settings.json").read_text())
    settings["display.share"] = {"type": "number", "min": 0, "max": 1, "input": "integer_fit"}
    (data / "settings.json").write_text(json.dumps(settings))
    builtin = load_builtin(data=data)
    with pytest.raises(ConfigError, match="gives no value for settings.display.share"):  # the rule has to have one
        resolve(builtin, {}, FACTS_THOR)
    resolved = resolve(builtin, {"settings": {"display": {"share": 0.5}}}, FACTS_THOR)
    for app in ("fakeapp", "nethersx2"):
        effects = effective(resolved, builtin.settings, app=app)
        got = app_wanted(app, builtin.apps.mapping(app), builtin.apps.stored(app), builtin.settings, effects, None)
        assert effects["display.share"].yours and got and "display.share" not in repr(got)
    line = "\n  display.share: {route: file, file: fake.ini, key: [Video, Scale], encoder: text}\n"
    with (data / "apps" / "fakeapp.yaml").open("a") as mapping:
        mapping.write(line)
    with pytest.raises(ConfigError, match="display.share: a number the integer_fit rule reads takes no route"):
        load_builtin(data=data).apps.mapping("fakeapp")
