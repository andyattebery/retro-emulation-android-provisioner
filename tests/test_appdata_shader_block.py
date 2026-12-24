"""The mapping's `shader` block (docs/topics/scanning.md#appyaml-the-mapping), held to RetroArch's shipped stored scan."""

import dataclasses

import pytest

from reap.appdata import KeyRef, Place, Shader, check_mapping, data_dir, load_mapping, load_settings, load_stored
from reap.errors import ConfigError

SETTINGS = load_settings()
STORED = load_stored(data_dir() / "apps", "retroarch")
BLOCK = {
    "setting": "display.shader",
    "switch": "{file: retroarch.cfg, key: [video_shader_enable]}",
    "shaders": "bundled_shaders",
    "unpacked": "{file: retroarch.cfg, key: [bundle_assets_extract_last_version]}",
    "unpacked_to": "{file: retroarch.cfg, key: [bundle_assets_dst_path]}",
}


def mapping(tmp_path, extra="", **changed):
    block = {**BLOCK, **changed}
    body = "shader:\n" + "".join(f"  {name}: {value}\n" for name, value in block.items() if value is not None)
    (tmp_path / "retroarch.yaml").write_text("reviewed: {release: v1.22.2, commit: abc, version: '1.22.2'}\n" + body + extra, encoding="utf-8")
    return load_mapping(tmp_path, "retroarch")


def problem(tmp_path, stored=STORED, extra="", **changed):
    with pytest.raises(ConfigError) as info:
        check_mapping(mapping(tmp_path, extra, **changed), stored, SETTINGS)
    return str(info.value)


def test_a_shader_block_names_its_setting_switch_and_places(tmp_path):
    got = mapping(tmp_path)
    check_mapping(got, STORED, SETTINGS)
    assert got.shader == Shader(
        "display.shader", KeyRef("retroarch.cfg", ("video_shader_enable",)), "bundled_shaders",
        KeyRef("retroarch.cfg", ("bundle_assets_extract_last_version",)), KeyRef("retroarch.cfg", ("bundle_assets_dst_path",)),
    )
    assert {("retroarch.cfg", ("video_shader_enable",)), ("retroarch.cfg", ("bundle_assets_extract_last_version",)),
            ("retroarch.cfg", ("bundle_assets_dst_path",))} <= got.uses()


@pytest.mark.parametrize("changed, message", [
    ({"setting": "display.filter"}, "shader: setting: display.filter isn't a setting of type shader"),
    ({"switch": "{file: retroarch.cfg, key: [video_driver]}"}, "shader: switch: video_driver is a string key, not a bool one"),
    ({"switch": "{file: retroarch.cfg, key: [video_frame_delay_auto_nope]}"}, "shader: switch: retroarch.cfg has no key video_frame_delay_auto_nope"),
    ({"switch": "{file: core_override, key: [video_shader_enable]}"}, "shader: switch: core_override isn't an unscoped file place with its own keys"),
    ({"shaders": "retroarch.cfg"}, "shader: shaders: retroarch.cfg isn't a folder place in the app's private storage"),
    ({"shaders": "saves"}, "shader: shaders: saves isn't a folder place in the app's private storage"),
    ({"unpacked": "{file: retroarch.cfg, key: [video_driver]}"}, "shader: unpacked: video_driver is a string key, not a int one"),
    ({"unpacked_to": "{file: retroarch.cfg, key: [video_shader_enable]}"}, "shader: unpacked_to: video_shader_enable is a bool key, not a path one"),
])
def test_a_shader_block_is_held_to_the_stored_scan(tmp_path, changed, message):
    assert message in problem(tmp_path, **changed)


def test_the_blocks_setting_takes_no_route_of_its_own(tmp_path):
    extra = "settings:\n  display.shader: {route: by_hand, where: Quick Menu > Shaders}\n"
    assert "shader: setting: display.shader has a route in settings too" in problem(tmp_path, extra=extra)


def test_a_switch_needs_a_stored_default(tmp_path):
    keys = tuple(dataclasses.replace(key, default=None) if key.key == ("video_shader_enable",) else key for key in STORED.facts.keys)
    stored = dataclasses.replace(STORED, facts=dataclasses.replace(STORED.facts, keys=keys))
    assert "shader: switch: video_shader_enable has no stored default" in problem(tmp_path, stored=stored)


def test_the_scan_needs_a_preset_place_for_each_level(tmp_path):
    places = {name: place for name, place in STORED.facts.places.items() if name != "core_preset"}
    assert all(isinstance(place, Place) for place in places.values())
    stored = dataclasses.replace(STORED, facts=dataclasses.replace(STORED.facts, places=places))
    assert "shader: the stored scan has no shader_preset place of scope core" in problem(tmp_path, stored=stored)


def test_a_block_is_five_lines_and_nothing_else(tmp_path):
    with pytest.raises(ConfigError, match="shader: "):
        mapping(tmp_path, unpacked=None)
    with pytest.raises(ConfigError, match="shader: switch: "):
        mapping(tmp_path, switch="video_shader_enable")
    with pytest.raises(ConfigError, match="shader: "):
        mapping(tmp_path, extra="", glsl="true")


def test_a_by_hand_mapping_takes_no_shader_block(tmp_path):
    (tmp_path / "x.yaml").write_text(
        "by_hand: {where: in the app}\nshader:\n" + "".join(f"  {name}: {value}\n" for name, value in BLOCK.items()), encoding="utf-8")
    with pytest.raises(ConfigError, match="shader: a by_hand mapping takes no shader block"):
        check_mapping(load_mapping(tmp_path, "x"), None, SETTINGS)
