"""What a theme declares in its `capabilities.xml`, and the stored scan's `themes` (docs/topics/scanning.md#themes)."""

from dataclasses import replace

import pytest

from reap.appdata import Theme, ThemeChoice, Themes, ThemeWords, UnreadableTheme, load_stored, read_capabilities, save_stored, theme_line
from reap.errors import ConfigError
from tests.test_appdata import STORED

WORDS = ThemeWords(
    ("builtin-instant", "builtin-slide", "builtin-fade"), ("systemToSystem", "systemToGamelist"), ("medium", "large"), ("16:9", "4:3", "3:2"),
)
THEMES = Themes(
    "linear-es-de", ("themes-list", "*disabled"), WORDS, "https://example.org/themes-list.git",
    {"linear-es-de": Theme((ThemeChoice("carousel"), ThemeChoice("noGameMedia", False)), ("dark", "light"), ("medium",), ("16:9", "4:3"),
                           (ThemeChoice("instant"), ThemeChoice("hidden", False)), ("builtin-fade",))},
)


def capabilities(body):
    return read_capabilities(f"<themeCapabilities>{body}</themeCapabilities>", WORDS)


def test_a_theme_declares_its_choices():
    got = read_capabilities("""\
<!-- Theme -- capabilities for a made-up theme -->
<?xml version="1.0"?>
<themeCapabilities>
    <themeName>Made & up</themeName>
    <aspectRatio>16:9</aspectRatio>
    <aspectRatio>4:3</aspectRatio>
    <fontSize>medium</fontSize>
    <colorScheme name="dark"><label language="en_US">Dark &nbsp; & grey</label></colorScheme>
    <variant name="grid"><selectable>true</selectable></variant>
    <variant name="plain"/>
    <variant name="noGameMedia"><selectable>false</selectable></variant>
    <transitions name="instant"><label>Instant</label><systemToSystem>instant</systemToSystem></transitions>
    <suppressTransitionProfiles><entry>builtin-fade</entry><entry>builtin-zoom</entry></suppressTransitionProfiles>
</themeCapabilities>
""", WORDS)
    assert got == Theme(
        (ThemeChoice("grid"), ThemeChoice("plain", False), ThemeChoice("noGameMedia", False)), ("dark",), ("medium",), ("16:9", "4:3"),
        (ThemeChoice("instant"),), ("builtin-fade",),
    )


def test_what_the_frontend_passes_over_in_a_theme_is_no_choice():
    got = capabilities(
        '<variant/><variant name="all"/><variant name="grid"><selectable>no</selectable></variant><variant name="grid"/>'
        '<colorScheme/><colorScheme name="dark"/><colorScheme name="dark"/><fontSize/><aspectRatio>16:9</aspectRatio><aspectRatio>16:9</aspectRatio>'
        '<transitions name="builtin-fade"><systemToSystem>fade</systemToSystem></transitions>'
        '<transitions name="empty"><label>Nothing</label><selectable>true</selectable></transitions>'
        '<transitions name="misspelt"><systemToSytem>slide</systemToSytem></transitions>'
        '<fontSize>huge</fontSize><fontSize> medium </fontSize><aspectRatio>22:9</aspectRatio>'
    )
    assert got == Theme((ThemeChoice("grid", False),), ("dark",), (), ("16:9",))


@pytest.mark.parametrize("says, may", [
    ("", None), ("<selectable/>", True), ("<selectable>1</selectable>", True), *((f"<selectable>{no}</selectable>", False) for no in ("0", "false", "False", "no", "N")),
])
def test_what_may_be_chosen(says, may):  # one that doesn't say: a transition profile may, and a variant may not
    got = capabilities(f'<variant name="a">{says}</variant><transitions name="b">{says}<systemToSystem>slide</systemToSystem></transitions>')
    assert got.variants == (ThemeChoice("a", may is True),) and got.transitions == (ThemeChoice("b", may is not False),)


@pytest.mark.parametrize("text, why", [
    ("<themeCapabilities>", "not well-formed XML"), ("<theme/>", "its root is theme, not themeCapabilities"),
])
def test_a_file_that_declares_no_theme_is_unreadable(text, why):
    with pytest.raises(UnreadableTheme, match=why):
        read_capabilities(text, WORDS)


@pytest.mark.parametrize("text", ["", "<!-- nothing to choose -->\n", '<?xml version="1.0"?>\n<!-- nothing -->'])
def test_a_file_with_nothing_in_it_is_a_theme_with_no_choices(text):
    assert read_capabilities(text, WORDS) == Theme()


def test_what_each_choice_takes():
    theme = THEMES.bundled["linear-es-de"]
    takes = {choice: theme.takes(choice, WORDS) for choice in ("variant", "color_scheme", "font_size", "aspect_ratio", "transitions")}
    assert takes == {
        "variant": ("carousel",), "color_scheme": ("dark", "light"), "font_size": ("medium",), "aspect_ratio": ("automatic", "16:9", "4:3"),
        "transitions": ("automatic", "instant", "builtin-instant", "builtin-slide"),
    }
    assert Theme().takes("aspect_ratio", WORDS) == () and Theme().takes("transitions", WORDS)[0] == "automatic"
    assert theme.holds_back("variant", "noGameMedia") and theme.holds_back("transitions", "hidden")
    assert not theme.holds_back("variant", "carousel") and not theme.holds_back("font_size", "medium")


def test_a_stored_scan_keeps_its_themes(tmp_path):
    stored = replace(STORED, facts=replace(STORED.facts, themes=THEMES))
    save_stored(tmp_path, stored)
    assert load_stored(tmp_path, "retroarch") == stored
    path = tmp_path / "retroarch.scan.json"
    path.write_text(path.read_text(encoding="utf-8").replace('"fallback": "linear-es-de"', '"fallback": "slate-es-de"'), encoding="utf-8")
    with pytest.raises(ConfigError, match="fallback slate-es-de isn't one of the themes in bundled"):
        load_stored(tmp_path, "retroarch")


@pytest.mark.parametrize("key, value, why", [
    ("name", "themes/slate-es-de", "expected the name of the theme's folder, such as linear-es-de, not a path"),
    ("name", "..", "not a path"), ("name", " slate-es-de", "expected the name of the theme's folder"), ("name", "a\nb", "the theme's folder"), ("name", "slate-es-de_DISABLED", "a folder of this name is passed over"), ("name", "themes-list", "is passed over"),
    ("name", "", "expected text, not ''"), ("variant", None, "expected text, not None"),
    ("aspect_ratio", 969, "expected text, not 969; YAML reads an unquoted"), ("transitions", False, "expected text, not False; YAML reads"),
])
def test_the_form_of_a_configs_line(key, value, why):
    assert why in theme_line(THEMES, key, value)


def test_any_text_is_a_choices_form_and_a_folders_name_a_themes():
    assert theme_line(THEMES, "variant", "a/b") is None and theme_line(THEMES, "name", "slate-es-de") is None
