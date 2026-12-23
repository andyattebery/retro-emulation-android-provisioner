import re

import pytest

from reap.appdata import (
    Alternative, Apps, Build, CoreSource, Facts, Key, ListRule, Mover, Place, Source, StoredCore, StoredScan, load_settings, save_core, save_stored,
)
from reap.config.user import load_user
from reap.config.validate import check_chipsets, is_package_name, validate_layer, validate_resolved
from reap.errors import ConfigError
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


def test_settings_are_checked_inside_profiles_too():
    message = problems({"profiles": [{"name": "a", "match": {"model": "M"}, "settings": {"hotkeys": {"exit": "esc"}}}]})
    assert "profiles[0].settings.hotkeys.exit: expected a button" in message


def test_the_old_name_of_the_system_files_folder_is_refused_with_the_new_one():
    for data in ({"settings": {"folders": {"bios": "BIOS"}}}, {"apps": {"retroarch": {"settings": {"folders": {"bios": "BIOS"}}}}}):
        assert "settings.folders: unknown key `bios` (did you mean `system_files`?)" in problems(data)


def test_the_resolved_config_needs_a_value_for_every_setting():
    values = {"systems": {}, "apps": {}, "cores": {},
              "device": {"controller_mode": "xbox", "storage": "/storage/emulated/0"},
              "settings": {"hotkeys": {"modifier": "select", "menu": "west", "save_state": "r1", "load_state": "l1",
                                       "fast_forward": "r2", "exit": "start"},
                           "controls": {"layout": "xbox"},
                           "folders": {"roms": "ROMs", "system_files": "BIOS", "saves": "Save Files", "states": "Save States"}}}
    with pytest.raises(ConfigError) as info:
        validate_resolved(values, "config for S1")
    assert "the built-in data gives no value for settings.hotkeys.show_fps; every setting needs a default" in str(info.value)
    values["settings"]["hotkeys"]["show_fps"] = "north"
    validate_resolved(values, "config for S1")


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


def test_raw_values_are_checked_by_the_keys_type(apps):
    message = problems({"apps": {"retroarch": {"raw": {"retroarch.cfg": {"video_smooth": "yes"}}}}}, apps=apps)
    assert "apps.retroarch.raw.retroarch.cfg.video_smooth: expected true or false" in message


def test_a_raw_string_with_a_line_break_is_refused_on_a_line_format():
    # the shipped Apps(): ai_service_url is a string in retroarch.cfg (retroarch_cfg), AchievementsHost one in ppsspp.ini (ini)
    with pytest.raises(ConfigError, match=r"apps.retroarch.raw.retroarch.cfg.ai_service_url: a value on a line format can't hold a line break"):
        validate_layer({"apps": {"retroarch": {"raw": {"retroarch.cfg": {"ai_service_url": "a\nb"}}}}}, "config.yaml", user=True, system_ids=IDS)
    message = problems({"apps": {"ppsspp": {"raw": {"ppsspp.ini": {"Achievements": {"AchievementsHost": "a\rb"}}}}}})
    assert "apps.ppsspp.raw.ppsspp.ini.Achievements.AchievementsHost: a value on a line format can't hold a line break" in message


def test_a_raw_string_with_a_line_break_is_refused_in_es_settings_xml():
    # the shipped Apps(): ApplicationLanguage is a string in es_settings.xml, whose handler keeps one element per line
    message = problems({"apps": {"esde": {"pack_id": "org.es_de.frontend", "raw": {"es_settings.xml": {"ApplicationLanguage": "a\nb"}}}}})
    assert "apps.esde.raw.es_settings.xml.ApplicationLanguage: a value on a line format can't hold a line break" in message


def test_a_scoped_file_takes_no_raw_keys(apps):
    # FACTS' gamelist.xml has its own keys but scope: system, so only the scope rule can refuse it
    message = problems({"apps": {"retroarch": {"raw": {"gamelist.xml": {"alternativeEmulator": {"label": "x"}}}}}}, apps=apps)
    assert "apps.retroarch.raw: unknown key `gamelist.xml`" in message


def test_the_shipped_ppsspp_mapping_refuses_a_psp_folder():
    message = problems({"apps": {"ppsspp": {"data_folder": "Emulators/PSP"}}})   # the shipped Apps()
    assert "apps.ppsspp.data_folder: PPSSPP treats a folder named PSP as the PSP folder itself" in message


def test_core_options_arent_read_yet(apps):
    message = problems({"cores": {"snes9x": {"options": {"snes9x_overclock": "100%"}}}}, apps=apps)
    assert "cores.snes9x.options: core options aren't read yet (the core's stored facts hold none), so cores take no options yet" in message
    assert "cores.snes9x.options: expected a map" in problems({"cores": {"snes9x": {"options": "x"}}}, apps=apps)


def test_core_options_are_refused_even_with_stored_core_facts(tmp_path):
    save_core(tmp_path / "cores", StoredCore("snes9x", CoreSource("https://github.com/libretro/snes9x.git", "master", "abc"), "Snes9x"))
    apps = Apps(tmp_path / "apps", load_settings())
    assert apps.core("snes9x") is not None
    message = problems({"cores": {"snes9x": {"options": {"snes9x_overclock": "100%"}}}}, apps=apps)
    assert "cores.snes9x.options: core options aren't read yet" in message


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
