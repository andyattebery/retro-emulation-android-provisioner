import pytest

from reap.appdata import controller_from, load_settings
from reap.config.builtin import Builtin
from reap.config.resolve import resolve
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


def test_a_user_part_number_joins_a_family():
    user = {
        "chipsets": {"snapdragon_8_gen_2": {"soc_models": ["SM8550", "QCS8550", "SG8275"]}},
        "profiles": [{"name": "c", "match": {"chipset": "snapdragon_8_gen_2"}, "pack": {"version": "v9"}}],
    }
    resolved = resolve(BUILTIN, user, thor(soc_model="SG8275", model="PocketDMG"))
    assert resolved.family == "snapdragon_8_gen_2"
    assert resolved.values["pack"]["version"] == "v9"


def test_an_unlisted_soc_gets_no_chipset_tier():
    user = {"profiles": [{"name": "c", "match": {"chipset": "snapdragon_8_gen_2"}, "pack": {"version": "v9"}}]}
    resolved = resolve(BUILTIN, user, thor(soc_model="SM8650"))
    assert resolved.family is None
    assert resolved.values["pack"]["version"] == "latest"


def test_core_is_ignored_when_emulator_is_not_retroarch():
    resolved = resolve(BUILTIN, {"systems": {"nintendo_snes": {"emulator": "eden"}}}, thor())
    assert resolved.values["systems"]["nintendo_snes"] == {"enabled": False, "emulator": "eden", "core": "snes9x"}


def test_a_bad_reference_is_reported_for_the_device():
    with pytest.raises(ConfigError, match="config for SERIAL1"):
        resolve(BUILTIN, {"systems": {"nintendo_ds": {"emulator": "melonsd"}}}, thor())


def test_a_core_without_builds_gets_the_default_build():
    resolved = resolve(BUILTIN, {"cores": {"swanstation": {}}}, thor())
    assert resolved.values["cores"]["swanstation"] == {"builds": [{"id": "swanstation"}]}
    assert resolved.sources[("cores", "swanstation", "builds")] == "built-in defaults"


def test_the_scheme_resolves_with_its_sources():
    resolved = resolve(BUILTIN, {"settings": {"controls": {"layout": "nintendo"}}}, thor())
    assert resolved.values["settings"]["hotkeys"]["menu"] == "west"
    assert resolved.sources[("settings", "hotkeys", "menu")] == "built-in defaults"
    assert resolved.sources[("settings", "controls", "layout")] == "config.yaml top level"
    assert resolved.values["device"] == {"controller_mode": "xbox", "storage": "/storage/emulated/0"}


def test_effective_settings_go_system_core_app_then_shared():
    values = {"settings": {"controls": {"layout": "xbox"}, "hotkeys": {"menu": "west", "exit": "start"}},
              "apps": {"retroarch": {"settings": {"controls": {"layout": "nintendo"}, "hotkeys": {"exit": "none"}}}},
              "cores": {"snes9x": {"settings": {"hotkeys": {"menu": "north"}}}},
              "systems": {"nintendo_snes": {"settings": {"controls": {"layout": "xbox"}}}}}
    got = effective(values, load_settings(), app="retroarch", core="snes9x", system="nintendo_snes")
    assert got["controls.layout"] == ("xbox", "systems.nintendo_snes.settings")
    assert got["hotkeys.menu"] == ("north", "cores.snes9x.settings")
    assert got["hotkeys.exit"] == ("none", "apps.retroarch.settings")
    assert "folders.roms" not in got  # no value anywhere: left out
    assert "device.storage" not in got
    assert effective(values, load_settings(), app="ppsspp")["controls.layout"] == ("xbox", "settings")
    # one setting at all four levels, each with its own value: only system > core > app > settings passes
    values["settings"]["hotkeys"]["save_state"] = "r1"
    values["apps"]["retroarch"]["settings"]["hotkeys"]["save_state"] = "l1"
    values["cores"]["snes9x"]["settings"]["hotkeys"]["save_state"] = "r2"
    values["systems"]["nintendo_snes"]["settings"]["hotkeys"] = {"save_state": "l2"}
    lookup = lambda **names: effective(values, load_settings(), **names)["hotkeys.save_state"]
    assert lookup(app="retroarch", core="snes9x", system="nintendo_snes") == ("l2", "systems.nintendo_snes.settings")
    assert lookup(app="retroarch", core="snes9x", system=None) == ("r2", "cores.snes9x.settings")
    assert lookup(app="retroarch", core=None, system=None) == ("l1", "apps.retroarch.settings")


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
