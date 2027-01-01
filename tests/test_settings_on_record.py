"""A key of ES-DE's settings file you changed on the device (docs/topics/writing.md#a-key-you-changed-on-the-device), through the settings step, on a
simulated handheld with the shipped scan and mapping."""

import dataclasses
import json
import re

import pytest

import reap.state as state_module
from reap.appdata import Apps, find_key
from reap.errors import DeviceError
from reap.net import Http
from reap.run import Outcome
from reap.settings.files import FileWork, KeptFile, KeptKeys
from reap.settings.on_record import decide, held_to_plan
from reap.settings.step import SettingsStep
from reap.settings.wanted import KeyChange
from tests.apkbuild import make_zip
from tests.fakenet import FakeWeb
from tests.test_settings_step import (
    CFG, CFG_PATH, ES_SETTINGS, ESDE, MANAGE, READ, RETROARCH, STORAGE, TREE, WRITE, bench, install, nova_device, planned,
)
from tests.test_settings_theme import BY_HAND, DOWNLOADED, GET, LIST, MADE_UP, WITHOUT_IT, opened  # noqa: F401 (a fixture)
from tests.test_themelist import GITHUB, listing

APPS = Apps()  # one load of the shipped facts for the file
CFG_NAME = "es_settings.xml"
THEME = "made-up-es-de"
LEFT = "; left as set on the device"
PLAN_AGAIN = "changed on the device since the plan; run plan again"


def es(**values):
    """ES-DE's settings file with these keys, as ES-DE writes it."""
    kinds = {"bool": "bool", "int": "int"}
    stored = {name: find_key(APPS.stored("esde").facts, CFG_NAME, (name,)) for name in values}
    lines = [f'<{kinds.get(stored[name].type, "string")} name="{name}" value="{value}" />\n' for name, value in sorted(values.items())]
    return ('<?xml version="1.0"?>\n' + "".join(lines)).encode()


def has(dev, name, path=ES_SETTINGS):
    found = re.search(rf'name="{name}" value="([^"]*)"', dev.remote_files[path].decode())
    return found.group(1) if found else None


def choose(dev, path=ES_SETTINGS, **values):
    """Changed in ES-DE's menu: each key of its file with its new value."""
    held = dict(re.findall(r'name="([^"]*)" value="([^"]*)"', dev.remote_files[path].decode()))
    dev.remote_files[path] = es(**{**held, **values})


def handheld(tmp_path, dev, esde="", more="", outcome="unchanged", step=None, web=None):
    """ES-DE set up, `esde` under `apps.esde` of the config and `more` at its top. `web` answers for the network; without it ES-DE's theme list hasn't got
    the theme."""
    config = f"{more}apps: {{obtainium: {{install: false}}, esde: {{{esde}}}}}\n"
    b = bench(tmp_path, dev, [planned(tmp_path, "esde", ESDE, outcome=outcome, target_sdk=34, permissions=(MANAGE,))], config=config,
              step=step or SettingsStep(apps=APPS))
    b.run.ctx.http = Http(transport=web if web is not None else FakeWeb({LIST: WITHOUT_IT}))
    return b


def raw(**values):
    return "raw: {es_settings.xml: {" + ", ".join(f"{name}: {value}" for name, value in values.items()) + "}}"


def themed(more=""):
    return f"theme: {{name: {THEME}, variant: list{more}}}"


def plan_of(b):
    return b.step.plan(b.run, b.earlier)


def apply(b):
    """A plan carried out, and the record saved as a run saves it."""
    plan = plan_of(b)
    return plan, carry_out(b, plan)


def carry_out(b, plan):
    outcomes = b.step.apply(b.run, plan, b.earlier)
    b.run.state.save()
    return outcomes


def lines(plan):
    return [" ".join(line.split()) for line in plan.lines if " esde " in line]


def notes(plan):
    return [note for note in plan.notes if CFG_NAME in note]


def quiet(b):
    plan = plan_of(b)
    return plan.lines == [] and notes(plan) == [] and not plan.changes and not plan.failed


def on_record(b, path=ES_SETTINGS):
    return b.run.state.data["kept"].get("esde", {}).get("files", {}).get(path, {})


@pytest.mark.parametrize("held, wanted, typed, record, verdict", [
    ("0.750000", "0.75", True, None, "right"), ("0.5", "0.75", True, "0.750000", "leave"), ("0.5", "0.75", True, "0.6", "write"),
    (None, "0.75", True, "0.75", "leave"), ("0.60", "0.75", False, "0.6", "write"), ("1.0", "0.75", False, None, "write"),
    (None, "0.75", False, None, "write"), ("0.5", "0.75", False, None, "leave"),
])
def test_a_number_is_one_value_in_any_form(held, wanted, typed, record, verdict):
    assert decide(held, "1", wanted, typed, record, lambda one, other: float(one) == float(other)) == verdict


def test_the_four_rows_for_a_value_you_typed(tmp_path, opened):
    opened.remote_files[ES_SETTINGS] = es(ScraperRegion="eu", StartupSystem="snes")
    b = handheld(tmp_path, opened, raw(ScraperRegion="us", StartupSystem="snes"))
    plan, outcomes = apply(b)
    assert lines(plan) == [  # another and nothing on record; and the config's value, which goes on record
        "set esde es_settings.xml ScraperRegion 'eu' -> 'us' (apps.esde.raw)",
        "record esde es_settings.xml StartupSystem (as wanted already; reap records it)",
    ]
    assert outcomes == [Outcome(True, "esde: wrote 1 key in es_settings.xml"), Outcome(True, "esde: 1 key of es_settings.xml on record")]
    assert on_record(b)["values"] == {"ScraperRegion": "us", "StartupSystem": "snes"} and on_record(b)["place"] == CFG_NAME
    assert quiet(handheld(tmp_path, opened, raw(ScraperRegion="us", StartupSystem="snes")))

    choose(opened, ScraperRegion="jp")  # another, and the record holds the config's: yours
    for _run in range(2):
        b = handheld(tmp_path, opened, raw(ScraperRegion="us", StartupSystem="snes"))
        plan, outcomes = apply(b)
        assert plan.lines == [] and not plan.changes and outcomes == [] and has(opened, "ScraperRegion") == "jp"
        assert notes(plan) == [f"esde: es_settings.xml ScraperRegion is 'jp' on the device and 'us' in your config{LEFT}"]

    b = handheld(tmp_path, opened, raw(ScraperRegion="wor", StartupSystem="snes"))  # another than the config's: you changed the config
    plan, _outcomes = apply(b)
    assert lines(plan) == ["set esde es_settings.xml ScraperRegion 'jp' -> 'wor' (apps.esde.raw)"] and notes(plan) == []
    assert has(opened, "ScraperRegion") == "wor" and quiet(handheld(tmp_path, opened, raw(ScraperRegion="wor", StartupSystem="snes")))


def test_what_you_chose_on_the_device_written_in_the_config_ends_the_note(tmp_path, opened):
    apply(handheld(tmp_path, opened, raw(ScraperRegion="us")))
    choose(opened, ScraperRegion="jp")
    b = handheld(tmp_path, opened, raw(ScraperRegion="jp"))
    opened.commands.clear()
    plan, outcomes = apply(b)
    assert [line.split()[0] for line in plan.lines] == ["record"] and outcomes == [Outcome(True, "esde: 1 key of es_settings.xml on record")]
    assert plan.changes and not plan.waiting  # or `reap apply` would pass the device over
    assert not any(command.startswith("am force-stop") for command in opened.commands) and quiet(handheld(tmp_path, opened, raw(ScraperRegion="jp")))
    choose(opened, ScraperRegion="eu")
    assert len(notes(plan_of(handheld(tmp_path, opened, raw(ScraperRegion="jp"))))) == 1


def test_a_value_back_at_es_des_default_is_left_too(tmp_path, opened):
    apply(handheld(tmp_path, opened, raw(ScraperRegion="us")))
    opened.remote_files[ES_SETTINGS] = es(InputSwapButtons="false")  # no line for it: its default
    plan = plan_of(handheld(tmp_path, opened, raw(ScraperRegion="us")))
    assert plan.lines == [] and notes(plan) == [f"esde: es_settings.xml ScraperRegion is 'eu' on the device and 'us' in your config{LEFT}"]


def test_a_built_in_value_goes_over_the_default_and_never_over_a_choice(tmp_path, opened):
    opened.remote_files[ES_SETTINGS] = es(InputSwapButtons="true")
    b = handheld(tmp_path, opened)
    plan, outcomes = apply(b)
    assert plan.lines == [] and outcomes == [] and b.run.state.data["kept"] == {}
    assert notes(plan) == [f"esde: es_settings.xml InputSwapButtons is 'true' on the device and 'false' as reap's built-in value{LEFT}"]
    b = handheld(tmp_path, opened, "settings: {controls: {layout: xbox}}")  # the same value, typed: the first time
    assert lines(apply(b)[0]) == ["set esde es_settings.xml InputSwapButtons 'true' -> 'false'"]


def test_a_value_you_no_longer_type_is_still_reaps_to_change(tmp_path, opened):
    apply(handheld(tmp_path, opened, "settings: {controls: {layout: nintendo}}"))
    assert has(opened, "InputSwapButtons") == "true"
    plan, _outcomes = apply(handheld(tmp_path, opened))  # the built-in layout again, over reap's own last write
    assert lines(plan) == ["set esde es_settings.xml InputSwapButtons 'true' -> 'false'"]
    b = handheld(tmp_path, opened)
    assert quiet(b) and on_record(b)["values"] == {} and on_record(b)["untyped"] == {"InputSwapButtons": "false"}
    choose(opened, InputSwapButtons="true")
    assert plan_of(b := handheld(tmp_path, opened)).lines == [] and len(notes(plan_of(b))) == 1


def test_a_built_in_value_that_goes_on_record_isnt_taken_for_typed(tmp_path, opened, monkeypatch):
    def nobody_typed(esde=""):
        b = handheld(tmp_path, opened, "settings: {controls: {layout: nintendo}}" + esde)
        b.run.resolved = dataclasses.replace(b.run.resolved, yours=frozenset())
        return b

    opened.remote_files[ES_SETTINGS] = es(InputSwapButtons="true")
    b = nobody_typed()
    apply(b)
    assert on_record(b)["untyped"] == {"InputSwapButtons": "true"} and on_record(b)["values"] == {}
    choose(opened, InputSwapButtons="false")  # yours, over a value of reap's
    b = nobody_typed(", " + raw(ScraperRegion="us"))
    plan, _outcomes = apply(b)
    assert len(notes(plan)) == 1 and on_record(b)["untyped"] == {"InputSwapButtons": "true"}


def test_a_number_es_de_writes_its_own_way_is_the_same_value(tmp_path, opened):
    config = raw(ScreensaverTimer="60000")
    apply(handheld(tmp_path, opened, config))
    choose(opened, ScreensaverTimer="060000")
    assert quiet(handheld(tmp_path, opened, config))
    b = handheld(tmp_path, opened, config)
    on_record(b)["values"]["ScreensaverTimer"] = "0060000"
    assert plan_of(b).lines == []
    choose(opened, ScreensaverTimer="120000")
    plan = plan_of(b)
    assert plan.lines == [] and len(notes(plan)) == 1


def test_a_key_put_back_in_the_config_is_new(tmp_path, opened):
    apply(handheld(tmp_path, opened, raw(ScraperRegion="us")))
    apply(handheld(tmp_path, opened, raw(StartupSystem="snes")))
    choose(opened, ScraperRegion="jp")
    assert "ScraperRegion 'jp' -> 'us'" in lines(plan_of(handheld(tmp_path, opened, raw(ScraperRegion="us"))))[0]


def test_the_kinds_of_key_outside_the_rule_are_put_back_and_not_on_record(tmp_path, opened):
    media, account = f"{STORAGE}/media", "accounts: {screenscraper: {username: 'env:REAP_TEST_NAME', password: 'env:REAP_TEST_NAME'}}\n"
    opened.remote_files[ES_SETTINGS] = es(InputSwapButtons="false")
    wanted = raw(MediaDirectory=media, Debug="true", ScraperRegion="us")
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("REAP_TEST_NAME", "made-up")
        b = handheld(tmp_path, opened, wanted, account)
        apply(b)
        assert on_record(b)["values"] == {"ScraperRegion": "us"} and "made-up" not in json.dumps(b.run.state.data)
        choose(opened, MediaDirectory=f"{STORAGE}/other", Debug="false", ScraperUsernameScreenScraper="theirs", ScraperRegion="jp")
        b = handheld(tmp_path, opened, wanted, account)
        plan, _outcomes = apply(b)
    assert {line.split()[3] for line in lines(plan)} == {"MediaDirectory", "Debug", "ScraperUsernameScreenScraper"}
    assert has(opened, "MediaDirectory") == media and has(opened, "ScraperUsernameScreenScraper") == "made-up" and has(opened, "ScraperRegion") == "jp"
    assert not any("MediaDirectory" in note or "Scraper" in note and "Region" not in note for note in notes(plan))


def test_the_emulator_for_a_system_is_written_as_it_was(tmp_path, opened):
    path = f"{STORAGE}/ES-DE/gamelists/psx/gamelist.xml"
    more = "system_set: none\nsystems: {sony_playstation: {enabled: true}}\n"
    b = handheld(tmp_path, opened, more=more)
    apply(b)
    written = opened.remote_files[path]
    opened.remote_files[path] = re.sub(rb"<label>[^<]*<", b"<label>Another (Standalone)<", written)
    b = handheld(tmp_path, opened, more=more)
    plan, _outcomes = apply(b)
    assert any("psx/gamelist.xml" in line for line in lines(plan)) and opened.remote_files[path] == written and on_record(b) == {}


def test_another_apps_file_is_put_back_as_before(tmp_path):
    dev = nova_device()
    install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
    dev.remote_files[CFG_PATH] = CFG
    for _run in range(2):
        b = bench(tmp_path, dev, [planned(tmp_path, "retroarch", RETROARCH)], config="system_set: none\napps: {retroarch: {raw: {retroarch.cfg: {quit_press_twice: false}}}}\n",
                  step=SettingsStep(apps=APPS))
        plan, _outcomes = apply(b)
        assert any("quit_press_twice" in line for line in plan.lines) and b.run.state.data["kept"] == {}
        dev.remote_files[CFG_PATH] = dev.remote_files[CFG_PATH].replace(b'quit_press_twice = "false"', b'quit_press_twice = "true"')


# The theme

@pytest.fixture
def with_theme(tmp_path, opened):
    """The theme on the device, chosen by reap."""
    opened.remote_files[f"{DOWNLOADED}/{THEME}/capabilities.xml"] = MADE_UP
    apply(handheld(tmp_path, opened, themed()))
    assert quiet(handheld(tmp_path, opened, themed()))
    return opened


def test_another_theme_or_choice_you_picked_in_es_de_is_left(tmp_path, with_theme):
    choose(with_theme, Theme="linear-es-de", ThemeVariant="grid")
    b = handheld(tmp_path, with_theme, themed())
    plan, outcomes = apply(b)
    assert plan.lines == [] and outcomes == [] and has(with_theme, "Theme") == "linear-es-de"
    assert notes(plan) == [
        f"esde: es_settings.xml Theme is 'linear-es-de' on the device and '{THEME}' in your config{LEFT}",
        f"esde: es_settings.xml ThemeVariant is 'grid' on the device and 'list' in your config{LEFT}",
    ]


def test_a_theme_that_went_comes_off_the_record_once_and_is_chosen_again_when_it_is_back(tmp_path, with_theme):
    path = f"{DOWNLOADED}/{THEME}/capabilities.xml"
    del with_theme.remote_files[path]
    choose(with_theme, Theme="linear-es-de")  # ES-DE didn't find it
    b = handheld(tmp_path, with_theme, themed())
    plan, outcomes = apply(b)
    assert lines(plan) == ["record esde es_settings.xml Theme, ThemeVariant (off the record until the theme is back)", f"by hand esde {GET}"]
    assert outcomes == [Outcome(True, "esde: Theme and ThemeVariant of es_settings.xml off the record until the theme is back"),
                        Outcome(True, f"esde: {GET}", pending=True)]
    assert notes(plan) == [] and on_record(b)["values"] == {} and has(with_theme, "Theme") == "linear-es-de"
    assert lines(plan_of(handheld(tmp_path, with_theme, themed()))) == [f"by hand esde {GET}"]
    with_theme.remote_files[path] = MADE_UP
    b = handheld(tmp_path, with_theme, themed())
    plan, _outcomes = apply(b)
    assert lines(plan) == [f"set esde es_settings.xml Theme 'linear-es-de' -> '{THEME}' (apps.esde.theme)",
                           "record esde es_settings.xml ThemeVariant (as wanted already; reap records it)"]
    assert has(with_theme, "Theme") == THEME and quiet(handheld(tmp_path, with_theme, themed()))


def in_workspace(tmp_path):
    folder = tmp_path / "themes" / THEME
    folder.mkdir(parents=True)
    (folder / "capabilities.xml").write_bytes(MADE_UP)


def test_a_theme_that_went_and_is_copied_is_chosen_in_the_same_run(tmp_path, with_theme):
    del with_theme.remote_files[f"{DOWNLOADED}/{THEME}/capabilities.xml"]
    choose(with_theme, Theme="linear-es-de")
    in_workspace(tmp_path)
    b = handheld(tmp_path, with_theme, themed())
    plan, _outcomes = apply(b)
    assert [line.split()[0] for line in lines(plan)] == ["copy", "set", "record"] and has(with_theme, "Theme") == THEME
    assert f"{BY_HAND}/{THEME}/capabilities.xml" in with_theme.remote_files and quiet(handheld(tmp_path, with_theme, themed()))


def test_a_theme_that_went_and_is_downloaded_is_chosen_in_the_same_run(tmp_path, with_theme):
    del with_theme.remote_files[f"{DOWNLOADED}/{THEME}/capabilities.xml"]
    choose(with_theme, Theme="linear-es-de")
    web = FakeWeb({LIST: listing(), GITHUB: make_zip({f"{THEME}-0123abc/capabilities.xml": MADE_UP})})
    plan, _outcomes = apply(handheld(tmp_path, with_theme, themed(), web=web))
    assert [line.split()[0] for line in lines(plan)] == ["fetch", "copy", "set", "record"] and has(with_theme, "Theme") == THEME
    assert quiet(handheld(tmp_path, with_theme, themed(), web=FakeWeb({})))


@pytest.mark.parametrize("entry", [None, "https://git.es-de.org/someone/made-up-es-de.git"])  # no list to read, or a host reap can't download from
def test_a_theme_that_went_and_cannot_be_downloaded_comes_off_the_record(tmp_path, with_theme, entry):
    del with_theme.remote_files[f"{DOWNLOADED}/{THEME}/capabilities.xml"]
    choose(with_theme, Theme="linear-es-de")
    web = FakeWeb({LIST: "not a list" if entry is None else listing((THEME, entry))})
    b = handheld(tmp_path, with_theme, themed(), web=web)
    plan, _outcomes = apply(b)
    assert len(plan.problems) == 1 and "off the record" in lines(plan)[0] and on_record(b)["values"] == {}


def test_a_theme_whose_copy_failed_stays_off_the_record(tmp_path, with_theme, monkeypatch):
    del with_theme.remote_files[f"{DOWNLOADED}/{THEME}/capabilities.xml"]
    choose(with_theme, Theme="linear-es-de")
    in_workspace(tmp_path)

    def refuse(local, remote):
        raise DeviceError("push: denied")

    monkeypatch.setattr(with_theme, "push", refuse)
    b = handheld(tmp_path, with_theme, themed())
    _plan, outcomes = apply(b)
    assert [each.ok for each in outcomes] == [False] and on_record(b)["values"] == {} and has(with_theme, "Theme") == "linear-es-de"


@pytest.mark.parametrize("described, why", [(b"<themeCapabilities>", "can't tell what the theme has"), (MADE_UP, "to be left free")])
def test_a_theme_that_went_and_cannot_be_copied_comes_off_the_record(tmp_path, with_theme, described, why):
    del with_theme.remote_files[f"{DOWNLOADED}/{THEME}/capabilities.xml"]
    choose(with_theme, Theme="linear-es-de")
    in_workspace(tmp_path)
    (tmp_path / "themes" / THEME / "capabilities.xml").write_bytes(described)
    with_theme.on("df -k ", lambda command: "Filesystem 1K-blocks Used Available Use% Mounted on\n/dev/fuse 100 90 10 90% /storage/emulated\n")
    b = handheld(tmp_path, with_theme, themed())
    plan, _outcomes = apply(b)
    assert why in plan.problems[0] and "off the record" in lines(plan)[0] and plan.changes and on_record(b)["values"] == {}


def test_a_theme_whose_copy_waits_comes_off_the_record_with_a_line(tmp_path, with_theme):
    del with_theme.remote_files[f"{DOWNLOADED}/{THEME}/capabilities.xml"]
    in_workspace(tmp_path)
    b = handheld(tmp_path, with_theme, f"{themed()}, data_folder: Emulators/ES-DE")
    plan, outcomes = apply(b)
    assert any("off the record until the theme is back" in line for line in lines(plan)) and on_record(b)["values"] == {}
    assert Outcome(True, "esde: Theme and ThemeVariant of es_settings.xml off the record until the theme is back") in outcomes


def test_a_theme_that_went_takes_an_unfinished_write_of_its_keys_with_it(tmp_path, opened):
    path = f"{DOWNLOADED}/{THEME}/capabilities.xml"
    opened.remote_files[path] = MADE_UP

    def refuse(command):
        raise DeviceError("cp: denied")

    opened.on(f"cp {ES_SETTINGS}", refuse)
    b = handheld(tmp_path, opened, themed())
    apply(b)
    assert set(on_record(b)["begun"]) == {"Theme", "ThemeVariant"}
    del opened.remote_files[path]
    b = handheld(tmp_path, opened, themed())
    assert "off the record" in lines(apply(b)[0])[0] and on_record(b)["begun"] == {}


def test_a_theme_copied_while_the_settings_file_cannot_be_read_is_chosen_later(tmp_path, with_theme):
    del with_theme.remote_files[f"{DOWNLOADED}/{THEME}/capabilities.xml"]
    choose(with_theme, Theme="linear-es-de")
    in_workspace(tmp_path)
    config = f"{themed()}, {raw(ScraperRegion='us')}"
    held, with_theme.remote_files[ES_SETTINGS] = with_theme.remote_files[ES_SETTINGS], b"\xff\xfe broken"
    b = handheld(tmp_path, with_theme, config)
    apply(b)
    assert f"{BY_HAND}/{THEME}/capabilities.xml" in with_theme.remote_files and on_record(b)["values"] == {}
    with_theme.remote_files[ES_SETTINGS] = held
    apply(handheld(tmp_path, with_theme, config))
    assert has(with_theme, "Theme") == THEME and quiet(handheld(tmp_path, with_theme, config))


def test_a_theme_reap_cannot_read_for_now_keeps_its_record(tmp_path, with_theme):
    path = f"{DOWNLOADED}/{THEME}/capabilities.xml"
    choose(with_theme, ThemeVariant="grid")
    with_theme.remote_files[path] = b"<themeCapabilities>"
    b = handheld(tmp_path, with_theme, f"{themed()}, {raw(ScraperRegion='us')}")
    plan, _outcomes = apply(b)
    assert len(plan.problems) == 1 and [line.split()[3] for line in lines(plan)] == ["ScraperRegion"]
    with_theme.remote_files[path] = MADE_UP
    plan = plan_of(handheld(tmp_path, with_theme, themed()))
    assert plan.lines == [] and len(notes(plan)) == 1 and "ThemeVariant is 'grid'" in notes(plan)[0]


def test_a_choice_the_theme_hasnt_got_keeps_what_is_on_record(tmp_path, with_theme):
    choose(with_theme, ThemeVariant="grid")
    apply(handheld(tmp_path, with_theme, f"theme: {{name: {THEME}, variant: carousel}}, {raw(ScraperRegion='us')}"))
    assert has(with_theme, "ScraperRegion") == "us" and "ThemeVariant is 'grid'" in notes(plan_of(handheld(tmp_path, with_theme, themed())))[0]


# The file itself

def test_a_file_that_is_gone_holds_nothing_of_yours(tmp_path, opened):
    config = raw(ScraperRegion="us")
    apply(handheld(tmp_path, opened, config))
    del opened.remote_files[ES_SETTINGS]
    b = handheld(tmp_path, opened, config)
    plan, outcomes = apply(b)
    assert "set esde es_settings.xml ScraperRegion (absent) -> 'us' (apps.esde.raw)" in lines(plan)
    assert [each.pending for each in outcomes] == [True] and on_record(b)["values"] == {}
    opened.remote_files[ES_SETTINGS] = es(ScraperRegion="eu", InputSwapButtons="false")  # ES-DE made it again
    b = handheld(tmp_path, opened, config)
    assert lines(apply(b)[0]) == ["set esde es_settings.xml ScraperRegion 'eu' -> 'us' (apps.esde.raw)"] and quiet(handheld(tmp_path, opened, config))


@pytest.mark.parametrize("moved", [True, False])
def test_a_file_that_moved_keeps_its_record_and_a_new_one_elsewhere_has_none(tmp_path, opened, moved):
    config = raw(ScraperRegion="us")
    apply(handheld(tmp_path, opened, config))
    choose(opened, ScraperRegion="jp")
    new = f"{STORAGE}/Emulators/ES-DE/settings/es_settings.xml"
    opened.remote_files[new] = opened.remote_files.pop(ES_SETTINGS) if moved else es(ScraperRegion="jp", InputSwapButtons="false")
    opened.grant_table = opened.grant_table.replace("primary%3AES-DE", "primary%3AEmulators%2FES-DE")
    b = handheld(tmp_path, opened, f"{config}, data_folder: Emulators/ES-DE")
    plan, _outcomes = apply(b)
    assert ("ScraperRegion 'jp' -> 'us'" in " ".join(lines(plan))) is not moved and len(notes(plan)) == moved
    assert has(opened, "ScraperRegion", new) == ("jp" if moved else "us")


@pytest.mark.parametrize("out, granted", [(True, True), (True, False), (False, True)])
def test_a_file_on_a_card_that_is_out_keeps_its_record(tmp_path, opened, out, granted):
    config, card = raw(ScraperRegion="us"), "/storage/ABCD-1234"
    path = f"{card}/ES-DE/settings/es_settings.xml"
    opened.grant_table = opened.grant_table.replace("primary%3AES-DE", "ABCD-1234%3AES-DE")
    opened.remote_files[path] = opened.remote_files.pop(ES_SETTINGS)
    more = f"device: {{storage: {STORAGE}}}\n"
    apply(handheld(tmp_path, opened, config, more))
    assert on_record(handheld(tmp_path, opened, config, more), path)["values"] == {"ScraperRegion": "us"}
    del opened.remote_files[path]
    opened.remote_dirs -= {each for each in opened.remote_dirs if each.startswith(card)}
    if not out:
        opened.remote_files[f"{card}/a.txt"] = b""
    if not granted:
        opened.grant_table = ""
    for _run in range(2):
        b = handheld(tmp_path, opened, config, more)
        apply(b)
        files = b.run.state.data["kept"]["esde"]["files"]
        assert {where: record["values"] for where, record in files.items()} == {path: {"ScraperRegion": "us"} if out else {}}


def test_a_card_that_was_out_takes_nothing_off_the_record(tmp_path, opened):
    """ES-DE's data folder on a card, its theme there too, and an old copy of the folder on internal storage."""
    card, config = "/storage/ABCD-1234", f"{themed()}, {raw(ScraperRegion='us')}"
    path, theme = f"{card}/ES-DE/settings/es_settings.xml", f"{card}/ES-DE/themes/{THEME}/capabilities.xml"
    opened.grant_table = opened.grant_table.replace("primary%3AES-DE", "ABCD-1234%3AES-DE")
    opened.remote_files.update({path: opened.remote_files.pop(ES_SETTINGS), theme: MADE_UP})
    apply(handheld(tmp_path, opened, config))
    choose(opened, path, ScraperRegion="jp", ThemeVariant="grid")
    for old_copy in (False, True):
        out = {name: opened.remote_files.pop(name) for name in (path, theme)}
        opened.remote_dirs -= {each for each in opened.remote_dirs if each.startswith(card)}
        if old_copy:
            opened.remote_files[ES_SETTINGS] = es(ScraperRegion="eu", InputSwapButtons="false")
        for _run in range(2):
            b = handheld(tmp_path, opened, config)
            plan, _outcomes = apply(b)
            assert set(on_record(b, path)["values"]) == {"Theme", "ThemeVariant", "ScraperRegion"}
        if old_copy:  # it is held to the plan like any such file
            b = handheld(tmp_path, opened, f"{themed()}, {raw(ScraperRegion='us', StartupSystem='snes')}")
            plan = plan_of(b)
            choose(opened, ScraperRegion="wor")
            carry_out(b, plan)
            assert has(opened, "ScraperRegion") == "wor" and has(opened, "StartupSystem") == "snes"
        opened.remote_files.update(out)
        opened.remote_files.pop(ES_SETTINGS, None)
        plan, _outcomes = apply(handheld(tmp_path, opened, config))
        assert plan.lines == [] and len(notes(plan)) == 2 and has(opened, "ScraperRegion", path) == "jp" and has(opened, "ThemeVariant", path) == "grid"


@pytest.mark.parametrize("still_granted", [True, False])  # Android keeps a grant on a folder picked again elsewhere
def test_a_card_given_up_for_internal_storage_isnt_waited_for(tmp_path, opened, still_granted):
    card, config = "/storage/ABCD-1234", raw(ScraperRegion="us")
    path, before = f"{card}/ES-DE/settings/es_settings.xml", opened.grant_table
    opened.grant_table = before.replace("primary%3AES-DE", "ABCD-1234%3AES-DE")
    opened.remote_files[path] = opened.remote_files.pop(ES_SETTINGS)
    apply(handheld(tmp_path, opened, config))
    opened.remote_files[ES_SETTINGS] = opened.remote_files.pop(path)  # the folder copied over, picked in ES-DE, and the card thrown away
    opened.remote_dirs -= {each for each in opened.remote_dirs if each.startswith(card)}
    opened.grant_table = before + (f"    UriPermission{{5e6f {TREE}ABCD-1234%3AES-DE [user 0]}}\n" if still_granted else "")
    choose(opened, ScraperRegion="jp")
    for chosen in ("jp", "wor"):
        choose(opened, ScraperRegion=chosen)
        plan, _outcomes = apply(handheld(tmp_path, opened, config))
        assert plan.lines == [] and len(notes(plan)) == 1 and has(opened, "ScraperRegion") == chosen


def test_of_two_files_that_are_elsewhere_now_the_last_on_record_counts(tmp_path, opened):
    config = raw(ScraperRegion="us")
    b = handheld(tmp_path, opened, config)
    apply(b)
    files = b.run.state.data["kept"]["esde"]["files"]
    last = files.pop(ES_SETTINGS)
    for card, at, value in (("AAAA-1111", "2026-01-01", "wor"), ("BBBB-2222", "2027-01-01", "us"), ("CCCC-3333", "2026-06-01", "wor")):
        files[f"/storage/{card}/ES-DE/settings/es_settings.xml"] = {**last, "at": at, "values": {"ScraperRegion": value}}
    b.run.state.save()
    choose(opened, ScraperRegion="jp")
    b = handheld(tmp_path, opened, f"{config[:-2]}, StartupSystem: snes}}}}")
    assert len(notes(apply(b)[0])) == 1 and len(b.run.state.data["kept"]["esde"]["files"]) == 4  # each card may come back


CARD, NEW_CARD = "/storage/ABCD-1234", "/storage/9999-AAAA"


def on(dev, folder, held=None, gone=None):
    """ES-DE's data folder picked at `folder`, with the settings file `held` there, and the card `gone` out of the device."""
    volume, _, path = folder.removeprefix("/storage/").partition("/")
    tree = f"primary%3A{path.removeprefix('0/')}" if volume == "emulated" else f"{volume}%3A{path}"
    dev.grant_table = re.sub(r"1a2b \S+", f"1a2b {TREE}{tree.replace('/', '%2F')}", dev.grant_table)
    for card in [gone] if gone else []:
        dev.remote_files = {name: data for name, data in dev.remote_files.items() if not name.startswith(card)}
        dev.remote_dirs -= {each for each in dev.remote_dirs if each.startswith(card)}
    settings = f"{folder}/settings/es_settings.xml"
    if held is not None:
        dev.remote_files[settings] = held
    return settings


def test_settings_made_afresh_on_a_new_card_are_written_once_the_file_was_removed(tmp_path, opened):
    config, fresh = raw(ScraperRegion="us"), es(ScraperRegion="eu", InputSwapButtons="false")
    on(opened, f"{CARD}/ES-DE", opened.remote_files.pop(ES_SETTINGS))
    apply(handheld(tmp_path, opened, config))
    path = on(opened, f"{NEW_CARD}/ES-DE", fresh, gone=CARD)
    assert len(notes(apply(handheld(tmp_path, opened, config))[0])) == 1
    del opened.remote_files[path]
    opened.remote_files[f"{NEW_CARD}/a.txt"] = b""
    apply(handheld(tmp_path, opened, config))
    opened.remote_files[path] = fresh
    apply(handheld(tmp_path, opened, config))
    assert has(opened, "ScraperRegion", path) == "us"


def test_a_card_long_gone_isnt_where_a_new_folder_came_from(tmp_path, opened, monkeypatch):
    times = iter(f"2027-01-01T00:{minute:02}:00+00:00" for minute in range(60))
    monkeypatch.setattr(state_module, "now", lambda: next(times))
    config, fresh = raw(ScraperRegion="us"), es(ScraperRegion="eu", InputSwapButtons="false")
    on(opened, f"{CARD}/ES-DE", opened.remote_files.pop(ES_SETTINGS))
    apply(handheld(tmp_path, opened, config))
    on(opened, f"{STORAGE}/ES-DE", fresh, gone=CARD)
    apply(handheld(tmp_path, opened, raw(ScraperRegion="wor")))
    apply(handheld(tmp_path, opened, config))  # on record here too, and later
    path = on(opened, f"{STORAGE}/Games/ES-DE", fresh)  # the old folder is still there
    b = handheld(tmp_path, opened, f"{config}, data_folder: Games/ES-DE")
    apply(b)
    assert has(opened, "ScraperRegion", path) == "us"
    on(opened, f"{STORAGE}/ES-DE")  # back in the folder before, tuned there, and then moved by hand
    choose(opened, ScraperRegion="jp")
    moved = on(opened, f"{STORAGE}/Third/ES-DE", opened.remote_files.pop(ES_SETTINGS))
    plan, _outcomes = apply(handheld(tmp_path, opened, f"{config}, data_folder: Third/ES-DE"))
    assert len(notes(plan)) == 1 and has(opened, "ScraperRegion", moved) == "jp"


def test_a_path_by_another_of_its_names_is_the_same_file(tmp_path, opened):
    config = raw(ScraperRegion="us")
    b = handheld(tmp_path, opened, config)
    apply(b)
    files = b.run.state.data["kept"]["esde"]["files"]
    files["/sdcard/ES-DE/settings/es_settings.xml"] = files.pop(ES_SETTINGS)
    b.run.state.save()
    opened.remote_files["/sdcard/ES-DE/settings/es_settings.xml"] = opened.remote_files[ES_SETTINGS]
    choose(opened, ScraperRegion="jp")
    b = handheld(tmp_path, opened, config)
    assert len(notes(plan_of(b))) == 1
    b = handheld(tmp_path, opened, raw(ScraperRegion="wor"))
    apply(b)  # by the path's own name from now on
    choose(opened, ScraperRegion="jp")
    assert len(notes(plan_of(handheld(tmp_path, opened, raw(ScraperRegion="wor"))))) == 1


def test_a_file_reap_moves_with_its_folder_keeps_its_record(tmp_path, opened):
    config = raw(ScraperRegion="us")
    apply(handheld(tmp_path, opened, config))
    choose(opened, ScraperRegion="jp")
    moved, step = f"{config}, data_folder: Emulators/ES-DE", SettingsStep(apps=APPS, move_files=True)
    new = f"{STORAGE}/Emulators/ES-DE/settings/es_settings.xml"
    for _run in range(2):  # before the pick
        apply(handheld(tmp_path, opened, moved, step=step))
    assert new in opened.remote_files and ES_SETTINGS not in opened.remote_files
    opened.grant_table = opened.grant_table.replace("primary%3AES-DE", "primary%3AEmulators%2FES-DE")
    b = handheld(tmp_path, opened, moved, step=step)
    plan, _outcomes = apply(b)
    assert len(notes(plan)) == 1 and has(opened, "ScraperRegion", new) == "jp"
    assert on_record(b) == {} and on_record(b, new)["values"] == {"ScraperRegion": "us"}


def test_a_folder_es_de_goes_back_to_has_its_record_still(tmp_path, opened):
    config, new = raw(ScraperRegion="us"), f"{STORAGE}/Emulators/ES-DE/settings/es_settings.xml"
    apply(handheld(tmp_path, opened, config))
    choose(opened, ScraperRegion="jp")
    grants = opened.grant_table
    opened.remote_files[new] = es(InputSwapButtons="false")
    opened.grant_table = grants.replace("primary%3AES-DE", "primary%3AEmulators%2FES-DE")
    apply(handheld(tmp_path, opened, f"{config}, data_folder: Emulators/ES-DE"))
    assert has(opened, "ScraperRegion", new) == "us"
    opened.grant_table = grants
    assert len(notes(plan_of(handheld(tmp_path, opened, f"{config}, data_folder: ES-DE")))) == 1


def test_a_reinstalled_es_de_has_no_record(tmp_path, opened):
    config = raw(ScraperRegion="us")
    apply(handheld(tmp_path, opened, config))
    choose(opened, ScraperRegion="jp")
    install(opened, ESDE, 34, "3.5.0", uid=10140, requested=(MANAGE,), first_install="2027-01-01 09:00:00")
    assert "ScraperRegion 'jp' -> 'us'" in lines(plan_of(handheld(tmp_path, opened, config)))[0]


# Between plan and apply

def test_a_key_that_comes_up_after_the_plan_isnt_written(tmp_path, opened):
    config = raw(ScraperRegion="us", StartupSystem="snes")
    opened.remote_files[ES_SETTINGS] = es(ScraperRegion="us", InputSwapButtons="false")
    b = handheld(tmp_path, opened, config)
    plan = plan_of(b)
    choose(opened, ScraperRegion="jp")  # not on record yet
    assert carry_out(b, plan) == [Outcome(False, "esde: es_settings.xml ScraperRegion: not in the plan; run plan again"),
                                  Outcome(True, "esde: wrote 1 key in es_settings.xml")]
    assert has(opened, "ScraperRegion") == "jp" and has(opened, "StartupSystem") == "snes"


def test_no_kind_of_key_is_written_unlisted(tmp_path, opened):
    config = raw(ScraperRegion="us", MediaDirectory=f"{STORAGE}/media", VSync="false")
    opened.remote_files[ES_SETTINGS] = es(MediaDirectory=f"{STORAGE}/media", VSync="false")
    b = handheld(tmp_path, opened, config)
    plan = plan_of(b)
    choose(opened, MediaDirectory=f"{STORAGE}/other", VSync="true")
    assert [each.message for each in carry_out(b, plan) if not each.ok] == [
        f"esde: es_settings.xml {key}: not in the plan; run plan again" for key in ("MediaDirectory", "VSync")]
    assert has(opened, "VSync") == "true" and has(opened, "ScraperRegion") == "us"


@pytest.mark.parametrize("region", ["eu", "wor"])
def test_a_file_gone_since_the_plan_is_only_said_to_be_gone(tmp_path, opened, region):
    opened.remote_files[ES_SETTINGS] = es(ScraperRegion=region, InputSwapButtons="false")
    b = handheld(tmp_path, opened, raw(ScraperRegion="us"))
    plan = plan_of(b)
    del opened.remote_files[ES_SETTINGS]
    [outcome] = carry_out(b, plan)
    assert outcome.pending and "doesn't exist yet" in outcome.message


def test_a_number_in_another_form_since_the_plan_is_no_change(tmp_path, opened):
    opened.remote_files[ES_SETTINGS] = es(ScreensaverTimer="0120000", InputSwapButtons="false")
    b = handheld(tmp_path, opened, raw(ScreensaverTimer="60000"))
    plan = plan_of(b)
    choose(opened, ScreensaverTimer="120000")
    assert all(each.ok for each in carry_out(b, plan)) and has(opened, "ScreensaverTimer") == "60000"


def test_a_file_plan_listed_nothing_for_is_refused_as_one(tmp_path, opened):
    opened.remote_files[ES_SETTINGS] = es(ScraperRegion="us", InputSwapButtons="false")
    b = handheld(tmp_path, opened, raw(ScraperRegion="us"))
    plan = plan_of(b)
    choose(opened, ScraperRegion="jp")
    assert carry_out(b, plan) == [Outcome(False, "esde: es_settings.xml: not in the plan; run plan again")] and has(opened, "ScraperRegion") == "jp"


def test_es_de_opened_between_plan_and_apply_has_its_keys_written(tmp_path, opened):
    del opened.remote_files[ES_SETTINGS]
    b = handheld(tmp_path, opened, raw(ScraperRegion="us"))
    plan = plan_of(b)
    opened.remote_files[ES_SETTINGS] = es(ScraperRegion="eu", InputSwapButtons="false")
    assert all(each.ok for each in carry_out(b, plan)) and has(opened, "ScraperRegion") == "us"
    del opened.remote_files[ES_SETTINGS]
    plan = plan_of(b)
    opened.remote_files[ES_SETTINGS] = es(ScraperRegion="jp", InputSwapButtons="false")  # and a region chosen there
    assert not all(each.ok for each in carry_out(b, plan)) and has(opened, "ScraperRegion") == "jp"


@pytest.mark.parametrize("config, key, chosen", [
    (raw(ScraperRegion="us"), "ScraperRegion", "jp"), ("settings: {controls: {layout: nintendo}}", "StartupSystem", "snes"),
])
def test_a_key_plan_showed_with_another_value_isnt_written(tmp_path, opened, config, key, chosen):
    b = handheld(tmp_path, opened, config)
    plan = plan_of(b)
    choose(opened, **{key: chosen})
    outcomes = carry_out(b, plan)
    if key == "ScraperRegion":
        assert outcomes == [Outcome(False, f"esde: es_settings.xml ScraperRegion wasn't written: {PLAN_AGAIN}")]
    else:  # a key your config says nothing of stops nothing
        assert outcomes == [Outcome(True, "esde: wrote 1 key in es_settings.xml")]
    assert has(opened, key) == chosen


def test_a_built_in_value_plan_listed_is_left_where_you_chose_another_since(tmp_path, opened):
    apply(handheld(tmp_path, opened, "settings: {controls: {layout: nintendo}}, " + raw(StartupSystem="snes")))
    b = handheld(tmp_path, opened)
    plan = plan_of(b)
    assert "InputSwapButtons 'true' -> 'false'" in lines(plan)[0]
    opened.remote_files[ES_SETTINGS] = es(InputSwapButtons="false")  # the one you want: nothing wrong
    assert all(each.ok for each in carry_out(b, plan))


def test_a_key_plan_listed_that_reap_now_leaves_is_said_to_have_changed():
    change = KeyChange(CFG_NAME, ("InputSwapButtons",), "true", "controls.layout", yours=False)
    planned_ = FileWork(CFG_NAME, ES_SETTINGS, "es_settings_xml", [change], True, kept=KeptKeys({change.key: "false"}))
    now = KeptFile(CFG_NAME, ES_SETTINGS, left={"InputSwapButtons"})
    facts = APPS.stored("esde").facts
    assert held_to_plan([], [planned_], [now], facts) == ([], [], ["es_settings.xml InputSwapButtons"])
    assert held_to_plan([], [planned_], [KeptFile(CFG_NAME, ES_SETTINGS)], facts) == ([], [], [])  # as wanted by now


@pytest.mark.parametrize("before, closed, key, wanted", [
    ({}, {"ScraperRegion": "eu"}, "ScraperRegion", "us"), ({"ScraperRegion": "eu"}, {}, "ScraperRegion", "us"),  # its default, with a line and without
    ({"ScreensaverTimer": "0120000"}, {"ScreensaverTimer": "120000"}, "ScreensaverTimer", "60000"),
])
def test_a_value_es_de_writes_another_way_as_it_closes_is_no_change(tmp_path, opened, before, closed, key, wanted):
    def closing(command):
        opened.remote_files[ES_SETTINGS] = es(InputSwapButtons="false", **closed)
        return ""

    opened.remote_files[ES_SETTINGS] = es(InputSwapButtons="false", **before)
    opened.on(f"am force-stop {ESDE}", closing)
    assert all(each.ok for each in apply(handheld(tmp_path, opened, raw(**{key: wanted})))[1]) and has(opened, key) == wanted


def test_a_key_held_back_stops_no_other_as_es_de_closes(tmp_path, opened):
    opened.remote_files[ES_SETTINGS] = es(ScraperRegion="us", InputSwapButtons="false")
    b = handheld(tmp_path, opened, raw(ScraperRegion="us", StartupSystem="snes"))
    plan = plan_of(b)
    choose(opened, ScraperRegion="jp")
    opened.on(f"am force-stop {ESDE}", lambda command: choose(opened, ScraperRegion="wor") or "")
    assert [each.ok for each in carry_out(b, plan)] == [False, True]
    assert has(opened, "ScraperRegion") == "wor" and has(opened, "StartupSystem") == "snes"


def test_a_key_es_de_saves_as_it_closes_isnt_written_over(tmp_path, opened):
    def closing(command):
        choose(opened, ScraperRegion="jp")
        return ""

    opened.on(f"am force-stop {ESDE}", closing)
    b = handheld(tmp_path, opened, raw(ScraperRegion="us"))
    _plan, outcomes = apply(b)
    assert outcomes == [Outcome(False, "esde: es_settings.xml: ScraperRegion changed on the device since it was read; run plan again")]
    assert has(opened, "ScraperRegion") == "jp" and on_record(b) == {}


# A write that fails

def test_a_write_the_device_refuses_is_listed_again(tmp_path, opened):
    def refuse(command):
        raise DeviceError("cp: denied")

    opened.on(f"cp {ES_SETTINGS}", refuse)
    b = handheld(tmp_path, opened, raw(ScraperRegion="us"))
    assert [each.ok for each in apply(b)[1]] == [False] and on_record(b)["begun"] == {"ScraperRegion": ["eu", "us", True]}
    opened._handlers = [each for each in opened._handlers if not each[0].startswith("cp ")]
    b = handheld(tmp_path, opened, raw(ScraperRegion="us"))
    assert len(lines(apply(b)[0])) == 1 and on_record(b)["begun"] == {} and quiet(handheld(tmp_path, opened, raw(ScraperRegion="us")))


def test_a_write_that_landed_unconfirmed_isnt_repeated_over_a_change(tmp_path, opened):
    opened.remote_files[ES_SETTINGS] = es(ScraperRegion="wor", InputSwapButtons="false")
    def lost(command):
        raise DeviceError("no device")

    opened.on(f"rm -f {ES_SETTINGS}", lost)
    assert not apply(handheld(tmp_path, opened, raw(ScraperRegion="us")))[1][0].ok and has(opened, "ScraperRegion") == "us"
    opened._handlers = [each for each in opened._handlers if not each[0].startswith("rm -f ")]
    assert [line.split()[0] for line in lines(plan_of(handheld(tmp_path, opened, raw(ScraperRegion="us"))))] == ["remove", "record"]
    for chosen in ({"ScraperRegion": "jp"}, {}):  # another, or its default, with no line for it
        opened.remote_files[ES_SETTINGS] = es(InputSwapButtons="false", **chosen)
        plan = plan_of(handheld(tmp_path, opened, raw(ScraperRegion="us")))
        assert [line.split()[0] for line in lines(plan)] == ["remove"] and len(notes(plan)) == 1


def test_a_write_that_never_landed_is_forgotten_once_the_config_goes_back(tmp_path, opened):
    apply(handheld(tmp_path, opened, raw(ScraperRegion="us")))

    def refuse(command):
        raise DeviceError("cp: denied")

    opened.on(f"cp {ES_SETTINGS}", refuse)
    apply(handheld(tmp_path, opened, raw(ScraperRegion="jp")))
    opened._handlers = [each for each in opened._handlers if not each[0].startswith("cp ")]
    b = handheld(tmp_path, opened, raw(ScraperRegion="us"))
    assert [line.split()[0] for line in lines(apply(b)[0])] == ["record"] and on_record(b)["begun"] == {}
    choose(opened, ScraperRegion="jp")  # the very value of that write, chosen on the device
    plan = plan_of(handheld(tmp_path, opened, raw(ScraperRegion="us")))
    assert plan.lines == [] and len(notes(plan)) == 1


def test_a_file_reap_cannot_read_keeps_its_record(tmp_path, opened):
    config = raw(ScraperRegion="us")
    apply(handheld(tmp_path, opened, config))
    choose(opened, ScraperRegion="jp")
    held = opened.remote_files[ES_SETTINGS]
    opened.remote_files[ES_SETTINGS] = b"\xff\xfe broken"
    b = handheld(tmp_path, opened, config)
    plan, _outcomes = apply(b)
    assert plan.failed and on_record(b)["values"] == {"ScraperRegion": "us"}
    opened.remote_files[ES_SETTINGS] = held
    assert len(notes(plan_of(handheld(tmp_path, opened, config)))) == 1
