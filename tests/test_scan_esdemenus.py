"""The reader of ES-DE's menus (docs/topics/scanning.md#es-des-menus), on made-up menus in the shape of its own."""

import re

import pytest

from reap.appdata import Key
from reap.errors import ScanError
from reap.scan.apps import esde, esdemenus
from reap.scan.tree import DictTree
from tests.esde_tree import GUI_MENU_CPP, MENU_FILES, SCRAPER_CPP, SCREENSAVER_CPP

KEYS = {
    name: Key(esde.CFG, (name,), type_, default)
    for name, type_, default in (
        ("StartupSystem", "string", ""), ("DefaultSortOrder", "string", "name, ascending"), ("ScreenRotate", "int", "0"), ("MediaDirectory", "string", ""),
        ("DebugMode", "bool", "false"), ("Debug", "bool", "false"), ("AudioDriver", "string", "openslES"), ("Scraper", "string", "screenscraper"),
        ("ScraperFilter", "int", "0"), ("ScraperUsernameScreenScraper", "string", ""), ("ScraperRetryOnErrorCount", "int", "3"),
        ("ScraperUseAccountScreenScraper", "bool", "true"), ("ScreensaverTimer", "int", "300000"),
        ("ImporterGamesOnly", "bool", "false"), ("MediaViewerHelpPrompts", "string", "top"), ("DetectedLocale", "string", ""), ("NewThing", "bool", "true"),
    )
}


def read(files=MENU_FILES, keys=KEYS):
    return esdemenus.read(DictTree(files), esde._condition, keys)


def edited(path, old, new):
    assert old in MENU_FILES[path], old
    return {**MENU_FILES, path: MENU_FILES[path].replace(old, new, 1)}


def test_each_key_a_menu_sets_has_its_name_its_menu_and_its_choices():
    shown = read()
    said = {name: (" > ".join(key.menu_path), key.label) for name, key in shown.items()}
    assert said == {
        "StartupSystem": ("UI SETTINGS", "SYSTEM ON STARTUP"),
        "DefaultSortOrder": ("UI SETTINGS", "GAMES DEFAULT SORT ORDER"),
        "ScreenRotate": ("UI SETTINGS", "ROTATE SCREEN (REQUIRES RESTART)"),  # the row's name, not the list's own title
        "MediaDirectory": ("UI SETTINGS", "GAME MEDIA DIRECTORY"),
        "DebugMode": ("UI SETTINGS", "DEBUG MODE"),  # a switch saved by fixed values
        "AudioDriver": ("SOUND SETTINGS", "AUDIO DRIVER (REQUIRES RESTART)"),
        "Scraper": ("SCRAPER", "SCRAPE FROM"),
        "ScraperFilter": ("SCRAPER", "SCRAPE THESE GAMES"),
        "ScraperUsernameScreenScraper": ("SCRAPER > ACCOUNT SETTINGS", "SCREENSCRAPER USERNAME"),
        "ScraperRetryOnErrorCount": ("SCRAPER > ACCOUNT SETTINGS", "AUTOMATIC RETRIES ON ERROR"),
        "ScraperUseAccountScreenScraper": ("UI SETTINGS > SCREENSAVER SETTINGS", 'USE THIS "ACCOUNT"'),
        "ScreensaverTimer": ("UI SETTINGS > SCREENSAVER SETTINGS", "START SCREENSAVER AFTER (MINUTES)"),
        "ImporterGamesOnly": ("UTILITIES > GAME IMPORTER", "ONLY INCLUDE APPS CATEGORIZED AS GAMES"),
        "MediaViewerHelpPrompts": ("UTILITIES > MEDIA VIEWER SETTINGS", "HELP PROMPTS"),
    }
    assert {name: key.values for name, key in shown.items() if key.values is not None} == {
        "DefaultSortOrder": (("name, ascending", "NAME, ASCENDING"), ("name, descending", "NAME, DESCENDING")),
        "ScreenRotate": (("0", "DISABLED"), ("90", "90 DEGREES")),
        "AudioDriver": (("openslES", "OPENSL ES"), ("AAudio", "AAUDIO")),  # not the one iOS has, nor the one commented out
        "Scraper": (("screenscraper", "SCREENSCRAPER"), ("thegamesdb", "THEGAMESDB")),
        "ScraperFilter": (("0", "ALL GAMES"), ("1", "FAVORITE GAMES")),  # saved as its place in the list
        "MediaViewerHelpPrompts": (("top", "TOP"), ("disabled", "DISABLED")),
    }
    assert {name: key.scale for name, key in shown.items() if key.scale is not None} == {"ScreensaverTimer": 60000}  # minutes shown, milliseconds kept
    row = MENU_FILES[GUI_MENU_CPP].splitlines()[int(shown["AudioDriver"].where.removeprefix(f"{GUI_MENU_CPP}:")) - 1]
    assert '_("AUDIO DRIVER (REQUIRES RESTART)")' in row


AAUDIO = '    audioDriver->add("AAUDIO", "AAudio", selectedDriver == "AAudio");\n'
SAVE = 'Settings::getInstance()->setString("AudioDriver", audioDriver->getSelected());'
ROW = 's->addWithLabel(_("AUDIO DRIVER (REQUIRES RESTART)"), audioDriver);'
MADE = 'std::make_shared<OptionListComponent<std::string>>(_("AUDIO DRIVER"), false)'
SORTS_ROW = '    s->addWithLabel(_("GAMES DEFAULT SORT ORDER"), defaultSortOrder);\n'


@pytest.mark.parametrize("old, new", [
    (AAUDIO, '    audioDriver\n        ->add(\n"AAUDIO",\n "AAudio", false);\n'),
    (SAVE, 'const std::string driver {audioDriver->getSelected()};\n            Settings::getInstance()->setString("AudioDriver", driver);'),
    (SAVE, 'auto& settings = *Settings::getInstance(); settings.setString("AudioDriver", audioDriver->getSelected());'),
    (SAVE, 'const std::string driver {audioDriver->getSelected()};\n if (driver != "") LOG(LogDebug) << driver;\n Settings::getInstance()->setString("AudioDriver", driver);\n restart(driver);'),
    # a row or a control of the same name in a block of its own, or a row declared again
    ('    row.makeAcceptInputHandler(std::bind(&GuiMenu::openMediaViewerOptions', '    {\n ComponentListRow row;\n row.addElement(std::make_shared<TextComponent>(_("FIRST THING"), font), true);\n s->addRow(row);\n }\n'
     '    row.makeAcceptInputHandler(std::bind(&GuiMenu::openMediaViewerOptions'),
    ("    rowMediaDir.addElement(mediaDirectory, true);\n", '    {\n auto mediaDirectory = std::make_shared<TextComponent>(_("OTHER"), font);\n }\n    rowMediaDir.addElement(mediaDirectory, true);\n'),
    ("    // Screensaver.\n", '    {\n ComponentListRow screensaverRow;\n screensaverRow.addElement(std::make_shared<TextComponent>(_("FIRST THING"), font), true);\n s->addRow(screensaverRow);\n }\n'),
    ("    rowMediaDir.addElement(mediaDirectory, true);\n", '    rowMediaDir.addElement(std::make_shared<TextComponent>(_("SOMETHING"), font), true);\n rowMediaDir = ComponentListRow();\n rowMediaDir.addElement(mediaDirectory, true);\n'),
])
def test_the_same_menu_written_another_way_reads_the_same(old, new):
    def facts(shown):
        return {name: (key.label, key.menu_path, key.values, key.scale) for name, key in shown.items()}

    assert facts(read(edited(GUI_MENU_CPP, old, new))) == facts(read())


def test_a_choice_added_in_another_method_may_not_be_there():
    with pytest.raises(ScanError, match="a choice of mScraper that is there only sometimes"):
        read(edited(SCRAPER_CPP, '    auto s = new GuiSettings(_("ACCOUNT SETTINGS"));\n', '    auto s = new GuiSettings(_("ACCOUNT SETTINGS"));\n    mScraper->add("ARCADEDB", "arcadedb", false);\n'))


@pytest.mark.parametrize("old, new, problem", [
    # a choice the reader can't see, or can't be sure of
    (AAUDIO, AAUDIO + "    for (auto& each : more) audioDriver->add(each.first, each.second, false);\n", "a choice of audioDriver that is there only sometimes"),
    (AAUDIO, '    if (canAAudio)\n    ' + AAUDIO, "a choice of audioDriver that is there only sometimes"),
    (AAUDIO, '    if (canAAudio) {\n    ' + AAUDIO + "    }\n", "a choice of audioDriver that is there only sometimes"),
    (AAUDIO, '    audioDriver->add("AAUDIO", AAUDIO_NAME, false);\n', "can't read this choice of audioDriver"),
    (AAUDIO, '    audioDriver->add(driverName(1), "AAudio", false);\n', "can't read this choice of audioDriver"),
    (AAUDIO, AAUDIO + "    audioDriver->addEntries(moreDrivers);\n", "`audioDriver` used in a way this reader doesn't follow"),
    (AAUDIO, AAUDIO + "    addDrivers(audioDriver);\n", "`audioDriver` used in a way this reader doesn't follow"),
    (AAUDIO, AAUDIO + '    auto list = drivers();\n    list->add("OBOE", "oboe", false);\n', "a choice added to `list`, which this reader knows as no list"),
    (AAUDIO, AAUDIO + "    audioDriver->clearEntries();\n", "the choices of audioDriver are taken out and put together again"),
    ("void GuiMenu::openScreensaverOptions()\n{\n", 'void GuiMenu::openScreensaverOptions()\n{\n    mTheme->add("X", "x", false);\n', "a choice added to `mTheme`"),
    (AAUDIO, AAUDIO + AAUDIO, "a choice of AudioDriver is there twice"),
    ("#if defined(__IOS__)\n    audioDriver", "#if defined(__NEWOS__)\n    audioDriver", "#if names __NEWOS__"),
    ('    audioDriver->add("OPENSL ES", "openslES", selectedDriver == "openslES");\n', "", "AudioDriver starts as 'openslES', which isn't among its choices: AAudio"),
    ("FileSorts::SortTypes.size() - 2", "FileSorts::SortTypes.size()", "no longer lists the sort orders as this reader knows"),
    ("        if (sort.description == sortOrder)\n", '        if (sort.description == "name, ascending")\n continue;\n if (sort.description == sortOrder)\n', "no longer lists the sort orders as this reader knows"),
    (SORTS_ROW, '    defaultSortOrder->add(_("RANDOM"), &randomSort, false);\n' + SORTS_ROW, "does more with the sort orders than this reader knows"),
    ("    if (sortOrder == \"\") {\n", "    if (!showAll)\n numSortTypes -= 2;\n    if (sortOrder == \"\") {\n", "does more with the sort orders than this reader knows"),
    (SORTS_ROW, "    addExtraSorts(defaultSortOrder);\n" + SORTS_ROW, "`defaultSortOrder` used in a way this reader doesn't follow"),
    (MADE, MADE.replace("false)", "false, moreDrivers())"), "audioDriver is made as more than a list to choose one from"),
    (AAUDIO, AAUDIO + '#include "Drivers.inl"\n', "a file included in the middle of GuiMenu::openSoundOptions"),
    (AAUDIO, '    audioDriver->add("aaudio.svg", "AAUDIO", selectedDriver == "AAudio");\n', "a choice of audioDriver whose value isn't the one it is chosen by"),
    # a list that ES-DE no longer makes as it runs
    ("startupSystem->add(Utils::String::toUpper((*it)->getFullName()), (*it)->getName(), false);", "", "every choice of StartupSystem can be read now"),
    # what is saved isn't the choice
    (SAVE, SAVE.replace("audioDriver->getSelected()", "Utils::String::toLower(audioDriver->getSelected())"), "reaches the file as `Utils :: String :: toLower ( $ -> getSelected ( ) )`"),
    (SAVE, 'std::string driver {audioDriver->getSelected()};\n if (driver == "x") driver = "y";\n Settings::getInstance()->setString("AudioDriver", driver);', "changed after"),
    (SAVE, 'std::string driver {audioDriver->getSelected()};\n normalize(driver);\n Settings::getInstance()->setString("AudioDriver", driver);', "changed after"),
    (SAVE, SAVE + '\n if (audioDriver->getSelected() == "AAudio") Settings::getInstance()->setString("AudioDriver", "aa");', "AudioDriver is set to something else than the choice here too"),
    (SAVE, SAVE + '\n const std::string driver {"x" + audioDriver->getSelected()};\n Settings::getInstance()->setString("AudioDriver", driver);', "AudioDriver is set from audioDriver in two ways"),
    ('atoi(screenRotate->getSelected().c_str())', 'screenRotate->getSelectedId() + startupSystem->getSelectedId()', "ScreenRotate is set from two controls at once"),
    ('screenRotate->add(_("90 DEGREES"), "90", selectedScreenRotate == "90");', 'screenRotate->add(_("AUTOMATIC"), "auto", selectedScreenRotate == "auto");', "ScreenRotate is a whole number, and a choice of it isn't"),
    # a key and its row that don't tie
    (SAVE, 'save("AudioDriver", audioDriver->getSelected());', "the row 'AUDIO DRIVER (REQUIRES RESTART)' sets no key this reader sees"),
    (SAVE, SAVE.replace('"AudioDriver"', "KEY_DRIVER"), "can't read which key this sets"),
    (SAVE, SAVE.replace('"AudioDriver"', '"AudioOutput"'), "a menu sets AudioOutput, which Settings.cpp doesn't have in an Android build"),
    (SAVE, SAVE.replace("setString", "setInt"), "setInt sets AudioDriver, which is a string"),
    (SAVE, SAVE + ' Settings::getInstance()->setString("Scraper", audioDriver->getSelected());', "Scraper is set from two controls"),
    (ROW, "", "audioDriver, which AudioDriver is set from, has no row in a menu"),
    (ROW, "s->addWithLabel(driverLabel, audioDriver);", "can't read the one name AudioDriver has on screen"),
    (ROW, "s->addWithLabel(_(\"AUDIO DRIVER\"), audioDriver); " + ROW, "can't read the one name AudioDriver has on screen"),
    ('"MediaDirectory", newVal', '"MediaDirectory", Utils::String::trim(newVal)', "MediaDirectory is set here, and this reader can't tie it to a control"),
    ('"MediaDirectory", newVal);', '"MediaDirectory", newVal);\n        Settings::getInstance()->setString("DetectedLocale", newVal);', "updateValMediaDir sets MediaDirectory and DetectedLocale to what is typed"),
    ("rowMediaDir.makeAcceptInputHandler(", "rowMediaDir.onOpened(", "MediaDirectory is set here, and this reader can't tie it to a control"),
    ("    s->addRow(rowMediaDir);\n", '    mediaDirectory->setText(_("MEDIA FOLDER"));\n    s->addRow(rowMediaDir);\n', "'GAME MEDIA DIRECTORY', a row's name, is changed here"),
    (SAVE, 'save(&Settings::setString, "AudioDriver");', "setString handed on"),
    # a switch that isn't its key, as it is
    ('debugMode->setState(Settings::getInstance()->getBool("DebugMode"));', 'debugMode->setState(!Settings::getInstance()->getBool("DebugMode"));', "the switch debugMode doesn't start from DebugMode"),
    (ROW, 'auto more = new GuiSettings(_("MORE")); more->addWithLabel(_("AUDIO DRIVER (REQUIRES RESTART)"), audioDriver);', "AudioDriver's row may be in another menu than GuiMenu::openSoundOptions's one"),
    # a menu nothing opens, or two entries do
    ("[this] { openSoundOptions(); }", "nullptr", "no entry of a menu leads to GuiMenu::openSoundOptions"),
    ('    addEntry(_("SOUND SETTINGS")', '    addEntry(_("AUDIO"), mMenuColorPrimary, true, [this] { openSoundOptions(); });\n    addEntry(_("SOUND SETTINGS")', "2 entries of a menu lead to GuiMenu::openSoundOptions"),
    ("&GuiMenu::openMediaViewerOptions, this", "&GuiMenu::openSoundOptions, this", "2 entries of a menu lead to GuiMenu::openSoundOptions"),  # one of them further down
    # code the reader doesn't look in
    ("GuiMenu::GuiMenu()\n", 'namespace { void reset() { Settings::getInstance()->setBool("Debug", false); } }\nGuiMenu::GuiMenu()\n', "outside the methods of its class"),
    ("void GuiMenu::openMediaViewerOptions()\n", "auto GuiMenu::fill() -> void\n{\n    mTheme->addEntries(more);\n}\n\nvoid GuiMenu::openMediaViewerOptions()\n", "-> outside the methods of its class"),
    ("GuiMenu::GuiMenu()\n", "#define MUTE setBool(\"Debug\", true)\nGuiMenu::GuiMenu()\n", "a macro that may hold a menu's code"),
    ("GuiMenu::GuiMenu()\n", "#define SWITCH(KEY, LABEL) addSwitch(KEY, LABEL)\nGuiMenu::GuiMenu()\n", "a macro that may hold a menu's code"),
])
def test_what_the_reader_cant_be_sure_of_is_a_scanner_problem(old, new, problem):
    with pytest.raises(ScanError, match=re.escape(problem)):
        read(edited(GUI_MENU_CPP, old, new))


NEW_MENU = MENU_FILES[SCREENSAVER_CPP].replace("GuiScreensaverOptions", "GuiNewOptions").replace("ScraperUseAccountScreenScraper", "NewThing")


@pytest.mark.parametrize("path", ["es-app/src/guis/GuiNewOptions.cpp", "es-core/src/guis/GuiNewOptions.cpp", "es-app/src/guis/GuiNewOptions.h"])
def test_a_menu_in_a_file_the_scanner_doesnt_parse_stops_the_scan(path):
    with pytest.raises(ScanError, match=re.escape(f"is neither a menu this scanner parses nor listed as none: {path} (`Settings::getInstance()->set")):
        read({**MENU_FILES, path: NEW_MENU})


def test_a_file_listed_as_no_menu_is_let_by_until_it_has_a_menus_parts():
    path = "es-core/src/AudioManager.cpp"
    sets = 'void AudioManager::init()\n{\n    Settings::getInstance()->setInt("SoundVolumeVideos", 100);\n}\n'
    assert read({**MENU_FILES, path: sets}) == read()
    with pytest.raises(ScanError, match=re.escape(f"{path}:5: has SwitchComponent, and is listed as no menu")):
        read({**MENU_FILES, path: sets + "auto mute = std::make_shared<SwitchComponent>();\n"})


def test_a_row_moved_into_a_menu_inside_a_menus_own_is_a_scanner_problem():
    own = 'addWithLabel(_("START SCREENSAVER AFTER (MINUTES)"), screensaverTimer);'
    inside = f'row.makeAcceptInputHandler([this] {{ auto adv = new GuiSettings(_("ADVANCED")); adv->{own} mWindow->pushGui(adv); }});'
    with pytest.raises(ScanError, match="ScreensaverTimer's row may be in another menu"):
        read(edited(SCREENSAVER_CPP, own, inside))


@pytest.mark.parametrize("how", ["std::bind(&Settings::setBool, Settings::getInstance(), key, on)", "auto set = Settings::getInstance()->setBool"])
def test_a_setter_handed_on_in_a_file_the_scanner_doesnt_know_stops_the_scan(how):
    with pytest.raises(ScanError, match="neither a menu this scanner parses nor listed as none"):
        read({**MENU_FILES, "es-app/src/guis/GuiHelper.cpp": f"{how};\n"})


@pytest.mark.parametrize("declared, name", [("template <typename T> bool set(const std::string& name, T value);", "set"), ("void toggle(const std::string& name);", "toggle"), ("void store(\n        std::string_view name);", "store")])
def test_a_new_way_to_set_a_key_stops_the_scan(declared, name):
    with pytest.raises(ScanError, match=f"Settings.h: has {name}, which may set a key"):
        read(edited(esdemenus.SETTINGS_HEADER, "    bool setBool(", f"    {declared}\n    bool setBool("))


def test_sort_orders_the_menu_lists_otherwise_are_a_scanner_problem():
    with pytest.raises(ScanError, match="SortTypes isn't all of it"):
        read(edited(esdemenus.SORTS, "SortTypes {typesArr,", "SortTypes {typesArr + 2,"))
    with pytest.raises(ScanError, match="the last two sort orders aren't the system's"):
        read(edited(esdemenus.SORTS, "system, descending", "size, descending"))


def test_settings_with_a_setter_fewer_are_a_scanner_problem():
    with pytest.raises(ScanError, match="Settings.h: no longer has setFloat"):
        read(edited(esdemenus.SETTINGS_HEADER, "    bool setFloat(const std::string& name, float value);\n", ""))


def test_a_list_handed_on_by_a_method_above_the_one_that_makes_it_is_a_scanner_problem():
    with pytest.raises(ScanError, match="`mScraper` used in a way this reader doesn't follow"):
        read(edited(SCRAPER_CPP, "GuiScraperMenu::GuiScraperMenu(std::string title)\n", "void GuiScraperMenu::more()\n{\n    fill(this->mScraper);\n}\n\nGuiScraperMenu::GuiScraperMenu(std::string title)\n"))


def test_code_in_a_menus_header_is_a_scanner_problem():
    with pytest.raises(ScanError, match=re.escape("GuiScraperMenu.h:1: has code")):
        read({**MENU_FILES, SCRAPER_CPP.replace(".cpp", ".h"): '    void more() { mScraper->add("ARCADEDB", "arcadedb", false); }\n'})


def test_a_sliders_number_kept_another_way_is_a_scanner_problem():
    with pytest.raises(ScanError, match="ScreensaverTimer's number reaches the file as"):
        read(edited(SCREENSAVER_CPP, "* (1000 * 60)", "* mFactor"))


def test_a_menu_file_that_is_gone_is_a_scanner_problem():
    with pytest.raises(ScanError, match=re.escape(f"{SCRAPER_CPP} isn't in the source")):
        read({path: text for path, text in MENU_FILES.items() if path != SCRAPER_CPP})
