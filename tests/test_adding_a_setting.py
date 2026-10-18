"""The structural check docs/topics/settings.md#adding-a-setting promises: a made-up setting, declared in test data
only and mapped for a fake app, is validated, resolved for an app and shown by `reap config show` with no code
change. "Planned and written" join this test when the settings step (feature 14) exists."""

import json
import shutil
from pathlib import Path

import pytest
import yaml

from reap.appdata import Alternative, Build, Facts, Key, Place, Source, StoredScan, data_dir, save_stored
from reap.config.builtin import load_builtin, system_ids
from reap.config.resolve import resolve
from reap.config.settings import effective
from reap.config.show import render
from reap.config.user import load_user
from reap.device.facts import DeviceFacts
from reap.errors import ConfigError

FACTS_THOR = DeviceFacts(connection_id="T1", serial="SERIAL1", manufacturer="AYN", model="TestThor", codename="thor",
                         soc_model="SM8550", abis=("arm64-v8a",), sdk=34, gles_major=3)


def data_with_a_made_up_setting(tmp_path) -> Path:
    data = tmp_path / "data"; (data / "apps").mkdir(parents=True)
    shipped = data_dir()
    shutil.copy(shipped / "profiles.yaml", data / "profiles.yaml")
    settings = json.loads((shipped / "settings.json").read_text())
    settings["display.scale"] = {"type": "enum", "values": ["1", "2"]}
    (data / "settings.json").write_text(json.dumps(settings, indent=2) + "\n")
    defaults = yaml.safe_load((shipped / "defaults.yaml").read_text())
    defaults["settings"]["display"] = {"scale": "1"}
    defaults["apps"]["fakeapp"] = {"pack_id": "org.example.fakeapp", "install": False, "hold": False}
    (data / "defaults.yaml").write_text(yaml.safe_dump(defaults))
    facts = Facts(Build("org.example.fakeapp", None, 34), "1.0",
                  {"fake.ini": Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "fake.ini"),))},
                  None, (Key("fake.ini", ("Video", "Scale"), "int"),))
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
    assert effective(resolved.values, builtin.settings, app="fakeapp")["display.scale"] == ("2", "settings")
    line = [l for l in render(resolved).splitlines() if l.startswith("settings.display.scale")][0]
    assert line.split() == ["settings.display.scale", "2", "config.yaml", "top", "level"]


def test_a_setting_without_a_default_fails_for_every_device(tmp_path):
    data = data_with_a_made_up_setting(tmp_path)
    defaults = yaml.safe_load((data / "defaults.yaml").read_text()); del defaults["settings"]["display"]
    (data / "defaults.yaml").write_text(yaml.safe_dump(defaults))
    builtin = load_builtin(data=data)
    with pytest.raises(ConfigError, match="gives no value for settings.display.scale"):
        resolve(builtin, {}, FACTS_THOR)
