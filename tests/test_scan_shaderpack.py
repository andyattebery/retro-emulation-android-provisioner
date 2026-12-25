import json
from dataclasses import replace

import pytest

from reap.appdata import (
    ShaderBuild,
    ShaderFile,
    ShaderParameter,
    ShaderPass,
    ShaderPreset,
    ShaderTexture,
    ShaderValues,
    load_shaders,
    resolve_preset,
    save_shaders,
)
from reap.errors import ApkError, ScanError
from reap.net import Http
from reap.pack.fetch import PACK_API
from reap.scan.shaderpack import ROOT, Files, Use, compare_shaders, declarations, pack_apk, parse_lines, read_pack
from tests.apkbuild import make_apk
from tests.fakenet import FakeWeb, Page

ONE = '#version 450\n#pragma parameter sat "Saturation" 1.2 0.0 2.0 0.05\n#include "inc/geom.inc"\nvoid main() {}\n'
GEOM = '#pragma parameter warpY "CurvatureY" 0.05 0.0 0.25 0.01\n'
STOCK = "#version 450\nvoid main() {}\n"
SMALL = {
    "crt/one.slangp": 'shaders = "1"\nshader0 = "shaders/one.slang"\nfilter_linear0 = "true"\nscale_type0 = viewport\n'
    'textures = "LUT"\nLUT = "shaders/lut.png"\nLUT_linear = false\nparameters = "sat"\nsat = "1.0"\n',
    "crt/shaders/one.slang": ONE,
    "crt/shaders/inc/geom.inc": GEOM,
    "crt/shaders/lut.png": "png",
    "stock.slang": STOCK,
}


def files(texts):
    data = {path: text if isinstance(text, bytes) else text.encode() for path, text in texts.items()}
    return Files(data, data.__getitem__)


def apk(tmp_path, texts, package="com.retroarch.aarch64", version_code=1763607214, name="pack.apk"):
    """A made-up APK whose shader pack holds `texts`, by their path under the root."""
    members = {f"{ROOT}/{path}": text if isinstance(text, bytes) else text.encode() for path, text in texts.items()}
    path = tmp_path / name
    path.write_bytes(make_apk(package, version_code, "1.22.2_GIT", files=members))
    return path


def test_parse_lines_reads_a_preset_as_retroarch_does():
    references, entries = parse_lines(
        '#reference "../base.slangp"\n# a comment\n//another = "1"\nshaders = "2"  # two\nalias0 = "a#b"\n'
        'sat = 1.10 trailing\nsat = "9"\nopen = "to the end\nno equals\nglued="1"\n  indented = "yes"\r\nempty = ""\n'
    )
    assert references == ["../base.slangp"]
    # `//another` is a key to RetroArch, which knows no // comment; nothing ever asks for it
    assert entries == {"//another": "1", "shaders": "2", "alias0": "a#b", "sat": "1.10", "open": "to the end", "indented": "yes", "empty": ""}


def test_a_hash_after_a_closed_quote_ends_the_line():
    assert parse_lines('a = "1" # b = "2"\nc = 3#4\n')[1] == {"a": "1", "c": "3"}


def test_a_reference_line_that_names_nothing_is_passed_over():
    assert parse_lines('#reference \n#reference ""\n#reference a.slangp\n')[0] == ["", "a.slangp"]


def test_an_include_line_is_a_scanner_problem():
    with pytest.raises(ScanError, match="#include"):
        parse_lines('#include "other.slangp"\n')


def test_declarations_follow_includes_and_work_out_a_missing_step():
    pack = files({
        "a.slang": '#version 450\r\n#pragma name Blur\n#pragma parameter sat "Saturation" 1.2 0.0 2.0 0.05\n'
        '#include "inc/b.inc"\n#pragma include_optional "gone.inc"\n#if 0\n#pragma parameter off "Under #if" 1 0 1 1\n#endif\n'
        "#pragma format R16G16B16A16_SFLOAT\n",
        "inc/b.inc": '#pragma parameter warp "Warp" 0.05 0.0 0.25\n  #pragma parameter indented "no" 1 0 1 1\n#include "../c.inc"\n',
        "c.inc": '#pragma parameter sat "Saturation" 1.20 0 2 .05 // the same, written another way\n',
    })
    name, reads, declared = declarations(pack, "a.slang")
    assert name == "Blur" and reads == ["a.slang", "inc/b.inc", "c.inc"]
    assert declared["a.slang"] == {"sat": ShaderParameter("Saturation", 1.2, 0.0, 2.0, 0.05), "off": ShaderParameter("Under #if", 1.0, 0.0, 1.0, 1.0)}
    assert declared["inc/b.inc"] == {"warp": ShaderParameter("Warp", 0.05, 0.0, 0.25, 0.025)}  # a tenth of the range


def test_a_declarations_text_keeps_the_spaces_it_is_written_with():
    # the pack writes headings and indents this way, and two passes that differ by a space alone don't load as one chain
    pack = files({"a.slang": '#version 450\n#pragma parameter head "  [ MASK ]  " 0 0 1 1\n'})
    assert declarations(pack, "a.slang")[2]["a.slang"]["head"].text == "  [ MASK ]  "


@pytest.mark.parametrize(
    ("texts", "message"),
    [
        ({"a.slang": "void main() {}\n"}, "a.slang: its first line isn't #version"),
        ({"a.slang": '#version 450\n#include "gone.inc"\n'}, "a.slang:2: it includes gone.inc, which the pack doesn't hold"),
        ({"a.slang": '#version 450\n#include "inc\\\\b.inc"\n', "inc/b.inc": ""}, "a.slang:2: it includes"),
        ({"a.slang": "#version 450\n#include <b.inc>\n"}, "a.slang:2: an include that names no file"),
        ({"a.slang": f'#version 450\n#pragma parameter sat "{"x" * 64}" 1 0 2 1\n'}, "can't read the line"),
        ({"a.slang": '#version 450\n#pragma parameter sat "Saturation" 1 0\n'}, "can't read the line"),
        ({"a.slang": '#version 450\n#pragma parameter sat "Saturation" 0.5 10\n'}, "can't read the line"),  # two numbers, not 0.5, 1 and 0
        ({"a.slang": '#version 450\n#pragma parameter sat "Saturation" 123\n'}, "can't read the line"),
        ({"a.slang": '#version 450\n#pragma parameter sat "' + "\u2605" * 22 + '" 1 0 2 1\n'}, "can't read the line"),  # 66 bytes
        ({"a.slang": '#version 450\n#pragma parameter sat "" 1 0 2 1\n'}, "can't read the line"),
        ({"a.slang": '#version 450\n#include "b.inc"\n', "b.inc": ""}, "a.slang:2: it includes b.inc, which the pack doesn't hold or holds empty"),
        ({"a.slang": "#version 450\n#pragma format R8G8B8A8_SRGB\n#pragma format R8G8B8A8_SRGB\n"}, "a second #pragma format"),
        ({"a.slang": "#version 450\n#pragma format RGBA8\n"}, "one RetroArch doesn't know"),
        ({"a.slang": '#version 450\n#pragma parameter sat "S" 1 0 2 1\n#include "b.inc"\n', "b.inc": '#pragma parameter sat "S" 1 0 3 1\n'}, "sat is declared two ways, in a.slang and in b.inc"),
        ({"a.slang": "#version 450\n#pragma name A\n#pragma name B\n"}, "a.slang: it is named twice"),
        ({"a.slang": '#version 450\n#include "a.slang"\n'}, "its includes nest more than 32 deep"),
        ({"a.slang": b'#version 450\n#pragma parameter sat "S\xff" 1 0 2 1\n'}, "a #pragma line that isn't UTF-8"),
    ],
)
def test_a_shader_retroarch_would_refuse_is_a_scanner_problem(texts, message):
    with pytest.raises(ScanError, match=message):
        declarations(files(texts), "a.slang")


def test_a_shader_file_need_not_be_utf8_outside_its_pragma_lines():
    pack = files({"a.slang": b'#version 450\n// caf\xe9\n#pragma parameter sat "S" 1 0 2 1\n'})
    assert declarations(pack, "a.slang")[2] == {"a.slang": {"sat": ShaderParameter("S", 1.0, 0.0, 2.0, 1.0)}}


def test_read_pack_reads_a_preset_its_texture_and_its_values(tmp_path):
    facts = read_pack(apk(tmp_path, SMALL))
    assert facts.presets == {
        "crt/one": ShaderPreset(
            passes=(ShaderPass("crt/shaders/one.slang", {"filter_linear": "true", "scale_type": "viewport"}),),
            textures={"LUT": ShaderTexture("crt/shaders/lut.png", {"linear": "false"})},
            values={"sat": "1.0"},  # the `parameters` line, which RetroArch no longer reads, is dropped
        )
    }
    assert facts.build == ShaderBuild("com.retroarch.aarch64", 1763607214, "1.22.2_GIT", facts.build.sha256)
    assert (facts.app, facts.root, facts.values) == ("retroarch", ROOT, {})
    assert facts.shaders == {"crt/shaders/one.slang": ShaderFile(("crt/shaders/one.slang", "crt/shaders/inc/geom.inc"))}  # stock.slang: no pass names it
    assert facts.parameters == {
        "crt/shaders/one.slang": {"sat": ShaderParameter("Saturation", 1.2, 0.0, 2.0, 0.05)},
        "crt/shaders/inc/geom.inc": {"warpY": ShaderParameter("CurvatureY", 0.05, 0.0, 0.25, 0.01)},
    }
    assert resolve_preset(facts, "crt/one").values == {"sat": 1.0, "warpY": 0.05}


CHAIN = {
    **SMALL,
    "top.slangp": '#reference "crt/mid.slangp"\n#reference "values/x.params"\nwarpY = "0.1"\n',
    "crt/mid.slangp": '#reference "one.slangp"\nsat = "1.3"\n',
    "values/x.params": '#reference "y.params"\n// a comment\nsat = 1.5\n',
    "values/y.params": 'sat = 1.4\nLUT = "../crt/shaders/lut.png"\n',
    "values/unreferenced.params": "sat = 9\n",
}


def test_a_referenced_values_file_and_its_own_reference_are_stored(tmp_path):
    facts = read_pack(apk(tmp_path, CHAIN))
    assert facts.presets["top"] == ShaderPreset(reference=("crt/mid.slangp", "values/x.params"), values={"warpY": "0.1"})
    assert facts.values == {
        "values/x.params": ShaderValues(("values/y.params",), {"sat": "1.5"}),
        "values/y.params": ShaderValues(values={"sat": "1.4", "LUT": "../crt/shaders/lut.png"}),
    }
    assert resolve_preset(facts, "top").values == {"sat": 1.5, "warpY": 0.1}


def test_a_backslash_in_a_presets_path_is_a_slash(tmp_path):
    facts = read_pack(apk(tmp_path, {**SMALL, "crt/back.slangp": 'shaders = 1\nshader0 = "shaders\\one.slang"\n'}))
    assert facts.presets["crt/back"].passes == (ShaderPass("crt/shaders/one.slang"),)


@pytest.mark.parametrize(
    ("texts", "reason"),
    [
        ({"crt/one.slangp": 'shaders = 1\nshader0 = "shaders/gone.slang"\n'}, "a pass names a file the pack doesn't hold: crt/shaders/gone.slang"),
        ({"crt/one.slangp": 'shaders = 1\nshader0 = "shaders/one.slang"\ntextures = "T"\nT = "gone.png"\n'}, "a texture names a file the pack doesn't hold: crt/gone.png"),
        ({"crt/mid.slangp": '#reference "gone.slangp"\n'}, "it references a file the pack doesn't hold: crt/gone.slangp"),
        ({"values/y.params": '#reference "$CORE$.params"\n', "values/$CORE$.params": "sat = 2\n"}, "a path holds a wildcard RetroArch fills in as it runs: values/$CORE$.params"),
    ],
)
def test_each_reason_reaches_a_preset_through_its_chain(tmp_path, texts, reason):
    facts = read_pack(apk(tmp_path, {**CHAIN, **texts}))
    assert facts.presets["top"].unusable == reason
    assert "values/$CORE$.params" not in facts.values  # a path with a wildcard names no one file


def test_a_usable_preset_beside_an_unusable_one_stays_usable(tmp_path):
    facts = read_pack(apk(tmp_path, {**CHAIN, "crt/broken.slangp": 'shaders = 1\nshader0 = "gone.slang"\n'}))
    assert facts.presets["crt/broken"].unusable and facts.presets["top"].unusable is None


@pytest.mark.parametrize(
    ("texts", "message"),
    [
        ({"crt/odd.slangp": '#reference "one.slangp"\nshaders = 1\nshader0 = "shaders/one.slang"\n'}, "crt/odd.slangp: it has #reference lines and lists passes"),
        ({"crt/odd.slangp": "sat = 1\n"}, "crt/odd.slangp: it has no #reference line and no shaders line"),
        ({"crt/odd.slangp": "shaders = 0\n"}, "crt/odd.slangp: shaders is '0'"),
        ({"crt/odd.slangp": "shaders = 2\nshader0 = a.slang\n"}, "crt/odd.slangp: pass 1 has no shader1 line"),
        ({"crt/odd.slangp": 'shaders = 1\nshader0 = "../../a.slang"\n'}, "crt/odd.slangp: the path ../../a.slang isn't in the pack"),
        ({"crt/odd.slangp": 'shaders = 1\nshader0 = "shaders/one.slang"\ntextures = "A;A"\nA = "a.png"\n'}, "the texture A is listed twice"),
        ({"crt/odd.slangp": '#include "one.slangp"\n'}, "crt/odd.slangp: it has an #include line"),
        ({"crt/odd.slangp": b"shaders = 1\nshader0 = \xff.slang\n"}, "crt/odd.slangp: not UTF-8"),
        ({"crt/odd.slangp": '#reference "one.slangp"\n#reference "mid.slangp"\n', "crt/mid.slangp": '#reference "one.slangp"\n'}, "crt/odd.slangp: a reference after the first leads to a preset that lists passes"),
        ({"crt/odd.slangp": '#reference "../values/v.params"\n', "values/v.params": "sat = 1\n"}, "crt/odd.slangp: its first references lead to a file that lists no passes"),
        ({"crt/odd.slangp": '#reference "one.slangp"\n#reference "../values/v.params"\n', "values/v.params": "shaders = 1\n"}, "values/v.params: a file referenced for its values lists passes"),
    ],
)
def test_a_shape_the_reader_doesnt_know_is_a_scanner_problem(tmp_path, texts, message):
    with pytest.raises(ScanError, match=message):
        read_pack(apk(tmp_path, {**SMALL, **texts}))


def test_an_apk_with_no_shaders_is_a_scanner_problem(tmp_path):
    path = tmp_path / "other.apk"
    path.write_bytes(make_apk("com.retroarch.aarch64", 7))
    with pytest.raises(ScanError, match="other.apk: it holds no file under assets/shaders/shaders_slang"):
        read_pack(path)


def test_a_file_that_isnt_an_apk_is_refused(tmp_path):
    path = tmp_path / "not.apk"
    path.write_bytes(b"not a zip")
    with pytest.raises(ApkError):
        read_pack(path)


def test_what_read_pack_gives_is_what_load_shaders_reads_back(tmp_path):
    facts = read_pack(apk(tmp_path, {**CHAIN, "crt/broken.slangp": 'shaders = 1\nshader0 = "gone.slang"\nfeedback_pass = 0\n'}))
    save_shaders(tmp_path / "shaders", facts)
    assert load_shaders(tmp_path / "shaders", "retroarch") == facts


def test_compare_reports_new_gone_and_changed(tmp_path):
    stored = read_pack(apk(tmp_path, CHAIN))
    changed = {
        **CHAIN,
        "crt/shaders/one.slang": ONE.replace("1.2 0.0 2.0", "1.0 0.0 2.0") + '#pragma parameter gamma "Gamma" 2.2 1 3 0.1\n#pragma name One\n',
        "crt/shaders/inc/geom.inc": "// declares nothing now\n",
        "crt/mid.slangp": '#reference "one.slangp"\nsat = "1.35"\n',
        "values/x.params": "sat = 1.5\n",
        "crt/new.slangp": 'shaders = 1\nshader0 = "gone.slang"\n',
    }
    del changed["top.slangp"]
    report = compare_shaders(stored, read_pack(apk(tmp_path, changed, version_code=1771000000, name="new.apk")))
    assert report.render().splitlines()[0] == "retroarch shaders 1.22.2_GIT (build 1771000000) against the stored facts (build 1763607214)"
    assert report.new == ["preset crt/new (unusable: a pass names a file the pack doesn't hold: crt/gone.slang)", "parameter gamma in crt/shaders/one.slang"]
    assert report.gone == ["preset top", "values values/x.params", "values values/y.params", "parameter warpY in crt/shaders/inc/geom.inc"]
    assert report.changed == [
        "build: com.retroarch.aarch64 1.22.2_GIT (1763607214) -> com.retroarch.aarch64 1.22.2_GIT (1771000000)",
        "preset crt/mid: values (sat)",
        'shader crt/shaders/one.slang: name null -> "One"; reads',
        "parameter sat in crt/shaders/one.slang: default 1.2 -> 1.0",
    ]
    assert not report.failed


@pytest.mark.parametrize("old, new", [
    ("shaders/lut.png", "shaders/lut2.png"), ("LUT_linear = false", "LUT_linear = true"),
    ('textures = "LUT"\nLUT = "shaders/lut.png"\nLUT_linear = false\n', ""),
])
def test_a_preset_whose_texture_alone_changed_is_reported(tmp_path, old, new):
    preset = SMALL["crt/one.slangp"]
    assert old in preset
    texts = {**SMALL, "crt/shaders/lut2.png": "png", "crt/one.slangp": preset.replace(old, new)}
    stored = read_pack(apk(tmp_path, {**SMALL, "crt/shaders/lut2.png": "png"}))
    report = compare_shaders(stored, replace(read_pack(apk(tmp_path, texts, name="new.apk")), build=stored.build))
    assert (report.new, report.gone, report.changed) == ([], [], ["preset crt/one: textures"])


def test_the_same_pack_is_no_change_and_nothing_stored_says_what_accept_would_store(tmp_path):
    facts = read_pack(apk(tmp_path, CHAIN))
    assert compare_shaders(facts, facts).render().splitlines()[1:] == ["  No change."]
    assert compare_shaders(None, facts).render().splitlines() == [
        "retroarch shaders 1.22.2_GIT (build 1763607214) against no stored facts",
        "  No stored facts yet: 3 presets (0 unusable), 2 values files, 1 shader file, 2 parameters. Accept to store them.",
    ]


def test_a_name_that_uses_what_the_pack_no_longer_gives_is_broken(tmp_path):
    tinted = ONE.replace('"Saturation" 1.2', '"Saturation" 1.0')  # another pass file that declares sat, its default changed
    facts = read_pack(apk(tmp_path, {
        **SMALL, "crt/broken.slangp": 'shaders = 1\nshader0 = "gone.slang"\n',
        "crt/tint.slangp": 'shaders = 1\nshader0 = "shaders/tint.slang"\n', "crt/shaders/tint.slang": tinted,
    }))
    uses = [
        Use("shaders.crt", ("crt/one",), ("sat", "glow")), Use("shaders.lcd", ("handheld/lcd",)), Use("shaders.old", ("crt/broken",)),
        Use("shaders.two", ("crt/one", "crt/one"), ("sat", "warpY", "glow")), Use("shaders.mixed", ("crt/one", "crt/tint")),
        Use("shaders.half", ("crt/one", "handheld/lcd"), ("glow",)),
    ]
    report = compare_shaders(None, facts, uses)
    assert report.broken == [
        "shaders.crt: crt/one doesn't declare glow",
        "shaders.lcd: preset handheld/lcd is gone",
        "shaders.old: preset crt/broken is unusable: a pass names a file the pack doesn't hold: crt/gone.slang",
        "shaders.two: its presets don't declare glow",
        "shaders.mixed: crt/shaders/one.slang and crt/shaders/tint.slang declare `sat` differently (default 1.2 and 1.0), and RetroArch"
        " loads no chain in which two passes do",
        "shaders.half: preset handheld/lcd is gone",  # and nothing more is said of a look with a preset gone
    ]
    assert report.failed


PACK_FILE = "https://example.invalid/obtainium-emulation-pack-v9.0.0.json"
LATEST = json.dumps({"tag_name": "v9.0.0", "assets": [{"name": "obtainium-emulation-pack-v9.0.0.json", "browser_download_url": PACK_FILE}]})
ENTRY = {
    "id": "487343354", "name": "RetroArch (AArch64)", "url": "https://github.com/o/r", "overrideSource": "GitHub",
    "additionalSettings": json.dumps({"fallbackToOlderReleases": True, "sortMethodChoice": "date"}),
}
RELEASES = json.dumps([{
    "tag_name": "v1", "name": "v1", "published_at": "2026-01-01T00:00:00Z", "prerelease": False, "draft": False,
    "assets": [{"name": "RetroArch_aarch64.apk", "browser_download_url": "https://example.invalid/stable/1.22.2/RetroArch_aarch64.apk"}],
}])
APK_URL = "https://example.invalid/stable/1.22.2/RetroArch_aarch64.apk"


def web(body, length=None):
    return FakeWeb({
        f"{PACK_API}/releases/latest": LATEST,
        PACK_FILE: json.dumps({"apps": [ENTRY]}),
        "https://api.github.com/repos/o/r/releases?per_page=100": RELEASES,
        APK_URL: Page(body, headers={"Content-Length": str(len(body) if length is None else length)}),
    })


def test_pack_apk_downloads_the_packs_apk_once(tmp_path):
    body = make_apk("com.retroarch.aarch64", 1763607214)
    net = web(body)
    first = pack_apk(Http(transport=net), tmp_path / "sources" / "apks", tmp_path / "cache" / "packs", "487343354")
    assert first.read_bytes() == body and first.parent == tmp_path / "sources" / "apks" and len(first.stem) == 64
    assert json.loads((first.parent / "index.json").read_text()) == {APK_URL: first.stem}
    second = pack_apk(Http(transport=net), tmp_path / "sources" / "apks", tmp_path / "cache" / "packs", "487343354")
    assert second == first and [url for url, _headers in net.requests].count(APK_URL) == 1
    assert not (first.parent / "download.part").exists()


def test_a_download_cut_short_is_refused(tmp_path):
    with pytest.raises(ScanError, match="download stopped after 9 of 20 bytes"):
        pack_apk(Http(transport=web(b"not whole", length=20)), tmp_path / "apks", tmp_path / "packs", "487343354")
    assert list((tmp_path / "apks").iterdir()) == []


def test_an_entry_the_pack_lacks_is_refused(tmp_path):
    with pytest.raises(ScanError, match="pack v9.0.0 has no entry 1"):
        pack_apk(Http(transport=web(b"")), tmp_path / "apks", tmp_path / "packs", "1")
