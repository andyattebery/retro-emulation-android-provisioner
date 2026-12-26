"""A core's mapping (docs/topics/scanning.md#a-cores-mapping): its file, and its check against the core's options, the frames it
draws and the settings list."""

import shutil
from dataclasses import replace

import pytest

from reap.appdata import (
    Apps, CoreFrame, CoreOption, Native, core_mapping_problems, data_dir, load_core_mapping, load_settings, save_core, scales,
)
from reap.errors import ConfigError

SETTINGS = load_settings()
SCALE = "display.resolution_scale"
SIZE = CoreOption("Size", "2x", (("1x", None), ("2x", None), ("4x", "Four"), ("1080p", None)))
FRAME = {"gb": CoreFrame(Native((320, 288), 1.111), {"a_size": "2x"})}
GOOD = "settings:\n  display.resolution_scale: {option: a_size, values: {1: 1x, 2: 2x, 4: 4x}, others: [1080p]}\n"


def mapping(tmp_path, text=GOOD):
    (tmp_path / "a.yaml").write_text(text, encoding="utf-8")
    return load_core_mapping(tmp_path, "a")


def problems(tmp_path, text=GOOD, options=None, native=FRAME):
    return core_mapping_problems(mapping(tmp_path, text), {"a_size": SIZE} if options is None else options, native, SETTINGS)


def test_every_shipped_mapping_fits_its_cores_stored_facts():
    apps = Apps()
    named = {path.stem for path in (data_dir() / "cores").glob("*.yaml")}
    assert named == {core for core in apps.cores() if apps.core_mapping(core) is not None} == {"mupen64plus_next", "virtualjaguar", "yabasanshiro"}


def test_a_mapping_gives_the_scale_each_choice_is(tmp_path):
    assert problems(tmp_path) == []
    line = mapping(tmp_path).settings[SCALE]
    assert scales(line, SETTINGS[SCALE]) == {"1x": 1, "2x": 2, "4x": 4} and line.others == ("1080p",)
    assert load_core_mapping(tmp_path, "b") is None


@pytest.mark.parametrize("old, new, said", [
    ("a_size,", "a_sise,", "the core has no option a_sise (did you mean `a_size`?)"),
    ("4: 4x", "4: 8x", "a_size has no choice 8x"),
    (", others: [1080p]", "", "a_size has 1080p too: say which of the setting's values each is, or put it in others"),
    ("[1080p]", "[1080p, 4x]", "a_size has 4x named twice"),
    ("2: 2x, 4: 4x}, others: [1080p]", "4: 4x}, others: [1080p, 2x]", "a_size starts at 2x, which has to be one of values"),
    ("4: 4x", "9: 4x", "values: unknown 9"),
    ("4: 4x", "auto: 4x", "values: unknown auto"),
    *((f"display.{name}:" if "." not in name else f"{name}:", None, "only an enum, a bool or a whole number that no rule reads reaches a core's option")
      for name in ("resolution_target", "resolution_scale_max", "device.controller_mode", "folders.saves")),
    ("resolution_scale:", "resolution_scal:", "not a setting (did you mean `display.resolution_scale`?)"),
])
def test_what_a_mapping_names_wrongly_is_said(tmp_path, old, new, said):
    text = GOOD.replace("display.resolution_scale:", old) if new is None else GOOD.replace(old, new)
    assert text != GOOD and any(said in problem for problem in problems(tmp_path, text))


def test_a_choice_a_release_adds_or_drops_is_a_problem_until_a_person_places_it(tmp_path):
    more = CoreOption("Size", "2x", (*SIZE.values, ("8x", None)))
    assert problems(tmp_path, options={"a_size": more}) == [
        f"settings.{SCALE}: a_size has 8x too: say which of the setting's values each is, or put it in others"]
    assert problems(tmp_path, options={"a_size": CoreOption("Size", "2x", SIZE.values[:3])}) == [f"settings.{SCALE}: a_size has no choice 1080p"]
    assert problems(tmp_path, options={"b": SIZE}) == [f"settings.{SCALE}: the core has no option a_size"]


def test_a_size_the_scale_multiplies_goes_by_the_option_and_is_whole_at_1x(tmp_path):
    without = {"gb": CoreFrame(Native((320, 288), 1.111)), "arcade": CoreFrame()}
    assert problems(tmp_path, native=without) == [f"settings.{SCALE}: the size of gb doesn't say it was read at a_size"]
    for size in ((321, 288), (320, 287)):
        odd = {"gb": CoreFrame(Native(size, 1.111), {"a_size": "2x"})}
        assert problems(tmp_path, native=odd) == [f"settings.{SCALE}: the size of gb is no whole number of pixels at 1x"]


def test_two_settings_dont_reach_one_option(tmp_path):
    choices = "option: a_size, values: {nearest: 1x, bilinear: 2x}, others: [4x, 1080p]"
    assert problems(tmp_path, f"settings:\n  display.filter: {{{choices}}}\n") == []
    assert sum("another setting reaches a_size too" in each for each in problems(tmp_path, f"{GOOD}  display.filter: {{{choices}}}\n")) == 2


@pytest.mark.parametrize("text, said", [
    ("settings: {}\n", "settings must map each setting"), ("a: 1\n", "unknown field a"), ("- a\n", "not a mapping"),
    ("settings: {x: {option: a}}\n", "settings.x: needs values"), ("settings: {x: {option: a, values: [1]}}\n", "settings.x: values maps"),
    ("settings: {x: {option: 1, values: {1: a}}}\n", "settings.x: option is one of the core's options"),
    ("settings: {x: {option: a, values: {1: a}, others: b}}\n", "settings.x: others is a list"),
])
def test_a_file_of_another_shape_is_refused_by_name(tmp_path, text, said):
    with pytest.raises(ConfigError, match="a.yaml: ") as raised:
        mapping(tmp_path, text)
    assert said in str(raised.value)


def test_a_mapping_that_doesnt_fit_is_refused_when_its_loaded(tmp_path):
    (tmp_path / "apps").mkdir()
    (tmp_path / "cores").mkdir()
    shutil.copy(data_dir() / "cores" / "virtualjaguar.scan.json", tmp_path / "cores")
    apps = Apps(tmp_path / "apps", SETTINGS)
    assert apps.core_mapping("virtualjaguar") is None
    text = (data_dir() / "cores" / "virtualjaguar.yaml").read_text(encoding="utf-8")
    (tmp_path / "cores" / "virtualjaguar.yaml").write_text(text.replace(", 2: 2x", ""), encoding="utf-8")
    apps = Apps(tmp_path / "apps", SETTINGS)
    for _time in range(2):
        with pytest.raises(ConfigError, match="virtualjaguar.yaml:\n  settings.display.resolution_scale: virtualjaguar_internal_resolution has 2x too"):
            apps.core_mapping("virtualjaguar")
    (tmp_path / "cores" / "virtualjaguar.yaml").write_text(text, encoding="utf-8")
    stored = Apps().core("virtualjaguar")
    save_core(tmp_path / "cores", replace(stored, native={"atari_jaguar": CoreFrame(stored.native["atari_jaguar"].native)}))
    with pytest.raises(ConfigError, match="the size of atari_jaguar doesn't say it was read at"):
        Apps(tmp_path / "apps", SETTINGS).core_mapping("virtualjaguar")
