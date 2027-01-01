"""ES-DE's theme from `apps.esde.theme` to its settings file, on a simulated device (docs/topics/writing.md#a-frontends-theme)."""

import pytest

from reap.errors import DeviceError
from reap.net import Http
from reap.run import Outcome
from reap.settings.step import SettingsStep
from tests.fakenet import FakeWeb
from tests.test_settings_formats import ES
from tests.test_settings_step import (
    ES_SETTINGS, ESDE, MANAGE, STORAGE, TREE, bench, install, key_of, nova_device, planned, set_lines,
)

DOWNLOADED = f"{STORAGE}/Android/data/{ESDE}/files/themes"
BY_HAND = f"{STORAGE}/ES-DE/themes"
GET = "theme: Main menu > UI Settings > Theme downloader: download made-up-es-de"
WAITS = "esde: its theme's settings wait for made-up-es-de to be on the device"
NOT_LISTED = ("esde: its theme list has no theme made-up-es-de: check the name, which is its folder's, or put that folder in themes/ in your"
              " workspace")
LIST = "https://gitlab.com/es-de/themes/themes-list/-/raw/HEAD/themes.json"  # as the stored scan's address comes to
WITHOUT_IT = '{"themes": [{"name": "Other", "reponame": "other-es-de", "url": "https://github.com/someone/other-es-de.git"}]}'
MADE_UP = b"""<!-- a made-up theme -->
<themeCapabilities>
    <aspectRatio>16:9</aspectRatio>
    <fontSize>medium</fontSize>
    <colorScheme name="dark"/><colorScheme name="light"/>
    <variant name="grid"><selectable>true</selectable></variant><variant name="list"><selectable>true</selectable></variant>
    <variant name="noGameMedia"><selectable>false</selectable></variant>
    <transitions name="quick"><systemToSystem>instant</systemToSystem></transitions>
    <suppressTransitionProfiles><entry>builtin-fade</entry></suppressTransitionProfiles>
</themeCapabilities>
"""


@pytest.fixture
def opened():
    """A Nova where ES-DE has been set up, its data and ROM folders picked, with no theme but the one that ships in it."""
    dev = nova_device()
    dev.switch = "1"
    install(dev, ESDE, 34, "3.5.0", uid=10140, requested=(MANAGE,))
    dev.allowed.add((ESDE, "MANAGE_EXTERNAL_STORAGE"))
    dev.grant_table = (f"  * UID 10140 holds:\n    UriPermission{{1a2b {TREE}primary%3AES-DE [user 0]}}\n"
                       f"    UriPermission{{3c4d {TREE}primary%3AROMs [user 0]}}\n")
    dev.remote_files.update({ES_SETTINGS: ES, f"{STORAGE}/ROMs/.nomedia": b""})
    return dev


def themed(tmp_path, dev, theme, outcome="unchanged", step=None, web=None):
    """`web` answers for the network; without it ES-DE's theme list is there and hasn't got the theme."""
    b = bench(tmp_path, dev, [planned(tmp_path, "esde", ESDE, outcome=outcome, target_sdk=34, permissions=(MANAGE,))], step=step,
              config=f"apps: {{obtainium: {{install: false}}, esde: {{theme: {theme}}}}}\n")
    b.run.ctx.http = Http(transport=web if web is not None else FakeWeb({LIST: WITHOUT_IT}))
    b.plan = b.step.plan(b.run, b.earlier)
    return b


def changes(plan):
    """Each key listed, with what it goes from and to, and why."""
    return {key_of(line): line[90:].strip() for line in set_lines(plan)}


def test_a_theme_that_is_there_is_chosen_with_its_choices_and_a_second_plan_is_quiet(tmp_path, opened):
    opened.remote_files[f"{DOWNLOADED}/made-up-es-de/capabilities.xml"] = MADE_UP
    theme = "{name: made-up-es-de, variant: list, color_scheme: dark, font_size: medium, aspect_ratio: '16:9', transitions: builtin-slide}"
    b = themed(tmp_path, opened, theme)
    assert b.plan.problems == [] and b.plan.notes == [] and b.plan.asked == []
    assert changes(b.plan) == {
        "Theme": "(absent) -> 'made-up-es-de'   (apps.esde.theme)", "ThemeVariant": "(absent) -> 'list'   (apps.esde.theme)",
        "ThemeColorScheme": "(absent) -> 'dark'   (apps.esde.theme)",
        "ThemeFontSize": "(absent) -> 'medium'   (apps.esde.theme)", "ThemeAspectRatio": "(absent) -> '16:9'   (apps.esde.theme)",
        "ThemeTransitions": "(absent) -> 'builtin-slide'   (apps.esde.theme)",
    }
    assert b.step.apply(b.run, b.plan, b.earlier) == [Outcome(True, "esde: wrote 6 keys in es_settings.xml")]
    written = opened.remote_files[ES_SETTINGS]
    assert b'<string name="Theme" value="made-up-es-de" />' in written and b'<string name="ThemeVariant" value="list" />' in written
    b.run.state.save()
    again = themed(tmp_path, opened, theme).plan
    assert again.lines == [] and not again.changes


def test_a_theme_that_isnt_there_is_yours_to_get_on_every_run_and_none_of_its_keys_is_written(tmp_path, opened):
    opened.remote_files[f"{DOWNLOADED}/made-up-es-de/theme.xml"] = b"<theme/>"  # a download that was cut short
    for _run in range(2):
        b = themed(tmp_path, opened, "{name: made-up-es-de, variant: list}")
        assert b.plan.lines == [f"  {'by hand':<16} {'esde':<14} {GET}"] and b.plan.notes == [WAITS, NOT_LISTED] and b.plan.problems == []
        assert [(each.text, each.unseen) for each in b.plan.asked] == [(GET, False)]
        assert b.step.apply(b.run, b.plan, b.earlier) == [Outcome(True, f"esde: {GET}", pending=True)]
        assert opened.remote_files[ES_SETTINGS] == ES
    opened.remote_files[f"{DOWNLOADED}/made-up-es-de/capabilities.xml"] = MADE_UP
    b = themed(tmp_path, opened, "{name: made-up-es-de, variant: list}")
    assert set(changes(b.plan)) == {"Theme", "ThemeVariant"} and b.plan.asked == [] and b.plan.notes == []


def test_the_rest_of_the_file_is_written_while_the_theme_waits(tmp_path, opened):
    b = themed(tmp_path, opened, "{name: made-up-es-de}, settings: {controls: {layout: nintendo}}")
    assert list(changes(b.plan)) == ["InputSwapButtons"]
    assert b.step.apply(b.run, b.plan, b.earlier) == [
        Outcome(True, "esde: wrote 1 key in es_settings.xml"), Outcome(True, f"esde: {GET}", pending=True)]


def test_a_theme_gone_between_plan_and_apply_isnt_written(tmp_path, opened):
    path = f"{DOWNLOADED}/made-up-es-de/capabilities.xml"
    opened.remote_files[path] = MADE_UP
    b = themed(tmp_path, opened, "{name: made-up-es-de}")
    del opened.remote_files[path]
    assert b.step.apply(b.run, b.plan, b.earlier) == [Outcome(False, f"esde: {GET}: not in the plan; run plan again")]
    assert opened.remote_files[ES_SETTINGS] == ES


@pytest.mark.parametrize("more, written", [("", []), (", settings: {controls: {layout: nintendo}}", [Outcome(True, "esde: wrote 1 key in es_settings.xml")])])
def test_a_theme_that_comes_between_plan_and_apply_waits_for_a_plan_that_shows_it(tmp_path, opened, more, written):
    b = themed(tmp_path, opened, "{name: made-up-es-de, variant: list}" + more)
    opened.remote_files[f"{DOWNLOADED}/made-up-es-de/capabilities.xml"] = MADE_UP
    unplanned = [Outcome(False, f"esde: es_settings.xml {key}: not in the plan; run plan again") for key in ("Theme", "ThemeVariant")]
    assert b.step.apply(b.run, b.plan, b.earlier) == [*unplanned, *written]
    assert b"made-up-es-de" not in opened.remote_files[ES_SETTINGS]


def test_a_theme_in_a_data_folder_still_to_be_picked_isnt_asked_for_again(tmp_path, opened):
    opened.remote_files[f"{BY_HAND}/made-up-es-de/capabilities.xml"] = MADE_UP
    moved, theme = f"{STORAGE}/Emulators/ES-DE", "{name: made-up-es-de, variant: list}, data_folder: Emulators/ES-DE"
    b = themed(tmp_path, opened, theme, step=SettingsStep(move_files=True))
    b.step.apply(b.run, b.plan, b.earlier)
    assert f"{moved}/themes/made-up-es-de/capabilities.xml" in opened.remote_files
    again = b.step.plan(b.run, b.earlier)  # its files are there, and ES-DE hasn't been given the folder
    assert [each.text for each in again.asked] == [f"pick {moved} as esde's data folder"] and WAITS not in again.notes


@pytest.mark.parametrize("theme, key, problem", [
    ("variant: carousel", "ThemeVariant", "esde: made-up-es-de has no variant 'carousel'; it has: grid, list"),
    ("variant: noGameMedia", "ThemeVariant", "esde: made-up-es-de keeps its variant 'noGameMedia' for itself, so it can't be chosen; it has: grid, list"),
    ("color_scheme: Dark", "ThemeColorScheme", "esde: made-up-es-de has no color scheme 'Dark'; it has: dark, light"),
    ("aspect_ratio: '4:3'", "ThemeAspectRatio", "esde: made-up-es-de has no aspect ratio '4:3'; it has: automatic, 16:9"),
    ("transitions: builtin-fade", "ThemeTransitions",
     "esde: made-up-es-de has no transitions 'builtin-fade'; it has: automatic, quick, builtin-instant, builtin-slide"),
])
def test_a_choice_the_theme_hasnt_got_is_a_problem_and_the_others_are_written(tmp_path, opened, theme, key, problem):
    opened.remote_files[f"{DOWNLOADED}/made-up-es-de/capabilities.xml"] = MADE_UP
    b = themed(tmp_path, opened, f"{{name: made-up-es-de, font_size: medium, {theme}}}")
    assert b.plan.problems == [problem] and b.plan.failed
    assert set(changes(b.plan)) == {"Theme", "ThemeFontSize"} and key not in changes(b.plan)
    assert b.step.apply(b.run, b.plan, b.earlier) == [Outcome(False, problem), Outcome(True, "esde: wrote 2 keys in es_settings.xml")]


def test_the_theme_that_ships_is_checked_against_the_stored_scan_and_a_copy_on_the_device_goes_before_it(tmp_path, opened):
    b = themed(tmp_path / "a", opened, "{name: linear-es-de, color_scheme: oled, variant: grid}")
    assert list(changes(b.plan)) == ["ThemeColorScheme"]  # it is ES-DE's theme already
    [problem] = b.plan.problems
    assert problem.startswith("esde: linear-es-de has no variant 'grid'; it has: textlistWithVideos, ")
    opened.remote_files[f"{BY_HAND}/linear-es-de/capabilities.xml"] = MADE_UP
    b = themed(tmp_path / "b", opened, "{name: linear-es-de, variant: grid}")
    assert b.plan.problems == [] and list(changes(b.plan)) == ["ThemeVariant"]


def test_of_two_copies_the_downloaders_is_the_one_es_de_loads(tmp_path, opened):
    opened.remote_files[f"{BY_HAND}/made-up-es-de/capabilities.xml"] = MADE_UP.replace(b'"grid"', b'"older"')
    assert themed(tmp_path / "a", opened, "{name: made-up-es-de, variant: older}").plan.problems == []
    opened.remote_files[f"{DOWNLOADED}/made-up-es-de/capabilities.xml"] = MADE_UP
    b = themed(tmp_path / "b", opened, "{name: made-up-es-de, variant: older}")
    assert b.plan.problems == ["esde: made-up-es-de has no variant 'older'; it has: grid, list"]


def test_the_name_is_written_as_the_folder_has_it(tmp_path, opened):
    opened.remote_files[f"{DOWNLOADED}/Made-Up-es-de/capabilities.xml"] = b"\xef\xbb\xbf" + MADE_UP  # and its file with a byte-order mark
    b = themed(tmp_path / "a", opened, "{name: made-up-es-de}")
    assert changes(b.plan)["Theme"].startswith("(absent) -> 'Made-Up-es-de'") and b.plan.problems == []
    b = themed(tmp_path / "b", opened, "{name: Linear-ES-DE}")  # the one that ships, and ES-DE's already
    assert set_lines(b.plan) == [] and b.plan.problems == [] and b.plan.asked == []


@pytest.mark.parametrize("held, why", [(b"<themeCapabilities>", "not well-formed XML"), (b"<theme/>", "its root is theme, not themeCapabilities")])
def test_a_theme_reap_cant_follow_is_a_problem_and_nothing_of_it_is_written(tmp_path, opened, held, why):
    path = f"{DOWNLOADED}/made-up-es-de/capabilities.xml"
    opened.remote_files[path] = held
    b = themed(tmp_path, opened, "{name: made-up-es-de}")
    [problem] = b.plan.problems
    assert f"{path}: {why}" in problem and b.plan.lines == [] and b.plan.asked == []


def test_a_themes_folder_that_cannot_be_listed_is_a_problem(tmp_path, opened):
    opened.remote_dirs.add(DOWNLOADED)

    def refuse(command):
        raise DeviceError("NOVA0001: ls: Permission denied")

    opened.on(f"ls -A1 {DOWNLOADED}", refuse)
    b = themed(tmp_path, opened, "{name: made-up-es-de}")
    assert b.plan.problems == ["esde: its theme's settings aren't written, since reap can't tell what the theme has: NOVA0001: ls: Permission denied"]


def test_a_themes_folder_that_isnt_there_isnt_listed(tmp_path, opened):  # a device refuses `ls` on one
    themed(tmp_path, opened, "{name: made-up-es-de}")
    assert not [command for command in opened.commands if command.startswith("ls -A1 ")]


def test_before_es_de_was_ever_opened(tmp_path):
    b = themed(tmp_path / "a", nova_device(), "{name: linear-es-de, color_scheme: oled}", outcome="install")
    got = changes(b.plan)
    assert got["Theme"] == "(absent) -> 'linear-es-de'   (apps.esde.theme)" and got["ThemeColorScheme"] == "(absent) -> 'oled'   (apps.esde.theme)"
    b = themed(tmp_path / "b", nova_device(), "{name: made-up-es-de}, settings: {controls: {layout: nintendo}}", outcome="install")
    assert list(changes(b.plan)) == ["InputSwapButtons"] and WAITS in b.plan.notes
    assert GET in [each.text for each in b.plan.asked]
