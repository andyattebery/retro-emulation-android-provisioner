"""A made-up source tree in the shape of Flycast's at v2.7: the lines its scanner reads, cut
down, with one option of each shape."""

from reap.scan.apps import flycastoptions
from reap.scan.tree import DictTree

OPTION_CPP = """\
#include "option.h"

namespace config {

// Dynarec

Option<bool> DynarecEnabled("Dynarec.Enabled", true);
Option<int> Cable("Dreamcast.Cable", 3);			// TV Composite; not VGA
Option<bool> AutoLoadState("Dreamcast.AutoLoadState");
Option<int, false> SavestateSlot("Dreamcast.SavestateSlot");
OptionString UILanguage("UILanguage", "");
#if HOST_CPU == CPU_ARM
Option<int> AudioBufferSize("aica.BufferSize", 5644);	// 128 ms
#else
Option<int> AudioBufferSize("aica.BufferSize", 2822);	// 64 ms
#endif
Option<bool> AutoLatency("aica.AutoLatency",
#ifdef __ANDROID__
		true
#else
		false
#endif
		);
OptionString AudioBackend("backend", "auto", "audio");
AudioVolumeOption AudioVolume;
RendererOption RendererType;
std::array<Option<int>, 2> CrosshairColor {
	Option<int>("rend.CrossHairColor1"),
	Option<int>("rend.CrossHairColor2"),
};
Option<int64_t> PixelBufferSize("rend.PixelBufferSize", 512_MB);
Option<float> ExtraDepthScale("rend.ExtraDepthScale", 1.f);
#ifdef VIDEO_ROUTING
Option<bool, false> VideoRouting("rend.VideoRouting", false);
#endif
Option<int> GDBPort("Debug.GDBPort", debugger::DEFAULT_PORT);
Option<std::vector<std::string>, false> ContentPath("Dreamcast.ContentPath");
Option<std::string, false> VMUPath("Dreamcast.VMUPath");
Option<std::vector<std::string>, false> SavestatePath("Dreamcast.SavestatePath");
Option<std::string, false> SavePath("Dreamcast.SavePath");
#if defined(__ANDROID__) && !defined(LIBRETRO)
Option<bool, false> UseSafFilePicker("UseSafFilePicker", true);
#endif
Option<float> ProfilerFrameWarningTime("Profiler.FrameWarningTime", 1.0f / 55.0f);
OptionString DNS("DNS", "dns.flyca.st", "network");
Option<int> LocalPort("LocalPort", defaultNaomiServerPort(), "network");
OptionString ISPUsername("ISPUsername", "flycast1", "network");
std::array<std::array<Option<MapleDeviceType>, 2>, 2> MapleExpansionDevices {{
	{{Option<MapleDeviceType>("device1.1", MDT_SegaVMU, "input"),
	Option<MapleDeviceType>("device1.2", MDT_SegaVMU, "input")}},

	{{Option<MapleDeviceType>("device2.1", MDT_None, "input"),
	Option<MapleDeviceType>("device2.2", MDT_None, "input")}},
}};
#ifdef _WIN32
Option<bool, false> UseRawInput("RawInput", false, "input");
#endif
OptionString AchievementsUserName("UserName", "", "achievements");
OptionString AchievementsToken("Token", "", "achievements");

} // namespace config
"""

OPTION_H = """\
#pragma once
#include <string>

namespace config {

#ifdef LIBRETRO
#include "option_lr.h"
#else

template<typename T, bool PerGameOption = true>
class Option : public BaseOption {
public:
	Option(const std::string& name, T defaultValue = T(), const std::string& section = "config")
		: section(section), name(name), value(defaultValue) {
	}

	doSave(const std::string& section, const std::string& name) const
	{
		saveInt(section, name, (int)value);
	}
};
#endif

using OptionString = Option<std::string>;

extern Option<bool> DynarecEnabled;
extern Option<int> Cable;		// 0 -> VGA, 3 -> TV Composite
extern Option<bool> AutoLoadState;
extern Option<int, false> SavestateSlot;
extern OptionString UILanguage;
extern Option<int> AudioBufferSize;	//In samples ,*4 for bytes
extern Option<bool> AutoLatency;
extern OptionString AudioBackend;

class AudioVolumeOption : public Option<int> {
public:
	AudioVolumeOption() : Option<int>("aica.Volume", 100) {};
	float logarithmic_volume_scale = 1.0;
};
extern AudioVolumeOption AudioVolume;

class RendererOption : public Option<RenderType> {
public:
#ifdef LIBRETRO
	RendererOption() : Option<RenderType>("",
#else
	RendererOption() : Option<RenderType>("pvr.rend",
#endif
#if defined(USE_DX11)
			RenderType::DirectX11
#elif defined(USE_DX9)
			RenderType::DirectX9
#elif !defined(USE_OPENGL)
			RenderType::Vulkan
#else
			RenderType::OpenGL
#endif
		) {}
};
extern RendererOption RendererType;
extern std::array<Option<int>, 2> CrosshairColor;
extern Option<int64_t> PixelBufferSize;
extern Option<float> ExtraDepthScale;
#ifdef VIDEO_ROUTING
extern Option<bool, false> VideoRouting;
#endif
extern Option<int> GDBPort;
extern Option<std::vector<std::string>, false> ContentPath;
extern Option<std::string, false> VMUPath;
extern Option<std::vector<std::string>, false> SavestatePath;
extern Option<std::string, false> SavePath;
#if defined(__ANDROID__) && !defined(LIBRETRO)
extern Option<bool, false> UseSafFilePicker;
#endif
extern Option<float> ProfilerFrameWarningTime;
extern OptionString DNS;
extern Option<int> LocalPort;
extern OptionString ISPUsername;
extern std::array<std::array<Option<MapleDeviceType>, 2>, 2> MapleExpansionDevices;
#ifdef _WIN32
extern Option<bool, false> UseRawInput;
#else
constexpr bool UseRawInput = false;
#endif
extern OptionString AchievementsUserName;
extern OptionString AchievementsToken;

} // namespace config
"""

TYPES_H = """\
enum class RenderType {
	OpenGL = 0,
	OpenGL_OIT = 3,
	Vulkan = 4,
	DirectX9 = 1,
	DirectX11 = 2,
};

constexpr size_t operator""_MB(unsigned long long  x)
{
	return x * 1024 * 1024;
}
"""

MAPLE_H = """\
#pragma once

enum MapleDeviceType
{
	MDT_SegaController   =  0,
	MDT_SegaVMU          =  1,
	MDT_None             = 10,
	MDT_RFIDReaderWriter = 11,

	MDT_Count
};
"""

GDB_H = """\
namespace debugger {
	static const int DEFAULT_PORT = 3263;
}
"""

FILES = {
    flycastoptions.OPTION_CPP: OPTION_CPP,
    flycastoptions.OPTION_H: OPTION_H,
    flycastoptions.TYPES_H: TYPES_H,
    flycastoptions.MAPLE_H: MAPLE_H,
    flycastoptions.GDB_H: GDB_H,
}


def tree(release="v2.7", **changes):
    """A `DictTree` over the made-up tree at a release, with named files replaced (`tree(**{path: text})`); a file set
    to None is missing."""
    return DictTree({path: text for path, text in {**FILES, **changes}.items() if text is not None}, release)


def edit(path, old, new):
    """The tree with one file's `old` text replaced by `new`; `old` must be there."""
    assert old in FILES[path], old
    return tree(**{path: FILES[path].replace(old, new)})


def line_of(path, text):
    """`path:line` of the one line of the made-up file that holds `text`."""
    (number,) = [number for number, line in enumerate(FILES[path].splitlines(), 1) if text in line]
    return f"{path}:{number}"
