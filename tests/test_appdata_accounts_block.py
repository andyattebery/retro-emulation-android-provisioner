"""The mapping's `accounts` block (docs/topics/scanning.md#appyaml-the-mapping), held to the shipped stored scans."""

import json
import shutil

import pytest

from reap.appdata import Apps, check_mapping, data_dir, load_mapping, load_settings, load_stored
from reap.errors import ConfigError

SETTINGS = load_settings()
NAME, PASSWORD = "ScraperUsernameScreenScraper", "ScraperPasswordScreenScraper"
REVIEWED = "reviewed: {release: v1, commit: abc, version: '1'}\n"


def mapping(tmp_path, accounts, app="esde", extra=""):
    (tmp_path / f"{app}.yaml").write_text(f"{REVIEWED}accounts: {json.dumps(accounts)}\n{extra}", encoding="utf-8")
    return load_mapping(tmp_path, app)


def at(key, file="es_settings.xml"):
    return {"file": file, "key": key}


def checked(tmp_path, accounts, app="esde", extra=""):
    got = mapping(tmp_path, accounts, app, extra)
    check_mapping(got, load_stored(data_dir() / "apps", app), SETTINGS)
    return got


def test_an_accounts_keys_are_ones_the_mapping_uses(tmp_path):  # so a release that takes one away is Broken
    got = checked(tmp_path, {"screenscraper": {"username": at(NAME), "password": at(PASSWORD)}})
    assert got.uses() == {("es_settings.xml", (NAME,)), ("es_settings.xml", (PASSWORD,))} and got.shows() == set()


@pytest.mark.parametrize("app, parts, problem", [
    ("esde", {"username": at("ScraperUsername")}, "accounts.x.username: es_settings.xml has no key ScraperUsername"),
    ("esde", {"region": at("ScraperRegion")}, "accounts.x.region: ScraperRegion isn't marked secret in the stored scan"),
    ("esde", {"username": at(NAME, "gamelist.xml")}, "accounts.x.username: gamelist.xml isn't an unscoped file place with its own keys"),
    ("esde", {"username": at(NAME, "nowhere.xml")}, "accounts.x.username: nowhere.xml isn't an unscoped file place"),
    ("esde", {"username": at(NAME), "password": at(NAME)}, f"accounts.x.password: another part has {NAME} already"),
    ("esde", {"username": at(NAME), "password": at(PASSWORD), "again": at(NAME)}, f"accounts.x.again: another part has {NAME} already"),
    ("melonds", {"token": at("ra_token", "me.magnum.melonds_preferences.xml")}, "is in the app's own storage, where reap can't write"),
])
def test_an_accounts_block_is_held_to_the_stored_scan(tmp_path, app, parts, problem):
    with pytest.raises(ConfigError) as info:
        checked(tmp_path, {"x": parts}, app)
    assert problem in str(info.value)


def test_a_by_hand_mapping_takes_no_accounts(tmp_path):
    with pytest.raises(ConfigError, match="accounts: a by_hand mapping takes no accounts block"):
        checked(tmp_path, {"x": {"username": at(NAME)}}, extra="by_hand: {where: in its menu}\n")


@pytest.mark.parametrize("accounts, problem", [
    (["x"], "accounts: expected a map"), ({"x": NAME}, "accounts: x: expected a map"), ({"x": {}}, "accounts: x: an account maps each of its parts"),
    ({"x": {"username": NAME}}, "accounts: x.username: expected a map"), ({"x": {"username": {"file": "es_settings.xml"}}}, "accounts: x.username: "),
    ({"": {"username": at(NAME)}}, "an account maps each of its parts"), ({"x": {"": at(NAME)}}, "accounts: x: an account maps each of its parts"),
])
def test_an_accounts_blocks_shape_is_checked(tmp_path, accounts, problem):
    with pytest.raises(ConfigError) as info:
        mapping(tmp_path, accounts)
    assert problem in str(info.value)


def test_an_accounts_names_are_text(tmp_path):
    for block in (f"1: {{username: {json.dumps(at(NAME))}}}", f"x: {{1: {json.dumps(at(NAME))}}}"):
        (tmp_path / "esde.yaml").write_text(f"{REVIEWED}accounts: {{{block}}}\n", encoding="utf-8")
        with pytest.raises(ConfigError, match="an account maps each of its parts, by name, to a key"):
            load_mapping(tmp_path, "esde")


def test_the_accounts_reap_knows_are_the_mappings_own(tmp_path):
    assert Apps().accounts() == {"screenscraper": ("username", "password")}
    shutil.copytree(data_dir() / "apps", tmp_path / "apps")
    more = {"made_up": {"username": at("cheevos_username", "retroarch.cfg")}, "screenscraper": {"token": at("cheevos_token", "retroarch.cfg")}}
    with (tmp_path / "apps" / "retroarch.yaml").open("a", encoding="utf-8") as file:
        file.write(f"\naccounts: {json.dumps(more)}\n")
    (tmp_path / "apps" / "broken.yaml").write_text("x: 1\n", encoding="utf-8")  # that app's problem, in `plan`
    assert Apps(tmp_path / "apps").accounts() == {"screenscraper": ("username", "password", "token"), "made_up": ("username",)}
