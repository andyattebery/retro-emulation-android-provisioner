"""An account from `accounts.<name>` to an app's settings file, on a simulated device (docs/topics/writing.md#an-account). Every value is made
up; MINE is the config's and THEIRS the device's."""

import json
import shutil
from dataclasses import replace

import pytest

from reap.appdata import Apps, KeyRef, data_dir
from reap.run import Outcome
from reap.settings.accounts import accounts_wanted
from reap.settings.step import SettingsStep
from reap.settings.wanted import KeyChange, Note
from tests.test_settings_raw import secrets
from tests.test_settings_step import CFG, CFG_PATH, ES_SETTINGS, ESDE, MANAGE, SNES, bench, nova_bench, original_of, planned
from tests.test_settings_theme import changes, opened  # noqa: F401, a fixture

NAME, PASSWORD = "ScraperUsernameScreenScraper", "ScraperPasswordScreenScraper"
MINE, THEIRS = ("zqMYNAMEzq", "zqMYWORDzq"), ("zqTHEIRNAMEzq", "zqTHEIRWORDzq")
BOTH = {"username": "secret:name", "password": "secret:word"}
WHY = "(accounts.screenscraper)"


def holding(*values):
    """ES-DE's file with these for the user name and the password; None for a key that isn't there."""
    lines = [f'<string name="{key}" value="{value}" />\n' for key, value in zip((NAME, PASSWORD), values) if value is not None]
    return ('<?xml version="1.0"?>\n<bool name="InputSwapButtons" value="false" />\n' + "".join(lines)).encode()


def run(tmp_path, dev, parts, raw=None, more="", outcome="unchanged"):
    secrets(tmp_path, name=MINE[0], word=MINE[1])
    esde = {"raw": {"es_settings.xml": raw}} if raw else {}
    config = f"accounts: {{screenscraper: {json.dumps(parts)}}}\napps: {{obtainium: {{install: false}}, esde: {json.dumps(esde)}}}\n{more}"
    b = bench(tmp_path, dev, [planned(tmp_path, "esde", ESDE, outcome=outcome, target_sdk=34, permissions=(MANAGE,))], config=config)
    b.plan = b.step.plan(b.run, b.earlier)
    return b


@pytest.mark.parametrize("held, lines", [
    ((None, None), {NAME: "(absent)", PASSWORD: "(absent)"}), (("", ""), {NAME: "(empty)", PASSWORD: "(empty)"}),
    (THEIRS, {NAME: "(another)", PASSWORD: "(another)"}), ((MINE[0], THEIRS[1]), {PASSWORD: "(another)"}), (MINE, {}),
])
def test_what_the_device_has_is_told_from_the_configs_and_a_second_plan_is_quiet(tmp_path, opened, held, lines):  # noqa: F811
    opened.remote_files[ES_SETTINGS] = holding(*held)
    b = run(tmp_path, opened, BOTH)
    assert b.plan.problems == [] and b.plan.notes == [] and b.plan.asked == []
    assert changes(b.plan) == {key: f"{left} -> (secret)   {WHY}" for key, left in lines.items()} and b.plan.changes == bool(lines)
    b.step.apply(b.run, b.plan, b.earlier)
    assert opened.remote_files[ES_SETTINGS] == holding(*MINE)
    again = run(tmp_path, opened, BOTH).plan
    assert again.lines == [] and not again.changes


@pytest.mark.parametrize("config", ["{}", "{username: none, password: none}"])
def test_an_account_typed_in_on_the_device_stays_where_the_config_names_none(tmp_path, opened, config):  # noqa: F811
    opened.remote_files[ES_SETTINGS] = holding(*THEIRS)
    accounts = "" if config == "{}" else f"accounts: {{screenscraper: {config}}}\n"
    b = bench(tmp_path, opened, [planned(tmp_path, "esde", ESDE, target_sdk=34, permissions=(MANAGE,))], config=accounts + "apps: {esde: {install: true}}\n")
    assert b.step.plan(b.run, b.earlier).lines == []


def test_the_original_kept_has_neither_value(tmp_path, opened):  # noqa: F811
    opened.remote_files[ES_SETTINGS] = holding(*THEIRS)
    b = run(tmp_path, opened, BOTH)
    assert b.step.apply(b.run, b.plan, b.earlier) == [Outcome(True, "esde: wrote 2 keys in es_settings.xml")]
    assert original_of(b, ESDE, ES_SETTINGS).read_bytes() == holding("", "")


def test_any_text_comes_back_as_it_was_written(tmp_path, opened):  # noqa: F811
    b = run(tmp_path, opened, BOTH)
    (tmp_path / "secrets.yaml").write_text("name: 'zq Näme 名前 🎮 zq'\nword: '<&>\"''zq'\n", encoding="utf-8")
    plan = SettingsStep().plan(b.run, b.earlier)
    assert plan.problems == [] and SettingsStep().apply(b.run, plan, b.earlier)[-1].ok
    assert "zq Näme 名前 🎮 zq".encode() in opened.remote_files[ES_SETTINGS]
    assert SettingsStep().plan(b.run, b.earlier).lines == []


def test_where_a_part_cant_be_had_neither_is_written_and_the_rest_is(tmp_path, opened):  # noqa: F811
    opened.remote_files[ES_SETTINGS] = holding(*THEIRS)
    b = run(tmp_path, opened, {**BOTH, "password": "secret:gone"}, raw={"ScraperRegion": "us"})
    problem = "esde: accounts.screenscraper.password: secrets.yaml has no gone"
    assert b.plan.failed and b.plan.problems == [problem] and set(changes(b.plan)) == {"ScraperRegion"}
    outcomes = b.step.apply(b.run, b.plan, b.earlier)
    assert outcomes == [Outcome(False, problem), Outcome(True, "esde: wrote 1 key in es_settings.xml")]
    assert all(value.encode() in opened.remote_files[ES_SETTINGS] for value in THEIRS)


def test_each_part_that_cant_be_had_is_told(tmp_path, opened):  # noqa: F811
    plan = run(tmp_path, opened, {"username": "secret:gone", "password": "secret:gone_too"}).plan
    assert plan.problems == [
        "esde: accounts.screenscraper.username: secrets.yaml has no gone", "esde: accounts.screenscraper.password: secrets.yaml has no gone_too",
    ]


def test_a_value_the_file_cant_hold_is_a_problem_that_doesnt_say_it(tmp_path, opened):  # noqa: F811
    opened.remote_files[ES_SETTINGS] = holding(*THEIRS)
    b = run(tmp_path, opened, BOTH)
    secrets(tmp_path, name=MINE[0], word=f"{MINE[1]}\nx")
    plan = SettingsStep().plan(b.run, b.earlier)
    assert plan.problems == ["esde: accounts.screenscraper.password: a value on a line format can't hold a line break"] and plan.lines == []


def test_an_apps_own_key_goes_before_the_account_and_its_part_is_looked_up_nowhere(tmp_path, opened):  # noqa: F811
    opened.remote_files[ES_SETTINGS] = holding(*THEIRS)
    b = run(tmp_path, opened, {**BOTH, "username": "secret:gone"}, raw={NAME: "secret:word"})
    assert b.plan.problems == [] and b.plan.notes == [f"esde accounts.screenscraper: apps.esde.raw sets {NAME} instead"]
    assert changes(b.plan) == {NAME: "(another) -> (secret)   (apps.esde.raw)", PASSWORD: f"(another) -> (secret)   {WHY}"}
    b.step.apply(b.run, b.plan, b.earlier)
    assert opened.remote_files[ES_SETTINGS] == holding(MINE[1], MINE[1])


@pytest.mark.parametrize("key", [NAME, PASSWORD])
def test_an_apps_own_key_that_says_none_keeps_the_whole_account_back(tmp_path, opened, key):  # noqa: F811
    opened.remote_files[ES_SETTINGS] = holding(*THEIRS)
    plan = run(tmp_path, opened, BOTH, raw={key: "none"}).plan  # else the device would have one's name and the other's password
    assert plan.lines == [] and plan.problems == []
    assert plan.notes == [f"esde accounts.screenscraper: no part is written, since apps.esde.raw leaves {key} as esde has it"]


def test_no_part_goes_with_an_apps_own_key_that_cant_be_had(tmp_path, opened):  # noqa: F811
    opened.remote_files[ES_SETTINGS] = holding(*THEIRS)
    plan = run(tmp_path, opened, BOTH, raw={NAME: "secret:gone"}).plan
    assert plan.problems == [f"esde: apps.esde.raw.es_settings.xml.{NAME}: secrets.yaml has no gone"] and plan.lines == [] and plan.notes == []
    told = run(tmp_path, opened, {**BOTH, "password": "secret:gone"}, raw={NAME: "secret:word"}).plan  # the other way round: the own key is written
    assert set(changes(told)) == {NAME} and told.notes == [f"esde accounts.screenscraper: apps.esde.raw sets {NAME} instead"]


def test_a_profile_may_name_another_account_or_none(tmp_path, opened):  # noqa: F811
    opened.remote_files[ES_SETTINGS] = holding(*THEIRS)

    def profile(parts):
        return f"profiles: [{{name: mine, match: {{serial: {opened.props['ro.serialno']}}}, accounts: {{screenscraper: {json.dumps(parts)}}}}}]\n"

    gone = {"username": "secret:gone", "password": "secret:gone"}
    assert run(tmp_path, opened, gone, more=profile({"username": "none", "password": "none"})).plan.lines == []
    assert set(changes(run(tmp_path, opened, gone, more=profile(BOTH)).plan)) == {NAME, PASSWORD}


def test_it_reaches_only_the_app_that_has_it(tmp_path):
    b = nova_bench(tmp_path, config=f"accounts: {{screenscraper: {json.dumps(BOTH)}}}\n" + SNES)
    plan = b.step.plan(b.run, b.earlier)  # RetroArch alone: nothing is looked up, and there is no secrets.yaml to look in
    assert plan.problems == [] and not any("account" in text or "screenscraper" in text for text in [*plan.notes, *plan.lines])


def test_another_apps_account_is_one_more_block(tmp_path):
    """Made up for the test: a block alone brings an account to another app, in another file's format."""
    shutil.copytree(data_dir(), tmp_path / "data")
    block = {"made_up": {part: {"file": "retroarch.cfg", "key": f"cheevos_{part}"} for part in ("username", "password")}}
    with (tmp_path / "data" / "apps" / "retroarch.yaml").open("a", encoding="utf-8") as file:
        file.write(f"\naccounts: {json.dumps(block)}\n")
    secrets(tmp_path, name=MINE[0], word=MINE[1])
    b = nova_bench(tmp_path)
    b.run.values["accounts"] = {"made_up": BOTH}
    b.step = SettingsStep(Apps(tmp_path / "data" / "apps"))
    b.dev.remote_files[CFG_PATH] = CFG
    plan = b.step.plan(b.run, b.earlier)
    assert changes(plan)["cheevos_password"] == "(absent) -> (secret)   (accounts.made_up)"
    b.step.apply(b.run, plan, b.earlier)
    assert f'cheevos_username = "{MINE[0]}"\ncheevos_password = "{MINE[1]}"\n'.encode() in b.dev.remote_files[CFG_PATH]


def test_a_key_in_a_section_is_told_from_one_of_the_same_name_elsewhere():
    """Made up for the test, in PPSSPP's file, whose keys have a section."""
    stored = Apps().stored("ppsspp")
    user = KeyRef("ppsspp.ini", ("Achievements", "AchievementsUserName"))
    mapping = replace(Apps().mapping("ppsspp"), accounts={"made_up": {"username": user}})

    def wanted(raw):
        return accounts_wanted("ppsspp", mapping, stored, {"made_up": {"username": "secret:name"}}, raw, raw, lambda value: MINE[0])

    asked = ([KeyChange("ppsspp.ini", user.key, MINE[0], "accounts.made_up", why="accounts.made_up")], [])
    for raw in ({}, {"ppsspp.ini": {"General": {"AchievementsUserName": "x"}}}, {"ppsspp.ini": {"Achievements": "x"}}):
        assert wanted(raw) == asked
    note = Note("ppsspp accounts.made_up: apps.ppsspp.raw sets Achievements/AchievementsUserName instead")
    assert wanted({"ppsspp.ini": {"Achievements": {"AchievementsUserName": "x"}}}) == ([note], [])


def test_before_es_de_was_ever_opened_its_lines_wait_for_the_file(tmp_path, opened):  # noqa: F811
    del opened.remote_files[ES_SETTINGS]
    b = run(tmp_path, opened, BOTH)
    got = changes(b.plan)
    assert got[NAME] == got[PASSWORD] == f"(absent) -> (secret)   {WHY}"
    outcomes = b.step.apply(b.run, b.plan, b.earlier)
    assert outcomes and all(each.pending for each in outcomes) and ES_SETTINGS not in opened.remote_files
