import re

import pytest

from reap.appdata import Alternative, Build, Input, Key, ListRule, Mover, Native, Place, key_item, place_item
from reap.errors import ScanError
from reap.scan.apps import SCANNERS, ppsspp
from reap.scan.tree import DictTree

INI = ppsspp.INI
CONTROLS = ppsspp.CONTROLS

CONFIG_CPP = """\
#include "Core/Config.h"

#ifdef _DEBUG
static const std::string_view logSectionName = "LogDebug";
#else
static const std::string_view logSectionName = "Log";
#endif

template <typename T, std::string (*FTo)(T), T (*FFrom)(std::string_view)>
struct ConfigTranslator {
	static std::string To(int v) {
		return StringFromInt(v) + " (" + FTo(T(v)) + ")";
	}
};

typedef ConfigTranslator<GPUBackend, GPUBackendToString, GPUBackendFromString> GPUBackendTranslator;

static int DefaultScreenRotation() {
#if PPSSPP_PLATFORM(ANDROID)
	return ROTATION_LOCKED_HORIZONTAL;
#else
	return ROTATION_AUTO;
#endif
}

#define SETTING(a, x) &a, &a.x
#define SETTING_IDX(a, x, i) &a, &a.x[i]

// All relative to g_Config.
static const ConfigSetting generalSettings[] = {
	ConfigSetting("FirstRun", SETTING(g_Config, bFirstRun), true, CfgFlag::DEFAULT),
	ConfigSetting("RunCount", SETTING(g_Config, iRunCount), 0, CfgFlag::DEFAULT),
	ConfigSetting("AutoRun", SETTING(g_Config, bAutoRun), true, CfgFlag::DEFAULT),
	ConfigSetting("CurrentDirectory", SETTING(g_Config, currentDirectory), "", CfgFlag::DEFAULT),
	ConfigSetting("ShowImDebugger", SETTING(g_Config, bShowImDebugger), false, CfgFlag::DONT_SAVE),
	ConfigSetting("Language", SETTING(g_Config, sLanguageIni), &DefaultLangRegion, CfgFlag::DEFAULT),
	ConfigSetting("EnableCheats", SETTING(g_Config, bEnableCheats), false, CfgFlag::PER_GAME | CfgFlag::REPORT),
	ConfigSetting("CwCheatScrollPosition", SETTING(g_Config, fCwCheatScrollPosition), 0.0f, CfgFlag::PER_GAME),
	ConfigSetting("RemoteISOSubdir", SETTING(g_Config, sRemoteISOSubdir), "/", CfgFlag::DEFAULT),
	ConfigSetting("RemoteISOShareType", SETTING(g_Config, iRemoteISOShareType), (int)RemoteISOShareType::RECENT, CfgFlag::DEFAULT),
#if PPSSPP_PLATFORM(ANDROID) || PPSSPP_PLATFORM(IOS)
	ConfigSetting("ScreenRotation", SETTING(g_Config, iScreenRotation), &DefaultScreenRotation, CfgFlag::DEFAULT),
#endif
	// ConfigSetting("SettingsCurrentTab", SETTING(g_Config, iSettingsCurrentTab), 0, CfgFlag::DEFAULT),
#if defined(USING_WIN_UI)
	ConfigSetting("TopMost", SETTING(g_Config, bTopMost), false, CfgFlag::DEFAULT),
#endif
#if !defined(MOBILE_DEVICE)
	ConfigSetting("WindowX", SETTING(g_Config, iWindowX), -1, CfgFlag::DEFAULT), // -1 tells us to center the window.
#endif
	ConfigSetting("AchievementsToken", SETTING(g_Config, sAchievementsToken), "", CfgFlag::DONT_SAVE),
	ConfigSetting("AchievementsUserName", SETTING(g_Config, sAchievementsUserName), "", CfgFlag::DEFAULT),
	ConfigSetting("AchievementsProgressPos", SETTING(g_Config, iAchievementsProgressPos), (int)ScreenEdgePosition::TOP_LEFT, CfgFlag::PER_GAME | CfgFlag::DEFAULT),
};

static const ConfigSetting cpuSettings[] = {
	ConfigSetting("IOTimingMethod", SETTING(g_Config, iIOTimingMethod), IOTIMING_FAST, CfgFlag::PER_GAME | CfgFlag::REPORT),
	ConfigSetting("JitDisableFlags", SETTING(g_Config, uJitDisableFlags), (uint32_t)0, CfgFlag::PER_GAME),
};

bool DisplayLayoutConfig::ResetToDefault(std::string_view blockName) {
	static const DisplayLayoutConfig defaultLayout = DisplayLayoutConfig();
	*this = defaultLayout;
	if (endsWith(blockName, ".Portrait")) {
		// TODO: On mobile, where the aspect is fixed, we should use the screen size to compute this properly,
		fDisplayOffsetY = 0.25f;
		bImmersiveMode = false;
	}
	return true;
}

static const ConfigSetting displayLayoutSettings[] = {
	ConfigSetting("BufferFiltering", SETTING(g_Config.displayLayoutLandscape, iDisplayFilter), CfgFlag::PER_GAME),
	ConfigSetting("DisplayOffsetX", SETTING(g_Config.displayLayoutLandscape, fDisplayOffsetX), CfgFlag::PER_GAME),
	ConfigSetting("DisplayOffsetY", SETTING(g_Config.displayLayoutLandscape, fDisplayOffsetY), CfgFlag::PER_GAME),
};

static const ConfigSetting gestureControlSettings[] = {
	ConfigSetting("SwipeSmoothing", SETTING(g_Config.gestureControls[0], fSwipeSmoothing), 0.3f, CfgFlag::PER_GAME),
};

static const ConfigSetting graphicsSettings[] = {
	ConfigSetting("GraphicsBackend", SETTING(g_Config, iGPUBackend), &DefaultGPUBackend, &GPUBackendTranslator::To, &GPUBackendTranslator::From, CfgFlag::DEFAULT | CfgFlag::REPORT),
#if PPSSPP_PLATFORM(ANDROID) && PPSSPP_ARCH(ARM64)
	ConfigSetting("CustomDriver", SETTING(g_Config, sCustomDriver), "", CfgFlag::DEFAULT),
#endif
#ifdef _WIN32
	ConfigSetting("D3D11Device", SETTING(g_Config, sD3D11Device), "", CfgFlag::DEFAULT),
#endif
	ConfigSetting("AutoFrameSkip", SETTING(g_Config, bAutoFrameSkip), IsVREnabled(), CfgFlag::PER_GAME | CfgFlag::REPORT),
	ConfigSetting("DisplayRefreshRate", SETTING(g_Config, iDisplayRefreshRate), g_Config.iDisplayRefreshRate, CfgFlag::DEFAULT),
	ConfigSetting("HighQualityDepth", SETTING(g_Config, bHighQualityDepth), true, CfgFlag::PER_GAME | CfgFlag::REPORT),
};

static const float defaultControlScale = 1.15f;
static const ConfigTouchPos defaultTouchPosShow = { -1.0f, -1.0f, defaultControlScale, true };
static const ConfigTouchPos defaultTouchPosHide = { -1.0f, -1.0f, defaultControlScale, false };

static const ConfigSetting touchControlSettings[] = {
	ConfigSetting("ActionButtonCenterX", "ActionButtonCenterY", "ActionButtonScale", nullptr, SETTING(g_Config.touchControlsLandscape, touchActionButtonCenter), defaultTouchPosShow, CfgFlag::PER_GAME),
	ConfigSetting("DPadX", "DPadY", "DPadScale", "ShowTouchDpad", SETTING(g_Config.touchControlsLandscape, touchDpad), defaultTouchPosShow, CfgFlag::PER_GAME),
	ConfigSetting("fcombo0X", "fcombo0Y", "comboKeyScale0", "ShowComboKey0", SETTING_IDX(g_Config.touchControlsLandscape, touchCustom, 0), defaultTouchPosHide, CfgFlag::PER_GAME),
	ConfigSetting("LeftStickHeadScale", SETTING(g_Config.touchControlsLandscape, fLeftStickHeadScale), CfgFlag::PER_GAME),
};

static const ConfigSetting controlSettings[] = {
	ConfigSetting("Custom0Mapping", "Custom0Image", "Custom0Shape", "Custom0Toggle", "Custom0Repeat", SETTING_IDX(g_Config, CustomButton, 0), {0, 1, 0, false, true}, CfgFlag::PER_GAME),
	ConfigSetting("AllowMappingCombos", SETTING(g_Config, bAllowMappingCombos), false, CfgFlag::DEFAULT),
};

static const std::vector<std::string_view> emptyList;

static const ConfigSetting networkSettings[] = {
	ConfigSetting("InfrastructureUsername", SETTING(g_Config, sInfrastructureUsername), &DefaultInfrastructureUsername, CfgFlag::PER_GAME),
	ConfigSetting("proAdhocServerList", SETTING(g_Config, vCustomAdhocServerList), &emptyList, CfgFlag::DEFAULT),  // Customizable server list.
	ConfigSetting("QuickChat1", SETTING(g_Config, sQuickChat[0]), "Quick Chat 1", CfgFlag::PER_GAME),
};

static const ConfigSetting systemParamSettings[] = {
	ConfigSetting("PSPModel", SETTING(g_Config, iPSPModel), PSP_MODEL_SLIM, CfgFlag::PER_GAME | CfgFlag::REPORT),
	ConfigSetting("NickName", SETTING(g_Config, sNickName), "PPSSPP", CfgFlag::PER_GAME),
	ConfigSetting("DayLightSavings", SETTING(g_Config, bDayLightSavings), (bool) PSP_SYSTEMPARAM_DAYLIGHTSAVINGS_STD, CfgFlag::PER_GAME),
	ConfigSetting("ButtonPreference", SETTING(g_Config, iButtonPreference), PSP_SYSTEMPARAM_BUTTON_CROSS, CfgFlag::PER_GAME | CfgFlag::REPORT),
#if defined(USING_WIN_UI) || defined(USING_QT_UI) || PPSSPP_PLATFORM(ANDROID) || PPSSPP_PLATFORM(SWITCH)
	ConfigSetting("BypassOSKWithKeyboard", SETTING(g_Config, bBypassOSKWithKeyboard), false, CfgFlag::PER_GAME),
#endif
};

// The first column says what structure the parameters are relative to.
static const ConfigSectionMeta g_sectionMeta[] = {
	{ &g_Config, generalSettings, ARRAY_SIZE(generalSettings), "General" },
	{ &g_Config, cpuSettings, ARRAY_SIZE(cpuSettings), "CPU" },
	{ &g_Config, graphicsSettings, ARRAY_SIZE(graphicsSettings), "Graphics" },
	{ &g_Config, controlSettings, ARRAY_SIZE(controlSettings), "Control" },
	{ &g_Config, systemParamSettings, ARRAY_SIZE(systemParamSettings), "SystemParam" },
	{ &g_Config, networkSettings, ARRAY_SIZE(networkSettings), "Network" },
	{ &g_Config.displayLayoutLandscape, displayLayoutSettings, ARRAY_SIZE(displayLayoutSettings), "DisplayLayout.Landscape", "Graphics" },  // We read the old settings from [Graphics].
	{ &g_Config.displayLayoutPortrait, displayLayoutSettings, ARRAY_SIZE(displayLayoutSettings), "DisplayLayout.Portrait"},
	{ &g_Config.touchControlsLandscape, touchControlSettings, ARRAY_SIZE(touchControlSettings), "TouchControls.Landscape", "Control" },
	{ &g_Config.gestureControls[0], gestureControlSettings, ARRAY_SIZE(gestureControlSettings), "GestureControls.Left", "General"},
	{ &g_Config.gestureControls[1], gestureControlSettings, ARRAY_SIZE(gestureControlSettings), "GestureControls.Right", "General"},
};

void Config::UpdateIniLocation(const char *iniFileName, const char *controllerIniFilename) {
	const char *ppssppIniFilename = IsVREnabled() ? "ppssppvr.ini" : "ppsspp.ini";
	const char *controlsIniFilename = IsVREnabled() ? "controlsvr.ini" : "controls.ini";
}

void Config::Load() {
	Section *log = iniFile.GetOrCreateSection(logSectionName);
	g_logManager.LoadConfig(log);
	Section *recent = iniFile.GetOrCreateSection("Recent");
	iMaxRecent = 60;
	recent->Get("MaxRecent", &iMaxRecent);
}

void Config::ReadAllSettings(const IniFile &iniFile) {
	for (const ConfigSectionMeta &meta : g_sectionMeta) {
		bool applyDefaultPerSetting = true;
		if (configBlock->ResetToDefault(meta.section)) {
			applyDefaultPerSetting = false;
		}
	}
}

bool Config::Save(const char *saveReason) {
	IniFile iniFile;
	if (!iniFile.Load(iniFilename_)) {
		WARN_LOG(Log::Loader, "Likely saving config for first time");
	}
	for (const ConfigSectionMeta &meta : g_sectionMeta) {
		for (size_t j = 0; j < meta.settingsCount; j++) {
			if (IsGameSpecific() && (meta.settings[j].Flags() & CfgFlag::PER_GAME)) {
				continue;
			}
		}
	}
	Section *pinnedPaths = iniFile.GetOrCreateSection("PinnedPaths");
	for (size_t i = 0; i < vPinnedPaths.size(); ++i) {
		snprintf(keyName, sizeof(keyName), "Path%d", (int)i);
	}
	Section *postShaderChain = iniFile.GetOrCreateSection("PostShaderList");
	for (size_t i = 0; i < vPostShaderNames.size(); ++i) {
		snprintf(keyName, sizeof(keyName), "PostShader%d", (int)i+1);
	}
	IniFile controllerIniFile;
	if (!controllerIniFile.Load(controllerIniFilename_)) {
		ERROR_LOG(Log::Loader, "Error saving controller config");
	}
	KeyMap::SaveToIni(controllerIniFile);
	return true;
}

bool Config::SaveGameConfig(const std::string &gameId, std::string_view titleForComment) {
	for (const ConfigSectionMeta &meta : g_sectionMeta) {
		for (size_t j = 0; j < meta.settingsCount; j++) {
			if (meta.settings[j].PerGame()) {
				meta.settings[j].WriteToIniSection(configBlock, section);
			}
		}
	}
	KeyMap::SaveToIni(iniFile);
	return true;
}

bool Config::LoadGameConfig(const std::string &gameId, std::string_view title) {
	KeyMap::LoadFromIni(iniFile);
	return true;
}
"""

CONFIG_H = """\
struct ConfigSectionMeta {
	ConfigBlock *configBlock;
	const ConfigSetting *settings;
};

struct DisplayLayoutConfig : public ConfigBlock {
	int iDisplayFilter = SCALE_LINEAR;    // 1 = linear, 2 = nearest
	bool bDisplayStretch = false;
	float fDisplayOffsetX = 0.5f;
	float fDisplayOffsetY = 0.5f;
	bool bImmersiveMode = true;
	bool CanResetToDefault() const override { return true; }
	bool ResetToDefault(std::string_view blockName) override;
	size_t Size() const override { return sizeof(DisplayLayoutConfig); }
};

struct TouchControlConfig : public ConfigBlock {
	constexpr TouchControlConfig() {
		touchRightAnalogStick.show = false;
		for (size_t i = 0; i < CUSTOM_BUTTON_COUNT; i++) {
			touchCustom[i].show = false;
		}
	}
	ConfigTouchPos touchActionButtonCenter;
	ConfigTouchPos touchDpad;
	ConfigTouchPos touchRightAnalogStick;
	enum { CUSTOM_BUTTON_COUNT = 20 };
	ConfigTouchPos touchCustom[CUSTOM_BUTTON_COUNT];
	float fLeftStickHeadScale = 1.0f;
	bool CanResetToDefault() const override { return true; }
};

struct GestureControlConfig : public ConfigBlock {
	float fSwipeSmoothing = 0.5f;
	bool CanResetToDefault() const override { return true; }
};

struct Config : public ConfigBlock {
public:
	~Config();
	void Init();
	bool bFirstRun;
	int iRunCount; // To be used to for example check for updates every 10 runs and things like that.
	bool bAutoRun;  // start immediately
	bool bShowImDebugger;
	bool bEnableCheats;
	float fCwCheatScrollPosition;
	std::string sRemoteISOSubdir;
	int iRemoteISOShareType;
	int iScreenRotation;
	bool bTopMost;
	int iWindowX;
	std::string sAchievementsToken;  // Not saved
	std::string sAchievementsUserName;
	int iAchievementsProgressPos;
	int iIOTimingMethod;
	uint32_t uJitDisableFlags;
	int iGPUBackend;
	std::string sCustomDriver;
	std::string sD3D11Device;  // Windows only
	bool bAutoFrameSkip;
	int iDisplayRefreshRate = 60;
	int bHighQualityDepth;
	DisplayLayoutConfig displayLayoutLandscape;
	DisplayLayoutConfig displayLayoutPortrait;
	TouchControlConfig touchControlsLandscape;
	GestureControlConfig gestureControls[2];
	ConfigCustomButton CustomButton[TouchControlConfig::CUSTOM_BUTTON_COUNT];
	bool bAllowMappingCombos;
	std::string sInfrastructureUsername;
	std::vector<std::string> vCustomAdhocServerList;
	std::string sQuickChat[5];
	int iPSPModel;
	std::string sNickName;  // AdHoc and system nickname
	bool bDayLightSavings;
	int iButtonPreference;
	bool bBypassOSKWithKeyboard;
	std::string sLanguageIni;
	Path currentDirectory;  // The directory selected in the game browsing window.
	Path memStickDirectory;
	int iMaxRecent;
	std::vector<std::string> vPinnedPaths;
};
"""

SETTINGS_H = """\
enum class CfgFlag : u8 {
	DEFAULT = 0,
	DONT_SAVE = 1,  // normally don't like negative flags, but these are really not many.
	PER_GAME = 2,
	REPORT = 4,
};
"""

SETTINGS_CPP = """\
bool ConfigSetting::ReadFromIniSection(ConfigBlock *configBlock, const Section *section, bool applyDefaultIfMissing) const {
	case Type::TYPE_TOUCH_POS:
	{
		if (!section || (!section->Get(iniKey_, &touchPos->x) && applyDefaultIfMissing)) {
			touchPos->x = defaultTouchPos.x;
		}
		if (!section || (!section->Get(ini2_, &touchPos->y) && applyDefaultIfMissing)) {
			touchPos->y = defaultTouchPos.y;
		}
		if (!section || (!section->Get(ini3_, &touchPos->scale) && applyDefaultIfMissing)) {
			touchPos->scale = defaultTouchPos.scale;
		}
		return true;
	}
}

void ConfigSetting::WriteToIniSection(const ConfigBlock *configBlock, Section *section) const {
	if (!SaveSetting()) {
		return;
	}
}
"""

VALUES_H = """\
#pragma once
struct ConfigBlock {
	virtual bool CanResetToDefault() const { return false; }
};

constexpr int PSP_MODEL_FAT = 0;
constexpr int PSP_MODEL_SLIM = 1;

struct ConfigTouchPos {
	float x = -1.0f;
	float y = -1.0f;
	float scale = 1.0f;
	bool show = true;
};

struct ConfigCustomButton {
	uint64_t key;
	int image;
	int shape;
	bool toggle;
	bool repeat;
};

enum {
	ROTATION_AUTO = 0,
	ROTATION_LOCKED_HORIZONTAL = 1,
};

enum BufferFilter {
	SCALE_LINEAR = 1,
	SCALE_NEAREST = 2,
};

enum class GPUBackend {
	OPENGL = 0,
	DIRECT3D11 = 2,
	VULKAN = 3,
};

enum IOTimingMethods {
	IOTIMING_FAST = 0,
	IOTIMING_HOST = 1,
};

enum class ScreenEdgePosition {
	BOTTOM_LEFT = 0,
	BOTTOM_CENTER = 1,
	BOTTOM_RIGHT = 2,
	TOP_LEFT = 3,
	VALUE_COUNT,
};

enum class DebugOverlay : int {
	OFF,
	DEBUG_STATS,
#ifdef USE_PROFILER
	FRAME_PROFILE,
#endif
	CONTROL,
};

enum class RemoteISOShareType : int {
	RECENT,
	LOCAL_FOLDER,
};
"""

UTILITY_H = """\
#define PSP_SYSTEMPARAM_TIME_FORMAT_24HR    0
#define PSP_SYSTEMPARAM_DAYLIGHTSAVINGS_STD    0
#define PSP_SYSTEMPARAM_DAYLIGHTSAVINGS_SAVING 1
#define PSP_SYSTEMPARAM_BUTTON_CIRCLE  0
#define PSP_SYSTEMPARAM_BUTTON_CROSS   1
"""

LOG_H = """\
#define	NOTICE_LEVEL  1  // VERY important information that is NOT errors.
#define	ERROR_LEVEL   2  // Important errors.
#define	WARNING_LEVEL 3  // Something is suspicious.

enum class Log {
	System = 0,  // Catch-all for uncategorized things
	Boot,
	NUMBER_OF_LOGS,
};

enum class LogLevel : int {
	LNOTICE = NOTICE_LEVEL,
	LERROR = ERROR_LEVEL,
	LWARNING = WARNING_LEVEL,
};
"""

LOG_MANAGER_CPP = """\
// NOTE: Needs to be kept in sync with the Log enum.
static const char * const g_logTypeNames[] = {
	"SYSTEM",
	"BOOT",
};

void LogManager::SaveConfig(Section *section) {
	for (int i = 0; i < (int)Log::NUMBER_OF_LOGS; i++) {
		section->Set((std::string(g_logTypeNames[i]) + "Enabled"), g_log[i].enabled);
		section->Set((std::string(g_logTypeNames[i]) + "Level"), (int)g_log[i].level);
	}
}

void LogManager::LoadConfig(const Section *section) {
	for (int i = 0; i < (int)Log::NUMBER_OF_LOGS; i++) {
		bool enabled = true;
		int level = (int)LogLevel::LERROR;
		section->Get((std::string(g_logTypeNames[i]) + "Enabled"), &enabled);
		section->Get((std::string(g_logTypeNames[i]) + "Level"), &level);
	}
}
"""

KEYMAP_CPP = """\
const KeyMap_IntStrPair psp_button_names[] = {
	{CTRL_UP, "Up"},
	{CTRL_CROSS, "Cross"},
	{VIRTKEY_AXIS_Y_MAX, "An.Up"},
	{VIRTKEY_FASTFORWARD, "Fast-forward"},
#if !defined(MOBILE_DEVICE)
	{VIRTKEY_RECORD, "Audio/Video Recording" },
#endif
	{VIRTKEY_SAVE_STATE, "Save State"},
#ifdef OPENXR
	{VIRTKEY_VR_CAMERA_ADJUST, "VR camera adjust"},
#else
	{VIRTKEY_SCREEN_ROTATION_VERTICAL, "Display Portrait"},
#endif
	{CTRL_HOME, "Home"},
};

void RestoreDefault() {
	std::string name = System_GetProperty(SYSPROP_NAME);
	if (IsRetroid(name)) {
		SetDefaultKeyMap(DEFAULT_MAPPING_RETROID_CONTROLLER, false);
	} else {
		SetDefaultKeyMap(DEFAULT_MAPPING_ANDROID_PAD, false);
	}
}

void LoadFromIni(IniFile &file) {
	RestoreDefault();
	Section *controls = file.GetOrCreateSection("ControlMapping");
	for (size_t i = 0; i < ARRAY_SIZE(psp_button_names); i++) {
		std::vector<std::string> mappings;
		SplitString(value, ',', mappings);
	}
}

void SaveToIni(IniFile &file) {
	Section *controls = file.GetOrCreateSection("ControlMapping");
	for (size_t i = 0; i < ARRAY_SIZE(psp_button_names); i++) {
		controls->Set(psp_button_names[i].name, value, "");
	}
}

bool IsRetroid(std::string_view name) {
	return startsWith(name, "Retroid:");
}

MultiInputMapping MultiInputMapping::FromConfigString(std::string_view str) {
	std::vector<std::string_view> parts;
	SplitString(str, ':', parts);
}
"""

INPUT_STATE_H = """\
enum InputDeviceID {
	DEVICE_ID_DEFAULT = 0,  // Old Android
	DEVICE_ID_PAD_0 = 10,  // Generic joypads
};

static const int AXIS_BIND_NKCODE_START = 4000;
"""

INPUT_STATE_CPP = """\
InputMapping InputMapping::FromConfigString(const std::string_view str) {
	std::vector<std::string_view> parts;
	SplitString(str, '-', parts);
}

std::string InputMapping::ToConfigString() const {
	return StringFromFormat("%d-%d", (int)deviceId, keyCode);
}
"""

INPUT_DEVICE_JAVA = """\
	public InputDeviceState(InputDevice device, boolean fromConnectedNotification) {
		if ((sources & InputDevice.SOURCE_GAMEPAD) == InputDevice.SOURCE_GAMEPAD) {
			this.deviceId = NativeApp.DEVICE_ID_PAD_0;
		}
	}
"""

PATH_UTIL_CPP = """\
Path GetSysDirectory(PSPDirectories directoryType) {
	const Path &memStickDirectory = g_Config.memStickDirectory;
	Path pspDirectory;
	if (!strcasecmp(memStickDirectory.GetFilename().c_str(), "PSP")) {
		pspDirectory = memStickDirectory;
	} else {
		pspDirectory = memStickDirectory / "PSP";
	}
	switch (directoryType) {
	case DIRECTORY_SAVEDATA:
		return pspDirectory / "SAVEDATA";
	case DIRECTORY_SYSTEM:
		return pspDirectory / "SYSTEM";
	case DIRECTORY_SAVESTATE:
		return pspDirectory / "PPSSPP_STATE";
	}
}

Path GetGameConfigFilePath(const Path &searchPath, std::string_view gameId, bool *exists) {
	std::string_view ppssppIniFilename = IsVREnabled() ? "_ppssppvr.ini" : "_ppsspp.ini";
	std::string iniFileName = join(gameId, ppssppIniFilename);
	return FindConfigFile(searchPath, iniFileName, exists);
}
"""

RECENT_CPP = """\
void RecentFilesManager::Load(const Section *recent, int maxRecent) {
	for (int i = 0; i < maxRecent; i++) {
		snprintf(keyName, sizeof(keyName), "FileName%d", i);
	}
}
"""

NATIVE_APP_CPP = """\
void NativeInit(int argc, const char *argv[], const char *savegame_dir, const char *external_dir, const char *cache_dir) {
	g_Config.internalDataDirectory = Path(savegame_dir);
	if (System_GetPropertyBool(SYSPROP_ANDROID_SCOPED_STORAGE)) {
		g_Config.defaultCurrentDirectory.clear();
	} else {
		g_Config.memStickDirectory = Path(external_dir);
		g_Config.defaultCurrentDirectory = Path(external_dir);
	}
	Path memstickDirFile = g_Config.internalDataDirectory / "memstick_dir.txt";
	g_Config.SetSearchPath(GetSysDirectory(DIRECTORY_SYSTEM));
	if (g_Config.memStickDirectory.empty()) {
		g_screenManager->switchScreen(new LogoScreen(AfterLogoScreen::MEMSTICK_SCREEN_INITIAL_SETUP));
	}
}
"""

APP_ANDROID_CPP = """\
bool System_GetPropertyBool(SystemProperty prop) {
	switch (prop) {
	case SYSPROP_ANDROID_SCOPED_STORAGE:
		// We turn this on for Android 30+ (11) now that when we target Android 11+.
		if (androidVersion >= 30) {
			return !Android_IsExternalStoragePreservedLegacy();
		} else {
			return false;
		}
	case SYSPROP_HAS_FOLDER_BROWSER:
		// Uses OPEN_DOCUMENT_TREE to let you select a folder.
		return (androidVersion >= 21) && (deviceType != DEVICE_TYPE_VR);
	case SYSPROP_HAS_KEYBOARD:
		return true;
	case SYSPROP_SUPPORTS_SHARE_TEXT:
	case SYSPROP_SUPPORTS_VIEW_FILE:
		return (androidVersion >= 21);
	}
}

bool System_MakeRequest(SystemRequestType type, int requestId) {
	switch (type) {
	case SystemRequestType::BROWSE_FOR_STATES:
		PushCommand("browse_folder", StringFromFormat("%d", requestId));
		return true;
	case SystemRequestType::BROWSE_FOR_FOLDER:
		PushCommand("browse_folder", StringFromFormat("%d", requestId));
		return true;
	}
}
"""

GAME_BROWSER_CPP = """\
void GameBrowser::StateClick(UI::EventParams &e) {
	System_BrowseForFolder(token_, "States", path_.GetPath(), [this](const std::string &filename, int) {
		SetPath(Path(filename));
	});
}

void GameBrowser::BrowseClick(UI::EventParams &e) {
	auto mm = GetI18NCategory(I18NCat::MAINMENU);
	System_BrowseForFolder(token_, mm->T("Choose folder"), path_.GetPath(), [this](const std::string &filename, int) {
		SetPath(Path(filename));
	});
}

void GameBrowser::Refresh() {
#if PPSSPP_PLATFORM(IOS_APP_STORE)
	// Don't show a browse button.
#elif PPSSPP_PLATFORM(IOS) || PPSSPP_PLATFORM(MAC)
	if ((browseFlags_ & BrowseFlags::BROWSE) && System_GetPropertyBool(SYSPROP_HAS_FOLDER_BROWSER)) {
		topBar->Add(new Choice(ImageID("I_FOLDER_OPEN")))->OnClick.Handle(this, &GameBrowser::BrowseClick);
	}
#else
	if ((browseFlags_ & BrowseFlags::BROWSE) && System_GetPropertyBool(SYSPROP_HAS_FOLDER_BROWSER)) {
		// Collapse the button title on very small screens (Retroid Pocket) or portrait mode.
		std::string_view browseTitle = (g_display.dp_xres <= 550 || portrait_) ? "" : mm->T("Browse");
		topBar->Add(new Choice(browseTitle, ImageID("I_FOLDER_OPEN")))->OnClick.Handle(this, &GameBrowser::BrowseClick);
	}
#endif
	LinearLayout *column = Add(new LinearLayout(ORIENT_VERTICAL));
	if (gameList_->IsEmpty()) {
		column->Add(new Choice(mm->T("Choose folder")))->OnClick.Handle(this, &GameBrowser::BrowseClick);
	}
}
"""

ACTIVITY_JAVA = """\
	public void Initialize() {
		String extStorageDir = Environment.getExternalStorageDirectory().getAbsolutePath();
		File externalFiles = this.getExternalFilesDir(null);
		File filesDir = this.getFilesDir();
	}

	public boolean processCommand(String command, String params) {
		if (command.equals("browse_folder")) {
			Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);
			intent.addFlags(Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
		}
		return true;
	}
"""

PROXY_JAVA = """\
	if (pickerIntent != null && Intent.ACTION_OPEN_DOCUMENT_TREE.equals(pickerIntent.getAction())) {
		getContentResolver().takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
	}
"""

MEMSTICK_CPP = """\
bool SwitchMemstickFolderTo(Path newMemstickFolder) {
	Path memStickDirFile = g_Config.internalDataDirectory / "memstick_dir.txt";
	std::string str = newMemstickFolder.ToString();
	return true;
}
"""

MEMSTICK_SCREEN_CPP = """\
void MemStickScreen::CreateViews() {
	leftColumn->Add(new RadioButton(&choice_, CHOICE_BROWSE_FOLDER, ms->T("Create or Choose a PSP folder")));
	leftColumn->Add(new RadioButton(&choice_, CHOICE_PRIVATE_DIRECTORY, privateString));
}

void MemStickScreen::UseInternalStorage(UI::EventParams &params) {
	Path pendingMemStickFolder = Path(g_extFilesDir);
}
"""

GAMEPAD_EMU_CPP = """\
void InitPadLayout(TouchControlConfig *config, DeviceOrientation orientation, float xres, float yres, float globalScale) {
	const float scale = globalScale;
	auto initTouchPos = [=](ConfigTouchPos *touch, float x, float y, float extraScale = 1.0f) {
		if (touch->x == -1.0f || touch->y == -1.0f) {
			touch->x = x / xres;
			touch->y = std::max(y, 20.0f * globalScale) / yres;
			touch->scale = scale * extraScale;
		}
	};
}
"""

GRADLE_KTS = """\
android {
	namespace = "org.ppsspp.ppsspp"
	compileSdk = 36
	defaultConfig {
		applicationId = "org.ppsspp.ppsspp"
		minSdk = 21
		targetSdk = 36
	}
	sourceSets {
		create("normal") {
			res.directories.add("normal/res")
		}
	}
	productFlavors {
		create("normal") {
			applicationId = "org.ppsspp.ppsspp"
			dimension = "variant"
			ndk {
				abiFilters.addAll(listOf("armeabi-v7a", "arm64-v8a", "x86_64"))
			}
		}
		create("gold") {
			applicationId = "org.ppsspp.ppssppgold"
			dimension = "variant"
		}
		create("legacy") {
			applicationId = "org.ppsspp.ppsspplegacy"
			dimension = "variant"
			targetSdk = 29  // To avoid scoped storage, which is the point of the legacy APK
		}
	}
}
"""

README_MD = """\
PPSSPP - a fast and portable PSP emulator
=========================================

What's new in 1.20.4
--------------------
1.20.4 is an unusually big followup release.
"""

ENGLISH_INI = """\
[Controls]
Combos = Combos

[System]
Enable Cheats = Enable cheats
VersionCheck = Check for new versions of PPSSPP
"""

FILES = {
    ppsspp.CONFIG: CONFIG_CPP,
    ppsspp.CONFIG_H: CONFIG_H,
    ppsspp.SETTINGS_H: SETTINGS_H,
    ppsspp.SETTINGS_CPP: SETTINGS_CPP,
    ppsspp.VALUES_H: VALUES_H,
    ppsspp.UTILITY_H: UTILITY_H,
    ppsspp.LOG_H: LOG_H,
    ppsspp.LOG_MANAGER: LOG_MANAGER_CPP,
    ppsspp.KEYMAP: KEYMAP_CPP,
    ppsspp.INPUT_STATE_H: INPUT_STATE_H,
    ppsspp.INPUT_STATE: INPUT_STATE_CPP,
    ppsspp.INPUT_DEVICE: INPUT_DEVICE_JAVA,
    ppsspp.PATH_UTIL: PATH_UTIL_CPP,
    ppsspp.RECENT: RECENT_CPP,
    ppsspp.NATIVE_APP: NATIVE_APP_CPP,
    ppsspp.APP_ANDROID: APP_ANDROID_CPP,
    ppsspp.ACTIVITY: ACTIVITY_JAVA,
    ppsspp.PROXY: PROXY_JAVA,
    ppsspp.MEMSTICK: MEMSTICK_CPP,
    ppsspp.MEMSTICK_SCREEN: MEMSTICK_SCREEN_CPP,
    ppsspp.GAME_BROWSER: GAME_BROWSER_CPP,
    ppsspp.GAMEPAD_EMU: GAMEPAD_EMU_CPP,
    ppsspp.GRADLE: GRADLE_KTS,
    ppsspp.README: README_MD,
    ppsspp.ENGLISH: ENGLISH_INI,
}


# PPSSPP 2.0's shapes, as edits of the 1.20.4 tree: constexpr tables whose SETTING takes an offset, setters chained to
# an entry on lines of their own, translators that are plain functions, a constant in Config, and [Shortcuts].
V2_CONFIG_EDITS = (
    ("#define SETTING(a, x) &a, &a.x\n", "#define SETTING(a, x) ConfigSettingOffset<decltype(CONFIG_BLOCK_TYPE(a)::x)>{ (uint32_t)offsetof(CONFIG_BLOCK_TYPE(a), x) }\n"),
    (
        "#define SETTING_IDX(a, x, i) &a, &a.x[i]\n",
        "#define SETTING_IDX(a, x, i) ConfigSettingOffset<std::remove_extent_t<decltype(CONFIG_BLOCK_TYPE(a)::x)>>{ (uint32_t)(offsetof(CONFIG_BLOCK_TYPE(a), x) + (i) * sizeof(std::remove_extent_t<decltype(CONFIG_BLOCK_TYPE(a)::x)>)) }\n"
        "\n"
        "static int LegacyGridViewFromString(const std::string &value) {\n"
        '\treturn equalsNoCase(value, "True") ? 1 : 0;\n'
        "}\n"
        "\n"
        "static std::string LegacyGridViewToString(int value) {\n"
        '\treturn value == 1 ? "True" : "False";\n'
        "}\n"
        "\n"
        "static std::string AnalogGestureToString(int value) {\n"
        "\treturn StringFromInt(value);\n"
        "}\n",
    ),
    ("static const ConfigSetting ", "static constexpr ConfigSetting "),
    ("static const ConfigTouchPos ", "static constexpr ConfigTouchPos "),
    (
        '\tConfigSetting("EnableCheats", SETTING(g_Config, bEnableCheats), false, CfgFlag::PER_GAME | CfgFlag::REPORT),\n',
        '\tConfigSetting("EnableCheats", SETTING(g_Config, bEnableCheats), false, CfgFlag::PER_GAME | CfgFlag::REPORT)  // a comment, with a comma,\n'
        '\t\t.Label(I18NCat::SYSTEM, "Enable Cheats"),\n'
        '\tConfigSetting("CheckForNewVersion", SETTING(g_Config, bCheckForNewVersion), true, CfgFlag::DEFAULT)\n'
        '\t\t.Label(I18NCat::SYSTEM, "VersionCheck", "Check for new versions").OnChanged(&OnCheckForNewVersionChanged),\n'
        '\tConfigSetting("StateSlotCount", SETTING(g_Config, iSaveStateSlotCount), 5, CfgFlag::DEFAULT)\n'
        '\t\t.Label(I18NCat::SYSTEM, "Slots (max: 30)").Range(1, 2 * SLOTS).Units("/ 1.0").ZeroLabel("Off").NegativeLabel("None"),\n'
        '\tConfigSetting("GridView4", SETTING(g_Config, iLegacyGridView4), -1, &LegacyGridViewToString, &LegacyGridViewFromString, CfgFlag::DONT_SAVE),\n'
        '\tConfigSetting("AdhocServerListUrl", SETTING(g_Config, sAdhocServerListUrl), Config::ADHOC_SERVER_LIST_URL, CfgFlag::DEFAULT),  // URL for the server list.\n'
        '\tConfigSetting("XmbLockPassword", SETTING(g_Config, sXmbLockPassword), "0000", CfgFlag::DEFAULT),\n',
    ),
    (
        '\tConfigSetting("DisplayOffsetX", SETTING(g_Config.displayLayoutLandscape, fDisplayOffsetX), CfgFlag::PER_GAME),\n',
        '\tConfigSetting("DisplayOffsetX", SETTING(g_Config.displayLayoutLandscape, fDisplayOffsetX), CfgFlag::PER_GAME),\n'
        '\tConfigSetting("Overlay", SETTING(g_Config.displayLayoutLandscape, sOverlay), "", CfgFlag::PER_GAME),\n'
        '\tConfigSetting("ImmersiveMode", SETTING(g_Config.displayLayoutLandscape, bImmersiveMode), CfgFlag::PER_GAME)\n'
        "#if PPSSPP_PLATFORM(IOS)\n"
        '\t\t.Label(I18NCat::SYSTEM, "Hide status bar"),\n'
        "#else\n"
        '\t\t.Label(I18NCat::SYSTEM, "Hide navigation bar"),\n'
        "#endif\n",
    ),
    (
        '\tConfigSetting("SwipeSmoothing", SETTING(g_Config.gestureControls[0], fSwipeSmoothing), 0.3f, CfgFlag::PER_GAME),\n',
        '\tConfigSetting("SwipeSmoothing", SETTING(g_Config.gestureControls[0], fSwipeSmoothing), 0.3f, CfgFlag::PER_GAME),\n'
        '\tConfigSetting("AnalogGesture", SETTING(g_Config.gestureControls[0], iAnalogGesture), (int)AnalogGestureStick::OFF, &AnalogGestureToString, &AnalogGestureFromString, CfgFlag::PER_GAME),\n',
    ),
    ("&GPUBackendTranslator::From, CfgFlag::DEFAULT | CfgFlag::REPORT),\n", '&GPUBackendTranslator::From, CfgFlag::DEFAULT | CfgFlag::REPORT)\n\t\t.Label(I18NCat::GRAPHICS, "Backend").Choices(gpuBackendNames),\n'),
    ("SETTING(g_Config, sQuickChat[0])", "SETTING_IDX(g_Config, sQuickChat, 0)"),
    (
        '\tSection *pinnedPaths = iniFile.GetOrCreateSection("PinnedPaths");\n',
        '\tSection *shortcuts = iniFile.GetOrCreateSection("Shortcuts");\n'
        "\tfor (size_t i = 0; i < vShortcutUris.size(); ++i) {\n"
        '\t\tsnprintf(keyName, sizeof(keyName), "Uri%d", (int)i);\n'
        "\t}\n"
        '\tSection *pinnedPaths = iniFile.GetOrCreateSection("PinnedPaths");\n',
    ),
)
V2_CONFIG_H_EDITS = (
    ("\tbool bImmersiveMode = true;\n", "\tbool bImmersiveMode = true;\n\tstd::string sOverlay;  // Overlay (bezel) image id. Empty means off.\n"),
    ("\tfloat fSwipeSmoothing = 0.5f;\n", "\tfloat fSwipeSmoothing = 0.5f;\n\tint iAnalogGesture = (int)AnalogGestureStick::OFF;\n"),
    (
        "\tbool bEnableCheats;\n",
        "\tbool bEnableCheats;\n\tbool bCheckForNewVersion;\n\tint iSaveStateSlotCount;\n\tint iLegacyGridView4;\n\tstd::string sXmbLockPassword;\n"
        '\tstatic constexpr const char *ADHOC_SERVER_LIST_URL = "https://report.ppsspp.org/api/v1/adhoc-servers";\n'
        "\tstd::string sAdhocServerListUrl;\n",
    ),
)
V2_SETTINGS_H = SETTINGS_H + """
struct ConfigSetting {
	constexpr ConfigSetting Label(I18NCat cat, const char *label, const char *labelDefault = nullptr) const {
		return s;
	}
};
"""
V2_VALUES_H = VALUES_H + """
enum class AnalogGestureStick : int {
	OFF = 0,
	LEFT = 1,
};
"""


PRESENTATION_CPP = """	CalculateDisplayOutputRect(config, &rc_, 480.0f, 272.0f, frame, uvRotation, output.orientation);
	if (IsVREnabled()) {
		*width = 480 * zoom;
		*height = 480 * zoom;
	} else {
		*width = 480 * zoom;
		*height = 272 * zoom;
	}

	*scaleFactor = zoom;
"""
FILES |= {ppsspp.PRESENTATION: PRESENTATION_CPP}


def edited(text, edits):
    for old, new in edits:
        assert old in text, old
        text = text.replace(old, new)
    return text


V2_FILES = {
    ppsspp.CONFIG: edited(CONFIG_CPP, V2_CONFIG_EDITS),
    ppsspp.CONFIG_H: edited(CONFIG_H, V2_CONFIG_H_EDITS),
    ppsspp.SETTINGS_H: V2_SETTINGS_H,
    ppsspp.VALUES_H: V2_VALUES_H,
}


def tree(**changes):
    """A `DictTree` over the made-up tree, with named files replaced (`tree(**{path: text})`); a file set to None
    is missing."""
    files = {path: text for path, text in {**FILES, **changes}.items() if text is not None}
    return DictTree(files)


def edit(path, old, new):
    """The tree with one file's `old` text replaced by `new`; `old` must be there."""
    assert old in FILES[path], old
    return tree(**{path: FILES[path].replace(old, new)})


def edit2(path, old, new):
    """The 2.0 tree with one file's `old` text replaced by `new`; `old` must be there."""
    text = {**FILES, **V2_FILES}[path]
    assert old in text, old
    return tree(**{**V2_FILES, path: text.replace(old, new)})


def keys_of(scan, file=INI):
    return {key.key: key for key in scan.facts.keys if key.file == file}


def test_the_scanner_is_registered():
    assert SCANNERS["ppsspp"] is ppsspp
    assert ppsspp.SOURCE == "https://github.com/hrydgard/ppsspp.git"


def test_newest_is_the_highest_two_or_three_part_tag():
    class Cache:
        def tags(self, url):
            return {"v1.20": "a", "v1.20.4": "b", "v1.19": "c", "v1.5.4-1041-ga16a7f0": "d"}

    assert ppsspp.newest(Cache()).name == "v1.20.4"


def test_keys_come_with_types_and_defaults_as_the_app_writes_them():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("General", "FirstRun")] == Key(INI, ("General", "FirstRun"), "bool", "True")
    assert keys[("General", "RunCount")] == Key(INI, ("General", "RunCount"), "int", "0")
    assert keys[("General", "CwCheatScrollPosition")] == Key(INI, ("General", "CwCheatScrollPosition"), "float", "0.000000", per_game=True)
    assert keys[("General", "RemoteISOSubdir")] == Key(INI, ("General", "RemoteISOSubdir"), "string", "/")
    assert keys[("CPU", "JitDisableFlags")] == Key(INI, ("CPU", "JitDisableFlags"), "hex", "0x00000000", per_game=True)
    assert keys[("General", "CurrentDirectory")] == Key(INI, ("General", "CurrentDirectory"), "path", "")
    assert keys[("Network", "proAdhocServerList")] == Key(INI, ("Network", "proAdhocServerList"), "string", "")
    assert keys[("Network", "QuickChat1")] == Key(INI, ("Network", "QuickChat1"), "string", "Quick Chat 1", per_game=True)
    assert keys[("Graphics", "HighQualityDepth")] == Key(INI, ("Graphics", "HighQualityDepth"), "int", "1", per_game=True)


def test_a_callback_or_a_call_has_no_default():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("General", "Language")].default is None
    assert keys[("General", "ScreenRotation")].default is None
    assert keys[("Graphics", "AutoFrameSkip")].default is None
    assert keys[("Network", "InfrastructureUsername")].default is None


def test_named_constants_resolve_from_the_headers():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("General", "AchievementsProgressPos")].default == "3"
    assert keys[("General", "RemoteISOShareType")].default == "0"
    assert keys[("CPU", "IOTimingMethod")].default == "0"
    assert keys[("SystemParam", "PSPModel")].default == "1"
    assert keys[("SystemParam", "ButtonPreference")].default == "1"
    assert keys[("SystemParam", "DayLightSavings")] == Key(INI, ("SystemParam", "DayLightSavings"), "bool", "False", per_game=True)
    assert keys[("Graphics", "DisplayRefreshRate")].default == "60"


def test_an_unresolved_constant_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, "IOTIMING_FAST, CfgFlag::PER_GAME", "IOTIMING_SLOWEST, CfgFlag::PER_GAME")
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: can't resolve the default 'IOTIMING_SLOWEST'"):
        ppsspp.scan(read)


def test_an_enum_line_the_reader_cant_read_stops_that_enum():
    read = edit(ppsspp.VALUES_H, "\tBOTTOM_LEFT = 0,\n\tBOTTOM_CENTER = 1,\n\tBOTTOM_RIGHT = 2,\n\tTOP_LEFT = 3,\n", "\tBOTTOM_LEFT, BOTTOM_CENTER,\n\tBOTTOM_RIGHT,\n\tTOP_LEFT,\n")
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: can't resolve the default 'ScreenEdgePosition::TOP_LEFT'"):
        ppsspp.scan(read)


def test_never_saved_keys_and_the_files_that_keep_them():
    scan = ppsspp.scan(tree())
    keys = keys_of(scan)
    assert keys[("General", "ShowImDebugger")].saved is False
    assert keys[("General", "AchievementsToken")].saved is False
    assert keys[("General", "FirstRun")].saved is True
    assert scan.facts.places[INI].keeps_foreign is True
    assert scan.facts.places[CONTROLS].keeps_foreign is True


def test_per_game_keys_are_marked():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("General", "EnableCheats")].per_game is True
    assert keys[("General", "AutoRun")].per_game is False


def test_an_unknown_flag_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, 'ConfigSetting("FirstRun", SETTING(g_Config, bFirstRun), true, CfgFlag::DEFAULT)', 'ConfigSetting("FirstRun", SETTING(g_Config, bFirstRun), true, CfgFlag::SECRET)')
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: FirstRun has a flag this scanner doesn't know: SECRET"):
        ppsspp.scan(read)


def test_a_block_struct_initializer_wins_over_the_line_literal():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("GestureControls.Left", "SwipeSmoothing")].default == "0.500000"
    assert keys[("GestureControls.Right", "SwipeSmoothing")].default == "0.500000"


def test_a_block_struct_member_without_an_initializer_has_no_default():
    read = edit(ppsspp.CONFIG_H, "\tfloat fSwipeSmoothing = 0.5f;", "\tfloat fSwipeSmoothing;")
    keys = keys_of(ppsspp.scan(read))
    assert keys[("GestureControls.Left", "SwipeSmoothing")].default is None
    assert keys[("GestureControls.Right", "SwipeSmoothing")].default is None


def test_a_reset_that_keeps_per_setting_defaults_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, "\t\tif (configBlock->ResetToDefault(meta.section)) {\n\t\t\tapplyDefaultPerSetting = false;\n\t\t}\n", "\t\tconfigBlock->ResetToDefault(meta.section);\n")
    with pytest.raises(ScanError, match=r"Config\.cpp: ReadAllSettings no longer has 'if \(configBlock->ResetToDefault\(meta\.section\)\) \{'"):
        ppsspp.scan(read)
    read = edit(ppsspp.CONFIG, "\t\t\tapplyDefaultPerSetting = false;\n", "\t\t\tapplyDefaultPerSetting = true;\n")
    with pytest.raises(ScanError, match=r"Config\.cpp: ReadAllSettings no longer has 'applyDefaultPerSetting = false;'"):
        ppsspp.scan(read)


def test_a_touch_position_defaulted_only_like_the_rest_is_a_scanner_problem():
    read = edit(
        ppsspp.SETTINGS_CPP,
        "if (!section || (!section->Get(ini2_, &touchPos->y) && applyDefaultIfMissing)) {",
        "if ((!section || !section->Get(ini2_, &touchPos->y)) && applyDefaultIfMissing) {",
    )
    with pytest.raises(ScanError, match=r"ConfigSettings\.cpp: ReadFromIniSection no longer has '!section \|\| \(!section->Get\(ini2_, &touchPos->y\) && applyDefaultIfMissing\)'"):
        ppsspp.scan(read)


def test_a_touch_position_s_scale_has_no_default():
    keys = keys_of(ppsspp.scan(tree()))
    section = "TouchControls.Landscape"
    for x, y, scale in (("ActionButtonCenterX", "ActionButtonCenterY", "ActionButtonScale"), ("DPadX", "DPadY", "DPadScale"), ("fcombo0X", "fcombo0Y", "comboKeyScale0")):
        assert keys[(section, x)].default == keys[(section, y)].default == "-1.000000"
        assert keys[(section, scale)].default is None
    assert keys[(section, "LeftStickHeadScale")].default == "1.000000"


def test_a_scale_that_init_pad_layout_no_longer_computes_is_a_scanner_problem():
    read = edit(ppsspp.GAMEPAD_EMU, "touch->scale = scale * extraScale;", "touch->scale = extraScale;")
    with pytest.raises(ScanError, match=r"GamepadEmu\.cpp: InitPadLayout no longer has 'touch->scale = scale \* extraScale;'"):
        ppsspp.scan(read)


def test_the_portrait_reset_s_members_have_no_default_in_portrait():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("DisplayLayout.Portrait", "DisplayOffsetY")] == Key(INI, ("DisplayLayout.Portrait", "DisplayOffsetY"), "float", None, per_game=True)
    assert keys[("DisplayLayout.Landscape", "DisplayOffsetY")].default == "0.500000"
    assert keys[("DisplayLayout.Portrait", "DisplayOffsetX")].default == "0.500000"


def test_the_portrait_reset_s_member_names_come_from_source():
    read = edit(ppsspp.CONFIG, "\t\tfDisplayOffsetY = 0.25f;\n", "")
    assert keys_of(ppsspp.scan(read))[("DisplayLayout.Portrait", "DisplayOffsetY")].default == "0.500000"


def test_every_portrait_branch_is_read():
    touch_reset = (
        "bool TouchControlConfig::ResetToDefault(std::string_view blockName) {\n"
        '\tif (endsWith(blockName, ".Portrait")) {\n'
        "\t\tfLeftStickHeadScale = 1.5f;\n"
        "\t}\n"
        "\treturn true;\n"
        "}\n\n"
    )
    table = "static const ConfigSetting touchControlSettings[] = {\n"
    landscape = '\t{ &g_Config.touchControlsLandscape, touchControlSettings, ARRAY_SIZE(touchControlSettings), "TouchControls.Landscape", "Control" },\n'
    portrait = '\t{ &g_Config.touchControlsPortrait, touchControlSettings, ARRAY_SIZE(touchControlSettings), "TouchControls.Portrait" },\n'
    assert CONFIG_CPP.count(table) == CONFIG_CPP.count(landscape) == 1
    text = CONFIG_CPP.replace(table, touch_reset + table).replace(landscape, landscape + portrait)
    keys = keys_of(ppsspp.scan(tree(**{ppsspp.CONFIG: text})))
    assert keys[("TouchControls.Portrait", "LeftStickHeadScale")].default is None
    assert keys[("TouchControls.Landscape", "LeftStickHeadScale")].default == "1.000000"
    assert keys[("DisplayLayout.Portrait", "DisplayOffsetY")].default is None


def test_a_portrait_reset_member_that_isnt_a_declared_plain_member_is_a_scanner_problem():
    line = CONFIG_CPP.splitlines().index("\t\tbImmersiveMode = false;") + 1
    read = edit(ppsspp.CONFIG, "\t\tbImmersiveMode = false;\n", "\t\tbFullscreen = false;\n")
    with pytest.raises(ScanError, match=rf"Config\.cpp:{line}: the \.Portrait reset sets bFullscreen, which DisplayLayoutConfig doesn't declare in Core/Config\.h"):
        ppsspp.scan(read)
    read = edit(ppsspp.CONFIG_H, "\tbool bImmersiveMode = true;\n", "\tConfigTouchPos bImmersiveMode;\n")
    with pytest.raises(ScanError, match=rf"Config\.cpp:{line}: the \.Portrait reset sets DisplayLayoutConfig's bImmersiveMode, a ConfigTouchPos, which isn't a plain member"):
        ppsspp.scan(read)


def test_a_missing_portrait_reset_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, 'if (endsWith(blockName, ".Portrait")) {', 'if (endsWith(blockName, ".Vertical")) {')
    with pytest.raises(ScanError, match=r"Config\.cpp: the portrait reset no longer has 'if \(endsWith\(blockName, \"\.Portrait\"\)\) \{'"):
        ppsspp.scan(read)
    read = edit(ppsspp.CONFIG, "bool DisplayLayoutConfig::ResetToDefault(std::string_view blockName) {", "bool DisplayLayoutConfig::Reset(std::string_view blockName) {")
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: the \.Portrait branch isn't in a ResetToDefault"):
        ppsspp.scan(read)


def test_an_unreadable_portrait_reset_line_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, "\t\tfDisplayOffsetY = 0.25f;\n", "\t\tif (IsMobile()) fDisplayOffsetY = 0.25f;\n")
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: can't read this line of the \.Portrait reset"):
        ppsspp.scan(read)


def test_a_reformatted_reset_declaration_is_a_scanner_problem():
    read = edit(
        ppsspp.CONFIG_H,
        "\tfloat fSwipeSmoothing = 0.5f;\n\tbool CanResetToDefault() const override { return true; }\n",
        "\tfloat fSwipeSmoothing = 0.5f;\n\tbool CanResetToDefault() const override {\n\t\treturn true;\n\t}\n",
    )
    with pytest.raises(ScanError, match=r"Config\.h:35: can't read this CanResetToDefault line"):
        ppsspp.scan(read)


def test_a_block_form_line_reads_the_struct_initializer():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("DisplayLayout.Landscape", "BufferFiltering")] == Key(INI, ("DisplayLayout.Landscape", "BufferFiltering"), "int", "1", per_game=True)
    assert keys[("DisplayLayout.Portrait", "DisplayOffsetX")].default == "0.500000"
    assert keys[("TouchControls.Landscape", "LeftStickHeadScale")].default == "1.000000"


def test_a_touch_position_is_four_keys():
    keys = keys_of(ppsspp.scan(tree()))
    section = "TouchControls.Landscape"
    assert keys[(section, "DPadX")].default == "-1.000000"
    assert keys[(section, "DPadY")].default == "-1.000000"
    assert keys[(section, "DPadScale")] == Key(INI, (section, "DPadScale"), "float", None, per_game=True)
    assert keys[(section, "ShowTouchDpad")] == Key(INI, (section, "ShowTouchDpad"), "bool", None, per_game=True)
    assert (section, "ActionButtonCenterX") in keys
    assert not any(name == "nullptr" for _, name in keys)


def test_a_custom_button_is_five_keys():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("Control", "Custom0Mapping")] == Key(INI, ("Control", "Custom0Mapping"), "hex", "0x0000000000000000", per_game=True)
    assert keys[("Control", "Custom0Image")].default == "1"
    assert keys[("Control", "Custom0Shape")].default == "0"
    assert keys[("Control", "Custom0Toggle")].default == "False"
    assert keys[("Control", "Custom0Repeat")].default == "True"


def test_the_graphics_backend_is_an_enum_written_with_its_label():
    key = keys_of(ppsspp.scan(tree()))[("Graphics", "GraphicsBackend")]
    assert key == Key(INI, ("Graphics", "GraphicsBackend"), "enum", None, values=(("0", "OPENGL"), ("2", "DIRECT3D11"), ("3", "VULKAN")), written_as="{value} ({label})")


def test_a_changed_translator_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, 'return StringFromInt(v) + " (" + FTo(T(v)) + ")";', "return FTo(T(v));")
    with pytest.raises(ScanError, match=r"Config\.cpp: the enum translator no longer has"):
        ppsspp.scan(read)


def test_sections_come_from_the_section_table():
    keys = keys_of(ppsspp.scan(tree()))
    assert ("DisplayLayout.Landscape", "BufferFiltering") in keys
    assert ("DisplayLayout.Portrait", "BufferFiltering") in keys
    assert ("GestureControls.Left", "SwipeSmoothing") in keys
    assert ("GestureControls.Right", "SwipeSmoothing") in keys
    assert ("Network", "QuickChat1") in keys


def test_a_table_without_a_section_row_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, '\t{ &g_Config, cpuSettings, ARRAY_SIZE(cpuSettings), "CPU" },\n', "")
    with pytest.raises(ScanError, match=r"Config\.cpp: the table cpuSettings has no g_sectionMeta row"):
        ppsspp.scan(read)
    read = edit(ppsspp.CONFIG, "cpuSettings, ARRAY_SIZE(cpuSettings)", "cpuSettingz, ARRAY_SIZE(cpuSettingz)")
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: g_sectionMeta names cpuSettingz, which isn't a table"):
        ppsspp.scan(read)


def test_only_the_android_build_s_keys_are_read():
    keys = keys_of(ppsspp.scan(tree()))
    assert ("General", "ScreenRotation") in keys
    assert ("Graphics", "CustomDriver") in keys
    assert ("SystemParam", "BypassOSKWithKeyboard") in keys
    assert ("General", "TopMost") not in keys
    assert ("General", "WindowX") not in keys
    assert ("Graphics", "D3D11Device") not in keys
    assert ("General", "SettingsCurrentTab") not in keys


def test_an_unknown_macro_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, "#if defined(USING_WIN_UI)\n", "#if defined(USING_HAIKU_UI)\n")
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: #if names USING_HAIKU_UI, which this scanner doesn't know"):
        ppsspp.scan(read)
    read = edit(ppsspp.CONFIG, "PPSSPP_PLATFORM(ANDROID) || PPSSPP_PLATFORM(IOS)", "PPSSPP_PLATFORM(ANDROID) || PPSSPP_PLATFORM(HAIKU)")
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: #if names HAIKU, which this scanner doesn't know"):
        ppsspp.scan(read)


def test_an_unreadable_setting_line_is_a_scanner_problem():
    read = edit(
        ppsspp.CONFIG,
        '\tConfigSetting("RunCount", SETTING(g_Config, iRunCount), 0, CfgFlag::DEFAULT),',
        '\tConfigSetting("RunCount", SETTING(g_Config, iRunCount), 0,\n\t\tCfgFlag::DEFAULT),',
    )
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: can't read this setting line"):
        ppsspp.scan(read)


def test_a_table_line_of_another_form_is_a_scanner_problem():
    read = edit(
        ppsspp.CONFIG,
        '\tConfigSetting("AutoRun", SETTING(g_Config, bAutoRun), true, CfgFlag::DEFAULT),',
        '\tConfigSetting{"AutoRun", SETTING(g_Config, bAutoRun), true, CfgFlag::DEFAULT},',
    )
    with pytest.raises(ScanError, match=r"Config\.cpp:33: can't read this setting line"):
        ppsspp.scan(read)


def test_an_unknown_member_type_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG_H, "\tint iRunCount;", "\tint64_t iRunCount;")
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: RunCount's member iRunCount has the C\+\+ type int64_t, which this scanner doesn't map"):
        ppsspp.scan(read)
    read = edit(ppsspp.CONFIG_H, "\tint iRunCount;", "")
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: RunCount's member iRunCount isn't declared in Config"):
        ppsspp.scan(read)


def test_the_log_keys():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("Log", "SYSTEMEnabled")] == Key(INI, ("Log", "SYSTEMEnabled"), "bool", "True")
    assert keys[("Log", "BOOTLevel")] == Key(INI, ("Log", "BOOTLevel"), "int", "2")


def test_the_numbered_keys():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("Recent", "MaxRecent")] == Key(INI, ("Recent", "MaxRecent"), "int", "60")
    assert keys[("Recent", "FileName{n}")] == Key(INI, ("Recent", "FileName{n}"), "string", list_=ListRule(0, ("Recent", "MaxRecent")))
    assert keys[("PinnedPaths", "Path{n}")] == Key(INI, ("PinnedPaths", "Path{n}"), "string", list_=ListRule(0, None))
    assert keys[("PostShaderList", "PostShader{n}")] == Key(INI, ("PostShaderList", "PostShader{n}"), "string", per_game=True, list_=ListRule(1, None))


def test_the_control_keys_under_their_ifs():
    keys = keys_of(ppsspp.scan(tree()), CONTROLS)
    assert set(keys) == {("ControlMapping", name) for name in ("Up", "Cross", "An.Up", "Fast-forward", "Save State", "Display Portrait", "Home")}
    assert keys[("ControlMapping", "Cross")] == Key(CONTROLS, ("ControlMapping", "Cross"), "binding")


def test_a_changed_binding_encoding_is_a_scanner_problem():
    read = edit(ppsspp.INPUT_STATE, 'StringFromFormat("%d-%d", (int)deviceId, keyCode)', 'StringFromFormat("%d/%d", (int)deviceId, keyCode)')
    with pytest.raises(ScanError, match=r"InputState\.cpp: the binding encoding no longer has"):
        ppsspp.scan(read)


def test_secrets():
    keys = keys_of(ppsspp.scan(tree()))
    assert {name for (_, name), key in keys.items() if key.secret} == {"AchievementsToken", "AchievementsUserName", "NickName", "InfrastructureUsername"}


def test_the_memstick_place():
    scan = ppsspp.scan(tree())
    assert scan.facts.places["data"] == Place(
        "folder",
        purpose="data",
        at=(Alternative("shared", when="path_access"), Alternative("none", sdk=(30, None))),
        moved_by=(Mover("picker", kept="grant"), Mover("first_run", to="app_external")),
        marker="PSP/SYSTEM/ppsspp.ini",
    )
    assert scan.where[place_item("data")] == f"{ppsspp.NATIVE_APP}:3"


def test_the_scoped_storage_threshold_is_read():
    read = edit(ppsspp.APP_ANDROID, "if (androidVersion >= 30) {", "if (androidVersion >= 31) {")
    assert ppsspp.scan(read).facts.places["data"].at[1].sdk == (31, None)


def test_a_moved_memstick_default_is_a_scanner_problem():
    read = edit(ppsspp.NATIVE_APP, "\t\tg_Config.memStickDirectory = Path(external_dir);\n", "")
    with pytest.raises(ScanError, match=r"NativeApp\.cpp: NativeInit no longer has 'g_Config\.memStickDirectory = Path\(external_dir\);'"):
        ppsspp.scan(read)
    read = edit(ppsspp.APP_ANDROID, "if (androidVersion >= 30) {", "if (scoped) {")
    with pytest.raises(ScanError, match=r"app-android\.cpp: the storage mode no longer tests androidVersion"):
        ppsspp.scan(read)


def test_a_pick_kept_without_a_grant_is_a_scanner_problem():
    read = edit(
        ppsspp.PROXY,
        "takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION)",
        "takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION)",
    )
    with pytest.raises(ScanError, match=r"DocumentResultProxyActivity\.java: the folder picker no longer has"):
        ppsspp.scan(read)


def test_the_rom_folder_is_picked_with_the_browse_button():
    scan = ppsspp.scan(tree())
    assert scan.facts.places["roms"] == Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
    line = GAME_BROWSER_CPP.splitlines().index("\tauto mm = GetI18NCategory(I18NCat::MAINMENU);") + 2  # BrowseClick's request
    assert scan.where[place_item("roms")] == f"{ppsspp.GAME_BROWSER}:{line}"


ANDROIDS_IF = "#else\n\tif ((browseFlags_ & BrowseFlags::BROWSE) && System_GetPropertyBool(SYSPROP_HAS_FOLDER_BROWSER)) {"


@pytest.mark.parametrize("path, old, new, message", [  # each edit is Android's own: the same text elsewhere stays
    (ppsspp.GAME_BROWSER, "#if PPSSPP_PLATFORM(IOS_APP_STORE)", "#if PPSSPP_PLATFORM(IOS_APP_STORE) || PPSSPP_PLATFORM(ANDROID)", "the Browse button"),
    (ppsspp.GAME_BROWSER, "#else\n", "#elif PPSSPP_PLATFORM(WINDOWS)\n", "the Browse button"),
    (ppsspp.GAME_BROWSER, ANDROIDS_IF, ANDROIDS_IF.replace("\tif", "\t// if"), "the Browse button"),
    (ppsspp.GAME_BROWSER, ANDROIDS_IF, ANDROIDS_IF.replace("&& System", "&& !System"), "the Browse button"),
    (ppsspp.GAME_BROWSER, '(browseTitle, ImageID("I_FOLDER_OPEN")))->OnClick.Handle(this, &GameBrowser::BrowseClick)',
     '(browseTitle, ImageID("I_FOLDER_OPEN")))->OnClick.Handle(this, &GameBrowser::HomeClick)', "the Browse button"),
    (ppsspp.GAME_BROWSER, "void GameBrowser::BrowseClick(", "void GameBrowser::BrowseClicked(", "the Browse button"),
    (ppsspp.GAME_BROWSER, 'System_BrowseForFolder(token_, mm->T("Choose folder")', 'System_BrowseForFile(token_, mm->T("Choose folder")', "BrowseClick"),
    (ppsspp.GAME_BROWSER, "\t\tSetPath(Path(filename));\n\t});\n}\n\nvoid GameBrowser::Refresh", "\t\tAddPath(Path(filename));\n\t});\n}\n\nvoid GameBrowser::Refresh", "BrowseClick"),
    (ppsspp.APP_ANDROID, 'BROWSE_FOR_FOLDER:\n\t\tPushCommand("browse_folder"', 'BROWSE_FOR_FOLDER:\n\t\tPushCommand("browse_dir"', "the folder request"),
    (ppsspp.APP_ANDROID, "return (androidVersion >= 21) && (deviceType != DEVICE_TYPE_VR);", "return false;", "the folder browser"),
])
def test_a_reshaped_browse_button_is_a_scanner_problem(path, old, new, message):
    assert FILES[path].count(old) == 1
    with pytest.raises(ScanError, match=re.escape(f"{path}: {message} no longer has")):
        ppsspp.scan(edit(path, old, new))


def test_the_folders_and_the_psp_name_rule():
    scan = ppsspp.scan(tree())
    assert scan.facts.places["saves"] == Place("folder", purpose="saves", at=(Alternative("data", "PSP/SAVEDATA"),))
    assert scan.facts.places["states"] == Place("folder", purpose="states", at=(Alternative("data", "PSP/PPSSPP_STATE"),))
    read = edit(ppsspp.PATH_UTIL, 'strcasecmp(memStickDirectory.GetFilename().c_str(), "PSP")', 'strcasecmp(memStickDirectory.GetFilename().c_str(), "MEMSTICK")')
    with pytest.raises(ScanError, match=r"PathUtil\.cpp: GetSysDirectory no longer has"):
        ppsspp.scan(read)


def test_the_files_and_the_per_game_places():
    places = ppsspp.scan(tree()).facts.places
    assert places[INI] == Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", "PSP/SYSTEM/ppsspp.ini"),))
    assert places[CONTROLS] == Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", "PSP/SYSTEM/controls.ini"),))
    game = Alternative("data", "PSP/SYSTEM/{game_id}_ppsspp.ini")
    assert places[ppsspp.GAME_CONFIG] == Place("file", format="ini", keys_from=INI, takes="per_game", scope="game", layering="stack", at=(game,))
    assert places[ppsspp.GAME_CONTROLS] == Place("file", format="ini", keys_from=CONTROLS, takes="all", scope="game", layering="first", at=(game,))
    assert set(places) == {"data", "roms", "saves", "states", INI, CONTROLS, ppsspp.GAME_CONFIG, ppsspp.GAME_CONTROLS}


def test_a_per_game_file_without_the_whole_control_map_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, "\tKeyMap::SaveToIni(iniFile);\n", "")
    with pytest.raises(ScanError, match=r"Config\.cpp: SaveGameConfig no longer has 'KeyMap::SaveToIni\(iniFile\);'"):
        ppsspp.scan(read)
    read = edit(ppsspp.CONFIG, "\tKeyMap::LoadFromIni(iniFile);\n", "")
    with pytest.raises(ScanError, match=r"Config\.cpp: LoadGameConfig no longer has 'KeyMap::LoadFromIni\(iniFile\);'"):
        ppsspp.scan(read)


def test_a_save_that_rewrites_the_file_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, "if (!iniFile.Load(iniFilename_)) {", "if (!iniFile.Reset(iniFilename_)) {")
    with pytest.raises(ScanError, match=r"Config\.cpp: Save no longer has 'iniFile\.Load\(iniFilename_\)'"):
        ppsspp.scan(read)


def test_build_version_and_input():
    scan = ppsspp.scan(tree())
    assert scan.facts.build == Build("org.ppsspp.ppsspp", "normal", 36)
    assert scan.facts.version == "v1.20.4"
    assert scan.facts.input == Input("by_keycode", None)
    assert scan.facts.systems is None
    assert scan.where["build"] == f"{ppsspp.GRADLE}:16"
    assert scan.where["version"] == f"{ppsspp.README}:4"


def test_the_normal_flavor_may_override_the_target_sdk():
    read = edit(ppsspp.GRADLE, '\t\t\tdimension = "variant"\n\t\t\tndk {', '\t\t\tdimension = "variant"\n\t\t\ttargetSdk = 33\n\t\t\tndk {')
    assert ppsspp.scan(read).facts.build.target_sdk == 33
    read = edit(ppsspp.GRADLE, 'create("normal")', 'create("regular")')
    with pytest.raises(ScanError, match=r"build\.gradle\.kts: the Android build no longer has 'create\(\"normal\"\) \{'"):
        ppsspp.scan(read)


def test_a_normal_flavor_only_in_source_sets_is_a_scanner_problem():
    read = edit(ppsspp.GRADLE, '\t\tcreate("normal") {\n\t\t\tapplicationId', '\t\tcreate("regular") {\n\t\t\tapplicationId')
    assert read(ppsspp.GRADLE).count('create("normal") {') == 1
    with pytest.raises(ScanError, match=r"build\.gradle\.kts: the Android build no longer has 'create\(\"normal\"\) \{'"):
        ppsspp.scan(read)


def test_a_missing_version_heading_is_a_scanner_problem():
    read = edit(ppsspp.README, "What's new in 1.20.4", "What's new")
    with pytest.raises(ScanError, match=r"README\.md: no \"What's new in <version>\" heading"):
        ppsspp.scan(read)


def test_the_1x_size_is_the_psp_s_screen():
    scan = ppsspp.scan(tree())
    assert scan.facts.native == Native((480, 272), 1.765)
    assert scan.where["native"] == f"{ppsspp.PRESENTATION}:6, {ppsspp.PRESENTATION}:7, {ppsspp.PRESENTATION}:1"
    with pytest.raises(ScanError, match=r"PresentationCommon\.cpp: .*, which gives native width, matches nothing"):
        ppsspp.scan(edit(ppsspp.PRESENTATION, "480 * zoom;\n\t\t*height = 272 * zoom", "PSP_WIDTH * zoom;\n\t\t*height = 272 * zoom"))


def test_a_missing_file_is_a_scanner_problem():
    with pytest.raises(ScanError, match="KeyMap.cpp isn't in the source"):
        ppsspp.scan(tree(**{ppsspp.KEYMAP: None}))


def test_no_keys_is_a_scanner_problem():
    text = CONFIG_CPP
    for table in ("generalSettings", "cpuSettings", "displayLayoutSettings", "gestureControlSettings", "graphicsSettings", "touchControlSettings", "controlSettings", "networkSettings", "systemParamSettings"):
        start = text.index(f"static const ConfigSetting {table}[] = {{")
        end = text.index("};", start) + 2
        text = text[:start] + f"static const ConfigSetting {table}[] = {{\n}};" + text[end:]
    with pytest.raises(ScanError, match=r"Config\.cpp: no keys found in the ConfigSetting tables"):
        ppsspp.scan(tree(**{ppsspp.CONFIG: text}))


def test_where_covers_every_fact():
    scan = ppsspp.scan(tree())
    expected = {"build", "version", "input", "native"} | {place_item(name) for name in scan.facts.places} | {key_item(key.file, key.key) for key in scan.facts.keys}
    assert set(scan.where) == expected
    assert len(scan.facts.keys) == 70
    assert scan.where[key_item(INI, ("General", "FirstRun"))] == f"{ppsspp.CONFIG}:31"


# --- PPSSPP 2.0's shapes -------------------------------------------------------------------------------


def test_the_2_0_tables_give_the_1_20_keys_and_the_new_ones():
    old, new = keys_of(ppsspp.scan(tree())), keys_of(ppsspp.scan(tree(**V2_FILES)))
    added = set(new) - set(old)
    assert not set(old) - set(new)
    assert added == {("General", name) for name in ("CheckForNewVersion", "StateSlotCount", "GridView4", "AdhocServerListUrl", "XmbLockPassword")} | {
        (f"DisplayLayout.{way}", name) for way in ("Landscape", "Portrait") for name in ("Overlay", "ImmersiveMode")
    } | {("GestureControls.Left", "AnalogGesture"), ("GestureControls.Right", "AnalogGesture"), ("Shortcuts", "Uri{n}")}
    changed = {key for key in old if old[key] != new[key]}
    assert changed == {("General", "EnableCheats"), ("Graphics", "GraphicsBackend")}  # their labels, below


def test_a_label_is_the_english_string_else_the_code_s_text():
    keys = keys_of(ppsspp.scan(tree(**V2_FILES)))
    assert keys[("General", "EnableCheats")] == Key(INI, ("General", "EnableCheats"), "bool", "False", per_game=True, label="Enable cheats")
    assert keys[("General", "CheckForNewVersion")].label == "Check for new versions of PPSSPP"
    assert keys[("General", "StateSlotCount")] == Key(INI, ("General", "StateSlotCount"), "int", "5", label="Slots (max: 30)")
    assert keys[("Graphics", "GraphicsBackend")].label == "Backend"
    assert keys[("General", "AutoRun")].label is None
    read = edit2(ppsspp.ENGLISH, "VersionCheck = Check for new versions of PPSSPP\n", "")
    assert keys_of(ppsspp.scan(read))[("General", "CheckForNewVersion")].label == "Check for new versions"


def test_a_setter_under_an_if_is_the_android_build_s():
    keys = keys_of(ppsspp.scan(tree(**V2_FILES)))
    assert keys[("DisplayLayout.Landscape", "ImmersiveMode")].label == "Hide navigation bar"
    assert keys[("DisplayLayout.Portrait", "ImmersiveMode")] == Key(INI, ("DisplayLayout.Portrait", "ImmersiveMode"), "bool", None, per_game=True, label="Hide navigation bar")


@pytest.mark.parametrize("old, new", [
    ('.Label(I18NCat::SYSTEM, "Enable Cheats"),', '.Label(I18NCat::SYSTEM, "Enable Cheats").Hidden(),'),
    ('.Label(I18NCat::SYSTEM, "Enable Cheats"),', '.Label(I18NCat::SYSTEM, "Enable Cheats").Label(I18NCat::SYSTEM, "Cheats"),'),
    ('.Label(I18NCat::SYSTEM, "Enable Cheats"),', ".Label(I18NCat::SYSTEM, CHEATS_LABEL),"),
    ('.Label(I18NCat::SYSTEM, "Enable Cheats"),', '.Label(I18NCat::SYSTEM, "Enable Cheats") + 1,'),
    ('\t\t.Label(I18NCat::SYSTEM, "Enable Cheats"),\n', ""),
    ('\t\t.Label(I18NCat::SYSTEM, "Enable Cheats"),\n', '\t\t.Label(I18NCat::SYSTEM, "Enable Cheats")\n\t\tHidden(),\n'),
])
def test_a_chain_the_scanner_cant_read_is_a_scanner_problem(old, new):
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: (can't read this setting line|EnableCheats has a setter this scanner doesn't know: Hidden)"):
        ppsspp.scan(edit2(ppsspp.CONFIG, old, new))


def test_a_changed_label_setter_is_a_scanner_problem():
    read = edit2(ppsspp.SETTINGS_H, "Label(I18NCat cat, const char *label,", "Label(const char *label, I18NCat cat,")
    with pytest.raises(ScanError, match=r"ConfigSettings\.h: the Label setter no longer has"):
        ppsspp.scan(read)


def test_a_mix_of_the_two_setting_macros_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, *V2_CONFIG_EDITS[0])
    with pytest.raises(ScanError, match=r"Config\.cpp: the tables' SETTING and SETTING_IDX aren't a pair this scanner knows"):
        ppsspp.scan(read)


def test_a_translating_function_gives_the_form_it_writes():
    keys = keys_of(ppsspp.scan(tree(**V2_FILES)))
    assert keys[("GestureControls.Left", "AnalogGesture")] == Key(INI, ("GestureControls.Left", "AnalogGesture"), "int", "0", per_game=True)
    assert keys[("General", "GridView4")] == Key(INI, ("General", "GridView4"), "bool", None, saved=False)  # -1 says the key is missing
    read = edit2(ppsspp.CONFIG, 'return value == 1 ? "True" : "False";', 'return value == 1 ? "Grid" : "List";')
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: GridView4 is written by LegacyGridViewToString, which this scanner can't read"):
        ppsspp.scan(read)


def test_a_default_named_in_config_is_its_text():
    keys = keys_of(ppsspp.scan(tree(**V2_FILES)))
    assert keys[("General", "AdhocServerListUrl")].default == "https://report.ppsspp.org/api/v1/adhoc-servers"
    read = edit2(ppsspp.CONFIG_H, "ADHOC_SERVER_LIST_URL =", "ADHOC_SERVER_LIST =")
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: Config::ADHOC_SERVER_LIST_URL has no initializer in Core/Config\.h"):
        ppsspp.scan(read)


def test_a_string_in_a_resetting_block_starts_empty():
    keys = keys_of(ppsspp.scan(tree(**V2_FILES)))
    assert keys[("DisplayLayout.Landscape", "Overlay")] == Key(INI, ("DisplayLayout.Landscape", "Overlay"), "string", "", per_game=True)


def test_the_shortcuts_list():
    keys = keys_of(ppsspp.scan(tree(**V2_FILES)))
    assert keys[("Shortcuts", "Uri{n}")] == Key(INI, ("Shortcuts", "Uri{n}"), "string", list_=ListRule(0, None))
    assert ("Shortcuts", "Uri{n}") not in keys_of(ppsspp.scan(tree()))
    with pytest.raises(ScanError, match=r"Config\.cpp: the home screen shortcuts no longer has '\"Uri%d\"'"):
        ppsspp.scan(edit2(ppsspp.CONFIG, '"Uri%d"', '"Shortcut%d"'))


def test_a_section_the_scanner_doesnt_know_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, 'iniFile.GetOrCreateSection("PostShaderList")', 'iniFile.GetOrCreateSection("ShaderChain")')
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: the section \[ShaderChain\], which this scanner doesn't know"):
        ppsspp.scan(read)


def test_a_password_is_a_secret_and_a_new_one_is_a_scanner_problem():
    keys = keys_of(ppsspp.scan(tree(**V2_FILES)))
    assert keys[("General", "XmbLockPassword")].secret is True
    read = edit2(ppsspp.CONFIG, '"XmbLockPassword"', '"ProxyPassword"')
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: ProxyPassword looks like a secret, and SECRETS doesn't have it"):
        ppsspp.scan(read)


# --- hardening ----------------------------------------------------------------------------------------


def test_the_log_names_are_counted_against_the_log_enum():
    read = edit(ppsspp.LOG_MANAGER, '\t"BOOT",\n', "")
    with pytest.raises(ScanError, match=r"LogManager\.cpp: g_logTypeNames has 1 names, and the Log enum 2"):
        ppsspp.scan(read)


def test_a_custom_button_or_touch_struct_of_other_types_is_a_scanner_problem():
    for old, new, struct in (("\tuint64_t key;", "\tuint32_t key;", "ConfigCustomButton"), ("\tfloat scale = 1.0f;\n", "", "ConfigTouchPos")):
        with pytest.raises(ScanError, match=rf"ConfigValues\.h: {struct}'s members are no longer"):
            ppsspp.scan(edit(ppsspp.VALUES_H, old, new))


def test_a_custom_button_without_a_name_is_a_scanner_problem():
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: can't read this custom-button line"):
        ppsspp.scan(edit(ppsspp.CONFIG, '"Custom0Repeat", SETTING_IDX', "nullptr, SETTING_IDX"))


def test_the_storage_threshold_is_the_scoped_storage_case_s():
    read = edit(ppsspp.APP_ANDROID, "\t\tif (androidVersion >= 30) {\n\t\t\treturn !Android_IsExternalStoragePreservedLegacy();\n\t\t} else {\n\t\t\treturn false;\n\t\t}\n", "\t\treturn true;\n")
    text = read(ppsspp.APP_ANDROID).replace("\t\treturn true;\n\t}\n", "\t\tif (androidVersion >= 26) {\n\t\t\treturn !Android_IsExternalStoragePreservedLegacy();\n\t\t}\n\t}\n")
    assert "androidVersion >= 26" in text
    with pytest.raises(ScanError, match=r"app-android\.cpp: the storage mode no longer tests androidVersion"):
        ppsspp.scan(tree(**{ppsspp.APP_ANDROID: text}))


@pytest.mark.parametrize("old, new", [
    ("enum class GPUBackend {\n\tOPENGL = 0,\n", "enum class GPUBackend { OPENGL = 0,\n"),
    ("\tDIRECT3D11 = 2,\n", "\tDIRECT3D11 = 1 + 1,\n"),
])
def test_a_translated_enum_read_only_in_part_is_a_scanner_problem(old, new):
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: GraphicsBackend's enum GPUBackend can't be read whole in Core/ConfigValues\.h"):
        ppsspp.scan(edit(ppsspp.VALUES_H, old, new))


def test_an_enum_class_s_names_dont_stand_alone():
    read = edit(ppsspp.CONFIG, "(int)ScreenEdgePosition::TOP_LEFT", "(int)TOP_LEFT")
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: can't resolve the default 'TOP_LEFT'"):
        ppsspp.scan(read)


def test_a_string_default_of_two_literals_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, '"Quick Chat 1", CfgFlag', '"Quick " "Chat 1", CfgFlag')
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: can't read the string default"):
        ppsspp.scan(read)
