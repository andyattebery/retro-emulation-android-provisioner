"""Where ES-DE keeps its artwork, from the settings step's plan (reap.settings.artwork)."""

import pytest

from reap.settings.artwork import artwork_folder
from tests.test_settings_formats import ES
from tests.test_settings_step import ES_SETTINGS, ESDE, MANAGE, STORAGE, TREE, bench, install, nova_device, planned


def esde(tmp_path, dev, outcome="unchanged", config=""):
    apps = [planned(tmp_path, "esde", ESDE, outcome=outcome, target_sdk=34, permissions=(MANAGE,))]
    b = bench(tmp_path, dev, apps, config=f"apps: {{obtainium: {{install: false}}, esde: {{{config}}}}}\n")
    return artwork_folder(b.run, b.step.plan(b.run, b.earlier))[0]


@pytest.fixture
def opened():
    """A Nova where ES-DE has been set up, with its data folder picked in ES-DE."""
    dev = nova_device()
    install(dev, ESDE, 34, "3.5.0", uid=10140, requested=(MANAGE,))
    dev.allowed.add((ESDE, "MANAGE_EXTERNAL_STORAGE"))
    dev.grant_table = f"  * UID 10140 holds:\n    UriPermission{{1a2b {TREE}primary%3AES-DE [user 0]}}\n"
    dev.remote_files[ES_SETTINGS] = ES
    return dev


def test_in_its_data_folder(tmp_path, opened):
    assert esde(tmp_path, opened) == f"{STORAGE}/ES-DE/downloaded_media"


def test_where_its_key_says(tmp_path, opened):
    opened.remote_files[ES_SETTINGS] = ES + b'<string name="MediaDirectory" value="/storage/1234-ABCD/Media" />\n'
    assert esde(tmp_path, opened) == "/storage/1234-ABCD/Media"


def test_where_your_config_puts_it_in_this_run(tmp_path, opened):
    def raw(value):
        return f"raw: {{es_settings.xml: {{MediaDirectory: '{value}'}}}}"

    moved = "/storage/1234-ABCD/ES-DE/downloaded_media"
    assert esde(tmp_path / "a", opened, config=raw(moved)) == moved
    assert esde(tmp_path / "b", nova_device(), outcome="install", config=raw(moved)) == moved
    opened.remote_files[ES_SETTINGS] = ES + b'<string name="MediaDirectory" value="/storage/1234-ABCD/Media" />\n'
    assert esde(tmp_path / "c", opened, config=raw("")) == f"{STORAGE}/ES-DE/downloaded_media"


def test_where_its_data_folder_will_be_once_you_pick_it(tmp_path, opened):
    assert esde(tmp_path, opened, config="data_folder: Emulators/ES-DE") == f"{STORAGE}/Emulators/ES-DE/downloaded_media"


def test_before_it_has_ever_been_opened(tmp_path):
    assert esde(tmp_path / "a", nova_device(), outcome="install") == f"{STORAGE}/ES-DE/downloaded_media"
    assert esde(tmp_path / "b", nova_device(), outcome="install", config="data_folder: Emulators/ES-DE") \
        == f"{STORAGE}/Emulators/ES-DE/downloaded_media"


def test_no_frontend_and_one_reap_doesnt_set_up_are_told_apart(tmp_path, opened):
    b = bench(tmp_path / "a", nova_device(), [])
    assert artwork_folder(b.run, b.step.plan(b.run, b.earlier)) == (None, "this device has no ES-DE")
    b = bench(tmp_path / "b", opened, [])
    folder, why = artwork_folder(b.run, b.step.plan(b.run, b.earlier))
    assert folder is None and why.startswith("esde is on this device and reap isn't setting it up")
