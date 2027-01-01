"""`reap config keys` (docs/topics/settings.md#finding-a-key), and a choice an app's key hasn't got, refused as the config loads."""

import io

import pytest

from reap import cli
from reap.appdata import Alternative, Apps, Build, Facts, Key, ListRule, Place
from reap.config.keys import listing
from reap.config.validate import validate_layer
from reap.errors import ConfigError
from tests.fakes import FakeAdb

INI, GAMES, PRIVATE = "app.ini", "game.ini", "app_prefs.xml"


def facts(*keys):
    places = {
        INI: Place("file", format="ini", keys_from="own", at=(Alternative("app_external", INI),)),
        GAMES: Place("file", format="ini", keys_from="own", scope="game", layering="stack", at=(Alternative("app_external", "{game}.ini"),)),
        PRIVATE: Place("file", format="preferences", keys_from="own", at=(Alternative("private", "app.xml"),)),
    }
    return Facts(Build("org.example", None, None), "1", places, None, keys)


def rows(text):
    return [line for line in text.splitlines() if line.startswith((INI, GAMES, PRIVATE))]


def test_a_line_gives_the_file_the_key_its_place_and_what_it_takes_with_the_default_marked():
    def one(type_, default=None, **more):
        (row,) = rows(listing("app", facts(Key(INI, ("S", "k"), type_, default, **more)), None))
        return row.removeprefix(f"{INI}  S/k  ")

    region = (("eu", "EUROPE"), ("no", "NORWAY"), ("us", "us"))
    assert one("enum", "no", values=region, label="Region", menu_path=("Scraper", "Other")) == "Scraper > Other: Region  eu (EUROPE), 'no' (NORWAY, default), us"
    assert one("enum", "90", values=(("0", "Off"), ("90", "90"))) == "0 (Off), 90 (default)"
    assert one("enum", "3 (GL)", values=(("3", "GL"), ("4", "VK")), written_as="{value} ({label})") == "3 (GL, default), 4 (VK)"
    assert one("enum", "9", values=(("a, b", None), ("4:3", None), ("x (y)", None))) == "'a, b', '4:3', 'x (y)'; starts as '9'"
    assert one("bool", "1", label="Sound") == "Sound  true (default), false"
    assert one("bool") == "true, false"
    assert one("int", "3") == "a whole number (default 3)"
    assert one("string", "") == "text (default '')"
    assert one("path") == "a path on the device"
    assert one("int", "300000", label="After (minutes)", scale=60000) == "After (minutes)  a whole number, 60000 for each 1 on the screen (default 300000)"
    assert one("int", "0", saved=False) == "a whole number (default 0); the app reads it and never saves it"


def test_a_name_that_holds_a_slash_is_shown_as_the_one_name_it_is():
    both = facts(Key(INI, ("Pad", "Buttons/A"), "string"), Key(INI, ("Pad", "Name"), "string"))
    assert [row.split("  ")[1] for row in rows(listing("app", both, None))] == ["Pad/'Buttons/A'", "Pad/Name"]
    for typed in ("pad/buttons/a", "Pad/'Buttons/A'"):
        assert len(rows(listing("app", both, None, typed))) == 1


def test_a_file_reap_cant_write_is_named_and_a_key_with_no_name_there_cant_be_set():
    text = listing("app", facts(Key(PRIVATE, ("a",), "bool", label="Sound"), Key(PRIVATE, ("b",), "bool"), Key(INI, ("S", "c"), "bool")), None)
    unnamed, named = [next(row for row in rows(text) if f"  {key} " in row) for key in ("b", "a")]
    assert unnamed.endswith("true, false; reap can't set it") and named.endswith("true, false")
    assert f"{PRIVATE} is in the app's own storage, which reap can't write: a key with a name on screen is yours to set there, and `plan` lists it." in text
    assert "own storage" not in listing("app", facts(Key(INI, ("S", "c"), "bool")), None)


def test_a_secret_and_a_key_raw_refuses_say_what_to_write_instead():
    text = listing("app", facts(
        Key(INI, ("S", "picked"), "picker_uri"), Key(INI, ("S", "token"), "string", "hunter2", secret=True), Key(GAMES, ("S", "k"), "bool")), None)
    picked, token = [row for row in rows(text) if row.startswith(INI)]
    assert picked.endswith("not under raw: only a pick in the app grants what this key names, so writing it does nothing")
    assert token.endswith("a secret, by name: secret:<name>, env:<NAME>, command:<command line> or none") and "hunter2" not in text
    assert rows(text)[-1].endswith("not under raw: the app has a file of these for each game")


def test_a_word_keeps_the_keys_whose_file_path_menu_or_name_holds_it_in_any_case():
    both = facts(Key(INI, ("Video", "scale"), "int", label="Resolution", menu_path=("Graphics",)), Key(INI, ("Audio", "volume"), "int"))
    for word in ("VIDEO", "scale", "resol", "graphics"):
        text = listing("app", both, None, word)
        assert len(rows(text)) == 1 and text.startswith(f"app: 1 of its 2 keys has {word!r}")
    assert len(rows(listing("app", both, None, "app.ini"))) == 2
    text = listing("app", both, None, "zzz")
    assert rows(text) == [] and text.startswith("app: none of its 2 keys has 'zzz'")


def test_an_app_reap_sets_nothing_of_says_the_config_takes_no_key_of_it():  # Obtainium: the facts are there, and raw refuses them all
    apps = Apps()
    with pytest.raises(ConfigError, match="reap sets none of `obtainium`'s own keys"):
        validate_layer({"apps": {"obtainium": {"raw": {"FlutterSharedPreferences.xml": {"appListDensity": "dense"}}}}}, "config.yaml", user=True, system_ids=())
    text = listing("obtainium", apps.stored("obtainium").facts, apps.mapping("obtainium"))
    assert text.splitlines()[0].endswith("keys; reap sets none of them, so the config takes no apps.obtainium.raw")
    assert "goes under" not in text and "reap can't" not in text and "secret:<name>" not in text and "not under raw" not in text


def test_what_the_scan_hasnt_got_is_said_in_words():
    plain = listing("app", facts(Key(INI, ("S", "ISOPath{n}"), "string", list_=ListRule(0, None))), None)
    assert "{n} stands for a number" in plain and "reap's scan of app has no key's name on screen, menu or choices." in plain
    some = listing("app", facts(Key(INI, ("S", "a"), "int", label="A"), Key(INI, ("S", "b"), "int")), None)
    assert "Of app's 2 keys, reap's scan has the name on screen of 1." in some and "has no key's menu or choices." in some


def test_every_scanned_apps_keys_are_listed_with_no_device_and_no_good_config(tmp_path):
    (tmp_path / "config.yaml").write_text("apps: {esde: {raw: {typo: {}}}}\n", encoding="utf-8")
    apps = Apps()
    for app in apps.scanned():
        out, err = io.StringIO(), io.StringIO()
        assert cli.main(["--workspace", str(tmp_path), "config", "keys", app], adb=FakeAdb([]), out=out, err=err) == 0, err.getvalue()
        assert f"{app}: {len(apps.stored(app).facts.keys)} keys;" in out.getvalue()
    for app, why in (("esd", "did you mean `esde`?"), ("duckstation", "reap has no stored scan of an app `duckstation`")):
        out, err = io.StringIO(), io.StringIO()
        assert cli.main(["--workspace", str(tmp_path), "config", "keys", app], adb=FakeAdb([]), out=out, err=err) == 1
        assert why in err.getvalue()


def es_settings(**keys):
    validate_layer({"apps": {"esde": {"raw": {"es_settings.xml": keys}}}}, "config.yaml", user=True, system_ids=())


def test_a_choice_an_esde_key_hasnt_got_is_refused_with_the_choices():
    es_settings(ScraperRegion="us", ScreenRotate=90, ScraperConnectionTimeout=7, StartupSystem="snes")
    for keys, problem in (
        ({"ScraperRegion": "usa"}, r"ScraperRegion: expected one of eu, jp, us, .*, not 'usa'"),
        ({"DefaultSortOrder": "name"}, "expected one of 'name, ascending', 'name, descending', "),
        ({"ScreenRotate": 45}, "ScreenRotate: expected one of 0, 90, 180, 270, not 45"),
        ({"ScraperLanguage": False}, "ScraperLanguage: expected one of .*quote it"),  # what YAML makes of an unquoted no
    ):
        with pytest.raises(ConfigError, match=problem):
            es_settings(**keys)
