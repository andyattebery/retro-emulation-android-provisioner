import pytest

from reap.appdata import Alternative, BiosFile, Build, Input, Key, ListRule, Mover, Native, Place, key_item, place_item
from reap.errors import ScanError
from reap.scan.apps import SCANNERS, dolphin
from reap.scan.tree import DictTree

MAIN_SETTINGS_CPP = """\
#include "Core/Config/MainSettings.h"

namespace Config
{
// Main.Core
const Info<bool> MAIN_SKIP_IPL{{System::Main, "Core", "SkipIPL"}, true};
const Info<PowerPC::CPUCore> MAIN_CPU_CORE{{System::Main, "Core", "CPUCore"},
                                           PowerPC::DefaultCPUCore()};
#if defined(ANDROID)
constexpr bool DEFAULT_CPU_THREAD = true;
#else
constexpr bool DEFAULT_CPU_THREAD = false;
#endif
const Info<bool> MAIN_CPU_THREAD{{System::Main, "Core", "CPUThread"}, DEFAULT_CPU_THREAD};
const Info<int> MAIN_SYNC_GPU_MIN_DISTANCE{{System::Main, "Core", "SyncGpuMinDistance"}, -200000};
const Info<std::string> MAIN_GCI_FOLDER_A_PATH{{System::Main, "Core", "GCIFolderAPath"}, ""};
const Info<int> MAIN_MEMORY_CARD_SIZE{{System::Main, "Core", "MemoryCardSize"}, -1};
const Info<ExpansionInterface::EXIDeviceType> MAIN_SLOT_A{
    {System::Main, "Core", "SlotA"}, ExpansionInterface::EXIDeviceType::MemoryCardFolder};

const Info<SerialInterface::SIDevices>& GetInfoForSIDevice(int channel)
{
  static const std::array<const Info<SerialInterface::SIDevices>, 2> infos{
      Info<SerialInterface::SIDevices>{{System::Main, "Core", "SIDevice0"},
                                       SerialInterface::SIDEVICE_GC_CONTROLLER},
      Info<SerialInterface::SIDevices>{{System::Main, "Core", "SIDevice1"},
                                       SerialInterface::SIDEVICE_NONE},
  };
  return infos[channel];
}

const Info<u64> MAIN_WII_SD_CARD_FILESIZE{{System::Main, "Core", "WiiSDCardFilesize"}, 0};
const Info<u32> MAIN_MEM1_SIZE{{System::Main, "Core", "MEM1Size"}, Memory::MEM1_SIZE_RETAIL};
const Info<float> MAIN_EMULATION_SPEED{{System::Main, "Core", "EmulationSpeed"}, 1.0f};
// Default is 1.1.2000; "7 leap years" lie between.
const Info<u32> MAIN_CUSTOM_RTC_VALUE{{System::Main, "Core", "CustomRTCValue"},
                                      (30 * 365 + 7) * 24 * 60 * 60};
#ifdef _WIN32
const Info<std::string> MAIN_WASAPI_DEVICE{{System::Main, "DSP", "WASAPIDevice"}, "default"};
#endif

// Main.General
const Info<int> MAIN_ISO_PATH_COUNT{{System::Main, "General", "ISOPaths"}, 0};

static Info<std::string> MakeISOPathConfigInfo(size_t idx)
{
  return Config::Info<std::string>{{Config::System::Main, "General", fmt::format("ISOPath{}", idx)},
                                   ""};
}

#ifdef HAS_LIBMGBA
const std::array<Info<std::string>, 2> MAIN_GBA_ROM_PATHS{
    Info<std::string>{{System::Main, "GBA", "Rom1"}, ""},
    Info<std::string>{{System::Main, "GBA", "GBPlayerRom"}, ""},
};
#endif

const Info<std::string> MAIN_THEME_NAME{{System::Main, "Interface", "ThemeName"},
                                        DEFAULT_THEME_DIR};
const Info<std::string> MAIN_ANALYTICS_ID{{System::Main, "Analytics", "ID"}, ""};
const Info<std::string> MAIN_BLUETOOTH_PASSTHROUGH_LINK_KEYS{
    {System::Main, "BluetoothPassthrough", "LinkKeys"}, ""};

const char* GetDirectoryForRegion(DiscIO::Region region, RegionDirectoryStyle style)
{
  if (region == DiscIO::Region::NTSC_J)
    return style == RegionDirectoryStyle::Legacy ? JAP_DIR : JPN_DIR;
  if (region == DiscIO::Region::DEV)
    return DEV_DIR;
  return region == DiscIO::Region::NTSC_U ? USA_DIR : EUR_DIR;
}

std::string GetBootROMPath(const std::string& region_directory)
{
  const std::string path =
      File::GetUserPath(D_GCUSER_IDX) + DIR_SEP + region_directory + DIR_SEP GC_IPL;
  return path;
}

std::string GetGCIFolderPath(std::string configured_folder, ExpansionInterface::Slot slot)
{
  return fmt::format("{}{}/Card {}", File::GetUserPath(D_GCUSER_IDX), region_dir,
                     is_slot_a ? 'A' : 'B');
}
}  // namespace Config
"""

GRAPHICS_CPP = """\
const Info<AspectMode> GFX_ASPECT_RATIO{{System::GFX, "Settings", "AspectRatio"}, AspectMode::Auto};
const Info<float> GFX_ASPECT_SLOP{
    {System::GFX, "Settings", "WidescreenHeuristicAspectRatioSlop"}, 0.11f};
const Info<float> GFX_WIDESCREEN_RATIO{
    {System::GFX, "Settings", "WidescreenHeuristicWidescreenRatio"}, (16 / 9.f) / (4 / 3.f)};
"""

NETPLAY_CPP = """\
static constexpr u16 DEFAULT_LISTEN_PORT = 2626;
const Info<u16> NETPLAY_HOST_PORT{{System::Main, "NetPlay", "HostPort"}, DEFAULT_LISTEN_PORT};
const Info<std::string> NETPLAY_NICKNAME{{System::Main, "NetPlay", "Nickname"}, "Player"};
const Info<std::string> NETPLAY_INDEX_PASSWORD{{System::Main, "NetPlay", "IndexPassword"}, ""};
"""

UI_CPP = """\
#ifdef ANDROID
const Info<bool> MAIN_USE_GAME_COVERS{{System::Main, "General", "UseGameCovers"}, true};
#else
const Info<bool> MAIN_USE_GAME_COVERS{{System::Main, "General", "UseGameCovers"}, false};
#endif
"""

ACHIEVEMENTS_CPP = """\
#ifdef USE_RETRO_ACHIEVEMENTS
const Info<std::string> RA_USERNAME{{System::Achievements, "Achievements", "Username"}, ""};
const Info<std::string> RA_API_TOKEN{{System::Achievements, "Achievements", "ApiToken"}, ""};
#endif  // USE_RETRO_ACHIEVEMENTS
"""

LOG_MANAGER_CPP = """\
const Config::Info<LogLevel> LOGGER_VERBOSITY{{Config::System::Logger, "Options", "Verbosity"},
                                              LogLevel::LNOTICE};

LogManager::LogManager()
{
  m_log[LogType::AUDIO] = {"Audio", "Audio Emulator"};
  m_log[LogType::HOST_GPU] = {"Host GPU", "Host GPU"};
#ifdef _WIN32
  m_log[LogType::REGISTRY] = {"Registry", "Registry"};
#endif

  for (auto& container : m_log)
  {
    container.m_enable = Config::Get(
        Config::Info<bool>{{Config::System::Logger, "Logs", container.m_short_name}, false});
  }
}
"""

BASE_LOADER_CPP = """\
const std::map<Config::System, int> system_to_ini = {
    {Config::System::Main, F_DOLPHINCONFIG_IDX},
    {Config::System::GCPad, F_GCPADCONFIG_IDX},
    {Config::System::WiiPad, F_WIIPADCONFIG_IDX},
    {Config::System::GCKeyboard, F_GCKEYBOARDCONFIG_IDX},
    {Config::System::GFX, F_GFXCONFIG_IDX},
    {Config::System::Logger, F_LOGGERCONFIG_IDX},
    {Config::System::DualShockUDPClient, F_DUALSHOCKUDPCLIENTCONFIG_IDX},
    {Config::System::FreeLook, F_FREELOOKCONFIG_IDX},
    {Config::System::Achievements, F_RETROACHIEVEMENTSCONFIG_IDX},
    // Config::System::Session should not be added to this list
};

  void Load(Config::Layer* layer) override
  {
    // List of settings that under no circumstances should be loaded from the global config INI.
    static const auto s_setting_disallowed = {
        &Config::MAIN_MEMORY_CARD_SIZE.GetLocation(),
    };
  }

  void Save(Config::Layer* layer) override
  {
    for (const auto& system : system_to_ini)
    {
      inis[system.first].Load(File::GetUserPath(system.second));
    }
  }
"""

FILE_UTIL_CPP = """\
static void RebuildUserDirectories(unsigned int dir_index)
{
  switch (dir_index)
  {
  case D_USER_IDX:
    s_user_paths[D_GCUSER_IDX] = s_user_paths[D_USER_IDX] + GC_USER_DIR DIR_SEP;
    s_user_paths[D_WIIROOT_IDX] = s_user_paths[D_USER_IDX] + WII_USER_DIR DIR_SEP;
    s_user_paths[D_CONFIG_IDX] = s_user_paths[D_USER_IDX] + CONFIG_DIR DIR_SEP;
    s_user_paths[D_STATESAVES_IDX] = s_user_paths[D_USER_IDX] + STATESAVES_DIR DIR_SEP;
    s_user_paths[D_WIISYSCONF_IDX] = s_user_paths[D_WIIROOT_IDX] + WII_SYSCONF_DIR DIR_SEP;
    s_user_paths[F_DOLPHINCONFIG_IDX] = s_user_paths[D_CONFIG_IDX] + DOLPHIN_CONFIG;
    s_user_paths[F_GCPADCONFIG_IDX] = s_user_paths[D_CONFIG_IDX] + GCPAD_CONFIG;
    s_user_paths[F_WIIPADCONFIG_IDX] = s_user_paths[D_CONFIG_IDX] + WIIPAD_CONFIG;
    s_user_paths[F_GCKEYBOARDCONFIG_IDX] = s_user_paths[D_CONFIG_IDX] + GCKEYBOARD_CONFIG;
    s_user_paths[F_GFXCONFIG_IDX] = s_user_paths[D_CONFIG_IDX] + GFX_CONFIG;
    s_user_paths[F_LOGGERCONFIG_IDX] = s_user_paths[D_CONFIG_IDX] + LOGGER_CONFIG;
    s_user_paths[F_DUALSHOCKUDPCLIENTCONFIG_IDX] =
        s_user_paths[D_CONFIG_IDX] + DUALSHOCKUDPCLIENT_CONFIG;
    s_user_paths[F_FREELOOKCONFIG_IDX] = s_user_paths[D_CONFIG_IDX] + FREELOOK_CONFIG;
    s_user_paths[F_RETROACHIEVEMENTSCONFIG_IDX] =
        s_user_paths[D_CONFIG_IDX] + RETROACHIEVEMENTS_CONFIG;
    break;

  case D_WIIROOT_IDX:
    s_user_paths[D_WIISYSCONF_IDX] = s_user_paths[D_WIIROOT_IDX] + WII_SYSCONF_DIR DIR_SEP;
    break;
  }
}
"""

COMMON_PATHS_H = """\
#define DIR_SEP "/"
#ifdef _WIN32
#define CONFIG_DIR "Windows"
#endif
#define EUR_DIR "EUR"
#define USA_DIR "USA"
#define JAP_DIR "JAP"
#define GC_USER_DIR "GC"
#define WII_USER_DIR "Wii"
#define CONFIG_DIR "Config"
#define STATESAVES_DIR "StateSaves"
#define WII_SYSCONF_DIR "shared2" DIR_SEP "sys"
#define DEFAULT_THEME_DIR "Clean"
#define DOLPHIN_CONFIG "Dolphin.ini"
#define GCPAD_CONFIG "GCPadNew.ini"
#define WIIPAD_CONFIG "WiimoteNew.ini"
#define GCKEYBOARD_CONFIG "GCKeyNew.ini"
#define GFX_CONFIG "GFX.ini"
#define LOGGER_CONFIG "Logger.ini"
#define DUALSHOCKUDPCLIENT_CONFIG "DSUClient.ini"
#define FREELOOK_CONFIG "FreeLook.ini"
#define RETROACHIEVEMENTS_CONFIG "RetroAchievements.ini"
#define GC_IPL "IPL.bin"
"""

VIDEO_CONFIG_H = "\n".join(
    f"enum class {name} : int\n{{\n  {body}\n}};"
    for name, body in (
        ("AspectMode", "Auto,  // ~4:3 or ~16:9\n  ForceWide"), ("StereoMode", "Off"), ("ShaderCompilationMode", "Synchronous"),
        ("TextureFilteringMode", "Default"), ("AnisotropicFilteringMode", "Default = -1"), ("OutputResamplingMode", "Default"),
        ("ColorCorrectionRegion", "SMPTE_NTSCM"), ("TriState", "Off"), ("FrameDumpResolutionType", "WindowResolution"), ("VertexLoaderType", "Native"),
    )
)

GCPAD_EMU_CPP = """\
GCPad::GCPad(const unsigned int index) : m_index(index)
{
  // buttons
  groups.emplace_back(m_buttons = new ControllerEmu::Buttons(BUTTONS_GROUP));
  for (const char* named_button : {A_BUTTON, B_BUTTON})
  {
    m_buttons->AddInput(Translatability::DoNotTranslate, named_button);
  }
  m_buttons->AddInput(Translatability::Translate, START_BUTTON, _trans("START"));

  // sticks
  groups.emplace_back(m_main_stick = new ControllerEmu::OctagonAnalogStick(
                          MAIN_STICK_GROUP, _trans("Control Stick"), MAIN_STICK_GATE_RADIUS));

  // triggers
  groups.emplace_back(m_triggers = new ControllerEmu::MixedTriggers(TRIGGERS_GROUP));
  for (const char* named_trigger : {L_DIGITAL, L_ANALOG})
  {
    m_triggers->AddInput(Translatability::Translate, named_trigger);
  }

  // dpad
  groups.emplace_back(m_dpad = new ControllerEmu::Buttons(DPAD_GROUP));
  for (const char* named_direction : named_directions)
  {
    m_dpad->AddInput(Translatability::Translate, named_direction);
  }

  // rumble
  groups.emplace_back(m_rumble = new ControllerEmu::ControlGroup(RUMBLE_GROUP));
  m_rumble->AddOutput(Translatability::Translate, _trans("Motor"));

  // options
  groups.emplace_back(m_options = new ControllerEmu::ControlGroup(OPTIONS_GROUP));
  m_options->AddSetting(
      &m_always_connected_setting,
      {_trans("Always Connected"), nullptr,
       _trans("If checked, the emulated controller is always connected.")},
      false);
}

std::string GCPad::GetName() const
{
  return std::string("GCPad") + char('1' + m_index);
}

void GCPad::LoadDefaults(const ControllerInterface& ciface)
{
  EmulatedController::LoadDefaults(ciface);

#ifdef ANDROID
  // Rumble
  m_rumble->SetControlExpression(0, "`Android/0/Device Sensors:Motor 0`");
#else
  m_buttons->SetControlExpression(0, "`X`");
#endif
}
"""

GCPAD_EMU_H = """\
  static constexpr ControlState MAIN_STICK_GATE_RADIUS = 0.7937125;

  static constexpr const char* BUTTONS_GROUP = _trans("Buttons");
  static constexpr const char* MAIN_STICK_GROUP = "Main Stick";
  static constexpr const char* DPAD_GROUP = _trans("D-Pad");
  static constexpr const char* TRIGGERS_GROUP = _trans("Triggers");
  static constexpr const char* RUMBLE_GROUP = _trans("Rumble");
  static constexpr const char* OPTIONS_GROUP = _trans("Options");
  static constexpr const char* A_BUTTON = "A";
  static constexpr const char* B_BUTTON = "B";
  static constexpr const char* START_BUTTON = "Start";
  static constexpr const char* L_DIGITAL = _trans("L");
  static constexpr const char* L_ANALOG = _trans("L-Analog");
"""

CONTROLLER_EMU_H = """\
constexpr const char* DIRECTION_UP = _trans("Up");
constexpr const char* DIRECTION_DOWN = _trans("Down");
constexpr const char* DIRECTION_LEFT = _trans("Left");
constexpr const char* DIRECTION_RIGHT = _trans("Right");

constexpr const char* named_directions[] = {DIRECTION_UP, DIRECTION_DOWN, DIRECTION_LEFT,
                                            DIRECTION_RIGHT};
"""

CONTROL_GROUP_CPP = """\
  AddSetting(value, {_trans("Virtual Notches"), _trans("deg")}, 0, 0, max_virtual_notch_deg);
  AddSetting(value, {_trans("Dead Zone"), _trans("%")}, 0, 0, maximum_deadzone);
  const std::string group(base + name + "/");
    sec->Set(group + c->name, expression, "");
    sec->Set(group + c->name + "/Range", c->control_ref->range * 100.0, 100.0);
"""

ANALOG_STICK_CPP = """\
  for (auto& named_direction : named_directions)
    AddInput(Translatability::Translate, named_direction);

  AddInput(Translatability::Translate, _trans("Modifier"));
  AddVirtualNotchSetting(&m_virtual_notch_setting, 45);
  AddSetting(&m_gate_size_setting,
      {_trans("Gate Size"),
      gate_radius * 100, 0.01, 100);
"""

MIXED_TRIGGERS_CPP = """\
  AddDeadzoneSetting(&m_deadzone_setting, 25);
  AddSetting(&m_threshold_setting,
             {_trans("Threshold"),
             90, 1, 100);
"""

STICK_GATE_CPP = """\
constexpr auto CALIBRATION_CONFIG_NAME = "Calibration";
constexpr auto CENTER_CONFIG_NAME = "Center";
  static constexpr char center_format[] = "{:.2f} {:.2f}";
  AddDeadzoneSetting(&m_deadzone_setting, 50);
    section->Set(group + modifier_input->name + "/Range", modifier_input->control_ref->range * 100,
                 50.0);
  section->Set(group + CALIBRATION_CONFIG_NAME, Join(scaled_calibration), "");
  section->Set(group + CENTER_CONFIG_NAME, center_data, fmt::format(center_format, 0.0, 0.0));
"""

NAMED = {
    19: "Up", 20: "Down", 21: "Left", 22: "Right", 96: "Button A", 97: "Button B", 99: "Button X", 100: "Button Y",
    102: "Button L1", 103: "Button R1", 104: "Button L2", 105: "Button R2", 106: "Button L3", 107: "Button R3",
    108: "Start", 109: "Select",
}
KEY_NAMES = [NAMED.get(code, f"Key {code}") for code in range(112)]
ANDROID_CPP = (
    'std::string SOURCE = "Android";\n'
    "const std::array<std::string_view, MAX_KEYCODE + 1> KEYCODE_NAMES = {\n"
    + "".join(f'    "{name}",\n' for name in KEY_NAMES)
    + """\
};
  return std::string(KEYCODE_NAMES[keycode]);
  explicit AndroidKey(int keycode) : AndroidInput(ConstructKeyName(keycode)), m_keycode(keycode) {}
    m_name = GetJString(env, j_name);
  std::string GetName() const override { return m_name; }

  std::string GetSource() const override { return SOURCE; }
      {AINPUT_SOURCE_JOYSTICK, "Axis"},  // The typical source for all axes on a gamepad
    return fmt::format("{} ", it->second);
  const char sign = negative ? '-' : '+';
  return fmt::format("{}{}{}", ConstructAxisNamePrefix(source), axis, sign);
    return m_controller_number != 0 ? std::make_optional(m_controller_number) : std::nullopt;
"""
)

SETTINGS_PRESENTER_KT = """\
        sl.add(
            StringSingleChoiceSetting(
                AdHocStringSetting(Settings.FILE_GAME_SETTINGS_ONLY, "Controls", profileKey, ""),
            )
        )
            AdHocBooleanSetting(
                Settings.FILE_LOGGER, Settings.SECTION_LOGGER_LOGS, logType.first, false
            ).setBoolean(settings!!, value)
"""

BOOLEAN_KT = """\
enum class BooleanSetting(
    private val file: String,
    private val section: String,
    private val key: String,
    private val defaultValue: Boolean
) : AbstractBooleanSetting {
    // These entries have the same names and order as in C++, just for consistency.
    MAIN_SKIP_IPL(Settings.FILE_DOLPHIN, Settings.SECTION_INI_CORE, "SkipIPL", false),
    MAIN_COVERS(Settings.FILE_DOLPHIN, "general", "usegamecovers", true),
    MAIN_SHOW_INPUT_OVERLAY(
        Settings.FILE_DOLPHIN,
        Settings.SECTION_INI_ANDROID,
        "ShowInputOverlay",
        true
    ),
    SYSCONF_SCREENSAVER(Settings.FILE_SYSCONF, "IPL", "SSV", false);

    override val isOverridden: Boolean
        get() = NativeConfig.isOverridden(file, section, key)
}
"""

INT_KT = """\
) : AbstractIntSetting {
    // Defaults to GameCube controller 1
    MAIN_CONTROL_SCALE(Settings.FILE_DOLPHIN, Settings.SECTION_INI_ANDROID, "ControlScale", 50),
    MAIN_IR_MODE(Settings.FILE_DOLPHIN, Settings.SECTION_INI_ANDROID, "IRMode", InputOverlayPointer.MODE_FOLLOW);
}
"""

FLOAT_KT = """\
) : AbstractFloatSetting {
    MAIN_EMULATION_SPEED(Settings.FILE_DOLPHIN, Settings.SECTION_INI_CORE, "EmulationSpeed", 1.0f);
}
"""

STRING_KT = """\
) : AbstractStringSetting {
    NETPLAY_GAME(Settings.FILE_DOLPHIN, "NetPlay", "Game", "");
}
"""

SETTINGS_KT = """\
    companion object {
        const val FILE_DOLPHIN = "Dolphin"
        const val FILE_SYSCONF = "SYSCONF"
        const val SECTION_INI_ANDROID = "Android"
        const val SECTION_INI_CORE = "Core"
    }

    fun saveSettings() {
        if (!isGameSpecific) {
            MappingCommon.save()
"""

INPUT_CONFIG_CPP = """\
bool InputConfig::LoadConfig()
{
  if (inifile.Load(File::GetUserPath(D_CONFIG_IDX) + m_ini_name + ".ini") &&
      !inifile.GetSections().empty())
  {
    return true;
  }
  else
  {
    m_controllers[0]->LoadDefaults(g_controller_interface);
    return false;
  }
}

void InputConfig::SaveConfig()
{
  std::string ini_filename = File::GetUserPath(D_CONFIG_IDX) + m_ini_name + ".ini";
  inifile.Load(ini_filename);
  inifile.Save(ini_filename);
}
"""

INI_FILE_CPP = """\
bool IniFile::Save(const std::string& filename)
{
  std::string temp = File::GetTempFilenameForAtomicWrite(filename);
  File::OpenFStream(out, temp, std::ios::out);
  return File::RenameSync(temp, filename);
}
"""

GRADLE_KTS = """\
android {
    defaultConfig {
        applicationId = "org.dolphinemu.dolphinemu"
        minSdk = 24
        targetSdk = 37
    }
}
"""

CMAKELISTS = """\
option(USE_MGBA "Enables GBA controllers emulation using libmgba" ON)
option(USE_RETRO_ACHIEVEMENTS "Enables integration with retroachievements.org" ON)
"""

HOTKEYS_H = """\
enum Hotkey
{
  HK_OPEN,
#ifdef ANDROID
  HK_MENU,
#endif

  HK_TOGGLE_THROTTLE,

  HK_SAVE_STATE_SLOT_1,
  HK_SAVE_STATE_SLOT_2,
  HK_SAVE_STATE_SLOT_SELECTED,

  NUM_HOTKEYS,
};

enum HotkeyGroup : int
{
  HKGP_GENERAL,
  HKGP_SPEED,
  HKGP_SAVE_STATE,

  NUM_HOTKEY_GROUPS,
};
"""

HOTKEYS_CPP = """\
constexpr std::array<const char*, NUM_HOTKEYS> s_hotkey_labels{{
    _trans("Open"),
#ifdef ANDROID
    _trans("Emulation Menu"),
#endif

    // i18n: a verb.
    _trans("Disable Emulation Speed Limit"),

    _trans("Save State Slot 1"),
    _trans("Save State Slot 2"),
    _trans("Save to Selected Slot")
}};

static InputConfig s_config("Hotkeys", _trans("Hotkeys"), "Hotkeys", "Hotkeys");

constexpr std::array<HotkeyGroupInfo, NUM_HOTKEY_GROUPS> s_groups_info = {
#ifdef USE_RETRO_ACHIEVEMENTS
    {{_trans("General"), HK_OPEN, HK_MENU},
#else   // USE_RETRO_ACHIEVEMENTS
    {{_trans("General"), HK_OPEN, HK_OPEN},
#endif  // USE_RETRO_ACHIEVEMENTS
     {_trans("Emulation Speed"), HK_TOGGLE_THROTTLE, HK_TOGGLE_THROTTLE},
     {_trans("Save State"), HK_SAVE_STATE_SLOT_1, HK_SAVE_STATE_SLOT_SELECTED, true}}};

HotkeyManager::HotkeyManager()
{
        (m_keys[group] = new ControllerEmu::Buttons(s_groups_info[group].name));
      m_keys[group]->AddInput(ControllerEmu::Translatability::Translate, s_hotkey_labels[key]);
}

std::string HotkeyManager::GetName() const
{
  return "Hotkeys";
}

void HotkeyManager::LoadDefaults(const ControllerInterface& ciface)
{
#ifndef ANDROID
        ->control_ref->SetExpression(expression);
#endif
}
"""

SCHEDULER_CPP = """\
void HandleHotkeys()
{
  if (IsHotkey(HK_MENU))
    OpenMenu();
  if (IsHotkey(HK_TOGGLE_THROTTLE))
    Toggle();
  if (IsHotkey(HK_SAVE_STATE_SLOT_1 + i))
    Save(i + 1);
  if (IsHotkey(HK_SAVE_STATE_SLOT_SELECTED))
    SaveSelected();
}

const std::vector<int>& GetSupportedHotkeys()
{
  static const std::vector<int> supported = [] {
    std::vector<int> hotkeys{
        // General
        HK_MENU,
        HK_TOGGLE_THROTTLE,
    };

    hotkeys.insert(hotkeys.end(),
                   {HK_SAVE_STATE_SLOT_SELECTED});

    for (u32 i = 0; i < State::NUM_STATES; ++i)
      hotkeys.push_back(HK_SAVE_STATE_SLOT_1 + i);

    return hotkeys;
  }();

  return supported;
}
"""

FILES = {
    **{path: "" for path in dolphin.INFO_FILES},
    dolphin.HOTKEYS_H: HOTKEYS_H,
    dolphin.HOTKEYS: HOTKEYS_CPP,
    dolphin.HOTKEY_SCHEDULER: SCHEDULER_CPP,
    dolphin.STATE_H: "static const u32 NUM_STATES = 2;\n",
    dolphin.MAIN_SETTINGS: MAIN_SETTINGS_CPP,
    f"{dolphin.CORE}Core/Config/GraphicsSettings.cpp": GRAPHICS_CPP,
    f"{dolphin.CORE}Core/Config/NetplaySettings.cpp": NETPLAY_CPP,
    f"{dolphin.CORE}Core/Config/UISettings.cpp": UI_CPP,
    f"{dolphin.CORE}Core/Config/AchievementSettings.cpp": ACHIEVEMENTS_CPP,
    f"{dolphin.CORE}Core/Config/FreeLookSettings.cpp": 'const Info<bool> FREE_LOOK_ENABLED{{System::FreeLook, "General", "Enabled"}, false};\n',
    f"{dolphin.CORE}Core/Config/SYSCONFSettings.cpp": 'const Info<u32> SYSCONF_LANGUAGE{{System::SYSCONF, "IPL", "LNG"},\n    static_cast<u32>(GetDefaultLanguage())};\n',
    f"{dolphin.CORE}Core/Config/SessionSettings.cpp": 'const Info<bool> SESSION_USE_FMA{{System::Session, "Core", "UseFMA"}, CPUInfo().bFMA};\n',
    f"{dolphin.CORE}Core/Config/WiimoteSettings.cpp": 'const Info<WiimoteSource> WIIMOTE_1_SOURCE{{System::WiiPad, "Wiimote1", "Source"},\n    WiimoteSource::Emulated};\n',
    dolphin.INFO_FILES[-1]: 'const Config::Info<int> SERVER_PORT{{Config::System::DualShockUDPClient, "Server", "Port"}, 0};\n',
    dolphin.LOG_MANAGER: LOG_MANAGER_CPP,
    dolphin.BASE_LOADER: BASE_LOADER_CPP,
    dolphin.FILE_UTIL: FILE_UTIL_CPP,
    dolphin.COMMON_PATHS: COMMON_PATHS_H,
    dolphin.MEMMAP: "constexpr u32 MEM1_SIZE_RETAIL = 0x01800000U;\n",
    dolphin.MAIN_SETTINGS_H: "enum class ShowCursor\n{\n  Never\n};\nconst char* GetDirectoryForRegion(DiscIO::Region region,\n"
    "                                  RegionDirectoryStyle style = RegionDirectoryStyle::Legacy);\n",
    dolphin.VIDEO_COMMON_H: "constexpr u32 EFB_WIDTH = 640u;\nconstexpr u32 EFB_HEIGHT = 528u;\nconstexpr u32 MAX_XFB_WIDTH = 720u;\n",
    dolphin.FRAMEBUFFER_MANAGER: "  u32 new_efb_width = std::max(EFB_WIDTH * static_cast<int>(m_efb_scale), 1u);\n  u32 new_efb_height = std::max(EFB_HEIGHT * static_cast<int>(m_efb_scale), 1u);\n",
    dolphin.VIDEO_INTERFACE: "      !running_fifo_log)\n    return ratio * (4.0f / 3.0f);  // Scale to 4:3\n  else\n    return (4.0f / 3.0f);\n",
    dolphin.BUTTONS: "Buttons::Buttons(const std::string& name_) : ControlGroup(name_, GroupType::Buttons)\n{\n}\n",
    f"{dolphin.CORE}VideoCommon/VideoConfig.h": VIDEO_CONFIG_H,
    f"{dolphin.CORE}Core/PowerPC/PowerPC.h": "enum class CPUCore\n{\n  Interpreter = 0,\n  JITARM64 = 4,\n};\n",
    f"{dolphin.CORE}Core/Config/FreeLookSettings.h": "enum class ControlType : int\n{\n  SixAxis\n};\n",
    f"{dolphin.CORE}AudioCommon/Enums.h": "enum class DPL2Quality : int\n{\n  Lowest = 0\n};\n",
    f"{dolphin.CORE}Core/HW/EXI/EXI_Device.h": "enum class EXIDeviceType : int\n{\n  Dummy,\n  // Converted to MemoryCard internally.\n  MemoryCardFolder = 8,\n  None = 0xFF\n};\n",
    f"{dolphin.CORE}Core/HW/HSP/HSP_Device.h": "enum class HSPDeviceType : int\n{\n  None\n};\n",
    f"{dolphin.CORE}Common/Logging/Log.h": "enum class LogLevel : int\n{\n  LNOTICE = 1,\n  LERROR = 2,\n};\n",
    f"{dolphin.CORE}DiscIO/Enums.h": "enum class Region\n{\n  NTSC_J = 0\n};\n",
    f"{dolphin.CORE}Core/HW/SI/SI_Device.h": "enum SIDevices : int\n{\n  SIDEVICE_NONE,\n  SIDEVICE_GC_CONTROLLER = 6,\n  // Not a valid device.\n  SIDEVICE_COUNT,\n};\n",
    f"{dolphin.CORE}Core/HW/Wiimote.h": "enum class WiimoteSource\n{\n  None = 0,\n  Emulated = 1,\n};\n",
    dolphin.GCPAD: 'static InputConfig s_config("GCPadNew", _trans("Pad"), "GCPad", "Pad");\n    for (unsigned int i = 0; i < 4; ++i)\n',
    dolphin.GCPAD_EMU: GCPAD_EMU_CPP,
    dolphin.GCPAD_EMU_H: GCPAD_EMU_H,
    dolphin.INPUT_CONFIG: INPUT_CONFIG_CPP,
    dolphin.INI_FILE: INI_FILE_CPP,
    dolphin.MAPPING_JNI: "  Wiimote::GetConfig()->SaveConfig();\n  HotkeyManagerEmu::GetConfig()->SaveConfig();\n",
    dolphin.MAPPING_COMMON: '      alternations.push_back(fmt::format("@({})", fmt::join(alternation, "+")));\n',
    dolphin.CONTROLLER_EMU: '  if (sec->Get("Device", &defdev, "") && !defdev.empty())\n'
    '  sec->Set("Device", GetDefaultDevice().ToString(), "");\n',
    dolphin.CONTROLLER_EMU_H: CONTROLLER_EMU_H,
    dolphin.CONTROL_GROUP: CONTROL_GROUP_CPP,
    dolphin.ANALOG_STICK: ANALOG_STICK_CPP,
    dolphin.MIXED_TRIGGERS: MIXED_TRIGGERS_CPP,
    dolphin.STICK_GATE: STICK_GATE_CPP,
    dolphin.ANDROID_INPUT: ANDROID_CPP,
    dolphin.CORE_DEVICE: '    return fmt::format("{}/{}/{}", source, cid, name);\n'
    "  std::getline(ss, source, '/');\n  std::getline(ss, name, '/');\n  std::getline(ss, name);\n",
    dolphin.CONTROLLER_INTERFACE: "      device->SetId(*preferred_id);\n",
    f"{dolphin.CORE}Core/IOS/USB/USB_KBD.cpp": "  ini.Load(File::GetUserPath(F_DOLPHINCONFIG_IDX));\n",
    dolphin.EXPRESSIONS: "    case '`':\n  case '@':\n    return Token(TOK_HOTKEY);\n    m_final_input = std::move(m_modifiers.back());\n",
    f"{dolphin.MODEL}BooleanSetting.kt": BOOLEAN_KT,
    f"{dolphin.MODEL}IntSetting.kt": INT_KT,
    f"{dolphin.MODEL}FloatSetting.kt": FLOAT_KT,
    f"{dolphin.MODEL}StringSetting.kt": STRING_KT,
    dolphin.SETTINGS_KT: SETTINGS_KT,
    dolphin.LOG_SWITCH: "    AdHocBooleanSetting(\n        Settings.FILE_LOGGER,\n        Settings.SECTION_LOGGER_LOGS,\n        key,\n        false\n    ),\n",
    dolphin.SETTINGS_PRESENTER: SETTINGS_PRESENTER_KT,
    dolphin.DIRECTORIES: '        return File(externalPath, "dolphin-emu")\n'
    "            preferLegacyUserDirectory(context) && PermissionsHandler.hasWriteAccess(context)\n"
    "            context.getExternalFilesDir(null)\n        val preferences: SharedPreferences\n",
    dolphin.PRESENTER: "            Intent(Intent.ACTION_OPEN_DOCUMENT_TREE)\n"
    "        activity.contentResolver.takePersistableUriPermission(uri, takeFlags)\n        dirToAdd = uri.toString()\n",
    dolphin.GAME_CACHE: "                setIsoPaths(paths + path)\n",
    f"{dolphin.APP}settings.gradle.kts": 'include(":app")\n',
    dolphin.GRADLE: GRADLE_KTS,
    dolphin.CMAKE: CMAKELISTS,
    dolphin.SCM: 'set(DOLPHIN_VERSION_MAJOR "2609")\nset(DOLPHIN_VERSION_MINOR "2")\n',
}


def tree(**changes):
    """A `DictTree` over the made-up tree, with named files replaced or added (`tree(**{path: text})`)."""
    return DictTree({**FILES, **changes})


def edit(path, old, new):
    """The tree with one file's `old` text replaced by `new`; `old` must be there."""
    assert old in FILES[path], old
    return tree(**{path: FILES[path].replace(old, new)})


def keys_of(scan, file=dolphin.DOLPHIN):
    return {key.key: key for key in scan.facts.keys if key.file == file}


def problem(changed, match):
    with pytest.raises(ScanError, match=match):
        dolphin.scan(changed)


class Tags:
    def tags(self, url):
        assert url == dolphin.SOURCE
        return {name: f"{name}-commit" for name in ("5.0", "2512", "2609", "2609a", "2609b", "2606a", "v2700")}


def test_the_scanner_is_registered_and_takes_the_newest_monthly_tag():
    assert SCANNERS["dolphin"] is dolphin
    release = dolphin.newest(Tags())
    assert (release.name, release.ref, release.commit) == ("2609b", "refs/tags/2609b", "2609b-commit")


def test_the_whole_commit_is_fetched_before_the_first_read():  # else each of some 1,900 files is a download of its own
    fetches = []

    class Recording(DictTree):
        def fetch(self, paths):
            fetches.append((list(paths), len(self.reads)))

    recording = Recording(FILES)
    dolphin.scan(recording)
    assert fetches[0] == (recording.paths(), 0)


# --- the settings C++ declares


def test_every_shape_of_declaration_is_read():
    keys = keys_of(dolphin.scan(tree()))
    assert keys["Core", "SkipIPL"] == Key("Dolphin.ini", ("Core", "SkipIPL"), "bool", "True")  # on one line
    assert keys["Core", "CPUCore"].type == "enum" and keys["Core", "CPUCore"].default is None  # over two, a call
    assert keys["Core", "SIDevice0"].default == "6" and keys["Core", "SIDevice1"].default == "0"  # in a function's array
    assert keys["GBA", "Rom1"].default == keys["GBA", "GBPlayerRom"].default == ""  # in an array, under a feature
    assert keys["General", "ISOPath{n}"] == Key(
        "Dolphin.ini", ("General", "ISOPath{n}"), "picker_uri", "", list_=ListRule(0, ("General", "ISOPaths"))
    )


def test_a_byte_is_written_as_a_number_where_wider_unsigned_types_are_hexadecimal():
    declared = 'const Info<u8> GFX_CLEAR{{System::GFX, "Hacks", "EFBToTextureClearByte"}, 16};\n'
    path = f"{dolphin.CORE}Core/Config/GraphicsSettings.cpp"
    gfx = keys_of(dolphin.scan(tree(**{path: FILES[path] + declared})), "GFX.ini")
    assert (gfx["Hacks", "EFBToTextureClearByte"].type, gfx["Hacks", "EFBToTextureClearByte"].default) == ("int", "16")


def test_defaults_are_as_dolphin_writes_them():
    scan = dolphin.scan(tree())
    keys, gfx = keys_of(scan), keys_of(scan, "GFX.ini")
    assert keys["Core", "SyncGpuMinDistance"].default == "-200000"
    assert keys["Core", "WiiSDCardFilesize"] == Key("Dolphin.ini", ("Core", "WiiSDCardFilesize"), "hex", "0x0000000000000000")
    assert keys["Core", "MEM1Size"].default == "0x01800000"  # a constant in another header
    assert keys["NetPlay", "HostPort"] == Key("Dolphin.ini", ("NetPlay", "HostPort"), "hex", "0x0a42")  # a constant of the file
    assert keys["Core", "EmulationSpeed"].default == "1.0" and gfx["Settings", "WidescreenHeuristicAspectRatioSlop"].default == "0.11"
    assert keys["Interface", "ThemeName"].default == "Clean"
    assert keys["Core", "CustomRTCValue"].default is None  # arithmetic
    assert gfx["Settings", "WidescreenHeuristicWidescreenRatio"].default is None


def test_an_android_build_decides_what_is_compiled():
    keys = keys_of(dolphin.scan(tree()))
    assert ("DSP", "WASAPIDevice") not in keys
    assert keys["Core", "CPUThread"].default == "True" and keys["General", "UseGameCovers"].default == "True"


def test_an_enums_values_are_its_headers():
    scan = dolphin.scan(tree())
    assert keys_of(scan)["Core", "SlotA"] == Key(
        "Dolphin.ini", ("Core", "SlotA"), "enum", "8", values=(("0", "Dummy"), ("8", "MemoryCardFolder"), ("255", "None"))
    )
    assert keys_of(scan)["Core", "SIDevice0"].values == (("0", "SIDEVICE_NONE"), ("6", "SIDEVICE_GC_CONTROLLER"))  # no sentinel
    assert keys_of(scan, "WiimoteNew.ini")["Wiimote1", "Source"].default == "1"


def test_a_setting_dolphin_never_loads_from_its_file_isnt_a_key_of_it():
    assert ("Core", "MemoryCardSize") not in keys_of(dolphin.scan(tree()))
    loaded = keys_of(dolphin.scan(edit(dolphin.BASE_LOADER, "        &Config::MAIN_MEMORY_CARD_SIZE.GetLocation(),\n", "")))
    assert loaded["Core", "MemoryCardSize"].default == "-1"


def test_an_enum_dolphin_writes_in_hex_is_a_scanner_problem():
    problem(edit(f"{dolphin.CORE}VideoCommon/VideoConfig.h", "enum class StereoMode : int", "enum class StereoMode : u32"), r"VideoConfig\.h: StereoMode is unsigned now")


def test_the_log_types_are_switches():  # the one under #ifdef _WIN32 isn't here
    assert keys_of(dolphin.scan(tree()), "Logger.ini") == {
        ("Options", "Verbosity"): Key("Logger.ini", ("Options", "Verbosity"), "enum", "1", values=(("1", "LNOTICE"), ("2", "LERROR"))),
        ("Logs", "Audio"): Key("Logger.ini", ("Logs", "Audio"), "bool", "False"),
        ("Logs", "Host GPU"): Key("Logger.ini", ("Logs", "Host GPU"), "bool", "False"),
    }
    problem(edit(dolphin.LOG_MANAGER, '{"Audio", "Audio Emulator"}', "Named(AUDIO)"), r"LogManager\.cpp:6: can't read this log type")


def test_the_secrets():
    scan = dolphin.scan(tree())
    assert {(key.file, *key.key) for key in scan.facts.keys if key.secret} == {
        ("Dolphin.ini", "Analytics", "ID"), ("Dolphin.ini", "BluetoothPassthrough", "LinkKeys"), ("Dolphin.ini", "NetPlay", "IndexPassword"),
        ("Dolphin.ini", "NetPlay", "Nickname"), ("RetroAchievements.ini", "Achievements", "ApiToken"), ("RetroAchievements.ini", "Achievements", "Username"),
    }
    renamed = edit(f"{dolphin.CORE}Core/Config/AchievementSettings.cpp", '"ApiToken"', '"LoginToken"')
    problem(renamed, r"^RetroAchievements\.ini Achievements/ApiToken is gone, and what replaced it may be a secret$")


@pytest.mark.parametrize("old, new, message", [
    ("Info<int> MAIN_ISO_PATH_COUNT", "Info<s8> MAIN_ISO_PATH_COUNT", r"MainSettings\.cpp:43: General/ISOPaths has the C\+\+ type s8"),
    ("Info<int> MAIN_ISO_PATH_COUNT", "Info<Other::Region> MAIN_ISO_PATH_COUNT", r"MainSettings\.cpp:43: General/ISOPaths has the C\+\+ type Other::Region"),
    ("#ifdef HAS_LIBMGBA", "#ifdef HAS_VULKAN", r"MainSettings\.cpp:51: #if names HAS_VULKAN"),
    ("#if defined(ANDROID)", "#if defined(ANDROID) && X", r"MainSettings\.cpp:9: can't read #if defined\(ANDROID\) && X"),
    ('"General", "ISOPaths"}, 0}', '"General", COUNT_KEY}, 0}', r"MainSettings\.cpp:43: a setting whose key isn't text: COUNT_KEY"),
    ('"General", "ISOPaths"}, 0}', '"General", "ISOPaths"}, zero}', r"MainSettings\.cpp:43: can't read the default zero"),
    ('"General", "ISOPaths"}, 0}', '"General", "ISOPaths"}, 010}', r"MainSettings\.cpp:43: can't read the default 010"),
    ("const Info<int> MAIN_ISO_PATH_COUNT", "const Info<Wide<int>> MAIN_ISO_PATH_COUNT", r"MainSettings\.cpp:43: can't read the declaration of this setting"),
    ('MAIN_ISO_PATH_COUNT{{System::Main, "General", "ISOPaths"}, 0}', 'MAIN_ISO_PATH_COUNT({System::Main, "General", "ISOPaths"}, 0)', r"MainSettings\.cpp:43: can't read the declaration"),
    ("  return region == DiscIO::Region::NTSC_U ? USA_DIR", "  return region == DiscIO::Region::CHN ? CHN_DIR", r"the regions' folders are now CHN_DIR, DEV_DIR, EUR_DIR, JAP_DIR, JPN_DIR$"),
    ("EXIDeviceType::MemoryCardFolder", "EXIDeviceType::Tape", r"MainSettings\.cpp:19: ExpansionInterface::EXIDeviceType has no ExpansionInterface::EXIDeviceType::Tape"),
    ('{{System::Main, "Core", "SkipIPL"}', '{{System::Cheats, "Core", "SkipIPL"}', r"MainSettings\.cpp:6: no file for the system Cheats"),
    ('"Core", "SyncGpuMinDistance"', '"Core", "SkipIPL"', r"MainSettings\.cpp:15: Dolphin\.ini Core/SkipIPL is declared twice"),
    ("// Main.General\n", 'DECLARE_INFO(bool, NEW, System::Main, "Core", "New", true);\n', r"MainSettings\.cpp:42: can't read the declaration"),
    ("MAIN_ISO_PATH_COUNT{{System::Main,", "MAIN_ISO_PATH_COUNT{{Main,", r"MainSettings\.cpp:43: can't read the declaration"),
    ("// Main.General\n", "/* const Info<bool> OLD{{System::Main, \"Core\", \"Old\"}, true}; */\n", r"MainSettings\.cpp:42: a block comment"),
])
def test_a_declaration_the_scanner_cant_follow_is_a_scanner_problem(old, new, message):
    problem(edit(dolphin.MAIN_SETTINGS, old, new), message)


def test_a_setting_declared_in_another_file_is_a_scanner_problem():
    text = '\nconst Config::Info<bool> NEW{{Config::System::Main, "Core", "New"}, false};\n'
    problem(tree(**{f"{dolphin.CORE}Core/HW/New.cpp": text}), r"a file this scanner doesn't read: Source/Core/Core/HW/New\.cpp:2$")
    problem(tree(**{f"{dolphin.JNI}New.cpp": text}), r"Source/Android/jni/New\.cpp:2$")
    for shape in ('inline const Info<bool> NEW{{System::Main, "Core", "New"}, false};', 'Info<bool> NEW({System::Main, "Core", "New"}, false);', 'Info<bool> NEW{Location{System::Main, "Core", "New"}, false};'):
        problem(tree(**{f"{dolphin.CORE}Core/HW/New.h": shape + "\n"}), r"Source/Core/Core/HW/New\.h:1$")
    dolphin.scan(tree(**{f"{dolphin.CORE}DolphinQt/New.cpp": text}))  # the desktop app isn't in an Android build


def test_a_file_that_opens_a_settings_file_itself_is_a_scanner_problem():  # past the config system, as USB_KBD.cpp does
    text = '  ini.Load(File::GetUserPath(F_DOLPHINCONFIG_IDX));\n  ini.GetOrCreateSection("Core")->Get("New", &m_new, false);\n'
    for path in (f"{dolphin.CORE}Core/HW/New.cpp", f"{dolphin.JNI}New.cpp"):
        problem(tree(**{path: text}), rf"^a settings file is opened in a file this scanner doesn't know: {path}:1$")
    named = f"{dolphin.CORE}Core/New.cpp"  # by its folder and its own name, as TimePlayed.cpp does
    problem(tree(**{named: 'New::New() : m_ini_path(File::GetUserPath(D_CONFIG_IDX) + "New.ini")\n'}), rf"doesn't know: {named}:1$")
    settings = f"{dolphin.CORE}Core/Config/UISettings.cpp"
    problem(tree(**{settings: FILES[settings] + text}), r"UISettings\.cpp:6$")


def test_a_feature_switched_off_is_a_scanner_problem():
    problem(edit(dolphin.CMAKE, 'libmgba" ON)', 'libmgba" OFF)'), r"CMakeLists\.txt: USE_MGBA is no longer on by default")
    problem(edit(dolphin.GRADLE, "minSdk = 24", 'arguments("-DUSE_RETRO_ACHIEVEMENTS=OFF")'), r"the Android build now sets USE_RETRO_ACHIEVEMENTS")


# --- the settings only the Android app declares


def test_the_apps_own_settings_join_and_shared_ones_keep_what_cpp_says():
    keys = keys_of(dolphin.scan(tree()))
    assert keys["Core", "SkipIPL"].default == "True"  # Kotlin's false doesn't replace it
    assert ("general", "usegamecovers") not in keys  # the same key in another case
    assert keys["Android", "ShowInputOverlay"] == Key("Dolphin.ini", ("Android", "ShowInputOverlay"), "bool", "True")
    assert keys["Android", "ControlScale"] == Key("Dolphin.ini", ("Android", "ControlScale"), "int", "50")
    assert keys["Android", "IRMode"].default is None  # a constant of another class
    assert keys["NetPlay", "Game"] == Key("Dolphin.ini", ("NetPlay", "Game"), "string", "")


@pytest.mark.parametrize("old, new, message", [
    ('"ControlScale", 50),', '"ControlScale"),', r"IntSetting\.kt:3: MAIN_CONTROL_SCALE has 3 arguments"),
    ("Settings.SECTION_INI_ANDROID, \"IRMode\"", "Settings.SECTION_NEW, \"IRMode\"", r"IntSetting\.kt:4: Settings\.SECTION_NEW isn't text or a constant"),
    ('"ControlScale", 50),', '"ControlScale", 50)', r"IntSetting\.kt:3: can't read what follows MAIN_CONTROL_SCALE"),
    (") : AbstractIntSetting {", ") : Base {", r"IntSetting\.kt: no setting enum"),
])
def test_a_kotlin_setting_the_scanner_cant_follow_is_a_scanner_problem(old, new, message):
    problem(edit(f"{dolphin.MODEL}IntSetting.kt", old, new), message)


def test_a_setting_the_app_reads_in_another_file_is_a_scanner_problem():
    new = "enum class LongSetting {\n        get() = NativeConfig.getLong(NativeConfig.LAYER_ACTIVE, file, section, key, defaultValue)\n}\n"
    problem(tree(**{f"{dolphin.MODEL}LongSetting.kt": new}), r"model/LongSetting\.kt:2: a setting is read or written in a file this scanner doesn't know")
    problem(tree(**{f"{dolphin.PKG}ui/Lone.kt": 'val file = Settings.FILE_GFX\n'}), r"ui/Lone\.kt:1: a setting is read or written")
    ad_hoc = 'val hidden = AdHocBooleanSetting(Settings.FILE_DOLPHIN, "Core", "Hidden", false)\n'
    problem(tree(**{f"{dolphin.PKG}ui/New.kt": ad_hoc}), r"ui/New\.kt:1: a setting is read or written")


@pytest.mark.parametrize("new", [
    'AdHocBooleanSetting(Settings.FILE_DOLPHIN, "Core", "New", false)',
    'AdHocBooleanSetting(Settings.FILE_LOGGER, Settings.SECTION_LOGGER_OPTIONS, "New", false)',
    'NativeConfig.setBoolean(NativeConfig.LAYER_BASE, "Dolphin", "Core", "New", value)',
    'Other(Settings.FILE_DOLPHIN, "Core", "New")',
])
def test_a_setting_the_settings_screen_makes_itself_is_a_scanner_problem(new):
    for path in (dolphin.SETTINGS_PRESENTER, dolphin.LOG_SWITCH):
        problem(tree(**{path: f"{new}\n{FILES[path]}"}), rf"^{path}:1: the app makes a setting this scanner doesn't know")


# --- the GameCube pad


def test_a_pads_keys_with_the_values_an_absent_one_means():
    keys = keys_of(dolphin.scan(tree()), "GCPadNew.ini")
    assert {section for section, _name in keys} == {"GCPad1", "GCPad2", "GCPad3", "GCPad4"}
    first = {name: (key.type, key.default) for (section, name), key in keys.items() if section == "GCPad1"}
    control = {("binding", ""), ("float", "100.0")}
    for name in ("Buttons/A", "Buttons/B", "Buttons/Start", "Main Stick/Up", "Triggers/L", "Triggers/L-Analog", "D-Pad/Right", "Rumble/Motor"):
        assert {first.pop(name), first.pop(f"{name}/Range")} == control, name
    for name in ("Main Stick/Down", "Main Stick/Left", "Main Stick/Right", "D-Pad/Up", "D-Pad/Down", "D-Pad/Left"):
        assert {first.pop(name), first.pop(f"{name}/Range")} == control, name
    assert first == {
        "Device": ("string", ""), "Main Stick/Modifier": ("binding", ""), "Main Stick/Modifier/Range": ("float", "50.0"),
        "Main Stick/Dead Zone": ("float", "0.0"), "Main Stick/Virtual Notches": ("float", "0.0"), "Main Stick/Gate Size": ("float", "79.37125"),
        "Main Stick/Calibration": ("string", ""), "Main Stick/Center": ("string", "0.00 0.00"),
        "Triggers/Dead Zone": ("float", "0.0"), "Triggers/Threshold": ("float", "90.0"), "Options/Always Connected": ("bool", "False"),
    }


START = '  m_buttons->AddInput(Translatability::Translate, START_BUTTON, _trans("START"));\n'
MOTOR = 'm_rumble->AddOutput(Translatability::Translate, _trans("Motor"));'


@pytest.mark.parametrize("path, old, new, message", [
    (dolphin.GCPAD_EMU, "new ControllerEmu::MixedTriggers(", "new ControllerEmu::Pedals(", r"GCPadEmu\.cpp:16: the group Triggers is a Pedals"),
    (dolphin.GCPAD_EMU, MOTOR, "", r"the group Rumble has no controls"),
    (dolphin.GCPAD_EMU, "{A_BUTTON, B_BUTTON}", "{A_BUTTON, C_BUTTON}", r"GCPadEmu\.cpp:5: C_BUTTON isn't text .*GCPadEmu\.h names"),
    (dolphin.GCPAD_EMU, "MAIN_STICK_GATE_RADIUS)", "GetRadius())", r"the stick Main Stick has no gate radius"),
    (dolphin.GCPAD_EMU, MOTOR, "AddMotors(m_rumble);", r"GCPadEmu\.cpp:31: can't read what this adds to the pad"),
    (dolphin.GCPAD_EMU, MOTOR, "m_rumble = AddGroup<ControllerEmu::Buttons>(RUMBLE_GROUP);", r"GCPadEmu\.cpp:31: can't read what this adds to the pad"),
    (dolphin.GCPAD_EMU, "m_options->AddSetting(", "m_extra->AddSetting(", r"m_extra holds no group this scanner read"),
    (dolphin.GCPAD_EMU, "      false);", "      100, 0, 200);", r"GCPadEmu\.cpp:35: can't read this setting of the pad"),
    (dolphin.ANALOG_STICK, '_trans("Modifier"));\n', '_trans("Modifier"));\n  AddInput(Translatability::Translate, _trans("Turbo"));\n', r"AnalogStick\.cpp: 5 calls add an input or a setting, and this scanner knows 4"),
    (dolphin.CONTROL_GROUP, "0, 0, maximum_deadzone", "5, 0, maximum_deadzone", r"ControlGroup\.cpp: the pad's keys no longer has"),
    (dolphin.STICK_GATE, "{:.2f} {:.2f}", "{:.3f} {:.3f}", r"StickGate\.cpp: the pad's keys no longer has"),
    (dolphin.STICK_GATE, '"Calibration"', '"Shape"', r"StickGate\.cpp: the pad's keys no longer has"),
    (dolphin.GCPAD_EMU, "ControlGroup(RUMBLE_GROUP)", "ControlGroup(RUMBLE_GROUP, GroupType::Other, DefaultValue::Enabled)", r"GCPadEmu\.cpp:30: the group Rumble is built in a way this scanner doesn't know"),
    (dolphin.CONTROL_GROUP, '    sec->Set(group + c->name, expression, "");\n', '    sec->Set(group + c->name, expression, "");\n    sec->Set(group + "Enabled", enabled, true);\n', r"ControlGroup\.cpp: 3 calls write a key, and this scanner knows 2"),
    (dolphin.CONTROLLER_EMU, '"Device", GetDefaultDevice().ToString(), "");\n', '"Device", GetDefaultDevice().ToString(), "");\n  sec->Set("Profile", m_profile, "");\n', r"ControllerEmu\.cpp: 2 calls write a key, and this scanner knows 1"),
    (dolphin.GCPAD, "i < 4", "i < 8", r"GCPad\.cpp: the pad's keys no longer has"),
])
def test_a_pad_the_scanner_cant_follow_is_a_scanner_problem(path, old, new, message):
    problem(edit(path, old, new), message)


def test_what_is_added_to_a_pad_goes_to_its_own_group():
    late = '  m_buttons->AddInput(Translatability::Translate, "Turbo");\n  // rumble\n'  # after the d-pad's group
    keys = keys_of(dolphin.scan(edit(dolphin.GCPAD_EMU, "  // rumble\n", late)), "GCPadNew.ini")
    assert keys["GCPad1", "Buttons/Turbo"].type == "binding" and ("GCPad1", "D-Pad/Turbo") not in keys
    more = 'm_main_stick->AddInput(Translatability::Translate, _trans("Click"));\n\n  // triggers\n'
    assert ("GCPad4", "Main Stick/Click/Range") in keys_of(dolphin.scan(edit(dolphin.GCPAD_EMU, "  // triggers\n", more)), "GCPadNew.ini")
    on = keys_of(dolphin.scan(edit(dolphin.GCPAD_EMU, "      false);", "      true);")), "GCPadNew.ini")
    assert on["GCPad1", "Options/Always Connected"].default == "True"
    desktop = keys_of(dolphin.scan(edit(dolphin.GCPAD_EMU, START, f"#ifndef ANDROID\n{START}#endif\n")), "GCPadNew.ini")
    assert ("GCPad1", "Buttons/Start") not in desktop


def test_a_control_renamed_is_a_scanner_problem():
    problem(edit(dolphin.ANDROID_INPUT, '"Button A"', '"South"'), r"Android\.cpp: the key 96 is named 'South', and reap writes 'Button A'")
    problem(edit(dolphin.ANDROID_INPUT, '{AINPUT_SOURCE_JOYSTICK, "Axis"}', '{AINPUT_SOURCE_JOYSTICK, "Stick"}'), r"Android\.cpp: the control names no longer has")
    problem(edit(dolphin.CORE_DEVICE, "{}/{}/{}", "{}:{}:{}"), r"CoreDevice\.cpp: a pad's name no longer has")
    problem(edit(dolphin.CORE_DEVICE, "source, '/')", "source, ':')"), r"CoreDevice\.cpp: a pad's name no longer has")
    problem(edit(dolphin.ANDROID_INPUT, "return m_name;", 'return m_name + " pad";'), r"Android\.cpp: a pad's name no longer has")
    problem(edit(dolphin.ANDROID_INPUT, "KEYCODE_NAMES[keycode])", "KEYCODE_NAMES[keycode] + 1)"), r"Android\.cpp: the control names no longer has")
    problem(edit(dolphin.ANDROID_INPUT, "AndroidInput(ConstructKeyName(keycode))", 'AndroidInput("Key " + ConstructKeyName(keycode))'), r"Android\.cpp: the control names no longer has")
    problem(edit(dolphin.ANDROID_INPUT, "GetJString(env, j_name);", "Trim(GetJString(env, j_name));"), r"Android\.cpp: a pad's name no longer has")
    problem(edit(dolphin.CONTROLLER_INTERFACE, "*preferred_id", "*preferred_id - 1"), r"ControllerInterface\.cpp: a pad's number no longer has")
    problem(edit(dolphin.EXPRESSIONS, "'`'", "'\"'"), r"ExpressionParser\.cpp: a control's name no longer has")
    for old, new in (('SOURCE = "Android"', 'SOURCE = "Pad"'), ("negative ? '-' : '+'", "negative ? 'n' : 'p'"), ("m_controller_number != 0 ?", "false ?")):
        problem(edit(dolphin.ANDROID_INPUT, old, new), r"Android\.cpp: the control names no longer has")


def test_default_binds_on_android_are_a_scanner_problem():
    problem(edit(dolphin.GCPAD_EMU, "  // Rumble\n", '  m_buttons->SetControlExpression(0, "`Button A`");\n'), r"GCPadEmu\.cpp:52: a pad now has default binds on Android")
    problem(edit(dolphin.GCPAD_EMU, "#ifdef ANDROID\n", '  m_buttons->SetControlExpression(0, "`Button A`");\n#ifdef ANDROID\n'), r"GCPadEmu\.cpp:51: a pad now has default binds on Android")


# --- the hotkeys


def test_the_hotkeys_android_acts_on_are_keys_of_a_file_of_their_own():
    scan = dolphin.scan(tree())
    keys = keys_of(scan, "Hotkeys.ini")
    binds = {key[1]: found.label for key, found in keys.items() if found.type == "binding"}
    assert binds == {
        "General/Emulation Menu": "Emulation Menu",
        "Emulation Speed/Disable Emulation Speed Limit": "Disable Emulation Speed Limit",
        "Save State/Save State Slot 1": "Save State Slot 1",
        "Save State/Save State Slot 2": "Save State Slot 2",
        "Save State/Save to Selected Slot": "Save to Selected Slot",
    }  # not Open, which nothing on Android acts on
    assert keys["Hotkeys", "General/Emulation Menu"].default == "" and keys["Hotkeys", "General/Emulation Menu/Range"].default == "100.0"
    assert keys["Hotkeys", "General/Emulation Menu/Range"].label is None  # the app shows no row for it
    assert keys["Hotkeys", "Device"] == Key("Hotkeys.ini", ("Hotkeys", "Device"), "string", "")
    assert scan.where[key_item("Hotkeys.ini", ("Hotkeys", "General/Emulation Menu"))] == f"{dolphin.HOTKEYS}:4"
    assert scan.facts.places["Hotkeys.ini"] == Place("file", format="ini", keys_from="own", keeps_foreign=True, made="on_save", at=(Alternative("data", "Config/Hotkeys.ini"),))


@pytest.mark.parametrize("path, old, new, message", [
    # a label, or a group, that would be another hotkey's
    (dolphin.HOTKEYS, '    _trans("Open"),\n', "", r"HotkeyManager\.cpp: 5 labels for 6 hotkeys"),
    (dolphin.HOTKEYS, '_trans("Save State Slot 1")', "SLOT_1", r"HotkeyManager\.cpp:\d+: can't read this hotkey's label"),
    (dolphin.HOTKEYS, "HK_OPEN, HK_MENU}", "HK_OPEN, HK_OPEN}", r"HotkeyManager\.cpp: the hotkey groups don't hold each hotkey once, in order"),
    (dolphin.HOTKEYS, '     {_trans("Emulation Speed"), HK_TOGGLE_THROTTLE, HK_TOGGLE_THROTTLE},\n', "     SPEED,\n", r"HotkeyManager\.cpp: the hotkey groups don't hold each hotkey once, in order"),
    # how a key is named, and what an absent one means
    (dolphin.HOTKEYS, 's_config("Hotkeys"', 's_config("Keys"', r"HotkeyManager\.cpp: the hotkeys no longer has"),
    (dolphin.HOTKEYS, "Buttons(s_groups_info[group].name)", "Buttons(GroupName(group))", r"HotkeyManager\.cpp: the hotkeys no longer has"),
    (dolphin.HOTKEYS, "#ifndef ANDROID\n", "#ifdef ANDROID\n", r"HotkeyManager\.cpp:\d+: a hotkey now has a default bind on Android"),
    (dolphin.INPUT_CONFIG, 'std::string ini_filename = File::GetUserPath(D_CONFIG_IDX) + m_ini_name', 'std::string ini_filename = Path() + m_ini_name', r"InputConfig\.cpp: the hotkeys' file no longer has"),
    # which of them act
    (dolphin.HOTKEY_SCHEDULER, "        HK_TOGGLE_THROTTLE,\n", "", r"HotkeyScheduler\.cpp: the hotkeys listed and those acted on aren't the same: HK_TOGGLE_THROTTLE"),
    (dolphin.HOTKEY_SCHEDULER, "        HK_TOGGLE_THROTTLE,\n", "        GetSpeedHotkey(),\n", r"HotkeyScheduler\.cpp:\d+: can't read this hotkey"),
    (dolphin.HOTKEY_SCHEDULER, "  if (IsHotkey(HK_MENU))\n", "", r"HotkeyScheduler\.cpp: the hotkeys listed and those acted on aren't the same: HK_MENU"),
    (dolphin.HOTKEY_SCHEDULER, "        HK_MENU,\n", "        HK_MENU + 1,\n", r"HotkeyScheduler\.cpp:\d+: can't read this hotkey"),
    (dolphin.HOTKEY_SCHEDULER, "i < State::NUM_STATES; ++i)\n      h", "i < count; ++i)\n      h", r"HotkeyScheduler\.cpp:\d+: can't read the list of hotkeys"),
    (dolphin.HOTKEY_SCHEDULER, "        HK_MENU,\n", "        HK_NEW,\n", r"HotkeyScheduler\.cpp:\d+: HK_NEW isn't a hotkey of .*HotkeyManager\.h"),
    (dolphin.HOTKEY_SCHEDULER, "    return hotkeys;\n", "    std::erase(hotkeys, HK_MENU);\n    return hotkeys;\n", r"HotkeyScheduler\.cpp:\d+: can't read the list of hotkeys"),
    (dolphin.STATE_H, "NUM_STATES = 2", "NUM_STATES = COUNT", r"State\.h: no number of save states"),
])
def test_hotkeys_the_scanner_cant_follow_are_a_scanner_problem(path, old, new, message):
    problem(edit(path, old, new), message)


@pytest.mark.parametrize("path, old, new, message", [
    (dolphin.INPUT_CONFIG, "    m_controllers[0]->LoadDefaults(g_controller_interface);\n", "", r"InputConfig\.cpp: starting without the hotkeys' file no longer has"),
    (dolphin.INPUT_CONFIG, "  inifile.Save(ini_filename);\n", "", r"InputConfig\.cpp: the save no longer has"),
    (dolphin.INI_FILE, "File::RenameSync(temp, filename)", "File::Copy(temp, filename)", r"IniFile\.cpp: a save that replaces the file no longer has"),
    (dolphin.INI_FILE, "OpenFStream(out, temp,", "OpenFStream(out, filename,", r"IniFile\.cpp: a save that replaces the file no longer has"),
    (dolphin.MAPPING_JNI, "  HotkeyManagerEmu::GetConfig()->SaveConfig();\n", "", r"MappingCommon\.cpp: saving the hotkeys no longer has"),
    (dolphin.SETTINGS_KT, "MappingCommon.save()", "MappingCommon.keep()", r"Settings\.kt: saving the hotkeys no longer has"),
    (dolphin.HOTKEYS, "s_config(\"Hotkeys\", _trans(\"Hotkeys\"), \"Hotkeys\", \"Hotkeys\");\n", "s_config(\"Hotkeys\", _trans(\"Hotkeys\"), \"Hotkeys\", \"Hotkeys\");\n  s_config.SaveConfig();\n",
     r"HotkeyManager\.cpp:\d+: the hotkeys are now saved here too"),
])
def test_a_hotkeys_file_made_or_saved_another_way_is_a_scanner_problem(path, old, new, message):
    problem(edit(path, old, new), message)


@pytest.mark.parametrize("path, old, new", [
    (dolphin.MAPPING_COMMON, '"@({})"', '"#({})"'), (dolphin.EXPRESSIONS, "case '@'", "case '#'"),
    (dolphin.EXPRESSIONS, "m_modifiers.back()", "m_modifiers.front()"),
])
def test_a_chord_spelled_or_read_another_way_is_a_scanner_problem(path, old, new):
    problem(edit(path, old, new), r": a chord no longer has")


# --- places, build, version


def test_places():
    places = dolphin.scan(tree()).facts.places
    assert {name for name, place in places.items() if place.kind == "file"} == {
        "Dolphin.ini", "GFX.ini", "Logger.ini", "DSUClient.ini", "FreeLook.ini", "RetroAchievements.ini", "WiimoteNew.ini", "GCPadNew.ini", "Hotkeys.ini",
    }  # GCKeyNew.ini has no key the scanner reads
    assert places["GCPadNew.ini"] == Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", "Config/GCPadNew.ini"),))
    assert places["data"] == Place("folder", purpose="data", at=(Alternative("shared", "dolphin-emu", when="path_access"), Alternative("app_external")))
    assert places["roms"] == Place(
        "folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", file="Dolphin.ini", key=("General", "ISOPath{n}"), kept="key"),)
    )
    for name, purpose, folder in (("saves_gc", "saves", "GC"), ("saves_wii", "saves", "Wii"), ("states", "states", "StateSaves")):
        assert places[name] == Place("folder", purpose=purpose, at=(Alternative("data", folder),))  # and nothing moves it
    assert {name: place.at[0].path for name, place in places.items() if place.purpose == "bios"} == {
        "bios_usa": "GC/USA", "bios_eur": "GC/EUR", "bios_jap": "GC/JAP",
    }
    assert places["bios_usa"].holds == (BiosFile("IPL.bin"),)


def test_a_folder_that_moves_is_read_from_its_name():
    places = dolphin.scan(edit(dolphin.COMMON_PATHS, 'CONFIG_DIR "Config"', 'CONFIG_DIR "Settings"')).facts.places
    assert places["Dolphin.ini"].at == (Alternative("data", "Settings/Dolphin.ini"),)
    first = "    s_user_paths[D_CONFIG_IDX] = s_user_paths[D_USER_IDX] + CONFIG_DIR DIR_SEP;\n"
    windows = f'#ifdef _WIN32\n    s_user_paths[D_CONFIG_IDX] = s_user_paths[D_USER_IDX] + STATESAVES_DIR DIR_SEP;\n#endif\n{first}'
    assert dolphin.scan(edit(dolphin.FILE_UTIL, first, windows)).facts.places["Dolphin.ini"].at == (Alternative("data", "Config/Dolphin.ini"),)


@pytest.mark.parametrize("path, old", [
    (dolphin.BASE_LOADER, "inis[system.first].Load("), (dolphin.PRESENTER, "ACTION_OPEN_DOCUMENT_TREE"),
    (dolphin.GAME_CACHE, "setIsoPaths("), (dolphin.DIRECTORIES, "getExternalFilesDir"), (dolphin.MAIN_SETTINGS, "DIR_SEP GC_IPL"),
    (dolphin.PRESENTER, "takePersistableUriPermission"), (dolphin.PRESENTER, "uri.toString()"), (dolphin.DIRECTORIES, "preferLegacyUserDirectory"),
    (dolphin.MAIN_SETTINGS, "/Card {}"), (dolphin.MAIN_SETTINGS, "Legacy ? JAP_DIR : JPN_DIR"),
    (dolphin.MAIN_SETTINGS_H, "= RegionDirectoryStyle::Legacy"), (dolphin.BASE_LOADER, "s_setting_disallowed"),
])
def test_a_place_whose_rule_has_gone_is_a_scanner_problem(path, old):
    problem(edit(path, old, "gone"), rf"{path.rpartition('/')[2]}: .* no longer has")


def test_saves_on_a_card_file_are_a_scanner_problem():  # the default card is a folder of save files, which the GC place holds
    problem(edit(dolphin.MAIN_SETTINGS, "EXIDeviceType::MemoryCardFolder};", "EXIDeviceType::None};"), r"MainSettings\.cpp: the GameCube's saves no longer has")


def test_a_path_set_twice_is_a_scanner_problem():
    second = "    s_user_paths[D_STATESAVES_IDX] = s_user_paths[D_USER_IDX] + STATESAVES_DIR DIR_SEP;\n"
    problem(edit(dolphin.FILE_UTIL, second, second + second.replace("STATESAVES_DIR", "CONFIG_DIR")), r"FileUtil\.cpp:\d+: D_STATESAVES_IDX is set to two paths")


def test_a_rule_in_a_comment_doesnt_count():
    save = '".ini";\n  inifile.Load('  # the load before a save, not LoadConfig's own
    problem(edit(dolphin.INPUT_CONFIG, save, save.replace("inifile", "// inifile")), r"InputConfig\.cpp: the save no longer has")


def test_a_file_that_uses_shared_preferences_is_accounted_for():  # a Gradle project in a subfolder of the repository
    new = f"{dolphin.PKG}utils/New.kt"
    problem(tree(**{new: "class New(val preferences: SharedPreferences)\n"}), rf"^{new}:1 touches sharedpreferences")
    problem(edit(f"{dolphin.APP}settings.gradle.kts", 'include(":app")', 'include(":app")\ninclude(":extra")'), r"^Source/Android/extra/src/ has no source set")


def test_the_build_and_its_input():
    facts = dolphin.scan(tree()).facts
    assert facts.build == Build("org.dolphinemu.dolphinemu", None, 37)
    assert facts.input == Input("none", None)
    problem(edit(dolphin.GRADLE, "    defaultConfig {", "    productFlavors {}\n    defaultConfig {"), r"build\.gradle\.kts: the app has flavors now")
    problem(edit(dolphin.GRADLE, "    defaultConfig {", '    applicationIdSuffix = ".beta"\n    defaultConfig {'), r"a build other than the debug one has its own application id")


@pytest.mark.parametrize("minor, version", [("0", "2609"), ("1", "2609a"), ("2", "2609b"), ("26", "2609z")])
def test_the_version_is_spelt_as_its_tag(minor, version):
    assert dolphin.scan(edit(dolphin.SCM, '"2")', f'"{minor}")')).facts.version == version


def test_a_version_that_isnt_a_letter_is_a_scanner_problem():
    problem(edit(dolphin.SCM, '"2")', '"27")'), r"ScmRevGen\.cmake: DOLPHIN_VERSION_MINOR is 27, which isn't a letter")


def test_the_1x_size_is_the_framebuffer_shown_at_4_3():
    scan = dolphin.scan(tree())
    assert scan.facts.native == Native((640, 528), 1.333)
    assert scan.where["native"] == f"{dolphin.VIDEO_COMMON_H}:1, {dolphin.VIDEO_COMMON_H}:2, {dolphin.VIDEO_INTERFACE}:2"
    problem(edit(dolphin.VIDEO_COMMON_H, "EFB_HEIGHT = 528u", "EFB_HEIGHT = EFB_LINES"), r"VideoCommon\.h: .*, which gives native height, matches nothing")
    problem(edit(dolphin.FRAMEBUFFER_MANAGER, "EFB_HEIGHT * static_cast<int>(m_efb_scale)", "EFB_HEIGHT"), r"FramebufferManager\.cpp: .*, which native width rests on, matches nothing")


def test_every_item_says_where_it_was_found():
    scan = dolphin.scan(tree())
    items = {key_item(key.file, key.key) for key in scan.facts.keys} | {place_item(name) for name in scan.facts.places}
    assert set(scan.where) == items | {"build", "version", "input", "native"}
    assert scan.where[key_item("Dolphin.ini", ("Core", "CPUCore"))] == f"{dolphin.MAIN_SETTINGS}:7"
    assert scan.where[key_item("Dolphin.ini", ("Android", "ShowInputOverlay"))] == f"{dolphin.MODEL}BooleanSetting.kt:10"
    assert scan.where[place_item("saves_gc")] == f"{dolphin.FILE_UTIL}:6"
