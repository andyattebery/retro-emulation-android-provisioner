"""`display.shader` and the table of shader names in the config (docs/topics/settings.md#shaders)."""

import pytest

from reap.appdata import Setting, ShaderFile, ShaderParameter, ShaderPass, ShaderPreset, load_settings
from reap.config.builtin import Builtin
from reap.config.merge import Layer, merge_layers
from reap.config.resolve import resolve
from reap.config.validate import shader_problems, validate_layer, validate_resolved
from reap.errors import ConfigError
from tests.test_appdata_shaders import facts
from tests.test_resolve import BUILTIN, thor

SETTINGS = load_settings()
IDS = {"nintendo_snes", "nintendo_ds"}
# crt/base and crt/a are usable and declare sat and warpY; crt/gone names a pass file the pack doesn't hold.
PACK = facts({"crt/gone": ShaderPreset(passes=(ShaderPass("crt/shaders/none.slang"),), unusable="a pass names a file the pack doesn't hold: crt/shaders/none.slang")})
CRT = {"crt": {"presets": ["crt/base"], "parameters": {"warpY": 0.0, "sat": 1.0}}}


def problems(data):
    with pytest.raises(ConfigError) as info:
        validate_layer(data, "config.yaml", user=True, system_ids=IDS)
    return str(info.value)


def with_table(table):
    """BUILTIN with a built-in table of shader names."""
    return Builtin(defaults={**BUILTIN.defaults, "shaders": table}, profiles=BUILTIN.profiles, settings=SETTINGS)


def test_a_shader_value_is_none_or_a_name():
    setting = Setting("display.shader", "shader")
    for value in ("none", "crt", "game-boy-2", "lcd3x"):
        assert setting.check(value) is None
    for value in ("CRT", "crt/royale", "crt_royale", "-crt", "crt-", True, 3, "", None):
        assert "expected a shader name" in setting.check(value)


def test_a_tier_takes_presets_and_parameters_and_nothing_else():
    validate_layer({"shaders": CRT}, "config.yaml", user=True, system_ids=IDS)
    validate_layer({"profiles": [{"name": "p", "match": {"model": "X"}, "shaders": {"crt": {"parameters": {"sat": 1.1}}}}]},
                   "config.yaml", user=True, system_ids=IDS)
    assert "shaders.crt: unknown key `preset` (did you mean `presets`?)" in problems({"shaders": {"crt": {"preset": ["crt/base"]}}})
    assert "shaders: `none` means no shader, so no look can have that name" in problems({"shaders": {"none": {"presets": ["crt/base"]}}})
    assert "shaders: `Crt` isn't a shader name" in problems({"shaders": {"Crt": {"presets": ["crt/base"]}}})
    assert "shaders.crt.presets: expected a list of pack presets" in problems({"shaders": {"crt": {"presets": "crt/base"}}})
    assert "shaders.crt.presets: expected a list of pack presets" in problems({"shaders": {"crt": {"presets": []}}})
    assert "shaders.crt.presets: expected a list of pack presets" in problems({"shaders": {"crt": {"presets": [3]}}})
    assert "shaders.crt: expected a map" in problems({"shaders": {"crt": "crt/base"}})
    assert "shaders: expected a map" in problems({"shaders": ["crt"]})


def test_a_parameter_is_a_number_never_text_or_true():  # Review Focus 2
    assert "shaders.crt.parameters.sat: expected a number, not '1.0'" in problems({"shaders": {"crt": {"parameters": {"sat": "1.0"}}}})
    assert "shaders.crt.parameters.sat: expected a number, not True" in problems({"shaders": {"crt": {"parameters": {"sat": True}}}})
    assert "shaders.crt.parameters: expected a map" in problems({"shaders": {"crt": {"parameters": [1]}}})
    for odd in (float("nan"), float("inf")):  # YAML's .nan and .inf: RetroArch would take either, and nothing would settle
        assert "shaders.crt.parameters.sat: expected a number" in problems({"shaders": {"crt": {"parameters": {"sat": odd}}}})
    validate_layer({"shaders": {"crt": {"parameters": {"sat": 1}}}}, "config.yaml", user=True, system_ids=IDS)


def test_a_look_takes_several_presets():
    validate_layer({"shaders": {"gbc": {"presets": ["crt/base", "crt/a"], "parameters": {"sat": 1.0}}}}, "config.yaml", user=True, system_ids=IDS)
    assert "shaders.gbc.presets: expected a list of pack presets" in problems({"shaders": {"gbc": {"presets": ["crt/base", 3]}}})


def test_one_number_merges_into_a_name():
    merged = merge_layers([Layer(1, "built-in defaults", {"shaders": CRT}),
                           Layer(3, "nova", {"shaders": {"crt": {"parameters": {"sat": 1.1}}}})])
    assert merged.values["shaders"]["crt"] == {"presets": ["crt/base"], "parameters": {"warpY": 0.0, "sat": 1.1}}
    assert merged.sources[("shaders", "crt", "parameters", "sat")] == "nova"
    assert merged.sources[("shaders", "crt", "parameters", "warpY")] == "built-in defaults"
    assert merged.sources[("shaders", "crt", "presets")] == "built-in defaults"


def test_a_tier_that_sets_presets_starts_the_name_afresh():
    merged = merge_layers([
        Layer(1, "built-in defaults", {"shaders": {**CRT, "lcd": {"presets": ["crt/a"], "parameters": {"sat": 0.5}}}}),
        Layer(4, "yours", {"shaders": {"crt": {"presets": ["crt/a"]}}}),
        Layer(6, "your model", {"shaders": {"crt": {"parameters": {"sat": 0.9}}}}),
    ])
    assert merged.values["shaders"]["crt"] == {"presets": ["crt/a"], "parameters": {"sat": 0.9}}
    assert ("shaders", "crt", "parameters", "warpY") not in merged.sources
    assert merged.sources[("shaders", "crt", "presets")] == "yours"
    assert merged.values["shaders"]["lcd"] == {"presets": ["crt/a"], "parameters": {"sat": 0.5}}  # another name is untouched


def resolved_problems(values, **kwargs):
    base = {"systems": {}, "apps": {}, "device": BUILTIN.defaults["device"], "settings": BUILTIN.defaults["settings"]}
    with pytest.raises(ConfigError) as info:
        validate_resolved({**base, **values}, "config for X", settings=SETTINGS, **kwargs)
    return str(info.value)


@pytest.mark.parametrize("level", [("settings",), ("apps", "retroarch", "settings"), ("cores", "snes9x", "settings"),
                                   ("systems", "nintendo_snes", "settings")])
def test_a_shader_value_must_be_a_name_in_the_merged_table(level):
    def at(value):
        values: dict = {"shaders": CRT, "apps": {"retroarch": {"package": "a.b"}}, "cores": {"snes9x": {}},
                        "systems": {"nintendo_snes": {"emulator": "retroarch", "core": "snes9x"}},
                        "settings": dict(BUILTIN.defaults["settings"]), "device": BUILTIN.defaults["device"]}
        here = values
        for key in level:
            here = here.setdefault(key, {})
        here["display"] = {**here.get("display", {}), "shader": value}
        return values

    assert f"{'.'.join(level)}.display.shader: `crtt` isn't a shader name (did you mean `crt`?)" in resolved_problems(at("crtt"))
    for fine in ("none", "crt"):
        validate_resolved(at(fine), "config for X", settings=SETTINGS)


def test_a_name_with_no_presets_is_an_error():
    assert "shaders.mine: needs `presets`" in resolved_problems({"shaders": {"mine": {"parameters": {"sat": 1.0}}}})


def test_a_name_of_yours_is_checked_against_the_facts():
    assert shader_problems("crt", CRT["crt"], PACK) == []
    assert shader_problems("r", {"presets": ["crt/bas"]}, PACK) == [
        "shaders.r.presets: `crt/bas` isn't a preset of retroarch's shader pack (did you mean `crt/base`?)"]
    assert shader_problems("g", {"presets": ["crt/gone"]}, PACK) == [
        "shaders.g.presets: `crt/gone` can't be used: a pass names a file the pack doesn't hold: crt/shaders/none.slang"]
    assert shader_problems("p", {"presets": ["crt/a"], "parameters": {"warpy": 0.1, "sat": 9.0}}, PACK) == [
        "shaders.p.parameters: `warpy` isn't a parameter of crt/a (did you mean `warpY`?)"]  # 9.0 is out of range, and fine


GLOW = ShaderParameter("Glow", 0.5, 0.0, 1.0, 0.05)
# fx/glow is one pass that declares glow; fx/one-too is a pass whose alias is the name crt/base's first pass has.
STACK_PACK = facts(
    {"fx/glow": ShaderPreset(passes=(ShaderPass("fx/glow.slang"),)), "fx/one-too": ShaderPreset(passes=(ShaderPass("stock.slang", {"alias": "One"}),)),
     "fx/twice": ShaderPreset(passes=(ShaderPass("stock.slang", {"alias": "A"}), ShaderPass("stock.slang", {"alias": "A"}))),
     "crt/gone": PACK.presets["crt/gone"]},
    shaders={"fx/glow.slang": ShaderFile(("fx/glow.slang",))},
    parameters={"fx/glow.slang": {"glow": GLOW}},
)


def test_a_look_of_several_presets_is_checked_as_one_chain():
    stack = ["crt/base", "fx/glow"]
    assert shader_problems("s", {"presets": stack, "parameters": {"sat": 1.0, "glow": 0.7}}, STACK_PACK) == []  # an id of either preset
    assert shader_problems("s", {"presets": stack, "parameters": {"glo": 0.7}}, STACK_PACK) == [
        "shaders.s.parameters: `glo` isn't a parameter of its presets (did you mean `glow`?)"]
    assert shader_problems("s", {"presets": ["crt/base", "fx/one-too"]}, STACK_PACK) == [
        "shaders.s.presets: pass 0 (crt/shaders/one.slang) and pass 2 (stock.slang) both go by `One`, and RetroArch loads no chain in"
        " which two things share a name"]
    assert shader_problems("s", {"presets": ["fx/twice"]}, STACK_PACK) == [  # one preset is a chain too
        "shaders.s.presets: pass 0 (stock.slang) and pass 1 (stock.slang) both go by `A`, and RetroArch loads no chain in which two"
        " things share a name"]
    # a preset reap can't use is said, and the chain isn't walked past it
    assert shader_problems("s", {"presets": ["fx/glow", "crt/gone", "fx/nope"], "parameters": {"nope": 1}}, STACK_PACK) == [
        "shaders.s.presets: `crt/gone` can't be used: a pass names a file the pack doesn't hold: crt/shaders/none.slang",
        "shaders.s.presets: `fx/nope` isn't a preset of retroarch's shader pack"]


def test_a_broken_chain_in_your_config_is_an_error_that_names_the_look():
    table = {"mine": {"presets": ["crt/base", "fx/one-too"]}}
    found = resolved_problems({"shaders": table}, pack=lambda: STACK_PACK, names={"mine"})
    assert "shaders.mine.presets: pass 0 (crt/shaders/one.slang) and pass 2 (stock.slang) both go by `One`" in found


def test_only_the_names_given_are_checked_and_each_problem_names_its_name():
    table = {"crt": {"presets": ["crt/bas"]}, "mine": {"presets": ["crt/gone"]}}
    found = resolved_problems({"shaders": table}, pack=lambda: PACK, names={"mine"})
    assert "shaders.mine.presets" in found and "shaders.crt" not in found


def test_a_name_of_yours_without_shader_facts_is_an_error():
    found = resolved_problems({"shaders": CRT}, pack=lambda: None, names={"crt"})
    assert "shaders.crt: reap has no shader facts to check it against" in found


def test_the_facts_are_not_loaded_for_a_config_that_names_no_look_of_its_own():
    calls = []
    builtin = with_table(CRT)

    class Counting:
        def shader_pack(self):
            calls.append(1)
            return PACK

    object.__setattr__(builtin, "apps", Counting())
    resolve(builtin, {"systems": {"nintendo_snes": {"settings": {"display": {"shader": "crt"}}}}}, thor())
    assert calls == []
    resolved = resolve(builtin, {"shaders": {"crt": {"parameters": {"sat": 0.9}}}}, thor())
    assert calls == [1]
    assert resolved.values["shaders"]["crt"]["parameters"] == {"warpY": 0.0, "sat": 0.9}
    with pytest.raises(ConfigError, match="isn't a parameter of crt/base"):
        resolve(builtin, {"shaders": {"crt": {"parameters": {"mode": 2.0}}}}, thor())
