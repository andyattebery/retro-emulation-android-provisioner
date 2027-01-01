"""The mapping's `kept_on_device` list (docs/topics/scanning.md#appyaml-the-mapping), held to the shipped stored scans."""

import pytest

from reap.appdata import Apps, check_mapping, data_dir, load_mapping, load_settings, load_stored
from reap.errors import ConfigError

SETTINGS = load_settings()


def checked(tmp_path, files, app="esde", extra=""):
    (tmp_path / f"{app}.yaml").write_text(f"reviewed: {{release: v1, commit: abc, version: '1'}}\nkept_on_device: {files}\n{extra}", encoding="utf-8")
    got = load_mapping(tmp_path, app)
    check_mapping(got, load_stored(data_dir() / "apps", app), SETTINGS)
    return got


def test_it_is_on_for_es_des_settings_file_alone():
    apps = {path.stem for path in (data_dir() / "apps").glob("*.yaml")}
    assert {app: files for app in apps if (files := Apps().mapping(app).kept_on_device)} == {"esde": ("es_settings.xml",)}


def test_a_mapping_that_lists_a_file_sets_something(tmp_path):
    got = checked(tmp_path, "[es_settings.xml]")
    assert got.kept_on_device == ("es_settings.xml",) and not got.sets_nothing and got.uses() == set()


@pytest.mark.parametrize("files, app, extra, problem", [
    ("[gamelist.xml]", "esde", "", "kept_on_device: gamelist.xml isn't an unscoped file place with its own keys"),
    ("[themes]", "esde", "", "kept_on_device: themes isn't an unscoped file place"),
    ("[nowhere.xml]", "esde", "", "kept_on_device: nowhere.xml isn't an unscoped file place"),
    ("[me.magnum.melonds_preferences.xml]", "melonds", "", "is in the app's own storage, where reap can't write"),
    ("[es_settings.xml]", "esde", "by_hand: {where: in its menu}\n", "kept_on_device: a by_hand mapping takes no files"),
    ("es_settings.xml", "esde", "", "kept_on_device: expected a list of files, not 'es_settings.xml'"),
    ("[]", "esde", "", "kept_on_device: expected a list of files"), ("[1]", "esde", "", "kept_on_device: expected a list of files"),
    ("[es_settings.xml, es_settings.xml]", "esde", "", "kept_on_device: names es_settings.xml twice"),
])
def test_it_is_held_to_the_stored_scan_and_its_shape(tmp_path, files, app, extra, problem):
    with pytest.raises(ConfigError) as info:
        checked(tmp_path, files, app, extra)
    assert problem in str(info.value)
