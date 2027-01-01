import re

import pytest

from reap.appdata import (
    Alternative, Build, Command, Input, Key, Mover, Place, System, Theme, ThemeChoice, ThemeWords, key_item, place_item, system_item, theme_item,
)
from reap.errors import ScanError
from reap.scan.apps import SCANNERS, esde
from reap.scan.tree import DictTree
from tests.esde_tree import GUI_MENU_CPP, MENU_FILES

CFG = esde.CFG
GAMELIST = esde.GAMELIST

SETTINGS_CPP = """\
#include "Settings.h"

namespace
{
    std::vector<std::string> settingsSkipSaving {
        // clang-format off
        // These options can be set using command-line arguments:
        "ScreenWidth",          // Set via --resolution [width] [height]
        "TransitionsStartupToGamelist"
        // clang-format on
    };

    template <typename K, typename V>
    void saveMap(pugi::xml_document& doc, std::map<K, V>& map, const std::string& type)
    {
        for (auto it = map.cbegin(); it != map.cend(); ++it) {
            if (std::find(settingsSkipSaving.cbegin(), settingsSkipSaving.cend(), it->first) !=
                settingsSkipSaving.cend()) {
                continue;
            }
            pugi::xml_node node {doc.append_child(type.c_str())};
            node.append_attribute("name").set_value(it->first.c_str());
            node.append_attribute("value").set_value(it->second.second);
        }
    }
} // namespace

void Settings::setDefaults()
{
    mBoolMap.clear();
    mIntMap.clear();
    mStringMap.clear();
    mStringMap["Scraper"] = {"screenscraper", "screenscraper"};
    mStringMap["ScraperUsernameScreenScraper"] = {"", ""};
    mStringMap["ScraperPasswordScreenScraper"] = {"", ""};
    mBoolMap["ScraperUseAccountScreenScraper"] = {true, true};
    // mBoolMap["ScrapeControllers"] = {true, true};
    mIntMap["ScraperRetryOnErrorCount"] = {3, 3};
    mStringMap["DefaultSortOrder"] = {"name, ascending", "name, ascending"};
    mIntMap["ScreensaverTimer"] = {5 * 60 * 1000, 5 * 60 * 1000}; // 5 minutes.
    mStringMap["StartupSystem"] = {"", ""};
    mIntMap["ScreenRotate"] = {0, 0};
    mIntMap["ScraperFilter"] = {0, 0};
    mBoolMap["DebugMode"] = {false, false};
    mBoolMap["Debug"] = {false, false};
    mBoolMap["ImporterGamesOnly"] = {false, false};
    mStringMap["MediaViewerHelpPrompts"] = {"top", "top"};
    mIntMap["ScreenWidth"] = {0, 0};
    mStringMap["MediaDirectory"] = {"", ""};
    mStringMap["UIMode_passkey"] = {"uuddlrlrba", "uuddlrlrba"};
#if defined(__ANDROID__)
    mStringMap["AudioDriver"] = {"openslES", "openslES"};
#endif
#if defined(__APPLE__)
    mStringMap["KeyboardQuitShortcut"] = {"CmdQ", "CmdQ"};
#else
    mStringMap["KeyboardQuitShortcut"] = {"AltF4", "AltF4"};
#endif
#if !defined(USE_OPENGLES)
    mIntMap["AntiAliasing"] = {0, 0};
#endif
#if !defined(__ANDROID__) && !defined(__IOS__)
    mStringMap["ROMDirectory"] = {"", ""};
#endif
#if defined(__unix__) && !defined(__ANDROID__)
    mBoolMap["HideTaskbar"] = {false, false};
#elif defined(_WIN64)
    mBoolMap["HideTaskbar"] = {true, true};
#endif
    mIntMap["TransitionsStartupToGamelist"] = {ViewTransitionAnimation::INSTANT,
                                               ViewTransitionAnimation::INSTANT};
}

void Settings::saveFile()
{
    const std::string path {Utils::FileSystem::getAppDataDirectory() + "/settings/es_settings.xml"};

    pugi::xml_document doc;

    saveMap<std::string, std::pair<bool, bool>>(doc, mBoolMap, "bool");
    saveMap<std::string, std::pair<int, int>>(doc, mIntMap, "int");
    saveMap<std::string, std::pair<float, float>>(doc, mFloatMap, "float");

    for (auto it = mStringMap.cbegin(); it != mStringMap.cend(); ++it) {
        if (std::find(settingsSkipSaving.cbegin(), settingsSkipSaving.cend(), it->first) !=
            settingsSkipSaving.cend()) {
            continue;
        }
        pugi::xml_node node = doc.append_child("string");
        node.append_attribute("name").set_value(it->first.c_str());
        node.append_attribute("value").set_value(it->second.second.c_str());
    }
}
"""

VERSION_H = """\
#define PROGRAM_VERSION_MAJOR        3
#define PROGRAM_VERSION_MINOR        5
#define PROGRAM_VERSION_MAINTENANCE  0
#define PROGRAM_VERSION_STRING "3.5.0"
"""

CMAKE = """\
option(APPLICATION_UPDATER "Set to OFF to build without the application updater" ON)
if(AUR_BUILD OR FLATPAK_BUILD OR RETRODECK OR HAIKU OR IOS OR CMAKE_SYSTEM_NAME MATCHES FreeBSD)
    set(APPLICATION_UPDATER OFF)
endif()
if(ANDROID)
    add_compile_definitions(ANDROID_VERSION_CODE=${ANDROID_VERSION_CODE})
    add_compile_definitions(ANDROID_APPLICATION_ID="org.es_de.frontend")
endif()
"""

MAIN_CPP = """\
int main(int argc, char* argv[])
{
#if defined(__ANDROID__)
    if (Utils::Platform::Android::checkConfigurationNeeded()) {
        Utils::Platform::Android::startConfigurator();
        if (Utils::Platform::Android::checkConfigurationNeeded())
            exit(0);
    }
    Utils::Platform::Android::setDataDirectories();
    Utils::Platform::Android::setROMDirectory();
#endif
    {
        std::string settingsPath {Utils::FileSystem::getAppDataDirectory() +
                                  "/settings/es_settings.xml"};
        if (!Utils::FileSystem::exists(settingsPath))
            Settings::getInstance()->saveFile();
    }
    {
        const std::string gamelistsDir {Utils::FileSystem::getAppDataDirectory() + "/gamelists"};
    }
#if defined(__ANDROID__)
    if (Utils::Platform::Android::getCreateSystemDirectories())
        SystemData::createSystemDirectories();
    if (!Utils::FileSystem::exists(FileData::getROMDirectory() + ".nomedia"))
        Utils::FileSystem::createEmptyFile(FileData::getROMDirectory() + ".nomedia");
#endif
}
"""

ANDROID_MD = """\
# ES-DE Frontend - Android documentation

## First startup and onboarding

When you first start ES-DE you will be greeted by a welcome screen, this is part of the _configurator_.

As a first step you need to give ES-DE the required storage access permission or it will not be able to function. Next you will need to define an application data directory where your settings, scraped media, custom collections and so on will be stored. By default this will be placed in the _ES-DE_ directory in the root of your device's internal storage, and this directory will be created for you automatically.

After this step you need to select a ROMs directory where your game files will be stored, by default this will be named _ROMs_ and will be located in the root of you device's internal storage. You can however choose to place this on an SD card if you want to, just change the path using the Android file selector GUI.

If you need to re-run the configurator for some reason then the easiest way is to go into the Android Apps setting screen and revoke the storage access permissions. A third option would be to rename either the ES-DE or ROMs directory as this will also trigger the configurator on next app startup.
"""

FILEDATA_CPP = """\
const std::string FileData::getROMDirectory()
{
#if defined(__ANDROID__)
    return AndroidVariables::sROMDirectory;
#endif
}

const std::string FileData::getMediaDirectory()
{
    std::string mediaDirSetting {Settings::getInstance()->getString("MediaDirectory")};
    std::string mediaDirPath;

    if (mediaDirSetting == "") {
        mediaDirPath = Utils::FileSystem::getAppDataDirectory() + "/downloaded_media/";
    }
    return mediaDirPath;
}
"""

SYSTEMDATA_CPP = """\
std::vector<std::string> SystemData::getConfigPath()
{
    const std::string customSystemsDirectory {Utils::FileSystem::getAppDataDirectory() +
                                              "/custom_systems"};
    path = ResourceManager::getInstance().getResourcePath(":/systems/android/es_systems.xml", true);
}

std::string SystemData::getGamelistPath(bool forWrite) const
{
    std::string filePath {mRootFolder->getPath() + "/gamelist.xml"};
    const std::string gamelistPath {Utils::FileSystem::getAppDataDirectory() + "/gamelists/" +
                                    mName};
    return filePath;
}
"""

PARSER_CPP = """\
void parseGamelist(SystemData* system)
{
    const pugi::xml_node& alternativeEmulator {doc.child("alternativeEmulator") != nullptr ?
                                                   doc.child("alternativeEmulator") :
                                                   root.child("alternativeEmulator")};
    if (alternativeEmulator) {
        const std::string& label {alternativeEmulator.child("label").text().get()};
    }
}

void updateGamelist(SystemData* system, bool updateAlternativeEmulator)
{
    pugi::xml_node alternativeEmulator {doc.prepend_child("alternativeEmulator")};
}
"""

INPUT_CPP = """\
std::string InputManager::getConfigPath()
{
    return Utils::FileSystem::getAppDataDirectory() + "/settings/es_input.xml";
}

bool InputManager::loadInputConfig(InputConfig* config)
{
    pugi::xml_node configNode {root.find_child_by_attribute("inputConfig", "deviceGUID",
                                                            config->getDeviceGUIDString().c_str())};
}
"""

SYSTEMS_XML = """\
<?xml version="1.0"?>
<!-- This is the ES-DE Frontend game systems configuration file for Android -->
<systemList>
    <system>
        <name>ags</name>
        <fullname>Adventure Game Studio Game Engine</fullname>
        <path>%ROMPATH%/ags</path>
        <extension>.7z .7Z .zip .ZIP</extension>
        <command>PLACEHOLDER %ROM%</command>
        <platform>pcwindows</platform>
        <theme>ags</theme>
    </system>
    <system>
        <name>n64</name>
        <fullname>Nintendo 64</fullname>
        <path>%ROMPATH%/n64</path>
        <extension>.n64 .N64 .z64 .Z64</extension>
        <command label="Mupen64Plus-Next">%EMULATOR_RETROARCH% %EXTRA_CONFIGFILE%=%EXTERNALDATA%/Android/data/%ANDROIDPACKAGE%/files/retroarch.cfg %EXTRA_LIBRETRO%=%INTERNALDATA%/%ANDROIDPACKAGE%/cores/mupen64plus_next_gles3_libretro_android.so %EXTRA_ROM%=%ROM%</command>
        <command label="M64Plus FZ (Standalone)">%EMULATOR_M64PLUS-FZ% %ACTION%=android.intent.action.VIEW %DATA%=%ROMSAF%</command>
        <command label="Native port">%ANDROIDAPP%=%FILEINJECT%</command>
        <platform>n64</platform>
        <theme>n64</theme>
    </system>
    <system>
        <name>n3ds</name>
        <fullname>Nintendo 3DS</fullname>
        <path>%ROMPATH%/n3ds</path>
        <extension>.3ds .3DS</extension>
        <command label="Azahar">%EMULATOR_RETROARCH% %EXTRA_CONFIGFILE%=%EXTERNALDATA%/Android/data/%ANDROIDPACKAGE%/files/retroarch.cfg %EXTRA_LIBRETRO%=%INTERNALDATA%/%ANDROIDPACKAGE%/cores/azahar_libretro.so %EXTRA_ROM%=%ROM%</command>
        <platform>n3ds</platform>
        <theme>n3ds</theme>
    </system>
</systemList>
"""

RULES_XML = """\
<?xml version="1.0"?>
<!-- This is the ES-DE Frontend find rules configuration file for Android -->
<ruleList>
    <emulator name="RETROARCH">
        <rule type="androidpackage">
            <!-- 64-bit and 32-bit releases from the retroarch.com website -->
            <entry>com.retroarch.aarch64/com.retroarch.browser.retroactivity.RetroActivityFuture</entry>
            <entry>com.retroarch.ra32/com.retroarch.browser.retroactivity.RetroActivityFuture</entry>
            <entry>com.retroarch/com.retroarch.browser.retroactivity.RetroActivityFuture</entry>
        </rule>
    </emulator>
    <emulator name="M64PLUS-FZ">
        <rule type="androidpackage">
            <entry>org.mupen64plusae.v3.fzurita/.SplashActivity</entry>
            <entry>org.mupen64plusae.v3.fzurita.pro/.SplashActivity</entry>
        </rule>
    </emulator>
</ruleList>
"""

THEME_DATA_CPP = """\
std::vector<std::string> ThemeData::sSupportedTransitionAnimations {
    {"builtin-instant"}, // The one used for "automatic".
    {"builtin-slide"},
    {"builtin-fade"}};

std::vector<std::string> ThemeData::sSupportedTransitions {
    {"systemToSystem"},
    {"systemToGamelist"}};

std::vector<std::pair<std::string, std::string>> ThemeData::sSupportedFontSizes {
    {"medium", "medium"},
    {"x-large", "extra large"}};

std::vector<std::pair<std::string, std::string>> ThemeData::sSupportedAspectRatios {
    {"automatic", "automatic"},
    {"16:9_vertical", "16:9 vertical"}};

void ThemeData::loadFile()
{
        if (sSelectedAspectRatio == "automatic") {
        }
}

void ThemeData::populateThemes()
{
    // Check for themes first under the user theme directory.
#if defined(__ANDROID__)
    const std::string userThemeDirectory {Utils::FileSystem::getInternalAppDataDirectory() +
                                          "/themes"};
#else
    std::string userThemeDirectory;
#endif

#if defined(__ANDROID__)
    const std::vector<std::string> themePaths {Utils::FileSystem::getProgramDataPath() + "/themes",
                                               Utils::FileSystem::getAppDataDirectory() + "/themes",
                                               userThemeDirectory};
#elif defined(_WIN64) || defined(APPIMAGE_BUILD)
    const std::vector<std::string> themePaths {userThemeDirectory};
#endif

    for (auto path : themePaths) {
                if (themeDirName == "themes-list" ||
                    (themeDirName.length() >= 8 &&
                     Utils::String::toLower(themeDirName.substr(themeDirName.length() - 8, 8)) ==
                         "disabled"))
                    continue;
                sThemes[theme.getName()] = theme;
    }
}

const std::string ThemeData::getSystemThemeFile(const std::string& system)
{
        theme = sThemes.find("linear-es-de");
        Settings::getInstance()->setString("Theme", theme->first);
}

void ThemeData::setThemeTransitions()
{
    if (transitionsSetting == "automatic") {
    }
}

ThemeData::ThemeCapability ThemeData::parseThemeCapabilities(const std::string& path)
{
    const std::string capFile {path + "/capabilities.xml"};
        const pugi::xml_node& themeCapabilities {doc.child("themeCapabilities")};
        for (pugi::xml_node aspectRatio {themeCapabilities.child("aspectRatio")}; aspectRatio;
        for (pugi::xml_node fontSize {themeCapabilities.child("fontSize")}; fontSize;
        for (pugi::xml_node variant {themeCapabilities.child("variant")}; variant;
            else if (name == "all") {
            const pugi::xml_node& selectableTag {variant.child("selectable")};
        for (pugi::xml_node colorScheme {themeCapabilities.child("colorScheme")}; colorScheme;
        for (pugi::xml_node transitions {themeCapabilities.child("transitions")}; transitions;
            bool selectable {true};
            const pugi::xml_node& selectableTag {transitions.child("selectable")};
            if (!readTransitions.empty()) {
        for (pugi::xml_node suppressTransitionProfiles {
                 themeCapabilities.child("suppressTransitionProfiles")};
            for (pugi::xml_node entries {suppressTransitionProfiles.child("entry")}; entries;
}
"""

THEME_DATA_H = """\
    struct ThemeVariant {
        bool selectable;

        ThemeVariant()
            : selectable {false}
        {
        }
    };
"""

FILE_SYSTEM_CPP = """\
        std::string getInternalAppDataDirectory()
        {
#if defined(__ANDROID__)
            return AndroidVariables::sExternalDataDirectory;
#endif
        }
"""

DOWNLOADER_CPP = """\
#if defined(__ANDROID__)
    mThemeDirectory = Utils::FileSystem::getInternalAppDataDirectory() + "/themes";
#elif defined(__IOS__)
    mThemeDirectory = Utils::FileSystem::getAppDataDirectory() + "/themes";
#endif

    const std::string repositoryName {"themes-list"};
    const std::string url {"https://gitlab.com/es-de/themes/themes-list.git"};

    const std::string themesFile {mThemeDirectory + "themes-list/themes.json"};
#if defined(__ANDROID__)
    const std::vector<std::string> themeKeys {"themes", "themesAndroid"};
#endif
                    themeEntry.reponame = theme["reponame"].GetString();
                    themeEntry.url = theme["url"].GetString();

    const std::string path {mThemeDirectory + repositoryName};
    errorCode = git_clone(&repository, &url[0], &path[0], &cloneOptions);
"""

LINEAR = """\
<themeCapabilities>
    <colorScheme name="dark"/>
    <variant name="carousel"><selectable>true</selectable></variant>
    <suppressTransitionProfiles><entry>builtin-fade</entry></suppressTransitionProfiles>
</themeCapabilities>
"""

FILES = {
    esde.SETTINGS: SETTINGS_CPP,
    esde.VERSION: VERSION_H,
    esde.CMAKE: CMAKE,
    esde.MAIN: MAIN_CPP,
    esde.ANDROID_DOC: ANDROID_MD,
    esde.FILEDATA: FILEDATA_CPP,
    esde.SYSTEMDATA: SYSTEMDATA_CPP,
    esde.GAMELIST_PARSER: PARSER_CPP,
    esde.INPUT_MANAGER: INPUT_CPP,
    esde.SYSTEMS: SYSTEMS_XML,
    esde.FIND_RULES: RULES_XML,
    esde.THEME_DATA: THEME_DATA_CPP,
    esde.THEME_HEADER: THEME_DATA_H,
    esde.FILE_SYSTEM: FILE_SYSTEM_CPP,
    esde.DOWNLOADER: DOWNLOADER_CPP,
    "themes/linear-es-de/capabilities.xml": LINEAR,
    "themes/linear-es-de/theme.xml": "<theme/>",
    **MENU_FILES,
}


def tree(**changes):
    """A `DictTree` over the made-up source, with files replaced by name (`None` removes one)."""
    files = dict(FILES)
    for path, text in changes.items():
        if text is None:
            files.pop(path, None)
        else:
            files[path] = text
    return DictTree(files)


def edit(path, old, new):
    """A tree whose `path` has `old` replaced by `new`, which must be there."""
    text = FILES[path]
    assert old in text, old
    return tree(**{path: text.replace(old, new)})


def keys_of(scan, file=CFG):
    return {key.key[0] if len(key.key) == 1 else key.key: key for key in scan.facts.keys if key.file == file}


def test_the_scanner_is_registered():
    assert SCANNERS["esde"] is esde
    assert esde.SOURCE == "https://gitlab.com/es-de/emulationstation-de.git"


def test_newest_is_the_highest_vnnn_tag():
    class Cache:
        def tags(self, url):
            assert url == esde.SOURCE
            return {"v3.4.1": "a" * 40, "v3.5.0": "b" * 40, "v1.0.0-alpha": "c" * 40, "v3.10.0": "d" * 40}

    release = esde.newest(Cache())
    assert (release.name, release.ref, release.commit) == ("v3.10.0", "refs/tags/v3.10.0", "d" * 40)


def test_keys_come_with_types_and_plain_defaults():
    keys = keys_of(esde.scan(tree()))
    assert keys["KeyboardQuitShortcut"] == Key(CFG, ("KeyboardQuitShortcut",), "string", "AltF4")  # no menu of the made-up ones has it
    said = {name: (key.type, key.default) for name, key in keys.items()}
    assert (said["ScraperUseAccountScreenScraper"], said["ScraperRetryOnErrorCount"], said["MediaDirectory"]) == (("bool", "true"), ("int", "3"), ("string", ""))


def test_a_key_a_menu_sets_has_its_name_its_menu_and_its_choices_held_as_the_type_it_has():
    scan = esde.scan(tree())
    keys = keys_of(scan)
    assert keys["ScreenRotate"] == Key(
        CFG, ("ScreenRotate",), "enum", "0", values=(("0", "DISABLED"), ("90", "90 DEGREES")), held_as="int",
        label="ROTATE SCREEN (REQUIRES RESTART)", menu_path=("UI SETTINGS",))
    assert (keys["AudioDriver"].type, keys["AudioDriver"].held_as) == ("enum", None)
    assert (keys["StartupSystem"].type, keys["StartupSystem"].values, keys["StartupSystem"].label) == ("string", None, "SYSTEM ON STARTUP")
    assert (keys["ScreensaverTimer"].type, keys["ScreensaverTimer"].scale, keys["ScraperRetryOnErrorCount"].scale) == ("int", 60000, None)
    assert keys["ScraperUsernameScreenScraper"].secret and keys["ScraperFilter"].label == "SCRAPE THESE GAMES"
    assert re.fullmatch(rf"{re.escape(esde.SETTINGS)}:\d+, {re.escape(GUI_MENU_CPP)}:\d+", scan.where[key_item(CFG, ("ScreenRotate",))])


def test_an_updater_switched_off_in_a_build_reap_doesnt_know_is_a_scanner_problem():  # its menu row is read as an Android build has it
    for condition in ("if(ANDROID OR AUR_BUILD OR", "if(UNIX OR"):  # Android is UNIX to CMake
        with pytest.raises(ScanError, match=r"CMakeLists\.txt:3: the updater is off in a build"):
            esde.scan(edit(esde.CMAKE, "if(AUR_BUILD OR", condition))
    with pytest.raises(ScanError, match="the updater's option no longer has"):
        esde.scan(edit(esde.CMAKE, "updater\" ON)", "updater\" OFF)"))
    with pytest.raises(ScanError, match=r"CMakeLists\.txt:6: the updater is off in a build"):
        esde.scan(edit(esde.CMAKE, "    set(APPLICATION_UPDATER OFF)\nendif()\n", "    set(APPLICATION_UPDATER OFF)\nendif()\nif(ANDROID)\n    set(APPLICATION_UPDATER OFF)\nendif()\n"))


def test_an_arithmetic_default_is_the_number_the_app_writes():
    assert keys_of(esde.scan(tree()))["ScreensaverTimer"].default == "300000"


def test_an_enum_constant_default_is_none():
    key = keys_of(esde.scan(tree()))["TransitionsStartupToGamelist"]
    assert (key.type, key.default) == ("int", None)


def test_only_the_android_build_s_keys_are_read():
    keys = keys_of(esde.scan(tree()))
    assert set(keys) == {
        "Scraper",
        "ScraperUsernameScreenScraper",
        "ScraperPasswordScreenScraper",
        "ScraperUseAccountScreenScraper",
        "ScraperRetryOnErrorCount",
        "DefaultSortOrder",
        "ScreensaverTimer",
        "StartupSystem",
        "ScreenRotate",
        "ScraperFilter",
        "DebugMode",
        "Debug",
        "ImporterGamesOnly",
        "MediaViewerHelpPrompts",
        "ScreenWidth",
        "MediaDirectory",
        "UIMode_passkey",
        "AudioDriver",
        "KeyboardQuitShortcut",
        "TransitionsStartupToGamelist",
    }
    assert "ROMDirectory" not in keys  # compiled out on Android
    assert "ScrapeControllers" not in keys  # a commented-out line
    assert keys["KeyboardQuitShortcut"].default == "AltF4"  # the #else branch Android takes


def test_an_unknown_macro_is_a_scanner_problem():
    read = edit(esde.SETTINGS, "#if defined(__APPLE__)", "#if defined(__NEWOS__)")
    with pytest.raises(ScanError, match=r"Settings\.cpp:\d+: #if names __NEWOS__"):
        esde.scan(read)


def test_an_unreadable_key_definition_is_a_scanner_problem():
    read = edit(esde.SETTINGS, 'mIntMap["ScraperRetryOnErrorCount"] = {3, 3};', 'mIntMap["ScraperRetryOnErrorCount"] = retries;')
    with pytest.raises(ScanError, match=r"Settings\.cpp:\d+: can't read this key definition"):
        esde.scan(read)


def test_no_keys_is_a_scanner_problem():
    before, after = SETTINGS_CPP.split("void Settings::setDefaults()")[0], SETTINGS_CPP.split("void Settings::saveFile()")[1]
    emptied = before + "void Settings::setDefaults()\n{\n    mBoolMap.clear();\n}\n\nvoid Settings::saveFile()" + after
    with pytest.raises(ScanError, match="Settings.cpp: no keys found in setDefaults"):
        esde.scan(tree(**{esde.SETTINGS: emptied}))


def test_keys_the_app_never_saves_are_marked():
    keys = keys_of(esde.scan(tree()))
    assert keys["ScreenWidth"].saved is False
    assert keys["TransitionsStartupToGamelist"].saved is False
    assert keys["Scraper"].saved is True


def test_secrets():
    keys = keys_of(esde.scan(tree()))
    assert {name for name, key in keys.items() if key.secret} == {"ScraperUsernameScreenScraper", "ScraperPasswordScreenScraper", "UIMode_passkey"}
    assert esde.is_secret("ScraperPasswordScreenScraper") and not esde.is_secret("ScraperUseAccountScreenScraper")


def test_the_settings_file_place():
    scan = esde.scan(tree())
    assert scan.facts.places[CFG] == Place("file", format="es_settings_xml", keys_from="own", at=(Alternative("data", "settings/es_settings.xml"),))
    assert scan.where[place_item(CFG)].startswith(f"{esde.SETTINGS}:")


def test_a_changed_settings_writer_is_a_scanner_problem():
    read = edit(esde.SETTINGS, 'append_attribute("value")', 'append_attribute("val")')
    with pytest.raises(ScanError, match=r'Settings\.cpp: saveFile no longer has \'append_attribute\("value"\)\''):
        esde.scan(read)


def test_a_save_map_without_the_skip_check_is_a_scanner_problem():
    # saveMap's skip check, at its indentation; saveFile's, indented less, stays.
    skip = """\
            if (std::find(settingsSkipSaving.cbegin(), settingsSkipSaving.cend(), it->first) !=
                settingsSkipSaving.cend()) {
                continue;
            }
"""
    read = edit(esde.SETTINGS, skip, "")
    with pytest.raises(ScanError, match=r"Settings\.cpp: saveMap no longer has 'settingsSkipSaving\.cbegin\(\)'"):
        esde.scan(read)


def test_the_data_and_rom_folders_are_picked_and_marked():
    scan = esde.scan(tree())
    picker = (Mover("picker", kept="grant"),)
    assert scan.facts.places["data"] == Place("folder", purpose="data", at=(Alternative("shared", "ES-DE"),), moved_by=picker, marker="settings/es_settings.xml")
    assert scan.facts.places["roms"] == Place("folder", purpose="roms", at=(Alternative("shared", "ROMs"),), moved_by=picker, marker=".nomedia")
    assert scan.where[place_item("data")] == f"{esde.ANDROID_DOC}:7"
    assert scan.where[place_item("roms")] == f"{esde.ANDROID_DOC}:9"


def test_a_reworded_doc_is_a_scanner_problem():
    read = edit(esde.ANDROID_DOC, "placed in the _ES-DE_ directory in the root", "placed in the _ES-DE_ folder in the root")
    with pytest.raises(ScanError, match="ANDROID.md: the configurator's description no longer has"):
        esde.scan(read)


def test_a_reworded_roms_location_is_a_scanner_problem():
    read = edit(esde.ANDROID_DOC, "located in the root of you device's internal storage", "located inside the _ES-DE_ directory")
    with pytest.raises(ScanError, match=r"ANDROID\.md: the configurator's description no longer has \"located in the root of you device's internal storage\""):
        esde.scan(read)


def test_a_missing_configurator_call_is_a_scanner_problem():
    read = edit(esde.MAIN, "Android::setROMDirectory()", "Android::setRomsDirectory()")
    with pytest.raises(ScanError, match=r"main\.cpp: the start-up no longer has 'Android::setROMDirectory\(\)'"):
        esde.scan(read)


def test_the_gamelist_place_and_its_key():
    scan = esde.scan(tree())
    assert scan.facts.places[GAMELIST] == Place(
        "file", format="es_gamelist_xml", keys_from="own", scope="system", layering="first", at=(Alternative("data", "gamelists/{system}/gamelist.xml"),)
    )
    key = keys_of(scan, GAMELIST)[("alternativeEmulator", "label")]
    assert key == Key(GAMELIST, ("alternativeEmulator", "label"), "enum", values_from="systems")
    assert scan.where[key_item(GAMELIST, ("alternativeEmulator", "label"))].startswith(f"{esde.GAMELIST_PARSER}:")


def test_a_gamelist_element_moved_inside_the_root_is_a_scanner_problem():
    # ES-DE's comments plan this move; its reader already takes either place, so only the writer shows it.
    read = edit(esde.GAMELIST_PARSER, 'doc.prepend_child("alternativeEmulator")', 'root.prepend_child("alternativeEmulator")')
    with pytest.raises(ScanError, match=r'GamelistFileParser\.cpp: the gamelist parser no longer has \'doc\.prepend_child\("alternativeEmulator"\)\''):
        esde.scan(read)


def test_the_media_and_custom_systems_folders():
    scan = esde.scan(tree())
    assert scan.facts.places["downloaded_media"] == Place("folder", at=(Alternative("data", "downloaded_media"),), moved_by=(Mover("key", CFG, ("MediaDirectory",)),))
    assert scan.facts.places["custom_systems"] == Place("folder", at=(Alternative("data", "custom_systems"),))
    assert set(scan.facts.places) == {"data", "roms", CFG, GAMELIST, "downloaded_media", "custom_systems", "themes", "downloaded_themes"}


def test_a_media_folder_without_its_key_is_a_scanner_problem():
    read = edit(esde.SETTINGS, 'mStringMap["MediaDirectory"] = {"", ""};', "")
    with pytest.raises(ScanError, match="no MediaDirectory key"):
        esde.scan(read)


def test_systems_with_their_folders_commands_packages_and_cores():
    scan = esde.scan(tree())
    assert scan.facts.systems == {
        "ags": System("ags"),
        "n64": System(
            "n64",
            (
                Command("Mupen64Plus-Next", "RETROARCH", ("com.retroarch.aarch64", "com.retroarch.ra32", "com.retroarch"), "mupen64plus_next_gles3"),
                Command("M64Plus FZ (Standalone)", "M64PLUS-FZ", ("org.mupen64plusae.v3.fzurita", "org.mupen64plusae.v3.fzurita.pro")),
                Command("Native port"),
            ),
        ),
        "n3ds": System("n3ds", (Command("Azahar", "RETROARCH", ("com.retroarch.aarch64", "com.retroarch.ra32", "com.retroarch"), "azahar"),)),
    }
    assert scan.where[system_item("n64")] == f"{esde.SYSTEMS}:14"


def test_an_unlabelled_command_that_isnt_a_placeholder_is_a_scanner_problem():
    read = edit(esde.SYSTEMS, '<command label="Native port">', "<command>")
    with pytest.raises(ScanError, match=r"es_systems\.xml: n64 has an unlabelled command that isn't a PLACEHOLDER"):
        esde.scan(read)


def test_an_emulator_without_a_find_rule_is_a_scanner_problem():
    read = edit(esde.FIND_RULES, '<emulator name="M64PLUS-FZ">', '<emulator name="M64PLUS-FZ-NEW">')
    with pytest.raises(ScanError, match=r"es_systems\.xml: n64's command 'M64Plus FZ \(Standalone\)' uses %EMULATOR_M64PLUS-FZ%, which .*es_find_rules\.xml has no rule for"):
        esde.scan(read)


def test_a_find_rule_without_an_android_package_is_a_scanner_problem():
    read = edit(esde.FIND_RULES, '<emulator name="M64PLUS-FZ">\n        <rule type="androidpackage">', '<emulator name="M64PLUS-FZ">\n        <rule type="staticpath">')
    with pytest.raises(ScanError, match=r"es_systems\.xml: n64's command 'M64Plus FZ \(Standalone\)' uses %EMULATOR_M64PLUS-FZ%, whose rule in .*es_find_rules\.xml has no Android package"):
        esde.scan(read)


def test_an_emulator_name_may_hold_punctuation_and_a_core_a_hyphen():
    systems = SYSTEMS_XML.replace(
        '<command label="Azahar">%EMULATOR_RETROARCH% %EXTRA_CONFIGFILE%=%EXTERNALDATA%/Android/data/%ANDROIDPACKAGE%/files/retroarch.cfg %EXTRA_LIBRETRO%=%INTERNALDATA%/%ANDROIDPACKAGE%/cores/azahar_libretro.so %EXTRA_ROM%=%ROM%</command>',
        '<command label="Mesen-S">%EMULATOR_RETROARCH% %EXTRA_LIBRETRO%=%INTERNALDATA%/%ANDROIDPACKAGE%/cores/mesen-s_libretro_android.so %EXTRA_ROM%=%ROM%</command>\n'
        '        <command label="Play! (Standalone)">%EMULATOR_PLAY!% %ACTION%=android.intent.action.VIEW %DATA%=%ROMSAF%</command>',
    )
    rules = RULES_XML.replace("</ruleList>", '    <emulator name="PLAY!">\n        <rule type="androidpackage">\n            <entry>com.virtualapplications.play/.MainActivity</entry>\n        </rule>\n    </emulator>\n</ruleList>')
    scan = esde.scan(tree(**{esde.SYSTEMS: systems, esde.FIND_RULES: rules}))
    assert scan.facts.systems["n3ds"].commands == (
        Command("Mesen-S", "RETROARCH", ("com.retroarch.aarch64", "com.retroarch.ra32", "com.retroarch"), "mesen-s"),
        Command("Play! (Standalone)", "PLAY!", ("com.virtualapplications.play",)),
    )


def test_a_retroarch_command_without_a_core_is_a_scanner_problem():
    read = edit(esde.SYSTEMS, "/cores/azahar_libretro.so", "/libs/azahar.so")
    with pytest.raises(ScanError, match="n3ds's command 'Azahar' launches RetroArch with no /cores/"):
        esde.scan(read)


def test_a_system_outside_the_rom_folder_is_a_scanner_problem():
    read = edit(esde.SYSTEMS, "<path>%ROMPATH%/n64</path>", "<path>/sdcard/n64</path>")
    with pytest.raises(ScanError, match="n64's path '/sdcard/n64' isn't under %ROMPATH%"):
        esde.scan(read)


def test_an_unparsable_systems_file_is_a_scanner_problem():
    read = edit(esde.SYSTEMS, "</systemList>", "")
    with pytest.raises(ScanError, match=r"es_systems\.xml: not well-formed XML"):
        esde.scan(read)


def test_build_version_and_input():
    scan = esde.scan(tree())
    assert scan.facts.build == Build("org.es_de.frontend", None, None)
    assert scan.facts.version == "3.5.0"
    assert scan.facts.input == Input("by_guid", None)
    assert scan.where["build"] == f"{esde.CMAKE}:7"
    assert scan.where["version"] == f"{esde.VERSION}:4"
    assert scan.where["input"].startswith(f"{esde.INPUT_MANAGER}:")


def test_where_covers_every_fact():
    scan = esde.scan(tree())
    expected = {"build", "version", "input"}
    expected |= {place_item(name) for name in scan.facts.places}
    expected |= {key_item(key.file, key.key) for key in scan.facts.keys}
    expected |= {system_item(name) for name in scan.facts.systems}
    expected |= {"themes", *(theme_item(name) for name in scan.facts.themes.bundled)}
    assert set(scan.where) == expected


def test_the_themes_folders_adb_can_list_and_what_the_source_says_of_themes():
    scan = esde.scan(tree())
    assert scan.facts.places["themes"] == Place("folder", at=(Alternative("data", "themes"),))
    assert scan.facts.places["downloaded_themes"] == Place("folder", at=(Alternative("app_external", "themes"),))
    themes = scan.facts.themes
    assert (themes.fallback, themes.passed_over) == ("linear-es-de", ("themes-list", "*disabled"))
    assert themes.words == ThemeWords(
        ("builtin-instant", "builtin-slide", "builtin-fade"), ("systemToSystem", "systemToGamelist"), ("medium", "x-large"), ("16:9_vertical",))
    assert themes.list_ == "https://gitlab.com/es-de/themes/themes-list.git"
    assert themes.bundled == {"linear-es-de": Theme((ThemeChoice("carousel"),), ("dark",), suppressed_transitions=("builtin-fade",))}
    assert scan.where[place_item("themes")].startswith(f"{esde.THEME_DATA}:") and scan.where[place_item("downloaded_themes")] == f"{esde.DOWNLOADER}:2"
    assert scan.where[theme_item("linear-es-de")] == "themes/linear-es-de/capabilities.xml"


@pytest.mark.parametrize("path, old, new, problem", [
    (esde.THEME_DATA, '                                               Utils::FileSystem::getAppDataDirectory() + "/themes",\n', "", "populateThemes no longer has 'themePaths"),
    (esde.THEME_DATA, "length() - 8, 8)", "length() - 9, 8)", "can't find the folder names populateThemes passes over"),
    (esde.THEME_DATA, '"disabled"))', '"disable"))', "compares the last 8 characters of a name with 'disable'"),
    (esde.THEME_DATA, 'sThemes.find("linear-es-de")', "sThemes.find(defaultTheme)", "can't find the theme getSystemThemeFile falls back to"),
    (esde.THEME_DATA, 'variant.child("selectable")', 'variant.child("hidden")', "parseThemeCapabilities no longer has"),
    (esde.THEME_DATA, "defined(APPIMAGE_BUILD)", "defined(SNAP_BUILD)", "#if names SNAP_BUILD"),
    (esde.THEME_DATA, '{"x-large", "extra large"}', "extraLarge", "can't read this entry of sSupportedFontSizes"),
    (esde.THEME_DATA, '    {"automatic", "automatic"},\n', "", "sSupportedAspectRatios no longer has automatic"),
    (esde.THEME_HEADER, "selectable {false}", "selectable {true}", "what a variant starts as no longer has"),
    (esde.FILE_SYSTEM, "sExternalDataDirectory", "sInternalDataDirectory", "getInternalAppDataDirectory no longer has"),
    (esde.DOWNLOADER, "https://gitlab.com/es-de/themes/themes-list.git", "", "can't find the theme list's address"),
    (esde.DOWNLOADER, "themes-list/themes.json", "themes-list/list.json", "the downloader no longer has 'const std::string themesFile"),
    (esde.DOWNLOADER, '"themesAndroid"', '"themesMobile"', "the downloader no longer has '#if defined(__ANDROID__) const std::vector"),
    (esde.DOWNLOADER, 'theme["url"]', 'theme["address"]', "the downloader no longer has 'themeEntry.url"),
    (esde.DOWNLOADER, "{mThemeDirectory + repositoryName}", "{mThemeDirectory}", "the downloader no longer has 'const std::string path"),
    (esde.DOWNLOADER, 'theme["reponame"]', 'theme["folder"]', "the downloader no longer has 'themeEntry.reponame"),
    ("themes/linear-es-de/capabilities.xml", "</themeCapabilities>", "", "capabilities.xml: not well-formed XML"),
])
def test_themes_kept_read_or_found_another_way_are_a_scanner_problem(path, old, new, problem):
    with pytest.raises(ScanError, match=re.escape(problem)):
        esde.scan(edit(path, old, new))


def test_a_source_without_the_theme_it_falls_back_to_is_a_scanner_problem():
    with pytest.raises(ScanError, match="isn't in the source, and ES-DE falls back to that theme"):
        esde.scan(tree(**{"themes/linear-es-de/capabilities.xml": None}))
