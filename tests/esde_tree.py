"""ES-DE's menus, made up in the shape of its seven menu files: a few rows of each kind, for the menu reader and the whole scanner."""

from reap.scan.apps import esdemenus

GUI_MENU = """\
#include "guis/GuiMenu.h"

GuiMenu::GuiMenu()
    : mRenderer {Renderer::getInstance()}
    , mMenu {_("MAIN MENU")}
{
    const bool isFullUI {UIModeController::getInstance()->isUIModeFull()};

    if (isFullUI)
        addEntry(_("SCRAPER"), mMenuColorPrimary, true, [this] { openScraperOptions(); });

    addEntry(_("UI SETTINGS"), mMenuColorPrimary, true, [this] { openUIOptions(); });
    addEntry(_("SOUND SETTINGS"), mMenuColorPrimary, true, [this] { openSoundOptions(); });
    addEntry(_("UTILITIES"), mMenuColorPrimary, true, [this] { openUtilities(); });
}

GuiMenu::~GuiMenu()
{
    ViewController::getInstance()->startViewVideos();
}

void GuiMenu::openScraperOptions()
{
    // Open the scraper menu.
    mWindow->pushGui(new GuiScraperMenu(_("SCRAPER")));
}

void GuiMenu::openUIOptions()
{
    auto s = new GuiSettings(_("UI SETTINGS"));

    // Start at the selected system.
    auto startupSystem =
        std::make_shared<OptionListComponent<std::string>>(_("SYSTEM ON STARTUP"), false);
    startupSystem->add(_("DEFAULT"), "", Settings::getInstance()->getString("StartupSystem") == "");
    for (auto it = SystemData::sSystemVector.cbegin(); // Line break.
         it != SystemData::sSystemVector.cend(); ++it) {
        startupSystem->add(Utils::String::toUpper((*it)->getFullName()), (*it)->getName(), false);
    }
    s->addWithLabel(_("SYSTEM ON STARTUP"), startupSystem);
    s->addSaveFunc([startupSystem, s] {
        if (startupSystem->getSelected() != Settings::getInstance()->getString("StartupSystem")) {
            Settings::getInstance()->setString("StartupSystem", startupSystem->getSelected());
            s->setNeedsSaving();
        }
    });

    // Default gamelist sort order.
    std::string sortOrder;
    auto defaultSortOrder = std::make_shared<OptionListComponent<const FileData::SortType*>>(
        _p("short", "GAMES DEFAULT SORT ORDER"), false);
    // Exclude the System sort options.
    unsigned int numSortTypes {static_cast<unsigned int>(FileSorts::SortTypes.size() - 2)};
    for (unsigned int i {0}; i < numSortTypes; ++i) {
        if (FileSorts::SortTypes[i].description ==
            Settings::getInstance()->getString("DefaultSortOrder")) {
            sortOrder = FileSorts::SortTypes[i].description;
            break;
        }
    }
    if (sortOrder == "") {
        sortOrder = Settings::getInstance()->getDefaultString("DefaultSortOrder");
        Settings::getInstance()->setString("DefaultSortOrder", sortOrder);
    }
    for (unsigned int i {0}; i < numSortTypes; ++i) {
        const FileData::SortType& sort {FileSorts::SortTypes[i]};
        if (sort.description == sortOrder)
            defaultSortOrder->add(Utils::String::toUpper(_(sort.description.c_str())), &sort, true);
        else
            defaultSortOrder->add(Utils::String::toUpper(_(sort.description.c_str())), &sort,
                                  false);
    }
    s->addWithLabel(_("GAMES DEFAULT SORT ORDER"), defaultSortOrder);
    s->addSaveFunc([defaultSortOrder, sortOrder, s] {
        std::string selectedSortOrder {defaultSortOrder.get()->getSelected()->description};
        if (selectedSortOrder != sortOrder) {
            Settings::getInstance()->setString("DefaultSortOrder", selectedSortOrder);
            s->setNeedsSaving();
        }
    });

    // Screensaver.
    ComponentListRow screensaverRow;
    screensaverRow.elements.clear();
    screensaverRow.addElement(std::make_shared<TextComponent>(_("SCREENSAVER SETTINGS"),
                                                              Font::get(FONT_SIZE_MEDIUM),
                                                              mMenuColorPrimary),
                              true);
    screensaverRow.addElement(mMenu.makeArrow(), false);
    screensaverRow.makeAcceptInputHandler(std::bind(&GuiMenu::openScreensaverOptions, this));
    s->addRow(screensaverRow);

    // Screen contents rotation.
    auto screenRotate =
        std::make_shared<OptionListComponent<std::string>>(_("ROTATE SCREEN"), false);
    const std::string& selectedScreenRotate {
        std::to_string(Settings::getInstance()->getInt("ScreenRotate"))};
    screenRotate->add(_("DISABLED"), "0", selectedScreenRotate == "0");
    screenRotate->add(_("90 DEGREES"), "90", selectedScreenRotate == "90");
    if (screenRotate->getSelectedObjects().size() == 0)
        screenRotate->selectEntry(0);
    s->addWithLabel(_("ROTATE SCREEN (REQUIRES RESTART)"), screenRotate);
    s->addSaveFunc([screenRotate, s] {
        if (screenRotate->getSelected() !=
            std::to_string(Settings::getInstance()->getInt("ScreenRotate"))) {
            Settings::getInstance()->setInt("ScreenRotate",
                                            atoi(screenRotate->getSelected().c_str()));
            s->setNeedsSaving();
        }
    });

    // Game media directory.
    ComponentListRow rowMediaDir;
    auto mediaDirectory = std::make_shared<TextComponent>(
        _("GAME MEDIA DIRECTORY"), Font::get(FONT_SIZE_MEDIUM), mMenuColorPrimary);
    rowMediaDir.addElement(mediaDirectory, true);
    auto updateValMediaDir = [this](const std::string& newVal) {
        Settings::getInstance()->setString("MediaDirectory", newVal);
        Settings::getInstance()->saveFile();
    };
    rowMediaDir.makeAcceptInputHandler([this, s, updateValMediaDir] {
        mWindow->pushGui(new GuiTextEditPopup(
            _("ENTER GAME MEDIA DIRECTORY"), Settings::getInstance()->getString("MediaDirectory"),
            updateValMediaDir, false, _("SAVE")));
    });
    s->addRow(rowMediaDir);

    if (Settings::getInstance()->getBool("DebugFlag")) {
        // If the --debug command line option was passed then create a dummy entry.
        auto debugMode = std::make_shared<SwitchComponent>();
        debugMode->setState(true);
        s->addWithLabel(_("DEBUG MODE"), debugMode);
    }
    else {
        // Debug mode.
        auto debugMode = std::make_shared<SwitchComponent>();
        debugMode->setState(Settings::getInstance()->getBool("DebugMode"));
        s->addWithLabel(_("DEBUG MODE"), debugMode);
        s->addSaveFunc([debugMode, s] {
            if (debugMode->getState() != Settings::getInstance()->getBool("DebugMode")) {
                if (!Settings::getInstance()->getBool("DebugMode")) {
                    Settings::getInstance()->setBool("DebugMode", true);
                    Settings::getInstance()->setBool("Debug", true);
                }
                else {
                    Settings::getInstance()->setBool("DebugMode", false);
                    Settings::getInstance()->setBool("Debug", false);
                }
                s->setNeedsSaving();
            }
        });
    }

    mWindow->pushGui(s);
}

void GuiMenu::openSoundOptions()
{
    auto s = new GuiSettings(_("SOUND SETTINGS"));

#if defined(__ANDROID__)
    // Audio driver.
    auto audioDriver = std::make_shared<OptionListComponent<std::string>>(_("AUDIO DRIVER"), false);
    std::string selectedDriver {Settings::getInstance()->getString("AudioDriver")};
    audioDriver->add("OPENSL ES", "openslES", selectedDriver == "openslES");
    audioDriver->add("AAUDIO", "AAudio", selectedDriver == "AAudio");
#if defined(__IOS__)
    audioDriver->add("COREAUDIO", "coreaudio", selectedDriver == "coreaudio");
#endif
    // audioDriver->add("OBOE", "oboe", selectedDriver == "oboe");
    s->addWithLabel(_("AUDIO DRIVER (REQUIRES RESTART)"), audioDriver);
    s->addSaveFunc([audioDriver, s] {
        if (audioDriver->getSelected() != Settings::getInstance()->getString("AudioDriver")) {
            Settings::getInstance()->setString("AudioDriver", audioDriver->getSelected());
            s->setNeedsSaving();
        }
    });
#endif

    mWindow->pushGui(s);
}

void GuiMenu::openUtilities()
{
    auto s = new GuiSettings(_("UTILITIES"));

    ComponentListRow row;
    row.addElement(std::make_shared<TextComponent>(_("GAME IMPORTER"), font, color), true);
    row.addElement(mMenu.makeArrow(), false);
    row.makeAcceptInputHandler(std::bind([this, gameImporterUpdateFunc] {
        mWindow->pushGui(new GuiGameImporter(_("GAME IMPORTER"), gameImporterUpdateFunc));
    }));
    s->addRow(row);

    row.elements.clear();
    row.addElement(std::make_shared<TextComponent>(_("MEDIA VIEWER SETTINGS"), font, color), true);
    row.makeAcceptInputHandler(std::bind(&GuiMenu::openMediaViewerOptions, this));
    s->addRow(row);

    mWindow->pushGui(s);
}

void GuiMenu::openMediaViewerOptions()
{
    mWindow->pushGui(new GuiMediaViewerOptions(_p("short", "MEDIA VIEWER SETTINGS")));
}

void GuiMenu::openScreensaverOptions()
{
    mWindow->pushGui(new GuiScreensaverOptions(_p("short", "SCREENSAVER SETTINGS")));
}
"""

GUI_SCRAPER = """\
#include "guis/GuiScraperMenu.h"

GuiScraperMenu::GuiScraperMenu(std::string title)
    : mRenderer {Renderer::getInstance()}
    , mMenu {title}
{
    // Scraper service.
    mScraper = std::make_shared<OptionListComponent<std::string>>(_("SCRAPE FROM"), false);
    mScraper->add(("SCREENSCRAPER"), "screenscraper", selectedScraper == "screenscraper");
    mScraper->add(("THEGAMESDB"), "thegamesdb", selectedScraper == "thegamesdb");
    mMenu.addWithLabel(_("SCRAPE FROM"), mScraper);

    mFilters =
        std::make_shared<OptionListComponent<GameFilterFunc>>(_("SCRAPE THESE GAMES"), false);
    mFilters->add(
        _("ALL GAMES"),
        [](SystemData*, FileData*) -> bool {
            return true;
        },
        false);
    mFilters->add(
        _("FAVORITE GAMES"),
        [](SystemData*, FileData* g) -> bool { return g->getFavorite(); },
        false);
    mFilters->selectEntry(Settings::getInstance()->getInt("ScraperFilter"));
    mMenu.addWithLabel(_("SCRAPE THESE GAMES"), mFilters);

    mMenu.addSaveFunc([this] {
        if (mScraper->getSelected() != Settings::getInstance()->getString("Scraper")) {
            Settings::getInstance()->setString("Scraper", mScraper->getSelected());
            mMenu.setNeedsSaving();
        }
        if (mFilters->getSelectedId() !=
            static_cast<unsigned int>(Settings::getInstance()->getInt("ScraperFilter")))
            Settings::getInstance()->setInt("ScraperFilter", mFilters->getSelectedId());
    });

    addEntry(_("ACCOUNT SETTINGS"), mMenuColorPrimary, true, [this] {
        // Open the account options menu.
        openAccountOptions();
    });
}

void GuiScraperMenu::openAccountOptions()
{
    auto s = new GuiSettings(_("ACCOUNT SETTINGS"));

    // ScreenScraper username.
    auto scraperUsernameScreenScraper = std::make_shared<TextComponent>(
        "", Font::get(FONT_SIZE_MEDIUM), mMenuColorPrimary, ALIGN_RIGHT);
    s->addEditableTextComponent(_("SCREENSCRAPER USERNAME"), scraperUsernameScreenScraper,
                                Settings::getInstance()->getString("ScraperUsernameScreenScraper"));
    s->addSaveFunc([scraperUsernameScreenScraper, s] {
        Settings::getInstance()->setString("ScraperUsernameScreenScraper",
                                           scraperUsernameScreenScraper->getValue());
    });

    // Automatic retries on error.
    auto retries = std::make_shared<SliderComponent>(0.0f, 10.0f, 1.0f);
    retries->setValue(
        static_cast<float>(Settings::getInstance()->getInt("ScraperRetryOnErrorCount")));
    s->addWithLabel(_("AUTOMATIC RETRIES ON ERROR"), retries);
    s->addSaveFunc([retries, s] {
        Settings::getInstance()->setInt("ScraperRetryOnErrorCount",
                                        static_cast<int>(retries->getValue()));
    });

    mWindow->pushGui(s);
}
"""

GUI_SCREENSAVER = """\
#include "guis/GuiScreensaverOptions.h"

GuiScreensaverOptions::GuiScreensaverOptions(const std::string& title)
    : GuiSettings {title}
{
    // Screensaver timer.
    auto screensaverTimer = std::make_shared<SliderComponent>(0.0f, 30.0f, 1.0f, "m");
    addWithLabel(_("START SCREENSAVER AFTER (MINUTES)"), screensaverTimer);
    addSaveFunc([screensaverTimer, this] {
        Settings::getInstance()->setInt(
            "ScreensaverTimer",
            static_cast<int>(std::round(screensaverTimer->getValue()) * (1000 * 60)));
    });

    // Use the account.
    auto useAccount = std::make_shared<SwitchComponent>();
    useAccount->setState(Settings::getInstance()->getBool("ScraperUseAccountScreenScraper"));
    addWithLabel(_("USE THIS \\"ACCOUNT\\""), useAccount);
    addSaveFunc([useAccount, this] {
        if (useAccount->getState() !=
            Settings::getInstance()->getBool("ScraperUseAccountScreenScraper")) {
            Settings::getInstance()->setBool("ScraperUseAccountScreenScraper",
                                             useAccount->getState());
            setNeedsSaving();
        }
    });
}
"""

GUI_IMPORTER = """\
GuiGameImporter::GuiGameImporter(std::string title, std::function<void()> updateCallback)
    : mMenu {title}
{
    mGamesOnly = std::make_shared<SwitchComponent>();
    mGamesOnly->setState(Settings::getInstance()->getBool("ImporterGamesOnly"));
    mMenu.addWithLabel(_("ONLY INCLUDE APPS "
                         "CATEGORIZED AS GAMES"), mGamesOnly);
    mMenu.addSaveFunc([this] {
        Settings::getInstance()->setBool("ImporterGamesOnly", mGamesOnly->getState());
    });
}
"""

GUI_MEDIA_VIEWER = """\
GuiMediaViewerOptions::GuiMediaViewerOptions(const std::string& title)
    : GuiSettings {title}
{
    // Saved once you say so, and then at once.
    auto helpPrompts = std::make_shared<OptionListComponent<std::string>>(_("HELP PROMPTS"), false);
    helpPrompts->add(_("TOP"), "top", selectedHelpPrompts == "top");
    helpPrompts->add(_("DISABLED"), "disabled", selectedHelpPrompts == "disabled");
    addWithLabel(_("HELP PROMPTS"), helpPrompts);
    addSaveFunc([helpPrompts, this] {
        const std::string chosen {helpPrompts->getSelected()};
        mWindow->pushGui(new GuiMsgBox(_("SURE?"), _("YES"), [this, chosen] {
            Settings::getInstance()->setString("MediaViewerHelpPrompts", chosen);
        }));
    });
}
"""

SORTS = """\
namespace FileSorts
{
    const FileData::SortType typesArr[] {
        FileData::SortType(&compareName, "name, ascending"),
        FileData::SortType(&compareNameDescending, "name, descending"),

        FileData::SortType(&compareSystem, "system, ascending"),
        FileData::SortType(&compareSystemDescending, "system, descending")};

    const std::vector<FileData::SortType> SortTypes {typesArr, typesArr + sizeof(typesArr) /
                                                                              sizeof(typesArr[0])};
}
"""

SETTINGS_H = """\
class Settings
{
public:
    bool getBool(const std::string& name);

    bool setBool(const std::string& name, bool value);
    bool setInt(const std::string& name, int value);
    bool setFloat(const std::string& name, float value);
    bool setString(const std::string& name, const std::string& value);

private:
    //	Clear everything and load default values.
    void setDefaults();
};
"""

GUI_MENU_CPP, SCRAPER_CPP, _COLLECTIONS, SCREENSAVER_CPP, VIEWER_CPP, _STATUS, IMPORTER_CPP = esdemenus.MENUS
MENU_FILES = {
    **{path: "// Nothing here.\n" for path in esdemenus.MENUS},
    **{path.replace(".cpp", ".h"): "class Gui; // a menu's header only declares -> no code\n" for path in esdemenus.MENUS},
    GUI_MENU_CPP: GUI_MENU,
    SCRAPER_CPP: GUI_SCRAPER,
    SCREENSAVER_CPP: GUI_SCREENSAVER,
    VIEWER_CPP: GUI_MEDIA_VIEWER,
    IMPORTER_CPP: GUI_IMPORTER,
    esdemenus.SORTS: SORTS,
    esdemenus.SETTINGS_HEADER: SETTINGS_H,
}
