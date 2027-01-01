"""A theme of yours copied to ES-DE's themes folder, on a simulated device (docs/topics/writing.md#a-theme-copied-from-your-computer)."""

import pytest

from reap.errors import DeviceError
from reap.install.apply import NOT_ATTEMPTED
from reap.run import Outcome
from tests.test_settings_formats import ES
from tests.test_settings_step import ES_SETTINGS, STORAGE, nova_device, set_lines
from tests.test_settings_theme import BY_HAND, DOWNLOADED, GET, MADE_UP, NOT_LISTED, WAITS, changes, opened, themed  # noqa: F401

GB = 10**9
NAME = "made-up-es-de"
STAGED = f"{BY_HAND}/{NAME}.reap-tmp"
FILES = {"capabilities.xml": MADE_UP, "theme.xml": b"<theme/>", "art/snes/logo.svg": b"<svg/>", "art/zz.png": b"png"}
SIZE = sum(map(len, FILES.values()))
LINE = f"  {'copy theme':<16} {'esde':<14} {NAME} -> {BY_HAND}   ({SIZE} B, 4 files)"
COPIED = Outcome(True, f"esde: copied {NAME} to {BY_HAND}")
NOT_COPIED = f"esde: {NAME} not copied to {BY_HAND}: "


@pytest.fixture
def yours(tmp_path):
    """The theme in the workspace, as `git clone` leaves one."""
    return put(tmp_path / "themes" / NAME, {**FILES, ".git/HEAD": b"ref: refs/heads/main\n", ".git/objects/pack": b"x" * 5000})


def put(folder, files):
    for name, data in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(data)
    return folder


def under(dev, folder):
    return {path.removeprefix(f"{folder}/"): data for path, data in dev.remote_files.items() if path.startswith(f"{folder}/")}


def test_a_theme_on_your_computer_is_copied_and_chosen_in_one_run_and_a_second_plan_is_quiet(tmp_path, opened, yours):
    b = themed(tmp_path, opened, f"{{name: {NAME}, variant: list}}")
    assert LINE in b.plan.lines and set(changes(b.plan)) == {"Theme", "ThemeVariant"} and b.plan.problems == b.plan.notes == b.plan.asked == []
    assert b.plan.changes and not b.plan.waiting and not opened.pushed
    assert b.step.apply(b.run, b.plan, b.earlier) == [COPIED, Outcome(True, "esde: wrote 2 keys in es_settings.xml")]
    assert under(opened, BY_HAND) == {f"{NAME}/{name}": data for name, data in FILES.items()}  # and nothing of .git
    assert list(opened.pushed)[:4][-1] == f"{STAGED}/capabilities.xml"  # until then it is no theme to ES-DE
    record = b.run.state.data["themes"]["esde"]["copied"][NAME]
    assert record["from"] == f"themes/{NAME}" and record["at"]
    b.run.state.save()
    again = themed(tmp_path, opened, f"{{name: {NAME}, variant: list}}").plan
    assert again.lines == [] and not again.changes


def test_the_git_file_of_a_submodule_isnt_copied_either(tmp_path, opened):
    put(tmp_path / "themes" / NAME, {**FILES, ".git": b"gitdir: elsewhere\n"})
    assert LINE in themed(tmp_path, opened, f"{{name: {NAME}}}").plan.lines


def test_a_theme_chosen_already_is_copied_all_the_same(tmp_path, opened, yours):
    opened.remote_files[ES_SETTINGS] = ES.replace(b"</", b"</", 1) + f'<string name="Theme" value="{NAME}" />\n'.encode()
    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
    records = f"  {'record':<16} {'esde':<14} {'es_settings.xml':<24} Theme   (as wanted already; reap records it)"
    assert b.plan.lines == [LINE, records] and b.plan.changes
    assert b.step.apply(b.run, b.plan, b.earlier) == [COPIED, Outcome(True, "esde: 1 key of es_settings.xml on record")]


def test_its_choices_are_checked_against_the_copy_on_your_computer_and_its_name_is_as_its_folder_has_it(tmp_path, opened):
    put(tmp_path / "themes" / "Made-Up-ES-DE", FILES)
    b = themed(tmp_path, opened, f"{{name: {NAME}, variant: carousel, color_scheme: dark}}")
    assert b.plan.problems == ["esde: Made-Up-ES-DE has no variant 'carousel'; it has: grid, list"]
    assert changes(b.plan)["Theme"].startswith("(absent) -> 'Made-Up-ES-DE'") and "ThemeColorScheme" in changes(b.plan)
    b.step.apply(b.run, b.plan, b.earlier)
    assert f"{BY_HAND}/Made-Up-ES-DE/theme.xml" in opened.remote_files


@pytest.mark.parametrize("folder", [DOWNLOADED, BY_HAND])
def test_a_theme_that_is_there_is_never_copied_over(tmp_path, opened, yours, folder):
    opened.remote_files[f"{folder}/Made-Up-es-de/capabilities.xml"] = MADE_UP.replace(b'"grid"', b'"older"')
    b = themed(tmp_path, opened, f"{{name: {NAME}, variant: older}}")
    assert b.plan.problems == [] and not any("copy theme" in line for line in b.plan.lines)
    assert b.step.apply(b.run, b.plan, b.earlier) == [Outcome(True, "esde: wrote 2 keys in es_settings.xml")]
    assert list(under(opened, folder)) == ["Made-Up-es-de/capabilities.xml"]


def test_a_folder_of_that_name_that_is_no_theme_is_left_and_said(tmp_path, opened, yours):
    opened.remote_files[f"{BY_HAND}/Made-Up-ES-DE/theme.xml"] = b"yours"
    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
    assert b.plan.problems == [f"esde: {NAME} isn't copied: {BY_HAND}/Made-Up-ES-DE is there and has no capabilities.xml, so it is no theme to esde,"
                               " and reap replaces none; remove it, then run plan again"]
    assert b.plan.lines == []
    opened.remote_files[f"{DOWNLOADED}/{NAME}/theme.xml"] = opened.remote_files.pop(f"{BY_HAND}/Made-Up-ES-DE/theme.xml")  # ES-DE passes it over there
    assert LINE in themed(tmp_path, opened, f"{{name: {NAME}}}").plan.lines


def test_before_es_de_has_made_its_settings_file_the_copy_waits(tmp_path, opened, yours):
    del opened.remote_files[ES_SETTINGS]
    b = themed(tmp_path, opened, f"{{name: {NAME}, variant: list}}")
    waits = "once you have opened esde and it has made es_settings.xml"
    assert b.plan.lines[0] == LINE.replace("4 files)", f"4 files; {waits})") and set(changes(b.plan)) >= {"Theme", "ThemeVariant"}
    outcomes = b.step.apply(b.run, b.plan, b.earlier)
    assert outcomes[0] == Outcome(True, f"esde: {NAME} is copied {waits}; do that, then run again", pending=True) and all(each.pending for each in outcomes)
    assert not opened.pushed and "themes" not in {path.split("/")[-1] for path in opened.remote_dirs}
    opened.remote_files[ES_SETTINGS] = ES  # opened since that plan, which listed the copy and the keys
    assert b.step.apply(b.run, b.plan, b.earlier) == [COPIED, Outcome(True, "esde: wrote 2 keys in es_settings.xml")]
    assert NAME.encode() in opened.remote_files[ES_SETTINGS]


def test_a_handheld_with_no_es_de_lists_the_copy_and_the_keys(tmp_path, yours):
    b = themed(tmp_path, nova_device(), f"{{name: {NAME}}}", outcome="install")
    assert any("copy theme" in line and "once you have opened esde" in line for line in b.plan.lines) and set(changes(b.plan)) >= {"Theme"}


def test_with_its_data_folder_still_to_be_picked_the_copy_waits_for_the_pick(tmp_path, opened, yours):
    b = themed(tmp_path, opened, f"{{name: {NAME}}}, data_folder: Emulators/ES-DE")
    line = LINE.replace("/ES-DE/", "/Emulators/ES-DE/").replace("4 files)", "4 files; once you have picked its data folder)")
    assert line in b.plan.lines
    assert set_lines(b.plan) == [] and WAITS in b.plan.notes
    outcomes = b.step.apply(b.run, b.plan, b.earlier)
    assert Outcome(True, f"esde: {NAME} is copied once you have picked its data folder; do that, then run again", pending=True) in outcomes
    assert not opened.pushed and opened.remote_files[ES_SETTINGS] == ES


@pytest.mark.parametrize("full, fits", [(f"{STORAGE}", True), ("/storage/1234-ABCD", False)])
def test_the_room_that_counts_is_where_the_data_folder_is_going(tmp_path, opened, yours, full, fits):
    opened.on(f"df -k {full}", lambda command: "Filesystem 1K-blocks Used Available Use% Mounted on\n/dev/fuse 100 90 10 90% /x\n")
    opened.remote_files[f"{BY_HAND}/{NAME}/theme.xml"] = b"in the folder ES-DE is to leave"
    opened.remote_files[f"{STAGED}/theme.xml"] = b"x"
    opened.on(f"find {STAGED}", lambda command: f"{2 * GB} {STAGED}/theme.xml\n")  # what it leaves there is no room on the card
    b = themed(tmp_path, opened, f"{{name: {NAME}}}, data_folder: /storage/1234-ABCD/ES-DE")
    assert any("copy theme" in line for line in b.plan.lines) is fits
    assert b.plan.problems == ([] if fits else [
        f"esde: {NAME} needs {SIZE} B and the card has 10.2 KB free, 1.0 GB of it to be left free: not copied"])


def test_a_theme_in_the_folder_to_be_picked_is_there_already(tmp_path, opened, yours):
    opened.free = 0  # so a copy wouldn't fit
    opened.remote_files[f"{STORAGE}/Emulators/ES-DE/themes/Made-Up-es-de/capabilities.xml"] = MADE_UP
    b = themed(tmp_path, opened, f"{{name: {NAME}}}, data_folder: Emulators/ES-DE")
    assert b.plan.problems == [] and not any("copy theme" in line for line in b.plan.lines) and set_lines(b.plan) == []


def test_a_data_folder_picked_since_the_plan_gets_the_theme_and_its_keys_wait_for_a_plan(tmp_path, opened, yours):
    theme, new = f"{{name: {NAME}}}, data_folder: Emulators/ES-DE", f"{STORAGE}/Emulators/ES-DE"
    b = themed(tmp_path, opened, theme)
    opened.grant_table = opened.grant_table.replace("primary%3AES-DE", "primary%3AEmulators%2FES-DE")
    opened.remote_files[f"{new}/settings/es_settings.xml"] = opened.remote_files.pop(ES_SETTINGS)
    outcomes = b.step.apply(b.run, b.plan, b.earlier)  # the plan listed the copy, to that folder, and no key
    assert Outcome(True, f"esde: copied {NAME} to {new}/themes") in outcomes
    assert Outcome(False, "esde: es_settings.xml Theme: not in the plan; run plan again") in outcomes
    b = themed(tmp_path, opened, theme)
    assert b.step.apply(b.run, b.plan, b.earlier) == [Outcome(True, "esde: wrote 1 key in es_settings.xml")]


def test_a_copy_goes_only_where_the_plan_said(tmp_path, opened, yours):
    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
    opened.grant_table = opened.grant_table.replace("primary%3AES-DE", "primary%3AMine")  # another data folder picked in ES-DE since
    opened.remote_files[f"{STORAGE}/Mine/settings/es_settings.xml"] = opened.remote_files.pop(ES_SETTINGS)
    outcomes = b.step.apply(b.run, b.plan, b.earlier)
    assert Outcome(False, f"esde: copying the theme {NAME} to {STORAGE}/Mine/themes: not in the plan; run plan again") in outcomes and not opened.pushed
    assert opened.remote_files[f"{STORAGE}/Mine/settings/es_settings.xml"] == ES


@pytest.mark.parametrize("at", ["push", "look"])
def test_a_copy_that_was_stopped_leaves_no_theme_and_the_next_run_starts_it_again(tmp_path, opened, yours, monkeypatch, at):
    push = opened.push

    def stop(local, remote):
        if "capabilities.xml" in remote:
            raise KeyboardInterrupt
        push(local, remote)

    def stop_looking(command):
        raise KeyboardInterrupt

    if at == "push":
        monkeypatch.setattr(opened, "push", stop)
    else:  # as its files are looked through, which takes a while for thousands
        opened.on(f"find {STAGED}", stop_looking)
    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
    with pytest.raises(KeyboardInterrupt):
        b.step.apply(b.run, b.plan, b.earlier)
    left = under(opened, BY_HAND)
    assert left and all(path.startswith(f"{NAME}.reap-tmp/") and "capabilities.xml" not in path for path in left) and opened.remote_files[ES_SETTINGS] == ES
    monkeypatch.setattr(opened, "push", push)
    opened._handlers = [each for each in opened._handlers if not each[0].startswith("find ")]
    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
    removes = f"  {'remove':<16} {'esde':<14} {NAME}.reap-tmp, a copy that a stopped run left"
    assert removes in b.plan.lines and LINE in b.plan.lines
    assert b.step.apply(b.run, b.plan, b.earlier)[:2] == [Outcome(True, f"esde: removed {NAME}.reap-tmp, a copy that a stopped run left"), COPIED]
    assert under(opened, BY_HAND) == {f"{NAME}/{name}": data for name, data in FILES.items()}


def test_a_copy_stopped_since_the_plan_is_started_again_too(tmp_path, opened, yours):
    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
    opened.remote_files[f"{STAGED}/art/gone-since.png"] = b"old"
    assert b.step.apply(b.run, b.plan, b.earlier)[0] == COPIED and len(under(opened, BY_HAND)) == len(FILES)


def test_a_stopped_copy_goes_whatever_the_config_names_now(tmp_path, opened):
    opened.remote_files[f"{STAGED}/theme.xml"] = b"<theme/>"
    b = themed(tmp_path, opened, "{name: linear-es-de}")
    assert b.plan.lines[0].split()[:3] == ["remove", "esde", f"{NAME}.reap-tmp,"] and b.plan.changes
    b.step.apply(b.run, b.plan, b.earlier)
    assert under(opened, BY_HAND) == {}


@pytest.mark.parametrize("free, fits", [(GB + SIZE + 1024, True), (GB + 1024, False)])
def test_a_theme_that_doesnt_fit_is_a_problem_and_nothing_of_it_is_listed(tmp_path, opened, yours, free, fits):
    opened.free = free
    b = themed(tmp_path, opened, f"{{name: {NAME}}}, settings: {{controls: {{layout: nintendo}}}}")
    assert (LINE in b.plan.lines) is fits and ("Theme" in changes(b.plan)) is fits and "InputSwapButtons" in changes(b.plan)
    if not fits:
        assert b.plan.problems == [f"esde: {NAME} needs {SIZE} B and internal storage has 1.0 GB free, 1.0 GB of it to be left free: not copied"]


def test_what_a_stopped_copy_takes_counts_as_free(tmp_path, opened, yours):
    opened.free = GB
    opened.remote_files[f"{STAGED}/theme.xml"] = b"x" * (SIZE + 1024)
    assert LINE in themed(tmp_path, opened, f"{{name: {NAME}}}").plan.lines


def test_room_that_went_between_plan_and_apply_stops_the_copy_and_the_theme_isnt_chosen(tmp_path, opened, yours):
    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
    opened.free = 0
    [outcome] = b.step.apply(b.run, b.plan, b.earlier)
    assert not outcome.ok and "not copied" in outcome.message and opened.remote_files[ES_SETTINGS] == ES and not opened.pushed


@pytest.mark.parametrize("lost", [False, True])
def test_a_copy_that_fails_is_removed_and_the_theme_isnt_chosen(tmp_path, opened, yours, monkeypatch, lost):
    push = opened.push

    def fail(local, remote):
        if remote.startswith(STAGED) and remote.endswith("zz.png"):
            if lost:
                opened.on("true", lambda command: fail(None, f"{STAGED}/zz.png"))
            raise DeviceError("NOVA0001: push failed: no")
        push(local, remote)

    b = themed(tmp_path, opened, f"{{name: {NAME}}}, settings: {{controls: {{layout: nintendo}}}}")
    monkeypatch.setattr(opened, "push", fail)
    outcomes = b.step.apply(b.run, b.plan, b.earlier)
    assert outcomes[0] == Outcome(False, f"{NOT_COPIED}NOVA0001: push failed: no")
    assert outcomes[1:] == ([Outcome(False, f"esde: es_settings.xml: {NOT_ATTEMPTED}")] if lost else [Outcome(True, "esde: wrote 1 key in es_settings.xml")])
    assert NAME.encode() not in opened.remote_files[ES_SETTINGS] and bool(under(opened, BY_HAND)) is lost
    assert b.run.state.data["themes"] == {}


@pytest.mark.parametrize("spoil, why", [
    (lambda dev: dev.remote_files.update({f"{STAGED}/art/zz.png": b""}), "1 of its files didn't arrive as they are on your computer, art/zz.png the first"),
    (lambda dev: dev.remote_files.update({f"{BY_HAND}/{NAME}/theme.xml": b"yours"}), "a folder of that name is there now"),
])
def test_only_a_whole_copy_gets_the_name_and_never_over_one_that_came_since(tmp_path, opened, yours, monkeypatch, spoil, why):
    push = opened.push

    def spoiling(local, remote):
        push(local, remote)
        if remote == f"{STAGED}/capabilities.xml":
            spoil(opened)

    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
    monkeypatch.setattr(opened, "push", spoiling)
    assert b.step.apply(b.run, b.plan, b.earlier) == [Outcome(False, NOT_COPIED + why)]
    assert opened.remote_files[ES_SETTINGS] == ES and not under(opened, STAGED) and f"{BY_HAND}/{NAME}/capabilities.xml" not in opened.remote_files


def test_a_theme_put_there_after_plan_is_not_copied_until_a_plan_shows_it(tmp_path, opened):
    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
    assert [each.text for each in b.plan.asked] == [GET]
    put(tmp_path / "themes" / NAME, FILES)
    outcomes = b.step.apply(b.run, b.plan, b.earlier)
    assert Outcome(False, f"esde: copying the theme {NAME} to {BY_HAND}: not in the plan; run plan again") in outcomes
    assert not any(outcome.ok for outcome in outcomes) and not opened.pushed and opened.remote_files[ES_SETTINGS] == ES


def test_a_theme_gone_from_the_device_since_the_plan_isnt_chosen_though_you_have_it(tmp_path, opened, yours):
    path = f"{DOWNLOADED}/{NAME}/capabilities.xml"
    opened.remote_files[path] = MADE_UP
    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
    del opened.remote_files[path]
    assert [outcome.ok for outcome in b.step.apply(b.run, b.plan, b.earlier)] == [False]
    assert opened.remote_files[ES_SETTINGS] == ES and not opened.pushed


@pytest.mark.parametrize("link, to", [("art/link.png", "art/zz.png"), ("fonts", "art")])
def test_a_link_in_the_theme_is_a_problem(tmp_path, opened, yours, link, to):
    (yours / link).symlink_to(yours / to)
    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
    assert b.plan.problems == [f"esde: {NAME} isn't copied: {yours / link} is a link, which a device can't hold; put what it"
                               " points to in its place"] and b.plan.lines == []


@pytest.mark.parametrize("name", [f"{NAME}/capabilities.xml", "Capabilities.xml"])  # the second, a Mac finds as the right one
def test_a_folder_of_yours_that_is_no_theme_is_said_and_the_theme_stays_yours_to_get(tmp_path, opened, name):
    folder = put(tmp_path / "themes" / NAME, {name: MADE_UP})
    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
    assert [each.text for each in b.plan.asked] == [GET] and b.plan.problems == []
    assert b.plan.notes == [WAITS, NOT_LISTED, f"esde: {folder} has no capabilities.xml at its top, so it isn't copied: it is no theme to esde"]


def test_a_theme_of_yours_reap_cant_follow_is_a_problem_and_isnt_copied(tmp_path, opened):
    folder = put(tmp_path / "themes" / NAME, {"capabilities.xml": b"<theme/>"})
    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
    [problem] = b.plan.problems
    assert f"{folder / 'capabilities.xml'}: its root is theme" in problem and b.plan.lines == []


def test_a_name_that_ends_as_a_staged_copy_does_is_no_theme(tmp_path, opened):
    put(tmp_path / "themes" / f"{NAME}.reap-tmp", FILES)
    opened.remote_files[f"{STAGED}/capabilities.xml"] = MADE_UP
    b = themed(tmp_path, opened, f"{{name: {NAME}.reap-tmp}}")
    assert [line.split()[0] for line in b.plan.lines] == ["remove", "by"] and b.plan.problems == []
