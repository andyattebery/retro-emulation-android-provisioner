"""The display settings on the shipped mappings, stored scans and cores' facts: what reaches each app's files, and how
(docs/topics/settings.md#display)."""

import pytest

from reap.appdata import Apps, Screen, load_settings
from reap.config.builtin import load_builtin
from reap.config.resolve import resolve
from reap.config.settings import effective
from reap.device.facts import DeviceFacts
from reap.settings.rules import Fit
from reap.settings.wanted import Instruction, KeyChange, Note, app_wanted
from tests.test_settings_step import CFG_PATH, OVERRIDES_ON, RA_CONFIG, nova_bench, set_lines

WIDE = Screen("Built-in Screen", (1920, 1080), (1080, 1920), (60,))
apps, settings = Apps(), load_settings()


def display(app, soc="", screen=WIDE, **values):
    """What `app` gets for display settings of yours on a device with `soc`, as {key: value}, and its display notes."""
    facts = DeviceFacts(connection_id="X1", serial="X1", manufacturer="", model="", codename="", soc_model=soc,
                        abis=("arm64-v8a",), sdk=33, gles_major=3)
    effects = effective(resolve(load_builtin(), {"settings": {"display": values}} if values else {}, facts), settings, app=app)
    stored = apps.stored(app)
    got = app_wanted(app, apps.mapping(app), stored, settings, effects, None, fit=Fit(screen, stored.facts.native))
    changes = {c.key[-1]: c.value for c in got if isinstance(c, KeyChange) and c.label.startswith("display.")}
    return changes, [n.text for n in got if isinstance(n, Note) and "display." in n.text]


def test_each_app_takes_a_backend_and_a_filter_in_its_own_words():
    yours = {"backend": "vulkan", "filter": "bilinear"}
    assert display("retroarch", **yours)[0].items() >= {"video_driver": "vulkan", "video_smooth": "true"}.items()
    assert display("ppsspp", **yours)[0].items() >= {"GraphicsBackend": "3 (VULKAN)", "BufferFiltering": "1"}.items()
    assert display("flycast", **yours)[0].items() >= {"pvr.rend": "4", "rend.LinearInterpolation": "yes"}.items()
    assert display("dolphin", **yours) == ({"AspectRatio": "0", "GFXBackend": "Vulkan"}, ["dolphin display.filter: no key for it"])


def test_a_shape_ppsspp_has_no_room_for_is_a_note():
    assert display("ppsspp", aspect="stretch") == ({"DisplayStretch": "True"}, [])
    assert display("ppsspp", aspect="16:9") == ({}, ["ppsspp display.aspect: it has no 16:9"])


def test_the_built_in_defaults_note_nothing_and_write_no_resolution_filter_or_backend():
    got = {app: display(app) for app in ("retroarch", "dolphin", "ppsspp", "flycast")}
    assert {app: notes for app, (_changes, notes) in got.items()} == dict.fromkeys(got, [])
    assert {app: sorted(changes) for app, (changes, _notes) in got.items()} == {
        "retroarch": ["aspect_ratio_index"], "dolphin": ["AspectRatio"], "ppsspp": ["DisplayStretch"], "flycast": []}


def test_auto_reaches_the_pictures_own_height_on_a_chipset_reap_doesnt_know():
    assert display("dolphin", resolution_scale="auto")[0]["InternalResolution"] == "3"  # 528 lines, 1080 shown
    assert display("ppsspp", resolution_scale="auto")[0]["InternalResolution"] == "4"
    assert display("flycast", resolution_scale="auto")[0]["rend.Resolution"] == "1440"  # its 3x, by height
    assert display("flycast", resolution_scale="auto", resolution_scale_max=2)[0]["rend.Resolution"] == "960"
    assert display("flycast", resolution_scale=5, resolution_scale_max=2)[0]["rend.Resolution"] == "2400"  # yours, as written


@pytest.mark.parametrize("soc, screen, scales", [
    ("SM8250", (1920, 1080), {"dolphin": "1", "ppsspp": "2", "flycast": "960"}),  # each at its ceiling
    ("QCS8550", (1280, 960), {"dolphin": "3", "ppsspp": "4", "flycast": "1440"}),  # PPSSPP's picture is 725 lines there
])
def test_a_known_chipset_fits_each_apps_scale_to_the_screen_under_its_ceiling(soc, screen, scales):
    held = Screen("Built-in Screen", screen, screen, (60,))
    got = {app: display(app, soc=soc, screen=held)[0] for app in scales}
    assert {app: changes.get("InternalResolution", changes.get("rend.Resolution")) for app, changes in got.items()} == scales


def test_retroarch_draws_with_vulkan_on_an_865_unless_you_say_otherwise():
    assert display("retroarch", soc="SM8250")[0]["video_driver"] == "vulkan"
    assert display("retroarch", soc="SM8250", backend="opengl")[0]["video_driver"] == "gl"  # yours for every app, over its for one
    assert "GFXBackend" not in display("dolphin", soc="SM8250")[0]
    for unchecked in ("QCS8550", ""):  # no device of the family has been tried
        assert "video_driver" not in display("retroarch", soc=unchecked)[0]


def test_your_ceiling_for_every_app_beats_a_chipsets_for_one():
    assert display("dolphin", soc="SM8250", resolution_scale_max=3)[0]["InternalResolution"] == "2"  # two reach 0.95 of 1080


def test_armsx2_and_hakux_are_asked_for_what_they_dont_start_with(tmp_path):
    def asked(app, soc, **values):
        facts = DeviceFacts(connection_id="X1", serial="X1", manufacturer="", model="", codename="", soc_model=soc,
                            abis=("arm64-v8a",), sdk=33, gles_major=3)
        effects = effective(resolve(load_builtin(), {"settings": {"display": values}} if values else {}, facts), settings, app=app)
        stored = apps.stored(app)
        got = app_wanted(app, apps.mapping(app), stored, settings, effects, None, fit=Fit(WIDE, stored.facts.native))
        return [i.text for i in got if isinstance(i, Instruction) and i.label.startswith("display.") and not i.is_default], [
            n.text for n in got if isinstance(n, Note) and "display." in n.text]

    assert asked("armsx2", "SM8250") == asked("hakux", "SM8250") == ([], [])  # 1x, as each starts
    scale = "display.resolution_scale: %s = 2x"
    assert asked("armsx2", "SM8550") == ([scale % "All Settings > Renderer > Display & Resolution: Upscale"], [])
    assert asked("hakux", "SM8550") == ([scale % "Settings > Graphics: Resolution scale"], [])
    yours = asked("hakux", "", resolution_scale=5, filter="nearest", backend="vulkan", aspect="4:3")
    assert yours == (["display.aspect: Settings > Display: Aspect ratio = 4:3"], [
        "hakux display.filter: it has no nearest", "hakux display.resolution_scale: it has no 5", "hakux display.backend: no key for it"])
    past = {"resolution_scale": "auto", "resolution_target": 2}  # 5x would reach it, and hakuX stops at 4x
    assert asked("hakux", "", **past) == ([scale.replace("2x", "4x") % "Settings > Graphics: Resolution scale"], [])
    assert asked("armsx2", "", **past) == ([scale.replace("2x", "5x") % "All Settings > Renderer > Display & Resolution: Upscale"], [])
    assert asked("armsx2", "", filter="nearest", aspect="stretch")[0] == [
        "display.aspect: All Settings > Renderer > Display & Resolution: Display Mode = Stretch",
        "display.filter: All Settings > Renderer > Display Effects: Display Filter = Nearest"]


SYSTEMS = ("nintendo_game_boy", "nintendo_snes", "nintendo_pokemon_mini", "sega_saturn")
WHOLE = "settings: {display: {integer_scale: true}}\nsystems: {%s}\n" % ", ".join(f"{system}: {{enabled: true}}" for system in SYSTEMS)


def on_a_wide_screen(tmp_path, config, **files):
    b = nova_bench(tmp_path, config=config, **files)
    b.run.resolved.values["screen"]["screens"][0].update(held=[1920, 1080], panel=[1920, 1080])
    return b


def whole(plan):
    """The plan's lines for RetroArch's whole-number key: each file, and what follows the change."""
    return [(line[34:58].strip(), line.partition(" -> ")[2]) for line in set_lines(plan) if "video_scale_integer" in line]


def test_whole_steps_go_to_the_systems_they_fit_each_with_why(tmp_path):
    b = on_a_wide_screen(tmp_path, WHOLE)
    plan = b.step.plan(b.run, b.earlier)
    assert whole(plan) == [
        ("Gambatte/gb.cfg", "'true'   (7x is 93.3% of the screen)"), ("PokeMini/PokeMini.cfg", "'true'   (4x is 94.8% of the screen)")]
    rules = [note for note in plan.notes if not note.startswith("retroarch: a shader needs")]  # the built-in looks' own note, on gl
    assert not any("sega_saturn" in note or "display." in note for note in rules)  # each of its games has its own size
    b.step.apply(b.run, plan, b.earlier)
    assert b.dev.remote_files[f"{RA_CONFIG}/Gambatte/gb.cfg"] == b'video_scale_integer = "true"\n'
    assert set_lines(b.step.plan(b.run, b.earlier)) == []


def test_a_near_empty_config_scales_in_whole_steps_where_they_fit(tmp_path):
    near_empty = WHOLE.partition("\n")[2]
    assert "display" not in near_empty
    b = on_a_wide_screen(tmp_path, near_empty)
    plan = b.step.plan(b.run, b.earlier)
    assert [file for file, _why in whole(plan)] == ["Gambatte/gb.cfg", "PokeMini/PokeMini.cfg"]
    rules = [note for note in plan.notes if not note.startswith("retroarch: a shader needs")]  # the built-in looks' own note, on gl
    assert not any("display." in note for note in rules)


def test_whole_steps_you_turned_on_in_retroarch_are_turned_off_only_for_a_system_they_dont_fit(tmp_path):
    cfg = OVERRIDES_ON + b'video_scale_integer = "true"\n'  # yours, from RetroArch's menu
    b = on_a_wide_screen(tmp_path, WHOLE.partition("\n")[2], cfg=cfg)
    plan = b.step.plan(b.run, b.earlier)
    assert whole(plan) == [
        ("Snes9x/snes.cfg", "'false'   (4x is 83.0% of the screen)"),
        ("YabaSanshiro/saturn.cfg", "'false'   (its games each have their own size)")]
    b.step.apply(b.run, plan, b.earlier)
    assert b'video_scale_integer = "true"' in b.dev.remote_files[CFG_PATH]
    assert set_lines(b.step.plan(b.run, b.earlier)) == []


def test_the_first_screen_is_the_one_whole_steps_go_by(tmp_path):
    b = on_a_wide_screen(tmp_path, WHOLE)
    alone = whole(b.step.plan(b.run, b.earlier))
    small = {"name": "Screen-2", "held": [640, 480], "panel": [640, 480], "rates": [60]}
    b.run.resolved.values["screen"]["screens"].append(small)
    assert whole(b.step.plan(b.run, b.earlier)) == alone != []


@pytest.mark.parametrize("system", ["snk_neo_geo", "sega_saturn", "arcade_finalburnneo", "arcade_mame2003plus", "nintendo_snes"])
def test_a_share_of_0_scales_every_system_in_whole_steps(tmp_path, system):
    always = "{display: {integer_scale: true, integer_scale_share: 0}}"
    b = on_a_wide_screen(tmp_path, f"systems: {{{system}: {{enabled: true, settings: {always}}}}}\n")
    ((_file, change),) = whole(b.step.plan(b.run, b.earlier))
    assert change.startswith("'true'")


def test_a_systems_own_values_decide_its_steps(tmp_path):
    config = WHOLE.replace("nintendo_snes: {enabled: true}", "nintendo_snes: {enabled: true, settings: {display: {integer_scale_share: 0.8}}}")
    config = config.replace("nintendo_game_boy: {enabled: true}", "nintendo_game_boy: {enabled: true, settings: {display: {integer_scale: false}}}")
    b = on_a_wide_screen(tmp_path, config)
    assert [file for file, _why in whole(b.step.plan(b.run, b.earlier))] == ["PokeMini/PokeMini.cfg", "Snes9x/snes.cfg"]


def test_a_value_the_rule_no_longer_gives_is_put_back(tmp_path):
    b = on_a_wide_screen(tmp_path, WHOLE)
    b.dev.remote_files[f"{RA_CONFIG}/Snes9x/snes.cfg"] = b'video_scale_integer = "true"\n'  # as on another screen
    assert ("Snes9x/snes.cfg", "'false'   (4x is 83.0% of the screen)") in whole(b.step.plan(b.run, b.earlier))


@pytest.mark.parametrize("own", ["systems", "cores"])
def test_your_false_for_one_system_or_core_arrives_where_the_rule_has_no_screen_for_the_rest(tmp_path, own):
    config = "settings: {display: {integer_scale: true}}\nsystems: {nintendo_snes: {enabled: true%s}}\n"
    false = "settings: {display: {integer_scale: false}}"
    config = config % f", {false}" if own == "systems" else config % "" + f"cores: {{snes9x: {{{false}}}}}\n"
    b = nova_bench(tmp_path, config=config, cfg=OVERRIDES_ON + b'video_scale_integer = "true"\n')  # yours, from RetroArch's menu
    b.run.resolved.values["screen"] = None
    plan = b.step.plan(b.run, b.earlier)
    assert whole(plan) == [("Snes9x/snes.cfg" if own == "systems" else "Snes9x/Snes9x.cfg", "'false'")]
    b.step.apply(b.run, plan, b.earlier)
    assert whole(b.step.plan(b.run, b.earlier)) == []
    if own == "systems":  # over what the core's file holds, not only the app's
        b = nova_bench(tmp_path / "core", config=config)
        b.run.resolved.values["screen"] = None
        b.dev.remote_files[f"{RA_CONFIG}/Snes9x/Snes9x.cfg"] = b'video_scale_integer = "true"\n'
        assert whole(b.step.plan(b.run, b.earlier)) == [("Snes9x/snes.cfg", "'false'")]


def test_a_games_file_that_beats_what_only_a_core_sets_is_noted(tmp_path):
    b = nova_bench(tmp_path, config="systems: {nintendo_snes: {enabled: true}}\ncores: {snes9x: {settings: {display: {filter: bilinear}}}}\n")
    game = f"{RA_CONFIG}/Snes9x/Zelda.cfg"
    b.dev.remote_files[game] = b'video_smooth = "false"\n'
    assert f"retroarch: {game} sets video_smooth for the games it covers; reap leaves it" in b.step.plan(b.run, b.earlier).notes


def test_a_system_on_a_core_whose_frame_reap_never_read_is_noted_and_fills_the_screen(tmp_path):
    b = on_a_wide_screen(tmp_path, "settings: {display: {integer_scale: true}}\nsystems: {nintendo_snes: {enabled: true, core: handy}}\n")
    plan = b.step.plan(b.run, b.earlier)
    assert whole(plan) == []
    assert "retroarch (systems.nintendo_snes) display.integer_scale: the size handy draws nintendo_snes at isn't known" in plan.notes
    always = "systems: {nintendo_snes: {enabled: true, core: handy, settings: {display: {integer_scale_share: 0}}}}\n"
    b = on_a_wide_screen(tmp_path / "always", always)  # which needs no size
    plan = b.step.plan(b.run, b.earlier)
    assert len(whole(plan)) == 1 and not any("isn't known" in note for note in plan.notes)


def test_a_model_whose_screen_isnt_known_gets_no_steps(tmp_path):
    b = nova_bench(tmp_path, config=WHOLE)
    b.run.resolved.values["screen"] = None
    b.dev.remote_files[f"{RA_CONFIG}/Gambatte/gb.cfg"] = b'video_scale_integer = "true"\n'  # yours, from RetroArch's menu
    assert whole(b.step.plan(b.run, b.earlier)) == []


@pytest.mark.parametrize("off", [False, True])
def test_a_rules_file_waits_for_the_apps_own_and_is_named_where_overrides_are_off(tmp_path, off):
    b = on_a_wide_screen(tmp_path, WHOLE, cfg=OVERRIDES_ON.replace(b'"true"', b'"false"') if off else OVERRIDES_ON)
    if not off:
        del b.dev.remote_files[CFG_PATH]
    plan = b.step.plan(b.run, b.earlier)
    said = ("retroarch: auto_overrides_enable is false, so the settings for nintendo_game_boy and nintendo_pokemon_mini won't take effect"
            if off else "retroarch: its own files aren't there yet; its per-core and per-system files follow on a later run")
    assert said in plan.notes and not any(".cfg" in file and "/" in file for file, _why in whole(plan))


@pytest.mark.parametrize("held, noted", [("false", False), ("true", True)])
def test_with_overrides_off_only_a_value_that_isnt_there_already_is_said_not_to_take_effect(tmp_path, held, noted):
    config = "systems: {nintendo_snes: {enabled: true, settings: {display: {integer_scale: false}}}}\n"
    cfg = OVERRIDES_ON.replace(b'"true"', b'"false"') + f'video_scale_integer = "{held}"\n'.encode()
    b = nova_bench(tmp_path, config=config, cfg=cfg)
    b.run.resolved.values["screen"] = None  # no rule wants a value for the app itself: the system's compares with the file
    said = "retroarch: auto_overrides_enable is false, so the settings for nintendo_snes won't take effect"
    assert (said in b.step.plan(b.run, b.earlier).notes) is noted
