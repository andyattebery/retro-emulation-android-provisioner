import re
import shutil

import pytest
import yaml

from reap.appdata import data_dir, dump_model, model_from, save_model
from reap.config.builtin import load_builtin, system_ids
from reap.errors import ConfigError
from reap.scan.apps import SCANNERS
from reap.scan.apps.native import Frame, PerGame, Read
from reap.scan.cores import SPECS
from tests.test_appdata import NOVA, NOVA_CONTROLLER, NOVA_SCREEN

SYSTEM_IDS = {
    "arcade_finalburnneo", "arcade_mame2003plus", "atari_2600", "atari_5200", "atari_7800",
    "atari_jaguar", "atari_lynx", "cbs_colecovision", "commodore_64", "microsoft_xbox",
    "microsoft_xbox_360", "nec_supergrafx", "nec_turbografx_16", "nec_turbografx_cd",
    "nintendo_3ds", "nintendo_64", "nintendo_ds", "nintendo_famicom_disk_system",
    "nintendo_game_boy_advance", "nintendo_game_boy_color", "nintendo_game_boy",
    "nintendo_gamecube", "nintendo_nes", "nintendo_pokemon_mini", "nintendo_snes",
    "nintendo_super_game_boy", "nintendo_switch", "nintendo_virtual_boy", "nintendo_wiiu",
    "nintendo_wii", "pico_8", "sega_32x", "sega_cd", "sega_dreamcast", "sega_game_gear",
    "sega_genesis", "sega_master_system", "sega_naomi", "sega_saturn", "sega_sg_1000",
    "snk_neo_geo", "snk_neo_geo_cd", "snk_neo_geo_pocket", "snk_neo_geo_pocket_color",
    "sony_playstation_2", "sony_playstation_3", "sony_playstation_portable",
    "sony_playstation_vita", "sony_playstation",
}


def test_systems_are_exactly_the_49_ids():
    builtin = load_builtin()
    assert len(SYSTEM_IDS) == 49
    assert system_ids(builtin) == SYSTEM_IDS


def test_every_system_starts_disabled():
    systems = load_builtin().defaults["systems"]
    assert [s for s, spec in systems.items() if spec["enabled"] is not False] == []


def test_33_systems_use_retroarch_and_16_standalone():
    systems = load_builtin().defaults["systems"]
    retroarch = [s for s, spec in systems.items() if spec["emulator"] == "retroarch"]
    assert (len(retroarch), len(systems) - len(retroarch)) == (33, 16)


def test_every_emulator_is_in_the_app_catalog_of_22():
    defaults = load_builtin().defaults
    assert len(defaults["apps"]) == 22
    missing = {spec["emulator"] for spec in defaults["systems"].values()} - set(defaults["apps"])
    assert missing == set()


def test_esde_is_in_the_catalog_by_its_package_alone_so_it_comes_from_extra_apks():
    esde = load_builtin().defaults["apps"]["esde"]
    assert esde == {"package": "org.es_de.frontend", "install": False, "hold": False}


def test_cores_are_exactly_the_24_the_systems_use():
    defaults = load_builtin().defaults
    used = {spec["core"] for spec in defaults["systems"].values() if spec["emulator"] == "retroarch"}
    assert len(used) == 24
    assert set(defaults["cores"]) == used


def test_standalone_systems_carry_no_core():
    systems = load_builtin().defaults["systems"]
    assert [s for s, spec in systems.items() if spec["emulator"] != "retroarch" and "core" in spec] == []


def test_only_mupen64plus_next_has_two_builds():
    cores = load_builtin().defaults["cores"]
    multi = {key: spec["builds"] for key, spec in cores.items() if len(spec["builds"]) > 1}
    assert multi == {
        "mupen64plus_next": [{"id": "mupen64plus_next_gles3", "min_gles": 3}, {"id": "mupen64plus_next_gles2"}]
    }


def test_chipset_part_numbers_are_unique():
    chipsets = load_builtin().defaults["chipsets"]
    parts = [p.upper() for spec in chipsets.values() for p in spec["soc_models"]]
    assert len(parts) == len(set(parts))


def test_one_profile_per_target_model():
    profiles = load_builtin().profiles
    assert sorted(p["name"] for p in profiles) == ["pocket-dmg", "rp-nova", "rp5", "thor"]


def test_every_target_model_profile_has_controller_facts():
    profiles = {p["name"]: p for p in load_builtin().profiles}
    assert {n for n, p in profiles.items() if "controller" in p} == {"thor", "rp5", "rp-nova", "pocket-dmg"}
    assert profiles["pocket-dmg"]["controller"]["switch"] is None and set(profiles["pocket-dmg"]["controller"]["arrangements"]) == {"xbox"}
    assert profiles["rp-nova"]["controller"]["arrangements"]["retro"]["slots"]["south"] == {"key": 97}
    assert profiles["pocket-dmg"]["controller"]["arrangements"]["xbox"]["slots"]["r2"] == {"key": 105, "axis": 22, "sign": "+"}
    assert profiles["thor"]["controller"]["arrangements"]["xbox"]["slots"]["r2"] == {"axis": 18, "sign": "+"}


def test_the_thor_profile_picks_no_pack_file_and_no_ds_emulator():
    thor = next(p for p in load_builtin().profiles if p["name"] == "thor")
    assert thor["match"] == {"model": "AYN Thor"}
    assert "pack" not in thor and "systems" not in thor  # its controller facts join it from models/thor.json


def test_the_pack_takes_only_a_version():
    assert load_builtin().defaults["pack"] == {"version": "latest"}


def test_ds_runs_on_watermelonds_and_melonds_stays_in_the_catalog():
    defaults = load_builtin().defaults
    assert defaults["systems"]["nintendo_ds"]["emulator"] == "watermelonds"
    assert {"melonds", "watermelonds"} <= set(defaults["apps"])


def test_ps2_runs_on_armsx2_and_nethersx2_stays_in_the_catalog():
    defaults = load_builtin().defaults
    assert defaults["systems"]["sony_playstation_2"]["emulator"] == "armsx2"
    assert {"nethersx2", "armsx1", "armsx2", "armsx3"} <= set(defaults["apps"])


def test_xbox_runs_on_hakux_and_xemu_stays_in_the_catalog():
    defaults = load_builtin().defaults
    assert defaults["systems"]["microsoft_xbox"]["emulator"] == "hakux"
    assert {"xemu", "hakux"} <= set(defaults["apps"])


def test_the_default_scheme_is_the_one_defaults_md_tables():
    defaults = load_builtin().defaults
    assert defaults["device"] == {"controller_mode": "xbox", "storage": "/storage/emulated/0"}
    assert defaults["settings"] == {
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


def test_every_core_s_facts_hold_the_frames_its_spec_reads():
    apps = load_builtin().apps
    natives = {core: apps.core(core).native for core in SPECS}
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
    assert {app for app, size in native.items() if size is not None} == {"dolphin", "flycast", "ppsspp"}


def shipped_data(tmp_path):
    """A copy of the package's data, for a test to add a models file to."""
    data = tmp_path / "data"
    shutil.copytree(data_dir(), data)
    (data / "models").mkdir(exist_ok=True)
    return data


def test_a_models_file_attaches_to_its_profile(tmp_path):
    data = shipped_data(tmp_path)
    save_model(data / "models", model_from(NOVA))
    nova = next(p for p in load_builtin(data).profiles if p["name"] == "rp-nova")
    assert nova["controller"] == NOVA_CONTROLLER and nova["screen"] == NOVA_SCREEN


def test_a_models_block_that_is_null_isnt_attached(tmp_path):
    data = shipped_data(tmp_path)
    save_model(data / "models", model_from({**NOVA, "controller": None}))
    nova = next(p for p in load_builtin(data).profiles if p["name"] == "rp-nova")
    assert "controller" not in nova and nova["screen"] == NOVA_SCREEN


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
