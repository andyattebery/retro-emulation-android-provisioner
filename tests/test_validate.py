import pytest

from reap.config.user import load_user
from reap.config.validate import check_chipsets, is_package_name, validate_layer, validate_resolved
from reap.errors import ConfigError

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


def test_package_names():
    assert is_package_name("com.izzy2lost.x1box")
    assert is_package_name("org.azahar_emu.azahar")
    assert not is_package_name("487343354")
    assert not is_package_name("retroarch")


def test_a_part_number_in_two_families_is_an_error():
    with pytest.raises(ConfigError, match="SM8550"):
        check_chipsets({"a": {"soc_models": ["SM8550"]}, "b": {"soc_models": ["sm8550"]}})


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
        "cores": {8550: {"builds": [{"id": "a"}]}},
        "chipsets": {865: {"soc_models": ["SM8250"]}},
        "profiles": [{"name": 12345678, "match": {"model": "M"}}],
    })
    assert "systems.nintendo_snes.emulator: expected text" in message
    assert "systems.nintendo_snes.core: expected text" in message
    assert "apps.x.package: expected text" in message
    for name in ("apps", "cores", "chipsets"):
        assert f"{name}: names must be text" in message
    assert "profiles[0].name: expected text" in message


def test_a_key_written_twice_is_an_error(tmp_path):
    (tmp_path / "config.yaml").write_text(
        "systems:\n  nintendo_snes: {enabled: true}\nsystems:\n  nintendo_ds: {enabled: true}\n", encoding="utf-8"
    )
    with pytest.raises(ConfigError, match="`systems` appears twice"):
        load_user(tmp_path / "config.yaml", IDS)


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


def test_settings_are_checked_inside_profiles_too():
    message = problems({"profiles": [{"name": "a", "match": {"model": "M"}, "settings": {"hotkeys": {"exit": "esc"}}}]})
    assert "profiles[0].settings.hotkeys.exit: expected a button" in message


def test_the_resolved_config_needs_a_value_for_every_setting():
    values = {"systems": {}, "apps": {}, "cores": {},
              "device": {"controller_mode": "xbox", "storage": "/storage/emulated/0"},
              "settings": {"hotkeys": {"modifier": "select", "menu": "west", "save_state": "r1", "load_state": "l1",
                                       "fast_forward": "r2", "exit": "start"},
                           "controls": {"layout": "xbox"},
                           "folders": {"roms": "ROMs", "bios": "BIOS", "saves": "Save Files", "states": "Save States"}}}
    with pytest.raises(ConfigError) as info:
        validate_resolved(values, "config for S1")
    assert "the built-in data gives no value for settings.hotkeys.show_fps; every setting needs a default" in str(info.value)
    values["settings"]["hotkeys"]["show_fps"] = "north"
    validate_resolved(values, "config for S1")
