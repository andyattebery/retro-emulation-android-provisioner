"""A look from RetroArch's own shader pack, through the settings step (docs/topics/writing.md#retroarchs-shader-
presets): a made-up handheld with RetroArch installed and unpacked, the shipped scan, mapping and shader facts."""

import pytest

from reap.appdata import Apps
from reap.errors import DeviceError
from reap.settings import step as step_module
from reap.settings.step import SettingsStep
from tests.fakes import device_props
from tests.test_settings_step import CFG, CFG_PATH, READ, RETROARCH, STORAGE, WRITE, bench, nova_device, planned

APPS = Apps()  # the shader facts take 0.08 s to load: once for the file
CODE = 1763607214  # the build the shipped shader facts describe
DATA_DIR = f"/data/user/0/{RETROARCH}"
ROOT = f"{DATA_DIR}/shaders/shaders_slang"
CONFIG = f"{STORAGE}/RetroArch/config"
INSTALLED = "2026-12-24 00:00:17"
CRT = f'#reference "{ROOT}/crt/crt-gdv-mini-ultra-trinitron.slangp"\n'
CRT_LOOK = CRT + 'sat = "1.000000"\nwarpY = "0.000000"\n'
GRID = f'#reference "{ROOT}/handheld/lcd-grid-v2.slangp"\n'
SNES_PRESET, SNES_CFG = f"{CONFIG}/Snes9x/snes.slangp", f"{CONFIG}/Snes9x/snes.cfg"
CORE_PRESET, CORE_CFG = f"{CONFIG}/Snes9x/Snes9x.slangp", f"{CONFIG}/Snes9x/Snes9x.cfg"
GLOBAL_PRESET = f"{CONFIG}/global.slangp"
BASE = "system_set: none\napps: {retroarch: {settings: {display: {backend: vulkan}}}}\n"
# the Master System has no built-in look: a second system, on another core, that reap leaves alone
SNES_CRT = BASE + "systems: {nintendo_snes: {enabled: true, settings: {display: {shader: crt}}}, sega_master_system: {enabled: true}}\n"
# a model with no profile of its own: the built-in table's numbers, not the Nova's
SCREEN = (1920, 1080)  # neither the SNES nor the NES nearly fills it in whole steps, so what's written is the look's
PROPS = device_props(**{"ro.serialno": "HAND0001", "ro.product.model": "TestHandheld", "ro.build.version.sdk": "33"})
PACK_NOTE = f"retroarch: its shaders are in its own storage, where reap can't look; its record says it unpacked build {CODE}'s"


def cfg(driver="vulkan", record=CODE, **lines):
    keys = {"video_driver": driver, "bundle_assets_extract_last_version": record, "bundle_assets_dst_path": DATA_DIR, **lines}
    return CFG.replace(b'video_driver = "gl"\n', b"") + "".join(f'{key} = "{value}"\n' for key, value in keys.items() if value is not None).encode()


def handheld(tmp_path, config=SNES_CRT, files=None, code=CODE, data_dir=DATA_DIR, **cfg_lines):
    """RetroArch installed, its retroarch.cfg on Vulkan with its bundle unpacked, and `files` in its config folder."""
    dev = nova_device()
    dev.props = PROPS
    dev.packages[RETROARCH] = code
    where = f"    dataDir={data_dir}\n" if data_dir else ""
    dev.dumpsys[RETROARCH] = (
        f"    userId=10100\n    versionCode={code} minSdk=21 targetSdk=28\n{where}    versionName=1.22.2_GIT\n"
        f"    firstInstallTime={INSTALLED}\n" + "".join(f"      {name}: granted=true, flags=[ ]\n" for name in (READ, WRITE))
    )
    dev.remote_files[CFG_PATH] = cfg(**cfg_lines)
    for path, text in (files or {}).items():
        dev.remote_files[path] = text.encode()
    apps = [planned(tmp_path, "retroarch", RETROARCH)]
    return bench(tmp_path, dev, apps, config=config, step=SettingsStep(apps=APPS), held=SCREEN)


def again(b, config):
    """The same device and state, with another config."""
    apps = [planned(b.ws.root, "retroarch", RETROARCH)]
    return bench(b.ws.root, b.dev, apps, config=config, step=SettingsStep(apps=APPS), held=SCREEN)


def shader_lines(plan):
    """The plan's lines about a preset or the switch: the file, the key, and what follows."""
    return [" ".join(line.split()[2:]) for line in plan.lines if ".slangp" in line or "video_shader_enable" in line]


def shader_notes(plan):
    return [note for note in plan.notes if "shader" in note or ".slangp" in note or "unpack" in note]


def apply(b):
    plan = b.step.plan(b.run, b.earlier)
    outcomes = b.step.apply(b.run, plan, b.earlier)
    b.run.state.save()
    return plan, outcomes


def text_of(b, path):
    return b.dev.remote_files[path].decode()


def test_a_look_for_a_system_writes_its_preset_and_its_switch(tmp_path):
    b = handheld(tmp_path)
    plan, outcomes = apply(b)
    assert shader_lines(plan) == [
        "Snes9x/snes.cfg video_shader_enable (absent) -> 'true'",
        "Snes9x/snes.slangp shader (absent) -> 'crt' (sat 1, warpY 0)",
    ]
    assert shader_notes(plan) == [PACK_NOTE]
    assert all(outcome.ok for outcome in outcomes) and "retroarch: wrote Snes9x/snes.slangp" in [o.message for o in outcomes]
    assert text_of(b, SNES_PRESET) == CRT_LOOK and 'video_shader_enable = "true"' in text_of(b, SNES_CFG)
    assert b"video_shader_enable" not in b.dev.remote_files[CFG_PATH]  # the app's own switch is left alone
    assert not any(path.startswith(f"{CONFIG}/Genesis Plus GX") for path in b.dev.remote_files)  # the Master System has no look
    assert b.run.state.presets_written("retroarch", INSTALLED) == {SNES_PRESET: CRT_LOOK}
    second = again(b, SNES_CRT)
    plan = second.step.plan(second.run, second.earlier)
    assert shader_lines(plan) == [] and shader_notes(plan) == []


def test_a_config_with_no_look_touches_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(Apps, "shader_pack", lambda self: pytest.fail("the shader facts were loaded for a config with no look"))
    yours = f"{CONFIG}/Genesis Plus GX/mastersystem.slangp"
    b = handheld(tmp_path, BASE + "systems: {sega_master_system: {enabled: true}}\n", files={yours: GRID})
    plan = b.step.plan(b.run, b.earlier)
    assert shader_lines(plan) == [] and shader_notes(plan) == []


def test_none_sets_the_switch_false_and_writes_no_preset(tmp_path):
    none = BASE + "systems: {nintendo_snes: {enabled: true, settings: {display: {shader: none}}}}\n"
    b = handheld(tmp_path, none, files={SNES_PRESET: GRID}, video_shader_enable="true")  # shaders on for everything
    plan, _outcomes = apply(b)
    assert shader_lines(plan) == ["Snes9x/snes.cfg video_shader_enable (absent) -> 'false'"]
    assert shader_notes(plan) == [] and text_of(b, SNES_PRESET) == GRID  # the preset stays; the switch keeps it from loading
    off = handheld(tmp_path / "off", none)  # already off for the app: nothing to say for the system
    assert shader_lines(off.step.plan(off.run, off.earlier)) == []


CORE_CRT = BASE + "cores: {snes9x: {settings: {display: {shader: crt}}}}\nsystems: {nintendo_snes: {enabled: true}}\n"


def test_the_same_look_as_the_core_needs_no_file_of_its_own(tmp_path):
    b = handheld(tmp_path, CORE_CRT)
    plan, _outcomes = apply(b)
    assert shader_lines(plan) == [
        "Snes9x/Snes9x.cfg video_shader_enable (absent) -> 'true'",
        "Snes9x/Snes9x.slangp shader (absent) -> 'crt' (sat 1, warpY 0)",
    ]
    assert SNES_PRESET not in b.dev.remote_files and SNES_CFG not in b.dev.remote_files


def test_the_same_look_as_the_core_rewrites_a_preset_reap_left_there(tmp_path):
    b = handheld(tmp_path, BASE + "systems: {nintendo_snes: {enabled: true, settings: {display: {shader: lcd-grid}}}}\n")
    apply(b)
    assert text_of(b, SNES_PRESET) == GRID
    moved = again(b, CORE_CRT)  # the look is now the core's: the system's own file would hide it
    plan, _outcomes = apply(moved)
    assert "Snes9x/snes.slangp shader 'handheld/lcd-grid-v2' -> 'crt' (sat 1, warpY 0)" in shader_lines(plan)
    assert text_of(moved, SNES_PRESET) == CRT_LOOK and text_of(moved, CORE_PRESET) == CRT_LOOK


def test_a_look_for_the_app_writes_global_slangp_and_the_switch_in_retroarch_cfg(tmp_path):
    b = handheld(tmp_path, BASE + "settings: {display: {shader: lcd-grid}}\nsystems: {nintendo_snes: {enabled: true}}\n")
    plan, outcomes = apply(b)
    assert shader_lines(plan) == [
        "retroarch.cfg video_shader_enable (absent) -> 'true'",
        "global.slangp shader (absent) -> 'lcd-grid'",
    ]
    assert text_of(b, GLOBAL_PRESET) == GRID and b'video_shader_enable = "true"' in b.dev.remote_files[CFG_PATH]
    assert not any(path.startswith(f"{CONFIG}/Snes9x") for path in b.dev.remote_files)  # the core and the system inherit it
    assert "retroarch: wrote global.slangp" in [o.message for o in outcomes]


def test_a_look_of_yours_for_a_core_beats_the_built_in_one_for_its_system(tmp_path, monkeypatch):
    b = handheld(tmp_path, CORE_CRT)
    b.run.resolved.values["systems"]["nintendo_snes"]["settings"] = {"display": {"shader": "lcd-grid"}}  # as a built-in default is
    plan = b.step.plan(b.run, b.earlier)
    assert shader_lines(plan) == [
        "Snes9x/Snes9x.cfg video_shader_enable (absent) -> 'true'",
        "Snes9x/Snes9x.slangp shader (absent) -> 'crt' (sat 1, warpY 0)",
    ]


GL_NOTE = ("retroarch: a shader needs video_driver vulkan and it is gl here, so none is written;"
           " apps.retroarch.settings.display.backend: vulkan turns them on")


def test_under_gl_nothing_is_written_and_one_note_says_how(tmp_path):
    two = "system_set: none\nsystems: {nintendo_snes: {enabled: true, settings: {display: {shader: crt}}}," \
          " nintendo_nes: {enabled: true, settings: {display: {shader: crt}}}}\n"
    b = handheld(tmp_path, two, driver="gl")
    plan, _outcomes = apply(b)
    assert shader_lines(plan) == [] and shader_notes(plan) == [GL_NOTE]
    assert not any(path.startswith(CONFIG) for path in b.dev.remote_files)
    absent = handheld(tmp_path / "absent", two, driver=None)  # no line: the key's stored default, gl
    assert shader_notes(absent.step.plan(absent.run, absent.earlier)) == [GL_NOTE]


def test_a_driver_for_one_core_names_what_it_leaves_out(tmp_path):
    config = BASE + "cores: {mesen: {settings: {display: {backend: opengl}}}}\nsystems: {" \
        "nintendo_snes: {enabled: true, settings: {display: {shader: crt}}}, nintendo_nes: {enabled: true, settings: {display: {shader: crt}}}}\n"
    b = handheld(tmp_path, config)
    plan = b.step.plan(b.run, b.earlier)
    assert "Snes9x/snes.slangp shader (absent) -> 'crt' (sat 1, warpY 0)" in shader_lines(plan)
    assert not any("Mesen/nes.slangp" in line or "Mesen/nes.cfg video_shader_enable" in line for line in shader_lines(plan))
    assert "retroarch: a shader needs video_driver vulkan and it is gl for nintendo_nes, so none is written for it" in plan.notes


def test_auto_shaders_off_is_noted_for_your_looks_only(tmp_path):
    b = handheld(tmp_path, auto_shaders_enable="false")
    plan = b.step.plan(b.run, b.earlier)
    assert shader_lines(plan) == []
    assert shader_notes(plan) == ["retroarch: auto_shaders_enable is false, so the shaders for nintendo_snes won't take effect"]
    built_in = handheld(tmp_path / "b", BASE + "systems: {nintendo_snes: {enabled: true}}\n", auto_shaders_enable="false")
    built_in.run.resolved.values["systems"]["nintendo_snes"]["settings"] = {"display": {"shader": "crt"}}
    assert shader_notes(built_in.step.plan(built_in.run, built_in.earlier)) == []


def test_overrides_off_writes_no_switch_and_no_preset(tmp_path):
    both = BASE + "systems: {nintendo_snes: {enabled: true, settings: {display: {shader: crt}}}, nintendo_nes: {enabled: true}}\n"
    b = handheld(tmp_path, both, auto_overrides_enable="false")
    b.run.resolved.values["systems"]["nintendo_nes"]["settings"] = {"display": {"shader": "crt"}}  # a built-in look
    plan = b.step.plan(b.run, b.earlier)
    assert shader_lines(plan) == []
    assert "retroarch: auto_overrides_enable is false, so the settings for nintendo_snes won't take effect" in plan.notes


def test_a_number_changed_in_the_config_rewrites_what_reap_wrote(tmp_path):
    b = handheld(tmp_path)
    apply(b)
    changed = again(b, SNES_CRT + "shaders: {crt: {parameters: {sat: 0.95}}}\n")
    plan, _outcomes = apply(changed)
    assert shader_lines(plan) == ["Snes9x/snes.slangp sat '1' -> '0.95'"]
    assert text_of(changed, SNES_PRESET) == CRT + 'sat = "0.950000"\nwarpY = "0.000000"\n'
    assert shader_lines(again(changed, SNES_CRT + "shaders: {crt: {parameters: {sat: 0.95}}}\n").step.plan(changed.run, changed.earlier)) == []


SAVED = CRT + 'warpY = "0.000000"\nsat = "1.200000"\n'  # what RetroArch 1.22.2 saved over reap's file on the RP5, 2026-12-24


def test_a_preset_changed_on_the_device_is_left_and_the_note_says_what_differs(tmp_path):
    b = handheld(tmp_path)
    apply(b)
    b.dev.remote_files[SNES_PRESET] = SAVED.encode()
    later = again(b, SNES_CRT)
    plan, _outcomes = apply(later)
    assert shader_lines(plan) == [] and text_of(later, SNES_PRESET) == SAVED
    assert shader_notes(plan) == [
        "retroarch: Snes9x/snes.slangp was changed on the device (sat 1.2; your config gives 1); reap leaves it"]
    adopted = again(later, SNES_CRT + "shaders: {crt: {parameters: {sat: 1.2}}}\n")  # the config takes the device's number
    plan, outcomes = apply(adopted)
    assert shader_lines(plan) == ["Snes9x/snes.slangp is your config's look already; reap takes it as its own"] and shader_notes(plan) == []
    assert plan.changes  # nothing else is in this plan: without it `reap apply` would stop before recording
    assert "retroarch: Snes9x/snes.slangp is on record as reap's" in [outcome.message for outcome in outcomes]
    assert adopted.run.state.presets_written("retroarch", INSTALLED) == {SNES_PRESET: SAVED}
    quiet = again(adopted, SNES_CRT + "shaders: {crt: {parameters: {sat: 1.2}}}\n")
    assert shader_lines(quiet.step.plan(quiet.run, quiet.earlier)) == []
    reaps = again(adopted, SNES_CRT)  # and from then on the file is reap's again
    assert shader_lines(reaps.step.plan(reaps.run, reaps.earlier)) == ["Snes9x/snes.slangp sat '1.2' -> '1'"]


def test_a_preset_reap_never_wrote_is_left(tmp_path):
    b = handheld(tmp_path, files={SNES_PRESET: GRID})
    plan, _outcomes = apply(b)
    assert shader_lines(plan) == ["Snes9x/snes.cfg video_shader_enable (absent) -> 'true'"] and text_of(b, SNES_PRESET) == GRID
    assert shader_notes(plan) == [
        "retroarch: Snes9x/snes.slangp isn't one reap wrote (it loads handheld/lcd-grid-v2; your config gives crt); reap leaves it"]


def test_several_numbers_that_differ_are_listed_three_and_counted(tmp_path):
    grid = BASE + "systems: {nintendo_snes: {enabled: true, settings: {display: {shader: lcd-grid}}}}\n"
    yours = GRID + 'RSUBPIX_R = "0.5"\nGSUBPIX_G = "0.5"\nBSUBPIX_B = "0.5"\ngain = "2.0"\n'
    b = handheld(tmp_path, grid, files={SNES_PRESET: yours})
    (note,) = shader_notes(b.step.plan(b.run, b.earlier))
    assert note.startswith("retroarch: Snes9x/snes.slangp isn't one reap wrote (BSUBPIX_B 0.5, GSUBPIX_G 0.5, RSUBPIX_R 0.5 and 1 more; your config gives BSUBPIX_B ")
    assert note.endswith(" and 1 more); reap leaves it")


def test_a_preset_reap_cannot_follow_is_left_with_why(tmp_path):
    b = handheld(tmp_path, files={SNES_PRESET: '#reference ":/shaders/shaders_slang/crt/crt-royale.slangp"\n'})
    (note,) = shader_notes(b.step.plan(b.run, b.earlier))
    assert note == ("retroarch: Snes9x/snes.slangp isn't one reap wrote (reap can't follow it: the path"
                    " :/shaders/shaders_slang/crt/crt-royale.slangp starts with a folder RetroArch fills in); reap leaves it")


def test_a_full_preset_of_the_same_look_counts_as_the_configs(tmp_path):
    full = (
        'shaders = "1"\nfeedback_pass = "0"\n'
        f'shader0 = "{ROOT}/crt/shaders/crt-gdv-mini-ultra.slang"\nalias0 = ""\nwrap_mode0 = "clamp_to_border"\n'
        'mipmap_input0 = "false"\nfloat_framebuffer0 = "false"\nsrgb_framebuffer0 = "false"\nscale_type_x0 = "viewport"\n'
        'scale_x0 = "1.000000"\nscale_type_y0 = "viewport"\nscale_y0 = "1.000000"\nsat = "1.000000"\nwarpY = "0.000000"\n'
    )
    b = handheld(tmp_path, files={SNES_PRESET: full})
    plan, _outcomes = apply(b)
    assert shader_lines(plan) == ["Snes9x/snes.cfg video_shader_enable (absent) -> 'true'", "Snes9x/snes.slangp is your config's look already; reap takes it as its own"]
    assert shader_notes(plan) == [] and text_of(b, SNES_PRESET) == full and b.run.state.presets_written("retroarch", INSTALLED) == {SNES_PRESET: full}


def test_a_name_redefined_to_another_preset_rewrites_reaps_file(tmp_path):  # Review Focus 5
    b = handheld(tmp_path)
    apply(b)
    redefined = again(b, SNES_CRT + "shaders: {crt: {presets: [handheld/lcd-grid-v2]}}\n")
    plan, _outcomes = apply(redefined)
    assert shader_lines(plan) == ["Snes9x/snes.slangp shader 'crt/crt-gdv-mini-ultra-trinitron' -> 'crt'"]
    assert text_of(redefined, SNES_PRESET) == GRID


def test_another_preset_in_the_cores_folder_is_noted(tmp_path):
    game = f"{CONFIG}/Snes9x/Super Metroid (USA).slangp"
    b = handheld(tmp_path, files={game: GRID, f"{CONFIG}/Snes9x/Snes9x.opt": "snes9x_region = auto\n"})
    plan = b.step.plan(b.run, b.earlier)
    assert f"retroarch: {game} is the shader for the games it covers; reap leaves it" in plan.notes
    none = BASE + "systems: {nintendo_snes: {enabled: true, settings: {display: {shader: none}}}}\n"
    quiet = handheld(tmp_path / "q", none, files={game: GRID})
    assert shader_notes(quiet.step.plan(quiet.run, quiet.earlier)) == []  # no look that loads on that core: nothing to say


def test_a_preset_that_cannot_be_read_is_that_files_problem(tmp_path):  # Review Focus 4
    two = BASE + "systems: {nintendo_snes: {enabled: true, settings: {display: {shader: crt}}}," \
        " nintendo_nes: {enabled: true, settings: {display: {shader: crt}}}}\n"
    b = handheld(tmp_path, two, files={SNES_PRESET: CRT_LOOK})
    read = b.dev.read

    def unreadable(path):
        if path == SNES_PRESET:
            raise DeviceError("NOVA0001: the command failed: Permission denied")
        return read(path)

    b.dev.read = unreadable
    plan = b.step.plan(b.run, b.earlier)
    assert any("Snes9x/snes.slangp" in problem for problem in plan.problems)
    assert "Mesen/nes.slangp shader (absent) -> 'crt' (sat 1, warpY 0)" in shader_lines(plan)
    assert not any("Snes9x/snes.slangp" in line for line in shader_lines(plan))


def test_retroarch_never_opened_gets_the_one_later_run_note(tmp_path):  # Review Focus 3
    b = handheld(tmp_path)
    del b.dev.remote_files[CFG_PATH]
    plan = b.step.plan(b.run, b.earlier)
    assert not any(".slangp" in line for line in plan.lines) and not plan.problems
    assert "retroarch: its own files aren't there yet; its per-core and per-system files follow on a later run" in plan.notes


def test_a_system_whose_folder_is_its_cores_name_has_one_preset(tmp_path):
    mini = BASE + "systems: {nintendo_pokemon_mini: {enabled: true, settings: {display: {shader: lcd-grid}}}}\n"
    b = handheld(tmp_path, mini)
    plan = b.step.plan(b.run, b.earlier)
    assert shader_lines(plan) == [
        "PokeMini/PokeMini.cfg video_shader_enable (absent) -> 'true'",
        "PokeMini/PokeMini.slangp shader (absent) -> 'lcd-grid'",
    ]


def test_another_build_than_the_facts_is_written_anyway(tmp_path):
    b = handheld(tmp_path, code=1800000000, record=1800000000)
    plan, _outcomes = apply(b)
    assert shader_notes(plan) == [f"retroarch: build 1800000000 is installed and reap's shader facts describe {CODE}; written anyway"]
    assert text_of(b, SNES_PRESET) == CRT_LOOK


def launches(b, on_launch):
    """Count the app's launches, and run `on_launch` at each."""
    seen = []

    def launch(command):
        seen.append(command)
        on_launch()
        return ""

    b.dev._handlers = [(prefix, handler) for prefix, handler in b.dev._handlers if prefix != "monkey -p "]  # the quiet one
    b.dev.on("monkey -p ", launch)
    return seen


def test_a_record_that_is_not_the_builds_opens_the_app_and_waits(tmp_path):
    b = handheld(tmp_path, record=1)  # RetroArch was stopped while it unpacked
    seen = launches(b, lambda: b.dev.remote_files.__setitem__(CFG_PATH, cfg()))
    plan, outcomes = apply(b)
    assert shader_notes(plan) == ["retroarch: it hasn't unpacked its shaders yet; apply opens it once and waits"]
    assert len(seen) == 1 and text_of(b, SNES_PRESET) == CRT_LOOK and all(outcome.ok and not outcome.pending for outcome in outcomes)


def test_a_record_that_never_comes_holds_the_presets_and_writes_the_rest(tmp_path, monkeypatch):
    monkeypatch.setattr(step_module, "UNPACK_WAIT", 3)
    b = handheld(tmp_path, record=0)
    seen = launches(b, lambda: None)
    _plan, outcomes = apply(b)
    assert len(seen) == 1 and SNES_PRESET not in b.dev.remote_files
    assert 'video_shader_enable = "true"' in text_of(b, SNES_CFG)  # its other files are written
    pending = [outcome.message for outcome in outcomes if outcome.pending]
    assert pending == ["retroarch: its shaders aren't unpacked yet, so 1 shader file wasn't written; open retroarch once and"
                       " leave it until it has finished unpacking, then run again"]
    assert b.run.state.presets_written("retroarch", INSTALLED) == {}


def test_no_data_dir_is_the_apps_problem(tmp_path):
    b = handheld(tmp_path, data_dir=None)
    plan = b.step.plan(b.run, b.earlier)
    assert shader_lines(plan) == []
    assert "retroarch: dumpsys package gives no dataDir for it, so reap can't say where its shaders are" in plan.problems


def test_a_bundle_path_that_is_not_the_data_dir_is_the_apps_problem(tmp_path):
    b = handheld(tmp_path, bundle_assets_dst_path="/data/user/10/com.retroarch.aarch64")
    plan = b.step.plan(b.run, b.earlier)
    assert shader_lines(plan) == []
    assert (f"retroarch: bundle_assets_dst_path is /data/user/10/com.retroarch.aarch64, not its own folder {DATA_DIR},"
            " so reap can't say where its shaders are") in plan.problems
    unset = handheld(tmp_path / "u", bundle_assets_dst_path=None)  # the launcher hasn't written it: dataDir stands
    assert "Snes9x/snes.slangp shader (absent) -> 'crt' (sat 1, warpY 0)" in shader_lines(unset.step.plan(unset.run, unset.earlier))


def test_a_preset_changed_between_the_read_and_the_write_fails_that_file(tmp_path):
    b = handheld(tmp_path)
    apply(b)
    changed = again(b, SNES_CRT + "shaders: {crt: {parameters: {sat: 0.95}}}\n")
    plan = changed.step.plan(changed.run, changed.earlier)
    stop = changed.dev.shell

    def save_on_close(command):  # the app saves the preset as it closes, after reap read it
        if command.startswith("am force-stop"):
            changed.dev.remote_files[SNES_PRESET] = SAVED.encode()
        return stop(command)

    changed.dev.shell = save_on_close
    outcomes = changed.step.apply(changed.run, plan, changed.earlier)
    assert text_of(changed, SNES_PRESET) == SAVED
    failed = [outcome.message for outcome in outcomes if not outcome.ok]
    assert failed == [f"retroarch: Snes9x/snes.slangp: {SNES_PRESET} changed since it was read; run plan again"]


def test_a_preset_the_plan_did_not_list_is_not_written(tmp_path):
    b = handheld(tmp_path, files={SNES_PRESET: GRID})  # one reap leaves, so the plan lists none
    plan = b.step.plan(b.run, b.earlier)
    del b.dev.remote_files[SNES_PRESET]  # gone by apply: creating it now would be a change you never saw
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert SNES_PRESET not in b.dev.remote_files
    assert "retroarch: Snes9x/snes.slangp: not in the plan; run plan again" in [o.message for o in outcomes if not o.ok]


def test_a_reinstalled_app_has_no_presets_of_reaps(tmp_path):
    b = handheld(tmp_path)
    apply(b)
    b.dev.dumpsys[RETROARCH] = b.dev.dumpsys[RETROARCH].replace(INSTALLED, "2026-12-25 09:00:00")
    later = again(b, SNES_CRT + "shaders: {crt: {parameters: {sat: 0.95}}}\n")
    plan = later.step.plan(later.run, later.earlier)
    assert shader_lines(plan) == []
    assert shader_notes(plan) == [
        "retroarch: Snes9x/snes.slangp isn't one reap wrote (sat 1; your config gives 0.95); reap leaves it"]


# --- what the branch's review found -------------------------------------------------------------------------------


def test_a_number_that_is_no_number_on_the_device_is_a_note_not_a_crash(tmp_path):
    b = handheld(tmp_path, files={SNES_PRESET: CRT + 'sat = "nan"\nwarpY = "1e999"\n'})
    (note,) = shader_notes(b.step.plan(b.run, b.earlier))
    assert note == ("retroarch: Snes9x/snes.slangp isn't one reap wrote (sat nan, warpY inf; your config gives sat 1,"
                    " warpY 0); reap leaves it")


def test_an_upgrade_in_this_run_has_not_unpacked_its_shaders_yet(tmp_path):
    b = handheld(tmp_path, code=1700000000, record=1700000000)  # the older build, unpacked; the apps step upgrades it
    upgrade = planned(tmp_path, "retroarch", RETROARCH, outcome="upgrade")
    b.earlier["apps"].data = type(b.earlier["apps"].data)((upgrade,))
    assert upgrade.apk.version_code != 1700000000
    plan = b.step.plan(b.run, b.earlier)
    assert shader_notes(plan) == ["retroarch: it hasn't unpacked its shaders yet; apply opens it once and waits"]


def test_the_app_is_closed_again_after_it_was_opened_to_unpack(tmp_path):
    b = handheld(tmp_path, record=1)
    close = step_module._Closing(b.dev, RETROARCH)
    close()  # as after a first run in the same apply
    before = len(b.dev.commands)
    step_module._open_to_unpack(b.dev, RETROARCH, lambda: True, close)
    after = b.dev.commands[before:]
    assert [command.split()[0] for command in after] == ["monkey", "input", "am"] and after[-1] == f"am force-stop {RETROARCH}"


def test_an_unpack_the_device_refuses_to_start_holds_the_presets(tmp_path):
    b = handheld(tmp_path, record=1)
    b.dev._handlers = [(prefix, handler) for prefix, handler in b.dev._handlers if prefix != "monkey -p "]

    def refuse(command):
        raise DeviceError("HAND0001: the command failed: no activity")

    b.dev.on("monkey -p ", refuse)
    _plan, outcomes = apply(b)
    assert SNES_PRESET not in b.dev.remote_files
    assert [o.message for o in outcomes if not o.ok] == [
        "retroarch: opening it once to unpack its files: HAND0001: the command failed: no activity"]


def test_files_that_follow_on_a_later_run_are_not_failures(tmp_path):
    b = handheld(tmp_path)
    saved = b.dev.remote_files.pop(CFG_PATH)  # RetroArch not opened yet
    plan = b.step.plan(b.run, b.earlier)
    b.dev.remote_files[CFG_PATH] = saved  # the cores step opens it before the settings step's apply
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert all(outcome.ok for outcome in outcomes) and SNES_PRESET not in b.dev.remote_files and SNES_CFG not in b.dev.remote_files
    assert [o.message for o in outcomes if o.pending] == [
        "retroarch: its per-core and per-system files follow on the next run; run reap again"]


def test_a_driver_set_for_one_core_is_not_answered_with_the_apps_setting(tmp_path):
    config = BASE + "cores: {snes9x: {settings: {display: {backend: opengl}}}}\n" \
        "systems: {nintendo_snes: {enabled: true, settings: {display: {shader: crt}}}}\n"
    b = handheld(tmp_path, config)
    assert shader_notes(b.step.plan(b.run, b.earlier)) == [
        "retroarch: a shader needs video_driver vulkan and it is gl for nintendo_snes, so none is written for it"]


def test_a_preset_changed_after_the_plan_is_left_and_apply_says_so(tmp_path):
    b = handheld(tmp_path)
    apply(b)
    changed = again(b, SNES_CRT + "shaders: {crt: {parameters: {sat: 0.95}}}\n")
    plan = changed.step.plan(changed.run, changed.earlier)
    changed.dev.remote_files[SNES_PRESET] = SAVED.encode()  # saved in RetroArch's menu before you answered yes
    outcomes = changed.step.apply(changed.run, plan, changed.earlier)
    assert text_of(changed, SNES_PRESET) == SAVED
    assert [o.message for o in outcomes if not o.ok] == [
        "retroarch: Snes9x/snes.slangp wasn't written: it changed on the device since the plan; run plan again"]


def test_a_cores_own_false_reaches_a_system_whose_core_look_cannot_load(tmp_path):
    config = "system_set: none\nsettings: {display: {shader: crt, backend: vulkan}}\n" \
        "cores: {snes9x: {settings: {display: {backend: opengl}}}}\n" \
        "systems: {nintendo_snes: {enabled: true, settings: {display: {backend: vulkan}}}}\n"
    b = handheld(tmp_path, config, files={CORE_CFG: 'video_shader_enable = "false"\n'})
    plan = b.step.plan(b.run, b.earlier)
    assert "Snes9x/snes.cfg video_shader_enable (absent) -> 'true'" in shader_lines(plan)  # the core's false would win otherwise
    assert "Snes9x/snes.slangp shader (absent) -> 'crt' (sat 1, warpY 0)" in shader_lines(plan)


def test_reaps_own_file_is_rewritten_when_the_facts_no_longer_follow_it(tmp_path):
    b = handheld(tmp_path)
    old = f'#reference "{ROOT}/crt/a-preset-an-older-pack-had.slangp"\n'
    b.dev.remote_files[SNES_PRESET] = old.encode()
    b.run.state.record_preset("retroarch", SNES_PRESET, old, INSTALLED)  # reap wrote it for an earlier pack
    plan, _outcomes = apply(b)
    assert "Snes9x/snes.slangp shader 'a preset reap wrote earlier' -> 'crt' (sat 1, warpY 0)" in shader_lines(plan)
    assert text_of(b, SNES_PRESET) == CRT_LOOK


def test_a_leftover_file_of_an_app_not_installed_yet_is_no_problem(tmp_path):
    b = handheld(tmp_path)
    del b.dev.dumpsys[RETROARCH]
    plan = b.step.plan(b.run, b.earlier)
    assert not any("dataDir" in problem for problem in plan.problems) and shader_lines(plan) == []


def test_the_app_look_on_gl_does_not_serve_a_core_on_vulkan(tmp_path):  # "the level below has the look" only where it loads
    config = "system_set: none\nsettings: {display: {shader: crt}}\n" \
        "cores: {snes9x: {settings: {display: {backend: vulkan}}}}\nsystems: {nintendo_snes: {enabled: true}}\n"
    b = handheld(tmp_path, config, driver="gl")
    plan = b.step.plan(b.run, b.earlier)
    assert "Snes9x/Snes9x.slangp shader (absent) -> 'crt' (sat 1, warpY 0)" in shader_lines(plan)
    assert "retroarch: a shader needs video_driver vulkan and it is gl for retroarch, so none is written for it" in plan.notes


def test_a_driver_an_override_on_the_device_holds_keeps_a_look_out(tmp_path):
    config = "system_set: none\nsystems: {nintendo_snes: {enabled: true, settings: {display: {shader: crt}}}}\n"
    b = handheld(tmp_path, config, files={CORE_CFG: 'video_driver = "gl"\n'})  # yours: reap sets no backend here
    plan = b.step.plan(b.run, b.earlier)
    assert shader_lines(plan) == []
    assert "retroarch: a shader needs video_driver vulkan and it is gl for nintendo_snes, so none is written for it" in plan.notes


def test_overrides_off_names_only_a_look_that_is_not_the_one_below(tmp_path):
    config = BASE + "settings: {display: {shader: crt}}\nsystems: {nintendo_snes: {enabled: true}," \
        " nintendo_nes: {enabled: true, settings: {display: {shader: lcd-grid}}}}\n"
    b = handheld(tmp_path, config, auto_overrides_enable="false")
    plan = b.step.plan(b.run, b.earlier)
    assert "retroarch: auto_overrides_enable is false, so the settings for nintendo_nes won't take effect" in plan.notes
    assert "global.slangp shader (absent) -> 'crt' (sat 1, warpY 0)" in shader_lines(plan)  # the app's own level doesn't need overrides


def test_a_preset_of_a_system_with_no_look_is_not_another_games(tmp_path):
    config = BASE + "systems: {sega_genesis: {enabled: true, settings: {display: {shader: crt}}}, sega_game_gear: {enabled: true}}\n"
    yours = f"{CONFIG}/Genesis Plus GX/gamegear.slangp"
    b = handheld(tmp_path, config, files={yours: GRID})
    plan = b.step.plan(b.run, b.earlier)
    assert "Genesis Plus GX/genesis.slangp shader (absent) -> 'crt' (sat 1, warpY 0)" in shader_lines(plan)
    assert not any("the games it covers" in note for note in plan.notes)


def test_the_original_of_a_preset_reap_rewrites_is_kept(tmp_path):
    b = handheld(tmp_path)
    apply(b)
    changed = again(b, SNES_CRT + "shaders: {crt: {parameters: {sat: 0.95}}}\n")
    apply(changed)
    kept = changed.ws.device_dir("HAND0001") / "originals" / RETROARCH / SNES_PRESET.lstrip("/")
    assert kept.read_text() == CRT_LOOK


def test_none_for_a_system_of_an_app_with_no_shader_says_nothing(tmp_path):
    from reap.settings.scoped import _no_folder_notes

    def notes(value):
        b = handheld(tmp_path / value, f"system_set: none\nsystems: {{sony_playstation: {{enabled: true, settings: {{display: {{shader: {value}}}}}}}}}\n")
        return [note.text for note in _no_folder_notes(b.run.resolved, APPS.settings, "duckstation")]

    assert notes("none") == []
    assert notes("crt") == ["duckstation: has no file per folder, so systems.sony_playstation.settings don't apply to it"]


def test_a_look_reap_refuses_to_write_leaves_the_switch_alone(tmp_path, monkeypatch):
    monkeypatch.setattr("reap.settings.shaders.chain_problems", lambda facts, presets: ["made to fail"])
    b = handheld(tmp_path)
    plan = b.step.plan(b.run, b.earlier)
    assert plan.problems and shader_lines(plan) == []


def test_a_preset_that_cannot_be_read_leaves_the_switch_alone(tmp_path):  # what it would turn on isn't known
    b = handheld(tmp_path, files={SNES_PRESET: CRT_LOOK})
    read = b.dev.read

    def unreadable(path):
        if path == SNES_PRESET:
            raise DeviceError("HAND0001: the command failed: Permission denied")
        return read(path)

    b.dev.read = unreadable
    plan = b.step.plan(b.run, b.earlier)
    assert plan.problems and shader_lines(plan) == []


def test_an_unpack_that_fails_to_start_still_closes_the_app(tmp_path):
    b = handheld(tmp_path)
    apply(b)
    b.dev.remote_files[CFG_PATH] = b.dev.remote_files[CFG_PATH].replace(str(CODE).encode(), b"1")  # updated since
    changed = again(b, SNES_CRT + "shaders: {crt: {parameters: {sat: 0.95}}}\n")  # a preset and nothing else to write
    b.dev._handlers = [(prefix, handler) for prefix, handler in b.dev._handlers if prefix != "monkey -p "]

    def slow(command):  # RetroArch came up all the same
        raise DeviceError("HAND0001: the command timed out")

    b.dev.on("monkey -p ", slow)
    _plan, outcomes = apply(changed)
    assert [o.message for o in outcomes if not o.ok] == ["retroarch: opening it once to unpack its files: HAND0001: the command timed out"]
    launched = max(n for n, command in enumerate(b.dev.commands) if command.startswith("monkey"))
    assert f"am force-stop {RETROARCH}" in b.dev.commands[launched:]


@pytest.mark.parametrize("left", [0, 90, len(CRT)])  # nothing, half a line, whole lines
@pytest.mark.parametrize("over", [False, True])  # a new file, and one reap wrote earlier
def test_a_preset_reaps_own_write_cut_off_is_written_again(tmp_path, left, over):
    b = handheld(tmp_path)
    if over:
        apply(b)
    config = SNES_CRT + "shaders: {crt: {parameters: {sat: 0.95}}}\n"
    wanted = CRT + 'sat = "0.950000"\nwarpY = "0.000000"\n'
    shell = b.dev.shell

    def full(command):  # the card is full: cp empties the file and stops part way
        if command.startswith("cp ") and command.endswith(".slangp"):
            b.dev.remote_files[SNES_PRESET] = wanted.encode()[:left]
            raise DeviceError("HAND0001: the command failed: No space left on device")
        return shell(command)

    b.dev.shell = full
    _plan, outcomes = apply(again(b, config))
    assert any("No space left" in o.message for o in outcomes if not o.ok)
    b.dev.shell = shell
    later = again(b, config)
    plan, _outcomes = apply(later)
    assert text_of(b, SNES_PRESET) == wanted and not any("reap leaves it" in note for note in plan.notes)
    assert later.run.state.presets_written("retroarch", INSTALLED) == {SNES_PRESET: wanted}
    assert shader_lines(again(b, config).step.plan(later.run, later.earlier)) == []


def test_a_preset_saved_over_reaps_cut_off_write_is_yours(tmp_path):
    b = handheld(tmp_path)
    shell = b.dev.shell

    def full(command):
        if command.startswith("cp ") and command.endswith(".slangp"):
            b.dev.remote_files[SNES_PRESET] = b""
            raise DeviceError("HAND0001: the command failed: No space left on device")
        return shell(command)

    b.dev.shell = full
    apply(b)
    b.dev.shell = shell
    b.dev.remote_files[SNES_PRESET] = GRID.encode()
    later = again(b, SNES_CRT)
    plan, _outcomes = apply(later)
    assert text_of(b, SNES_PRESET) == GRID and any("reap leaves it" in note for note in plan.notes)


# --- a look of several presets -------------------------------------------------------------------------------------

GBC_PRESET, GBC_CFG = f"{CONFIG}/Gambatte/gbc.slangp", f"{CONFIG}/Gambatte/gbc.cfg"
GBC = BASE + "systems: {nintendo_game_boy_color: {enabled: true, settings: {display: {shader: game-boy-color}}}}\n"
GBC_LOOK = (
    'shaders = "3"\n'
    f'shader0 = "{ROOT}/pixel-art-scaling/shaders/pixel_aa/to_lin.slang"\nfilter_linear0 = "false"\nfloat_framebuffer0 = "true"\nscale_type0 = "source"\n'
    f'shader1 = "{ROOT}/pixel-art-scaling/shaders/pixel_aa/pixel_aa.slang"\nfilter_linear1 = "true"\nscale_type1 = "viewport"\n'
    f'shader2 = "{ROOT}/handheld/shaders/lcd3x.slang"\nfilter_linear2 = "false"\nscale_type2 = "viewport"\n'
)


def gbc_saved(*more):
    """The look as RetroArch saves it over reap's file from its menu: a full preset, each path from the file's folder
    and every pass's lines spelt out (video_shader_write_root_preset)."""
    up = "../../../../../.." + ROOT
    passes = (("pixel-art-scaling/shaders/pixel_aa/to_lin.slang", "false", "true", "source"),
              ("pixel-art-scaling/shaders/pixel_aa/pixel_aa.slang", "true", "false", "viewport"),
              ("handheld/shaders/lcd3x.slang", "false", "false", "viewport"))
    lines = ['shaders = "3"']
    for n, (shader, linear, floating, scale) in enumerate(passes):
        lines += [f'shader{n} = "{up}/{shader}"', f'alias{n} = ""', f'wrap_mode{n} = "clamp_to_border"', f'mipmap_input{n} = "false"',
                  f'filter_linear{n} = "{linear}"', f'float_framebuffer{n} = "{floating}"', f'srgb_framebuffer{n} = "false"',
                  f'scale_type_x{n} = "{scale}"', f'scale_x{n} = "1.000000"', f'scale_type_y{n} = "{scale}"', f'scale_y{n} = "1.000000"']
    return "".join(line + "\n" for line in [*lines, *more])


def test_a_look_of_several_presets_is_one_file_that_lists_their_passes(tmp_path):
    b = handheld(tmp_path, GBC)
    plan, outcomes = apply(b)
    assert shader_lines(plan) == [
        "Gambatte/gbc.cfg video_shader_enable (absent) -> 'true'",
        "Gambatte/gbc.slangp shader (absent) -> 'game-boy-color'",
    ]
    assert all(outcome.ok for outcome in outcomes) and text_of(b, GBC_PRESET) == GBC_LOOK
    assert b.run.state.presets_written("retroarch", INSTALLED) == {GBC_PRESET: GBC_LOOK}
    second = again(b, GBC)
    plan = second.step.plan(second.run, second.earlier)
    assert shader_lines(plan) == [] and shader_notes(plan) == []


def test_a_number_of_a_look_of_several_rewrites_what_reap_wrote(tmp_path):
    b = handheld(tmp_path, GBC)
    apply(b)
    brighter = GBC + "shaders: {game-boy-color: {parameters: {brighten_lcd: 5.0}}}\n"  # the Nova's, in your config
    changed = again(b, brighter)
    plan, _outcomes = apply(changed)
    assert shader_lines(plan) == ["Gambatte/gbc.slangp brighten_lcd '4' -> '5'"]
    assert text_of(changed, GBC_PRESET) == GBC_LOOK + 'brighten_lcd = "5.000000"\n'
    assert shader_lines(again(changed, brighter).step.plan(changed.run, changed.earlier)) == []


def test_what_retroarch_saves_over_a_look_of_several_is_left_with_what_differs(tmp_path):
    b = handheld(tmp_path, GBC)
    apply(b)
    b.dev.remote_files[GBC_PRESET] = gbc_saved().encode()  # saved from the menu with nothing changed: the same look
    same = again(b, GBC)
    plan = same.step.plan(same.run, same.earlier)
    assert shader_lines(plan) == [] and shader_notes(plan) == []
    saved = gbc_saved('brighten_lcd = "5.500000"')
    b.dev.remote_files[GBC_PRESET] = saved.encode()
    later = again(b, GBC)
    plan, _outcomes = apply(later)
    assert shader_lines(plan) == [] and text_of(later, GBC_PRESET) == saved
    assert shader_notes(plan) == [
        "retroarch: Gambatte/gbc.slangp was changed on the device (brighten_lcd 5.5; your config gives 4); reap leaves it"]
    adopted = again(later, GBC + "shaders: {game-boy-color: {parameters: {brighten_lcd: 5.5}}}\n")
    plan, _outcomes = apply(adopted)
    assert shader_lines(plan) == ["Gambatte/gbc.slangp is your config's look already; reap takes it as its own"] and shader_notes(plan) == []


def test_a_look_cut_to_one_preset_rewrites_reaps_file_as_a_reference(tmp_path):
    b = handheld(tmp_path, GBC)
    apply(b)
    one = again(b, GBC + "shaders: {game-boy-color: {presets: [handheld/lcd3x]}}\n")
    plan, _outcomes = apply(one)
    assert shader_lines(plan) == ["Gambatte/gbc.slangp shader 'passes of its own' -> 'game-boy-color'"]
    assert text_of(one, GBC_PRESET) == f'#reference "{ROOT}/handheld/lcd3x.slangp"\n'


def test_a_built_in_look_whose_chain_no_longer_loads_is_the_apps_problem(tmp_path, monkeypatch):
    b = handheld(tmp_path, GBC)
    monkeypatch.setattr("reap.settings.shaders.chain_problems", lambda facts, presets: ["66 passes in all, and RetroArch reads the first 64"])
    plan = b.step.plan(b.run, b.earlier)
    assert not any(".slangp" in line for line in plan.lines)
    assert "retroarch: shaders.game-boy-color doesn't load as it stands: 66 passes in all, and RetroArch reads the first 64" in plan.problems
    one = handheld(tmp_path / "one")  # a look of one preset is walked too
    plan = one.step.plan(one.run, one.earlier)
    assert not any(".slangp" in line for line in plan.lines)
    assert "retroarch: shaders.crt doesn't load as it stands: 66 passes in all, and RetroArch reads the first 64" in plan.problems


# --- the built-in looks -------------------------------------------------------------------------------------------

EVERY = "system_set: up-to-sixth-gen\n"


def test_an_empty_config_on_vulkan_gives_thirteen_systems_their_look(tmp_path):
    b = handheld(tmp_path, EVERY + "apps: {retroarch: {settings: {display: {backend: vulkan}}}}\n")
    lines = shader_lines(b.step.plan(b.run, b.earlier))
    presets = sorted(line for line in lines if ".slangp" in line)
    switches = [line for line in lines if "video_shader_enable" in line]
    assert len(presets) == 13 and len(switches) == 13 and all(line.endswith("(absent) -> 'true'") for line in switches)
    assert "Snes9x/snes.slangp shader (absent) -> 'crt' (sat 1, warpY 0)" in presets
    assert "Genesis Plus GX/gamegear.slangp shader (absent) -> 'lcd-grid'" in presets
    assert "Gambatte/gb.slangp shader (absent) -> 'game-boy'" in presets
    assert not any("retroarch.cfg video_shader_enable" in line or "global.slangp" in line for line in lines)  # the app's own is left
    assert not any("gbc." in line or "gba." in line or "mastersystem." in line for line in lines)  # no look built in for those


def test_an_empty_config_on_gl_writes_no_shader_and_says_how(tmp_path):
    b = handheld(tmp_path, EVERY, driver="gl")
    plan = b.step.plan(b.run, b.earlier)
    assert shader_lines(plan) == [] and shader_notes(plan) == [GL_NOTE]


def test_none_for_every_app_turns_the_built_in_looks_off(tmp_path):
    b = handheld(tmp_path, EVERY + "settings: {display: {shader: none, backend: vulkan}}\n")
    assert shader_lines(b.step.plan(b.run, b.earlier)) == []  # shaders are off already; a `none` of yours beats each built-in look


# --- what the deadline review's planted faults got past ------------------------------------------------------------


def test_an_empty_config_on_an_rp5_settles_in_one_apply(tmp_path):
    """The built-in defaults together, on a target model with its own chip, screen and controller: the 865's driver and
    set, the looks, and whole-number scaling."""
    dev = nova_device()
    dev.props = device_props(**{
        "ro.serialno": "RP5", "ro.product.model": "Retroid Pocket 5", "ro.soc.model": "SM8250", "ro.build.version.sdk": "33"})
    dev.packages, dev.dumpsys = {RETROARCH: CODE}, handheld(tmp_path / "like").dev.dumpsys
    dev.remote_files[CFG_PATH] = cfg(driver=None)  # no line for the driver: RetroArch's default, which isn't Vulkan

    def empty():
        apps = [planned(tmp_path, "retroarch", RETROARCH)]
        return bench(tmp_path, dev, apps, config="{}\n", step=SettingsStep(apps=APPS), held="as shipped")

    b = empty()
    plan, outcomes = apply(b)
    assert not plan.problems and all(outcome.ok for outcome in outcomes)
    assert b'video_driver = "vulkan"' in dev.remote_files[CFG_PATH]
    game_boy = text_of(b, f"{CONFIG}/Gambatte/gb.cfg")
    assert 'video_scale_integer = "true"' in game_boy and 'video_shader_enable = "true"' in game_boy
    assert f"{CONFIG}/Gambatte/gb.slangp" in dev.remote_files and SNES_PRESET in dev.remote_files
    second = empty()
    plan = second.step.plan(second.run, second.earlier)
    assert [line for line in plan.lines if line.startswith("  set")] == [] and not plan.changes


def test_retroarch_is_not_opened_to_unpack_for_a_preset_apply_wont_write(tmp_path):
    b = handheld(tmp_path, files={SNES_PRESET: GRID}, record=1)  # one reap leaves, so the plan lists none
    plan = b.step.plan(b.run, b.earlier)
    del b.dev.remote_files[SNES_PRESET]
    seen = launches(b, lambda: None)
    b.step.apply(b.run, plan, b.earlier)
    assert seen == [] and SNES_PRESET not in b.dev.remote_files


def test_apply_judges_the_unpacking_by_the_build_that_is_installed(tmp_path):
    b = handheld(tmp_path)
    b.earlier["apps"].data = type(b.earlier["apps"].data)((planned(tmp_path, "retroarch", RETROARCH, outcome="upgrade"),))
    seen = launches(b, lambda: None)
    apply(b)  # the upgrade the plan went by failed: the old build is there, its shaders unpacked
    assert seen == [] and text_of(b, SNES_PRESET) == CRT_LOOK


def test_every_preset_of_a_built_in_look_is_walked(tmp_path):
    b = handheld(tmp_path, GBC)
    b.run.resolved.values["shaders"]["game-boy-color"]["presets"] = ["handheld/lcd-grid-v2", "crt/crt-Cyclon"]  # each loads alone
    plan = b.step.plan(b.run, b.earlier)
    assert any("shaders.game-boy-color doesn't load as it stands" in problem for problem in plan.problems)
    assert shader_lines(plan) == []


# --- a shader of the user's own, where a system has a built-in look -----------------------------------------------

BUILT_IN = BASE + "systems: {nintendo_snes: {enabled: true}, nintendo_nes: {enabled: true}, sega_master_system: {enabled: true}}\n"
CRT_NAME = "crt/crt-gdv-mini-ultra-trinitron"
INSTEAD = "To get it, set display.shader there in your config, or remove yours in the app"


def with_yours(tmp_path, files, config=BUILT_IN, **cfg_lines):
    return handheld(tmp_path, config, files=files, **{"video_shader_enable": "true", **cfg_lines})


def kept(b):
    """The plan's notes about a shader of yours, and the presets it writes."""
    plan = b.step.plan(b.run, b.earlier)
    return [note for note in plan.notes if "your own shader" in note], [line.split()[0] for line in shader_lines(plan) if ".slangp" in line]


def keeps(shown, loads, *systems):
    return f"retroarch: your own shader {shown} ({loads}) stays for {' and '.join(systems)}; the built-in look isn't written there. {INSTEAD}"


def test_a_built_in_look_leaves_the_systems_your_own_shader_covers(tmp_path):
    b = with_yours(tmp_path, {GLOBAL_PRESET: GRID})
    said = [keeps("global.slangp", "handheld/lcd-grid-v2", "nintendo_nes", "nintendo_snes")]
    assert kept(b) == (said, [])
    plan, _outcomes = apply(b)
    assert shader_lines(plan) == [] and text_of(b, GLOBAL_PRESET) == GRID and SNES_PRESET not in b.dev.remote_files
    second = again(b, BUILT_IN)
    assert not second.step.plan(second.run, second.earlier).changes and kept(second) == (said, [])


def test_your_shader_for_one_core_keeps_only_its_systems(tmp_path):
    b = with_yours(tmp_path / "core", {CORE_PRESET: CRT})
    assert kept(b) == ([keeps("Snes9x/Snes9x.slangp", CRT_NAME, "nintendo_snes")], ["Mesen/nes.slangp"])
    both = with_yours(tmp_path / "both", {CORE_PRESET: CRT, GLOBAL_PRESET: GRID})  # RetroArch takes a core's before the app's
    assert kept(both) == ([keeps("global.slangp", "handheld/lcd-grid-v2", "nintendo_nes"), keeps("Snes9x/Snes9x.slangp", CRT_NAME, "nintendo_snes")], [])


def test_your_shader_covers_a_system_only_where_shaders_are_on(tmp_path):
    yours, looks = {GLOBAL_PRESET: GRID}, ["Mesen/nes.slangp", "Snes9x/snes.slangp"]
    assert kept(with_yours(tmp_path / "off", yours, video_shader_enable="false")) == ([], looks)
    snes_off = {**yours, SNES_CFG: 'video_shader_enable = "false"\n'}
    assert kept(with_yours(tmp_path / "snes", snes_off)) == ([keeps("global.slangp", "handheld/lcd-grid-v2", "nintendo_nes")], looks[1:])
    on_gl = with_yours(tmp_path / "gl", yours, driver="gl")  # it loads once this apply has turned Vulkan on
    assert kept(on_gl) == ([keeps("global.slangp", "handheld/lcd-grid-v2", "nintendo_nes", "nintendo_snes")], [])


def test_a_look_in_your_config_is_written_over_a_shader_of_yours(tmp_path):
    assert kept(with_yours(tmp_path, {GLOBAL_PRESET: GRID}, SNES_CRT)) == ([], ["Snes9x/snes.slangp"])


def test_a_preset_reap_wrote_for_the_app_is_not_your_own(tmp_path):
    b = handheld(tmp_path, BASE + "settings: {display: {shader: lcd-grid}}\nsystems: {nintendo_snes: {enabled: true}}\n")
    apply(b)
    assert text_of(b, GLOBAL_PRESET) == GRID
    assert kept(again(b, BUILT_IN)) == ([], ["Mesen/nes.slangp", "Snes9x/snes.slangp"])  # the look is out of the config, its file still there
    b.dev.remote_files[GLOBAL_PRESET] = CRT.encode()  # and now it's yours
    assert kept(again(b, BUILT_IN)) == ([keeps("global.slangp", CRT_NAME, "nintendo_nes", "nintendo_snes")], [])


def test_a_system_reap_gave_its_look_keeps_it_when_you_save_a_shader_for_the_app(tmp_path):
    b = with_yours(tmp_path, {})
    apply(b)
    b.dev.remote_files[GLOBAL_PRESET] = GRID.encode()
    brighter = BUILT_IN + "shaders: {crt: {parameters: {sat: 0.95}}}\n"
    assert kept(again(b, brighter)) == ([], ["Mesen/nes.slangp", "Snes9x/snes.slangp"])


def test_a_shader_of_yours_that_cannot_be_read_stays_and_fails_nothing(tmp_path):
    b = with_yours(tmp_path, {GLOBAL_PRESET: GRID})
    read = b.dev.read

    def unreadable(path):
        if path == GLOBAL_PRESET:
            raise DeviceError("HAND0001: the command failed: Permission denied")
        return read(path)

    b.dev.read = unreadable
    assert b.step.plan(b.run, b.earlier).problems == []
    ((note,), presets) = kept(b)
    assert note.startswith("retroarch: your own shader global.slangp stays for nintendo_nes and nintendo_snes") and presets == []


def test_a_shader_of_yours_reap_cannot_follow_stays_too(tmp_path):
    ((note,), presets) = kept(with_yours(tmp_path, {GLOBAL_PRESET: '#reference "/sdcard/mine.slangp"\n'}))
    assert note.startswith("retroarch: your own shader global.slangp stays for nintendo_nes and nintendo_snes") and presets == []


def test_your_shader_for_a_systems_own_folder_is_left_under_a_built_in_look_too(tmp_path):
    b = with_yours(tmp_path, {SNES_PRESET: GRID})
    assert kept(b) == ([], ["Mesen/nes.slangp"])
    assert any(note.startswith("retroarch: Snes9x/snes.slangp isn't one reap wrote") for note in b.step.plan(b.run, b.earlier).notes)


@pytest.mark.parametrize("path, systems, presets", [
    (GLOBAL_PRESET, "nintendo_nes and nintendo_snes", []), (CORE_PRESET, "nintendo_snes", ["Mesen/nes.slangp"])])
def test_a_cut_off_shader_that_isnt_reaps_stays(tmp_path, path, systems, presets):
    b = with_yours(tmp_path, {path: CRT[:90]})  # no record of reap's: whose write it was isn't known, so it's yours
    ((note,), written) = kept(b)
    assert f" stays for {systems};" in note and written == presets
    apply(b)
    assert text_of(b, path) == CRT[:90]


def test_a_cut_off_shader_in_a_systems_own_folder_is_left(tmp_path):
    b = with_yours(tmp_path, {SNES_PRESET: CRT[:90]})
    assert kept(b) == ([], ["Mesen/nes.slangp"])
    apply(b)
    assert text_of(b, SNES_PRESET) == CRT[:90]


def test_the_built_in_look_comes_once_your_shader_is_removed(tmp_path):
    b = with_yours(tmp_path, {GLOBAL_PRESET: GRID})
    apply(b)
    del b.dev.remote_files[GLOBAL_PRESET]
    apply(again(b, BUILT_IN))
    assert text_of(b, SNES_PRESET) == CRT_LOOK


@pytest.mark.parametrize("held, raw, written", [("gl", "vulkan", True), ("vulkan", "gl", False)])
def test_a_look_goes_by_a_raw_backend_in_the_plan_that_writes_it(tmp_path, held, raw, written):
    config = "system_set: none\napps: {retroarch: {raw: {retroarch.cfg: {video_driver: %s}}}}\n" % raw
    b = handheld(tmp_path, config + "systems: {nintendo_snes: {enabled: true, settings: {display: {shader: crt}}}}\n", driver=held)
    plan = b.step.plan(b.run, b.earlier)
    assert bool(shader_lines(plan)) == written
    assert any("a shader needs video_driver vulkan" in note for note in plan.notes) == (not written)
