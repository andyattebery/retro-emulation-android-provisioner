import io

import pytest

from reap import cli
from reap.config.resolve import Resolved
from reap.config.show import render
from tests.fakes import FakeAdb, FakeDevice, device_props
from tests.test_appdata import NOVA_CONTROLLER, NOVA_SCREEN


def test_render_lines_name_the_source():
    resolved = Resolved(
        values={"pack": {"version": "v8.0.1"}, "chipsets": {"f": {"soc_models": ["A", "B"]}}},
        sources={("pack", "version"): 'built-in model profile "thor"', ("chipsets", "f", "soc_models"): "built-in defaults"},
        family="f",
        layers=(),
    )
    lines = render(resolved).splitlines()
    assert lines[0].split() == ["chipsets.f.soc_models", "[A,", "B]", "built-in", "defaults"]
    assert lines[1].split() == ["pack.version", "v8.0.1", "built-in", "model", "profile", '"thor"']


def test_unused_core_is_marked():
    resolved = Resolved(
        values={"systems": {"nintendo_snes": {"emulator": "eden", "core": "snes9x"}}},
        sources={("systems", "nintendo_snes", "emulator"): "config.yaml top level",
                 ("systems", "nintendo_snes", "core"): "built-in defaults"},
        family=None,
        layers=(),
    )
    core_line = [line for line in render(resolved).splitlines() if ".core" in line][0]
    assert core_line.split()[1:3] == ["snes9x", "(unused)"]


def test_an_outlier_runs_over_on_its_own_row_only():
    resolved = Resolved(
        values={"a": {"long_value": "x" * 70, "short": "y", "k" * 70: "z"}},
        sources={("a", "long_value"): "built-in defaults", ("a", "short"): "built-in defaults",
                 ("a", "k" * 70): "built-in defaults"},
        family=None,
        layers=(),
    )
    short = [line for line in render(resolved).splitlines() if line.startswith("a.short")][0]
    assert short.index("y") < 50
    assert short.index("built-in defaults") < 80


def test_config_show_command_resolves_the_selected_device(tmp_path):
    (tmp_path / "config.yaml").write_text("systems:\n  nintendo_ds: {enabled: true}\n", encoding="utf-8")
    out = io.StringIO()
    code = cli.main(["--workspace", str(tmp_path), "config", "show"], adb=FakeAdb([FakeDevice()]), out=out)
    assert code == 0
    lines = out.getvalue().splitlines()
    line = [l for l in lines if l.startswith("systems.nintendo_ds.enabled")][0]
    assert line.split() == ["systems.nintendo_ds.enabled", "true", "config.yaml", "top", "level"]
    assert [l.split()[0] for l in lines if l.startswith("pack.")] == ["pack.version"]


def test_config_show_prints_a_secrets_name_and_looks_nothing_up(tmp_path):
    (tmp_path / "config.yaml").write_text(
        "apps:\n  retroarch: {raw: {retroarch.cfg: {cheevos_password: secret:mine, cheevos_enable: true}}}\n", encoding="utf-8")
    out = io.StringIO()
    assert cli.main(["--workspace", str(tmp_path), "config", "show"], adb=FakeAdb([FakeDevice()]), out=out) == 0
    rows = {line.split()[0]: line.split()[1] for line in out.getvalue().splitlines()}
    assert rows["apps.retroarch.raw.retroarch.cfg.cheevos_password"] == "secret:mine"  # and there is no secrets.yaml
    assert rows["apps.retroarch.raw.retroarch.cfg.cheevos_enable"] == "true"


@pytest.mark.parametrize("profile, shown, tier", [
    ("", "secret:mine", "config.yaml top level"), ("secret:another", "secret:another", '"lent" (serial)'), ("none", "none", '"lent" (serial)'),
])
def test_obtainiums_token_merges_like_any_value_and_shows_as_its_name(tmp_path, profile, shown, tier):
    lent = f"profiles: [{{name: lent, match: {{serial: THOR0001}}, obtainium: {{github_token: '{profile}'}}}}]\n" if profile else ""
    (tmp_path / "config.yaml").write_text("obtainium: {github_token: secret:mine}\n" + lent, encoding="utf-8")
    out = io.StringIO()
    assert cli.main(["--workspace", str(tmp_path), "config", "show"], adb=FakeAdb([FakeDevice()]), out=out) == 0
    [row] = [line for line in out.getvalue().splitlines() if line.startswith("obtainium.github_token")]
    assert row.split()[1] == shown and row.endswith(tier)


def test_config_show_lists_controller_as_one_row():
    resolved = Resolved(values={"controller": NOVA_CONTROLLER, "pack": {"version": "latest"}},
                        sources={("controller",): 'built-in model profile "rp-nova"', ("pack", "version"): "built-in defaults"},
                        family=None, layers=())
    lines = render(resolved).splitlines()
    assert [line.split("  ")[0] for line in lines if line.startswith("controller")] == ["controller"]
    row = [line for line in lines if line.startswith("controller")][0]
    assert [part.strip() for part in row.split("  ") if part.strip()] == [
        "controller", "Retroid Pocket Nova: xbox, retro", 'built-in model profile "rp-nova"']


def test_config_show_lists_the_screens_as_one_row():
    resolved = Resolved(values={"screen": NOVA_SCREEN}, sources={("screen",): 'built-in model profile "rp-nova"'}, family=None, layers=())
    assert render(resolved) == 'screen  Retroid Pocket Nova: Built-in Screen 1280x960, Screen-2 1240x1080  built-in model profile "rp-nova"'


RP5 = {"ro.product.model": "Retroid Pocket 5", "ro.product.manufacturer": "Moorechip", "ro.soc.model": "SM8250"}  # its screen is stored


@pytest.mark.parametrize("props, dolphins, shared", [
    (RP5, "auto (1)", "auto (ppsspp 2)"), ({"ro.soc.model": "SM8550"}, "auto", "auto"),  # a model whose screen reap hasn't read
])
def test_config_show_says_what_auto_comes_to_for_each_wanted_app(tmp_path, props, dolphins, shared):
    enabled = ("nintendo_gamecube", "sony_playstation_portable", "nintendo_ds", "nintendo_snes")
    systems = "system_set: none\nsystems: {" + ", ".join(f"{system}: {{enabled: true}}" for system in enabled) + "}\n"
    (tmp_path / "config.yaml").write_text(
        systems + "settings: {display: {integer_scale: true}}\napps: {dolphin: {settings: {display: {resolution_scale: auto}}}}\n", encoding="utf-8")
    out = io.StringIO()
    assert cli.main(["--workspace", str(tmp_path), "config", "show"], adb=FakeAdb([FakeDevice(props=device_props(**props))]), out=out) == 0
    rows = {line.split()[0]: line for line in out.getvalue().splitlines()}
    assert rows["apps.dolphin.settings.display.resolution_scale"].split("scale", 1)[1].split("  config.yaml")[0].strip() == dolphins
    assert rows["settings.display.resolution_scale"].split("scale", 1)[1].split("  built-in")[0].strip() == shared
    assert rows["settings.display.integer_scale"].split()[1:3] == ["true", "config.yaml"]  # its answer is each system's


def test_auto_is_shown_as_no_more_than_the_app_has(tmp_path):
    config = "system_set: none\nsystems: {microsoft_xbox: {enabled: true}}\nsettings: {display: {resolution_target: 2, resolution_scale_max: 8}}\n"
    (tmp_path / "config.yaml").write_text(config, encoding="utf-8")
    out = io.StringIO()
    assert cli.main(["--workspace", str(tmp_path), "config", "show"], adb=FakeAdb([FakeDevice(props=device_props(**RP5))]), out=out) == 0
    assert any(line.startswith("settings.display.resolution_scale ") and "auto (hakux 4)" in line for line in out.getvalue().splitlines())


def test_a_built_in_value_yours_beats_is_marked_unused(tmp_path):
    (tmp_path / "config.yaml").write_text(
        "system_set: none\nsettings: {display: {resolution_scale_max: 3}}\napps: {ppsspp: {settings: {display: {resolution_scale_max: 2}}}}\n",
        encoding="utf-8")
    out = io.StringIO()
    assert cli.main(["--workspace", str(tmp_path), "config", "show"], adb=FakeAdb([FakeDevice(props=device_props(**RP5))]), out=out) == 0
    rows = {line.split()[0]: line.split()[1:3] for line in out.getvalue().splitlines()}
    assert rows["apps.dolphin.settings.display.resolution_scale_max"] == ["1", "(unused)"]
    assert rows["settings.display.resolution_scale_max"] == ["3", "config.yaml"]
    assert rows["apps.ppsspp.settings.display.resolution_scale_max"] == ["2", "config.yaml"]  # both yours: the app's own holds
    assert rows["cores.snes9x.builds"][0] != "(unused)"


def test_a_shader_names_number_shows_the_tier_that_set_it():
    resolved = Resolved(
        values={"shaders": {"crt": {"presets": ["crt/crt-gdv-mini-ultra-trinitron"], "parameters": {"sat": 1.1, "warpY": 0.0}}}},
        sources={("shaders", "crt", "presets"): "built-in defaults", ("shaders", "crt", "parameters", "warpY"): "built-in defaults",
                 ("shaders", "crt", "parameters", "sat"): 'built-in model profile "rp-nova"'},
        family=None,
        layers=(),
    )
    rows = {line.split()[0]: line.split()[1:] for line in render(resolved).splitlines()}
    assert rows["shaders.crt.parameters.sat"] == ["1.1", "built-in", "model", "profile", '"rp-nova"']
    assert rows["shaders.crt.presets"] == ["[crt/crt-gdv-mini-ultra-trinitron]", "built-in", "defaults"]
