import pytest

from reap.appdata import (
    ResolvedPreset,
    ShaderBuild,
    ShaderFacts,
    ShaderFile,
    ShaderParameter,
    ShaderPass,
    ShaderPreset,
    ShaderTexture,
    ShaderValues,
    UnusablePreset,
    dump_shaders,
    float32,
    load_shaders,
    resolve_preset,
    save_shaders,
    shader_path,
)
from reap.errors import ConfigError

BUILD = ShaderBuild("com.retroarch.aarch64", 1763607214, "1.22.2_GIT", "7b" * 32)
SAT = ShaderParameter("Saturation", 1.2, 0.0, 2.0, 0.05)
WARP = ShaderParameter("CurvatureY", 0.05, 0.0, 0.25, 0.01)


def facts(presets=None, values=None, shaders=None, parameters=None):
    """A made-up pack. crt/base lists two passes and a texture; crt/a references it; crt/p references crt/a and
    values/x.params, which references values/y.params. Each file sets sat, but crt/p."""
    return ShaderFacts(
        "retroarch",
        BUILD,
        "assets/shaders/shaders_slang",
        {
            "crt/base": ShaderPreset(
                passes=(ShaderPass("crt/shaders/one.slang", {"filter_linear": "true", "scale_type": "viewport"}), ShaderPass("stock.slang")),
                textures={"LUT": ShaderTexture("crt/shaders/lut.png", {"linear": "false"})},
                values={"sat": "1.1", "unread": "7"},
            ),
            "crt/a": ShaderPreset(reference=("crt/base.slangp",), values={"sat": "1.2"}),
            "crt/p": ShaderPreset(reference=("crt/a.slangp", "values/x.params")),
            **(presets or {}),
        },
        {"values/x.params": ShaderValues(("values/y.params",), {"sat": "1.4"}), "values/y.params": ShaderValues(values={"sat": "1.3", "warpY": "0.2"}), **(values or {})},
        {"crt/shaders/one.slang": ShaderFile(("crt/shaders/one.slang", "crt/shaders/inc/geom.inc"), "One"), "stock.slang": ShaderFile(), **(shaders or {})},
        {"crt/shaders/one.slang": {"sat": SAT}, "crt/shaders/inc/geom.inc": {"warpY": WARP, "sat": SAT}, **(parameters or {})},
    )


FACTS = facts()


def test_a_preset_takes_its_chains_values_in_retroarchs_order():
    # the root's 1.1, then a's 1.2, then y's 1.3 and x's 1.4, x's own references first; p sets none
    assert resolve_preset(FACTS, "crt/p").values == {"sat": 1.4, "warpY": 0.2}
    assert resolve_preset(FACTS, "crt/a").values == {"sat": 1.2, "warpY": 0.05}
    assert resolve_preset(FACTS, "crt/base").values == {"sat": 1.1, "warpY": 0.05}


def test_a_presets_own_line_comes_last():
    own = facts({"crt/p": ShaderPreset(reference=("crt/a.slangp", "values/x.params"), values={"sat": "0.9"})})
    assert resolve_preset(own, "crt/p").values["sat"] == 0.9


def test_a_resolved_preset_has_the_roots_passes_and_every_declared_parameter():
    resolved = resolve_preset(FACTS, "crt/p")
    assert isinstance(resolved, ResolvedPreset)
    assert resolved.passes == FACTS.presets["crt/base"].passes
    assert resolved.textures == {"LUT": ShaderTexture("crt/shaders/lut.png", {"linear": "false"})}
    assert resolved.parameters == {"sat": SAT, "warpY": WARP}  # "unread" is a line no pass declares


def test_a_value_is_read_as_strtod_reads_it():
    odd = facts({"crt/a": ShaderPreset(reference=("crt/base.slangp",), values={"sat": "abc", "warpY": "0.5f"})})
    assert resolve_preset(odd, "crt/a").values == {"sat": 0.0, "warpY": 0.5}
    hexed = facts({"crt/a": ShaderPreset(reference=("crt/base.slangp",), values={"sat": "-0x10", "warpY": " 1e1x"})})
    assert resolve_preset(hexed, "crt/a").values == {"sat": -16.0, "warpY": 10.0}


def test_only_the_path_a_chain_leaves_a_texture_with_has_to_be_there():
    over = facts({
        "crt/base": ShaderPreset(passes=(ShaderPass("stock.slang"),), textures={"LUT": ShaderTexture("crt/gone.png")}),
        "crt/a": ShaderPreset(reference=("crt/base.slangp",), values={"LUT": "shaders/lut.png"}),
    })
    held = {"crt/shaders/lut.png"}.__contains__
    assert resolve_preset(over, "crt/a", holds=held).textures["LUT"].path == "crt/shaders/lut.png"
    with pytest.raises(UnusablePreset, match="crt/gone.png"):
        resolve_preset(over, "crt/base", holds=held)


def test_a_referencing_file_replaces_a_textures_path_from_its_own_folder():
    over = facts({"other/t": ShaderPreset(reference=("crt/base.slangp",), values={"LUT": "luts/mine.png"})})  # a stored reference is under the root
    assert resolve_preset(over, "other/t").textures == {"LUT": ShaderTexture("other/luts/mine.png", {"linear": "false"})}


def test_a_stored_reason_is_raised():
    stored = facts({"crt/gone": ShaderPreset(passes=(ShaderPass("stock.slang"),), unusable="a pass names a file the pack doesn't hold: crt/stock.slang")})
    with pytest.raises(UnusablePreset, match="crt/stock.slang"):
        resolve_preset(stored, "crt/gone")


@pytest.mark.parametrize(
    ("preset", "reason"),
    [
        (ShaderPreset(passes=(ShaderPass("crt/shaders/missing.slang"),)), "a pass names a file the pack doesn't hold: crt/shaders/missing.slang"),
        (ShaderPreset(reference=("crt/missing.slangp",)), "it references a file the pack doesn't hold: crt/missing.slangp"),
        (ShaderPreset(reference=("crt/base.slangp", "values/missing.params")), "it references a file the pack doesn't hold: values/missing.params"),
        (ShaderPreset(passes=(ShaderPass("stock.slang"),), textures={"T": ShaderTexture("crt/gone.png")}), "a texture names a file the pack doesn't hold: crt/gone.png"),
        (ShaderPreset(passes=(ShaderPass("crt/$CORE$.slang"),)), "a path holds a wildcard RetroArch fills in as it runs: crt/$CORE$.slang"),
        (ShaderPreset(reference=("crt/base.slangp", "values/$CORE$.params")), "a path holds a wildcard RetroArch fills in as it runs: values/$CORE$.params"),
        (ShaderPreset(reference=("crt/base.slangp",), values={"LUT": "gone.png"}), "a texture names a file the pack doesn't hold: crt/gone.png"),
    ],
)
def test_what_the_pack_doesnt_hold_and_a_wildcard_each_give_their_reason(preset, reason):
    with pytest.raises(UnusablePreset) as caught:
        resolve_preset(facts({"crt/odd": preset}), "crt/odd", holds=lambda path: path == "crt/shaders/lut.png")
    assert str(caught.value) == reason


def test_a_reason_reaches_a_preset_through_its_chain():
    chain = facts({
        "crt/base": ShaderPreset(passes=(ShaderPass("crt/shaders/missing.slang"),)),
        "crt/top": ShaderPreset(reference=("crt/p.slangp",)),
    })
    with pytest.raises(UnusablePreset, match="crt/shaders/missing.slang"):
        resolve_preset(chain, "crt/top", holds=lambda path: True)


def test_a_later_reference_that_lists_passes_is_refused():
    two = facts({"crt/two": ShaderPreset(reference=("crt/base.slangp", "crt/a.slangp"))})
    with pytest.raises(UnusablePreset, match="lists passes: crt/base.slangp"):
        resolve_preset(two, "crt/two")


def test_a_chain_that_loops_is_refused():
    loop = facts({"crt/l1": ShaderPreset(reference=("crt/l2.slangp",)), "crt/l2": ShaderPreset(reference=("crt/l1.slangp",))})
    with pytest.raises(UnusablePreset, match="more than 16 deep"):
        resolve_preset(loop, "crt/l1")


def test_shader_path():
    assert shader_path("a/b/c.slangp", "../../shaders/x.slang") == "shaders/x.slang"
    assert shader_path("a/c.slangp", "shaders\\x.slang") == "a/shaders/x.slang"
    assert shader_path("a/c.slangp", "./x//y.slang") == "a/x/y.slang"
    assert shader_path("c.slangp", "x/$CORE$.params") == "x/$CORE$.params"
    assert shader_path("c.slangp", "../x.slang") is None
    assert shader_path("a/c.slangp", "/x.slang") is None


def test_float32_is_the_shortest_decimal_that_reads_back():
    assert float32(0.05) == 0.05 and repr(float32(0.05)) == "0.05"
    assert float32(0.1 * 2.0) == 0.2
    assert float32(1.0000000001) == 1.0  # one float, as RetroArch compares them
    assert float32(16777217.0) == 16777216.0


def test_declared_merges_the_files_a_shader_reads():
    assert list(FACTS.declared("crt/shaders/one.slang")) == ["sat", "warpY"]
    assert FACTS.declared("stock.slang") == {}


def test_the_facts_round_trip(tmp_path):
    save_shaders(tmp_path, FACTS)
    assert load_shaders(tmp_path, "retroarch") == FACTS
    text = (tmp_path / "retroarch.json").read_text(encoding="utf-8")
    assert text == dump_shaders(FACTS)
    assert '    "crt/a": {"reference": ["crt/base.slangp"], "values": {"sat": "1.2"}},\n' in text
    assert '    "crt/shaders/one.slang": {"name": "One", "reads": ["crt/shaders/one.slang", "crt/shaders/inc/geom.inc"]},\n' in text
    assert '"sat": {"text": "Saturation", "default": 1.2, "min": 0.0, "max": 2.0, "step": 0.05}' in text


def test_no_file_is_none(tmp_path):
    assert load_shaders(tmp_path, "retroarch") is None


def test_a_hand_edited_file_is_refused(tmp_path):
    save_shaders(tmp_path, FACTS)
    path = tmp_path / "retroarch.json"
    path.write_text(path.read_text(encoding="utf-8").replace('"root": ', '"root":  '), encoding="utf-8")
    with pytest.raises(ConfigError, match="edited by hand; run `reap-scan shaders accept`"):
        load_shaders(tmp_path, "retroarch")


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('"format": 1', '"format": 2', "format 2 isn't 1; run `reap-scan shaders accept`"),
        ('"default": 1.2', '"default": 1', "default is a finite number with a decimal point"),
        ('"reads": []', '"reads": [], "extra": 1', "unknown field extra"),
        ('"filter_linear": "true"', '"filter": "true"', "a pass: unknown line filter"),
        ('"step": 0.05}', '"step": 0.05, "extra": 1}', "it holds text, default, min, max and step"),
        ('{"shader": "stock.slang"}', '{"shadr": "stock.slang"}', "shader is non-empty text"),
    ],
)
def test_a_file_outside_the_schema_is_refused(tmp_path, old, new, message):
    save_shaders(tmp_path, FACTS)
    path = tmp_path / "retroarch.json"
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")
    with pytest.raises(ConfigError, match=message):
        load_shaders(tmp_path, "retroarch")


def test_another_apps_facts_are_refused(tmp_path):
    save_shaders(tmp_path, FACTS)
    (tmp_path / "retroarch.json").rename(tmp_path / "other.json")
    with pytest.raises(ConfigError, match="it holds retroarch's facts, not other's"):
        load_shaders(tmp_path, "other")


def test_a_shader_reads_only_files_with_declarations():
    with pytest.raises(ValueError, match="reads inc/none.inc, which parameters doesn't hold"):
        facts(shaders={"x.slang": ShaderFile(("inc/none.inc",))})
