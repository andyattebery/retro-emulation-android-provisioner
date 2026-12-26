"""The cores' own options in a config (docs/topics/settings.md#a-cores-options): the checks on each tier and on the merged config,
and `reap config show`. Made-up cores, but where a command loads the shipped facts."""

import io
from dataclasses import replace

import pytest

from reap import cli
from reap.appdata import Apps, CoreSource, StoredCore, save_core
from reap.config.options import unused_options
from reap.config.resolve import resolve
from reap.config.settings import effective_options
from reap.config.show import render
from reap.config.user import load_user
from reap.config.validate import validate_layer
from reap.errors import ConfigError
from tests.fakes import FakeAdb, FakeDevice
from tests.test_core_option_values import MGBA, SNES9X, option
from tests.test_resolve import BUILTIN, thor

IDS = set(BUILTIN.defaults["systems"])


@pytest.fixture
def apps(tmp_path):
    for core, options in (("snes9x", SNES9X), ("mgba", MGBA), ("fbneo", None)):
        library_name = {"snes9x": "Super Snes", "fbneo": "FinalBurn Neo"}.get(core, core)
        save_core(tmp_path / "cores", StoredCore(core, CoreSource("u", "master", "c"), library_name, {}, options))
    return Apps(tmp_path / "apps", BUILTIN.settings)


@pytest.fixture
def builtin(apps):
    cores = {core: {"builds": [{"id": core}]} for core in ("snes9x", "mgba", "fbneo")}
    return replace(BUILTIN, defaults={**BUILTIN.defaults, "cores": cores}, apps=apps)


def problems(data, apps):
    with pytest.raises(ConfigError) as info:
        validate_layer(data, "config.yaml", user=True, system_ids=IDS, apps=apps)
    return str(info.value)


def refused(builtin, user):
    with pytest.raises(ConfigError) as info:
        resolve(builtin, user, thor())
    return str(info.value)


# A tier


def test_a_cores_options_are_checked_in_every_tier(apps):
    good = {"options": {"snes9x_blend": False, "snes9x_speed": 60}}
    validate_layer({"cores": {"snes9x": good}, "profiles": [{"name": "a", "match": {"model": "M"}, "cores": {"snes9x": good}}]},
                   "config.yaml", user=True, system_ids=IDS, apps=apps)
    message = problems({"cores": {"snes9x": {"options": {"snes9x_blnd": "blur", "snes9x_blend": "x", "mgba_gb": True}}},
                        "profiles": [{"name": "a", "match": {"model": "M"}, "cores": {"mgba": {"options": {"mgba_gb": 1}}}}]}, apps)
    assert "cores.snes9x.options: `snes9x_blnd` isn't an option of `snes9x` (did you mean `snes9x_blend`?)" in message
    assert "(did you mean `snes9x_blend`?); `reap config options snes9x` lists them" in message
    assert "cores.snes9x.options.snes9x_blend: expected one of" in message
    assert "cores.snes9x.options: `mgba_gb` isn't an option of `snes9x`; it is one of `mgba`'s" in message
    assert "profiles[0].cores.mgba.options.mgba_gb: expected one of" in message


def test_a_core_reap_knows_no_options_of_is_refused_with_why(apps):
    validate_layer({"cores": {"fbneo": {"options": {}}, "snes9": {"options": {}}}}, "config.yaml", user=True, system_ids=IDS, apps=apps)
    message = problems({"cores": {"fbneo": {"options": {"a": "b"}}, "snes9": {"options": {"a": "b"}}}}, apps)
    assert "cores.fbneo.options: reap doesn't know `fbneo`'s options: its stored facts hold none" in message
    assert "cores.snes9.options: reap has no facts of a core `snes9`, so it knows none of its options (did you mean `snes9x`?)" in message
    message = problems({"cores": {"Super Snes": {"options": {"a": "b"}}, "FBNeo": {"options": {"a": "b"}}, "myown": {"options": {"a": "b"}}}}, apps)
    assert "a core `Super Snes`, so it knows none of its options (did you mean `snes9x`?)" in message  # by the name RetroArch shows
    assert "a core `FBNeo`, so it knows none of its options (did you mean `fbneo`?)" in message
    assert "a core `myown`, so it knows none of its options (the cores it has facts of: fbneo, mgba, snes9x)" in message


def test_an_option_a_core_makes_as_it_runs_is_refused_with_what_it_is_one_for(tmp_path, builtin):
    made = StoredCore("arcade", CoreSource("u", "master", "c"), "Arcade", {}, {"arcade_a": option("a", "b")}, {"arcade_cheat-*": "each cheat of the game"})
    save_core(tmp_path / "cores", made)
    apps = Apps(tmp_path / "apps", BUILTIN.settings)
    why = "`arcade` makes `arcade_cheat-1` as it runs, one for each cheat of the game, and reap writes no options for one game"
    message = problems({"cores": {"arcade": {"options": {"arcade_cheat-1": "x", "arcade_b": "x"}}, "mgba": {"options": {"arcade_cheat-1": "x"}}}}, apps)
    assert f"cores.arcade.options: {why}" in message and f"cores.mgba.options: {why}" in message
    assert "`arcade_b` isn't an option of `arcade` (did you mean `arcade_a`?)" in message  # and the others as ever
    on = {"systems": {"nintendo_snes": {"options": {"arcade_cheat-1": "x"}}}}
    assert f"systems.nintendo_snes.options: {why}" in refused(replace(builtin, apps=apps), on)
    on["systems"]["nintendo_snes"]["emulator"] = "dolphin"  # nor where the system isn't on RetroArch
    assert f"systems.nintendo_snes.options: {why}" in refused(replace(builtin, apps=apps), on)


def test_the_menus_name_for_an_option_gets_the_option(apps):
    message = problems({"cores": {"mgba": {"options": {"game boy": "ON"}}}}, apps)
    assert "`game boy` isn't an option of `mgba` (did you mean `mgba_gb`?)" in message


@pytest.mark.parametrize("kind, name", [("cores", "snes9x"), ("systems", "nintendo_snes")])
def test_options_are_a_map_of_names_to_plain_values(apps, kind, name):
    assert f"{kind}.{name}.options: expected a map" in problems({kind: {name: {"options": "x"}}}, apps)
    message = problems({kind: {name: {"options": {"snes9x_blend": ["blur"], "snes9x_aspect": None, 60: "x"}}}}, apps)
    assert f"{kind}.{name}.options.snes9x_blend: expected text, a number, or true or false" in message
    assert f"{kind}.{name}.options.snes9x_aspect: expected text, a number, or true or false" in message
    assert f"{kind}.{name}.options: names must be text; quote `60`" in message


def test_a_systems_options_wait_for_the_tiers_to_merge(apps):  # its core may come from another one
    validate_layer({"systems": {"nintendo_snes": {"options": {"nobodys": "x"}}}}, "config.yaml", user=True, system_ids=IDS, apps=apps)


# The merged config


def test_both_maps_merge_through_the_tiers_and_hold_the_cores_own_words(builtin):
    user = {
        "cores": {"snes9x": {"options": {"snes9x_blend": "merge", "snes9x_speed": 1}}},
        "systems": {"nintendo_snes": {"options": {"snes9x_blend": "blur"}}},
        "profiles": [{"name": "t", "match": {"model": "TestThor"}, "cores": {"snes9x": {"options": {"snes9x_blend": False}}},
                      "systems": {"nintendo_snes": {"options": {"snes9x_speed": 60}}}}],
    }
    resolved = resolve(builtin, user, thor())
    assert resolved.values["cores"]["snes9x"]["options"] == {"snes9x_blend": "disabled", "snes9x_speed": "1.0"}
    assert resolved.values["systems"]["nintendo_snes"]["options"] == {"snes9x_blend": "blur", "snes9x_speed": "60"}
    assert resolved.sources[("cores", "snes9x", "options", "snes9x_blend")] == 'config.yaml profile "t" (model)'
    assert resolved.sources[("cores", "snes9x", "options", "snes9x_speed")] == "config.yaml top level"
    assert user["cores"]["snes9x"]["options"]["snes9x_speed"] == 1  # the config you wrote isn't changed
    assert unused_options(resolved.values, builtin.apps) == {}


def test_a_very_long_list_names_the_core_whose_options_to_list(tmp_path):
    many = option(*(f"palette number {n}" for n in range(200)))
    save_core(tmp_path / "cores", StoredCore("snes9x", CoreSource("u", "master", "c"), "Super Snes", {}, {"snes9x_many": many}))
    shelf = replace(BUILTIN, apps=Apps(tmp_path / "apps", BUILTIN.settings))
    message = refused(shelf, {"systems": {"nintendo_snes": {"options": {"snes9x_many": "x"}}}})
    assert "expected one of its 200 choices, which `reap config options snes9x` lists" in message


def test_a_systems_options_are_checked_against_the_core_the_tiers_give_it(builtin):
    systems = {"nintendo_snes": {"options": {"snes9x_blend": "x", "snes9x_blnd": "blur"}}}
    message = refused(builtin, {"systems": systems})
    assert "systems.nintendo_snes.options.snes9x_blend: expected one of disabled, merge, blur, not 'x'" in message
    assert "systems.nintendo_snes.options: `snes9x_blnd` isn't an option of `snes9x` (did you mean `snes9x_blend`?)" in message


@pytest.mark.parametrize("switch, why", [
    ({"core": "mgba"}, "it is an option of snes9x, and the system runs on mgba"),
    ({"core": "fbneo"}, "it is an option of snes9x, and the system runs on fbneo"),
    ({"emulator": "azahar"}, "it is an option of snes9x, and the system runs in azahar, not RetroArch"),
])
def test_an_option_of_a_core_the_system_no_longer_runs_on_is_unused(builtin, switch, why):
    profile = {"name": "t", "match": {"model": "TestThor"}, "systems": {"nintendo_snes": switch}}
    user = {"systems": {"nintendo_snes": {"options": {"snes9x_blend": "not a choice"}}}, "profiles": [profile]}
    resolved = resolve(builtin, user, thor())
    path = ("systems", "nintendo_snes", "options", "snes9x_blend")
    unused = unused_options(resolved.values, builtin.apps)
    assert unused == {path: why}
    (row,) = [line for line in render(resolved, unused=unused).splitlines() if line.startswith("systems.nintendo_snes.options")]
    assert " ".join(row.split()[1:]) == "not a choice (unused) config.yaml top level"


@pytest.mark.parametrize("switch, why", [
    ({}, "`nobodys` isn't an option of `snes9x`"),
    ({"core": "fbneo"}, "reap doesn't know `fbneo`'s options"),
    ({"emulator": "azahar"}, "`nobodys` isn't an option of any core reap knows"),
])
def test_a_name_no_core_has_is_refused_wherever_the_system_runs(builtin, switch, why):
    message = refused(builtin, {"systems": {"nintendo_snes": {**switch, "options": {"nobodys": "x"}}}})
    assert f"systems.nintendo_snes.options: {why}" in message


def test_a_misspelt_name_gets_the_closest_of_every_core_where_the_system_has_none(builtin):
    message = refused(builtin, {"systems": {"nintendo_snes": {"emulator": "azahar", "options": {"mgba_cart": "x"}}}})
    assert "`mgba_cart` isn't an option of any core reap knows (did you mean `mgba_carts`?)" in message


@pytest.mark.parametrize("core, why", [("snes9y", "`snes9y` is not a core (did you mean `snes9x`?)"), ("", "RetroArch needs a `core`")])
def test_a_wrong_core_is_the_only_thing_said_of_its_system(builtin, core, why):
    message = refused(builtin, {"systems": {"nintendo_snes": {"core": core, "options": {"nobodys": "x"}}}})
    assert why in message and "options" not in message


# The config file and `reap config show`


def test_config_show_gives_each_option_with_its_tier(tmp_path):
    (tmp_path / "config.yaml").write_text(
        "cores: {gambatte: {options: {gambatte_gb_colorization: off}}}\n"
        "systems: {sega_game_gear: {options: {genesis_plus_gx_lcd_filter: on, gambatte_gb_colorization: internal}}}\n", encoding="utf-8")
    out = io.StringIO()
    assert cli.main(["--workspace", str(tmp_path), "config", "show"], adb=FakeAdb([FakeDevice()]), out=out) == 0
    rows = {line.split()[0]: " ".join(line.split()[1:]) for line in out.getvalue().splitlines()}
    assert rows["cores.gambatte.options.gambatte_gb_colorization"] == "disabled config.yaml top level"
    assert rows["systems.sega_game_gear.options.genesis_plus_gx_lcd_filter"] == "enabled config.yaml top level"
    assert rows["systems.sega_game_gear.options.gambatte_gb_colorization"] == "internal (unused) config.yaml top level"


def test_a_config_file_with_options_loads(tmp_path, apps):
    (tmp_path / "config.yaml").write_text("cores: {snes9x: {options: {snes9x_blend: no, snes9x_aspect: '4:3', snes9x_speed: 2}}}\n", encoding="utf-8")
    load_user(tmp_path / "config.yaml", IDS, apps=apps)
    (tmp_path / "config.yaml").write_text("cores: {snes9x: {options: {snes9x_aspect: 4:3}}}\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="not 243 .did you mean `'4:3'`"):
        load_user(tmp_path / "config.yaml", IDS, apps=apps)


# Which value is in effect

def test_a_systems_own_option_beats_its_cores_and_any_of_yours_a_built_in_one(builtin):
    systems = {"nintendo_snes": {"options": {"snes9x_blend": "blur"}}}
    core = {"snes9x": {"options": {"snes9x_blend": "merge", "snes9x_aspect": "8:7"}}}
    names = {"snes9x_blend", "snes9x_aspect"}

    def got(resolved, system="nintendo_snes"):
        return {name: (each.value, each.where, each.yours) for name, each in effective_options(resolved, names, "snes9x", system).items()}

    yours = resolve(builtin, {"systems": systems, "cores": core}, thor())
    aspect = ("8:7", "cores.snes9x.options", True)
    assert got(yours) == {"snes9x_blend": ("blur", "systems.nintendo_snes.options", True), "snes9x_aspect": aspect}
    assert got(yours, None) == {"snes9x_blend": ("merge", "cores.snes9x.options", True), "snes9x_aspect": aspect}
    assert effective_options(yours, {"mgba_x"}, "snes9x", "nintendo_snes") == {}  # another core's
    defaults = {**builtin.defaults, "systems": {**builtin.defaults["systems"]}}
    defaults["systems"]["nintendo_snes"] = {**defaults["systems"]["nintendo_snes"], **systems["nintendo_snes"]}
    ours = resolve(replace(builtin, defaults=defaults), {"cores": core}, thor())  # the system's is built in, the core's yours
    assert got(ours)["snes9x_blend"] == ("merge", "cores.snes9x.options", True)
    (row,) = [line for line in render(ours).splitlines() if line.startswith("systems.nintendo_snes.options.snes9x_blend")]
    assert " ".join(row.split()[1:]) == "blur (unused) built-in defaults"
    assert "(unused)" not in render(yours)  # yours for the system beats yours for its core
