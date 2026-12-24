"""A shader preset file by what RetroArch would load from it (docs/topics/writing.md#retroarchs-shader-presets)."""

import pytest

from reap.appdata import (
    Loaded,
    LoadedPass,
    LoadedTexture,
    ShaderFile,
    ShaderParameter,
    ShaderPass,
    ShaderPreset,
    ShaderTexture,
    Unfollowed,
    UnusablePreset,
    chain_problems,
    differences,
    loaded_look,
    loaded_pack,
    loaded_text,
    look_text,
    number_text,
    preset_text,
)
from tests.test_appdata_shaders import SAT, WARP, facts

ROOT = "/data/user/0/com.retroarch.aarch64/shaders/shaders_slang"
AT = "/storage/emulated/0/RetroArch/config/Snes9x/snes.slangp"
GRID = ShaderParameter("Grid", 1.0, 0.0, 1.0, 0.05)
# crt/one is one pass, as the CRT preset reap ships is: sat 1.2 and warpY 0.05 from the shader, and none of its own.
# lcd/tex is one pass with a texture, and sets a value of its own, as handheld/simpletex_lcd does.
PACK = facts(
    presets={
        "crt/one": ShaderPreset(passes=(ShaderPass("crt/shaders/one.slang", {"wrap_mode": "clamp_to_border", "srgb_framebuffer": "false", "float_framebuffer": "false", "mipmap_input": "false", "alias": "", "scale_type_x": "viewport", "scale_type_y": "viewport", "scale_x": "1.000000", "scale_y": "1.000000"}),)),
        "lcd/tex": ShaderPreset(
            passes=(ShaderPass("lcd/shaders/tex.slang", {"filter_linear": "true", "scale_type": "viewport"}),),
            values={"GRID": "0.65"},
        ),
        "crt/gone": ShaderPreset(passes=(ShaderPass("crt/shaders/none.slang"),), unusable="a pass names a file the pack doesn't hold: crt/shaders/none.slang"),
    },
    shaders={"lcd/shaders/tex.slang": ShaderFile(("lcd/shaders/tex.slang",))},
    parameters={"lcd/shaders/tex.slang": {"GRID": GRID}},
)
LOOK = {"sat": 1.0, "warpY": 0.0}


def text(*lines):
    return "".join(line + "\n" for line in lines)


def loaded(*lines, at=AT):
    return loaded_text(PACK, text(*lines), at, ROOT)


def reference(preset="crt/one"):
    return f'#reference "{ROOT}/{preset}.slangp"'


def test_the_text_reap_writes_is_the_reference_and_the_numbers_that_differ():
    assert preset_text(PACK, ROOT, "crt/one", LOOK) == text(reference(), 'sat = "1.000000"', 'warpY = "0.000000"')
    assert preset_text(PACK, ROOT, "crt/one", {"sat": 1.2, "warpY": 0.0}) == text(reference(), 'warpY = "0.000000"')  # 1.2 is the pack's own
    assert preset_text(PACK, ROOT, "crt/one") == text(reference())
    # the shader's default for GRID is 1.0 and the preset's own value 0.65: the look's 1.0 isn't what the preset gives alone
    assert preset_text(PACK, ROOT, "lcd/tex", {"GRID": 1.0}) == text(reference("lcd/tex"), 'GRID = "1.000000"')
    assert preset_text(PACK, ROOT, "lcd/tex", {"GRID": 0.65}) == text(reference("lcd/tex"))


def test_what_reap_writes_loads_as_the_look():
    assert loaded_text(PACK, preset_text(PACK, ROOT, "crt/one", LOOK), AT, ROOT) == loaded_pack(PACK, "crt/one", LOOK)
    assert loaded_pack(PACK, "crt/one", LOOK).values == {"sat": 1.0, "warpY": 0.0}
    assert loaded_pack(PACK, "crt/one").values == {"sat": 1.2, "warpY": 0.05}
    assert loaded_pack(PACK, "crt/one", LOOK).preset == "crt/one"


def test_a_number_finer_than_six_places_is_what_the_file_gives_back():  # else every plan would rewrite it
    fine = {"warpY": 0.0000004}
    assert loaded_text(PACK, preset_text(PACK, ROOT, "crt/one", fine), AT, ROOT) == loaded_pack(PACK, "crt/one", fine)
    assert loaded_pack(PACK, "crt/one", fine).values["warpY"] == 0.0


def test_a_number_is_the_same_however_it_is_written():
    wanted = loaded_pack(PACK, "crt/one", LOOK)
    assert loaded(reference(), 'sat = "1.0"', "warpY = 0") == wanted
    assert loaded(reference(), 'warpY = "0.000000"', 'sat = "1.000000"', 'profile = "2.0"') == wanted  # no pass declares profile
    assert loaded(reference(), 'sat = "1.200000"', 'warpY = "0.000000"') != wanted
    assert loaded(reference()) == loaded_pack(PACK, "crt/one")


def test_a_relative_reference_is_followed_from_the_files_folder():
    relative = "../../../../../.." + ROOT + "/crt/one.slangp"
    assert loaded(f'#reference "{relative}"', 'sat = "1.0"', 'warpY = "0.0"') == loaded_pack(PACK, "crt/one", LOOK)
    assert loaded(f'#reference "{relative}"').preset == "crt/one"


def test_carriage_returns_are_read_as_retroarch_reads_them():  # Review Focus 1
    crlf = text(reference(), 'sat = "1.000000"', 'warpY = "0.000000"').replace("\n", "\r\n")
    assert loaded_text(PACK, crlf, AT, ROOT) == loaded_pack(PACK, "crt/one", LOOK)


def full(*more, shader="shaders/one.slang"):
    """The one pass of crt/one, as RetroArch saves a full preset (video_shader_write_preset) beside the pack's own."""
    return text(
        'shaders = "1"', 'feedback_pass = "0"', f'shader0 = "{shader}"', 'alias0 = ""', 'wrap_mode0 = "clamp_to_border"',
        'mipmap_input0 = "false"', 'float_framebuffer0 = "false"', 'srgb_framebuffer0 = "false"',
        'scale_type_x0 = "viewport"', 'scale_x0 = "1.000000"', 'scale_type_y0 = "viewport"', 'scale_y0 = "1.000000"', *more,
    )


def test_a_full_preset_retroarch_saved_loads_as_the_reference_does():
    at = f"{ROOT}/crt/saved.slangp"  # paths in a full preset are relative to the file
    assert loaded_text(PACK, full('sat = "1.000000"', 'warpY = "0.000000"'), at, ROOT) == loaded_pack(PACK, "crt/one", LOOK)
    assert loaded_text(PACK, full(), at, ROOT) == loaded_pack(PACK, "crt/one")  # a number at the shader's default has no line
    absolute = full('sat = "1.000000"', 'warpY = "0.000000"', shader=f"{ROOT}/crt/shaders/one.slang")
    assert loaded_text(PACK, absolute, AT, ROOT) == loaded_pack(PACK, "crt/one", LOOK)
    assert loaded_text(PACK, absolute, AT, ROOT).preset is None


def test_a_missing_line_reads_as_retroarchs_default_for_it():
    at = f"{ROOT}/crt/saved.slangp"
    short = text('shaders = 1', 'shader0 = shaders/one.slang', 'scale_type0 = viewport')
    assert loaded_text(PACK, short, at, ROOT) == loaded_pack(PACK, "crt/one")
    assert loaded_text(PACK, short + 'scale0 = "1.0"\n', at, ROOT) == loaded_pack(PACK, "crt/one")


@pytest.mark.parametrize("line", ['filter_linear0 = "true"', 'wrap_mode0 = "repeat"', 'mipmap_input0 = "true"', 'alias0 = "A"',
                                  'float_framebuffer0 = "true"', 'srgb_framebuffer0 = "1"', 'frame_count_mod0 = "2"'])
def test_a_pass_line_that_differs_is_a_difference(line):
    at = f"{ROOT}/crt/saved.slangp"
    changed = text('shaders = 1', 'shader0 = shaders/one.slang', 'scale_type0 = viewport', line)
    assert loaded_text(PACK, changed, at, ROOT) != loaded_pack(PACK, "crt/one")


def test_a_scale_is_read_by_its_type():
    at = f"{ROOT}/crt/saved.slangp"

    def scale(*lines):
        return loaded_text(PACK, text('shaders = 1', 'shader0 = shaders/one.slang', *lines), at, ROOT).passes[0].scale

    assert scale() is None  # no scale type: the pass runs at the size it is given
    assert scale("scale_type0 = source", "scale0 = 2.0") == (("source", 2.0), ("source", 2.0))
    assert scale("scale_type_x0 = absolute", "scale_x0 = 320") == (("absolute", 320), ("source", 1.0))
    assert scale("scale_type0 = viewport", "scale_x0 = 0.5", "scale_y0 = 2") == (("viewport", 0.5), ("viewport", 2.0))
    with pytest.raises(Unfollowed, match="scale type half"):
        scale("scale_type0 = half")


@pytest.mark.parametrize("lines, why", [
    ((reference(), reference("lcd/tex")), "more than one #reference line"),
    (('#reference "/storage/emulated/0/RetroArch/shaders/crt/one.slangp"',), "isn't in the app's shader pack"),
    (('#reference ":/shaders/shaders_slang/crt/one.slangp"',), "starts with a folder RetroArch fills in"),
    (('#reference "~/shaders/shaders_slang/crt/one.slangp"',), "starts with a folder RetroArch fills in"),
    ((reference("crt/nope"),), "it references crt/nope.slangp, which the pack doesn't hold"),
    ((f'#reference "{ROOT}/values/x.params"',), "it references values/x.params, which the pack doesn't hold"),
    ((reference("crt/gone"),), "it references crt/gone, which reap can't use: a pass names a file the pack doesn't hold"),
    ((reference(), 'shaders = "1"'), "it has a #reference line and lists passes too"),
    (('shaders = "1"', f'shader0 = "{ROOT}/crt/shaders/nope.slang"'), "a pass names crt/shaders/nope.slang, which the pack doesn't hold"),
    (('shaders = "2"', f'shader0 = "{ROOT}/crt/shaders/one.slang"'), "it lists 2 passes and has no shader1 line"),
    (('shaders = "0"',), "neither a #reference line nor passes"),
    (('sat = "1.0"',), "neither a #reference line nor passes"),
    ((), "neither a #reference line nor passes"),
    (('#include "other.slangp"',), "#include line"),
    (("\ufeff" + reference(),), "neither a #reference line nor passes"),  # RetroArch doesn't skip a byte order mark
])
def test_a_file_reap_cannot_follow_says_why(lines, why):
    with pytest.raises(Unfollowed) as info:
        loaded(*lines)
    assert why in str(info.value)


def test_bytes_that_are_not_text_never_crash():  # Review Focus 1
    odd = b'#reference "\xff\xfe"\nsat = "\xff"\n'.decode("utf-8", "surrogateescape")
    with pytest.raises(Unfollowed):
        loaded_text(PACK, odd, AT, ROOT)
    assert loaded_text(PACK, reference() + '\nsat = "\udcff"\n', AT, ROOT).values["sat"] == 0.0  # strtod reads no number


def test_a_texture_is_part_of_what_loads():
    pack = facts(presets={"lcd/tex": ShaderPreset(
        passes=(ShaderPass("crt/shaders/one.slang"),),
        textures={"BG": ShaderTexture("lcd/png/paper.png", {"linear": "false"})},
    )})
    own = loaded_pack(pack, "lcd/tex")
    assert own.textures["BG"].path == "lcd/png/paper.png" and own.textures["BG"].filter is False
    listed = text('shaders = 1', f'shader0 = "{ROOT}/crt/shaders/one.slang"', 'textures = "BG"', f'BG = "{ROOT}/lcd/png/paper.png"', 'BG_linear = false')
    assert loaded_text(pack, listed, AT, ROOT) == own
    assert loaded_text(pack, listed.replace("BG_linear = false", "BG_linear = true"), AT, ROOT) != own
    replaced = loaded_text(pack, text(f'#reference "{ROOT}/lcd/tex.slangp"', f'BG = "{ROOT}/lcd/png/other.png"'), AT, ROOT)
    assert replaced.textures["BG"].path == "lcd/png/other.png" and replaced != own
    with pytest.raises(Unfollowed, match="no path for it"):
        loaded_text(pack, text('shaders = 1', f'shader0 = "{ROOT}/crt/shaders/one.slang"', 'textures = "BG"'), AT, ROOT)


def test_differences_lists_each_number_that_differs():
    device = loaded(reference(), 'sat = "0.95"', 'warpY = "0.02"')
    assert differences(device, loaded_pack(PACK, "crt/one", LOOK)) == [("sat", 0.95, 1.0), ("warpY", 0.02, 0.0)]
    assert differences(loaded_pack(PACK, "crt/one", LOOK), loaded_pack(PACK, "crt/one", LOOK)) == []


def test_an_unusable_or_unknown_preset_is_no_look():
    with pytest.raises(UnusablePreset):
        loaded_pack(PACK, "crt/gone")
    with pytest.raises(KeyError):
        loaded_pack(PACK, "crt/nope")


def test_number_text_is_the_shortest():
    assert [number_text(value) for value in (1.0, 0.0, 0.95, 1.1, 1.2000000476837158, -2.0)] == ["1", "0", "0.95", "1.1", "1.2", "-2"]
    assert [number_text(value) for value in (float("nan"), float("inf"), 1e39)] == ["nan", "inf", "inf"]


def test_loaded_is_what_it_says():
    assert isinstance(loaded_pack(PACK, "crt/one"), Loaded) and SAT.default == 1.2 and WARP.default == 0.05


# --- a look of several presets -------------------------------------------------------------------------------------

BRIGHT = ShaderParameter("Brighten", 4.0, 1.0, 12.0, 0.1)
MODE = ShaderParameter("Colour profile", 1.0, 1.0, 3.0, 1.0)
SHARP = ShaderParameter("Sharpness", 1.5, 0.0, 2.0, 0.05)
# col/tint is one pass and a texture, and sets `bright`, which lcd/3x's pass declares too; px/aa is two passes; lcd/3x
# sets no number and lcd/5 sets `bright`: the shapes of gba-color, pixel_aa and lcd3x, with one id shared.
STACKS = facts(
    presets={
        "col/tint": ShaderPreset(
            passes=(ShaderPass("col/shaders/tint.slang", {"filter_linear": "false", "scale_type": "source", "scale": "1.0"}),),
            textures={"LUT": ShaderTexture("col/lut.png", {"linear": "true"})},
            values={"bright": "6.0"},
        ),
        "px/aa": ShaderPreset(passes=(
            ShaderPass("px/shaders/lin.slang", {"filter_linear": "false", "float_framebuffer": "true", "scale_type": "source"}),
            ShaderPass("px/shaders/aa.slang", {"filter_linear": "true", "scale_type": "viewport"}),
        ), feedback_pass="0"),
        "lcd/3x": ShaderPreset(passes=(ShaderPass("lcd/shaders/3x.slang", {"filter_linear": "false", "scale_type": "viewport"}),)),
        "lcd/5": ShaderPreset(passes=(ShaderPass("lcd/shaders/3x.slang", {"filter_linear": "false", "scale_type": "viewport"}),), values={"bright": "5.0"}),
    },
    shaders={
        "col/shaders/tint.slang": ShaderFile(("col/shaders/tint.slang",)),
        "px/shaders/lin.slang": ShaderFile(),
        "px/shaders/aa.slang": ShaderFile(("px/shaders/aa.slang",)),
        "lcd/shaders/3x.slang": ShaderFile(("lcd/shaders/3x.slang",)),
    },
    parameters={
        "col/shaders/tint.slang": {"mode": MODE, "bright": BRIGHT},
        "px/shaders/aa.slang": {"SHARP": SHARP},
        "lcd/shaders/3x.slang": {"bright": BRIGHT},
    },
)
THREE = ["col/tint", "px/aa", "lcd/3x"]
GBC_AT = "/storage/emulated/0/RetroArch/config/Gambatte/gbc.slangp"


def test_a_look_of_several_is_one_file_that_lists_every_pass():
    assert look_text(STACKS, ROOT, THREE, {"mode": 2.0}) == text(
        'shaders = "4"',
        f'shader0 = "{ROOT}/col/shaders/tint.slang"', 'filter_linear0 = "false"', 'scale_type0 = "source"', 'scale0 = "1.0"',
        f'shader1 = "{ROOT}/px/shaders/lin.slang"', 'filter_linear1 = "false"', 'float_framebuffer1 = "true"', 'scale_type1 = "source"',
        f'shader2 = "{ROOT}/px/shaders/aa.slang"', 'filter_linear2 = "true"', 'scale_type2 = "viewport"',
        f'shader3 = "{ROOT}/lcd/shaders/3x.slang"', 'filter_linear3 = "false"', 'scale_type3 = "viewport"',
        'textures = "LUT"', f'LUT = "{ROOT}/col/lut.png"', 'LUT_linear = "true"',  # a texture keeps its lines, which Append drops
        'mode = "2.000000"',  # no feedback_pass, though px/aa has one; no line for bright, back at its shader's default
    )
    assert look_text(PACK, ROOT, ["crt/one"], LOOK) == preset_text(PACK, ROOT, "crt/one", LOOK)  # one preset stays a #reference


def test_an_id_two_presets_share_takes_the_later_presets_value():
    def bright(presets, parameters=None):
        return loaded_look(STACKS, presets, parameters).values["bright"]

    assert bright(["col/tint", "lcd/3x"]) == 4.0  # the later preset sets none: its shader's default, not the earlier 6
    assert bright(["col/tint", "lcd/5"]) == 5.0
    assert bright(["lcd/5", "col/tint"]) == 6.0
    assert bright(["col/tint", "px/aa"]) == 6.0  # the one preset that declares it
    assert bright(["col/tint", "lcd/5"], {"bright": 7.5}) == 7.5  # then the look's own
    assert 'bright = "5.000000"' in look_text(STACKS, ROOT, ["col/tint", "lcd/5"]) and "bright" not in look_text(STACKS, ROOT, ["col/tint", "lcd/3x"])
    assert "bright" not in look_text(STACKS, ROOT, ["col/tint", "lcd/5"], {"bright": 4.0})  # the shader's default needs no line


@pytest.mark.parametrize("parameters", [{}, {"mode": 2.0, "bright": 5.5}, {"SHARP": 1.23456789}])
def test_what_reap_writes_for_several_loads_as_the_look(parameters):
    wanted = loaded_look(STACKS, THREE, parameters)
    assert loaded_text(STACKS, look_text(STACKS, ROOT, THREE, parameters), GBC_AT, ROOT) == wanted
    assert len(wanted.passes) == 4 and wanted.textures["LUT"].filter is True and wanted.preset is None
    assert wanted.passes[0].scale == (("source", 1.0), ("source", 1.0)) and wanted.passes[1].float_buffer is True


def saved_by_retroarch(*more):
    """THREE as RetroArch saves it over reap's file (video_shader_write_root_preset): each path from the file's own
    folder, every pass's alias, wrap, mipmap and framebuffer lines, the scale an axis at a time, and each texture's.
    A texture's path is the one with fewer folders of the relative and the abbreviated (file_path.c,
    fill_pathname_abbreviated_or_relative): from the config folder to the pack, that is the absolute one."""
    up = "../../../../../.." + ROOT
    return text(
        'shaders = "4"',
        f'shader0 = "{up}/col/shaders/tint.slang"', 'alias0 = ""', 'wrap_mode0 = "clamp_to_border"', 'mipmap_input0 = "false"', 'filter_linear0 = "false"',
        'float_framebuffer0 = "false"', 'srgb_framebuffer0 = "false"', 'scale_type_x0 = "source"', 'scale_x0 = "1.000000"', 'scale_type_y0 = "source"', 'scale_y0 = "1.000000"',
        f'shader1 = "{up}/px/shaders/lin.slang"', 'alias1 = ""', 'wrap_mode1 = "clamp_to_border"', 'mipmap_input1 = "false"', 'filter_linear1 = "false"',
        'float_framebuffer1 = "true"', 'srgb_framebuffer1 = "false"', 'scale_type_x1 = "source"', 'scale_x1 = "1.000000"', 'scale_type_y1 = "source"', 'scale_y1 = "1.000000"',
        f'shader2 = "{up}/px/shaders/aa.slang"', 'alias2 = ""', 'wrap_mode2 = "clamp_to_border"', 'mipmap_input2 = "false"', 'filter_linear2 = "true"',
        'float_framebuffer2 = "false"', 'srgb_framebuffer2 = "false"', 'scale_type_x2 = "viewport"', 'scale_x2 = "1.000000"', 'scale_type_y2 = "viewport"', 'scale_y2 = "1.000000"',
        f'shader3 = "{up}/lcd/shaders/3x.slang"', 'alias3 = ""', 'wrap_mode3 = "clamp_to_border"', 'mipmap_input3 = "false"', 'filter_linear3 = "false"',
        'float_framebuffer3 = "false"', 'srgb_framebuffer3 = "false"', 'scale_type_x3 = "viewport"', 'scale_x3 = "1.000000"', 'scale_type_y3 = "viewport"', 'scale_y3 = "1.000000"',
        *more,
        'textures = "LUT"', f'LUT = "{ROOT}/col/lut.png"', 'LUT_mipmap = "false"', 'LUT_linear = "true"', 'LUT_wrap_mode = "clamp_to_border"',
    )


def test_what_retroarch_saves_over_a_composed_file_loads_the_same():
    assert loaded_text(STACKS, saved_by_retroarch(), GBC_AT, ROOT) == loaded_look(STACKS, THREE)
    assert loaded_text(STACKS, saved_by_retroarch().replace(f'LUT = "{ROOT}/', f'LUT = "../../../../../..{ROOT}/'), GBC_AT, ROOT) == loaded_look(STACKS, THREE)
    with pytest.raises(Unfollowed, match="starts with a folder RetroArch fills in"):  # a path RetroArch abbreviated: left, not guessed
        loaded_text(STACKS, saved_by_retroarch().replace(f'LUT = "{ROOT}/', 'LUT = "~/'), GBC_AT, ROOT)
    assert loaded_text(STACKS, saved_by_retroarch('mode = "2.000000"'), GBC_AT, ROOT) == loaded_look(STACKS, THREE, {"mode": 2.0})
    changed = loaded_text(STACKS, saved_by_retroarch('bright = "5.500000"'), GBC_AT, ROOT)
    assert differences(changed, loaded_look(STACKS, THREE)) == [("bright", 5.5, 4.0)]
    assert (changed.passes, changed.textures) == (loaded_look(STACKS, THREE).passes, loaded_look(STACKS, THREE).textures)
    assert loaded_text(STACKS, saved_by_retroarch().replace('filter_linear2 = "true"', 'filter_linear2 = "false"'), GBC_AT, ROOT) != loaded_look(STACKS, THREE)
    assert loaded_look(STACKS, ["px/aa", "lcd/3x"]) != loaded_look(STACKS, ["lcd/3x", "px/aa"])  # the order is part of the look


def test_a_preset_of_references_brings_its_roots_passes_and_its_chains_values():
    # crt/p references crt/a, which references crt/base: two passes and a texture, and sat as the chain leaves it, 1.4
    written = look_text(STACKS, ROOT, ["crt/p", "lcd/3x"])
    assert written.startswith(text('shaders = "3"', f'shader0 = "{ROOT}/crt/shaders/one.slang"', 'filter_linear0 = "true"', 'scale_type0 = "viewport"', f'shader1 = "{ROOT}/stock.slang"'))
    assert f'LUT = "{ROOT}/crt/shaders/lut.png"' in written and 'LUT_linear = "false"' in written
    assert 'sat = "1.400000"' in written and 'warpY = "0.200000"' in written
    assert loaded_text(STACKS, written, GBC_AT, ROOT) == loaded_look(STACKS, ["crt/p", "lcd/3x"])
    # a texture's path that a referencing preset replaces is the one written
    pack = facts(presets={"crt/retex": ShaderPreset(reference=("crt/base.slangp",), values={"LUT": "shaders/other.png"})})
    assert f'LUT = "{ROOT}/crt/shaders/other.png"' in look_text(pack, ROOT, ["crt/retex", "crt/retex"])


def test_every_line_a_preset_gives_a_pass_or_a_texture_is_kept():
    every = {"filter_linear": "true", "wrap_mode": "repeat", "frame_count_mod": "2", "srgb_framebuffer": "true", "float_framebuffer": "false",
             "mipmap_input": "true", "alias": "Lin", "scale_type_x": "absolute", "scale_type_y": "source", "scale_x": "320", "scale_y": "2.0"}
    pack = facts(presets={
        "all": ShaderPreset(passes=(ShaderPass("stock.slang", every),), textures={"BG": ShaderTexture("bg.png", {"linear": "false", "mipmap": "true", "wrap_mode": "mirrored_repeat"})}),
        "plain": ShaderPreset(passes=(ShaderPass("stock.slang"),)),
    })
    written = look_text(pack, ROOT, ["plain", "all"])
    assert written == text(
        'shaders = "2"', f'shader0 = "{ROOT}/stock.slang"', f'shader1 = "{ROOT}/stock.slang"',
        'filter_linear1 = "true"', 'wrap_mode1 = "repeat"', 'frame_count_mod1 = "2"', 'srgb_framebuffer1 = "true"', 'float_framebuffer1 = "false"',
        'mipmap_input1 = "true"', 'alias1 = "Lin"', 'scale_type_x1 = "absolute"', 'scale_type_y1 = "source"', 'scale_x1 = "320"', 'scale_y1 = "2.0"',
        'textures = "BG"', f'BG = "{ROOT}/bg.png"', 'BG_linear = "false"', 'BG_mipmap = "true"', 'BG_wrap_mode = "mirrored_repeat"',
    )
    wanted = loaded_look(pack, ["plain", "all"])
    assert loaded_text(pack, written, GBC_AT, ROOT) == wanted
    assert wanted.passes[1] == LoadedPass("stock.slang", True, "repeat", 2, True, False, True, "Lin", (("absolute", 320), ("source", 2.0)))
    assert wanted.textures["BG"] == LoadedTexture("bg.png", False, True, "mirrored_repeat")


def test_a_default_finer_than_six_places_is_left_to_the_shader():
    fine = ShaderParameter("Fine", 0.0000125, 0.0, 1.0, 0.0000001)
    pack = facts(
        presets={"fine": ShaderPreset(passes=(ShaderPass("fine.slang"),)), "plain": ShaderPreset(passes=(ShaderPass("stock.slang"),))},
        shaders={"fine.slang": ShaderFile(("fine.slang",))}, parameters={"fine.slang": {"fine": fine}},
    )
    assert "fine =" not in look_text(pack, ROOT, ["plain", "fine"])  # a line would round it to 0.000013
    assert loaded_look(pack, ["plain", "fine"]).values == {"fine": 0.0000125}
    assert loaded_text(pack, look_text(pack, ROOT, ["plain", "fine"]), GBC_AT, ROOT) == loaded_look(pack, ["plain", "fine"])


def test_a_look_of_several_with_an_unknown_or_unusable_preset_is_no_look():
    with pytest.raises(KeyError):
        loaded_look(STACKS, ["px/aa", "px/nope"])
    with pytest.raises(UnusablePreset):
        look_text(PACK, ROOT, ["crt/one", "crt/gone"])


# --- what RetroArch would refuse or drop of a chain ----------------------------------------------------------------

NO_CHAIN = "and RetroArch loads no chain in which two"


def one(shader, **lines):
    return ShaderPreset(passes=(ShaderPass(shader, lines),))


def test_presets_retroarch_loads_as_one_chain_have_no_problem():
    assert chain_problems(STACKS, THREE) == [] and chain_problems(STACKS, ["col/tint", "lcd/5", "col/tint"]) == []
    assert chain_problems(STACKS, ["crt/base"]) == []  # a named pass and a texture, each by its own name


def test_an_id_two_passes_declare_differently_fails_the_chain():
    other = ShaderParameter("Brighten LCD", 4.0, 1.0, 12.0, 0.5)
    pack = facts(
        presets={"a": one("a.slang"), "b": one("b.slang"), "c": one("c.slang")},
        shaders={name: ShaderFile((name,)) for name in ("a.slang", "b.slang", "c.slang")},
        parameters={"a.slang": {"bright": BRIGHT}, "b.slang": {"bright": other}, "c.slang": {"bright": BRIGHT}},
    )
    assert chain_problems(pack, ["a", "b", "b"]) == [
        f"a.slang and b.slang declare `bright` differently (text 'Brighten' and 'Brighten LCD'; step 0.1 and 0.5), {NO_CHAIN} passes do"]
    assert chain_problems(pack, ["a", "c"]) == []  # the same declaration twice is what RetroArch allows


@pytest.mark.parametrize("other, said", [
    (ShaderParameter("Brighten", 5.0, 1.0, 12.0, 0.1), "default 4.0 and 5.0"),
    (ShaderParameter("Brighten", 4.0, 0.0, 12.0, 0.1), "min 1.0 and 0.0"),
    (ShaderParameter("Brighten", 4.0, 1.0, 16.0, 0.1), "max 12.0 and 16.0"),
])
def test_each_of_a_declarations_five_counts(other, said):
    pack = facts(
        presets={"a": one("a.slang"), "b": one("b.slang")}, shaders={name: ShaderFile((name,)) for name in ("a.slang", "b.slang")},
        parameters={"a.slang": {"bright": BRIGHT}, "b.slang": {"bright": other}},
    )
    assert chain_problems(pack, ["a", "b"]) == [f"a.slang and b.slang declare `bright` differently ({said}), {NO_CHAIN} passes do"]


def test_two_things_with_one_name_fail_the_chain():
    pack = facts(presets={
        "a": one("stock.slang", alias="PASS0"), "b": one("stock.slang", alias="PASS0"), "fb": one("stock.slang", alias="PASS0Feedback"),
        "named": one("crt/shaders/one.slang"), "as-one": one("stock.slang", alias="One"), "renamed": one("crt/shaders/one.slang", alias="Two"),
        "tex": ShaderPreset(passes=(ShaderPass("stock.slang"),), textures={"PASS0": ShaderTexture("a.png")}),
        "self": ShaderPreset(passes=(ShaderPass("stock.slang", {"alias": "A"}), ShaderPass("stock.slang", {"alias": "A"}))),
    })
    things = f"{NO_CHAIN} things share a name"
    assert chain_problems(pack, ["a", "b"]) == [f"pass 0 (stock.slang) and pass 1 (stock.slang) both go by `PASS0`, {things}"]
    # a pass's last frame goes by its name and `Feedback`, so a pass of that very name collides with it
    assert chain_problems(pack, ["a", "fb"]) == [f"pass 0 (stock.slang) and pass 1 (stock.slang) both go by `PASS0Feedback`, {things}"]
    assert chain_problems(pack, ["a", "tex"]) == [f"pass 0 (stock.slang) and the texture `PASS0` both go by `PASS0`, {things}"]
    # a shader's own `#pragma name` is its pass's name, unless the preset gives an alias
    assert chain_problems(pack, ["named", "as-one"]) == [f"pass 0 (crt/shaders/one.slang) and pass 1 (stock.slang) both go by `One`, {things}"]
    assert len(chain_problems(pack, ["named", "named"])) == 1 and chain_problems(pack, ["named", "renamed"]) == []
    assert len(chain_problems(pack, ["self"])) == 1  # one pack preset is a chain too
    twice = facts(presets={"twice": ShaderPreset(passes=(ShaderPass("crt/shaders/one.slang"), ShaderPass("crt/shaders/one.slang")))})
    assert chain_problems(twice, ["twice"]) == [  # by the shader's own name, in one preset
        f"pass 0 (crt/shaders/one.slang) and pass 1 (crt/shaders/one.slang) both go by `One`, {things}"]


def test_two_textures_with_one_id_must_be_the_same():
    def tex(path, **lines):
        return ShaderPreset(passes=(ShaderPass("stock.slang"),), textures={"LUT": ShaderTexture(path, lines)})

    pack = facts(presets={"a": tex("a.png"), "same": tex("a.png"), "b": tex("b.png"), "smooth": tex("a.png", linear="true")})
    assert chain_problems(pack, ["a", "same"]) == []
    assert chain_problems(pack, ["a", "b"]) == ["a and b both have a texture `LUT` (a.png and b.png), and RetroArch keeps the first"]
    assert chain_problems(pack, ["a", "smooth"]) == ["a and smooth both have a texture `LUT` (a.png, read two ways), and RetroArch keeps the first"]
    assert loaded_look(pack, ["a", "same"]).textures == loaded_look(pack, ["a"]).textures


def test_a_texture_and_a_parameter_with_one_id_cannot_both_be_written():
    pack = facts(
        presets={"mask": ShaderPreset(passes=(ShaderPass("stock.slang"),), textures={"MASK": ShaderTexture("mask.png")}), "simple": one("simple.slang")},
        shaders={"simple.slang": ShaderFile(("simple.slang",))},
        parameters={"simple.slang": {"MASK": MODE}},
    )
    assert chain_problems(pack, ["mask", "simple"]) == [
        "`MASK` is a texture of mask and a parameter of simple.slang, and a preset file has one line for the two"]


def test_more_than_retroarch_reads_is_a_problem():
    many = ShaderPreset(passes=tuple(ShaderPass("stock.slang") for _ in range(33)))
    half = ShaderPreset(passes=(ShaderPass("stock.slang"),), textures={f"T{n}": ShaderTexture(f"{n}.png") for n in range(33)})
    rest = ShaderPreset(passes=(ShaderPass("stock.slang"),), textures={f"U{n}": ShaderTexture(f"{n}.png") for n in range(32)})
    pack = facts(
        presets={"many": many, "half": half, "rest": rest, "full": one("full.slang"), "again": one("again.slang"), "over": one("over.slang")},
        shaders={name: ShaderFile((name,)) for name in ("full.slang", "again.slang", "over.slang")},
        parameters={
            "full.slang": {f"p{n}": MODE for n in range(1024)},
            "again.slang": {"p0": MODE},
            "over.slang": {f"p{n}": MODE for n in range(1025)},
        },
    )
    assert chain_problems(pack, ["many", "many"]) == ["66 passes in all, and RetroArch reads the first 64"]
    assert chain_problems(pack, ["many"]) == []
    assert chain_problems(pack, ["half", "rest"]) == ["65 textures in all, and RetroArch reads the first 64"]
    assert chain_problems(pack, ["half", "half"]) == []  # the same 33, kept once
    too_many = ["more than 1,024 parameters, and RetroArch loads no chain with that many"]
    assert chain_problems(pack, ["full"]) == [] and chain_problems(pack, ["over"]) == too_many
    assert chain_problems(pack, ["full", "again"]) == too_many  # RetroArch counts before it looks whether it knows the id
