"""A theme from ES-DE's own list, downloaded in `plan` and copied in `apply`, on a simulated device (docs/topics/writing.md#a-theme-from-the-frontends-list)."""

import pytest

from reap.run import Outcome
from tests.apkbuild import make_zip
from tests.fakenet import FakeWeb, Page
from tests.test_settings_formats import ES
from tests.test_settings_step import ES_SETTINGS, STORAGE
from tests.test_settings_theme import BY_HAND, DOWNLOADED, GET, LIST, NOT_LISTED, MADE_UP, WAITS, changes, opened, themed  # noqa: F401
from tests.test_settings_theme_copy import COPIED, FILES, LINE, NAME, put, under
from tests.test_themelist import GITHUB, ON_ES_DE, listing

FETCH = f"  {'fetch theme':<16} {'esde':<14} {NAME} from esde's theme list (github.com/someone/{NAME}), downloaded to this computer"
IN_ESDE = ". Or get it in esde: Main menu > UI Settings > Theme downloader"
WROTE = Outcome(True, "esde: wrote 2 keys in es_settings.xml")


def web(page=None, **more):
    return FakeWeb({LIST: listing(**more), GITHUB: page or make_zip({f"{NAME}-0123abc/{name}": data for name, data in FILES.items()})})


def test_a_theme_by_name_alone_is_fetched_copied_and_chosen_and_a_second_plan_is_quiet(tmp_path, opened):
    theme, net = f"{{name: {NAME}, variant: list}}", web()
    b = themed(tmp_path, opened, theme, web=net)
    assert b.plan.lines[:2] == [FETCH, LINE] and set(changes(b.plan)) == {"Theme", "ThemeVariant"}
    assert b.plan.problems == b.plan.notes == b.plan.asked == [] and b.plan.changes and not b.plan.waiting and not opened.pushed
    assert "downloading the theme" in b.run.ctx.err.getvalue()
    assert b.step.apply(b.run, b.plan, b.earlier) == [COPIED, WROTE]
    assert under(opened, BY_HAND) == {f"{NAME}/{name}": data for name, data in FILES.items()}
    assert b.run.state.data["themes"]["esde"]["copied"][NAME]["from"] == f"var/cache/themes/esde/{NAME}"
    assert [url for url, _headers in net.requests] == [LIST, GITHUB]
    b.run.state.save()
    again = themed(tmp_path, opened, theme, web=FakeWeb({})).plan
    assert again.lines == [] and not again.changes


def test_one_downloaded_before_is_copied_with_nothing_asked_of_the_network(tmp_path, opened):
    themed(tmp_path, opened, f"{{name: {NAME}}}", web=web())
    b = themed(tmp_path, opened, f"{{name: Made-Up-ES-DE, variant: list}}", web=FakeWeb({}))
    assert b.plan.lines[0] == LINE and FETCH not in b.plan.lines
    assert b.step.apply(b.run, b.plan, b.earlier) == [COPIED, WROTE]


def test_its_choices_are_checked_against_the_theme_and_not_the_list(tmp_path, opened):
    b = themed(tmp_path, opened, f"{{name: {NAME}, variant: Grid Covers, color_scheme: dark}}", web=web())
    assert b.plan.problems == [f"esde: {NAME} has no variant 'Grid Covers'; it has: grid, list"]
    assert LINE in b.plan.lines and set(changes(b.plan)) == {"Theme", "ThemeColorScheme"}


@pytest.mark.parametrize("where", ["device", "themes/", "ships"])
def test_the_list_isnt_asked_for_a_theme_that_is_nearer(tmp_path, opened, where):
    if where == "device":
        opened.remote_files[f"{DOWNLOADED}/{NAME}/capabilities.xml"] = MADE_UP
    elif where == "themes/":
        put(tmp_path / "themes" / NAME, FILES)
        put(tmp_path / "var" / "cache" / "themes" / "esde" / NAME, {"capabilities.xml": b"<other/>"})
    b = themed(tmp_path, opened, f"{{name: {'linear-es-de' if where == 'ships' else NAME}}}", web=FakeWeb({}))
    assert b.plan.problems == [] and (LINE in b.plan.lines) is (where == "themes/")


def test_a_folder_of_yours_that_is_no_theme_is_said_and_the_list_is_asked(tmp_path, opened):
    put(tmp_path / "themes" / NAME, {"theme.xml": b"<theme/>"})
    b = themed(tmp_path, opened, f"{{name: {NAME}}}", web=web())
    assert b.plan.lines[:2] == [FETCH, LINE]
    assert b.plan.notes == [f"esde: {tmp_path / 'themes' / NAME} has no capabilities.xml at its top, so it isn't copied: it is no theme to esde"]


def test_a_folder_of_yours_that_is_no_theme_is_said_beside_what_else_is_wrong(tmp_path, opened):
    put(tmp_path / "themes" / NAME, {f"{NAME}/capabilities.xml": MADE_UP})  # a folder too deep
    said = f"esde: {tmp_path / 'themes' / NAME} has no capabilities.xml at its top, so it isn't copied: it is no theme to esde"
    b = themed(tmp_path, opened, f"{{name: {NAME}}}", web=FakeWeb({LIST: listing((NAME, ON_ES_DE))}))
    assert len(b.plan.problems) == 1 and b.plan.notes == [said]
    opened.remote_files[f"{BY_HAND}/{NAME}/theme.xml"] = b"in the way"
    b = themed(tmp_path, opened, f"{{name: {NAME}}}", web=web())
    assert "isn't copied" in b.plan.problems[0] and b.plan.notes == [said]
    del opened.remote_files[f"{BY_HAND}/{NAME}/theme.xml"]
    opened.free = 0
    b = themed(tmp_path, opened, f"{{name: {NAME}}}", web=web())
    assert "not copied" in b.plan.problems[0] and b.plan.notes == [said]


def test_apply_downloads_nothing_the_plan_didnt(tmp_path, opened):
    there, net = f"{DOWNLOADED}/{NAME}/capabilities.xml", web()
    opened.remote_files[there] = MADE_UP
    b = themed(tmp_path, opened, f"{{name: {NAME}}}", web=net)
    del opened.remote_files[there]
    assert b.step.apply(b.run, b.plan, b.earlier) == [
        Outcome(False, f"esde: {NAME} isn't on the device or on this computer, and the plan didn't download it; run plan again{IN_ESDE}")]
    assert GITHUB not in [url for url, _headers in net.requests] and opened.remote_files[ES_SETTINGS] == ES


@pytest.mark.parametrize("net, problem", [
    (FakeWeb({LIST: Page(status=503)}), f"{NAME} isn't on the device or in themes/, and esde's theme list, which may have it, can't be read: {LIST}: HTTP 503"),
    (web(Page(status=404)), f"{NAME} can't be downloaded: {GITHUB}: HTTP 404{IN_ESDE}"),
    (FakeWeb({LIST: listing((NAME, ON_ES_DE))}), f"{NAME} can't be downloaded: it is on git.es-de.org, which reap can't download from. Put its folder"
     f" in themes/ in your workspace, as this does there: git clone {ON_ES_DE} themes/{NAME}{IN_ESDE}"),
])
def test_one_that_cant_be_had_is_a_problem_and_the_rest_of_the_file_is_written(tmp_path, opened, net, problem):
    b = themed(tmp_path, opened, f"{{name: {NAME}, variant: list}}, settings: {{controls: {{layout: nintendo}}}}", web=net)
    assert b.plan.problems == [f"esde: {problem}"] and b.plan.failed and b.plan.asked == [] and list(changes(b.plan)) == ["InputSwapButtons"]
    asked = len(net.requests)
    assert b.step.apply(b.run, b.plan, b.earlier) == [
        Outcome(False, f"esde: {problem}"), Outcome(True, "esde: wrote 1 key in es_settings.xml")]
    assert len(net.requests) == asked and not [*(tmp_path / "var").glob("cache/themes/*/*")]


def test_a_name_the_list_hasnt_got_is_yours_to_get(tmp_path, opened):
    b = themed(tmp_path, opened, "{name: nowhere-es-de}", web=web())
    assert [each.text for each in b.plan.asked] == [GET.replace(NAME, "nowhere-es-de")] and b.plan.problems == []
    assert NOT_LISTED.replace(NAME, "nowhere-es-de") in b.plan.notes
    b = themed(tmp_path, opened, "{name: a title}", web=web())
    assert f"esde: its theme list has 'a title' as {NAME}, which is the name to write" in b.plan.notes


def test_a_downloaded_theme_whose_file_cant_be_read_says_how_to_get_it_again(tmp_path, opened):
    net = web(make_zip({f"{NAME}-0123abc/capabilities.xml": b"<themeCapabilities>"}))
    for _run in range(2):
        [problem] = themed(tmp_path, opened, f"{{name: {NAME}}}", web=net).plan.problems
        assert "not well-formed XML" in problem and problem.endswith("; remove that folder, and reap downloads it again")
    put(tmp_path / "themes" / NAME, {"capabilities.xml": b"<themeCapabilities>"})  # one of yours isn't reap's to get
    [problem] = themed(tmp_path, opened, f"{{name: {NAME}}}", web=net).plan.problems
    assert "not well-formed XML" in problem and "remove" not in problem


def test_nothing_is_downloaded_for_a_copy_that_cant_be_made(tmp_path, opened):
    opened.remote_files[f"{BY_HAND}/{NAME}/theme.xml"] = b"yours"
    net = web()
    b = themed(tmp_path, opened, f"{{name: {NAME}}}", web=net)
    assert len(b.plan.problems) == 1 and b.plan.problems[0].startswith(f"esde: {NAME} isn't copied: {BY_HAND}/{NAME} is there and has no capabilities.xml")
    del opened.remote_files[f"{BY_HAND}/{NAME}/theme.xml"]
    opened.remote_files[f"{STORAGE}/Emulators/ES-DE/themes/{NAME}/capabilities.xml"] = MADE_UP  # where it is to be picked
    b = themed(tmp_path, opened, f"{{name: {NAME}}}, data_folder: Emulators/ES-DE", web=net)
    assert b.plan.problems == [] and WAITS in b.plan.notes and not any("theme" in line for line in b.plan.lines)
    assert GITHUB not in [url for url, _headers in net.requests]


def test_before_es_de_was_opened_it_is_fetched_and_the_copy_waits(tmp_path, opened):
    del opened.remote_files[ES_SETTINGS]
    b = themed(tmp_path, opened, f"{{name: {NAME}}}", web=web())
    assert b.plan.lines[0] == FETCH and "once you have opened esde" in b.plan.lines[1]
    assert all(each.pending for each in b.step.apply(b.run, b.plan, b.earlier)) and not opened.pushed
    opened.remote_files[ES_SETTINGS] = ES
    b = themed(tmp_path, opened, f"{{name: {NAME}}}", web=FakeWeb({}))
    assert b.step.apply(b.run, b.plan, b.earlier)[0] == COPIED


def test_two_handhelds_in_one_run_take_one_download(tmp_path, opened):
    net = web()
    b = themed(tmp_path, opened, f"{{name: {NAME}}}", web=net)
    second = b.step.plan(b.run, b.earlier)
    assert second.lines[0] == LINE and [url for url, _headers in net.requests] == [LIST, GITHUB]
