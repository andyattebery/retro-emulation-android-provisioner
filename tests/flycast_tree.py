"""A made-up source tree in the shape of Flycast's at v2.7: the lines its scanner reads, cut
down, with one option of each shape."""

from reap.scan.apps import flycast, flycastoptions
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

CFG_CPP = """\
bool open()
{
	const char* filename = "emu.cfg";
	std::string config_path_read = get_readonly_config_path(filename);
	cfgPath = get_writable_config_path(filename);
}
"""

INI_H = """\
template<>
inline void IniFile::set(const std::string& section, const std::string& entry, bool value, bool transient) {
	setRaw(section, entry, value ? "yes" : "no", transient);
}
template<>
inline void IniFile::set(const std::string& section, const std::string& entry, float value, bool transient)
{
	ss.precision(7);
}
"""

INI_CPP = """\
void IniFile::load(const std::string& data, bool cEscape)
{
	for (std::string line; std::getline(fss, line); cline++)
	{
			if (entry.empty()) {
				continue;
			}
			set(curSection, entry, value);
	}
}

void IniFile::save(std::string& data) const
{
	for (const auto& [sectionName, section] : sections)
	{
		for (const auto& [name, entry] : section.entries)
			ss << name << " = " << entry.value << std::endl;
	}
}
"""

OSLIB = """\
std::string getVmuPath(const std::string& port, bool save)
{
	if (!config::VMUPath.get().empty())
		return fullpath;
	std::string wpath = get_writable_data_path(vmuName);
}

std::string getArcadeFlashPath()
{
	if (!config::SavePath.get().empty())
		return config::SavePath.get() + "/" + settings.content.fileName;
	else
		return get_game_save_prefix();
}

std::string findFlash(const std::string& prefix, const std::string& names)
{
		for (const auto& path : config::BiosPath.get())
			return fullpath;
		std::string fullpath = get_readonly_data_path(name);
		for (const auto& path : config::ContentPath.get())
			return fullpath;
}

std::string findNaomiBios(const std::string& name)
{
	for (const auto& path : config::BiosPath.get())
		return fullpath;
	std::string fullpath = get_readonly_data_path(name);
	for (const auto& path : config::ContentPath.get())
		return fullpath;
}

std::string getSavestatePath(int index, bool writable)
{
	for (const auto& userPath : config::SavestatePath.get())
		return fullpath;
	return get_writable_data_path(state_file);
}
"""

STDCLASS = """\
void set_user_config_dir(const std::string& dir)
{
	user_config_dir = dir;
}

void set_user_data_dir(const std::string& dir)
{
	user_data_dir = dir;
}

std::string get_game_save_prefix()
{
	return get_writable_data_path(settings.content.fileName);
}
"""

STDCLASS_H = """\
void set_user_config_dir(const std::string& dir);
void set_user_data_dir(const std::string& dir);
"""

NVMEM = """\
static std::string getRomPrefix()
{
	switch (settings.platform.system)
	{
	case DC_PLATFORM_DREAMCAST:
		return "dc_";
	case DC_PLATFORM_NAOMI:
		return "naomi_";
	}
}

bool loadFiles()
{
	if (sys_rom->Load(getRomPrefix(), "%boot.bin;%bios.bin", "bootrom"))
		return true;
}
"""

EMULATOR_CPP = """\
	switch (platform)
	{
	case DC_PLATFORM_DREAMCAST:
		settings.platform.ram_size = config::RamMod32MB ? 32_MB : 16_MB;
		settings.platform.bios_size = 2_MB;
		settings.platform.flash_size = 128_KB;
		break;
	case DC_PLATFORM_NAOMI:
		settings.platform.bios_size = 2_MB;
		break;
	case DC_PLATFORM_ATOMISWAVE:
		settings.platform.bios_size = 128_KB;
		break;
	}
"""

NAOMI_ROMS = """\
const BIOS_t BIOS[] =
{
	{
		"hod2bios",
		{
			{ 1, "epr-21329.ic27", 0x000000, 0x200000, 0xe2f4bba4 },
		}
	},
	{
		"naomi",
		{
			//ROM_SYSTEM_BIOS( 0, "bios0", "epr-21576h (Japan)" )
			{ 0, "epr-21576h.ic27", 0x000000, 0x200000, 0xd4895685 },
		}
	},
	{
		"naomigd",
		{
			{ 0, "epr-21576h.ic27", 0x000000, 0x200000, 0xd4895685 },
		},
	},
	{
		"naomi-jp-d",	// for marstv
		{
			{ 0, "epr-21576d.ic27", 0x000000, 0x200000, 0x3b2afa7b },
		},
		"naomi",
	},
	{
		nullptr
	}
};

const Game Games[] =
{
    // The House of the Dead 2
    {
        "hotd2",
        nullptr,
        "House of the Dead 2 (USA)",
        0x0a800000,
        0xffffffff,
        "hod2bios",
        M2,
        ROT0,
        {
            { "epr-21585.ic22", 0x0000000, 0x0200000, 0xb23d1a0c },
        }
    },
    // Mars TV
    {
        "marstv",
        nullptr,
        "Mars TV (Japan)",
        0x08000000,
        0x280b8ef5,
        "naomi-jp-d",
        M2,
        ROT0,
        {
            { "epr-22993.ic22", 0x0000000, 0x0400000, 0x0a0a0a0a },
        }
    },
};
"""

NAOMI_CART = """\
	std::string path = hostfs::findNaomiBios(arch_name + ".zip");
	if (path.empty())
		path = hostfs::findNaomiBios(arch_name + ".7z");
	const char *bios = "naomi";
"""

SETTINGS_UI = """\
static void managePathListCallback(const std::string& selection)
{
        g_currentPathList->push_back(selection);
}

static void managePathList(const char* label, const char *popupName, std::vector<std::string>& paths, const char* helpText)
{
		bool supported = hostfs::addStorage(true, false, T(popupName), [](bool cancelled, std::string selection) {
}

static void addContentPathCallback(const std::string& path)
{
		contentPath.push_back(path);
}

void addContentPath(bool start)
{
    	bool supported = hostfs::addStorage(true, false, title, [](bool cancelled, std::string selection) {
}

void gui_settings_general()
{
    managePathList(T("BIOS Folders"), T("Select a BIOS folder"), config::BiosPath.get(),
    		T("Folders containing BIOS files (e.g. dc_boot.bin or dc_bios.bin) and arcade BIOS"));
#if !defined(__ANDROID__)
    manageSinglePath(T("VMU Folder"), T("Select the VMU folder"), config::VMUPath,
    		T("Folder where VMU (.bin) saves are stored"));
    manageSinglePath(T("Game Save Folder"), T("Select the game save folder"), config::SavePath,
    		T("Folder for game save data (e.g. arcade NVRAM)"));
    managePathList(T("Controller Mapping Folders"), T("Select a controller mapping folder"), config::MappingsPath.get(),
#endif
}
"""

GUI = """\
static bool systemdir_selected_callback(bool cancelled, std::string selection)
{
	set_user_config_dir(selection);
	set_user_data_dir(data_path);
}

void gui_display_ui()
{
	case GuiState::Onboarding:
		gui_display_onboarding();
}

void gui_open_onboarding() {
	gui_setState(GuiState::Onboarding);
}
"""

GUI_H = """\
void gui_open_onboarding();
"""

NULLDC = """\
		if (!config::open())
		{
			gui_open_onboarding();
		}
"""

GAMEPAD = """\
std::string GamepadDevice::make_mapping_filename(bool instance, int system, bool perGame /* = false */)
{
	std::string mapping_file = api_name() + "_" + name();
	if (instance)
		mapping_file += "-" + _unique_id;
	if (perGame && !settings.content.gameId.empty())
		mapping_file += "_" + settings.content.gameId;
	if (system != DC_PLATFORM_DREAMCAST)
		mapping_file += "_arcade";
"""  + "".join(f"\tstd::replace(mapping_file.begin(), mapping_file.end(), '{char}', '-');\n" for char in ("/", "\\\\", ":", "?", "*", "|", '"', "<", ">")) + """\
	mapping_file += ".cfg";

	return mapping_file;
}
"""

MAPPING_H = """\
	static constexpr const int CURRENT_FILE_VERSION = 4;
	int version = CURRENT_FILE_VERSION;
"""

MAPPING_CPP = """\
static struct
{
	DreamcastKey id;
	std::string section;
	std::string option;
}
button_list[] =
{
	{ DC_BTN_A, "dreamcast", "btn_a" },
	{ EMU_BTN_MENU, "emulator", "btn_menu" },
	{ DC_AXIS_LT, "compat", "btn_trigger_left" },
};

static struct
{
	DreamcastKey id;
	std::string section_inverted;
}
axis_list[] =
{
	// v3
	{ DC_AXIS2_LEFT, "", "axis2_left", "", "" },
	{ DC_AXIS_LT, "dreamcast", "axis_trigger_left",  "compat", "axis_trigger_left_inverted" },

	// legacy (v2)
	{ DC_AXIS2_LEFT, "dreamcast", "axis_right_x", "compat", "axis_right_x_inverted" },
	{ DC_BTN_A, "compat", "axis_btn_a", "compat", "axis_btn_a_inverted" },
};

const char* InputMapping::InputDef::get_suffix() const
{
		return "+";
		return "-";
}

std::string InputMapping::InputDef::to_str() const
{
	return std::to_string(code) + std::string(get_suffix());
}

void InputMapping::load(hostfs::File* fp)
{
	int bindIndex = 0;
		std::string s = mf.get("digital", "bind" + std::to_string(bindIndex++), "");
		if (key[key.size() - 1] >= '1' && key[key.size() - 1] <= '3')
		std::string s = mf.get("analog", "bind" + std::to_string(bindIndex++), "");
		bool positive = s[colon - 1] == '+';
	if (version >= 4)
			std::string s = mf.get("combo", "bind" + std::to_string(bindIndex++), "");
			for (const std::string& inputStr : strSplit(codeStr, ','))
			set_button(port, id, ButtonCombo{inputs, sequential});
}

bool InputMapping::set_button(u32 port, DreamcastKey id, const InputMapping::ButtonCombo& combo)
{
		if (combo.intersects(iter->first))
}

std::shared_ptr<InputMapping> InputMapping::LoadMapping(const std::string& name)
{
		path = get_readonly_config_path(std::string("mappings/") + name);
}

bool InputMapping::save(const std::string& name)
{
		path = get_writable_config_path(std::string("mappings/") + name);
	int bindIndex = 0;
				option = keyName + std::to_string(port);
			mf.set("digital", "bind" + std::to_string(bindIndex), pair.first.inputs.begin()->to_str() + ":" + option);
			mf.set("analog", "bind" + std::to_string(bindIndex),
				std::to_string(pair.first.first) + (pair.first.second ? "+" : "-") + ":" + option);
					codes += ",";
				codes += inputDef.to_str();
				"combo",
				codes + ":" + option + ":" + std::to_string(pair.first.sequential ? 1 : 0));
}
"""

CONFIG_JAVA = """\
package com.flycast.emulator.config;

public class Config {
	public static final String pref_home = "home_directory";
}
"""

ACTIVITY = """\
import android.content.SharedPreferences;

public abstract class BaseGLActivity extends Activity {
    protected SharedPreferences prefs;

    protected void onCreate(@Nullable Bundle savedInstanceState) {
        prefs = PreferenceManager.getDefaultSharedPreferences(this);
        String homeDir = prefs.getString(Config.pref_home, "");
        if (homeDir.isEmpty()) {
            homeDir = getDefaultHomeDir();
            prefs.edit().putString(Config.pref_home, homeDir).apply();
        }
        dlgAlert.setMessage(getResources().getString(R.string.init_failed_message) + message);
    }

    private String getDefaultHomeDir() {
        File dir = getExternalFilesDir(null);
        if (dir == null)
            dir = getFilesDir();
        return dir.getAbsolutePath();
    }
}

    public boolean onGenericMotionEvent(MotionEvent event) {
                if (range.getAxis() == MotionEvent.AXIS_HAT_X) {
                        rc |= deviceManager.buttonEvent(event.getDeviceId(), KeyEvent.KEYCODE_DPAD_LEFT, true);
                        rc |= deviceManager.buttonEvent(event.getDeviceId(), KeyEvent.KEYCODE_DPAD_RIGHT, true);
                }
                else if (range.getAxis() == MotionEvent.AXIS_HAT_Y) {
                        rc |= deviceManager.buttonEvent(event.getDeviceId(), KeyEvent.KEYCODE_DPAD_UP, true);
                        rc |= deviceManager.buttonEvent(event.getDeviceId(), KeyEvent.KEYCODE_DPAD_DOWN, true);
                }
    }
"""

APPLICATION = """\
import android.content.SharedPreferences;

public class Emulator extends Application {
    public void SaveAndroidSettings(String homeDirectory)
    {
        SharedPreferences prefs = PreferenceManager.getDefaultSharedPreferences(this);
        prefs.edit()
                .putString(Config.pref_home, homeDirectory).apply();
    }
}
"""

STORAGE = """\
    public void onAddStorageResult(Intent data)
    {
                activity.getContentResolver().takePersistableUriPermission(uri, storageIntentPerms);
            addStorageCallback(uri.toString());
    }

    public boolean addStorage(boolean isDirectory, boolean writeAccess, String description, String mimeType)
    {
        Intent intent = new Intent(isDirectory ? Intent.ACTION_OPEN_DOCUMENT_TREE : Intent.ACTION_OPEN_DOCUMENT);
    }
"""

ANDROID_CPP = """\
		set_user_config_dir(path);
		add_system_data_dir(path);
		std::string data_path = path + "data/";
		set_user_data_dir(data_path);
		if (!make_directory(data_path))
			set_user_data_dir(path);

	if (get_readonly_config_path("emu.cfg") == "emu.cfg") {
		set_user_config_dir(filesPath);
	}
"""

ANDROID_PAD = """\
		: GamepadDevice(maple_port, "Android"), android_id(id),
	{
		_name = name;
		loadMapping();
		save_mapping();
	}
	if (Arcade)
	{
		set_button(DC_BTN_A, AKEYCODE_BUTTON_A);
		set_button(DC_BTN_C, AKEYCODE_BUTTON_X);
	}
	else
	{
		set_button(DC_BTN_A, AKEYCODE_BUTTON_A);
		set_button(DC_BTN_X, AKEYCODE_BUTTON_X);
	}
"""

GRADLE = """\
fun gitVersionName(): String {
    return providers.exec {
        commandLine("git", "describe", "--tags", "--always")
    }.standardOutput.asText.get().trim()
}

android {
    defaultConfig {
        applicationId = "com.flycast.emulator"
        minSdk = 21
        targetSdk = 35
        versionCode = 8
        versionName = gitVersionName()
    }
}
"""

SETTINGS_GRADLE = """\
rootProject.name = "Flycast"
include(":flycast")
"""

RECEIVER = """\
import android.content.SharedPreferences;
"""

VIDEO_UI = """        	vres[i] = scalings[i] * 480;
        	if (!config::Widescreen)
        		resLabels[i] = std::to_string((int)(scalings[i] * 640)) + "x" + std::to_string((int)(scalings[i] * 480));
        	else
        		resLabels[i] = std::to_string((int)(scalings[i] * 480 * 16 / 9)) + "x" + std::to_string((int)(scalings[i] * 480));
"""

TRANSFORM = """\
void getScaledFramebufferSize(const rend_context& rendCtx, int& width, int& height)
{
	getPvrFramebufferSize(rendCtx, width, height);
	if (!rendCtx.isRTT)
	{
		// Render to screen
		if (!config::EmulateFramebuffer)
		{
			float upscaling = config::RenderResolution / 480.f;
			float w = width * upscaling;
			float h = height * upscaling;
			width = std::round(w);
			height = std::round(h);
		}
	}
	else
	{
		// Render to texture
		if (!config::EmulateFramebuffer)
		{
			float upscaling = config::RenderResolution / 480.f;
			float w = width * upscaling;
			float h = height * upscaling;
			width = std::round(w);
			height = std::round(h);
		}
	}
}

float getOutputFramebufferAspectRatio()
{
	float aspectRatio;
	if (config::Rotate90)
	{
		aspectRatio = 3.f / 4.f;
	}
	else
	{
		if (config::Widescreen && !config::EmulateFramebuffer)
		{
			aspectRatio = 16.f / 9.f;
		}
		else
		{
			aspectRatio = 4.f / 3.f;
		}
	}
	return aspectRatio * config::ScreenStretching / 100.f;
}
"""

FILES = {
    flycastoptions.OPTION_CPP: OPTION_CPP,
    flycastoptions.OPTION_H: OPTION_H,
    flycastoptions.TYPES_H: TYPES_H,
    flycastoptions.MAPLE_H: MAPLE_H,
    flycastoptions.GDB_H: GDB_H,
    flycast.CFG_CPP: CFG_CPP,
    flycast.INI_H: INI_H,
    flycast.INI_CPP: INI_CPP,
    flycast.OSLIB: OSLIB,
    flycast.STDCLASS: STDCLASS,
    flycast.STDCLASS_H: STDCLASS_H,
    flycast.NVMEM: NVMEM,
    flycast.EMULATOR_CPP: EMULATOR_CPP,
    flycast.NAOMI_ROMS: NAOMI_ROMS,
    flycast.NAOMI_CART: NAOMI_CART,
    flycast.SETTINGS_UI: SETTINGS_UI,
    flycast.VIDEO_UI: VIDEO_UI,
    flycast.TRANSFORM: TRANSFORM,
    flycast.GUI: GUI,
    flycast.GUI_H: GUI_H,
    flycast.NULLDC: NULLDC,
    flycast.GAMEPAD: GAMEPAD,
    flycast.MAPPING_CPP: MAPPING_CPP,
    flycast.MAPPING_H: MAPPING_H,
    flycast.CONFIG_JAVA: CONFIG_JAVA,
    flycast.ACTIVITY: ACTIVITY,
    flycast.APPLICATION: APPLICATION,
    flycast.STORAGE: STORAGE,
    flycast.ANDROID_CPP: ANDROID_CPP,
    flycast.ANDROID_PAD: ANDROID_PAD,
    flycast.GRADLE: GRADLE,
    flycast.LAYOUT.settings: SETTINGS_GRADLE,
    flycast.JAVA + "RetroAchievementsHostOverrideReceiver.java": RECEIVER,
    flycast.STUDIO + "flycast/src/debug/res/values/strings.xml": "<resources/>",
    flycast.STUDIO + "flycast/src/androidTest/java/com/flycast/emulator/AndroidStorageTest.java": "import android.content.SharedPreferences;\n",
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
