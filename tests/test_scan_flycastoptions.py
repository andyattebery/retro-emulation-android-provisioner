import pytest

from reap.errors import ScanError
from reap.scan.apps.flycastoptions import GDB_H, MAPLE_H, OPTION_CPP, OPTION_H, TYPES_H, Option, read_options
from tests.flycast_tree import FILES, edit, line_of, tree


def options(read=None):
    return read_options(read or tree())


def test_an_option_is_its_section_name_type_and_default():
    got = options()
    assert got["DynarecEnabled"] == Option("config", "Dynarec.Enabled", "bool", "yes", None, line_of(OPTION_CPP, '"Dynarec.Enabled"'))
    assert got["DNS"] == Option("network", "DNS", "std::string", "dns.flyca.st", None, line_of(OPTION_CPP, '"DNS"'))
    assert got["ContentPath"] == Option("config", "Dreamcast.ContentPath", "std::vector<std::string>", "", None, line_of(OPTION_CPP, '"Dreamcast.ContentPath"'))
    assert len(got) == 30


@pytest.mark.parametrize(
    ("name", "default"),
    [
        ("AutoLoadState", "no"),  # none given: the type's zero
        ("SavestateSlot", "0"),
        ("UILanguage", ""),
        ("AutoLatency", "yes"),  # #ifdef __ANDROID__, over six lines
        ("AudioBufferSize", "2822"),  # HOST_CPU isn't CPU_ARM
        ("PixelBufferSize", "536870912"),  # 512_MB
        ("GDBPort", "3263"),  # a constant of another file
        ("ExtraDepthScale", "1"),
        ("ProfilerFrameWarningTime", "0.01818182"),  # 1/55 in the 7 digits Flycast writes
        ("LocalPort", None),  # a function gives it
        ("AudioVolume", "100"),  # an option class
        ("RendererType", "0"),
        ("MapleExpansionDevices[2]", "10"),  # MDT_None
    ],
)
def test_defaults_are_what_emu_cfg_would_hold(name, default):
    assert options()[name].default == default


def test_only_what_an_android_build_compiles_is_read():
    assert not {"VideoRouting", "UseRawInput"} & set(options())
    assert "UseSafFilePicker" in options()


def test_an_array_is_one_option_for_each_element():
    got = options()
    assert [got[f"CrosshairColor[{i}]"].name for i in range(2)] == ["rend.CrossHairColor1", "rend.CrossHairColor2"]
    assert [got[f"MapleExpansionDevices[{i}]"].name for i in range(4)] == ["device1.1", "device1.2", "device2.1", "device2.2"]


def test_an_option_is_reported_at_its_own_line():  # past #ifs, comments and blank lines, and inside an array
    for option in options().values():
        path, _colon, number = option.at.rpartition(":")
        assert f'"{option.name}"' in FILES[path].splitlines()[int(number) - 1], option
    assert options()["AudioBufferSize"].at == line_of(OPTION_CPP, "2822")


def test_enums_have_the_values_android_has():
    got = options()
    assert got["RendererType"].values == (("0", "OpenGL"), ("3", "OpenGL_OIT"), ("4", "Vulkan"))  # no Direct3D
    assert got["MapleExpansionDevices[0]"].values == (("0", "MDT_SegaController"), ("1", "MDT_SegaVMU"), ("10", "MDT_None"), ("11", "MDT_RFIDReaderWriter"))


def test_an_enumerator_without_a_number_counts_on():
    got = options(edit(MAPLE_H, "MDT_RFIDReaderWriter = 11,", "MDT_RFIDReaderWriter,\n\tMDT_Maracas,"))
    assert got["MapleExpansionDevices[0]"].values[-2:] == (("11", "MDT_RFIDReaderWriter"), ("12", "MDT_Maracas"))


@pytest.mark.parametrize(
    ("path", "old", "new", "message"),
    [
        (OPTION_CPP, "#ifdef _WIN32", "#ifdef __HAIKU__", r"option\.cpp:55: #if names __HAIKU__, which this scanner doesn't know"),
        (OPTION_CPP, "HOST_CPU == CPU_ARM", "HOST_CPU == CPU_RISCV", r"option\.cpp:12: #if names CPU_RISCV"),
        (OPTION_CPP, 'Option<bool> AutoLoadState(', 'Option<double> AutoLoadState(', r"option\.cpp:9: an option of type double, which this scanner doesn't know"),
        (OPTION_CPP, '"Dynarec.Enabled", true', '"Dynarec.Enabled", kDefault', r"option\.cpp:7: can't read the default kDefault"),
        (OPTION_CPP, '"device1.1", MDT_SegaVMU', '"device1.1", MDT_Gone', r"option\.cpp:49: MDT_Gone isn't a MapleDeviceType"),
        (OPTION_CPP, 'DynarecEnabled("Dynarec.Enabled", true)', 'DynarecEnabled(kName, true)', r"option\.cpp:7: can't read this option's arguments"),
        (OPTION_CPP, 'DynarecEnabled("Dynarec.Enabled", true)', 'DynarecEnabled("Dynarec.Enabled", true, "config", 1)', r"option\.cpp:7: can't read this option's arguments"),
        (OPTION_CPP, "Option<int, false> SavestateSlot", "Option<int, PER_GAME> SavestateSlot", r"option\.cpp:10: an Option's second argument is PER_GAME, not false"),
        (OPTION_CPP, "AudioVolumeOption AudioVolume;", "LoudnessOption AudioVolume;", r"option\.cpp:25: LoudnessOption isn't an option class of core/cfg/option\.h"),
        (OPTION_CPP, "AudioVolumeOption AudioVolume;", "static int counter = 0;\nAudioVolumeOption AudioVolume;", r"option\.cpp:25: can't read this statement: static int counter = 0"),
        (OPTION_CPP, '\tOption<int>("rend.CrossHairColor2"),', "\tmakeColor(2),", r"option\.cpp:27: can't read the options of CrosshairColor"),
        (OPTION_CPP, 'OptionString DNS("DNS", "dns.flyca.st", "network");\n', "", r"declares and core/cfg/option\.cpp defines different options: DNS"),
        (OPTION_CPP, "} // namespace config\n", "} // namespace config\nint after;\n", r"option\.cpp: the options are no longer all in namespace config"),
        (OPTION_H, "using OptionString = Option<std::string>;", "using OptionString = Option<std::string, false>;", r"option\.h: the string option no longer has"),
        (TYPES_H, 'operator""_MB', 'operator""_MiB', r"types\.h: the size suffix no longer has"),
        (GDB_H, "DEFAULT_PORT = 3263;", "DEFAULT_PORT = kPort;", r"gdb_server\.h: no DEFAULT_PORT"),
        (OPTION_H, 'section = "config")', 'section = kDefaultSection)', r"option\.h: the Option constructor no longer reads"),
        (OPTION_H, 'AudioVolumeOption() : Option<int>("aica.Volume", 100) {};', "AudioVolumeOption();", r"option\.h: AudioVolumeOption no longer names its key"),
        (OPTION_H, "saveInt(section, name, (int)value);", "saveStr(section, name, toString(value));", r"option\.h: how an enum is written no longer has"),
        (OPTION_CPP, "} // namespace config", '#include "option_net.inc"\n} // namespace config', r'option\.cpp:61: #include "option_net\.inc" is among the options'),
        (TYPES_H, "\tDirectX11 = 2,", "\tDirectX11 = 2,\n\tMetal = 7,", r"types\.h: RenderType has Metal, and the scanner doesn't say whether Android builds it"),
        (MAPLE_H, "MDT_None             = 10,", "MDT_None             = kNone,", r"maple_cfg\.h:7: can't read this line of enum MapleDeviceType"),
    ],
)
def test_a_shape_the_reader_doesnt_know_is_a_scanner_problem(path, old, new, message):
    with pytest.raises(ScanError, match=message):
        options(edit(path, old, new))
