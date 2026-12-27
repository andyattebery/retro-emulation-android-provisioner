import re
import shutil

import pytest
import yaml

from reap.appdata import (
    chain_problems, data_dir, dump_model, load_shaders, loaded_look, loaded_text, look_text, model_from, resolve_preset,
    save_model,
)
from reap.config.builtin import load_builtin, system_ids
from reap.config.merge import Layer, merge_layers
from reap.config.resolve import resolve
from reap.config.validate import shader_problems
from reap.device.facts import DeviceFacts
from reap.errors import ConfigError
from reap.scan.apps import SCANNERS
from reap.scan.apps.native import Frame, PerGame, Read
from reap.scan.cores import SPECS
from tests.test_appdata import NOVA, NOVA_CONTROLLER, NOVA_SCREEN


def test_every_emulator_is_in_the_app_catalog_of_22():
    defaults = load_builtin().defaults
    assert len(defaults["apps"]) == 22
    missing = {spec["emulator"] for spec in defaults["systems"].values()} - set(defaults["apps"])
    assert missing == set()


def test_standalone_systems_carry_no_core():
    systems = load_builtin().defaults["systems"]
    assert [s for s, spec in systems.items() if spec["emulator"] != "retroarch" and "core" in spec] == []


def test_only_mupen64plus_next_has_two_builds():
    cores = load_builtin().defaults["cores"]
    multi = {key: spec["builds"] for key, spec in cores.items() if len(spec["builds"]) > 1}
    assert multi == {
        "mupen64plus_next": [{"id": "mupen64plus_next_gles3", "min_gles": 3}, {"id": "mupen64plus_next_gles2"}]
    }


def test_each_spec_names_the_build_a_target_model_gets():
    cores = load_builtin().defaults["cores"]
    assert {core: spec.build or core for core, spec in SPECS.items()} == {core: entry["builds"][0]["id"] for core, entry in cores.items()}


def test_every_target_model_profile_has_controller_facts():
    profiles = {p["name"]: p for p in load_builtin().profiles}
    assert {n for n, p in profiles.items() if "controller" in p} == {"thor", "rp5", "rp-nova", "pocket-dmg"}
    assert profiles["pocket-dmg"]["controller"]["switch"] is None and set(profiles["pocket-dmg"]["controller"]["arrangements"]) == {"xbox"}
    assert profiles["rp-nova"]["controller"]["arrangements"]["retro"]["slots"]["south"] == {"key": 97}
    assert profiles["pocket-dmg"]["controller"]["arrangements"]["xbox"]["slots"]["r2"] == {"key": 105, "axis": 22, "sign": "+"}
    assert profiles["thor"]["controller"]["arrangements"]["xbox"]["slots"]["r2"] == {"axis": 18, "sign": "+"}


def test_the_default_scheme_is_the_one_defaults_md_tables():
    defaults = load_builtin().defaults
    assert defaults["device"] == {"controller_mode": "xbox", "storage": "/storage/emulated/0"}
    assert {group: values for group, values in defaults["settings"].items() if group != "display"} == {
        "hotkeys": {"modifier": "select", "menu": "west", "save_state": "r1", "load_state": "l1",
                    "fast_forward": "r2", "exit": "start", "show_fps": "north"},
        "controls": {"layout": "xbox"},
        "folders": {"roms": "ROMs", "system_files": "BIOS", "saves": "Save Files", "states": "Save States"},
    }


def test_the_folder_table_covers_the_49_systems_with_esde_system_names():
    builtin = load_builtin()
    folders = builtin.apps.folders()
    assert set(folders) == system_ids(builtin) and len(set(folders.values())) == 49
    systems = builtin.apps.stored("esde").facts.systems
    assert all(folder in systems and systems[folder].folder == folder for folder in folders.values())


def test_every_core_has_stored_facts_with_a_library_name():
    builtin = load_builtin()
    cores = builtin.defaults["cores"]
    facts = {core: builtin.apps.core(core) for core in cores}
    assert [core for core, stored in facts.items() if stored is None or not stored.library_name] == []
    assert len(cores) == 24 and len({stored.library_name for stored in facts.values()}) == 24


def test_the_shipped_shader_facts_load_and_every_usable_preset_resolves():
    """What breaks it: a change to the dumper or the loader that leaves the shipped file unreadable, or to the resolver
    that a real chain trips."""
    facts = load_shaders(data_dir() / "shaders", "retroarch")
    assert facts.build.package == load_builtin().defaults["apps"]["retroarch"]["package"]
    for name, preset in facts.presets.items():
        if preset.unusable is None:
            resolve_preset(facts, name)
            # no usable preset of this pack is one RetroArch's Vulkan driver would refuse or cut short by itself; one
            # that a later pack brings is refused by name when a look uses it, not marked unusable
            assert chain_problems(facts, [name]) == [], name


def test_every_built_in_shader_name_is_right_for_the_stored_facts():
    """What breaks it: a look in defaults.yaml or a number in a profile that RetroArch's stored shader pack doesn't have.
    The config checks only the looks your own tiers touch, so this is what stands in for the built-in ones."""
    builtin = load_builtin()
    facts = builtin.apps.shader_pack()
    tables = [("defaults", builtin.defaults["shaders"])]
    for profile in builtin.profiles:
        layers = [Layer(1, "defaults", {"shaders": builtin.defaults["shaders"]}), Layer(3, profile["name"], {"shaders": profile.get("shaders", {})})]
        tables.append((profile["name"], merge_layers(layers).values["shaders"]))
    assert sorted(builtin.defaults["shaders"]) == ["crt", "game-boy", "game-boy-advance", "game-boy-color", "lcd-grid"]
    assert builtin.defaults["shaders"]["game-boy-advance"] == {
        "presets": ["handheld/color-mod/gba-color", "pixel-art-scaling/pixel_aa", "handheld/lcd3x"]}
    assert builtin.defaults["shaders"]["game-boy-color"] == {"presets": ["pixel-art-scaling/pixel_aa", "handheld/lcd3x"]}
    for where, table in tables:
        assert [problem for name, entry in table.items() for problem in shader_problems(name, entry, facts)] == [], where


def test_what_reap_writes_for_a_look_of_several_real_presets_loads_as_the_look():
    """What breaks it: a composed file that leaves out part of a real preset: the passes of one that is `#reference`
    lines, a texture, an alias, a value a preset sets itself."""
    builtin = load_builtin()
    facts = builtin.apps.shader_pack()
    root, at = "/data/user/0/com.retroarch.aarch64/shaders/shaders_slang", "/storage/emulated/0/RetroArch/config/mGBA/gba.slangp"
    stacks = [entry["presets"] for entry in builtin.defaults["shaders"].values() if len(entry["presets"]) > 1]
    stacks += [
        ["pixel-art-scaling/pixel_aa", "handheld/lcd-grid-v2"],  # the second sets fourteen values of its own
        ["handheld/color-mod/gba-color", "handheld/simpletex_lcd"],  # textures in both
        ["presets/crt-geom-simple", "handheld/lcd3x"],
        ["handheld/gameboy", "handheld/lcd3x"],  # five passes with an alias each
    ]
    assert len(stacks) == 6
    for presets in stacks:
        assert chain_problems(facts, presets) == [], presets
        written = look_text(facts, root, presets, {"brighten_lcd": 5.0})
        assert loaded_text(facts, written, at, root) == loaded_look(facts, presets, {"brighten_lcd": 5.0}), presets
    gba = loaded_look(facts, builtin.defaults["shaders"]["game-boy-advance"]["presets"])
    assert len(gba.passes) == 5 and sorted(gba.textures) == ["SamplerLUT1", "SamplerLUT2"] and len(gba.values) == 10
    reference = next(name for name, preset in facts.presets.items() if preset.reference and preset.unusable is None)
    several = loaded_look(facts, [reference, "handheld/lcd3x"])
    assert several.passes[:-1] == loaded_look(facts, [reference]).passes and several.passes[-1].shader == "handheld/shaders/lcd3x.slang"


def test_the_systems_with_a_built_in_look():
    systems = load_builtin().defaults["systems"]
    looks = {system: spec["settings"]["display"]["shader"] for system, spec in systems.items() if "settings" in spec}
    assert all(spec["settings"] == {"display": {"shader": looks[system]}} for system, spec in systems.items() if "settings" in spec)
    assert sorted(system for system, look in looks.items() if look == "crt") == [
        "arcade_finalburnneo", "arcade_mame2003plus", "nec_turbografx_16", "nec_turbografx_cd", "nintendo_nes", "nintendo_snes",
        "sega_32x", "sega_cd", "sega_genesis", "snk_neo_geo_cd"]
    assert sorted(system for system, look in looks.items() if look == "lcd-grid") == ["sega_game_gear", "snk_neo_geo_pocket_color"]
    assert [system for system, look in looks.items() if look == "game-boy"] == ["nintendo_game_boy"]
    assert len(looks) == 13 and all(systems[system]["emulator"] == "retroarch" for system in looks)


def test_a_nova_gets_its_own_shader_numbers():
    builtin = load_builtin()

    def table(model, soc):
        facts = DeviceFacts("X1", "X1", "Retroid", model, "x", soc, ("arm64-v8a",), 33, 3)
        return resolve(builtin, {}, facts)

    nova, rp5 = table("Retroid Pocket Nova", "QCS8550"), table("Retroid Pocket 5", "SM8250")
    assert nova.values["shaders"]["crt"]["parameters"] == {"warpY": 0.0, "sat": 1.1}
    assert nova.sources[("shaders", "crt", "parameters", "sat")] == 'built-in model profile "rp-nova"'
    assert nova.values["shaders"]["game-boy"]["parameters"] == {
        "GRID_INTENSITY": 0.9, "DARKEN_GRID": 0.15, "BACKGROUND_INTENSITY": 0.8, "DARKEN_COLOUR": 0.25}
    assert nova.values["shaders"]["game-boy-advance"]["parameters"] == {"mode": 2.0, "darken_screen": 0.4, "brighten_lcd": 6.0}
    assert nova.values["shaders"]["game-boy-color"]["parameters"] == {"brighten_lcd": 5.0}
    assert rp5.values["shaders"]["crt"]["parameters"] == {"warpY": 0.0, "sat": 1.0}
    assert "parameters" not in rp5.values["shaders"]["game-boy-advance"] and "parameters" not in rp5.values["shaders"]["game-boy-color"]
    assert "parameters" not in rp5.values["shaders"]["game-boy"]  # the pack's own numbers


def test_every_core_s_facts_hold_the_frames_its_spec_reads():
    apps = load_builtin().apps
    frames = {core: apps.core(core).native for core in SPECS}
    assert {core: {system: frame.at for system, frame in each.items()} for core, each in frames.items()} == {
        core: {system: frame.at for system, frame in spec.native.items()} for core, spec in SPECS.items()
    }
    natives = {core: {system: frame.native for system, frame in each.items()} for core, each in frames.items()}
    assert {core: set(native) for core, native in natives.items()} == {core: set(spec.native) for core, spec in SPECS.items()}
    assert {system for native in natives.values() for system, frame in native.items() if frame is None} == {
        system for spec in SPECS.values() for system, frame in spec.native.items() if isinstance(frame, PerGame)
    }
    for core, spec in SPECS.items():
        for system, frame in spec.native.items():
            if isinstance(frame, Frame):
                stored = natives[core][system]
                for number, value in zip((frame.width, frame.height, frame.aspect), (*stored.size, stored.aspect)):
                    assert isinstance(number, Read) or round(number.value, 3) == value, (core, system)


def test_the_apps_whose_scanner_reads_a_1x_size():
    apps = load_builtin().apps
    native = {app: apps.stored(app).facts.native for app in SCANNERS}
    assert {app for app, size in native.items() if size is not None} == {"armsx2", "dolphin", "flycast", "hakux", "ppsspp"}


def shipped_data(tmp_path):
    """A copy of the package's data, for a test to add a models file to."""
    data = tmp_path / "data"
    shutil.copytree(data_dir(), data)
    (data / "models").mkdir(exist_ok=True)
    return data


def test_a_models_block_that_is_null_isnt_attached(tmp_path):
    data = shipped_data(tmp_path)
    save_model(data / "models", model_from({**NOVA, "controller": None}))
    nova = next(p for p in load_builtin(data).profiles if p["name"] == "rp-nova")
    assert "controller" not in nova and nova["screen"] == NOVA_SCREEN


def test_a_system_set_naming_no_system_of_reaps_is_refused(tmp_path):
    data = shipped_data(tmp_path)
    (data / "system_sets.yaml").write_text("old: {description: d, systems: [nintendo_sness]}\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="did you mean `nintendo_snes`"):
        load_builtin(data)


def test_a_models_file_for_no_profile_is_refused(tmp_path):
    data = shipped_data(tmp_path)
    save_model(data / "models", model_from({**NOVA, "profile": "rp-nine"}))
    with pytest.raises(ConfigError, match="models/rp-nine.json: no built-in profile named rp-nine"):
        load_builtin(data)


@pytest.mark.parametrize("facts, block", [("controller", NOVA_CONTROLLER), ("screen", NOVA_SCREEN)])
def test_a_profiles_yaml_block_beside_a_models_file_is_refused(tmp_path, facts, block):
    data = shipped_data(tmp_path)
    profiles = yaml.safe_load((data / "profiles.yaml").read_text(encoding="utf-8"))
    next(p for p in profiles["profiles"] if p["name"] == "rp-nova")[facts] = block
    (data / "profiles.yaml").write_text(yaml.safe_dump(profiles), encoding="utf-8")
    save_model(data / "models", model_from({**NOVA, "screen": None}))  # refused even where the file's own block is null
    with pytest.raises(ConfigError, match=re.escape(f"built-in profiles.yaml: rp-nova's {facts} facts live in models/rp-nova.json")):
        load_builtin(data)


def test_a_models_file_named_for_another_profile_is_refused(tmp_path):
    data = shipped_data(tmp_path)
    (data / "models" / "thor.json").write_text(dump_model(model_from(NOVA)), encoding="utf-8")
    with pytest.raises(ConfigError, match="models/thor.json: it is rp-nova's, not thor's"):
        load_builtin(data)


def test_no_built_in_tier_turns_the_library_on():
    builtin = load_builtin()
    tiers = (builtin.defaults, *builtin.profiles)
    assert [tier for tier in tiers if "library" in tier or any("library" in spec for spec in tier.get("systems", {}).values())] == []
