import re

import pytest

from reap.appdata import (
    Alternative, Apps, Build, Facts, Key, ListRule, Mover, Place, Source, StoredScan, load_settings, save_stored,
)
from reap.config.builtin import load_builtin
from reap.config.library import library_of
from reap.config.paths import absolute
from reap.config.resolve import resolve
from reap.config.user import load_user
from reap.config.validate import check_chipsets, check_system_sets, is_package_name, validate_layer, validate_resolved
from reap.device.facts import read_facts
from reap.errors import ConfigError
from tests.fakes import FakeDevice
from tests.test_appdata import FACTS, NOVA_CONTROLLER, NOVA_SCREEN

IDS = {"nintendo_snes", "nintendo_ds"}


def problems(data, **kwargs):
    with pytest.raises(ConfigError) as info:
        validate_layer(data, "config.yaml", user=True, system_ids=IDS, **kwargs)
    return str(info.value)


def test_a_valid_user_layer_passes():
    validate_layer(
        {
            "pack": {"version": "latest"},
            "systems": {"nintendo_snes": {"enabled": True}},
            "apps": {"moonlight": {"pack_id": "com.limelight", "install": True}},
            "profiles": [{"name": "thor", "match": {"model": "TestThor"}, "systems": {"nintendo_ds": {"enabled": True}}}],
        },
        "config.yaml",
        user=True,
        system_ids=IDS,
    )


def test_unknown_keys_suggest_the_closest():
    message = problems({"systems": {"nintendo_snes": {"emulater": "retroarch"}}})
    assert "unknown key `emulater` (did you mean `emulator`?)" in message


def test_obtainium_install_is_an_unknown_key_that_names_apps_obtainium_install():
    message = problems({
        "obtainium": {"install": False},
        "profiles": [{"name": "a", "match": {"model": "M"}, "obtainium": {"install": False}}],
    })
    assert "\n  obtainium: unknown key `install` (did you mean `apps.obtainium.install`?)" in message
    assert "profiles[0].obtainium: unknown key `install` (did you mean `apps.obtainium.install`?)" in message


MADE_UP = "ghp_zqMARKEDzq00000000000000000000000000"  # as long as GitHub's own


def test_obtainiums_token_takes_a_secrets_forms_and_refuses_the_token_itself():
    for form in ("secret:obtainium_github_token", "secret:github_pat_for_obtainium_on_my_handheld", "secret:ghp_ObtainiumOnMyHandhelds", "env:A_TOKEN",
                 "command:pass show tokens/github_pat_obtainium_on_handhelds", "none"):
        validate_layer({"obtainium": {"github_token": form}, "profiles": [{"name": "a", "match": {"model": "M"}, "obtainium": {"github_token": form}}]},
                       "config.yaml", user=True, system_ids=IDS)
    pat = f"github_pat_{MADE_UP[4:]}"
    for written in (MADE_UP, f"secret:{MADE_UP}", f"env:{pat}", f"command:echo {pat}", {"secret": MADE_UP}, 1234):
        message = problems({"obtainium": {"github_token": written}, "profiles": [{"name": "a", "match": {"model": "M"}, "obtainium": {"github_token": written}}]})
        for path in ("obtainium", "profiles[0].obtainium"):
            assert f"{path}.github_token: this key is a secret, so its value can't be in this file" in message
        assert "zqMARKEDzq" not in message and "1234" not in message


@pytest.mark.parametrize("written", [
    "{github_token:T}", "{github_token: , T: x}", "{github_token, T}", "{T}", "T", "{github_token=T: x}", "{github_token: *T}", "{github_token: !T x}",
    "[github_token, T]", "\n  github_token:\n    T", "\n  import: true\n    T", "{github_token: secret: T}", "{github_token: {secret: T}}",
    "{github_token T: x}", "{T: secret:x}", "{T:github_token}", "{T=: x}", "{github_token: '', T: x}", "{}\nT: x", "{}\napps: {obtainium: {T: x}}",
    "{}\napps: {T: x}", "{}\ncores: {T: x}", "{}\nshaders: {T: x}", "{}\nlibrary: {T: x}", "{}\npack: {T: x}", "{}\nupdates: {T: x}",
])
def test_a_slip_with_obtainiums_token_never_prints_it(tmp_path, written):
    path = tmp_path / "config.yaml"
    path.write_text(f"obtainium: {written}\n".replace("T", MADE_UP), encoding="utf-8")
    with pytest.raises(ConfigError) as info:
        load_user(path, IDS)
    assert "zqMARKEDzq" not in str(info.value)


def test_a_token_reap_writes_in_capitals_is_told_too():
    """A part number given to two families is named in the error, in capitals."""
    with pytest.raises(ConfigError) as info:
        check_chipsets({"a": {"soc_models": [MADE_UP]}, "b": {"soc_models": [MADE_UP]}})
    assert "(a GitHub token) is listed in both `a` and `b`" in str(info.value)


def test_a_name_beside_an_empty_secret_isnt_shown_whatever_it_looks_like():
    """As for an app's own secret keys: YAML takes a value on the next line for a name."""
    assert "hunter2" not in problems({"obtainium": {"github_token": None, "hunter2": "x"}})
    assert "obtainium: unknown key `hunter2`" in problems({"obtainium": {"import": None, "hunter2": "x"}})


def test_pack_variant_is_gone_and_the_error_says_why():
    message = problems({
        "pack": {"variant": "dual-screen"},
        "profiles": [{"name": "a", "match": {"model": "M"}, "pack": {"variant": "standard"}}],
    })
    gone = "the pack has shipped one file since v8.0.0; remove this key"
    assert f"\n  pack.variant: {gone}" in message
    assert f"\n  profiles[0].pack.variant: {gone}" in message
    assert "unknown key" not in message


def test_unknown_system_suggests_the_closest():
    assert "did you mean `nintendo_snes`?" in problems({"systems": {"nintendo_snez": {"enabled": True}}})


def test_every_problem_is_listed_at_once():
    message = problems({"pack": {"version": 7}, "updates": {"apps": "yes"}})
    assert "pack.version" in message and "updates.apps" in message


def test_user_config_may_not_define_a_source():
    assert "extra-apks/" in problems({"apps": {"x": {"source": {"url": "https://example.org"}}}})


def test_profiles_need_a_name_and_a_match_and_may_not_hold_chipsets():
    message = problems({"profiles": [{"match": {}}, {"name": "a", "match": {"model": "M"}, "chipsets": {}}]})
    assert "needs a `name`" in message
    assert "needs at least one of" in message
    assert "unknown key `chipsets`" in message


def test_manufacturer_only_narrows_a_model():
    assert "only narrow a `model` match" in problems({"profiles": [{"name": "a", "match": {"manufacturer": "AYN"}}]})
    assert "only narrow a `model` match" in problems({"profiles": [{"name": "b", "match": {"codename": "thor"}}]})


def test_duplicate_profile_names_are_an_error():
    profiles = [{"name": "a", "match": {"model": "M"}}, {"name": "a", "match": {"model": "N"}}]
    assert "duplicate name `a`" in problems({"profiles": profiles})


def test_resolved_references_are_checked():
    values = {
        "systems": {
            "nintendo_snes": {"enabled": True, "emulator": "retroarch", "core": "snes9z"},
            "nintendo_ds": {"enabled": False, "emulator": "melonsd"},
        },
        "apps": {"retroarch": {"pack_id": "487343354", "package": "com.retroarch.aarch64"}, "melonds": {"pack_id": "me.magnum.melonds"}},
        "cores": {"snes9x": {"builds": [{"id": "snes9x"}]}},
    }
    with pytest.raises(ConfigError) as info:
        validate_resolved(values, "config for S1")
    assert "`snes9z` is not a core (did you mean `snes9x`?)" in str(info.value)
    assert "`melonsd` is not an app (did you mean `melonds`?)" in str(info.value)


def test_an_app_whose_pack_id_is_not_a_package_needs_package():
    values = {"systems": {}, "apps": {"retroarch": {"pack_id": "487343354"}}, "cores": {}}
    with pytest.raises(ConfigError, match="`package` is required"):
        validate_resolved(values, "config for S1")


def test_an_app_with_only_a_package_is_valid_and_comes_from_extra_apks():
    values = {"systems": {}, "apps": {"esde": {"package": "org.es_de.frontend", "install": True}}, "cores": {}}
    validate_resolved(values, "config for S1", settings={})
    values["apps"]["esde"] = {"install": True}
    with pytest.raises(ConfigError) as info:
        validate_resolved(values, "config for S1", settings={})
    assert "apps.esde: needs a pack_id, a source, or a package (for an app that comes only from extra-apks/)" in str(info.value)


def test_package_names():
    assert is_package_name("com.izzy2lost.x1box")
    assert is_package_name("org.azahar_emu.azahar")
    assert not is_package_name("487343354")
    assert not is_package_name("retroarch")


def test_a_part_number_in_two_families_is_an_error():
    with pytest.raises(ConfigError, match="SM8550"):
        check_chipsets({"a": {"soc_models": ["SM8550"]}, "b": {"soc_models": ["sm8550"]}})
    check_chipsets({"a": {"soc_models": ["SM8550", "sm8550"]}})  # twice in one family names one family still


def test_empty_and_missing_user_config_mean_no_settings(tmp_path):
    assert load_user(tmp_path / "config.yaml", IDS) == {}
    (tmp_path / "config.yaml").write_text("", encoding="utf-8")
    assert load_user(tmp_path / "config.yaml", IDS) == {}


def test_user_config_that_is_not_a_map_is_an_error(tmp_path):
    (tmp_path / "config.yaml").write_text("- just\n- a list\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="top level"):
        load_user(tmp_path / "config.yaml", IDS)


def test_a_serial_with_leading_zeros_keeps_its_digits(tmp_path):
    (tmp_path / "config.yaml").write_text(
        "profiles:\n  - name: mine\n    match: {serial: 00123456}\n", encoding="utf-8"
    )
    assert load_user(tmp_path / "config.yaml", IDS)["profiles"][0]["match"] == {"serial": "00123456"}


def test_values_and_names_of_the_wrong_type_are_reported_not_crashed():
    message = problems({
        "systems": {"nintendo_snes": {"emulator": ["retroarch"], "core": {"id": "snes9x"}}},
        "apps": {2048: {"pack_id": "org.example.app"}, "x": {"pack_id": "a.b", "package": 7}},
        "cores": {8550: {"builds": [{"id": "a"}]}, "snes9x": {"builds": [{"id": "a", "min_gles": "3"}]}},
        "chipsets": {865: {"soc_models": ["SM8250"]}, "mine": {"soc_models": [8650]}, "other": {"soc_models": "SM8650"}},
        "extra_apks": {"dir": 5},
        "profiles": [{"name": 12345678, "match": {"model": "M"}}, {"name": "p", "match": {"model": ["M"]}}],
    })
    assert "systems.nintendo_snes.emulator: expected text" in message
    assert "systems.nintendo_snes.core: expected text" in message
    assert "apps.x.package: expected text" in message
    for name in ("apps", "cores", "chipsets"):
        assert f"{name}: names must be text" in message
    for family in ("mine", "other"):
        assert f"chipsets.{family}.soc_models: expected a list of part numbers" in message
    assert "cores.snes9x.builds[0].min_gles: expected a whole number" in message
    assert "extra_apks.dir: expected text" in message
    assert "profiles[0].name: expected text" in message
    assert "profiles[1].match.model: expected text" in message


def test_a_key_written_twice_is_an_error(tmp_path):
    (tmp_path / "config.yaml").write_text(
        "systems:\n  nintendo_snes: {enabled: true}\nsystems:\n  nintendo_ds: {enabled: true}\n", encoding="utf-8"
    )
    with pytest.raises(ConfigError, match=r"config\.yaml: not valid YAML: a key appears twice in the same map: line 3, column 1$"):
        load_user(tmp_path / "config.yaml", IDS)


def test_a_key_that_is_a_list_is_a_config_error(tmp_path):
    (tmp_path / "config.yaml").write_text("? [systems, apps]\n: 1\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="not valid YAML"):
        load_user(tmp_path / "config.yaml", IDS)


@pytest.mark.parametrize("line, place", [
    ("x: *hunter2", "line 2, column 4"), ("x: hunter2: y", "line 2, column 11"), ("x: !hunter2 y", "line 2, column 4"), ("x: '\\hunter2", "line 3, column 1"),
    ('x: "\\hunter2"', "line 2, column 6"), ("x: !!int hunter2", "line 2, column 4"), ("x: 2026-02-30", "line 2, column 4"),
    ("x: us\n  cheevos_password:hunter2", "line 2, column 4"),
    ("x: hunter2\x07", "line 2, column 11"), ("hunter2: 1\nhunter2: 2", "line 3, column 1"), ("? [hunter2]\n: 1", "line 2, column 3"),
])
def test_a_yaml_error_gives_the_place_and_never_the_line(tmp_path, line, place):
    (tmp_path / "config.yaml").write_text(f"a: 1\n{line}\n", encoding="utf-8")
    with pytest.raises(ConfigError) as info:
        load_user(tmp_path / "config.yaml", IDS)
    message = str(info.value)
    assert "config.yaml: not valid YAML: " in message and message.endswith(place) and "hunter2" not in message


def test_a_secret_in_a_profile_is_refused_as_at_the_top():
    message = problems({"profiles": [{"name": "a", "match": {"model": "X"}, "apps": {"esde": {"raw": {"es_settings.xml": {"UIMode_passkey": "hunter2"}}}}}]})
    assert "es_settings.xml.UIMode_passkey: this key is a secret" in message and "hunter2" not in message


@pytest.mark.parametrize("config, says", [
    ("apps: {retroarch: {raw: {retroarch.cfg: {cheevos_password:hunter2}}}}", "retroarch.cfg: `cheevos_password` needs a colon and a space after it"),
    ("apps: {retroarch: {raw: {retroarch.cfg: {cheevos_password = hunter2}}}}", "retroarch.cfg: `cheevos_password` needs a colon and a space after it"),
    ("apps: {retroarch: {raw: {retroarch.cfg: {cheevos_password hunter2}}}}", "an unknown key with nothing after it (did you mean `cheevos_password`?)"),
    ("apps: {retroarch: {raw: {retroarch.cfg: {cheevos_password, hunter2}}}}", "retroarch.cfg: an unknown key with nothing after it"),
    ("apps:\n  retroarch:\n    raw:\n      retroarch.cfg:\n        cheevos_password:\n        hunter2: x", "retroarch.cfg: an unknown key"),
    ("apps: {retroarch: {raw: {cheevos_password:hunter2}}}", "apps.retroarch.raw: `cheevos_password` needs"),
    ("apps: {retroarch: {cheevos_password:hunter2}}", "apps.retroarch: `cheevos_password` needs"),
    ("apps: {cheevos_password:hunter2}", "apps: a name with no map after it"), ("apps: {hunter2}", "apps: a name with no map after it"),
    ("settings: {cheevos_password:hunter2}", "settings: `cheevos_password` needs"), ("cheevos_password:hunter2: x", "top level: `cheevos_password` needs"),
    ("settings: {folders: {cheevos_password:hunter2}}", "settings.folders: `cheevos_password` needs"),
    ("apps:\n  retroarch:\n    raw:\n      retroarch.cfg:\n        cheevos_password:\n        hunter2:x: y", "retroarch.cfg: a name needs a colon"),
    ("accounts: {screenscraper: {username: secret:a, password: hunter2}}", "accounts.screenscraper.password: this key is a secret"),
    ("accounts: {screenscraper: {username: secret:a, password:hunter2}}", "accounts.screenscraper: `password` needs a colon and a space after it"),
    ("accounts: {screenscraper: {username: secret:a, hunter2: x}}", "accounts.screenscraper: an unknown key; it takes username and password"),
    ("accounts: {screenscraper: {username: secret:a, hunter2:x}}", "accounts.screenscraper: a name needs a colon and a space after it"),
    ("accounts:\n  screenscraper:\n    username: secret:a\n    password:\n      hunter2: x", "accounts.screenscraper.password: this key is a secret"),
    ("accounts:\n  screenscraper:\n    username: secret:a\n    password:\n    hunter2:", "screenscraper: an unknown key with nothing after it"),
    ("accounts: {screenscraper: hunter2}", "accounts.screenscraper: expected a map with username and password"),
    ("accounts:\n  screenscraper:\n  hunter2: x", "accounts: an unknown key; the accounts reap knows: screenscraper"),
    ("accounts:\n  screenscraper:\n    username: secret:a\n    password:\n  hunter2:\n    x: y", "accounts: an unknown key; the accounts"),
    ("accounts:\n  screenscraper:\n    username: secret:a\n    password:\n  hunter2:x:\n    x: y", "accounts: a name needs a colon"),
    ("accounts: {hunter2}", "accounts: an unknown key with nothing after it"), ("accounts: hunter2", "accounts: expected a map"),
    ("accounts: {username:hunter2}", "accounts: a name needs a colon and a space after it, and then its value; the accounts reap knows: screenscraper"), ("accounts: [hunter2]", "accounts: expected a map"),
])
def test_a_secret_that_a_slip_makes_a_name_is_not_quoted(tmp_path, config, says):
    (tmp_path / "config.yaml").write_text(f"{config}\n", encoding="utf-8")
    with pytest.raises(ConfigError) as info:
        load_user(tmp_path / "config.yaml", IDS)
    assert says in str(info.value) and "hunter2" not in str(info.value)


def test_an_account_is_one_a_mapping_has_with_every_part_in_each_tier():
    def config(parts, name="screenscraper"):
        return {"accounts": {name: parts}}

    both = {"username": "secret:name", "password": "command:show it"}
    for fine in (config(both), config({"username": "none", "password": "none"}), {"accounts": {}},
                 {"profiles": [{"name": "a", "match": {"serial": "S1"}, **config({"username": "env:NAME", "password": "env:WORD"})}]}):
        validate_layer(fine, "config.yaml", user=True, system_ids=IDS)
    assert "accounts: an unknown key; the accounts reap knows: screenscraper" in problems(config(both, "retroachievements"))
    assert "an unknown key (did you mean `screenscraper`?); the accounts reap knows: screenscraper" in problems(config(both, "screenscaper"))
    assert "accounts: expected a map" in problems({"accounts": None})
    assert "accounts.screenscraper: needs password too" in problems(config({"username": "secret:name"}))
    assert "profiles[0].accounts.screenscraper: needs username too: an account has every part, in each tier that names it" in problems(
        {**config(both), "profiles": [{"name": "a", "match": {"serial": "S1"}, **config({"password": "secret:other"})}]})
    for empty in ({}, {"username": "secret:name", "password": None}, None):
        assert "accounts.screenscraper" in problems(config(empty))
    for half in ({"username": "none", "password": "secret:word"}, {"username": "secret:name", "password": "none"}):
        assert "accounts.screenscraper: `none` goes for every part" in problems(config(half))
    message = problems(config({"username": "secret:name", "pasword": "secret:word"}))
    assert "an unknown key (did you mean `password`?); it takes username and password" in message and "needs password too" in message


def test_a_config_that_cannot_be_read_is_a_config_error(tmp_path):
    (tmp_path / "config.yaml").mkdir()
    with pytest.raises(ConfigError, match="can't read"):
        load_user(tmp_path / "config.yaml", IDS)
    utf16 = tmp_path / "utf16.yaml"
    utf16.write_text("pack: {version: latest}\n", encoding="utf-16")
    with pytest.raises(ConfigError, match="save it as UTF-8"):
        load_user(utf16, IDS)


def test_settings_and_device_are_checked_against_the_list():
    validate_layer({"device": {"controller_mode": "retro", "storage": "/storage/1234-ABCD"},
                    "settings": {"hotkeys": {"menu": "none"}, "folders": {"saves": "/sdcard/Saves"}}},
                   "config.yaml", user=True, system_ids=IDS)
    message = problems({"settings": {"hotkeys": {"menux": "west"}, "folder": {"roms": "ROMs"}},
                        "device": {"controller_modes": "xbox"}})
    assert "settings.hotkeys: unknown key `menux` (did you mean `menu`?)" in message
    assert "settings: unknown key `folder` (did you mean `folders`?)" in message
    assert "device: unknown key `controller_modes` (did you mean `controller_mode`?)" in message


def test_setting_values_of_the_wrong_kind_are_listed_not_crashed():
    message = problems({"settings": {"hotkeys": {"menu": 1}, "controls": {"layout": "snes"}, "folders": {"roms": ""}},
                        "device": {"storage": True, "controller_mode": "nintendo"}})
    assert "settings.hotkeys.menu: expected a button (north, south, " in message and "or none, not 1" in message
    assert "settings.controls.layout: expected one of xbox, nintendo, not 'snes'" in message
    assert "settings.folders.roms: expected a path on the device, as text" in message
    assert "device.storage: expected an absolute path, starting with /" in message
    assert "device.controller_mode: expected one of xbox, retro, not 'nintendo'" in message


def test_a_group_that_is_not_a_map_is_reported_and_the_rest_still_checked():
    message = problems({"settings": {"hotkeys": None, "controls": {"layout": "snes"}}})
    assert "settings.hotkeys: expected a map" in message
    assert "settings.controls.layout: expected one of" in message
    assert "settings: expected a map" in problems({"settings": []})


def test_overrides_take_the_settings_but_never_device():
    validate_layer({"apps": {"ppsspp": {"settings": {"controls": {"layout": "nintendo"}}}},
                    "cores": {"snes9x": {"settings": {"hotkeys": {"modifier": "none"}}}},
                    "systems": {"nintendo_snes": {"settings": {"controls": {"layout": "nintendo"}}}}},
                   "config.yaml", user=True, system_ids=IDS)
    message = problems({"apps": {"ppsspp": {"settings": {"device": {"controller_mode": "retro"}, "controls": {"layout": "x"}}}},
                        "cores": {"snes9x": {"settings": "west"}}})
    assert "apps.ppsspp.settings: device applies to the whole handheld, so it has no per-app, per-core or per-system value" in message
    assert "apps.ppsspp.settings.controls.layout: expected one of xbox, nintendo, not 'x'" in message
    assert "cores.snes9x.settings: expected a map" in message


def test_a_folder_setting_is_an_apps_never_a_cores_or_a_systems():
    validate_layer({"apps": {"ppsspp": {"settings": {"folders": {"saves": "Saves/PPSSPP"}}}}},
                   "config.yaml", user=True, system_ids=IDS)
    message = problems({"cores": {"snes9x": {"settings": {"folders": {"saves": "Saves/Snes9x"}}}},
                        "systems": {"nintendo_snes": {"settings": {"folders": {"roms": "SNES"}}}}})
    told = "a folder setting applies to an app or to every app; set it under settings or apps.<app>.settings"
    assert f"cores.snes9x.settings.folders: {told}" in message
    assert f"systems.nintendo_snes.settings.folders: {told}" in message


def test_device_inside_settings_says_where_it_goes():
    assert problems({"settings": {"device": {"storage": "/sdcard"}}}) == (
        "config.yaml:\n  settings: `device` goes at the top level, beside `settings`, not inside it"
    )


def test_only_the_folders_your_library_fills_can_be_on_the_card():
    validate_layer({"settings": {"folders": {"roms": "card:ROMs", "system_files": "card:BIOS"}},
                    "apps": {"ppsspp": {"settings": {"folders": {"roms": "card:PSP"}}}}}, "config.yaml", user=True, system_ids=IDS)
    message = problems({"device": {"storage": "card:"}, "apps": {"ppsspp": {"data_folder": "card:PPSSPP"}},
                        "settings": {"folders": {"saves": "card:Saves", "states": "CARD:States", "roms": "card:", "system_files": "card:/"}}})
    lines = {line.strip().split(": ")[0]: line for line in message.splitlines()[1:]}
    for key in ("settings.folders.saves", "settings.folders.states", "apps.ppsspp.data_folder"):
        assert "is for folders.roms and folders.system_files: apps write to this one" in lines[key]
    assert "would take every folder to the card, your saves with them" in lines["device.storage"]
    for key in ("settings.folders.roms", "settings.folders.system_files"):
        assert "expected a folder on the SD card after `card:`, such as card:ROMs" in lines[key]
    for folder in ("card:.", "card:..", "card:ROMs/../..", "card:./"):
        assert "expected a folder on the SD card after `card:`" in problems({"settings": {"folders": {"roms": folder}}})


def test_card_is_no_part_of_what_reap_writes_for_an_app():
    message = problems({"apps": {"esde": {"raw": {"es_settings.xml": {"MediaDirectory": "card:media"}}},
                                 "retroarch": {"data_folder": "card:RetroArch", "raw": {"retroarch.cfg": {"savefile_directory": "card:x"}}}}})
    assert "MediaDirectory: `card:` is for folders.roms and folders.system_files; a key of the app's own is written as it is here" in message
    assert "apps.retroarch.data_folder: `retroarch` decides where its data goes, so it can't be set" in message  # by its whole path either
    assert "savefile_directory: this key moves the app's saves folder; set apps.retroarch.settings.folders.saves" in message


def test_a_config_nobody_gave_a_card_is_never_taken_for_a_folder_of_that_name():
    with pytest.raises(ValueError, match="put_on_card"):
        absolute("/storage/emulated/0", "card:ROMs")


def test_the_old_name_of_the_system_files_folder_is_refused_with_the_new_one():
    for data in ({"settings": {"folders": {"bios": "BIOS"}}}, {"apps": {"retroarch": {"settings": {"folders": {"bios": "BIOS"}}}}}):
        assert "settings.folders: unknown key `bios` (did you mean `system_files`?)" in problems(data)


@pytest.fixture
def apps(tmp_path):
    """Two stored scans: RetroArch's FACTS (its data folder moves only by launcher), and a PPSSPP whose data
    folder moves by picker, with a list key and a mapping that refuses a folder named PSP."""
    save_stored(tmp_path, StoredScan("retroarch", Source("r", "v1", "abc"), FACTS))
    ppsspp = Facts(
        Build("org.ppsspp.ppsspp", None, 34),
        "1.20.4",
        {
            "data": Place("folder", purpose="data", at=(Alternative("shared", "PSP"),), moved_by=(Mover("picker", kept="grant"),)),
            "ppsspp.ini": Place("file", format="ini", keys_from="own", at=(Alternative("data", "SYSTEM/ppsspp.ini"),)),
        },
        None,
        (Key("ppsspp.ini", ("General", "FirstRun"), "bool"), Key("ppsspp.ini", ("Recent", "FileName{n}"), "string", list_=ListRule(0, None))),
    )
    save_stored(tmp_path, StoredScan("ppsspp", Source("p", "v1", "abc"), ppsspp))
    (tmp_path / "ppsspp.yaml").write_text(
        'data_folder: {refuse: [{named: PSP, why: "PPSSPP treats a folder named PSP as the PSP folder itself"}]}\n', encoding="utf-8"
    )
    return Apps(tmp_path, load_settings())


def test_raw_keys_are_checked_against_the_stored_scan(apps):
    validate_layer({"apps": {"retroarch": {"raw": {"retroarch.cfg": {"video_smooth": False}}},
                             "ppsspp": {"raw": {"ppsspp.ini": {"General": {"FirstRun": False}, "Recent": {"FileName2": "x"}}}}}},
                   "config.yaml", user=True, system_ids=IDS, apps=apps)
    message = problems({"apps": {
        "retroarch": {"raw": {"retroarch.cfh": {"a": 1}, "retroarch.cfg": {"video_smoothe": True, "video_smooth": {"x": 1}}}},
        "ppsspp": {"raw": {"ppsspp.ini": {"General": 5, "General ": {"FirstRun": "no"}}}},
        "moonlight": {"pack_id": "com.limelight", "raw": {"a.ini": {"b": 1}}}}}, apps=apps)
    assert "apps.retroarch.raw: unknown key `retroarch.cfh` (did you mean `retroarch.cfg`?)" in message
    assert "apps.retroarch.raw.retroarch.cfg: unknown key `video_smoothe` (did you mean `video_smooth`?)" in message
    assert "apps.retroarch.raw.retroarch.cfg: `video_smooth` is a key, not a section" in message
    assert "apps.ppsspp.raw.ppsspp.ini: `General` is a section, not a key" in message
    assert "apps.ppsspp.raw.ppsspp.ini: unknown key `General ` (did you mean `General`?)" in message
    assert "apps.moonlight.raw: `moonlight` has no stored scan, so it takes no raw keys" in message


def test_a_list_key_is_named_by_its_number_not_by_its_stored_path(apps):
    # the unknown-key hint shows the stored path (`FileName{n}`), which must not then be accepted as a key
    message = problems({"apps": {"ppsspp": {"raw": {"ppsspp.ini": {"Recent": {"FileName{n}": "x"}}}}}}, apps=apps)
    assert "apps.ppsspp.raw.ppsspp.ini.Recent: `FileName{n}` is a list key; name an entry by its number in place of {n}" in message


def test_a_raw_string_with_a_line_break_is_refused_on_a_line_format():
    # the shipped Apps(): ai_service_url is a string in retroarch.cfg (retroarch_cfg), AchievementsHost one in ppsspp.ini (ini)
    with pytest.raises(ConfigError, match=r"apps.retroarch.raw.retroarch.cfg.ai_service_url: a value on a line format can't hold a line break"):
        validate_layer({"apps": {"retroarch": {"raw": {"retroarch.cfg": {"ai_service_url": "a\nb"}}}}}, "config.yaml", user=True, system_ids=IDS)
    message = problems({"apps": {"ppsspp": {"raw": {"ppsspp.ini": {"Achievements": {"AchievementsHost": "a\rb"}}}}}})
    assert "apps.ppsspp.raw.ppsspp.ini.Achievements.AchievementsHost: a value on a line format can't hold a line break" in message


@pytest.mark.parametrize("app, file, keys, why", [
    ("retroarch", "retroarch.cfg", {"savefile_directory": "/x"},
     "savefile_directory: this key moves the app's saves folder; set apps.retroarch.settings.folders.saves"),
    ("flycast", "emu.cfg", {"config": {"Dreamcast.VMUPath": "/x"}},
     "config.Dreamcast.VMUPath: this key moves the app's saves folder; set apps.flycast.settings.folders.saves"),
    ("retroarch", "retroarch.cfg", {"video_shader_enable": True},
     "video_shader_enable: reap turns shaders on and off with a look; set apps.retroarch.settings.display.shader"),
    ("dolphin", "Dolphin.ini", {"General": {"ISOPath0": "content://x"}},
     "General.ISOPath0: only a pick in the app grants what this key names, so writing it does nothing"),
    ("armsx2", "ARMSX2.xml", {"pad.map.cross": 97},  # a slot of its by-hand binds
     "pad.map.cross: reap lists this button with the layout; set apps.armsx2.settings.controls.layout"),
    ("hakux", "controllers.json", {"A": "97"}, "A: reap lists this button with the layout; set apps.hakux.settings.controls.layout"),
    ("hakux", "controllers.json", {"START": "108"},  # no slot, but in a binds file
     "START: reap can't write this file, and the app's screens show no such value; set apps.hakux.settings.controls.layout or"
     " apps.hakux.settings.hotkeys"),
    ("melonds", "controller_config.json", {"PAUSE": "97"},
     "PAUSE: reap can't write this file, and the app's screens show no such value; set apps.melonds.settings.controls.layout or"
     " apps.melonds.settings.hotkeys"),
    ("watermelonds", "controller_config.json", {"PAUSE": "15-,0-"},
     "PAUSE: reap can't write this file, and the app's screens show no such value; set"
     " apps.watermelonds.settings.controls.layout or apps.watermelonds.settings.hotkeys"),
    ("ppsspp", "ppsspp.ini", {"General": {"RemoteISOSubdir": " x"}},
     "General.RemoteISOSubdir: a value in an INI file can't start or end with a space"),
    ("retroarch", "retroarch.cfg", {"netplay_nickname": 'a"b'},
     "netplay_nickname: a value in this file can't hold a double quote"),
    ("retroarch", "retroarch.cfg", {"input_player1_l2_axis": 6}, "input_player1_l2_axis: expected an axis and its way as text"),
    ("retroarch", "retroarch.cfg", {"cheevos_password": 1234}, "cheevos_password: this key is a secret, so its value can't be in this file"),
    ("retroarch", "retroarch.cfg", {"netplay_nickname": True}, "netplay_nickname: expected text; YAML changes"),
    ("flycast", "pad_map", {"btn_z": "109,109"}, "btn_z: expected an input, such as 109 or 18+, or different ones joined by commas"),
    ("flycast", "pad_map", {"btn_z": "start"}, "btn_z: expected an input, such as 109 or 18+, or different ones joined by commas"),
])
def test_a_raw_key_or_value_that_would_do_harm_or_nothing_is_refused(app, file, keys, why):  # the shipped facts
    message = problems({"apps": {app: {"raw": {file: keys}}}})
    assert f"apps.{app}.raw.{file}.{why}" in message


def test_a_button_that_is_in_no_slot_of_a_by_hand_layout_or_in_a_file_reap_writes_takes_a_raw_key():
    validate_layer({"apps": {"armsx2": {"raw": {"ARMSX2.xml": {"pad.map.start": 108}}},
                             "retroarch": {"raw": {"retroarch.cfg": {"input_player1_a_btn": 97}}}}},
                   "config.yaml", user=True, system_ids=IDS)


def test_an_app_reap_sets_nothing_in_takes_no_raw_keys():  # Obtainium: its shipped facts, and a mapping with only its review
    message = problems({"apps": {"obtainium": {"raw": {"FlutterSharedPreferences.xml": {"pinUpdates": False}}}}})
    assert "apps.obtainium.raw: reap sets none of `obtainium`'s own keys, so it takes no raw keys" in message


def test_a_scoped_file_takes_no_raw_keys(apps):
    # FACTS' gamelist.xml has its own keys but scope: system, so only the scope rule can refuse it
    message = problems({"apps": {"retroarch": {"raw": {"gamelist.xml": {"alternativeEmulator": {"label": "x"}}}}}}, apps=apps)
    assert "apps.retroarch.raw: unknown key `gamelist.xml`" in message


def test_data_folder_only_where_the_app_lets_it_move(apps):
    validate_layer({"apps": {"ppsspp": {"data_folder": "Emulators/PSPGames"}}}, "config.yaml", user=True, system_ids=IDS, apps=apps)
    message = problems({"apps": {"retroarch": {"data_folder": "Emulators/RetroArch"}, "ppsspp": {"data_folder": 3},
                                 "moonlight": {"pack_id": "com.limelight", "data_folder": "x"}}}, apps=apps)
    assert "apps.retroarch.data_folder: `retroarch` decides where its data goes, so it can't be set" in message
    assert "apps.ppsspp.data_folder: expected text" in message
    assert "apps.moonlight.data_folder: `moonlight` has no stored scan" in message
    for folder in ("Emulators/PSP", "Emulators/PSP/", "/storage/emulated/0/PSP"):
        assert "apps.ppsspp.data_folder: PPSSPP treats a folder named PSP as the PSP folder itself" in problems(
            {"apps": {"ppsspp": {"data_folder": folder}}}, apps=apps)
    for none in ("none", "None"):
        assert ("apps.ppsspp.data_folder: expected a path on the device, not none; leave data_folder out to keep the app's data where"
                " it is") in problems({"apps": {"ppsspp": {"data_folder": none}}}, apps=apps)


def mine(match=None, **facts):
    return {"profiles": [{"name": "mine", "match": match or {"serial": "X"}, **facts}]}


BLOCKS = pytest.mark.parametrize("facts, block", [("controller", NOVA_CONTROLLER), ("screen", NOVA_SCREEN)])


def test_a_user_profile_may_carry_a_models_facts_in_the_same_form():
    validate_layer(mine(controller=NOVA_CONTROLLER, screen=NOVA_SCREEN), "config.yaml", user=True, system_ids=set())
    message = problems(mine(controller={**NOVA_CONTROLLER, "labels": "sega"}, screen={**NOVA_SCREEN, "screens": []}))
    assert "profiles[0].controller: labels must be one of nintendo, xbox" in message
    assert "profiles[0].screen: screens lists at least one screen" in message


@BLOCKS
def test_only_a_model_or_serial_profile_carries_a_models_facts(facts, block):
    for match in ({"model": "Retroid Pocket Nova"}, {"serial": "X"}):
        validate_layer(mine(match, **{facts: block}), "config.yaml", user=True, system_ids=set())
    message = problems(mine({"chipset": "snapdragon_8_gen_2"}, **{facts: block}))
    assert f"profiles[0].{facts}: only a profile that matches by model or serial carries {facts} facts" in message


@BLOCKS
@pytest.mark.parametrize("field", [{"format": 1}, {"profile": "rp-nova"}])
def test_a_profiles_block_carries_no_format_or_profile(facts, block, field):
    assert f"profiles[0].{facts}: unknown field {next(iter(field))}; it holds probed, " in problems(mine(**{facts: {**block, **field}}))


@pytest.mark.parametrize("typed, meant", [("controler", "controller"), ("screens", "screen"), ("mach", "match")])
def test_a_profiles_mistyped_key_gets_the_closest_one(typed, meant):
    assert f"profiles[0]: unknown key `{typed}` (did you mean `{meant}`?)" in problems(mine(**{typed: {}}))


def test_a_models_facts_belong_in_a_profile():
    assert "top level: unknown key `screen`" in problems({"screen": NOVA_SCREEN})


@pytest.mark.parametrize("value, message", [
    ("up-to-sixth", "system_set: `up-to-sixth` is not a system set (did you mean `up-to-sixth-gen`?)"),
    ("up-to-gamecube-ps2", "system_set: `up-to-gamecube-ps2` is not a system set (they are: none, up-to-sixth-gen)"),
    ("None", "system_set: `None` is not a system set (did you mean `none`?)"),
    (None, "system_set: expected the name of a system set, or none"),
    (["up-to-sixth-gen"], "system_set: expected the name of a system set, or none"),
])
def test_a_system_set_is_one_of_the_built_in_names(value, message):
    assert message in problems({"system_set": value}, system_sets={"up-to-sixth-gen"})
    mine = {"profiles": [{"name": "rp5", "match": {"model": "Retroid Pocket 5"}, "system_set": value}]}
    assert f"profiles[0].{message}" in problems(mine, system_sets={"up-to-sixth-gen"})


def test_a_config_cannot_define_a_set():
    assert "unknown key `system_sets` (did you mean `system_set`?)" in problems({"system_sets": {"mine": {"systems": []}}})


@pytest.mark.parametrize("name, systems, message", [
    ("old", ["nintendo_sness"], "old.systems: unknown key `nintendo_sness` (did you mean `nintendo_snes`?)"),
    ("old", ["nintendo_ds", "nintendo_ds"], "old.systems: `nintendo_ds` is listed twice"),
    ("none", ["nintendo_ds"], "picks no set, so none can have that name"),
])
def test_a_built_in_set_that_is_wrong_is_refused(name, systems, message):
    with pytest.raises(ConfigError) as info:
        check_system_sets({name: {"description": "d", "systems": systems}}, "built-in system_sets.yaml", IDS)
    assert message in str(info.value)


@pytest.mark.parametrize("block, message", [
    ("copy-library", "library: expected a map"),
    ({"comand": "x"}, "library: unknown key `comand` (did you mean `command`?)"),
    ({"command": ["copy-library"]}, "library.command: expected a command line, such as copy-library"),
    ({"command": "  "}, "library.command: expected a command line, such as copy-library"),
    ({"command": "'' x"}, "library.command: expected a command line, such as copy-library"),
    ({"command": "uv run 'x"}, "library.command: not a command line (no closing quotation)"),
    ({"copy": "games"}, "library.copy: expected a list of kinds, such as [games, system_files, artwork]"),
    ({"copy": ["game"]}, "library.copy: `game` isn't a kind (did you mean `games`?)"),
    ({"copy": ["bios"]}, "library.copy: `bios` isn't a kind (they are: games, system_files, artwork)"),
    ({"copy": ["games", "games"]}, "library.copy: `games` is listed twice"),
    ({"artwork": "sd"}, "library.artwork: expected card or internal, not 'sd'"),
    ({"artwork": ["card"]}, "library.artwork: expected card or internal, not ['card']"),
    ({"keep_free": 10}, "library.keep_free: expected a map of a storage to a number of GB"),
    ({"keep_free": {"sd": 10}}, "library.keep_free: unknown key `sd`"),
    ({"keep_free": {"card": -1}}, "library.keep_free.card: expected a number of GB, 0 or more, not -1"),
    ({"keep_free": {"card": True}}, "library.keep_free.card: expected a number of GB"),
    ({"keep_free": {"card": float("nan")}}, "library.keep_free.card: expected a number of GB"),
])
def test_a_library_block_that_is_wrong_names_the_key(block, message):
    assert message in problems({"library": block})
    assert f"profiles[0].{message}" in problems({"profiles": [{"name": "a", "match": {"model": "X"}, "library": block}]})


@pytest.mark.parametrize("block, message", [
    ("minimal", "systems.nintendo_snes.library: expected a map, such as {set: minimal}"),
    ({"sets": "minimal"}, "systems.nintendo_snes.library: unknown key `sets` (did you mean `set`?)"),
    ({"set": None}, "systems.nintendo_snes.library.set: expected the name of one of your library's sets, or none, not None"),
    ({"set": " "}, "systems.nintendo_snes.library.set: expected the name of one of your library's sets"),
])
def test_a_systems_library_block_that_is_wrong_names_the_key(block, message):
    assert message in problems({"systems": {"nintendo_snes": {"library": block}}})


def test_a_set_merges_through_the_waterfall():
    user = {"library": {"command": "copy-library", "artwork": "internal"},
            "systems": {"nintendo_snes": {"library": {"set": "best"}}, "nintendo_ds": {"library": {"set": "None"}}},
            "profiles": [{"name": "small", "match": {"serial": "THOR0001"}, "library": {"artwork": "card"},
                          "systems": {"nintendo_snes": {"library": {"set": "minimal"}}}}]}
    validate_layer(user, "config.yaml", user=True, system_ids=IDS)
    got = library_of(resolve(load_builtin(), user, read_facts(FakeDevice())).values)
    assert got.sets == {"nintendo_snes": "minimal", "nintendo_ds": "None"} and got.artwork == "card"
    assert got.without_games("nintendo_ds") and not got.without_games("nintendo_snes") and not got.without_games("sega_cd")


def test_a_library_block_in_a_profile_adds_to_the_top_levels(tmp_path):
    builtin = load_builtin()
    user = {"library": {"command": "copy-library", "keep_free": {"card": 20}},
            "profiles": [{"name": "small", "match": {"serial": "THOR0001"}, "library": {"copy": [], "keep_free": {"internal": 0}}}]}
    validate_layer(user, "config.yaml", user=True, system_ids=IDS)
    got = library_of(resolve(builtin, user, read_facts(FakeDevice())).values)
    assert (got.command, got.copy, got.keep_free) == (("copy-library",), (), {"card": 20, "internal": 0})


def test_games_to_copy_need_a_rom_folder():
    def resolved(library):
        user = {"library": library, "settings": {"folders": {"roms": "none"}}}
        return resolve(load_builtin(), user, read_facts(FakeDevice()))

    with pytest.raises(ConfigError, match="library.copy has games, and settings.folders.roms is none"):
        resolved({"command": "copy-library"})
    resolved({"command": "copy-library", "copy": ["system_files"]})
    resolved({"copy": ["games"]})  # with no command nothing is copied


def test_a_theme_is_a_name_and_its_choices_for_an_app_that_takes_one():
    fine = {"name": "slate-es-de", "variant": "withVideos", "aspect_ratio": "16:9", "transitions": "automatic"}
    validate_layer({"apps": {"esde": {"theme": fine}}}, "config.yaml", user=True, system_ids=IDS)
    message = problems({"apps": {
        "esde": {"theme": {"name": "themes/slate-es-de", "varient": "x", "aspect_ratio": 969}}, "ppsspp": {"theme": fine}, "duckstation": {"theme": fine}}})
    assert "apps.esde.theme.name: expected the name of the theme's folder, such as linear-es-de, not a path" in message
    assert "apps.esde.theme: unknown key `varient` (did you mean `variant`?)" in message
    assert "apps.esde.theme.aspect_ratio: expected text, not 969; YAML reads an unquoted" in message and "4:3 as a number), so quote it" in message
    for app in ("ppsspp", "duckstation"):
        assert f"apps.{app}.theme: `{app}` has no theme that reap can set" in message
    assert "apps.esde.theme: expected a map, such as {name: linear-es-de}" in problems({"apps": {"esde": {"theme": "slate-es-de"}}})


def test_a_themes_keys_are_refused_under_raw_with_where_they_go():
    message = problems({"apps": {"esde": {"raw": {"es_settings.xml": {"Theme": "slate-es-de", "ThemeVariant": "withVideos"}}}}})
    assert "apps.esde.raw.es_settings.xml.Theme: reap writes this key once" in message and "set apps.esde.theme.name" in message
    assert "set apps.esde.theme.variant" in message
    validate_layer({"apps": {"esde": {"raw": {"es_settings.xml": {"ThemeLanguage": "en_US", "ThemeVariantTriggers": False}}}}},
                   "config.yaml", user=True, system_ids=IDS)


def test_a_themes_choice_needs_its_name_once_the_tiers_have_merged(tmp_path):
    def resolved(theme):
        validate_resolved({"apps": {"esde": {"package": "org.es_de.frontend", "theme": theme}}}, "config for S1", settings={})

    resolved({})
    resolved({"name": "slate-es-de"})
    with pytest.raises(ConfigError, match="apps.esde.theme: needs a `name`; a choice is one that theme has"):
        resolved({"variant": "withVideos"})
