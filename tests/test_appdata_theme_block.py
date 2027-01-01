"""The mapping's `theme` block (docs/topics/scanning.md#appyaml-the-mapping), held to ES-DE's shipped stored scan."""

import dataclasses

import pytest

from reap.appdata import Apps, check_mapping, data_dir, find_key, load_mapping, load_settings, load_stored, raw_refusal
from reap.errors import ConfigError

CFG = "es_settings.xml"
SETTINGS = load_settings()
STORED = load_stored(data_dir() / "apps", "esde")
CHOICES = {"variant": "ThemeVariant", "color_scheme": "ThemeColorScheme", "font_size": "ThemeFontSize", "aspect_ratio": "ThemeAspectRatio",
           "transitions": "ThemeTransitions"}
BLOCK = {"file": CFG, "name": "Theme", "choices": CHOICES, "folders": ["downloaded_themes", "themes"], "copy_to": "themes", "describes": "capabilities.xml", "by_hand": "Main menu"}


def mapping(tmp_path, extra="", **changed):
    body = "theme:\n" + "".join(f"  {name}: {value}\n" for name, value in {**BLOCK, **changed}.items())
    (tmp_path / "esde.yaml").write_text("reviewed: {release: v3.5.0, commit: abc, version: '3.5.0'}\n" + body + extra, encoding="utf-8")
    return load_mapping(tmp_path, "esde")


def test_a_theme_block_uses_its_six_keys(tmp_path):
    got = mapping(tmp_path)
    check_mapping(got, STORED, SETTINGS)
    assert got.uses() == {(CFG, (key,)) for key in ("Theme", *CHOICES.values())}


@pytest.mark.parametrize("changed, problem", [
    ({"file": "gamelist.xml"}, "theme: file: gamelist.xml isn't an unscoped file place with its own keys"),
    ({"name": "Themes"}, "theme: name: es_settings.xml has no key Themes"),
    ({"choices": {**CHOICES, "variant": "ThemeVariantTriggers"}}, "theme: variant: ThemeVariantTriggers is a bool key, not a string one"),
    ({"folders": ["themes", "es_settings.xml"]}, "theme: folders: es_settings.xml isn't a folder place"),
])
def test_a_theme_block_is_held_to_the_stored_scan(tmp_path, changed, problem):
    with pytest.raises(ConfigError) as info:
        check_mapping(mapping(tmp_path, **changed), STORED, SETTINGS)
    assert problem in str(info.value)


def test_a_scan_that_says_nothing_of_themes_and_a_by_hand_mapping_take_no_theme_block(tmp_path):
    bare = dataclasses.replace(STORED, facts=dataclasses.replace(STORED.facts, themes=None))
    with pytest.raises(ConfigError, match="theme: the stored scan says nothing of themes"):
        check_mapping(mapping(tmp_path), bare, SETTINGS)
    with pytest.raises(ConfigError, match="theme: a by_hand mapping takes no theme block"):
        check_mapping(mapping(tmp_path, "by_hand: {where: in its menu}\n"), STORED, SETTINGS)


@pytest.mark.parametrize("changed, problem", [
    ({"choices": {"variant": "ThemeVariant"}}, "theme: choices gives a key for each of variant, color_scheme"),
    ({"describes": "theme/capabilities.xml"}, "theme: describes is a file at the top of a theme's folder"),
    ({"folders": "themes"}, "theme: folders is a list of places"),
    ({"by_hand": ""}, "theme: by_hand is non-empty text"),
    ({"copy_to": "data"}, "theme: copy_to is one of folders, not 'data'"),
])
def test_a_theme_blocks_shape_is_checked(tmp_path, changed, problem):
    with pytest.raises(ConfigError) as info:
        mapping(tmp_path, **changed)
    assert problem in str(info.value)


def test_a_themes_keys_are_no_raw_keys_and_its_language_is():
    shipped = Apps().mapping("esde")
    for line, name in {"name": "Theme", **CHOICES}.items():
        why = raw_refusal("esde", shipped, STORED.facts, find_key(STORED.facts, CFG, (name,)))
        assert why.endswith(f"set apps.esde.theme.{line}")
    for name in ("ThemeLanguage", "ThemeVariantTriggers"):
        assert raw_refusal("esde", shipped, STORED.facts, find_key(STORED.facts, CFG, (name,))) is None
