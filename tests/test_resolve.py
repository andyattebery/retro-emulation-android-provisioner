import pytest

from reap.appdata import controller_from, load_settings
from reap.config.builtin import Builtin
from reap.config.resolve import Resolved, resolve
from reap.config.settings import effective
from reap.device.facts import DeviceFacts
from reap.errors import ConfigError
from tests.test_appdata import NOVA_CONTROLLER, NOVA_SCREEN


def app(key):
    return {"pack_id": f"org.example.{key}", "install": False, "hold": False}


BUILTIN = Builtin(
    defaults={
        "pack": {"version": "latest"},
        "chipsets": {"snapdragon_8_gen_2": {"description": "8 Gen 2", "soc_models": ["SM8550", "QCS8550"]}},
        "systems": {
            "nintendo_ds": {"enabled": False, "emulator": "watermelonds"},
            "nintendo_switch": {"enabled": False, "emulator": "eden"},
            "nintendo_3ds": {"enabled": False, "emulator": "azahar"},
            "nintendo_snes": {"enabled": False, "emulator": "retroarch", "core": "snes9x"},
        },
        "apps": {
            **{key: app(key) for key in ("melonds", "watermelonds", "eden", "azahar")},
            "retroarch": {"pack_id": "487343354", "package": "com.retroarch.aarch64", "install": False, "hold": False},
        },
        "cores": {"snes9x": {"builds": [{"id": "snes9x"}]}},
        "device": {"controller_mode": "xbox", "storage": "/storage/emulated/0"},
        "settings": {
            "hotkeys": {"modifier": "select", "menu": "west", "save_state": "r1", "load_state": "l1",
                        "fast_forward": "r2", "exit": "start", "show_fps": "north"},
            "controls": {"layout": "xbox"},
            "folders": {"roms": "ROMs", "system_files": "BIOS", "saves": "Save Files", "states": "Save States"},
            "display": {"integer_scale_share": 0.93, "resolution_target": 1.0, "resolution_scale_max": 8},  # rules' inputs
        },
    },
    profiles=[
        {"name": "thor", "match": {"model": "TestThor"}},
    ],
)


def thor(**overrides):
    values = dict(connection_id="T1", serial="SERIAL1", manufacturer="AYN", model="TestThor", codename="thor",
                  soc_model="SM8550", abis=("arm64-v8a",), sdk=34, gles_major=3)
    values.update(overrides)
    return DeviceFacts(**values)


def test_the_worked_thor_example():
    user = {
        "systems": {"nintendo_ds": {"enabled": True}},
        "profiles": [
            {"name": "sd8g2", "match": {"chipset": "snapdragon_8_gen_2"}, "systems": {"nintendo_switch": {"enabled": True}}},
            {"name": "thor", "match": {"model": "TestThor"}, "systems": {"nintendo_3ds": {"enabled": True}}},
            {"name": "my-thor", "match": {"serial": "SERIAL1"}, "apps": {"eden": {"hold": True}}},
        ],
    }
    resolved = resolve(BUILTIN, user, thor())
    v, s = resolved.values, resolved.sources
    assert resolved.family == "snapdragon_8_gen_2"
    assert v["pack"] == {"version": "latest"}
    assert not {"profiles", "name", "match"} & v.keys()  # how a device is matched is no value of its config
    assert v["systems"]["nintendo_ds"] == {"enabled": True, "emulator": "watermelonds"}
    assert s[("systems", "nintendo_ds", "enabled")] == "config.yaml top level"
    assert s[("systems", "nintendo_ds", "emulator")] == "built-in defaults"
    assert s[("systems", "nintendo_switch", "enabled")] == 'config.yaml profile "sd8g2" (chipset)'
    assert s[("systems", "nintendo_3ds", "enabled")] == 'config.yaml profile "thor" (model)'
    assert v["apps"]["eden"]["hold"] is True
    assert s[("apps", "eden", "hold")] == 'config.yaml profile "my-thor" (serial)'


def test_user_top_level_beats_the_builtin_model_profile():
    model_sets = Builtin(BUILTIN.defaults, [
        {"name": "thor", "match": {"model": "TestThor"}, "systems": {"nintendo_ds": {"emulator": "melonds"}}},
    ])
    assert resolve(model_sets, {}, thor()).values["systems"]["nintendo_ds"]["emulator"] == "melonds"
    resolved = resolve(model_sets, {"systems": {"nintendo_ds": {"emulator": "watermelonds"}}}, thor())
    assert resolved.values["systems"]["nintendo_ds"]["emulator"] == "watermelonds"
    assert resolved.sources[("systems", "nintendo_ds", "emulator")] == "config.yaml top level"


def test_the_builtin_model_profile_beats_the_builtin_chipset_profile_regardless_of_file_order():
    both = Builtin(BUILTIN.defaults, [
        {"name": "thor", "match": {"model": "TestThor"}, "systems": {"nintendo_ds": {"emulator": "melonds"}}},
        {"name": "sd8g2", "match": {"chipset": "snapdragon_8_gen_2"}, "systems": {"nintendo_ds": {"emulator": "azahar"}}},
    ])
    assert resolve(both, {}, thor()).values["systems"]["nintendo_ds"]["emulator"] == "melonds"
    assert resolve(both, {}, thor(model="Other")).values["systems"]["nintendo_ds"]["emulator"] == "azahar"


def test_serial_beats_model_beats_chipset_regardless_of_file_order():
    user = {"profiles": [
        {"name": "s", "match": {"serial": "SERIAL1"}, "pack": {"version": "v3"}},
        {"name": "m", "match": {"model": "TestThor"}, "pack": {"version": "v2"}},
        {"name": "c", "match": {"chipset": "snapdragon_8_gen_2"}, "pack": {"version": "v1"}},
    ]}
    assert resolve(BUILTIN, user, thor()).values["pack"]["version"] == "v3"


def test_profiles_at_the_same_tier_apply_in_file_order():
    user = {"profiles": [
        {"name": "first", "match": {"model": "TestThor"}, "pack": {"version": "v1"}},
        {"name": "second", "match": {"model": "TestThor"}, "pack": {"version": "v2"}},
    ]}
    assert resolve(BUILTIN, user, thor()).values["pack"]["version"] == "v2"


def test_two_matching_builtin_model_profiles_is_an_error():
    twice = Builtin(BUILTIN.defaults, BUILTIN.profiles + [{"name": "thor2", "match": {"model": "TestThor"}}])
    with pytest.raises(ConfigError, match="thor, thor2"):
        resolve(twice, {}, thor())


def test_a_user_part_number_joins_a_family_and_the_built_in_ones_stay():
    user = {
        "chipsets": {"snapdragon_8_gen_2": {"soc_models": ["SG8275"]}},
        "profiles": [{"name": "c", "match": {"chipset": "snapdragon_8_gen_2"}, "pack": {"version": "v9"}}],
    }
    resolved = resolve(BUILTIN, user, thor(soc_model="SG8275", model="PocketDMG"))
    assert resolved.family == "snapdragon_8_gen_2"
    assert resolved.values["pack"]["version"] == "v9"
    assert ("chipsets", "snapdragon_8_gen_2", "soc_models") in resolved.yours
    built_in = resolve(BUILTIN, user, thor(soc_model="SM8550"))
    assert built_in.family == "snapdragon_8_gen_2" and built_in.values["pack"]["version"] == "v9"


def test_a_part_number_of_a_builtin_family_cant_be_in_one_of_yours_too():
    with pytest.raises(ConfigError, match="QCS8550 is listed in both `snapdragon_8_gen_2` and `mine`"):
        resolve(BUILTIN, {"chipsets": {"mine": {"soc_models": ["qcs8550"]}}}, thor())


def test_an_unlisted_soc_gets_no_chipset_tier():
    user = {"profiles": [{"name": "c", "match": {"chipset": "snapdragon_8_gen_2"}, "pack": {"version": "v9"}}]}
    resolved = resolve(BUILTIN, user, thor(soc_model="SM8650"))
    assert resolved.family is None
    assert resolved.values["pack"]["version"] == "latest"


def test_a_bad_reference_is_reported_for_the_device():
    with pytest.raises(ConfigError, match="config for SERIAL1"):
        resolve(BUILTIN, {"systems": {"nintendo_ds": {"emulator": "melonsd"}}}, thor())


def test_a_core_without_builds_gets_the_default_build():
    resolved = resolve(BUILTIN, {"cores": {"swanstation": {}}}, thor())
    assert resolved.values["cores"]["swanstation"] == {"builds": [{"id": "swanstation"}]}
    assert resolved.sources[("cores", "swanstation", "builds")] == "built-in defaults"


def test_effective_settings_go_system_core_app_then_shared():
    values = {"settings": {"controls": {"layout": "xbox"}, "hotkeys": {"menu": "west", "exit": "start"}},
              "apps": {"retroarch": {"settings": {"controls": {"layout": "nintendo"}, "hotkeys": {"exit": "none"}}}},
              "cores": {"snes9x": {"settings": {"hotkeys": {"menu": "north"}}}},
              "systems": {"nintendo_snes": {"settings": {"controls": {"layout": "xbox"}}}}}
    built_in = Resolved(values, {}, None, ())
    got = effective(built_in, load_settings(), app="retroarch", core="snes9x", system="nintendo_snes")
    assert got["controls.layout"] == ("xbox", "systems.nintendo_snes.settings", False)
    assert got["hotkeys.menu"] == ("north", "cores.snes9x.settings", False)
    assert got["hotkeys.exit"] == ("none", "apps.retroarch.settings", False)
    assert "folders.roms" not in got  # no value anywhere: left out
    assert "device.storage" not in got
    assert effective(built_in, load_settings(), app="ppsspp")["controls.layout"] == ("xbox", "settings", False)
    # one setting at all four levels, each with its own value: only system > core > app > settings passes
    values["settings"]["hotkeys"]["save_state"] = "r1"
    values["apps"]["retroarch"]["settings"]["hotkeys"]["save_state"] = "l1"
    values["cores"]["snes9x"]["settings"]["hotkeys"]["save_state"] = "r2"
    values["systems"]["nintendo_snes"]["settings"]["hotkeys"] = {"save_state": "l2"}
    lookup = lambda **names: effective(built_in, load_settings(), **names)["hotkeys.save_state"][:2]
    assert lookup(app="retroarch", core="snes9x", system="nintendo_snes") == ("l2", "systems.nintendo_snes.settings")
    assert lookup(app="retroarch", core="snes9x", system=None) == ("r2", "cores.snes9x.settings")
    assert lookup(app="retroarch", core=None, system=None) == ("l1", "apps.retroarch.settings")


def test_your_value_at_any_level_beats_a_built_in_one_at_any_other():
    def layout(value):
        return {"settings": {"controls": {"layout": value}}}

    levels = {"settings": layout, "apps": lambda value: {"apps": {"retroarch": layout(value)}},
              "cores": lambda value: {"cores": {"snes9x": layout(value)}}, "systems": lambda value: {"systems": {"nintendo_snes": layout(value)}}}
    names = {"app": "retroarch", "core": "snes9x", "system": "nintendo_snes"}
    for theirs in levels.values():
        built_in = Builtin(BUILTIN.defaults, [{"name": "chip", "match": {"chipset": "snapdragon_8_gen_2"}, **theirs("xbox")}])
        for level, ours in levels.items():
            matches = ({"chipset": "snapdragon_8_gen_2"}, {"model": "TestThor"}, {"serial": "SERIAL1"})
            for user in (ours("nintendo"), *({"profiles": [{"name": "mine", "match": match, **ours("nintendo")}]} for match in matches)):
                got = effective(resolve(built_in, user, thor()), load_settings(), **names)["controls.layout"]
                assert (got.value, got.yours) == ("nintendo", True) and got.where.startswith(level)
    built_in = Builtin(BUILTIN.defaults, [{"name": "chip", "match": {"chipset": "snapdragon_8_gen_2"}, **levels["apps"]("nintendo")}])
    got = effective(resolve(built_in, {}, thor()), load_settings(), **names)["controls.layout"]
    assert got == ("nintendo", "apps.retroarch.settings", False)  # with none of yours, the most specific built-in one
    built_in = Builtin(BUILTIN.defaults, [{"name": "thor", "match": {"model": "TestThor"}, **layout("nintendo")}])
    assert effective(resolve(built_in, {}, thor()), load_settings())["controls.layout"] == ("nintendo", "settings", False)


def test_a_user_profiles_controller_replaces_the_models_whole():
    nova = Builtin(BUILTIN.defaults, [{"name": "thor", "match": {"model": "TestThor"}, "controller": NOVA_CONTROLLER}])
    one = {**NOVA_CONTROLLER, "switch": None, "arrangements": {"xbox": NOVA_CONTROLLER["arrangements"]["xbox"]}}
    resolved = resolve(nova, {"profiles": [{"name": "mine", "match": {"serial": "SERIAL1"}, "controller": one}]}, thor())
    assert resolved.values["controller"] == one
    assert resolved.sources[("controller",)] == 'config.yaml profile "mine" (serial)'
    assert [path for path in resolved.sources if path[0] == "controller"] == [("controller",)]
    controller_from(resolved.values["controller"], profile="mine")  # still a whole, valid block
    assert resolve(nova, {}, thor()).values["controller"] == NOVA_CONTROLLER


def test_a_user_profiles_screen_replaces_the_models_whole():
    nova = Builtin(BUILTIN.defaults, [{"name": "thor", "match": {"model": "TestThor"}, "screen": NOVA_SCREEN}])
    one = {"probed": NOVA_SCREEN["probed"], "screens": NOVA_SCREEN["screens"][:1]}
    resolved = resolve(nova, {"profiles": [{"name": "mine", "match": {"serial": "SERIAL1"}, "screen": one}]}, thor())
    assert resolved.values["screen"] == one
    assert [(path, source) for path, source in resolved.sources.items() if path[0] == "screen"] == [(("screen",), 'config.yaml profile "mine" (serial)')]
    assert resolve(nova, {}, thor()).values["screen"] == NOVA_SCREEN


WITH_A_SET = Builtin(
    {**BUILTIN.defaults, "system_set": "none"},
    [{"name": "sd8g2-builtin", "match": {"chipset": "snapdragon_8_gen_2"}, "system_set": "both-handhelds"}, *BUILTIN.profiles],
    system_sets={"both-handhelds": ["nintendo_ds", "nintendo_3ds"], "old": ["nintendo_snes"]},
)


def enabled(resolved):
    return {system: resolved.sources[("systems", system, "enabled")] for system, spec in resolved.values["systems"].items() if spec["enabled"]}


def test_the_chipset_profiles_set_turns_its_systems_on_and_no_others():
    resolved = resolve(WITH_A_SET, {}, thor())
    assert enabled(resolved) == {"nintendo_ds": 'system set "both-handhelds"', "nintendo_3ds": 'system set "both-handhelds"'}
    assert resolved.sources[("system_set",)] == 'built-in chipset profile "sd8g2-builtin"'
    assert enabled(resolve(WITH_A_SET, {}, thor(soc_model="SM0000"))) == {}


def test_your_pick_replaces_the_built_in_one_whole():
    assert enabled(resolve(WITH_A_SET, {"system_set": "none"}, thor())) == {}
    assert set(enabled(resolve(WITH_A_SET, {"system_set": "old"}, thor()))) == {"nintendo_snes"}


def test_your_line_for_a_system_beats_the_set_whichever_of_your_tiers_picked_it():
    user = {
        "systems": {"nintendo_ds": {"enabled": False}, "nintendo_switch": {"enabled": True}},
        "profiles": [{"name": "mine", "match": {"serial": "SERIAL1"}, "system_set": "both-handhelds"}],
    }
    assert set(enabled(resolve(WITH_A_SET, user, thor()))) == {"nintendo_3ds", "nintendo_switch"}
